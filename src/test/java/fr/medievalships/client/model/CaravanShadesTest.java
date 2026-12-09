package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;

import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;

/**
 * 1.46.0: the shades of a caravan's bones ({@link BbModel#shade}, {@link CaravanShades}): the lanterns out by day, the muddy
 * wheels. The quads and their order never change (rigid groups or not, model or level of detail); the sink is told the shade
 * of each, and only when the pose has shades.
 */
class CaravanShadesTest {
	/** Quads as a sink gets them (ship-local blocks: 12 corners, 8 uvs, 3 normal, light class, two-sided), with the shade told before each. */
	static final class ShadeRecorder implements BbModel.MeshSink {
		final List<float[]> quads = new ArrayList<>();
		final List<Integer> shades = new ArrayList<>();
		final boolean posable;
		float[] a;
		int shade, told;

		ShadeRecorder() {
			this(true);
		}

		ShadeRecorder(boolean posable) {
			this.posable = posable;
		}

		@Override
		public boolean posable() {
			return posable;
		}

		@Override
		public void pose(float[] m) {
			a = m.clone();
		}

		@Override
		public void unpose() {
			a = null;
		}

		@Override
		public void shade(int s) {
			assertTrue(s != shade, "told only of a change");
			shade = s;
			told++;
		}

		@Override
		public void mesh(float[] d, int from, int to, int lightClass, boolean twoSided) {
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
				shades.add(shade);
			}
		}

		@Override
		public void quad(float[] p, float[] uv, float[] n, boolean glow) {
			quad(p, uv, n, glow, false, true);
		}

		@Override
		public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit, boolean twoSided) {
			float[] r = new float[25];
			System.arraycopy(p, 0, r, 0, 12);
			System.arraycopy(uv, 0, r, 12, 8);
			System.arraycopy(n, 0, r, 20, 3);
			r[23] = glow ? BbModel.LIGHT_GLOW : lit ? BbModel.LIGHT_LAMPS : BbModel.LIGHT_WORLD;
			r[24] = twoSided ? 1 : 0;
			quads.add(r);
			shades.add(shade);
		}
	}

	private static void sameQuads(List<float[]> want, List<float[]> got, String what) {
		assertEquals(want.size(), got.size(), what + ": the same number of quads");
		for (int i = 0; i < want.size(); i++) {
			float[] w = want.get(i), g = got.get(i);
			for (int j = 0; j < 25; j++) {
				double tol = j < 12 ? 2e-4 : j < 20 ? 0 : j < 23 ? 2e-3 : 0;
				assertTrue(Math.abs(w[j] - g[j]) <= tol, what + ": quad " + i + " value " + j);
			}
		}
	}

	/** The glowing quads of some bones (each drawn alone at rest). */
	private static int glowQuads(BbModel m, List<BbModel.Bone> bones) {
		int n = 0;
		for (BbModel.Bone b : bones) {
			ShadeRecorder r = new ShadeRecorder(false);
			m.renderPart(m.newPose(), b, r);
			for (float[] q : r.quads) {
				n += q[23] == BbModel.LIGHT_GLOW ? 1 : 0;
			}
		}
		return n;
	}

	@Test
	void theLanternsAndWheelsOfTheTenCaravans() {
		int models = 0;
		for (CaravanType t : CaravanType.ALL) {
			for (String path : new String[] {t.modelPath(), t.lodModelPath()}) {
				JsonObject json = CaravanRigidGroupTest.resource("/assets/medievalships/" + path);
				if (json == null) {
					continue;
				}
				models++;
				CaravanRig.prepare(json);
				BbModel m = new BbModel(json, null, null);
				CaravanShades s = new CaravanShades(m);
				String what = path;
				assertTrue(s.outside().size() >= 4, what + ": outside lanterns " + s.outside().size());
				assertEquals(1, s.inside().size(), what + ": the lantern inside");
				assertEquals(4, s.wheels().size(), what + ": wheels");
				for (BbModel.Bone b : s.outside()) {
					assertFalse(b.name.contains("int"), what + ": " + b.name);
				}
				// front first
				for (int i = 1; i < s.outside().size(); i++) {
					assertTrue(s.outside().get(i - 1).originBlocks()[2] >= s.outside().get(i).originBlocks()[2] - 0.25, what + ": front first");
				}
				// their glowing glass, or only a ring where a lantern of the game hangs (an attachment of the descriptor)
				int glass = glowQuads(m, s.outside());
				boolean hanging = false;
				for (CaravanSpec.Attachment a : CaravanSpecs.get(t).attachments()) {
					hanging |= a.lit() && a.bone().startsWith("lanterne");
				}
				assertTrue(glass > 0 || hanging, what + ": the outside lanterns' light");
			}
		}
		assertTrue(models >= 2);
	}

	@Test
	void theSameQuadsTheirShadesToldRigidGroupsOrNot() {
		for (CaravanType t : CaravanType.ALL) {
			for (String path : new String[] {t.modelPath(), t.lodModelPath()}) {
				JsonObject json = CaravanRigidGroupTest.resource("/assets/medievalships/" + path);
				if (json == null) {
					continue;
				}
				CaravanRig.prepare(json);
				BbModel m = new BbModel(json, null, null);
				CaravanSpec spec = CaravanSpecs.get(t);
				CaravanRig rig = new CaravanRig(m, spec.frontRadius(), spec.rearRadius(), spec.doors());
				CaravanShades shades = new CaravanShades(m);
				CaravanRig.State st = new CaravanRig.State();
				st.distance = 3.3;
				st.speed = 0.15;
				st.time = 4.2;
				st.trot = 1;
				st.stride = 0.3;
				// by day: no shade at all, nothing told
				BbModel.Pose plain = m.newPose();
				rig.pose(plain, st);
				m.rigidGroups = true;
				ShadeRecorder day = new ShadeRecorder();
				m.render(plain, -1, day);
				assertEquals(0, day.told, path + ": nothing told without shades");
				shades.apply(plain, new float[] {1, 1, 1, 1, 1, 1, 1, 1, 1}, 1, 0);
				ShadeRecorder lit = new ShadeRecorder();
				m.render(plain, -1, lit);
				assertEquals(0, lit.told, path + ": lit and clean: no shade");
				// the lanterns out, the inside one at a third, the wheels muddy
				float[] glow = new float[shades.outside().size()];
				glow[glow.length - 1] = 0.5f;
				for (boolean rigid : new boolean[] {false, true}) {
					BbModel.Pose pose = m.newPose();
					rig.pose(pose, st);
					shades.apply(pose, glow, 0.33f, 0.8f);
					m.rigidGroups = rigid;
					ShadeRecorder r = new ShadeRecorder();
					m.render(pose, -1, r);
					String what = path + (rigid ? " rigid" : " quad by quad");
					sameQuads(day.quads, r.quads, what);
					assertTrue(r.told > 0, what);
					assertEquals(0, r.shade, what + ": no shade left after the render");
					int glowOut = 0, mud = 0, lamps = 0;
					for (int i = 0; i < r.quads.size(); i++) {
						int s = r.shades.get(i);
						float[] q = r.quads.get(i);
						if (CaravanShades.glowOff(s) && q[23] == BbModel.LIGHT_GLOW) {
							glowOut++;
						}
						if (CaravanShades.grimeOf(s) > 0) {
							assertEquals(0.8, CaravanShades.grimeOf(s), 0.04);
							mud++;
						}
						if (CaravanShades.lampsOff(s) && q[23] == BbModel.LIGHT_LAMPS) {
							lamps++;
						}
					}
					List<BbModel.Bone> out = new ArrayList<>(shades.outside());
					out.addAll(shades.inside());
					assertEquals(glowQuads(m, out), glowOut, what + ": every glowing quad of the lanterns, and only those, out");
					assertTrue(mud > 0, what + ": muddy wheels");
					if (!path.contains("_lod")) {
						assertTrue(lamps > 0, what + ": the inside's lamp-lit faces out with its lantern");
					}
					// the half lit lantern: its own level
					boolean half = false;
					for (int s : r.shades) {
						half |= CaravanShades.glowOff(s) && CaravanShades.lightLevel(s) == 8;
					}
					if (glowQuads(m, List.of(shades.outside().get(glow.length - 1))) > 0) {
						assertTrue(half, what + ": the last lantern half lit");
					}
				}
				m.rigidGroups = false;
			}
		}
	}

	@Test
	void shadeCodes() {
		assertEquals(0, CaravanShades.lantern(1));
		assertEquals(0, CaravanShades.lamps(1));
		assertEquals(0, CaravanShades.grime(0));
		assertEquals(0, CaravanShades.grime(0.02));
		int off = CaravanShades.lantern(0);
		assertTrue(CaravanShades.glowOff(off) && CaravanShades.lampsOff(off));
		assertEquals(0, CaravanShades.lightLevel(off));
		int in = CaravanShades.lamps(0.4);
		assertFalse(CaravanShades.glowOff(in));
		assertTrue(CaravanShades.lampsOff(in));
		assertEquals(6, CaravanShades.lightLevel(in));
		assertEquals(CaravanShades.LEVELS, CaravanShades.lightLevel(CaravanShades.grime(1)));
		assertEquals(1, CaravanShades.grimeOf(CaravanShades.grime(1)), 1e-9);
		assertEquals(0, CaravanShades.grimeOf(off), 1e-9);
	}

	@Test
	void theChildrenTakeTheirParentsShade() {
		JsonObject json = CaravanRigidGroupTest.resource("/assets/medievalships/" + CaravanType.ALL.get(0).modelPath());
		CaravanRig.prepare(json);
		BbModel m = new BbModel(json, null, null);
		BbModel.Pose pose = m.newPose();
		BbModel.Bone body = m.bonesByName.get("caisse");
		BbModel.Bone inside = m.bonesByName.get("interieur");
		m.shade(pose, body, 7);
		assertEquals(7, BbModel.shadeOf(pose, inside));
		m.shade(pose, inside, 9);
		assertEquals(9, BbModel.shadeOf(pose, inside));
		assertEquals(7, BbModel.shadeOf(pose, body));
		pose.reset();
		assertEquals(0, BbModel.shadeOf(pose, inside));
		m.shade(pose, "inconnu", 3);
	}

	/** The quads of a render as sorted rows (the order of the bones aside). */
	private static List<String> sorted(List<float[]> quads) {
		List<String> out = new ArrayList<>();
		for (float[] q : quads) {
			StringBuilder b = new StringBuilder();
			for (int j = 0; j < 25; j++) {
				b.append(Math.round(q[j] * 1000)).append(',');
			}
			out.add(b.toString());
		}
		java.util.Collections.sort(out);
		return out;
	}

	@Test
	void windowNames() {
		for (String w : new String[] {"glow_fenetre_ar_0", "glow_fenetre_g1", "glow_arriere_vitre_d", "glow_paroi_g_0_vitre", "glow_cut_porte_hublot",
				"glow_bagage_3_tourelle_fenetre_0"}) {
			assertTrue(CaravanShades.isWindow(w), w);
		}
		for (String n : new String[] {"glow_lanterne_0_vitre", "glow_vitre_int_d0", "glow_rune_d10", "glow_cristal_0_0", "fenetre_cadre", "lit_fenetre",
				"glow_fiole_0", "glow_crane_oeil_d", "glow_mano_int_0_cadran", "", null}) {
			assertFalse(CaravanShades.isWindow(n), String.valueOf(n));
		}
	}

	/** 1.48.1 (team F): the windows of the ten caravans in groups of their own, the same picture, out alone by day. */
	@Test
	void theWindowsOfTheTenCaravansOutByDay() {
		int models = 0;
		for (CaravanType t : CaravanType.ALL) {
			for (String path : new String[] {t.modelPath(), t.lodModelPath()}) {
				JsonObject plainJson = CaravanRigidGroupTest.resource("/assets/medievalships/" + path);
				JsonObject json = CaravanRigidGroupTest.resource("/assets/medievalships/" + path);
				if (json == null) {
					continue;
				}
				models++;
				CaravanRig.prepare(plainJson);
				CaravanRig.prepare(json);
				int moved = CaravanShades.prepareWindows(json);
				assertTrue(moved > 0, path + ": windows " + moved);
				BbModel plain = new BbModel(plainJson, null, null), m = new BbModel(json, null, null);
				CaravanShades shades = new CaravanShades(m);
				assertFalse(shades.windows().isEmpty(), path);
				assertEquals(new CaravanShades(plain).outside().size(), shades.outside().size(), path + ": the same lanterns");
				for (BbModel.Bone b : shades.windows()) {
					assertTrue(b.parent() != null && !b.parent().name.startsWith("lanterne") && !b.parent().name.startsWith("interieur"), path + ": " + b.name);
				}
				for (boolean rigid : new boolean[] {false, true}) {
					String what = path + (rigid ? " rigid" : " quad by quad");
					plain.rigidGroups = rigid;
					m.rigidGroups = rigid;
					ShadeRecorder before = new ShadeRecorder(), after = new ShadeRecorder();
					plain.render(plain.newPose(), -1, before);
					BbModel.Pose pose = m.newPose();
					m.render(pose, -1, after);
					assertEquals(sorted(before.quads), sorted(after.quads), what + ": the same picture");
					// by day: the windows out, alone (the lanterns lit here)
					float[] lit = new float[shades.outside().size()];
					java.util.Arrays.fill(lit, 1f);
					BbModel.Pose day = m.newPose();
					shades.apply(day, lit, 1, 0, 0);
					ShadeRecorder r = new ShadeRecorder();
					m.render(day, -1, r);
					int out = 0;
					for (int i = 0; i < r.quads.size(); i++) {
						if (CaravanShades.glowOff(r.shades.get(i)) && r.quads.get(i)[23] == BbModel.LIGHT_GLOW) {
							out++;
						}
					}
					int panes = glowQuads(m, shades.windows());
					assertTrue(panes > 0, what + ": glowing panes");
					assertEquals(panes, out, what + ": every pane of the windows, and only those, out by day");
					// at night: nothing told
					BbModel.Pose night = m.newPose();
					shades.apply(night, lit, 1, 1, 0);
					ShadeRecorder n = new ShadeRecorder();
					m.render(night, -1, n);
					assertEquals(0, n.told, what + ": lit at night: no shade");
				}
			}
		}
		assertTrue(models >= 2);
	}
}
