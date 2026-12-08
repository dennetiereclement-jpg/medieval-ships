package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/** Fords (1.46.0): the depth at a point, the share of the team in the water, the speed in it, the dripping after it. */
class CaravanFordTest {
	@Test
	void theDepthAtAPoint() {
		assertEquals(CaravanFord.Depth.DRY, CaravanFord.depth(false, false));
		assertEquals(CaravanFord.Depth.SHALLOW, CaravanFord.depth(true, false), "one block of water: a ford");
		assertEquals(CaravanFord.Depth.DEEP, CaravanFord.depth(true, true), "two blocks: deep, it stops the team (1.42)");
		assertEquals(CaravanFord.Depth.DRY, CaravanFord.depth(false, true), "water over a dry block: the ground is dry");
	}

	@Test
	void theShareInTheWaterAndTheSpeed() {
		assertEquals(0, CaravanFord.share(0, 4, 0, 2), 1e-12);
		assertEquals(1, CaravanFord.share(4, 4, 2, 2), 1e-12);
		assertEquals(0.5, CaravanFord.share(0, 4, 2, 2), 1e-12, "the horse alone in it: half");
		assertEquals(0.25, CaravanFord.share(2, 4, 0, 2), 1e-12);
		assertEquals(1, CaravanFord.speedFactor(0, 0.6), 1e-12);
		assertEquals(0.6, CaravanFord.speedFactor(1, 0.6), 1e-12);
		assertEquals(0.8, CaravanFord.speedFactor(0.5, 0.6), 1e-12);
		assertEquals(0.2, CaravanFord.speedFactor(1, 0), 1e-12, "bounded");
		assertEquals(CaravanFord.DEFAULT_SPEED, CaravanFord.speedFactor(1, Double.NaN), 1e-12);
		assertEquals(1, CaravanFord.speedFactor(1, 1), 1e-12, "fordSpeed 1: no slowdown");
	}

	@Test
	void theWheelsDripAfterTheFord() {
		assertEquals(1, CaravanFord.drip(0), 1e-12);
		double last = 1;
		for (int t = 1; t < CaravanFord.DRIP_TICKS; t++) {
			double d = CaravanFord.drip(t);
			assertTrue(d <= last && d > 0, "fading: " + t);
			last = d;
		}
		assertEquals(0, CaravanFord.drip(CaravanFord.DRIP_TICKS), 1e-12);
		assertEquals(0, CaravanFord.drip(-1), 1e-12);
	}

	@Test
	void aFordIsCrossedSlowerDeepWaterStillStops() {
		// a ford from z = 15 to 45 (one block of water: no deep water for the movement), the factor fed as the server does
		CaravanMotionTest.Grid flat = CaravanMotionTest.flat();
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		CaravanMotion.Input gallop = new CaravanMotion.Input(1, 0, true);
		double inFord = 1;
		for (int i = 0; i < 600; i++) {
			int wet = 0, hooves = 0;
			for (double[] w : m.wheelPoints()) {
				wet += w[1] >= 15 && w[1] < 45 ? 1 : 0;
			}
			for (double[] h : m.hoofPoints()) {
				hooves += h[1] >= 15 && h[1] < 45 ? 1 : 0;
			}
			double share = CaravanFord.share(wet, m.wheelPoints().length, hooves, m.hoofPoints().length);
			m.terrainFactor = CaravanFord.speedFactor(share, CaravanFord.DEFAULT_SPEED);
			m.tick(gallop, flat);
			if (share >= 1) {
				inFord = Math.min(inFord, m.speed);
			}
		}
		assertTrue(m.z > 60, "crossed: " + m.z);
		assertTrue(inFord > 0.1 && inFord <= 0.26 * CaravanFord.DEFAULT_SPEED + 0.005, "slower in it: " + inFord);
		assertTrue(m.speed > 0.25, "full speed again out of it: " + m.speed);
		// deep water: the rule of 1.42, unchanged
		CaravanMotionTest.Grid lake = CaravanMotionTest.flat();
		lake.water = (x, z) -> z >= 15;
		CaravanMotion d = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		for (int i = 0; i < 300; i++) {
			d.tick(gallop, lake);
		}
		assertTrue(d.z < 15, "deep water still stops: " + d.z);
	}
}
