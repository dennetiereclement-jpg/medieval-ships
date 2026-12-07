package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.ShipPose;

/**
 * 1.45.0: the solid boxes of a pose with their queries cached ({@link CaravanHull.Solid}) give the movement code, the shoves
 * and the depth exactly what the plain boxes of 1.44.0 give, for every caravan, turned, and many bodies about it.
 */
class CaravanHullCacheTest {
	private static List<double[]> cells(List<CaravanHull.OBox> boxes, double[] q) {
		List<double[]> out = new ArrayList<>();
		int n = CaravanHull.collect(boxes, q[0], q[1], q[2], q[3], q[4], q[5], (a, b, c, d, e, f) -> out.add(new double[] {a, b, c, d, e, f}));
		assertEquals(out.size(), n, "the count is the cells given");
		return out;
	}

	@Test
	void theCachedBoxesAnswerAsThePlainOnes() {
		Random r = new Random(145);
		int pushes = 0;
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanSpecs.get(t);
			for (double yaw : new double[] {0, 33, -127.5, 90}) {
				ShipPose pose = new ShipPose(100.3, 64, -20.7, yaw);
				List<CaravanHull.OBox> cached = CaravanHull.boxes(spec, pose, 20, 0.5, true);
				assertTrue(cached instanceof CaravanHull.Solid, "a pose's boxes come cached");
				List<CaravanHull.OBox> plain = new ArrayList<>(cached);
				assertEquals(plain, cached, "the same boxes");
				double[] b = spec.bodyBounds();
				for (int i = 0; i < 300; i++) {
					// a body about the caravan (some in it, some beside, some far), and a query swept a little
					double lx = b[0] - 2 + r.nextDouble() * (b[3] - b[0] + 4), lz = b[2] - 4 + r.nextDouble() * (b[5] - b[2] + 8);
					double[] w = pose.toWorld(lx, 0, lz);
					double half = 0.2 + r.nextDouble() * 0.6, h = 0.5 + r.nextDouble() * 1.5, y = 64 - 0.5 + r.nextDouble() * 4;
					double[] q = {w[0] - half - 0.3, y - 0.1, w[2] - half - 0.3, w[0] + half + 0.3, y + h + 0.1, w[2] + half + 0.3};
					List<double[]> a = cells(plain, q), c = cells(cached, q);
					assertEquals(a.size(), c.size(), t.id() + ": the same cells");
					for (int k = 0; k < a.size(); k++) {
						assertArrayEquals(a.get(k), c.get(k), 0.0, t.id() + ": cell " + k);
					}
					double vx = r.nextBoolean() ? 0 : (r.nextDouble() - 0.5) * 0.5, vz = (r.nextDouble() - 0.5) * 0.5;
					double[] pa = CaravanHull.push(plain, w[0] - half, y, w[2] - half, w[0] + half, y + h, w[2] + half, vx, vz);
					double[] pc = CaravanHull.push(cached, w[0] - half, y, w[2] - half, w[0] + half, y + h, w[2] + half, vx, vz);
					if (pa == null) {
						assertNull(pc, t.id() + ": no shove either");
					} else {
						pushes++;
						assertArrayEquals(pa, pc, 0.0, t.id() + ": the same shove");
					}
					assertEquals(CaravanHull.depth(plain, w[0] - half, y, w[2] - half, w[0] + half, y + h, w[2] + half),
							CaravanHull.depth(cached, w[0] - half, y, w[2] - half, w[0] + half, y + h, w[2] + half), 0.0, t.id() + ": the same depth");
				}
			}
		}
		assertTrue(pushes > 500, "many bodies were in the boxes: " + pushes);
	}

	@Test
	void thePlainListAsBefore() {
		CaravanSpec spec = CaravanSpecs.get(CaravanType.ROYALE);
		CaravanHull.cached = false;
		try {
			assertFalse(CaravanHull.boxes(spec, new ShipPose(0, 64, 0, 10), 0, 0, true) instanceof CaravanHull.Solid);
		} finally {
			CaravanHull.cached = true;
		}
		assertTrue(CaravanHull.boxes(spec, new ShipPose(0, 64, 0, 10), 0, 0, true) instanceof CaravanHull.Solid);
	}
}
