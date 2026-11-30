package fr.medievalships.core;

/**
 * How the necromantic decorations move and glow (1.36.0), as pure functions of the time, drawn by the client only
 * (nothing computed per tick on the server, no entity): the bones {@code float_<n>} hover up and down slowly while turning
 * slowly about the vertical, the bones {@code spin_<n>} turn slowly, the glowing cubes ({@code glow*}) of the bones
 * {@code pulse_<n>} pulse slowly in brightness. Every decoration has its own phase (from its position, {@link #phase}) and
 * every bone its own offset (from its number), so that two decorations side by side never move in step. Also the pace
 * of the client effects: particles at the {@code fx_*} points (a few per second at most per decoration) and ambient
 * sounds far apart.
 */
public final class NecroAnimation {
	private NecroAnimation() {
	}

	/** Height of the hovering, up and down from the rest position (blocks: two and a half pixels). */
	public static final double FLOAT_AMPLITUDE = 0.16;
	/** Period of one hover up and down (seconds). */
	public static final double FLOAT_PERIOD = 4.5;
	/** Turning speed of a hovering bone (degrees per second: a turn in about 30 s). */
	public static final double FLOAT_DPS = 12.0;
	/** Turning speed of a {@code spin_*} bone (degrees per second: a turn in about 20 s). */
	public static final double SPIN_DPS = 18.0;
	/** Period of a pulse of the glowing cubes (seconds). */
	public static final double PULSE_PERIOD = 3.2;
	/** Brightness of the pulsing glow at its lowest and at its highest (1 = the texture's full colour). */
	public static final double PULSE_MIN = 0.45, PULSE_MAX = 1.0;
	/** Phase offset between two bones of consecutive numbers ({@code float_1}, {@code float_2}...), radians. */
	public static final double BONE_PHASE_STEP = 2.39996; // the golden angle: never two bones in step

	/** At most this many particles per second from one decoration (all its points together), particles set to "all". */
	public static final double MAX_PARTICLES_PER_SECOND = 3.0;
	/** Ambient sound of a decoration: one now and then, between these two intervals (ticks: 25 s to 75 s). */
	public static final int SOUND_MIN_TICKS = 500, SOUND_MAX_TICKS = 1500;

	/** The phase of a decoration (radians, [0, 2 pi)) from its anchor block: the same on every client, different for neighbours. */
	public static double phase(int x, int y, int z) {
		long h = x * 73856093L ^ y * 19349663L ^ z * 83492791L;
		h ^= h >>> 13;
		h *= 0x5bd1e995L;
		h ^= h >>> 15;
		return (h & 0xFFFF) / 65536.0 * Math.PI * 2;
	}

	/** The phase of bone number {@code n} of a decoration of phase {@code phase} (radians). */
	public static double bonePhase(double phase, int n) {
		return phase + n * BONE_PHASE_STEP;
	}

	/** Height of a hovering bone above its rest position (blocks) at {@code seconds}: within +- {@link #FLOAT_AMPLITUDE}. */
	public static double floatOffset(double seconds, double phase) {
		return FLOAT_AMPLITUDE * Math.sin(2 * Math.PI * seconds / FLOAT_PERIOD + phase);
	}

	/** Turn of a hovering bone about the vertical (degrees, [0, 360)) at {@code seconds}. */
	public static double floatYaw(double seconds, double phase) {
		return wrap(FLOAT_DPS * seconds + Math.toDegrees(phase));
	}

	/** Turn of a spinning bone about the vertical (degrees, [0, 360)) at {@code seconds}. */
	public static double spinYaw(double seconds, double phase) {
		return wrap(SPIN_DPS * seconds + Math.toDegrees(phase));
	}

	/** Brightness of a pulsing glow at {@code seconds}: from {@link #PULSE_MIN} to {@link #PULSE_MAX}, smoothly. */
	public static double pulse(double seconds, double phase) {
		double s = 0.5 + 0.5 * Math.sin(2 * Math.PI * seconds / PULSE_PERIOD + phase);
		return PULSE_MIN + (PULSE_MAX - PULSE_MIN) * s * s * (3 - 2 * s);
	}

	/** The vertex colour (ARGB, opaque grey) that draws a glow at a brightness from 0 to 1. */
	public static int tint(double brightness) {
		int c = (int) Math.round(255 * Math.max(0.0, Math.min(1.0, brightness)));
		return 0xFF000000 | c << 16 | c << 8 | c;
	}

	/**
	 * Chance per client tick that one emission point emits a particle, so that the whole decoration ({@code points} points)
	 * gives at most {@link #MAX_PARTICLES_PER_SECOND} particles a second with the particles set to "all" (mode 0), 40 % of
	 * that set to "decreased" (mode 1) and none set to "minimal" (mode 2). {@code weight} (0-1) lowers the rate of a
	 * discreet kind of point.
	 */
	public static double chancePerTick(int points, int particlesMode, double weight) {
		if (points <= 0 || particlesMode >= 2) {
			return 0;
		}
		double perSecond = MAX_PARTICLES_PER_SECOND * Math.max(0.0, Math.min(1.0, weight)) * (particlesMode == 1 ? 0.4 : 1.0);
		return Math.min(1.0, perSecond / 20.0 / points);
	}

	/** The interval before the next ambient sound (ticks) for a random number in [0, 1). */
	public static int soundInterval(double random) {
		double r = Math.max(0.0, Math.min(1.0, random));
		return SOUND_MIN_TICKS + (int) Math.round((SOUND_MAX_TICKS - SOUND_MIN_TICKS) * r);
	}

	private static double wrap(double deg) {
		double w = deg % 360.0;
		return w < 0 ? w + 360.0 : w;
	}
}
