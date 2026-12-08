package fr.medievalships.core.caravan;

/**
 * The driver's gesture at a change of step (1.42.0), the same for his arms (the biped model, client mixin) and for the
 * reins drawn by the caravan's renderer, so that the hands and the leather move together:
 *
 * <ul>
 * <li>speeding up ({@link CaravanGears.Reaction#UP}, {@link CaravanGears.Reaction#REAR}): he lifts the reins, then snaps them
 * down on the horse's back, the leather waving, {@value #FLICK} s;</li>
 * <li>slowing down or stopping: he pulls the reins towards him, leaning back a little, then lets them go, {@value #PULL} s (a
 * firmer pull to stop);</li>
 * <li>backing up: the same pull, held as long as the team backs up;</li>
 * <li>1.44.0, a touch of the spurs ({@link #spur}): both heels kicked back, leaning forward, and a quick snap of the reins,
 * {@value #SPUR} s (the same when the horse refuses: he tried).</li>
 * <li>1.46.0, a stroke on the neck ({@link #pet}): he leans forward and pats the horse's neck with his right hand, three
 * light taps, the left one keeping the reins, {@value #PET} s.</li>
 * </ul>
 *
 * Angles in radians as the biped model takes them (an arm's pitch: negative forward and up; the body's: negative leaning
 * back), distances in blocks in the caravan's frame.
 */
public final class CaravanDriverGesture {
	/** The arms' pitch holding the reins at rest (forward and a little down). */
	public static final double REST_ARMS = -0.95;
	/** How long the snap of the reins lasts (seconds). */
	public static final double FLICK = 0.8;
	/** How long a pull lasts (seconds), the hold excepted. */
	public static final double PULL = 0.75;
	/** 1.44.0: how long the touch of the spurs lasts (seconds). */
	public static final double SPUR = 0.7;
	/** 1.46.0: how long the stroke on the neck lasts (seconds). */
	public static final double PET = 1.6;

	/**
	 * The gesture at one moment.
	 *
	 * @param arms     both arms' pitch (radians)
	 * @param lean     the body's and the head's pitch added (radians, negative: leaning back)
	 * @param handUp   the hands raised (blocks; negative: lowered on the snap)
	 * @param handBack the hands drawn back towards the driver (blocks)
	 * @param wave     the reins' wave (blocks at the middle of the rein, travelling from the hands to the bit)
	 * @param phase    the wave's phase (radians)
	 * @param legs     1.44.0: the heels kicked back (radians added to both legs' pitch, positive: the feet go back and
	 *                 down; the touch of the spurs)
	 * @param pat      1.46.0: the right arm alone stretched further (radians added to its pitch, negative: forward and up;
	 *                 the stroke on the neck, its taps), the left one keeping the reins
	 */
	public record Pose(double arms, double lean, double handUp, double handBack, double wave, double phase, double legs, double pat) {
		public static final Pose REST = new Pose(REST_ARMS, 0, 0, 0, 0, 0);

		public Pose(double arms, double lean, double handUp, double handBack, double wave, double phase) {
			this(arms, lean, handUp, handBack, wave, phase, 0, 0);
		}

		public Pose(double arms, double lean, double handUp, double handBack, double wave, double phase, double legs) {
			this(arms, lean, handUp, handBack, wave, phase, legs, 0);
		}

		public boolean rest() {
			return Math.abs(arms - REST_ARMS) < 1e-6 && Math.abs(lean) < 1e-6 && Math.abs(handUp) < 1e-6 && Math.abs(handBack) < 1e-6
					&& Math.abs(wave) < 1e-4 && Math.abs(legs) < 1e-6 && Math.abs(pat) < 1e-6;
		}
	}

	private CaravanDriverGesture() {
	}

	/**
	 * The gesture {@code seconds} after a change of step.
	 *
	 * @param r       the change's reaction
	 * @param seconds since the change (negative or huge: rest)
	 * @param gear    the step now (backing up holds the pull)
	 */
	public static Pose at(CaravanGears.Reaction r, double seconds, int gear) {
		boolean holding = gear == CaravanGears.REVERSE;
		if (r == null || !(seconds >= 0) || seconds > 30) {
			return holding ? pull(1, false) : Pose.REST;
		}
		return switch (r) {
			case UP, REAR -> seconds <= FLICK ? flick(seconds) : holding ? pull(1, false) : Pose.REST;
			case DOWN, STOP -> seconds <= PULL ? pullAt(seconds / PULL, r == CaravanGears.Reaction.STOP) : holding ? pull(1, false) : Pose.REST;
			case REVERSE -> holding ? pull(smooth(0, 0.35, seconds / PULL), false) : seconds <= PULL ? pullAt(seconds / PULL, false) : Pose.REST;
			default -> holding ? pull(1, false) : Pose.REST;
		};
	}

	/**
	 * 1.44.0: the touch of the spurs {@code seconds} after it: both heels kicked back twice (the second softer), the body
	 * leaning forward, the reins snapped quickly on the horse's back (the snap of {@link #at}, twice as fast); rest after
	 * {@value #SPUR} s.
	 */
	public static Pose spur(double seconds) {
		if (!(seconds >= 0) || seconds > SPUR) {
			return Pose.REST;
		}
		double s = seconds / SPUR;
		// the heels: out and back at 0.15 and 0.45 of it, the second kick softer
		double legs = 0.55 * bump(s, 0.0, 0.15, 0.32) + 0.35 * bump(s, 0.3, 0.45, 0.62);
		double lean = 0.12 * bump(s, 0.0, 0.25, 1.0);
		Pose flick = flick(Math.min(FLICK, seconds * 2));
		return new Pose(flick.arms(), lean, flick.handUp(), 0, flick.wave(), flick.phase(), legs);
	}

	/**
	 * 1.46.0: the stroke on the neck {@code seconds} after it: he leans forward (to 0.2 of it), his right arm stretched
	 * towards the horse's neck pats it three times, then he sits up again; the left hand keeps the reins where they are (no
	 * pull, no snap). Rest after {@value #PET} s.
	 */
	public static Pose pet(double seconds) {
		if (!(seconds >= 0) || seconds > PET) {
			return Pose.REST;
		}
		double s = seconds / PET;
		double reach = bump(s, 0.0, 0.2, 1.0);
		double lean = 0.24 * reach;
		// three taps while the arm is out (0.2 to 0.8 of it), each a little lift and drop of the hand
		double taps = s > 0.2 && s < 0.8 ? Math.sin(Math.PI * 3 * (s - 0.2) / 0.6) : 0;
		double pat = -0.5 * reach + 0.16 * Math.abs(taps) * reach;
		return new Pose(REST_ARMS, lean, 0, 0, 0, 0, 0, pat);
	}

	/** 0 before {@code a}, up to 1 at {@code peak}, back to 0 at {@code b} (smooth). */
	private static double bump(double s, double a, double peak, double b) {
		if (s <= a || s >= b) {
			return 0;
		}
		return s < peak ? smooth(a, peak, s) : 1 - smooth(peak, b, s);
	}

	/** Is a gesture under way (not the rest pose)? */
	public static boolean active(CaravanGears.Reaction r, double seconds, int gear) {
		return !at(r, seconds, gear).rest();
	}

	/** The snap: the hands up (0 to 0.45 of it), a quick snap down (to 0.6), then back to rest; the reins wave after the snap. */
	private static Pose flick(double seconds) {
		double s = seconds / FLICK;
		double arms, up;
		if (s < 0.45) {
			double k = smooth(0, 1, s / 0.45);
			arms = REST_ARMS - 0.95 * k;
			up = 0.3 * k;
		} else if (s < 0.6) {
			double k = smooth(0, 1, (s - 0.45) / 0.15);
			arms = -1.9 + 1.2 * k;
			up = 0.3 - 0.42 * k;
		} else {
			double k = smooth(0, 1, (s - 0.6) / 0.4);
			arms = -0.7 + (REST_ARMS + 0.7) * k;
			up = -0.12 * (1 - k);
		}
		// the leather lifted with the hands, then the wave the snap sends along it, dying out
		double snap = seconds - 0.5 * FLICK;
		double wave = snap < 0 ? -0.06 * smooth(0, 1, s / 0.45) : 0.13 * Math.exp(-5 * snap);
		double phase = snap < 0 ? 0 : snap * 22;
		return new Pose(arms, 0, up, 0, wave, phase);
	}

	/** A pull {@code s} of the way through (0..1): drawn in to 0.35, held to 0.6, let go by 1. */
	private static Pose pullAt(double s, boolean firm) {
		double k = s < 0.35 ? smooth(0, 1, s / 0.35) : s < 0.6 ? 1 : 1 - smooth(0, 1, (s - 0.6) / 0.4);
		return pull(k, firm);
	}

	private static Pose pull(double k, boolean firm) {
		double f = firm ? 1.25 : 1;
		return new Pose(REST_ARMS + 0.4 * f * k, -0.13 * f * k, 0.05 * k, 0.18 * f * k, 0, 0);
	}

	private static double smooth(double a, double b, double x) {
		if (x <= a) {
			return 0;
		}
		if (x >= b) {
			return 1;
		}
		double t = (x - a) / (b - a);
		return t * t * (3 - 2 * t);
	}
}
