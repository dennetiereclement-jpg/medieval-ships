package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.Test;

import fr.medievalships.core.ServerPerf;

/**
 * 1.49.0 (équipe O3): the body's boxes tested at once ({@code CaravanMotion.bodyFree149}) move the team exactly as box by
 * box: the same poses, speeds, stops and impacts, tick after tick, on flat ground, among walls, posts and hills, every
 * caravan, driven at random; and fewer boxes asked of the world.
 */
class CaravanMotionServer149Test {
	@AfterEach
	void reset() {
		ServerPerf.legacy = false;
	}

	/** A world with random walls and posts on hills (seed 0: open flat ground). */
	private static CaravanMotionTest.Grid world(long seed) {
		Random r = new Random(seed);
		int hills = seed == 0 ? 0 : r.nextInt(3);
		CaravanMotionTest.Grid g = new CaravanMotionTest.Grid((x, z) -> hills == 0 ? 0 : (int) Math.floor(hills * (Math.sin(x * 0.21) + Math.cos(z * 0.17))));
		for (int i = 0; i < (seed == 0 ? 0 : 60); i++) {
			int x = r.nextInt(40) - 20, z = r.nextInt(40) - 6, h = 1 + r.nextInt(3), y0 = r.nextInt(2);
			for (int y = y0; y < y0 + h; y++) {
				g.walls.add(x + "," + y + "," + z);
			}
		}
		return g;
	}

	/** {x, y, z, yaw, horseYaw, speed, blocked, impact, horseGround} each tick. */
	private static List<double[]> drive(CaravanType type, long seed, boolean legacy, int[] solids) {
		ServerPerf.legacy = legacy;
		CaravanMotionTest.Grid g = world(seed);
		CaravanMotion.Terrain counting = new CaravanMotion.Terrain() {
			@Override
			public double ground(double x, double z, double yLow, double yHigh) {
				return g.ground(x, z, yLow, yHigh);
			}

			@Override
			public boolean solid(double minX, double minY, double minZ, double maxX, double maxY, double maxZ) {
				solids[0]++;
				return g.solid(minX, minY, minZ, maxX, maxY, maxZ);
			}

			@Override
			public boolean deepWater(double x, double groundY, double z) {
				return g.deepWater(x, groundY, z);
			}
		};
		CaravanMotion m = new CaravanMotion(CaravanSpecs.get(type), new CaravanMotion.Params());
		m.place(0.5, 4, 0.5, 0f);
		m.settle(counting);
		Random r = new Random(seed * 31 + 7);
		List<double[]> out = new ArrayList<>();
		CaravanMotion.Input in = new CaravanMotion.Input(1, 0, true);
		for (int tick = 0; tick < 400; tick++) {
			if (tick % 25 == 0) {
				in = new CaravanMotion.Input(r.nextInt(5) == 0 ? -1 : 1, r.nextInt(3) - 1, true);
			}
			m.tick(in, counting);
			out.add(new double[] {m.x, m.y, m.z, m.yaw, m.horseYaw, m.speed, m.blocked ? 1 : 0, m.impact, m.horseGround});
		}
		return out;
	}

	@Test
	void theBoxesAtOnceMoveTheTeamExactlyAsBoxByBox() {
		long before = 0, after = 0;
		for (CaravanType type : CaravanType.ALL) {
			for (long seed = 0; seed <= 6; seed++) {
				int[] a = new int[1], b = new int[1];
				List<double[]> old = drive(type, seed, true, a), now = drive(type, seed, false, b);
				for (int i = 0; i < old.size(); i++) {
					double[] o = old.get(i), n = now.get(i);
					for (int k = 0; k < o.length; k++) {
						assertEquals(Double.doubleToLongBits(o[k]), Double.doubleToLongBits(n[k]),
								type.id() + " seed " + seed + " tick " + i + " value " + k + ": " + o[k] + " / " + n[k]);
					}
				}
				if (seed == 0) {
					before += a[0];
					after += b[0];
				}
			}
		}
		// in the open, far fewer boxes asked of the world (among walls, as many: the union touches one, then box by box)
		assertTrue(after < before / 3, "in the open, far fewer boxes asked of the world (" + before + " box by box, " + after + " at once)");
	}
}
