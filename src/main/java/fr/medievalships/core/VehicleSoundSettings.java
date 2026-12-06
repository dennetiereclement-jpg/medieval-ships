package fr.medievalships.core;

/**
 * 1.42.0: the vehicles' sounds ({@code "server": {"vehicleSounds": {...}}} of {@code config/medievalships.json}), read by
 * each client from its own file: every client computes the sounds of the vehicles near it, nothing goes through the server.
 */
public final class VehicleSoundSettings {
	/** The vehicles' sounds (ships, caravans) from their profiles. */
	public boolean enabled = true;
	/** Multiplies every vehicle sound's volume (0-2). */
	public double volume = 1.0;
	/** Caps the profiles' {@code cull_distance} (blocks, 8-256): beyond, a vehicle is silent. */
	public double maxDistance = 96.0;
	/**
	 * The driver hears his vehicle from his seat although the pilot camera is far behind it (the sounds of the vehicle he
	 * drives are moved by the camera's offset from his eyes).
	 */
	public boolean driverHearsFromSeat = true;

	/** Clamps the values to sane ranges (NaN gives the default). */
	public VehicleSoundSettings sanitize() {
		volume = Double.isNaN(volume) ? 1 : Math.max(0, Math.min(2, volume));
		maxDistance = Double.isNaN(maxDistance) ? 96 : Math.max(8, Math.min(256, maxDistance));
		return this;
	}
}
