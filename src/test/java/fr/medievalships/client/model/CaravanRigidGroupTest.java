package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;

/**
 * 1.45.0: the rigid groups of a caravan's model ({@link BbModel#rigidGroups}): the body and what it carries baked once in
 * the frame of their animated bone, drawn as runs with that bone's matrix, give the very quads the quad by quad path gives,
 * in the same order, for every caravan and several poses (rolling, the door open, a bone hidden, a carried bone moved by hand).
 */
class CaravanRigidGroupTest {
	/** Quads as a sink gets them, in ship-local blocks: 12 corners, 8 uvs, 3 normal, light class, two-sided. */
	static final class Recorder implements BbModel.MeshSink {
		final boolean posable;
		float[] a;
		final List<float[]> quads = new ArrayList<>();
		int posedRuns;

		Recorder(boolean posable) {
			this.posable = posable;
		}

		@Override
		public boolean posable() {
			return posable;
		}

		@Override
		public void pose(float[] m) {
			assertTrue(posable, "posed only when it says it can be");
			a = m.clone();
		}

		@Override
		public void unpose() {
			a = null;
		}

		@Override
		public boolean cellVisible(float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
			assertNull(a, "no static cell while posed");
			return true;
		}

		@Override
		public void mesh(float[] d, int from, int to, int lightClass, boolean twoSided) {
			if (a != null) {
				posedRuns++;
			}
			for (int q = from; q < to; q++) {
				int o = q * BbModel.QUAD_FLOATS;
				float[] r = new float[25];
				for (int k = 0; k < 4; k++) {
					float x = d[o + k * 5], y = d[o + k * 5 + 1], z = d[o + k * 5 + 2];
					if (a != null) {
						float tx = a[0] * x + a[1] * y + a[2] * z + a[3];
						float ty = a[4] * x + a[5] * y + a[6] * z + a[7];
						float tz = a[8] * x + a[9] * y + a[10] * z + a[11];
						x = tx;
						y = ty;
						z = tz;
					}
					r[k * 3] = x;
					r[k * 3 + 1] = y;
					r[k * 3 + 2] = z;
					r[12 + k * 2] = d[o + k * 5 + 3];
					r[13 + k * 2] = d[o + k * 5 + 4];
				}
				float nx = d[o + 20], ny = d[o + 21], nz = d[o + 22];
				if (a != null) {
					float tx = a[0] * nx + a[1] * ny + a[2] * nz, ty = a[4] * nx + a[5] * ny + a[6] * nz, tz = a[8] * nx + a[9] * ny + a[10] * nz;
					float len = (float) Math.sqrt(tx * tx + ty * ty + tz * tz);
					nx = tx / len;
					ny = ty / len;
					nz = tz / len;
				}
				r[20] = nx;
				r[21] = ny;
				r[22] = nz;
				r[23] = lightClass;
				r[24] = twoSided ? 1 : 0;
				quads.add(r);
			}
		}

		@Override
		public void quad(float[] p, float[] uv, float[] n, boolean glow) {
			quad(p, uv, n, glow, false, true);
		}

		@Override
		public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit, boolean twoSided) {
			assertNull(a, "no single quad while posed");
			float[] r = new float[25];
			System.arraycopy(p, 0, r, 0, 12);
			System.arraycopy(uv, 0, r, 12, 8);
			System.arraycopy(n, 0, r, 20, 3);
			r[23] = glow ? BbModel.LIGHT_GLOW : lit ? BbModel.LIGHT_LAMPS : BbModel.LIGHT_WORLD;
			r[24] = twoSided ? 1 : 0;
			quads.add(r);
		}
	}

	static JsonObject resource(String path) {
		try (InputStream in = CaravanRigidGroupTest.class.getResourceAsStream(path)) {
			return in == null ? null : JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
		} catch (java.io.IOException e) {
			throw new RuntimeException(e);
		}
	}

	private static void assertSame(List<float[]> want, List<float[]> got, String what) {
		assertEquals(want.size(), got.size(), what + ": the same number of quads");
		for (int i = 0; i < want.size(); i++) {
			float[] w = want.get(i), g = got.get(i);
			for (int j = 0; j < 25; j++) {
				double tol = j < 12 ? 2e-4 : j < 20 ? 0 : j < 23 ? 2e-3 : 0;
				assertTrue(Math.abs(w[j] - g[j]) <= tol, what + ": quad " + i + " value " + j + ": " + w[j] + " / " + g[j]);
			}
		}
	}

	private static List<CaravanRig.State> states() {
		List<CaravanRig.State> out = new ArrayList<>();
		out.add(new CaravanRig.State());
		CaravanRig.State roll = new CaravanRig.State();
		roll.distance = 7.3;
		roll.speed = 0.21;
		roll.accel = 0.004;
		roll.turn = 2.5;
		roll.articulation = 23;
		roll.rough = 0.4;
		roll.time = 12.5;
		roll.seed = 3.1;
		roll.stride = 0.37;
		roll.trot = 0.6;
		roll.gallop = 0.4;
		roll.door = 0;
		roll.sway = 1.8;
		out.add(roll);
		CaravanRig.State open = roll.copy();
		open.door = 1;
		open.speed = 0;
		open.distance = 0;
		open.time = 40.25;
		out.add(open);
		CaravanRig.State far = roll.copy();
		far.details = false;
		far.door = 0.4;
		out.add(far);
		return out;
	}

	@Test
	void theRigidGroupsDrawTheSameQuadsForEveryCaravan() {
		int caravans = 0;
		for (CaravanType t : CaravanType.ALL) {
			JsonObject json = resource("/assets/medievalships/" + t.modelPath());
			if (json == null) {
				continue;
			}
			caravans++;
			CaravanRig.prepare(json);
			BbModel m = new BbModel(json, null, null);
			CaravanSpec spec = CaravanSpecs.get(t);
			CaravanRig rig = new CaravanRig(m, spec.frontRadius(), spec.rearRadius(), spec.doors());
			int s = 0;
			for (CaravanRig.State st : states()) {
				for (int variant = 0; variant < 3; variant++) {
					BbModel.Pose pose = m.newPose();
					rig.pose(pose, st);
					if (variant == 1) {
						// a bone carried by the body hidden (with its children): skipped the same way
						BbModel.Bone body = m.bonesByName.get("caisse");
						if (body != null && !body.children.isEmpty()) {
							BbModel.Bone c = body.children.get(body.children.size() / 2);
							pose.hidden[c.index] = true;
						}
					} else if (variant == 2) {
						// a carried bone moved by hand: its group falls back to the quad by quad path
						for (BbModel.Bone b : m.bones) {
							if (b.animated && !b.track) {
								pose.rot[b.index][1] = 7;
								break;
							}
						}
					}
					m.rigidGroups = false;
					Recorder before = new Recorder(true);
					m.render(pose, -1, before);
					m.rigidGroups = true;
					Recorder after = new Recorder(true);
					m.render(pose, -1, after);
					Recorder texture0 = new Recorder(true);
					m.render(pose, 0, texture0);
					m.rigidGroups = false;
					Recorder texture0Before = new Recorder(true);
					m.render(pose, 0, texture0Before);
					String what = t.id() + " pose " + s + " variant " + variant;
					assertSame(before.quads, after.quads, what);
					assertSame(texture0Before.quads, texture0.quads, what + " texture 0");
					if (variant == 0) {
						assertTrue(after.posedRuns > 0, what + ": the body came as runs");
					}
				}
				s++;
			}
			assertTrue(m.rigidQuadCount() > m.quadCount() / 2, t.id() + ": most of the caravan is in rigid groups (" + m.rigidQuadCount() + " of "
					+ m.quadCount() + ")");
		}
		assertTrue(caravans >= 1, "at least one caravan model");
	}

	@Test
	void aPlainSinkStillGetsEveryQuadOneByOne() {
		JsonObject json = resource("/assets/medievalships/" + CaravanType.ALL.get(0).modelPath());
		assertNotNull(json);
		CaravanRig.prepare(json);
		BbModel m = new BbModel(json, null, null);
		BbModel.Pose pose = m.newPose();
		m.rigidGroups = false;
		Recorder before = new Recorder(false);
		m.render(pose, -1, before);
		m.rigidGroups = true;
		Recorder after = new Recorder(false);
		m.render(pose, -1, after);
		assertEquals(0, after.posedRuns, "a sink that cannot be posed is never posed");
		assertSame(before.quads, after.quads, "plain sink");
		List<float[]> plain = new ArrayList<>();
		m.render(pose, (p, uv, n, g) -> plain.add(p.clone()));
		assertEquals(before.quads.size(), plain.size(), "a plain quad sink");
	}

	@Test
	void aMirroredBodyFallsBackAndStaysRight() {
		JsonObject json = resource("/assets/medievalships/" + CaravanType.ALL.get(0).modelPath());
		assertNotNull(json);
		CaravanRig.prepare(json);
		BbModel m = new BbModel(json, null, null);
		BbModel.Pose pose = m.newPose();
		BbModel.Bone body = m.bonesByName.get("caisse");
		assertNotNull(body);
		pose.scale[body.index][0] = -1;
		m.rigidGroups = false;
		Recorder before = new Recorder(true);
		m.render(pose, -1, before);
		m.rigidGroups = true;
		Recorder after = new Recorder(true);
		m.render(pose, -1, after);
		assertSame(before.quads, after.quads, "mirrored body");
	}
}
