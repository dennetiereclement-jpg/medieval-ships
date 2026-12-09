package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.ShipPose;

/**
 * Beasts, passengers and villages (1.47.0, team B): the beasts' places behind the rear, the pace they are led at, the step
 * held with beasts tied, the seats (the players first, never the bench for a creature), who may ride, the click on the
 * rear door, the children picked to run beside the caravan and where they run.
 */
class CaravanCargoRulesTest {
	private static final double COW = 0.9, HORSE = 1.3964844, DOG = 0.6;

	// ------------------------------------------------------------------ places behind the rear

	@Test
	void oneBeastWalksRightBehindTheMiddleOfTheRear() {
		double[][] s = CaravanCargoRules.slots(-2.85, new double[] {COW}, 3.44);
		assertEquals(0, s[0][0], 1e-9);
		assertEquals(-2.85 - CaravanCargoRules.REAR_GAP - COW / 2, s[0][1], 1e-9);
	}

	@Test
	void fourCowsWalkSideBySideBehindTheRearWithoutTouching() {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanSpecs.get(t);
			double[] b = spec.bodyBounds();
			double[] w = {COW, COW, COW, COW};
			double[][] s = CaravanCargoRules.slots(b[2], w, b[3] - b[0]);
			double sum = 0;
			for (int i = 0; i < s.length; i++) {
				// behind the rear with its whole body, in one row
				assertTrue(s[i][1] + w[i] / 2 <= b[2] - CaravanCargoRules.REAR_GAP + 1e-9, t + " " + i);
				assertEquals(s[0][1], s[i][1], 1e-9, t + ": one row");
				sum += s[i][0];
				for (int j = i + 1; j < s.length; j++) {
					assertTrue(Math.abs(s[i][0] - s[j][0]) >= (w[i] + w[j]) / 2 + CaravanCargoRules.SIDE_GAP - 1e-9, t + " " + i + "/" + j);
				}
				// within the vanilla leash's elastic reach of the holder (6 blocks): never dragged at its place
				assertTrue(Math.hypot(s[i][0], s[i][1] - 1.3) < 5.6, t + " " + i + " " + Math.hypot(s[i][0], s[i][1]));
			}
			assertEquals(0, sum, 1e-9, t + ": centred");
		}
	}

	@Test
	void wideBeastsTakeTwoRows() {
		double[] w = {HORSE, HORSE, HORSE, HORSE};
		double[][] s = CaravanCargoRules.slots(-2.75, w, 3.22);
		assertEquals(s[0][1], s[1][1], 1e-9);
		assertEquals(s[2][1], s[3][1], 1e-9);
		assertTrue(s[2][1] < s[0][1] - HORSE, "the second row behind the first: " + s[2][1] + " / " + s[0][1]);
		assertTrue(Math.abs(s[0][0] - s[1][0]) >= HORSE + CaravanCargoRules.SIDE_GAP - 1e-9);
		// a single beast or an empty list
		assertEquals(0, CaravanCargoRules.slots(-2, new double[0], 3).length);
		assertEquals(1, CaravanCargoRules.slots(-2, new double[] {HORSE}, 3).length);
	}

	@Test
	void mixedBeastsKeepTheirOrderFromLeftToRight() {
		double[][] s = CaravanCargoRules.slots(-2.85, new double[] {DOG, COW, DOG}, 3.44);
		assertTrue(s[0][0] > s[1][0] && s[1][0] > s[2][0], "left (+x) to right");
		assertEquals(-2.85 - CaravanCargoRules.REAR_GAP - DOG / 2, s[0][1], 1e-9, "a small one nearer the rear");
	}

	// ------------------------------------------------------------------ the pace they are led at

	/** The steady speed of a land mob led at a navigation speed (blocks per tick). */
	private static double steady(double nav, double attribute) {
		double m = nav * attribute;
		return m * m / CaravanCargoRules.GROUND_KEEP;
	}

	@Test
	void theBeastsKeepUpWithTheTrotAndCatchUp() {
		double trot = CaravanSettings.DEFAULT_MEDIUM_SPEED, walk = CaravanSettings.DEFAULT_SLOW_SPEED;
		for (double attribute : new double[] {0.2, 0.23, 0.25, 0.3, 0.175}) {
			assertTrue(steady(CaravanCargoRules.navSpeed(trot, 0.5, attribute), attribute) >= trot, "keeps up at the trot: " + attribute);
			assertTrue(steady(CaravanCargoRules.navSpeed(walk, 0.5, attribute), attribute) >= walk, "keeps up at the walk: " + attribute);
			assertTrue(CaravanCargoRules.navSpeed(trot, 4, attribute) > CaravanCargoRules.navSpeed(trot, 0.5, attribute) || CaravanCargoRules.navSpeed(trot, 4,
					attribute) == 2.6, "faster when lagging: " + attribute);
		}
		// bounded: a calm walk at rest, never a sprint
		assertEquals(0.8, CaravanCargoRules.navSpeed(0, 0, 0.2), 1e-9);
		assertEquals(2.6, CaravanCargoRules.navSpeed(0.5, 30, 0.1), 1e-9);
		assertEquals(0.45, CaravanCargoRules.walkSpeed(0, 0, 0.5, 0.45, 0.9), 1e-9);
		assertTrue(CaravanCargoRules.walkSpeed(0.17, 1, 0.5, 0.45, 0.9) <= 0.9);
	}

	// ------------------------------------------------------------------ the step held with beasts tied

	@Test
	void theStepIsHeldAtTheTrotWithBeastsTied() {
		assertEquals(CaravanGears.MEDIUM, CaravanCargoRules.capTier(CaravanCargoRules.DEFAULT_TIER));
		assertEquals(CaravanGears.SLOW, CaravanCargoRules.capTier(0));
		assertEquals(CaravanGears.FAST, CaravanCargoRules.capTier(9));
		CaravanGears g = new CaravanGears();
		g.tick(false, false, true, false, 0); // walk
		g.tick(false, false, true, false, 0); // trot
		assertEquals(CaravanGears.MEDIUM, g.gear());
		assertFalse(g.cap(CaravanGears.MEDIUM));
		g.tick(false, false, true, false, 0.17); // a press for the gallop
		assertTrue(g.changed());
		assertTrue(g.cap(CaravanGears.MEDIUM), "over the trot");
		assertEquals(CaravanGears.MEDIUM, g.gear());
		assertFalse(g.changed(), "the press undone: no change, no reaction");
		// at the walk only
		assertTrue(g.cap(CaravanGears.SLOW));
		assertEquals(CaravanGears.SLOW, g.gear());
		assertTrue(g.changed(), "brought down like a press on Back");
		assertEquals(CaravanGears.MEDIUM, g.previous());
	}

	@Test
	void beastsTiedAtTheGallopBringItDownToTheTrot() {
		CaravanGears g = new CaravanGears();
		for (int i = 0; i < 3; i++) {
			g.tick(false, false, true, false, 0.1);
		}
		g.tick(false, false, false, false, 0.26); // galloping, no key
		assertEquals(CaravanGears.FAST, g.gear());
		assertTrue(g.cap(CaravanGears.MEDIUM));
		assertEquals(CaravanGears.MEDIUM, g.gear());
		assertTrue(g.changed());
		assertEquals(CaravanGears.FAST, g.previous());
		assertEquals(CaravanGears.Reaction.DOWN, CaravanGears.reaction(g.previous(), g.gear(), 0.26, 0.09, true));
		// backing up is left alone
		CaravanGears r = new CaravanGears();
		for (int i = 0; i < CaravanGears.HOLD_TICKS + 2; i++) {
			r.tick(false, true, false, i == 0, 0);
		}
		assertEquals(CaravanGears.REVERSE, r.gear());
		assertFalse(r.cap(CaravanGears.SLOW));
		assertEquals(CaravanGears.REVERSE, r.gear());
	}

	// ------------------------------------------------------------------ seats

	@Test
	void thePlayersComeFirstAndACreatureNeverTakesTheBench() {
		boolean[] none = new boolean[5];
		// free seats first, as before
		assertEquals(0, CaravanSeating.seatFor(true, new boolean[] {false, true, true, true, true}, new boolean[] {false, true, true, true, true}));
		assertEquals(3, CaravanSeating.seatFor(false, new boolean[] {true, true, true, false, true}, new boolean[] {false, true, true, false, true}));
		// full of players: full
		assertEquals(-1, CaravanSeating.seatFor(false, new boolean[] {true, true, true, true, true}, none));
		// full, a dog on seat 2: the player takes it (the dog steps down)
		assertEquals(2, CaravanSeating.seatFor(false, new boolean[] {true, true, true, true, true}, new boolean[] {false, false, true, false, true}));
		// the owner, the bench held by a friend, a cat inside: the cat's seat
		assertEquals(4, CaravanSeating.seatFor(true, new boolean[] {true, true, true, true, true}, new boolean[] {false, false, false, false, true}));
		// unchanged without creatures
		assertEquals(CaravanSeating.seatFor(false, new boolean[] {true, false, true, true, true}),
				CaravanSeating.seatFor(false, new boolean[] {true, false, true, true, true}, none));
		// a creature: the first free seat inside, never the bench
		assertEquals(1, CaravanSeating.seatForCreature(new boolean[] {false, false, false, false, false}));
		assertEquals(4, CaravanSeating.seatForCreature(new boolean[] {true, true, true, true, false}));
		assertEquals(-1, CaravanSeating.seatForCreature(new boolean[] {false, true, true, true, true}), "the bench free, the inside full");
	}

	@Test
	void whoMayRideInside() {
		// villagers, dogs, cats, foxes, parrots, chickens, rabbits, young ones
		assertTrue(CaravanCargoRules.mayRide(false, true, false, false, 0.6, 1.95), "a villager");
		assertTrue(CaravanCargoRules.mayRide(false, false, true, false, 0.6, 0.85), "a dog");
		assertTrue(CaravanCargoRules.mayRide(false, false, true, false, 0.6, 0.7), "a cat, a fox");
		assertTrue(CaravanCargoRules.mayRide(false, false, true, false, 0.5, 0.9), "a parrot");
		assertTrue(CaravanCargoRules.mayRide(false, false, true, false, 0.45, 0.7), "a calf");
		// never a monster, a big beast, a water creature, something that is no animal
		assertFalse(CaravanCargoRules.mayRide(true, false, false, false, 0.6, 1.95), "a zombie");
		assertFalse(CaravanCargoRules.mayRide(true, true, false, false, 0.6, 1.95), "hostile wins");
		assertFalse(CaravanCargoRules.mayRide(false, false, true, false, 0.9, 1.4), "a cow");
		assertFalse(CaravanCargoRules.mayRide(false, false, true, false, 0.9, 0.9), "a pig");
		assertFalse(CaravanCargoRules.mayRide(false, false, true, false, 1.4, 1.6), "a horse");
		assertFalse(CaravanCargoRules.mayRide(false, false, true, true, 0.75, 0.42), "an axolotl");
		assertFalse(CaravanCargoRules.mayRide(false, false, false, false, 0.35, 0.6), "an allay");
		assertEquals(-0.6, CaravanCargoRules.feetDrop(true), 1e-9);
		assertTrue(CaravanCargoRules.feetDrop(false) >= 0);
	}

	@Test
	void theLeashesGoBackToTheOwnerOnlyWhenHeIsThereAndStays() {
		assertTrue(CaravanCargoRules.backToOwner(true, true, false, false, 6, 10));
		assertFalse(CaravanCargoRules.backToOwner(false, true, false, false, 6, 10), "offline");
		assertFalse(CaravanCargoRules.backToOwner(true, false, false, false, 6, 10), "another world");
		assertFalse(CaravanCargoRules.backToOwner(true, true, true, false, 6, 10), "a spectator");
		assertFalse(CaravanCargoRules.backToOwner(true, true, false, true, 6, 10), "leaving the game");
		assertFalse(CaravanCargoRules.backToOwner(true, true, false, false, 11, 10), "too far: the leash would snap");
	}

	@Test
	void theCargoWordRoundTrips() {
		int p = CaravanCargoRules.pack(3, 2, 4);
		assertEquals(3, CaravanCargoRules.tied(p));
		assertEquals(2, CaravanCargoRules.tier(p));
		assertEquals(4, CaravanCargoRules.riders(p));
		assertEquals(0, CaravanCargoRules.pack(0, 0, 0));
		assertEquals(15, CaravanCargoRules.tied(CaravanCargoRules.pack(40, 9, 9)));
	}

	// ------------------------------------------------------------------ the rear door

	@Test
	void aClickOnTheRearIsAClickOnTheDoor() {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanSpecs.get(t);
			double[] b = spec.bodyBounds();
			ShipPose pose = new ShipPose(10, 64, -5, 37);
			List<CaravanHull.OBox> boxes = CaravanHull.boxes(spec, pose, 0, 0, true);
			// behind it, looking at the door
			double[] eye = pose.toWorld(0, 1.62, b[2] - 2.2), target = pose.toWorld(0, 1.3, b[2]);
			assertTrue(CaravanCargoRules.doorClick(boxes, b[2], eye[0], eye[1], eye[2], target[0] - eye[0], target[1] - eye[1], target[2] - eye[2], 5), t + ": door");
			// on its flank, looking at its middle
			double mid = (b[2] + b[5]) / 2;
			eye = pose.toWorld(b[3] + 2, 1.62, mid);
			target = pose.toWorld(b[3], 1.2, mid);
			assertFalse(CaravanCargoRules.doorClick(boxes, b[2], eye[0], eye[1], eye[2], target[0] - eye[0], target[1] - eye[1], target[2] - eye[2], 5), t + ": flank");
			// behind it, looking away
			eye = pose.toWorld(0, 1.62, b[2] - 2.2);
			target = pose.toWorld(0, 1.62, b[2] - 6);
			assertFalse(CaravanCargoRules.doorClick(boxes, b[2], eye[0], eye[1], eye[2], target[0] - eye[0], target[1] - eye[1], target[2] - eye[2], 5), t + ": away");
			// too far
			eye = pose.toWorld(0, 1.62, b[2] - 7);
			target = pose.toWorld(0, 1.3, b[2]);
			assertFalse(CaravanCargoRules.doorClick(boxes, b[2], eye[0], eye[1], eye[2], target[0] - eye[0], target[1] - eye[1], target[2] - eye[2], 5), t + ": far");
			// the spots behind the door are behind the body
			for (double[] s : CaravanCargoRules.doorSpots(b[2])) {
				assertTrue(s[1] < b[2] - 0.5, t + " spot " + s[1]);
			}
		}
	}

	// ------------------------------------------------------------------ villages

	@Test
	void theNearestChildrenOfTheVillageRunNeverOneAgainstTheBody() {
		double[] d = {3, 5, 2, 9, 20, 4, 0.2};
		boolean[] child = {true, true, false, true, true, true, true};
		boolean[] village = {true, true, true, true, true, false, true};
		boolean[] running = {false, true, false, false, false, false, false};
		// 0 (3 blocks) and 3 (9 blocks): 1 runs already, 2 is grown up, 4 too far, 5 out of the village, 6 against the body
		assertArrayEquals(new int[] {0, 3}, CaravanCargoRules.pickChildren(d, child, village, running, 0.5, 2));
		assertArrayEquals(new int[] {0}, CaravanCargoRules.pickChildren(d, child, village, running, 0.5, 1));
		assertArrayEquals(new int[0], CaravanCargoRules.pickChildren(d, child, village, running, 0.5, 0));
		assertArrayEquals(new int[0], CaravanCargoRules.pickChildren(new double[] {2}, new boolean[] {false}, new boolean[] {true}, new boolean[] {false}, 0.5, 2));
	}

	@Test
	void theChildrenRunBesideTheFlankNeverUnderTheWheels() {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanSpecs.get(t);
			double[] b = spec.bodyBounds();
			ShipPose pose = new ShipPose(0, 0, 0, 0);
			List<CaravanHull.OBox> boxes = CaravanHull.boxes(spec, pose, 0, 0, true);
			for (boolean left : new boolean[] {true, false}) {
				for (double speed : new double[] {0, 0.09, 0.17, 0.26, -0.06}) {
					double[] p = CaravanCargoRules.childTarget(b, left, speed);
					assertTrue(left ? p[0] >= b[3] + CaravanCargoRules.CHILD_CLEARANCE : p[0] <= b[0] - CaravanCargoRules.CHILD_CLEARANCE, t + " " + left);
					assertFalse(CaravanHull.overlaps(boxes, p[0], 0, p[1], 0.3 + 0.5, 1.0), t + " " + left + " " + speed + ": clear of the body and the horse");
				}
			}
		}
	}

	@Test
	void theDriverHasWordsForTheBeastsThePassengersAndTheVillages() {
		int n = 0;
		for (CaravanChatter.Situation s : new CaravanChatter.Situation[] {CaravanChatter.Situation.TIED, CaravanChatter.Situation.CAPPED,
				CaravanChatter.Situation.BOARDED, CaravanChatter.Situation.CHILDREN, CaravanChatter.Situation.GOLEM}) {
			n += s.phrases;
		}
		assertTrue(n >= 10, "" + n);
		assertFalse(CaravanChatter.Situation.TIED.needsDriver, "said on foot when tying");
		assertFalse(CaravanChatter.Situation.BOARDED.needsDriver);
		assertTrue(CaravanChatter.Situation.CHILDREN.urgent(), "the children come first");
		assertEquals(CaravanChatter.Situation.NAME, CaravanChatter.Situation.values()[CaravanChatter.Situation.values().length - 1]);
	}
}
