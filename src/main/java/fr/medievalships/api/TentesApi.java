package fr.medievalships.api;

import java.util.ArrayList;
import java.util.List;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.event.Event;
import net.fabricmc.fabric.api.event.EventFactory;

import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.ActionResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.bataille.TentBeds;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TenteSpec;
import fr.medievalships.core.TenteTypes;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;

/**
 * The Java API of the functional war tents (1.41.0, {@link TenteTypes}), for the mods of a server (wave events, factions,
 * repair system). Server side. Kept apart from {@code BatailleApi} (the siege engines' and battle events' API) on purpose:
 * {@code BatailleApi} may simply forward to these methods.
 *
 * <ul>
 * <li>the beds' healing: {@link #setBedHealing} (e.g. off while a wave event runs), {@link #bedHealingActive},
 * {@link #resetBedHealing}; {@link #markInCombat} for damage that does not go through the vanilla damage path;</li>
 * <li>callbacks: {@link #BED_USED} (a player lay down), {@link #ANVIL_USED} (a forge tent's anvil clicked: return something
 * else than PASS to replace the configured command, e.g. open your repair screen);</li>
 * <li>queries: {@link #npcSpots} (where to put the NPCs), {@link #isLying}, {@link #standUp};</li>
 * <li>the tents' states: {@link #stateOf}, {@link #inState} — what a generic {@code /bataille etat <pos> <état>} needs to
 * swap a tent for the same one in another state (same type and variant, same footprint), keeping its position and facing.</li>
 * </ul>
 */
public final class TentesApi {
	private TentesApi() {
	}

	// ------------------------------------------------------------------ callbacks

	/** Fired on the server after a player lay down in a tent's bed. */
	@FunctionalInterface
	public interface BedUsed {
		/**
		 * @param player the player now lying
		 * @param world  the tent's world
		 * @param anchor the tent's anchor block
		 * @param type   the tent
		 * @param bed    the bed's index in the descriptor's {@code "beds"}
		 */
		void onBedUsed(ServerPlayerEntity player, ServerWorld world, BlockPos anchor, TentType type, int bed);
	}

	/** Fired on the server when a player right-clicks a forge tent's anvil (at most twice a second per player). */
	@FunctionalInterface
	public interface AnvilUse {
		/**
		 * @return PASS to let the mod run {@code "anvilCommand"} of the config (or show its message), anything else to cancel it
		 */
		ActionResult onAnvilUse(ServerPlayerEntity player, ServerWorld world, BlockPos anchor, TentType type);
	}

	public static final Event<BedUsed> BED_USED = EventFactory.createArrayBacked(BedUsed.class, listeners -> (player, world, anchor, type, bed) -> {
		for (BedUsed l : listeners) {
			l.onBedUsed(player, world, anchor, type, bed);
		}
	});

	public static final Event<AnvilUse> ANVIL_USED = EventFactory.createArrayBacked(AnvilUse.class, listeners -> (player, world, anchor, type) -> {
		for (AnvilUse l : listeners) {
			ActionResult r = l.onAnvilUse(player, world, anchor, type);
			if (r != ActionResult.PASS) {
				return r;
			}
		}
		return ActionResult.PASS;
	});

	// ------------------------------------------------------------------ the beds' healing

	/**
	 * Switches the beds' healing on or off for the whole server until {@link #resetBedHealing} or a restart (the config's
	 * {@code bedHealing} then applies again). Off while a battle event runs, for instance.
	 */
	public static void setBedHealing(boolean on) {
		TentBeds.setOverride(on);
	}

	/** Back to the config's {@code bedHealing}. */
	public static void resetBedHealing() {
		TentBeds.clearOverride();
	}

	/** Do the beds heal now (the config's switch, or the override of the API / command)? */
	public static boolean bedHealingActive() {
		return TentBeds.healingActive();
	}

	/** Counts as a fight for this player now: no bed healing for {@code bedCombatCooldownSeconds}. */
	public static void markInCombat(PlayerEntity player) {
		TentBeds.markCombat(player);
	}

	/** Is this player lying in a tent's bed? */
	public static boolean isLying(PlayerEntity player) {
		return TentBeds.isLying(player);
	}

	/** Gets a lying player up (nothing for one who is not lying). */
	public static void standUp(ServerPlayerEntity player) {
		TentBeds.standUp(player);
	}

	// ------------------------------------------------------------------ queries

	/** A NPC spot in the world: the tent's anchor and type, the spot (feet), the yaw it faces, its role. */
	public record NpcSpot(BlockPos anchor, TentType type, Vec3d pos, float yaw, String role) {
	}

	/** The NPC spots of the tents loaded within {@code radius} blocks of {@code center}, nearest tent first. */
	public static List<NpcSpot> npcSpots(ServerWorld world, Vec3d center, double radius) {
		List<NpcSpot> out = new ArrayList<>();
		Box area = new Box(center, center).expand(radius);
		List<TentCollisions.Placed> tents = new ArrayList<>(TentCollisions.nearby(world, area));
		tents.sort(java.util.Comparator.comparingDouble(p -> p.pos().getSquaredDistance(center)));
		for (TentCollisions.Placed p : tents) {
			if (!TenteTypes.contains(p.type()) || p.pos().getSquaredDistance(center) > radius * radius) {
				continue;
			}
			out.addAll(npcSpots(p.pos(), p.type(), p.quarter()));
		}
		return out;
	}

	/** The NPC spots of the tent anchored at {@code anchor} (empty for anything else). */
	public static List<NpcSpot> npcSpots(ServerWorld world, BlockPos anchor) {
		if (!(world.getBlockState(anchor).getBlock() instanceof TentBlock block) || !TenteTypes.contains(block.tentType())) {
			return List.of();
		}
		return npcSpots(anchor, block.tentType(), TentBlock.quarter(world.getBlockState(anchor)));
	}

	private static List<NpcSpot> npcSpots(BlockPos anchor, TentType type, int quarter) {
		List<NpcSpot> out = new ArrayList<>();
		for (TenteSpec.Npc n : TenteTypes.spec(type).npcs(quarter)) {
			out.add(new NpcSpot(anchor, type, new Vec3d(anchor.getX() + 0.5 + n.x(), anchor.getY() + n.y(), anchor.getZ() + 0.5 + n.z()), n.yaw(), n.role()));
		}
		return out;
	}

	// ------------------------------------------------------------------ the tents' states (for /bataille etat)

	/** The state of a war tent ({@code "intacte"}, {@code "endommagee"}, {@code "detruite"}), or null for anything else. */
	@Nullable
	public static String stateOf(TentType type) {
		TenteTypes.Look l = TenteTypes.lookOf(type);
		return l == null ? null : l.state().key();
	}

	/**
	 * The same tent in another state ({@code "intacte"}, {@code "endommagee"}, {@code "detruite"}): same type, same variant,
	 * same footprint; null when {@code type} is not a war tent or the state is unknown. The generic {@code /bataille etat}
	 * replaces the block with {@code Tents.block(inState(...)).placedState(world, pos, facing)}, keeping the position and the
	 * facing.
	 */
	@Nullable
	public static TentType inState(TentType type, String state) {
		return TenteTypes.inState(type, state);
	}
}
