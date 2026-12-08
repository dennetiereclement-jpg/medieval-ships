package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/** The bond with the caravan's horse (1.46.0, team A): hearts, thresholds, it never goes down, its bonuses. */
class HorseBondTest {
	private static final double[] T = HorseBond.DEFAULT_HEARTS;

	@Test
	void heartsFillAtTheirThresholds() {
		HorseBond b = new HorseBond();
		assertEquals(0, b.hearts());
		assertEquals(0, b.add(24.9, T));
		assertEquals(0, b.hearts());
		assertEquals(1, b.add(0.1, T), "the first heart at 25 points");
		assertEquals(1, b.lastGained());
		assertEquals(1, b.hearts());
		assertEquals(0, b.add(1, T));
		assertEquals(0, b.lastGained());
		// a big meal can fill two at once
		assertEquals(2, b.add(150, T));
		assertEquals(3, b.hearts());
		b.add(1e6, T);
		assertEquals(HorseBond.MAX_HEARTS, b.hearts(), "never more than five");
		assertEquals(0, b.add(100, T));
		assertEquals(HorseBond.MAX_HEARTS, b.level(T), 1e-9);
	}

	@Test
	void neverGoesDown() {
		HorseBond b = new HorseBond();
		b.add(80, T);
		assertEquals(2, b.hearts());
		double p = b.points();
		assertEquals(0, b.add(-50, T));
		assertEquals(0, b.add(Double.NaN, T));
		assertEquals(0, b.add(Double.NEGATIVE_INFINITY, T));
		assertEquals(0, b.add(Double.POSITIVE_INFINITY, T));
		assertEquals(p, b.points(), 1e-9);
		assertEquals(2, b.hearts());
		assertEquals(0, b.raiseTo(10, T), "raising to less does nothing");
		assertEquals(p, b.points(), 1e-9);
		// thresholds raised later: the hearts reached stay reached
		double[] harder = {100, 200, 300, 400, 500};
		assertEquals(0, b.add(1, harder));
		assertEquals(2, b.hearts());
		// a saved bond read back keeps its hearts even if its points no longer reach them
		HorseBond saved = new HorseBond(10, 4);
		assertEquals(4, saved.hearts());
		saved.add(1, T);
		assertEquals(4, saved.hearts());
	}

	@Test
	void progressAndLevel() {
		HorseBond b = new HorseBond();
		assertEquals(0, b.progress(T), 1e-9);
		b.add(12.5, T);
		assertEquals(0.5, b.progress(T), 1e-9);
		assertEquals(0.5, b.level(T), 1e-9);
		b.add(12.5 + 25, T); // 50: one heart and half of the second (25 -> 75)
		assertEquals(1, b.hearts());
		assertEquals(0.5, b.progress(T), 1e-9);
		assertEquals(1.5, b.level(T), 1e-9);
	}

	@Test
	void thresholdsAreSanitized() {
		assertArrayEquals(T, HorseBond.sanitize(null), 1e-9);
		assertArrayEquals(T, HorseBond.sanitize(new double[0]), 1e-9);
		double[] s = HorseBond.sanitize(new double[] {10, 5, Double.NaN, -3, 1e9});
		assertEquals(10, s[0], 1e-9);
		for (int i = 1; i < s.length; i++) {
			assertTrue(s[i] > s[i - 1], "increasing: " + java.util.Arrays.toString(s));
		}
		assertTrue(s[4] <= 1e7);
		assertTrue(HorseBond.clean(T.clone()));
		assertFalse(HorseBond.clean(new double[] {10, 5, 20, 30, 40}));
		assertFalse(HorseBond.clean(new double[] {1, 2, 3}));
		assertEquals(25, HorseBond.threshold(1, T), 1e-9);
		assertEquals(500, HorseBond.threshold(5, T), 1e-9);
		assertEquals(500, HorseBond.threshold(9, T), 1e-9);
		assertEquals(3, HorseBond.heartsAt(160, T));
		assertEquals(2, HorseBond.heartsAt(159.9, T));
	}

	@Test
	void bonusesOnlyFromTheirHearts() {
		assertEquals(0, HorseBond.whistleBonus(1, 16), 1e-9);
		assertEquals(16, HorseBond.whistleBonus(2, 16), 1e-9);
		assertEquals(16, HorseBond.whistleBonus(5, 16), 1e-9);
		assertEquals(0, HorseBond.whistleBonus(5, -4), 1e-9, "never a malus");
		assertEquals(0, HorseBond.spurBonus(2, 1));
		assertEquals(1, HorseBond.spurBonus(3, 1));
		assertEquals(0, HorseBond.spurBonus(3, -1));
		assertEquals(1, HorseBond.rechargeFactor(3, 0.2), 1e-9);
		assertEquals(0.8, HorseBond.rechargeFactor(4, 0.2), 1e-9);
		assertEquals(1, HorseBond.rechargeFactor(4, -0.5), 1e-9, "never slower");
		assertEquals(0.2, HorseBond.rechargeFactor(5, 3), 1e-9);
		assertFalse(HorseBond.greets(4, true));
		assertTrue(HorseBond.greets(5, true));
		assertFalse(HorseBond.greets(5, false));
		assertEquals("♥♥♡♡♡", HorseBond.heartsText(2));
		assertEquals("♡♡♡♡♡", HorseBond.heartsText(0));
	}

	@Test
	void theDefaultsMakeItALongFriendship() {
		CaravanSettings cs = new CaravanSettings().sanitize();
		// one heart after a few meals and a short drive; five only after a long road together
		double drive = HorseBond.threshold(1, cs.bondHearts) / cs.bondPerBlock;
		assertTrue(drive >= 300 && drive <= 1000, "blocks for the first heart: " + drive);
		double all = HorseBond.threshold(5, cs.bondHearts) / cs.bondPerBlock;
		assertTrue(all >= 5000, "blocks for five hearts: " + all);
		assertTrue(cs.bondPerMeal > cs.bondPerPet);
	}

	@Test
	void settingsAreClamped() {
		CaravanSettings cs = new CaravanSettings();
		cs.bondPerBlock = Double.NaN;
		cs.bondPerPet = -4;
		cs.bondHearts = new double[] {50, 10};
		cs.petCooldownSeconds = 1e9;
		cs.bondSpurBonus = 99;
		cs.bondRechargeCut = 2;
		cs.fearRange = 0;
		cs.sanitize();
		assertEquals(HorseBond.DEFAULT_PER_BLOCK, cs.bondPerBlock, 1e-9);
		assertEquals(0, cs.bondPerPet, 1e-9);
		assertEquals(HorseBond.MAX_HEARTS, cs.bondHearts.length);
		assertTrue(HorseBond.clean(cs.bondHearts));
		assertEquals(600, cs.petCooldownSeconds, 1e-9);
		assertEquals(CaravanSpurs.MAX_EXTRA, cs.bondSpurBonus);
		assertEquals(0.8, cs.bondRechargeCut, 1e-9);
		assertEquals(2, cs.fearRange, 1e-9);
	}
}
