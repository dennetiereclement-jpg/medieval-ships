package fr.medievalships.core.caravan;

/**
 * The caravans' rear door (1.43.0), pure arithmetic (JUnit): when it opens ({@link #shouldOpen}, decided by the server and
 * synced) and how its leaves swing ({@link Swing}, on each client), the bones being the model's {@code porte*} groups
 * ({@link CaravanSpec.Door}).
 *
 * <ul>
 * <li>Open while somebody has the trunk open; for {@link #BOARDING_TICKS} ticks when a passenger takes or leaves a seat
 * inside; and, with the setting {@code caravanes.autoDoor}, while the caravan is stopped and its owner stands on foot less
 * than {@link #AUTO_DISTANCE} blocks from its rear.</li>
 * <li>A swing lasts {@link #SWING_SECONDS} seconds: the leaf eases out towards its stop, knocks it while still moving at
 * {@link #HIT_SECONDS}, rebounds a little ({@link #BOUNCE} of the travel) and settles. It never goes past the open stop
 * (the body, the lanterns, the steps) nor through the frame when it closes.</li>
 * </ul>
 */
public final class CaravanDoor {
	/** Duration of a swing (seconds), the moment it knocks its stop, and how far it rebounds (share of the travel). */
	public static final double SWING_SECONDS = 0.5, HIT_SECONDS = 0.32, BOUNCE = 0.08;
	/** How long the door stays open when a passenger takes or leaves a seat inside (ticks: 1.5 s). */
	public static final int BOARDING_TICKS = 30;
	/** The owner on foot nearer than this to the rear of a stopped caravan opens it ({@code autoDoor}), blocks. */
	public static final double AUTO_DISTANCE = 3.0;
	/** Slower than this (blocks per tick) the caravan counts as stopped. */
	public static final double STOPPED_SPEED = 0.01;
	/** When the closing knock is heard after the door starts closing (ticks). */
	public static final int CLOSE_SOUND_TICKS = (int) Math.round(HIT_SECONDS * 20);

	private CaravanDoor() {
	}

	/**
	 * How far a swing has gone {@code seconds} after it started: 0 at the start, eased out to 1 at {@link #HIT_SECONDS}
	 * (arriving with some speed: it knocks), then back to {@code 1 - BOUNCE} and to 1 again at {@link #SWING_SECONDS}; 1
	 * afterwards, 0 before (or NaN). Never above 1.
	 */
	public static double progress(double seconds) {
		if (!(seconds > 0)) {
			return 0;
		}
		if (seconds >= SWING_SECONDS) {
			return 1;
		}
		if (seconds < HIT_SECONDS) {
			// pushed hard at first, slowing down, still moving when it reaches its stop
			double u = seconds / HIT_SECONDS;
			return u * (1.6 - 0.6 * u);
		}
		double u = (seconds - HIT_SECONDS) / (SWING_SECONDS - HIT_SECONDS);
		return 1 - BOUNCE * Math.sin(Math.PI * u);
	}

	/**
	 * Should the door be open now?
	 *
	 * @param trunkOpen          somebody has the trunk open (or the door is held open)
	 * @param ticksSinceBoarding ticks since a passenger took or left a seat inside (negative or huge: none)
	 * @param autoDoor           the setting {@code caravanes.autoDoor}
	 * @param speed              the caravan's speed (blocks per tick)
	 * @param ownerToRear        the owner's distance to the rear (blocks), NaN when he is aboard, away or offline
	 */
	public static boolean shouldOpen(boolean trunkOpen, long ticksSinceBoarding, boolean autoDoor, double speed, double ownerToRear) {
		if (trunkOpen) {
			return true;
		}
		if (ticksSinceBoarding >= 0 && ticksSinceBoarding < BOARDING_TICKS) {
			return true;
		}
		return autoDoor && Math.abs(speed) < STOPPED_SPEED && ownerToRear < AUTO_DISTANCE;
	}

	/** One door's swing on a client: where it goes, from where, since when (seconds of the world's clock). */
	public static final class Swing {
		private boolean open;
		private double from, to;
		private double start = Double.NEGATIVE_INFINITY;

		/** Puts it open or closed at once (the caravan just came in sight: no swing). */
		public void snap(boolean open) {
			this.open = open;
			from = to = open ? 1 : 0;
			start = Double.NEGATIVE_INFINITY;
		}

		/** Starts swinging open or closed from wherever it is now (nothing when it already goes that way). */
		public void set(boolean open, double now) {
			if (open == this.open) {
				return;
			}
			double here = openness(now);
			this.open = open;
			from = here;
			to = open ? 1 : 0;
			start = now;
		}

		/** Where it is going: open or closed. */
		public boolean open() {
			return open;
		}

		/** 0 closed .. 1 open at a moment (seconds), with the swing's knock and rebound. */
		public double openness(double now) {
			if (start == Double.NEGATIVE_INFINITY) {
				return to;
			}
			return from + (to - from) * progress(now - start);
		}
	}
}
