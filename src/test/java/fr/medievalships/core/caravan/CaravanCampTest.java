package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Random;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/** The bivouac's pure rules (1.49.0, team B). */
class CaravanCampTest {
	static CaravanSpec spec(CaravanType t) throws Exception {
		try (InputStream in = CaravanCampTest.class.getClassLoader().getResourceAsStream(t.descriptorPath())) {
			assertNotNull(in, t.descriptorPath());
			JsonObject o = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
			return CaravanSpec.parse(t, o);
		}
	}

	@Test
	void stateRoundTrips() {
		CaravanCamp.State s = new CaravanCamp.State(CaravanCamp.UP, -1, true, true, -7, 3, 12, -9, 1234567L); // 1.49.2 (équipe B): 22 bits of the tick
		CaravanCamp.State u = CaravanCamp.State.unpack(s.pack());
		assertEquals(s, u);
		CaravanCamp.State off = CaravanCamp.State.unpack(CaravanCamp.State.OFF.pack());
		assertEquals(CaravanCamp.NONE, off.phase());
		assertFalse(off.active());
		assertEquals(1, off.side());
		// the elapsed ticks across the 32 bits' wrap
		CaravanCamp.State late = new CaravanCamp.State(CaravanCamp.FOLDING, 1, false, false, 0, 0, 0, 0, 0xFFFFFFF0L);
		assertEquals(0x20, CaravanCamp.State.unpack(late.pack()).elapsed(0x100000010L));
		assertEquals(5, s.withPhase(CaravanCamp.PITCHING, 1000).elapsed(1005));
	}

	@Test
	void horseRoundTrips() {
		CaravanCamp.Horse h = new CaravanCamp.Horse(-4.31, 0.62, 6.97, -123.4f, CaravanCamp.GRAZE, true);
		CaravanCamp.Horse u = CaravanCamp.Horse.unpack(h.pack());
		assertEquals(h.x(), u.x(), 1 / 32.0);
		assertEquals(h.y(), u.y(), 1 / 32.0);
		assertEquals(h.z(), u.z(), 1 / 32.0);
		assertEquals(h.yaw(), u.yaw(), 0.71);
		assertEquals(CaravanCamp.GRAZE, u.activity());
		assertTrue(u.out());
		assertFalse(CaravanCamp.Horse.unpack(CaravanCamp.Horse.IN.pack()).out());
	}

	@Test
	void layoutOfEveryCaravan() throws Exception {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = spec(t);
			double[] b = spec.bodyBounds();
			double widest = Math.max(Math.abs(b[0]), Math.abs(b[3]));
			for (int side : new int[] {1, -1}) {
				CaravanCamp.Layout l = CaravanCamp.layout(spec.boxes(), spec.hitch(), spec.shaftLength(), side);
				String n = t.id() + " side " + side;
				assertEquals(side, (int) Math.signum(l.wallX()), n);
				assertTrue(Math.abs(l.wallX()) >= l.halfWidth(), n + ": the eave on the wall");
				assertTrue(Math.abs(l.frontX()) > widest + 0.6, n + ": the poles clear of the wheels");
				assertTrue(Math.abs(l.fireX()) > Math.abs(l.frontX()) + 1.5, n + ": the fire in front of the awning");
				assertEquals(-side, (int) Math.signum(l.stakeX()), n + ": the stake opposite the awning");
				assertTrue(l.z0() >= l.zMin() - 1e-9 && l.z1() <= l.zMax() + 1e-9, n + ": the awning along the body");
				assertTrue(l.z1() - l.z0() >= 1.6, n);
				assertTrue(l.eaveY() >= 2.2 && l.eaveY() <= 3.0, n + ": eave " + l.eaveY());
				assertTrue(l.poleY() < l.eaveY() - 0.3, n + ": the canvas slopes down to the poles");
				assertTrue(l.floorY() > 0.5 && l.floorY() < 2.0, n + ": floor " + l.floorY());
				assertTrue(l.tipsZ() > l.hitchZ(), n);
				// the fire and the stake are free places
				assertFalse(l.inBody(l.fireX(), l.fireZ(), 1.0), n);
				assertFalse(l.underAwning(l.fireX(), l.fireZ(), 0.5), n);
				assertFalse(l.inBody(l.stakeX(), l.stakeZ(), 0.5), n);
			}
		}
	}

	@Test
	void theHorseClearsTheShafts() throws Exception {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = spec(t);
			CaravanCamp.Layout l = CaravanCamp.layout(spec.boxes(), spec.hitch(), spec.shaftLength(), 1);
			double[] harness = CaravanMotion.horseLocal(spec, 0);
			double[] clear = CaravanCamp.clearPoint(l, harness, 0);
			assertEquals(harness[0], clear[0], 1e-9, t.id());
			assertTrue(clear[1] - CaravanMotion.HORSE_BACK > l.tipsZ() + 0.3, t.id() + ": its rump past the shafts' tips");
			// out of the shafts, it is already within its lead (tied to its stake), never pulled beyond
			assertTrue(Math.hypot(clear[0] - l.stakeX(), clear[1] - l.stakeZ()) <= CaravanCamp.LEAD - 0.4, t.id() + ": its lead reaches the shafts' end ("
					+ Math.hypot(clear[0] - l.stakeX(), clear[1] - l.stakeZ()) + ")");
			assertFalse(l.inShafts(l.stakeX(), l.stakeZ(), 0.5), t.id() + ": the stake beside the shafts");
			// the way back from beside the body goes by the waypoint: from it, the shafts' end is in a straight line
			double[] via = CaravanCamp.waypoint(l);
			assertTrue(Math.hypot(via[0] - l.stakeX(), via[1] - l.stakeZ()) < CaravanCamp.LEAD, t.id() + ": the waypoint on the lead");
			assertTrue(CaravanCamp.wayClear(l, via[0], via[1], clear[0], clear[1]), t.id() + ": from the waypoint to the shafts' end");
			double sideX = -(l.halfWidth() + 1.9), sideZ = l.zMid();
			assertTrue(CaravanCamp.wayClear(l, sideX, sideZ, via[0], via[1]), t.id() + ": from beside the body to the waypoint");
			assertFalse(CaravanCamp.wayClear(l, sideX, l.zMin() + 0.5, clear[0], clear[1]), t.id() + ": straight back from the rear: across the body");
			// turned: along the harness's line
			double[] turned = CaravanCamp.clearPoint(l, CaravanMotion.horseLocal(spec, 20), 20);
			assertTrue(turned[0] < 0, t.id() + ": turned right, clear to the right");
		}
	}

	@Test
	void theAwningUnrolls() throws Exception {
		CaravanSpec spec = spec(CaravanType.ROYALE);
		CaravanCamp.Layout l = CaravanCamp.layout(spec.boxes(), spec.hitch(), spec.shaftLength(), 1);
		assertEquals(0, CaravanCamp.opening(CaravanCamp.PITCHING, 0), 1e-9);
		assertEquals(0, CaravanCamp.opening(CaravanCamp.PITCHING, CaravanCamp.AWNING_FROM), 1e-9);
		assertEquals(1, CaravanCamp.opening(CaravanCamp.PITCHING, CaravanCamp.PITCH_TICKS), 1e-9);
		assertEquals(1, CaravanCamp.opening(CaravanCamp.UP, 0), 1e-9);
		assertEquals(1, CaravanCamp.opening(CaravanCamp.FOLDING, 0), 1e-9);
		assertEquals(0, CaravanCamp.opening(CaravanCamp.FOLDING, CaravanCamp.FOLD_AWNING_TICKS), 1e-9);
		assertEquals(0, CaravanCamp.opening(CaravanCamp.NONE, 50), 1e-9);
		double last = -1;
		for (int i = 0; i <= CaravanCamp.PITCH_TICKS; i++) {
			double o = CaravanCamp.opening(CaravanCamp.PITCHING, i);
			assertTrue(o >= last, "it never rolls back while unrolling");
			last = o;
		}
		int cols = 6, rows = 4;
		double[][] shut = CaravanCamp.canvas(l, 0, cols, rows);
		for (double[] p : shut) {
			assertEquals(l.wallX(), p[0], 1e-9, "rolled up against the eave");
			assertEquals(l.eaveY(), p[1], 1e-9);
		}
		double[][] open = CaravanCamp.canvas(l, 1, cols, rows);
		assertEquals((cols + 1) * (rows + 1), open.length);
		for (int i = 0; i <= cols; i++) {
			double[] edge = open[rows * (cols + 1) + i];
			assertEquals(l.frontX(), edge[0], 1e-9);
			assertTrue(edge[1] <= l.poleY() + 1e-9 && edge[1] > l.poleY() - 0.1, "the edge on the poles' tops (sagging between them)");
		}
		for (double[] p : open) {
			assertTrue(p[1] > l.poleY() - 0.2 && p[1] <= l.eaveY() + 1e-9, "never below the poles' tops");
			assertTrue(p[2] >= l.z0() - 1e-9 && p[2] <= l.z1() + 1e-9);
			assertFalse(Math.abs(p[0]) < l.halfWidth() - 1e-9, "never in the body");
		}
		double[] half = CaravanCamp.frontEdge(l, 0.5);
		assertTrue(half[0] > l.wallX() && half[0] < l.frontX());
		assertTrue(half[1] < l.eaveY() && half[1] > l.poleY());
	}

	@Test
	void theHorseWalksAndTurns() {
		double x = 0, z = 0, yaw = 0;
		int ticks = 0;
		double maxStep = 0;
		while (ticks < 400) {
			double[] w = CaravanCamp.walk(x, z, yaw, -3, -2, CaravanCamp.WALK_SPEED);
			maxStep = Math.max(maxStep, Math.hypot(w[0] - x, w[1] - z));
			assertTrue(Math.abs(ShipPose_wrap(w[2] - yaw)) <= CaravanCamp.TURN_RATE + 1e-9, "a slow turn");
			x = w[0];
			z = w[1];
			yaw = w[2];
			ticks++;
			if (w[3] == 0 && Math.hypot(x + 3, z + 2) < 1e-9) {
				break;
			}
		}
		assertTrue(ticks < 400, "it gets there");
		assertTrue(maxStep <= CaravanCamp.WALK_SPEED + 1e-9, "at a walk");
		// facing right (+90: towards -x) it walks to -x
		double[] r = CaravanCamp.walk(0, 0, 90, -5, 0, 0.1);
		assertTrue(r[0] < 0 && Math.abs(r[1]) < 1e-9);
		// turning on the spot
		double y = 0;
		for (int i = 0; i < 30 && !CaravanCamp.facing(y, 170); i++) {
			y = CaravanCamp.turn(y, 170);
		}
		assertTrue(CaravanCamp.facing(y, 170));
		double[] b = CaravanCamp.back(0, 5, 0, 2);
		assertTrue(b[1] < 5 && b[2] < 0 && -b[2] <= CaravanCamp.BACK_SPEED + 1e-9, "backing");
	}

	private static double ShipPose_wrap(double d) {
		return fr.medievalships.core.ShipPose.wrapDegrees(d);
	}

	@Test
	void itPicksGrassWaterOrNothing() throws Exception {
		CaravanSpec spec = spec(CaravanType.GUERRIER);
		CaravanCamp.Layout l = CaravanCamp.layout(spec.boxes(), spec.hitch(), spec.shaftLength(), 1);
		Random r = new Random(7);
		CaravanCamp.Ground meadow = new CaravanCamp.Ground() {
			public double height(double x, double z) {
				return 0;
			}

			public boolean grass(double x, double z) {
				return true;
			}

			public double water(double x, double z) {
				return Double.NaN;
			}
		};
		double[] start = CaravanCamp.clearPoint(l, CaravanMotion.horseLocal(spec, 0), 0);
		for (int i = 0; i < 200; i++) {
			CaravanCamp.Target t = CaravanCamp.pick(l, meadow, r, l.stakeX(), l.stakeZ(), l.fireX(), l.fireZ());
			assertNotNull(t);
			assertEquals(CaravanCamp.GRAZE, t.activity());
			assertTrue(Math.hypot(t.x() - l.stakeX(), t.z() - l.stakeZ()) <= CaravanCamp.LEAD, "on its lead");
			assertTrue(CaravanCamp.clear(l, t.x(), t.z(), l.fireX(), l.fireZ()));
			assertFalse(l.inBody(t.x(), t.z(), 1.0));
		}
		// from the clear point in front, somewhere is reachable
		assertNotNull(CaravanCamp.pick(l, meadow, r, start[0], start[1], l.fireX(), l.fireZ()));
		CaravanCamp.Ground pond = new CaravanCamp.Ground() {
			public double height(double x, double z) {
				return 0;
			}

			public boolean grass(double x, double z) {
				return false;
			}

			public double water(double x, double z) {
				return 45;
			}
		};
		int drinks = 0;
		for (int i = 0; i < 100; i++) {
			CaravanCamp.Target t = CaravanCamp.pick(l, pond, r, l.stakeX(), l.stakeZ(), l.fireX(), l.fireZ());
			if (t.activity() == CaravanCamp.DRINK) {
				drinks++;
				assertEquals(45, t.faceYaw(), 1e-9);
			}
		}
		assertTrue(drinks > 20 && drinks < 80, "now and then a drink: " + drinks);
		CaravanCamp.Ground cliff = new CaravanCamp.Ground() {
			public double height(double x, double z) {
				return Double.NaN;
			}

			public boolean grass(double x, double z) {
				return true;
			}

			public double water(double x, double z) {
				return Double.NaN;
			}
		};
		assertNull(CaravanCamp.pick(l, cliff, r, l.stakeX(), l.stakeZ(), l.fireX(), l.fireZ()), "nowhere to stand: it stays");
	}

	@Test
	void benchOrInside() throws Exception {
		CaravanSpec spec = spec(CaravanType.ROYALE);
		List<double[]> boxes = spec.boxes();
		double bench = spec.seat(CaravanSpec.DRIVER).z();
		// looking at the body's side from its left, by the rear: the inside
		double zRear = CaravanCamp.hitZ(boxes, 4, 2, -1.5, -1, 0, 0, 6);
		assertFalse(Double.isNaN(zRear));
		assertFalse(CaravanCamp.benchClick(zRear, bench));
		// from the front, at the bench
		double zFront = CaravanCamp.hitZ(boxes, 0, 2.2, 6, 0, -0.1, -1, 6);
		assertTrue(CaravanCamp.benchClick(zFront, bench), "z " + zFront);
		assertTrue(Double.isNaN(CaravanCamp.hitZ(boxes, 10, 2, 0, 1, 0, 0, 6)), "looking away");
		assertFalse(CaravanCamp.benchClick(Double.NaN, bench));
	}

	@Test
	void farAndColours() {
		assertFalse(CaravanCamp.tooFar(30, 30));
		assertTrue(CaravanCamp.tooFar(40, 30));
		assertEquals(CaravanDyes.rgb(CaravanDyes.byId("red")), CaravanCamp.cloth("royale", CaravanDyes.byId("red")));
		assertEquals(CaravanCamp.cloth("druide"), CaravanCamp.cloth("druide", CaravanDyes.NONE));
		for (CaravanType t : CaravanType.ALL) {
			int c = CaravanCamp.cloth(t.id());
			assertTrue(c > 0 && c <= 0xFFFFFF, t.id());
		}
	}
}
