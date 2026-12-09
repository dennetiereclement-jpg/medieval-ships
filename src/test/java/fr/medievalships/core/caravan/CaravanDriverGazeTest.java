package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/** 1.48.1 (team D): the driver looks straight ahead along his horse, at most a glance into the turns. */
class CaravanDriverGazeTest {
	@Test
	void straightAheadWhenTheHorseIsInLine() {
		assertEquals(0f, CaravanDriverGaze.headYaw(0f), 1e-6);
		assertEquals(0f, CaravanDriverGaze.headYaw(360f), 1e-4);
		assertEquals(0f, CaravanDriverGaze.headYaw(-720f), 1e-4);
	}

	@Test
	void aGlanceIntoTheTurnOnTheHorseSide() {
		assertTrue(CaravanDriverGaze.headYaw(8f) > 0, "the horse to the right: a glance to the right");
		assertTrue(CaravanDriverGaze.headYaw(-8f) < 0, "the horse to the left: a glance to the left");
		assertEquals(-CaravanDriverGaze.headYaw(12f), CaravanDriverGaze.headYaw(-12f), 1e-6);
	}

	@Test
	void neverMoreThanAGlance() {
		for (float a = -540f; a <= 540f; a += 1.5f) {
			float y = CaravanDriverGaze.headYaw(a);
			assertTrue(Math.abs(y) <= CaravanDriverGaze.MAX_YAW + 1e-4, "at " + a + ": " + y);
		}
		assertEquals(CaravanDriverGaze.MAX_YAW, CaravanDriverGaze.headYaw(90f), 1e-6);
		assertEquals(-CaravanDriverGaze.MAX_YAW, CaravanDriverGaze.headYaw(-170f), 1e-6);
	}

	@Test
	void theWrapGoesTheShortWay() {
		assertEquals(-10f, CaravanDriverGaze.wrap(350f), 1e-4);
		assertEquals(10f, CaravanDriverGaze.wrap(-350f), 1e-4);
		assertEquals(-180f, CaravanDriverGaze.wrap(180f), 1e-4);
	}

	@Test
	void hisHeadALittleDownOnTheRoad() {
		assertTrue(CaravanDriverGaze.headPitch() >= 0 && CaravanDriverGaze.headPitch() <= 8);
	}
}
