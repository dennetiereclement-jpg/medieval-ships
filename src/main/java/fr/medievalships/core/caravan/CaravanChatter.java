package fr.medievalships.core.caravan;

import java.util.function.DoubleSupplier;

/**
 * The driver's tunes and words on the way (1.44.0, pure logic; the server draws them, every client plays the same): on a
 * trip (a driver aboard, the team moving for {@link #TRAVEL_TICKS} at least), now and then (every
 * {@code caravanes.chatterMinSeconds}-{@code chatterMaxSeconds}, drawn), the driver whistles one of {@link #TUNES} tunes
 * or says one of {@link #PHRASES} words to his horse, who sometimes answers (an ear turned back, a snort, a soft neigh).
 * Never two at once, never while he changes step, spurs or whistles for his caravan ({@code quiet}: the line waits), and
 * a line under way stops at once when one of those comes ({@link #hush}).
 *
 * <p>1.46.0 (team C): words in context ({@link Situation}: the rain setting in, the thunder, the snow, dusk and dawn, a
 * new country, a village in sight, a kilometre behind, the horse's companion events of {@code CaravanChatterEvents}). An
 * event is queued ({@link #event}) and said at the next free moment, before the lines of the trip, under the same rules
 * (never two at once, never while he is busy), with a cooldown per situation and a gap between two of them so that he does
 * not go on and on. A named horse is called by its name now and then ({@link #named}).
 */
public final class CaravanChatter {
	/** The tunes ({@code vehicle.driver.tune_1..6}) and the words ({@code medievalships.caravane.cocher.parole.1..18}). */
	public static final int TUNES = 6, PHRASES = 18;
	/**
	 * Each tune's length (seconds, its longest variant's file: {@code tools/audio/vehicle_sounds.py}, {@code driver.tune_N},
	 * each tune whistled three ways), the time the next line waits for.
	 */
	static final double[] TUNE_SECONDS = {7.9, 9.3, 8.3, 7.9, 8.2, 6.2};
	/** The team moving for 20 s at least before the first line; slower than this, it is not moving (blocks per tick). */
	public static final int TRAVEL_TICKS = 400;
	public static final double MOVING = 0.02;
	/** How long the words stay over his head (ticks). */
	public static final int TALK_TICKS = 70;
	/** After a change of step, a spur, a whistle: so long before a line (ticks). */
	public static final int QUIET_TICKS = 60;
	public static final double DEFAULT_MIN_SECONDS = 40, DEFAULT_MAX_SECONDS = 120;
	/** What a line is (1.46.0: {@link #SITUATION}, words in context). */
	public static final int NONE = 0, TUNE = 1, TALK = 2, SITUATION = 3;
	/** 1.48.1 (team E): a complete air whistled ({@link CaravanAirs}). */
	public static final int AIR = 4;
	/** The horse's answer. */
	public static final int ANSWER_NONE = 0, ANSWER_EARS = 1, ANSWER_SNORT = 2, ANSWER_NEIGH = 3;

	/** A line: a tune or words (their index from 0), and the horse's answer. */
	public record Line(int kind, int index, int answer) {
		public static final Line SILENCE = new Line(NONE, 0, ANSWER_NONE);

		public Line {
			if (kind != TUNE && kind != TALK && kind != SITUATION && kind != AIR) {
				kind = NONE;
				index = 0;
				answer = ANSWER_NONE;
			} else {
				index = Math.floorMod(index, kind == TUNE ? TUNES : kind == TALK ? PHRASES : kind == AIR ? CaravanAirs.COUNT : SITUATION_PHRASES);
				answer = answer < ANSWER_NONE || answer > ANSWER_NEIGH ? ANSWER_NONE : answer;
			}
		}

		/** Synced as one number: kind x 100000 + answer x 10000 + index (0: silence; 1.47.0: room for 10000 phrases). */
		public int encode() {
			return kind == NONE ? 0 : kind * 100000 + answer * 10000 + index;
		}

		public static Line decode(int code) {
			if (code <= 0) {
				return SILENCE;
			}
			return new Line(code / 100000, code % 10000, (code / 10000) % 10);
		}

		public boolean silent() {
			return kind == NONE;
		}

		/** How long it lasts (ticks): the tune's length, or the words' bubble. */
		public int ticks() {
			return kind == TUNE ? (int) Math.ceil(TUNE_SECONDS[index] * 20) : kind == TALK || kind == SITUATION ? TALK_TICKS
					: kind == AIR ? CaravanAirs.ticks(index) : 0;
		}

		/** The tune's sound event (path in the mod's namespace; 1.48.1: an air's {@code air.<id>}), null for words. */
		public String tuneSound() {
			return kind == TUNE ? "vehicle.driver.tune_" + (index + 1) : kind == AIR ? CaravanAirs.sound(index) : null;
		}

		/** 1.48.1: is it whistled (a short tune or a complete air)? */
		public boolean whistled() {
			return kind == TUNE || kind == AIR;
		}

		/** 1.48.1: the kind of a synced line without decoding it (no allocation: the render's gestures). */
		public static int kindOf(int code) {
			return code <= 0 ? NONE : code / 100000;
		}

		/** 1.48.1: the index of a synced line without decoding it. */
		public static int indexOf(int code) {
			return code <= 0 ? 0 : code % 10000;
		}

		/** The words' translation key, null for a tune. */
		public String phraseKey() {
			return kind == TALK ? phraseKey(index) : kind == SITUATION ? situationKey(index) : null;
		}

		/** 1.46.0: words in context: their situation (null for a tune or the words of the trip). */
		public Situation situation() {
			return kind == SITUATION ? Situation.ofPhrase(index) : null;
		}

		/** 1.46.0: are they words in context, or the trip's words to the horse (a bubble either way)? */
		public boolean words() {
			return kind == TALK || kind == SITUATION;
		}

		public static String phraseKey(int index) {
			return "medievalships.caravane.cocher.parole." + (Math.floorMod(index, PHRASES) + 1);
		}

		/** When the horse answers (ticks after the start): after the words, near the end of the tune, at an air's end. */
		public int answerDelay() {
			return kind == AIR ? Math.max(20, ticks() - 6) : kind == TUNE ? Math.max(20, ticks() - 30) : 26;
		}
	}

	private int travel;
	/** Ticks of travel left before the next line (drawn at the start), -1: not drawn yet. */
	private int countdown = -1;
	/** Ticks left of the line under way. */
	private int playing;
	private int lastTune = -1, lastPhrase = -1;
	private int lines;
	// ---- 1.46.0: words in context (team C)
	/** Ticks since this driver started (the cooldowns' clock). */
	private long clock;
	/** The event waiting to be said, and the ticks it may still wait before it is too old. */
	private Situation pending;
	private int pendingLeft;
	/** When each situation was last said (the clock), and the last phrase of each. */
	private final long[] lastSaid = new long[Situation.values().length];
	private final int[] lastOfSituation = new int[Situation.values().length];
	/** When words in context were last said (the clock); is the line under way words in context? */
	private long lastSituation = NEVER;
	private boolean playingSituation;
	/** Words in context at all ({@code caravanes.situationTalk}), and a named horse (its name now and then). */
	private boolean situations = true, named;

	{
		java.util.Arrays.fill(lastSaid, NEVER);
		java.util.Arrays.fill(lastOfSituation, -1);
	}

	/**
	 * One tick of the trip; a line to start now, or null.
	 *
	 * @param driven   a driver aboard
	 * @param speed    the team's speed (blocks per tick)
	 * @param quiet    he is busy (a change of step, a spur, a whistle just now): a line due waits
	 * @param minS     the shortest time between two lines (s)
	 * @param maxS     the longest (s)
	 * @param random   numbers in [0, 1)
	 */
	public Line tick(boolean driven, double speed, boolean quiet, boolean whistles, boolean talks, double minS, double maxS, DoubleSupplier random) {
		clock++;
		if (playing > 0) {
			playing--;
			if (playing == 0) {
				endAir(); // 1.48.1: an air played to its end
			}
		}
		Line said = situationTick(driven, quiet, minS, maxS, random); // 1.46.0: an event first
		if (said != null) {
			return said;
		}
		if (!driven) {
			travel = 0;
			countdown = -1;
			if (!playingSituation) {
				playing = 0;
				endAir(); // 1.48.1: the driver gone, the air stops
			}
			return null;
		}
		if (Math.abs(speed) < MOVING) {
			travel = 0;
			return null;
		}
		travel++;
		if (countdown < 0) {
			countdown = interval(minS, maxS, random);
		}
		if (countdown > 0) {
			countdown--;
		}
		if (countdown > 0 || travel < TRAVEL_TICKS || playing > 0 || quiet || !(whistles || talks)) {
			return null;
		}
		boolean air = whistles && airReady(); // 1.48.1: a complete air when one may come
		boolean tune = whistles && (!talks || random.getAsDouble() < (air ? AIR_SHARE : 0.45));
		Line l = tune && air ? airLine(-1, random) : pick(tune ? TUNE : TALK, -1, random);
		if (named && l.kind() == TALK && random.getAsDouble() < NAME_SHARE) {
			l = situationLine(Situation.NAME, -1, random); // 1.46.0: a named horse is called by its name now and then
		}
		start(l, minS, maxS, random);
		return l;
	}

	/** A line asked for (the API, the tests): its kind, its index (-1: drawn); it starts now whatever the trip. */
	public Line force(int kind, int index, double minS, double maxS, DoubleSupplier random) {
		Line l = kind == AIR ? airLine(index, random) : pick(kind == TUNE ? TUNE : TALK, index, random);
		start(l, minS, maxS, random);
		return l;
	}

	/** He changes step, spurs or whistles: the line under way stops (true when one was). */
	public boolean hush() {
		boolean was = playing > 0;
		playing = 0;
		playingSituation = false;
		endAir(); // 1.48.1
		return was;
	}

	/** Is a line under way? */
	public boolean playing() {
		return playing > 0;
	}

	/** Lines started (tests). */
	public int lines() {
		return lines;
	}

	/** Ticks of travel before the next line (tests). */
	int countdown() {
		return countdown;
	}

	private void start(Line l, double minS, double maxS, DoubleSupplier random) {
		endAir(); // 1.48.1: a line replacing an air under way (urgent words, a line asked for) stops it
		playing = l.ticks();
		countdown = l.ticks() + interval(minS, maxS, random);
		lines++;
		playingSituation = l.kind() == SITUATION;
		playingKind = l.kind(); // 1.48.1
	}

	private Line pick(int kind, int index, DoubleSupplier random) {
		int n = kind == TUNE ? TUNES : PHRASES;
		int last = kind == TUNE ? lastTune : lastPhrase;
		int i = index;
		if (i < 0 || i >= n) {
			// another than the last one
			i = (int) (random.getAsDouble() * (n - 1));
			if (last >= 0 && i >= last) {
				i++;
			}
			i = Math.min(n - 1, Math.max(0, i));
		}
		if (kind == TUNE) {
			lastTune = i;
		} else {
			lastPhrase = i;
		}
		double r = random.getAsDouble();
		int answer;
		if (kind == TALK) {
			// he talks to it: it answers more than half the time
			answer = r < 0.25 ? ANSWER_EARS : r < 0.45 ? ANSWER_SNORT : r < 0.6 ? ANSWER_NEIGH : ANSWER_NONE;
		} else {
			answer = r < 0.3 ? ANSWER_EARS : r < 0.4 ? ANSWER_SNORT : ANSWER_NONE;
		}
		return new Line(kind, i, answer);
	}

	/** The time to the next line (ticks), drawn between the two settings. */
	static int interval(double minS, double maxS, DoubleSupplier random) {
		double lo = Math.max(1, Math.min(minS, maxS)), hi = Math.max(lo, maxS);
		return (int) Math.round((lo + (hi - lo) * random.getAsDouble()) * 20);
	}

	// ------------------------------------------------------------------ 1.46.0: words in context (team C)

	/** The clock's "never" (so far back that every cooldown is over). */
	private static final long NEVER = Long.MIN_VALUE / 4;
	/** An event waits at most so long for a free moment (ticks), then it is dropped (old news). */
	public static final int PENDING_TICKS = 15 * 20;
	/** Between two words in context (ticks), and between two urgent ones ({@link Situation#urgent}). */
	public static final int SITUATION_GAP_TICKS = 20 * 20, URGENT_GAP_TICKS = 4 * 20;
	/** A named horse: the share of the trip's words that call it by its name. */
	public static final double NAME_SHARE = 0.35;

	/**
	 * What the driver reacts to (1.46.0), with its phrases ({@code medievalships.caravane.cocher.situation.<key>.<n>}), its
	 * cooldown (seconds: the same situation is not said again sooner; 0: each time), its priority (a more important event
	 * replaces a less important one waiting) and whether a driver must be aboard (the others: the horse's companion events,
	 * said even while the owner is on foot beside it).
	 */
	public enum Situation {
		RAIN("pluie", 4, 300, 5, true),
		THUNDER("orage", 4, 300, 6, true),
		SNOW("neige", 3, 300, 5, true),
		DUSK("crepuscule", 4, 0, 7, true),
		DAWN("aube", 3, 0, 6, true),
		DESERT("desert", 3, 240, 4, true),
		FOREST("foret", 3, 240, 4, true),
		SNOWY("pays_neige", 3, 240, 4, true),
		SWAMP("marais", 3, 240, 4, true),
		JUNGLE("jungle", 3, 240, 4, true),
		MOUNTAINS("montagnes", 3, 240, 4, true),
		SEA("mer", 3, 240, 4, true),
		VILLAGE("village", 3, 600, 4, true),
		MONSTERS("monstres", 3, 60, 8, true),
		KILOMETRE("kilometre", 3, 0, 3, true),
		HEART("coeur", 3, 0, 9, false),
		MEAL("repas", 3, 20, 9, false),
		ROUTE_SET("destination", 2, 0, 7, true), // 1.47 A
		ROUTE_HALF("mi_chemin", 2, 0, 5, true), // 1.47 A
		ROUTE_LAST_KM("dernier_km", 2, 0, 5, true), // 1.47 A
		ROUTE_ARRIVED("arrivee", 3, 0, 9, true), // 1.47 A
		ROUTE_BLOCKED("chemin_barre", 2, 0, 9, true), // 1.47 A
		FOLLOW_START("suis_moi", 1, 0, 9, false), // 1.47 A
		FOLLOW_END("suis_moi_fin", 2, 0, 9, false), // 1.47 A
		TARP_DYED("bache", 3, 0, 9, false), // 1.47 C
		PLUME("plumet", 2, 0, 9, false), // 1.47 C
		GARLAND("guirlande", 2, 0, 9, false), // 1.47 C
		BELLS("grelots", 2, 0, 9, false), // 1.47 C
		ADVANCEMENT("progres", 3, 0, 9, false), // 1.47 C
		TIED("betes", 3, 20, 7, false), // 1.47 B
		CAPPED("plafond", 2, 30, 7, true), // 1.47 B
		BOARDED("passager", 3, 20, 7, false), // 1.47 B
		CHILDREN("enfants", 3, 120, 8, true), // 1.47 B
		GOLEM("golem", 2, 300, 6, true), // 1.47 B
		// 1.49.0 (équipe B): the camp's life (said by the cocher by the fire, or at the camp)
		CAMP_PITCHED("bivouac", 3, 0, 9, false),
		CAMP_FIRE("feu", 3, 0, 8, false),
		CAMP_COOKING("cuisine", 3, 60, 7, false),
		CAMP_EVENING("veillee", 4, 150, 5, false),
		CAMP_FOLD("repli", 3, 0, 9, false),
		CAMP_NIGHT("nuit", 2, 30, 8, false),
		// 1.49.2 (équipe B): the furnished camp (the cot, the barrels, the meal)
		CAMP_BED("lit", 2, 30, 7, false),
		CAMP_BARREL("tonneau", 3, 40, 6, false),
		CAMP_MEAL("repas_camp", 3, 60, 6, false),
		/** Not an event: a named horse called by its name (the phrases take it as {@code %s}). */
		NAME("nom", 4, 0, 1, true);

		public final String key;
		public final int phrases, cooldownSeconds, priority;
		public final boolean needsDriver;

		Situation(String key, int phrases, int cooldownSeconds, int priority, boolean needsDriver) {
			this.key = key;
			this.phrases = phrases;
			this.cooldownSeconds = cooldownSeconds;
			this.priority = priority;
			this.needsDriver = needsDriver;
		}

		/** Its first phrase in the list of all the words in context. */
		public int first() {
			int n = 0;
			for (Situation s : values()) {
				if (s == this) {
					return n;
				}
				n += s.phrases;
			}
			return n;
		}

		/** The index (among all the words in context) of its phrase {@code n} (from 0). */
		public int phrase(int n) {
			return first() + Math.floorMod(n, phrases);
		}

		/** Is it urgent (said soon after other words in context)? */
		public boolean urgent() {
			return priority >= 8;
		}

		/** The situation of a phrase (an index among all the words in context, wrapped). */
		public static Situation ofPhrase(int index) {
			int i = Math.floorMod(index, total());
			for (Situation s : values()) {
				if (i < s.phrases) {
					return s;
				}
				i -= s.phrases;
			}
			return RAIN;
		}

		/** All the words in context. */
		static int total() {
			int n = 0;
			for (Situation s : values()) {
				n += s.phrases;
			}
			return n;
		}

		/** By its key ({@code "pluie"}) or its name ({@code "RAIN"}), any case; null when unknown. */
		public static Situation of(String name) {
			if (name == null) {
				return null;
			}
			for (Situation s : values()) {
				if (s.key.equalsIgnoreCase(name.trim()) || s.name().equalsIgnoreCase(name.trim())) {
					return s;
				}
			}
			return null;
		}

		/** The countries announced when the team enters them ({@link CaravanChatter#region}). */
		public boolean region() {
			return this == DESERT || this == FOREST || this == SNOWY || this == SWAMP || this == JUNGLE || this == MOUNTAINS || this == SEA;
		}
	}

	/** All the words in context (58). */
	public static final int SITUATION_PHRASES = Situation.total();

	/** The translation key of words in context (an index among all of them, wrapped). */
	public static String situationKey(int index) {
		int i = Math.floorMod(index, SITUATION_PHRASES);
		Situation s = Situation.ofPhrase(i);
		return "medievalships.caravane.cocher.situation." + s.key + "." + (i - s.first() + 1);
	}

	/** Words in context at all ({@code caravanes.situationTalk}): false drops the events (the trip's lines go on). */
	public void situations(boolean on) {
		situations = on;
		if (!on) {
			pending = null;
		}
	}

	/** Is the horse named (its name then said now and then, {@link Situation#NAME})? */
	public void named(boolean named) {
		this.named = named;
	}

	/**
	 * An event: queued to be said at the next free moment (true), unless its cooldown is not over, words in context are off,
	 * or a more important event already waits (false). {@link Situation#NAME} is not an event.
	 */
	public boolean event(Situation s) {
		if (s == null || s == Situation.NAME || !situations) {
			return false;
		}
		if (clock - lastSaid[s.ordinal()] < s.cooldownSeconds * 20L) {
			return false;
		}
		if (pending != null && pending != s && pending.priority > s.priority) {
			return false;
		}
		pending = s;
		pendingLeft = PENDING_TICKS;
		return true;
	}

	/** The event waiting to be said (tests, the gametest), null when none. */
	public Situation pending() {
		return pending;
	}

	/** Words in context asked for (the API, the tests): phrase {@code n} of the situation (-1: drawn); they start now. */
	public Line forceSituation(Situation s, int n, double minS, double maxS, DoubleSupplier random) {
		Situation k = s == null ? Situation.RAIN : s;
		Line l = situationLine(k, n, random);
		lastSaid[k.ordinal()] = clock;
		lastSituation = clock;
		if (pending == k) {
			pending = null;
		}
		start(l, minS, maxS, random);
		return l;
	}

	/** The event waiting, said now if the moment is free; null otherwise (an old one is dropped). */
	private Line situationTick(boolean driven, boolean quiet, double minS, double maxS, DoubleSupplier random) {
		Situation s = pending;
		if (s == null) {
			return null;
		}
		if (--pendingLeft < 0 || !situations) {
			pending = null;
			return null;
		}
		if ((playing > 0 && !airGivesWay(s)) || quiet || (s.needsDriver && !driven)) {
			return null;
		}
		if (clock - lastSituation < (s.urgent() ? URGENT_GAP_TICKS : SITUATION_GAP_TICKS)) {
			return null;
		}
		pending = null;
		Line l = situationLine(s, -1, random);
		lastSaid[s.ordinal()] = clock;
		lastSituation = clock;
		start(l, minS, maxS, random);
		return l;
	}

	/** Words of a situation: phrase {@code n} (-1: another than the last one of that situation), and the horse's answer. */
	private Line situationLine(Situation s, int n, DoubleSupplier random) {
		int i = n;
		int last = lastOfSituation[s.ordinal()];
		if (i < 0 || i >= s.phrases) {
			i = (int) (random.getAsDouble() * (s.phrases - 1));
			if (last >= 0 && i >= last) {
				i++;
			}
			i = Math.min(s.phrases - 1, Math.max(0, i));
		}
		lastOfSituation[s.ordinal()] = i;
		double r = random.getAsDouble();
		int answer;
		if (s == Situation.HEART || s == Situation.MEAL || s == Situation.NAME) {
			// it is about him: he answers most of the time
			answer = r < 0.3 ? ANSWER_EARS : r < 0.45 ? ANSWER_SNORT : r < 0.8 ? ANSWER_NEIGH : ANSWER_NONE;
		} else if (s == Situation.MONSTERS || s == Situation.THUNDER) {
			answer = r < 0.5 ? ANSWER_SNORT : r < 0.7 ? ANSWER_EARS : ANSWER_NONE;
		} else {
			answer = r < 0.3 ? ANSWER_EARS : r < 0.4 ? ANSWER_SNORT : ANSWER_NONE;
		}
		return new Line(SITUATION, s.phrase(i), answer);
	}

	/**
	 * The country of a biome, by its id ({@code minecraft:desert}, a mod's biome by the words of its name): a region the
	 * driver announces when the team enters it ({@link Situation#region}), or null for the plains, rivers and the rest.
	 */
	public static Situation region(String biomeId) {
		if (biomeId == null || biomeId.isEmpty()) {
			return null;
		}
		String p = biomeId.toLowerCase(java.util.Locale.ROOT);
		int colon = p.indexOf(':');
		if (colon >= 0) {
			p = p.substring(colon + 1);
		}
		if (has(p, "end_", "the_end", "nether", "crimson", "warped", "basalt", "soul")) {
			return null; // another dimension: no country to announce
		}
		if (has(p, "beach", "shore", "ocean", "coast")) {
			return Situation.SEA;
		}
		if (has(p, "cherry")) {
			return Situation.FOREST; // the cherry grove: blossoms, not snow
		}
		if (has(p, "swamp", "marsh", "bog", "bayou", "mangrove", "wetland")) {
			return Situation.SWAMP;
		}
		if (has(p, "jungle", "bamboo", "rainforest", "tropical")) {
			return Situation.JUNGLE;
		}
		if (has(p, "desert", "badlands", "mesa", "dune")) {
			return Situation.DESERT;
		}
		if (has(p, "snow", "frozen", "ice", "grove", "glacier", "tundra")) {
			return Situation.SNOWY;
		}
		if (has(p, "peak", "slope", "mountain", "windswept", "cliff", "highland", "crag")) {
			return Situation.MOUNTAINS;
		}
		if (has(p, "forest", "taiga", "wood", "birch", "pine", "spruce", "redwood", "cherry")) {
			return Situation.FOREST;
		}
		return null;
	}

	private static boolean has(String path, String... words) {
		for (String w : words) {
			if (path.contains(w)) {
				return true;
			}
		}
		return false;
	}

	// ------------------------------------------------------------------ 1.48.1: complete airs (team E)

	/** When an air may come, the share of the trip's lines that are whistled (instead of 0.45). */
	public static final double AIR_SHARE = 0.7;
	/** Complete airs at all ({@code caravanes.fullTunes}), and the gap between two of them (ticks). */
	private boolean airs;
	private int airGapTicks = (int) Math.round(CaravanAirs.DEFAULT_GAP_SECONDS * 20);
	/** When the last air ended or was cut (the clock), and the kind of the line under way. */
	private long airEnd = NEVER;
	private int playingKind = NONE;
	private final CaravanAirs.Deck deck = new CaravanAirs.Deck();

	/** Complete airs on ({@code caravanes.fullTunes}) and the shortest time between two of them (seconds). */
	public void airs(boolean on, double gapSeconds) {
		airs = on;
		double g = Double.isNaN(gapSeconds) ? CaravanAirs.DEFAULT_GAP_SECONDS
				: Math.max(CaravanAirs.MIN_GAP_SECONDS, Math.min(CaravanAirs.MAX_GAP_SECONDS, gapSeconds));
		airGapTicks = (int) Math.round(g * 20);
	}

	/** May an air come now (airs on, none under way, the gap since the last one over)? */
	public boolean airReady() {
		return airs && !playingAir() && clock - airEnd >= airGapTicks;
	}

	/** Is an air under way? */
	public boolean playingAir() {
		return playing > 0 && playingKind == AIR;
	}

	/** Is he whistling (a short tune or an air under way)? */
	public boolean whistling() {
		return playing > 0 && (playingKind == AIR || playingKind == TUNE);
	}

	/** The airs' order (tests). */
	CaravanAirs.Deck deck() {
		return deck;
	}

	/** An urgent event (1.46/1.47: a monster, the arrival, a meal...) cuts an air short; the rest waits as before. */
	private boolean airGivesWay(Situation s) {
		return playingKind == AIR && s.urgent();
	}

	/** The air under way (if any) is over: the gap to the next one starts now. */
	private void endAir() {
		if (playingKind == AIR) {
			airEnd = clock;
		}
		playingKind = NONE;
	}

	/** An air: {@code index} (-1: drawn from the deck), and the horse's answer at its end (an ear turned, now and then). */
	private Line airLine(int index, DoubleSupplier random) {
		int i = index >= 0 && index < CaravanAirs.COUNT ? index : deck.draw(random);
		deck.played(i);
		double r = random.getAsDouble();
		int answer = r < 0.4 ? ANSWER_EARS : r < 0.48 ? ANSWER_SNORT : ANSWER_NONE;
		return new Line(AIR, i, answer);
	}
}
