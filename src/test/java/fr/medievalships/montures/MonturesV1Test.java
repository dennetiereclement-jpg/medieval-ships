package fr.medievalships.montures;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.awt.image.BufferedImage;
import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import javax.imageio.ImageIO;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.client.model.BbModel;

/**
 * 1.50.0 (équipe V1) : les véhicules 11 à 15 du lot des montures (charrette de voyage, chariot bâché, diligence
 * impériale, chariot-grue, fourgon blindé). Chaque {@code .bbmodel} se charge avec {@link BbModel} et porte les os du
 * contrat (§1.3) à des pivots plausibles : roues posées au sol et pivotant sur leur moyeu, roues directrices dans leur
 * {@code steer_*}, repères vides, places dans la caisse, animaux devant le véhicule au bout des brancards. Chaque fiche
 * suit le schéma (§1.4) et s'accorde au modèle ; textures et icônes ont la bonne taille. Ces tests ne lisent que les
 * fichiers : ni Minecraft ni le socle ne sont nécessaires.
 */
class MonturesV1Test {
	// 1.50.0 (équipe V1)
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final Path DATA = Path.of("src/main/resources/data/medievalships/montures");
	private static final List<String> IDS = List.of("charrette_voyage", "chariot_bache", "diligence_imperiale", "chariot_grue",
			"fourgon_blinde");

	/** Les os que l'image et le contrat imposent à chaque véhicule, en plus de root, body et seat_0. */
	private static final Map<String, List<String>> BONES = Map.of(
			"charrette_voyage", List.of("wheel_l", "wheel_r", "shaft", "hitch_0", "lantern_0", "glow_0", "seat_1"),
			"chariot_bache", List.of("wheel_fl", "wheel_fr", "wheel_bl", "wheel_br", "steer_fl", "steer_fr", "shaft", "hitch_0",
					"cloth_0", "cloth_1", "lantern_0", "glow_0", "seat_1", "seat_2", "seat_3"),
			"diligence_imperiale", List.of("wheel_fl", "wheel_fr", "wheel_bl", "wheel_br", "steer_fl", "steer_fr", "shaft", "hitch_0",
					"hitch_1", "cloth_0", "cloth_7", "lantern_0", "lantern_3", "glow_0", "seat_1", "seat_2", "seat_3", "seat_4"),
			"chariot_grue", List.of("wheel_fl", "wheel_fr", "wheel_bl", "wheel_br", "steer_fl", "steer_fr", "shaft", "hitch_0",
					"crane", "crane_arm", "crate", "gear_x_0", "gear_x_3", "piston_0", "piston_1", "smoke_0", "lantern_0", "glow_0",
					"seat_1"),
			"fourgon_blinde", List.of("wheel_fl", "wheel_fr", "wheel_bl", "wheel_br", "steer_fl", "steer_fr", "shaft", "hitch_0",
					"smoke_0", "smoke_1", "lantern_0", "lantern_2", "glow_0", "seat_1", "seat_2", "seat_3", "seat_4"));

	/** Places (conducteur compris), animal, nombre d'animaux et vitesse de course conseillée (§1.4) de chaque véhicule. */
	private static final Map<String, Object[]> ATTENDU = Map.of(
			"charrette_voyage", new Object[] {2, "cheval_mecanique", 1, 8.0},
			"chariot_bache", new Object[] {4, "chameau_vapeur", 1, 6.5},
			"diligence_imperiale", new Object[] {5, "cheval_mecanique", 2, 7.5},
			"chariot_grue", new Object[] {2, "ours_mecanique", 1, 5.5},
			"fourgon_blinde", new Object[] {5, "triceratops_mecanique", 1, 4.5});

	private static Path modelPath(String id) {
		return ASSETS.resolve("models/entity/montures/" + id + ".bbmodel");
	}

	private static BbModel model(String id) throws IOException {
		try (Reader r = Files.newBufferedReader(modelPath(id), StandardCharsets.UTF_8)) {
			return new BbModel(r);
		}
	}

	private static JsonObject json(Path p) throws IOException {
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}

	private static JsonObject fiche(String id) throws IOException {
		return json(DATA.resolve(id + ".json"));
	}

	/** Les groupes de l'outliner, à plat : nom vers groupe JSON (les noms en double font échouer). */
	private static Map<String, JsonObject> groups(JsonObject model, String id) {
		Map<String, JsonObject> out = new HashMap<>();
		List<String> names = new ArrayList<>();
		for (JsonElement e : model.getAsJsonArray("outliner")) {
			if (e.isJsonObject()) {
				walk(e.getAsJsonObject(), out, names);
			}
		}
		assertEquals(names.size(), new HashSet<>(names).size(), id + " : noms d'os en double");
		return out;
	}

	private static void walk(JsonObject g, Map<String, JsonObject> out, List<String> names) {
		String name = g.get("name").getAsString();
		names.add(name);
		out.put(name, g);
		for (JsonElement c : g.getAsJsonArray("children")) {
			if (c.isJsonObject()) {
				walk(c.getAsJsonObject(), out, names);
			}
		}
	}

	/** Les coins (en blocs, axes de Blockbench) des cubes d'un groupe et de ses sous-groupes, rotation propre comprise. */
	private static List<double[]> corners(JsonObject model, JsonObject group) {
		Map<String, JsonObject> elements = new HashMap<>();
		for (JsonElement e : model.getAsJsonArray("elements")) {
			elements.put(e.getAsJsonObject().get("uuid").getAsString(), e.getAsJsonObject());
		}
		List<double[]> out = new ArrayList<>();
		collect(group, elements, out);
		return out;
	}

	private static void collect(JsonObject g, Map<String, JsonObject> elements, List<double[]> out) {
		for (JsonElement c : g.getAsJsonArray("children")) {
			if (c.isJsonObject()) {
				collect(c.getAsJsonObject(), elements, out);
				continue;
			}
			JsonObject e = elements.get(c.getAsString());
			double[] f = vec(e.getAsJsonArray("from")), t = vec(e.getAsJsonArray("to"));
			double[] o = e.has("origin") ? vec(e.getAsJsonArray("origin")) : new double[3];
			double[] r = e.has("rotation") ? vec(e.getAsJsonArray("rotation")) : new double[3];
			for (int k = 0; k < 8; k++) {
				double[] p = {(k & 1) == 0 ? f[0] : t[0], (k & 2) == 0 ? f[1] : t[1], (k & 4) == 0 ? f[2] : t[2]};
				double[] q = rotate(new double[] {p[0] - o[0], p[1] - o[1], p[2] - o[2]}, r);
				out.add(new double[] {(q[0] + o[0]) / 16, (q[1] + o[1]) / 16, (q[2] + o[2]) / 16});
			}
		}
	}

	private static double[] vec(JsonArray a) {
		return new double[] {a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble()};
	}

	/** R = Rz · Ry · Rx (degrés), comme {@code BbModel}. */
	private static double[] rotate(double[] p, double[] deg) {
		double ax = Math.toRadians(deg[0]), ay = Math.toRadians(deg[1]), az = Math.toRadians(deg[2]);
		double x = p[0], y = p[1] * Math.cos(ax) - p[2] * Math.sin(ax), z = p[1] * Math.sin(ax) + p[2] * Math.cos(ax);
		double x2 = x * Math.cos(ay) + z * Math.sin(ay), z2 = -x * Math.sin(ay) + z * Math.cos(ay);
		return new double[] {x2 * Math.cos(az) - y * Math.sin(az), x2 * Math.sin(az) + y * Math.cos(az), z2};
	}

	private static boolean isMarker(String name) {
		return name.startsWith("seat_") || name.startsWith("hitch_") || name.startsWith("smoke_");
	}

	private static int count(BbModel m, String prefix) {
		int n = 0;
		while (m.hasBone(prefix + n)) {
			n++;
		}
		return n;
	}

	/** L'os est-il cet os ou l'un de ses descendants ? */
	private static boolean under(BbModel m, String bone, String parent) {
		for (BbModel.Bone b = m.bonesByName.get(bone); b != null; b = b.parent()) {
			if (b.name.equals(parent)) {
				return true;
			}
		}
		return false;
	}

	/** Le pivot d'un os en axes de Blockbench, en blocs (l'avant vers -z), comme la fiche. */
	private static double[] bb(BbModel m, String bone) {
		double[] o = m.origin(bone);
		assertNotNull(o, bone);
		return new double[] {-o[0], o[1], -o[2]};
	}

	@Test
	void everyModelLoadsWithTheContractBones() throws IOException {
		for (String id : IDS) {
			BbModel m = model(id);
			for (String bone : List.of("root", "body", "seat_0")) {
				assertTrue(m.hasBone(bone), id + " : os " + bone);
			}
			for (String bone : BONES.get(id)) {
				assertTrue(m.hasBone(bone), id + " : os " + bone);
			}
			assertNull(m.bonesByName.get("root").parent(), id + " : root est la racine");
			for (BbModel.Bone b : m.bones) {
				assertTrue(under(m, b.name, "root"), id + " : " + b.name + " hors de root");
			}
			assertEquals(512, m.textureWidth, id + " : texture de 512");
			assertEquals(512, m.textureHeight, id + " : texture carrée");
		}
	}

	@Test
	void markersAreEmptyGroupsAndNothingHangsFromAPole() throws IOException {
		for (String id : IDS) {
			JsonObject mj = json(modelPath(id));
			Map<String, JsonObject> g = groups(mj, id);
			for (Map.Entry<String, JsonObject> e : g.entrySet()) {
				if (isMarker(e.getKey())) {
					assertEquals(0, e.getValue().getAsJsonArray("children").size(), id + " : repère " + e.getKey() + " non vide");
				}
			}
			// pas de bannière pendante ni de drapeau (les emblèmes sont peints) ; des marches sur la diligence seulement
			boolean marches = false;
			for (JsonElement e : mj.getAsJsonArray("elements")) {
				String n = e.getAsJsonObject().get("name").getAsString().toLowerCase(Locale.ROOT);
				for (String interdit : List.of("banniere", "bannière", "drapeau", "banner", "flag", "fanion", "etendard")) {
					assertFalse(n.contains(interdit), id + " : " + n);
				}
				marches |= n.startsWith("marche") && !n.startsWith("marchepied");
			}
			assertEquals(id.equals("diligence_imperiale"), marches, id + " : marches d'accès");
		}
	}

	@Test
	void wheelsStandOnTheGroundAndTurnAboutTheirHubs() throws IOException {
		for (String id : IDS) {
			BbModel m = model(id);
			JsonObject mj = json(modelPath(id));
			Map<String, JsonObject> g = groups(mj, id);
			int wheels = 0;
			for (BbModel.Bone b : m.bones) {
				if (!b.name.startsWith("wheel_")) {
					continue;
				}
				wheels++;
				double[] hub = bb(m, b.name);
				double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
				for (double[] c : corners(mj, g.get(b.name))) {
					lo = Math.min(lo, c[1]);
					hi = Math.max(hi, c[1]);
				}
				assertEquals(0.0, lo, 0.03, id + " : " + b.name + " touche le sol");
				assertEquals((lo + hi) / 2, hub[1], 0.03, id + " : " + b.name + " pivote sur son moyeu");
				assertTrue(hub[1] > 0.4 && hub[1] < 0.7, id + " : rayon de " + b.name);
				assertTrue(Math.abs(hub[0]) > 0.8, id + " : " + b.name + " sur le côté");
				// roue directrice : dans steer_fl / steer_fr (pivot au moyeu) ou dans l'avant-train steer_front (même essieu)
				String own = "steer_" + b.name.substring("wheel_".length());
				if (m.hasBone(own)) {
					assertTrue(under(m, b.name, own), id + " : " + b.name + " dans " + own);
					double[] s = bb(m, own);
					for (int k = 0; k < 3; k++) {
						assertEquals(hub[k], s[k], 1e-6, id + " : pivot de " + own);
					}
				} else if (under(m, b.name, "steer_front")) {
					double[] s = bb(m, "steer_front");
					assertEquals(0.0, s[0], 1e-6, id + " : avant-train dans l'axe");
					assertEquals(hub[1], s[1], 1e-6, id + " : avant-train à hauteur d'essieu");
					assertEquals(hub[2], s[2], 1e-6, id + " : avant-train sur l'essieu avant");
				} else {
					assertFalse(under(m, b.name, "body"), id + " : " + b.name + " hors de la suspension");
				}
				assertTrue(b.name.startsWith("wheel_b") || b.name.length() == "wheel_l".length() || under(m, b.name, "steer_front")
						|| m.hasBone(own), id + " : roue avant non directrice " + b.name);
			}
			assertEquals(id.equals("charrette_voyage") ? 2 : 4, wheels, id + " : nombre de roues");
		}
	}

	@Test
	void seatsHitchesAndSmokeArePlausible() throws IOException {
		for (String id : IDS) {
			BbModel m = model(id);
			JsonObject f = fiche(id);
			double width = f.getAsJsonArray("taille").get(0).getAsDouble();
			double height = f.getAsJsonArray("taille").get(1).getAsDouble();
			double front = 0;
			for (BbModel.Bone b : m.bones) {
				if (b.name.startsWith("wheel_")) {
					front = Math.min(front, bb(m, b.name)[2]);
				}
			}
			for (int s = 0; s < count(m, "seat_"); s++) {
				double[] p = bb(m, "seat_" + s);
				assertTrue(p[1] > 1.0 && p[1] < Math.min(height, 2.4), id + " : seat_" + s + " à y " + p[1]);
				assertTrue(Math.abs(p[0]) < width / 2, id + " : seat_" + s + " à x " + p[0]);
				assertTrue(Math.abs(p[2]) < 2.6, id + " : seat_" + s + " à z " + p[2]);
				assertTrue(under(m, "seat_" + s, "body"), id + " : seat_" + s + " suit la suspension");
			}
			// le conducteur devant les passagers
			for (int s = 1; s < count(m, "seat_"); s++) {
				assertTrue(bb(m, "seat_0")[2] <= bb(m, "seat_" + s)[2] + 1e-6, id + " : seat_0 en tête");
			}
			// les animaux : au sol, devant les roues avant, au bout des brancards ou du timon
			JsonObject mj = json(modelPath(id));
			double shaftFront = Double.MAX_VALUE;
			for (double[] c : corners(mj, groups(mj, id).get("shaft"))) {
				shaftFront = Math.min(shaftFront, c[2]);
			}
			assertTrue(under(m, "shaft", "body"), id + " : les brancards s'accrochent à la caisse");
			assertTrue(bb(m, "shaft")[2] < front, id + " : pivot des brancards devant l'essieu avant");
			for (int h = 0; h < count(m, "hitch_"); h++) {
				double[] p = bb(m, "hitch_" + h);
				assertEquals(0.0, p[1], 1e-6, id + " : hitch_" + h + " au sol");
				assertTrue(p[2] < front - 2.0, id + " : hitch_" + h + " devant le véhicule");
				assertTrue(Math.abs(p[0]) < 1.0, id + " : hitch_" + h + " dans l'axe");
				assertTrue(shaftFront < p[2] && shaftFront > p[2] - 1.5, id + " : les brancards vont jusqu'à hitch_" + h);
			}
			for (int s = 0; s < count(m, "smoke_"); s++) {
				assertTrue(bb(m, "smoke_" + s)[1] > 1.5, id + " : smoke_" + s + " en hauteur");
			}
			// lanternes : verre lumineux sous le crochet
			for (int l = 0; l < count(m, "lantern_"); l++) {
				assertTrue(under(m, "glow_" + l, "lantern_" + l), id + " : glow_" + l + " dans lantern_" + l);
				assertTrue(bb(m, "glow_" + l)[1] < bb(m, "lantern_" + l)[1], id + " : lantern_" + l + " pend à son crochet");
				assertTrue(under(m, "lantern_" + l, "body"), id + " : lantern_" + l + " suit la caisse");
			}
		}
		// la grue : crane > crane_arm > crate, la caisse pend au bout du bras, derrière le pied
		BbModel grue = model("chariot_grue");
		assertTrue(under(grue, "crate", "crane_arm") && under(grue, "crane_arm", "crane") && under(grue, "crane", "body"),
				"crane > crane_arm > crate");
		double[] crane = bb(grue, "crane"), arm = bb(grue, "crane_arm"), crate = bb(grue, "crate");
		assertEquals(crane[0], arm[0], 1e-6, "le bras pivote sur le fût");
		assertEquals(crane[2], arm[2], 1e-6, "le bras pivote sur le fût");
		assertTrue(arm[1] > crane[1] + 1.0, "le bras en haut du fût");
		assertTrue(crate[1] < arm[1] && crate[2] > arm[2] + 1.0, "la caisse pend au bout du bras");
		for (int i = 0; i < count(grue, "gear_x_"); i++) {
			assertTrue(Math.abs(bb(grue, "gear_x_" + i)[0]) > 0.8, "gear_x_" + i + " au flanc");
		}
		for (int i = 0; i < count(grue, "piston_"); i++) {
			assertTrue(bb(grue, "piston_" + i)[1] > 2.0, "piston_" + i + " sur le toit");
		}
		// la diligence : deux chevaux de part et d'autre du timon
		BbModel dil = model("diligence_imperiale");
		assertEquals(-bb(dil, "hitch_0")[0], bb(dil, "hitch_1")[0], 1e-6, "chevaux symétriques");
		assertTrue(bb(dil, "hitch_0")[0] < -0.5, "hitch_0 à gauche");
		// habitacles fermés : la tête d'un passager assis (1,3 bloc au-dessus du repère) reste sous le toit
		for (String id : List.of("diligence_imperiale", "fourgon_blinde")) {
			BbModel m = model(id);
			JsonObject mj = json(modelPath(id));
			List<double[]> c = corners(mj, groups(mj, id).get("body"));
			for (int s = 1; s < count(m, "seat_"); s++) {
				double[] p = bb(m, "seat_" + s);
				double head = p[1] + 1.3;
				for (int k = 0; k < 4; k++) {
					double hx = p[0] + ((k & 1) == 0 ? -0.25 : 0.25), hz = p[2] + ((k & 2) == 0 ? -0.25 : 0.25);
					double roof = -1;
					for (int e = 0; e + 8 <= c.size(); e += 8) {
						double[] lo = {1e9, 1e9, 1e9}, hi = {-1e9, -1e9, -1e9};
						for (int j = e; j < e + 8; j++) {
							for (int a = 0; a < 3; a++) {
								lo[a] = Math.min(lo[a], c.get(j)[a]);
								hi[a] = Math.max(hi[a], c.get(j)[a]);
							}
						}
						if (lo[0] <= hx && hx <= hi[0] && lo[2] <= hz && hz <= hi[2] && lo[1] > p[1]) {
							roof = Math.max(roof, hi[1]);
						}
					}
					assertTrue(roof > head + 0.05, id + " : la tête de seat_" + s + " (" + head + ") passe sous le toit (" + roof + ")");
				}
			}
		}
	}

	/**
	 * 1.54.1 (V1d) : les pendules {@code swing_*} de chaque véhicule (lanternes, caisse de la grue, chaîne du fourgon). 1.54.11 (V1k) :
	 * quatre lanternes séparées sur le bâché au lieu de six jointives. 1.54.15 (V1l) : deux lanternes sur la grue au lieu de quatre (les
	 * deux du milieu barraient la vue des pilotes), sa caisse devient {@code swing_2}.
	 */
	private static final Map<String, Integer> SWINGS = Map.of("charrette_voyage", 1, "chariot_bache", 4, "diligence_imperiale", 4,
			"chariot_grue", 3, "fourgon_blinde", 4);
	/** 1.54.15 (V1l) : le pendule de la caisse de la grue, après ses deux lanternes. */
	private static final String CAISSE_GRUE = "swing_2";

	/**
	 * 1.54.1 (V1d) : ce qui pend se balance (docs/MONTURES.md, « Les choses pendues se balancent »). Des {@code swing_0} à
	 * {@code swing_<n-1>} sans trou, sans rotation propre, dans la caisse (la caisse de la grue sous son bras), tous les cubes sous
	 * le crochet ; chaque lanterne pend dans un pendule de même pivot, et rien ne bouge au repos.
	 */
	@Test
	void hangingPiecesSwingFromTheirHook() throws IOException {
		for (String id : IDS) {
			BbModel m = model(id);
			JsonObject mj = json(modelPath(id));
			Map<String, JsonObject> g = groups(mj, id);
			int n = (int) g.keySet().stream().filter(k -> k.startsWith("swing_")).count();
			assertEquals(SWINGS.get(id), n, id + " : nombre de pendules");
			assertEquals(n, count(m, "swing_"), id + " : swing_0 à swing_" + (n - 1) + ", sans trou");
			for (int s = 0; s < n; s++) {
				String sw = "swing_" + s;
				JsonObject grp = g.get(sw);
				if (grp.has("rotation")) {
					for (JsonElement r : grp.getAsJsonArray("rotation")) {
						assertEquals(0.0, r.getAsDouble(), 1e-9, id + " : " + sw + " sans rotation propre");
					}
				}
				assertTrue(under(m, sw, id.equals("chariot_grue") && sw.equals(CAISSE_GRUE) ? "crane_arm" : "body"), id + " : " + sw + " suit ce qui le porte");
				double pivot = vec(grp.getAsJsonArray("origin"))[1] / 16;
				List<double[]> c = corners(mj, grp);
				assertFalse(c.isEmpty(), id + " : " + sw + " porte des cubes");
				for (double[] q : c) {
					assertTrue(q[1] <= pivot + 1e-4, id + " : " + sw + " : un cube dépasse le crochet (" + q[1] + " > " + pivot + ")");
				}
			}
			for (int l = 0; l < count(m, "lantern_"); l++) {
				String sw = m.bonesByName.get("lantern_" + l).parent().name;
				assertTrue(sw.startsWith("swing_"), id + " : lantern_" + l + " pend dans un pendule");
				double[] a = bb(m, sw), b = bb(m, "lantern_" + l);
				for (int k = 0; k < 3; k++) {
					assertEquals(a[k], b[k], 1e-6, id + " : " + sw + " au crochet de lantern_" + l);
				}
			}
		}
		BbModel grue = model("chariot_grue");
		assertEquals(CAISSE_GRUE, grue.bonesByName.get("crate").parent().name, "la caisse de la grue se balance");
		double[] a = bb(grue, CAISSE_GRUE), b = bb(grue, "crate");
		for (int k = 0; k < 3; k++) {
			assertEquals(a[k], b[k], 1e-6, CAISSE_GRUE + " au haut du crochet de la caisse");
		}
	}

	@Test
	void fichesFollowTheSchemaAndAgreeWithTheModels() throws IOException {
		JsonObject sounds = json(ASSETS.resolve("sounds.json"));
		Set<String> keys = Set.of("id", "sorte", "modele", "taille", "echelle", "allure", "vitesse", "pas_hauteur", "places",
				"camera", "sons", "attelage", "fumee");
		for (String id : IDS) {
			JsonObject f = fiche(id);
			BbModel m = model(id);
			Object[] att = ATTENDU.get(id);
			for (String k : f.keySet()) {
				assertTrue(keys.contains(k), id + " : champ inattendu " + k);
			}
			assertEquals(id, f.get("id").getAsString());
			assertEquals("attele", f.get("sorte").getAsString());
			assertEquals("medievalships:montures/" + id, f.get("modele").getAsString());
			assertEquals("roues", f.get("allure").getAsString());
			JsonArray taille = f.getAsJsonArray("taille");
			assertEquals(2, taille.size());
			assertTrue(taille.get(0).getAsDouble() >= 2.0 && taille.get(1).getAsDouble() >= 2.5, id + " : taille");
			assertEquals(1.0, f.get("echelle").getAsDouble(), 1e-9, id + " : echelle");
			JsonObject v = f.getAsJsonObject("vitesse");
			for (String k : List.of("pas", "course", "acceleration", "virage", "recul")) {
				assertTrue(v.has(k) && v.get(k).getAsDouble() > 0, id + " : vitesse." + k);
			}
			assertEquals((double) att[3], v.get("course").getAsDouble(), 1e-9, id + " : vitesse de course conseillée");
			assertTrue(v.get("course").getAsDouble() <= 12.0, id + " : plafond de 12 b/s");
			assertTrue(v.get("pas").getAsDouble() < v.get("course").getAsDouble(), id + " : pas < course");
			assertTrue(v.get("recul").getAsDouble() < v.get("pas").getAsDouble(), id + " : recul < pas");
			assertEquals(1.0, f.get("pas_hauteur").getAsDouble(), 1e-9, id + " : pas_hauteur");
			int places = f.get("places").getAsInt();
			assertEquals((int) att[0], places, id + " : places");
			assertEquals(places, count(m, "seat_"), id + " : une place par repère seat_n");
			JsonObject cam = f.getAsJsonObject("camera");
			assertTrue(cam.get("distance").getAsDouble() >= 6 && cam.get("hauteur").getAsDouble() >= 2, id + " : camera");
			JsonObject sons = f.getAsJsonObject("sons");
			for (String k : List.of("pas", "cri", "souffle", "meca")) {
				String ev = sons.get(k).getAsString();
				assertTrue(ev.startsWith("medievalships:"), id + " : son " + ev);
				assertTrue(sounds.has(ev.substring("medievalships:".length())), id + " : son inexistant " + ev);
			}
			JsonObject a = f.getAsJsonObject("attelage");
			assertEquals(att[1], a.get("animal").getAsString(), id + " : animal");
			int n = a.get("nombre").getAsInt();
			assertEquals((int) att[2], n, id + " : nombre d'animaux");
			JsonArray pos = a.getAsJsonArray("positions");
			assertEquals(n, pos.size(), id + " : une position par animal");
			assertEquals(n, count(m, "hitch_"), id + " : un repère hitch_n par animal");
			for (int i = 0; i < n; i++) {
				double[] p = bb(m, "hitch_" + i);
				JsonArray q = pos.get(i).getAsJsonArray();
				for (int k = 0; k < 3; k++) {
					assertEquals(p[k], q.get(k).getAsDouble(), 1e-3, id + " : position " + i + " = repère hitch_" + i);
				}
			}
			if (f.has("fumee")) {
				assertEquals("vapeur", f.get("fumee").getAsString(), id + " : fumée");
				assertTrue(count(m, "smoke_") > 0, id + " : fumée sans repère smoke_n");
			}
		}
	}

	@Test
	void texturesAndIconsHaveTheRightSize() throws IOException {
		for (String id : IDS) {
			BbModel m = model(id);
			BufferedImage tex = ImageIO.read(ASSETS.resolve("textures/entity/montures/" + id + ".png").toFile());
			assertNotNull(tex, id + " : texture");
			assertEquals(m.textureWidth, tex.getWidth(), id + " : largeur de la texture");
			assertEquals(m.textureHeight, tex.getHeight(), id + " : hauteur de la texture");
			BufferedImage icon = ImageIO.read(ASSETS.resolve("textures/item/montures/" + id + ".png").toFile());
			assertNotNull(icon, id + " : icône");
			assertEquals(32, icon.getWidth(), id + " : icône 32x32");
			assertEquals(32, icon.getHeight(), id + " : icône 32x32");
			int opaque = 0;
			for (int y = 0; y < 32; y++) {
				for (int x = 0; x < 32; x++) {
					if ((icon.getRGB(x, y) >>> 24) > 0) {
						opaque++;
					}
				}
			}
			assertTrue(opaque > 300 && opaque < 1000, id + " : icône détourée (" + opaque + " pixels)");
			// la texture du modèle porte le nom de l'id : le socle la cherche dans textures/entity/montures/
			JsonArray textures = json(modelPath(id)).getAsJsonArray("textures");
			assertEquals(1, textures.size(), id + " : une texture");
			assertEquals("montures/" + id + ".png", textures.get(0).getAsJsonObject().get("name").getAsString(), id + " : nom");
		}
	}
}
