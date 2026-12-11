package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import java.util.Random;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCampProps.Kind;
import fr.medievalships.core.caravan.CaravanCampProps.Prop;

/** The furnished camp's pure rules (1.49.2, équipe B). */
class CaravanCampPropsTest {
	/** The fire's shifts tried (the server tries the blocks about its best place). */
	private static final double[] SHIFTS = {-1.3, 0, 1.3};

	/** Every caravan, both sides, several yaws, the fire about its place: the camp's furniture of each. */
	private interface Camp {
		void check(CaravanType t, CaravanSpec spec, CaravanCamp.Layout l, CaravanCampProps.Bed bed, List<Prop> props, String n) throws Exception;
	}

	/** Over the others: the rug under them, the washing line over them. */
	private static boolean overhead(Prop p) {
		return p.kind() == Kind.RUG || p.kind() == Kind.LINE;
	}

	private static void everyCamp(Camp camp) throws Exception {
		Random r = new Random(1492);
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanCampTest.spec(t);
			for (int side : new int[] {1, -1}) {
				CaravanCamp.Layout l = CaravanCamp.layout(spec.boxes(), spec.hitch(), spec.shaftLength(), side);
				for (double yaw : new double[] {0, 17, 44, 45, 46, 90, 133, 180, -101, -46}) {
					double bx = 100 + r.nextDouble(), by = 64 + (r.nextBoolean() ? 0 : r.nextDouble() * 0.6), bz = -50 + r.nextDouble();
					int[] b = CaravanCampProps.chooseBed(spec, l, t.id(), bx, by, bz, yaw);
					String n = t.id() + " side " + side + " yaw " + yaw;
					assertNotNull(b, n + ": a cot fits");
					CaravanCampProps.Bed bed = CaravanCampProps.bed(bx, by, bz, yaw, b[0], b[1]);
					for (double fx : SHIFTS) {
						for (double fz : SHIFTS) {
							List<Prop> props = CaravanCampProps.props(spec, l, t.id(), bed, true, l.fireX() + fx, 0, l.fireZ() + fz, 0);
							camp.check(t, spec, l, bed, props, n + " fire " + fx + "," + fz);
						}
					}
					camp.check(t, spec, l, bed, CaravanCampProps.props(spec, l, t.id(), bed, false, 0, 0, 0, 0), n + " no fire");
				}
			}
		}
	}

	@Test
	void nothingStandsOnAnother() throws Exception {
		everyCamp((t, spec, l, bed, props, n) -> {
			for (int i = 0; i < props.size(); i++) {
				Prop a = props.get(i);
				if (overhead(a)) {
					continue;
				}
				for (int k = i + 1; k < props.size(); k++) {
					Prop b = props.get(k);
					if (!overhead(b)) {
						assertFalse(a.overlaps(b, 0.01), n + ": " + a.kind() + " on " + b.kind());
					}
				}
			}
		});
	}

	@Test
	void theDoorTheShaftsAndTheHorseStayFree() throws Exception {
		everyCamp((t, spec, l, bed, props, n) -> {
			double[] harness = CaravanMotion.horseLocal(spec, 0);
			double[] clear = CaravanCamp.clearPoint(l, harness, 0);
			double[] via = CaravanCamp.waypoint(l);
			// behind the body: its door and the way to it
			Prop door = new Prop(Kind.RUG, 0, 0, l.zMin() - 1.0, 0, l.halfWidth() + 0.3, 1.0, 0, 0, 0, -1, false);
			for (Prop p : props) {
				String k = n + ": " + p.kind();
				if (p.kind() == Kind.RUG || p.kind() == Kind.LINE) {
					continue;
				}
				assertFalse(p.overlaps(door, 0), k + " before the door");
				for (double[] c : p.corners(0)) {
					if (p.kind() != Kind.POT && p.kind() != Kind.CAULDRON && p.kind() != Kind.SPIT) {
						assertFalse(l.inBody(c[0], c[1], 0.02), k + " in the body");
					}
					assertFalse(l.inShafts(c[0], c[1], 0.1), k + " in the shafts");
				}
				assertFalse(p.covers(l.stakeX(), l.stakeZ(), 0.3), k + " on the stake");
				assertFalse(p.solid() && p.covers(clear[0], clear[1], 0.6), k + " on the horse's way out of the shafts");
			}
			// the horse's ways: out of the shafts, back by the waypoint, to its hay and its trough
			assertTrue(CaravanCampProps.wayClear(props, harness[0], harness[1], clear[0], clear[1], 0.45), n + ": out of the shafts");
			assertTrue(CaravanCampProps.wayClear(props, via[0], via[1], clear[0], clear[1], 0.45), n + ": back to the shafts");
			assertTrue(CaravanCampProps.wayClear(props, l.stakeX(), l.stakeZ(), via[0], via[1], 0.45), n + ": to the waypoint");
			for (double[] spot : new double[][] {CaravanCampProps.eatSpot(l), CaravanCampProps.drinkSpot(l)}) {
				assertTrue(Math.hypot(spot[0] - l.stakeX(), spot[1] - l.stakeZ()) <= CaravanCamp.LEAD - 0.3, n + ": its meal within its lead");
				assertTrue(CaravanCamp.wayClear(l, clear[0], clear[1], spot[0], spot[1]), n + ": to its meal, clear of the body");
				assertTrue(CaravanCampProps.wayClear(props, clear[0], clear[1], spot[0], spot[1], 0.3), n + ": to its meal, clear of the furniture");
				assertTrue(CaravanCampProps.wayClear(props, via[0], via[1], spot[0], spot[1], 0.3), n + ": from its meal to the waypoint");
				// its body there (not its head, over the hay or the trough) on no piece
				Prop horse = new Prop(Kind.RUG, spot[0], 0, spot[1], spot[2], 0.45, 0.8, 0, 0, 0, -1, false);
				double[] c = horse.body(0, -0.25);
				horse = new Prop(Kind.RUG, c[0], 0, c[1], spot[2], 0.45, 0.8, 0, 0, 0, -1, false);
				for (Prop p : props) {
					assertFalse(p.solid() && p.overlaps(horse, 0), n + ": the horse at its meal on " + p.kind());
				}
			}
			// whoever gets off finds a way down: each seat, a spot out of the furniture
			for (int seat = 0; seat < CaravanSpec.SEATS; seat++) {
				boolean free = false;
				for (double[] sp : CaravanSeating.dismountSpots(spec, seat)) {
					free |= !CaravanCampProps.inTheWay(props, sp[0], sp[1], 0.35);
				}
				assertTrue(free, n + ": seat " + seat + " gets off");
			}
		});
	}

	@Test
	void eachPieceInItsPlace() throws Exception {
		everyCamp((t, spec, l, bed, props, n) -> {
			int s = l.side();
			assertNotNull(CaravanCampProps.find(props, Kind.COT), n);
			assertNotNull(CaravanCampProps.find(props, Kind.HAY), n);
			assertNotNull(CaravanCampProps.find(props, Kind.TROUGH), n);
			assertNotNull(CaravanCampProps.find(props, Kind.BARREL_STORE), n);
			assertNotNull(CaravanCampProps.find(props, Kind.BARREL_WATER), n);
			assertTrue(CaravanCampProps.find(props, Kind.BARREL_ALE) != null || CaravanCampProps.find(props, Kind.RUM_BARRELS) != null, n);
			for (Prop p : props) {
				String k = n + ": " + p.kind();
				if (p.kind() == Kind.HAY || p.kind() == Kind.TROUGH) {
					assertTrue(p.x() * s < 0, k + " on the horse's side");
					continue;
				}
				assertTrue(p.x() * s > l.halfWidth(), k + " on the awning's side");
				if (!p.fire()) {
					// under the awning, or just out of it at its corners
					assertTrue(l.underAwning(p.x(), p.z(), 1.6), k + " by the awning");
				} else if (p.kind() != Kind.POT && p.kind() != Kind.CAULDRON && p.kind() != Kind.SPIT) {
					assertFalse(l.underAwning(p.x(), p.z(), -0.2), k + " about the fire, not under the awning");
				}
			}
			// the cot: in its zone, out of the wheels, its head block where the sleeper lies, its top a bed's
			Prop cot = CaravanCampProps.find(props, Kind.COT);
			double[] zone = CaravanCampProps.bedZone(spec, l);
			double[] wider = {zone[0], zone[1] + 0.6, zone[2] - 0.1, zone[3] + 0.3}; // a cot turned across may stick out a little
			assertTrue(CaravanCampProps.outside(bed, wider, l) <= 0.3 + 1e-9, n + ": the cot in its zone");
			assertEquals(Math.max(0.2, bed.top() + 0.12), cot.height(), 1e-9, n);
			// the seats in their order, each reachable to sit on
			List<Prop> seats = CaravanCampProps.seats(props);
			assertTrue(seats.size() >= 2 && seats.size() <= CaravanCampProps.MAX_SEATS, n + ": " + seats.size() + " seats");
			for (int i = 0; i < seats.size(); i++) {
				assertEquals(i, seats.get(i).seat(), n + ": seats numbered in order");
				double[] at = CaravanCampProps.sitting(seats.get(i), s);
				assertFalse(l.inBody(at[0], at[2], 0.1), n + ": seat " + i + " out of the body");
			}
		});
	}

	@Test
	void theFurnitureWithoutAFireOrACot() throws Exception {
		CaravanSpec spec = CaravanCampTest.spec(CaravanType.ALL.get(0));
		CaravanCamp.Layout l = CaravanCamp.layout(spec.boxes(), spec.hitch(), spec.shaftLength(), 1);
		List<Prop> bare = CaravanCampProps.props(spec, l, CaravanType.ALL.get(0).id(), null, false, 0, 0, 0, 0);
		for (Prop p : bare) {
			assertFalse(p.fire(), "no fire, no piece about it");
			assertFalse(p.kind() == Kind.COT, "no cot");
		}
		assertEquals(2, CaravanCampProps.seats(bare).size(), "the two stools");
		List<Prop> fire = CaravanCampProps.props(spec, l, CaravanType.ALL.get(0).id(), null, true, l.fireX(), 0, l.fireZ(), 0);
		assertTrue(fire.size() > bare.size(), "the fire's pieces");
		assertEquals(4, CaravanCampProps.seats(fire).size(), "two logs about the fire");
		// the themes
		assertNotNull(CaravanCampProps.find(props("corsaire"), Kind.RUM_BARRELS));
		assertNotNull(CaravanCampProps.find(props("corsaire"), Kind.SPIT));
		assertNotNull(CaravanCampProps.find(props("arcanique"), Kind.CAULDRON));
		assertNotNull(CaravanCampProps.find(props("archimage"), Kind.LECTERN));
		assertNotNull(CaravanCampProps.find(props("ingenieur"), Kind.WORKBENCH));
		assertNotNull(CaravanCampProps.find(props("ingenieur"), Kind.OIL_BARREL));
		assertNotNull(CaravanCampProps.find(props("industrielle"), Kind.ANVIL));
		assertNotNull(CaravanCampProps.find(props("chasseur_dragons"), Kind.TROPHY));
		assertNotNull(CaravanCampProps.find(props("ruines"), Kind.COBWEB));
		assertEquals(CaravanCampProps.ROYAL, CaravanCampProps.find(props("royale"), Kind.COT).variant());
		assertEquals(CaravanCampProps.MOSS, CaravanCampProps.find(props("druide"), Kind.RUG).variant());
	}

	private static List<Prop> props(String id) throws Exception {
		CaravanType t = CaravanType.byId(id);
		assertNotNull(t, id);
		CaravanSpec spec = CaravanCampTest.spec(t);
		CaravanCamp.Layout l = CaravanCamp.layout(spec.boxes(), spec.hitch(), spec.shaftLength(), 1);
		int[] b = CaravanCampProps.chooseBed(spec, l, id, 0.5, 64, 0.5, 0);
		return CaravanCampProps.props(spec, l, id, CaravanCampProps.bed(0.5, 64, 0.5, 0, b[0], b[1]), true, l.fireX(), 0, l.fireZ(), 0);
	}

	@Test
	void theCotOnTheGrid() {
		// the sleeper lies at its head block's centre, along a cardinal direction: the cot turned and set there
		for (double yaw : new double[] {0, 30, 44.9, 45.1, 90, 170, -120}) {
			CaravanCampProps.Bed b = CaravanCampProps.bed(10.3, 64.0, -3.7, yaw, 2, -1);
			double r = Math.toRadians(b.yaw());
			double[] head = {b.x() - Math.sin(r) * CaravanCampProps.COT_HEAD, b.z() + Math.cos(r) * CaravanCampProps.COT_HEAD};
			double[] w = new ShipPose(10.3, 64.0, -3.7, yaw).toWorld(head[0], 0, head[1]);
			assertEquals(Math.floor(10.3) + 2 + 0.5, w[0], 1e-9, "yaw " + yaw);
			assertEquals(Math.floor(-3.7) - 1 + 0.5, w[2], 1e-9, "yaw " + yaw);
			double world = ShipPose.wrapDegrees(yaw + b.yaw());
			assertEquals(0, Math.abs(world) % 90, 1e-9, "yaw " + yaw + ": along a cardinal direction");
			assertEquals(CaravanCampProps.MATTRESS, b.top(), 1e-9, "on flat ground, a bed's height");
		}
		// raised ground: the head block one up, the mattress over its floor
		CaravanCampProps.Bed b = CaravanCampProps.bed(0.5, 64.7, 0.5, 0, 0, 2);
		assertEquals(1, b.dy());
		assertEquals(65 + CaravanCampProps.MATTRESS - 64.7, b.top(), 1e-9);
	}

	@Test
	void solidAndClicked() throws Exception {
		List<Prop> props = props("royale");
		ShipPose pose = new ShipPose(100.5, 64, 20.5, 33);
		List<CaravanHull.OBox> boxes = CaravanCampProps.solidBoxes(props, pose);
		int solid = 0;
		for (Prop p : props) {
			solid += p.solid() ? 1 : 0;
		}
		assertEquals(solid, boxes.size());
		assertTrue(CaravanCampProps.find(props, Kind.COT).solid() && CaravanCampProps.find(props, Kind.BARREL_STORE).solid(), "the cot and the barrels");
		assertFalse(CaravanCampProps.find(props, Kind.STOOL).solid(), "a stool sat on, not walked against");
		// a look at the store barrel's middle picks it; one at the table (a click does nothing with it) does not
		Prop barrel = CaravanCampProps.find(props, Kind.BARREL_STORE);
		double[] hit = new double[1];
		int i = CaravanCampProps.pick(props, barrel.x(), 3.0, barrel.z(), 0, -1, 0, CaravanCampProps.REACH, hit);
		assertEquals(props.indexOf(barrel), i);
		assertTrue(hit[0] > 1.5 && hit[0] < 3.0, "distance " + hit[0]);
		Prop table = CaravanCampProps.find(props, Kind.TABLE);
		int j = CaravanCampProps.pick(props, table.x(), 2.0, table.z(), 0, -1, 0, CaravanCampProps.REACH, hit);
		assertTrue(j < 0 || props.get(j).kind() != Kind.TABLE);
		// out of reach
		assertEquals(-1, CaravanCampProps.pick(props, barrel.x() + 9 * Math.signum(barrel.x()), 0.4, barrel.z(), -1 * Math.signum(barrel.x()), 0, 0,
				CaravanCampProps.REACH, hit));
		// the body hides what is behind it
		List<double[]> body = List.of(new double[] {-1, 0, -2, 1, 2.5, 2});
		assertEquals(1.0, CaravanCampProps.hitBody(body, -2, 1, 0, 1, 0, 0, 5), 1e-9);
		assertEquals(5, CaravanCampProps.hitBody(body, -2, 3, 0, 1, 0, 0, 5), 1e-9);
	}

	@Test
	void outOneByOneBackAtTheFold() {
		int n = 14;
		double last = -1;
		for (int order = 0; order < n; order++) {
			double first = -1;
			for (int e = 0; e < CaravanCamp.PITCH_TICKS + 20; e++) {
				double v = CaravanCampProps.shown(order, n, CaravanCamp.PITCHING, e);
				if (v > 0 && first < 0) {
					first = e;
				}
			}
			assertTrue(first > last, "piece " + order + " after the one before");
			last = first;
			assertEquals(1, CaravanCampProps.shown(order, n, CaravanCamp.PITCHING, CaravanCamp.PITCH_TICKS), 1e-9, "out by the end of the pitching");
			assertEquals(1, CaravanCampProps.shown(order, n, CaravanCamp.UP, 0), 1e-9);
			assertEquals(1, CaravanCampProps.shown(order, n, CaravanCamp.FOLDING, 0), 1e-9, "still out as the folding begins");
			assertEquals(0, CaravanCampProps.shown(order, n, CaravanCamp.FOLDING, CaravanCamp.FOLD_AWNING_TICKS), 1e-9, "away before the awning is rolled");
			assertEquals(0, CaravanCampProps.shown(order, n, CaravanCamp.NONE, 0), 1e-9);
		}
	}

	@Test
	void placesPacked() {
		int places = 0;
		places = CaravanCampProps.withPlace(places, 1, CaravanCampProps.ON_COT);
		places = CaravanCampProps.withPlace(places, 3, CaravanCampProps.FIRST_SEAT + 5);
		places = CaravanCampProps.withPlace(places, 4, CaravanCampProps.FIRST_SEAT);
		assertEquals(CaravanCampProps.ON_COT, CaravanCampProps.place(places, 1));
		assertEquals(0, CaravanCampProps.place(places, 2));
		assertEquals(CaravanCampProps.FIRST_SEAT + 5, CaravanCampProps.place(places, 3));
		assertEquals(CaravanCampProps.FIRST_SEAT, CaravanCampProps.place(places, 4));
		assertEquals(0, CaravanCampProps.place(places, 0), "the bench is never a camp's place");
		assertEquals(places, CaravanCampProps.withPlace(places, 0, 3));
		places = CaravanCampProps.withPlace(places, 3, 0);
		assertEquals(0, CaravanCampProps.place(places, 3));
		// at the end of the horse's number, which keeps its own
		CaravanCamp.Horse h = new CaravanCamp.Horse(-4.31, 0.62, 6.97, -123.4f, CaravanCamp.DRINK, true);
		long packed = CaravanCampProps.withPlaces(h.pack(), places);
		assertEquals(places, CaravanCampProps.places(packed));
		CaravanCamp.Horse u = CaravanCamp.Horse.unpack(packed);
		assertEquals(h.x(), u.x(), 1 / 32.0);
		assertEquals(h.z(), u.z(), 1 / 32.0);
		assertEquals(h.yaw(), u.yaw(), 0.71);
		assertEquals(CaravanCamp.DRINK, u.activity());
		assertTrue(u.out());
		assertEquals(0, CaravanCampProps.places(CaravanCamp.Horse.IN.pack()));
	}

	@Test
	void stateKeepsItsFurniture() {
		CaravanCamp.State s = new CaravanCamp.State(CaravanCamp.UP, -1, false, true, 5, -2, -9, 3, 1234567L).withFurniture(true, true, -3, 6);
		CaravanCamp.State u = CaravanCamp.State.unpack(s.pack());
		assertEquals(s, u);
		assertTrue(u.furnished() && u.bed());
		assertEquals(-3, u.bedDx());
		assertEquals(6, u.bedDz());
		CaravanCamp.State plain = s.withFurniture(true, false, -3, 6);
		assertFalse(plain.bed());
		assertEquals(0, plain.bedDx());
		CaravanCamp.State none = s.withFurniture(false, true, 1, 1);
		assertFalse(none.furnished() || none.bed());
		// the other changes keep it
		assertTrue(s.withPhase(CaravanCamp.FOLDING, 99).furnished() && s.withFire(false, 0, 0, 0).bed() && s.withCocher(true).bedDz() == 6);
	}


	private static final CaravanCamp.Ground MEADOW = new CaravanCamp.Ground() {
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

	/** The server's straight way at the camp (CaravanBivouac#mealWay). */
	private static boolean way(CaravanCamp.Layout l, List<Prop> props, double[] hitched, double x0, double z0, double x1, double z1) {
		return CaravanCamp.wayClear(l, x0, z0, x1, z1) && CaravanCampProps.wayClear(props, x0, z0, x1, z1, 0.3)
				&& CaravanCamp.hitchWayClear(hitched, x0, z0, x1, z1);
	}

	/**
	 * The free horse as the server leads it (CaravanBivouac#free, #meal1492), tick by tick from the end of its shafts, its
	 * hay asked for every 45 s as the gametest does: {nearest to where it is hitched, mean and worst ticks to its hay,
	 * ticks to its first meal (grazing or drinking)}.
	 */
	private static double[] freeHorse(CaravanCamp.Layout l, List<Prop> props, double[] hitched, double[] exit, double exitYaw, Random r, int ticks) {
		double x = exit[0], z = exit[1], yaw = exitYaw, nearest = 99;
		CaravanCamp.Target target = null;
		int stay = 10, testMeal = 0, mealNext = 0, firstMeal = -1;
		boolean arrived = false, asked = false;
		long askedAt = 0, sum = 0, n = 0, worst = 0;
		for (int t = 0; t < ticks; t++) {
			if (t % 900 == 450) {
				testMeal = 1;
				target = null;
				stay = 0;
				askedAt = t;
			}
			if (target == null) {
				if (stay > 0) {
					stay--;
					continue;
				}
				int want = testMeal != 0 ? testMeal : mealNext;
				mealNext = 0;
				if (want == 0) {
					double rr = r.nextDouble();
					want = rr < 0.4 ? 1 : rr < 0.62 ? 2 : 0;
				}
				if (want != 0) {
					double[] spot = want == 1 ? CaravanCampProps.eatSpot(l) : CaravanCampProps.drinkSpot(l);
					double[] via = CaravanCamp.waypoint(l);
					if (way(l, props, hitched, x, z, spot[0], spot[1])) {
						asked = testMeal != 0;
						testMeal = 0;
						target = new CaravanCamp.Target(spot[0], spot[1], want == 1 ? CaravanCamp.GRAZE : CaravanCamp.DRINK, spot[2]);
					} else if (Math.hypot(x - via[0], z - via[1]) > 0.3 && way(l, props, hitched, x, z, via[0], via[1])
							&& way(l, props, hitched, via[0], via[1], spot[0], spot[1])) {
						mealNext = testMeal != 0 ? 0 : want;
						target = new CaravanCamp.Target(via[0], via[1], CaravanCamp.IDLE, Double.NaN);
					}
				}
				if (target == null) {
					target = CaravanCamp.pick(l, MEADOW, r, x, z, l.fireX(), l.fireZ(), props, hitched);
				}
				arrived = false;
				if (target == null) {
					stay = 60;
					continue;
				}
			}
			if (!arrived) {
				double[] w = CaravanCamp.walk(x, z, yaw, target.x(), target.z(), CaravanCamp.WALK_SPEED);
				x = w[0];
				z = w[1];
				yaw = w[2];
				nearest = Math.min(nearest, Math.hypot(x - hitched[0], z - hitched[1]));
				if (w[3] == 0 && Math.hypot(x - target.x(), z - target.z()) < 1e-6) {
					arrived = true;
					if (asked) {
						asked = false;
						sum += t - askedAt;
						n++;
						worst = Math.max(worst, t - askedAt);
					}
					if (firstMeal < 0 && target.activity() != CaravanCamp.IDLE) {
						firstMeal = t;
					}
					stay = target.activity() == CaravanCamp.GRAZE ? 140 + r.nextInt(200) : target.activity() == CaravanCamp.DRINK ? 70 + r.nextInt(60)
							: 60 + r.nextInt(100);
					if (testMeal != 0 || mealNext != 0) {
						stay = Math.min(stay, 10);
					}
				}
				continue;
			}
			if (--stay <= 0) {
				target = null;
				stay = 20 + r.nextInt(60);
			}
		}
		return new double[] {nearest, n == 0 ? 99999 : sum / (double) n, n == 0 ? 99999 : worst, firstMeal < 0 ? 99999 : firstMeal};
	}

	/**
	 * The free horse never comes back by its shafts: its places clear of them, its ways more than 2 blocks from where it is
	 * hitched (with its hay, its trough and the furniture about, its harness straight or turned); it finds a place from its
	 * stake, goes to its hay when asked, has a first meal soon.
	 */
	@Test
	void theHorseKeepsClearOfItsShafts() throws Exception {
		Random r = new Random(1492);
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanCampTest.spec(t);
			for (int side : new int[] {1, -1}) {
				CaravanCamp.Layout l = CaravanCamp.layout(spec.boxes(), spec.hitch(), spec.shaftLength(), side);
				int[] b = CaravanCampProps.chooseBed(spec, l, t.id(), 100.3, 64, -50.2, 0);
				CaravanCampProps.Bed bed = b == null ? null : CaravanCampProps.bed(100.3, 64, -50.2, 0, b[0], b[1]);
				List<Prop> props = CaravanCampProps.props(spec, l, t.id(), bed, true, l.fireX(), 0, l.fireZ(), 0);
				String n = t.id() + " side " + side;
				double[] straight = CaravanMotion.horseLocal(spec, 0);
				for (double[] spot : new double[][] {CaravanCampProps.eatSpot(l), CaravanCampProps.drinkSpot(l)}) {
					assertTrue(CaravanCamp.fromShafts(l, straight, spot[0], spot[1]) >= CaravanCamp.SHAFTS_ROOM, n + ": its hay and its trough clear of the shafts");
					assertFalse(CaravanCampProps.inTheWay(props, spot[0], spot[1], 0.3), n + ": nothing where it eats or drinks");
				}
				double[] exit0 = CaravanCamp.clearPoint(l, straight, 0);
				assertTrue(Math.hypot(exit0[0] - straight[0], exit0[1] - straight[1]) > 2.4, n + ": out of its shafts, already away from where it is hitched");
				int none = 0;
				for (int i = 0; i < 200; i++) {
					none += CaravanCamp.pick(l, MEADOW, r, l.stakeX(), l.stakeZ(), l.fireX(), l.fireZ(), props, straight) == null ? 1 : 0;
				}
				assertTrue(none <= 12, n + ": from its stake it finds a place (" + none + " times not in 200)");
				for (double art : new double[] {0, 15, -15}) {
					double[] hitched = CaravanMotion.horseLocal(spec, art);
					double[] exit = CaravanCamp.clearPoint(l, hitched, art);
					for (int rep = 0; rep < 3; rep++) {
						double[] res = freeHorse(l, props, hitched, exit, art, r, 9000);
						String k = n + " art " + art;
						assertTrue(res[0] > 2.1, k + ": never back by its shafts (" + res[0] + " from where it is hitched)");
						assertTrue(res[1] < 120 && res[2] < 450, k + ": to its hay when asked (" + res[1] + " ticks on average, " + res[2] + " at worst)");
						assertTrue(res[3] < 700, k + ": a first meal soon (" + res[3] + " ticks)");
					}
				}
			}
		}
	}
}
