package fr.medievalships.api;

import java.util.List;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.event.Event;
import net.fabricmc.fabric.api.event.EventFactory;

import net.minecraft.entity.Entity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.bataille.BatailleEventsServer;
import fr.medievalships.bataille.SiegeEngines;
import fr.medievalships.core.SiegeEngine;

/**
 * The battlefield's Java API (1.41.0) for the user's own mods (wave events, factions or groups, repairs, healing): every
 * method runs on the server thread. What the commands do ({@code /bataille evenement ...}, {@code /bataille etat ...}) is
 * here too, and the callbacks tell what the players do with the siege engines, the ammunition and (for the war tents) the
 * beds and the anvil.
 *
 * <pre>{@code
 * // link the engines of a wave, put them back after it, damage them when the wave is lost
 * BatailleApi.lier(server, "vague_1", world, pos);
 * BatailleApi.etatEvenement(server, "vague_1", "endommage");
 * BatailleApi.reinitialiser(server, "vague_1");
 * // only the members of another faction are enemies
 * BatailleApi.setRegleHostilite((world, shooter, target) -> MyFactions.enemies(shooter, target) ? Boolean.TRUE : null);
 * BatailleApi.IMPACT.register((world, engine, point, shooter, hit) -> MyWaves.onImpact(point, hit));
 * }</pre>
 */
public final class BatailleApi {
	private BatailleApi() {
	}

	// ------------------------------------------------------------------ events: link, reset, states

	/** Links the battlefield object at {@code pos} (its anchor or any block inside it) to an event; false when there is none. */
	public static boolean lier(MinecraftServer server, String eventId, ServerWorld world, BlockPos pos) {
		return BatailleEventsServer.link(server, eventId, world, pos) != null;
	}

	/** Links every battlefield object (and ground ammunition) within {@code radius} blocks of {@code center}; how many. */
	public static int lierRayon(MinecraftServer server, String eventId, ServerWorld world, Vec3d center, double radius) {
		return BatailleEventsServer.linkRadius(server, eventId, world, center, radius);
	}

	/** Unlinks the object at {@code pos}; false when it was linked to no event. */
	public static boolean delier(MinecraftServer server, ServerWorld world, BlockPos pos) {
		return BatailleEventsServer.unlink(server, world, pos);
	}

	/**
	 * Puts every object of an event back as it was when linked (type, engine state, yaw, stocks, tent state; the linked
	 * ground ammunition removed, the ammunition carried from its stocks taken out of the arms); the objects of unloaded
	 * chunks get it when they load. Returns how many were reset now, or -1 for an unknown event.
	 */
	public static int reinitialiser(MinecraftServer server, String eventId) {
		int[] r = BatailleEventsServer.reset(server, eventId);
		return r == null ? -1 : r[0];
	}

	/**
	 * Sets every object of an event that takes this state to it ({@code charge}, {@code decharge}, {@code endommage},
	 * {@code construction} for the engines; {@code intacte}, {@code endommagee}, {@code detruite} for the tents). Returns how
	 * many changed now, or -1 for an unknown event.
	 */
	public static int etatEvenement(MinecraftServer server, String eventId, String state) {
		int[] r = BatailleEventsServer.setState(server, eventId, state);
		return r == null ? -1 : r[0];
	}

	/** Sets one object's state (same words); null when done, else why not (French). */
	@Nullable
	public static String etat(ServerWorld world, BlockPos pos, String state) {
		return BatailleEventsServer.setObjectState(world, pos, state);
	}

	/** The state of an engine ({@code charge}...), of a tent ({@code intacte}...), or null for anything else. */
	@Nullable
	public static String etatActuel(ServerWorld world, BlockPos pos) {
		return BatailleEventsServer.currentState(world, pos);
	}

	/** The ids of the events. */
	public static List<String> evenements(MinecraftServer server) {
		return BatailleEventsServer.eventIds(server);
	}

	/** The objects of an event ({@code "x y z"}, a ground ammunition {@code "munition au sol x y z"}); empty for an unknown one. */
	public static List<String> objetsLies(MinecraftServer server, String eventId) {
		return BatailleEventsServer.linkedObjects(server, eventId);
	}

	// ------------------------------------------------------------------ engines

	/** Fires the engine at {@code pos} (as if {@code shooter}, null for none, right-clicked it); null when fired, else why not. */
	@Nullable
	public static String tirer(ServerWorld world, BlockPos pos, @Nullable ServerPlayerEntity shooter) {
		return SiegeEngines.fire(world, pos, shooter);
	}

	/** Reloads the engine at {@code pos} at once, without ammunition (a script's resupply); null when done, else why not. */
	@Nullable
	public static String recharger(ServerWorld world, BlockPos pos) {
		return SiegeEngines.reloadFree(world, pos);
	}

	/** Gives a player an ammunition in his arms (null: empties them, nothing dropped); false when he already carries one. */
	public static boolean donnerMunition(ServerPlayerEntity player, @Nullable SiegeEngine.Ammo ammo) {
		return SiegeEngines.give(player, ammo);
	}

	/** The ammunition a player carries, or null. */
	@Nullable
	public static SiegeEngine.Ammo munitionPortee(ServerPlayerEntity player) {
		return fr.medievalships.bataille.SiegeCarrying.ammo(player);
	}

	// ------------------------------------------------------------------ the hostility rule (combat mode)

	/** The user's own rule of who is an enemy (his factions, his groups). */
	@FunctionalInterface
	public interface HostilityRule {
		/**
		 * @return TRUE: an enemy, the engine hurts it; FALSE: never hurt; null: no opinion (the mod's own rule: hostile
		 *         monsters and the entities marked enemy). Players and the shooter's team are never hurt whatever it says.
		 */
		@Nullable
		Boolean isEnemy(ServerWorld world, @Nullable ServerPlayerEntity shooter, Entity target);
	}

	@Nullable
	private static volatile HostilityRule hostilityRule;

	/** Sets (null: removes) the user's hostility rule, which has the last word over the mod's own (but players are never hurt). */
	public static void setRegleHostilite(@Nullable HostilityRule rule) {
		hostilityRule = rule;
	}

	/** The rule's verdict for a target (null: no rule or no opinion). */
	@Nullable
	public static Boolean verdict(ServerWorld world, @Nullable ServerPlayerEntity shooter, Entity target) {
		HostilityRule rule = hostilityRule;
		if (rule == null) {
			return null;
		}
		try {
			return rule.isEnemy(world, shooter, target);
		} catch (RuntimeException e) {
			return null;
		}
	}

	// ------------------------------------------------------------------ healing in the war tents' beds

	private static volatile boolean healing = true;

	/** Turns the healing in the war tents' beds on or off (off during an event, for instance); on by default. */
	public static void setSoinsActifs(boolean on) {
		healing = on;
	}

	/** Do the war tents' beds heal? (The tents read it; the config can switch them off for good.) */
	public static boolean soinsActifs() {
		return healing;
	}

	// ------------------------------------------------------------------ callbacks

	/** An engine fired ({@code shooter} null for a command or an API call). */
	@FunctionalInterface
	public interface Fire {
		void onFire(ServerWorld world, BlockPos engine, @Nullable ServerPlayerEntity shooter, SiegeEngine.Kind kind);
	}

	/** An engine's projectile landed ({@code hit}: the entities it hurt in combat mode, empty in decorative mode). */
	@FunctionalInterface
	public interface Impact {
		void onImpact(ServerWorld world, BlockPos engine, Vec3d point, @Nullable ServerPlayerEntity shooter, List<Entity> hit);
	}

	/** An engine's reload started ({@code player} null for a command or an API call) or ended ({@code done}). */
	@FunctionalInterface
	public interface Reload {
		void onReload(ServerWorld world, BlockPos engine, @Nullable ServerPlayerEntity player, boolean done);
	}

	/** A player took an ammunition from a stock ({@code stock}: its anchor) or from the ground ({@code stock} null). */
	@FunctionalInterface
	public interface AmmoTaken {
		void onTaken(ServerWorld world, ServerPlayerEntity player, SiegeEngine.Ammo ammo, @Nullable BlockPos stock);
	}

	/** A player laid an ammunition on the ground ({@code why}: "depose", "mort", "deconnexion"). */
	@FunctionalInterface
	public interface AmmoDropped {
		void onDropped(ServerWorld world, ServerPlayerEntity player, Entity ammo, String why);
	}

	/** A player lay down in a war tent's bed (the tents call {@link #LIT}). */
	@FunctionalInterface
	public interface Bed {
		void onBed(ServerWorld world, BlockPos tent, ServerPlayerEntity player, int bed);
	}

	/** A player used a war forge's anvil (the tents call {@link #ENCLUME}). */
	@FunctionalInterface
	public interface Anvil {
		void onAnvil(ServerWorld world, BlockPos tent, ServerPlayerEntity player);
	}

	public static final Event<Fire> TIR = EventFactory.createArrayBacked(Fire.class, ls -> (w, p, s, k) -> {
		for (Fire l : ls) {
			l.onFire(w, p, s, k);
		}
	});
	public static final Event<Impact> IMPACT = EventFactory.createArrayBacked(Impact.class, ls -> (w, p, pt, s, hit) -> {
		for (Impact l : ls) {
			l.onImpact(w, p, pt, s, hit);
		}
	});
	public static final Event<Reload> RECHARGEMENT = EventFactory.createArrayBacked(Reload.class, ls -> (w, p, s, d) -> {
		for (Reload l : ls) {
			l.onReload(w, p, s, d);
		}
	});
	public static final Event<AmmoTaken> MUNITION_PRISE = EventFactory.createArrayBacked(AmmoTaken.class, ls -> (w, pl, a, st) -> {
		for (AmmoTaken l : ls) {
			l.onTaken(w, pl, a, st);
		}
	});
	public static final Event<AmmoDropped> MUNITION_DEPOSEE = EventFactory.createArrayBacked(AmmoDropped.class, ls -> (w, pl, e, why) -> {
		for (AmmoDropped l : ls) {
			l.onDropped(w, pl, e, why);
		}
	});
	public static final Event<Bed> LIT = EventFactory.createArrayBacked(Bed.class, ls -> (w, p, pl, b) -> {
		for (Bed l : ls) {
			l.onBed(w, p, pl, b);
		}
	});
	public static final Event<Anvil> ENCLUME = EventFactory.createArrayBacked(Anvil.class, ls -> (w, p, pl) -> {
		for (Anvil l : ls) {
			l.onAnvil(w, p, pl);
		}
	});
}
