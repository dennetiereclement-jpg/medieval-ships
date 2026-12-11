package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.Test;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseGait;

/**
 * The bardings of 1.48.0 (team C): their pans of cloth ({@code pan_*}, the armours' contract in
 * {@code docs/CARAVANES_CHEVAUX.md} §1.10), the swing that makes them float, and the ten bardings on the mod's own horse:
 * nothing of them enters the horse in any of its animations, the pans included at the most they ever turn.
 */
class HorseArmorClothTest {
	static final String ARMOR = "/assets/medievalships/models/entity/caravane_armure_%s.bbmodel";

	static JsonObject armor(CaravanType t) {
		return CaravanModelTest.resource(String.format(Locale.ROOT, ARMOR, t.id()));
	}

	@Test
	void everyBardingHangsItsPansAsTheContractSays() {
		int seen = 0;
		for (CaravanType t : CaravanType.ALL) {
			JsonObject json = armor(t);
			if (json == null) {
				continue;
			}
			seen++;
			BbModel with = new BbModel(json, null, null, true);
			BbModel without = new BbModel(json, null, null);
			List<ArmorCloth.Pan> pans = ArmorCloth.pans(with);
			assertEquals(40, pans.size(), t.id() + ": twenty pans on each flank (1.49.2)");
			int left = 0, right = 0;
			for (ArmorCloth.Pan p : pans) {
				BbModel.Bone b = p.bone();
				assertTrue(p.lateral(), b.name + ": a pan of a flank is thin along z");
				assertTrue(b.animated, b.name + " moves on its own");
				assertNotNull(b.parent, b.name);
				assertEquals("Middle", b.parent.name, b.name + " hangs from the body's middle, like the caparison");
				assertTrue(b.children.isEmpty(), b.name + ": no subgroups");
				float[] lo = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE}, hi = {-Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
				for (BbModel.Quad q : b.quads) {
					for (int k = 0; k < 12; k++) {
						lo[k % 3] = Math.min(lo[k % 3], q.pos[k]);
						hi[k % 3] = Math.max(hi[k % 3], q.pos[k]);
					}
				}
				// its pivot is the middle of its top edge: it hangs from there. 1.49.4 (équipe C): the bell, each pan written
				// already flared outwards about X from that edge (its element's rotation (rx, 0, 0), ArmorCloth turns it further)
				JsonObject el = element(json, b.name);
				double[] ef = from(el), et = to(el);
				assertEquals(Math.max(ef[1], et[1]), b.origin[1], 1e-3, b.name + ": pivot on the top edge");
				assertEquals((ef[0] + et[0]) / 2, b.origin[0], 1e-3, b.name + ": pivot in the middle of the edge");
				assertEquals((ef[2] + et[2]) / 2, b.origin[2], 1e-3, b.name + ": pivot in the cloth's thickness");
				assertEquals((lo[0] + hi[0]) / 2, b.origin[0], 1e-3, b.name + ": the tilt keeps it in its place along the body");
				double[] rot = rotation(el);
				assertEquals(0, rot[1], 1e-6, b.name + ": tilted about X only");
				assertEquals(0, rot[2], 1e-6, b.name + ": tilted about X only");
				assertTrue(rot[0] * p.side() <= 0 && Math.abs(rot[0]) <= 20, b.name + ": flared outwards, a bell: " + rot[0]);
				assertTrue(hi[1] - b.origin[1] < 0.05, b.name + ": nothing of it above its pivot");
				assertEquals(p.side(), (int) Math.signum(b.origin[2]), b.name + ": its side is where it hangs");
				// 1.49.2 (équipe C) : chaque thème a son bas ; le guerrier porte une jupe courte sous l'acier (pans de 3,7 à 4,9 px)
				assertTrue(hi[1] - lo[1] > 3.5, b.name + ": a long pan");
				assertTrue(lo[1] > 11, b.name + ": above the knees and the hocks: " + lo[1]);
				if (p.side() < 0) {
					left++;
				} else {
					right++;
				}
			}
			assertEquals(20, left, t.id());
			assertEquals(20, right, t.id());
			// read without its pans, the same armour draws the same faces (the pans are then plain cubes of Middle)
			assertFalse(without.bonesByName.keySet().stream().anyMatch(n -> n.startsWith(BbModel.PAN_PREFIX)), t.id());
			assertEquals(quads(without), quads(with), t.id() + ": nothing lost or added by reading the pans");
			// the pans hang from the caparison: their top edges overlap its bottom, just outside it
			JsonObject c = element(json, "caparacon_g");
			for (ArmorCloth.Pan p : pans) {
				float[] o = p.bone().origin;
				double[] f = from(c), to = to(c);
				assertTrue(o[1] > f[1] && o[1] < to[1], p.bone().name + " overlaps the caparison's bottom");
				double outer = Math.max(Math.abs(f[2]), Math.abs(to[2])); // the left element; the right one is its mirror
				assertTrue(Math.abs(o[2]) > outer && Math.abs(o[2]) < outer + 0.6, p.bone().name + " just outside the caparison: " + o[2]);
			}
		}
		Assumptions.assumeTrue(seen > 0, "the armours are not there");
	}

	@Test
	void aPanFlaresOutwardsAndLeansInItsPlane() {
		JsonObject json = armor(CaravanType.ROYALE);
		Assumptions.assumeTrue(json != null);
		List<ArmorCloth.Pan> pans = ArmorCloth.pans(new BbModel(json, null, null, true));
		double[] out = new double[2];
		float[] r = new float[9];
		for (ArmorCloth.Pan p : pans) {
			float[] o = p.bone().origin;
			double bottom = -6.5; // a point down the pan, below its pivot
			// flared to the most, no lean: the bottom goes outwards, away from the horse
			ArmorCloth.angles(p, ArmorCloth.MAX_FLARE, 0, 0, 0, 0, 1, out);
			BbModel.rotationMatrix(new float[] {(float) out[0], 0, (float) out[1]}, r);
			double z = o[2] + r[7] * bottom;
			assertTrue(Math.abs(z) > Math.abs(o[2]) + 1.5, p.bone().name + " flares outwards: " + o[2] + " -> " + z);
			double most = p.front() ? ArmorCloth.MAX_FLARE * ArmorCloth.FRONT_FLARE : ArmorCloth.MAX_FLARE;
			assertEquals(most, Math.abs(out[0]), 1e-9, p.bone().name);
			// leaning back only: the bottom goes back (+x), at the same distance from the body
			ArmorCloth.angles(p, 0, ArmorCloth.MAX_TRAIL, 0, 0, 0, 1, out);
			BbModel.rotationMatrix(new float[] {(float) out[0], 0, (float) out[1]}, r);
			assertTrue(r[1] * bottom > 2, p.bone().name + " trails back");
			assertEquals(0, r[7] * bottom, 1e-6, p.bone().name + " stays in its plane");
			// never into the horse, whatever the swing
			for (double turn : new double[] {-12, 0, 12}) {
				for (double beat : new double[] {0, 9}) {
					for (double ph = 0; ph < 1; ph += 0.05) {
						ArmorCloth.angles(p, ArmorCloth.MAX_FLARE, ArmorCloth.MIN_TRAIL, turn, beat, ph, 2, out);
						assertTrue(out[0] * p.side() <= 1e-9, "outwards only");
						assertTrue(Math.abs(out[0]) <= most + 1e-9 && out[1] >= ArmorCloth.MIN_TRAIL && out[1] <= ArmorCloth.MAX_TRAIL);
					}
				}
			}
		}
	}

	// 1.49.2 (équipe C) : bardé, le cheval externe ne fouette plus de la queue à l'arrêt (son tronçon passerait à travers le
	// panneau arrière) ; les autres extras restent, et sans barde rien ne change
	@Test
	void aBardedExternalHorseSniffsInsteadOfSwishingItsTail() {
		Map<String, Double> lengths = new HashMap<>();
		for (String n : List.of("StandIdle", "Walk", "HeadShake", "TailSwish", "Sniff")) {
			lengths.put(n, 1.0);
		}
		for (boolean allowed : new boolean[] {true, false}) {
			HorseGait g = new HorseGait(new HorseGait.Speeds(), n -> lengths.getOrDefault(n, 0.0), 3L);
			g.tailSwish1492(allowed);
			Map<String, Integer> seen = new HashMap<>();
			String last = null;
			for (int i = 0; i < 20 * 600; i++) {
				g.update(0, 0, 0.05);
				String e = g.extra();
				if (e != null && !e.equals(last)) {
					seen.merge(e, 1, Integer::sum);
				}
				last = e;
			}
			assertEquals(allowed, seen.containsKey("TailSwish"), "TailSwish " + (allowed ? "played" : "never played") + ": " + seen);
			assertTrue(seen.containsKey("HeadShake") && seen.containsKey("Sniff"), "the other extras still: " + seen);
		}
	}

	@Test
	void theSwingHangsStillAtRestGrowsWithTheGaitAndStaysBounded() {
		ArmorCloth.Swing s = new ArmorCloth.Swing();
		for (int i = 0; i < 200; i++) {
			s.update(0.05, 0, 0, 0, 0, 0, 0, 0);
		}
		assertEquals(0, s.flare(), 1e-9);
		assertEquals(0, s.trail(), 1e-9);
		assertEquals(0, s.beat(), 1e-9);
		// a gallop: the cloth flares and trails, within its bounds; the steps beat
		double phase = 0, most = 0;
		for (int i = 0; i < 200; i++) {
			phase += 0.05 / 0.45;
			s.update(0.05, 0.32, 0, 0, 0, 0, 1, phase);
			most = Math.max(most, s.flare());
			assertTrue(s.flare() >= 0 && s.flare() <= ArmorCloth.MAX_FLARE);
			assertTrue(s.trail() >= ArmorCloth.MIN_TRAIL && s.trail() <= ArmorCloth.MAX_TRAIL);
		}
		assertTrue(s.flare() > 12, "flares at the gallop: " + s.flare());
		assertTrue(s.trail() > 6, "trails back at the gallop: " + s.trail());
		assertTrue(s.beat() > 5, "the steps beat: " + s.beat());
		// a walk flares less than a gallop
		ArmorCloth.Swing w = new ArmorCloth.Swing();
		for (int i = 0; i < 200; i++) {
			w.update(0.05, 0.04, 0, 0, 1, 0, 0, i * 0.05);
		}
		assertTrue(w.flare() < s.flare() / 3, "walk " + w.flare() + " < gallop " + s.flare());
		assertEquals(1, w.beats(), 1e-9);
		// a trot beats twice a cycle
		w.update(0.05, 0.12, 0, 0, 0, 1, 0, 0.3);
		assertEquals(2, w.beats(), 1e-9);
		// backing up: no flare, the cloth leans forward a little
		ArmorCloth.Swing b = new ArmorCloth.Swing();
		for (int i = 0; i < 200; i++) {
			b.update(0.05, -0.1, 0, 0, 1, 0, 0, 0);
		}
		assertEquals(0, b.flare(), 1e-6);
		assertTrue(b.trail() < 0);
		// a hard stop throws it forward, a turn to the right throws the left side out
		ArmorCloth.Swing t = new ArmorCloth.Swing();
		for (int i = 0; i < 100; i++) {
			t.update(0.05, 0.3, 0, 6, 0, 0, 1, 0);
		}
		assertTrue(t.turnFlare() > 0, "a turn to the right: the left side flares more: " + t.turnFlare());
		// nothing breaks it: no time, a long pause, nonsense
		double f = t.flare();
		t.update(0, 0.3, 0, 0, 0, 0, 1, 0);
		assertEquals(f, t.flare(), 1e-12, "no time: nothing moves");
		t.update(Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN);
		t.update(1000, 50, 50, 50, 1, 1, 1, 7.5);
		assertFalse(Double.isNaN(t.flare()) || Double.isNaN(t.trail()) || Double.isNaN(t.turnFlare()) || Double.isNaN(t.beat()));
		assertTrue(t.flare() <= ArmorCloth.MAX_FLARE && t.trail() <= ArmorCloth.MAX_TRAIL);
		t.rest();
		assertEquals(0, t.flare() + t.trail() + t.turnFlare() + t.beat(), 1e-12);
	}

	// ------------------------------------------------------------------ the ten bardings on the mod's own horse

	/** The horse's animations checked, with their weight ("Rear@0.3": the engine plays Rear at 30 %). */
	static final String[] ANIMS = {"StandIdle", "Walk", "Trot", "Canter", "Gallop", "WalkingBackwards", "HeadShake", "TailSwish", "Sniff",
			"TurnLeftCycle", "TurnRightCycle", "HeadToss", "SpeedUp", "SlowDown", "Rear", "Rear@0.3", "Pawning", "EatingHalfHeight",
			"EatingHalfHeight@0.8", "Petted", "Spook"};
	/** The pans' extreme angles (flare, trail) checked, as rendu.py --verif --pans. */
	static final double[][] PAN_POSES = {{0, ArmorCloth.MIN_TRAIL}, {0, ArmorCloth.MAX_TRAIL}, {ArmorCloth.MAX_FLARE, ArmorCloth.MIN_TRAIL},
			{ArmorCloth.MAX_FLARE, 0}, {ArmorCloth.MAX_FLARE, ArmorCloth.MAX_TRAIL}};
	static final List<String> HAIR = List.of("Lock", "Mane", "Forelock", "Bang", "TailHair", "Crin");
	/** Depth (pixels) beyond which two boxes cross. */
	static final double TOLERANCE = 0.05;

	@Test
	void noBardingEntersTheModsHorseEvenWithItsClothFlying() {
		JsonObject horseJson = CaravanModelTest.resource("/assets/medievalships/models/entity/caravane_cheval.bbmodel");
		Assumptions.assumeTrue(horseJson != null, "the mod's horse is not there");
		BbModel h = new BbModel(horseJson, null, null);
		HorseRig rig = new HorseRig(h, 1.0, false);
		List<Box> body = boxes(horseJson, true);
		assertTrue(body.size() > 30, "the horse's body: " + body.size());
		List<Fit> fits = new ArrayList<>();
		for (CaravanType t : CaravanType.ALL) {
			JsonObject json = armor(t);
			if (json != null) {
				BbModel a = new BbModel(json, null, null, true);
				Fit f = new Fit(t.id(), rig.attach(a), boxes(json, false), ArmorCloth.pans(a));
				assertEquals(List.of(), f.fit.unmatched, t.id());
				fits.add(f);
			}
		}
		Assumptions.assumeTrue(!fits.isEmpty(), "the armours are not there");
		List<String> hits = new ArrayList<>();
		double worst = 0;
		int poses = 0;
		BbModel.Pose pose = h.newPose();
		double[] angles = new double[2];
		for (String spec : ANIMS) {
			String anim = spec.contains("@") ? spec.substring(0, spec.indexOf('@')) : spec;
			float weight = spec.contains("@") ? Float.parseFloat(spec.substring(spec.indexOf('@') + 1)) : 1f;
			if (!h.animations.containsKey(anim)) {
				continue;
			}
			float length = Math.max(0.05f, (float) h.animations.get(anim).length);
			for (int k = 0; k < 16; k++) {
				float time = length * k / 16f;
				rig.pose(pose, List.of(new HorseGait.Layer(anim, time, weight)));
				poses++;
				List<double[][]> bodyObb = new ArrayList<>(body.size());
				for (Box b : body) {
					bodyObb.add(obb(posedHorse(rig, pose, b)));
				}
				for (Fit f : fits) {
					for (int variant = -1; variant < PAN_POSES.length; variant++) {
						for (Box a : f.boxes) {
							boolean pan = a.name.startsWith(BbModel.PAN_PREFIX);
							if (variant >= 0 && !pan) {
								continue; // the other pieces are checked once (variant -1)
							}
							float[] panRot = null;
							if (pan && variant >= 0) {
								ArmorCloth.Pan p = f.pan(a.name);
								ArmorCloth.angles(p, PAN_POSES[variant][0], PAN_POSES[variant][1], 0, 0, 0, 1, angles);
								panRot = new float[] {(float) angles[0], 0, (float) angles[1]};
							}
							double[][] ao = obb(posedArmor(rig, pose, f, a, panRot));
							for (int j = 0; j < body.size(); j++) {
								double d = depth(ao, bodyObb.get(j)) * 16;
								if (d > TOLERANCE) {
									worst = Math.max(worst, d);
									if (hits.size() < 40) {
										hits.add(String.format(Locale.ROOT, "%s %s / %s %.2f px (%s t=%.2f%s)", f.id, a.name, body.get(j).bone, d, spec, time,
												variant >= 0 ? " pans " + PAN_POSES[variant][0] + "/" + PAN_POSES[variant][1] : ""));
									}
								}
							}
						}
					}
				}
			}
		}
		System.out.printf(Locale.ROOT, "[bardes 1.48] %d bardes, %d poses du cheval de secours, pans à 5 angles extrêmes : %d traversées (pire %.3f px)%n",
				fits.size(), poses, hits.size(), worst);
		assertTrue(poses > 200, "poses: " + poses);
		assertEquals(List.of(), hits, "nothing of the bardings enters the horse");
	}

	// ------------------------------------------------------------------ boxes

	/** An element: its bone (top-level group for an armour, own group for the horse), its 8 corners in the file. */
	record Box(String name, String bone, double[][] corners) {
	}

	record Fit(String id, HorseRig.Armor fit, List<Box> boxes, List<ArmorCloth.Pan> pans) {
		ArmorCloth.Pan pan(String name) {
			for (ArmorCloth.Pan p : pans) {
				if (p.bone().name.equals(name)) {
					return p;
				}
			}
			throw new AssertionError(name);
		}

		int part(String bone) {
			for (int i = 0; i < fit.parts.size(); i++) {
				if (fit.parts.get(i).name.equals(bone)) {
					return i;
				}
			}
			throw new AssertionError(bone);
		}
	}

	static List<Box> boxes(JsonObject json, boolean horse) {
		Map<String, JsonObject> byUuid = new HashMap<>();
		for (JsonElement e : json.getAsJsonArray("elements")) {
			byUuid.put(e.getAsJsonObject().get("uuid").getAsString(), e.getAsJsonObject());
		}
		List<Box> out = new ArrayList<>();
		for (JsonElement g : json.getAsJsonArray("outliner")) {
			if (g.isJsonObject()) {
				walk(g.getAsJsonObject(), g.getAsJsonObject().get("name").getAsString(), new ArrayList<>(), byUuid, horse, out);
			}
		}
		return out;
	}

	private static void walk(JsonObject g, String top, List<String> chain, Map<String, JsonObject> byUuid, boolean horse, List<Box> out) {
		String name = g.get("name").getAsString();
		List<String> c = new ArrayList<>(chain);
		c.add(name);
		for (JsonElement ch : g.getAsJsonArray("children")) {
			if (ch.isJsonObject()) {
				walk(ch.getAsJsonObject(), top, c, byUuid, horse, out);
				continue;
			}
			JsonObject e = byUuid.get(ch.getAsString());
			if (e == null) {
				continue;
			}
			String en = e.get("name").getAsString();
			if (horse && (en.startsWith("crin") || c.stream().anyMatch(b -> b.startsWith("Saddle") || b.startsWith("Wings")
					|| HAIR.stream().anyMatch(b::startsWith) || b.matches("Tail[1-8].*")))) {
				continue; // hair (the armour may lie on it) and hidden pieces
			}
			double[] f = vec(e, "from"), t = vec(e, "to"), o = vec(e, "origin"), r = e.has("rotation") ? vec(e, "rotation") : new double[3];
			double inflate = e.has("inflate") ? e.get("inflate").getAsDouble() : 0;
			float[] R = BbModel.rotationMatrix(new float[] {(float) r[0], (float) r[1], (float) r[2]}, new float[9]);
			double[][] corners = new double[8][];
			for (int i = 0; i < 8; i++) {
				double[] p = {(i & 1) != 0 ? t[0] + inflate : f[0] - inflate, (i & 2) != 0 ? t[1] + inflate : f[1] - inflate,
						(i & 4) != 0 ? t[2] + inflate : f[2] - inflate};
				corners[i] = rotate(R, p, o);
			}
			out.add(new Box(en, horse ? name : top, corners));
		}
	}

	static double[] vec(JsonObject e, String k) {
		var a = e.getAsJsonArray(k);
		return new double[] {a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble()};
	}

	static double[] rotate(float[] R, double[] p, double[] o) {
		double x = p[0] - o[0], y = p[1] - o[1], z = p[2] - o[2];
		return new double[] {R[0] * x + R[1] * y + R[2] * z + o[0], R[3] * x + R[4] * y + R[5] * z + o[1], R[6] * x + R[7] * y + R[8] * z + o[2]};
	}

	/** Pixels of the file -> local blocks (as the model draws them: x and z turned round). */
	static double[] blocks(double[] p) {
		return new double[] {-p[0] / 16, p[1] / 16, -p[2] / 16};
	}

	static double[][] posedHorse(HorseRig rig, BbModel.Pose pose, Box b) {
		BbModel.Bone bone = rig.model.bonesByName.get(b.bone);
		float[] rest = rig.model.restTransform(bone), m = rig.boneTransform(pose, bone);
		double[][] out = new double[8][];
		for (int i = 0; i < 8; i++) {
			out[i] = HorseRig.apply(m, blocks(HorseRig.apply(rest, b.corners[i])));
		}
		return out;
	}

	static double[][] posedArmor(HorseRig rig, BbModel.Pose pose, Fit f, Box b, float[] panRot) {
		float[] m = rig.armorTransform(pose, f.fit, f.part(b.bone));
		float[] R = panRot == null ? null : BbModel.rotationMatrix(panRot, new float[9]);
		double[] o = null;
		if (R != null) {
			float[] po = f.pan(b.name).bone().origin;
			o = new double[] {po[0], po[1], po[2]};
		}
		double[][] out = new double[8][];
		for (int i = 0; i < 8; i++) {
			double[] p = R == null ? b.corners[i] : rotate(R, b.corners[i], o);
			out[i] = HorseRig.apply(m, blocks(p));
		}
		return out;
	}

	/** Centre, axes (rows) and half sizes of a box given by its 8 corners (order of {@link #walk}). */
	static double[][] obb(double[][] c) {
		double[][] o = new double[6][];
		double[] centre = new double[3];
		for (double[] p : c) {
			for (int a = 0; a < 3; a++) {
				centre[a] += p[a] / 8;
			}
		}
		o[0] = centre;
		double[] half = new double[3];
		int[] other = {1, 2, 4};
		for (int k = 0; k < 3; k++) {
			double[] e = {c[other[k]][0] - c[0][0], c[other[k]][1] - c[0][1], c[other[k]][2] - c[0][2]};
			double len = Math.sqrt(e[0] * e[0] + e[1] * e[1] + e[2] * e[2]);
			o[1 + k] = len > 1e-9 ? new double[] {e[0] / len, e[1] / len, e[2] / len} : new double[] {k == 0 ? 1 : 0, k == 1 ? 1 : 0, k == 2 ? 1 : 0};
			half[k] = len / 2;
		}
		o[4] = half;
		double[] ext = new double[3];
		for (int a = 0; a < 3; a++) {
			for (int k = 0; k < 3; k++) {
				ext[a] += Math.abs(o[1 + k][a]) * half[k];
			}
		}
		o[5] = ext;
		return o;
	}

	/** How deep two boxes cross (blocks; 0 when apart): the smallest overlap over the 15 separating axes. */
	static double depth(double[][] a, double[][] b) {
		for (int i = 0; i < 3; i++) {
			if (Math.abs(a[0][i] - b[0][i]) > a[5][i] + b[5][i]) {
				return 0;
			}
		}
		double[] d = {b[0][0] - a[0][0], b[0][1] - a[0][1], b[0][2] - a[0][2]};
		double best = Double.MAX_VALUE;
		double[][] axes = new double[15][];
		for (int i = 0; i < 3; i++) {
			axes[i] = a[1 + i];
			axes[3 + i] = b[1 + i];
			for (int j = 0; j < 3; j++) {
				axes[6 + i * 3 + j] = cross(a[1 + i], b[1 + j]);
			}
		}
		for (double[] l : axes) {
			double len = Math.sqrt(dot(l, l));
			if (len < 1e-6) {
				continue;
			}
			double ra = 0, rb = 0;
			for (int k = 0; k < 3; k++) {
				ra += a[4][k] * Math.abs(dot(a[1 + k], l)) / len;
				rb += b[4][k] * Math.abs(dot(b[1 + k], l)) / len;
			}
			double overlap = ra + rb - Math.abs(dot(d, l)) / len;
			if (overlap <= 0) {
				return 0;
			}
			best = Math.min(best, overlap);
		}
		return best;
	}

	static double dot(double[] a, double[] b) {
		return a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
	}

	static double[] cross(double[] a, double[] b) {
		return new double[] {a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]};
	}

	static int quads(BbModel m) {
		int n = 0;
		for (BbModel.Bone b : m.bones) {
			n += b.quads.size();
		}
		return n;
	}

	static JsonObject element(JsonObject json, String name) {
		for (JsonElement e : json.getAsJsonArray("elements")) {
			if (e.getAsJsonObject().get("name").getAsString().equals(name)) {
				return e.getAsJsonObject();
			}
		}
		throw new AssertionError(name);
	}

	static double[] from(JsonObject e) {
		return vec(e, "from");
	}

	static double[] to(JsonObject e) {
		return vec(e, "to");
	}

	/** 1.49.4 (équipe C): an element's rotation (degrees about X, Y, Z; none: zeros). */
	static double[] rotation(JsonObject e) {
		return e.has("rotation") ? vec(e, "rotation") : new double[3];
	}
}
