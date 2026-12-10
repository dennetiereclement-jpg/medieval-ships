package fr.medievalships.bataille;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.block.ShapeContext;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.damage.DamageTypes;
import net.minecraft.entity.mob.Monster;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.registry.RegistryKey;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.RaycastContext;
import net.minecraft.world.World;

import fr.medievalships.api.BatailleApi;
import fr.medievalships.core.BatailleSettings;
import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.SiegeAnimation;
import fr.medievalships.core.SiegeCarry;
import fr.medievalships.core.SiegeEngine;
import fr.medievalships.core.SiegeHostility;
import fr.medievalships.core.SiegeStock;
import fr.medievalships.core.TentType;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.necro.NecroBlockEntity;
import fr.medievalships.network.SiegeInteractPayload;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;

/**
 * The server side of the interactive siege engines and stocks (1.41.0): their block entity's server ticker
 * ({@link #serverTick}: the state machine, the impact, the pilot's yaw, the stocks' resupply), the players' clicks
 * ({@link #handle}: fire, reload with the carried ammunition, take control, take an ammunition from a stock, lay it down),
 * the impact's damage in combat mode (PvE only, {@link SiegeHostility}) and the API's actions. Everything is decided here,
 * on the server thread: the client only says what was clicked, and every click is checked again (distance, line of sight,
 * state, empty hands).
 */
public final class SiegeEngines {
	/** The players who turn an engine: player -> (world, anchor). */
	private static final Map<UUID, Control> CONTROL = new HashMap<>();

	record Control(RegistryKey<World> world, BlockPos pos) {
	}

	/** Tests: shots fired, impacts, entities hurt, reloads finished since start. */
	public static long shots, impacts, hurt, reloads;

	private SiegeEngines() {
	}

	// ------------------------------------------------------------------ descriptions

	/** The engine description of a type with the config's overrides, or null. */
	@Nullable
	public static SiegeEngine.Spec spec(TentType type) {
		return ConfigManager.server().bataille.withOverrides(BatailleTypes.engine(type));
	}

	private static int ticks(double seconds) {
		return (int) Math.round(seconds * 20.0);
	}

	/** The length of an animation of a type's model (seconds), or NaN when it has not that one. */
	private static double clipLength(TentType type, String name) {
		SiegeAnimation.Clip c = name == null ? null : BatailleTypes.clip(type, name);
		return c == null ? Double.NaN : c.length();
	}

	/** The block entity of an engine or stock at an anchor, or null. */
	@Nullable
	public static NecroBlockEntity at(ServerWorld world, BlockPos pos) {
		return world.isPosLoaded(pos) && world.getBlockEntity(pos) instanceof NecroBlockEntity be && be.tentType() != null ? be : null;
	}

	// ------------------------------------------------------------------ poses

	/** Sets the pose held for a state (no animation playing): loaded, unloaded, or rest. */
	static void holdPose(ServerWorld world, NecroBlockEntity be, SiegeEngine.Spec spec, SiegeEngine.State state) {
		TentType type = be.tentType();
		String pose = switch (state) {
			case CHARGE -> spec.loadedAtRest() ? null : spec.loadedPose();
			case DECHARGE, ENDOMMAGE, CONSTRUCTION -> spec.unloadedPose();
			default -> null;
		};
		double len = clipLength(type, pose);
		if (pose == null || Double.isNaN(len)) {
			be.setAnimationQuietly(null, 0);
		} else {
			// started long enough ago for its last pose to be held at once (and its events not played)
			be.setAnimationQuietly(pose, world.getTime() - ticks(len) - 60);
		}
	}

	/** Puts an engine in a state at once (a command, an event, a new engine), with its pose; saved and sent. */
	public static void setState(ServerWorld world, NecroBlockEntity be, SiegeEngine.Spec spec, SiegeEngine.State state) {
		SiegeEngine.Machine m = be.engine();
		if (m == null) {
			m = new SiegeEngine.Machine();
			be.setEngine(m);
		}
		m.set(state, world.getTime());
		holdPose(world, be, spec, state);
		if (!m.canTurn()) {
			release(world, be, null);
		}
		be.siegeChanged(world);
	}

	/** A new engine (or one placed before 1.41.0): its initial state (the config's, loaded by default). */
	private static void init(ServerWorld world, NecroBlockEntity be, SiegeEngine.Spec spec) {
		SiegeEngine.Machine m = new SiegeEngine.Machine(ConfigManager.server().bataille.initialState());
		m.start = world.getTime();
		be.setEngine(m);
		if (be.animation() == null) {
			// (an animation an admin already started, /bataille anim, is left as it is)
			holdPose(world, be, spec, m.state);
		}
	}

	/** A new stock: one counter per zone, the config's mode. */
	private static List<SiegeStock.Counter> newCounters(List<SiegeStock.Zone> zones, long now) {
		BatailleSettings s = ConfigManager.server().bataille;
		List<SiegeStock.Counter> out = new ArrayList<>();
		for (SiegeStock.Zone z : zones) {
			SiegeStock.Counter c = new SiegeStock.Counter(s.initialStockMode(), SiegeStock.capacity(z, s.stockLimitedCount), s.stockResupply,
					s.stockResupplySeconds * 20);
			c.last = now;
			out.add(c);
		}
		return out;
	}

	/** The counters of a stock, created when missing (or when its zones changed). */
	public static List<SiegeStock.Counter> counters(ServerWorld world, NecroBlockEntity be) {
		List<SiegeStock.Zone> zones = BatailleTypes.stocks(be.tentType());
		List<SiegeStock.Counter> c = be.stocks();
		if (c == null || c.size() != zones.size()) {
			c = newCounters(zones, world.getTime());
			be.setStocks(c);
			be.siegeChanged(world);
		}
		return c;
	}

	// ------------------------------------------------------------------ the server ticker

	/** The block entity ticker of an engine or a stock (server only, {@code NecroBlock#getTicker}). */
	public static void serverTick(World w, BlockPos pos, BlockState state, NecroBlockEntity be) {
		// 1.49.0 (équipe O3): timed for the server bench (fr.medievalships.core.ServerPerf)
		long perf0 = System.nanoTime();
		serverTickTimed149(w, pos, state, be);
		fr.medievalships.core.ServerPerf.time(fr.medievalships.core.ServerPerf.SIEGE, perf0);
	}

	private static void serverTickTimed149(World w, BlockPos pos, BlockState state, NecroBlockEntity be) {
		if (!(w instanceof ServerWorld world)) {
			return;
		}
		TentType type = be.tentType();
		if (type == null) {
			return;
		}
		boolean dirty = false;
		long now = world.getTime();
		SiegeEngine.Spec spec = spec(type);
		if (spec != null) {
			if (be.engine() == null) {
				init(world, be, spec);
				dirty = true;
			}
			SiegeEngine.Machine m = be.engine();
			SiegeEngine.Step step = m.tick(now);
			switch (step) {
				case IMPACT -> impact(world, be, spec);
				case FIRED -> {
					// the firing animation is a "hold" one: its last pose is the unloaded pose; else the unloaded pose itself
					if (be.animation() == null || !be.animation().equals(spec.fire())) {
						holdPose(world, be, spec, SiegeEngine.State.DECHARGE);
					}
				}
				case RELOADED -> {
					holdPose(world, be, spec, SiegeEngine.State.CHARGE);
					reloads++;
					BatailleApi.RECHARGEMENT.invoker().onReload(world, pos, null, true);
				}
				default -> {
				}
			}
			dirty |= step != SiegeEngine.Step.NONE;
			if (m.state == SiegeEngine.State.RECHARGEMENT) {
				dirty |= followReloadSequence(world, be, spec, m, now);
			}
			dirty |= pilotTick(world, be, spec, m);
		}
		List<SiegeStock.Zone> zones = BatailleTypes.stocks(type);
		if (!zones.isEmpty()) {
			List<SiegeStock.Counter> c = be.stocks();
			if (c == null || c.size() != zones.size()) {
				be.setStocks(newCounters(zones, now));
				dirty = true;
			} else {
				for (SiegeStock.Counter counter : c) {
					dirty |= counter.tick(now);
				}
			}
		}
		if (dirty) {
			be.siegeChanged(world);
		}
	}

	/** A reload of several animations (the ballista's old {@code rechargement} then {@code tension}): the next one in time. */
	private static boolean followReloadSequence(ServerWorld world, NecroBlockEntity be, SiegeEngine.Spec spec, SiegeEngine.Machine m, long now) {
		TentType type = be.tentType();
		List<String> seq = SiegeEngine.reloadSequence(spec, n -> BatailleTypes.clip(type, n) != null);
		if (seq.size() < 2) {
			return false;
		}
		long offset = 0;
		for (int i = 0; i < seq.size(); i++) {
			long len = ticks(clipLength(type, seq.get(i)));
			if (now - m.start < offset + len || i == seq.size() - 1) {
				String want = seq.get(i);
				if (!want.equals(be.animation()) || be.animationStart() != m.start + offset) {
					be.setAnimationQuietly(want, m.start + offset);
					return true;
				}
				return false;
			}
			offset += len;
		}
		return false;
	}

	// ------------------------------------------------------------------ control (yaw)

	private static boolean pilotTick(ServerWorld world, NecroBlockEntity be, SiegeEngine.Spec spec, SiegeEngine.Machine m) {
		String pilot = be.pilot();
		if (pilot == null) {
			return false;
		}
		ServerPlayerEntity p = player(world, pilot);
		Control c = p == null ? null : CONTROL.get(p.getUuid());
		if (p == null || c == null || !c.pos().equals(be.getPos()) || c.world() != world.getRegistryKey() || !p.isAlive() || p.isRemoved() || p.isSpectator()
				|| p.getEntityWorld() != world || tooFar(p, be)) {
			release(world, be, p);
			return true;
		}
		if (!m.canTurn()) {
			return false;
		}
		float target = SiegeEngine.targetYaw(p.getYaw(), be.quarter(), spec.yawLimit());
		float next = SiegeEngine.stepYaw(m.yaw, target, spec.turnSpeed(), 0.05);
		if (next != m.yaw) {
			m.yaw = next;
			return true;
		}
		return false;
	}

	@Nullable
	private static ServerPlayerEntity player(ServerWorld world, String uuid) {
		try {
			return world.getServer().getPlayerManager().getPlayer(UUID.fromString(uuid));
		} catch (IllegalArgumentException e) {
			return null;
		}
	}

	private static boolean tooFar(PlayerEntity p, NecroBlockEntity be) {
		double far = ConfigManager.server().bataille.controlDistance;
		Box extent = TentCollisions.worldExtent(be.tentType(), be.getPos(), be.quarter());
		return extent.squaredMagnitude(new Vec3d(p.getX(), p.getY() + 0.5, p.getZ())) > far * far;
	}

	/** The engine a player turns, or null. */
	@Nullable
	public static BlockPos controlled(PlayerEntity player) {
		Control c = CONTROL.get(player.getUuid());
		return c == null ? null : c.pos();
	}

	/** Lets go of an engine (its pilot told, when given). */
	static void release(ServerWorld world, NecroBlockEntity be, @Nullable ServerPlayerEntity pilot) {
		String uuid = be.pilot();
		if (uuid == null) {
			return;
		}
		be.setPilot(null);
		try {
			CONTROL.remove(UUID.fromString(uuid));
		} catch (IllegalArgumentException e) {
			// not a uuid
		}
		if (pilot != null) {
			pilot.sendMessage(Text.literal("Vous lâchez l'engin.").formatted(Formatting.GRAY), true);
		}
		be.siegeChanged(world);
	}

	/** A player lets go of whatever engine he turns (death, disconnection, another world). */
	static void releasePlayer(ServerPlayerEntity player) {
		Control c = CONTROL.remove(player.getUuid());
		if (c == null) {
			return;
		}
		ServerWorld world = player.getEntityWorld().getServer().getWorld(c.world());
		NecroBlockEntity be = world == null ? null : at(world, c.pos());
		if (be != null && player.getUuidAsString().equals(be.pilot())) {
			be.setPilot(null);
			be.siegeChanged(world);
		}
	}

	private static void take(ServerWorld world, NecroBlockEntity be, SiegeEngine.Spec spec, ServerPlayerEntity player) {
		releasePlayer(player); // one engine at a time
		be.setPilot(player.getUuidAsString());
		CONTROL.put(player.getUuid(), new Control(world.getRegistryKey(), be.getPos().toImmutable()));
		player.sendMessage(Text.literal(String.format(java.util.Locale.FRANCE, "Vous manœuvrez l'engin (±%.0f°) : regardez où viser, clic droit pour tirer, "
				+ "Maj + clic droit ou Échap pour le lâcher.", spec.yawLimit())).formatted(Formatting.GOLD), true);
		be.siegeChanged(world);
	}

	// ------------------------------------------------------------------ firing, impact, reload

	/** Fires the engine at {@code pos}; null when fired, else why not (French). */
	@Nullable
	public static String fire(ServerWorld world, BlockPos pos, @Nullable ServerPlayerEntity shooter) {
		NecroBlockEntity be = at(world, pos);
		SiegeEngine.Spec spec = be == null ? null : spec(be.tentType());
		if (spec == null) {
			return "Ce n'est pas un engin de siège.";
		}
		if (be.engine() == null) {
			init(world, be, spec);
		}
		return fire(world, be, spec, shooter);
	}

	private static String fire(ServerWorld world, NecroBlockEntity be, SiegeEngine.Spec spec, @Nullable ServerPlayerEntity shooter) {
		SiegeEngine.Machine m = be.engine();
		String problem = m.fireProblem();
		if (problem != null) {
			return problem;
		}
		TentType type = be.tentType();
		double len = clipLength(type, spec.fire());
		boolean animated = !Double.isNaN(len) && len > 0;
		if (!animated) {
			len = SiegeEngine.defaultFireSeconds(spec);
		}
		double impact = SiegeEngine.impactTime(BatailleTypes.anims(type).get(spec.fire()));
		if (Double.isNaN(impact)) {
			impact = Math.min(len, SiegeEngine.defaultImpactSeconds(spec));
		}
		long now = world.getTime();
		m.fire(now, ticks(len), ticks(impact));
		be.shooter = shooter == null ? null : shooter.getUuid();
		be.setAnimationQuietly(animated ? spec.fire() : null, now);
		be.siegeChanged(world);
		shots++;
		BatailleApi.TIR.invoker().onFire(world, be.getPos(), shooter, spec.kind());
		return null;
	}

	/** The impact point of an engine (world), with its facing and yaw. */
	public static Vec3d impactPoint(NecroBlockEntity be, SiegeEngine.Spec spec) {
		double[] local = BatailleTypes.bone(be.tentType(), spec.impact());
		if (local == null) {
			local = SiegeEngine.defaultImpactPoint(spec);
		}
		return world(be, local);
	}

	/** Where the ammunition leaves the engine (world): its bone's pivot, or a point above the front. */
	public static Vec3d muzzle(NecroBlockEntity be, SiegeEngine.Spec spec) {
		double[] local = BatailleTypes.bone(be.tentType(), spec.ammoBone());
		if (local == null) {
			local = new double[] {0, 1.4, 1.0};
		}
		return world(be, local);
	}

	private static Vec3d world(NecroBlockEntity be, double[] local) {
		double[] w = SiegeEngine.toWorld(local[0], local[1], local[2], be.quarter(), be.engineYaw());
		BlockPos p = be.getPos();
		return new Vec3d(p.getX() + 0.5 + w[0], p.getY() + w[1], p.getZ() + 0.5 + w[2]);
	}

	/** The projectile lands: the damage in combat mode (PvE only), the callbacks. Never a block changed, never an entity made. */
	private static void impact(ServerWorld world, NecroBlockEntity be, SiegeEngine.Spec spec) {
		impacts++;
		BatailleSettings s = ConfigManager.server().bataille;
		ServerPlayerEntity shooter = be.shooter == null ? null : world.getServer().getPlayerManager().getPlayer(be.shooter);
		Vec3d point = impactPoint(be, spec);
		List<Entity> hit = new ArrayList<>();
		if (s.combat()) {
			if (spec.kind() == SiegeEngine.Kind.TREBUCHET) {
				double r = s.trebuchetRadius;
				Box area = new Box(point.x - r, point.y - 2, point.z - r, point.x + r, point.y + r + 2, point.z + r);
				for (Entity e : world.getOtherEntities(null, area, e -> hostile(world, shooter, e))) {
					double dx = e.getX() - point.x, dz = e.getZ() - point.z;
					double d = Math.sqrt(dx * dx + dz * dz);
					if (d > r + e.getWidth() / 2) {
						continue;
					}
					float amount = (float) (s.trebuchetDamage * (r <= 0 ? 1 : 1.0 - 0.5 * Math.min(1, d / Math.max(0.01, r))));
					DamageSource src = world.getDamageSources().create(DamageTypes.FALLING_BLOCK, shooter);
					if (e.damage(world, src, amount)) {
						hit.add(e);
					}
				}
			} else {
				Vec3d from = muzzle(be, spec);
				Vec3d to = point;
				BlockHitResult wall = world.raycast(new RaycastContext(from, to, RaycastContext.ShapeType.COLLIDER, RaycastContext.FluidHandling.NONE,
						ShapeContext.absent()));
				if (wall != null && wall.getType() == HitResult.Type.BLOCK && !(world.getBlockState(wall.getBlockPos()).getBlock() instanceof TentBlock)) {
					to = wall.getPos();
				}
				Entity first = firstAlong(world, shooter, from, to);
				if (first != null) {
					DamageSource src = world.getDamageSources().create(DamageTypes.THROWN, shooter, shooter);
					if (first.damage(world, src, (float) s.balisteDamage)) {
						hit.add(first);
					}
				}
			}
			hurt += hit.size();
		}
		BatailleApi.IMPACT.invoker().onImpact(world, be.getPos(), point, shooter, hit);
	}

	/** The first valid target along a segment (its box grown a little), or null. */
	@Nullable
	private static Entity firstAlong(ServerWorld world, @Nullable ServerPlayerEntity shooter, Vec3d from, Vec3d to) {
		Box sweep = new Box(from, to).expand(1.0);
		Entity best = null;
		double bestD = Double.MAX_VALUE;
		for (Entity e : world.getOtherEntities(null, sweep, e -> hostile(world, shooter, e))) {
			var hitAt = e.getBoundingBox().expand(0.3).raycast(from, to);
			if (hitAt.isPresent()) {
				double d = hitAt.get().squaredDistanceTo(from);
				if (d < bestD) {
					bestD = d;
					best = e;
				}
			}
		}
		return best;
	}

	/** May the shot of {@code shooter} hurt this entity (combat mode: PvE enemies only)? */
	public static boolean hostile(ServerWorld world, @Nullable ServerPlayerEntity shooter, Entity e) {
		if (!(e instanceof LivingEntity living)) {
			return false;
		}
		BatailleSettings s = ConfigManager.server().bataille;
		String shooterTeam = shooter == null || shooter.getScoreboardTeam() == null ? null : shooter.getScoreboardTeam().getName();
		String team = e.getScoreboardTeam() == null ? null : e.getScoreboardTeam().getName();
		Boolean verdict = e instanceof PlayerEntity ? null : BatailleApi.verdict(world, shooter, e);
		return SiegeHostility.hurts(new SiegeHostility.Target(e instanceof PlayerEntity, true, living.isAlive() && !living.isRemoved(), e instanceof Monster,
				e.getCommandTags(), team, verdict), shooterTeam, s.enemyTag, s.enemyTeam);
	}

	/** Reloads an engine with the ammunition a player carries; null when started, else why not. */
	@Nullable
	static String reload(ServerWorld world, NecroBlockEntity be, SiegeEngine.Spec spec, @Nullable ServerPlayerEntity player) {
		SiegeEngine.Machine m = be.engine();
		TentType type = be.tentType();
		List<String> seq = SiegeEngine.reloadSequence(spec, n -> BatailleTypes.clip(type, n) != null);
		double len = 0;
		for (String n : seq) {
			len += clipLength(type, n);
		}
		if (seq.isEmpty() || !(len > 0)) {
			len = SiegeEngine.defaultReloadSeconds(spec);
		}
		long now = world.getTime();
		if (player != null) {
			SiegeCarry.Load load = SiegeCarrying.carried(player);
			String problem = m.reloadProblem(spec, load == null ? null : load.ammo());
			if (problem != null) {
				return problem;
			}
			SiegeCarry.Result r = SiegeCarry.load(SiegeCarrying.arms(player), m, spec, now, ticks(len));
			if (r != SiegeCarry.Result.OK) {
				return "Impossible de recharger cet engin maintenant.";
			}
			SiegeCarrying.operate(player, now + ticks(len));
		} else if (!m.reload(now, ticks(len))) {
			return m.state == SiegeEngine.State.CHARGE ? "Cet engin est déjà chargé." : "Cet engin ne peut pas être rechargé maintenant.";
		}
		be.setAnimationQuietly(seq.isEmpty() ? null : seq.get(0), now);
		release(world, be, null);
		be.siegeChanged(world);
		BatailleApi.RECHARGEMENT.invoker().onReload(world, be.getPos(), player, false);
		return null;
	}

	/** The API's reload without ammunition (a script's resupply); null when started. */
	@Nullable
	public static String reloadFree(ServerWorld world, BlockPos pos) {
		NecroBlockEntity be = at(world, pos);
		SiegeEngine.Spec spec = be == null ? null : spec(be.tentType());
		if (spec == null) {
			return "Ce n'est pas un engin de siège.";
		}
		if (be.engine() == null) {
			init(world, be, spec);
		}
		return reload(world, be, spec, null);
	}

	/** Gives a player an ammunition (null: empties his arms, nothing dropped); false when he already carries one. */
	public static boolean give(ServerPlayerEntity player, @Nullable SiegeEngine.Ammo ammo) {
		if (ammo == null) {
			SiegeCarrying.setCarried(player, null);
			return true;
		}
		if (SiegeCarrying.carrying(player)) {
			return false;
		}
		SiegeCarrying.setCarried(player, new SiegeCarry.Load(ammo, null));
		return true;
	}

	// ------------------------------------------------------------------ the players' clicks

	/** Tests: the last action bar message each player got from the siege. */
	public static final Map<UUID, String> LAST_TOLD = new java.util.concurrent.ConcurrentHashMap<>();

	private static void tell(ServerPlayerEntity player, String msg, Formatting color) {
		LAST_TOLD.put(player.getUuid(), msg);
		player.sendMessage(Text.literal(msg).formatted(color), true);
	}

	/** A click the client picked on an engine, a stock or the ground (server thread): everything checked again. */
	public static void handle(SiegeInteractPayload p, ServerPlayerEntity player) {
		if (!(player.getEntityWorld() instanceof ServerWorld world) || !player.isAlive() || player.isSpectator()) {
			return;
		}
		if (!ConfigManager.server().bataille.siegeInteract) {
			return;
		}
		int action = p.action();
		if (action == SiegeInteractPayload.DROP) {
			if (!SiegeCarrying.carrying(player)) {
				return;
			}
			Vec3d at = new Vec3d(p.x(), p.y(), p.z());
			if (at.squaredDistanceTo(player.getEyePos()) > 8 * 8) {
				at = null;
			}
			SiegeCarrying.drop(player, at, "depose");
			return;
		}
		if (action == SiegeInteractPayload.RELEASE) {
			releasePlayer(player);
			return;
		}
		NecroBlockEntity be = at(world, p.anchor());
		if (be == null) {
			return;
		}
		TentType type = be.tentType();
		SiegeEngine.Spec spec = spec(type);
		boolean pilot = player.getUuidAsString().equals(be.pilot());
		if (!pilot && !reachable(world, player, be, new Vec3d(p.x(), p.y(), p.z()))) {
			return;
		}
		boolean sneak = action == SiegeInteractPayload.SNEAK_USE;
		if (spec != null && p.zone() < 0) {
			if (be.engine() == null) {
				init(world, be, spec);
			}
			engineClick(world, be, spec, player, sneak, pilot);
			return;
		}
		List<SiegeStock.Zone> zones = BatailleTypes.stocks(type);
		if (!sneak && p.zone() >= 0 && p.zone() < zones.size()) {
			stockClick(world, be, zones, p.zone(), player);
		}
	}

	private static void engineClick(ServerWorld world, NecroBlockEntity be, SiegeEngine.Spec spec, ServerPlayerEntity player, boolean sneak, boolean pilot) {
		SiegeEngine.Machine m = be.engine();
		boolean carrying = SiegeCarrying.carrying(player);
		boolean emptyHand = player.getMainHandStack().isEmpty();
		if (sneak) {
			if (pilot) {
				release(world, be, player);
			} else if (carrying) {
				tell(player, "Vous avez les bras chargés : déposez d'abord la munition (Maj + clic droit au sol).", Formatting.YELLOW);
			} else if (be.pilot() != null) {
				ServerPlayerEntity other = player(world, be.pilot());
				tell(player, "Cet engin est déjà manœuvré" + (other == null ? "." : " par " + other.getName().getString() + "."), Formatting.YELLOW);
			} else if (!emptyHand) {
				tell(player, "Il faut avoir les mains libres pour manœuvrer l'engin.", Formatting.YELLOW);
			} else if (m.state.decorative()) {
				tell(player, m.fireProblem(), Formatting.YELLOW);
			} else {
				take(world, be, spec, player);
			}
			return;
		}
		if (carrying) {
			String problem = reload(world, be, spec, player);
			if (problem != null) {
				tell(player, problem, Formatting.YELLOW);
			}
			return;
		}
		if (be.pilot() != null && !pilot) {
			ServerPlayerEntity other = player(world, be.pilot());
			tell(player, "Cet engin est manœuvré" + (other == null ? "." : " par " + other.getName().getString() + "."), Formatting.YELLOW);
			return;
		}
		if (!emptyHand && !pilot) {
			return;
		}
		String problem = fire(world, be, spec, player);
		if (problem != null) {
			if (m.state != SiegeEngine.State.TIR) {
				tell(player, problem, Formatting.GRAY);
			}
		}
	}

	private static void stockClick(ServerWorld world, NecroBlockEntity be, List<SiegeStock.Zone> zones, int zone, ServerPlayerEntity player) {
		if (SiegeCarrying.carrying(player)) {
			tell(player, "Vous portez déjà une munition.", Formatting.YELLOW);
			return;
		}
		if (!player.getMainHandStack().isEmpty()) {
			tell(player, "Il faut avoir les mains libres pour porter une munition.", Formatting.YELLOW);
			return;
		}
		List<SiegeStock.Counter> counters = counters(world, be);
		SiegeStock.Zone z = zones.get(zone);
		SiegeCarry.Source source = new SiegeCarry.Source(world.getRegistryKey().getValue().toString(), be.getPos().asLong());
		SiegeCarry.Result r = SiegeCarry.take(SiegeCarrying.arms(player), counters.get(zone), z.ammo(), source, world.getTime());
		if (r == SiegeCarry.Result.EMPTY_STOCK) {
			tell(player, "Ce stock est vide.", Formatting.YELLOW);
			return;
		}
		if (r != SiegeCarry.Result.OK) {
			return;
		}
		be.siegeChanged(world);
		tell(player, "Vous portez " + SiegeEngine.article(z.ammo()) + " : clic droit sur l'engin pour le recharger, Maj + clic droit au sol pour la poser.",
				Formatting.GRAY);
		BatailleApi.MUNITION_PRISE.invoker().onTaken(world, player, z.ammo(), be.getPos());
	}

	/**
	 * Is the clicked point within the player's reach of a part of the object, with nothing solid between his eyes and it?
	 * (The client picked it; a cheating client gets nothing.)
	 */
	private static boolean reachable(ServerWorld world, ServerPlayerEntity player, NecroBlockEntity be, Vec3d hit) {
		Box extent = TentCollisions.worldExtent(be.tentType(), be.getPos(), be.quarter()).expand(1.0);
		if (!extent.contains(hit)) {
			return false;
		}
		Vec3d eye = player.getEyePos();
		double reach = Math.max(player.getBlockInteractionRange(), player.getEntityInteractionRange()) + 1.5;
		if (eye.squaredDistanceTo(hit) > reach * reach) {
			return false;
		}
		BlockHitResult r = world.raycast(new RaycastContext(eye, hit, RaycastContext.ShapeType.COLLIDER, RaycastContext.FluidHandling.NONE, player));
		if (r == null || r.getType() != HitResult.Type.BLOCK) {
			return true;
		}
		BlockPos b = r.getBlockPos();
		return world.getBlockState(b).getBlock() instanceof TentBlock || r.getPos().squaredDistanceTo(hit) < 0.6 * 0.6;
	}
}
