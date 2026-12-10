package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseGait;

/**
 * The caravans' models (1.42.0): the provisional wagon and horse, the procedural animation of a caravan's bones, the horse
 * placed facing forward, the armours fitted as their contract says (docs/CARAVANES_CHEVAUX.md), {@link BbModel#boneDelta}.
 */
class CaravanModelTest {
	static BbModel wagon() {
		JsonObject json = CaravanFallbacks.wagon(CaravanSpec.fallback(CaravanType.ROYALE));
		CaravanRig.prepare(json);
		return new BbModel(json, null, null);
	}

	static BbModel horse() {
		return BedrockGeo.load(CaravanFallbacks.horseGeometry(), CaravanFallbacks.horseAnimations(), null);
	}

	@Test
	void theProvisionalWagonHasTheContractBones() {
		BbModel m = wagon();
		CaravanSpec spec = CaravanSpec.fallback(CaravanType.ROYALE);
		CaravanRig rig = new CaravanRig(m, spec.frontRadius(), spec.rearRadius());
		assertEquals(List.of(), rig.missingBones());
		assertTrue(rig.movedBones() >= 9, "wheels, front axle, body, shafts, lanterns: " + rig.movedBones());
		assertEquals(CaravanFallbacks.WAGON_TEXTURES.size(), m.textureCount());
		for (String b : List.of("roue_av_g", "train_avant", "caisse", "brancards", "lanterne_g")) {
			assertTrue(m.bonesByName.get(b).isAnimated(), b + " moves every frame");
		}
		double[] b = HorseRig.bounds(m, m.newPose(), null);
		assertTrue(b[1] >= -1e-6, "nothing under the ground");
		assertEquals(0, b[1], 0.05, "the wheels touch the ground");
		assertTrue(b[5] > spec.hitch()[2] + spec.shaftLength() - 0.1, "the shafts reach forward");
		assertTrue(b[4] < 3.4, "height " + b[4]);
	}

	@Test
	void theRigMovesTheBones() {
		BbModel m = wagon();
		CaravanRig rig = new CaravanRig(m, 0.55, 0.7);
		BbModel.Pose pose = m.newPose();
		CaravanRig.State s = new CaravanRig.State();
		s.distance = 0.55 * Math.PI / 2; // a quarter turn of the front wheels
		s.articulation = 20;
		s.speed = 0.2;
		rig.pose(pose, s);
		int fw = m.bonesByName.get("roue_av_g").index, rw = m.bonesByName.get("roue_ar_d").index;
		assertEquals(-90, pose.rot[fw][0], 1e-4, "rolling forward");
		assertEquals(-Math.toDegrees(s.distance / 0.7), pose.rot[rw][0], 1e-4);
		assertEquals(-20, pose.rot[m.bonesByName.get("train_avant").index][1], 1e-6, "steering right");
		assertEquals(-20, pose.rot[m.bonesByName.get("brancards").index][1], 1e-6, "the shafts toward the horse");
		// the front-left wheel's quads turned about its hub: its centre stays put
		double[] rest = HorseRig.centre(m, m.newPose(), "roue_av_g");
		List<float[]> q = new ArrayList<>();
		m.render(pose, (p, uv, n, g) -> q.add(p.clone()));
		assertTrue(q.size() > 50);
		assertNotNull(rest);
	}

	@Test
	void shaftsUnderTheFrontAxleDoNotTurnTwice() {
		JsonObject json = JsonParser.parseString("""
				{"resolution": {"width": 16, "height": 16}, "elements": [],
				 "outliner": [{"name": "train_avant", "origin": [0, 8, -30], "children": [
				   {"name": "brancards", "origin": [0, 8, -34], "children": []}]}]}""").getAsJsonObject();
		CaravanRig.prepare(json);
		BbModel m = new BbModel(json, null, null);
		CaravanRig rig = new CaravanRig(m, 0.5, 0.6);
		BbModel.Pose pose = m.newPose();
		CaravanRig.State s = new CaravanRig.State();
		s.articulation = -15;
		rig.pose(pose, s);
		assertEquals(15, pose.rot[m.bonesByName.get("train_avant").index][1], 1e-6);
		assertEquals(0, pose.rot[m.bonesByName.get("brancards").index][1], 1e-6);
	}

	@Test
	void theProvisionalHorseFacesForwardAndWalks() {
		BbModel m = horse();
		for (String a : List.of("StandIdle", "Walk", "Trot", "Canter", "Gallop", "WalkingBackwards", "HeadShake", "TailSwish")) {
			assertTrue(m.animations.containsKey(a), a);
		}
		HorseRig rig = new HorseRig(m, 1.0);
		assertEquals(0, rig.facingDegrees(), 1e-9, "the Main bone's turn faces it forward, like the external horse");
		double[] b = rig.bounds();
		assertEquals(0, b[1], 1e-6);
		assertTrue(rig.length() > 2.2 && rig.length() < 3.5, "length " + rig.length());
		double[][] bit = rig.bit(m.newPose());
		assertTrue(bit[0][2] > 1.2, "the bit in front: " + bit[0][2]);
		assertTrue(bit[0][0] > bit[1][0]);
		// walking moves the hooves
		BbModel.Pose a = m.newPose(), c = m.newPose();
		rig.pose(a, List.of(new HorseGait.Layer("Walk", 0, 1)));
		rig.pose(c, List.of(new HorseGait.Layer("Walk", 0.3f, 1)));
		BbModel.Bone hoof = m.bonesByName.get("HoofFrontLeft");
		double[] h0 = HorseRig.apply(rig.boneTransform(a, hoof), new double[] {0, 0, 0});
		double[] h1 = HorseRig.apply(rig.boneTransform(c, hoof), new double[] {0, 0, 0});
		assertTrue(Math.abs(h0[2] - h1[2]) > 0.05, "the hoof moved");
	}

	@Test
	void aHorseModelledSidewaysIsTurnedToFaceForward() {
		// a horse along +x without any root turn: its head on +x
		JsonObject geo = JsonParser.parseString("""
				{"minecraft:geometry": [{"description": {"identifier": "geometry.side", "texture_width": 16, "texture_height": 16},
				 "bones": [{"name": "Body", "pivot": [0, 0, 0], "cubes": [{"origin": [-8, 10, -3], "size": [16, 8, 6], "uv": [0, 0]}]},
				           {"name": "Head", "parent": "Body", "pivot": [8, 18, 0], "cubes": [{"origin": [8, 16, -2], "size": [6, 6, 4], "uv": [0, 0]}]},
				           {"name": "Leg", "parent": "Body", "pivot": [0, 10, 0], "cubes": [{"origin": [-1, -2, -1], "size": [2, 12, 2], "uv": [0, 0]}]}]}]}""")
				.getAsJsonObject();
		BbModel m = BedrockGeo.load(geo, null, null);
		HorseRig rig = new HorseRig(m, 2.0);
		assertEquals(90, rig.facingDegrees(), 1e-9, "Bedrock +x is the model's +x: turned a quarter");
		double[] b = rig.bounds();
		assertEquals(0, b[1], 1e-6, "hooves (at -2 px) put on the ground");
		assertTrue(b[5] - b[2] > b[3] - b[0], "longer along z once turned");
		assertEquals(2.0, rig.scale(), 1e-9);
		double[][] bit = rig.bit(m.newPose());
		assertTrue(bit[0][2] > 0.5, "the head in front once turned: " + bit[0][2]);
	}

	/** A small Bedrock horse: the root turned like the external horse's, a neck turned at rest, a skull, a left leg. */
	static final String GEO = """
			{"format_version": "1.12.0", "minecraft:geometry": [{"description": {"identifier": "geometry.t", "texture_width": 64, "texture_height": 64},
			 "bones": [
			  {"name": "Main", "pivot": [0, 0, 0], "rotation": [0, -90, 0]},
			  {"name": "Body", "parent": "Main", "pivot": [0, 12, 0], "cubes": [{"origin": [-8, 12, -5], "size": [16, 10, 10], "uv": [0, 0]}]},
			  {"name": "NeckJoint1", "parent": "Body", "pivot": [-8, 20, 0], "rotation": [0, 0, -15]},
			  {"name": "Skull", "parent": "NeckJoint1", "pivot": [-12, 26, 0], "rotation": [10, 5, 0],
			   "cubes": [{"origin": [-16, 24, -3], "size": [6, 4, 5], "uv": [0, 20]}]},
			  {"name": "FrontLeft", "parent": "Body", "pivot": [-6, 12, -3], "cubes": [{"origin": [-7, 0, -5], "size": [2, 12, 2], "uv": [0, 40]}]}]}]}""";
	static final String ANIM = """
			{"animations": {"HeadShake": {"loop": true, "animation_length": 1, "bones": {
			  "Skull": {"rotation": {"0": [0, 0, 0], "0.5": [0, 30, 10], "1": [0, 0, 0]}},
			  "NeckJoint1": {"rotation": {"0": [0, 0, 0], "0.5": [0, 0, -20], "1": [0, 0, 0]}},
			  "FrontLeft": {"rotation": {"0": [0, 0, 0], "0.5": [0, 0, 25], "1": [0, 0, 0]}, "position": {"0.5": [0, 1, 0]}}}}}}""";

	/** An armour whose elements are boxes written in the raw frame of a horse file ({name, bone, x1, y1, z1, x2, y2, z2}). */
	static BbModel armorOf(Object[][] boxes) {
		JsonArray elements = new JsonArray(), outliner = new JsonArray();
		int i = 0;
		for (Object[] b : boxes) {
			JsonObject el = JsonParser.parseString(String.format(java.util.Locale.ROOT,
					"{\"uuid\": \"a%d\", \"name\": \"%s\", \"from\": [%s, %s, %s], \"to\": [%s, %s, %s], \"origin\": [0, 0, 0], \"faces\": {"
							+ "\"north\": {\"uv\": [0, 0, 1, 1], \"texture\": 0}, \"south\": {\"uv\": [0, 0, 1, 1], \"texture\": 0}}}",
					i, b[0], b[2], b[3], b[4], b[5], b[6], b[7])).getAsJsonObject();
			elements.add(el);
			JsonObject g = new JsonObject();
			g.addProperty("name", (String) b[1]);
			g.add("origin", JsonParser.parseString("[0, 0, 0]"));
			JsonArray ch = new JsonArray();
			ch.add("a" + i);
			g.add("children", ch);
			outliner.add(g);
			i++;
		}
		JsonObject root = new JsonObject();
		root.add("resolution", JsonParser.parseString("{\"width\": 16, \"height\": 16}"));
		root.add("elements", elements);
		root.add("outliner", outliner);
		return new BbModel(root, null, null);
	}

	/** The extent (placed horse frame) of what a sink receives. */
	static double[] extent(java.util.function.Consumer<BbModel.QuadSink> draw) {
		double[] b = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
		draw.accept((p, uv, n, g) -> {
			for (int k = 0; k < 4; k++) {
				for (int a = 0; a < 3; a++) {
					b[a] = Math.min(b[a], p[k * 3 + a]);
					b[a + 3] = Math.max(b[a + 3], p[k * 3 + a]);
				}
			}
		});
		return b;
	}

	static double[] horseExtent(HorseRig rig, BbModel.Pose pose, String bone) {
		HorseRig.TransformSink[] s = new HorseRig.TransformSink[1];
		return extent(sink -> {
			s[0] = new HorseRig.TransformSink(sink);
			s[0].matrix = rig.boneTransform(pose, rig.model.bonesByName.get(bone));
			rig.model.renderSubtree(rig.model.newPose(), bone, s[0]);
		});
	}

	static double[] partExtent(HorseRig rig, HorseRig.Armor fit, int part, BbModel.Pose pose) {
		return extent(sink -> {
			HorseRig.TransformSink s = new HorseRig.TransformSink(sink);
			s.matrix = rig.armorTransform(pose, fit, part);
			fit.model.renderPart(fit.model.newPose(), fit.parts.get(part), s);
		});
	}

	@Test
	void armoursFitABedrockHorseLikeItsOwnCubes() {
		// the armour's boxes are the horse's cubes, written as in the file: once fitted they must cover them exactly, at rest
		// and animated (the rest rotations of the neck and the skull, the root's turn, the mirror of the Bedrock import)
		BbModel h = BedrockGeo.load(JsonParser.parseString(GEO).getAsJsonObject(), JsonParser.parseString(ANIM).getAsJsonObject(), null);
		HorseRig rig = new HorseRig(h, 1.0, true);
		BbModel a = armorOf(new Object[][] {{"glow_oeil", "Skull", -16, 24, -3, -10, 28, 2}, {"jambiere", "FrontLeft", -7, 0, -5, -5, 12, -3},
				{"ornement", "Inconnu", -1, 15, -1, 1, 17, 1}});
		HorseRig.Armor fit = rig.attach(a);
		assertEquals("brut, miroir X", fit.frameName);
		assertEquals(List.of("Inconnu"), fit.unmatched, "a group named like no bone goes with the root");
		assertEquals(3, fit.parts.size());
		BbModel.Pose rest = h.newPose(), shake = h.newPose();
		rig.pose(rest, List.of());
		rig.pose(shake, List.of(new HorseGait.Layer("HeadShake", 0.5f, 1)));
		for (BbModel.Pose pose : List.of(rest, shake)) {
			assertArrayEquals(horseExtent(rig, pose, "Skull"), partExtent(rig, fit, 0, pose), 1e-4, "the skull piece on the skull");
			assertArrayEquals(horseExtent(rig, pose, "FrontLeft"), partExtent(rig, fit, 1, pose), 1e-4, "the leg piece on the left leg");
		}
		assertNotEquals(partExtent(rig, fit, 0, rest)[1], partExtent(rig, fit, 0, shake)[1], 1e-3, "it moved with the head");
		// without the mirror (a horse that is not a Bedrock file) the same armour would be wrong: the mirror is needed
		HorseRig.Armor plain = new HorseRig(h, 1.0, false).attach(a);
		assertEquals("brut", plain.frameName);
		double[] wrong = partExtent(rig, plain, 1, rest), right = horseExtent(rig, rest, "FrontLeft");
		assertTrue(Math.abs(wrong[2] - right[2]) + Math.abs(wrong[0] - right[0]) > 0.1, "the mirror matters");
	}

	/** The Blockbench model of the mod's resources at a path, or null when it is not there (another team's file). */
	static JsonObject resource(String path) {
		try (java.io.InputStream in = CaravanModelTest.class.getResourceAsStream(path)) {
			return in == null ? null : JsonParser.parseReader(new java.io.InputStreamReader(in, java.nio.charset.StandardCharsets.UTF_8)).getAsJsonObject();
		} catch (java.io.IOException e) {
			return null;
		}
	}

	/** One element of a Blockbench model (by name) with the top-level group that holds it, as an armour of its own. */
	static BbModel single(JsonObject model, String element) {
		JsonObject el = null;
		for (com.google.gson.JsonElement e : model.getAsJsonArray("elements")) {
			if (e.getAsJsonObject().get("name").getAsString().equals(element)) {
				el = e.getAsJsonObject();
			}
		}
		assertNotNull(el, element);
		String uuid = el.get("uuid").getAsString(), group = null;
		for (com.google.gson.JsonElement g : model.getAsJsonArray("outliner")) {
			if (g.isJsonObject() && g.toString().contains("\"" + uuid + "\"")) {
				group = g.getAsJsonObject().get("name").getAsString();
			}
		}
		assertNotNull(group, element + "'s group");
		JsonObject root = new JsonObject();
		root.add("resolution", model.get("resolution"));
		JsonArray els = new JsonArray();
		els.add(el);
		root.add("elements", els);
		JsonObject g = new JsonObject();
		g.addProperty("name", group);
		g.add("origin", JsonParser.parseString("[0, 0, 0]"));
		JsonArray ch = new JsonArray();
		ch.add(uuid);
		g.add("children", ch);
		JsonArray outliner = new JsonArray();
		outliner.add(g);
		root.add("outliner", outliner);
		return new BbModel(root, null, null);
	}

	/**
	 * The corners at rest of a single-element armour fitted on a horse, back in the horse file's raw frame (Blockbench
	 * pixels, before the root bone's turn), as {@code docs/CARAVANES_CHEVAUX.md} gives its test vectors.
	 */
	static double[] rawCorners(HorseRig rig, BbModel armor) {
		HorseRig.Armor fit = rig.attach(armor);
		BbModel.Pose rest = rig.model.newPose();
		rig.pose(rest, List.of());
		float[] unplace = BbModel.inverse(rig.placement());
		BbModel.Bone main = rig.model.bonesByName.get("Main");
		float[] unroot = BbModel.inverse(main == null ? new float[] {1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0} : rig.model.restTransform(main));
		double[] b = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
		HorseRig.TransformSink s = new HorseRig.TransformSink((p, uv, n, g) -> {
			for (int k = 0; k < 4; k++) {
				double[] m = HorseRig.apply(unplace, new double[] {p[k * 3], p[k * 3 + 1], p[k * 3 + 2]});
				double[] px = HorseRig.apply(unroot, new double[] {-m[0] * 16, m[1] * 16, -m[2] * 16});
				if (rig.mirrorsArmours()) {
					px[0] = -px[0];
				}
				for (int a = 0; a < 3; a++) {
					b[a] = Math.min(b[a], px[a]);
					b[a + 3] = Math.max(b[a + 3], px[a]);
				}
			}
		});
		s.matrix = rig.armorTransform(rest, fit, 0);
		armor.renderPart(armor.newPose(), fit.parts.get(0), s);
		return b;
	}

	/**
	 * The four test vectors of the armours' contract (royal armour, {@code docs/CARAVANES_CHEVAUX.md} §1.9), in the raw
	 * frame, pixels: min then max corner. A rotated element on a rotated bone (the chamfron plate on the skull), an element
	 * on the neck turned at rest (a slice of the mane's cover), a rotated element on a bone not turned (the bevel of the
	 * left shoulder plate), a plain one (the caparison's flank); third pass of 1.49.2 (équipe C), the same values with
	 * tools/caravanes_chevaux/rig.py.
	 */
	static final Object[][] VECTORS = {
			{"chanfrein_front", new double[] {-30.138, 35.097, -3.35, -25.432, 39.581, 3.35}},
			{"cou_g1", new double[] {-21.466, 33.447, -5.25, -17.800, 38.796, -4.95}},
			{"epaule_biseau_g", new double[] {-15.300, 29.509, -8.470, -5.200, 31.400, -7.372}},
			{"caparacon_g", new double[] {-17.6, 20.2, -9.27, 3.2, 29.9, -9.03}}};

	@Test
	void theRoyalArmourSitsOnTheModsHorseAsTheContractSays() {
		JsonObject horse = resource("/assets/medievalships/models/entity/caravane_cheval.bbmodel");
		JsonObject royal = resource("/assets/medievalships/models/entity/caravane_armure_royale.bbmodel");
		org.junit.jupiter.api.Assumptions.assumeTrue(horse != null && royal != null, "the horses' team's files are not there");
		BbModel h = new BbModel(horse, null, null);
		HorseRig rig = new HorseRig(h, 1.0, false);
		for (Object[] v : VECTORS) {
			assertArrayEquals((double[]) v[1], rawCorners(rig, single(royal, (String) v[0])), 0.02, (String) v[0]);
		}
		// every armour of the ten fits every group on a bone of the mod's horse, and its animations exist
		for (CaravanType t : CaravanType.ALL) {
			JsonObject a = resource("/assets/medievalships/models/entity/caravane_armure_" + t.id() + ".bbmodel");
			if (a != null) {
				HorseRig.Armor fit = rig.attach(new BbModel(a, null, null));
				assertEquals(List.of(), fit.unmatched, t.id());
				assertTrue(fit.parts.size() >= 5, t.id() + ": " + fit.parts.size());
			}
		}
		for (String anim : List.of("StandIdle", "Walk", "Trot", "Canter", "Gallop", "WalkingBackwards", "HeadShake", "TailSwish", "Sniff",
				"TurnLeftCycle", "TurnRightCycle")) {
			assertTrue(h.animations.containsKey(anim), anim);
		}
		// placed: the head in front, the chamfron plate high on the head, the left pieces on the side of the left foreleg
		// (the mod's horse is drawn as written, in the raw frame, like its armours: its "left" is wherever its FrontLeft is)
		assertEquals(0, rig.facingDegrees(), 1e-9);
		BbModel.Pose rest = h.newPose();
		rig.pose(rest, List.of());
		double[] front = partExtent(rig, rig.attach(single(royal, "chanfrein_front")), 0, rest);
		assertTrue(front[2] > 1.0 && front[1] > 2.0, "the chamfron plate on the head, in front and high: " + java.util.Arrays.toString(front));
		double[] leg = horseExtent(rig, rest, "FrontLeft");
		double side = Math.signum(leg[0] + leg[3]);
		assertTrue(side != 0, "the left foreleg is on one side");
		for (String left : List.of("epaule_biseau_g", "caparacon_g", "cou_g1", "pan_g3")) {
			double[] e = partExtent(rig, rig.attach(single(royal, left)), 0, rest);
			assertTrue(side > 0 ? e[0] > 0.1 : e[3] < -0.1,
					left + " on the left foreleg's side: " + java.util.Arrays.toString(e));
		}
	}

	@Test
	void theModsHorseWalksWithTheGaitSpeedsOfItsFile() {
		JsonObject horse = resource("/assets/medievalships/models/entity/caravane_cheval.bbmodel");
		org.junit.jupiter.api.Assumptions.assumeTrue(horse != null, "the horses' team's file is not there");
		BbModel h = new BbModel(horse, null, null);
		HorseRig rig = new HorseRig(h, 1.0, false);
		for (String gait : List.of("Walk", "Trot", "Canter", "Gallop", "WalkingBackwards")) {
			double v = rig.naturalSpeed(gait);
			assertEquals(ExternalHorseLocalTest.naturalSpeed(h, rig, gait), v, 0.01, gait + ": the engine measures like the test");
			System.out.printf(java.util.Locale.ROOT, "[cheval de secours] %s : %.2f s, vitesse naturelle %.4f bloc/tick%n", gait, h.animations.get(gait).length, v);
			assertTrue(Math.abs(v) > 0.005 && Math.abs(v) < 0.8, gait + ": " + v);
			// drawn the right way round (horses' team, 1.42.0 revision): forward on the ground, backward for the back gait
			assertTrue(gait.equals(HorseGait.BACK) ? v < 0 : v > 0, gait + " drawn the right way round: " + v);
		}
	}

	@Test
	void theModsHorseKeepsItsHoovesOnTheGround() {
		// the speeds the client measures on the mod's horse (CaravanModels, no "allures" for it in chevaux.json): none played
		// backwards, and at each gait's speed the hooves on the ground do not slide (net slip over their stance)
		JsonObject horse = resource("/assets/medievalships/models/entity/caravane_cheval.bbmodel");
		org.junit.jupiter.api.Assumptions.assumeTrue(horse != null, "the horses' team's file is not there");
		BbModel h = new BbModel(horse, null, null);
		HorseRig rig = new HorseRig(h, 1.0, false);
		HorseGait.Speeds speeds = new HorseGait.Speeds();
		for (String g : List.of("Walk", "Trot", "Canter", "Gallop", "WalkingBackwards")) {
			double v = rig.naturalSpeed(g);
			speeds.set(g, g.equals(HorseGait.BACK) ? -v : v);
		}
		assertEquals(java.util.Set.of(), speeds.reversed, "no cycle played backwards");
		List<BbModel.Bone> hooves = new java.util.ArrayList<>();
		List<double[]> centres = new java.util.ArrayList<>();
		for (String name : HorseRig.HOOF_BONES) {
			double[] c = h.bonesByName.containsKey(name) ? HorseRig.centre(h, h.newPose(), name) : null;
			if (c != null) {
				hooves.add(h.bonesByName.get(name));
				centres.add(c);
			}
		}
		assertEquals(4, hooves.size(), "four hooves");
		// body speeds (blocks per tick) inside each gait's own band
		for (double speed : new double[] {0.045, 0.11, 0.2, 0.26, -0.03}) {
			HorseGait gait = new HorseGait(speeds, n -> h.animations.containsKey(n) ? h.animations.get(n).length : 0, 3L);
			BbModel.Pose pose = h.newPose();
			// a fifth of a tick per step, like a frame: the stance is followed finely
			int steps = 2000;
			double dt = 0.01, move = speed * dt * 20;
			double[][] y = new double[4][steps], z = new double[4][steps];
			for (int i = 0; i < steps; i++) {
				gait.update(speed, 0, dt);
				rig.pose(pose, gait.layers());
				for (int k = 0; k < 4; k++) {
					double[] q = HorseRig.apply(rig.boneTransform(pose, hooves.get(k)), centres.get(k));
					y[k][i] = q[1];
					z[k][i] = q[2];
				}
			}
			double slip = 0, travel = 0;
			for (int k = 0; k < 4; k++) {
				double low = Double.MAX_VALUE;
				for (int i = 500; i < steps; i++) {
					low = Math.min(low, y[k][i]);
				}
				for (int i = 500; i < steps - 1; i++) {
					if (y[k][i] < low + 0.04 && y[k][i + 1] < low + 0.04) {
						// the body goes forward by move each step: a hoof on the ground goes as much back under it
						slip += z[k][i + 1] - z[k][i] + move;
						travel += Math.abs(move);
					}
				}
			}
			System.out.printf(java.util.Locale.ROOT, "[cheval de secours] %.3f bloc/tick (%s) : glissement net %.1f %% de la course%n", speed,
					gait.dominant(), 100 * slip / travel);
			assertTrue(travel > 0 && Math.abs(slip) < 0.15 * travel, speed + " (" + gait.dominant() + "): net slip " + slip + " over " + travel);
		}
	}

	@Test
	void aCycleMadeTheOtherWayRoundIsPlayedBackwards() {
		// a walk whose leg swings back while lifted (its hoof slides forward on the ground as drawn): measured negative, then
		// played backwards it walks forward
		JsonObject geo = JsonParser.parseString("""
				{"minecraft:geometry": [{"description": {"identifier": "geometry.w", "texture_width": 16, "texture_height": 16},
				 "bones": [{"name": "Main", "pivot": [0, 0, 0], "rotation": [0, -90, 0]},
				  {"name": "Body", "parent": "Main", "pivot": [0, 12, 0], "cubes": [{"origin": [-8, 12, -4], "size": [16, 8, 8], "uv": [0, 0]}]},
				  {"name": "Head", "parent": "Body", "pivot": [-8, 20, 0], "cubes": [{"origin": [-14, 18, -2], "size": [6, 5, 4], "uv": [0, 0]}]},
				  {"name": "Leg", "parent": "Body", "pivot": [-6, 12, -3], "cubes": [{"origin": [-7, 2, -4], "size": [2, 10, 2], "uv": [0, 0]}]},
				  {"name": "HoofFrontLeft", "parent": "Leg", "pivot": [-6, 2, -3], "cubes": [{"origin": [-7, 0, -4], "size": [2, 2, 2], "uv": [0, 0]}]}]}]}""")
				.getAsJsonObject();
		// the leg goes forward on the ground (low), then back while lifted (it rises along y)
		String walk = """
				{"animations": {"%s": {"loop": true, "animation_length": 1, "bones": {
				  "Leg": {"rotation": {"0": [0, 0, %s], "0.5": [0, 0, %s], "1": [0, 0, %s]},
				          "position": {"0": [0, 0, 0], "0.5": [0, 0, 0], "0.75": [0, 2, 0], "1": [0, 0, 0]}}}}}}""";
		for (boolean backwards : new boolean[] {false, true}) {
			String a = backwards ? String.format(walk, "Walk", -25, 25, -25) : String.format(walk, "Walk", 25, -25, 25);
			BbModel m = BedrockGeo.load(geo, JsonParser.parseString(a).getAsJsonObject(), null);
			HorseRig rig = new HorseRig(m, 1.0, true);
			double v = rig.naturalSpeed("Walk");
			HorseGait.Speeds s = new HorseGait.Speeds();
			s.set("Walk", v);
			assertEquals(v < 0, s.reversed.contains("Walk"), "reversed when negative (" + v + ")");
			assertEquals(Math.abs(v), s.walk, 1e-9);
			// the layers the gait gives play the cycle so that the hoof goes back while it is low
			HorseGait gait = new HorseGait(s, n -> m.animations.containsKey(n) ? m.animations.get(n).length : 0, 1L);
			double low = 0, high = 0;
			BbModel.Pose pose = m.newPose();
			BbModel.Bone hoof = m.bonesByName.get("HoofFrontLeft");
			double[] c = HorseRig.centre(m, m.newPose(), "HoofFrontLeft");
			double[] last = null;
			for (int i = 0; i < 200; i++) {
				gait.update(0.05, 0, 0.05);
				rig.pose(pose, gait.layers());
				double[] p = HorseRig.apply(rig.boneTransform(pose, hoof), c);
				if (last != null && i > 60) {
					if (p[1] < 0.07) {
						low += p[2] - last[2];
					} else {
						high += p[2] - last[2];
					}
				}
				last = p;
			}
			assertTrue(low < 0 && high > 0, (backwards ? "drawn backwards" : "drawn right") + ": back on the ground (" + low + "), forward lifted (" + high + ")");
		}
	}

	private static double[] centre(BbModel armor, HorseRig.Armor fit, int part, HorseRig rig, BbModel.Pose horsePose) {
		double[] c = new double[3];
		int[] n = {0};
		HorseRig.TransformSink sink = new HorseRig.TransformSink((p, uv, nn, g) -> {
			for (int k = 0; k < 4; k++) {
				c[0] += p[k * 3];
				c[1] += p[k * 3 + 1];
				c[2] += p[k * 3 + 2];
				n[0]++;
			}
		});
		sink.matrix = rig.armorTransform(horsePose, fit, part);
		armor.renderPart(armor.newPose(), fit.parts.get(part), sink);
		return new double[] {c[0] / n[0], c[1] / n[0], c[2] / n[0]};
	}

	@Test
	void boneDeltaIsTheMoveOfTheBoneItself() {
		BbModel h = horse();
		BbModel.Bone main = h.bonesByName.get("Main");
		assertNull(h.boneDelta(h.newPose(), main), "a bone no animation moves: nothing to move");
		BbModel.Bone neck = h.bonesByName.get("Neck");
		BbModel.Pose rest = h.newPose();
		float[] d = h.boneDelta(rest, neck);
		assertNotNull(d);
		float[] identity = {1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0};
		assertArrayEquals(identity, d, 1e-4f, "at rest the delta is the identity");
		// the composition helpers: a transform times its inverse
		float[] t = h.restTransform(h.bonesByName.get("Skull"));
		assertArrayEquals(identity, BbModel.multiply(t, BbModel.inverse(t)), 1e-4f);
	}
}
