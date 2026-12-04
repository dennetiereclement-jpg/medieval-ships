package fr.medievalships.bataille;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.entity.Entity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.world.World;

import fr.medievalships.api.TentesApi;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TenteSpec;
import fr.medievalships.core.TenteTypes;
import fr.medievalships.core.TentesSettings;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;

/**
 * The war tents' beds (1.41.0): lying down (a right click on a bed, checked on the server), the healing of a lying player
 * out of combat, the switch of that healing (config {@code bedHealing}, overridden for a while by the API or
 * {@code /bataille tentes soins}).
 *
 * <p>Out of combat: no damage taken nor dealt (any damage through the vanilla path, players and mobs alike) for
 * {@code bedCombatCooldownSeconds}. Then {@code bedHealPerSecond} health points every second, up to the maximum. Damage
 * taken while lying gets the player up.
 */
public final class TentBeds {
	/** What a lie-down request came to. */
	public enum Result {
		LYING, OCCUPIED, ALREADY_RIDING, TOO_FAR, NO_BED, NOT_ALLOWED
	}

	/** The server accepts a bed at most this far from the player's eyes to the bed's centre (blocks). */
	public static final double REACH = 5.0;
	/** The last game tick (server ticks) each player took or dealt damage. */
	private static final Map<UUID, Integer> LAST_COMBAT = new HashMap<>();
	/** The override of the config's switch (null: the config decides). */
	@Nullable
	private static volatile Boolean override;
	/** Health points given by the beds since start-up (tests). */
	public static volatile double healed;

	private TentBeds() {
	}

	// ------------------------------------------------------------------ the switch

	public static void setOverride(boolean on) {
		override = on;
	}

	public static void clearOverride() {
		override = null;
	}

	/** Do the beds heal now? */
	public static boolean healingActive() {
		Boolean o = override;
		return o != null ? o : ConfigManager.server().tentes.bedHealing;
	}

	/** The override, or null when the config decides. */
	@Nullable
	public static Boolean override() {
		return override;
	}

	// ------------------------------------------------------------------ combat

	/** Counts as a fight for this player now. */
	public static void markCombat(PlayerEntity player) {
		if (player instanceof ServerPlayerEntity sp && sp.getEntityWorld() instanceof ServerWorld w) {
			LAST_COMBAT.put(sp.getUuid(), w.getServer().getTicks());
		}
	}

	/** Ticks since this player last took or dealt damage (a large number when never). */
	public static int ticksSinceCombat(ServerPlayerEntity player, MinecraftServer server) {
		Integer t = LAST_COMBAT.get(player.getUuid());
		int now = server.getTicks();
		return t == null || t > now ? Integer.MAX_VALUE : now - t;
	}

	/** Is this player out of combat (for the beds)? */
	public static boolean outOfCombat(ServerPlayerEntity player, MinecraftServer server) {
		return ticksSinceCombat(player, server) >= ConfigManager.server().tentes.bedCombatCooldownSeconds * 20;
	}

	/** Damage happened (the vanilla path): the victim and the attacker, if players, are in combat; a lying victim gets up. */
	static void onDamage(Entity victim, @Nullable Entity attacker) {
		if (victim instanceof ServerPlayerEntity p) {
			markCombat(p);
			if (isLying(p)) {
				standUp(p);
			}
		}
		if (attacker instanceof ServerPlayerEntity a) {
			markCombat(a);
		}
	}

	static void forget(ServerPlayerEntity player) {
		LAST_COMBAT.remove(player.getUuid());
	}

	// ------------------------------------------------------------------ lying

	/** Is this player lying in a tent's bed? */
	public static boolean isLying(PlayerEntity player) {
		return player != null && player.getVehicle() instanceof TentBedEntity;
	}

	/** Gets a lying player up, beside the bed. */
	public static void standUp(ServerPlayerEntity player) {
		if (player.getVehicle() instanceof TentBedEntity bed) {
			player.stopRiding();
			bed.discard();
		}
	}

	/** A right click on a bed (server thread): lies down, or tells why not. */
	static void use(ServerPlayerEntity player, BlockPos anchor, int index) {
		Result r = lie(player, anchor, index);
		switch (r) {
			case OCCUPIED -> player.sendMessage(Text.literal("Ce lit est déjà occupé.").formatted(Formatting.YELLOW), true);
			case LYING -> player.sendMessage(Text.literal(status(player)).formatted(Formatting.GRAY), true);
			default -> {
			}
		}
	}

	/** What the action bar says to a player who lies down (French). */
	static String status(ServerPlayerEntity player) {
		if (!healingActive()) {
			return "Vous vous allongez. Les soins des lits sont suspendus pour le moment. (Maj pour se lever)";
		}
		MinecraftServer server = player.getEntityWorld() instanceof ServerWorld w ? w.getServer() : null;
		if (server != null && !outOfCombat(player, server)) {
			return "Vous vous allongez. Trop tôt après le combat : la récupération commencera bientôt. (Maj pour se lever)";
		}
		return "Vous vous allongez et récupérez peu à peu. (Maj pour se lever)";
	}

	/**
	 * Lays {@code player} in the bed {@code index} of the tent anchored at {@code anchor}, after checking everything: alive,
	 * not a spectator, not riding; the anchor loaded and still a war tent with that bed; the bed within {@link #REACH} of the
	 * eyes; nobody in it.
	 */
	public static Result lie(Entity player, BlockPos anchor, int index) {
		if (!(player.getEntityWorld() instanceof ServerWorld world) || !player.isAlive() || player.isRemoved() || player.isSpectator()) {
			return Result.NOT_ALLOWED;
		}
		if (player.hasVehicle() || player.hasPassengers()) {
			return Result.ALREADY_RIDING;
		}
		if (anchor == null || !world.isPosLoaded(anchor)) {
			return Result.NO_BED;
		}
		BlockState state = world.getBlockState(anchor);
		if (!(state.getBlock() instanceof TentBlock block) || !TenteTypes.contains(block.tentType())) {
			return Result.NO_BED;
		}
		TentType type = block.tentType();
		int quarter = TentBlock.quarter(state);
		List<TenteSpec.Bed> beds = TenteTypes.spec(type).beds(quarter);
		if (index < 0 || index >= beds.size()) {
			return Result.NO_BED;
		}
		TenteSpec.Bed b = beds.get(index);
		double bx = anchor.getX() + 0.5 + b.x(), by = anchor.getY() + b.y(), bz = anchor.getZ() + 0.5 + b.z();
		if (player.getEyePos().squaredDistanceTo(bx, by, bz) > REACH * REACH) {
			return Result.TOO_FAR;
		}
		TentBedEntity existing = find(world, anchor, index);
		if (existing != null) {
			if (existing.hasPassengers()) {
				return Result.OCCUPIED;
			}
			existing.discard();
		}
		TentBedEntity bed = TentBedEntity.create(world, anchor, type, quarter, index);
		if (!world.spawnEntity(bed)) {
			return Result.NO_BED;
		}
		if (!player.startRiding(bed, true, true)) {
			bed.discard();
			return Result.NOT_ALLOWED;
		}
		if (player instanceof ServerPlayerEntity sp) {
			TentesApi.BED_USED.invoker().onBedUsed(sp, world, anchor, type, index);
		}
		return Result.LYING;
	}

	/** The bed entity of a tent's bed, if somebody lies there. */
	@Nullable
	public static TentBedEntity find(World world, BlockPos anchor, int index) {
		BlockState state = world.getBlockState(anchor);
		if (!(state.getBlock() instanceof TentBlock block) || !TenteTypes.contains(block.tentType())) {
			return null;
		}
		Box area = TentCollisions.worldExtent(block.tentType(), anchor, TentBlock.quarter(state)).expand(2.0);
		TentBedEntity best = null;
		for (TentBedEntity e : world.getEntitiesByClass(TentBedEntity.class, area, e -> e.isBed(anchor, index))) {
			if (best == null || e.hasPassengers()) {
				best = e;
			}
		}
		return best;
	}

	// ------------------------------------------------------------------ healing

	/** Server tick: every second, the lying players out of combat heal. */
	static void tick(MinecraftServer server) {
		if (server.getTicks() % 20 != 0) {
			return;
		}
		if (LAST_COMBAT.size() > 512) {
			int now = server.getTicks();
			LAST_COMBAT.values().removeIf(t -> t > now || now - t > TentesSettings.MAX_COMBAT_COOLDOWN * 20);
		}
		if (!healingActive()) {
			return;
		}
		double amount = ConfigManager.server().tentes.bedHealPerSecond;
		if (amount <= 0) {
			return;
		}
		for (ServerPlayerEntity p : server.getPlayerManager().getPlayerList()) {
			if (!isLying(p) || !p.isAlive() || p.getHealth() >= p.getMaxHealth() || !outOfCombat(p, server)) {
				continue;
			}
			float before = p.getHealth();
			p.heal((float) amount);
			healed += p.getHealth() - before;
		}
	}
}
