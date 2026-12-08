package fr.medievalships.core.caravan;

import java.util.List;
import java.util.Locale;

import fr.medievalships.core.ShipPose;

/**
 * Caring for the caravan's horse (1.46.0, team A), pure logic (JUnit): what it eats and what a meal gives back, how often it
 * eats and is stroked, the stroke that calms it after a refusal of the spurs, its name, and whether a player's right click
 * lands on the horse rather than on the body.
 *
 * <ul>
 * <li><b>Meals</b> (on foot, a right click on the horse with one of the {@link Food}s in hand): an apple, a carrot, sugar or
 * wheat brings back one spur; a hay bale all of them; a golden carrot (or a golden apple) all of them and one more, spent
 * first, until it is used; and the bond grows ({@link Food#bond}). One meal every {@code caravanes.mealCooldownSeconds}:
 * sooner, the horse is not hungry and the food is kept.</li>
 * <li><b>Strokes</b> (the key "Flatter le cheval", driving): one every {@code caravanes.petCooldownSeconds}; right after a
 * refusal of the spurs (within {@link #CALM_TICKS}), a stroke calms the horse and the next spur comes back twice as fast
 * ({@link CaravanSpurs#hasten}).</li>
 * </ul>
 */
public final class HorseCare {
	/** A stroke this soon after a refusal of the spurs calms the horse (ticks). */
	public static final int CALM_TICKS = 200;
	public static final double DEFAULT_PET_COOLDOWN = 6.0, DEFAULT_MEAL_COOLDOWN = 15.0;
	/** The longest name (characters). */
	public static final int NAME_MAX = 24;
	/** How far a player reaches the horse with his food (blocks, from his eyes). */
	public static final double REACH = 5.0;

	/** What the horse eats: the item's id, the spurs it brings back, the bond it gives (times {@code caravanes.bondPerMeal}). */
	public enum Food {
		APPLE("minecraft:apple", 1, false, 1.0),
		CARROT("minecraft:carrot", 1, false, 1.0),
		SUGAR("minecraft:sugar", 1, false, 0.75),
		WHEAT("minecraft:wheat", 1, false, 0.75),
		HAY("minecraft:hay_block", ALL, false, 1.5),
		GOLDEN_CARROT("minecraft:golden_carrot", ALL, true, 2.0),
		GOLDEN_APPLE("minecraft:golden_apple", ALL, true, 3.0);

		/** The item's id. */
		public final String item;
		/** Spurs brought back ({@link HorseCare#ALL}: all of them). */
		public final int spurs;
		/** One more spur, spent first, until it is used. */
		public final boolean bonusSpur;
		/** The bond it gives, times {@code caravanes.bondPerMeal}. */
		public final double bond;

		Food(String item, int spurs, boolean bonusSpur, double bond) {
			this.item = item;
			this.spurs = spurs;
			this.bonusSpur = bonusSpur;
			this.bond = bond;
		}

		/** The food of an item id ("minecraft:carrot"), or null when the horse does not eat it. */
		public static Food of(String itemId) {
			if (itemId == null) {
				return null;
			}
			String id = itemId.contains(":") ? itemId : "minecraft:" + itemId;
			for (Food f : values()) {
				if (f.item.equals(id)) {
					return f;
				}
			}
			return null;
		}

		/** By its ordinal (synced), or null. */
		public static Food byOrdinal(int ordinal) {
			Food[] all = values();
			return ordinal >= 0 && ordinal < all.length ? all[ordinal] : null;
		}
	}

	/** {@link Food#spurs}: every spur. */
	public static final int ALL = 99;

	private HorseCare() {
	}

	/** Ticks of a duration in seconds (at least one). */
	public static int ticks(double seconds) {
		return Math.max(1, (int) Math.round(seconds * 20));
	}

	/** Has the cooldown since {@code last} (a tick, {@link Long#MIN_VALUE}: never) passed at {@code now}? */
	public static boolean ready(long now, long last, int cooldownTicks) {
		return last == Long.MIN_VALUE || now - last >= cooldownTicks || now < last;
	}

	/** Ticks left of a cooldown (0: ready). */
	public static int left(long now, long last, int cooldownTicks) {
		return ready(now, last, cooldownTicks) ? 0 : (int) (cooldownTicks - (now - last));
	}

	/** Does a stroke at {@code now} calm a horse that refused the spurs at {@code refusedAt} (-1: never)? */
	public static boolean calms(long now, long refusedAt) {
		return refusedAt >= 0 && now >= refusedAt && now - refusedAt <= CALM_TICKS;
	}

	/**
	 * A meal given to the spurs: those it brings back, and the bonus spur of a golden one.
	 *
	 * @return the spurs that came back (the bonus one included)
	 */
	public static int feed(CaravanSpurs spurs, Food food) {
		int before = spurs.available() + spurs.bonus();
		if (food.spurs >= ALL) {
			spurs.refillAll();
		} else {
			spurs.refill(food.spurs);
		}
		if (food.bonusSpur && spurs.max() > 0) {
			spurs.addBonus();
		}
		return spurs.available() + spurs.bonus() - before;
	}

	/**
	 * A clean name: no formatting codes nor control characters, spaces tidied, at most {@value #NAME_MAX} characters; ""
	 * for none.
	 */
	public static String cleanName(String raw) {
		if (raw == null) {
			return "";
		}
		StringBuilder sb = new StringBuilder();
		boolean space = false;
		for (int i = 0; i < raw.length(); i++) {
			char c = raw.charAt(i);
			if (c == '§') {
				i++; // a formatting code and its letter
				continue;
			}
			if (Character.isWhitespace(c) || Character.isISOControl(c)) {
				space = sb.length() > 0;
				continue;
			}
			if (space) {
				sb.append(' ');
				space = false;
			}
			sb.append(c);
		}
		String s = sb.toString();
		if (s.length() > NAME_MAX) {
			s = s.substring(0, NAME_MAX).trim();
		}
		return s;
	}

	/** The words that clear the name in {@code /caravane nom}. */
	public static boolean clears(String word) {
		String w = word == null ? "" : word.trim().toLowerCase(Locale.ROOT);
		return w.equals("-") || w.equals("aucun") || w.equals("effacer");
	}

	/**
	 * Does a look from the eye along {@code dir} (world, any length) reach the horse first, within {@code reach} blocks? The
	 * nearest box the ray enters decides: one of the horse's ({@link CaravanHull.OBox#body} false) or one of the body's.
	 */
	public static boolean looksAtHorse(List<CaravanHull.OBox> boxes, double ex, double ey, double ez, double dx, double dy, double dz, double reach) {
		double len = Math.sqrt(dx * dx + dy * dy + dz * dz);
		if (!(len > 1e-9) || boxes == null) {
			return false;
		}
		double ux = dx / len, uy = dy / len, uz = dz / len;
		double best = Double.MAX_VALUE;
		boolean horse = false;
		for (CaravanHull.OBox b : boxes) {
			double t = enter(b, ex, ey, ez, ux, uy, uz, b.body() ? 0 : HORSE_PAD);
			if (t >= 0 && t <= reach && t < best) {
				best = t;
				horse = !b.body();
			}
		}
		return horse;
	}

	/** The horse's boxes widened by this much (blocks) and down to the ground: a click on its legs or its mane counts. */
	static final double HORSE_PAD = 0.2;

	/**
	 * Where a ray (unit direction) enters an oriented box (0 when it starts inside), -1 when it misses it; {@code pad} > 0
	 * widens it sideways and lengthwise and takes it down to its pose's ground (the horse's legs).
	 */
	static double enter(CaravanHull.OBox b, double ex, double ey, double ez, double ux, double uy, double uz, double pad) {
		ShipPose p = b.pose();
		double[] o = p.toLocal(ex, ey, ez);
		double[] d = p.dirToLocal(ux, uy, uz);
		double[] lo = {Math.min(b.x1(), b.x2()) - pad, Math.min(b.y1(), b.y2()), Math.min(b.z1(), b.z2()) - pad};
		double[] hi = {Math.max(b.x1(), b.x2()) + pad, Math.max(b.y1(), b.y2()) + pad, Math.max(b.z1(), b.z2()) + pad};
		if (pad > 0) {
			lo[1] = Math.min(lo[1], 0);
		}
		double tMin = 0, tMax = Double.MAX_VALUE;
		for (int a = 0; a < 3; a++) {
			if (Math.abs(d[a]) < 1e-12) {
				if (o[a] < lo[a] || o[a] > hi[a]) {
					return -1;
				}
				continue;
			}
			double t1 = (lo[a] - o[a]) / d[a], t2 = (hi[a] - o[a]) / d[a];
			if (t1 > t2) {
				double s = t1;
				t1 = t2;
				t2 = s;
			}
			tMin = Math.max(tMin, t1);
			tMax = Math.min(tMax, t2);
			if (tMin > tMax) {
				return -1;
			}
		}
		return tMin;
	}
}
