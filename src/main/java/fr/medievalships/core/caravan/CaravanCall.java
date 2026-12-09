package fr.medievalships.core.caravan;

import fr.medievalships.core.ShipPose;

/**
 * The owner's whistle (1.44.0): his caravan, summoned, without a driver, near enough in the same world, comes to him by
 * itself, one tick at a time, with the same movement as when it is driven ({@link CaravanMotion}): the horse heads
 * straight for the player (it goes round nothing), at a trot, at a walk while it turns sharply, slower as it nears him,
 * and the team stops about {@value #ARRIVE} blocks from him. Blocked by a wall or deep water (it cannot move on for
 * {@value #BLOCKED_TICKS} ticks, or it gets no nearer for {@value #NO_PROGRESS_TICKS} ticks), it stops and the owner is
 * told. Server side, pure (tested without the game).
 */
public final class CaravanCall {
	/** The team stops when the horse's chest is this near the player (blocks). */
	public static final double ARRIVE = 4.0;
	/** The horse's chest, ahead of its origin (its hind hooves), blocks. */
	public static final double CHEST = 1.3;
	/** Within this much more than {@link #ARRIVE} it slows down from the trot to a walk. */
	public static final double SLOW_DOWN = 6.0;
	/** The horse steers only when the player is more than this off its heading (degrees): it goes straight. */
	public static final double DEADBAND = 2.5;
	/** Turning more sharply than this (degrees), it walks. */
	public static final double SHARP_TURN = 50.0;
	/** Ticks the team may be stopped by something before the call gives up (blocked). */
	public static final int BLOCKED_TICKS = 12;
	/** Ticks without getting half a block nearer before the call gives up (blocked: circling, stuck on a slope...). */
	public static final int NO_PROGRESS_TICKS = 300;
	/** A call never lasts longer (ticks). */
	public static final int MAX_TICKS = 20 * 90;
	/** The player went further than the range plus this: the call is dropped. */
	public static final double LOST_MARGIN = 16.0;
	/** Ticks between two whistles of the same player. */
	public static final int COOLDOWN_TICKS = 60;
	public static final double DEFAULT_RANGE = 64.0;

	/** Where the call stands after a tick. */
	public enum Status {
		GOING, ARRIVED, BLOCKED, LOST
	}

	/** This tick's order: the speed to reach (blocks per tick), the steering (-1 left, 0, 1 right), the status, the distance. */
	public record Order(double target, int steer, Status status, double distance) {
	}

	/** What a whistle does, before the call starts. */
	public enum Outcome {
		/** The caravan sets off towards the player. */
		COMING,
		/** It is already beside him. */
		ALREADY_HERE,
		/** Too far, or in another world. */
		TOO_FAR,
		/** He has no caravan summoned. */
		NONE,
		/** He (or someone on its bench) is aboard: it does not come by itself. */
		ABOARD,
		/** The setting {@code caravanes.whistle} is off: a whistle and nothing else. */
		DISABLED,
		/** 1.47 A: two whistles: it follows its owner on foot ({@link CaravanFollow}). */
		FOLLOWING,
		/** 1.47 A: a whistle while it follows: it stops and waits. */
		STOPPED
	}

	private int ticks, blockedTicks, sinceProgress, lastSteer;
	private double best = Double.POSITIVE_INFINITY;

	/** The horizontal distance from the horse's chest to a point. */
	public static double distance(double hx, double hz, double horseYaw, double px, double pz) {
		double cx = hx + CHEST * CaravanMotion.fx(horseYaw), cz = hz + CHEST * CaravanMotion.fz(horseYaw);
		return Math.hypot(px - cx, pz - cz);
	}

	/**
	 * What a whistle does.
	 *
	 * @param enabled   the setting {@code caravanes.whistle}
	 * @param summoned  the player has a caravan summoned
	 * @param sameWorld it is in the player's world
	 * @param driven    someone is on its bench (only the owner may drive)
	 * @param distance  from the horse's chest to the player ({@link #distance})
	 * @param range     the setting {@code caravanes.whistleRange}
	 */
	public static Outcome outcome(boolean enabled, boolean summoned, boolean sameWorld, boolean driven, double distance, double range) {
		if (!enabled) {
			return Outcome.DISABLED;
		}
		if (!summoned) {
			return Outcome.NONE;
		}
		if (!sameWorld || !(distance <= range)) {
			return Outcome.TOO_FAR;
		}
		if (driven) {
			return Outcome.ABOARD;
		}
		if (distance <= ARRIVE + 0.5) {
			return Outcome.ALREADY_HERE;
		}
		return Outcome.COMING;
	}

	/** Has the player waited long enough since his last whistle (server ticks; {@code last} &lt; 0: never)? */
	public static boolean cooledDown(long now, long last) {
		return last < 0 || now - last >= COOLDOWN_TICKS;
	}

	/**
	 * One tick of the call.
	 *
	 * @param hx,hz     the horse's origin (world)
	 * @param horseYaw  its heading
	 * @param px,pz     the player
	 * @param trot      the speed it comes at (the medium step's, with the ground's multiplier)
	 * @param walk      the speed it turns and arrives at (the slow step's)
	 * @param blocked   the team could not move on last tick ({@link CaravanMotion#blocked})
	 * @param range     the whistle's range (beyond it plus {@link #LOST_MARGIN}: lost)
	 */
	public Order tick(double hx, double hz, double horseYaw, double px, double pz, double trot, double walk, boolean blocked, double range) {
		ticks++;
		double d = distance(hx, hz, horseYaw, px, pz);
		if (d > range + LOST_MARGIN) {
			return new Order(0, 0, Status.LOST, d);
		}
		if (d <= ARRIVE) {
			return new Order(0, 0, Status.ARRIVED, d);
		}
		blockedTicks = blocked ? blockedTicks + 1 : 0;
		if (d < best - 0.5) {
			best = d;
			sinceProgress = 0;
		} else {
			sinceProgress++;
		}
		if (blockedTicks >= BLOCKED_TICKS || sinceProgress >= NO_PROGRESS_TICKS || ticks >= MAX_TICKS) {
			return new Order(0, 0, Status.BLOCKED, d);
		}
		// straight for the player: the bearing from the horse, steered only when it is off by more than the dead band
		double bearing = ShipPose.yawOf(px - hx, pz - hz);
		double diff = ShipPose.wrapDegrees(bearing - horseYaw);
		int steer = diff > DEADBAND ? 1 : diff < -DEADBAND ? -1 : 0;
		if (Math.abs(diff) > 150 && lastSteer != 0) {
			steer = lastSteer; // right behind it: keep turning the same way (no dithering)
		}
		lastSteer = steer;
		double r = d - ARRIVE;
		double target;
		if (Math.abs(diff) > SHARP_TURN) {
			target = walk;
		} else if (r > SLOW_DOWN) {
			target = trot;
		} else {
			// slowing down from the trot to half a walk as it comes
			target = walk * 0.5 + (trot - walk * 0.5) * (r / SLOW_DOWN);
		}
		return new Order(Math.max(0.0, target), steer, Status.GOING, d);
	}

	/** Ticks the call has lasted. */
	public int ticks() {
		return ticks;
	}
}
