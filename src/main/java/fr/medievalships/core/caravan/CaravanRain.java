package fr.medievalships.core.caravan;

import java.util.List;

/**
 * Rain on a caravan (1.44.0, the clients' ambience, pure): where the water drips off its roof (the eaves, found from the
 * descriptor's collision boxes), how loud the rain drums on the canvas for a passenger inside, how many drops fall per
 * tick.
 *
 * <p>The eaves: the widest box above the chassis (y &ge; 1.5) is either the roof's overhang (it holds the top of the
 * body: caravans 1 to 5, the canvas spreading over the walls), whose underside is the eave, or the walls (caravans 6 to
 * 10, a narrower roof on top), whose top is the eave.
 */
public final class CaravanRain {
	private CaravanRain() {
	}

	/** Local eaves of a body: half-width x (drops at +x and -x), height y, the sides' z from zMin to zMax (zMin: the rear). */
	public record Eaves(double x, double y, double zMin, double zMax, double top) {
		/** The length of the edges the water drips from: both sides and the rear. */
		public double perimeter() {
			return 2 * (zMax - zMin) + 2 * x;
		}
	}

	/** Above this rain strength (0..1, the world's rain gradient) it rains on the caravan. */
	public static final double RAIN_MIN = 0.05;
	/** The drops just outside the edge (blocks). */
	static final double OUT = 0.06;

	/** The eaves of a descriptor's body. */
	public static Eaves eaves(CaravanSpec spec) {
		return eaves(spec.boxes());
	}

	/** The eaves of collision boxes {@code {x1, y1, z1, x2, y2, z2}} (local: +Z forward, +X left). */
	public static Eaves eaves(List<double[]> boxes) {
		double top = 0;
		for (double[] b : boxes) {
			top = Math.max(top, Math.max(b[1], b[4]));
		}
		double[] widest = null;
		double half = 0;
		for (double[] b : boxes) {
			double maxY = Math.max(b[1], b[4]);
			if (maxY < 1.5) {
				continue; // the chassis and the lower body
			}
			double h = Math.max(Math.abs(b[0]), Math.abs(b[3]));
			if (h > half + 1e-6) {
				half = h;
				widest = b;
			}
		}
		if (widest == null) {
			// a body of one low box (the provisional wagon at worst): its top edge
			return new Eaves(1.2, Math.max(1.0, top), -2.0, 2.0, Math.max(1.0, top));
		}
		double minY = Math.min(widest[1], widest[4]), maxY = Math.max(widest[1], widest[4]);
		double y = maxY >= top - 1e-6 ? minY : maxY;
		double zMin = Math.min(widest[2], widest[5]), zMax = Math.max(widest[2], widest[5]);
		return new Eaves(half, y, zMin, zMax, top);
	}

	/**
	 * A drop's place along the eaves (local), {@code u} in [0, 1) along the left side (rear to front), the right side, then
	 * the rear edge (left to right), just outside the edge and a little below it.
	 */
	public static double[] dripPoint(Eaves e, double u) {
		double side = e.zMax() - e.zMin(), rear = 2 * e.x();
		double s = Math.max(0, Math.min(0.999999, u)) * (2 * side + rear);
		if (s < side) {
			return new double[] {e.x() + OUT, e.y() - 0.05, e.zMin() + s};
		}
		s -= side;
		if (s < side) {
			return new double[] {-e.x() - OUT, e.y() - 0.05, e.zMin() + s};
		}
		s -= side;
		return new double[] {e.x() - s, e.y() - 0.05, e.zMin() - OUT};
	}

	/** Is a seat inside the caravan (places 1 to 4, under the canvas; 0 is the driver's bench, outside)? */
	public static boolean inside(int seat) {
		return seat >= 1 && seat <= CaravanSpec.SEATS - 1;
	}

	/**
	 * The canvas loop's volume (0..1) for a passenger inside: nothing under a light drizzle's start, growing with the rain,
	 * louder under a thunderstorm.
	 */
	public static double canvasVolume(double rain, double thunder) {
		if (!(rain > RAIN_MIN)) {
			return 0;
		}
		double r = Math.min(1, (rain - RAIN_MIN) / (1 - RAIN_MIN));
		double t = Math.max(0, Math.min(1, thunder));
		return r * (0.55 + 0.45 * t);
	}

	/** Drops off the eaves per tick (the mean; the caller draws them): discreet, with the rain and the particles' setting. */
	public static double dripsPerTick(double rain, double particleChance, double perimeter) {
		if (!(rain > RAIN_MIN) || !(particleChance > 0)) {
			return 0;
		}
		double r = Math.min(1, (rain - RAIN_MIN) / (1 - RAIN_MIN));
		// about one drop per tick over a 12-block edge in a full rain
		return r * Math.min(2, particleChance) * Math.max(4, perimeter) / 12.0;
	}
}
