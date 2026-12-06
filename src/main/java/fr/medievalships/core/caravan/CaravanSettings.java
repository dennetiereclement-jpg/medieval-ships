package fr.medievalships.core.caravan;

/**
 * The caravans' settings (1.42.0), {@code "server": {"caravanes": {...}}} of {@code config/medievalships.json}. The
 * movement values are the server's; the drawing and effect distances are read by each client from its own file, like the
 * other decorations' ({@code necro}, {@code bataille}...). Who may board is {@code "server": {"caravanPassengers": ...}}
 * ({@link CaravanSeating.Mode}).
 */
public final class CaravanSettings {
	public static final double DEFAULT_MAX_SPEED = 0.26, DEFAULT_REVERSE_SPEED = 0.06;

	/** Top speed at a gallop (blocks per tick: 0.26 = 5.2 blocks per second), 0.05-0.6. */
	public double maxSpeed = DEFAULT_MAX_SPEED;
	/** Top speed backing up (blocks per tick), 0.01-0.2. */
	public double reverseSpeed = DEFAULT_REVERSE_SPEED;
	/** Multiplies the acceleration and the braking (1 = the weight of a loaded wagon), 0.2-4. */
	public double acceleration = 1.0;
	/** Client: the caravan and its horse are drawn within this distance (blocks), 16-512... */
	public double renderDistance = 128.0;
	/** ...the horse's animations and the wheels' turning within this one (beyond, a still team), 0-256... */
	public double animationDistance = 64.0;
	/** ...the small moving details (lanterns, fabrics, gears, the armour's details) within this one, 0-256... */
	public double detailDistance = 40.0;
	/** ...and the particles (smoke, steam, magic, embers) within this one, 0-128. */
	public double effectsDistance = 32.0;
	/**
	 * May every player use {@code /caravane autoriser|retirer} for his own caravan? False (default): admins only, like the
	 * other commands (the players are let in by team, by the API or by an admin's list).
	 */
	public boolean playersMayAuthorize = false;
	/** Client: the themed particles at all. */
	public boolean particles = true;
	/** Client: multiplies the particles' rate, 0-2. */
	public double particleChance = 1.0;
	/** Client: the reins drawn from the driver's hands to the horse's bit. */
	public boolean reins = true;
	/**
	 * Client: use the horse of the external horse mod when it is installed ({@code chevaux.json}, {@code "externe"}); false
	 * always draws the mod's own horse ({@code "secours"}).
	 */
	public boolean externalHorse = true;

	/** Clamps the values (NaN gives the default). */
	public CaravanSettings sanitize() {
		maxSpeed = clamp(maxSpeed, 0.05, 0.6, DEFAULT_MAX_SPEED);
		reverseSpeed = clamp(reverseSpeed, 0.01, 0.2, DEFAULT_REVERSE_SPEED);
		acceleration = clamp(acceleration, 0.2, 4.0, 1.0);
		renderDistance = clamp(renderDistance, 16, 512, 128);
		animationDistance = clamp(animationDistance, 0, 256, 64);
		detailDistance = clamp(detailDistance, 0, 256, 40);
		effectsDistance = clamp(effectsDistance, 0, 128, 32);
		particleChance = clamp(particleChance, 0, 2, 1);
		return this;
	}

	/** The movement values of these settings. */
	public CaravanMotion.Params motionParams() {
		CaravanMotion.Params p = new CaravanMotion.Params();
		p.maxSpeed = maxSpeed;
		p.reverseSpeed = Math.min(reverseSpeed, maxSpeed);
		p.accel *= acceleration;
		p.brake *= acceleration;
		p.drag *= Math.sqrt(acceleration);
		p.stopDrag *= acceleration;
		return p;
	}

	private static double clamp(double v, double lo, double hi, double def) {
		return Double.isNaN(v) ? def : Math.max(lo, Math.min(hi, v));
	}
}
