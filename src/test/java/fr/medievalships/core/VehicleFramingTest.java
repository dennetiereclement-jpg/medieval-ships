package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/** 1.42.0: the pilot camera's distance and height from the vehicle's size ({@link VehicleFraming}). */
class VehicleFramingTest {
	/** The user's table: length, width, height of the vessel, then the distance and height he expects. */
	private static final double[][] USER = {
			{5, 2, 1.5, 5, 3}, // barque
			{8, 3, 3, 8, 4}, // chaloupe
			{12, 4, 8, 12, 6}, // petit navire
			{18, 6, 12, 18, 9}, // marchand
			{22, 7, 16, 22, 11}, // caravelle
			{28, 8, 20, 28, 14}, // grand pirate
			{35, 10, 26, 35, 18}, // navire de guerre
			{45, 12, 32, 45, 22}, // très grand
			{9, 2.6, 3.4, 9, 4.5}, // caravane
	};

	@Test
	void matchesTheUserTable() {
		for (double[] u : USER) {
			VehicleFraming.Framing f = VehicleFraming.compute(u[0], u[1], u[2]);
			// within 15 % (the barque's 3 blocks of height: within one block)
			assertEquals(u[3], f.distance(), Math.max(1.0, u[3] * 0.15), "distance for " + u[0] + " x " + u[1] + " x " + u[2]);
			assertEquals(u[4], f.height(), Math.max(1.0, u[4] * 0.15), "height for " + u[0] + " x " + u[1] + " x " + u[2]);
			// the height is half the distance: the elevation is the same for every vehicle
			assertEquals(VehicleFraming.ELEVATION_DEG, f.elevationDeg(), 1e-6);
		}
	}

	@Test
	void caravanFramingIsDocumented() {
		VehicleFraming.Framing f = VehicleFraming.compute(9, 2.6, 3.4);
		assertEquals(9.1, f.distance(), 0.1);
		assertEquals(4.5, f.height(), 0.1);
	}

	@Test
	void growsWithTheVehicleAndTheMarginHolds() {
		double last = 0;
		for (double l = 2; l <= 120; l += 3) {
			VehicleFraming.Framing f = VehicleFraming.compute(l, l / 4, l * 0.6);
			assertTrue(f.distance() > last, "farther for a bigger vehicle");
			last = f.distance();
			// the box fits from the computed radius minus the constant, not from much closer
			double r = f.radius() - VehicleFraming.BASE;
			double tan = Math.tan(Math.toRadians(VehicleFraming.DEFAULT_FOV / 2)) * VehicleFraming.MARGIN;
			double e = Math.toRadians(VehicleFraming.ELEVATION_DEG);
			if (r > VehicleFraming.MIN_RADIUS) {
				assertTrue(VehicleFraming.fits(l, l / 4, l * 0.6, r + 1e-6, e, tan * VehicleFraming.DEFAULT_ASPECT, tan));
				assertFalse(VehicleFraming.fits(l, l / 4, l * 0.6, r * 0.97, e, tan * VehicleFraming.DEFAULT_ASPECT, tan));
			}
		}
	}

	@Test
	void fieldOfViewAndWindowShapeMoveTheCamera() {
		VehicleFraming.Framing normal = VehicleFraming.compute(30, 8, 20, 70, 16.0 / 9, 1, 1);
		VehicleFraming.Framing narrow = VehicleFraming.compute(30, 8, 20, 50, 16.0 / 9, 1, 1);
		VehicleFraming.Framing wide = VehicleFraming.compute(30, 8, 20, 100, 16.0 / 9, 1, 1);
		assertTrue(narrow.distance() > normal.distance());
		assertTrue(wide.distance() < normal.distance());
		VehicleFraming.Framing portrait = VehicleFraming.compute(30, 30, 5, 70, 0.6, 1, 1);
		VehicleFraming.Framing landscape = VehicleFraming.compute(30, 30, 5, 70, 2.4, 1, 1);
		assertTrue(portrait.distance() > landscape.distance(), "a narrow window must see the whole width");
		// NaN and absurd values never break it
		VehicleFraming.Framing odd = VehicleFraming.compute(Double.NaN, -3, 0, Double.NaN, Double.NaN, Double.NaN, Double.NaN);
		assertTrue(odd.distance() > 0 && Double.isFinite(odd.distance()));
	}

	@Test
	void scalesAndZoomBounds() {
		VehicleFraming.Framing base = VehicleFraming.compute(30, 8, 20);
		VehicleFraming.Framing far = VehicleFraming.compute(30, 8, 20, 70, 16.0 / 9, 2, 1);
		VehicleFraming.Framing low = VehicleFraming.compute(30, 8, 20, 70, 16.0 / 9, 1, 0);
		assertEquals(base.distance() * 2, far.distance(), 1e-9);
		assertEquals(base.height(), far.height(), 1e-9);
		assertEquals(0, low.height(), 1e-9);
		// zoom proportional to the size, never closer than the absolute minimum
		assertEquals(base.radius() * VehicleFraming.ZOOM_MIN, base.minRadius(), 1e-9);
		assertEquals(base.radius() * VehicleFraming.ZOOM_MAX, base.maxRadius(), 1e-9);
		VehicleFraming.Framing tiny = VehicleFraming.compute(1, 1, 1);
		assertTrue(tiny.minRadius() >= VehicleFraming.ZOOM_CLOSEST);
		assertTrue(tiny.maxRadius() > tiny.minRadius());
		VehicleFraming.Framing custom = base.withZoom(0.8, 1.5);
		assertEquals(base.radius() * 0.8, custom.minRadius(), 1e-9);
		assertEquals(base.radius() * 1.5, custom.maxRadius(), 1e-9);
		VehicleFraming.Framing nan = base.withZoom(Double.NaN, Double.NaN);
		assertEquals(base.minRadius(), nan.minRadius(), 1e-9);
		assertEquals(base.maxRadius(), nan.maxRadius(), 1e-9);
	}
}
