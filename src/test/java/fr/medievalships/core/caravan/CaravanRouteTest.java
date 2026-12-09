package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.ShipPose;

/**
 * "The horse knows the way" (1.47.0, team A): the fork's branch nearest the destination, the heading off a road and its
 * rays, the arrival (walk, stop), the blocked way, the milestones, the distances shown, and "suis-moi" (the distance kept
 * behind the owner, stopping when he stops, lost, blocked), with the real movement on test terrains.
 */
class CaravanRouteTest {
	private static final double TROT = CaravanSettings.DEFAULT_MEDIUM_SPEED, WALK = CaravanSettings.DEFAULT_SLOW_SPEED;

	/** A crossroads: a road along Z (|x| <= 1) crossing a road along X (|z - 12| <= 1). */
	private static final CaravanRoadFollow.RoadMap CROSS = (x, z) -> Math.abs(Math.floor(x) + 0.5) <= 1.5 || Math.abs(Math.floor(z) + 0.5 - 12) <= 1.5;
	/** A straight road along Z only. */
	private static final CaravanRoadFollow.RoadMap STRAIGHT = (x, z) -> Math.abs(Math.floor(x) + 0.5) <= 1.5;

	// ------------------------------------------------------------------ the fork

	@Test
	void atACrossroadsTheBranchNearestTheDestinationWins() {
		double plain = CaravanRoadFollow.bestAngle(CROSS, 0.5, 12.5, 0, Double.NaN);
		assertEquals(0, plain, 1e-9, "without a destination: straight on, as in 1.44");
		// left of a horse facing +Z is +X (negative angles), right is -X
		double left = CaravanRoadFollow.bestAngleToward(CROSS, 0.5, 12.5, 0, Double.NaN, -90);
		double right = CaravanRoadFollow.bestAngleToward(CROSS, 0.5, 12.5, 0, Double.NaN, 90);
		double ahead = CaravanRoadFollow.bestAngleToward(CROSS, 0.5, 12.5, 0, Double.NaN, 10);
		assertTrue(left < -45, "the destination on the left: the left branch (" + left + ")");
		assertTrue(right > 45, "the destination on the right: the right branch (" + right + ")");
		assertEquals(0, ahead, 1e-9, "the destination ahead: straight on");
		// a branch once taken is kept while the other is hardly nearer
		double kept = CaravanRoadFollow.bestAngleToward(CROSS, 0.5, 12.5, 0, left, 0);
		assertTrue(kept < -45 || Math.abs(kept) < 1e-9, "" + kept);
		double sticky = CaravanRoadFollow.bestAngleToward(CROSS, 0.5, 12.5, 0, left, -40);
		assertTrue(sticky < -45, "kept: the left branch is within the margin (" + sticky + ")");
	}

	@Test
	void withoutAForkTheRoadIsFollowedAsIn144() {
		for (double toward : new double[] {-90, -30, 0, 45, 120}) {
			assertEquals(CaravanRoadFollow.bestAngle(STRAIGHT, 0.5, 3.5, 0, Double.NaN),
					CaravanRoadFollow.bestAngleToward(STRAIGHT, 0.5, 3.5, 0, Double.NaN, toward), 1e-9, "toward " + toward);
		}
		assertEquals(CaravanRoadFollow.bestAngle(CROSS, 0.5, 12.5, 0, Double.NaN),
				CaravanRoadFollow.bestAngleToward(CROSS, 0.5, 12.5, 0, Double.NaN, Double.NaN), 1e-9);
	}

	@Test
	void theRoadFollowingTakesTheBranchOfItsDestination() {
		CaravanRoadFollow f = new CaravanRoadFollow();
		f.prefer(ShipPose.yawOf(30, 0)); // the destination far to the +X side (the horse's left)
		double steer = 0;
		for (int i = 0; i < 3; i++) {
			steer = f.steer(true, 0, 0.17, 2.0, CROSS, 0.5, 12.5, 0);
		}
		assertTrue(f.following() && f.lastAngle() < -45 && steer < 0, "it turns left: " + f.lastAngle() + ", steer " + steer);
		f.prefer(Double.NaN);
		CaravanRoadFollow g = new CaravanRoadFollow();
		g.steer(true, 0, 0.17, 2.0, CROSS, 0.5, 12.5, 0);
		assertEquals(0, g.lastAngle(), 1e-9, "no destination: straight on");
	}

	// ------------------------------------------------------------------ the rays off a road

	@Test
	void theHeadingGoesStraightOnOpenGroundAndRoundAWall() {
		CaravanMotionTest.Grid flat = CaravanMotionTest.flat();
		CaravanRouteAssist a = new CaravanRouteAssist();
		CaravanRouteAssist.Probe p = CaravanRouteAssist.probe(flat);
		assertEquals(10, a.chooseHeading(p, 0.5, 0.5, 0, 0, 10), 1e-9, "open ground: the destination's bearing");
		assertEquals(CaravanRouteAssist.PROBE_FAR, CaravanRouteAssist.clearance(p, 0.5, 0.5, 0, 0), 1e-9);
		// a wall 5 blocks ahead, from x = -3 to 3
		CaravanMotionTest.Grid wall = CaravanMotionTest.flat();
		for (int x = -3; x <= 3; x++) {
			for (int y = 0; y < 3; y++) {
				wall.walls.add(x + "," + y + ",5");
			}
		}
		CaravanRouteAssist.Probe pw = CaravanRouteAssist.probe(wall);
		assertTrue(CaravanRouteAssist.clearance(pw, 0.5, 0.5, 0, 0) < 5, "the wall stops the ray");
		double h = a.chooseHeading(pw, 0.5, 0.5, 0, 0, 0);
		assertTrue(Math.abs(h) >= 30 && Math.abs(h) <= 90, "round the wall: " + h);
		// a dead end: walls on every side
		CaravanMotionTest.Grid box = CaravanMotionTest.flat();
		for (int i = -3; i <= 3; i++) {
			for (int y = 0; y < 3; y++) {
				box.walls.add(i + "," + y + ",3");
				box.walls.add(i + "," + y + ",-3");
				box.walls.add("3," + y + "," + i);
				box.walls.add("-3," + y + "," + i);
			}
		}
		assertTrue(Double.isNaN(new CaravanRouteAssist().chooseHeading(CaravanRouteAssist.probe(box), 0.5, 0.5, 0, 0, 0)), "no way");
	}

	@Test
	void deepWaterLavaAndCliffsStopTheRays() {
		CaravanMotionTest.Grid lake = CaravanMotionTest.flat();
		lake.water = (x, z) -> z >= 4;
		assertTrue(CaravanRouteAssist.clearance(CaravanRouteAssist.probe(lake), 0.5, 0.5, 0, 0) < 4, "deep water (lava is deep water too)");
		CaravanMotionTest.Grid cliff = new CaravanMotionTest.Grid((x, z) -> z >= 4 ? -3 : 0);
		assertTrue(CaravanRouteAssist.clearance(CaravanRouteAssist.probe(cliff), 0.5, 0.5, 0, 0) < 4, "a drop of three blocks");
		CaravanMotionTest.Grid step = new CaravanMotionTest.Grid((x, z) -> z >= 4 ? -2 : 0);
		assertEquals(CaravanRouteAssist.PROBE_FAR, CaravanRouteAssist.clearance(CaravanRouteAssist.probe(step), 0.5, 0.5, 0, 0), 1e-9,
				"two blocks down is still a way");
		CaravanMotionTest.Grid stairs = new CaravanMotionTest.Grid((x, z) -> Math.max(0, z - 2));
		assertEquals(CaravanRouteAssist.PROBE_FAR, CaravanRouteAssist.clearance(CaravanRouteAssist.probe(stairs), 0.5, 0.5, 0, 0), 1e-9,
				"a slope of a block per block is climbed");
	}

	// ------------------------------------------------------------------ the whole trip, with the real movement

	/** A trip: the driver at the medium step, never steering; the assistance leads. */
	private record Trip(CaravanRouteAssist.Status status, int ticks, double distance, double topSpeedNear, CaravanMotion team) {
	}

	private static Trip drive(CaravanMotion m, CaravanMotion.Terrain t, double dx, double dz, double step, int max) {
		CaravanRouteAssist a = new CaravanRouteAssist();
		CaravanRouteAssist.Probe probe = CaravanRouteAssist.probe(t);
		CaravanRouteAssist.Status status = CaravanRouteAssist.Status.MANUAL;
		double topNear = 0, d = Double.NaN;
		int i;
		for (i = 0; i < max; i++) {
			double[] h = m.horseWorld();
			d = CaravanCall.distance(h[0], h[1], m.horseYaw, dx, dz);
			double yaw = ShipPose.yawOf(dx - h[0], dz - h[1]);
			double[] front = m.hoofPoints()[1];
			CaravanRouteAssist.Order o = a.tick(true, true, 0, true, d, yaw, front[0], front[1], m.y, m.x, m.z, m.y, m.horseYaw, m.speed, m.blocked, false, probe,
					CaravanRouteAssist.Params.DEFAULT);
			if (o.stop()) {
				status = o.status();
				break;
			}
			double target = step * o.speedFactor();
			if (o.walk()) {
				target = Math.min(target, WALK);
			}
			if (d < CaravanRouteAssist.DEFAULT_SLOW - 2) {
				topNear = Math.max(topNear, m.speed);
			}
			CaravanMotion.Input in = CaravanMotion.Input.toward(target, 0);
			if (!Double.isNaN(o.steer())) {
				in = in.steering(o.steer());
			}
			m.tick(in, t);
		}
		for (int k = 0; k < 60; k++) {
			m.tick(CaravanMotion.Input.toward(0, 0), t);
		}
		double[] h = m.horseWorld();
		return new Trip(status, i, CaravanCall.distance(h[0], h[1], m.horseYaw, dx, dz), topNear, m);
	}

	@Test
	void fortyBlocksAwayItArrivesAloneAndStops() {
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		double[] h0 = m.horseWorld();
		Trip r = drive(m, CaravanMotionTest.flat(), h0[0] - 12, h0[1] + 40, TROT, 4000);
		assertEquals(CaravanRouteAssist.Status.ARRIVED, r.status(), "arrived after " + r.ticks() + " ticks, " + r.distance());
		assertTrue(r.distance() < CaravanRouteAssist.DEFAULT_ARRIVE + 1.5, "stopped about five blocks away: " + r.distance());
		assertEquals(0, r.team().speed, 1e-9, "stopped");
		assertTrue(r.topSpeedNear() <= WALK + 1e-6, "at a walk near the destination: " + r.topSpeedNear());
		assertTrue(r.ticks() < 20 * 30, "forty blocks in less than half a minute: " + r.ticks());
	}

	@Test
	void itTurnsRoundForADestinationBehind() {
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		Trip r = drive(m, CaravanMotionTest.flat(), 0.5, -40, TROT, 4000);
		assertEquals(CaravanRouteAssist.Status.ARRIVED, r.status(), "turned round and arrived: " + r.distance());
	}

	@Test
	void itGoesRoundAWallInTheWay() {
		CaravanMotionTest.Grid g = CaravanMotionTest.flat();
		for (int x = -6; x <= 6; x++) {
			for (int y = 0; y < 3; y++) {
				g.walls.add(x + "," + y + ",18");
			}
		}
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		Trip r = drive(m, g, 0.5, 40, TROT, 6000);
		assertEquals(CaravanRouteAssist.Status.ARRIVED, r.status(), "round the wall: " + r.distance() + " after " + r.ticks() + " ticks");
	}

	@Test
	void aBarredWayStopsItAndGivesTheReinsBack() {
		CaravanMotionTest.Grid g = CaravanMotionTest.flat();
		for (int x = -60; x <= 60; x++) {
			for (int y = 0; y < 4; y++) {
				g.walls.add(x + "," + y + ",14");
			}
		}
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		Trip r = drive(m, g, 0.5, 40, TROT, 20 * 120);
		assertEquals(CaravanRouteAssist.Status.BLOCKED, r.status(), "barred: " + r.distance());
		assertTrue(r.team().horseWorld()[1] < 14, "never through the wall");
	}

	@Test
	void theDriverKeepsTheReinsAndTheHorseLeadsAfterASecond() {
		CaravanRouteAssist a = new CaravanRouteAssist();
		CaravanRouteAssist.Params p = CaravanRouteAssist.Params.DEFAULT;
		CaravanRouteAssist.Probe open = (x, z, y) -> 0;
		// no destination
		assertEquals(CaravanRouteAssist.Status.NONE, a.tick(true, false, 0, true, 50, 0, 0, 0, 0, 0, 0.17, false, false, open, p).status());
		// the driver steers: his
		assertEquals(CaravanRouteAssist.Status.MANUAL, a.tick(true, true, 1, true, 50, 30, 0, 0, 0, 0, 0.17, false, false, open, p).status());
		CaravanRouteAssist.Order o = null;
		for (int i = 0; i < p.idleTicks(); i++) {
			o = a.tick(true, true, 0, true, 50, 30, 0, 0, 0, 0, 0.17, false, false, open, p);
		}
		assertEquals(CaravanRouteAssist.Status.LEADING, o.status(), "a second without steering: the horse leads");
		assertTrue(o.steer() > 0, "towards the destination on the right: " + o.steer());
		// on a road it leaves the steering to the road's following, unless the destination is near and elsewhere
		o = a.tick(true, true, 0, true, 50, 30, 0, 0, 0, 0, 0.17, false, true, open, p);
		assertTrue(o.leading() && Double.isNaN(o.steer()), "the road's following steers");
		o = a.tick(true, true, 0, true, 20, 100, 0, 0, 0, 0, 0.17, false, true, open, p);
		assertTrue(o.leading() && !Double.isNaN(o.steer()), "near and elsewhere: the road is left");
		// walking near it, stopping at it
		o = a.tick(true, true, 0, true, 12, 0, 0, 0, 0, 0, 0.09, false, false, open, p);
		assertTrue(o.walk() && !o.stop());
		o = a.tick(true, true, 0, true, 4.5, 0, 0, 0, 0, 0, 0.09, false, false, open, p);
		assertEquals(CaravanRouteAssist.Status.ARRIVED, o.status());
		assertTrue(o.stop());
		// steered there by hand: arrived all the same; the setting off: never leads
		CaravanRouteAssist b = new CaravanRouteAssist();
		assertEquals(CaravanRouteAssist.Status.ARRIVED, b.tick(true, true, -1, true, 3, 0, 0, 0, 0, 0, 0.1, false, false, open, p).status());
		CaravanRouteAssist c = new CaravanRouteAssist();
		for (int i = 0; i < 40; i++) {
			o = c.tick(false, true, 0, true, 50, 0, 0, 0, 0, 0, 0.17, false, false, open, p);
		}
		assertEquals(CaravanRouteAssist.Status.MANUAL, o.status(), "routeAssist off");
	}

	// ------------------------------------------------------------------ milestones and distances

	@Test
	void milestonesAreSaidOnce() {
		assertEquals(CaravanRouteAssist.Milestone.NONE, CaravanRouteAssist.milestone(800, 500, false, false));
		assertEquals(CaravanRouteAssist.Milestone.HALF, CaravanRouteAssist.milestone(800, 400, false, false));
		assertEquals(CaravanRouteAssist.Milestone.NONE, CaravanRouteAssist.milestone(800, 400, true, false));
		assertEquals(CaravanRouteAssist.Milestone.NONE, CaravanRouteAssist.milestone(200, 90, false, false), "a short trip: no half way");
		assertEquals(CaravanRouteAssist.Milestone.LAST_KM, CaravanRouteAssist.milestone(3000, 990, true, false));
		assertEquals(CaravanRouteAssist.Milestone.LAST_KM, CaravanRouteAssist.milestone(1800, 900, false, false), "both due: the kilometre");
		assertEquals(CaravanRouteAssist.Milestone.NONE, CaravanRouteAssist.milestone(1200, 900, true, false), "too short for a kilometre left");
		assertEquals(CaravanRouteAssist.Milestone.NONE, CaravanRouteAssist.milestone(3000, 10, false, false), "arriving: nothing more");
	}

	@Test
	void distancesAreShownInFrench() {
		assertEquals("0 m", CaravanRouteAssist.formatDistance(0.2));
		assertEquals("45 m", CaravanRouteAssist.formatDistance(45.3));
		assertEquals("350 m", CaravanRouteAssist.formatDistance(347));
		assertEquals("990 m", CaravanRouteAssist.formatDistance(990));
		assertEquals("1,0 km", CaravanRouteAssist.formatDistance(999));
		assertEquals("1,2 km", CaravanRouteAssist.formatDistance(1230));
		assertEquals("9,9 km", CaravanRouteAssist.formatDistance(9900));
		assertEquals("12 km", CaravanRouteAssist.formatDistance(12_340));
		assertEquals("", CaravanRouteAssist.formatDistance(Double.NaN));
		assertEquals(CaravanRouteAssist.distanceKey(1230), CaravanRouteAssist.distanceKey(1240), "the same text: the same number");
		assertFalse(CaravanRouteAssist.distanceKey(350) == CaravanRouteAssist.distanceKey(360));
	}

	// ------------------------------------------------------------------ "suis-moi"

	@Test
	void twoWhistlesWithinASecondAndAHalf() {
		assertTrue(CaravanFollow.isDouble(100, 110));
		assertTrue(CaravanFollow.isDouble(100, 130));
		assertFalse(CaravanFollow.isDouble(100, 131));
		assertFalse(CaravanFollow.isDouble(-1, 10));
	}

	@Test
	void itFollowsAFewBlocksBehindAndStopsWhenHeStops() {
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		CaravanMotionTest.Grid t = CaravanMotionTest.flat();
		CaravanFollow f = new CaravanFollow();
		CaravanFollow.Params p = CaravanFollow.Params.DEFAULT;
		double[] h0 = m.horseWorld();
		double px = h0[0], pz = h0[1] + 6;
		double maxGap = 0;
		boolean went = false;
		// he walks 50 blocks along +Z at 0.12 block a tick, then stops
		for (int i = 0; i < 1400; i++) {
			if (i < 420) {
				pz += 0.12;
			}
			double[] h = m.horseWorld();
			CaravanFollow.Order o = f.tick(h[0], h[1], m.horseYaw, px, pz, TROT, WALK, m.speed, m.blocked, p);
			assertTrue(o.status() == CaravanFollow.Status.GOING || o.status() == CaravanFollow.Status.WAITING, "tick " + i + ": " + o.status());
			went |= o.status() == CaravanFollow.Status.GOING;
			if (i > 60 && i < 420) {
				maxGap = Math.max(maxGap, o.distance());
			}
			m.tick(CaravanMotion.Input.toward(o.target(), o.steer()), t);
		}
		double[] h = m.horseWorld();
		double d = CaravanCall.distance(h[0], h[1], m.horseYaw, px, pz);
		assertTrue(went, "it set off");
		assertTrue(maxGap < 16, "it keeps up: at most " + maxGap + " blocks behind");
		assertTrue(d >= p.near() - 0.5 && d <= p.far() + 0.5, "stopped five to eight blocks behind him: " + d);
		assertEquals(0, m.speed, 1e-9, "stopped");
		assertFalse(f.going());
	}

	@Test
	void aPlayerFarAwayOrAWallEndsIt() {
		CaravanFollow f = new CaravanFollow();
		assertEquals(CaravanFollow.Status.LOST, f.tick(0, 0, 0, 0, 80, TROT, WALK, 0, false, CaravanFollow.Params.DEFAULT).status());
		CaravanMotionTest.Grid g = CaravanMotionTest.flat();
		for (int x = -10; x <= 10; x++) {
			for (int y = 0; y < 4; y++) {
				g.walls.add(x + "," + y + ",10");
			}
		}
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		CaravanFollow b = new CaravanFollow();
		CaravanFollow.Status s = CaravanFollow.Status.WAITING;
		int i;
		for (i = 0; i < 2000 && s != CaravanFollow.Status.BLOCKED; i++) {
			double[] h = m.horseWorld();
			CaravanFollow.Order o = b.tick(h[0], h[1], m.horseYaw, 0.5, 25, TROT, WALK, m.speed, m.blocked, CaravanFollow.Params.DEFAULT);
			s = o.status();
			m.tick(CaravanMotion.Input.toward(o.target(), o.steer()), g);
		}
		assertEquals(CaravanFollow.Status.BLOCKED, s, "blocked by the wall");
		assertTrue(i >= CaravanFollow.DEFAULT_BLOCKED_TICKS, "after ten seconds: " + i);
	}

	@Test
	void theSettingsAreClamped() {
		CaravanSettings s = new CaravanSettings();
		s.routeIdleSeconds = -3;
		s.routeSlowDistance = 500;
		s.routeArriveDistance = 100;
		s.followNear = 10;
		s.followFar = 4;
		s.followLost = Double.NaN;
		s.sanitize();
		assertEquals(0.25, s.routeIdleSeconds, 1e-9);
		assertEquals(64, s.routeSlowDistance, 1e-9);
		assertEquals(32, s.routeArriveDistance, 1e-9);
		assertEquals(11, s.followFar, 1e-9);
		assertEquals(48, s.followLost, 1e-9);
		CaravanSettings d = new CaravanSettings().sanitize();
		assertTrue(d.routeAssist && d.followMe && d.routeHud);
		assertEquals(20, d.routeParams().idleTicks());
		assertEquals(100, d.routeParams().blockedTicks());
		assertEquals(200, d.followParams().blockedTicks());
	}
}
