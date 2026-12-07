package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;

import org.junit.jupiter.api.Test;

/** Rain on a caravan (1.44.0): the eaves of the ten bodies, the drops along them, the canvas' volume, the drops' rate. */
class CaravanRainTest {
	@Test
	void theEavesOfTheTenCaravans() {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec s = CaravanSpecs.get(t);
			CaravanRain.Eaves e = CaravanRain.eaves(s);
			double[] b = s.bodyBounds();
			assertTrue(e.x() > 1.1 && e.x() <= Math.max(Math.abs(b[0]), Math.abs(b[3])) + 1e-9, t.id() + " half width " + e.x());
			assertTrue(e.y() > 2.5 && e.y() < e.top(), t.id() + " eave height " + e.y() + " under the top " + e.top());
			assertTrue(e.zMax() - e.zMin() > 3.5, t.id() + " eave length");
			assertTrue(e.top() >= b[4] - 1e-9, t.id());
		}
		// caravans 1-5: the canvas' overhang (its underside); 6-10: the top of the walls
		// (1.44.0: the boxes follow the real geometry, so only plausible ranges are checked: the eave of the roof, its width)
		for (CaravanType t : new CaravanType[] {CaravanType.ROYALE, CaravanType.CORSAIRE}) {
			CaravanRain.Eaves e = CaravanRain.eaves(CaravanSpecs.get(t));
			assertTrue(e.y() >= 3.0 && e.y() <= 3.7, t.id() + " eave height " + e.y());
			assertTrue(e.x() >= 1.2 && e.x() <= 1.7, t.id() + " eave half width " + e.x());
		}
		CaravanRain.Eaves low = CaravanRain.eaves(List.of(new double[] {-1, 0, -2, 1, 1.2, 2}));
		assertTrue(low.y() >= 1.0, "one low box: still an edge");
	}

	@Test
	void dropsAlongTheEdges() {
		CaravanRain.Eaves e = new CaravanRain.Eaves(1.5, 3.2, -3, 3, 4.5);
		double[] left = CaravanRain.dripPoint(e, 0.1), right = CaravanRain.dripPoint(e, 0.5), rear = CaravanRain.dripPoint(e, 0.95);
		assertTrue(left[0] > 1.5 && left[2] > -3 && left[2] < 3, "left side, just outside");
		assertTrue(right[0] < -1.5, "right side");
		assertTrue(rear[2] < -3 && Math.abs(rear[0]) <= 1.5, "rear edge");
		assertEquals(3.15, left[1], 1e-9, "just under the eave");
		for (double u = 0; u < 1; u += 0.01) {
			double[] p = CaravanRain.dripPoint(e, u);
			assertTrue(Math.abs(p[0]) <= 1.6 && p[2] >= -3.1 && p[2] <= 3.0, "on the edges: u " + u);
		}
		assertEquals(2 * 6 + 3, e.perimeter(), 1e-9);
	}

	@Test
	void theCanvasIsLouderUnderAStorm() {
		assertEquals(0, CaravanRain.canvasVolume(0, 0));
		assertEquals(0, CaravanRain.canvasVolume(0.04, 1));
		double rain = CaravanRain.canvasVolume(1, 0), storm = CaravanRain.canvasVolume(1, 1);
		assertTrue(rain > 0.5 && storm > rain && storm <= 1, rain + " " + storm);
		assertTrue(CaravanRain.canvasVolume(0.5, 0) < rain, "a starting rain is quieter");
		assertTrue(CaravanRain.inside(1) && CaravanRain.inside(4) && !CaravanRain.inside(0) && !CaravanRain.inside(5) && !CaravanRain.inside(-1));
	}

	@Test
	void discreetDrops() {
		assertEquals(0, CaravanRain.dripsPerTick(0, 1, 12));
		assertEquals(0, CaravanRain.dripsPerTick(1, 0, 12));
		assertEquals(1.0, CaravanRain.dripsPerTick(1, 1, 12), 1e-9);
		assertTrue(CaravanRain.dripsPerTick(1, 1, 15) < 2, "about a drop per tick");
	}
}
