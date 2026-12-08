package fr.medievalships.core.caravan;

/**
 * Ruts (1.46.0, client): the tracks the wheels and the hooves leave on soft ground (snow, sand, earth, mud, paths,
 * gravel, grass), flat decals laid on the top of the blocks, tinted by the ground, fading out over a few tens of seconds.
 *
 * <p>A fixed ring of at most {@code capacity} marks (struct of arrays, nothing allocated once built): the newest
 * overwrites the oldest when it is full, and the expired ones are dropped from the old end. A wheel's track is laid in
 * segments of {@value #SEGMENT} block ({@link Trail}); a hoof leaves a print on each landing. Nothing of it exists on the
 * server.
 */
public final class CaravanTracks {
	/** The most marks kept by default (every caravan together). */
	public static final int DEFAULT_CAPACITY = 1024;
	/** The default life of a mark (seconds). */
	public static final double DEFAULT_SECONDS = 40.0;
	/** A wheel's track is laid in segments of this length (blocks). */
	public static final double SEGMENT = 1.0;
	/** A height change of more than this along a track starts a new one (a step, a slab: no decal across the edge). */
	public static final double STEP = 0.1;
	/** A jump of more than this between two points is a teleport: the track starts over. */
	public static final double JUMP = 3.0;
	/** The two kinds of marks. */
	public static final byte WHEEL = 0, HOOF = 1;
	/** The half width of a wheel's rut and of a hoof print (blocks). */
	public static final float WHEEL_HALF = 0.09f, HOOF_HALF = 0.11f;
	/** The half length of a hoof print (blocks). */
	public static final float HOOF_HALF_LENGTH = 0.13f;

	private final int capacity;
	private final float[] x0, z0, x1, z1, y, half;
	private final long[] born;
	private final int[] color, light;
	private final byte[] kind;
	/** The index of the oldest mark and the count. */
	private int tail, size;
	private long lifeTicks = Math.round(DEFAULT_SECONDS * 20);

	public CaravanTracks() {
		this(DEFAULT_CAPACITY);
	}

	public CaravanTracks(int capacity) {
		this.capacity = Math.max(1, capacity);
		x0 = new float[this.capacity];
		z0 = new float[this.capacity];
		x1 = new float[this.capacity];
		z1 = new float[this.capacity];
		y = new float[this.capacity];
		half = new float[this.capacity];
		born = new long[this.capacity];
		color = new int[this.capacity];
		light = new int[this.capacity];
		kind = new byte[this.capacity];
	}

	public int capacity() {
		return capacity;
	}

	/** The marks kept now (the expired ones included until {@link #prune}). */
	public int size() {
		return size;
	}

	/** How long a mark lasts (ticks, at least one second). */
	public long lifeTicks() {
		return lifeTicks;
	}

	/** Sets the life of the marks (seconds, 1-600). */
	public void setLifeSeconds(double seconds) {
		double s = Double.isFinite(seconds) ? Math.max(1, Math.min(600, seconds)) : DEFAULT_SECONDS;
		lifeTicks = Math.round(s * 20);
	}

	/** Forgets every mark. */
	public void clear() {
		tail = 0;
		size = 0;
	}

	/**
	 * Lays a mark from ({@code ax}, {@code az}) to ({@code bx}, {@code bz}) at the height {@code atY} (the top of the
	 * ground); the oldest is overwritten when the ring is full. Returns the mark's slot.
	 */
	public int add(byte kindOf, double ax, double az, double bx, double bz, double atY, float halfWidth, int argb, int packedLight, long now) {
		int i;
		if (size < capacity) {
			i = (tail + size) % capacity;
			size++;
		} else {
			i = tail;
			tail = (tail + 1) % capacity;
		}
		kind[i] = kindOf;
		x0[i] = (float) ax;
		z0[i] = (float) az;
		x1[i] = (float) bx;
		z1[i] = (float) bz;
		y[i] = (float) atY;
		half[i] = halfWidth;
		color[i] = argb;
		light[i] = packedLight;
		born[i] = now;
		return i;
	}

	/**
	 * A hoof print centred on ({@code cx}, {@code cz}), its length along the direction ({@code dx}, {@code dz}) (need not
	 * be unit).
	 */
	public int addHoof(double cx, double cz, double dx, double dz, double atY, int argb, int packedLight, long now) {
		double len = Math.sqrt(dx * dx + dz * dz);
		if (!(len > 1e-6)) {
			dx = 0;
			dz = 1;
			len = 1;
		}
		double ux = dx / len * HOOF_HALF_LENGTH, uz = dz / len * HOOF_HALF_LENGTH;
		return add(HOOF, cx - ux, cz - uz, cx + ux, cz + uz, atY, HOOF_HALF, argb, packedLight, now);
	}

	/** Drops the expired marks from the old end. */
	public void prune(long now) {
		while (size > 0 && now - born[tail] >= lifeTicks) {
			tail = (tail + 1) % capacity;
			size--;
		}
	}

	/** The slot of the {@code k}-th mark, the oldest first ({@code 0 <= k < size()}). */
	public int slot(int k) {
		return (tail + k) % capacity;
	}

	/**
	 * How visible a mark is at {@code now} (with the frame's fraction): 1 for the first half of its life, then down to 0
	 * at its end (smooth).
	 */
	public float alpha(int slot, double now) {
		return fade(now - born[slot], lifeTicks);
	}

	public static float fade(double age, long lifeTicks) {
		if (!(age >= 0)) {
			return 1f;
		}
		double t = age / Math.max(1, lifeTicks);
		if (t >= 1) {
			return 0f;
		}
		if (t <= 0.5) {
			return 1f;
		}
		double k = (1 - t) * 2;
		return (float) (k * k * (3 - 2 * k));
	}

	public byte kind(int slot) {
		return kind[slot];
	}

	public float x0(int slot) {
		return x0[slot];
	}

	public float z0(int slot) {
		return z0[slot];
	}

	public float x1(int slot) {
		return x1[slot];
	}

	public float z1(int slot) {
		return z1[slot];
	}

	public float y(int slot) {
		return y[slot];
	}

	public float half(int slot) {
		return half[slot];
	}

	public int color(int slot) {
		return color[slot];
	}

	public int light(int slot) {
		return light[slot];
	}

	public long born(int slot) {
		return born[slot];
	}

	/**
	 * One wheel's track as it rolls: fed the wheel's point each tick, says when a segment of {@value #SEGMENT} block is
	 * done ({@link #feed} true: from ({@link #ax}, {@link #az}) to the point fed). A step or a jump starts it over, and so
	 * does hard ground ({@link #cut}).
	 */
	public static final class Trail {
		/** The start of the segment under way. */
		public double ax, az, ay;
		private boolean started;

		/**
		 * The wheel is at ({@code x}, {@code groundY}, {@code z}) on soft ground; returns true when a segment ends there
		 * (read {@link #ax}, {@link #az} first: they move to this point on the next feed).
		 */
		public boolean feed(double x, double groundY, double z) {
			if (!started || Math.abs(groundY - ay) > STEP) {
				restart(x, groundY, z);
				return false;
			}
			double dx = x - ax, dz = z - az;
			double d2 = dx * dx + dz * dz;
			if (d2 > JUMP * JUMP) {
				restart(x, groundY, z);
				return false;
			}
			return d2 >= SEGMENT * SEGMENT;
		}

		/** After a segment was laid: the next one starts where it ended. */
		public void advance(double x, double groundY, double z) {
			restart(x, groundY, z);
		}

		/** Hard ground, water, the air: no track until soft ground again. */
		public void cut() {
			started = false;
		}

		public boolean started() {
			return started;
		}

		private void restart(double x, double groundY, double z) {
			ax = x;
			az = z;
			ay = groundY;
			started = true;
		}
	}
}
