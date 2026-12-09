package fr.medievalships.core.caravan;

import java.util.Locale;
import java.util.function.DoubleSupplier;

/**
 * The driver's complete whistled airs (1.48.1, team E, pure logic): {@value #COUNT} whole melodies (verse and refrain,
 * repeats, an ending), 50 s to 80 s each, whistled the way a man whistles on his bench (vibrato, glides, breath, breaths
 * between the phrases, dynamics). Each one is synthesised by {@code tools/audio/airs_siffles.py} from its score written in
 * the repository ({@code tools/audio/airs/<id>.air}) into {@code sounds/airs/<id>.ogg} (sound event {@code air.<id>},
 * streamed); only public-domain melodies or melodies composed for the mod (their sources: {@code docs/CARAVANES.md},
 * "Airs sifflés complets (1.48.1)").
 *
 * <p>The server draws them ({@link CaravanChatter#AIR}, synced as the driver's line); a {@link Deck} keeps the order:
 * never the same air twice running, every air heard before one comes back.
 */
public final class CaravanAirs {
	/** The airs, in the order of the synced index (and of {@code airs_siffles.py}'s {@code ORDER}). */
	public static final String[] IDS = {"greensleeves", "scarborough", "tempus_adest", "claire_lune", "vous_dirai_je", "drunken_sailor",
			"gigue_cocher", "complainte_roulier", "branle_roulottes"};
	/** Their titles (the subtitles say « Le cocher sifflote : <title> »). */
	public static final String[] TITLES = {"Greensleeves", "Scarborough Fair", "Tempus adest floridum", "Au clair de la lune",
			"Ah ! vous dirai-je, maman", "Drunken Sailor", "La gigue du cocher", "La complainte du roulier", "Le branle des roulottes"};
	/** Each air's length (seconds: its {@code .ogg} file, printed by {@code airs_siffles.py}; checked by the tests). */
	static final double[] SECONDS = {58.91, 52.54, 63.07, 56.38, 59.62, 52.61, 52.10, 77.31, 51.46};
	/** The head nods once per this many seconds (the air's pulse: a bar, two beats...; the gesture follows the air). */
	static final double[] NOD_SECONDS = {1.2, 1.5, 0.84, 0.8, 0.76, 0.76, 1.02, 1.5, 0.6};
	public static final int COUNT = IDS.length;
	/** The shortest time between the end of one air and the start of the next (seconds), and the airs' volume (0-1). */
	public static final double DEFAULT_GAP_SECONDS = 150, DEFAULT_VOLUME = 0.8;
	public static final double MIN_GAP_SECONDS = 30, MAX_GAP_SECONDS = 1800;
	/** How long an air stopped short fades out on the clients (ticks): a short, clean fade. */
	public static final int FADE_TICKS = 12;

	private CaravanAirs() {
	}

	private static int wrap(int index) {
		return Math.floorMod(index, COUNT);
	}

	/** The air's id ({@code "greensleeves"}). */
	public static String id(int index) {
		return IDS[wrap(index)];
	}

	public static String title(int index) {
		return TITLES[wrap(index)];
	}

	/** Its sound event (path in the mod's namespace): {@code air.<id>}. */
	public static String sound(int index) {
		return "air." + id(index);
	}

	/** Its subtitle's translation key. */
	public static String subtitleKey(int index) {
		return "subtitles.medievalships.air." + id(index);
	}

	/** Its length (seconds). */
	public static double seconds(int index) {
		return SECONDS[wrap(index)];
	}

	/** Its length (ticks, rounded up): the time the next line waits for. */
	public static int ticks(int index) {
		return (int) Math.ceil(seconds(index) * 20);
	}

	/** The head's nod period while it is whistled (seconds). */
	public static double nodSeconds(int index) {
		return NOD_SECONDS[wrap(index)];
	}

	/** An air by its index ("3", from 0), its id or its title (any case, accents as written); -1 when unknown. */
	public static int index(String name) {
		if (name == null || name.isBlank()) {
			return -1;
		}
		String n = name.trim();
		try {
			int i = Integer.parseInt(n);
			return i >= 0 && i < COUNT ? i : -1;
		} catch (NumberFormatException e) {
			// a name
		}
		for (int i = 0; i < COUNT; i++) {
			if (IDS[i].equalsIgnoreCase(n) || TITLES[i].toLowerCase(Locale.ROOT).equals(n.toLowerCase(Locale.ROOT))) {
				return i;
			}
		}
		return -1;
	}

	/**
	 * The order of the airs on a driver's trips: never the same twice running, and every air heard before one comes back
	 * (a deck dealt again once all of them have been played; the new round never starts with the last one).
	 */
	public static final class Deck {
		private int heard;
		private int last = -1;

		/** The next air, drawn among those not heard yet in this round. */
		public int draw(DoubleSupplier random) {
			int all = (1 << COUNT) - 1;
			if ((heard & all) == all) {
				heard = 0; // a new round: all of them again, the last one excepted for its first air
			}
			int left = 0;
			for (int i = 0; i < COUNT; i++) {
				if ((heard & (1 << i)) == 0 && i != last) {
					left++;
				}
			}
			if (left == 0) {
				return Math.max(0, last); // a single air
			}
			int k = Math.min(left - 1, (int) (random.getAsDouble() * left));
			for (int i = 0; i < COUNT; i++) {
				if ((heard & (1 << i)) == 0 && i != last && k-- == 0) {
					return i;
				}
			}
			return 0;
		}

		/** The air {@code index} was started (drawn or asked for). */
		public void played(int index) {
			int i = wrap(index);
			heard |= 1 << i;
			last = i;
		}

		/** The last air started (-1: none yet). */
		public int last() {
			return last;
		}

		/** Has this air been heard in the round under way? */
		public boolean heard(int index) {
			return (heard & (1 << wrap(index))) != 0;
		}
	}
}
