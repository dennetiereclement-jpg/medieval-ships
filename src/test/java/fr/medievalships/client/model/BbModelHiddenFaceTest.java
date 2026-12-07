package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;

import java.util.HashMap;
import java.util.Map;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * 1.45.0, the faces a generator removes: an absent face and a face {@code "texture": null} are both not drawn; the opposite
 * face of a {@code null} one (a hole one looks through) is two-sided as before, that of an absent one (a hidden face) stays
 * one-sided (back-face culled).
 */
class BbModelHiddenFaceTest {
	private static final String UV = "{\"uv\": [0, 0, 1, 1], \"texture\": 0}";

	/** Two cubes: "trou" without its south face ({@code null}), "cache" without its south face (absent). */
	private static BbModel model() {
		String all = "\"north\": " + UV + ", \"east\": " + UV + ", \"west\": " + UV + ", \"up\": " + UV + ", \"down\": " + UV;
		JsonObject json = JsonParser.parseString("""
				{"resolution": {"width": 16, "height": 16},
				 "elements": [
				   {"uuid": "e1", "name": "trou", "from": [0, 0, 0], "to": [4, 4, 4], "faces": {%s, "south": {"uv": [0, 0, 0, 0], "texture": null}}},
				   {"uuid": "e2", "name": "cache", "from": [8, 0, 0], "to": [12, 4, 4], "faces": {%s}}],
				 "outliner": [{"name": "a", "origin": [0, 0, 0], "children": ["e1"]}, {"name": "b", "origin": [0, 0, 0], "children": ["e2"]}]}"""
				.formatted(all, all)).getAsJsonObject();
		return new BbModel(json, null, null);
	}

	@Test
	void anAbsentFaceIsHiddenANullFaceIsAHole() {
		BbModel m = model();
		assertEquals(10, m.quadCount(), "five faces each: neither the null nor the absent face is drawn");
		// the faces by their normal (model blocks: Blockbench -Z north becomes +Z), two-sided or not, per cube (x < 0.4: "trou")
		Map<String, Boolean> twoSided = new HashMap<>();
		m.render(m.newPose(), new BbModel.QuadSink() {
			@Override
			public void quad(float[] p, float[] uv, float[] n, boolean glow) {
			}

			@Override
			public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit, boolean two) {
				String cube = -p[0] < 0.4f ? "trou" : "cache";
				String face = Math.abs(n[2]) > 0.5f ? "nz" : Math.abs(n[0]) > 0.5f ? "x" : "y";
				twoSided.merge(cube + " " + face, two, (a, b) -> a || b);
			}
		});
		assertEquals(Boolean.TRUE, twoSided.get("trou nz"), "the face opposite a hole is seen from behind");
		assertEquals(Boolean.FALSE, twoSided.get("cache nz"), "the face opposite a hidden face stays one-sided");
		assertEquals(Boolean.FALSE, twoSided.get("trou x"));
		assertEquals(Boolean.FALSE, twoSided.get("cache y"));
	}
}
