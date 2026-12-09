package fr.medievalships.core.caravan;

/**
 * 1.48.1 (team D): where the driver of a caravan looks, as every player sees him: straight ahead along his horse, at most a
 * glance into the turns, whatever way his camera is turned (the camera and what he aims at do not change: only his render
 * state's head does). Pure: tested without Minecraft.
 */
public final class CaravanDriverGaze {
	/** The share of the horse's angle to the body he follows with his eyes. */
	public static final float SHARE = 0.5f;
	/** The widest glance into a turn (degrees). */
	public static final float MAX_YAW = 10f;
	/** His head a little down, on the road ahead (degrees, positive down). */
	public static final float PITCH = 3f;

	private CaravanDriverGaze() {
	}

	/**
	 * The head's yaw relative to his body (degrees, positive to the right) for the horse turned {@code horseToBody} degrees
	 * from his body (positive to the right; any angle, wrapped here).
	 */
	public static float headYaw(float horseToBody) {
		float a = wrap(horseToBody);
		return Math.max(-MAX_YAW, Math.min(MAX_YAW, SHARE * a));
	}

	/** The head's pitch (degrees, positive down), whatever he aims at. */
	public static float headPitch() {
		return PITCH;
	}

	static float wrap(float degrees) {
		float a = degrees % 360f;
		if (a >= 180f) {
			a -= 360f;
		} else if (a < -180f) {
			a += 360f;
		}
		return a;
	}
}
