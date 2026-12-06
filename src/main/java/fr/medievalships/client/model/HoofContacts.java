package fr.medievalships.client.model;

/**
 * When each hoof of the caravan's horse touches the ground (1.42.0): the hoof's height in the horse's frame
 * ({@link HorseRig#hoofPositions}) coming down near its ground (the lowest it went lately, slowly forgotten) after it
 * rose clear of it. The caravan's client plays a step sound there, at that hoof: four beats at the walk, two at the trot
 * (the diagonal pairs land together), three at the gallop, as the animation itself goes.
 */
public final class HoofContacts {
	/** Above its ground (blocks): a hoof lower than {@link #DOWN} is on the ground, higher than {@link #UP} it was lifted. */
	public static final double DOWN = 0.03, UP = 0.065;
	/** How fast a hoof's ground rises when the hoof stays above it (blocks per second): a stride's lowest point is kept. */
	static final double RELAX = 0.01;

	private final double[] rest, ground;
	private final boolean[] lifted, contact;

	/** @param restHeights each hoof's height at rest in the horse's frame ({@link HorseRig#hoofRestHeights}) */
	public HoofContacts(double[] restHeights) {
		rest = restHeights.clone();
		ground = restHeights.clone();
		lifted = new boolean[rest.length];
		contact = new boolean[rest.length];
	}

	/**
	 * Takes the hooves' heights now ({@code dt} seconds after the last call); returns how many touched down since then
	 * ({@link #touched} says which).
	 */
	public int update(double[][] hooves, double dt) {
		int n = 0;
		for (int i = 0; i < rest.length && i < hooves.length; i++) {
			double y = hooves[i][1];
			ground[i] = Math.min(ground[i] + RELAX * Math.max(0, dt), y);
			contact[i] = false;
			if (y > ground[i] + UP) {
				lifted[i] = true;
			} else if (y < ground[i] + DOWN && lifted[i]) {
				lifted[i] = false;
				contact[i] = true;
				n++;
			}
		}
		return n;
	}

	/** Did this hoof touch down at the last {@link #update}? */
	public boolean touched(int hoof) {
		return hoof >= 0 && hoof < contact.length && contact[hoof];
	}

	/** Forgets the hooves' strides (the horse was out of sight: no contact heard for the old ones). */
	public void reset() {
		java.util.Arrays.fill(lifted, false);
		java.util.Arrays.fill(contact, false);
		System.arraycopy(rest, 0, ground, 0, rest.length);
	}

	public int hooves() {
		return rest.length;
	}
}
