package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/** One arm's gestures (1.46.0): the hand to the mouth for the whistle and the tune, the arm raised to light the lanterns. */
class CaravanHandGestureTest {
	@Test
	void theWhistleTakesAboutASecond() {
		assertFalse(CaravanHandGesture.whistle(-0.1).active());
		assertFalse(CaravanHandGesture.whistle(CaravanHandGesture.WHISTLE + 0.01).active());
		assertFalse(CaravanHandGesture.whistle(Double.NaN).active());
		CaravanHandGesture.Arm mid = CaravanHandGesture.whistle(0.5);
		assertEquals(1, mid.weight(), 1e-9);
		assertTrue(mid.toMouth());
		// up quickly, down smoothly
		assertTrue(CaravanHandGesture.whistle(0.05).weight() < CaravanHandGesture.whistle(0.12).weight());
		assertTrue(CaravanHandGesture.whistle(1.0).weight() < 0.5);
		double total = 0;
		for (double t = 0; t < 2; t += 0.05) {
			total += CaravanHandGesture.whistle(t).weight() * 0.05;
		}
		assertTrue(total > 0.8 && total < 1.1, "" + total);
	}

	@Test
	void theTuneHandIsDiscreet() {
		CaravanHandGesture.Arm start = CaravanHandGesture.tune(0.6, 8);
		assertTrue(start.toMouth() && start.weight() > 0.5 && start.weight() <= 0.8 + 1e-9);
		CaravanHandGesture.Arm later = CaravanHandGesture.tune(4, 8);
		assertEquals(0, later.weight(), 1e-9);
		assertTrue(later.active(), "the head nods to the tune");
		assertFalse(CaravanHandGesture.tune(8.5, 8).active());
	}

	@Test
	void theArmRaisedWhileTheLanternsAreLit() {
		int n = 6;
		double end = CaravanLanterns.duration(n);
		assertEquals(1, CaravanHandGesture.lighting(end / 2, n).weight(), 0.05);
		assertFalse(CaravanHandGesture.lighting(end / 2, n).toMouth());
		assertFalse(CaravanHandGesture.lighting(end + 0.5, n).active());
		// a strike at each lantern
		double at = CaravanLanterns.delay(2, n) + 0.02, between = (CaravanLanterns.delay(2, n) + CaravanLanterns.delay(3, n)) / 2 + 0.06;
		assertTrue(CaravanHandGesture.lighting(at, n).pitch() > CaravanHandGesture.lighting(between, n).pitch());
	}

	@Test
	void mixing() {
		assertEquals(1, CaravanHandGesture.mix(1, 3, 0), 1e-9);
		assertEquals(3, CaravanHandGesture.mix(1, 3, 1), 1e-9);
		assertEquals(2, CaravanHandGesture.mix(1, 3, 0.5), 1e-9);
		assertEquals(3, CaravanHandGesture.mix(1, 3, 7), 1e-9);
		assertEquals(1.2 + CaravanHandGesture.MOUTH_PITCH, CaravanHandGesture.mouthPitch(3, CaravanHandGesture.MOUTH_PITCH), 1e-9);
	}
}
