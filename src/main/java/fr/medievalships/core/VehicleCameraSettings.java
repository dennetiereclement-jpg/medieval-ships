package fr.medievalships.core;

/**
 * 1.42.0: the pilot camera's settings ({@code "server": {"pilotCamera": {...}}} of {@code config/medievalships.json}). Each
 * client reads its own file, like the decorations' display settings: nothing here is sent by the server, and the camera
 * sends nothing either.
 */
public final class VehicleCameraSettings {
	public static final double DEFAULT_RETURN_DELAY = 1.5, DEFAULT_ENTER = 0.8, DEFAULT_EXIT = 0.6;

	/** The camera behind and above the vehicle while driving it (off: the vanilla views). */
	public boolean enabled = true;
	/** Multiplies the computed distance behind the vehicle (0.3-3). */
	public double distanceScale = 1.0;
	/** Multiplies the computed height above the vehicle (0-3). */
	public double heightScale = 1.0;
	/** Seconds after the left button is released before the camera swings back behind (0-10). */
	public double returnDelaySeconds = DEFAULT_RETURN_DELAY;
	/** Mouse sensitivity of the orbit (0.1-5; 1: like looking around). */
	public double orbitSensitivity = 1.0;
	/** Closest zoom, as a share of the computed distance (0.2-1). */
	public double zoomMin = VehicleFraming.ZOOM_MIN;
	/** Farthest zoom, as a share of the computed distance (1-4). */
	public double zoomMax = VehicleFraming.ZOOM_MAX;
	/** The camera stops in front of blocks (walls, cliffs, bridges) instead of passing through them. */
	public boolean collisions = true;
	/** Lag of the camera in the turns (0: rigidly behind, 1: default, up to 3). */
	public double turnLag = 1.0;
	/** Seconds of the transition from the player's own view when he takes the helm (0-3)... */
	public double enterSeconds = DEFAULT_ENTER;
	/** ...and back to it when he leaves (0-3). */
	public double exitSeconds = DEFAULT_EXIT;
	/**
	 * 1.44.0: driving a caravan, the mouse alone turns the camera round it (no button held; the left button keeps its
	 * action); it swings back behind after {@code caravanes.cameraRecenterSeconds} without the mouse while the team rolls.
	 */
	public boolean mouseOrbitCaravans = true;
	/** 1.44.0: the same at the helm of a ship (false: the left button held orbits, as before). */
	public boolean mouseOrbitShips = false;

	/** Clamps the values to sane ranges (NaN gives the default). */
	public VehicleCameraSettings sanitize() {
		distanceScale = clamp(distanceScale, 0.3, 3, 1);
		heightScale = clamp(heightScale, 0, 3, 1);
		returnDelaySeconds = clamp(returnDelaySeconds, 0, 10, DEFAULT_RETURN_DELAY);
		orbitSensitivity = clamp(orbitSensitivity, 0.1, 5, 1);
		zoomMin = clamp(zoomMin, 0.2, 1, VehicleFraming.ZOOM_MIN);
		zoomMax = clamp(zoomMax, 1, 4, VehicleFraming.ZOOM_MAX);
		turnLag = clamp(turnLag, 0, 3, 1);
		enterSeconds = clamp(enterSeconds, 0, 3, DEFAULT_ENTER);
		exitSeconds = clamp(exitSeconds, 0, 3, DEFAULT_EXIT);
		return this;
	}

	private static double clamp(double v, double lo, double hi, double ifNaN) {
		return Double.isNaN(v) ? ifNaN : Math.max(lo, Math.min(hi, v));
	}
}
