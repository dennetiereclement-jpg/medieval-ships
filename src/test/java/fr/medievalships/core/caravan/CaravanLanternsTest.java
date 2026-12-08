package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.caravan.CaravanLanterns.Cause;

/** The lanterns lit at dusk (1.46.0): when, one after the other, the inside one, the setting. */
class CaravanLanternsTest {
	@Test
	void outByDayLitAtNightAndInAThunderstorm() {
		// noon in the open: 15; a thunderstorm at noon: the world's darkness 5; rain at noon: 3; night: 11
		assertFalse(CaravanLanterns.outside(true, false, CaravanLanterns.skyLight(15, 0)));
		assertTrue(CaravanLanterns.outside(true, false, CaravanLanterns.skyLight(15, 5)));
		assertFalse(CaravanLanterns.outside(true, false, CaravanLanterns.skyLight(15, 3)));
		assertTrue(CaravanLanterns.outside(true, false, CaravanLanterns.skyLight(15, 11)));
		// under a roof or in a cave: the sky's light is low
		assertTrue(CaravanLanterns.outside(true, false, CaravanLanterns.skyLight(4, 0)));
		// no flickering at the edge: lit, they stay lit at 11; out, they stay out at 11
		assertTrue(CaravanLanterns.outside(true, true, 11));
		assertFalse(CaravanLanterns.outside(true, false, 11));
		assertFalse(CaravanLanterns.outside(true, true, 12));
		// the setting off: always lit (1.45.0)
		assertTrue(CaravanLanterns.outside(false, false, 15));
		assertTrue(CaravanLanterns.outside(false, true, 15));
	}

	@Test
	void theClockSaysNightWhateverTheWorldsDarkness() {
		assertEquals(15, CaravanLanterns.skyLight(15, 0, 6000));
		assertEquals(4, CaravanLanterns.skyLight(15, 0, 18000));
		assertEquals(4, CaravanLanterns.skyLight(15, 0, 18000 + 24000 * 5));
		assertEquals(15, CaravanLanterns.skyLight(15, 0, -1));
		assertEquals(0, CaravanLanterns.skyLight(0, 0, 6000));
	}

	@Test
	void duskAndDawn() {
		assertEquals(Cause.DUSK, CaravanLanterns.cause(true, 12800));
		assertEquals(Cause.DARK, CaravanLanterns.cause(true, 6000));
		assertEquals(Cause.DAWN, CaravanLanterns.cause(false, 23300));
		assertEquals(Cause.DAWN, CaravanLanterns.cause(false, 24000 * 3 + 500));
		assertEquals(Cause.DARK, CaravanLanterns.cause(false, 6000));
		for (boolean o : new boolean[] {true, false}) {
			for (boolean i : new boolean[] {true, false}) {
				for (Cause c : Cause.values()) {
					int p = CaravanLanterns.pack(o, i, c);
					assertEquals(o, CaravanLanterns.outsideLit(p));
					assertEquals(i, CaravanLanterns.insideLit(p));
					assertEquals(c, CaravanLanterns.cause(p));
				}
			}
		}
	}

	@Test
	void theInsideLanternWhileSomebodySitsInsideAtNight() {
		assertTrue(CaravanLanterns.inside(true, true, true));
		assertFalse(CaravanLanterns.inside(true, true, false));
		assertFalse(CaravanLanterns.inside(true, false, true));
		assertTrue(CaravanLanterns.inside(false, false, false));
	}

	@Test
	void oneAfterTheOtherInAboutASecond() {
		for (int n = 1; n <= 9; n++) {
			double last = -1;
			for (int s = 0; s < n; s++) {
				double d = CaravanLanterns.delay(s, n);
				assertTrue(d > last, n + " " + s);
				last = d;
			}
			assertTrue(CaravanLanterns.duration(n) <= 1.6, n + ": " + CaravanLanterns.duration(n));
		}
		assertTrue(CaravanLanterns.duration(6) >= 1.0);
		// lighting: the first lantern before the last
		double t = CaravanLanterns.delay(0, 6) + CaravanLanterns.FADE;
		assertTrue(CaravanLanterns.slotLit(true, t, 0, 6));
		assertFalse(CaravanLanterns.slotLit(true, t, 5, 6));
		assertFalse(CaravanLanterns.slotLit(true, 0, 0, 6));
		// putting out: the same order
		assertFalse(CaravanLanterns.slotLit(false, t, 0, 6));
		assertTrue(CaravanLanterns.slotLit(false, t, 5, 6));
		// old news: done at once
		assertTrue(CaravanLanterns.slotLit(true, 1e9, 5, 6));
		assertFalse(CaravanLanterns.slotLit(false, 1e9, 0, 6));
		assertEquals(1, CaravanLanterns.glow(true, 5, 3, 6), 1e-9);
		assertEquals(0, CaravanLanterns.glow(false, 5, 3, 6), 1e-9);
	}
}
