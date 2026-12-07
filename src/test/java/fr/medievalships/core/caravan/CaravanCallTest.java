package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.ShipPose;

/**
 * The owner's whistle (1.44.0): what a whistle does, and the team coming by itself with the real movement on a test
 * terrain: straight ahead, from behind (a U-turn), stopped by a wall or by deep water, the player walking away.
 */
class CaravanCallTest {
	private static final double TROT = CaravanSettings.DEFAULT_MEDIUM_SPEED, WALK = CaravanSettings.DEFAULT_SLOW_SPEED;

	/** The result of a whole call: final status, distance from the horse's chest, ticks, top speed, worst heading error. */
	private record Run(CaravanCall.Status status, double distance, int ticks, double topSpeed, CaravanMotion team) {
	}

	private static Run call(CaravanMotion m, CaravanMotion.Terrain t, double px, double pz) {
		CaravanCall call = new CaravanCall();
		double top = 0;
		CaravanCall.Status status = CaravanCall.Status.GOING;
		int i;
		for (i = 0; i < 4000; i++) {
			double[] h = m.horseWorld();
			CaravanCall.Order o = call.tick(h[0], h[1], m.horseYaw, px, pz, TROT, WALK, m.blocked, CaravanCall.DEFAULT_RANGE);
			if (o.status() != CaravanCall.Status.GOING) {
				status = o.status();
				break;
			}
			m.tick(CaravanMotion.Input.toward(o.target(), o.steer()), t);
			top = Math.max(top, m.speed);
		}
		// what the caravan does once the call ends: no driver, it brakes to a stop
		for (int k = 0; k < 60; k++) {
			m.tick(CaravanMotion.Input.NONE, t);
		}
		double[] h = m.horseWorld();
		return new Run(status, CaravanCall.distance(h[0], h[1], m.horseYaw, px, pz), i, top, m);
	}

	@Test
	void whatAWhistleDoes() {
		assertEquals(CaravanCall.Outcome.DISABLED, CaravanCall.outcome(false, true, true, false, 10, 64));
		assertEquals(CaravanCall.Outcome.NONE, CaravanCall.outcome(true, false, true, false, 10, 64));
		assertEquals(CaravanCall.Outcome.TOO_FAR, CaravanCall.outcome(true, true, false, false, 10, 64), "another world");
		assertEquals(CaravanCall.Outcome.TOO_FAR, CaravanCall.outcome(true, true, true, false, 64.5, 64));
		assertEquals(CaravanCall.Outcome.TOO_FAR, CaravanCall.outcome(true, true, true, false, Double.NaN, 64));
		assertEquals(CaravanCall.Outcome.ABOARD, CaravanCall.outcome(true, true, true, true, 10, 64));
		assertEquals(CaravanCall.Outcome.ALREADY_HERE, CaravanCall.outcome(true, true, true, false, 4.2, 64));
		assertEquals(CaravanCall.Outcome.COMING, CaravanCall.outcome(true, true, true, false, 20, 64));
		assertEquals(CaravanCall.Outcome.COMING, CaravanCall.outcome(true, true, true, false, 64, 64));
		assertTrue(CaravanCall.cooledDown(100, -1));
		assertTrue(!CaravanCall.cooledDown(100, 60) && CaravanCall.cooledDown(120, 60), "three seconds between two whistles");
	}

	@Test
	void comesStraightAtATrotAndStopsAboutFourBlocksAway() {
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		double[] h0 = m.horseWorld();
		// the player 20 blocks ahead of the horse, a little to the side
		double px = h0[0] + 3, pz = h0[1] + 20;
		Run r = call(m, CaravanMotionTest.flat(), px, pz);
		assertEquals(CaravanCall.Status.ARRIVED, r.status());
		assertTrue(r.distance() < 6 && r.distance() > 3, "stops about four blocks away: " + r.distance());
		assertTrue(Math.abs(r.topSpeed() - TROT) < 1e-6, "at a trot: " + r.topSpeed());
		assertEquals(0, r.team().speed, 1e-9, "stopped");
		double bearing = ShipPose.yawOf(px - r.team().horseWorld()[0], pz - r.team().horseWorld()[1]);
		assertTrue(Math.abs(ShipPose.wrapDegrees(bearing - r.team().horseYaw)) < 20, "facing the player");
		assertTrue(r.ticks() < 20 * 12, "twenty blocks in a few seconds: " + r.ticks() + " ticks");
	}

	@Test
	void turnsRoundWhenThePlayerIsBehind() {
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		// 20 blocks behind the caravan's rear
		Run r = call(m, CaravanMotionTest.flat(), 0.5, -24);
		assertEquals(CaravanCall.Status.ARRIVED, r.status(), "turned round and came: " + r.distance());
		assertTrue(r.distance() < 6, "about four blocks: " + r.distance());
	}

	@Test
	void comesFromSixtyBlocks() {
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 90);
		Run r = call(m, CaravanMotionTest.flat(), 40, 40);
		assertEquals(CaravanCall.Status.ARRIVED, r.status());
		assertTrue(r.distance() < 6);
	}

	@Test
	void aWallStopsItAndTheOwnerIsTold() {
		CaravanMotionTest.Grid g = CaravanMotionTest.flat();
		for (int x = -10; x <= 10; x++) {
			for (int y = 0; y < 4; y++) {
				g.walls.add(x + "," + y + ",10");
			}
		}
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		Run r = call(m, g, 0.5, 25);
		assertEquals(CaravanCall.Status.BLOCKED, r.status());
		double[] h = r.team().horseWorld();
		assertTrue(h[1] < 10, "the horse stays outside the wall");
	}

	@Test
	void deepWaterStopsIt() {
		CaravanMotionTest.Grid g = CaravanMotionTest.flat();
		g.water = (x, z) -> z >= 12 && z <= 20;
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		Run r = call(m, g, 0.5, 30);
		assertEquals(CaravanCall.Status.BLOCKED, r.status());
	}

	@Test
	void aPlayerFarAwayIsLost() {
		CaravanCall call = new CaravanCall();
		CaravanCall.Order o = call.tick(0, 0, 0, 0, 200, TROT, WALK, false, 64);
		assertEquals(CaravanCall.Status.LOST, o.status());
		o = new CaravanCall().tick(0, 0, 0, 0, 3, TROT, WALK, false, 64);
		assertEquals(CaravanCall.Status.ARRIVED, o.status(), "already within four blocks of the chest");
	}

	@Test
	void slowsDownAsItComes() {
		CaravanCall call = new CaravanCall();
		CaravanCall.Order far = call.tick(0, 0, 0, 0, 30, TROT, WALK, false, 64);
		CaravanCall.Order near = new CaravanCall().tick(0, 0, 0, 0, 8, TROT, WALK, false, 64);
		CaravanCall.Order sharp = new CaravanCall().tick(0, 0, 0, 20, 5, TROT, WALK, false, 64);
		assertEquals(TROT, far.target(), 1e-12);
		assertTrue(near.target() < TROT && near.target() > 0, "slower near: " + near.target());
		assertEquals(WALK, sharp.target(), 1e-12, "a sharp turn at a walk");
		assertEquals(0, far.steer(), "straight ahead: no steering");
		assertEquals(-1, sharp.steer(), "the player to the left (+x at yaw 0): it steers left");
	}
}
