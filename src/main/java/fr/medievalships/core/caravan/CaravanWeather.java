package fr.medievalships.core.caravan;

/**
 * The weather on a caravan (1.46.0, team C, pure logic): the snow piling up on its roof and luggage, the wet look of its body
 * under the rain, the mud on its wheels and the bottom of its body. Three levels from 0 to 1 that move slowly, worked out by
 * the server from what the caravan goes through ({@link Conditions}) and sent to the clients as one number ({@link #pack}):
 * the clients only draw them (a white layer on the roof boxes, a tint).
 *
 * <ul>
 * <li><b>snow</b>: up in {@value #SNOW_UP_SECONDS} s under the snow, or in a cold country; melts in
 * {@value #SNOW_MELT_SECONDS} s anywhere warmer, in the sun or under the rain (three times faster in a burning country: the
 * Nether); under a roof, it only melts (where it is warm);</li>
 * <li><b>wet</b>: up in {@value #WET_UP_SECONDS} s under the rain or in water (a ford), dries in {@value #DRY_SECONDS} s
 * afterwards (the snow does not wet it);</li>
 * <li><b>mud</b>: up as the team travels on mud, on wet earth (earth under the rain) or through a muddy ford (full after
 * {@value #MUD_FULL_BLOCKS} blocks), washed off by clear water ({@value #MUD_WASH_WATER_SECONDS} s in a ford) or by the rain
 * ({@value #MUD_WASH_RAIN_SECONDS} s), and flaking off by itself, slowly ({@value #MUD_FLAKE_SECONDS} s).</li>
 * </ul>
 */
public final class CaravanWeather {
	public static final double SNOW_UP_SECONDS = 120, SNOW_MELT_SECONDS = 180, HOT_MELT = 3;
	public static final double WET_UP_SECONDS = 12, DRY_SECONDS = 60;
	public static final double MUD_FULL_BLOCKS = 48, MUD_WASH_WATER_SECONDS = 8, MUD_WASH_RAIN_SECONDS = 180, MUD_FLAKE_SECONDS = 900;
	/** The levels are sent in steps of 1/{@value #STEPS}. */
	public static final int STEPS = 100;

	/** The ground under the wheels, as far as the mud goes. */
	public enum Ground {
		/** Anything that neither dirties nor washes (stone, grass, sand, a road...). */
		DRY,
		/** Mud, muddy roots, soul soil: it dirties. */
		MUD,
		/** Earth (dirt, coarse dirt, farmland, a path) under the rain: it dirties, more slowly than mud. */
		WET_EARTH,
		/** A ford over mud, clay or earth: it dirties (the water is brown). */
		MUDDY_WATER,
		/** A ford over sand, gravel or stone: it washes. */
		CLEAR_WATER
	}

	/**
	 * What the caravan goes through now.
	 *
	 * @param snowing   snow falls on it (the sky above it, a snowy country, the weather)
	 * @param raining   rain falls on it
	 * @param cold      a cold country (its snow does not melt, it gathers some)
	 * @param hot       a burning country (the Nether, a desert at noon does not count): its snow melts fast
	 * @param sheltered a roof above it (nothing falls on it)
	 * @param ground    the ground under its wheels
	 * @param travelled blocks it travelled during this step
	 */
	public record Conditions(boolean snowing, boolean raining, boolean cold, boolean hot, boolean sheltered, Ground ground, double travelled) {
		public static final Conditions CLEAR = new Conditions(false, false, false, false, false, Ground.DRY, 0);
	}

	public double snow, wet, mud;

	/** One step of {@code seconds} under these conditions. */
	public CaravanWeather step(double seconds, Conditions c) {
		if (!(seconds > 0) || c == null) {
			return this;
		}
		boolean snowing = c.snowing() && !c.sheltered();
		boolean raining = c.raining() && !c.sheltered() && !snowing;
		boolean water = c.ground() == Ground.CLEAR_WATER || c.ground() == Ground.MUDDY_WATER;
		// the snow
		if (snowing || (c.cold() && !c.sheltered() && !raining)) {
			snow += seconds / SNOW_UP_SECONDS;
		} else if (!c.cold() || raining) {
			snow -= seconds / SNOW_MELT_SECONDS * (c.hot() ? HOT_MELT : 1);
		}
		// wet under the rain or in a ford, dry otherwise
		if (raining || water) {
			wet += seconds / WET_UP_SECONDS;
		} else {
			wet -= seconds / DRY_SECONDS;
		}
		// the mud: by the blocks travelled on a dirty ground; washed by clear water and the rain; flaking off
		double travelled = Math.max(0, c.travelled());
		switch (c.ground()) {
			case MUD, MUDDY_WATER -> mud += travelled / MUD_FULL_BLOCKS;
			case WET_EARTH -> mud += travelled / (MUD_FULL_BLOCKS * 2);
			case CLEAR_WATER -> mud -= seconds / MUD_WASH_WATER_SECONDS;
			default -> {
			}
		}
		if (raining) {
			mud -= seconds / MUD_WASH_RAIN_SECONDS;
		}
		if (c.ground() != Ground.MUD && c.ground() != Ground.MUDDY_WATER) {
			mud -= seconds / MUD_FLAKE_SECONDS;
		}
		snow = clamp(snow);
		wet = clamp(wet);
		mud = clamp(mud);
		return this;
	}

	/** The three levels as one synced number: snow, wet and mud by hundredths (0..100 each). */
	public int pack() {
		return pack(snow, wet, mud);
	}

	public static int pack(double snow, double wet, double mud) {
		return level(snow) << 16 | level(wet) << 8 | level(mud);
	}

	/** Snow, wet, mud (0..1) of a synced number. */
	public static double snow(int packed) {
		return Math.min(STEPS, Math.max(0, (packed >> 16) & 0xFF)) / (double) STEPS;
	}

	public static double wet(int packed) {
		return Math.min(STEPS, Math.max(0, (packed >> 8) & 0xFF)) / (double) STEPS;
	}

	public static double mud(int packed) {
		return Math.min(STEPS, Math.max(0, packed & 0xFF)) / (double) STEPS;
	}

	private static int level(double v) {
		return (int) Math.round(clamp(v) * STEPS);
	}

	private static double clamp(double v) {
		return Double.isNaN(v) ? 0 : Math.max(0, Math.min(1, v));
	}

	/**
	 * The mud's ground of a block's id under the wheels ({@code minecraft:mud}...), with the weather and a fluid there: a
	 * pure classification (the ids are the vanilla ones; a mod's block by the words of its name).
	 *
	 * @param block      the block's id under the wheels (the bed of a ford when there is water)
	 * @param inWater    water at the wheels' height
	 * @param rainingOn  it rains on the caravan
	 */
	public static Ground ground(String block, boolean inWater, boolean rainingOn) {
		String p = block == null ? "" : block.toLowerCase(java.util.Locale.ROOT);
		int colon = p.indexOf(':');
		if (colon >= 0) {
			p = p.substring(colon + 1);
		}
		boolean muddy = p.contains("mud") && !p.contains("brick") && !p.contains("packed") || p.equals("soul_soil") || p.contains("mire");
		boolean earth = p.equals("dirt") || p.equals("coarse_dirt") || p.equals("rooted_dirt") || p.equals("farmland") || p.equals("dirt_path")
				|| p.equals("clay") || p.equals("podzol");
		if (inWater) {
			return muddy || earth ? Ground.MUDDY_WATER : Ground.CLEAR_WATER;
		}
		if (muddy) {
			return Ground.MUD;
		}
		return earth && rainingOn ? Ground.WET_EARTH : Ground.DRY;
	}
}
