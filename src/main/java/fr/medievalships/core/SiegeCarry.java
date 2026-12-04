package fr.medievalships.core;

/**
 * The ammunition a player carries in his arms (1.41.0) and its transitions, in plain Java so that they can be tested: the
 * server holds the only copy of what each player carries (never an inventory item: an attachment of the player, synced to
 * the clients that see him), and every change goes through here, on the server thread, in one step: take one from a stock
 * (only empty-armed, the stock counted down once), pick one up from the ground (only empty-armed, the ground one gone in the
 * same step), drop it (the arms emptied, one ground ammunition made), load it into an engine (the arms emptied, the engine's
 * reload started: the ammunition is consumed and exists nowhere any more). A transition that cannot happen changes nothing.
 */
public final class SiegeCarry {
	/** Where a carried or dropped ammunition came from: the stock it was taken from (for an event's reset), or none. */
	public record Source(String dimension, long pos) {
	}

	/** What a player carries: the ammunition and where it came from (null: a command, an API call). */
	public record Load(SiegeEngine.Ammo ammo, Source source) {
	}

	/** The arms of a player (server side: the player's attachment). */
	public interface Arms {
		/** What they carry, or null. */
		Load carried();

		/** Sets what they carry (null: nothing). */
		void carry(Load load);
	}

	/** A ground ammunition (server side: the light entity), which exists until it is picked up or removed. */
	public interface Ground {
		boolean gone();

		Load load();

		/** Removes it (picked up, reset). */
		void remove();
	}

	/** The outcome of a transition. */
	public enum Result {
		OK, ALREADY_CARRYING, EMPTY_STOCK, NOTHING_CARRIED, GONE, WRONG_AMMO, ENGINE_BUSY
	}

	private SiegeCarry() {
	}

	/** Takes one of {@code ammo} from a stock zone's counter into empty arms (the counter counts down once). */
	public static Result take(Arms arms, SiegeStock.Counter stock, SiegeEngine.Ammo ammo, Source source, long now) {
		if (arms.carried() != null) {
			return Result.ALREADY_CARRYING;
		}
		if (!stock.take(now)) {
			return Result.EMPTY_STOCK;
		}
		arms.carry(new Load(ammo, source));
		return Result.OK;
	}

	/** Picks a ground ammunition up into empty arms; it is gone in the same step (a second player gets {@link Result#GONE}). */
	public static Result pickUp(Arms arms, Ground ground) {
		if (ground.gone()) {
			return Result.GONE;
		}
		if (arms.carried() != null) {
			return Result.ALREADY_CARRYING;
		}
		Load load = ground.load();
		ground.remove();
		arms.carry(load);
		return Result.OK;
	}

	/** Empties the arms: what they carried (to lay on the ground), or null when they carried nothing. */
	public static Load drop(Arms arms) {
		Load load = arms.carried();
		if (load != null) {
			arms.carry(null);
		}
		return load;
	}

	/**
	 * Loads what the arms carry into an engine: the arms emptied and the engine's reload started ({@code lengthTicks}), or
	 * nothing changed when the arms carry nothing, the wrong ammunition, or the engine is not unloaded.
	 */
	public static Result load(Arms arms, SiegeEngine.Machine engine, SiegeEngine.Spec spec, long now, int lengthTicks) {
		Load load = arms.carried();
		if (load == null) {
			return Result.NOTHING_CARRIED;
		}
		if (load.ammo() != spec.ammo()) {
			return Result.WRONG_AMMO;
		}
		if (engine.reloadProblem(spec, load.ammo()) != null) {
			return Result.ENGINE_BUSY;
		}
		arms.carry(null);
		engine.reload(now, lengthTicks);
		return Result.OK;
	}
}
