package fr.medievalships.core.caravan;

import java.util.Locale;

import fr.medievalships.core.ShipPose;

/**
 * "The horse knows the way" (1.47.0, team A), pure arithmetic (JUnit), server side, one tick at a time: the owner gave his
 * caravan a destination ({@code /caravane destination}, a lodestone compass, a recovery compass); while he drives without
 * steering (neither left nor right for {@link Params#idleTicks} ticks, about a second), the horse steers by itself towards
 * it. The driver keeps the steps (forward / back) and takes the reins back the moment he steers.
 *
 * <ul>
 * <li>On a road, the 1.44 following ({@link CaravanRoadFollow}) goes on, and at a fork it takes the branch nearest the
 * destination ({@link CaravanRoadFollow#prefer}); near the destination ({@value #LEAVE_ROAD} blocks) with the road going
 * elsewhere (more than {@value #LEAVE_ANGLE} degrees off), it leaves the road.</li>
 * <li>Off a road: a heading towards the destination with a simple avoidance, chosen every {@value #SCAN_TICKS} ticks
 * ({@link #chooseHeading}): rays from the front hooves, every {@value #FAN_STEP} degrees on each side of the destination's
 * bearing (up to {@value #FAN}), the first one clear for {@value #PROBE_FAR} blocks wins (a wall, a tree, deep water, lava,
 * a drop of more than two blocks stops a ray: {@link Probe}); none clear: the clearest one, if it is clear for
 * {@value #MIN_CLEAR} blocks at least.</li>
 * <li>Blocked (stopped by something, no way found, or no nearer for {@value #NO_PROGRESS_TICKS} ticks off a road) for
 * {@link Params#blockedTicks} ticks: it stops ({@link Status#BLOCKED}, said once) and waits for the driver to steer.</li>
 * <li>Arrival: within {@link Params#slow} blocks it slows down to a walk, within {@link Params#arrive} blocks it stops
 * ({@link Status#ARRIVED}, said once, even when the driver steered himself there).</li>
 * </ul>
 *
 * <p>The rules of the motion ({@link CaravanMotion}: walls, deep water, lava, cliffs) are never bypassed: the horse only
 * steers and slows down. Frames: world (x, z), Minecraft yaw (0 = facing +Z, 90 = facing -X); an angle relative to the
 * heading is positive to the right.
 */
public final class CaravanRouteAssist {
	/** Can the team go from the ground {@code fromY} to (x, z)? The ground it would stand on there, NaN when it cannot. */
	@FunctionalInterface
	public interface Probe {
		double step(double x, double z, double fromY);
	}

	/** The settings read each tick: the slowing and arrival distances (blocks), the idle and blocked times (ticks). */
	public record Params(double slow, double arrive, int idleTicks, int blockedTicks) {
		public static final Params DEFAULT = new Params(DEFAULT_SLOW, DEFAULT_ARRIVE, DEFAULT_IDLE_TICKS, DEFAULT_BLOCKED_TICKS);
	}

	/** Where the assistance stands after a tick. */
	public enum Status {
		/** No destination (or in another world). */
		NONE,
		/** The driver steers (or steered less than a second ago, or the horse waits for him after a blocked way). */
		MANUAL,
		/** The horse leads. */
		LEADING,
		/** Arrived: the team stops (once). */
		ARRIVED,
		/** The way is barred: the team stops (once), the driver leads until he steers. */
		BLOCKED
	}

	/**
	 * This tick's order: the steering (-1..1, NaN: leave it to the road following or to the driver), the share of the step's
	 * speed kept (a sharp turn), whether it walks (near the destination) and whether it stops now.
	 */
	public record Order(Status status, double steer, double speedFactor, boolean walk, boolean stop) {
		static final Order NONE = new Order(Status.NONE, Double.NaN, 1, false, false);
		static final Order MANUAL = new Order(Status.MANUAL, Double.NaN, 1, false, false);

		/** Does the horse lead (the HUD's pictogram)? */
		public boolean leading() {
			return status == Status.LEADING;
		}
	}

	public static final double DEFAULT_SLOW = 16, DEFAULT_ARRIVE = 5;
	public static final int DEFAULT_IDLE_TICKS = 20, DEFAULT_BLOCKED_TICKS = 100;
	/** Ticks between two choices of the heading off a road (the rays are not cast every tick). */
	public static final int SCAN_TICKS = 10;
	/** The rays: from this far ahead to that far, every block; the fan's step and its width (degrees). */
	public static final double PROBE_NEAR = 1.5, PROBE_FAR = 8, PROBE_STEP = 1, FAN_STEP = 15, FAN = 90;
	/** The team's half width a ray checks on each side (blocks). */
	public static final double PROBE_SIDE = 1.5;
	/** A heading less clear than this (blocks) is no way. */
	public static final double MIN_CLEAR = 3;
	/** A ray more than this off the horse's heading is not cast (degrees): it turns round gradually. */
	public static final double MAX_TURN = 135;
	/** The angle (degrees) at which it steers fully, and the turn beyond which it slows down (to {@value #SHARP_FACTOR}). */
	public static final double FULL_STEER = 8, SHARP_TURN = 60, SHARP_FACTOR = 0.6;
	/** Near the destination, a road going elsewhere is left (blocks, degrees off). */
	public static final double LEAVE_ROAD = 24, LEAVE_ANGLE = 60;
	/** Off a road, no nearer by a block for so long (ticks): blocked. */
	public static final int NO_PROGRESS_TICKS = 600;
	/** Slower than this (blocks per tick) the team does not move: no steering. */
	public static final double MOVING = 0.02;
	/** The milestones: half way (for a trip of this length at least), one kilometre left (for a trip this long at least). */
	public static final double HALF_MIN = 300, KM_MIN = 1500, KM = 1000;

	/** A milestone the driver announces. */
	public enum Milestone {
		NONE, HALF, LAST_KM
	}

	private int idle = Integer.MAX_VALUE / 2;
	private boolean latched;
	private int stuck, sinceProgress, scan;
	private double best = Double.POSITIVE_INFINITY;
	private double heading = Double.NaN;
	private int side = 1;
	private boolean noWay;

	/** The heading chosen last off a road (world yaw, NaN: none). */
	public double heading() {
		return heading;
	}

	/** Does the horse wait for the driver after a blocked way? */
	public boolean latched() {
		return latched;
	}

	/** Everything forgotten (a new destination, no driver). */
	public void reset() {
		idle = Integer.MAX_VALUE / 2;
		latched = false;
		stuck = 0;
		sinceProgress = 0;
		scan = 0;
		best = Double.POSITIVE_INFINITY;
		heading = Double.NaN;
		noWay = false;
	}

	/**
	 * One tick while a driver is aboard.
	 *
	 * @param enabled   the setting {@code caravanes.routeAssist}
	 * @param hasDest   a destination in this world
	 * @param manual    the driver's own steering (-1, 0, 1)
	 * @param forward   the driver asks the team to go forward (a step above 0)
	 * @param distance  from the horse's chest to the destination
	 * @param destYaw   the destination's bearing from the horse (world yaw)
	 * @param hx        the horse's front hooves, x
	 * @param hz        the horse's front hooves, z
	 * @param hy        the ground under them
	 * @param horseYaw  the horse's heading
	 * @param speed     the team's signed speed (blocks per tick)
	 * @param blocked   the team could not move on last tick ({@link CaravanMotion#blocked})
	 * @param onRoad    the horse follows a road now ({@link CaravanRoadFollow#following()})
	 * @param probe     the ground ahead (read only on the ticks a heading is chosen)
	 */
	public Order tick(boolean enabled, boolean hasDest, int manual, boolean forward, double distance, double destYaw, double hx, double hz, double hy,
			double horseYaw, double speed, boolean blocked, boolean onRoad, Probe probe, Params p) {
		return tick(enabled, hasDest, manual, forward, distance, destYaw, hx, hz, hy, Double.NaN, Double.NaN, Double.NaN, horseYaw, speed, blocked, onRoad,
				probe, p);
	}

	/**
	 * The same, knowing where the body is ({@code bx, bz} on the ground {@code by}; NaN: not known): a way must be clear from
	 * the body too, which cuts inside the horse's path round a corner.
	 */
	public Order tick(boolean enabled, boolean hasDest, int manual, boolean forward, double distance, double destYaw, double hx, double hz, double hy,
			double bx, double bz, double by, double horseYaw, double speed, boolean blocked, boolean onRoad, Probe probe, Params p) {
		if (!hasDest || !Double.isFinite(distance)) {
			reset();
			return Order.NONE;
		}
		if (manual != 0) {
			idle = 0;
			latched = false;
			heading = Double.NaN;
			stuck = 0;
			sinceProgress = 0;
		} else if (idle < Integer.MAX_VALUE / 2) {
			idle++;
		}
		if (distance <= p.arrive()) {
			reset();
			return new Order(Status.ARRIVED, Double.NaN, 1, true, true);
		}
		if (!enabled || latched || idle < p.idleTicks()) {
			return Order.MANUAL;
		}
		boolean walk = distance <= p.slow();
		if (distance < best - 1) {
			best = distance;
			sinceProgress = 0;
		} else if (forward && !onRoad) {
			sinceProgress++;
		}
		double rel = ShipPose.wrapDegrees(destYaw - horseYaw);
		boolean leaveRoad = distance <= LEAVE_ROAD && Math.abs(rel) > LEAVE_ANGLE;
		double steer = Double.NaN, factor = 1;
		noWay = false;
		if (!onRoad || leaveRoad) {
			if (--scan <= 0 || Double.isNaN(heading)) {
				heading = probe == null ? destYaw : chooseHeading(probe, hx, hz, hy, bx, bz, by, horseYaw, destYaw);
				scan = SCAN_TICKS;
			}
			if (Double.isNaN(heading)) {
				noWay = true;
			} else if (forward) {
				// (stopped against something, the horse turns towards the way out before it pulls again)
				double diff = ShipPose.wrapDegrees(heading - horseYaw);
				steer = Math.max(-1, Math.min(1, diff / FULL_STEER));
				factor = Math.abs(diff) > SHARP_TURN ? SHARP_FACTOR : 1;
			} else {
				steer = 0; // standing still at step 0: the horse does not turn on the spot
			}
		}
		stuck = forward && (blocked || noWay || speed < 0.005) ? stuck + 1 : 0;
		if (stuck >= p.blockedTicks() || sinceProgress >= NO_PROGRESS_TICKS) {
			latched = true;
			stuck = 0;
			sinceProgress = 0;
			best = distance;
			heading = Double.NaN;
			return new Order(Status.BLOCKED, Double.NaN, 1, false, true);
		}
		return new Order(Status.LEADING, steer, factor, walk, false);
	}

	/**
	 * The heading off a road (world yaw): the first ray clear for {@link #PROBE_FAR} blocks, from the destination's bearing
	 * outwards ({@link #FAN_STEP} by {@link #FAN_STEP}, the side chosen last first), never more than {@link #MAX_TURN}
	 * degrees off the horse's heading; none: the clearest, if clear for {@link #MIN_CLEAR} blocks; else NaN (no way).
	 */
	public double chooseHeading(Probe probe, double x, double z, double y, double horseYaw, double destYaw) {
		return chooseHeading(probe, x, z, y, Double.NaN, Double.NaN, Double.NaN, horseYaw, destYaw);
	}

	/** The same, each ray clear from the body ({@code bx, bz, by}) too (NaN: from the hooves only). */
	public double chooseHeading(Probe probe, double x, double z, double y, double bx, double bz, double by, double horseYaw, double destYaw) {
		boolean body = Double.isFinite(bx) && Double.isFinite(bz) && Double.isFinite(by);
		int n = (int) Math.round(FAN / FAN_STEP);
		double bestDir = Double.NaN, bestClear = -1;
		for (int k = 0; k <= n; k++) {
			for (int s = 0; s < (k == 0 ? 1 : 2); s++) {
				int sign = k == 0 ? 0 : s == 0 ? side : -side;
				double dir = destYaw + sign * k * FAN_STEP;
				if (Math.abs(ShipPose.wrapDegrees(dir - horseYaw)) > MAX_TURN) {
					continue;
				}
				double c = clearance(probe, x, z, y, dir);
				if (body && c > 0) {
					c = Math.min(c, clearance(probe, bx, bz, by, dir));
				}
				if (c >= PROBE_FAR) {
					if (sign != 0) {
						side = sign;
					}
					// round something: a little wider, for the body that cuts inside the horse's path
					return ShipPose.wrapDegrees(sign == 0 ? dir : dir + sign * FAN_STEP / 2);
				}
				if (c > bestClear) {
					bestClear = c;
					bestDir = dir;
				}
			}
		}
		return bestClear >= MIN_CLEAR ? ShipPose.wrapDegrees(bestDir) : Double.NaN;
	}

	/** How far (blocks) a ray stays clear, the team's width included ({@link #PROBE_FAR} at most). */
	public static double clearance(Probe probe, double x, double z, double y, double dirYaw) {
		double fx = CaravanMotion.fx(dirYaw), fz = CaravanMotion.fz(dirYaw);
		double lx = fz, lz = -fx;
		double from = y, clear = 0;
		for (double d = PROBE_NEAR; d <= PROBE_FAR + 1e-9; d += PROBE_STEP) {
			double px = x + fx * d, pz = z + fz * d;
			double g = probe.step(px, pz, from);
			if (Double.isNaN(g) || Double.isNaN(probe.step(px + lx * PROBE_SIDE, pz + lz * PROBE_SIDE, from))
					|| Double.isNaN(probe.step(px - lx * PROBE_SIDE, pz - lz * PROBE_SIDE, from))) {
				return clear;
			}
			from = g;
			clear = d;
		}
		return PROBE_FAR;
	}

	/**
	 * The probe over the motion's terrain: the team goes up a block at most, down two at most, needs two blocks of room above
	 * the ground (no wall, no trunk, no leaves), and never into deep water or lava.
	 */
	public static Probe probe(CaravanMotion.Terrain t) {
		return (x, z, fromY) -> {
			double g = t.ground(x, z, fromY - 2.05, fromY + 1.05);
			if (Double.isNaN(g)) {
				return Double.NaN;
			}
			// the room above: from the higher of the two grounds (a step down's edge is not a wall)
			double lo = Math.max(g, fromY) + 0.05, hi = Math.max(g + 2.0, lo + 0.5);
			if (t.solid(x - 0.2, lo, z - 0.2, x + 0.2, hi, z + 0.2) || t.deepWater(x, g, z)) {
				return Double.NaN;
			}
			return g;
		};
	}

	/**
	 * The milestone due now on a trip of {@code start} blocks with {@code left} still to go (each said once: {@code half},
	 * {@code km} already said): half way, then "one kilometre more" when a long trip has a kilometre left.
	 */
	public static Milestone milestone(double start, double left, boolean half, boolean km) {
		if (!Double.isFinite(start) || !Double.isFinite(left)) {
			return Milestone.NONE;
		}
		if (!km && start >= KM_MIN && left <= KM && left > DEFAULT_SLOW) {
			return Milestone.LAST_KM;
		}
		if (!half && start >= HALF_MIN && left <= start / 2 && left > DEFAULT_SLOW) {
			return Milestone.HALF;
		}
		return Milestone.NONE;
	}

	/**
	 * A distance for the player (blocks = metres): "45 m", "350 m" (by tens), "1,2 km" (a French decimal comma), "12 km";
	 * "" when unknown.
	 */
	public static String formatDistance(double metres) {
		int key = distanceKey(metres);
		if (key < 0) {
			return "";
		}
		return formatKey(key);
	}

	/**
	 * The distance as it is shown, as one number (the HUD formats a new text only when it changes): metres under a kilometre
	 * (by tens from 100 m), 100 000 + tenths of a kilometre under 10 km, 200 000 + kilometres beyond; -1 when unknown.
	 */
	public static int distanceKey(double metres) {
		if (!Double.isFinite(metres) || metres < 0) {
			return -1;
		}
		if (metres < 99.5) {
			return (int) Math.round(metres);
		}
		if (metres < 995) {
			return (int) Math.round(metres / 10) * 10;
		}
		if (metres < 9950) {
			return 100_000 + (int) Math.round(metres / 100);
		}
		return 200_000 + (int) Math.min(99_999, Math.round(metres / 1000));
	}

	/** The text of a {@link #distanceKey}. */
	public static String formatKey(int key) {
		if (key < 0) {
			return "";
		}
		if (key < 100_000) {
			return key + " m";
		}
		if (key < 200_000) {
			int tenths = key - 100_000;
			return String.format(Locale.ROOT, "%d,%d km", tenths / 10, tenths % 10);
		}
		return (key - 200_000) + " km";
	}
}
