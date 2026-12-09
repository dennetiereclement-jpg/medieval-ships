package fr.medievalships.core.caravan;

import fr.medievalships.core.ShipPose;

/**
 * "Suis-moi" (1.47.0, team A), pure arithmetic (JUnit), server side, one tick at a time: two whistles of its owner on foot
 * and his caravan, without a driver, follows him at a walk or a trot, {@link #DEFAULT_NEAR}-{@link #DEFAULT_FAR} blocks behind
 * him (from the horse's chest, {@link CaravanCall#distance}), with the same movement as when it is driven.
 *
 * <ul>
 * <li>Waiting, it sets off when he is more than {@code far} blocks away; going, it trots when he is more than
 * {@value #TROT_BEYOND} blocks beyond that, walks otherwise (and while it turns sharply);</li>
 * <li>it stops when it is within {@code near} blocks of him, or when he has stopped ({@value #STILL_TICKS} ticks without
 * moving) and it is within {@code far - 1} blocks: the horse then looks at him ({@link Order#stopped()});</li>
 * <li>he went more than {@code lost} blocks away: {@link Status#LOST}; it could not move on while it should for
 * {@code blockedTicks} ticks (a wall, deep water...): {@link Status#BLOCKED}.</li>
 * </ul>
 */
public final class CaravanFollow {
	public static final double DEFAULT_NEAR = 5, DEFAULT_FAR = 8, DEFAULT_LOST = 48;
	public static final int DEFAULT_BLOCKED_TICKS = 200;
	/** Two whistles within so many ticks (1.5 s) make a "suis-moi". */
	public static final int DOUBLE_TICKS = 30;
	/** Beyond {@code far} plus this, it trots. */
	public static final double TROT_BEYOND = 6;
	/** The player has stopped after so many ticks without moving more than {@value #STILL_STEP} block a tick. */
	public static final int STILL_TICKS = 10;
	public static final double STILL_STEP = 0.03;

	/** Where the following stands after a tick. */
	public enum Status {
		WAITING, GOING, LOST, BLOCKED
	}

	/** This tick's order: the speed to reach, the steering, the status, the distance, and whether it has just stopped. */
	public record Order(double target, int steer, Status status, double distance, boolean stopped) {
	}

	/** The settings read each tick (blocks, ticks). */
	public record Params(double near, double far, double lost, int blockedTicks) {
		public static final Params DEFAULT = new Params(DEFAULT_NEAR, DEFAULT_FAR, DEFAULT_LOST, DEFAULT_BLOCKED_TICKS);
	}

	private boolean going;
	private int stuck, still, lastSteer;
	private double lastPx = Double.NaN, lastPz = Double.NaN;

	/** Is it on its way to him (rather than waiting)? */
	public boolean going() {
		return going;
	}

	/** Are two whistles (server ticks: the first, the second) close enough for a "suis-moi"? */
	public static boolean isDouble(long first, long second) {
		return first >= 0 && second >= first && second - first <= DOUBLE_TICKS;
	}

	/**
	 * One tick.
	 *
	 * @param hx,hz    the horse's origin
	 * @param horseYaw its heading
	 * @param px,pz    its owner
	 * @param trot     the trot's speed (the medium step's, with the ground's multiplier)
	 * @param walk     the walk's speed
	 * @param speed    the team's speed now
	 * @param blocked  the team could not move on last tick
	 */
	public Order tick(double hx, double hz, double horseYaw, double px, double pz, double trot, double walk, double speed, boolean blocked, Params p) {
		double d = CaravanCall.distance(hx, hz, horseYaw, px, pz);
		double moved = Double.isNaN(lastPx) ? 0 : Math.hypot(px - lastPx, pz - lastPz);
		lastPx = px;
		lastPz = pz;
		still = moved < STILL_STEP ? still + 1 : 0;
		if (d > p.lost()) {
			return new Order(0, 0, Status.LOST, d, false);
		}
		boolean stopped = false;
		if (!going) {
			if (d > p.far()) {
				going = true;
				stuck = 0;
			}
		} else if (d <= p.near() || still >= STILL_TICKS && d <= p.far() - 1) {
			going = false;
			stopped = true;
		}
		if (!going) {
			stuck = 0;
			return new Order(0, 0, Status.WAITING, d, stopped);
		}
		stuck = blocked || Math.abs(speed) < 0.005 ? stuck + 1 : 0;
		if (stuck >= p.blockedTicks()) {
			going = false;
			return new Order(0, 0, Status.BLOCKED, d, false);
		}
		double bearing = ShipPose.yawOf(px - hx, pz - hz);
		double diff = ShipPose.wrapDegrees(bearing - horseYaw);
		int steer = diff > CaravanCall.DEADBAND ? 1 : diff < -CaravanCall.DEADBAND ? -1 : 0;
		if (Math.abs(diff) > 150 && lastSteer != 0) {
			steer = lastSteer; // right behind it: keep turning the same way
		}
		lastSteer = steer;
		double target = Math.abs(diff) > CaravanCall.SHARP_TURN ? walk : d > p.far() + TROT_BEYOND ? trot : walk;
		return new Order(Math.max(0, target), steer, Status.GOING, d, false);
	}
}
