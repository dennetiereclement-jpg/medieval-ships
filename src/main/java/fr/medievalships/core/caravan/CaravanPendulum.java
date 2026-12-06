package fr.medievalships.core.caravan;

/**
 * A lantern hanging from its hook (1.42.0, client): a damped pendulum on two axes, swung by the caravan's own movement. The
 * wagon speeding up leaves the lantern behind (it swings back, then forth, and settles), braking throws it forward, a turn
 * swings it outwards, rough ground shakes it. Angles in degrees, in the caravan's frame as Blockbench turns a bone:
 * {@link #pitch} about X (positive: the lantern's bottom forward), {@link #roll} about Z (positive: its bottom to the right).
 */
public final class CaravanPendulum {
	/** The gravity the lanterns feel (blocks per second squared: a little less than the game's, for a lively swing). */
	public static final double GRAVITY = 16;
	/** How fast a swing dies out (per second). */
	public static final double DAMPING = 1.1;
	/** The largest swing (degrees): the chain stays slack and nothing passes through the hook. */
	public static final double MAX = 40;
	private static final double STEP = 1 / 120.0;

	private final double length;
	private final double omega2;
	/** Radians and radians per second. */
	private double p, pv, r, rv;
	/** Time left over from the last update (seconds). */
	private double carry;

	/** @param length from the hook to the lantern's centre (blocks); its period grows with it (0.45: about 1.1 s) */
	public CaravanPendulum(double length) {
		this.length = Math.max(0.1, Math.min(3, length));
		this.omega2 = GRAVITY / this.length;
	}

	/**
	 * Advances the swing.
	 *
	 * @param dt      seconds since the last update (capped)
	 * @param forward the caravan's acceleration forward (blocks per second squared; negative braking)
	 * @param right   its acceleration to the right (blocks per second squared: a turn to the right pulls it to the right)
	 * @param shake   a jolt this update (radians per second added at random by the caller: rough ground, a change of step)
	 */
	public void update(double dt, double forward, double right, double shake) {
		dt = Math.max(0, Math.min(0.25, dt)) + carry;
		pv += shake;
		rv -= shake * 0.6;
		while (dt >= STEP) {
			// the hook accelerates: in its frame the lantern feels the opposite force, gravity pulls it back under the hook
			double pa = -omega2 * Math.sin(p) - forward / length * Math.cos(p) - DAMPING * pv;
			double ra = -omega2 * Math.sin(r) - right / length * Math.cos(r) - DAMPING * rv;
			pv += pa * STEP;
			rv += ra * STEP;
			p += pv * STEP;
			r += rv * STEP;
			double max = Math.toRadians(MAX);
			if (Math.abs(p) > max) {
				p = Math.copySign(max, p);
				pv *= -0.3;
			}
			if (Math.abs(r) > max) {
				r = Math.copySign(max, r);
				rv *= -0.3;
			}
			dt -= STEP;
		}
		carry = dt;
	}

	/** About X, degrees: positive when the lantern's bottom swings forward. */
	public double pitch() {
		return Math.toDegrees(p);
	}

	/** About Z, degrees: positive when the lantern's bottom swings to the right (Blockbench's sense in the caravan's frame). */
	public double roll() {
		return Math.toDegrees(r);
	}

	/** How fast it swings now (degrees per second, both axes): the chain's clink comes with a brisk swing. */
	public double swingRate() {
		return Math.toDegrees(Math.hypot(pv, rv));
	}

	public double length() {
		return length;
	}

	/** The acceleration of the caravan from its speed's change ({@code accel}, blocks per tick per tick) in blocks per s². */
	public static double perSecond2(double accelPerTick2) {
		return accelPerTick2 * 400;
	}

	/** The sideways acceleration of a turn (blocks per s², positive to the right) from the speed (b/t) and the turn (°/t, positive to the right). */
	public static double sideways(double speedPerTick, double turnDegreesPerTick) {
		return speedPerTick * 20 * Math.toRadians(turnDegreesPerTick * 20);
	}
}
