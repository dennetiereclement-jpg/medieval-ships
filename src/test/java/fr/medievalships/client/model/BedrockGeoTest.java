package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The Bedrock / GeckoLib reader of the caravans' horse (1.42.0) on a small model written for this test
 * ({@code caravan/test_cheval.*.json}: box UV with and without mirror, per-face UV, inflate, rotated cubes and bones, a
 * child listed before its parent, a lost parent; animations with a single value, an array, key frames, an eased key, a
 * jump {@code pre}/{@code post}, catmullrom, the three loop modes, a Molang string).
 */
class BedrockGeoTest {
	static JsonObject resource(String path) throws Exception {
		try (Reader r = new InputStreamReader(BedrockGeoTest.class.getResourceAsStream(path), StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}

	private static JsonObject converted(BedrockGeo.Report report) throws Exception {
		return BedrockGeo.toBbModel(resource("/caravan/test_cheval.geo.json"), resource("/caravan/test_cheval.animation.json"), report);
	}

	private static Map<String, JsonObject> groups(JsonObject bb) {
		Map<String, JsonObject> out = new HashMap<>();
		collect(bb.getAsJsonArray("outliner"), out);
		return out;
	}

	private static void collect(JsonArray a, Map<String, JsonObject> out) {
		for (JsonElement e : a) {
			if (e.isJsonObject()) {
				out.put(e.getAsJsonObject().get("name").getAsString(), e.getAsJsonObject());
				collect(e.getAsJsonObject().getAsJsonArray("children"), out);
			}
		}
	}

	private static JsonObject element(JsonObject bb, String bone) {
		for (JsonElement e : bb.getAsJsonArray("elements")) {
			if (e.getAsJsonObject().get("name").getAsString().endsWith("_" + bone)) {
				return e.getAsJsonObject();
			}
		}
		return null;
	}

	private static double[] d(JsonElement e) {
		JsonArray a = e.getAsJsonArray();
		double[] out = new double[a.size()];
		for (int i = 0; i < out.length; i++) {
			out[i] = a.get(i).getAsDouble();
		}
		return out;
	}

	@Test
	void readsTheGeometryLikeBlockbench() throws Exception {
		BedrockGeo.Report r = new BedrockGeo.Report();
		JsonObject bb = converted(r);
		assertEquals("geometry.medievalships.test_cheval", r.identifier);
		assertEquals(6, r.bones);
		assertEquals(5, r.cubes);
		assertEquals(4, r.animations);
		assertEquals(1, r.orphans, "the bone whose parent is missing goes to the root");
		assertEquals(64, bb.getAsJsonObject("resolution").get("width").getAsInt());
		assertEquals(32, bb.getAsJsonObject("resolution").get("height").getAsInt());
		Map<String, JsonObject> g = groups(bb);
		// the nesting, a child listed before its parent included
		List<String> roots = new ArrayList<>();
		for (JsonElement e : bb.getAsJsonArray("outliner")) {
			roots.add(e.getAsJsonObject().get("name").getAsString());
		}
		assertEquals(List.of("Main", "Lost"), roots);
		assertTrue(g.get("Body").getAsJsonArray("children").toString().contains("\"Leg\""));
		// pivots: x mirrored; rotations: x and y reversed
		assertArrayEquals(new double[] {-4, 12, 0}, d(g.get("Leg").get("origin")), 1e-9);
		assertArrayEquals(new double[] {0, 90, 0}, d(g.get("Main").get("rotation")), 1e-9);
		assertArrayEquals(new double[] {-10, -20, 30}, d(g.get("Body").get("rotation")), 1e-9);
		// a cube: from x = -(origin + size)
		JsonObject leg = element(bb, "Leg");
		assertArrayEquals(new double[] {-5, 0, -1}, d(leg.get("from")), 1e-9);
		assertArrayEquals(new double[] {-3, 12, 1}, d(leg.get("to")), 1e-9);
		assertEquals(0.5, element(bb, "Body").get("inflate").getAsDouble(), 1e-9);
		JsonObject head = element(bb, "Head");
		assertArrayEquals(new double[] {8, 18, 0}, d(head.get("origin")), 1e-9);
		assertArrayEquals(new double[] {0, 0, 45}, d(head.get("rotation")), 1e-9);
	}

	@Test
	void boxUvFollowsTheBlockbenchLayout() throws Exception {
		JsonObject bb = converted(null);
		// the saddle (4 x 1 x 4 at uv 32, 16), no mirror: east | north | west | south, up and down above
		JsonObject f = element(bb, "SaddleSeat").getAsJsonObject("faces");
		assertArrayEquals(new double[] {36, 20, 40, 21}, d(f.getAsJsonObject("north").get("uv")), 1e-9);
		assertArrayEquals(new double[] {32, 20, 36, 21}, d(f.getAsJsonObject("east").get("uv")), 1e-9);
		assertArrayEquals(new double[] {40, 20, 44, 21}, d(f.getAsJsonObject("west").get("uv")), 1e-9);
		assertArrayEquals(new double[] {44, 20, 48, 21}, d(f.getAsJsonObject("south").get("uv")), 1e-9);
		assertArrayEquals(new double[] {40, 20, 36, 16}, d(f.getAsJsonObject("up").get("uv")), 1e-9);
		assertArrayEquals(new double[] {44, 16, 40, 20}, d(f.getAsJsonObject("down").get("uv")), 1e-9);
		// the mirrored leg (2 x 12 x 2 at uv 0, 16): every face flipped, east and west swapped
		JsonObject m = element(bb, "Leg").getAsJsonObject("faces");
		assertArrayEquals(new double[] {4, 18, 2, 30}, d(m.getAsJsonObject("north").get("uv")), 1e-9);
		assertArrayEquals(new double[] {6, 18, 4, 30}, d(m.getAsJsonObject("east").get("uv")), 1e-9);
		assertArrayEquals(new double[] {2, 18, 0, 30}, d(m.getAsJsonObject("west").get("uv")), 1e-9);
		assertArrayEquals(new double[] {2, 18, 4, 16}, d(m.getAsJsonObject("up").get("uv")), 1e-9);
		// a fractional size uses its whole pixels (1.6 -> 1)
		JsonObject lost = element(bb, "Lost").getAsJsonObject("faces");
		assertArrayEquals(new double[] {61, 29, 62, 30}, d(lost.getAsJsonObject("north").get("uv")), 1e-9);
	}

	@Test
	void perFaceUv() throws Exception {
		JsonObject f = element(converted(null), "Head").getAsJsonObject("faces");
		assertArrayEquals(new double[] {40, 0, 44, 4}, d(f.getAsJsonObject("north").get("uv")), 1e-9);
		assertArrayEquals(new double[] {48, 4, 44, 0}, d(f.getAsJsonObject("up").get("uv")), 1e-9, "top face read flipped");
		assertEquals(90, f.getAsJsonObject("east").get("rotation").getAsInt());
		assertFalse(f.has("south"), "a face without uv is not drawn");
	}

	private static JsonObject animation(JsonObject bb, String name) {
		for (JsonElement e : bb.getAsJsonArray("animations")) {
			if (e.getAsJsonObject().get("name").getAsString().equals(name)) {
				return e.getAsJsonObject();
			}
		}
		return null;
	}

	private static List<JsonObject> keys(JsonObject anim, String bone, String channel) {
		List<JsonObject> out = new ArrayList<>();
		for (JsonElement e : anim.getAsJsonObject("animators").getAsJsonObject(bone).getAsJsonArray("keyframes")) {
			if (e.getAsJsonObject().get("channel").getAsString().equals(channel)) {
				out.add(e.getAsJsonObject());
			}
		}
		out.sort((a, b) -> Double.compare(a.get("time").getAsDouble(), b.get("time").getAsDouble()));
		return out;
	}

	private static double[] value(JsonObject kf) {
		JsonObject dp = kf.getAsJsonArray("data_points").get(0).getAsJsonObject();
		return new double[] {dp.get("x").getAsDouble(), dp.get("y").getAsDouble(), dp.get("z").getAsDouble()};
	}

	@Test
	void readsTheAnimations() throws Exception {
		BedrockGeo.Report r = new BedrockGeo.Report();
		JsonObject bb = converted(r);
		JsonObject walk = animation(bb, "Walk");
		assertEquals("loop", walk.get("loop").getAsString());
		assertEquals(1.0, walk.get("length").getAsDouble(), 1e-9);
		assertEquals("hold", animation(bb, "StandIdle").get("loop").getAsString());
		assertEquals(2.0, animation(bb, "StandIdle").get("length").getAsDouble(), 1e-9, "length = the last key without animation_length");
		assertEquals("once", animation(bb, "HeadShake").get("loop").getAsString());
		assertEquals("once", animation(bb, "Gallop").get("loop").getAsString());
		// the eased segment, sampled: 0, seven samples, 0.5, 1.0
		List<JsonObject> rot = keys(walk, "Leg", "rotation");
		assertEquals(BedrockGeo.EASE_STEPS + 2, rot.size());
		assertEquals(1, r.eased);
		JsonObject quarter = rot.get(BedrockGeo.EASE_STEPS / 2);
		assertEquals(0.25, quarter.get("time").getAsDouble(), 1e-9);
		assertEquals(0.0, value(quarter)[2], 1e-6, "easeInOutSine is half way at half time");
		JsonObject eighth = rot.get(BedrockGeo.EASE_STEPS / 4);
		assertEquals(20 - 40 * (1 - Math.cos(Math.PI * 0.25)) / 2, value(eighth)[2], 1e-6);
		// a single array: one key, position x mirrored
		List<JsonObject> pos = keys(walk, "Leg", "position");
		assertEquals(1, pos.size());
		assertArrayEquals(new double[] {-1, 2, 3}, value(pos.get(0)), 1e-9);
		// pre / post: the jump in two keys, catmullrom kept
		List<JsonObject> body = keys(walk, "Body", "position");
		assertEquals(4, body.size());
		assertArrayEquals(new double[] {0, 0.5, 0}, value(body.get(2)), 1e-9);
		assertArrayEquals(new double[] {0, -1, 0}, value(body.get(3)), 1e-9);
		assertEquals(0.5 + BedrockGeo.JUMP, body.get(3).get("time").getAsDouble(), 1e-6);
		assertEquals("catmullrom", body.get(1).get("interpolation").getAsString());
		// a single number for the scale: uniform, never mirrored
		assertArrayEquals(new double[] {1.5, 1.5, 1.5}, value(keys(walk, "Body", "scale").get(0)), 1e-9);
		// a single number for a rotation: x and y reversed like every rotation
		assertArrayEquals(new double[] {-45, -45, 45}, value(keys(animation(bb, "Gallop"), "Leg", "rotation").get(0)), 1e-9);
		// Molang: read as 0 and reported; a number in a string is a number
		assertEquals(1, r.molang);
		assertArrayEquals(new double[] {0, -5, 3}, value(keys(animation(bb, "HeadShake"), "Head", "rotation").get(1)), 1e-9);
		assertTrue(r.toString().contains("6 os"), r.toString());
	}

	@Test
	void loadsIntoTheModAndPlays() throws Exception {
		BbModel m = BedrockGeo.load(resource("/caravan/test_cheval.geo.json"), resource("/caravan/test_cheval.animation.json"), null);
		assertEquals(6, m.bones.size());
		assertTrue(m.animations.containsKey("Walk"));
		assertEquals(BbModel.Loop.HOLD, m.animations.get("StandIdle").loop);
		// the lost cube at the root, no rotation: Bedrock x is the model's x, Bedrock -z its forward (+z)
		double[] b = HorseRig.bounds(m, m.newPose(), "Lost");
		assertNotNull(b);
		assertArrayEquals(new double[] {0, 0, -1 / 16.0, 1.6 / 16, 1 / 16.0, 0}, b, 1e-6);
		BbModel.Pose pose = m.newPose();
		m.apply(pose, "Walk", 0.25f, 1f);
		assertTrue(m.bonesByName.get("Leg").isAnimated());
	}

	private static String geo(String boneRotation) {
		return "{\"minecraft:geometry\": [{\"description\": {\"identifier\": \"geometry.t\", \"texture_width\": 16, \"texture_height\": 16},"
				+ " \"bones\": [{\"name\": \"Main\", \"pivot\": [0, 0, 0], \"rotation\": [0, -90, 0]},"
				+ " {\"name\": \"Arm\", \"parent\": \"Main\", \"pivot\": [2, 4, 1]" + boneRotation + ", \"cubes\": ["
				+ " {\"origin\": [-17, 4, -1], \"size\": [2, 10, 2], \"uv\": [0, 0]}]}]}]}";
	}

	private static List<float[]> quads(BbModel m, BbModel.Pose pose) {
		List<float[]> out = new ArrayList<>();
		m.render(pose, (p, uv, n, glow) -> out.add(p.clone()));
		return out;
	}

	@Test
	void anAnimationRotationAddsToTheBoneRotation() {
		// Bedrock adds an animation's rotation to the bone's: the same rotation as geometry or as animation draws the same
		String anim = "{\"animations\": {\"Pose\": {\"loop\": true, \"bones\": {\"Arm\": {\"rotation\": [15, -25, 35], \"position\": [3, -2, 5]}}}}}";
		BbModel animated = BedrockGeo.load(JsonParser.parseString(geo(", \"rotation\": [5, 10, -20]")).getAsJsonObject(),
				JsonParser.parseString(anim).getAsJsonObject(), null);
		BbModel baked = BedrockGeo.load(JsonParser.parseString(geo(", \"rotation\": [20, -15, 15]")).getAsJsonObject(), null, null);
		BbModel.Pose pose = animated.newPose();
		animated.apply(pose, "Pose", 0, 1);
		List<float[]> a = quads(animated, pose), b = quads(baked, baked.newPose());
		assertEquals(b.size(), a.size());
		// the animation's position: Bedrock (3, -2, 5) pixels along the Main bone's axes, turned by Main's -90 degrees
		// (Bedrock x -> model -z... measured on the centroids): compare with the position moved back
		double[] ca = centroid(a), cb = centroid(b);
		double[] shift = {ca[0] - cb[0], ca[1] - cb[1], ca[2] - cb[2]};
		assertEquals(Math.sqrt(9 + 4 + 25) / 16, Math.sqrt(shift[0] * shift[0] + shift[1] * shift[1] + shift[2] * shift[2]), 1e-4);
		assertEquals(-2 / 16.0, shift[1], 1e-4);
		for (int i = 0; i < a.size(); i++) {
			for (int k = 0; k < 12; k++) {
				assertEquals(b.get(i)[k] + shift[k % 3], a.get(i)[k], 1e-4, "quad " + i);
			}
		}
	}

	private static double[] centroid(List<float[]> quads) {
		double[] c = new double[3];
		int n = 0;
		for (float[] q : quads) {
			for (int k = 0; k < 4; k++) {
				c[0] += q[k * 3];
				c[1] += q[k * 3 + 1];
				c[2] += q[k * 3 + 2];
				n++;
			}
		}
		return new double[] {c[0] / n, c[1] / n, c[2] / n};
	}

	@Test
	void aHorseFacingMinusXTurnedByItsMainBoneFacesForward() {
		// the cube at Bedrock x -16 (the head's side) ends in front (+z) once the Main bone's -90 degrees are applied
		BbModel m = BedrockGeo.load(JsonParser.parseString(geo("")).getAsJsonObject(), null, null);
		double[] c = centroid(quads(m, m.newPose()));
		assertEquals(0, c[0], 0.07);
		assertEquals(1.0, c[2], 0.01);
	}

	@Test
	void easings() {
		assertEquals(0.5, BedrockGeo.ease("easeInOutSine", 0.5, null, null), 1e-9);
		assertEquals(1 - Math.cos(Math.PI / 8), BedrockGeo.ease("easeInSine", 0.25, null, null), 1e-9);
		assertEquals(Math.sin(Math.PI / 8), BedrockGeo.ease("easeOutSine", 0.25, null, null), 1e-9);
		assertEquals(0.0625, BedrockGeo.ease("easeInQuad", 0.25, null, null), 1e-9);
		assertEquals(1.0, BedrockGeo.ease("easeOutBounce", 1.0, null, null), 1e-9);
		BedrockGeo.Report r = new BedrockGeo.Report();
		assertEquals(0.3, BedrockGeo.ease("wobble", 0.3, null, r), 1e-9);
		assertEquals(1, r.unknownEasings);
	}

	@Test
	void constantExpressions() {
		assertEquals(-2.5333, BedrockGeo.constant("-0.5333-2"), 1e-9);
		assertEquals(7, BedrockGeo.constant("1 + 2 * 3"), 1e-9);
		assertEquals(-4.5, BedrockGeo.constant("-(1+2)*1.5"), 1e-9);
		assertTrue(Double.isNaN(BedrockGeo.constant("math.sin(query.anim_time)")));
		assertTrue(Double.isNaN(BedrockGeo.constant("1/0")));
		assertTrue(Double.isNaN(BedrockGeo.constant("(1+2")));
	}

	@Test
	void refusesAFileWithoutGeometry() {
		assertThrows(IllegalArgumentException.class, () -> BedrockGeo.toBbModel(new JsonObject(), null, null));
		// the old format: {"geometry.name": {"texturewidth": ..., "bones": [...]}}
		JsonObject old = JsonParser.parseString("{\"format_version\": \"1.8.0\", \"geometry.old\": {\"texturewidth\": 32, \"textureheight\": 32,"
				+ " \"bones\": [{\"name\": \"b\", \"pivot\": [0, 0, 0], \"cubes\": [{\"origin\": [0, 0, 0], \"size\": [1, 1, 1], \"uv\": [0, 0]}]}]}}")
				.getAsJsonObject();
		BedrockGeo.Report r = new BedrockGeo.Report();
		BbModel m = BedrockGeo.load(old, null, r);
		assertEquals(1, m.bones.size());
		assertEquals(32, r.textureWidth);
	}
}
