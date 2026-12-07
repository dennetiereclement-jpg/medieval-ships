package fr.medievalships.core;

/**
 * 1.42.0: the motion of the pilot camera ({@code client.vehicle.VehicleCamera}), pure arithmetic (JUnit): every value
 * follows its target through a critically damped spring (exact solution, any frame rate, never overshooting from rest), so
 * the camera never jumps.
 *
 * <ul>
 * <li>its yaw follows the vehicle's heading with a slight lag in the turns; only the yaw: the pitch, roll and bobbing of
 * the hull never reach it, and the height of the point it looks at is filtered (waves, swell);</li>
 * <li>held left button + mouse: free orbit around the vehicle (any yaw, bounded elevation up to a view from above the
 * deck) as offsets on top of the follow; released, the offsets wait {@link #returnDelay} seconds then spring back to
 * zero;</li>
 * <li>the wheel zooms between the framing's limits;</li>
 * <li>a ray from the focus to the camera against the world ({@link Collider}) brings it in front of walls and cliffs:
 * never beyond the thin ray's hit, softly towards the fat ray's one, and back out slowly.</li>
 * </ul>
 * Angles in degrees with Minecraft's conventions (yaw 0 = looking south +Z, pitch positive = looking down).
 */
public final class PilotCameraRig {
	/** Lowest and highest elevation of the camera seen from the focus (degrees above the horizon). */
	public static final double MIN_ELEVATION = -8, MAX_ELEVATION = 85;
	/** Spring rates (1/s): yaw following the heading, orbit return, zoom, focus height, collision pull-in and push-out. */
	public static final double FOLLOW_RATE = 4.0, RETURN_RATE = 2.6, ZOOM_RATE = 8.0, FOCUS_RATE = 2.5, PULL_IN_RATE = 14.0,
			PUSH_OUT_RATE = 1.8;
	/** One wheel notch multiplies or divides the distance by this. */
	public static final double ZOOM_STEP = 1.12;
	/** Degrees of orbit per unit of mouse delta (the vanilla look's 0.15), times the player's orbit sensitivity. */
	public static final double DEG_PER_MOUSE = 0.15;
	/** A focus height change larger than this (blocks) is a jump (a teleport, a respawn): followed at once. */
	public static final double FOCUS_JUMP = 12.0;
	/** Closest the camera comes to the focus when a wall is right behind it (blocks). */
	public static final double MIN_DISTANCE = 0.6;

	/** The world along a ray from the focus. */
	@FunctionalInterface
	public interface Collider {
		/**
		 * How far from the focus {@code (fx, fy, fz)} along the unit direction {@code (dx, dy, dz)} the camera may stand:
		 * {@code {hard, soft}} with {@code hard} the thin ray's free length (the camera never goes past it) and {@code soft
		 * <= hard} a fat ray's one (where the camera settles); {@code maxDist} for both when nothing is in the way.
		 */
		double[] limit(double fx, double fy, double fz, double dx, double dy, double dz, double maxDist);
	}

	/** A camera placement: world position and look angles. */
	public record Pose(double x, double y, double z, double yaw, double pitch) {
		public double distanceTo(Pose o) {
			return Math.sqrt((x - o.x) * (x - o.x) + (y - o.y) * (y - o.y) + (z - o.z) * (z - o.z));
		}
	}

	/** A critically damped spring: position and velocity. */
	public static final class Spring {
		public double x, v;

		public void reset(double value) {
			x = value;
			v = 0;
		}

		/** Moves towards {@code target} for {@code dt} seconds at rate {@code omega} (exact solution of x'' = -2wx' - w^2(x-t)). */
		public void step(double target, double omega, double dt) {
			if (dt <= 0) {
				return;
			}
			double y = x - target;
			double e = Math.exp(-omega * dt);
			double c = v + omega * y;
			x = target + (y + c * dt) * e;
			v = (v - omega * c * dt) * e;
		}
	}

	// ---- the player's settings (VehicleCameraSettings)
	/** Seconds after the button is released before the camera swings back behind the vehicle. */
	public double returnDelay = 1.5;
	/** Multiplies the orbit's mouse sensitivity. */
	public double orbitSensitivity = 1.0;
	/** Multiplies the lag of the yaw in the turns (0: rigidly behind). */
	public double turnLag = 1.0;
	/** Does the camera stop in front of blocks? */
	public boolean collisions = true;
	/**
	 * 1.44.0: the mouse alone orbits (no button held: {@link #orbit} at any time); the offsets stay put while the vehicle
	 * stands still, and swing back behind it progressively once it has rolled {@link #recenterDelay} seconds without the
	 * mouse moving ({@link #rolling}).
	 */
	public boolean freeLook;
	/** 1.44.0: seconds of rolling without the mouse before the free look swings back behind (0: never). */
	public double recenterDelay = 4.0;
	/** 1.44.0: is the vehicle rolling (set each frame by the caller)? */
	public boolean rolling;
	/** 1.44.0: the free look's return rate (1/s): slower than the button's, a progressive swing back. */
	public static final double RECENTER_RATE = 1.2;
	/** 1.44.0: seconds the vehicle has rolled since the mouse last moved (free look). */
	private double idleRolling;
	/** 1.44.0: look deltas (both axes together) under which the mouse is still (free look; a smoothed camera's tail). */
	public static final double STILL_MOUSE = 0.01;

	// ---- state
	private boolean started;
	private final Spring yaw = new Spring();
	private final Spring orbitYaw = new Spring();
	private final Spring orbitPitch = new Spring();
	private final Spring zoom = new Spring();
	private final Spring focusY = new Spring();
	private final Spring distance = new Spring();
	private double zoomTarget = 1.0;
	private double minZoom = VehicleFraming.ZOOM_MIN, maxZoom = VehicleFraming.ZOOM_MAX;
	private double baseElevation = VehicleFraming.ELEVATION_DEG;
	private boolean held;
	private double sinceRelease = Double.MAX_VALUE;
	private double lastHard = Double.NaN, lastSoft = Double.NaN;
	/** The last frame's camera stood at the free distance (no wall pulled it in). */
	private boolean atFree;

	/** Forgets everything: the next {@link #update} starts behind the vehicle, offsets and zoom cleared. */
	public void reset() {
		started = false;
		held = false;
		sinceRelease = Double.MAX_VALUE;
		zoomTarget = 1.0;
		orbitYaw.reset(0);
		orbitPitch.reset(0);
		zoom.reset(1);
		distance.reset(Double.NaN);
		idleRolling = 0;
	}

	/** The left button went down: the mouse now orbits. */
	public void press() {
		held = true;
	}

	/** The left button went up: the offsets stay for {@link #returnDelay} seconds, then return (the short way round). */
	public void release() {
		if (!held) {
			return;
		}
		held = false;
		sinceRelease = 0;
		orbitYaw.x = wrap(orbitYaw.x);
	}

	public boolean held() {
		return held;
	}

	/** Mouse movement while the button is held (vanilla look deltas: right and down are positive). */
	public void orbit(double mouseDx, double mouseDy) {
		if (freeLook && !(Math.abs(mouseDx) + Math.abs(mouseDy) > STILL_MOUSE)) {
			return; // 1.44.0: vanilla gives the look deltas every frame, (0, 0) when the mouse is still: not a movement
		}
		double k = DEG_PER_MOUSE * Math.max(0.05, orbitSensitivity);
		orbitYaw.x += mouseDx * k;
		orbitYaw.v = 0;
		// looking down (mouse down) raises the camera towards a view from above
		orbitPitch.x = clamp(orbitPitch.x + mouseDy * k, MIN_ELEVATION - baseElevation, MAX_ELEVATION - baseElevation);
		orbitPitch.v = 0;
		sinceRelease = 0;
		if (freeLook) {
			orbitYaw.x = wrap(orbitYaw.x); // the swing back goes the short way round
			idleRolling = 0;
		}
	}

	/** 1.44.0: seconds the vehicle has rolled since the mouse last moved (free look). */
	public double idleRolling() {
		return idleRolling;
	}

	/** Wheel: positive = zoom in (closer). Bounded by the framing's limits. */
	public void zoomBy(double notches) {
		if (Double.isNaN(notches) || notches == 0) {
			return;
		}
		zoomTarget = clamp(zoomTarget * Math.pow(ZOOM_STEP, -notches), minZoom, maxZoom);
	}

	/**
	 * The camera for this frame.
	 *
	 * @param dt      seconds since the previous frame (clamped to 0.1: a pause or a hitch never makes it leap)
	 * @param fx      focus point (world), see {@code PilotedVehicle#cameraFocus}
	 * @param heading vehicle heading (yaw, degrees)
	 * @param framing distance, height and zoom limits ({@link VehicleFraming})
	 * @param world   the blocks along the ray, or null (no collisions)
	 */
	public Pose update(double dt, double fx, double fy, double fz, double heading, VehicleFraming.Framing framing, Collider world) {
		dt = Double.isNaN(dt) ? 0 : clamp(dt, 0, 0.1);
		minZoom = framing.minRadius() / framing.radius();
		maxZoom = framing.maxRadius() / framing.radius();
		zoomTarget = clamp(zoomTarget, minZoom, maxZoom);
		baseElevation = framing.elevationDeg();
		if (!started) {
			started = true;
			yaw.reset(heading);
			focusY.reset(fy);
			zoom.reset(zoomTarget);
			distance.reset(Double.NaN); // placed at once below (no swing in from the focus)
		}
		// the height of the focus, filtered: the swell and the bobbing do not shake the camera
		if (Math.abs(fy - focusY.x) > FOCUS_JUMP) {
			focusY.reset(fy);
		} else {
			focusY.step(fy, FOCUS_RATE, dt);
		}
		// the yaw follows the heading, a little late in the turns (the shortest way round)
		double target = yaw.x + wrap(heading - yaw.x);
		if (turnLag <= 0.01) {
			yaw.reset(target);
		} else {
			yaw.step(target, FOLLOW_RATE / turnLag, dt);
		}
		if (Math.abs(yaw.x) > 7200) {
			double w = wrap(yaw.x);
			yaw.x = w;
		}
		if (freeLook && !held) {
			// 1.44.0: the mouse alone orbits; the offsets stay at a standstill, swing back once it rolled a while untouched
			if (rolling) {
				idleRolling += dt;
				if (recenterDelay > 0 && idleRolling >= recenterDelay) {
					orbitYaw.step(0, RECENTER_RATE, dt);
					orbitPitch.step(0, RECENTER_RATE, dt);
				}
			}
		} else if (!held) {
			// released: after the delay the orbit swings back behind
			if (sinceRelease < Double.MAX_VALUE) {
				sinceRelease += dt;
			}
			if (sinceRelease >= returnDelay) {
				orbitYaw.step(0, RETURN_RATE, dt);
				orbitPitch.step(0, RETURN_RATE, dt);
			}
		}
		zoom.step(zoomTarget, ZOOM_RATE, dt);

		double radius = framing.radius() * zoom.x;
		double elevation = clamp(baseElevation + orbitPitch.x, MIN_ELEVATION, MAX_ELEVATION);
		double lookYaw = yaw.x + orbitYaw.x;
		double ry = Math.toRadians(lookYaw), re = Math.toRadians(elevation);
		// the camera looks along (-sin yaw, ., cos yaw) and stands behind the focus, above it
		double dx = Math.sin(ry) * Math.cos(re), dy = Math.sin(re), dz = -Math.cos(ry) * Math.cos(re);
		double hard = radius, soft = radius;
		if (collisions && world != null) {
			double[] l = world.limit(fx, focusY.x, fz, dx, dy, dz, radius);
			if (l != null && l.length >= 2) {
				hard = clamp(l[0], MIN_DISTANCE, radius);
				soft = clamp(Math.min(l[1], hard), MIN_DISTANCE, hard);
			}
		}
		lastHard = hard;
		lastSoft = soft;
		if (Double.isNaN(distance.x) || atFree && soft >= radius - 1e-9) {
			distance.reset(soft); // nothing in the way, now or just before: the zoom's own spring smooths it
		} else if (soft < distance.x) {
			distance.step(soft, PULL_IN_RATE, dt);
		} else {
			distance.v = Math.max(0, distance.v); // going back out: never on towards the wall any more
			distance.step(soft, PUSH_OUT_RATE, dt);
		}
		if (distance.x > hard) {
			// never through the wall: stopped there
			distance.x = hard;
			distance.v = 0;
		}
		atFree = distance.x >= radius - 0.02;
		double d = distance.x;
		return new Pose(fx + dx * d, focusY.x + dy * d, fz + dz * d, wrap(lookYaw), elevation);
	}

	/**
	 * Between two placements: {@code t} 0..1 eased (smoothstep), the yaw the short way round. Used for the entry from the
	 * player's own view and the return to it.
	 */
	public static Pose blend(Pose from, Pose to, double t) {
		double s = clamp(t, 0, 1);
		s = s * s * (3 - 2 * s);
		double yaw = from.yaw() + wrap(to.yaw() - from.yaw()) * s;
		return new Pose(from.x() + (to.x() - from.x()) * s, from.y() + (to.y() - from.y()) * s, from.z() + (to.z() - from.z()) * s,
				wrap(yaw), from.pitch() + (to.pitch() - from.pitch()) * s);
	}

	// ---- read-outs (tests, debug)

	public double orbitYaw() {
		return orbitYaw.x;
	}

	public double orbitPitch() {
		return orbitPitch.x;
	}

	public double zoom() {
		return zoom.x;
	}

	public double zoomTarget() {
		return zoomTarget;
	}

	/** Current camera - focus distance (after the collisions). */
	public double distance() {
		return distance.x;
	}

	/** The yaw the camera follows (the heading, late in the turns), without the orbit. */
	public double followYaw() {
		return wrap(yaw.x);
	}

	/** The filtered focus height. */
	public double focusY() {
		return focusY.x;
	}

	/** The thin and fat rays' free lengths of the last frame. */
	public double lastHard() {
		return lastHard;
	}

	public double lastSoft() {
		return lastSoft;
	}

	/** Degrees to -180..180. */
	public static double wrap(double deg) {
		double d = deg % 360.0;
		if (d >= 180.0) {
			d -= 360.0;
		}
		if (d < -180.0) {
			d += 360.0;
		}
		return d;
	}

	private static double clamp(double v, double lo, double hi) {
		return Math.max(lo, Math.min(hi, v));
	}
}
