package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.ShipPose;

/** Arrows against a caravan (1.46.0): the boxes hit, the arrow planted in the body's frame, its synced text. */
class CaravanArrowsTest {
	private static final ShipPose POSE = new ShipPose(100, 64, 200, 0);
	/** A body 2.4 wide, 2.6 high (0.6 above the ground), 4 long. */
	private static final CaravanHull.OBox BODY = new CaravanHull.OBox(POSE, -1.2, 0.6, -2, 1.2, 3.2, 2, true);

	@Test
	void anArrowAtTheFlankHitsIt() {
		// shot from the east (x = 110) westwards at 2 blocks up: enters the side at x = 101.2 (+ pad)
		double t = CaravanArrows.enter(BODY, new double[] {110, 66, 200}, new double[] {98, 66, 200}, CaravanArrows.PAD);
		assertEquals((110 - 101.3) / 12, t, 1e-9);
		// over the roof: misses
		assertTrue(Double.isNaN(CaravanArrows.enter(BODY, new double[] {110, 68, 200}, new double[] {98, 68, 200}, CaravanArrows.PAD)));
		// too short to reach it this tick
		assertTrue(Double.isNaN(CaravanArrows.enter(BODY, new double[] {110, 66, 200}, new double[] {105, 66, 200}, CaravanArrows.PAD)));
		// already inside: 0
		assertEquals(0, CaravanArrows.enter(BODY, new double[] {100, 65, 200}, new double[] {98, 65, 200}, 0), 1e-12);
		// a turned body: its own frame
		CaravanHull.OBox turned = new CaravanHull.OBox(new ShipPose(100, 64, 200, 90), -1.2, 0.6, -2, 1.2, 3.2, 2, true);
		double u = CaravanArrows.enter(turned, new double[] {110, 66, 200}, new double[] {98, 66, 200}, 0);
		assertEquals((110 - 102) / 12.0, u, 1e-9, "turned 90 degrees, its length lies along x");
	}

	@Test
	void theNearestBoxFirst() {
		CaravanHull.OBox horse = new CaravanHull.OBox(POSE, -0.5, 0.8, 3, 0.5, 2.2, 5, false);
		List<CaravanHull.OBox> boxes = List.of(horse, BODY);
		double[] hit = CaravanArrows.first(boxes, new double[] {100, 66, 220}, new double[] {100, 66, 190}, CaravanArrows.PAD);
		assertNotNull(hit);
		assertEquals(0, (int) hit[0], "from the front the horse is hit first");
		hit = CaravanArrows.first(boxes, new double[] {110, 66, 200}, new double[] {98, 66, 200}, CaravanArrows.PAD);
		assertEquals(1, (int) hit[0]);
		assertNull(CaravanArrows.first(boxes, new double[] {110, 80, 200}, new double[] {98, 80, 200}, CaravanArrows.PAD));
	}

	@Test
	void aPlantedArrowRollsWithTheBody() {
		double[] p0 = {110, 66, 200}, p1 = {98, 66, 200};
		double t = CaravanArrows.enter(BODY, p0, p1, CaravanArrows.PAD);
		double[] hit = {p0[0] + (p1[0] - p0[0]) * t, 66, 200};
		CaravanArrows.Spot s = CaravanArrows.plant(BODY, hit, new double[] {-3, 0, 0}, CaravanArrows.ARROW);
		assertEquals(1.2 - CaravanArrows.DEPTH, s.x(), 1e-9, "a quarter of a block into the wood");
		assertEquals(2, s.y(), 1e-9);
		assertEquals(-1, s.dx(), 1e-9);
		// the body rolls 10 blocks south: the arrow goes with it
		ShipPose moved = new ShipPose(100, 64, 210, 0);
		double[] w = s.world(moved);
		assertEquals(210, w[2], 1e-9);
		assertEquals(100 + 1.2 - CaravanArrows.DEPTH, w[0], 1e-9);
		// and turns
		ShipPose turned = new ShipPose(100, 64, 200, 90);
		double[] r = s.world(turned);
		assertEquals(100, r[0], 1e-9);
		assertEquals(200 + 1.2 - CaravanArrows.DEPTH, r[2], 1e-9, "the left flank turned to the south");
	}

	@Test
	void theSyncedText() {
		List<CaravanArrows.Spot> spots = new ArrayList<>();
		spots.add(new CaravanArrows.Spot(0.95, 2, 0.5, -1, 0, 0, CaravanArrows.ARROW));
		spots.add(new CaravanArrows.Spot(-0.95, 1.25, -1.5, 0.6, -0.8, 0, CaravanArrows.SPECTRAL));
		String text = CaravanArrows.encode(spots);
		List<CaravanArrows.Spot> back = CaravanArrows.decode(text);
		assertEquals(2, back.size());
		assertEquals(-0.95, back.get(1).x(), 1e-9);
		assertEquals(-0.8, back.get(1).dy(), 1e-9);
		assertEquals(CaravanArrows.SPECTRAL, back.get(1).kind());
		assertEquals("", CaravanArrows.encode(List.of()));
		assertTrue(CaravanArrows.decode("").isEmpty());
		assertTrue(CaravanArrows.decode(null).isEmpty());
		assertEquals(1, CaravanArrows.decode("1,2,3,0,0,1,0;garbage;1,2,x,0,0,1,0;NaN,0,0,0,0,1,0").size(), "malformed parts skipped");
		StringBuilder many = new StringBuilder();
		for (int i = 0; i < 30; i++) {
			many.append(i == 0 ? "" : ";").append("1,2,3,0,0,1,0");
		}
		assertEquals(CaravanArrows.MAX_STUCK, CaravanArrows.decode(many.toString()).size(), "bounded");
		assertTrue(text.length() < 120);
	}
}
