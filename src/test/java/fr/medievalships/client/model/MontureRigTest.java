package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.monture.MontureFallbackModel;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;

/**
 * 1.50.0 (équipe F) : l'animation procédurale des montures par le nom des os ({@link MontureRig}) : chaque os nommé du
 * contrat bouge, et reste dans ses bornes (pattes ±35°, genoux 45°, tête ±25°, queue ±30°, corps ±8°, direction ±30°...)
 * quelle que soit l'allure, la vitesse, le virage, le saut ou la mécanique ; rien ne devient NaN ; à l'arrêt les pattes ne
 * bougent pas.
 */
public class MontureRigTest {
	static final Path FICHES = Path.of("src/gametest/resources/data/medievalships/montures");
	static final Path MODELS = Path.of("src/gametest/resources/assets/medievalships/models/entity/montures");

	record Loaded(MontureFiche fiche, BbModel model, MontureRig rig) {
	}

	static Loaded load(MontureFiche f, JsonObject json) {
		MontureModelInfo info = MontureModelInfo.of(json, f.echelle());
		int named = MontureRig.prepare(json);
		assertTrue(named > 3, f.id() + " : os nommés " + named);
		BbModel m = new BbModel(json, null, null);
		return new Loaded(f, m, new MontureRig(m, f, b -> info.wheelRadius(b, 0.4)));
	}

	static Loaded essai(String id) throws IOException {
		MontureFiche f = MontureFiche.parse(id, Files.readString(FICHES.resolve(id + ".json"), StandardCharsets.UTF_8));
		JsonElement e = JsonParser.parseString(Files.readString(MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8));
		return load(f, e.getAsJsonObject());
	}

	static List<Loaded> all() throws IOException {
		List<Loaded> out = new ArrayList<>();
		for (String id : new String[] {"_essai_animal", "_essai_attele", "_essai_autonome"}) {
			out.add(essai(id));
		}
		String[][] cas = {{"animal", "quadrupede", ""}, {"animal", "bipede", ""}, {"animal", "lourd", ""}, {"animal", "rampant", ""},
				{"attele", "roues", ""}, {"attele", "patins", ""}, {"autonome", "roues", "vapeur"}, {"autonome", "roues", "vent"}};
		for (String[] c : cas) {
			MontureFiche f = MontureFiche.parse("secours", "{\"sorte\": \"" + c[0] + "\", \"allure\": \"" + c[1] + "\", \"places\": 2"
					+ (c[2].isEmpty() ? "" : ", \"propulsion\": \"" + c[2] + "\"") + "}");
			out.add(load(f, MontureFallbackModel.build(f)));
		}
		MontureFiche moto = MontureFiche.parse("moto", "{\"sorte\": \"autonome\", \"allure\": \"roues\", \"propulsion\": \"moteur\"}");
		out.add(load(moto, MontureFallbackModel.build(moto)));
		return out;
	}

	/** La borne d'un os (degrés, sur chaque axe), ou NaN : il tourne librement (roues, engrenages). */
	static double limit(String name) {
		String n = name.toLowerCase();
		if (n.startsWith("wheel_") || n.startsWith("gear_")) {
			return Double.NaN;
		}
		if (n.startsWith("leg_") || n.startsWith("arm_")) {
			return n.endsWith("_low") ? MontureRig.KNEE_MAX : MontureRig.LEG_MAX;
		}
		if (n.equals("neck") || n.equals("head") || n.equals("jaw") || n.startsWith("ear_")) {
			return MontureRig.HEAD_MAX;
		}
		if (n.startsWith("tail")) {
			return MontureRig.TAIL_MAX;
		}
		if (n.startsWith("wing_")) {
			return MontureRig.WING_MAX;
		}
		if (n.equals("body")) {
			return MontureRig.BODY_MAX;
		}
		if (n.startsWith("steer_") || n.equals("handlebar") || n.equals("fork")) {
			return MontureRig.STEER_MAX;
		}
		if (n.equals("boom") || n.equals("sail")) {
			return MontureRig.BOOM_MAX;
		}
		if (n.startsWith("lantern_") || n.startsWith("chain_") || n.equals("crate") || n.startsWith("cloth_") || n.startsWith("swing_")) {
			return MontureRig.SWING_MAX;
		}
		if (n.startsWith("shaft") || n.startsWith("crane") || n.startsWith("skid_")) {
			return 20;
		}
		return 0;
	}

	@Test
	void chaqueOsResteDansSesBornes() throws IOException {
		int poses = 0;
		for (Loaded l : all()) {
			BbModel.Pose pose = l.model().newPose();
			MontureRig.State s = new MontureRig.State();
			for (double ratio : new double[] {0, 0.1, 0.35, 0.6, 0.85, 1}) {
				for (double phase = 0; phase < 2; phase += 0.0625) {
					for (double turn : new double[] {-20, -4, 0, 6, 20}) {
						for (double air : new double[] {0, 1}) {
							s.ratio = ratio;
							s.speed = 0.5 * ratio;
							s.distance = 31.7 * phase;
							s.phase = phase;
							s.turn = turn;
							s.steer = Math.signum(turn) * Math.min(1, Math.abs(turn) / 6);
							s.accel = (turn > 0 ? 1 : -1) * 0.05;
							s.time = phase * 37.1;
							s.seed = 3.3;
							s.engine = ratio;
							s.gearPhase = phase * 4000;
							s.boom = turn * 6;
							s.sailFill = ratio;
							s.articulation = turn;
							s.rough = air;
							s.air = air;
							pose.reset();
							l.rig().pose(pose, s);
							poses++;
							check(l, pose);
						}
					}
				}
			}
		}
		assertTrue(poses > 1000);
	}

	private static void check(Loaded l, BbModel.Pose pose) {
		for (BbModel.Bone b : l.model().bones) {
			double lim = limit(b.name);
			for (int a = 0; a < 3; a++) {
				float r = pose.rot[b.index][a], p = pose.pos[b.index][a], sc = pose.scale[b.index][a];
				assertFalse(Float.isNaN(r) || Float.isNaN(p) || Float.isNaN(sc), l.fiche().id() + " " + b.name);
				if (!Double.isNaN(lim)) {
					assertTrue(Math.abs(r) <= lim + 1e-3, l.fiche().id() + " : " + b.name + " axe " + a + " à " + r + "° (borne " + lim + ")");
				} else {
					assertTrue(Math.abs(r) <= 360.0 + 1e-3, b.name);
				}
				assertTrue(Math.abs(p) <= 2.5, l.fiche().id() + " : " + b.name + " déplacé de " + p + " px");
				assertTrue(sc == 0 || (sc > 0.9 && sc < 1.1), l.fiche().id() + " : " + b.name + " échelle " + sc);
			}
		}
	}

	@Test
	void aLArretLesPattesNeBougentPas() throws IOException {
		Loaded l = essai("_essai_animal");
		BbModel.Pose pose = l.model().newPose();
		MontureRig.State s = new MontureRig.State();
		for (double t = 0; t < 60; t += 0.7) {
			s.time = t;
			pose.reset();
			l.rig().pose(pose, s);
			for (String leg : new String[] {"leg_fl", "leg_fr", "leg_bl", "leg_br", "leg_fl_low", "leg_br_low"}) {
				BbModel.Bone b = l.model().bonesByName.get(leg);
				assertEquals(0, pose.rot[b.index][0], 1e-4, leg);
			}
		}
	}

	@Test
	void lesPattesBougentEnMarchantEtPlusAuGalop() throws IOException {
		Loaded l = essai("_essai_animal");
		BbModel.Pose pose = l.model().newPose();
		MontureRig.State s = new MontureRig.State();
		BbModel.Bone leg = l.model().bonesByName.get("leg_fl");
		double walk = 0, gallop = 0;
		for (double ph = 0; ph < 1; ph += 0.02) {
			// 1.51.0 : les pieds balaient le chemin du sol, il faut une vitesse (blocs par tick) en plus du rapport
			s.phase = ph;
			s.ratio = 0.3;
			s.speed = 0.3 * l.fiche().vitesse().course() / 20;
			pose.reset();
			l.rig().pose(pose, s);
			walk = Math.max(walk, Math.abs(pose.rot[leg.index][0]));
			s.ratio = 1;
			s.speed = l.fiche().vitesse().course() / 20;
			pose.reset();
			l.rig().pose(pose, s);
			gallop = Math.max(gallop, Math.abs(pose.rot[leg.index][0]));
		}
		assertTrue(walk > 8, "au pas " + walk);
		assertTrue(gallop > walk, "au galop " + gallop + " > au pas " + walk);
	}

	@Test
	void lesRouesTournentSelonLaDistanceEtLaDirectionBraque() throws IOException {
		Loaded l = essai("_essai_autonome");
		BbModel.Pose pose = l.model().newPose();
		MontureRig.State s = new MontureRig.State();
		BbModel.Bone wheel = l.model().bonesByName.get("wheel_bl");
		BbModel.Bone steer = l.model().bonesByName.get("steer_front");
		s.distance = 0.5;
		s.steer = 1;
		l.rig().pose(pose, s);
		double radius = MontureModelInfo.of(JsonParser.parseString(Files.readString(MODELS.resolve("_essai_autonome.bbmodel"))).getAsJsonObject(), 1)
				.wheelRadius("wheel_bl", 0.4);
		assertEquals(-Math.toDegrees(0.5 / radius), pose.rot[wheel.index][0], 1e-3, "la roue roule sans glisser");
		assertTrue(pose.rot[steer.index][1] < -10, "à droite : un lacet négatif (vers -x) : " + pose.rot[steer.index][1]);
		// la bôme suit le vent : sortie vent arrière, rentrée vent debout, sous le vent
		assertEquals(-75, MontureRig.boomFor(1e-9), 1e-6);
		assertEquals(0, MontureRig.boomFor(180), 1e-6);
		assertTrue(MontureRig.boomFor(-90) > 20 && MontureRig.boomFor(90) < -20);
	}

	/** 1.54.10 (R16) : les lueurs : 0,95 au moins (la mécanique à l'arrêt), 1 au plus, elles battent quand elle tourne. */
	@Test
	void lesLueursNeSontPlusTernesALArret() {
		assertEquals(0.95, MontureRig.LUEUR_MIN, 1e-12);
		double lo = 2, hi = -1;
		for (double ph = 0; ph < 7; ph += 0.05) {
			assertEquals(MontureRig.LUEUR_MIN, MontureRig.glowPulse(0, ph), 1e-12, "à l'arrêt, le plancher");
			for (double e : new double[] {0.3, 1, 2}) {
				double p = MontureRig.glowPulse(e, ph);
				assertTrue(p >= MontureRig.LUEUR_MIN - 1e-12 && p <= 1 + 1e-12, e + " " + ph + " : " + p);
				if (e == 1) {
					lo = Math.min(lo, p);
					hi = Math.max(hi, p);
				}
			}
		}
		assertTrue(hi - lo > 0.02 && hi > 0.999, "en marche, elles battent : " + lo + " à " + hi);
		assertTrue(255 * MontureRig.LUEUR_MIN >= 242, "la couleur des lueurs à l'arrêt : " + 255 * MontureRig.LUEUR_MIN);
	}

	/**
	 * 1.54.10 (R16) : la vergue d'une voile carrée : brassée du côté de la bôme, jamais plus de 32° (vent de travers et vent
	 * debout). R21 : jamais moins de 20°, vent arrière compris (en travers, à 0°, elle se présentait de chant de profil :
	 * revue A2k) ; continue partout sauf au passage du vent arrière, où elle change de bord (de +20° à −20°), ce que
	 * l'empannage retient ({@link #empannageRetenuVentArriere}). La voile aurique garde la loi de la bôme.
	 */
	@Test
	void laVergueDUneVoileCarreeResteFaceAuVent() {
		assertEquals(20, MontureRig.VERGUE_MIN, 0);
		assertEquals(-MontureRig.VERGUE_MIN, MontureRig.yardFor(1e-9), 1e-6, "vent arrière, venant un peu de la gauche : brassée de 20°");
		assertEquals(MontureRig.VERGUE_MIN, MontureRig.yardFor(-1e-9), 1e-6);
		assertEquals(-MontureRig.VERGUE_MIN, MontureRig.yardFor(0), 1e-6, "vent arrière pile : 20° aussi, jamais en travers");
		assertEquals(-MontureRig.VERGUE_MAX, MontureRig.yardFor(90), 1e-9, "vent de travers venant de la gauche : brassée à 32°");
		assertEquals(MontureRig.VERGUE_MAX, MontureRig.yardFor(-90), 1e-9);
		assertEquals(MontureRig.VERGUE_MAX, Math.abs(MontureRig.yardFor(179)), 1e-9, "vent debout : 32° au plus");
		assertEquals(MontureRig.VERGUE_MAX, Math.abs(MontureRig.yardFor(180)), 1e-9, "vent debout pile : 32°, pas 0");
		double prev = Double.NaN, prevW = Double.NaN;
		for (double w = -179; w <= 179; w += 0.5) {
			double y = MontureRig.yardFor(w), b = MontureRig.boomFor(w);
			assertTrue(Math.abs(y) <= MontureRig.VERGUE_MAX + 1e-9, "au plus 32° : " + w + " → " + y);
			assertTrue(Math.abs(y) >= MontureRig.VERGUE_MIN - 1e-9, "au moins 20° : " + w + " → " + y);
			assertTrue(y * b > 0, "du côté de la bôme : " + w);
			assertEquals(Math.signum(b) * Math.max(20, Math.min(32, 75 - Math.abs(b))), y, 1e-9, "la loi de la revue A2k : " + w);
			if (!Double.isNaN(prev) && prevW * w > 0) {
				assertTrue(Math.abs(y - prev) < 3, "sans saut d'un même bord : " + w + " (" + prev + " → " + y + ")");
			}
			prev = y;
			prevW = w;
		}
		// de profil, la voile montre sin(20°) de sa largeur ; de dos, elle reste face au pilote à cos(20°)
		assertEquals(0.34, Math.sin(Math.toRadians(MontureRig.VERGUE_MIN)), 0.005);
		assertEquals(0.94, Math.cos(Math.toRadians(MontureRig.VERGUE_MIN)), 0.005);
		assertEquals(MontureRig.yardFor(40), MontureRig.sailFor(MontureFiche.Voile.CARREE, 40), 1e-12);
		assertEquals(MontureRig.boomFor(40), MontureRig.sailFor(MontureFiche.Voile.AURIQUE, 40), 1e-12);
	}

	@Test
	void empannageRetenuVentArriere() {
		MontureFiche.Voile a = MontureFiche.Voile.AURIQUE;
		// vent arrière à quelques degrés près : la bôme reste du bord où elle est, d'un côté comme de l'autre
		for (double w : new double[] {-10, -3, -0.5, 0.5, 3, 10}) {
			assertTrue(MontureRig.sailTarget(a, w, 60) > 60, "bôme à droite, reste à droite : " + w);
			assertTrue(MontureRig.sailTarget(a, w, -60) < -60, "bôme à gauche, reste à gauche : " + w);
			assertEquals(Math.abs(MontureRig.boomFor(w)), Math.abs(MontureRig.sailTarget(a, w, 60)), 1e-9, "même ouverture : " + w);
		}
		// au-delà de l'empannage, elle change de bord ; au repos (0°), elle prend le bord du vent
		assertEquals(MontureRig.boomFor(40), MontureRig.sailTarget(a, 40, 60), 1e-12);
		assertEquals(MontureRig.boomFor(-40), MontureRig.sailTarget(a, -40, -60), 1e-12);
		assertEquals(MontureRig.boomFor(3), MontureRig.sailTarget(a, 3, 0), 1e-12);
		// le cap qui oscille autour du vent arrière ne fait plus battre la bôme
		double boom = 0;
		for (int i = 0; i < 400; i++) {
			double w = 4 * Math.sin(i * 0.7);
			boom += (MontureRig.sailTarget(a, w, boom) - boom) * 0.06;
		}
		assertTrue(Math.abs(boom) > 60, "vent arrière, cap qui oscille de 4° : la bôme reste ouverte (" + boom + ")");
		// R21 : la vergue d'une voile carrée, brassée de 20° au moins, reste aussi du bord où elle est vent arrière
		MontureFiche.Voile c = MontureFiche.Voile.CARREE;
		assertEquals(MontureRig.VERGUE_MIN, MontureRig.sailTarget(c, 0.0, 20), 1e-9, "vent arrière pile, vergue à droite : elle y reste");
		assertEquals(-MontureRig.VERGUE_MIN, MontureRig.sailTarget(c, 5, -20), 1e-9);
		assertEquals(MontureRig.VERGUE_MIN, MontureRig.sailTarget(c, 10, 20), 1e-9);
		assertEquals(MontureRig.yardFor(3), MontureRig.sailTarget(c, 3, 0), 1e-12, "au repos, le bord du vent");
		assertEquals(MontureRig.yardFor(20), MontureRig.sailTarget(c, 20, 20), 1e-12, "au-delà de l'empannage, elle change de bord");
	}

	/**
	 * R21 : la vergue d'une voile carrée change de bord en passant le vent arrière (de +20° à −20°) : avec l'empannage retenu,
	 * elle ne bat pas. Le lissage est celui du client ({@code MontureEntity} : 6 % de l'écart par tick, depuis 0 à l'apparition).
	 * Un cap qui oscille de 4°, puis de 12°, autour du vent arrière : aucun changement de bord, la vergue reste à 20° ; un cap
	 * qui tourne lentement de 30° d'un bord à l'autre : un seul changement de bord, une fois l'empannage passé.
	 */
	@Test
	void laVergueNeBatPasVentArriere() {
		MontureFiche.Voile c = MontureFiche.Voile.CARREE;
		for (double amp : new double[] {4, 12}) {
			for (double phase : new double[] {0, 1, 2.5}) {
				double yard = 0, min = 99;
				int bords = 0;
				for (int i = 0; i < 600; i++) {
					double w = amp * Math.sin(i * 0.7 + phase), before = yard;
					yard += (MontureRig.sailTarget(c, w, yard) - yard) * 0.06;
					if (i > 60) {
						bords += before * yard < 0 ? 1 : 0;
						min = Math.min(min, Math.abs(yard));
					}
				}
				String nom = String.format(java.util.Locale.ROOT, "cap qui oscille de %.0f° (phase %.1f) : %d changement(s) de bord, vergue à %.1f° au moins", amp, phase, bords, min);
				System.out.println(nom);
				assertEquals(0, bords, nom);
				assertTrue(min > MontureRig.VERGUE_MIN - 0.5, nom);
			}
		}
		double yard = 0;
		int bords = 0;
		for (int i = 0; i <= 600; i++) {
			double w = -30 + 60.0 * i / 600, before = yard;
			yard += (MontureRig.sailTarget(c, w, yard) - yard) * 0.06;
			bords += i > 0 && before * yard < 0 ? 1 : 0;
			if (Math.abs(w) < MontureRig.EMPANNAGE - 1) {
				assertTrue(yard > MontureRig.VERGUE_MIN - 0.5, "elle garde son bord jusqu'à l'empannage : " + w + " → " + yard);
			}
		}
		assertEquals(1, bords, "un cap qui passe lentement le vent arrière : un seul changement de bord");
		assertEquals(-MontureRig.VERGUE_MIN, yard, 0.5);
	}

	@Test
	void lesOsAnimesEtLesLueurs() throws IOException {
		Loaded l = essai("_essai_animal");
		assertTrue(l.model().bonesByName.get("leg_fl").isAnimated());
		assertTrue(l.model().bonesByName.get("gear_x_1").isAnimated());
		assertFalse(l.model().bonesByName.get("root").isAnimated(), "root n'est pas animé : il reste dans le maillage figé");
		assertTrue(l.rig().glowCount() >= 1);
		assertTrue(l.rig().movedBones() > 15, "os animés " + l.rig().movedBones());
		assertTrue(MontureRig.moved("wheel_fl") && MontureRig.moved("glow_eye_l") && !MontureRig.moved("seat_0") && !MontureRig.moved("root"));
		assertTrue(MontureRig.stride(l.fiche(), 1) > MontureRig.stride(l.fiche(), 0));
	}
}
