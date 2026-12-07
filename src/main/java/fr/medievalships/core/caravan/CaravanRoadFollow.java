package fr.medievalships.core.caravan;

/**
 * Following the roads "like the horses in Zelda" (1.44.0), pure arithmetic (JUnit), server side, one tick at a time: on a
 * road (the block tag {@code medievalships:caravan_routes}, {@link CaravanRoads}), while the driver touches neither left nor
 * right, the horse follows the road by itself.
 *
 * <ul>
 * <li>It reads the road ahead of it: a fan of directions ({@value #FAN} degrees on each side of its heading, every
 * {@value #FAN_STEP}), each sampled every {@value #STEP} block from {@value #NEAR} to {@value #FAR} blocks ahead of its front
 * hooves (the caller's {@link RoadMap} looks at the height of its hooves, one block up or down);</li>
 * <li>a direction scores the road it keeps under the horse: one point per sample on the road, a little more when the road
 * goes on on both sides of it (the middle of a wide road), counted until the road stops along it;</li>
 * <li>among the directions within {@value #TOLERANCE_PERCENT} % of the best score, the one nearest the current heading wins
 * (at a crossroads: straight on whenever it can), the previous choice settling a tie (a T junction); where the road stops
 * (too little road ahead in every direction) it goes on straight;</li>
 * <li>it steers towards it gently: on the arc that brings it onto that direction {@value #LOOK} blocks ahead (the "pure
 * pursuit" of a path: the turn per tick grows with the speed, gentle at a walk), with the same bounded steering as the
 * driver's keys ({@link #steer}, -1..1 of the turning rate of {@link CaravanMotion}); in a turn too sharp for that steering at
 * its pace, the horse slows down to take it ({@link #speedFactor()}, down to {@value #MIN_SLOW} of its step's speed), then
 * picks up its pace again.</li>
 * </ul>
 *
 * <p>Left or right take the reins back at once; released, the following comes back after {@value #RESUME_TICKS} ticks, once
 * the horse is on a road. It starts only on a road; once following, it keeps on while a road is within {@value #NEAR_ROAD}
 * blocks (a narrow road's sharp corner, which the team cuts). Off a road, at a standstill, backing up or with the setting
 * {@code caravanes.followRoads} off: nothing.
 *
 * <p>Frames: world (x, z), Minecraft yaw (0 = facing +Z, 90 = facing -X); an angle relative to the heading is positive to the
 * right (the yaw grows, like the Right key's steering).
 */
public final class CaravanRoadFollow {
	/** What is a road around the horse: true when a road block lies at (x, z), at the height of its hooves give or take one. */
	@FunctionalInterface
	public interface RoadMap {
		boolean road(double x, double z);
	}

	/** The nearest and farthest samples ahead of the front hooves (blocks), and their spacing. */
	public static final double NEAR = 3, FAR = 10, STEP = 0.5;
	/** The fan of directions (degrees on each side of the heading) and its step. */
	public static final double FAN = 75, FAN_STEP = 2.5;
	/** Ticks after left or right are released before the horse follows the road again (0.5 s). */
	public static final int RESUME_TICKS = 10;
	/** Directions within this share of the best score count as good as the best. */
	static final double TOLERANCE = 0.12;
	static final int TOLERANCE_PERCENT = 12;
	/** The samples beside each one (blocks, across the direction): the middle of a wide road scores a little more. */
	static final double SIDE = 1.0, SIDE_WEIGHT = 0.25;
	/** Samples missed in a row before a direction stops counting (a single one is forgiven: a diagonal road's corners). */
	static final int GAP = 2;
	/**
	 * Below this best score (about three samples, a block and a half of road ahead) there is nothing worth turning for: the
	 * road stops there, the horse goes on straight.
	 */
	static final double MIN_SCORE = 4;
	/** The angle (degrees) at which the horse steers fully (without its speed: {@link #steerFor(double)}). */
	static final double FULL_STEER = 8;
	/**
	 * The steering's look-ahead (blocks): the horse turns on the arc that would bring it onto the chosen direction this far
	 * ahead (the "pure pursuit" of a path), whatever its speed.
	 */
	static final double LOOK = 8;
	/** The slowest a turn too sharp for the speed makes the team (share of its step's speed). */
	static final double MIN_SLOW = 0.6;
	/** Below this speed (blocks per tick) the team counts as stopped: it does not follow. */
	static final double MOVING = 0.02;

	/**
	 * Once following, the horse keeps following while a road lies this near its front hooves (blocks): the team cannot turn
	 * as tight as a narrow road's corner, it cuts it and finds the road again. It never starts off a road.
	 */
	public static final double NEAR_ROAD = 2;

	private int resume;
	private boolean following;
	/** It started on a road and has stayed near one since (see {@link #NEAR_ROAD}). */
	private boolean engaged;
	private double lastAngle = Double.NaN;
	private double speedFactor = 1;

	/** Was the horse following the road at the last {@link #steer}? (synced: the driver's HUD sign moves) */
	public boolean following() {
		return following;
	}

	/** The direction it chose last (degrees relative to its heading, NaN: none). */
	public double lastAngle() {
		return lastAngle;
	}

	/**
	 * The share of its step's speed the team keeps this tick (1 but in a turn too sharp for its speed: the horse slows down
	 * to take it, down to {@link #MIN_SLOW}).
	 */
	public double speedFactor() {
		return speedFactor;
	}

	/** Ticks before the following comes back (0: it may follow). */
	public int resumeIn() {
		return resume;
	}

	/** No driver: everything forgotten (the next driver starts afresh). */
	public void reset() {
		resume = 0;
		following = false;
		engaged = false;
		lastAngle = Double.NaN;
	}

	/**
	 * One tick: the steering to apply, -1 (left) .. 1 (right).
	 *
	 * @param enabled the setting {@code caravanes.followRoads}
	 * @param manual  the driver's own steering this tick (-1, 0, 1): it always wins
	 * @param speed   the team's signed speed (blocks per tick): it follows only going forward
	 * @param map     the roads around the horse
	 * @param hx      the horse's front hooves, x
	 * @param hz      the horse's front hooves, z
	 * @param yaw     the horse's heading
	 */
	public double steer(boolean enabled, int manual, double speed, RoadMap map, double hx, double hz, double yaw) {
		return steer(enabled, manual, speed, Double.NaN, map, hx, hz, yaw);
	}

	/**
	 * The same, knowing how fast the team turns at full steering at this speed ({@code rate}, degrees per tick:
	 * {@link CaravanMotion#steerRate()}): the horse then turns on the arc to the chosen direction ({@link #pursuit}), gently at
	 * a walk, and slows down in a turn too sharp for its speed ({@link #speedFactor()}).
	 */
	public double steer(boolean enabled, int manual, double speed, double rate, RoadMap map, double hx, double hz, double yaw) {
		speedFactor = 1;
		if (manual != 0) {
			resume = RESUME_TICKS;
			following = false;
			engaged = false;
			lastAngle = Double.NaN;
			return manual;
		}
		if (resume > 0) {
			resume--;
			following = false;
			return 0;
		}
		following = false;
		// on a road it starts; near one (a corner cut) it goes on, never from farther
		engaged = enabled && speed >= MOVING && map != null && (onRoad(map, hx, hz, yaw) || engaged && nearRoad(map, hx, hz));
		if (!engaged) {
			lastAngle = Double.NaN;
			return 0;
		}
		double a = bestAngle(map, hx, hz, yaw, lastAngle);
		if (Double.isNaN(a)) {
			lastAngle = Double.NaN;
			return 0;
		}
		following = true;
		lastAngle = a;
		if (!(rate > 0)) {
			return steerFor(a);
		}
		double want = pursuit(a, speed);
		if (Math.abs(want) > rate) {
			// sharper than the reins can turn at this pace: the horse slows down to take it
			speedFactor = Math.max(MIN_SLOW, rate / Math.abs(want));
		}
		return Math.max(-1, Math.min(1, want / rate));
	}

	/**
	 * The turn per tick (degrees, positive to the right) that brings a horse going at {@code speed} onto a direction
	 * {@code angle} degrees off its heading {@link #LOOK} blocks ahead: the arc's curvature 2 sin(angle) / look, times the
	 * speed.
	 */
	public static double pursuit(double angle, double speed) {
		if (Double.isNaN(angle)) {
			return 0;
		}
		double curvature = 2 * Math.sin(Math.toRadians(angle)) / LOOK;
		return Math.toDegrees(Math.max(0, speed) * curvature);
	}

	/** Is the horse on a road: under its front hooves, or a little behind them (its hind hooves)? */
	public static boolean onRoad(RoadMap map, double hx, double hz, double yaw) {
		double fx = CaravanMotion.fx(yaw), fz = CaravanMotion.fz(yaw);
		return map.road(hx, hz) || map.road(hx - fx * 0.9, hz - fz * 0.9);
	}

	/** Is there a road within {@link #NEAR_ROAD} blocks of the front hooves? */
	public static boolean nearRoad(RoadMap map, double hx, double hz) {
		int r = (int) Math.ceil(NEAR_ROAD);
		for (int i = -r; i <= r; i++) {
			for (int j = -r; j <= r; j++) {
				if (i * i + j * j <= NEAR_ROAD * NEAR_ROAD + 1e-9 && map.road(hx + i, hz + j)) {
					return true;
				}
			}
		}
		return false;
	}

	/** The steering towards a direction {@code angle} degrees off the heading: full beyond {@value #FULL_STEER}, gentle near it. */
	public static double steerFor(double angle) {
		if (Double.isNaN(angle)) {
			return 0;
		}
		return Math.max(-1, Math.min(1, angle / FULL_STEER));
	}

	/**
	 * The direction to follow (degrees relative to the heading, positive to the right), NaN when no direction has road ahead.
	 *
	 * @param previous the direction chosen at the last tick (NaN: none), which settles a tie
	 */
	public static double bestAngle(RoadMap map, double x, double z, double yaw, double previous) {
		int n = (int) Math.round(FAN / FAN_STEP);
		double[] scores = new double[2 * n + 1];
		double best = 0;
		for (int i = -n; i <= n; i++) {
			double s = score(map, x, z, yaw + i * FAN_STEP);
			scores[i + n] = s;
			best = Math.max(best, s);
		}
		if (best < MIN_SCORE) {
			return Double.NaN;
		}
		double limit = best * (1 - TOLERANCE) - 1e-9;
		double chosen = Double.NaN, chosenCost = Double.MAX_VALUE;
		for (int i = -n; i <= n; i++) {
			if (scores[i + n] < limit) {
				continue;
			}
			double a = i * FAN_STEP;
			// the nearest the heading; a tie (a T junction, both ways alike) goes the way it already went, else to the right
			double cost = Math.abs(a) + (Double.isNaN(previous) ? (a < 0 ? 1e-6 : 0) : 1e-3 * Math.abs(a - previous));
			if (cost < chosenCost - 1e-9) {
				chosenCost = cost;
				chosen = a;
			}
		}
		return chosen;
	}

	/** How much road a direction keeps under the horse (see the class): 0 when none. */
	public static double score(RoadMap map, double x, double z, double dirYaw) {
		double fx = CaravanMotion.fx(dirYaw), fz = CaravanMotion.fz(dirYaw);
		// across the direction (to the left; the right is the opposite)
		double lx = fz, lz = -fx;
		double s = 0;
		int missed = 0;
		for (double d = NEAR; d <= FAR + 1e-9; d += STEP) {
			double px = x + fx * d, pz = z + fz * d;
			if (map.road(px, pz)) {
				missed = 0;
				s += 1;
				if (map.road(px + lx * SIDE, pz + lz * SIDE)) {
					s += SIDE_WEIGHT;
				}
				if (map.road(px - lx * SIDE, pz - lz * SIDE)) {
					s += SIDE_WEIGHT;
				}
			} else if (++missed >= GAP) {
				break;
			}
		}
		return s;
	}
}
