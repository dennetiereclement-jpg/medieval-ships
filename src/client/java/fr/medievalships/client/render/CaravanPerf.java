package fr.medievalships.client.render;

/**
 * 1.45.0: the switches of the caravans' optimisations, for the in-game measure ({@code CaravanPerfGameTest}): {@link #legacy}
 * draws them exactly as 1.44.0 did (every optimisation of 1.45.0 off), so that the same scene is measured both ways in one
 * run; {@link #testTime} freezes their animations' clock (the paired captures of the two ways, pixel for pixel).
 */
public final class CaravanPerf {
	/** Draw the caravans as 1.44.0 did (the measure's reference). */
	public static volatile boolean legacy;
	/** The animations' clock in seconds instead of the world's (NaN: the world's). */
	public static volatile double testTime = Double.NaN;

	private CaravanPerf() {
	}
}
