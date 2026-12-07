package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.ShipPose;

/**
 * 1.44.0: the caravans as solids ({@link CaravanHull}): the boxes given to the collision code cover the body and the horse
 * (and nothing far beyond), a walker is stopped at the flank, somebody a moving team runs into is shoved out of its way,
 * one stands on the roof, and no place where a passenger steps down is in the body or against the horse.
 */
class CaravanHullTest {
	private static final double HALF = 0.3, HEIGHT = 1.8;

	/** Is the world point inside one of the cells given to the collision code? */
	private static boolean covered(List<double[]> cells, double x, double y, double z) {
		for (double[] c : cells) {
			if (x > c[0] && x < c[3] && y > c[1] && y < c[4] && z > c[2] && z < c[5]) {
				return true;
			}
		}
		return false;
	}

	private static List<double[]> cells(List<CaravanHull.OBox> boxes, double[] q) {
		List<double[]> out = new ArrayList<>();
		CaravanHull.collect(boxes, q[0], q[1], q[2], q[3], q[4], q[5], (a, b, c, d, e, f) -> out.add(new double[] {a, b, c, d, e, f}));
		return out;
	}

	@Test
	void theCellsCoverTheBodyAndTheHorseAndNothingFar() {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanSpecs.get(t);
			ShipPose pose = new ShipPose(100.3, 64, -20.7, 33);
			List<CaravanHull.OBox> boxes = CaravanHull.boxes(spec, pose, 20, 0.5, true);
			assertEquals(spec.boxes().size() + 2, boxes.size());
			List<double[]> all = cells(boxes, new double[] {0, 0, -200, 300, 200, 200});
			assertFalse(all.isEmpty());
			// every box's inside is covered, a point 0.25 out of its footprint (and of every other box) is not
			for (CaravanHull.OBox o : boxes) {
				double mx = (o.x1() + o.x2()) / 2, my = (o.y1() + o.y2()) / 2, mz = (o.z1() + o.z2()) / 2;
				double[] in = o.pose().toWorld(mx, my, mz);
				assertTrue(covered(all, in[0], in[1], in[2]), t.id() + ": the middle of a box is solid");
				double[] corner = o.pose().toWorld(o.x2() - 0.05, my, o.z2() - 0.05);
				assertTrue(covered(all, corner[0], corner[1], corner[2]), t.id() + ": its corner is solid");
			}
			double[] b = spec.bodyBounds();
			double[] far = pose.toWorld(b[3] + 0.6, 1.0, (b[2] + b[5]) / 2);
			assertFalse(covered(all, far[0], far[1], far[2]), t.id() + ": 0.6 beside the flank is free");
			double[] over = pose.toWorld(0, b[4] + 0.3, (b[2] + b[5]) / 2);
			assertFalse(covered(all, over[0], over[1], over[2]), t.id() + ": over the roof is free");
			// a query away from it gets nothing (the broad phase of the caller aside, the cells are filtered too)
			assertTrue(cells(boxes, new double[] {pose.x() + 20, 60, pose.z() + 20, pose.x() + 22, 70, pose.z() + 22}).isEmpty());
		}
	}

	@Test
	void aWalkerIsStoppedAtTheFlank() {
		CaravanSpec spec = CaravanSpecs.get(CaravanType.ROYALE);
		ShipPose pose = new ShipPose(0, 64, 0, 0);
		List<CaravanHull.OBox> boxes = CaravanHull.boxes(spec, pose, 0, 0, true);
		double[] b = spec.bodyBounds();
		// a player walking towards the left flank (+x) at mid-length: the first solid cell he meets
		double z = -0.5, minFree = Double.MAX_VALUE;
		List<double[]> all = cells(boxes, new double[] {-10, 63, -10, 10, 70, 10});
		for (double x = b[3] + 2; x > 0; x -= 0.01) {
			boolean hit = false;
			for (double[] c : all) {
				if (x - HALF < c[3] && x + HALF > c[0] && 64 < c[4] && 64 + HEIGHT > c[1] && z - HALF < c[5] && z + HALF > c[2]) {
					hit = true;
				}
			}
			if (hit) {
				minFree = x;
				break;
			}
		}
		double flank = 1.312; // the royal caravan's body box, under its roof's overhang
		assertTrue(minFree < flank + HALF + 0.05 && minFree > flank + HALF - 0.02, "stopped against the body at x " + minFree);
	}

	@Test
	void aMovingTeamShovesAsideWhoIsInItsWay() {
		CaravanSpec spec = CaravanSpecs.get(CaravanType.GUERRIER);
		ShipPose pose = new ShipPose(0, 64, 0, 0); // facing +z
		List<CaravanHull.OBox> boxes = CaravanHull.boxes(spec, pose, 0, 0, true);
		ShipPose horse = CaravanHull.horsePose(spec, pose, 0, 0);
		// a player standing just in front of the horse's head, a little to its left, overlapping it by 0.2
		double x = horse.x() + 0.1, z = horse.z() + CaravanMotion.HEAD_FRONT + HALF - 0.2;
		double[] d = CaravanHull.push(boxes, x - HALF, 64, z - HALF, x + HALF, 64 + HEIGHT, z + HALF, 0, 0.2);
		assertNotNull(d);
		assertTrue(d[2] > 0.19, "pushed ahead out of the horse " + d[2]);
		assertTrue(d[0] > 0.1, "and aside, to the left of its path " + d[0]);
		assertEquals(0, d[1], 1e-9);
		// the same, standing still: only out of the box
		double[] still = CaravanHull.push(boxes, x - HALF, 64, z - HALF, x + HALF, 64 + HEIGHT, z + HALF, 0, 0);
		assertNotNull(still);
		assertEquals(0, still[0], 1e-9);
		// to the right of the path: aside to the right
		double xr = horse.x() - 0.1;
		double[] r = CaravanHull.push(boxes, xr - HALF, 64, z - HALF, xr + HALF, 64 + HEIGHT, z + HALF, 0, 0.2);
		assertTrue(r[0] < -0.1, "to the right " + r[0]);
		// beside the flank while it passes: out sideways only, never dragged along
		double[] b = spec.bodyBounds();
		double sx = 1.312 + HALF - 0.15;
		double[] side = CaravanHull.push(boxes, sx - HALF, 64, -HALF, sx + HALF, 64 + HEIGHT, HALF, 0, 0.2);
		assertNotNull(side);
		assertTrue(side[0] > 0.14 && Math.abs(side[2]) < 1e-9, "out of the flank " + side[0] + " " + side[2]);
		// far from it: nothing
		assertNull(CaravanHull.push(boxes, 9, 64, 9, 9.6, 65.8, 9.6, 0, 0.2));
		// deep inside (a teleport): out by steps, never more than MAX_PUSH per tick
		double[] deep = CaravanHull.push(boxes, -HALF, 64.8, -0.5 - HALF, HALF, 64.8 + HEIGHT, -0.5 + HALF, 0, 0);
		assertNotNull(deep);
		assertTrue(Math.abs(deep[0]) <= CaravanHull.MAX_PUSH + 1e-9 && Math.abs(deep[2]) <= CaravanHull.MAX_PUSH + 1e-9);
		assertTrue(b[3] > 1);
		// a short mob (a sheep) in front of the chest, under the head: out of the chest, ahead and aside
		double mz = horse.z() + CaravanMotion.HORSE_FRONT + 0.45 - 0.2;
		double[] m = CaravanHull.push(boxes, x - 0.45, 64, mz - 0.45, x + 0.45, 65.3, mz + 0.45, 0, 0.2);
		assertNotNull(m);
		assertTrue(m[2] > 0.19 && m[0] > 0.1, "the sheep goes ahead and aside " + m[0] + " " + m[2]);
		assertEquals(0, CaravanHull.depth(boxes, x - 0.45 + m[0], 64, mz - 0.45 + m[2], x + 0.45 + m[0], 65.3, mz + 0.45 + m[2]), 1e-9);
	}

	@Test
	void sunkJustUnderTheRoofHeIsLiftedOntoIt() {
		CaravanSpec spec = CaravanSpecs.get(CaravanType.ROYALE);
		ShipPose pose = new ShipPose(0, 64, 0, 0);
		List<CaravanHull.OBox> boxes = CaravanHull.boxes(spec, pose, 0, 0, true);
		// the roof under (0, 0): the highest box under the player's feet there (1.44.0: the boxes follow the real geometry)
		double roof = 0;
		for (double[] b : spec.boxes()) {
			if (b[0] < HALF && b[3] > -HALF && b[2] < HALF && b[5] > -HALF) {
				roof = Math.max(roof, b[4]);
			}
		}
		double top = 64 + roof;
		double[] d = CaravanHull.push(boxes, -HALF, top - 0.2, -HALF, HALF, top - 0.2 + HEIGHT, HALF, 0, 0);
		assertNotNull(d);
		assertEquals(0.2, d[1], 1e-6);
		assertEquals(top, CaravanHull.standsOn(boxes, 0, top, 0, HALF, 0.08, 0.12), 1e-9, "standing on the roof");
		assertEquals(top, CaravanHull.standsOn(boxes, 0, top + 1.0, 0, HALF, 0.08, 1.6), 1e-9, "jumping over it");
		assertTrue(Double.isNaN(CaravanHull.standsOn(boxes, 0, top + 1.0, 0, HALF, 0.08, 0.12)));
		assertTrue(Double.isNaN(CaravanHull.standsOn(boxes, 3.5, top, 0, HALF, 0.08, 0.12)), "beside it");
		assertTrue(Double.isNaN(CaravanHull.standsOn(boxes, 0, 64, 0, HALF, 0.08, 1.6)), "on the ground under it");
		assertTrue(Double.isNaN(CaravanHull.standsOn(boxes, 0, 64, 4.6, HALF, 0.08, 1.6)), "the horse's back is not a roof");
		assertNull(CaravanHull.push(boxes, -HALF, top, -HALF, HALF, top + HEIGHT, HALF, 0, 0.2), "standing on it is no overlap");
	}

	@Test
	void noPassengerStepsDownIntoTheBodyNorAgainstTheHorse() {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanSpecs.get(t);
			ShipPose pose = new ShipPose(10, 64, 10, 70);
			for (int seat = 0; seat < CaravanSpec.SEATS; seat++) {
				List<double[]> spots = CaravanSeating.dismountSpots(spec, seat);
				// with the horse straight, every spot is free
				List<CaravanHull.OBox> straight = CaravanHull.boxes(spec, pose, 0, 0, true);
				for (double[] s : spots) {
					double[] w = pose.toWorld(s[0], 0, s[1]);
					assertFalse(CaravanHull.overlaps(straight, w[0], 64, w[2], HALF + 0.05, HEIGHT),
							t.id() + " seat " + seat + ": spot " + s[0] + ", " + s[1] + " is clear of the body and the horse");
				}
				// turned at the hitch's limit, the first two (beside the seat) are still free
				for (double art : new double[] {-35, 35}) {
					List<CaravanHull.OBox> turned = CaravanHull.boxes(spec, pose, art, 0, true);
					for (int k = 0; k < 2; k++) {
						double[] w = pose.toWorld(spots.get(k)[0], 0, spots.get(k)[1]);
						assertFalse(CaravanHull.overlaps(turned, w[0], 64, w[2], HALF + 0.05, HEIGHT), t.id() + " seat " + seat + " turned " + art);
					}
				}
			}
		}
	}
}
