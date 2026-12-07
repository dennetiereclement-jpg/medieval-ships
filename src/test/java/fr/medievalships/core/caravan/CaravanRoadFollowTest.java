package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.HashSet;
import java.util.Locale;
import java.util.Set;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.ShipPose;

/**
 * Following the roads (1.44.0): the choice of the direction on a grid of road blocks, and the real team
 * ({@link CaravanMotion}, the royal caravan's descriptor) driven by it at the medium step on a road: a straight line, a turn
 * of 90 degrees both ways, a gentle curve, a T junction and a crossroads, a road that stops, roads one and three blocks
 * wide; the driver's keys taking the reins back, the following coming back after half a second.
 */
class CaravanRoadFollowTest {
	/** Road blocks (x, z) on a flat world. */
	static final class Roads implements CaravanRoadFollow.RoadMap {
		final Set<Long> blocks = new HashSet<>();

		Roads add(int x1, int z1, int x2, int z2) {
			for (int x = Math.min(x1, x2); x <= Math.max(x1, x2); x++) {
				for (int z = Math.min(z1, z2); z <= Math.max(z1, z2); z++) {
					blocks.add(key(x, z));
				}
			}
			return this;
		}

		static long key(int x, int z) {
			return ((long) x << 32) ^ (z & 0xFFFFFFFFL);
		}

		boolean at(int x, int z) {
			return blocks.contains(key(x, z));
		}

		@Override
		public boolean road(double x, double z) {
			return at((int) Math.floor(x), (int) Math.floor(z));
		}
	}

	/** What a drive along a road did. */
	record Drive(CaravanMotion team, double onRoad, int ticks, double maxArticulation, int followed) {
	}

	static final CaravanSpec SPEC = CaravanSpecs.get(CaravanType.ROYALE);

	/**
	 * The team placed with its body's origin at (x, z) facing {@code yaw}, driven at the medium step on the road (the road's
	 * speed) with no key, the horse following the road, for {@code ticks} ticks or until {@code stop} says so.
	 */
	static Drive drive(Roads roads, double x, double z, float yaw, int ticks, java.util.function.Predicate<CaravanMotion> stop) {
		return drive(SPEC, roads, x, z, yaw, ticks, stop);
	}

	static Drive drive(CaravanSpec spec, Roads roads, double x, double z, float yaw, int ticks, java.util.function.Predicate<CaravanMotion> stop) {
		return drive(spec, roads, x, z, yaw, ticks, stop, new CaravanSettings().sanitize().stepSpeed(CaravanGears.MEDIUM) * CaravanRoads.DEFAULT_ROAD);
	}

	/** The same at a given speed (blocks per tick); above the top speed, as during a touch of the spurs. */
	static Drive drive(CaravanSpec spec, Roads roads, double x, double z, float yaw, int ticks, java.util.function.Predicate<CaravanMotion> stop,
			double target) {
		CaravanMotion m = new CaravanMotion(spec, new CaravanMotion.Params());
		m.place(x, 0, z, yaw);
		m.terrainFactor = CaravanRoads.DEFAULT_ROAD;
		m.spurFactor = Math.max(1, target / (m.params().maxSpeed * CaravanRoads.DEFAULT_ROAD));
		CaravanMotionTest.Grid flat = CaravanMotionTest.flat();
		CaravanRoadFollow follow = new CaravanRoadFollow();
		int on = 0, n = 0, followed = 0;
		double maxArt = 0;
		for (int t = 0; t < ticks; t++) {
			double[] front = m.hoofPoints()[1];
			double steer = follow.steer(true, 0, m.speed, m.steerRate(), roads, front[0], front[1], m.horseYaw);
			if (follow.following()) {
				followed++;
			}
			m.tick(CaravanMotion.Input.toward(target * follow.speedFactor(), 0).steering(steer), flat);
			double[][] hooves = m.hoofPoints();
			if (m.speed > 0.05) {
				n++;
				if (roads.road(hooves[0][0], hooves[0][1]) || roads.road(hooves[1][0], hooves[1][1])) {
					on++;
				}
			}
			maxArt = Math.max(maxArt, Math.abs(m.articulation()));
			if (stop != null && stop.test(m)) {
				return new Drive(m, n == 0 ? 0 : (double) on / n, t + 1, maxArt, followed);
			}
		}
		return new Drive(m, n == 0 ? 0 : (double) on / n, ticks, maxArt, followed);
	}

	static String f(double v) {
		return String.format(Locale.ROOT, "%.2f", v);
	}

	static String describe(Drive d) {
		double[] h = d.team().horseWorld();
		return "horse at (" + f(h[0]) + ", " + f(h[1]) + ") yaw " + f(d.team().horseYaw) + ", body yaw " + f(d.team().yaw) + ", on the road "
				+ f(d.onRoad() * 100) + " %, " + d.ticks() + " ticks, articulation " + f(d.maxArticulation()) + ", followed " + d.followed();
	}

	/** Is the horse (either hoof) on the road now? */
	static boolean horseOn(Roads r, CaravanMotion m) {
		double[][] h = m.hoofPoints();
		return r.road(h[0][0], h[0][1]) || r.road(h[1][0], h[1][1]);
	}

	// ------------------------------------------------------------------ the choice on a grid

	@Test
	void straightAheadOnAStraightRoad() {
		Roads r = new Roads().add(-1, -5, 1, 60);
		assertEquals(0, CaravanRoadFollow.bestAngle(r, 0.5, 0.5, 0, Double.NaN), 1e-9);
		// off its heading by 20 degrees: it turns back towards the road
		assertTrue(CaravanRoadFollow.bestAngle(r, 0.5, 0.5, 20, Double.NaN) < -10);
		assertTrue(CaravanRoadFollow.bestAngle(r, 0.5, 0.5, -20, Double.NaN) > 10);
		// the middle of the road scores more than its edge
		assertTrue(CaravanRoadFollow.score(r, 0.5, 0.5, 0) > CaravanRoadFollow.score(r, 1.5, 0.5, 0));
		// no road ahead: nothing to follow
		assertTrue(Double.isNaN(CaravanRoadFollow.bestAngle(r, 30.5, 0.5, 0, Double.NaN)));
		assertEquals(0, CaravanRoadFollow.steerFor(Double.NaN));
		assertEquals(1, CaravanRoadFollow.steerFor(40));
		assertEquals(-0.5, CaravanRoadFollow.steerFor(-CaravanRoadFollow.FULL_STEER / 2), 1e-12);
	}

	@Test
	void straightOnAtACrossroadsAndASideAtATJunction() {
		// a crossroads 6 blocks ahead: straight on
		Roads cross = new Roads().add(-1, -5, 1, 60).add(-30, 5, 30, 7);
		assertEquals(0, CaravanRoadFollow.bestAngle(cross, 0.5, 0.5, 0, Double.NaN), 1e-9);
		// a T junction just ahead (the road stops beyond its bar): one side, the one it already went towards
		Roads t = new Roads().add(-1, -5, 1, 7).add(-30, 5, 30, 7);
		double right = CaravanRoadFollow.bestAngle(t, 0.5, 3.5, 0, Double.NaN);
		assertTrue(right > 30, "with no choice before, to the right (" + right + ")");
		assertTrue(CaravanRoadFollow.bestAngle(t, 0.5, 3.5, 0, -40) < -30, "the way it already went");
	}

	// ------------------------------------------------------------------ the real team on the roads

	@Test
	void keepsToAStraightRoadOneAndThreeBlocksWide() {
		for (int w : new int[] {1, 3}) {
			int h = w / 2;
			Roads r = new Roads().add(-h, -20, h, 200);
			// placed off the road's axis (the horse still on it)
			Drive d = drive(r, 0.5, 0.5, w == 1 ? 3f : 8f, 500, null);
			double[] hw = d.team().horseWorld();
			assertTrue(d.onRoad() > 0.97, "width " + w + ": " + describe(d));
			assertTrue(Math.abs(ShipPose.wrapDegrees(d.team().horseYaw)) < 3, "width " + w + ": along the road at the end, " + describe(d));
			assertTrue(Math.abs(hw[0] - 0.5) < h + 0.6, "width " + w + ": on it, " + describe(d));
			assertTrue(d.followed() > 400, describe(d));
		}
	}

	/** An L: a road along +Z, then a turn of 90 degrees to the right (towards -X) or to the left (towards +X), {@code w} wide. */
	static Roads ell(int w, boolean right) {
		int h = w / 2, c = 40;
		Roads r = new Roads().add(-h, -20, h, c + h);
		return right ? r.add(-80, c - h, h, c + h) : r.add(-h, c - h, 80, c + h);
	}

	@Test
	void followsATurnOf90DegreesBothWays() {
		for (int w : new int[] {1, 3, 5}) {
			for (boolean right : new boolean[] {true, false}) {
				Roads r = ell(w, right);
				Drive d = drive(r, 0.5, 0.5, 0f, 900, m -> Math.abs(m.horseWorld()[0]) > 50);
				double want = right ? 90 : -90;
				String what = "width " + w + (right ? " right: " : " left: ") + describe(d);
				assertTrue(Math.abs(ShipPose.wrapDegrees(d.team().horseYaw - want)) < 6, what);
				assertTrue(Math.abs(ShipPose.wrapDegrees(d.team().yaw - want)) < 8, what);
				double[] hw = d.team().horseWorld();
				assertTrue(Math.abs(hw[1] - 40.5) < w / 2.0 + 0.6, "on the second leg: " + what);
				assertTrue(horseOn(r, d.team()), what);
				// the team cannot turn tighter than its hitch allows: it cuts a sharp corner a little and finds the road again
				assertTrue(d.onRoad() > 0.95, what);
			}
		}
	}

	@Test
	void theTenCaravansFollowTheTurnAtEachStep() {
		CaravanSettings s = new CaravanSettings().sanitize();
		for (CaravanType t : CaravanType.ALL) {
			for (int gear : new int[] {CaravanGears.SLOW, CaravanGears.MEDIUM, CaravanGears.FAST}) {
				Roads r = ell(3, true);
				Drive d = drive(CaravanSpecs.get(t), r, 0.5, 0.5, 0f, 1500, m -> Math.abs(m.horseWorld()[0]) > 50,
						s.stepSpeed(gear) * CaravanRoads.DEFAULT_ROAD);
				String what = t.id() + " at step " + gear + ": " + describe(d);
				assertTrue(Math.abs(ShipPose.wrapDegrees(d.team().horseYaw - 90)) < 6, what);
				// at the gallop it takes the corner a little wide (it slows down for it, not to a walk)
				assertTrue(horseOn(r, d.team()) && d.onRoad() > (gear == CaravanGears.FAST ? 0.85 : 0.95), what);
			}
		}
	}

	@Test
	void slowsDownInATurnTooSharpForTheGallop() {
		Roads r = ell(3, false);
		CaravanMotion m = new CaravanMotion(SPEC, new CaravanMotion.Params());
		m.place(0.5, 0, 0.5, 0);
		m.terrainFactor = CaravanRoads.DEFAULT_ROAD;
		CaravanRoadFollow follow = new CaravanRoadFollow();
		CaravanMotionTest.Grid flat = CaravanMotionTest.flat();
		double gallop = new CaravanSettings().sanitize().stepSpeed(CaravanGears.FAST) * CaravanRoads.DEFAULT_ROAD;
		double slowest = 1, minSpeed = 1;
		boolean reached = false;
		for (int t = 0; t < 600 && m.horseWorld()[0] < 50; t++) {
			double[] front = m.hoofPoints()[1];
			double steer = follow.steer(true, 0, m.speed, m.steerRate(), r, front[0], front[1], m.horseYaw);
			slowest = Math.min(slowest, follow.speedFactor());
			m.tick(CaravanMotion.Input.toward(gallop * follow.speedFactor(), 0).steering(steer), flat);
			reached |= m.speed > gallop - 1e-6;
			if (reached && m.z > 25) {
				minSpeed = Math.min(minSpeed, m.speed);
			}
		}
		assertTrue(reached, "it galloped first");
		assertTrue(slowest < 0.9 && slowest >= CaravanRoadFollow.MIN_SLOW - 1e-9, "it slowed down for the turn (" + slowest + ")");
		assertTrue(minSpeed < gallop * 0.9, "the speed dropped in the turn (" + minSpeed + ")");
		assertTrue(Math.abs(ShipPose.wrapDegrees(m.horseYaw + 90)) < 6 && horseOn(r, m), "and took it: yaw " + m.horseYaw);
		assertTrue(m.speed > gallop * 0.98, "then galloped again (" + m.speed + ")");
		// straight on, no slowing down
		CaravanRoadFollow straight = new CaravanRoadFollow();
		straight.steer(true, 0, gallop, 1.5, new Roads().add(-1, -20, 1, 200), 0.5, 3.5, 0);
		assertEquals(1, straight.speedFactor(), 1e-12);
	}

	@Test
	void neverStartsBesideARoad() {
		// driving on the grass two blocks beside a road, parallel to it: the horse leaves it alone
		Roads r = new Roads().add(-1, -20, 1, 200);
		CaravanRoadFollow follow = new CaravanRoadFollow();
		for (int t = 0; t < 40; t++) {
			assertEquals(0, follow.steer(true, 0, 0.2, 1.5, r, 3.5, 3.5 + t * 0.2, 0), 1e-12);
			assertFalse(follow.following());
		}
		// steered off the road on purpose: once the key is released, the road nearby does not pull it back
		follow.steer(true, 0, 0.2, 1.5, r, 0.5, 3.5, 0);
		assertTrue(follow.following());
		follow.steer(true, 1, 0.2, 1.5, r, 0.5, 3.5, 0);
		for (int t = 0; t < CaravanRoadFollow.RESUME_TICKS + 5; t++) {
			assertEquals(0, follow.steer(true, 0, 0.2, 1.5, r, 2.5, 4 + t * 0.2, 30), 1e-12);
		}
		assertFalse(follow.following());
	}

	@Test
	void followsAGentleCurve() {
		// a quarter of a circle of radius 30 (3 wide), after a straight; the centre at (-30, 40)
		Roads r = new Roads().add(-1, -20, 1, 40);
		for (int x = -36; x <= 2; x++) {
			for (int z = 38; z <= 75; z++) {
				double d = Math.hypot(x + 0.5 + 30, z + 0.5 - 40);
				if (d >= 28.5 && d <= 31.5 && z + 0.5 >= 40) {
					r.add(x, z, x, z);
				}
			}
		}
		r.add(-31, 69, -80, 71);
		Drive d = drive(r, 0.5, 0.5, 0f, 1200, m -> m.horseWorld()[0] < -50);
		assertTrue(d.onRoad() > 0.98, describe(d));
		assertTrue(Math.abs(ShipPose.wrapDegrees(d.team().horseYaw - 90)) < 6, describe(d));
	}

	@Test
	void straightOnAcrossACrossroads() {
		Roads r = new Roads().add(-1, -20, 1, 120).add(-60, 38, 60, 40);
		Drive d = drive(r, 0.5, 0.5, 0f, 900, m -> m.horseWorld()[1] > 80);
		assertTrue(Math.abs(ShipPose.wrapDegrees(d.team().horseYaw)) < 3, describe(d));
		assertTrue(Math.abs(d.team().horseWorld()[0] - 0.5) < 1.5, describe(d));
		assertTrue(d.onRoad() > 0.97, describe(d));
	}

	@Test
	void turnsOntoTheBarOfAT() {
		Roads r = new Roads().add(-1, -20, 1, 40).add(-80, 38, 80, 40);
		Drive d = drive(r, 0.5, 0.5, 0f, 900, m -> Math.abs(m.horseWorld()[0]) > 50);
		double yaw = ShipPose.wrapDegrees(d.team().horseYaw);
		assertTrue(Math.abs(Math.abs(yaw) - 90) < 6, "along the bar: " + describe(d));
		assertTrue(horseOn(r, d.team()) && d.onRoad() > 0.9, describe(d));
	}

	@Test
	void aRoadThatStopsLetsItGoOnStraight() {
		Roads r = new Roads().add(-1, -20, 1, 30);
		Drive d = drive(r, 0.5, 0.5, 0f, 400, m -> m.horseWorld()[1] > 60);
		assertTrue(Math.abs(ShipPose.wrapDegrees(d.team().horseYaw)) < 2, "no turn where the road stops: " + describe(d));
		assertTrue(Math.abs(d.team().horseWorld()[0] - 0.5) < 1, describe(d));
		// off the road it no longer follows
		CaravanRoadFollow follow = new CaravanRoadFollow();
		double[] front = d.team().hoofPoints()[1];
		assertEquals(0, follow.steer(true, 0, 0.2, r, front[0], front[1], d.team().horseYaw), 1e-12);
		assertFalse(follow.following());
	}

	@Test
	void theKeysTakeTheReinsBackAndTheFollowingComesBack() {
		Roads r = new Roads().add(-1, -20, 1, 120);
		CaravanRoadFollow follow = new CaravanRoadFollow();
		// a little off the road's axis: it follows
		double s = follow.steer(true, 0, 0.2, r, 0.5, 3.5, 10);
		assertTrue(follow.following() && s < 0, "steers back to the road (" + s + ")");
		// the driver's key wins at once
		assertEquals(1, follow.steer(true, 1, 0.2, r, 0.5, 3.5, 10), 1e-12);
		assertFalse(follow.following());
		// released: half a second before the horse follows again
		for (int t = 0; t < CaravanRoadFollow.RESUME_TICKS; t++) {
			assertEquals(0, follow.steer(true, 0, 0.2, r, 0.5, 3.5, 10), 1e-12, "tick " + t);
			assertFalse(follow.following());
		}
		assertTrue(follow.steer(true, 0, 0.2, r, 0.5, 3.5, 10) < 0);
		assertTrue(follow.following());
		// the setting off, at a standstill, backing up: nothing
		assertEquals(0, follow.steer(false, 0, 0.2, r, 0.5, 3.5, 10), 1e-12);
		assertFalse(follow.following());
		assertEquals(0, follow.steer(true, 0, 0, r, 0.5, 3.5, 10), 1e-12);
		assertEquals(0, follow.steer(true, 0, -0.05, r, 0.5, 3.5, 10), 1e-12);
		follow.reset();
		assertEquals(0, follow.resumeIn());
	}

	@Test
	void theSteeringIsTheDriversBoundedOne() {
		// following steers within -1..1 of the motion's own turning rate: never faster than the keys
		Roads r = ell(3, true);
		CaravanMotion m = new CaravanMotion(SPEC, new CaravanMotion.Params());
		m.place(0.5, 0, 0.5, 0);
		CaravanRoadFollow follow = new CaravanRoadFollow();
		CaravanMotionTest.Grid flat = CaravanMotionTest.flat();
		double maxTurn = 0;
		for (int t = 0; t < 600; t++) {
			double[] front = m.hoofPoints()[1];
			double steer = follow.steer(true, 0, m.speed, m.steerRate(), r, front[0], front[1], m.horseYaw);
			assertTrue(Math.abs(steer) <= 1 + 1e-12);
			float before = m.horseYaw;
			m.tick(CaravanMotion.Input.toward(0.204, 0).steering(steer), flat);
			maxTurn = Math.max(maxTurn, Math.abs(ShipPose.wrapDegrees(m.horseYaw - before)));
		}
		assertTrue(maxTurn <= m.params().steerSlow + 1e-6, "turn per tick " + maxTurn);
	}
}
