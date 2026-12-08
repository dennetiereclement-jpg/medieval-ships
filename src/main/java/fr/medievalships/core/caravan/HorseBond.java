package fr.medievalships.core.caravan;

/**
 * The bond between an owner and his caravan's horse (1.46.0, team A, "like in Zelda"), pure arithmetic (JUnit): from 0 to
 * {@value #MAX_HEARTS} hearts. Points come from the road driven together (the owner on the driver's bench), the strokes on
 * the neck and the meals; a heart fills when the points reach its threshold ({@code caravanes.bondHearts}). The bond never
 * goes down: points are only ever added, and a heart reached stays reached even if the thresholds are raised later.
 *
 * <p>Its rewards are bonuses only ({@link #whistleBonus}, {@link #spurBonus}, {@link #rechargeFactor}, {@link #greets}): 2
 * hearts, the whistle heard 16 blocks farther; 3, one more spur; 4, the spurs come back 20 % faster; 5, the horse greets its
 * owner coming near.
 */
public final class HorseBond {
	public static final int MAX_HEARTS = 5;
	/** The points each heart needs (cumulative), by default. */
	public static final double[] DEFAULT_HEARTS = {25, 75, 160, 300, 500};
	/** Points per block driven together, per stroke, per meal (a simple one: an apple, a carrot...). */
	public static final double DEFAULT_PER_BLOCK = 0.05, DEFAULT_PER_PET = 1.5, DEFAULT_PER_MEAL = 4.0;
	/** The hearts each bonus needs. */
	public static final int WHISTLE_HEARTS = 2, SPUR_HEARTS = 3, RECHARGE_HEARTS = 4, GREET_HEARTS = 5;
	/** The bonuses' default values: blocks of whistle, spurs, share of the recharge time saved. */
	public static final double DEFAULT_WHISTLE_BONUS = 16, DEFAULT_RECHARGE_CUT = 0.2;
	public static final int DEFAULT_SPUR_BONUS = 1;

	private double points;
	private int hearts;
	/** The hearts gained by the last {@link #add} (the HUD's flash, the driver's words). */
	private int lastGained;

	public HorseBond() {
	}

	public HorseBond(double points, int hearts) {
		this.points = Double.isFinite(points) ? Math.max(0, points) : 0;
		this.hearts = Math.max(0, Math.min(MAX_HEARTS, hearts));
	}

	/** The points so far. */
	public double points() {
		return points;
	}

	/** The hearts reached so far (0..5), whatever the thresholds now. */
	public int hearts() {
		return hearts;
	}

	/** The hearts gained by the last {@link #add} (0 most of the time). */
	public int lastGained() {
		return lastGained;
	}

	/**
	 * Adds points (a negative or NaN amount adds nothing: the bond never goes down) and returns the hearts gained by them.
	 *
	 * @param thresholds the points of each heart ({@link #sanitize}d)
	 */
	public int add(double amount, double[] thresholds) {
		lastGained = 0;
		if (amount > 0 && Double.isFinite(amount)) {
			points += amount;
		}
		int now = Math.max(hearts, heartsAt(points, thresholds));
		lastGained = now - hearts;
		hearts = now;
		return lastGained;
	}

	/** Sets the points (the API, the tests, an admin): never below what it has; returns the hearts gained. */
	public int raiseTo(double total, double[] thresholds) {
		return add(total - points, thresholds);
	}

	/** How far the next heart has filled, 0..1 (0 at five hearts). */
	public double progress(double[] thresholds) {
		if (hearts >= MAX_HEARTS) {
			return 0;
		}
		double[] t = sanitize(thresholds);
		double from = hearts == 0 ? 0 : t[hearts - 1], to = t[hearts];
		if (points >= to) {
			return 1;
		}
		return Math.max(0, Math.min(1, (points - from) / Math.max(1e-6, to - from)));
	}

	/** The hearts and the next one's fill as one number (synced to the clients): 2.4 = two hearts and the third 40 % full. */
	public double level(double[] thresholds) {
		return hearts + (hearts >= MAX_HEARTS ? 0 : progress(thresholds));
	}

	/** The hearts that so many points give. */
	public static int heartsAt(double points, double[] thresholds) {
		double[] t = sanitize(thresholds);
		int h = 0;
		while (h < MAX_HEARTS && points >= t[h] - 1e-9) {
			h++;
		}
		return h;
	}

	/** The points a heart needs (1..5), from the thresholds. */
	public static double threshold(int heart, double[] thresholds) {
		return sanitize(thresholds)[Math.max(1, Math.min(MAX_HEARTS, heart)) - 1];
	}

	/**
	 * Five positive thresholds, each above the previous one (a missing or wrong one takes the default, or follows the
	 * previous one).
	 */
	public static double[] sanitize(double[] thresholds) {
		double[] out = new double[MAX_HEARTS];
		double last = 0;
		for (int i = 0; i < MAX_HEARTS; i++) {
			double v = thresholds != null && i < thresholds.length ? thresholds[i] : Double.NaN;
			if (!(v > 0) || !Double.isFinite(v)) {
				v = DEFAULT_HEARTS[i];
			}
			v = Math.min(1e7, v);
			if (v <= last) {
				v = last + Math.max(1, DEFAULT_HEARTS[i] - (i == 0 ? 0 : DEFAULT_HEARTS[i - 1]));
			}
			out[i] = v;
			last = v;
		}
		return out;
	}

	/** Are these thresholds already clean (no need to replace them)? */
	public static boolean clean(double[] thresholds) {
		if (thresholds == null || thresholds.length != MAX_HEARTS) {
			return false;
		}
		double[] s = sanitize(thresholds);
		for (int i = 0; i < MAX_HEARTS; i++) {
			if (s[i] != thresholds[i]) {
				return false;
			}
		}
		return true;
	}

	// ------------------------------------------------------------------ the bonuses (only bonuses)

	/** The whistle's extra range (blocks): {@code bonus} from {@value #WHISTLE_HEARTS} hearts. */
	public static double whistleBonus(int hearts, double bonus) {
		return hearts >= WHISTLE_HEARTS ? Math.max(0, bonus) : 0;
	}

	/** The extra spurs: {@code bonus} from {@value #SPUR_HEARTS} hearts. */
	public static int spurBonus(int hearts, int bonus) {
		return hearts >= SPUR_HEARTS ? Math.max(0, bonus) : 0;
	}

	/** The multiplier of a spur's recharge time: {@code 1 - cut} from {@value #RECHARGE_HEARTS} hearts (never below 0.2). */
	public static double rechargeFactor(int hearts, double cut) {
		return hearts >= RECHARGE_HEARTS ? Math.max(0.2, 1 - Math.max(0, cut)) : 1;
	}

	/** Does the horse greet its owner coming near ({@value #GREET_HEARTS} hearts)? */
	public static boolean greets(int hearts, boolean setting) {
		return setting && hearts >= GREET_HEARTS;
	}

	/** "♥♥♡♡♡": the hearts as text (the command {@code /caravane cheval}). */
	public static String heartsText(int hearts) {
		StringBuilder sb = new StringBuilder(MAX_HEARTS);
		for (int i = 0; i < MAX_HEARTS; i++) {
			sb.append(i < hearts ? '♥' : '♡');
		}
		return sb.toString();
	}
}
