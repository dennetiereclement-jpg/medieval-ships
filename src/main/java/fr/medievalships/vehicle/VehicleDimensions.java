package fr.medievalships.vehicle;

/**
 * 1.42.0: overall size of a vehicle in blocks, as the pilot camera must frame it (see {@link PilotedVehicle}).
 *
 * @param length along the heading (bow to stern; horse's nose to the caravan's rear steps)
 * @param width  beam (widest point, oars and hanging lanterns included)
 * @param height from the waterline / ground to the top (masts, flags, chimney, crystals)
 */
public record VehicleDimensions(double length, double width, double height) {
	public VehicleDimensions {
		length = Math.max(0.5, length);
		width = Math.max(0.5, width);
		height = Math.max(0.5, height);
	}

	/** The largest of the three: what the camera distance follows. */
	public double size() {
		return Math.max(length, Math.max(width, height * 0.8));
	}
}
