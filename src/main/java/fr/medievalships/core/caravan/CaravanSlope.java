package fr.medievalships.core.caravan;

/**
 * Slopes (1.46.0): the grade of the road under a team, measured on the move, and what it does.
 *
 * <p>The grade is the rise of the team's height (the middle of the body's and the horse's ground) per block travelled,
 * smoothed twice over {@value #WINDOW} blocks of road (two exponential averages in a row, weighted by the distance, so that
 * a staircase of one-block steps reads as a steady slope and a single step as a short gentle bump). Positive: the team climbs in its direction
 * of travel; negative: it goes down.
 *
 * <ul>
 * <li>a marked climb (beyond {@value #GENTLE}) slows the team down, at most by {@code slowdown} on a grade of
 * {@value #STEEP} or more: the horse pulls ({@link #pull()}), neck stretched, head low;</li>
 * <li>a marked descent slows it down as much: the driver holds it back with the brake ({@link #brake()}), the shoes
 * squealing on the rims.</li>
 * </ul>
 *
 * Only the speed is scaled (never the step a team may climb, {@link CaravanMotion.Params#step}): every slope the 1.45
 * crossed is still crossed, more slowly. No allocation, a handful of operations per tick.
 */
public final class CaravanSlope {
	/** The length of road the grade is smoothed over (blocks), twice in a row (a staircase reads as a steady slope). */
	public static final double WINDOW = 4.0;
	/** A grade under this is flat (no effect). */
	public static final double GENTLE = 0.1;
	/** A grade of this or more has the full effect (one block up for 2.2 forward). */
	public static final double STEEP = 0.45;
	/** The default slowdown on a steep slope (0.4: 60 % of the speed). */
	public static final double DEFAULT_SLOWDOWN = 0.4;
	/** The most a slope slows a team down (settings' bound). */
	public static final double MAX_SLOWDOWN = 0.6;
	/** The most the body leans on a slope (degrees). */
	public static final double MAX_TILT = 8.0;
	/** Below this speed (blocks per tick) the horse does not pull nor the driver brake. */
	public static final double MOVING = 0.02;
	/** A rise of more than this in one tick is a teleport (the grade starts over). */
	private static final double JUMP = 3.0;

	private double raw, grade;
	private double lastHeight = Double.NaN;

	/** The smoothed grade (rise per block, positive uphill in the direction of travel). */
	public double grade() {
		return grade;
	}

	/** Forgets the road (a teleport, a summon). */
	public void reset() {
		raw = 0;
		grade = 0;
		lastHeight = Double.NaN;
	}

	/**
	 * One tick of road.
	 *
	 * @param height    the team's height now (blocks)
	 * @param travelled the signed distance travelled this tick (blocks, negative backing up)
	 */
	public void update(double height, double travelled) {
		if (!Double.isFinite(height)) {
			return;
		}
		if (Double.isNaN(lastHeight) || Math.abs(height - lastHeight) > JUMP) {
			lastHeight = height;
			raw = 0;
			grade = 0;
			return;
		}
		double dh = height - lastHeight;
		lastHeight = height;
		double d = Math.abs(travelled);
		if (!(d > 1e-4)) {
			return;
		}
		// the grade in the direction of travel: backing up a hill is going down it
		double inst = Math.max(-3, Math.min(3, dh / travelled));
		double alpha = 1 - Math.exp(-d / WINDOW);
		raw += (inst - raw) * alpha;
		grade += (raw - grade) * alpha;
	}

	/** How marked the slope is: 0 under {@value #GENTLE}, 1 at {@value #STEEP} and more (smooth between). */
	public double steepness() {
		return steepness(grade);
	}

	public static double steepness(double grade) {
		double t = (Math.abs(grade) - GENTLE) / (STEEP - GENTLE);
		if (!(t > 0)) {
			return 0;
		}
		if (t >= 1) {
			return 1;
		}
		return t * t * (3 - 2 * t);
	}

	/** The factor on the team's speed (1 on the flat, {@code 1 - slowdown} on a steep slope). */
	public double speedFactor(double slowdown) {
		return speedFactor(grade, slowdown);
	}

	public static double speedFactor(double grade, double slowdown) {
		double s = Double.isFinite(slowdown) ? Math.max(0, Math.min(MAX_SLOWDOWN, slowdown)) : DEFAULT_SLOWDOWN;
		return 1 - s * steepness(grade);
	}

	/** How hard the horse pulls (0..1): a marked climb, on the move. */
	public double pull(double speed) {
		return grade > 0 && Math.abs(speed) > MOVING ? steepness() : 0;
	}

	/** How hard the driver brakes (0..1): a marked descent, on the move. */
	public double brake(double speed) {
		return grade < 0 && Math.abs(speed) > MOVING ? steepness() : 0;
	}

	/** Same as {@link #pull(double)} with the last speed unknown: on a marked climb. */
	public double pull() {
		return grade > 0 ? steepness() : 0;
	}

	/** Same as {@link #brake(double)} with the last speed unknown: on a marked descent. */
	public double brake() {
		return grade < 0 ? steepness() : 0;
	}

	/**
	 * How much the body leans on a grade (degrees, positive: the top goes back, nose up, on a climb), a third of the
	 * slope's angle, at most {@value #MAX_TILT}.
	 */
	public static double tilt(double grade) {
		if (!Double.isFinite(grade)) {
			return 0;
		}
		double deg = Math.toDegrees(Math.atan(grade)) * 0.35;
		return Math.max(-MAX_TILT, Math.min(MAX_TILT, deg));
	}
}
