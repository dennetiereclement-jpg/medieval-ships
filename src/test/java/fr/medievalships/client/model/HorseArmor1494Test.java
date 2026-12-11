package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.Test;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseGait;

/**
 * The bardings' fourth pass (1.49.4, team C): the bell of the skirts (written flared, lower at the knees and the hocks than
 * under the belly), the pans by the legs opening as each leg comes forward, the flutter at speed, the harness in the
 * barding's colours, the crest, the level of detail.
 */
class HorseArmor1494Test {
	static final int PLAIN = 0xFF4A3322;

	@Test
	void theReinsTakeTheBardingsLeather() {
		Set<Integer> seen = new HashSet<>();
		for (CaravanType t : CaravanType.ALL) {
			int c = ArmorTrim.reinColor(t.id(), PLAIN);
			assertEquals(0xFF, c >>> 24, t.id() + ": opaque");
			assertNotEquals(PLAIN, c, t.id() + ": its own leather");
			seen.add(c);
		}
		assertEquals(CaravanType.ALL.size(), seen.size(), "ten leathers");
		assertEquals(PLAIN, ArmorTrim.reinColor(null, PLAIN), "no barding: the plain reins");
		assertEquals(PLAIN, ArmorTrim.reinColor("nothing", PLAIN));
	}

	/** Each pan's bottom (raw pixels) and its bell's tilt (degrees, outwards), from its element. */
	record Hem(String name, double x, double bottom, double tilt) {
	}

	static Hem hem(JsonObject e) {
		double[] f = HorseArmorClothTest.from(e), t = HorseArmorClothTest.to(e), r = HorseArmorClothTest.rotation(e);
		double len = Math.abs(t[1] - f[1]), top = Math.max(f[1], t[1]);
		return new Hem(e.get("name").getAsString(), (f[0] + t[0]) / 2, top - len * Math.cos(Math.toRadians(r[0])), Math.abs(r[0]));
	}

	@Test
	void theSkirtsHangAsABellLowerByTheLegs() {
		int seen = 0;
		for (CaravanType t : CaravanType.ALL) {
			JsonObject json = HorseArmorClothTest.armor(t);
			if (json == null) {
				continue;
			}
			seen++;
			double front = 0, belly = Double.MAX_VALUE, back = 0, tFront = 0, tBelly = 90, tBack = 0;
			for (JsonElement el : json.getAsJsonArray("elements")) {
				JsonObject e = el.getAsJsonObject();
				if (!e.get("name").getAsString().startsWith("pan_g")) {
					continue;
				}
				Hem h = hem(e);
				assertTrue(h.tilt() >= 8 && h.tilt() <= 20, h.name() + ": a bell, flared " + h.tilt());
				if (h.x() < -15) {
					front = Math.max(front, 30 - h.bottom());
					tFront = Math.max(tFront, h.tilt());
				} else if (h.x() > 13) {
					back = Math.max(back, 30 - h.bottom());
					tBack = Math.max(tBack, h.tilt());
				} else if (Math.abs(h.x() + 1) < 2) {
					belly = Math.min(belly, 30 - h.bottom());
					tBelly = Math.min(tBelly, h.tilt());
				}
			}
			// depths below y 30: the hem lower (deeper) at the knee and the hock than under the belly
			assertTrue(front > belly + 0.8, t.id() + ": lower at the knees " + front + " than under the belly " + belly);
			assertTrue(back > belly + 0.6, t.id() + ": lower at the hocks " + back + " than under the belly " + belly);
			assertTrue(tFront > tBelly + 3 && tBack > tBelly + 2, t.id() + ": the bell opens more by the legs");
		}
		Assumptions.assumeTrue(seen > 0, "the armours are not there");
	}

	@Test
	void thePansByALegOpenAsItComesForwardWithinTheirBounds() {
		JsonObject json = HorseArmorClothTest.armor(CaravanType.ROYALE);
		Assumptions.assumeTrue(json != null);
		List<ArmorCloth.Pan> pans = ArmorCloth.pans(new BbModel(json, null, null, true));
		double[] still = new double[2], open = new double[2];
		double[] legs = new double[ArmorCloth.LEGS];
		int opened = 0;
		for (ArmorCloth.Pan p : pans) {
			int leg = ArmorCloth.legOf(p);
			java.util.Arrays.fill(legs, 0);
			ArmorCloth.angles(p, 6, 0, 0, 0, 0, 1, 0, 0, legs, still);
			if (leg >= 0) {
				legs[leg] = 30;
			}
			ArmorCloth.angles(p, 6, 0, 0, 0, 0, 1, 0, 0, legs, open);
			if (ArmorCloth.legWeight(p) > 0.5) {
				assertTrue(Math.abs(open[0]) > Math.abs(still[0]) + 1, p.bone().name + " opens for its leg: " + still[0] + " -> " + open[0]);
				opened++;
			} else if (leg < 0) {
				assertEquals(still[0], open[0], 1e-12, p.bone().name + ": under the belly, no leg");
			}
			// the leg going back does not close it in
			java.util.Arrays.fill(legs, -40);
			ArmorCloth.angles(p, 6, 0, 0, 0, 0, 1, 0, 0, legs, open);
			assertEquals(still[0], open[0], 1e-12, p.bone().name + ": a leg going back changes nothing");
			// whatever the legs, the flutter and the swing: outwards only, within the angles the armours were checked at
			double most = p.front() ? ArmorCloth.MAX_FLARE * ArmorCloth.FRONT_FLARE : ArmorCloth.MAX_FLARE;
			for (double l : new double[] {0, 25, 90, 400}) {
				java.util.Arrays.fill(legs, l);
				for (double clock = 0; clock < 3; clock += 0.1) {
					ArmorCloth.angles(p, ArmorCloth.MAX_FLARE, ArmorCloth.MIN_TRAIL, 12, 9, clock / 3, 2, ArmorCloth.MAX_FLUTTER, clock, legs, open);
					assertTrue(open[0] * p.side() <= 1e-9, "outwards only");
					assertTrue(Math.abs(open[0]) <= most + 1e-9, p.bone().name);
					assertTrue(open[1] >= ArmorCloth.MIN_TRAIL - 1e-9 && open[1] <= ArmorCloth.MAX_TRAIL + 1e-9, p.bone().name);
				}
			}
		}
		assertTrue(opened >= 8, "the pans by the four legs: " + opened);
	}

	@Test
	void theClothFluttersAtTheGallopNotAtRest() {
		ArmorCloth.Swing s = new ArmorCloth.Swing();
		for (int i = 0; i < 100; i++) {
			s.update(0.05, 0, 0, 0, 0, 0, 0, 0);
		}
		assertEquals(0, s.flutter(), 1e-9, "still at rest");
		double clock = s.clock();
		for (int i = 0; i < 200; i++) {
			s.update(0.05, 0.3, 0, 0, 0, 0, 1, i * 0.1);
		}
		assertTrue(s.flutter() > 0.8 * ArmorCloth.MAX_FLUTTER && s.flutter() <= ArmorCloth.MAX_FLUTTER + 1e-9, "flutters: " + s.flutter());
		assertTrue(s.clock() > clock, "its clock runs");
		ArmorCloth.Swing w = new ArmorCloth.Swing();
		for (int i = 0; i < 200; i++) {
			w.update(0.05, 0.05, 0, 0, 1, 0, 0, i * 0.05);
		}
		assertTrue(w.flutter() < 0.05, "a walk ripples (the beat), it does not flutter: " + w.flutter());
		assertTrue(w.beat() > 2, "the walk's ripple: " + w.beat());
		s.rest();
		assertEquals(0, s.flutter(), 1e-12);
	}

	@Test
	void theModsHorseTellsHowFarEachLegSwings() {
		JsonObject horseJson = CaravanModelTest.resource("/assets/medievalships/models/entity/caravane_cheval.bbmodel");
		Assumptions.assumeTrue(horseJson != null, "the mod's horse is not there");
		BbModel h = new BbModel(horseJson, null, null);
		HorseRig rig = new HorseRig(h, 1.0, false);
		BbModel.Pose pose = h.newPose();
		rig.pose(pose, List.of(new HorseGait.Layer("StandIdle", 0, 1)));
		for (int l = 0; l < ArmorCloth.LEGS; l++) {
			assertTrue(Math.abs(rig.legSwing1494(pose, l)) < 6, "standing: leg " + l + " " + rig.legSwing1494(pose, l));
		}
		Assumptions.assumeTrue(h.animations.containsKey("Gallop"));
		double len = h.animations.get("Gallop").length;
		double[] lo = new double[4], hi = new double[4];
		for (int k = 0; k < 24; k++) {
			rig.pose(pose, List.of(new HorseGait.Layer("Gallop", (float) (len * k / 24), 1)));
			for (int l = 0; l < 4; l++) {
				double v = rig.legSwing1494(pose, l);
				lo[l] = Math.min(lo[l], v);
				hi[l] = Math.max(hi[l], v);
			}
		}
		for (int l = 0; l < 4; l++) {
			assertTrue(hi[l] > 8 && lo[l] < -8, "leg " + l + " swings forward and back at the gallop: " + lo[l] + " .. " + hi[l]);
		}
		assertEquals(0, rig.legSwing1494(pose, 7), 1e-12, "no such leg");
	}

	@Test
	void everyBardingWearsACrestAndHasALighterLevelOfDetail() {
		int seen = 0;
		for (CaravanType t : CaravanType.ALL) {
			JsonObject json = HorseArmorClothTest.armor(t);
			if (json == null) {
				continue;
			}
			seen++;
			assertTrue(ArmorTrim.crest(json), t.id() + ": a crest on its headstall");
			JsonObject lod = ArmorTrim.lod(json);
			int all = json.getAsJsonArray("elements").size(), kept = lod.getAsJsonArray("elements").size();
			assertTrue(kept < all, t.id());
			assertEquals(all, json.getAsJsonArray("elements").size(), t.id() + ": the file's own JSON kept");
			Set<String> names = new HashSet<>();
			for (JsonElement e : lod.getAsJsonArray("elements")) {
				names.add(e.getAsJsonObject().get("name").getAsString());
			}
			assertEquals(40, names.stream().filter(n -> n.startsWith(BbModel.PAN_PREFIX)).count(), t.id() + ": the skirts kept");
			assertFalse(names.stream().anyMatch(n -> n.startsWith("bride_") || n.startsWith("clochette")), t.id() + ": the small pieces left out");
			assertTrue(names.contains("caparacon_g") && names.contains("caparacon_d"), t.id());
			BbModel full = new BbModel(json, null, null, true), light = new BbModel(lod, null, null, false);
			assertTrue(light.quadCount() < full.quadCount() * 0.92, t.id() + ": lighter " + light.quadCount() + " / " + full.quadCount());
			assertFalse(light.bonesByName.keySet().stream().anyMatch(n -> n.startsWith(BbModel.PAN_PREFIX)), t.id() + ": its skirts baked as written");
			assertTrue(ArmorCloth.pans(light).isEmpty(), t.id());
		}
		Assumptions.assumeTrue(seen > 0, "the armours are not there");
	}
}
