package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.ShipPose;

/** Caring for the horse (1.46.0, team A): meals and the spurs, cooldowns, the calming stroke, its name, where a click lands. */
class HorseCareTest {
	private static final int BURST = CaravanSpurs.ticks(2.5), RECHARGE = CaravanSpurs.ticks(6);

	/** Spends {@code n} spurs at the gallop. */
	private static void spend(CaravanSpurs s, int n) {
		for (int i = 0; i < n; i++) {
			assertEquals(CaravanSpurs.Event.SPUR, s.tick(true, true, BURST, RECHARGE));
			for (int k = 0; k < CaravanSpurs.GAP_TICKS; k++) {
				s.tick(false, true, BURST, RECHARGE);
			}
		}
	}

	@Test
	void whatItEats() {
		assertSame(HorseCare.Food.CARROT, HorseCare.Food.of("minecraft:carrot"));
		assertSame(HorseCare.Food.APPLE, HorseCare.Food.of("apple"));
		assertSame(HorseCare.Food.HAY, HorseCare.Food.of("minecraft:hay_block"));
		assertSame(HorseCare.Food.GOLDEN_CARROT, HorseCare.Food.of("minecraft:golden_carrot"));
		assertNull(HorseCare.Food.of("minecraft:bread"));
		assertNull(HorseCare.Food.of("minecraft:name_tag"));
		assertNull(HorseCare.Food.of(null));
		assertEquals(7, HorseCare.Food.values().length);
		for (HorseCare.Food f : HorseCare.Food.values()) {
			assertSame(f, HorseCare.Food.byOrdinal(f.ordinal()));
			assertTrue(f.bond > 0);
		}
		assertNull(HorseCare.Food.byOrdinal(-1));
		assertNull(HorseCare.Food.byOrdinal(99));
	}

	@Test
	void aSimpleMealBringsOneSpurBack() {
		for (HorseCare.Food f : List.of(HorseCare.Food.CARROT, HorseCare.Food.APPLE, HorseCare.Food.SUGAR, HorseCare.Food.WHEAT)) {
			CaravanSpurs s = new CaravanSpurs();
			spend(s, 3);
			assertEquals(1, s.available());
			assertEquals(1, HorseCare.feed(s, f), f.name());
			assertEquals(2, s.available());
			assertEquals(0, s.bonus());
		}
		CaravanSpurs full = new CaravanSpurs();
		assertEquals(0, HorseCare.feed(full, HorseCare.Food.CARROT), "never above those there are");
		assertEquals(CaravanSpurs.DEFAULT_SPURS, full.available());
	}

	@Test
	void drainTakesReadySpursAwayAtOnce() {
		CaravanSpurs s = new CaravanSpurs();
		assertEquals(3, s.drain(3));
		assertEquals(1, s.available());
		assertEquals(1, s.drain(5), "never below none");
		assertEquals(0, s.available());
		assertEquals(0, s.drain(-2));
		assertFalse(s.boosting(), "no burst");
		assertEquals(1, HorseCare.feed(s, HorseCare.Food.CARROT));
		assertEquals(1, s.available());
	}

	@Test
	void hayBringsThemAllBack() {
		CaravanSpurs s = new CaravanSpurs();
		spend(s, 4);
		assertEquals(0, s.available());
		assertEquals(4, HorseCare.feed(s, HorseCare.Food.HAY));
		assertEquals(4, s.available());
		assertEquals(0, s.charge(), 1e-9);
	}

	@Test
	void aGoldenCarrotAddsABonusSpurSpentFirstUntilUsed() {
		CaravanSpurs s = new CaravanSpurs();
		spend(s, 2);
		assertEquals(3, HorseCare.feed(s, HorseCare.Food.GOLDEN_CARROT), "two back and the bonus one");
		assertEquals(4, s.available());
		assertEquals(1, s.bonus());
		assertEquals(1, CaravanSpurs.packedBonus(s.packed()));
		assertEquals(4, CaravanSpurs.packedAvailable(s.packed()));
		// another golden meal does not stack the bonus
		HorseCare.feed(s, HorseCare.Food.GOLDEN_APPLE);
		assertEquals(1, s.bonus());
		// it stays until used, whatever the time
		for (int i = 0; i < 2000; i++) {
			s.tick(false, true, BURST, RECHARGE);
		}
		assertEquals(1, s.bonus());
		// the next touch spends it, not one of the four
		assertEquals(CaravanSpurs.Event.SPUR, s.tick(true, true, BURST, RECHARGE));
		assertEquals(0, s.bonus());
		assertEquals(4, s.available());
		assertTrue(s.boosting());
		assertEquals(0, CaravanSpurs.packedBonus(s.packed()));
		assertEquals(s.packed(), CaravanSpurs.pack(s.available(), s.max()), "without a bonus the packing is the old one");
	}

	@Test
	void noSpursNoBonus() {
		CaravanSpurs s = new CaravanSpurs();
		s.configure(0);
		HorseCare.feed(s, HorseCare.Food.GOLDEN_CARROT);
		assertEquals(0, s.bonus());
		assertEquals(0, s.available());
	}

	@Test
	void theBondAddsSpursAndTheyComeBackFaster() {
		CaravanSpurs s = new CaravanSpurs();
		s.configure(4, HorseBond.spurBonus(3, 1));
		assertEquals(5, s.max());
		assertEquals(5, s.available(), "the new one comes ready");
		s.configure(4, 0);
		assertEquals(4, s.max());
		assertEquals(4, s.available());
		s.configure(0, 1);
		assertEquals(0, s.max(), "no spurs on the server: the bond adds none");
		s.configure(CaravanSpurs.MAX_SPURS, 9);
		assertEquals(CaravanSpurs.MAX_SPURS + CaravanSpurs.MAX_EXTRA, s.max());
		assertTrue(s.max() <= 15, "fits in the packing");
		s.configure(99);
		assertEquals(CaravanSpurs.MAX_SPURS, s.max());
		// 4 hearts: the recharge is 20 % shorter
		int faster = CaravanSpurs.ticks(6 * HorseBond.rechargeFactor(4, 0.2));
		CaravanSpurs a = new CaravanSpurs(), b = new CaravanSpurs();
		spend(a, 1);
		spend(b, 1);
		int ta = 0, tb = 0;
		while (a.available() < 4 && ta < 1000) {
			a.tick(false, true, BURST, RECHARGE);
			ta++;
		}
		while (b.available() < 4 && tb < 1000) {
			b.tick(false, true, BURST, faster);
			tb++;
		}
		assertTrue(tb < ta, tb + " < " + ta);
		assertEquals(0.8, (double) (tb - BURST + CaravanSpurs.GAP_TICKS) / (ta - BURST + CaravanSpurs.GAP_TICKS), 0.05);
	}

	@Test
	void aStrokeRightAfterARefusalCalmsIt() {
		assertTrue(HorseCare.calms(100, 100));
		assertTrue(HorseCare.calms(100 + HorseCare.CALM_TICKS, 100));
		assertFalse(HorseCare.calms(101 + HorseCare.CALM_TICKS, 100));
		assertFalse(HorseCare.calms(100, -1), "no refusal");
		assertFalse(HorseCare.calms(50, 100));
		CaravanSpurs calm = new CaravanSpurs(), plain = new CaravanSpurs();
		for (CaravanSpurs s : List.of(calm, plain)) {
			spend(s, 4);
			assertEquals(CaravanSpurs.Event.REFUSE, s.tick(true, true, BURST, RECHARGE));
		}
		calm.hasten();
		assertTrue(calm.hastened());
		int tc = 0, tp = 0;
		while (calm.available() < 1 && tc < 1000) {
			calm.tick(false, true, BURST, RECHARGE);
			tc++;
		}
		while (plain.available() < 1 && tp < 1000) {
			plain.tick(false, true, BURST, RECHARGE);
			tp++;
		}
		assertTrue(tc < tp, tc + " < " + tp);
		assertFalse(calm.hastened(), "only the next one");
		// a stroke with every spur there does nothing
		CaravanSpurs full = new CaravanSpurs();
		full.hasten();
		assertFalse(full.hastened());
	}

	@Test
	void cooldowns() {
		int c = HorseCare.ticks(HorseCare.DEFAULT_MEAL_COOLDOWN);
		assertEquals(300, c);
		assertTrue(HorseCare.ready(0, Long.MIN_VALUE, c), "never fed");
		assertFalse(HorseCare.ready(100, 0, c));
		assertEquals(200, HorseCare.left(100, 0, c));
		assertTrue(HorseCare.ready(300, 0, c));
		assertEquals(0, HorseCare.left(300, 0, c));
		assertTrue(HorseCare.ready(10, 500, c), "the clock went back (another world): ready");
		assertEquals(1, HorseCare.ticks(0));
	}

	@Test
	void names() {
		assertEquals("Tonnerre", HorseCare.cleanName("  Tonnerre "));
		assertEquals("Belle de Mai", HorseCare.cleanName("Belle   de\tMai"));
		assertEquals("Rouge", HorseCare.cleanName("§cRouge§r"));
		assertEquals("", HorseCare.cleanName(null));
		assertEquals("", HorseCare.cleanName("   "));
		assertEquals(HorseCare.NAME_MAX, HorseCare.cleanName("x".repeat(80)).length());
		assertTrue(HorseCare.clears("-"));
		assertTrue(HorseCare.clears(" Aucun "));
		assertTrue(HorseCare.clears("effacer"));
		assertFalse(HorseCare.clears("Éclair"));
	}

	@Test
	void aClickLandsOnTheHorseOrOnTheBody() {
		ShipPose p = new ShipPose(0, 64, 0, 0); // facing +Z
		// the body from z -2 to 2, the horse in front from z 3 to 5
		List<CaravanHull.OBox> boxes = List.of(new CaravanHull.OBox(p, -1, 0, -2, 1, 2.5, 2, true),
				new CaravanHull.OBox(p, -0.4, 0, 3, 0.4, 1.8, 5, false));
		// a player on the left of the horse looking right at it
		assertTrue(HorseCare.looksAtHorse(boxes, 3, 65.5, 4, -1, 0, 0, HorseCare.REACH));
		// the same, too far
		assertFalse(HorseCare.looksAtHorse(boxes, 8, 65.5, 4, -1, 0, 0, HorseCare.REACH));
		// looking at the body
		assertFalse(HorseCare.looksAtHorse(boxes, 3, 65.5, 0, -1, 0, 0, HorseCare.REACH));
		// from behind the wagon, along it: the body is hit first
		assertFalse(HorseCare.looksAtHorse(boxes, 0, 65, -6, 0, 0, 1, 20));
		// from in front of the horse: the horse first
		assertTrue(HorseCare.looksAtHorse(boxes, 0, 65, 8, 0, 0, -1, HorseCare.REACH));
		// turned: the same caravan facing west (yaw 90): the horse is at -X
		ShipPose w = new ShipPose(0, 64, 0, 90);
		List<CaravanHull.OBox> turned = List.of(new CaravanHull.OBox(w, -1, 0, -2, 1, 2.5, 2, true),
				new CaravanHull.OBox(w, -0.4, 0, 3, 0.4, 1.8, 5, false));
		assertTrue(HorseCare.looksAtHorse(turned, -4, 65.5, -3, 0, 0, 1, HorseCare.REACH));
		assertFalse(HorseCare.looksAtHorse(turned, 0, 65.5, -3, 0, 0, 1, HorseCare.REACH));
		assertFalse(HorseCare.looksAtHorse(boxes, 3, 65.5, 4, 0, 0, 0, HorseCare.REACH), "no direction");
	}
}
