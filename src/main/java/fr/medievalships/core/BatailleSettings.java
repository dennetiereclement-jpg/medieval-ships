package fr.medievalships.core;

/**
 * The battlefield decorations' settings (1.39.0, {@code "server": {"bataille": {...}}} of {@code config/medievalships.json}).
 * Each client reads its own file, like the jungle's {@code "jungle"}: the distances of drawing, details, animation and
 * effects and the particles and sounds on or off ({@link NecroSettings}), plus the animation on or off, how dense the
 * particles are ({@code particleChance}) and the smoke of the burnt carts ({@code cartSmoke}, off by default); 1.40.0, the
 * siege engines' triggered animations ({@code siegeAnimations}: off, they are drawn still, at rest or in the last pose of a
 * "hold" animation) and their sounds ({@code siegeSounds}). Nothing here runs on the server: the decorations have no server
 * ticker, and their flames are only drawn (no fire, nothing burns).
 */
public final class BatailleSettings extends NecroSettings {
	public static final double DEFAULT_PARTICLE_CHANCE = 1.0, MAX_PARTICLE_CHANCE = 3.0;

	/** The animation of the cloth, lanterns, flames and embers (off: everything drawn still). */
	public boolean animation = true;
	/** How many particles: 1 the default, 0 none, up to {@value #MAX_PARTICLE_CHANCE} times more. */
	public double particleChance = DEFAULT_PARTICLE_CHANCE;
	/**
	 * The light smoke of the burnt carts and siege engine (their {@code fx_cartsmoke} points): off by default; the black smoke
	 * of the burning wreckage and the campfire's smoke are not concerned.
	 */
	public boolean cartSmoke = false;
	/**
	 * 1.40.0: the siege engines' triggered animations ({@code /bataille anim}) are played within {@code animationDistance};
	 * off, the engines are drawn still (at rest, or in the last pose of a "hold" animation) and their events are not played.
	 */
	public boolean siegeAnimations = true;
	/**
	 * 1.40.0: the sounds of those animations (wood creaking, the release, the ballista's string, the projectile's whoosh, the
	 * impact, wheels, chains); off, only their dust is played.
	 */
	public boolean siegeSounds = true;

	// ---- 1.41.0: the interactive siege engines (read by the server: these decide what the players may do)

	/** The modes of {@link #siegeCombat}. */
	public static final String DECORATIF = "decoratif", COMBAT = "combat";
	/**
	 * 1.41.0: the players may fire, reload and turn the engines and carry ammunition (right clicks, no command); off, the
	 * engines and stocks are decorations again (the commands and the API still work).
	 */
	public boolean siegeInteract = true;
	/**
	 * 1.41.0: {@code "decoratif"} (default: the shots hurt nobody) or {@code "combat"}: the trebuchet hurts around its impact,
	 * the ballista the first target along its bolt's path; PvE enemies only (hostile monsters, entities with
	 * {@link #enemyTag} or in {@link #enemyTeam}, or the user's own rule, {@code BatailleApi}); never a player, never the
	 * shooter's team. Never a block changed, never a projectile entity.
	 */
	public String siegeCombat = DECORATIF;
	/** 1.41.0, combat mode: the trebuchet's damage at the impact (half hearts) and its radius (blocks). */
	public double trebuchetDamage = 20.0, trebuchetRadius = 4.0;
	/** 1.41.0, combat mode: the ballista's damage to the first target along its path (half hearts). */
	public double balisteDamage = 16.0;
	/** 1.41.0, combat mode: the command tag ({@code /tag}) and the scoreboard team that mark an entity as an enemy. */
	public String enemyTag = "ennemi", enemyTeam = "ennemi";
	/** 1.41.0: the state of an engine newly placed ({@code "charge"} or {@code "decharge"}). */
	public String engineInitialState = "charge";
	/**
	 * 1.41.0: the yaw range (degrees each way around the placed facing) and turning speed (degrees per second) of the
	 * trebuchets and the ballista; -1 keeps the descriptor's (trebuchet ±30° at 15°/s, ballista ±60° at 45°/s).
	 */
	public double trebuchetYawLimit = -1, trebuchetTurnSpeed = -1, balisteYawLimit = -1, balisteTurnSpeed = -1;
	/** 1.41.0: a pilot farther than this from his engine (blocks) lets go of it. */
	public double controlDistance = 6.0;
	/** 1.41.0: how much slower a player carrying ammunition walks (0.25: 25 % slower). */
	public double carrySlowdown = 0.25;
	/** 1.41.0: the mode of a stock newly placed ({@code "illimite"} or {@code "limite"}; {@code /bataille stock} per stock). */
	public String stockMode = "illimite";
	/** 1.41.0: how many a limited stock zone without bones holds (a zone with bones holds as many as its bones). */
	public int stockLimitedCount = SiegeStock.DEFAULT_COUNT;
	/** 1.41.0: does a limited stock resupply itself (off by default), one ammunition every {@link #stockResupplySeconds}? */
	public boolean stockResupply = false;
	public int stockResupplySeconds = 300;

	/** Is the combat mode on? */
	public boolean combat() {
		return COMBAT.equals(siegeCombat);
	}

	/** Clamps the values to sane ranges (NaN gives the default). */
	@Override
	public BatailleSettings sanitize() {
		super.sanitize();
		particleChance = Double.isNaN(particleChance) ? DEFAULT_PARTICLE_CHANCE : Math.max(0.0, Math.min(MAX_PARTICLE_CHANCE, particleChance));
		String combatMode = siegeCombat == null ? "" : siegeCombat.trim().toLowerCase(java.util.Locale.ROOT).replace('é', 'e');
		siegeCombat = COMBAT.equals(combatMode) ? COMBAT : DECORATIF;
		trebuchetDamage = range(trebuchetDamage, 0, 1000, 20.0);
		trebuchetRadius = range(trebuchetRadius, 0, 32, 4.0);
		balisteDamage = range(balisteDamage, 0, 1000, 16.0);
		enemyTag = enemyTag == null ? "" : enemyTag.trim();
		enemyTeam = enemyTeam == null ? "" : enemyTeam.trim();
		SiegeEngine.State initial = SiegeEngine.State.of(engineInitialState);
		engineInitialState = initial == SiegeEngine.State.DECHARGE ? "decharge" : "charge";
		trebuchetYawLimit = override(trebuchetYawLimit, SiegeEngine.MAX_YAW_LIMIT);
		balisteYawLimit = override(balisteYawLimit, SiegeEngine.MAX_YAW_LIMIT);
		trebuchetTurnSpeed = override(trebuchetTurnSpeed, SiegeEngine.MAX_TURN_SPEED);
		balisteTurnSpeed = override(balisteTurnSpeed, SiegeEngine.MAX_TURN_SPEED);
		controlDistance = range(controlDistance, 2, 64, 6.0);
		carrySlowdown = range(carrySlowdown, 0, 0.9, 0.25);
		SiegeStock.Mode mode = SiegeStock.Mode.of(stockMode);
		stockMode = (mode == null ? SiegeStock.Mode.ILLIMITE : mode).key();
		stockLimitedCount = Math.max(1, Math.min(SiegeStock.MAX_COUNT, stockLimitedCount));
		stockResupplySeconds = Math.max(1, Math.min(86400, stockResupplySeconds));
		return this;
	}

	/** The initial state of a new engine. */
	public SiegeEngine.State initialState() {
		return "decharge".equals(engineInitialState) ? SiegeEngine.State.DECHARGE : SiegeEngine.State.CHARGE;
	}

	/** The mode of a new stock. */
	public SiegeStock.Mode initialStockMode() {
		SiegeStock.Mode m = SiegeStock.Mode.of(stockMode);
		return m == null ? SiegeStock.Mode.ILLIMITE : m;
	}

	/** An engine's description with this config's yaw overrides. */
	public SiegeEngine.Spec withOverrides(SiegeEngine.Spec spec) {
		if (spec == null) {
			return null;
		}
		return spec.kind() == SiegeEngine.Kind.TREBUCHET ? spec.withYaw(trebuchetYawLimit, trebuchetTurnSpeed) : spec.withYaw(balisteYawLimit, balisteTurnSpeed);
	}

	private static double range(double v, double lo, double hi, double ifNaN) {
		return Double.isNaN(v) ? ifNaN : Math.max(lo, Math.min(hi, v));
	}

	/** An override: negative (or NaN) for none, else clamped to [0, max]. */
	private static double override(double v, double max) {
		return Double.isNaN(v) || v < 0 ? -1 : Math.min(max, v);
	}
}
