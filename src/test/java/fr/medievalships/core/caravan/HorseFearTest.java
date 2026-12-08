package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/** The horse's fears (1.46.0, team A): monsters at night, once each; explosions: a brief shying, never a stop. */
class HorseFearTest {
	private static final double R = HorseFear.DEFAULT_RANGE, MOVING = 0.15;

	@Test
	void aMonsterAtNightScaresItOnce() {
		HorseFear f = new HorseFear();
		int[] ids = {7, 9};
		double[] d = {6, 3};
		assertEquals(9, f.monster(100, true, true, MOVING, ids, d, 2, R), "the nearest one");
		assertEquals(1, f.spooks());
		// the cooldown
		assertEquals(-1, f.monster(110, true, true, MOVING, ids, d, 2, R));
		// after it: the other one, never the same again
		assertEquals(7, f.monster(100 + HorseFear.COOLDOWN_TICKS, true, true, MOVING, ids, d, 2, R));
		assertEquals(-1, f.monster(100 + 3 * HorseFear.COOLDOWN_TICKS, true, true, MOVING, ids, d, 2, R));
		assertEquals(2, f.spooks());
		// long after, forgotten: it may scare it again
		assertEquals(9, f.monster(100 + HorseFear.FORGET_TICKS + 5, true, true, MOVING, ids, d, 2, R));
	}

	@Test
	void notByDayNotStoppedNotFarNotWhenTurnedOff() {
		HorseFear f = new HorseFear();
		int[] ids = {1};
		double[] near = {4}, far = {R + 0.5};
		assertEquals(-1, f.monster(0, true, false, MOVING, ids, near, 1, R), "by day");
		assertEquals(-1, f.monster(0, true, true, 0, ids, near, 1, R), "stopped");
		assertEquals(-1, f.monster(0, false, true, MOVING, ids, near, 1, R), "horseFear false");
		assertEquals(-1, f.monster(0, true, true, MOVING, ids, far, 1, R), "too far");
		assertEquals(-1, f.monster(0, true, true, MOVING, ids, near, 0, R), "none");
		assertEquals(1, f.monster(0, true, true, -MOVING, ids, near, 1, R), "backing up counts as moving");
	}

	@Test
	void anExplosionMakesItShyBriefly() {
		HorseFear f = new HorseFear();
		assertFalse(f.blast(0, true, R + 1, R));
		assertFalse(f.blast(0, false, 2, R));
		assertFalse(f.blast(0, true, Double.NaN, R));
		assertTrue(f.blast(0, true, 5, R));
		assertTrue(f.shying());
		assertEquals(1, f.shies());
		double min = 1;
		int ticks = 0;
		while (f.shying()) {
			double k = f.speedFactor();
			assertTrue(k >= HorseFear.SHY_FACTOR - 1e-9, "never a hard stop: " + k);
			assertTrue(k <= 1 + 1e-9);
			min = Math.min(min, k);
			f.tick();
			ticks++;
		}
		assertEquals(1, f.speedFactor(), 1e-9);
		assertTrue(min < 0.7, "a real slowdown: " + min);
		assertTrue(ticks >= 15 && ticks <= 30, "about a second: " + ticks);
		// two explosions at once: one shying
		assertTrue(f.blast(100, true, 3, R));
		f.tick();
		assertFalse(f.blast(101, true, 3, R));
		f.reset();
		assertFalse(f.shying());
	}

	@Test
	void whereItLooks() {
		// facing +Z (yaw 0): +X is its left
		assertEquals(0, HorseFear.lookYaw(0, 0, 0, 0, 5), 1e-9);
		assertEquals(90, HorseFear.lookYaw(0, 0, 0, 5, 0), 1e-9);
		assertEquals(-90, HorseFear.lookYaw(0, 0, 0, -5, 0), 1e-9);
		assertEquals(45, HorseFear.lookYaw(0, 0, 0, 3, 3), 1e-9);
		// facing west (yaw 90, -X): on its left is the south (+Z)
		assertEquals(90, HorseFear.lookYaw(0, 0, 90, 0, 5), 1e-9);
		assertEquals(0, HorseFear.lookYaw(0, 0, 90, -5, 0), 1e-9);
		assertEquals(0, HorseFear.lookYaw(1, 1, 0, 1, 1), 1e-9);
	}
}
