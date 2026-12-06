package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The caravans' steps (1.42.0): a press on Forward goes up a step, a press on Back down one, Back held at a standstill
 * backs up; the inertia between steps; the reactions and the driver's words; the jolt; the lanterns' pendulum; the
 * descriptors' attachments.
 */
class CaravanGearsTest {
	/** A press of a key held for {@code held} ticks, then {@code after} ticks released, the caravan at {@code speed}. */
	private static void tap(CaravanGears g, boolean forward, int held, int after, double speed) {
		for (int i = 0; i < held; i++) {
			g.tick(forward, !forward, false, false, speed);
		}
		for (int i = 0; i < after; i++) {
			g.tick(false, false, false, false, speed);
		}
	}

	@Test
	void pressesGoUpAndDownTheSteps() {
		CaravanGears g = new CaravanGears();
		assertEquals(CaravanGears.STOP, g.gear());
		tap(g, true, 3, 5, 0);
		assertEquals(CaravanGears.SLOW, g.gear(), "a press on Forward: the slow step");
		tap(g, true, 2, 5, 0.09);
		assertEquals(CaravanGears.MEDIUM, g.gear());
		tap(g, true, 40, 5, 0.17);
		assertEquals(CaravanGears.FAST, g.gear(), "held, it goes up only once");
		tap(g, true, 2, 5, 0.26);
		assertEquals(CaravanGears.FAST, g.gear(), "no step above the fast one");
		tap(g, false, 2, 5, 0.26);
		assertEquals(CaravanGears.MEDIUM, g.gear(), "a press on Back: one step down");
		tap(g, false, 30, 5, 0.17);
		assertEquals(CaravanGears.SLOW, g.gear(), "Back held while moving goes down one step only (no reversing)");
		tap(g, false, 2, 5, 0.09);
		assertEquals(CaravanGears.STOP, g.gear());
		assertEquals(CaravanGears.SLOW, g.previous());
	}

	@Test
	void backHeldAtAStandstillBacksUp() {
		CaravanGears g = new CaravanGears();
		// still rolling: Back held does not back up yet
		tap(g, false, CaravanGears.HOLD_TICKS + 4, 0, 0.05);
		assertEquals(CaravanGears.STOP, g.gear());
		g.tick(false, false, false, false, 0);
		tap(g, false, CaravanGears.HOLD_TICKS - 1, 0, 0);
		assertEquals(CaravanGears.STOP, g.gear(), "a short press at a standstill does nothing");
		g.tick(false, false, false, false, 0);
		for (int i = 0; i < CaravanGears.HOLD_TICKS; i++) {
			g.tick(false, true, false, false, 0);
		}
		assertEquals(CaravanGears.REVERSE, g.gear(), "held at a standstill: backing up");
		assertTrue(g.changed());
		g.tick(false, true, false, false, -0.04);
		assertEquals(CaravanGears.REVERSE, g.gear(), "as long as it is held");
		g.tick(false, false, false, false, -0.04);
		assertEquals(CaravanGears.STOP, g.gear(), "released: it stops");
		for (int i = 0; i < CaravanGears.HOLD_TICKS + 1; i++) {
			g.tick(false, true, false, false, 0);
		}
		assertEquals(CaravanGears.REVERSE, g.gear());
		g.tick(true, true, false, false, -0.04);
		assertEquals(CaravanGears.STOP, g.gear(), "Forward stops the backing up");
	}

	@Test
	void aPressBetweenTwoTicksIsNotLost() {
		// the key pressed and released between two of the server's ticks: only the latch saw it
		CaravanGears g = new CaravanGears();
		g.tick(false, false, true, false, 0);
		assertEquals(CaravanGears.SLOW, g.gear());
		g.tick(true, false, true, false, 0.01);
		assertEquals(CaravanGears.MEDIUM, g.gear(), "latched and held in the same tick: one step");
		g.tick(true, false, false, false, 0.02);
		assertEquals(CaravanGears.MEDIUM, g.gear(), "still held: no new step");
		g.tick(false, false, false, true, 0.02);
		assertEquals(CaravanGears.SLOW, g.gear());
	}

	@Test
	void theHoldModeFollowsTheSpeed() {
		CaravanGears g = new CaravanGears();
		double slow = 0.09, medium = 0.17, fast = 0.26;
		g.follow(0.0, slow, medium, fast);
		assertEquals(CaravanGears.STOP, g.gear());
		g.follow(0.08, slow, medium, fast);
		assertEquals(CaravanGears.SLOW, g.gear());
		g.follow(0.135, slow, medium, fast);
		assertEquals(CaravanGears.SLOW, g.gear(), "kept inside the margin");
		g.follow(0.15, slow, medium, fast);
		assertEquals(CaravanGears.MEDIUM, g.gear());
		g.follow(0.25, slow, medium, fast);
		assertEquals(CaravanGears.FAST, g.gear());
		g.follow(-0.03, slow, medium, fast);
		assertEquals(CaravanGears.REVERSE, g.gear());
		assertEquals(CaravanGears.Mode.MAINTENIR, CaravanGears.Mode.of(" Maintenir "));
		assertEquals(CaravanGears.Mode.PALIERS, CaravanGears.Mode.of("n'importe quoi"));
		assertEquals(CaravanGears.Mode.PALIERS, CaravanGears.Mode.of(null));
	}

	@Test
	void eachStepHasItsSpeedAndTheTeamGetsThereGradually() {
		CaravanSettings s = new CaravanSettings().sanitize();
		assertEquals("paliers", s.gearMode);
		assertEquals(0.09, s.stepSpeed(1), 1e-9);
		assertEquals(0.17, s.stepSpeed(2), 1e-9);
		assertEquals(0.26, s.stepSpeed(3), 1e-9);
		assertEquals(-0.06, s.stepSpeed(-1), 1e-9);
		assertEquals(0, s.stepSpeed(0), 1e-9);
		CaravanSettings bad = new CaravanSettings();
		bad.gearMode = "MAINTENIR";
		bad.maxSpeed = 0.1;
		bad.slowSpeed = 0.5;
		bad.mediumSpeed = -1;
		bad.sanitize();
		assertEquals("maintenir", bad.gearMode);
		assertTrue(bad.slowSpeed <= bad.maxSpeed && bad.mediumSpeed >= bad.slowSpeed && bad.mediumSpeed <= bad.maxSpeed);
		// inertia: up a step at the acceleration, down a step gently, a stop with the brake, never past the step
		CaravanMotion.Params p = s.motionParams();
		double v = 0;
		int ticks = 0;
		while (v < 0.17 - 1e-9 && ticks < 500) {
			double next = CaravanMotion.towardStep(v, 0.17, p);
			assertTrue(next - v <= p.accel + 1e-12, "no jump: " + v + " -> " + next);
			v = next;
			ticks++;
		}
		assertEquals(0.17, v, 1e-9);
		assertTrue(ticks > 20, "a few seconds to get to the trot: " + ticks + " ticks");
		double down = CaravanMotion.towardStep(0.26, 0.17, p), stop = CaravanMotion.towardStep(0.26, 0, p);
		assertTrue(0.26 - down < 0.26 - stop, "down a step more gently than a stop");
		assertTrue(down < 0.26 && down > 0.17);
		assertEquals(0, CaravanMotion.towardStep(0.005, 0, p), 1e-12, "it stops exactly");
		double back = CaravanMotion.towardStep(0, -0.06, p);
		assertTrue(back < 0 && back > -0.06, "backs up slowly: " + back);
		assertTrue(CaravanMotion.towardStep(-0.06, 0.09, p) <= 0, "the reverse is braked first");
		assertEquals(0.17, CaravanMotion.towardStep(0.17, 0.17, p), 1e-12);
	}

	@Test
	void theMotionKeepsTheStepsSpeedWithoutAKeyHeld() {
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0f);
		CaravanMotionTest.Grid t = CaravanMotionTest.flat();
		for (int i = 0; i < 200; i++) {
			m.tick(CaravanMotion.Input.toward(0.17, 0), t);
		}
		assertEquals(0.17, m.speed, 1e-6, "the trot kept");
		for (int i = 0; i < 200; i++) {
			m.tick(CaravanMotion.Input.toward(0, 0), t);
		}
		assertEquals(0, m.speed, 1e-9, "stopped");
	}

	@Test
	void theReactionsAndTheDriversWords() {
		assertEquals(CaravanGears.Reaction.UP, CaravanGears.reaction(0, 1, 0, 0.09, true));
		assertEquals(CaravanGears.Reaction.REAR, CaravanGears.reaction(2, 3, 0.02, 0.09, true), "off at a gallop from a standstill");
		assertEquals(CaravanGears.Reaction.UP, CaravanGears.reaction(2, 3, 0.02, 0.09, false), "no room: no rear");
		assertEquals(CaravanGears.Reaction.UP, CaravanGears.reaction(2, 3, 0.15, 0.09, true));
		assertEquals(CaravanGears.Reaction.DOWN, CaravanGears.reaction(3, 2, 0.26, 0.09, true));
		assertEquals(CaravanGears.Reaction.STOP, CaravanGears.reaction(1, 0, 0.09, 0.09, true));
		assertEquals(CaravanGears.Reaction.REVERSE, CaravanGears.reaction(0, -1, 0, 0.09, true));
		assertEquals(CaravanGears.Reaction.NONE, CaravanGears.reaction(2, 2, 0.17, 0.09, true));
		assertEquals("vers1", CaravanGears.phraseGroup(CaravanGears.Reaction.UP, 1));
		assertEquals("vers3", CaravanGears.phraseGroup(CaravanGears.Reaction.REAR, 3));
		assertEquals("ralentir", CaravanGears.phraseGroup(CaravanGears.Reaction.DOWN, 1));
		assertEquals("arret", CaravanGears.phraseGroup(CaravanGears.Reaction.STOP, 0));
		assertEquals("recul", CaravanGears.phraseGroup(CaravanGears.Reaction.REVERSE, -1));
		assertNull(CaravanGears.phrase(CaravanGears.Reaction.NONE, 0, 1, 1));
		// the same words on every client, and every phrase of a group said sometimes
		Set<String> seen = new HashSet<>();
		for (long tick = 0; tick < 400; tick++) {
			String k = CaravanGears.phrase(CaravanGears.Reaction.UP, 3, 42, tick);
			assertEquals(k, CaravanGears.phrase(CaravanGears.Reaction.UP, 3, 42, tick));
			assertTrue(k.startsWith("medievalships.caravane.cocher.vers3."), k);
			seen.add(k);
		}
		assertEquals(CaravanGears.phraseCount("vers3"), seen.size());
	}

	@Test
	void everyPhraseIsInBothLanguages() throws Exception {
		for (String lang : List.of("fr_fr", "en_us")) {
			JsonObject o;
			try (var in = CaravanGearsTest.class.getResourceAsStream("/assets/medievalships/lang/" + lang + ".json")) {
				assertNotNull(in, lang);
				o = JsonParser.parseReader(new java.io.InputStreamReader(in, java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
			}
			for (String g : List.of("vers1", "vers2", "vers3", "ralentir", "arret", "recul")) {
				int n = CaravanGears.phraseCount(g);
				assertTrue(n >= 1, g);
				for (int i = 1; i <= n; i++) {
					String k = CaravanGears.phraseKey(g, i);
					assertTrue(o.has(k) && !o.get(k).getAsString().isBlank(), lang + ": " + k);
				}
				assertFalse(o.has(CaravanGears.phraseKey(g, n + 1)), lang + ": a phrase beyond the count of " + g);
			}
		}
	}

	@Test
	void theJoltIsADampedSpring() {
		assertEquals(0, CaravanGears.jolt(0, 1), 1e-12, "it starts from rest");
		double first = 0;
		for (double t = 0; t < 0.2; t += 0.005) {
			first = Math.max(first, CaravanGears.jolt(t, 1));
		}
		assertTrue(first > 0.8, "a clear first swing (the body's top back speeding up): " + first);
		assertTrue(CaravanGears.jolt(0.12, -1) < 0, "braking: forward");
		double late = 0;
		for (double t = 0.6; t < 1.2; t += 0.005) {
			late = Math.max(late, Math.abs(CaravanGears.jolt(t, 1)));
		}
		assertTrue(late < first * 0.15, "damped within about 0.8 s: " + late);
		assertEquals(0, CaravanGears.jolt(2, 1), 1e-12);
		assertEquals(0, CaravanGears.jolt(0.1, 0), 1e-12);
	}

	@Test
	void theLanternSwingsBackWhenTheWagonSpeedsUpAndSettles() {
		CaravanPendulum p = new CaravanPendulum(0.45);
		double min = 0;
		for (int i = 0; i < 60; i++) {
			p.update(0.05, CaravanPendulum.perSecond2(0.0045), 0, 0);
			min = Math.min(min, p.pitch());
		}
		assertTrue(min < -5, "speeding up, the lantern's bottom swings back: " + min);
		double swing = 0;
		for (int i = 0; i < 20; i++) {
			p.update(0.05, 0, 0, 0);
			swing = Math.max(swing, Math.abs(p.pitch()));
		}
		assertTrue(swing > 2, "at the steady speed it swings forth again: " + swing);
		for (int i = 0; i < 400; i++) {
			p.update(0.05, 0, 0, 0);
		}
		assertTrue(Math.abs(p.pitch()) < 0.5 && Math.abs(p.roll()) < 0.5, "and settles: " + p.pitch());
		CaravanPendulum q = new CaravanPendulum(0.45);
		for (int i = 0; i < 40; i++) {
			q.update(0.05, 0, CaravanPendulum.sideways(0.17, 3), 0);
		}
		assertTrue(q.roll() < -3, "turning right, it swings outwards (to the left): " + q.roll());
		CaravanPendulum r = new CaravanPendulum(0.45);
		for (int i = 0; i < 40; i++) {
			r.update(0.05, CaravanPendulum.perSecond2(-0.05), 0, 0);
		}
		assertTrue(r.pitch() <= CaravanPendulum.MAX + 1e-9, "never beyond its largest swing");
	}

	private static String amphoraBone(List<CaravanSpec.Attachment> a) {
		return a.get(3).bone();
	}

	@Test
	void attachmentsAreReadTolerantly() {
		String json = "{\"attachments\": ["
				+ "{\"bone\": \"lanterne_av_g\", \"item\": \"minecraft:lantern\", \"fallback\": null, \"block\": true, \"pos\": [16, 40, -32],"
				+ " \"rot\": [0, 45, 0], \"scale\": 0.75, \"light\": \"chaude\", \"hang\": true, \"state\": {\"hanging\": \"true\"}},"
				+ "{\"bone\": \"caisse\", \"item\": \"farmersdelight:cabbage_crate\", \"fallback\": \"barrel\", \"pos\": [0, 48, 8], \"scale\": 0.45},"
				+ "{\"item\": \"\", \"pos\": [0, 0, 0]},"
				+ "{\"item\": \"minecraft:bell\"},"
				+ "{\"item\": \"Minecraft:Soul_Lantern\", \"pos\": [1, 2, 3], \"light\": \"âme\", \"scale\": 99, \"chain\": 6, \"hang\": true},"
				+ "{\"item\": \"furnish:amphora\", \"pos\": [0, 1, 2], \"light\": \"bleue\", \"block\": false}"
				+ "]}";
		List<String> w = new ArrayList<>();
		List<CaravanSpec.Attachment> a = CaravanSpec.attachments(JsonParser.parseString(json).getAsJsonObject(), w);
		assertEquals(4, a.size(), "two wrong entries skipped: " + w);
		assertTrue(w.size() >= 4, "warned: " + w);
		CaravanSpec.Attachment l = a.get(0);
		assertEquals("lanterne_av_g", l.bone());
		assertEquals("minecraft:lantern", l.item());
		assertNull(l.fallback());
		assertTrue(l.block() && l.hang() && l.lit());
		assertEquals("true", l.state().get("hanging"));
		assertEquals(4, l.chain(), 1e-9, "the chain's default length");
		double[] local = l.local();
		assertEquals(-1.0, local[0], 1e-9);
		assertEquals(2.5, local[1], 1e-9);
		assertEquals(2.0, local[2], 1e-9, "Blockbench -z is forward");
		CaravanSpec.Attachment crate = a.get(1);
		assertEquals("minecraft:barrel", crate.fallback(), "a bare id is vanilla's");
		assertTrue(crate.block() && !crate.hang() && !crate.lit());
		assertEquals("caisse", crate.bone());
		assertEquals("", amphoraBone(a));
		CaravanSpec.Attachment soul = a.get(2);
		assertEquals("minecraft:soul_lantern", soul.item());
		assertEquals("ame", soul.light());
		assertEquals(4, soul.scale(), 1e-9, "clamped");
		assertEquals(6, soul.chain(), 1e-9);
		CaravanSpec.Attachment amphora = a.get(3);
		assertFalse(amphora.block());
		assertEquals("aucune", amphora.light(), "an unknown light: none");
		// a whole descriptor keeps them, and a descriptor without any has none
		assertEquals(2, CaravanSpecs.parse(CaravanType.ROYALE, "{\"attachments\": [" + json.substring(json.indexOf('[') + 1, json.indexOf("},{\"bone\": \"caisse\"") + 1)
				+ ",{\"item\": \"minecraft:barrel\", \"pos\": [0, 0, 0]}]}").attachments().size());
		assertEquals(List.of(), CaravanSpec.fallback(CaravanType.ROYALE).attachments());
	}

	@Test
	void theDriversGestureLastsLessThanASecondAndMovesTheReins() {
		// speeding up: the hands go up, then the snap brings them below their rest, then back; the reins wave after the snap
		CaravanDriverGesture.Pose up = CaravanDriverGesture.at(CaravanGears.Reaction.UP, 0.3, CaravanGears.SLOW);
		CaravanDriverGesture.Pose snap = CaravanDriverGesture.at(CaravanGears.Reaction.UP, 0.5, CaravanGears.SLOW);
		assertTrue(up.arms() < CaravanDriverGesture.REST_ARMS - 0.5 && up.handUp() > 0.15, "the reins lifted: " + up);
		assertTrue(snap.arms() > CaravanDriverGesture.REST_ARMS && snap.handUp() < 0 && snap.wave() > 0.05, "the snap: " + snap);
		assertTrue(CaravanDriverGesture.FLICK >= 0.6 && CaravanDriverGesture.FLICK <= 0.9 && CaravanDriverGesture.PULL >= 0.6
				&& CaravanDriverGesture.PULL <= 0.9);
		assertTrue(CaravanDriverGesture.at(CaravanGears.Reaction.UP, 0.85, CaravanGears.SLOW).rest());
		// slowing down: drawn in, leaning back, then let go; stopping pulls harder
		CaravanDriverGesture.Pose pull = CaravanDriverGesture.at(CaravanGears.Reaction.DOWN, 0.35, CaravanGears.SLOW);
		CaravanDriverGesture.Pose stop = CaravanDriverGesture.at(CaravanGears.Reaction.STOP, 0.35, CaravanGears.STOP);
		assertTrue(pull.arms() > CaravanDriverGesture.REST_ARMS && pull.lean() < 0 && pull.handBack() > 0.1, "the pull: " + pull);
		assertTrue(stop.handBack() > pull.handBack() && stop.lean() < pull.lean());
		assertTrue(CaravanDriverGesture.at(CaravanGears.Reaction.DOWN, 0.8, CaravanGears.SLOW).rest());
		// backing up: the pull held as long as the team backs up
		assertFalse(CaravanDriverGesture.at(CaravanGears.Reaction.REVERSE, 5, CaravanGears.REVERSE).rest());
		assertTrue(CaravanDriverGesture.at(CaravanGears.Reaction.REVERSE, 5, CaravanGears.STOP).rest());
		assertTrue(CaravanDriverGesture.at(CaravanGears.Reaction.NONE, 1e9, CaravanGears.STOP).rest());
		// no jump from one frame to the next
		for (CaravanGears.Reaction r : CaravanGears.Reaction.values()) {
			CaravanDriverGesture.Pose prev = CaravanDriverGesture.at(r, 0, CaravanGears.SLOW);
			for (double t = 0.01; t < 1.2; t += 0.01) {
				CaravanDriverGesture.Pose p = CaravanDriverGesture.at(r, t, CaravanGears.SLOW);
				assertTrue(Math.abs(p.arms() - prev.arms()) < 0.25 && Math.abs(p.handUp() - prev.handUp()) < 0.08, r + " at " + t);
				prev = p;
			}
		}
	}

}
