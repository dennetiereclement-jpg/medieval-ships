package fr.medievalships.core.caravan;

/**
 * The spurs "like in Zelda" (1.44.0), pure arithmetic (JUnit), server side, one tick at a time. At the fast step (the
 * gallop), a press on the driver's real Sprint key gives the horse a touch of the spurs:
 *
 * <ul>
 * <li>a burst of speed: the step's speed times {@code 1 + caravanes.spurBoost} (+35 %) for {@code caravanes.spurSeconds}
 * (2.5 s), reached quickly ({@link #SPUR_ACCEL} times the usual acceleration), then back to the gallop through the wagon's
 * inertia; another touch during a burst starts it again (it costs one more spur, it does not add up);</li>
 * <li>{@code caravanes.spurs} spurs (4), spent one per touch, coming back one by one ({@code caravanes.spurRecharge}, 6 s
 * each), never during a burst;</li>
 * <li>with none left the horse refuses: it shakes its head, neighs angrily and slows down a little ({@link #REFUSE_FACTOR}
 * for {@link #REFUSE_TICKS} ticks);</li>
 * <li>below the gallop the key does nothing; a burst ends as soon as the team leaves the gallop. Two touches closer than
 * {@link #GAP_TICKS} ticks count once (a press held, a bounce of the key).</li>
 * </ul>
 *
 * Both modes of the steps use it: {@code paliers} (the fast step) and {@code maintenir} (the speed in the fast step's band).
 *
 * <p>1.46.0 (team A, the companion horse, {@link HorseBond}, {@link HorseCare}): a meal brings spurs back at once
 * ({@link #refill}, {@link #refillAll}); a golden one adds a bonus spur ({@link #addBonus}), spent first, until it is used;
 * the bond adds spurs ({@link #configure(int, int)}) and shortens their recharge (the caller's {@code rechargeTicks}); a
 * stroke right after a refusal makes the next spur come back twice as fast ({@link #hasten}).
 */
public final class CaravanSpurs {
	public static final int DEFAULT_SPURS = 4, MAX_SPURS = 8;
	public static final double DEFAULT_BOOST = 0.35, DEFAULT_SECONDS = 2.5, DEFAULT_RECHARGE = 6.0;
	/** The burst's acceleration: this many times the usual one (the horse leaps forward). */
	public static final double SPUR_ACCEL = 3.0;
	/** A refusal: the speed's multiplier and how long it lasts (ticks). */
	public static final double REFUSE_FACTOR = 0.85;
	public static final int REFUSE_TICKS = 20;
	/** Two touches closer than this (ticks) count once. */
	public static final int GAP_TICKS = 8;

	/** What a tick did (synced by its ordinal: the driver's gesture, the horse's answer, the sounds). */
	public enum Event {
		NONE,
		/** A touch of the spurs: the burst starts (or starts again). */
		SPUR,
		/** No spur left: the horse refuses. */
		REFUSE;

		public static Event of(int ordinal) {
			Event[] all = values();
			return ordinal >= 0 && ordinal < all.length ? all[ordinal] : NONE;
		}
	}

	private int max = DEFAULT_SPURS, available = DEFAULT_SPURS;
	private int boostTicks, chargeTicks, gapTicks, refuseTicks;
	private double charge;
	private Event last = Event.NONE;
	/** 1.46.0: the bonus spur of a golden meal (spent first), and the next spur coming back twice as fast (a calming stroke). */
	private int bonus;
	private boolean hastened;
	/** 1.46.0: at most this many bonus spurs at once, and this many spurs added by the bond. */
	public static final int MAX_BONUS = 1, MAX_EXTRA = 4;

	/** The spurs there are ({@code caravanes.spurs}, 0..{@value #MAX_SPURS}); fewer than before: the spare ones go. */
	public void configure(int spurs) {
		configure(spurs, 0);
	}

	/**
	 * 1.46.0: the spurs there are, and {@code extra} more given by the bond ({@link HorseBond#spurBonus}, 0..{@value #MAX_EXTRA};
	 * none when the server has no spurs at all).
	 */
	public void configure(int spurs, int extra) {
		int m = Math.max(0, Math.min(MAX_SPURS, spurs));
		if (m > 0) {
			m += Math.max(0, Math.min(MAX_EXTRA, extra));
		} else {
			bonus = 0;
		}
		if (m != max) {
			if (m > max) {
				available += m - max; // a larger set: the new ones come ready
			}
			max = m;
			available = Math.min(available, max);
			if (available >= max) {
				chargeTicks = 0;
			}
		}
	}

	/**
	 * One tick.
	 *
	 * @param pressed       Sprint was pressed since the last tick
	 * @param galloping     the team is at the fast step (or, holding the keys, in its band)
	 * @param burstTicks    how long a burst lasts (ticks)
	 * @param rechargeTicks how long one spur takes to come back (ticks)
	 * @return what this tick did
	 */
	public Event tick(boolean pressed, boolean galloping, int burstTicks, int rechargeTicks) {
		Event e = Event.NONE;
		if (gapTicks > 0) {
			gapTicks--;
		}
		if (refuseTicks > 0) {
			refuseTicks--;
		}
		if (boostTicks > 0) {
			boostTicks = galloping ? boostTicks - 1 : 0;
		}
		if (pressed && galloping && gapTicks == 0) {
			gapTicks = GAP_TICKS;
			if (bonus > 0) {
				bonus--; // 1.46.0: the golden meal's spur goes first
				boostTicks = Math.max(1, burstTicks);
				refuseTicks = 0;
				e = Event.SPUR;
			} else if (available > 0) {
				available--;
				boostTicks = Math.max(1, burstTicks);
				refuseTicks = 0;
				e = Event.SPUR;
			} else {
				refuseTicks = REFUSE_TICKS;
				e = Event.REFUSE;
			}
		}
		// one spur at a time comes back, never during a burst
		int need = Math.max(1, rechargeTicks);
		if (hastened) {
			need = Math.max(1, need / 2); // 1.46.0: calmed by a stroke, the next one comes back twice as fast
		}
		if (available < max && boostTicks == 0) {
			if (++chargeTicks >= need) {
				chargeTicks = 0;
				available++;
				hastened = false;
			}
			charge = available < max ? Math.min(1, (double) chargeTicks / need) : 0;
		} else if (available >= max) {
			chargeTicks = 0;
			charge = 0;
			hastened = false;
		} else {
			charge = Math.min(1, (double) chargeTicks / need);
		}
		last = e;
		return e;
	}

	/** The multiplier of the step's speed now: {@code 1 + boost} during a burst, {@link #REFUSE_FACTOR} after a refusal, else 1. */
	public double speedFactor(double boost) {
		if (boostTicks > 0) {
			return 1 + Math.max(0, boost);
		}
		return refuseTicks > 0 ? REFUSE_FACTOR : 1;
	}

	/** Is a burst under way? */
	public boolean boosting() {
		return boostTicks > 0;
	}

	public int boostTicks() {
		return boostTicks;
	}

	/** The spurs ready now. */
	public int available() {
		return available;
	}

	/** The spurs there are. */
	public int max() {
		return max;
	}

	/** How far the spur coming back has come, 0..1 (0 when they are all ready). */
	public double charge() {
		return charge;
	}

	/** What the last tick did. */
	public Event last() {
		return last;
	}

	/** Packs the spurs for the clients: ready + 16 x total (0..15 each), and 1.46.0 the bonus spur x 256. */
	public int packed() {
		return pack(available, max) | (Math.min(15, bonus) & 15) << 8;
	}

	/** 1.46.0: the bonus spurs in a packed value. */
	public static int packedBonus(int packed) {
		return packed >> 8 & 15;
	}

	// ------------------------------------------------------------------ 1.46.0: meals, the bond, a calming stroke (team A)

	/** Brings back {@code n} spurs at once (a meal), never above those there are. */
	public void refill(int n) {
		available = Math.min(max, available + Math.max(0, n));
		if (available >= max) {
			chargeTicks = 0;
			charge = 0;
			hastened = false;
		}
	}

	/** Brings them all back (a hay bale, a golden meal). */
	public void refillAll() {
		refill(max);
	}

	/** One bonus spur more (a golden meal), at most {@value #MAX_BONUS}, spent before the others; none without spurs. */
	public void addBonus() {
		if (max > 0) {
			bonus = Math.min(MAX_BONUS, bonus + 1);
		}
	}

	/** Takes {@code n} ready spurs away at once, without a burst (the API, the gametest); returns how many were taken. */
	public int drain(int n) {
		int k = Math.max(0, Math.min(n, available));
		available -= k;
		return k;
	}

	/** The bonus spurs now. */
	public int bonus() {
		return bonus;
	}

	/** The next spur comes back twice as fast (a stroke calmed the horse after a refusal); nothing when they are all there. */
	public void hasten() {
		if (available < max) {
			hastened = true;
		}
	}

	/** Is the next spur coming back twice as fast? */
	public boolean hastened() {
		return hastened;
	}

	public static int pack(int available, int max) {
		return (Math.max(0, Math.min(15, available)) & 15) | (Math.max(0, Math.min(15, max)) & 15) << 4;
	}

	/** The spurs ready in a packed value. */
	public static int packedAvailable(int packed) {
		return packed & 15;
	}

	/** The spurs there are in a packed value. */
	public static int packedMax(int packed) {
		return packed >> 4 & 15;
	}

	/** Ticks of a duration in seconds (at least one). */
	public static int ticks(double seconds) {
		return Math.max(1, (int) Math.round(seconds * 20));
	}
}
