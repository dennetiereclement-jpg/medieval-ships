package fr.medievalships.core;

/**
 * How the necromantic decorations move and glow (1.36.0), as pure functions of the time, drawn by the client only
 * (nothing computed per tick on the server, no entity): the bones {@code float_<n>} hover up and down slowly while turning
 * slowly about the vertical, the bones {@code spin_<n>} turn slowly, the glowing cubes ({@code glow*}) of the bones
 * {@code pulse_<n>} pulse slowly in brightness. 1.37.0 (the jungle decorations and the new necromantic ones, same
 * renderer): {@code sway_<n>} swings like a pendulum about its pivot, {@code wave_<n>} / {@code wavez_<n>} wave like cloth
 * about the X / Z axis, {@code flicker_<n>} stretches like a flame while its glowing cubes flicker, {@code bob_<n>} bobs
 * up and down, {@code flip_<name>_f<k>} shows one frame at a time ({@link Motion}, {@link #flipFrame}). Every decoration
 * has its own phase (from its position, {@link #phase}) and every bone its own offset (from its number), so that two
 * decorations side by side never move in step. Also the pace of the client effects: particles at the {@code fx_*} points
 * (a few per second at most per decoration) and ambient sounds far apart.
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

	// ---- 1.37.0: swinging, waving, flickering, bobbing and frame-by-frame bones (the jungle decorations and the new
	// necromantic ones), still pure functions of the time and of the decoration's phase

	/** How an animated bone moves, from the start of its name (the contract of the model generators). */
	public enum Motion {
		/** {@code float_<n>}: hovers up and down slowly while turning about the vertical. */
		FLOAT("float_"),
		/** {@code spin_<n>}: turns slowly about the vertical. */
		SPIN("spin_"),
		/** {@code pulse_<n>}: its glowing cubes pulse slowly in brightness. */
		PULSE("pulse_"),
		/** {@code sway_<n>}: swings like a pendulum about its pivot (the hook, at the top): lanterns, a hanging cage, a rope. */
		SWAY("sway_"),
		/** {@code wave_<n>}: cloth or a vine waving about its pivot (its top edge), about the X axis. */
		WAVE("wave_"),
		/** {@code wavez_<n>}: the same about the Z axis (cloth hanging in the z-y plane). */
		WAVEZ("wavez_"),
		/** {@code flicker_<n>}: a candle or lantern flame: stretched up and down irregularly, its glowing cubes flickering fast. */
		FLICKER("flicker_"),
		/** {@code bob_<n>}: bobs up and down a little (water surface, lily pads). */
		BOB("bob_");

		public final String prefix;

		Motion(String prefix) {
			this.prefix = prefix;
		}

		/** Does this motion give its glowing cubes an animated brightness ({@link #pulse} or {@link #flickerBrightness})? */
		public boolean glows() {
			return this == PULSE || this == FLICKER;
		}
	}

	/** The motion of a bone's name ({@code sway_2} is {@link Motion#SWAY}, {@code wavez_1} {@link Motion#WAVEZ}), or null. */
	public static Motion motionOf(String bone) {
		if (bone == null) {
			return null;
		}
		for (Motion m : Motion.values()) {
			if (bone.startsWith(m.prefix)) {
				return m;
			}
		}
		return null;
	}

	/**
	 * The kinds of particle points of the contract: the empty bones {@code fx_<kind>_<n>} (1.36.0: rise, smoke, drip, spore,
	 * soul; 1.37.0: mist, bubble, flame, leaf, insect, glint).
	 */
	public static final java.util.List<String> FX_KINDS = java.util.List.of("rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame",
			"leaf", "insect", "glint");

	/** The kind of a particle point's name ({@code fx_flame_2} gives {@code "flame"}), or null. */
	public static String fxKind(String bone) {
		if (bone == null || !bone.startsWith("fx_")) {
			return null;
		}
		for (String k : FX_KINDS) {
			String p = "fx_" + k;
			if (bone.equals(p) || bone.startsWith(p + "_")) {
				return k;
			}
		}
		return null;
	}

	/** A pendulum's swing about the horizontal axis of the front (Z): within +- this (degrees)... */
	public static final double SWAY_Z_DEGREES = 5.0;
	/** ...and about the side axis (X): within +- this (degrees), a quarter period behind: a slow ellipse. */
	public static final double SWAY_X_DEGREES = 2.0;
	/** Period of one swing (seconds). */
	public static final double SWAY_PERIOD = 3.0;
	/** Cloth or vine waving: within +- this (degrees) about its top edge... */
	public static final double WAVE_DEGREES = 5.0;
	/** ...one beat in this period (seconds), with its second harmonic for a less mechanical motion. */
	public static final double WAVE_PERIOD = 2.2;
	/** A flame's vertical stretch: its height scaled within 1 +- this. */
	public static final double FLICKER_STRETCH = 0.14;
	/** A flame's glow: its brightness from this to 1, changing several times a second. */
	public static final double FLICKER_MIN = 0.62;
	/** Bobbing: up and down by this much (blocks: half a pixel)... */
	public static final double BOB_AMPLITUDE = 0.5 / 16.0;
	/** ...in this period (seconds). */
	public static final double BOB_PERIOD = 3.0;
	/** Frame-by-frame bones: this many frames a second. */
	public static final double FLIP_FPS = 5.0;
	/**
	 * How far a swinging, waving, flickering or bobbing bone may leave the decoration's extent (blocks): the margin of the
	 * view culling (a few degrees about a pivot a few blocks away).
	 */
	public static final double MOTION_MARGIN = 0.45;

	/** A pendulum's swing about the Z axis (degrees) at {@code seconds}: within +- {@link #SWAY_Z_DEGREES}. */
	public static double swayZ(double seconds, double phase) {
		return SWAY_Z_DEGREES * Math.sin(2 * Math.PI * seconds / SWAY_PERIOD + phase);
	}

	/** A pendulum's swing about the X axis (degrees): within +- {@link #SWAY_X_DEGREES}, a quarter period behind the Z swing. */
	public static double swayX(double seconds, double phase) {
		return SWAY_X_DEGREES * Math.sin(2 * Math.PI * seconds / SWAY_PERIOD + phase - Math.PI / 2);
	}

	/**
	 * Cloth or a vine waving about its top edge (degrees) at {@code seconds}: the main beat ({@link #WAVE_PERIOD}) and a
	 * fifth of its second harmonic, within +- {@link #WAVE_DEGREES}.
	 */
	public static double wave(double seconds, double phase) {
		double w = 2 * Math.PI * seconds / WAVE_PERIOD + phase;
		return WAVE_DEGREES * (0.8 * Math.sin(w) + 0.2 * Math.sin(2 * w + 1.3));
	}

	/** The irregular noise of a flame, in [-1, 1]: three beats of unrelated frequencies. */
	private static double flameNoise(double seconds, double phase, double f1, double f2, double f3) {
		return (Math.sin(2 * Math.PI * f1 * seconds + phase) + 0.6 * Math.sin(2 * Math.PI * f2 * seconds + 2.1 * phase + 0.7)
				+ 0.35 * Math.sin(2 * Math.PI * f3 * seconds + 3.3 * phase + 1.9)) / 1.95;
	}

	/** A flame's height scale at {@code seconds}: within 1 +- {@link #FLICKER_STRETCH}, irregular. */
	public static double flickerStretch(double seconds, double phase) {
		return 1.0 + FLICKER_STRETCH * flameNoise(seconds, phase, 1.7, 4.3, 9.1);
	}

	/** A flame's glow at {@code seconds}: from {@link #FLICKER_MIN} to 1, flickering several times a second. */
	public static double flickerBrightness(double seconds, double phase) {
		double n = flameNoise(seconds, phase, 6.1, 11.3, 17.9);
		return FLICKER_MIN + (1.0 - FLICKER_MIN) * (0.5 + 0.5 * n);
	}

	/** Height of a bobbing bone above its rest position (blocks) at {@code seconds}: within +- {@link #BOB_AMPLITUDE}. */
	public static double bobOffset(double seconds, double phase) {
		return BOB_AMPLITUDE * Math.sin(2 * Math.PI * seconds / BOB_PERIOD + phase);
	}

	/**
	 * The frame shown of a frame-by-frame group of {@code frames} frames ({@code flip_<name>_f0} to {@code f<frames-1>}):
	 * {@link #FLIP_FPS} frames a second from the decoration's own phase when {@code animate}, else frame 0 (far away or
	 * still). Always in [0, frames), 0 for an empty group.
	 */
	public static int flipFrame(double seconds, double phase, int frames, boolean animate) {
		if (frames <= 1 || !animate) {
			return 0;
		}
		double start = phase / (2 * Math.PI) * frames;
		return Math.floorMod((long) Math.floor(seconds * FLIP_FPS + start), frames);
	}

	/**
	 * The group of a frame-by-frame bone's name ({@code flip_eau_f2} gives {@code "eau"}, {@code flip_runes_cercle_f0}
	 * {@code "runes_cercle"}), or null when the name is not {@code flip_<name>_f<k>}.
	 */
	public static String flipGroup(String bone) {
		int k = flipIndex(bone);
		return k < 0 ? null : bone.substring("flip_".length(), bone.lastIndexOf("_f"));
	}

	/** The frame number of a frame-by-frame bone's name ({@code flip_eau_f2} gives 2), or -1 when it is not one. */
	public static int flipIndex(String bone) {
		if (bone == null || !bone.startsWith("flip_")) {
			return -1;
		}
		// a name of at least one character between "flip_" and the last "_f", then one to three digits
		int i = bone.lastIndexOf("_f");
		if (i < "flip_".length() + 1) {
			return -1;
		}
		String digits = bone.substring(i + 2);
		if (digits.isEmpty() || digits.length() > 3) {
			return -1;
		}
		for (int c = 0; c < digits.length(); c++) {
			if (!Character.isDigit(digits.charAt(c))) {
				return -1;
			}
		}
		return Integer.parseInt(digits);
	}

	private static double wrap(double deg) {
		double w = deg % 360.0;
		return w < 0 ? w + 360.0 : w;
	}
}
