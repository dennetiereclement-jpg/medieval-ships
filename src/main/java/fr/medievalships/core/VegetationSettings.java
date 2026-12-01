package fr.medievalships.core;

/**
 * The necromantic vegetation's settings (1.37.0, {@code "server": {"vegetation": {"particles": true, "particleChance": 0.01}}}
 * of {@code config/medievalships.json}). Each client reads its own file, like the necromantic decorations' {@code "necro"}
 * section: the plants have no server-side behaviour at all (no random tick, no ticker), only the client's display tick, which
 * vanilla calls for a few random blocks around the player.
 *
 * <ul>
 * <li>{@code particles}: the rare particles of the flowers, dense tufts and thorny plants, on or off (also follows the game's
 * particle setting);</li>
 * <li>{@code particleChance}: the chance (0 to {@value #MAX_PARTICLE_CHANCE}) that one display tick of such a plant gives one
 * particle; 0.01 by default, i.e. roughly one particle every few seconds for a whole field around the player.</li>
 * </ul>
 */
public final class VegetationSettings {
	public static final double DEFAULT_PARTICLE_CHANCE = 0.01;
	/** A higher chance would turn the "rare" particles into a permanent emission. */
	public static final double MAX_PARTICLE_CHANCE = 0.25;

	public boolean particles = true;
	public double particleChance = DEFAULT_PARTICLE_CHANCE;

	/** Clamps the chance to 0-{@value #MAX_PARTICLE_CHANCE} (NaN gives the default). */
	public VegetationSettings sanitize() {
		particleChance = Double.isNaN(particleChance) ? DEFAULT_PARTICLE_CHANCE : Math.max(0.0, Math.min(MAX_PARTICLE_CHANCE, particleChance));
		return this;
	}

	/**
	 * Does this display tick give a particle? {@code roll} is a uniform random number in [0, 1). Never when the particles are
	 * off or the chance is 0; the chance is clamped here too (a value set by code without {@link #sanitize}).
	 */
	public boolean emits(double roll) {
		if (!particles) {
			return false;
		}
		double chance = Double.isNaN(particleChance) ? DEFAULT_PARTICLE_CHANCE : Math.max(0.0, Math.min(MAX_PARTICLE_CHANCE, particleChance));
		return roll < chance;
	}
}
