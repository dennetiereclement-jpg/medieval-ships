package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.List;

import fr.medievalships.core.VehicleFraming;

/**
 * Where the pilot camera stands behind a caravan (1.43.0), pure geometry (JUnit). A caravan's body is tall and close to
 * its horse: from the ships' camera (from its overall size, focus in the middle of the team) the caravan is small and its
 * roof hides the road. Seeing the horse's head over a roof of 4.6 blocks would need a camera almost overhead (≈ 58°), so
 * the caravans' camera looks at <b>the road ahead</b> instead, from a driver's angle, and frames <b>the caravan</b> close:
 *
 * <ul>
 * <li>its angle above the horizon is {@link #ELEVATION_DEG} (a roof that hides the road from it raises it, never above
 * {@link #MAX_ELEVATION_DEG});</li>
 * <li>the road: a point on the ground {@link #ROAD_AHEAD} blocks ahead of the horse's muzzle; the line from the camera
 * to it passes {@link #ROAD_CLEARANCE} over the top front edge of each collision box (raised by {@link #ROOF_MARGIN} for
 * the luggage and ridges of the roof) at the default zoom and every farther one;</li>
 * <li>the framing: the caravan's body (its collision boxes, the ground under its wheels, its lanterns: the descriptor's
 * width), whole in the picture with the ships' margin ({@link VehicleFraming#MARGIN}), from as close as possible: the
 * focus is over the middle of the body, at the height that gives the smallest distance meeting both (searched once per
 * descriptor, for the default view). At 70° and 16:9 its body takes 16 to 20 % of the screen's width (≈ 11 % before):
 * the road over the roof and the whole body in the picture from ≤ 32° bound how close it can be;</li>
 * <li>the horse's head stays in the picture (behind the roof in a straight line, beside it in the turns and when the
 * player orbits).</li>
 * </ul>
 * The ships' camera is not changed. Local frame of the descriptor: +Z forward, +Y up, +X to the left.
 */
public final class CaravanCamera {
	/** The horse's head: ahead of the horse's origin and above the ground (blocks). */
	public static final double HEAD_AHEAD = 1.55, HEAD_Y = 2.45;
	/** The road the camera must see: this far ahead of the horse's muzzle, on the ground. */
	public static final double ROAD_AHEAD = 8.0;
	/** Added to the top of each collision box (luggage, ridges, lanterns on the roof). */
	public static final double ROOF_MARGIN = 0.15;
	/** How far over the roof (its margin included) the line from the camera to the road passes at the default zoom. */
	public static final double ROAD_CLEARANCE = 0.1;
	/**
	 * The caravans' angle above the horizon (degrees), its ceiling, and the degrees added to the steepest line from the road
	 * over the roof when that one is steeper (no descriptor's is: the steepest is ≈ 23°).
	 */
	public static final double ELEVATION_DEG = 31.0, MAX_ELEVATION_DEG = 32.0, EXTRA_DEG = 3.0;
	/** Farthest the road may push the camera back (blocks), for a roof that hides it from every distance. */
	public static final double FAR = 60.0;
	/** Step of the search for the focus' height (blocks). */
	private static final double STEP = 0.02;

	private CaravanCamera() {
	}

	/**
	 * A caravan's camera: its focus (local), its angle above the horizon (degrees), the framed box (local), and the
	 * smallest distance from the focus from which the road shows over the roof (0: from everywhere).
	 */
	public record Placement(double focusX, double focusY, double focusZ, double elevationDeg, double minX, double maxX, double minY, double maxY,
			double minZ, double maxZ, double roadRadius) {
	}

	/** The point of the road the camera must see (local {z, y}). */
	public static double[] road(CaravanSpec spec) {
		return new double[] {spec.horseOffset()[2] + CaravanMotion.HEAD_FRONT + ROAD_AHEAD, 0};
	}

	/** The horse's head (local {z, y}). */
	public static double[] head(CaravanSpec spec) {
		return new double[] {spec.horseOffset()[2] + HEAD_AHEAD, HEAD_Y};
	}

	/** What may hide the road (local {z, y}): the top front edge of each collision box, raised by {@link #ROOF_MARGIN}. */
	public static List<double[]> obstacles(CaravanSpec spec) {
		List<double[]> out = new ArrayList<>();
		for (double[] b : spec.boxes()) {
			out.add(new double[] {b[5], b[4] + ROOF_MARGIN});
		}
		return out;
	}

	/** The camera of a caravan (see the class). */
	public static Placement of(CaravanSpec spec) {
		double[] b = spec.bodyBounds();
		double halfWidth = Math.max(spec.dimensions()[1], b[3] - b[0]) / 2;
		double minY = Math.min(0, b[1]), maxY = b[4], minZ = b[2], maxZ = b[5];
		double fx = spec.cameraFocus()[0], fz = (minZ + maxZ) / 2;
		double[] road = road(spec);
		double steepest = 0;
		for (double[] o : obstacles(spec)) {
			if (o[0] < road[0]) {
				steepest = Math.max(steepest, (o[1] - road[1]) / (road[0] - o[0]));
			}
		}
		double elevation = Math.max(ELEVATION_DEG, Math.min(MAX_ELEVATION_DEG, Math.toDegrees(Math.atan(steepest)) + EXTRA_DEG));
		// the focus' height: the one that frames the body and keeps the road in sight from the smallest distance
		double top = maxY + ROOF_MARGIN + ROAD_CLEARANCE;
		for (double[] o : obstacles(spec)) {
			if (o[0] < road[0]) {
				double oy = o[1] + ROAD_CLEARANCE, s = (oy - road[1]) / (road[0] - o[0]);
				top = Math.max(top, oy + s * (o[0] - fz));
			}
		}
		double bestY = top, bestR = Double.POSITIVE_INFINITY;
		for (double fy = minY; fy <= top + 1e-9; fy += STEP) {
			double r = Math.max(fitRadius(halfWidth, minY, maxY, minZ, maxZ, fx, fy, fz, elevation, VehicleFraming.DEFAULT_FOV,
					VehicleFraming.DEFAULT_ASPECT), roadRadius(spec, fy, fz, elevation));
			if (r < bestR - 1e-9) {
				bestR = r;
				bestY = fy;
			}
		}
		return new Placement(fx, bestY, fz, elevation, -halfWidth, halfWidth, minY, maxY, minZ, maxZ, roadRadius(spec, bestY, fz, elevation));
	}

	private static double fitRadius(double halfWidth, double minY, double maxY, double minZ, double maxZ, double fx, double fy, double fz,
			double elevationDeg, double fovDeg, double aspect) {
		return VehicleFraming.fitRadius(-halfWidth - fx, halfWidth - fx, minY - fy, maxY - fy, minZ - fz, maxZ - fz, elevationDeg, fovDeg,
				aspect);
	}

	/**
	 * The smallest distance from a focus at local (fz, fy) from which a camera {@code elevationDeg} above the horizon sees
	 * the road over every obstacle with {@link #ROAD_CLEARANCE} (0: from everywhere; {@link #FAR} at most).
	 */
	public static double roadRadius(CaravanSpec spec, double fy, double fz, double elevationDeg) {
		double e = Math.toRadians(elevationDeg), sin = Math.sin(e), cos = Math.cos(e);
		double[] road = road(spec);
		double r = 0;
		for (double[] o : obstacles(spec)) {
			if (o[0] >= road[0]) {
				continue;
			}
			// the camera (fz - R cos e, fy + R sin e) over the line through the road and the obstacle raised by the clearance
			double oy = o[1] + ROAD_CLEARANCE, s = (oy - road[1]) / (road[0] - o[0]);
			double need = oy + s * (o[0] - fz) - fy;
			if (need <= 0) {
				continue;
			}
			double rise = sin - s * cos;
			r = Math.max(r, rise > 1e-3 ? Math.min(FAR, need / rise) : FAR);
		}
		return r;
	}

	/** The camera's distance and height behind and above the focus for the player's view (close framing, see the class). */
	public static VehicleFraming.Framing framing(Placement p, double fovDeg, double aspect, double distanceScale, double heightScale) {
		double fit = VehicleFraming.fitRadius(p.minX() - p.focusX(), p.maxX() - p.focusX(), p.minY() - p.focusY(), p.maxY() - p.focusY(),
				p.minZ() - p.focusZ(), p.maxZ() - p.focusZ(), p.elevationDeg(), fovDeg, aspect);
		return VehicleFraming.fromRadius(Math.max(fit, p.roadRadius()), p.elevationDeg(), distanceScale, heightScale);
	}

	/**
	 * How far over every obstacle the line from a camera at local (camZ, camY) to the road passes (blocks; negative: the
	 * roof hides it). Obstacles behind the camera or beyond the road do not count.
	 */
	public static double clearance(CaravanSpec spec, double camZ, double camY) {
		double[] t = road(spec);
		double worst = Double.POSITIVE_INFINITY;
		for (double[] o : obstacles(spec)) {
			if (o[0] <= camZ || o[0] >= t[0]) {
				continue;
			}
			double y = camY + (t[1] - camY) * (o[0] - camZ) / (t[0] - camZ);
			worst = Math.min(worst, y - o[1]);
		}
		return worst;
	}

	/**
	 * Where a point straight ahead of the camera (local {z, y}, on the caravan's axis) shows on the screen, vertically: -1 the
	 * bottom edge, 0 the middle, 1 the top edge (beyond: out of the picture). The camera stands at local (camZ, camY),
	 * looks down {@code pitchDeg} (Minecraft's pitch), with a vertical field of view of {@code fovDeg}.
	 */
	public static double screenY(double camZ, double camY, double pitchDeg, double fovDeg, double[] point) {
		double below = Math.atan2(camY - point[1], point[0] - camZ);
		return Math.tan(Math.toRadians(pitchDeg) - below) / Math.tan(Math.toRadians(fovDeg) / 2);
	}

	/**
	 * The share of the screen's width the caravan's body (its collision boxes, without the lanterns) takes from
	 * {@code radius} blocks behind the focus, at its widest (the corners nearest the camera), for a vertical field of view
	 * and a window's aspect ratio.
	 */
	public static double widthShare(CaravanSpec spec, Placement p, double radius, double fovDeg, double aspect) {
		double e = Math.toRadians(p.elevationDeg());
		double cy = p.focusY() + radius * Math.sin(e), cz = p.focusZ() - radius * Math.cos(e);
		double fy = -Math.sin(e), fz = Math.cos(e);
		double half = Math.tan(Math.toRadians(fovDeg) / 2) * aspect;
		double lo = Double.POSITIVE_INFINITY, hi = Double.NEGATIVE_INFINITY;
		for (double[] b : spec.boxes()) {
			for (int i = 0; i < 8; i++) {
				double x = ((i & 1) == 0 ? b[0] : b[3]) - p.focusX();
				double y = (i & 2) == 0 ? b[1] : b[4];
				double z = (i & 4) == 0 ? b[2] : b[5];
				double depth = (y - cy) * fy + (z - cz) * fz;
				double sx = x / depth / half;
				lo = Math.min(lo, sx);
				hi = Math.max(hi, sx);
			}
		}
		return (hi - lo) / 2;
	}
}
