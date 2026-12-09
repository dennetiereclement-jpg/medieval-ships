package fr.medievalships.core.caravan;

/**
 * The lanterns lit at dusk (1.46.0, team C, pure logic). By day the outside lanterns are out (their glass does not glow);
 * when the light of the sky falls (dusk, a thunderstorm, a cave or a roof above), the driver lights them, one after the
 * other in about a second (a gesture, the striker's sound); at dawn he puts them out. The lantern inside is lit while
 * somebody sits inside at night. {@code caravanes.lanternsAuto} false: always lit, as in 1.45.0.
 *
 * <p>The light of the sky at the caravan is {@code sky light - ambient darkness} (0..15: 15 at noon in the open, about 10
 * under a thunderstorm, 4 at night, low under a roof). They are lit at {@value #LIGHT_AT} or below and put out at
 * {@value #OUT_AT} or above (between the two they stay as they are: no flickering at the edge).
 */
public final class CaravanLanterns {
	/** The light of the sky at which the lanterns are lit (or below), and put out (or above). */
	public static final int LIGHT_AT = 10, OUT_AT = 12;
	/** The first lantern is lit so long after the decision (seconds), the others one after the other, all in about a second. */
	public static final double FIRST = 0.35, SPAN = 1.0, STEP_MAX = 0.3;
	/** How long a lantern's flame takes to grow or die (seconds). */
	public static final double FADE = 0.2;
	/** Synced bits: the outside lanterns lit, the inside one lit, and why they changed last ({@link Cause}). */
	public static final int OUTSIDE = 1, INSIDE = 2;

	/** Why the outside lanterns changed last: the words that go with it ({@link CaravanChatter.Situation#DUSK}...). */
	public enum Cause {
		NONE, DUSK, DAWN, DARK
	}

	private CaravanLanterns() {
	}

	/** The light of the sky at the caravan (0..15). */
	public static int skyLight(int skyLightLevel, int ambientDarkness) {
		return Math.max(0, Math.min(15, skyLightLevel - Math.max(0, ambientDarkness)));
	}

	/**
	 * The same, the clock besides: from {@value #NIGHT_FROM} to {@value #NIGHT_TO} (ticks of the day) it is night whatever
	 * the world says of its darkness (4 at most). {@code timeOfDay} negative: the clock is not known (a dimension without
	 * days).
	 */
	public static int skyLight(int skyLightLevel, int ambientDarkness, long timeOfDay) {
		int s = skyLight(skyLightLevel, ambientDarkness);
		if (timeOfDay >= 0) {
			long t = timeOfDay % 24000L;
			if (t >= NIGHT_FROM && t <= NIGHT_TO) {
				s = Math.min(s, 4);
			}
		}
		return s;
	}

	/** Night by the clock (ticks of the day). */
	public static final long NIGHT_FROM = 12900, NIGHT_TO = 23100;

	/**
	 * Are the outside lanterns to be lit now?
	 *
	 * @param auto     {@code caravanes.lanternsAuto} (false: always lit)
	 * @param lit      are they lit now
	 * @param skyLight the light of the sky at the caravan ({@link #skyLight})
	 */
	public static boolean outside(boolean auto, boolean lit, int skyLight) {
		if (!auto) {
			return true;
		}
		return lit ? skyLight < OUT_AT : skyLight <= LIGHT_AT;
	}

	/** Is the lantern inside to be lit: always without {@code lanternsAuto}; else while it is dark and somebody sits inside. */
	public static boolean inside(boolean auto, boolean dark, boolean seatedInside) {
		return !auto || dark && seatedInside;
	}

	/** Why they change now: dusk or dawn by the time of day (ticks of the day, 0..24000), else the dark (a storm, a roof). */
	public static Cause cause(boolean lighting, long timeOfDay) {
		long t = Math.floorMod(timeOfDay, 24000L);
		if (lighting) {
			return t >= 11000 && t <= 14500 ? Cause.DUSK : Cause.DARK;
		}
		return t >= 21500 || t <= 1500 ? Cause.DAWN : Cause.DARK;
	}

	/** The synced bits of a state. */
	public static int pack(boolean outside, boolean inside, Cause cause) {
		return (outside ? OUTSIDE : 0) | (inside ? INSIDE : 0) | (cause == null ? 0 : cause.ordinal()) << 2;
	}

	public static boolean outsideLit(int packed) {
		return (packed & OUTSIDE) != 0;
	}

	public static boolean insideLit(int packed) {
		return (packed & INSIDE) != 0;
	}

	public static Cause cause(int packed) {
		int c = (packed >> 2) & 3;
		return Cause.values()[c];
	}

	/** When lantern {@code slot} of {@code slots} changes, after the decision (seconds): one after the other, all in about a second. */
	public static double delay(int slot, int slots) {
		int n = Math.max(1, slots);
		double step = n <= 1 ? 0 : Math.min(STEP_MAX, SPAN / (n - 1));
		return FIRST + Math.max(0, Math.min(n - 1, slot)) * step;
	}

	/** How long the whole lighting takes (seconds): the last lantern's turn and its flame. */
	public static double duration(int slots) {
		return delay(slots - 1, slots) + FADE;
	}

	/**
	 * How much lantern {@code slot} glows {@code age} seconds after the lanterns were lit ({@code lit}) or put out (0 out ..
	 * 1 lit): its turn comes, then its flame grows (or dies) in {@value #FADE} s. A change seen late (a huge age) is done.
	 */
	public static double glow(boolean lit, double age, int slot, int slots) {
		double k = age >= 1e6 || Double.isNaN(age) ? 1 : Math.max(0, Math.min(1, (age - delay(slot, slots)) / FADE));
		return lit ? k : 1 - k;
	}

	/** Is lantern {@code slot} lit (its flame more than half grown)? */
	public static boolean slotLit(boolean lit, double age, int slot, int slots) {
		return glow(lit, age, slot, slots) >= 0.5;
	}

	// ---- 1.48.1 (team F): lit in every case

	/**
	 * 1.48.1: a dimension where it is always dark for the lanterns, whatever its clock and its light engine say: the Nether
	 * (no sky), the End (an endless night). Elsewhere (the overworld, a dimension of a mod) the sky's light decides.
	 */
	public static boolean alwaysDark(String dimension) {
		return "minecraft:the_nether".equals(dimension) || "minecraft:the_end".equals(dimension);
	}

	/**
	 * 1.48.1: the light of the sky at the caravan in a dimension ({@link #skyLight(int, int, long)}), 0 where it is always
	 * dark ({@link #alwaysDark}; a dimension of a mod without a sky reads 0 from its light engine anyway).
	 */
	public static int skyLight(String dimension, int skyLightLevel, int ambientDarkness, long timeOfDay) {
		return alwaysDark(dimension) ? 0 : skyLight(skyLightLevel, ambientDarkness, timeOfDay);
	}

	/**
	 * 1.48.1: the windows of the body ({@code glow} panes outside, {@code CaravanShades#windows}): out by day, glowing at night,
	 * with the outside lanterns (the last of them: when the whole caravan is lit). 1 lit .. 0 out.
	 */
	public static double windows(boolean lit, double age, int slots) {
		int n = Math.max(1, slots);
		return glow(lit, age, n - 1, n);
	}
}
