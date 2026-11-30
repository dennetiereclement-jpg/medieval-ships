package fr.medievalships.fluid;

import java.lang.reflect.Field;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.MappingResolver;

import net.minecraft.entity.Entity;
import net.minecraft.entity.ItemEntity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.damage.DamageType;
import net.minecraft.entity.effect.StatusEffect;
import net.minecraft.entity.effect.StatusEffectInstance;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.fluid.FluidState;
import net.minecraft.registry.Registries;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.registry.entry.RegistryEntry;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.NecroFluidKind;
import fr.medievalships.core.NecroFluidRules;
import fr.medievalships.core.NecroFluidSettings;

/**
 * What a necromantic liquid does to the entities in it (1.36.0), called by the fluid's own contact hook
 * ({@link NecroFluid#onEntityCollision}: vanilla calls it, on both sides, for every liquid block an entity's box meets
 * during its tick). Nothing here runs for an entity that touches no such liquid: no scan, no server tick of its own.
 *
 * <p>Once per tick and per entity (an entity in several liquid blocks is handled once):
 * <ul>
 * <li>the fall is broken, as in water ({@code fallDistance} reset);</li>
 * <li>on the side that moves the entity (the player's own client, from its client tick: {@link #moveOwnBody}; the server
 * for mobs and items, from this hook), the liquid's physics
 * ({@link NecroFluidRules#velocity}): braked walking and floating, slow sinking, swimming up with the jump key, climbing out
 * against a bank, the flow's push; items float up to the surface. Players flying in creative, riders, gliders and entities
 * without gravity are left alone. This is the safe way: the liquids carry none of vanilla's fluid tags (no water physics
 * borrowed, so no drowning, boats, obsidian, extinguished endermen...), and no movement code of the game is replaced: the
 * velocity vanilla computed is only braked afterwards, from the fluid's documented hook;</li>
 * <li>on the server: a burning entity is put out ({@code extinguishFire}); then, for players (not in creative or
 * spectator mode) and, if {@code affectMobs}, mobs: the damage ({@code damage}, its own damage type and death message) and
 * the status effects ({@code effectList}), each at most every {@code damageIntervalTicks} / {@code effectIntervalTicks}
 * ticks for the same entity.</li>
 * </ul>
 */
public final class NecroFluidContact {
	/** Per side, the last tick each entity was handled at (weak keys: forgotten with the entity). */
	private static final Map<Entity, Long> SEEN_CLIENT = new WeakHashMap<>();
	private static final Map<Entity, Long> SEEN_SERVER = new WeakHashMap<>();
	/** Server: per entity, the tick of the last hit and of the last effects. */
	private static final Map<Entity, long[]> TIMERS = new WeakHashMap<>();
	/** Resolved status effects by id (null: unknown, warned once). */
	private static final Map<String, RegistryEntry<StatusEffect>> EFFECTS = new HashMap<>();

	private static volatile boolean jumpingLookedUp;
	private static volatile Field jumpingField;

	private NecroFluidContact() {
	}

	public static void touch(NecroFluidKind kind, World world, BlockPos pos, Entity entity) {
		if (entity.isRemoved() || entity.isSpectator()) {
			return;
		}
		boolean client = world.isClient();
		if (client) {
			clientTouches++;
		}
		long now = world.getTime();
		Map<Entity, Long> seen = client ? SEEN_CLIENT : SEEN_SERVER;
		synchronized (seen) {
			Long last = seen.put(entity, now);
			if (last != null && last == now) {
				return;
			}
		}
		double surface = surface(world, entity, pos);
		double submersion = NecroFluidRules.submersion(entity.getY(), entity.getHeight(), surface);
		// like water, the liquid breaks the fall (no fall damage at the bottom of a deep pool)
		entity.fallDistance = 0;
		// the side that moves the entity applies the liquid's physics; a player's own client does it from its client tick
		// (moveOwnBody, after the player's whole tick): the contact hook is not a reliable path there (1.36.1, seen in game:
		// a player sank to the bottom in one second)
		if (!client && movedHere(entity, false) && moves(entity)) {
			move(kind, world, pos, entity, submersion);
		}
		if (!client && world instanceof ServerWorld serverWorld) {
			affect(kind, serverWorld, entity, now);
		}
	}

	/**
	 * Is this side the one that moves the entity? A player (or what a player rides and steers) is moved by that player's own
	 * client; everything else by the server. The other side only receives the result.
	 */
	private static boolean movedHere(Entity entity, boolean client) {
		PlayerEntity controller = entity instanceof PlayerEntity p ? p
				: entity.getControllingPassenger() instanceof PlayerEntity rider ? rider : null;
		if (controller != null) {
			return client && controller.isMainPlayer();
		}
		return !client;
	}

	/** Client: what {@link #moveOwnBody} last did (tests: age, liquid block, submersion, vertical speed in and out). */
	public static volatile String lastOwnMove = "";
	/** Client: calls of the contact hook on this client (tests). */
	public static volatile int clientTouches;

	/** Client: the age each body was last moved at by {@link #moveOwnBody} (once per tick of the body, never while paused). */
	private static final Map<Entity, Integer> MOVED_OWN = new WeakHashMap<>();

	/**
	 * Client, at the end of each client tick: the liquid's physics for the player of this client (and what they ride and
	 * steer), which this client moves. Looks at the few blocks the body's box covers; does nothing out of the liquids, nor
	 * twice for one tick of the body (a paused game does not tick it).
	 */
	public static void moveOwnBody(World world, Entity entity) {
		if (world == null || entity == null || entity.isRemoved() || entity.isSpectator() || !moves(entity)) {
			return;
		}
		synchronized (MOVED_OWN) {
			Integer last = MOVED_OWN.put(entity, entity.age);
			if (last != null && last == entity.age) {
				return;
			}
		}
		Box box = entity.getBoundingBox().contract(1.0e-3);
		BlockPos.Mutable p = new BlockPos.Mutable();
		BlockPos found = null;
		NecroFluidKind kind = null;
		int x0 = (int) Math.floor(box.minX), x1 = (int) Math.floor(box.maxX);
		int y0 = (int) Math.floor(box.minY), y1 = (int) Math.floor(box.maxY);
		int z0 = (int) Math.floor(box.minZ), z1 = (int) Math.floor(box.maxZ);
		for (int y = y0; y <= y1 && found == null; y++) {
			for (int x = x0; x <= x1 && found == null; x++) {
				for (int z = z0; z <= z1 && found == null; z++) {
					p.set(x, y, z);
					FluidState f = world.getFluidState(p);
					if (f.getFluid() instanceof NecroFluid fluid && box.minY < y + f.getHeight(world, p)) {
						found = p.toImmutable();
						kind = fluid.kind();
					}
				}
			}
		}
		if (found == null) {
			return;
		}
		entity.fallDistance = 0;
		double submersion = NecroFluidRules.submersion(entity.getY(), entity.getHeight(), surface(world, entity, found));
		double vin = entity.getVelocity().y;
		move(kind, world, found, entity, submersion);
		lastOwnMove = String.format(java.util.Locale.ROOT, "age %d %s at %s s %.2f vy %.4f -> %.4f", entity.age, kind.id(), found.toShortString(),
				submersion, vin, entity.getVelocity().y);
	}

	/** Does the liquid's physics apply to this entity? */
	private static boolean moves(Entity entity) {
		if (entity.hasNoGravity() || entity.hasVehicle()) {
			return false;
		}
		if (entity instanceof LivingEntity living) {
			if (living.isGliding()) {
				return false;
			}
			return !(entity instanceof PlayerEntity player && player.getAbilities().flying);
		}
		return entity instanceof ItemEntity;
	}

	/**
	 * The surface (world y) of the necromantic liquid in the entity's column (its centre), else in the column of the block
	 * it touched; NaN when there is none.
	 */
	private static double surface(World world, Entity entity, BlockPos touched) {
		Box box = entity.getBoundingBox();
		double s = columnSurface(world, BlockPos.ofFloored(entity.getX(), box.minY, entity.getZ()), (int) Math.floor(box.maxY));
		if (Double.isNaN(s)) {
			s = columnSurface(world, new BlockPos(touched.getX(), (int) Math.floor(box.minY), touched.getZ()), (int) Math.floor(box.maxY));
		}
		return s;
	}

	private static double columnSurface(World world, BlockPos bottom, int topY) {
		double surface = Double.NaN;
		BlockPos.Mutable p = bottom.mutableCopy();
		for (int y = bottom.getY(); y <= topY + 1; y++) {
			p.setY(y);
			FluidState f = world.getFluidState(p);
			if (f.getFluid() instanceof NecroFluid) {
				surface = y + f.getHeight(world, p);
			} else if (!Double.isNaN(surface)) {
				break;
			}
		}
		return surface;
	}

	private static void move(NecroFluidKind kind, World world, BlockPos pos, Entity entity, double submersion) {
		Vec3d v = entity.getVelocity();
		boolean living = entity instanceof LivingEntity;
		boolean jumping = living && jumping((LivingEntity) entity);
		boolean climb = living && entity.horizontalCollision
				&& world.isSpaceEmpty(entity, entity.getBoundingBox().offset(v.x, 0.6, v.z));
		Vec3d flow = world.getFluidState(pos).getVelocity(world, pos);
		double fl = Math.hypot(flow.x, flow.z);
		double[] dir = fl > 1.0e-4 ? new double[] {flow.x / fl, flow.z / fl} : null;
		double[] out = NecroFluidRules.velocity(kind, new double[] {v.x, v.y, v.z}, submersion, entity.isOnGround(), jumping, climb, living, dir);
		entity.setVelocity(out[0], out[1], out[2]);
	}

	private static void affect(NecroFluidKind kind, ServerWorld world, Entity entity, long now) {
		NecroFluidSettings.Liquid cfg = NecroFluids.settings(kind);
		if (cfg.extinguishFire && entity.isOnFire()) {
			entity.extinguishWithSound();
		}
		if (!(entity instanceof LivingEntity living) || !living.isAlive()) {
			return;
		}
		boolean player = entity instanceof PlayerEntity;
		boolean exempt = entity instanceof PlayerEntity p && (p.isCreative() || p.isSpectator());
		if (!NecroFluidRules.affects(true, player, exempt, cfg.affectMobs)) {
			return;
		}
		List<NecroFluidSettings.Effect> effects = cfg.activeEffects();
		if (!cfg.hurts() && effects.isEmpty()) {
			return;
		}
		long[] t;
		synchronized (TIMERS) {
			t = TIMERS.computeIfAbsent(entity, e -> new long[] {NecroFluidRules.NEVER, NecroFluidRules.NEVER});
		}
		if (cfg.hurts() && NecroFluidRules.due(t[0], now, cfg.damageIntervalTicks)) {
			t[0] = now;
			living.damage(world, damageSource(world, kind), (float) cfg.damageAmount);
		}
		if (!effects.isEmpty() && NecroFluidRules.due(t[1], now, cfg.effectIntervalTicks)) {
			t[1] = now;
			for (NecroFluidSettings.Effect e : effects) {
				RegistryEntry<StatusEffect> entry = statusEffect(e.effect);
				if (entry != null) {
					living.addStatusEffect(new StatusEffectInstance(entry, e.durationTicks(), e.amplifier(), false, true, true));
				}
			}
		}
	}

	/** Forgets the hit / effects timers (tests: a fresh contact applies everything at once). */
	public static void resetTimers() {
		synchronized (TIMERS) {
			TIMERS.clear();
		}
	}

	/** The damage type {@code medievalships:<id>} (its death message), or magic damage if a data pack removed it. */
	public static DamageSource damageSource(ServerWorld world, NecroFluidKind kind) {
		RegistryKey<DamageType> key = RegistryKey.of(RegistryKeys.DAMAGE_TYPE, MedievalShips.id(kind.id()));
		var registry = world.getRegistryManager().getOrThrow(RegistryKeys.DAMAGE_TYPE);
		RegistryEntry<DamageType> entry = registry.getOptional(key).map(e -> (RegistryEntry<DamageType>) e).orElse(null);
		return entry != null ? new DamageSource(entry) : world.getDamageSources().magic();
	}

	/** The status effect of an id, or null (an unknown id is reported once in the log). */
	public static RegistryEntry<StatusEffect> statusEffect(String id) {
		synchronized (EFFECTS) {
			if (EFFECTS.containsKey(id)) {
				return EFFECTS.get(id);
			}
			Identifier identifier = id == null ? null : Identifier.tryParse(id);
			RegistryEntry<StatusEffect> entry = identifier == null ? null
					: Registries.STATUS_EFFECT.getEntry(identifier).map(e -> (RegistryEntry<StatusEffect>) e).orElse(null);
			if (entry == null) {
				MedievalShips.LOGGER.warn("medievalships.json: liquids: unknown status effect \"{}\", ignored", id);
			}
			EFFECTS.put(id, entry);
			return entry;
		}
	}

	/** Forgets the resolved effects (after {@code /ship reload}, a corrected id is looked up again). */
	public static void clearEffectCache() {
		synchronized (EFFECTS) {
			EFFECTS.clear();
		}
	}

	/** Is this mob or player jumping (the space bar of a player, the jump of a mob)? False when it cannot be read. */
	private static boolean jumping(LivingEntity entity) {
		Field f = jumpingField();
		if (f == null) {
			return false;
		}
		try {
			return f.getBoolean(entity);
		} catch (IllegalAccessException | RuntimeException e) {
			return false;
		}
	}

	/** {@code LivingEntity.jumping}, by its name in the running game (named in development, intermediary in production). */
	private static Field jumpingField() {
		if (!jumpingLookedUp) {
			synchronized (NecroFluidContact.class) {
				if (!jumpingLookedUp) {
					try {
						MappingResolver r = FabricLoader.getInstance().getMappingResolver();
						String name = r.mapFieldName("intermediary", "net.minecraft.class_1309", "field_6282", "Z");
						Field f = LivingEntity.class.getDeclaredField(name);
						f.setAccessible(true);
						jumpingField = f;
					} catch (ReflectiveOperationException | RuntimeException e) {
						MedievalShips.LOGGER.warn("Necromantic liquids: the jump key cannot be read, swimming up is disabled", e);
					}
					jumpingLookedUp = true;
				}
			}
		}
		return jumpingField;
	}
}
