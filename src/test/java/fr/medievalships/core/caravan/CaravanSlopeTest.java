package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/**
 * Slopes (1.46.0): the grade measured on the move, the speed it leaves on a climb and on a descent, the brake and the
 * horse's pull, smooth, and never a slope the 1.45 climbed that is not climbed any more.
 */
class CaravanSlopeTest {
	private static final CaravanMotion.Input GALLOP = new CaravanMotion.Input(1, 0, true);

	@Test
	void flatGroundIsNoSlope() {
		CaravanSlope s = new CaravanSlope();
		for (int i = 0; i < 100; i++) {
			s.update(64, 0.26);
		}
		assertEquals(0, s.grade(), 1e-9);
		assertEquals(1, s.speedFactor(0.4), 1e-9);
		assertEquals(0, s.brake(0.26), 1e-9);
		assertEquals(0, s.pull(0.26), 1e-9);
	}

	@Test
	void aSteadyClimbAndADescent() {
		CaravanSlope up = new CaravanSlope(), down = new CaravanSlope();
		double h = 0;
		for (int i = 0; i < 200; i++) {
			h += 0.13; // half a block up per block at 0.26 a tick
			up.update(h, 0.26);
			down.update(-h, 0.26);
		}
		assertEquals(0.5, up.grade(), 1e-3);
		assertEquals(-0.5, down.grade(), 1e-3);
		double f = 1 - 0.4 * CaravanSlope.steepness(0.5);
		assertEquals(f, up.speedFactor(0.4), 1e-3);
		assertEquals(f, down.speedFactor(0.4), 1e-3);
		assertTrue(up.pull(0.26) > 0.6 && up.brake(0.26) == 0, "the horse pulls uphill");
		assertTrue(down.brake(0.26) > 0.6 && down.pull(0.26) == 0, "the driver brakes downhill");
		// at rest: neither
		assertEquals(0, down.brake(0.0), 1e-9);
		// backing down a hill is climbing it in reverse
		CaravanSlope back = new CaravanSlope();
		h = 0;
		for (int i = 0; i < 600; i++) {
			h -= 0.03;
			back.update(h, -0.06);
		}
		assertTrue(back.grade() > 0.4, "backing down a hill climbs it in reverse: " + back.grade());
	}

	@Test
	void theBoundsOfTheEffect() {
		assertEquals(0, CaravanSlope.steepness(0.1), 1e-12);
		assertEquals(0, CaravanSlope.steepness(-0.08), 1e-12);
		assertEquals(1, CaravanSlope.steepness(0.45), 1e-12);
		assertEquals(1, CaravanSlope.steepness(-0.6), 1e-12);
		assertEquals(1, CaravanSlope.steepness(-3), 1e-12);
		double last = 0;
		for (double g = 0; g <= 1; g += 0.01) {
			double st = CaravanSlope.steepness(g);
			assertTrue(st >= last - 1e-12 && st >= 0 && st <= 1);
			last = st;
		}
		assertEquals(1 - CaravanSlope.MAX_SLOWDOWN, CaravanSlope.speedFactor(2, 5), 1e-12, "the slowdown is bounded");
		assertEquals(1, CaravanSlope.speedFactor(2, 0), 1e-12, "slowdown 0: no effect");
		assertEquals(1 - CaravanSlope.DEFAULT_SLOWDOWN, CaravanSlope.speedFactor(2, Double.NaN), 1e-12);
		assertEquals(CaravanSlope.MAX_TILT, CaravanSlope.tilt(10), 1e-12);
		assertEquals(-CaravanSlope.MAX_TILT, CaravanSlope.tilt(-10), 1e-12);
		assertTrue(CaravanSlope.tilt(0.33) > 5 && CaravanSlope.tilt(0.33) < 8, "a 1:3 hill tilts the body " + CaravanSlope.tilt(0.33));
		assertEquals(0, CaravanSlope.tilt(Double.NaN), 1e-12);
	}

	@Test
	void aTeleportStartsOver() {
		CaravanSlope s = new CaravanSlope();
		double h = 0;
		for (int i = 0; i < 100; i++) {
			h += 0.15;
			s.update(h, 0.26);
		}
		assertTrue(s.grade() > 0.5);
		s.update(h + 40, 0.26);
		assertEquals(0, s.grade(), 1e-12);
		s.update(Double.NaN, 0.26);
		assertEquals(0, s.grade(), 1e-12);
		// standing still: nothing learnt
		s.update(h + 40.5, 0);
		assertEquals(0, s.grade(), 1e-12);
	}

	/**
	 * Drives a team at the gallop over a terrain, the slope's factor fed to the movement as the server does; returns
	 * {last speed, max brake, y, z, largest change of the factor in a tick}; {@code speedOnSlope[0]}: the top speed on the
	 * steep part.
	 */
	private static double[] drive(CaravanMotionTest.Grid g, double startY, int ticks, boolean slopes, double[] speedOnSlope) {
		CaravanMotion m = CaravanMotionTest.team(0.5, startY, 0.5, 0);
		CaravanSlope s = new CaravanSlope();
		double maxBrake = 0, lastFactor = 1, maxStep = 0, slopeSpeed = 0;
		for (int i = 0; i < ticks; i++) {
			double f = slopes ? s.speedFactor(CaravanSlope.DEFAULT_SLOWDOWN) : 1;
			maxStep = Math.max(maxStep, Math.abs(f - lastFactor));
			lastFactor = f;
			m.terrainFactor = f;
			m.tick(GALLOP, g);
			double hg = Double.isNaN(m.horseGround) ? m.y : m.horseGround;
			s.update((m.y + hg) / 2, m.travelled);
			maxBrake = Math.max(maxBrake, s.brake(m.speed));
			if (m.z > 40 && m.z < 80) {
				slopeSpeed = Math.max(slopeSpeed, m.speed); // the middle of the slopes below
			}
		}
		if (speedOnSlope != null) {
			speedOnSlope[0] = slopeSpeed;
		}
		return new double[] {m.speed, maxBrake, m.y, m.z, maxStep};
	}

	@Test
	void aDescentIsTakenSlowerWithTheBrake() {
		// one block down every three from z = 20 on, 24 blocks down (the hill of the in-game test, the other way), then flat
		CaravanMotionTest.Grid descent = new CaravanMotionTest.Grid((x, z) -> 40 - Math.max(0, Math.min(24, Math.floorDiv(z - 20, 3))));
		double[] plain = drive(descent, 40, 900, false, null);
		assertTrue(plain[3] > 100, "the movement alone goes down it: z " + plain[3]);
		double[] onSlope = new double[1];
		double[] r = drive(descent, 40, 900, true, onSlope);
		assertTrue(r[3] > 100, "went down the whole slope: z " + r[3]);
		assertEquals(16, r[2], 1e-6, "at the bottom");
		assertTrue(r[1] > 0.5, "the driver braked: " + r[1]);
		double cap = 0.26 * CaravanSlope.speedFactor(-0.3, CaravanSlope.DEFAULT_SLOWDOWN);
		assertTrue(onSlope[0] > 0.1 && onSlope[0] <= cap + 0.01, "the speed held under the slope's cap " + cap + ": " + onSlope[0]);
		assertTrue(r[4] < 0.03, "no jolt in the factor: " + r[4]);
		// back on the flat at the bottom: full speed again
		assertTrue(r[0] > 0.25, "full speed on the flat: " + r[0]);
	}

	@Test
	void everyHillThe145ClimbedIsStillClimbed() {
		// one block up every 3, every 2, every block: what the movement alone climbs, the slope does too (more slowly)
		for (double every : new double[] {3, 2, 1}) {
			final double e = every;
			CaravanMotionTest.Grid hill = new CaravanMotionTest.Grid((x, z) -> Math.max(0, Math.min(15, (int) Math.floor((z - 10) / e))));
			double[] plain = drive(hill, 0, 1200, false, null);
			double[] slow = drive(hill, 0, 1200, true, null);
			assertEquals(plain[2], slow[2], 1e-6, "1:" + every + " reaches the same height");
			if (plain[2] >= 15 - 1e-6) {
				assertTrue(slow[3] > 10 + 15 * every + 5, "1:" + every + " climbed to the top and went on: z " + slow[3]);
			}
			assertTrue(slow[4] < 0.03, "1:" + every + " no jolt in the factor: " + slow[4]);
		}
	}
}
