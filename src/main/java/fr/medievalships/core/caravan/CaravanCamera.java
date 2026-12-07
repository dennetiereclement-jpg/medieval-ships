package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.List;

import fr.medievalships.core.VehicleFraming;

/**
 * Where the pilot camera stands behind a caravan (1.43.0), pure geometry (JUnit). A caravan's body is tall and its horse
 * close in front of it: from the ships' camera (behind, a little above: {@link VehicleFraming#ELEVATION_DEG}) the roof
 * hides the whole horse. So the caravans' camera is placed from the descriptor itself (its collision boxes and the horse's
 * place), so that the driver always sees <b>the horse's head and the road ahead over the roof</b>, whatever the zoom:
 *
 * <ul>
 * <li>the targets: the horse's head ({@link #HEAD_AHEAD} ahead of its origin, {@link #HEAD_Y} high) and the road
 * {@link #ROAD_AHEAD} blocks ahead of its muzzle; the obstacles: the top front edge of each collision box (plus
 * {@link #ROOF_MARGIN} for the roof's luggage and ridges);</li>
 * <li>each pair (obstacle, target) gives a line the camera must stay above; the camera looks down at the steepest of them
 * plus {@link #EXTRA_DEG} (never lower than the ships' angle, never more than {@link #MAX_ELEVATION_DEG});</li>
 * <li>its focus is over the middle of the team (body and horse), on or above every one of those lines: a camera behind it
 * at that angle stays above them all at any distance, so the zoom never hides the horse;</li>
 * <li>its distance frames the whole team (body, horse, shafts) for the player's field of view and window, as the ships'
 * ({@link VehicleFraming#computeBox}).</li>
 * </ul>
 * The ships' camera is not changed. Local frame of the descriptor: +Z forward, +Y up, +X to the left.
 */
public final class CaravanCamera {
	/** The horse's head as the camera must see it: ahead of the horse's origin and above the ground (blocks). */
	public static final double HEAD_AHEAD = 1.55, HEAD_Y = 2.45;
	/** The road the camera must see: this far ahead of the horse's muzzle, on the ground. */
	public static final double ROAD_AHEAD = 4.0;
	/** Added to the top of each collision box (luggage, ridges, lanterns on the roof). */
	public static final double ROOF_MARGIN = 0.15;
	/** Degrees added to the steepest line, and the bounds of the camera's angle above the horizon. */
	public static final double EXTRA_DEG = 3.0, MAX_ELEVATION_DEG = 58.0;

	private CaravanCamera() {
	}

	/**
	 * A caravan's camera: its focus (local), its angle above the horizon (degrees), the team's box relative to nothing
	 * (local: x, y and z extents).
	 */
	public record Placement(double focusX, double focusY, double focusZ, double elevationDeg, double minX, double maxX, double minY, double maxY,
			double minZ, double maxZ) {
	}

	/** The points the camera must see (local {z, y}): the horse's head, then the road ahead. */
	public static List<double[]> targets(CaravanSpec spec) {
		double hz = spec.horseOffset()[2];
		List<double[]> out = new ArrayList<>();
		out.add(new double[] {hz + HEAD_AHEAD, HEAD_Y});
		out.add(new double[] {hz + CaravanMotion.HEAD_FRONT + ROAD_AHEAD, 0});
		return out;
	}

	/** What may hide them (local {z, y}): the top front edge of each collision box, raised by {@link #ROOF_MARGIN}. */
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
		double hz = spec.horseOffset()[2];
		double[] dims = spec.dimensions();
		double halfWidth = Math.max(dims[1], b[3] - b[0]) / 2;
		double minZ = Math.min(b[2], spec.hitch()[2]), maxZ = Math.max(b[5], hz + CaravanMotion.HEAD_FRONT);
		double minY = Math.min(0, b[1]), maxY = Math.max(b[4], CaravanMotion.HEAD_TOP);
		double fz = (minZ + maxZ) / 2;
		List<double[]> targets = targets(spec), obstacles = obstacles(spec);
		double slope = Math.tan(Math.toRadians(VehicleFraming.ELEVATION_DEG - EXTRA_DEG));
		double fy = maxY + ROOF_MARGIN;
		for (double[] t : targets) {
			for (double[] o : obstacles) {
				if (o[0] >= t[0] - 1e-6) {
					continue; // not between the camera and this target
				}
				double s = (o[1] - t[1]) / (t[0] - o[0]);
				slope = Math.max(slope, s);
				// the line through the target and the obstacle, at the focus' z: the focus stays on or above it
				fy = Math.max(fy, o[1] + s * (o[0] - fz));
			}
		}
		double elevation = Math.max(VehicleFraming.ELEVATION_DEG, Math.min(MAX_ELEVATION_DEG, Math.toDegrees(Math.atan(slope)) + EXTRA_DEG));
		double fx = spec.cameraFocus()[0];
		return new Placement(fx, fy, fz, elevation, -halfWidth, halfWidth, minY, maxY, minZ, maxZ);
	}

	/** The camera's distance and height behind and above the focus for the player's view ({@link VehicleFraming#computeBox}). */
	public static VehicleFraming.Framing framing(Placement p, double fovDeg, double aspect, double distanceScale, double heightScale) {
		return VehicleFraming.computeBox(p.minX() - p.focusX(), p.maxX() - p.focusX(), p.minY() - p.focusY(), p.maxY() - p.focusY(),
				p.minZ() - p.focusZ(), p.maxZ() - p.focusZ(), p.elevationDeg(), fovDeg, aspect, distanceScale, heightScale);
	}

	/**
	 * How far above every obstacle the lines from a camera at local (camZ, camY) to the targets pass (blocks; negative: one is
	 * hidden). Obstacles behind the camera or beyond a target do not count.
	 */
	public static double clearance(CaravanSpec spec, double camZ, double camY) {
		double worst = Double.POSITIVE_INFINITY;
		for (double[] t : targets(spec)) {
			for (double[] o : obstacles(spec)) {
				if (o[0] <= camZ || o[0] >= t[0]) {
					continue;
				}
				double y = camY + (t[1] - camY) * (o[0] - camZ) / (t[0] - camZ);
				worst = Math.min(worst, y - o[1]);
			}
		}
		return worst;
	}
}
