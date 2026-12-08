package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/** Ruts (1.46.0): the bounded ring of marks, their fading, the wheels' segments, the hoof prints. */
class CaravanTracksTest {
	@Test
	void theRingIsBounded() {
		CaravanTracks t = new CaravanTracks(8);
		for (int i = 0; i < 20; i++) {
			t.add(CaravanTracks.WHEEL, i, 0, i + 1, 0, 64, CaravanTracks.WHEEL_HALF, 0xFF806040, 0xF000F0, i);
		}
		assertEquals(8, t.size(), "never more than its capacity");
		assertEquals(8, t.capacity());
		for (int k = 0; k < t.size(); k++) {
			assertEquals(12 + k, t.born(t.slot(k)), "the oldest overwritten first, the order kept");
			assertEquals(12 + k, t.x0(t.slot(k)), 1e-6);
		}
		t.clear();
		assertEquals(0, t.size());
		assertEquals(1024, new CaravanTracks().capacity());
	}

	@Test
	void theMarksFadeOutAndAreDropped() {
		CaravanTracks t = new CaravanTracks(64);
		t.setLifeSeconds(40);
		assertEquals(800, t.lifeTicks());
		int a = t.add(CaravanTracks.WHEEL, 0, 0, 1, 0, 64, 0.1f, -1, 0, 0);
		assertEquals(1f, t.alpha(a, 0), 1e-6);
		assertEquals(1f, t.alpha(a, 390), 1e-6, "full for the first half");
		float mid = t.alpha(a, 600);
		assertTrue(mid > 0.1f && mid < 0.9f, "fading: " + mid);
		assertEquals(0f, t.alpha(a, 800), 1e-6, "gone after its life");
		float last = 1f;
		for (int age = 0; age <= 800; age += 10) {
			float v = t.alpha(a, age);
			assertTrue(v <= last + 1e-6, "never comes back: " + age);
			last = v;
		}
		for (int i = 1; i <= 10; i++) {
			t.add(CaravanTracks.HOOF, i, 0, i, 0.2, 64, 0.1f, -1, 0, i * 100L);
		}
		assertEquals(11, t.size());
		t.prune(799);
		assertEquals(11, t.size(), "nothing expired yet");
		t.prune(1050);
		// born 0, 100, 200 expire by 1050 (life 800): 8 left, the oldest now born 300
		assertEquals(8, t.size());
		assertEquals(300, t.born(t.slot(0)));
		t.prune(100000);
		assertEquals(0, t.size());
		t.setLifeSeconds(Double.NaN);
		assertEquals(800, t.lifeTicks());
		t.setLifeSeconds(0);
		assertEquals(20, t.lifeTicks(), "at least a second");
	}

	@Test
	void aWheelLaysSegmentsAndBreaksAtSteps() {
		CaravanTracks.Trail trail = new CaravanTracks.Trail();
		int segments = 0;
		double z = 0;
		for (int i = 0; i < 40; i++) {
			z += 0.26;
			if (trail.feed(0.5, 64, z)) {
				assertEquals(1.0, z - trail.az, 0.27, "a segment of about a block");
				trail.advance(0.5, 64, z);
				segments++;
			}
		}
		assertTrue(segments >= 8 && segments <= 11, "about one a block: " + segments);
		// a step: starts over (no decal across the edge)
		assertFalse(trail.feed(0.5, 65, z + 0.9));
		assertEquals(65, trail.ay, 1e-9);
		// a teleport: starts over
		assertFalse(trail.feed(0.5, 65, z + 50));
		assertEquals(z + 50, trail.az, 1e-9);
		trail.cut();
		assertFalse(trail.started());
		assertFalse(trail.feed(0.5, 65, z + 52), "after hard ground, a new start");
		assertTrue(trail.started());
	}

	@Test
	void aHoofPrintIsOrientedAlongTheStride() {
		CaravanTracks t = new CaravanTracks(4);
		int i = t.addHoof(10, 20, 0, 5, 64, -1, 0, 0);
		assertEquals(CaravanTracks.HOOF, t.kind(i));
		assertEquals(10, t.x0(i), 1e-6);
		assertEquals(10, t.x1(i), 1e-6);
		assertEquals(2 * CaravanTracks.HOOF_HALF_LENGTH, t.z1(i) - t.z0(i), 1e-4);
		int j = t.addHoof(0, 0, 0, 0, 64, -1, 0, 0);
		assertTrue(Math.abs(t.z1(j) - t.z0(j)) > 0.1, "no direction: still a print");
	}
}
