package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.HashMap;
import java.util.Map;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.caravan.CaravanSpurs.Event;

/**
 * The spurs (1.44.0): a touch at the gallop, the burst's speed and length, four spurs spent then refused, one by one coming
 * back (never during a burst), nothing below the gallop, the speeds the real team reaches (a burst beyond the gallop, a
 * refusal a little below), both modes of the steps, the driver's kick, the horse's answer, the settings.
 */
class CaravanSpursTest {
	static final int BURST = CaravanSpurs.ticks(CaravanSpurs.DEFAULT_SECONDS), RECHARGE = CaravanSpurs.ticks(CaravanSpurs.DEFAULT_RECHARGE);

	/** Ticks without a press. */
	static void idle(CaravanSpurs s, int ticks, boolean galloping) {
		for (int t = 0; t < ticks; t++) {
			s.tick(false, galloping, BURST, RECHARGE);
		}
	}

	@Test
	void aTouchAtTheGallopGivesABurst() {
		CaravanSpurs s = new CaravanSpurs();
		assertEquals(4, s.available());
		assertEquals(4, s.max());
		assertEquals(1, s.speedFactor(0.35), 1e-12);
		assertEquals(Event.SPUR, s.tick(true, true, BURST, RECHARGE));
		assertEquals(3, s.available());
		assertTrue(s.boosting());
		assertEquals(1.35, s.speedFactor(0.35), 1e-12);
		assertEquals(BURST, 50);
		idle(s, BURST - 1, true);
		assertTrue(s.boosting(), "it lasts 2.5 s");
		idle(s, 1, true);
		assertFalse(s.boosting());
		assertEquals(1, s.speedFactor(0.35), 1e-12);
	}

	@Test
	void nothingBelowTheGallopAndTheBurstEndsLeavingIt() {
		CaravanSpurs s = new CaravanSpurs();
		assertEquals(Event.NONE, s.tick(true, false, BURST, RECHARGE));
		assertEquals(4, s.available());
		assertEquals(Event.SPUR, s.tick(true, true, BURST, RECHARGE));
		idle(s, 5, true);
		assertTrue(s.boosting());
		idle(s, 1, false);
		assertFalse(s.boosting(), "down a step: the burst ends");
	}

	@Test
	void fourSpursThenTheHorseRefuses() {
		CaravanSpurs s = new CaravanSpurs();
		for (int i = 0; i < 4; i++) {
			assertEquals(Event.SPUR, s.tick(true, true, BURST, RECHARGE), "spur " + (i + 1));
			idle(s, CaravanSpurs.GAP_TICKS, true);
		}
		assertEquals(0, s.available());
		assertTrue(s.boosting(), "each touch starts the burst again");
		idle(s, BURST, true);
		assertFalse(s.boosting());
		Event e = s.tick(true, true, BURST, RECHARGE);
		assertEquals(Event.REFUSE, e);
		assertEquals(Event.REFUSE, s.last());
		assertEquals(CaravanSpurs.REFUSE_FACTOR, s.speedFactor(0.35), 1e-12, "it slows down a little");
		idle(s, CaravanSpurs.REFUSE_TICKS, true);
		assertEquals(1, s.speedFactor(0.35), 1e-12);
	}

	@Test
	void twoTouchesTooCloseCountOnce() {
		CaravanSpurs s = new CaravanSpurs();
		assertEquals(Event.SPUR, s.tick(true, true, BURST, RECHARGE));
		for (int t = 0; t < CaravanSpurs.GAP_TICKS - 1; t++) {
			assertEquals(Event.NONE, s.tick(true, true, BURST, RECHARGE));
		}
		assertEquals(3, s.available());
		assertEquals(Event.SPUR, s.tick(true, true, BURST, RECHARGE));
		assertEquals(2, s.available());
	}

	@Test
	void theyComeBackOneByOneNeverDuringABurst() {
		CaravanSpurs s = new CaravanSpurs();
		s.tick(true, true, BURST, RECHARGE);
		idle(s, CaravanSpurs.GAP_TICKS, true);
		s.tick(true, true, BURST, RECHARGE);
		assertEquals(2, s.available());
		// during the burst: nothing comes back
		idle(s, BURST - 1, true);
		assertEquals(2, s.available());
		assertEquals(0, s.charge(), 1e-12);
		idle(s, 1, true);
		assertFalse(s.boosting(), "the burst's last tick already counts towards the next spur");
		// then one after 6 s, the charge growing meanwhile
		idle(s, RECHARGE / 2 - 1, false);
		assertEquals(0.5, s.charge(), 0.02);
		idle(s, RECHARGE / 2 - 1, false);
		assertEquals(2, s.available());
		idle(s, 1, false);
		assertEquals(3, s.available());
		assertTrue(s.charge() < 0.02);
		idle(s, RECHARGE, false);
		assertEquals(4, s.available());
		assertEquals(0, s.charge(), 1e-12, "all ready: nothing charging");
		idle(s, RECHARGE * 3, false);
		assertEquals(4, s.available(), "never more than there are");
	}

	@Test
	void theSetOfSpursFollowsTheSetting() {
		CaravanSpurs s = new CaravanSpurs();
		s.configure(2);
		assertEquals(2, s.max());
		assertEquals(2, s.available());
		s.configure(6);
		assertEquals(6, s.available(), "the new ones come ready");
		s.configure(0);
		assertEquals(Event.REFUSE, s.tick(true, true, BURST, RECHARGE), "no spurs at all: the horse refuses");
		s.configure(99);
		assertEquals(CaravanSpurs.MAX_SPURS, s.max());
		// what the clients get
		int p = CaravanSpurs.pack(3, 4);
		assertEquals(3, CaravanSpurs.packedAvailable(p));
		assertEquals(4, CaravanSpurs.packedMax(p));
		assertEquals(CaravanSpurs.pack(s.available(), s.max()), s.packed());
		assertEquals(Event.REFUSE, Event.of(2));
		assertEquals(Event.NONE, Event.of(9));
	}

	/** The real team on flat ground at the fast step, with the spurs: {speed at the gallop, top during the burst, lowest after the refusal}. */
	static double[] ride(boolean holdKeys) {
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		CaravanMotionTest.Grid g = CaravanMotionTest.flat();
		CaravanSettings cs = new CaravanSettings().sanitize();
		CaravanGears gears = new CaravanGears();
		CaravanSpurs spurs = new CaravanSpurs();
		double gallop = 0, burst = 0, refused = 9;
		for (int t = 0; t < 900; t++) {
			// the presses: at 120 ticks, then every 12 ticks, four times, then a fifth (refused) at 200
			boolean press = t == 120 || t == 132 || t == 144 || t == 156 || t == 260;
			boolean galloping = gears.gear() == CaravanGears.FAST;
			spurs.tick(press, galloping, CaravanSpurs.ticks(cs.spurSeconds), CaravanSpurs.ticks(cs.spurRecharge));
			m.spurFactor = spurs.speedFactor(cs.spurBoost);
			if (holdKeys) {
				m.tick(new CaravanMotion.Input(1, 0, true), g);
				gears.follow(m.speed, cs.slowSpeed, cs.mediumSpeed, cs.maxSpeed);
			} else {
				gears.tick(t < 6, false, t == 0 || t == 3 || t == 5, false, m.speed);
				m.tick(CaravanMotion.Input.toward(cs.stepSpeed(gears.gear()) * spurs.speedFactor(cs.spurBoost), 0), g);
			}
			if (t == 119) {
				gallop = m.speed;
			}
			if (t > 120 && t < 250) {
				burst = Math.max(burst, m.speed);
			}
			if (t > 260 && t < 290) {
				refused = Math.min(refused, m.speed);
			}
		}
		return new double[] {gallop, burst, refused, m.speed};
	}

	@Test
	void theTeamGoesFasterWithASpurAndSlowerWhenItIsRefused() {
		for (boolean hold : new boolean[] {false, true}) {
			double[] r = ride(hold);
			String mode = hold ? "maintenir: " : "paliers: ";
			assertEquals(CaravanSettings.DEFAULT_MAX_SPEED, r[0], 1e-6, mode + "the gallop first");
			assertEquals(CaravanSettings.DEFAULT_MAX_SPEED * 1.35, r[1], 1e-6, mode + "the burst: +35 %");
			assertTrue(r[2] < CaravanSettings.DEFAULT_MAX_SPEED * 0.95 && r[2] > CaravanSettings.DEFAULT_MAX_SPEED * 0.8, mode + "the refusal slows it a little ("
					+ r[2] + ")");
			assertEquals(CaravanSettings.DEFAULT_MAX_SPEED, r[3], 1e-6, mode + "back to the gallop");
		}
		// the burst is reached quickly: three times the usual acceleration
		CaravanMotion.Params p = new CaravanMotion.Params();
		assertEquals(Math.min(0.3, 0.26 + p.accel * CaravanSpurs.SPUR_ACCEL), CaravanMotion.towardStep(0.26, 0.3, p, CaravanSpurs.SPUR_ACCEL), 1e-12);
		assertEquals(0.26 + p.accel, CaravanMotion.towardStep(0.26, 0.3, p), 1e-12);
	}

	@Test
	void theSettingsAreBounded() {
		CaravanSettings s = new CaravanSettings();
		assertTrue(s.followRoads);
		assertEquals(4, s.spurs);
		assertEquals(0.35, s.spurBoost, 1e-12);
		assertEquals(2.5, s.spurSeconds, 1e-12);
		assertEquals(6.0, s.spurRecharge, 1e-12);
		s.spurs = 40;
		s.spurBoost = 9;
		s.spurSeconds = Double.NaN;
		s.spurRecharge = 0;
		s.sanitize();
		assertEquals(CaravanSpurs.MAX_SPURS, s.spurs);
		assertEquals(1.0, s.spurBoost, 1e-12);
		assertEquals(CaravanSpurs.DEFAULT_SECONDS, s.spurSeconds, 1e-12);
		assertEquals(1.0, s.spurRecharge, 1e-12);
		s.spurs = -3;
		s.spurBoost = 0;
		s.sanitize();
		assertEquals(0, s.spurs);
		assertEquals(0.05, s.spurBoost, 1e-12);
	}

	@Test
	void theDriversKickAndTheReins() {
		CaravanDriverGesture.Pose start = CaravanDriverGesture.spur(0), kick = CaravanDriverGesture.spur(0.1), late = CaravanDriverGesture.spur(0.32);
		assertTrue(start.rest() || start.legs() < 1e-6);
		assertTrue(kick.legs() > 0.4, "the heels kicked back (" + kick.legs() + ")");
		assertTrue(kick.lean() > 0, "leaning forward");
		assertTrue(late.legs() > 0.2, "a second, softer kick (" + late.legs() + ")");
		assertTrue(late.legs() < kick.legs());
		double minArms = 0;
		for (double t = 0; t <= CaravanDriverGesture.SPUR; t += 0.02) {
			minArms = Math.min(minArms, CaravanDriverGesture.spur(t).arms());
		}
		assertTrue(minArms < CaravanDriverGesture.REST_ARMS - 0.5, "the reins lifted for the snap");
		assertTrue(CaravanDriverGesture.spur(CaravanDriverGesture.SPUR + 0.01).rest());
		assertTrue(CaravanDriverGesture.spur(-1).rest());
		assertEquals(0, CaravanDriverGesture.at(CaravanGears.Reaction.UP, 0.2, 1).legs(), 1e-12, "a change of step moves no leg");
	}

	@Test
	void theHorseAnswersHarder() {
		Map<String, Double> anims = new HashMap<>();
		anims.put(HorseGait.SPEED_UP, 2.0);
		anims.put(HorseGait.HEAD_SHAKE, 2.0);
		anims.put(HorseGait.HEAD_TOSS, 1.5);
		HorseGait full = new HorseGait(new HorseGait.Speeds(), a -> anims.getOrDefault(a, 0.0), 1);
		assertEquals(HorseGait.SPEED_UP, full.spurred(false));
		assertEquals(HorseGait.SPEED_UP, full.reaction());
		assertEquals(HorseGait.HEAD_SHAKE, full.spurred(true));
		HorseGait bare = new HorseGait(new HorseGait.Speeds(), a -> 0.0, 1);
		assertEquals(HorseGait.TOSS, bare.spurred(false), "procedural without the animations");
		assertEquals(HorseGait.TOSS, bare.spurred(true));
		assertNull(new HorseGait(new HorseGait.Speeds(), a -> 0.0, 1).reaction());
	}
}
