package fr.medievalships.core.caravan;

import java.util.function.DoubleSupplier;

/**
 * The driver's tunes and words on the way (1.44.0, pure logic; the server draws them, every client plays the same): on a
 * trip (a driver aboard, the team moving for {@link #TRAVEL_TICKS} at least), now and then (every
 * {@code caravanes.chatterMinSeconds}-{@code chatterMaxSeconds}, drawn), the driver whistles one of {@link #TUNES} tunes
 * or says one of {@link #PHRASES} words to his horse, who sometimes answers (an ear turned back, a snort, a soft neigh).
 * Never two at once, never while he changes step, spurs or whistles for his caravan ({@code quiet}: the line waits), and
 * a line under way stops at once when one of those comes ({@link #hush}).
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
	/** What a line is. */
	public static final int NONE = 0, TUNE = 1, TALK = 2;
	/** The horse's answer. */
	public static final int ANSWER_NONE = 0, ANSWER_EARS = 1, ANSWER_SNORT = 2, ANSWER_NEIGH = 3;

	/** A line: a tune or words (their index from 0), and the horse's answer. */
	public record Line(int kind, int index, int answer) {
		public static final Line SILENCE = new Line(NONE, 0, ANSWER_NONE);

		public Line {
			if (kind != TUNE && kind != TALK) {
				kind = NONE;
				index = 0;
				answer = ANSWER_NONE;
			} else {
				index = Math.floorMod(index, kind == TUNE ? TUNES : PHRASES);
				answer = answer < ANSWER_NONE || answer > ANSWER_NEIGH ? ANSWER_NONE : answer;
			}
		}

		/** Synced as one number: kind x 1000 + answer x 100 + index (0: silence). */
		public int encode() {
			return kind == NONE ? 0 : kind * 1000 + answer * 100 + index;
		}

		public static Line decode(int code) {
			if (code <= 0) {
				return SILENCE;
			}
			return new Line(code / 1000, code % 100, (code / 100) % 10);
		}

		public boolean silent() {
			return kind == NONE;
		}

		/** How long it lasts (ticks): the tune's length, or the words' bubble. */
		public int ticks() {
			return kind == TUNE ? (int) Math.ceil(TUNE_SECONDS[index] * 20) : kind == TALK ? TALK_TICKS : 0;
		}

		/** The tune's sound event (path in the mod's namespace), null for words. */
		public String tuneSound() {
			return kind == TUNE ? "vehicle.driver.tune_" + (index + 1) : null;
		}

		/** The words' translation key, null for a tune. */
		public String phraseKey() {
			return kind == TALK ? phraseKey(index) : null;
		}

		public static String phraseKey(int index) {
			return "medievalships.caravane.cocher.parole." + (Math.floorMod(index, PHRASES) + 1);
		}

		/** When the horse answers (ticks after the start): after the words, or near the end of the tune. */
		public int answerDelay() {
			return kind == TUNE ? Math.max(20, ticks() - 30) : 26;
		}
	}

	private int travel;
	/** Ticks of travel left before the next line (drawn at the start), -1: not drawn yet. */
	private int countdown = -1;
	/** Ticks left of the line under way. */
	private int playing;
	private int lastTune = -1, lastPhrase = -1;
	private int lines;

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
		if (playing > 0) {
			playing--;
		}
		if (!driven) {
			travel = 0;
			countdown = -1;
			playing = 0;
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
		boolean tune = whistles && (!talks || random.getAsDouble() < 0.45);
		Line l = pick(tune ? TUNE : TALK, -1, random);
		start(l, minS, maxS, random);
		return l;
	}

	/** A line asked for (the API, the tests): its kind, its index (-1: drawn); it starts now whatever the trip. */
	public Line force(int kind, int index, double minS, double maxS, DoubleSupplier random) {
		Line l = pick(kind == TUNE ? TUNE : TALK, index, random);
		start(l, minS, maxS, random);
		return l;
	}

	/** He changes step, spurs or whistles: the line under way stops (true when one was). */
	public boolean hush() {
		boolean was = playing > 0;
		playing = 0;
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
		playing = l.ticks();
		countdown = l.ticks() + interval(minS, maxS, random);
		lines++;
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
}
