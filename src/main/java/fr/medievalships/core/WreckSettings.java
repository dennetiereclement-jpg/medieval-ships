package fr.medievalships.core;

/**
 * The wrecks' settings (1.38.0, {@code "server": {"wrecks": {...}}} of {@code config/medievalships.json}). Each client reads
 * its own file, like the necromantic decorations' {@code "necro"}: the distances of drawing, details, animation and effects,
 * the particles (and how dense they are), the rare ambient sounds and the animation on or off. Nothing here runs on the
 * server: a wreck has no server ticker.
 */
public final class WreckSettings {
	public static final double DEFAULT_RENDER = 192.0, DEFAULT_DETAIL = 48.0, DEFAULT_ANIMATION = 48.0, DEFAULT_EFFECTS = 32.0;
	public static final double DEFAULT_PARTICLE_CHANCE = 1.0, MAX_PARTICLE_CHANCE = 3.0;

	/** A wreck is drawn within this distance (blocks, 16-512); beyond, nothing. */
	public double renderDistance = DEFAULT_RENDER;
	/** Its small details (the {@code detail} bones, the ship's rigging) within this one (blocks, 0-256). */
	public double detailDistance = DEFAULT_DETAIL;
	/** Its animated bones (rags of sail, algae, vines, lanterns, flames, crystals) move within this one (blocks, 0-256). */
	public double animationDistance = DEFAULT_ANIMATION;
	/** Its particles and sounds play only for a player within this distance (blocks, 0-96). */
	public double effectsDistance = DEFAULT_EFFECTS;
	/** The particles (bubbles, leaves, insects, mist, spectral flames), also following the game's particle setting. */
	public boolean particles = true;
	/** How many particles: 1 the default, 0 none, up to {@value #MAX_PARTICLE_CHANCE} times more. */
	public double particleChance = DEFAULT_PARTICLE_CHANCE;
	/** The rare ambient sounds (wood creaking, whispers of the cursed wrecks). */
	public boolean sounds = true;
	/** The animation of the rags, algae, vines, lanterns and flames (off: everything drawn still). */
	public boolean animation = true;

	/** Clamps the values to sane ranges (NaN gives the default). */
	public WreckSettings sanitize() {
		renderDistance = clamp(renderDistance, 16, 512, DEFAULT_RENDER);
		detailDistance = clamp(detailDistance, 0, 256, DEFAULT_DETAIL);
		animationDistance = clamp(animationDistance, 0, 256, DEFAULT_ANIMATION);
		effectsDistance = clamp(effectsDistance, 0, 96, DEFAULT_EFFECTS);
		particleChance = clamp(particleChance, 0, MAX_PARTICLE_CHANCE, DEFAULT_PARTICLE_CHANCE);
		return this;
	}

	private static double clamp(double v, double lo, double hi, double ifNaN) {
		return Double.isNaN(v) ? ifNaN : Math.max(lo, Math.min(hi, v));
	}
}
