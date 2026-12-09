package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.lang.management.ManagementFactory;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;

/**
 * 1.48.1 (équipe D) : les bordures du toit et les rideaux ({@link CaravanCloth}). Sur un modèle d'essai : l'orientation
 * (axe mince) et le côté (pivot) de chaque pan, la charnière au bord haut ; un pan de côté ne s'ouvre jamais que vers
 * l'extérieur (gauche et droite en miroir exact en ligne droite), le côté extérieur d'un virage s'ouvre plus, le pan avant
 * est rabattu vers l'arrière en avançant (dans la place qu'il a), le pan arrière soulevé vers l'arrière, à l'arrêt ils
 * pendent ; le balancement amorti, sans à-coup ; rien d'alloué par image. Sur les dix caravanes livrées (modèle complet et
 * modèle de loin) : chaque {@code tissu_*} / {@code rideau_*} reconnu, côté et orientation conformes à son nom, et aux
 * angles extrêmes que le gréement peut leur donner, aucun pan n'entre dans la caisse, le toit ni le mobilier (boîtes des
 * éléments du fichier, au-delà de ce qu'il touchait déjà au repos).
 */
class CaravanClothTest {
	private static final String FACES = "\"faces\": {\"north\": {\"uv\": [0, 0, 1, 1], \"texture\": 0}, \"south\": {\"uv\": [0, 0, 1, 1], \"texture\": 0},"
			+ " \"east\": {\"uv\": [0, 0, 1, 1], \"texture\": 0}, \"west\": {\"uv\": [0, 0, 1, 1], \"texture\": 0}, \"up\": {\"uv\": [0, 0, 1, 1], \"texture\": 0},"
			+ " \"down\": {\"uv\": [0, 0, 1, 1], \"texture\": 0}}";

	private static String el(String uuid, String name, double[] from, double[] to) {
		return String.format(Locale.ROOT, "{\"uuid\": \"%s\", \"name\": \"%s\", \"from\": [%s, %s, %s], \"to\": [%s, %s, %s], %s}", uuid, name, from[0], from[1],
				from[2], to[0], to[1], to[2], FACES);
	}

	/**
	 * Une caisse de 40 x 30 x 80 px (x -20..20, y 20..50, z -40..40, l'avant vers -Z), un toit, et ses pans : un de chaque
	 * côté (plan x = ±20.5, du toit vers le bas), un devant sous l'avancée du toit (plan z = -50), un derrière (z = 40.5),
	 * une liane étroite à gauche, un rideau dans la paroi avant dont le pivot est 3 px sous son bord haut.
	 */
	static BbModel model() {
		StringBuilder els = new StringBuilder();
		els.append(el("c", "caisse_bloc", new double[] {-20, 20, -40}, new double[] {20, 50, 40})).append(',');
		els.append(el("t", "toit", new double[] {-21, 50, -52}, new double[] {21, 52, 42})).append(',');
		els.append(el("g", "toile_g", new double[] {-20.5, 43, -38}, new double[] {-20.5, 50, 38})).append(',');
		els.append(el("d", "toile_d", new double[] {20.5, 43, -38}, new double[] {20.5, 50, 38})).append(',');
		els.append(el("a", "lambrequin_av", new double[] {-16, 44, -50}, new double[] {16, 50, -50})).append(',');
		els.append(el("r", "lambrequin_ar", new double[] {-16, 44, 40.5}, new double[] {16, 50, 40.5})).append(',');
		els.append(el("l", "liane", new double[] {-21, 34, -10}, new double[] {-21, 50, -6})).append(',');
		els.append(el("p", "rideau", new double[] {-4, 30, -40.2}, new double[] {4, 46, -40.2}));
		String json = "{\"resolution\": {\"width\": 16, \"height\": 16}, \"elements\": [" + els + "],"
				+ " \"outliner\": [{\"name\": \"caisse\", \"origin\": [0, 20, 0], \"children\": [\"c\", \"t\","
				+ " {\"name\": \"tissu_g\", \"origin\": [-20.5, 50, 0], \"children\": [\"g\"]},"
				+ " {\"name\": \"tissu_d\", \"origin\": [20.5, 50, 0], \"children\": [\"d\"]},"
				+ " {\"name\": \"tissu_av\", \"origin\": [0, 50, -50], \"children\": [\"a\"]},"
				+ " {\"name\": \"tissu_ar\", \"origin\": [0, 50, 40.5], \"children\": [\"r\"]},"
				+ " {\"name\": \"tissu_liane_g0\", \"origin\": [-21, 50, -8], \"children\": [\"l\"]},"
				+ " {\"name\": \"rideau_av\", \"origin\": [0, 43, -40.2], \"children\": [\"p\"]}]}]}";
		JsonObject o = JsonParser.parseString(json).getAsJsonObject();
		CaravanRig.prepare(o);
		return new BbModel(o, null, null);
	}

	private static Map<String, CaravanCloth.Pan> byName(CaravanRig rig) {
		Map<String, CaravanCloth.Pan> m = new HashMap<>();
		for (CaravanCloth.Pan p : rig.clothPans()) {
			m.put(p.bone().name, p);
		}
		return m;
	}

	/** Un état de marche : vitesse (b/t), virage (°/t, positif à droite), allures. */
	private static CaravanRig.State state(double speed, double turn, double accel) {
		CaravanRig.State s = new CaravanRig.State();
		s.speed = speed;
		s.turn = turn;
		s.accel = accel;
		s.time = 1.3;
		s.gallop = speed > 0.2 ? 1 : 0;
		s.trot = speed > 0.1 && speed <= 0.2 ? 1 : 0;
		s.walk = speed > 0.01 && speed <= 0.1 ? 1 : 0;
		return s;
	}

	private static float[] rot(BbModel m, BbModel.Pose pose, String bone) {
		return pose.rot[m.bonesByName.get(bone).index];
	}

	@Test
	void orientationSideAndHingeReadOnTheGeometry() {
		BbModel m = model();
		CaravanRig rig = new CaravanRig(m, 0.5, 0.6);
		Map<String, CaravanCloth.Pan> p = byName(rig);
		assertEquals(6, p.size());
		assertEquals(CaravanCloth.Kind.SIDE, p.get("tissu_g").kind());
		assertEquals(-1, p.get("tissu_g").sign(), "à gauche (-X)");
		assertTrue(p.get("tissu_g").left() && !p.get("tissu_g").right());
		assertEquals(CaravanCloth.Kind.SIDE, p.get("tissu_d").kind());
		assertEquals(1, p.get("tissu_d").sign(), "à droite (+X)");
		assertEquals(CaravanCloth.Kind.FRONT, p.get("tissu_av").kind());
		assertEquals(CaravanCloth.Kind.BACK, p.get("tissu_ar").kind());
		assertEquals(CaravanCloth.Kind.SIDE, p.get("tissu_liane_g0").kind());
		assertEquals(CaravanCloth.Kind.FRONT, p.get("rideau_av").kind());
		assertTrue(p.get("rideau_av").curtain());
		// la charnière : le bord haut, sur le plan du pan
		assertEquals(50, p.get("tissu_g").hy(), 1e-4);
		assertEquals(-20.5, p.get("tissu_g").hx(), 1e-4);
		assertEquals(7, p.get("tissu_g").height(), 1e-4);
		assertEquals(76, p.get("tissu_g").width(), 1e-4);
		assertEquals(-50, p.get("tissu_av").hz(), 1e-4);
		// le rideau : pivot 3 px sous son bord haut, signalé ; sa charnière reste le bord haut
		assertEquals(46, p.get("rideau_av").hy(), 1e-4);
		assertEquals(3, p.get("rideau_av").pivotOff(), 1e-4);
		assertTrue(p.get("tissu_g").pivotOff() < CaravanCloth.PIVOT_TOLERANCE);
		// étroite, la liane peut se pencher dans son plan ; la longue toile non
		assertEquals(1, p.get("tissu_liane_g0").lean(), 1e-9);
		assertEquals(0, p.get("tissu_g").lean(), 1e-9);
		// la place : le pan avant a de la place derrière lui (l'avancée du toit), le rideau aucune (la paroi), un pan de côté
		// ne va jamais vers l'intérieur
		assertTrue(p.get("tissu_av").roomIn() > 20, "pan avant : place derrière " + p.get("tissu_av").roomIn());
		assertTrue(p.get("rideau_av").roomIn() < 2.5, "rideau contre la paroi : " + p.get("rideau_av").roomIn());
		assertEquals(0, p.get("tissu_g").roomIn(), 1e-9);
		assertEquals(CaravanCloth.MAX_OPEN, p.get("tissu_g").roomOut(), 1e-9);
	}

	@Test
	void sidePansOpenOutwardsOnlyMirroredFrontTrailsBackBackLifts() {
		BbModel m = model();
		CaravanRig rig = new CaravanRig(m, 0.5, 0.6);
		// au galop, en ligne droite : gauche vers -X (rz < 0), droite vers +X (rz > 0), miroir exact
		BbModel.Pose pose = m.newPose();
		rig.pose(pose, state(0.26, 0, 0));
		float[] g = rot(m, pose, "tissu_g"), d = rot(m, pose, "tissu_d");
		assertTrue(g[2] < -10, "gauche vers l'extérieur " + g[2]);
		assertTrue(d[2] > 10, "droite vers l'extérieur " + d[2]);
		assertEquals(-g[2], d[2], 1e-4, "miroir");
		assertEquals(0, g[0], 1e-4, "une longue toile ne tourne pas dans son plan");
		// le pan avant rabattu vers l'arrière (bas vers +Z : rx < 0), le pan arrière soulevé vers l'arrière (rx < 0 aussi)
		assertTrue(rot(m, pose, "tissu_av")[0] < -5, "avant rabattu vers l'arrière " + rot(m, pose, "tissu_av")[0]);
		assertTrue(rot(m, pose, "tissu_ar")[0] < -5, "arrière soulevé vers l'arrière " + rot(m, pose, "tissu_ar")[0]);
		// la liane penche vers l'arrière dans son plan (rx < 0) et s'évase (rz < 0)
		assertTrue(rot(m, pose, "tissu_liane_g0")[0] < -3 && rot(m, pose, "tissu_liane_g0")[2] < 0);
		// le rideau contre la paroi : jamais dedans
		assertTrue(rot(m, pose, "rideau_av")[0] >= -2.0, "rideau " + rot(m, pose, "rideau_av")[0]);
		// le pan tourne autour de son bord haut : le bas de la toile gauche s'écarte de la paroi, le haut reste en place
		List<float[]> quads = new ArrayList<>();
		BbModel.Pose only = m.newPose();
		rig.pose(only, state(0.26, 0, 0));
		int body = m.bonesByName.get("caisse").index; // the body's own sway left out: the pan about its hinge alone
		java.util.Arrays.fill(only.rot[body], 0f);
		java.util.Arrays.fill(only.pos[body], 0f);
		m.solo(only, "tissu_g");
		m.render(only, (pp, uv, n, gl) -> quads.add(pp.clone()));
		double minX = 0, topX = 0;
		for (float[] q : quads) {
			for (int k = 0; k < 4; k++) {
				double x = -q[k * 3] * 16, y = q[k * 3 + 1] * 16; // model-local blocks back to Blockbench pixels
				minX = Math.min(minX, x);
				if (y > 49.9) {
					topX = x;
				}
			}
		}
		assertTrue(minX < -22, "le bas de la toile gauche s'écarte (" + minX + ")");
		assertEquals(-20.5, topX, 0.05, "son bord haut reste sur la charnière");
		// en freinant, le pan avant est jeté vers l'avant (rx > 0)
		BbModel.Pose brake = m.newPose();
		CaravanRig.State b = state(0.02, 0, -0.012);
		rig.pose(brake, b);
		assertTrue(rot(m, brake, "tissu_av")[0] > 0, "freinage : avant jeté vers l'avant " + rot(m, brake, "tissu_av")[0]);
	}

	@Test
	void theOuterSideOpensMoreInATurn() {
		BbModel m = model();
		CaravanRig rig = new CaravanRig(m, 0.5, 0.6);
		BbModel.Pose right = m.newPose();
		rig.pose(right, state(0.17, 3, 0)); // un virage à droite au trot : la gauche est à l'extérieur
		assertTrue(-rot(m, right, "tissu_g")[2] > rot(m, right, "tissu_d")[2] + 5,
				"virage à droite : gauche " + rot(m, right, "tissu_g")[2] + ", droite " + rot(m, right, "tissu_d")[2]);
		BbModel.Pose left = m.newPose();
		rig.pose(left, state(0.17, -3, 0));
		assertTrue(rot(m, left, "tissu_d")[2] > -rot(m, left, "tissu_g")[2] + 5, "virage à gauche : la droite s'ouvre plus");
	}

	@Test
	void neverInwardsWhateverTheRoad() {
		BbModel m = model();
		CaravanRig rig = new CaravanRig(m, 0.5, 0.6);
		Map<String, CaravanCloth.Pan> pans = byName(rig);
		Random r = new Random(7);
		double[] out = new double[3];
		for (int i = 0; i < 20000; i++) {
			double flare = r.nextDouble() * 45, trail = -25 + r.nextDouble() * 60, turn = -16 + r.nextDouble() * 32, bump = -14 + r.nextDouble() * 28;
			double wave = r.nextDouble() * 100, amp = r.nextDouble() * 9, beat = r.nextDouble() * 7, stride = r.nextDouble();
			for (CaravanCloth.Pan p : pans.values()) {
				CaravanCloth.angles(p, flare, trail, turn, bump, wave, amp, beat, stride, out);
				if (p.kind() == CaravanCloth.Kind.SIDE) {
					assertTrue(out[1] * p.sign() >= -1e-9, p.bone().name + " jamais vers la paroi : rz " + out[1]);
					assertTrue(Math.abs(out[1]) <= Math.min(CaravanCloth.MAX_OPEN, p.roomOut()) + 1e-9);
				} else {
					// rx = -sign * open : vers l'intérieur au plus de sa place
					double open = -out[0] * p.sign();
					assertTrue(open >= -Math.min(CaravanCloth.MAX_IN, p.roomIn()) - 1e-9, p.bone().name + " " + open);
					assertTrue(open <= Math.min(CaravanCloth.MAX_OPEN, p.roomOut()) + 1e-9);
				}
				if (p.curtain()) {
					assertTrue(Math.abs(out[0]) <= CaravanCloth.MAX_CURTAIN + 1e-9 && Math.abs(out[1]) <= CaravanCloth.MAX_LEAN_ACROSS + 1e-9);
				}
			}
		}
	}

	@Test
	void atAStandstillTheyHangSwayingALittle() {
		BbModel m = model();
		CaravanRig rig = new CaravanRig(m, 0.5, 0.6);
		CaravanCloth.Swing sw = new CaravanCloth.Swing();
		double max = 0;
		for (int i = 0; i < 600; i++) {
			sw.update(1 / 60.0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
			CaravanRig.State s = state(0, 0, 0);
			s.cloth = true;
			s.clothFlare = sw.flare();
			s.clothTrail = sw.trail();
			s.clothTurn = sw.turn();
			s.clothBump = sw.bump();
			s.clothWave = sw.wave();
			s.clothWaveAmp = sw.waveAmp();
			s.clothBeat = sw.beat();
			BbModel.Pose pose = m.newPose();
			rig.pose(pose, s);
			float[] g = rot(m, pose, "tissu_g");
			assertTrue(g[2] <= 1e-6, "toujours vers l'extérieur");
			max = Math.max(max, -g[2]);
		}
		assertTrue(max > 0.3 && max < 2.5, "à l'arrêt : un léger balancement (" + max + "°)");
	}

	@Test
	void theSwingIsDampedWithoutJerks() {
		CaravanCloth.Swing sw = new CaravanCloth.Swing();
		double prevFlare = 0, prevTrail = 0, maxStep = 0, peak = 0;
		Random r = new Random(3);
		for (int i = 0; i < 1200; i++) {
			double speed = i < 300 ? 0 : i < 900 ? 0.26 : 0;
			double kick = i == 300 ? -0.9 : i == 900 ? 0.6 : 0;
			sw.update(1 / 60.0, speed, i == 300 ? 0.02 : 0, 0, 0.2, kick, r.nextGaussian(), 0, 0, speed > 0 ? 1 : 0);
			maxStep = Math.max(maxStep, Math.max(Math.abs(sw.flare() - prevFlare), Math.abs(sw.trail() - prevTrail)));
			prevFlare = sw.flare();
			prevTrail = sw.trail();
			if (i > 300 && i < 900) {
				peak = Math.max(peak, sw.flare());
			}
		}
		assertTrue(maxStep < 3.0, "pas de saut d'une image à l'autre (" + maxStep + "°)");
		assertTrue(peak > CaravanCloth.flareFor(1) * 0.9 && peak < CaravanCloth.MAX_OPEN + 6, "l'évasement monte avec la vitesse (" + peak + ")");
		// arrêtée : il retombe, amorti
		for (int i = 0; i < 600; i++) {
			sw.update(1 / 60.0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
		}
		assertEquals(0, sw.flare(), 0.05);
		assertEquals(0, sw.trail(), 0.05);
		assertTrue(Math.abs(sw.bump()) < 0.05);
		// à 30 ou à 144 images par seconde : le même mouvement
		CaravanCloth.Swing a = new CaravanCloth.Swing(), b = new CaravanCloth.Swing();
		for (int i = 0; i < 60; i++) {
			a.update(1 / 30.0, 0.26, 0, 2, 0, 0, 0, 0, 0, 1);
		}
		for (int i = 0; i < 288; i++) {
			b.update(1 / 144.0, 0.26, 0, 2, 0, 0, 0, 0, 0, 1);
		}
		assertEquals(a.flare(), b.flare(), 0.2);
		assertEquals(a.turn(), b.turn(), 0.2);
		// l'évasement monte avec la vitesse
		assertTrue(CaravanCloth.flareFor(0.25) < CaravanCloth.flareFor(0.5) && CaravanCloth.flareFor(0.5) < CaravanCloth.flareFor(1));
		assertTrue(CaravanCloth.trailFor(1, 0) > 0 && CaravanCloth.trailFor(0, 0.01) > 0 && CaravanCloth.trailFor(0, -0.01) < 0);
		assertTrue(CaravanCloth.turnFor(0.26, 3) > 0 && CaravanCloth.turnFor(0.26, -3) < 0);
	}

	@Test
	void nothingAllocatedPerFrame() {
		BbModel m = model();
		CaravanRig rig = new CaravanRig(m, 0.5, 0.6);
		List<CaravanCloth.Pan> pans = rig.clothPans();
		BbModel.Pose pose = m.newPose();
		double[] scratch = new double[3];
		CaravanCloth.Swing sw = new CaravanCloth.Swing();
		for (int i = 0; i < 20000; i++) {
			sw.update(0.016, 0.2, 0.001, 1, 0.3, i % 100 == 0 ? -0.5 : 0, 0.3, 0, 0, 1);
			CaravanCloth.pose(pose, pans, sw.flare(), sw.trail(), sw.turn(), sw.bump(), sw.wave(), sw.waveAmp(), sw.beat(), i / 100.0, 1, scratch);
		}
		java.lang.management.ThreadMXBean mx = ManagementFactory.getThreadMXBean();
		if (!(mx instanceof com.sun.management.ThreadMXBean bean) || !bean.isThreadAllocatedMemorySupported()) {
			return;
		}
		long id = Thread.currentThread().getId();
		long before = bean.getThreadAllocatedBytes(id);
		for (int i = 0; i < 20000; i++) {
			sw.update(0.016, 0.2, 0.001, 1, 0.3, i % 100 == 0 ? -0.5 : 0, 0.3, 0, 0, 1);
			CaravanCloth.pose(pose, pans, sw.flare(), sw.trail(), sw.turn(), sw.bump(), sw.wave(), sw.waveAmp(), sw.beat(), i / 100.0, 1, scratch);
		}
		long after = bean.getThreadAllocatedBytes(id);
		assertTrue(after - before < 4096, "rien d'alloué par image (" + (after - before) + " octets pour 20 000 images)");
	}

	// ------------------------------------------------------------------ les dix caravanes livrées

	/** Côté attendu d'après le nom d'un tissu : _g (et tissu_0 des caravanes 6–10) à gauche, _d (tissu_1) à droite ; null sinon. */
	private static Integer sideByName(String name) {
		String n = name.toLowerCase(Locale.ROOT);
		if (n.startsWith("rideau_")) {
			return null;
		}
		if (n.startsWith("tissu_liane_g") || n.endsWith("_g") || n.equals("tissu_0")) {
			return -1;
		}
		if (n.startsWith("tissu_liane_d") || n.endsWith("_d") || n.equals("tissu_1")) {
			return 1;
		}
		return null;
	}

	/** Les boîtes des éléments d'un fichier (from/to gonflés, rotation de l'élément), hors tissus, rideaux et faisceaux. */
	record Box(String name, double[] lo, double[] hi, double[] rot, double[] origin) {
		double depth(double x, double y, double z) {
			double[] p = {x, y, z};
			if (rot[0] != 0 || rot[1] != 0 || rot[2] != 0) {
				p = inverse(p, rot, origin);
			}
			double d = Double.MAX_VALUE;
			for (int a = 0; a < 3; a++) {
				d = Math.min(d, Math.min(p[a] - lo[a], hi[a] - p[a]));
			}
			return d;
		}

		private static double[] inverse(double[] p, double[] r, double[] o) {
			double x = p[0] - o[0], y = p[1] - o[1], z = p[2] - o[2];
			double a = Math.toRadians(-r[2]);
			double x1 = x * Math.cos(a) - y * Math.sin(a), y1 = x * Math.sin(a) + y * Math.cos(a);
			double b = Math.toRadians(-r[1]);
			double x2 = x1 * Math.cos(b) + z * Math.sin(b), z2 = -x1 * Math.sin(b) + z * Math.cos(b);
			double c = Math.toRadians(-r[0]);
			double y3 = y1 * Math.cos(c) - z2 * Math.sin(c), z3 = y1 * Math.sin(c) + z2 * Math.cos(c);
			return new double[] {x2 + o[0], y3 + o[1], z3 + o[2]};
		}
	}

	private static double[] vec(JsonObject o, String k) {
		if (!o.has(k)) {
			return new double[3];
		}
		var a = o.getAsJsonArray(k);
		return new double[] {a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble()};
	}

	/** Elements of the cloth bones (and their children), by bone name; every other element's box. */
	private static void split(JsonObject json, Map<String, List<JsonObject>> cloth, List<Box> others) {
		Map<String, JsonObject> els = new HashMap<>();
		for (JsonElement e : json.getAsJsonArray("elements")) {
			JsonObject o = e.getAsJsonObject();
			els.put(o.get("uuid").getAsString(), o);
		}
		Set<String> taken = new HashSet<>();
		Set<String> fx = new HashSet<>();
		for (JsonElement e : json.getAsJsonArray("outliner")) {
			if (e.isJsonObject()) {
				walk(e.getAsJsonObject(), null, false, els, cloth, taken, fx);
			}
		}
		for (Map.Entry<String, JsonObject> en : els.entrySet()) {
			JsonObject o = en.getValue();
			if (taken.contains(en.getKey()) || fx.contains(en.getKey()) || (o.has("visibility") && !o.get("visibility").getAsBoolean())) {
				continue;
			}
			double inf = o.has("inflate") ? o.get("inflate").getAsDouble() : 0;
			double[] f = vec(o, "from"), t = vec(o, "to");
			double[] lo = new double[3], hi = new double[3];
			for (int a = 0; a < 3; a++) {
				lo[a] = Math.min(f[a], t[a]) - inf;
				hi[a] = Math.max(f[a], t[a]) + inf;
			}
			others.add(new Box(o.has("name") ? o.get("name").getAsString() : "", lo, hi, vec(o, "rotation"), vec(o, "origin")));
		}
	}

	private static void walk(JsonObject g, String clothBone, boolean fxIn, Map<String, JsonObject> els, Map<String, List<JsonObject>> cloth, Set<String> taken,
			Set<String> fx) {
		String name = g.get("name").getAsString();
		String owner = clothBone != null ? clothBone : CaravanCloth.isCloth(name) ? name : null;
		boolean isFx = fxIn || name.startsWith("fx_");
		for (JsonElement c : g.getAsJsonArray("children")) {
			if (c.isJsonObject()) {
				walk(c.getAsJsonObject(), owner, isFx, els, cloth, taken, fx);
			} else if (owner != null) {
				JsonObject e = els.get(c.getAsString());
				if (e != null) {
					cloth.computeIfAbsent(owner, k -> new ArrayList<>()).add(e);
					taken.add(c.getAsString());
				}
			} else if (isFx) {
				fx.add(c.getAsString());
			}
		}
	}

	/** Points on a cloth element (its faces, a grid), Blockbench pixels, its own rotation applied. */
	private static List<double[]> points(List<JsonObject> els) {
		List<double[]> out = new ArrayList<>();
		for (JsonObject e : els) {
			double[] f = vec(e, "from"), t = vec(e, "to"), r = vec(e, "rotation"), o = vec(e, "origin");
			int n = 10;
			for (int i = 0; i <= n; i++) {
				for (int j = 0; j <= n; j++) {
					for (int k = 0; k <= 1; k++) {
						for (int axis = 0; axis < 3; axis++) {
							double[] p = new double[3];
							int a1 = (axis + 1) % 3, a2 = (axis + 2) % 3;
							p[axis] = k == 0 ? f[axis] : t[axis];
							p[a1] = f[a1] + (t[a1] - f[a1]) * i / n;
							p[a2] = f[a2] + (t[a2] - f[a2]) * j / n;
							out.add(rotate(p, r, o));
						}
					}
				}
			}
		}
		return out;
	}

	/** Blockbench's R = Rz . Ry . Rx about o. */
	private static double[] rotate(double[] p, double[] r, double[] o) {
		double x = p[0] - o[0], y = p[1] - o[1], z = p[2] - o[2];
		double a = Math.toRadians(r[0]);
		double y1 = y * Math.cos(a) - z * Math.sin(a), z1 = y * Math.sin(a) + z * Math.cos(a);
		double b = Math.toRadians(r[1]);
		double x2 = x * Math.cos(b) + z1 * Math.sin(b), z2 = -x * Math.sin(b) + z1 * Math.cos(b);
		double c = Math.toRadians(r[2]);
		double x3 = x2 * Math.cos(c) - y1 * Math.sin(c), y3 = x2 * Math.sin(c) + y1 * Math.cos(c);
		return new double[] {x3 + o[0], y3 + o[1], z2 + o[2]};
	}

	/** How deep a set of points goes into the boxes (pixels), the points of the top band left out. */
	private static double worst(List<double[]> pts, List<Box> boxes, double hy, double[] where) {
		double w = 0;
		for (double[] p : pts) {
			if (p[1] > hy - CaravanCloth.TOP_BAND - 0.5) {
				continue;
			}
			for (Box b : boxes) {
				double d = b.depth(p[0], p[1], p[2]);
				if (d > w) {
					w = d;
					if (where != null) {
						where[0] = p[0];
						where[1] = p[1];
						where[2] = p[2];
					}
				}
			}
		}
		return w;
	}

	/** The pan's points turned about its hinge by (rx, rz), as the rig turns its bone. */
	private static List<double[]> turned(List<double[]> pts, CaravanCloth.Pan p, double rx, double rz) {
		List<double[]> out = new ArrayList<>(pts.size());
		double[] h = {p.hx(), p.hy(), p.hz()};
		for (double[] q : pts) {
			if (q[1] > p.hy() - CaravanCloth.TOP_BAND - 0.5) {
				continue;
			}
			out.add(rotate(q, new double[] {rx, 0, rz}, h));
		}
		return out;
	}

	@Test
	void theTenCaravansPansAreReadAndNeverEnterTheBody() {
		StringBuilder report = new StringBuilder();
		List<String> failures = new ArrayList<>();
		int caravans = 0;
		for (CaravanType t : CaravanType.ALL) {
			for (boolean lod : new boolean[] {false, true}) {
				JsonObject json = CaravanRigidGroupTest.resource("/assets/medievalships/" + (lod ? t.lodModelPath() : t.modelPath()));
				if (json == null) {
					continue;
				}
				String label = t.id() + (lod ? " (loin)" : "");
				caravans++;
				Map<String, List<JsonObject>> clothEls = new HashMap<>();
				List<Box> others = new ArrayList<>();
				split(json, clothEls, others);
				CaravanSpec spec = CaravanSpecs.get(t);
				CaravanRig.prepare(json);
				BbModel m = new BbModel(json, null, null);
				CaravanRig rig = new CaravanRig(m, spec.frontRadius(), spec.rearRadius(), spec.doors());
				Map<String, CaravanCloth.Pan> pans = byName(rig);
				// every cloth bone with faces is a pan
				for (String bone : clothEls.keySet()) {
					assertNotNull(pans.get(bone), label + " : " + bone + " lu comme un pan");
				}
				for (CaravanCloth.Pan p : pans.values()) {
					String n = p.bone().name;
					Integer want = sideByName(n);
					if (want != null) {
						assertEquals(CaravanCloth.Kind.SIDE, p.kind(), label + " : " + n + " pend sur un côté");
						assertEquals((int) want, p.sign(), label + " : " + n + " du bon côté");
					}
					if (n.contains("_av") || n.startsWith("rideau_") || n.equals("tissu_2")) {
						assertEquals(CaravanCloth.Kind.FRONT, p.kind(), label + " : " + n + " pend devant");
					}
					if (p.pivotOff() > CaravanCloth.PIVOT_TOLERANCE) {
						report.append(String.format(Locale.ROOT, "  %s : %s pivot à %.2f px de son bord haut%n", label, n, p.pivotOff()));
					}
					// the extreme angles the rig gives it: no deeper into the rest of the model than at rest (+ a touch)
					List<double[]> pts = points(clothEls.get(n));
					double rest = worst(turned(pts, p, 0, 0), others, p.hy(), null);
					double[] where = new double[3];
					double[][] extremes;
					double lean = p.kind() == CaravanCloth.Kind.SIDE ? p.lean() * CaravanCloth.MAX_LEAN : p.lean() * CaravanCloth.MAX_LEAN_ACROSS;
					double out = Math.min(CaravanCloth.MAX_OPEN, p.roomOut()), in = Math.min(CaravanCloth.MAX_IN, p.roomIn());
					if (p.curtain()) {
						out = Math.min(out, CaravanCloth.MAX_CURTAIN);
						in = Math.min(in, CaravanCloth.MAX_CURTAIN);
					}
					if (p.kind() == CaravanCloth.Kind.SIDE) {
						extremes = new double[][] {{0, p.sign() * out}, {-lean, p.sign() * out}, {lean * 0.5, p.sign() * out}, {-lean, 0}};
					} else {
						extremes = new double[][] {{-p.sign() * out, 0}, {p.sign() * in, 0}, {-p.sign() * out, lean}, {p.sign() * in, -lean}};
					}
					for (double[] e : extremes) {
						double w = worst(turned(pts, p, e[0], e[1]), others, p.hy() + 50, where);
						if (w > Math.max(rest, 0) + 0.45) {
							failures.add(String.format(Locale.ROOT, "%s : %s à rx %.1f rz %.1f entre de %.2f px (repos %.2f) vers (%.1f, %.1f, %.1f)", label, n, e[0],
									e[1], w, rest, where[0], where[1], where[2]));
						}
					}
					report.append(String.format(Locale.ROOT, "  %s %-22s %-5s signe %+d place ext %5.1f° int %5.1f° h %.1f l %.1f%n", label, n, p.kind(), p.sign(),
							p.roomOut(), p.roomIn(), p.height(), p.width()));
				}
				// mirror: a left pan and its right twin open the same in straight motion
				BbModel.Pose pose = m.newPose();
				rig.pose(pose, state(0.26, 0, 0));
				for (CaravanCloth.Pan p : pans.values()) {
					if (!p.left()) {
						continue;
					}
					String twin = p.bone().name.replace("_g", "_d");
					if (p.bone().name.equals("tissu_0")) {
						twin = "tissu_1";
					}
					CaravanCloth.Pan q = pans.get(twin);
					if (q == null || twin.equals(p.bone().name)) {
						continue;
					}
					float lz = pose.rot[p.bone().index][2], rz = pose.rot[q.bone().index][2];
					assertTrue(lz <= 0 && rz >= 0, label + " : " + p.bone().name + " / " + twin + " vers l'extérieur (" + lz + ", " + rz + ")");
					assertEquals(-lz, rz, 0.01 + Math.abs(p.roomOut() - q.roomOut()), label + " : miroir " + p.bone().name + " / " + twin);
				}
			}
		}
		System.out.print("[toile 1.48.1] pans des caravanes :\n" + report);
		assertTrue(failures.isEmpty(), "pans qui entrent dans la caisse : " + String.join("\n", failures));
		assertEquals(20, caravans, "dix caravanes, modèle complet et de loin");
		assertFalse(report.isEmpty());
	}
}
