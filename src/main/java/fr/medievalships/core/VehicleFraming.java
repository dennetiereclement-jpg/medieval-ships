package fr.medievalships.core;

/**
 * 1.42.0: where the pilot camera ({@code client.vehicle.VehicleCamera}) stands behind a driven vehicle, computed from the
 * vehicle's overall size alone ({@code PilotedVehicle#vehicleDimensions}): pure geometry, no game classes (JUnit).
 *
 * <p>The vehicle is taken as a box {@code length × width × height} whose footprint is centred under the camera's focus
 * point and whose focus sits at {@link #FOCUS_SHARE} of its height (the visual centre the vehicles give as their
 * {@code cameraFocus}). The camera looks at the focus from behind, from {@link #ELEVATION_DEG} above the horizon (the
 * height is half the distance, as in the user's table), and stands at the smallest distance from which the eight corners of
 * the box fall inside the view with a margin ({@link #MARGIN}), for the player's field of view and the window's aspect
 * ratio: a narrow field of view moves the camera back, a wide one brings it closer. A small constant ({@link #BASE}) keeps
 * the small boats from being filmed from too close to the player's head.
 *
 * <p>Calibration (field of view 70°, 16:9): a 5 × 2 × 1.5 boat ≈ 5.5 / 2.8, a 9 × 2.6 × 3.4 caravan ≈ 9.1 / 4.5, a 45 × 12 × 32 ship ≈ 45 / 23, then growing with the
 * size of the vessel; the table for every ship is in {@code docs/CAMERA_ET_SONS.md} (written from {@link #compute}).
 */
public final class VehicleFraming {
	/** Angle of the camera above the horizon, seen from the focus (tan = 0.5: the height is half the distance). */
	public static final double ELEVATION_DEG = Math.toDegrees(Math.atan(0.5));
	/** Height of the focus point in the box, as a share of the vehicle's height from its base. */
	public static final double FOCUS_SHARE = 0.4;
	/** Share of the half field of view the vehicle may fill (the rest is the margin around it). */
	public static final double MARGIN = 0.88;
	/** Distance added to the fitted one (blocks, along the line of sight): the smallest boats are not filmed point-blank. */
	public static final double BASE = 1.5;
	/** The camera never stands closer to the focus than this (blocks). */
	public static final double MIN_RADIUS = 3.0;
	/** Default field of view (degrees, vertical) and aspect ratio of the documented table. */
	public static final double DEFAULT_FOV = 70.0, DEFAULT_ASPECT = 16.0 / 9.0;
	/** Zoom limits as shares of the fitted distance (the wheel moves between them), and the absolute closest zoom. */
	public static final double ZOOM_MIN = 0.45, ZOOM_MAX = 2.2, ZOOM_CLOSEST = 2.5;

	private VehicleFraming() {
	}

	/**
	 * Camera placement for a vehicle.
	 *
	 * @param distance horizontal distance behind the focus (blocks)
	 * @param height   height above the focus (blocks)
	 * @param radius   straight-line distance focus - camera
	 * @param minRadius closest the wheel zooms in (blocks, straight line)
	 * @param maxRadius farthest the wheel zooms out (blocks, straight line)
	 */
	public record Framing(double distance, double height, double radius, double minRadius, double maxRadius) {
		/** Elevation of the camera seen from the focus (degrees). */
		public double elevationDeg() {
			return Math.toDegrees(Math.atan2(height, distance));
		}

		/** The same placement with the player's zoom limits (shares of the radius, see {@link #ZOOM_MIN} / {@link #ZOOM_MAX}). */
		public Framing withZoom(double zoomMin, double zoomMax) {
			double lo = Double.isNaN(zoomMin) ? ZOOM_MIN : clamp(zoomMin, 0.05, 1);
			double hi = Double.isNaN(zoomMax) ? ZOOM_MAX : clamp(zoomMax, 1, 10);
			double min = Math.max(ZOOM_CLOSEST, radius * lo);
			return new Framing(distance, height, radius, min, Math.max(min + 1, radius * hi));
		}
	}

	/** {@link #compute(double, double, double, double, double, double, double)} with the default view and no scaling. */
	public static Framing compute(double length, double width, double height) {
		return compute(length, width, height, DEFAULT_FOV, DEFAULT_ASPECT, 1.0, 1.0);
	}

	/**
	 * @param fovDeg        the player's vertical field of view (degrees; clamped to 30-110)
	 * @param aspect        width / height of the window (clamped to 0.5-4)
	 * @param distanceScale player's setting: multiplies the distance behind
	 * @param heightScale   player's setting: multiplies the height above
	 */
	public static Framing compute(double length, double width, double height, double fovDeg, double aspect, double distanceScale,
			double heightScale) {
		double l = Math.max(0.5, length), w = Math.max(0.5, width), h = Math.max(0.5, height);
		double fov = Math.toRadians(clamp(Double.isNaN(fovDeg) ? DEFAULT_FOV : fovDeg, 30, 110));
		double a = clamp(Double.isNaN(aspect) ? DEFAULT_ASPECT : aspect, 0.5, 4);
		double tanY = Math.tan(fov / 2) * MARGIN;
		double tanX = Math.tan(fov / 2) * a * MARGIN;
		double e = Math.toRadians(ELEVATION_DEG);
		// the smallest radius from which the box fits: the condition only gets easier farther away (bisection)
		double lo = 0.1, hi = 4000;
		if (!fits(l, w, h, lo, e, tanX, tanY)) {
			for (int i = 0; i < 60; i++) {
				double mid = 0.5 * (lo + hi);
				if (fits(l, w, h, mid, e, tanX, tanY)) {
					hi = mid;
				} else {
					lo = mid;
				}
			}
		} else {
			hi = lo;
		}
		double r = Math.max(MIN_RADIUS, hi + BASE);
		double ds = clamp(Double.isNaN(distanceScale) ? 1 : distanceScale, 0.1, 5);
		double hs = clamp(Double.isNaN(heightScale) ? 1 : heightScale, 0, 5);
		double dist = r * Math.cos(e) * ds, up = r * Math.sin(e) * hs;
		double radius = Math.hypot(dist, up);
		double min = Math.max(ZOOM_CLOSEST, radius * ZOOM_MIN);
		double max = Math.max(min + 1, radius * ZOOM_MAX);
		return new Framing(dist, up, radius, min, max);
	}

	/**
	 * 1.43.0: the same placement for a box anywhere around the focus and a chosen elevation. The box's extents are given
	 * relative to the focus (blocks, vehicle-local: +Z forward, +Y up, +X to the left). The fitted distance gets
	 * {@link #BASE} as the ships' does.
	 */
	public static Framing computeBox(double x0, double x1, double y0, double y1, double z0, double z1, double elevationDeg, double fovDeg,
			double aspect, double distanceScale, double heightScale) {
		double r = fitRadius(x0, x1, y0, y1, z0, z1, elevationDeg, fovDeg, aspect) + BASE;
		return fromRadius(r, elevationDeg, distanceScale, heightScale);
	}

	/**
	 * 1.43.0: the smallest distance (straight line, blocks) from which a camera behind the focus, {@code elevationDeg} above
	 * the horizon and looking at it, sees the eight corners of the box inside its view with the margin ({@link #MARGIN}),
	 * without {@link #BASE} (the caravans' close framing: {@code core.caravan.CaravanCamera}).
	 */
	public static double fitRadius(double x0, double x1, double y0, double y1, double z0, double z1, double elevationDeg, double fovDeg,
			double aspect) {
		double fov = Math.toRadians(clamp(Double.isNaN(fovDeg) ? DEFAULT_FOV : fovDeg, 30, 110));
		double a = clamp(Double.isNaN(aspect) ? DEFAULT_ASPECT : aspect, 0.5, 4);
		double tanY = Math.tan(fov / 2) * MARGIN;
		double tanX = Math.tan(fov / 2) * a * MARGIN;
		double e = Math.toRadians(clampElevation(elevationDeg));
		double lo = 0.1, hi = 4000;
		if (fitsBox(x0, x1, y0, y1, z0, z1, lo, e, tanX, tanY)) {
			return lo;
		}
		for (int i = 0; i < 60; i++) {
			double mid = 0.5 * (lo + hi);
			if (fitsBox(x0, x1, y0, y1, z0, z1, mid, e, tanX, tanY)) {
				hi = mid;
			} else {
				lo = mid;
			}
		}
		return hi;
	}

	/**
	 * 1.43.0: the placement of a camera {@code radius} blocks from the focus (never closer than {@link #MIN_RADIUS}),
	 * {@code elevationDeg} above the horizon, with the player's scales and the zoom limits.
	 */
	public static Framing fromRadius(double radius, double elevationDeg, double distanceScale, double heightScale) {
		double e = Math.toRadians(clampElevation(elevationDeg));
		double r = Math.max(MIN_RADIUS, radius);
		double ds = clamp(Double.isNaN(distanceScale) ? 1 : distanceScale, 0.1, 5);
		double hs = clamp(Double.isNaN(heightScale) ? 1 : heightScale, 0, 5);
		double dist = r * Math.cos(e) * ds, up = r * Math.sin(e) * hs;
		double rad = Math.hypot(dist, up);
		double min = Math.max(ZOOM_CLOSEST, rad * ZOOM_MIN);
		double max = Math.max(min + 1, rad * ZOOM_MAX);
		return new Framing(dist, up, rad, min, max);
	}

	private static double clampElevation(double elevationDeg) {
		return clamp(Double.isNaN(elevationDeg) ? ELEVATION_DEG : elevationDeg, 5, 80);
	}

	/**
	 * Do the eight corners of the box fall inside the view of a camera {@code r} blocks from the focus, behind it,
	 * {@code e} radians above the horizon, looking at the focus?
	 */
	static boolean fits(double l, double w, double h, double r, double e, double tanX, double tanY) {
		return fitsBox(-w / 2, w / 2, -FOCUS_SHARE * h, (1 - FOCUS_SHARE) * h, -l / 2, l / 2, r, e, tanX, tanY);
	}

	/** {@link #fits} for a box given by its extents relative to the focus. */
	static boolean fitsBox(double x0, double x1, double y0, double y1, double z0, double z1, double r, double e, double tanX, double tanY) {
		// camera frame: the focus at the origin, +Z forward (the vehicle's heading), +Y up, +X to the left
		double cy = r * Math.sin(e), cz = -r * Math.cos(e);
		// looking at the origin: forward f = -c / r, right = f x up (horizontal), up' = right x f
		double fy = -cy / r, fz = -cz / r;
		// right vector (pointing to -X, the vehicle's starboard): f x Y = (fy*0 - fz*1, ..) -> (-fz, 0, 0) normalised
		double ux = 0, uy = fz, uz = -fy; // up' = right x f with right = (-1, 0, 0): (0*fz - 0*fy, 0*0 - (-1)*fz, (-1)*fy - 0)
		for (int i = 0; i < 8; i++) {
			double x = (i & 1) == 0 ? x0 : x1;
			double y = (i & 2) == 0 ? y0 : y1;
			double z = (i & 4) == 0 ? z0 : z1;
			double vx = x, vy = y - cy, vz = z - cz;
			double depth = vy * fy + vz * fz;
			if (depth < 0.3) {
				return false; // behind the camera or against the lens
			}
			double sx = Math.abs(vx) / depth; // the right vector is (-1, 0, 0): |v . right| = |vx|
			double sy = Math.abs(vx * ux + vy * uy + vz * uz) / depth;
			if (sx > tanX || sy > tanY) {
				return false;
			}
		}
		return true;
	}

	private static double clamp(double v, double lo, double hi) {
		return Math.max(lo, Math.min(hi, v));
	}
}
