package fr.medievalships.core;

/**
 * The necromantic decorations' settings (1.36.0, {@code "server": {"necro": {...}}} of {@code config/medievalships.json}).
 * Each client reads its own file (like {@code tentRenderDistance}): the distances of drawing, details, animation and
 * effects, the particles and the ambient sounds on or off. Nothing here runs on the server: the decorations have no server
 * ticker. 1.39.0: the battlefield decorations' settings ({@link BatailleSettings}) are these and a few more.
 */
public class NecroSettings {
	public static final double DEFAULT_RENDER = 64.0, DEFAULT_DETAIL = 24.0, DEFAULT_ANIMATION = 32.0, DEFAULT_EFFECTS = 24.0;

	/** The decoration is drawn within this distance (blocks, 8-512); beyond, nothing. */
	public double renderDistance = DEFAULT_RENDER;
	/** Its small details (the {@code detail} bones) within this one (blocks, 0-256). */
	public double detailDistance = DEFAULT_DETAIL;
	/** Its animated bones move (hover, turn, pulse) within this one (blocks, 0-256); beyond, they are drawn still, at rest. */
	public double animationDistance = DEFAULT_ANIMATION;
	/** Its particles and sounds play only for a player within this distance (blocks, 0-64). */
	public double effectsDistance = DEFAULT_EFFECTS;
	/** The particles at the {@code fx_*} points (also follows the game's particle setting). */
	public boolean particles = true;
	/** The ambient sounds (whispers, hum, bones cracking, pulse), far apart and quiet. */
	public boolean sounds = true;

	/** Clamps the values to sane ranges (NaN gives the default). */
	public NecroSettings sanitize() {
		renderDistance = clamp(renderDistance, 8, 512, DEFAULT_RENDER);
		detailDistance = clamp(detailDistance, 0, 256, DEFAULT_DETAIL);
		animationDistance = clamp(animationDistance, 0, 256, DEFAULT_ANIMATION);
		effectsDistance = clamp(effectsDistance, 0, 64, DEFAULT_EFFECTS);
		return this;
	}

	private static double clamp(double v, double lo, double hi, double ifNaN) {
		return Double.isNaN(v) ? ifNaN : Math.max(lo, Math.min(hi, v));
	}
}
