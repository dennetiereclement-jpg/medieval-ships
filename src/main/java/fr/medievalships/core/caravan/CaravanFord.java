package fr.medievalships.core.caravan;

/**
 * Fords (1.46.0): crossing shallow water.
 *
 * <p>A wheel or a hoof stands in the ford when the water reaches it: water in the block of its ground (a wheel resting on
 * the bottom of a one-block-deep ford, or on a waterlogged slab). Deep water (water in
 * the block of the ground and in the block above, two blocks or more) still stops the team: the rule of
 * {@link CaravanMotion.Terrain#deepWater}, unchanged.
 *
 * <p>In the ford the team is slower: the speed factor goes from 1 (dry) down to {@code fordSpeed} with every wheel and
 * both hooves in the water. The wheels drip {@value #DRIP_TICKS} ticks after leaving it.
 */
public final class CaravanFord {
	/** The default speed factor in the ford, every wheel and both hooves in it. */
	public static final double DEFAULT_SPEED = 0.6;
	/** How long the wheels drip after the ford (ticks). */
	public static final int DRIP_TICKS = 100;

	/** What the water does at one point. */
	public enum Depth {
		/** no water. */
		DRY,
		/** a ford: crossed, slower. */
		SHALLOW,
		/** deep water: stops the team (the rule of 1.42). */
		DEEP
	}

	private CaravanFord() {
	}

	/**
	 * The water at a point from the blocks at its ground (the same blocks as {@link CaravanMotion.Terrain#deepWater}).
	 *
	 * @param waterAt    the block the point stands in (the block of its ground, a waterlogged slab included) holds water
	 * @param waterAbove the block above that one holds water
	 */
	public static Depth depth(boolean waterAt, boolean waterAbove) {
		if (waterAt && waterAbove) {
			return Depth.DEEP;
		}
		return waterAt ? Depth.SHALLOW : Depth.DRY;
	}

	/**
	 * The share of the team in the water (0..1): the wheels count for half, the hooves for the other half.
	 *
	 * @param wetWheels  wheels in the water
	 * @param wheels     wheels in all (4)
	 * @param wetHooves  hooves in the water (front and back)
	 * @param hooves     hooves in all (2 points)
	 */
	public static double share(int wetWheels, int wheels, int wetHooves, int hooves) {
		double w = wheels > 0 ? Math.max(0, Math.min(1, wetWheels / (double) wheels)) : 0;
		double h = hooves > 0 ? Math.max(0, Math.min(1, wetHooves / (double) hooves)) : 0;
		return (w + h) / 2;
	}

	/** The speed factor for a share of the team in the water ({@code fordSpeed} with all of it). */
	public static double speedFactor(double share, double fordSpeed) {
		double f = Double.isFinite(fordSpeed) ? Math.max(0.2, Math.min(1, fordSpeed)) : DEFAULT_SPEED;
		double s = Double.isFinite(share) ? Math.max(0, Math.min(1, share)) : 0;
		return 1 - s * (1 - f);
	}

	/** How much the wheels drip {@code ticksSinceFord} ticks after leaving the water (1 just out, 0 after {@value #DRIP_TICKS}). */
	public static double drip(long ticksSinceFord) {
		if (ticksSinceFord < 0 || ticksSinceFord >= DRIP_TICKS) {
			return 0;
		}
		double t = ticksSinceFord / (double) DRIP_TICKS;
		return 1 - t * t;
	}
}
