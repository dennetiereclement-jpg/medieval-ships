package fr.medievalships.core.caravan;

/**
 * Roads and rough ground (1.43.0), pure arithmetic (JUnit): the speed a caravan's step asks for is multiplied by the ground
 * under its wheels and under its horse. The server sorts each block with two block tags a datapack may change:
 * {@code medievalships:caravan_routes} (paths, cobbles, stone bricks, smooth stone, bricks, planks: bridges, gravel, packed
 * mud...) is a {@link Surface#ROUTE road}, {@code medievalships:caravan_lent} (sand, snow from three layers, powder snow,
 * mud, soul sand, clay...) is {@link Surface#LENT slow}, anything else {@link Surface#NORMAL normal}.
 *
 * <p>The factor is the average of the wheels' average and the horse's average, each surface counting
 * {@code caravanes.roadSpeed} (road), 1 (normal) or {@code caravanes.roughSpeed} (slow): half the team on a road gives half
 * the bonus. The team's inertia smooths the change of speed.
 */
public final class CaravanRoads {
	/** What a block under a wheel or a hoof is. */
	public enum Surface {
		ROUTE, NORMAL, LENT
	}

	/** The tags (namespace {@code medievalships}, folder {@code data/medievalships/tags/block/}). */
	public static final String ROUTES_TAG = "caravan_routes", SLOW_TAG = "caravan_lent";
	/** Default multipliers on a road and on slow ground. */
	public static final double DEFAULT_ROAD = 1.2, DEFAULT_ROUGH = 0.7;
	/** Snow layers count as slow ground from this many layers (fewer: the ground under them decides). */
	public static final int SNOW_LAYERS_SLOW = 3;

	private CaravanRoads() {
	}

	/** One surface's multiplier. */
	public static double factor(Surface s, double road, double rough) {
		if (s == null) {
			return 1;
		}
		return switch (s) {
			case ROUTE -> road;
			case LENT -> rough;
			case NORMAL -> 1;
		};
	}

	/**
	 * The team's multiplier: the average of the wheels' surfaces and the average of the horse's (its hooves), averaged
	 * together; 1 when nothing is known.
	 */
	public static double factor(Surface[] wheels, Surface[] horse, double road, double rough) {
		double w = mean(wheels, road, rough), h = mean(horse, road, rough);
		if (Double.isNaN(w) && Double.isNaN(h)) {
			return 1;
		}
		if (Double.isNaN(w)) {
			return h;
		}
		if (Double.isNaN(h)) {
			return w;
		}
		return (w + h) / 2;
	}

	private static double mean(Surface[] s, double road, double rough) {
		if (s == null || s.length == 0) {
			return Double.NaN;
		}
		double sum = 0;
		for (Surface x : s) {
			sum += factor(x, road, rough);
		}
		return sum / s.length;
	}

	/** The driver's discreet sign: 1 on a road (faster), -1 on slow ground, 0 otherwise. */
	public static int indicator(double factor) {
		if (factor > 1.02) {
			return 1;
		}
		if (factor < 0.98) {
			return -1;
		}
		return 0;
	}
}
