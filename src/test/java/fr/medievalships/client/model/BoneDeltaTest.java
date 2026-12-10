package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayDeque;
import java.util.List;

import org.junit.jupiter.api.Test;

/**
 * 1.49.0 (team O2): {@link BbModel#boneDelta} and {@link BbModel#parentDelta} with their chains at rest cached and their
 * matrices in the pose's scratch give, bit for bit, what 1.48.1's loop gave (its code below, the reference): every bone of
 * every animated model of the mod, along each of its animations, one pose reused for all.
 */
class BoneDeltaTest {
	private static final float[] IDENTITY = {1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0};

	/** 1.48.1's restMatrix. */
	private static float[] restMatrix(BbModel.Bone bone) {
		float[][] R = BbModel.rotationMatrix(bone.rotation);
		float[] o = bone.origin;
		float[] local = new float[12];
		for (int i = 0; i < 3; i++) {
			float off = o[i];
			for (int j = 0; j < 3; j++) {
				local[i * 4 + j] = R[i][j];
				off -= R[i][j] * o[j];
			}
			local[i * 4 + 3] = off;
		}
		return local;
	}

	/** 1.48.1's loop of boneDelta (from the bone) and parentDelta (from its parent). */
	private static float[] reference(BbModel.Pose pose, BbModel.Bone from) {
		ArrayDeque<BbModel.Bone> chain = new ArrayDeque<>();
		for (BbModel.Bone a = from; a != null; a = a.parent) {
			chain.push(a);
		}
		float[] posed = IDENTITY.clone(), rest = IDENTITY.clone();
		float[] euler = new float[3], rot = new float[9], local = new float[12];
		for (BbModel.Bone a : chain) {
			float[] r = restMatrix(a);
			rest = BbModel.multiply(rest, r);
			if (!a.animated || a.index >= pose.rot.length) {
				posed = BbModel.multiply(posed, r);
				continue;
			}
			int i0 = a.index;
			euler[0] = a.rotation[0] + pose.rot[i0][0];
			euler[1] = a.rotation[1] + pose.rot[i0][1];
			euler[2] = a.rotation[2] + pose.rot[i0][2];
			float[] R = BbModel.rotationMatrix(euler, rot);
			float[] sc = pose.scale[i0], o = a.origin, t = pose.pos[i0];
			for (int i = 0; i < 3; i++) {
				float off = o[i] + t[i];
				for (int j = 0; j < 3; j++) {
					float v = R[i * 3 + j] * sc[j];
					local[i * 4 + j] = v;
					off -= v * o[j];
				}
				local[i * 4 + 3] = off;
			}
			posed = BbModel.multiply(posed, local);
		}
		float[] inv = BbModel.inverse(rest);
		return inv == null ? null : BbModel.multiply(posed, inv);
	}

	private static void assertBits(float[] want, float[] got, String what) {
		if (want == null) {
			assertNull(got, what);
			return;
		}
		assertEquals(12, got.length, what);
		for (int i = 0; i < 12; i++) {
			assertEquals(Float.floatToRawIntBits(want[i]), Float.floatToRawIntBits(got[i]), what + " value " + i + ": " + want[i] + " / " + got[i]);
		}
	}

	@Test
	void theDeltasAreThoseOf1481BitForBit() throws java.io.IOException {
		java.nio.file.Path dir = java.nio.file.Path.of("src/main/resources/assets/medievalships/models/entity");
		org.junit.jupiter.api.Assumptions.assumeTrue(java.nio.file.Files.isDirectory(dir), "the sources' models (run from the project)");
		List<java.nio.file.Path> files;
		try (java.util.stream.Stream<java.nio.file.Path> s = java.nio.file.Files.list(dir)) {
			files = s.filter(f -> f.toString().endsWith(".bbmodel")).sorted().toList();
		}
		int models = 0, checked = 0;
		for (java.nio.file.Path f : files) {
			if (java.nio.file.Files.size(f) > 3_000_000) {
				continue; // the vessels: their bones are those of the smaller models, the test stays short
			}
			BbModel m;
			try (java.io.Reader r = java.nio.file.Files.newBufferedReader(f)) {
				m = new BbModel(r);
			}
			if (m.animations.isEmpty()) {
				continue;
			}
			models++;
			BbModel.Pose pose = m.newPose(); // one pose for every call: its scratch reused
			for (BbModel.Animation anim : m.animations.values()) {
				for (int k = 0; k <= 2; k++) {
					pose.reset();
					m.apply(pose, anim.name, Math.max(anim.length, 1f) * k / 2f, 1f);
					for (BbModel.Bone b : m.bones) {
						String what = f.getFileName() + " " + anim.name + " " + k + " " + b.name;
						float[] bone = m.boneDelta(pose, b), parent = m.parentDelta(pose, b);
						assertBits(b.animated ? reference(pose, b) : null, bone, what + " boneDelta");
						assertBits(b.parent != null && b.parent.animated ? reference(pose, b.parent) : null, parent, what + " parentDelta");
						// the bench's switch: 1.48.1's way, the same again
						BbModel.legacy149 = true;
						try {
							assertBits(bone, m.boneDelta(pose, b), what + " boneDelta, 1.48.1's way");
							assertBits(parent, m.parentDelta(pose, b), what + " parentDelta, 1.48.1's way");
						} finally {
							BbModel.legacy149 = false;
						}
						checked++;
					}
				}
			}
		}
		assertTrue(models >= 5 && checked > 1000, "animated models " + models + ", bones checked " + checked);
	}

	@Test
	void theResultIsANewArrayEveryTime() {
		BbModel m = new BbModel(new java.io.StringReader("""
				{"resolution": {"width": 16, "height": 16}, "textures": [{}],
				"elements": [{"name": "c", "uuid": "e1", "from": [0, 0, 0], "to": [2, 2, 2], "origin": [1, 1, 1],
				"faces": {"north": {"uv": [0, 0, 2, 2], "texture": 0}}}],
				"outliner": [{"name": "root", "uuid": "b1", "origin": [0, 0, 0], "rotation": [0, 15, 0], "children": [{"name": "arm", "uuid": "b2",
				"origin": [1, 2, 0], "rotation": [0, 0, 10], "children": ["e1"]}]}],
				"animations": [{"name": "swing", "length": 1, "loop": "loop", "animators": {"b2": {"name": "arm",
				"keyframes": [{"channel": "rotation", "time": 0, "data_points": [{"x": "0", "y": "0", "z": "30"}]}]}}}]}
				"""));
		BbModel.Pose pose = m.newPose();
		m.apply(pose, "swing", 0f, 1f);
		BbModel.Bone arm = m.bonesByName.get("arm");
		float[] a = m.boneDelta(pose, arm), b = m.boneDelta(pose, arm);
		assertTrue(a != null && a != b, "a delta kept by a caller is never overwritten");
		assertBits(a, b, "the same delta");
		assertBits(reference(pose, arm), a, "1.48.1's");
	}
}
