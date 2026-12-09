package fr.medievalships.core.caravan;

/**
 * One arm's gestures of a caravan's people (1.46.0, team C, pure logic), mixed over the arm's pose by a weight (0: the pose
 * the game or the reins give it, 1: the gesture's), the same on every client:
 *
 * <ul>
 * <li>{@link #whistle}: the player who whistles for his caravan (the key "Appeler ma caravane") brings his right hand to
 * his mouth for about a second ({@value #WHISTLE} s);</li>
 * <li>{@link #tune}: the driver who whistles a tune lifts his right hand to his lips at its start, discreetly, then takes
 * the reins again (his head lifted a little while he whistles);</li>
 * <li>{@link #lighting}: the driver lights the lanterns at dusk: his right arm raised towards them while they are lit one
 * after the other, a small strike of the steel at each ({@link CaravanLanterns#delay}).</li>
 * </ul>
 *
 * Angles in radians as the biped model takes them: the hand to the mouth is given from the head's pitch and yaw (like the
 * game's horn and spyglass poses), the raised arm absolutely.
 */
public final class CaravanHandGesture {
	/** How long the hand stays near the mouth for the whistle (seconds), and the tune's hand at its start. */
	public static final double WHISTLE = 1.1, TUNE_HAND = 1.3;
	/** The hand at the mouth: the arm's pitch from the head's (radians) and its yaw towards the middle. */
	public static final double MOUTH_PITCH = -1.62, MOUTH_YAW = -0.48;
	/** The arm raised towards the lanterns. */
	public static final double LIGHT_PITCH = -2.55, LIGHT_ROLL = 0.32;

	/**
	 * The right arm's gesture at one moment.
	 *
	 * @param weight  0 nothing (the arm as it was) .. 1 the gesture's pose
	 * @param toMouth the hand at the mouth (its pitch and yaw follow the head), else the absolute {@code pitch}, {@code roll}
	 * @param pitch   the arm's pitch: from the head's when {@code toMouth}, else absolute
	 * @param yaw     the arm's yaw: from the head's when {@code toMouth}, else absolute
	 * @param roll    the arm's roll
	 * @param head    the head's pitch added (radians, negative: up)
	 */
	public record Arm(double weight, boolean toMouth, double pitch, double yaw, double roll, double head) {
		public static final Arm NONE = new Arm(0, false, 0, 0, 0, 0);

		public boolean active() {
			return weight > 1e-3 || Math.abs(head) > 1e-4;
		}
	}

	private CaravanHandGesture() {
	}

	/** The whistle {@code seconds} after it: the hand up in 0.15 s, at the mouth, down from 0.85 to {@value #WHISTLE} s. */
	public static Arm whistle(double seconds) {
		if (!(seconds >= 0) || seconds > WHISTLE) {
			return Arm.NONE;
		}
		double w = seconds < 0.15 ? smooth(0, 0.15, seconds) : seconds < 0.85 ? 1 : 1 - smooth(0.85, WHISTLE, seconds);
		// the cheeks puffed: the head a little up at the strongest of the whistle
		double head = -0.08 * w;
		return new Arm(w, true, MOUTH_PITCH, MOUTH_YAW, 0, head);
	}

	/**
	 * The driver whistling a tune {@code seconds} after its start, for {@code length} seconds: the hand at his lips at the
	 * start ({@value #TUNE_HAND} s, a little less than for the call), the head lifted a little and nodding to the tune.
	 */
	public static Arm tune(double seconds, double length) {
		if (!(seconds >= 0) || seconds > length) {
			return Arm.NONE;
		}
		double w = seconds < 0.2 ? smooth(0, 0.2, seconds) : seconds < TUNE_HAND - 0.3 ? 1 : 1 - smooth(TUNE_HAND - 0.3, TUNE_HAND, seconds);
		double in = smooth(0, 0.4, seconds) * (1 - smooth(length - 0.5, length, seconds));
		double head = in * (-0.07 + 0.035 * Math.sin(seconds * 2 * Math.PI * 1.6));
		return new Arm(0.8 * w, true, MOUTH_PITCH + 0.12, MOUTH_YAW, 0, head);
	}

	/**
	 * The driver lighting the lanterns {@code seconds} after he decided to, {@code slots} of them: the arm up towards them,
	 * a small strike as each one is lit, down when the last flame has grown.
	 */
	public static Arm lighting(double seconds, int slots) {
		double end = CaravanLanterns.duration(slots) + 0.2;
		if (!(seconds >= 0) || seconds > end) {
			return Arm.NONE;
		}
		double w = seconds < 0.3 ? smooth(0, 0.3, seconds) : 1 - smooth(end - 0.3, end, seconds);
		double strike = 0;
		for (int i = 0; i < Math.max(1, slots); i++) {
			double d = seconds - CaravanLanterns.delay(i, slots);
			if (d > -0.08 && d < 0.12) {
				strike = Math.max(strike, 1 - Math.abs(d - 0.02) / 0.1);
			}
		}
		return new Arm(w, false, LIGHT_PITCH + 0.25 * strike, -0.25, LIGHT_ROLL, -0.12 * w);
	}

	/** The arm's angle mixed: {@code base} (the arm as it is) towards {@code target} by {@code w}. */
	public static double mix(double base, double target, double w) {
		return base + (target - base) * Math.max(0, Math.min(1, w));
	}

	/** The pitch of a hand at the mouth for a head's pitch (the head's pitch held within ±1.2 like the horn's pose). */
	public static double mouthPitch(double headPitch, double offset) {
		return Math.max(-1.2, Math.min(1.2, headPitch)) + offset;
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

	// ------------------------------------------------------------------ 1.48.1: the gesture follows a complete air (team E)

	/** The air's gesture, quantised: the hand's weight in {@value #AIR_W} steps, the head's pitch in {@value #AIR_H} steps. */
	static final int AIR_W = 16, AIR_H = 64;
	/** The head's pitch range while he whistles an air (radians, negative: up). */
	static final double AIR_HEAD_MIN = -0.12;
	/** Every pose of the air's gesture, made once: the render reads them without allocating anything. */
	private static final Arm[][] AIR_POSES = new Arm[AIR_W + 1][AIR_H + 1];

	static {
		for (int w = 0; w <= AIR_W; w++) {
			for (int h = 0; h <= AIR_H; h++) {
				AIR_POSES[w][h] = new Arm(0.8 * w / AIR_W, true, MOUTH_PITCH + 0.12, MOUTH_YAW, 0, AIR_HEAD_MIN * h / AIR_H);
			}
		}
	}

	/**
	 * The driver whistling a complete air {@code seconds} after its start, for {@code length} seconds: the hand at his lips
	 * at the start (as {@link #tune}), then the head lifted a little and nodding on the air's pulse ({@code nod} seconds a
	 * nod) to its very end, easing at the last note. A pose made once ({@link #AIR_POSES}): nothing allocated per image.
	 */
	public static Arm air(double seconds, double length, double nod) {
		if (!(seconds >= 0) || seconds > length) {
			return Arm.NONE;
		}
		double w = seconds < 0.2 ? smooth(0, 0.2, seconds) : seconds < TUNE_HAND - 0.3 ? 1 : 1 - smooth(TUNE_HAND - 0.3, TUNE_HAND, seconds);
		double in = smooth(0, 0.4, seconds) * (1 - smooth(length - 0.8, length, seconds));
		double period = Math.max(0.3, nod);
		double head = in * (-0.06 + 0.04 * Math.sin(seconds * 2 * Math.PI / period));
		int wi = (int) Math.round(Math.max(0, Math.min(1, w)) * AIR_W);
		int hi = (int) Math.round(Math.max(0, Math.min(1, head / AIR_HEAD_MIN)) * AIR_H);
		return AIR_POSES[wi][hi];
	}
}
