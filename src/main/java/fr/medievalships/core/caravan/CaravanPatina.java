package fr.medievalships.core.caravan;

import java.util.Locale;

/**
 * The patina of a caravan (1.49.0, team A, pure logic): the mud and the dust its wheels, the bottom of its body and its horse's
 * legs gather on the way, by the blocks travelled on each ground, and the snow its roof sheds when the team sets off at a
 * gallop. Two levels from 0 to 1 worked out by the server, sent to the clients in the free byte of the weather's number
 * ({@link #withDust}: the dust; the mud takes the place of the 1.46 one, {@link CaravanWeather#mud}), saved with the owner's
 * caravans (it comes back as it was).
 *
 * <ul>
 * <li><b>mud</b> (dark brown): on mud, muddy roots, soul soil and through a muddy ford (about {@value #MUD_BLOCKS} blocks to
 * get well dirty), on earth under the rain or in a marsh (twice slower), on wet grass (three times slower, never past
 * {@value #WET_GRASS_CAP}); a muddy gain covers half as much dust;</li>
 * <li><b>dust</b> (beige, ochre on red sand): on dry sand (about {@value #DUST_BLOCKS} blocks), on a dry path or dry earth
 * (slower, never past {@value #EARTH_DUST_CAP}), on dry gravel (slower still, never past {@value #GRAVEL_DUST_CAP});</li>
 * <li>both gather fast at first, then slower and slower as they come to their cap (never more than full): a long trip
 * dirties, a few blocks only a little. The setting {@code patinaSpeed} multiplies the gathering (not the washing);</li>
 * <li>washed by the rain, slowly ({@value #RAIN_MUD_SECONDS} s for the mud, {@value #RAIN_DUST_SECONDS} s for the dust),
 * fast by a clear ford ({@value #FORD_MUD_SECONDS} s, {@value #FORD_DUST_SECONDS} s), at once by the owner's bucket or
 * sponge ({@link #wash}); dry mud flakes off on a dry road (all of it after {@value #FLAKE_BLOCKS} blocks); nothing goes
 * away while the caravan stands still under a clear sky;</li>
 * <li><b>snow</b> ({@link CaravanWeather#snow}): a burst of {@value #SNOW_BURST} falls when the team breaks into a gallop,
 * then it keeps falling while it gallops (all of it in {@value #SNOW_SHED_SECONDS} s): {@link #shed}.</li>
 * </ul>
 */
public final class CaravanPatina {
	public static final double MUD_BLOCKS = 60, DUST_BLOCKS = 140;
	public static final double WET_GRASS_CAP = 0.45, EARTH_DUST_CAP = 0.7, GRAVEL_DUST_CAP = 0.4;
	public static final double RAIN_MUD_SECONDS = 300, RAIN_DUST_SECONDS = 90;
	public static final double FORD_MUD_SECONDS = 6, FORD_DUST_SECONDS = 4;
	public static final double FLAKE_BLOCKS = 900;
	/** A muddy gain covers this share of it in dust. */
	public static final double MUD_COVERS_DUST = 0.5;
	public static final double SNOW_BURST = 0.15, SNOW_SHED_SECONDS = 45;
	/** The levels are sent in steps of 1/{@value #STEPS}. */
	public static final int STEPS = 100;
	/** Bit of the weather's number set when the dust is mostly red (red sand). */
	public static final int RED_BIT = 1 << 31;
	/** Below this temperature (a biome's), the horses' breath shows at night; colder ({@code cold}), all the time. */
	public static final float COOL_TEMPERATURE = 0.45f;

	/** The ground under the wheels, as far as the patina goes. */
	public enum Terrain {
		/** Neither dirties nor washes (stone, a paved road, dry grass, snow...). */
		NONE,
		/** Mud, muddy roots, soul soil: the mud gathers fast. */
		MUD,
		/** Earth (dirt, a path, farmland, podzol...) under the rain or in a marsh: the mud gathers half as fast. */
		WET_EARTH,
		/** Grass under the rain or in a marsh: a third as fast, never past {@link #WET_GRASS_CAP}. */
		WET_GRASS,
		/** Dry sand: the dust gathers. */
		SAND,
		/** Dry red sand: a red dust. */
		RED_SAND,
		/** Dry earth or a dry path: a third slower, never past {@link #EARTH_DUST_CAP}. */
		DRY_EARTH,
		/** Dry gravel: half as fast, never past {@link #GRAVEL_DUST_CAP}. */
		GRAVEL,
		/** A ford over mud, clay or earth: the mud gathers (the water is brown) and the dust goes. */
		MUDDY_WATER,
		/** A ford over sand, gravel or stone: it washes. */
		CLEAR_WATER;

		/** Raises dust behind the wheels at a trot (dry and loose). */
		public boolean dusty() {
			return this == SAND || this == RED_SAND || this == DRY_EARTH || this == GRAVEL;
		}

		public boolean water() {
			return this == MUDDY_WATER || this == CLEAR_WATER;
		}
	}

	public double mud, dust;
	/** How red the dust is (0 beige, 1 ochre): follows the dust last gathered. */
	public double red;

	/**
	 * One step of {@code seconds}: {@code travelled} blocks on {@code terrain}, the rain on it or not ({@code rainingOn}: falling
	 * on the caravan, not under a roof), the gathering multiplied by {@code rate} ({@code patinaSpeed}, 0: nothing gathers).
	 */
	public CaravanPatina step(double seconds, Terrain terrain, double travelled, boolean rainingOn, double rate) {
		if (!(seconds > 0) || terrain == null) {
			return this;
		}
		double blocks = Double.isFinite(travelled) ? Math.max(0, travelled) : 0;
		double gain = blocks * (Double.isFinite(rate) ? Math.max(0, rate) : 0);
		switch (terrain) {
			case MUD -> mud(gain / MUD_BLOCKS, 1);
			case MUDDY_WATER -> {
				mud(gain / MUD_BLOCKS, 1);
				dust -= seconds / FORD_DUST_SECONDS;
			}
			case WET_EARTH -> mud(gain / (MUD_BLOCKS * 2), 1);
			case WET_GRASS -> mud(gain / (MUD_BLOCKS * 3), WET_GRASS_CAP);
			case SAND -> dust(gain / DUST_BLOCKS, 1, 0);
			case RED_SAND -> dust(gain / DUST_BLOCKS, 1, 1);
			case DRY_EARTH -> dust(gain / (DUST_BLOCKS * 1.5), EARTH_DUST_CAP, 0);
			case GRAVEL -> dust(gain / (DUST_BLOCKS * 2), GRAVEL_DUST_CAP, 0);
			case CLEAR_WATER -> {
				mud -= seconds / FORD_MUD_SECONDS;
				dust -= seconds / FORD_DUST_SECONDS;
			}
			default -> {
			}
		}
		if (terrain == Terrain.NONE || terrain.dusty()) {
			mud -= blocks / FLAKE_BLOCKS; // dry mud shaken off by the road
		}
		if (rainingOn && !terrain.water()) {
			mud -= seconds / RAIN_MUD_SECONDS;
			dust -= seconds / RAIN_DUST_SECONDS;
		}
		mud = clamp(mud);
		dust = clamp(dust);
		red = clamp(red);
		return this;
	}

	/** The mud gathers by {@code k} of the way left to {@code cap}; it covers some of the dust. */
	private void mud(double k, double cap) {
		if (mud < cap && k > 0) {
			double d = (cap - mud) * Math.min(1, k);
			mud += d;
			dust -= d * MUD_COVERS_DUST;
		}
	}

	/**
	 * The dust gathers by {@code k} of the way left to {@code cap}; its colour goes toward {@code hue} (0 beige, 1 red): by the
	 * share of fresh dust, and anyway as the road renews it (a full coat of red dust turns beige on white sand).
	 */
	private void dust(double k, double cap, double hue) {
		if (k <= 0) {
			return;
		}
		double d = dust < cap ? (cap - dust) * Math.min(1, k) : 0;
		dust += d;
		red += (hue - red) * Math.min(1, Math.max(k * 2, d / Math.max(dust, 0.05)));
	}

	/** The owner's bucket or sponge: {@code amount} of it away at once (the dust a little faster). */
	public CaravanPatina wash(double amount) {
		if (amount > 0) {
			mud = clamp(mud - amount);
			dust = clamp(dust - amount * 1.5);
		}
		return this;
	}

	/** Anything to wash (a hundredth at least)? */
	public boolean dirty() {
		return mud >= 1.0 / STEPS || dust >= 1.0 / STEPS;
	}

	/** Back as saved (each 0..1, NaN 0). */
	public CaravanPatina set(double mud, double dust, double red) {
		this.mud = clamp(mud);
		this.dust = clamp(dust);
		this.red = clamp(red);
		return this;
	}

	/**
	 * The snow on the roof after {@code seconds} of the team's gait: unchanged below the gallop; a burst when it has just broken
	 * into one ({@code started}), then a steady fall while it gallops.
	 */
	public static double shed(double snow, double seconds, boolean galloping, boolean started) {
		if (!galloping || !(seconds > 0)) {
			return clamp(snow);
		}
		return clamp(snow - seconds / SNOW_SHED_SECONDS - (started ? SNOW_BURST : 0));
	}

	/** At a gallop: past the middle between the medium step's speed and the top one (blocks per tick). */
	public static boolean galloping(double speed, double medium, double max) {
		return Math.abs(speed) > (medium + max) * 0.5;
	}

	/** At a trot or faster: past the middle between the slow step's speed and the medium one. */
	public static boolean trotting(double speed, double slow, double medium) {
		return Math.abs(speed) > (slow + medium) * 0.5;
	}

	/**
	 * Does the horses' breath show: snowing on them or a cold place (where it would snow) at any hour, a cool biome
	 * ({@code temperature} below {@value #COOL_TEMPERATURE}) at night.
	 */
	public static boolean breath(boolean cold, boolean snowing, boolean night, float temperature) {
		return cold || snowing || night && temperature < COOL_TEMPERATURE;
	}

	// ------------------------------------------------------------------ the synced number

	/** The weather's number ({@link CaravanWeather#pack}) with this dust in its top byte (and its colour). */
	public int withDust(int weather) {
		return withDust(weather, dust, red);
	}

	public static int withDust(int weather, double dust, double red) {
		return (weather & 0x00FFFFFF) | level(dust) << 24 | (red >= 0.5 ? RED_BIT : 0);
	}

	/** The weather's number with this mud in place of its own. */
	public static int withMud(int weather, double mud) {
		return (weather & 0xFFFFFF00) | level(mud);
	}

	/** The dust (0..1) of a synced number. */
	public static double dust(int packed) {
		return Math.min(STEPS, (packed >>> 24) & 0x7F) / (double) STEPS;
	}

	/** Is the dust of a synced number mostly red? */
	public static boolean redDust(int packed) {
		return (packed & RED_BIT) != 0;
	}

	private static int level(double v) {
		return (int) Math.round(clamp(v) * STEPS);
	}

	private static double clamp(double v) {
		return Double.isNaN(v) ? 0 : Math.max(0, Math.min(1, v));
	}

	// ------------------------------------------------------------------ the grounds

	/**
	 * The patina's ground of a block's id under the wheels ({@code minecraft:sand}...): a pure classification (the vanilla ids;
	 * a mod's block by the words of its name).
	 *
	 * @param block   the block under the wheels (the bed of a ford when there is water)
	 * @param inWater water at the wheels' height
	 * @param wet     it rains on the caravan, or a marsh (a swamp, a mangrove)
	 */
	public static Terrain terrain(String block, boolean inWater, boolean wet) {
		String p = path(block);
		boolean muddy = p.contains("mud") && !p.contains("brick") && !p.contains("packed") || p.equals("soul_soil") || p.contains("mire")
				|| p.contains("bog");
		boolean earth = p.equals("dirt") || p.endsWith("coarse_dirt") || p.equals("rooted_dirt") || p.contains("farmland") || p.contains("dirt_path")
				|| p.equals("podzol") || p.equals("mycelium") || p.endsWith("_soil") && !p.startsWith("soul");
		boolean grass = p.equals("grass_block") || p.endsWith("_grass_block") || p.equals("moss_block");
		if (inWater) {
			return muddy || earth || grass || p.equals("clay") ? Terrain.MUDDY_WATER : Terrain.CLEAR_WATER;
		}
		if (muddy) {
			return Terrain.MUD;
		}
		if (earth) {
			return wet ? Terrain.WET_EARTH : Terrain.DRY_EARTH;
		}
		if (grass) {
			return wet ? Terrain.WET_GRASS : Terrain.NONE;
		}
		if (wet) {
			return Terrain.NONE; // wet sand and gravel raise no dust
		}
		if (p.contains("sand") && !p.contains("stone") && !p.contains("soul")) {
			return p.contains("red") ? Terrain.RED_SAND : Terrain.SAND;
		}
		return p.contains("gravel") ? Terrain.GRAVEL : Terrain.NONE;
	}

	/**
	 * The colour (0xRRGGBB) of the dust a dry block raises behind the wheels and hooves, 0 when it raises none (the client's
	 * clouds, by the same words as {@link #terrain}).
	 */
	public static int dustColor(String block) {
		return switch (terrain(block, false, false)) {
			case SAND -> 0xD9C79A;
			case RED_SAND -> 0xC27A45;
			case DRY_EARTH -> 0x9C8466;
			case GRAVEL -> 0x8F8B85;
			default -> 0;
		};
	}

	/** Is a biome ({@code minecraft:swamp}...) a marsh, where the earth and the grass are always wet (a mod's by its name)? */
	public static boolean marsh(String biome) {
		String p = path(biome);
		return p.contains("swamp") || p.contains("marsh") || p.contains("bog") || p.contains("bayou");
	}

	private static String path(String block) {
		String p = block == null ? "" : block.toLowerCase(Locale.ROOT);
		int colon = p.indexOf(':');
		return colon >= 0 ? p.substring(colon + 1) : p;
	}

	// ------------------------------------------------------------------ saving

	/** "mud,dust,red,snow" by thousandths, as saved with the owner's caravans. */
	public static String save(double mud, double dust, double red, double snow) {
		return thousandths(mud) + "," + thousandths(dust) + "," + thousandths(red) + "," + thousandths(snow);
	}

	/** The four levels of a saved text ({@link #save}), zeros for a broken one. */
	public static double[] load(String s) {
		double[] v = new double[4];
		if (s == null || s.isBlank()) {
			return v;
		}
		String[] parts = s.split(",");
		for (int i = 0; i < Math.min(4, parts.length); i++) {
			try {
				v[i] = clamp(Integer.parseInt(parts[i].trim()) / 1000.0);
			} catch (NumberFormatException e) {
				v[i] = 0;
			}
		}
		return v;
	}

	private static int thousandths(double v) {
		return (int) Math.round(clamp(v) * 1000);
	}
}
