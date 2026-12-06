package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.List;
import java.util.Locale;

import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.HorseGait;

/**
 * The horse's reactions to the driver's steps and its hooves' contacts (1.42.0): a reaction moves the neck and the head
 * only, mixed into the gait; a model without the reactions' animations gets the procedural ones; each hoof touches down
 * once per stride.
 */
class HorseReactionsTest {
	private static JsonObject resource(String path) {
		try (InputStream in = HorseReactionsTest.class.getResourceAsStream(path)) {
			return in == null ? null : JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
		} catch (Exception e) {
			return null;
		}
	}

	private static BbModel modsHorse() {
		JsonObject horse = resource("/assets/medievalships/models/entity/caravane_cheval.bbmodel");
		Assumptions.assumeTrue(horse != null, "the horses' team's file is not there");
		return new BbModel(horse, null, null);
	}

	private static HorseGait.Speeds speeds(HorseRig rig) {
		HorseGait.Speeds speeds = new HorseGait.Speeds();
		for (String g : List.of("Walk", "Trot", "Canter", "Gallop", "WalkingBackwards")) {
			double v = rig.naturalSpeed(g);
			if (Double.isFinite(v)) {
				speeds.set(g, g.equals(HorseGait.BACK) ? -v : v);
			}
		}
		return speeds;
	}

	@Test
	void eachHoofTouchesDownOncePerStride() {
		BbModel h = modsHorse();
		HorseRig rig = new HorseRig(h, 1.0, false);
		assertEquals(4, rig.hoofCount());
		HorseGait.Speeds speeds = speeds(rig);
		for (double speed : new double[] {0.05, 0.12, 0.26}) {
			HorseGait gait = new HorseGait(speeds, n -> h.animations.containsKey(n) ? h.animations.get(n).length : 0, 7L);
			BbModel.Pose pose = h.newPose();
			HoofContacts contacts = new HoofContacts(rig.hoofRestHeights());
			double[][] hooves = new double[4][3];
			double dt = 1 / 60.0;
			int[] count = new int[4];
			double low = 9, high = -9;
			double cycles = 0, lastPhase = -1;
			for (int i = 0; i < 60 * 12; i++) {
				gait.update(speed, 0, dt);
				rig.pose(pose, gait.layers());
				rig.hoofPositions(pose, hooves);
				contacts.update(hooves, dt);
				if (i >= 120) {
					for (int k = 0; k < 4; k++) {
						count[k] += contacts.touched(k) ? 1 : 0;
						low = Math.min(low, hooves[k][1]);
						high = Math.max(high, hooves[k][1]);
					}
					double ph = gait.phase();
					if (lastPhase >= 0 && ph < lastPhase - 0.5) {
						cycles++;
					}
					lastPhase = ph;
				} else {
					lastPhase = gait.phase();
				}
			}
			System.out.printf(Locale.ROOT, "[sabots] %.2f b/t (%s) : %.1f foulees, contacts %d %d %d %d, hauteur %.3f .. %.3f%n", speed,
					gait.dominant(), cycles, count[0], count[1], count[2], count[3], low, high);
			for (int k = 0; k < 4; k++) {
				assertTrue(Math.abs(count[k] - cycles) <= Math.max(1.5, cycles * 0.1),
						rig.hoofName(k) + " at " + speed + ": " + count[k] + " contacts for " + cycles + " strides");
			}
		}
	}

	@Test
	void aReactionMovesTheNeckAndTheHeadOnly() {
		BbModel h = modsHorse();
		HorseRig rig = new HorseRig(h, 1.0, false);
		boolean[] neck = rig.neckMask();
		assertTrue(neck[h.bonesByName.get("Neck").index] && neck[h.bonesByName.get("Head").index], "the neck and the head are in the mask");
		assertTrue(!neck[h.bonesByName.get("FrontLeft").index] && !neck[h.bonesByName.get("Body").index], "not the legs nor the body");
		HorseGait.Speeds speeds = speeds(rig);
		HorseGait gait = new HorseGait(speeds, n -> h.animations.containsKey(n) ? h.animations.get(n).length : 0, 11L);
		for (int i = 0; i < 120; i++) {
			gait.update(0.12, 0, 1 / 60.0);
		}
		String anim = gait.react(CaravanGears.Reaction.UP, CaravanGears.MEDIUM);
		assertNotNull(anim);
		assertEquals(anim, gait.reaction());
		for (int i = 0; i < 24; i++) {
			gait.update(0.12, 0, 1 / 60.0);
		}
		List<HorseGait.Layer> layers = List.copyOf(gait.layers());
		HorseGait.Layer r = layers.get(layers.size() - 1);
		assertEquals(anim, r.animation());
		assertEquals(HorseGait.MIX_NECK, r.mix());
		assertTrue(r.weight() > 0.5, "well into the reaction: " + r.weight());
		BbModel.Pose with = h.newPose(), without = h.newPose();
		rig.pose(with, layers);
		rig.pose(without, layers.subList(0, layers.size() - 1));
		boolean moved = false;
		for (BbModel.Bone b : h.bones) {
			boolean differs = false;
			for (int a = 0; a < 3; a++) {
				differs |= Math.abs(with.rot[b.index][a] - without.rot[b.index][a]) > 1e-4;
			}
			if (differs) {
				assertTrue(neck[b.index], b.name + " moved by the reaction is not of the neck");
				moved = true;
			}
		}
		assertTrue(moved, "the reaction moves the neck (" + anim + ")");
		// played to its end, it stops
		for (int i = 0; i < 200; i++) {
			gait.update(0.12, 0, 1 / 60.0);
		}
		assertNull(gait.reaction());
		assertEquals(1, gait.reactionsPlayed());
	}

	@Test
	void eachReactionHasItsAnimation() {
		// a horse with every reaction (the external horse's names) and one with none (the procedural ones)
		java.util.Map<String, Double> all = new java.util.HashMap<>();
		for (String n : List.of("StandIdle", "Walk", "Trot", "Canter", "Gallop", "HeadToss", "SpeedUp", "SlowDown", "Rear", "Pawning", "HeadShake")) {
			all.put(n, n.equals("HeadToss") || n.equals("HeadShake") ? 3.96 : 1.1);
		}
		HorseGait full = new HorseGait(new HorseGait.Speeds(), n -> all.getOrDefault(n, 0.0), 1L);
		assertEquals("HeadToss", full.react(CaravanGears.Reaction.UP, CaravanGears.SLOW));
		assertEquals("SpeedUp", full.react(CaravanGears.Reaction.UP, CaravanGears.FAST));
		assertEquals("SlowDown", full.react(CaravanGears.Reaction.DOWN, CaravanGears.SLOW));
		assertEquals("SlowDown", full.react(CaravanGears.Reaction.REVERSE, CaravanGears.REVERSE));
		assertEquals("HeadShake", full.react(CaravanGears.Reaction.STOP, CaravanGears.STOP));
		assertEquals("Rear", full.react(CaravanGears.Reaction.REAR, CaravanGears.FAST));
		full.update(0, 0, 0.2);
		full.update(0, 0, 0.2);
		HorseGait.Layer rear = full.layers().get(full.layers().size() - 1);
		assertEquals(HorseGait.MIX_NECK, rear.mix(), "the rear in harness: the neck and the head only");
		assertTrue(rear.weight() <= 0.3 + 1e-6 && rear.weight() > 0.2, "a short rear at 30 %: " + rear.weight());
		assertEquals(0.6, rear.time(), 1e-4, "played faster");
		assertNull(full.react(CaravanGears.Reaction.NONE, CaravanGears.STOP));

		HorseGait bare = new HorseGait(new HorseGait.Speeds(), n -> n.equals("StandIdle") || n.equals("Walk") ? 1.0 : 0.0, 1L);
		assertEquals(HorseGait.TOSS, bare.react(CaravanGears.Reaction.UP, CaravanGears.SLOW));
		assertEquals(HorseGait.TOSS, bare.react(CaravanGears.Reaction.REAR, CaravanGears.FAST), "no rear: a toss");
		assertEquals(HorseGait.RAISE, bare.react(CaravanGears.Reaction.DOWN, CaravanGears.SLOW));
		assertEquals(HorseGait.RAISE, bare.react(CaravanGears.Reaction.STOP, CaravanGears.STOP));
	}

	@Test
	void theProceduralReactionsRaiseAndTossTheHead() {
		BbModel h = modsHorse();
		HorseRig rig = new HorseRig(h, 1.0, false);
		int neck = h.bonesByName.get("Neck").index;
		BbModel.Pose rest = h.newPose(), raised = h.newPose(), tossed = h.newPose();
		rig.pose(rest, List.of(new HorseGait.Layer("StandIdle", 0, 1)));
		rig.pose(raised, List.of(new HorseGait.Layer("StandIdle", 0, 1), new HorseGait.Layer(HorseGait.RAISE, 0.5f, 1f, HorseGait.MIX_NECK)));
		rig.pose(tossed, List.of(new HorseGait.Layer("StandIdle", 0, 1), new HorseGait.Layer(HorseGait.TOSS, 0.22f, 1f, HorseGait.MIX_NECK)));
		assertTrue(raised.rot[neck][2] < rest.rot[neck][2] - 10, "raised: the neck up (z down) " + raised.rot[neck][2]);
		assertTrue(tossed.rot[neck][2] < rest.rot[neck][2] - 10, "tossed: the head flung up first " + tossed.rot[neck][2]);
		// the head's top goes up: the skull higher than at rest
		BbModel.Bone skull = h.bonesByName.get("Skull");
		double[] c = HorseRig.centre(h, h.newPose(), "Skull");
		assertNotNull(c);
		double[] a = HorseRig.apply(rig.boneTransform(rest, skull), c), b = HorseRig.apply(rig.boneTransform(raised, skull), c);
		assertTrue(b[1] > a[1] + 0.05, "the head higher: " + a[1] + " -> " + b[1]);
	}

	@Test
	void aLongWaitBringsPawingNowAndThen() {
		java.util.Map<String, Double> all = new java.util.HashMap<>();
		for (String n : List.of("StandIdle", "Walk", "Pawning", "HeadShake")) {
			all.put(n, 1.125);
		}
		HorseGait g = new HorseGait(new HorseGait.Speeds(), n -> all.getOrDefault(n, 0.0), 5L);
		boolean pawed = false, early = false;
		for (int i = 0; i < 20 * 120; i++) {
			g.update(0, 0, 0.05);
			if ("Pawning".equals(g.extra())) {
				pawed = true;
				early |= g.restTime() < HorseGait.PAWING_AFTER;
			}
		}
		assertTrue(pawed, "two minutes at rest: it paws the ground");
		assertTrue(!early, "never before a long wait");
		assertNotEquals(0, g.restTime());
	}

	@Test
	void inHarnessTheReactionsTakeTheNeckTheHeadAndTheTailOnly() {
		BbModel h = modsHorse();
		HorseRig rig = new HorseRig(h, 1.0, false);
		boolean[] neck = rig.neckMask(), paw = rig.pawMask();
		for (String n : List.of("Neck", "NeckJoint1", "MainNeck1", "Head", "Skull", "Ears", "Tail", "Bone11")) {
			assertTrue(neck[h.bonesByName.get(n).index], n + " in the reactions' mask");
		}
		for (String n : List.of("Main", "Body", "FrontLeft", "FrontRight", "HoofFrontLeft", "BackLeft", "Bone4")) {
			assertTrue(!neck[h.bonesByName.get(n).index], n + " never taken from a reaction");
		}
		for (String n : List.of("FrontLeft", "FrontLeftLeg", "FrontLeftShin", "HoofFrontLeft", "Skull")) {
			assertTrue(paw[h.bonesByName.get(n).index], n + " pawing");
		}
		assertTrue(!paw[h.bonesByName.get("FrontRight").index] && !paw[h.bonesByName.get("Body").index], "pawing: the left foreleg only");
		// every reaction of the fallback horse, at its strongest: nothing but the mask moves (the body, the legs keep the gait)
		HorseGait.Speeds speeds = speeds(rig);
		for (CaravanGears.Reaction r : List.of(CaravanGears.Reaction.UP, CaravanGears.Reaction.REAR, CaravanGears.Reaction.DOWN,
				CaravanGears.Reaction.STOP)) {
			HorseGait gait = new HorseGait(speeds, n -> h.animations.containsKey(n) ? h.animations.get(n).length : 0, 3L);
			double v = r == CaravanGears.Reaction.STOP ? 0 : 0.12;
			for (int i = 0; i < 120; i++) {
				gait.update(v, 0, 1 / 60.0);
			}
			String anim = gait.react(r, r == CaravanGears.Reaction.UP ? CaravanGears.MEDIUM : r == CaravanGears.Reaction.REAR ? CaravanGears.FAST
					: r == CaravanGears.Reaction.DOWN ? CaravanGears.SLOW : CaravanGears.STOP);
			assertNotNull(anim, r.name());
			double peak = 0;
			for (int i = 0; i < 150; i++) {
				gait.update(v, 0, 1 / 60.0);
				List<HorseGait.Layer> layers = List.copyOf(gait.layers());
				HorseGait.Layer last = layers.get(layers.size() - 1);
				if (!anim.equals(last.animation())) {
					continue;
				}
				assertEquals(HorseGait.MIX_NECK, last.mix(), anim);
				peak = Math.max(peak, last.weight());
				BbModel.Pose with = h.newPose(), without = h.newPose();
				rig.pose(with, layers);
				rig.pose(without, layers.subList(0, layers.size() - 1));
				for (BbModel.Bone b : h.bones) {
					for (int a = 0; a < 3; a++) {
						if (Math.abs(with.rot[b.index][a] - without.rot[b.index][a]) > 1e-4) {
							assertTrue(neck[b.index], anim + " moves " + b.name);
						}
					}
				}
			}
			assertTrue(peak > 0.2, anim + " played (" + peak + ")");
			if (r == CaravanGears.Reaction.REAR) {
				assertTrue(peak <= HorseGait.REAR_PEAK + 1e-6, "the rear at 30 % at most: " + peak);
			}
		}
		// SlowDown at a full gallop: held at 0.6 at most
		HorseGait gallop = new HorseGait(speeds, n -> h.animations.containsKey(n) ? h.animations.get(n).length : 0, 4L);
		for (int i = 0; i < 300; i++) {
			gallop.update(0.4, 0, 1 / 60.0);
		}
		assertEquals("SlowDown", gallop.react(CaravanGears.Reaction.DOWN, CaravanGears.MEDIUM));
		double top = 0;
		for (int i = 0; i < 90; i++) {
			gallop.update(0.4, 0, 1 / 60.0);
			for (HorseGait.Layer l : gallop.layers()) {
				if (l.animation().equals("SlowDown")) {
					top = Math.max(top, l.weight());
				}
			}
		}
		assertTrue(top > 0.3 && top <= HorseGait.SLOW_DOWN_GALLOP_PEAK + 0.02, "SlowDown at the gallop: " + top);
	}
}
