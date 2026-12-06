package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.HashSet;
import java.util.Set;
import java.util.function.BiFunction;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.ShipPose;

/**
 * The caravans' movement on land (1.42.0): progressive speed and inertia, the articulated team (the horse leads, the body
 * follows as a trailer, the angle bounded), the terrain (steps of one block, walls, deep water, drops, gravity).
 */
class CaravanMotionTest {
	/** A world of block columns (height of the top of each column) with extra solid blocks and water. */
	static final class Grid implements CaravanMotion.Terrain {
		final BiFunction<Integer, Integer, Integer> height;
		final Set<String> walls = new HashSet<>();
		BiFunction<Integer, Integer, Boolean> water = (x, z) -> false;

		Grid(BiFunction<Integer, Integer, Integer> height) {
			this.height = height;
		}

		boolean solidBlock(int x, int y, int z) {
			return y < height.apply(x, z) || walls.contains(x + "," + y + "," + z);
		}

		@Override
		public double ground(double x, double z, double yLow, double yHigh) {
			int bx = (int) Math.floor(x), bz = (int) Math.floor(z);
			for (int y = (int) Math.floor(yHigh); y >= (int) Math.floor(yLow) - 1; y--) {
				if (solidBlock(bx, y, bz) && !solidBlock(bx, y + 1, bz)) {
					double top = y + 1;
					if (top >= yLow && top <= yHigh) {
						return top;
					}
				}
			}
			return Double.NaN;
		}

		@Override
		public boolean solid(double minX, double minY, double minZ, double maxX, double maxY, double maxZ) {
			for (int x = (int) Math.floor(minX); x <= (int) Math.floor(maxX - 1e-9); x++) {
				for (int y = (int) Math.floor(minY); y <= (int) Math.floor(maxY - 1e-9); y++) {
					for (int z = (int) Math.floor(minZ); z <= (int) Math.floor(maxZ - 1e-9); z++) {
						if (solidBlock(x, y, z)) {
							return true;
						}
					}
				}
			}
			return false;
		}

		@Override
		public boolean deepWater(double x, double groundY, double z) {
			return water.apply((int) Math.floor(x), (int) Math.floor(z));
		}
	}

	static final CaravanSpec SPEC = CaravanSpec.fallback(CaravanType.ROYALE);
	static final CaravanMotion.Input FORWARD = new CaravanMotion.Input(1, 0, true), BACK = new CaravanMotion.Input(-1, 0, true),
			IDLE = new CaravanMotion.Input(0, 0, true), RIGHT = new CaravanMotion.Input(1, 1, true), LEFT_STILL = new CaravanMotion.Input(0, -1, true);

	static CaravanMotion team(double x, double y, double z, float yaw) {
		CaravanMotion m = new CaravanMotion(SPEC, new CaravanMotion.Params());
		m.place(x, y, z, yaw);
		return m;
	}

	static Grid flat() {
		return new Grid((x, z) -> 0);
	}

	@Test
	void speedsUpProgressivelyAndKeepsItsWeight() {
		CaravanMotion m = team(0.5, 0, 0.5, 0);
		Grid g = flat();
		for (int i = 0; i < 10; i++) {
			m.tick(FORWARD, g);
		}
		assertEquals(10 * m.params().accel, m.speed, 1e-9, "progressive acceleration");
		assertTrue(m.z > 0.5 && Math.abs(m.x - 0.5) < 1e-6, "forward is +z at yaw 0");
		for (int i = 0; i < 200; i++) {
			m.tick(FORWARD, g);
		}
		assertEquals(m.params().maxSpeed, m.speed, 1e-9, "top speed");
		assertEquals(m.params().maxSpeed, m.travelled, 1e-6);
		// inertia: released, it rolls on for a while
		int ticks = 0;
		while (m.speed > 0 && ticks < 1000) {
			m.tick(IDLE, g);
			ticks++;
		}
		assertTrue(ticks > 40, "rolls on " + ticks + " ticks");
	}

	@Test
	void withoutDriverTheTeamBrakesToAStop() {
		CaravanMotion m = team(0.5, 0, 0.5, 0);
		Grid g = flat();
		for (int i = 0; i < 100; i++) {
			m.tick(FORWARD, g);
		}
		int ticks = 0;
		while (m.speed > 0 && ticks < 1000) {
			m.tick(CaravanMotion.Input.NONE, g);
			ticks++;
		}
		assertEquals(0, m.speed, 1e-12);
		assertTrue(ticks < 40, "stops in " + ticks + " ticks");
		double z = m.z;
		for (int i = 0; i < 20; i++) {
			m.tick(new CaravanMotion.Input(1, 1, false), g);
		}
		assertEquals(z, m.z, 1e-12, "a passenger's keys do nothing");
	}

	@Test
	void backsUpSlowly() {
		CaravanMotion m = team(0.5, 0, 0.5, 0);
		Grid g = flat();
		for (int i = 0; i < 300; i++) {
			m.tick(BACK, g);
		}
		assertEquals(-m.params().reverseSpeed, m.speed, 1e-9);
		assertTrue(m.z < 0.5);
		assertEquals(0, m.yaw, 1e-6, "straight back stays straight");
	}

	@Test
	void theHorseLeadsAndTheBodyFollows() {
		CaravanMotion m = team(0.5, 0, 0.5, 0);
		Grid g = flat();
		for (int i = 0; i < 60; i++) {
			m.tick(FORWARD, g);
		}
		double maxArt = 0;
		float startYaw = m.yaw;
		boolean horseFirst = false;
		for (int i = 0; i < 400; i++) {
			m.tick(RIGHT, g);
			maxArt = Math.max(maxArt, Math.abs(m.articulation()));
			if (i == 5) {
				horseFirst = m.horseYaw - startYaw > 3 && m.yaw - startYaw < m.horseYaw - startYaw;
			}
			// the horse stays at its place in the shafts
			double[] h = m.hitchWorld(), hw = m.horseWorld();
			assertEquals(SPEC.horseDistance(), Math.hypot(hw[0] - h[0], hw[1] - h[1]), 1e-6);
		}
		assertTrue(horseFirst, "the horse turns first");
		assertTrue(maxArt <= m.params().maxArticulation + 1e-6, "articulation " + maxArt);
		assertTrue(m.yaw - startYaw > 180, "the body followed round: " + (m.yaw - startYaw));
		// straight again: the body lines up behind the horse
		for (int i = 0; i < 200; i++) {
			m.tick(FORWARD, g);
		}
		assertEquals(0, m.articulation(), 0.5);
	}

	@Test
	void turnsTheHorseOnTheSpot() {
		CaravanMotion m = team(0.5, 0, 0.5, 0);
		for (int i = 0; i < 40; i++) {
			m.tick(LEFT_STILL, flat());
		}
		assertEquals(-m.params().maxArticulation, m.articulation(), 1e-6, "left, bounded");
		assertEquals(0, m.yaw, 1e-9, "the body does not move at a standstill");
	}

	@Test
	void stopsAgainstAWall() {
		Grid g = flat();
		for (int x = -5; x <= 5; x++) {
			for (int y = 0; y < 4; y++) {
				g.walls.add(x + "," + y + ",20");
			}
		}
		CaravanMotion m = team(0.5, 0, 0.5, 0);
		boolean blocked = false;
		float impact = 0;
		for (int i = 0; i < 400; i++) {
			m.tick(FORWARD, g);
			blocked |= m.blocked;
			impact = Math.max(impact, m.impact);
		}
		assertTrue(blocked);
		assertTrue(impact > 0.2, "it hit at speed: " + impact);
		double[] hw = m.horseWorld();
		assertTrue(hw[1] + CaravanMotion.HEAD_FRONT <= 20.05, "the horse's head stays out of the wall: " + hw[1]);
		assertTrue(hw[1] > 15, "it went up to the wall: " + hw[1]);
		assertEquals(0, m.y, 1e-9);
	}

	@Test
	void climbsAStepOfOneBlockNotTwo() {
		Grid one = new Grid((x, z) -> z >= 12 ? 1 : 0);
		CaravanMotion m = team(0.5, 0, 0.5, 0);
		for (int i = 0; i < 300; i++) {
			m.tick(FORWARD, one);
		}
		assertTrue(m.z > 20, "went on: " + m.z);
		assertEquals(1, m.y, 1e-9, "on top of the step");
		Grid two = new Grid((x, z) -> z >= 12 ? 2 : 0);
		CaravanMotion n = team(0.5, 0, 0.5, 0);
		boolean blocked = false;
		for (int i = 0; i < 300; i++) {
			n.tick(FORWARD, two);
			blocked |= n.blocked;
		}
		assertTrue(blocked);
		assertTrue(n.horseWorld()[1] < 12.5, "stopped at the foot of the wall");
		assertEquals(0, n.y, 1e-9);
	}

	@Test
	void climbsAGentleSlope() {
		// one block up every three: a hill path
		Grid hill = new Grid((x, z) -> Math.max(0, Math.floorDiv(z - 10, 3)));
		CaravanMotion m = team(0.5, 0, 0.5, 0);
		double maxStep = 0, last = 0;
		for (int i = 0; i < 400; i++) {
			m.tick(FORWARD, hill);
			maxStep = Math.max(maxStep, m.y - last);
			last = m.y;
		}
		assertTrue(m.y >= 10, "up the hill: " + m.y);
		assertTrue(maxStep <= m.params().climbRate + 1e-9, "never a jump: " + maxStep);
	}

	@Test
	void stopsAtDeepWaterAndAtADrop() {
		Grid lake = flat();
		lake.water = (x, z) -> z >= 15;
		CaravanMotion m = team(0.5, 0, 0.5, 0);
		for (int i = 0; i < 300; i++) {
			m.tick(FORWARD, lake);
		}
		assertTrue(m.horseWorld()[1] + CaravanMotion.HOOVES_FRONT < 15.6, "stopped at the shore: " + m.horseWorld()[1]);
		Grid cliff = new Grid((x, z) -> z >= 15 ? -6 : 0);
		CaravanMotion c = team(0.5, 0, 0.5, 0);
		for (int i = 0; i < 300; i++) {
			c.tick(FORWARD, cliff);
		}
		assertEquals(0, c.y, 1e-9, "never falls off");
		assertTrue(c.horseWorld()[1] < 15.6, "stopped at the edge: " + c.horseWorld()[1]);
	}

	@Test
	void fallsWithGravityAndLands() {
		CaravanMotion m = team(0.5, 3, 0.5, 0);
		Grid g = flat();
		boolean neverBelow = true;
		for (int i = 0; i < 40; i++) {
			m.tick(IDLE, g);
			neverBelow &= m.y >= -1e-9;
		}
		assertTrue(neverBelow);
		assertEquals(0, m.y, 1e-9);
		assertEquals(0, m.vy, 1e-9);
	}

	@Test
	void goesDownASmallStepGently() {
		Grid down = new Grid((x, z) -> z >= 12 ? -1 : 0);
		CaravanMotion m = team(0.5, 0, 0.5, 0);
		for (int i = 0; i < 300; i++) {
			m.tick(FORWARD, down);
		}
		assertEquals(-1, m.y, 1e-9);
		assertFalse(m.blocked);
	}

	@Test
	void settlesWhereThereIsRoomOnly() {
		// summoned a block above flat ground: it lands on it
		CaravanMotion m = team(0.5, 1, 0.5, 0);
		assertTrue(m.settle(flat()));
		assertEquals(0, m.y, 1e-9);
		// a wall through the body: no room
		Grid wall = flat();
		for (int y = 0; y < 3; y++) {
			wall.walls.add("0," + y + ",0");
		}
		assertFalse(team(0.5, 1, 0.5, 0).settle(wall));
		// a tree in front of the horse: no room either
		Grid tree = flat();
		for (int y = 0; y < 4; y++) {
			tree.walls.add("0," + y + ",5");
		}
		assertFalse(team(0.5, 1, 0.5, 0).settle(tree));
		// deep water, a void
		Grid lake = flat();
		lake.water = (x, z) -> true;
		assertFalse(team(0.5, 1, 0.5, 0).settle(lake));
		assertFalse(team(0.5, 1, 0.5, 0).settle(new Grid((x, z) -> -20)));
		// on a gentle slope it stands on the highest wheel's ground
		CaravanMotion s = team(0.5, 3, 0.5, 0);
		assertTrue(s.settle(new Grid((x, z) -> z >= 1 ? 1 : 0)));
		assertEquals(1, s.y, 1e-9);
	}

	@Test
	void geometry() {
		assertEquals(0, CaravanMotion.fx(0), 1e-12);
		assertEquals(1, CaravanMotion.fz(0), 1e-12);
		assertEquals(-1, CaravanMotion.fx(90), 1e-12, "yaw 90 faces west");
		double[] straight = CaravanMotion.horseLocal(SPEC, 0);
		assertEquals(SPEC.horseOffset()[2], straight[1], 1e-9);
		double[] right = CaravanMotion.horseLocal(SPEC, 30);
		assertTrue(right[0] < 0, "turned right: on the right (-x)");
		CaravanMotion m = team(0, 0, 0, 90);
		double[] hw = m.horseWorld();
		assertTrue(hw[0] < -3, "facing west, the horse is west");
		assertEquals(ShipPose.wrapDegrees(m.horseYaw - m.yaw), m.articulation(), 1e-9);
	}
}
