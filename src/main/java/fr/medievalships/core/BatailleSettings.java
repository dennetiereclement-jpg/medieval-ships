package fr.medievalships.core;

/**
 * The battlefield decorations' settings (1.39.0, {@code "server": {"bataille": {...}}} of {@code config/medievalships.json}).
 * Each client reads its own file, like the jungle's {@code "jungle"}: the distances of drawing, details, animation and
 * effects and the particles and sounds on or off ({@link NecroSettings}), plus the animation on or off, how dense the
 * particles are ({@code particleChance}) and the smoke of the burnt carts ({@code cartSmoke}, off by default). Nothing here
 * runs on the server: the decorations have no server ticker, and their flames are only drawn (no fire, nothing burns).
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

	/** Clamps the values to sane ranges (NaN gives the default). */
	@Override
	public BatailleSettings sanitize() {
		super.sanitize();
		particleChance = Double.isNaN(particleChance) ? DEFAULT_PARTICLE_CHANCE : Math.max(0.0, Math.min(MAX_PARTICLE_CHANCE, particleChance));
		return this;
	}
}
