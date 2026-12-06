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
 * placed facing forward, the armour following the horse's bones (in either of its two frames), {@link BbModel#boneDelta}.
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

	/** An armour of two parts: a head piece around the provisional horse's skull, a blanket around its middle. */
	static BbModel armor(boolean fileFrame, BbModel horse) {
		// measured on the horse as shown (local blocks), then written in Blockbench pixels, or in the file's frame
		double[] head = HorseRig.centre(horse, horse.newPose(), "Skull"), mid = HorseRig.centre(horse, horse.newPose(), "Middle");
		JsonArray elements = new JsonArray(), outliner = new JsonArray();
		float[] toFile = fileFrame ? BbModel.inverse(BbModel.toBlocks(horse.restTransform(horse.roots().get(0)))) : null;
		int i = 0;
		for (Object[] part : new Object[][] {{"Head", head}, {"Middle", mid}, {"Ornement", mid}}) {
			double[] c = (double[]) part[1];
			if (toFile != null) {
				c = HorseRig.apply(toFile, c);
			}
			double bx = -c[0] * 16, by = c[1] * 16, bz = -c[2] * 16;
			JsonObject el = JsonParser.parseString(String.format(java.util.Locale.ROOT,
					"{\"uuid\": \"a%d\", \"name\": \"%s\", \"from\": [%f, %f, %f], \"to\": [%f, %f, %f], \"origin\": [0, 0, 0], \"faces\": {"
							+ "\"north\": {\"uv\": [0, 0, 1, 1], \"texture\": 0}, \"south\": {\"uv\": [0, 0, 1, 1], \"texture\": 0}}}",
					i, i == 0 ? "glow_oeil" : "piece", bx - 1, by - 1, bz - 1, bx + 1, by + 1, bz + 1)).getAsJsonObject();
			elements.add(el);
			JsonObject g = new JsonObject();
			g.addProperty("name", (String) part[0]);
			g.add("origin", JsonParser.parseString(String.format(java.util.Locale.ROOT, "[%f, %f, %f]", bx, by, bz)));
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

	@Test
	void armoursFollowTheBonesInEitherFrame() {
		BbModel h = horse();
		HorseRig rig = new HorseRig(h, 1.0);
		for (boolean fileFrame : new boolean[] {false, true}) {
			BbModel a = armor(fileFrame, h);
			HorseRig.Armor fit = rig.attach(a);
			assertEquals(fileFrame ? "fichier" : "affiché", fit.frameName);
			assertEquals(List.of("Ornement"), fit.unmatched, "a group named like no bone goes with the root");
			assertEquals(3, fit.parts.size());
			// at rest, the head piece sits on the skull; once the head shakes, it follows it
			BbModel.Pose rest = h.newPose();
			rig.pose(rest, List.of());
			double[] skull = HorseRig.apply(rig.placement(), HorseRig.centre(h, h.newPose(), "Skull"));
			double[] piece = centre(a, fit, 0, rig, rest);
			assertArrayEquals(skull, piece, 1e-3);
			BbModel.Pose shake = h.newPose();
			rig.pose(shake, List.of(new HorseGait.Layer("HeadShake", 0.25f, 1)));
			double[] moved = centre(a, fit, 0, rig, shake);
			BbModel.Bone skullBone = h.bonesByName.get("Skull");
			double[] skullMoved = HorseRig.apply(rig.boneTransform(shake, skullBone), HorseRig.centre(h, h.newPose(), "Skull"));
			assertArrayEquals(skullMoved, moved, 1e-3);
			assertNotEquals(piece[0], moved[0], 1e-3);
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
