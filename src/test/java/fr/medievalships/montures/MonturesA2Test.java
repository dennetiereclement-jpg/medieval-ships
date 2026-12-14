package fr.medievalships.montures;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.awt.image.BufferedImage;
import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;

import javax.imageio.ImageIO;

import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.client.model.BbModel;

/**
 * 1.50.0 (équipe A2) : les cinq montures animales #6 à #10 (smilodon à vapeur, coureur à vapeur, tricératops mécanique,
 * chameau à vapeur, tortue mécanique). Pour chacune : le modèle se charge avec {@link BbModel}, il a les os du contrat
 * (brief §1.3 : root, body, seat_0, neck, head et les pattes de son allure, plus ses pièces propres : attelage, lanternes,
 * ailes repliées, deuxième place, chaudières, engrenages, fumée), aucun os n'a de rotation de repos, les pivots sont
 * plausibles (selle au-dessus du dos, pattes sous le corps, attelage au poitrail devant le cavalier, pieds au sol), la
 * fiche se lit avec Gson et suit le schéma §1.4, l'icône fait 32 x 32 et la texture a la taille que déclare le modèle.
 * Repère : x = -bbX/16, y = bbY/16, z = -bbZ/16 (blocs) ; l'avant de l'animal est -Z dans Blockbench, donc +z ici.
 * 1.54 (A2g) : les deux lanternes du chameau et les bouts de lanière sous les sacoches du coureur pendent dans des os
 * {@code swing_1} et {@code swing_2}.
 */
class MonturesA2Test {
	private static final String ASSETS = "src/main/resources/assets/medievalships/";
	private static final String DATA = "src/main/resources/data/medievalships/montures/";

	/** Ce que chaque fiche doit dire, et les os propres de chaque animal. */
	private record Attendu(String id, String allure, int places, double course, List<String> os) {
	}

	private static final List<Attendu> ANIMAUX = List.of(
			new Attendu("smilodon_vapeur", "quadrupede", 1, 10.0, List.of("jaw", "ear_l", "ear_r", "tail", "tail_2", "tail_3",
					"saddle", "gear_x_1", "gear_x_2", "glow_1", "glow_2", "glow_3", "glow_eye_l", "glow_eye_r", "smoke_0", "smoke_1")),
			new Attendu("coureur_vapeur", "bipede", 1, 10.5, List.of("jaw", "wing_l", "wing_r", "tail", "tail_2", "tail_3", "saddle",
					"gear_x_1", "gear_x_2", "swing_1", "swing_2")),
			new Attendu("triceratops_mecanique", "lourd", 2, 6.0, List.of("seat_1", "hitch_0", "jaw", "tail", "tail_2", "tail_3",
					"saddle", "gear_z_1", "glow_1", "glow_2", "glow_3", "glow_4", "glow_eye_l", "glow_eye_r", "smoke_0", "smoke_1")),
			new Attendu("chameau_vapeur", "quadrupede", 1, 7.5, List.of("hitch_0", "lantern_1", "lantern_2", "swing_1", "swing_2",
					"jaw", "ear_l", "ear_r", "tail", "tail_2", "tail_3", "saddle", "gear_x_1", "gear_x_2", "smoke_0")),
			new Attendu("tortue_mecanique", "rampant", 2, 3.5, List.of("seat_1", "jaw", "tail", "tail_2", "tail_3", "saddle",
					"gear_x_1", "gear_x_2", "glow_1", "glow_2", "smoke_0", "smoke_1")));

	static Stream<Arguments> animaux() {
		return ANIMAUX.stream().map(a -> Arguments.of(a.id(), a));
	}

	private static String lire(String chemin) throws IOException {
		return Files.readString(Path.of(chemin), StandardCharsets.UTF_8);
	}

	private static BbModel modele(String id) throws IOException {
		try (Reader r = Files.newBufferedReader(Path.of(ASSETS + "models/entity/montures/" + id + ".bbmodel"), StandardCharsets.UTF_8)) {
			return new BbModel(r);
		}
	}

	private static JsonObject fiche(String id) throws IOException {
		return JsonParser.parseString(lire(DATA + id + ".json")).getAsJsonObject();
	}

	private static List<String> pattes(String allure) {
		return "bipede".equals(allure) ? List.of("leg_l", "leg_r") : List.of("leg_fl", "leg_fr", "leg_bl", "leg_br");
	}

	/** Les sommets de toutes les faces au repos (blocs) : xmin, ymin, zmin, xmax, ymax, zmax. */
	private static float[] boite(BbModel m) {
		float[] b = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
		m.render(m.newPose(), (p, uv, n, glow) -> {
			for (int i = 0; i < 4; i++) {
				for (int k = 0; k < 3; k++) {
					b[k] = Math.min(b[k], p[3 * i + k]);
					b[3 + k] = Math.max(b[3 + k], p[3 * i + k]);
				}
			}
		});
		return b;
	}

	@ParameterizedTest(name = "{0}")
	@MethodSource("animaux")
	void leModeleSeChargeAvecLesOsDuContrat(String id, Attendu a) throws IOException {
		BbModel m = modele(id);
		List<String> requis = new ArrayList<>(List.of("root", "body", "seat_0", "neck", "head"));
		for (String leg : pattes(a.allure())) {
			requis.add(leg);
			requis.add(leg + "_low");
		}
		requis.addAll(a.os());
		for (String os : requis) {
			assertTrue(m.hasBone(os), id + " : os manquant " + os);
		}
		for (int i = a.places(); i < 5; i++) {
			assertFalse(m.hasBone("seat_" + i), id + " : place en trop seat_" + i);
		}
		// root contient tout ; body porte la selle et le cou ; les pattes sont dans root (le roulis du corps ne les tord pas)
		assertEquals(1, m.roots().size(), id);
		assertEquals("root", m.roots().get(0).name, id);
		assertEquals("body", m.bonesByName.get("saddle").parent().name, id);
		assertEquals("body", m.bonesByName.get("neck").parent().name, id);
		assertEquals("neck", m.bonesByName.get("head").parent().name, id);
		assertEquals("head", m.bonesByName.get("jaw").parent().name, id);
		for (String leg : pattes(a.allure())) {
			assertEquals("root", m.bonesByName.get(leg).parent().name, id + " " + leg);
			assertEquals(leg, m.bonesByName.get(leg + "_low").parent().name, id + " " + leg);
		}
		assertEquals("tail", m.bonesByName.get("tail_2").parent().name, id);
		assertEquals("tail_2", m.bonesByName.get("tail_3").parent().name, id);
		// des faces, dont des faces lumineuses dans chaque os glow_*
		int[] faces = {0, 0};
		m.render(m.newPose(), (p, uv, n, glow) -> {
			faces[0]++;
			if (glow) {
				faces[1]++;
			}
		});
		assertTrue(faces[0] > 500, id + " : " + faces[0] + " faces");
		for (BbModel.Bone b : m.bones) {
			if (b.name.startsWith("glow_") || b.name.startsWith("lantern_")) {
				int[] g = {0};
				m.renderSubtree(m.newPose(), b.name, (p, uv, n, glow) -> {
					if (glow) {
						g[0]++;
					}
				});
				assertTrue(g[0] > 0, id + " : " + b.name + " sans face lumineuse");
			}
		}
	}

	@ParameterizedTest(name = "{0}")
	@MethodSource("animaux")
	void leFichierBlockbenchSuitLeStyleDuLot(String id, Attendu a) throws IOException {
		JsonObject o = JsonParser.parseString(lire(ASSETS + "models/entity/montures/" + id + ".bbmodel")).getAsJsonObject();
		int cubes = o.getAsJsonArray("elements").size();
		assertTrue(cubes >= 150 && cubes <= 600, id + " : " + cubes + " cubes (150 à 600 attendus)");
		// aucun os n'a de rotation de repos (le socle ajoute ses angles autour des pivots ; un engrenage tourne rond)
		List<JsonObject> groupes = new ArrayList<>();
		for (JsonElement e : o.getAsJsonArray("outliner")) {
			collecter(e, groupes);
		}
		for (JsonObject g : groupes) {
			if (g.has("rotation")) {
				for (JsonElement r : g.getAsJsonArray("rotation")) {
					assertEquals(0.0, r.getAsDouble(), 1e-9, id + " : rotation de repos sur " + g.get("name").getAsString());
				}
			}
		}
		// la texture a la taille que déclare le modèle (256 ou 512, carrée)
		int w = o.getAsJsonObject("resolution").get("width").getAsInt();
		int h = o.getAsJsonObject("resolution").get("height").getAsInt();
		assertEquals(w, h, id);
		assertTrue(w == 256 || w == 512, id + " : texture " + w);
		BufferedImage tex = ImageIO.read(Path.of(ASSETS + "textures/entity/montures/" + id + ".png").toFile());
		assertNotNull(tex, id);
		assertEquals(w, tex.getWidth(), id);
		assertEquals(h, tex.getHeight(), id);
	}

	private static void collecter(JsonElement e, List<JsonObject> out) {
		if (e.isJsonObject()) {
			JsonObject g = e.getAsJsonObject();
			out.add(g);
			if (g.has("children")) {
				for (JsonElement c : g.getAsJsonArray("children")) {
					collecter(c, out);
				}
			}
		}
	}

	@ParameterizedTest(name = "{0}")
	@MethodSource("animaux")
	void lesPivotsSontPlausibles(String id, Attendu a) throws IOException {
		BbModel m = modele(id);
		JsonObject f = fiche(id);
		double largeur = f.getAsJsonArray("taille").get(0).getAsDouble();
		float[] b = boite(m);
		// les pieds au sol, la monture dans sa taille (à un demi-bloc près : cornes, bagages et lanternes dépassent)
		assertEquals(0.0, b[1], 0.05, id + " : bas du modèle");
		assertTrue(b[3] - b[0] <= largeur + 0.5, id + " : largeur " + (b[3] - b[0]));
		double[] body = m.origin("body");
		double[] head = m.origin("head");
		assertTrue(head[1] > 0.3, id + " : tête au ras du sol");
		for (int i = 0; i < a.places(); i++) {
			double[] s = m.origin("seat_" + i);
			assertNotNull(s, id + " seat_" + i);
			// au milieu du dos, au-dessus du corps, dans la longueur du modèle, à hauteur de monture
			assertEquals(0.0, s[0], 1e-6, id + " seat_" + i + " décentrée");
			assertTrue(s[1] > body[1] + 0.3 && s[1] > 1.0 && s[1] < 2.5, id + " seat_" + i + " à y = " + s[1]);
			assertTrue(s[2] > b[2] && s[2] < b[5], id + " seat_" + i + " hors du modèle");
			assertTrue(s[1] < b[4] + 0.2, id + " seat_" + i + " au-dessus de tout");
		}
		if (a.places() == 2) {
			// le cavalier arrière est derrière l'avant (z plus petit) et ses jambes passent au-dessus du coussin de devant
			double ecart = m.origin("seat_0")[2] - m.origin("seat_1")[2];
			assertTrue(ecart >= 13.4 / 16.0, id + " : places à " + ecart * 16 + " px");
		}
		for (String leg : pattes(a.allure())) {
			double[] hanche = m.origin(leg);
			double[] genou = m.origin(leg + "_low");
			assertTrue(hanche[1] > genou[1] && genou[1] > 0, id + " " + leg + " : genou au-dessus de la hanche ou sous le sol");
			assertTrue(hanche[1] < m.origin("seat_0")[1], id + " " + leg + " : hanche au-dessus de la selle");
		}
		// gauche -X Blockbench : origin() rend x = -bbX/16, donc la patte gauche est à x > 0
		String gauche = "bipede".equals(a.allure()) ? "leg_l" : "leg_fl";
		String droite = "bipede".equals(a.allure()) ? "leg_r" : "leg_fr";
		assertTrue(m.origin(gauche)[0] > 0 && m.origin(droite)[0] < 0, id + " : gauche et droite inversées");
		// la tête est devant (+z ici) le cavalier, la queue derrière
		assertTrue(head[2] > m.origin("seat_0")[2], id + " : tête derrière la selle");
		assertTrue(m.origin("tail")[2] < m.origin("seat_0")[2], id + " : queue devant la selle");
		if (m.hasBone("hitch_0")) {
			double[] h = m.origin("hitch_0");
			assertTrue(h[2] > m.origin("seat_0")[2] && Math.abs(h[0]) < 1e-6 && h[1] > 0.5 && h[1] < m.origin("seat_0")[1],
					id + " : hitch_0 hors du poitrail");
		}
		for (BbModel.Bone o : m.bones) {
			if (o.name.startsWith("smoke_")) {
				assertTrue(m.origin(o.name)[1] > body[1], id + " : " + o.name + " sous le dos");
			}
		}
	}

	@ParameterizedTest(name = "{0}")
	@MethodSource("animaux")
	void laFicheSuitLeSchema(String id, Attendu a) throws IOException {
		JsonObject f = fiche(id);
		assertEquals(id, f.get("id").getAsString());
		assertEquals("animal", f.get("sorte").getAsString(), id);
		assertEquals("medievalships:montures/" + id, f.get("modele").getAsString(), id);
		assertEquals(a.allure(), f.get("allure").getAsString(), id);
		assertEquals(a.places(), f.get("places").getAsInt(), id);
		assertEquals(1.0, f.get("echelle").getAsDouble(), 1e-9, id);
		assertEquals(1.0, f.get("pas_hauteur").getAsDouble(), 1e-9, id);
		JsonArray t = f.getAsJsonArray("taille");
		assertEquals(2, t.size(), id);
		for (JsonElement e : t) {
			assertTrue(e.getAsDouble() >= 0.3 && e.getAsDouble() <= 8, id + " : taille " + e);
		}
		JsonObject v = f.getAsJsonObject("vitesse");
		double course = v.get("course").getAsDouble();
		assertEquals(a.course(), course, 1e-9, id);
		assertTrue(course <= 12, id);
		double pas = v.get("pas").getAsDouble();
		assertTrue(pas > 0 && pas < course, id + " : pas " + pas);
		assertTrue(v.get("acceleration").getAsDouble() > 0, id);
		assertTrue(v.get("virage").getAsDouble() > 0, id);
		double recul = v.get("recul").getAsDouble();
		assertTrue(recul > 0 && recul <= Math.min(course, 6), id + " : recul " + recul);
		JsonObject c = f.getAsJsonObject("camera");
		assertTrue(c.get("distance").getAsDouble() >= 2 && c.get("distance").getAsDouble() <= 40, id);
		assertTrue(c.get("hauteur").getAsDouble() > 0, id);
		JsonObject sons = f.getAsJsonObject("sons");
		for (String k : List.of("pas", "cri", "souffle", "meca")) {
			assertTrue(sons.has(k), id + " : son " + k);
			assertTrue(sons.get(k).getAsString().startsWith("minecraft:"), id + " : son " + k + " hors vanilla");
		}
		// un animal n'a ni attelage, ni propulsion, ni terrain ; la fumée est de la vapeur ou rien
		for (String k : List.of("attelage", "propulsion", "terrain")) {
			assertFalse(f.has(k), id + " : " + k);
		}
		if (f.has("fumee")) {
			assertEquals("vapeur", f.get("fumee").getAsString(), id);
			assertTrue(modele(id).hasBone("smoke_0"), id + " : fumée sans smoke_0");
		}
		// pas de clé inconnue
		for (Map.Entry<String, JsonElement> e : f.entrySet()) {
			assertTrue(List.of("id", "sorte", "modele", "taille", "echelle", "allure", "vitesse", "pas_hauteur", "places", "camera", "sons",
					"fumee").contains(e.getKey()), id + " : clé " + e.getKey());
		}
	}

	@ParameterizedTest(name = "{0}")
	@MethodSource("animaux")
	void lIconeFait32Sur32(String id, Attendu a) throws IOException {
		BufferedImage icone = ImageIO.read(Path.of(ASSETS + "textures/item/montures/" + id + ".png").toFile());
		assertNotNull(icone, id);
		assertEquals(32, icone.getWidth(), id);
		assertEquals(32, icone.getHeight(), id);
		// fond transparent, animal au milieu
		assertEquals(0, icone.getRGB(0, 0) >>> 24, id + " : coin opaque");
		assertTrue(icone.getRGB(16, 16) >>> 24 > 0, id + " : centre vide");
	}
}
