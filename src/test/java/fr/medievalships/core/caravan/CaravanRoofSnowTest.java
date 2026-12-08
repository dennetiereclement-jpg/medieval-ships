package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;

import org.junit.jupiter.api.Test;

/** Where the snow lies on a caravan (1.46.0): on the boxes' tops the sky sees, 0 to 2 px, unevenly, as the level grows. */
class CaravanRoofSnowTest {
	/** A body, its roof (2 x 4 blocks at 3), a trunk on the roof, a low chassis that holds no snow. */
	private static final List<double[]> BOXES = List.of(new double[] {-1.5, 0, -2.5, 1.5, 1.2, 2.5}, new double[] {-1, 1.2, -2, 1, 3, 2},
			new double[] {-0.5, 3, 0, 0.5, 3.6, 1});

	@Test
	void cellsOnTheTopsTheSkySees() {
		CaravanRoofSnow.Layout l = CaravanRoofSnow.layout(BOXES);
		// the roof: 2 x 4 blocks in cells of a quarter
		assertEquals(8 * 16, l.cells);
		int onTrunk = 0;
		for (int c = 0; c < l.cells; c++) {
			assertTrue(l.top[c] >= CaravanRoofSnow.MIN_ROOF, "a cell on the chassis");
			assertTrue(l.x0[c] >= -1 - 1e-6 && l.x1[c] <= 1 + 1e-6 && l.z0[c] >= -2 - 1e-6 && l.z1[c] <= 2 + 1e-6, "past the roof's edge");
			assertTrue(l.x1[c] > l.x0[c] && l.z1[c] > l.z0[c]);
			if (Math.abs(l.top[c] - 3.6) < 1e-6) {
				onTrunk++;
				assertTrue(l.x0[c] >= -0.5 - 1e-6 && l.x1[c] <= 0.5 + 1e-6 && l.z0[c] >= -1e-6 && l.z1[c] <= 1 + 1e-6);
			} else {
				assertEquals(3, l.top[c], 1e-6);
			}
		}
		// the trunk's top (1 x 1 block), not the roof under it
		assertEquals(16, onTrunk);
		// neighbours both ways
		for (int c = 0; c < l.cells; c++) {
			if (l.east[c] >= 0) {
				assertEquals(c, l.west[l.east[c]]);
			}
			if (l.south[c] >= 0) {
				assertEquals(c, l.north[l.south[c]]);
			}
		}
		// no box high enough: no snow
		assertEquals(0, CaravanRoofSnow.layout(List.of(new double[] {-1, 0, -1, 1, 1, 1})).cells);
		assertEquals(0, CaravanRoofSnow.layout(null).cells);
	}

	@Test
	void zeroToTwoPixelsUnevenlyAsTheLevelGrows() {
		CaravanRoofSnow.Layout l = CaravanRoofSnow.layout(BOXES);
		float[] t = new float[l.cells], prev = new float[l.cells];
		l.thickness(0, t);
		for (float v : t) {
			assertEquals(0, v, 1e-9);
		}
		int bareAtAThird = 0;
		for (int step = 1; step <= 20; step++) {
			double level = step / 20.0;
			l.thickness(level, t);
			for (int c = 0; c < l.cells; c++) {
				assertTrue(t[c] >= prev[c] - 1e-7, "it never thins as it grows");
				assertTrue(t[c] <= CaravanRoofSnow.MAX_PX / 16 + 1e-7);
				assertTrue(t[c] == 0 || t[c] >= CaravanRoofSnow.MIN_PX / 16 - 1e-7);
				if (step == 6 && t[c] == 0) {
					bareAtAThird++;
				}
			}
			System.arraycopy(t, 0, prev, 0, t.length);
		}
		// patchy at first, covered at the end, uneven
		assertTrue(bareAtAThird > 0 && bareAtAThird < l.cells, "bare at 0.3: " + bareAtAThird);
		double min = 1, max = 0;
		for (float v : t) {
			assertTrue(v > 0);
			min = Math.min(min, v);
			max = Math.max(max, v);
		}
		assertTrue(max - min > 0.5 / 16, "uneven: " + min * 16 + " to " + max * 16 + " px");
	}

	@Test
	void theTenCaravansHaveSnowOnTheirRoofs() {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanSpecs.get(t);
			CaravanRoofSnow.Layout l = CaravanRoofSnow.layout(spec.boxes());
			assertTrue(l.cells > 20, t + ": " + l.cells);
		}
	}
}
