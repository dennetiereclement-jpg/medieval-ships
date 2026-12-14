package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.MessageDigest;
import java.security.NoSuchAlgorithmException;
import java.util.ArrayList;
import java.util.HexFormat;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.stream.Stream;

import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.DynamicTest;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.TestFactory;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * 1.54.1 (équipe R, R9) : le cœur de {@code tools/montures/swing_check.py} en Java ({@link MontureVolumes#balance}) : chaque
 * os {@code swing_<n>} des montures balayé dans tout son cône de 25° (24 azimuts × 5 inclinaisons, diagonales comprises), au
 * même jeu (0,6 px) et à la même tolérance (0,35 px de plus qu'au repos ; jamais l'attache) que l'outil. Aucun os ne doit
 * traverser un cube hors de lui (« frôler », dans le jeu, est permis, comme pour l'outil), ni être déjà dedans au repos.
 * <p>
 * Aucune monture n'a encore d'os {@code swing_} : le balayage est validé sur un modèle fait à la main (une lanterne qui ne
 * touche son poteau qu'en diagonale) et sur les lanternes des véhicules renommées à la volée ({@code lantern_} et
 * {@code crate} → {@code swing_}), comparées os par os à ce qu'a trouvé l'outil sur les mêmes modèles. Le Java fait foi ;
 * l'outil reste pour les équipes.
 */
public class MontureSwingDegagementTest {
	static final Path MODELS = MontureRouesTest.MODELS;

	/**
	 * La sortie de {@code swing_check.py --comme lantern_,crate} (réglages par défaut) sur les modèles de la 1.54.1, os par os :
	 * cubes, attache, ce qui est déjà dedans au repos, la pire pose (profondeur, inclinaison, azimut, cube de l'os, cube touché,
	 * son os), dès quelle inclinaison il frôle, traverse sur les axes et en diagonale. « M » : le modèle et le début de
	 * l'empreinte SHA-256 du fichier mesuré (un modèle changé depuis n'est plus comparé : relancer l'outil).
	 */
	static final String[] OUTIL = {
			"M chameau_vapeur 9360533754a87204",
			"  lantern_2|17|a1|pire 1.28 25.0 300.0 lanterne_2_fond engrenage_r_dent0 gear_x_2|frole 10.0|axes 15.0|diag 15.0",
			"  lantern_1|19|a1|pire 0.49 25.0 315.0 chainette_1_1 anneau head|frole 25.0|axes -|diag -",
			"M chariot_bache 76569716a155d84f",
			"  lantern_0|16|a1|pire 0.43 25.0 270.0 chapeau1 glow_verre3 glow_1|frole 10.0|axes -|diag -",
			"  lantern_1|16|a1|pire 0.43 25.0 270.0 glow_verre3 chapeau1 lantern_0|frole 10.0|axes -|diag -",
			"  lantern_2|16|a1|pire 0.43 25.0 270.0 glow_verre5 chapeau3 lantern_1|frole 10.0|axes -|diag -",
			"  lantern_3|16|a1|pire 0.43 25.0 270.0 chapeau7 glow_verre9 glow_4|frole 10.0|axes -|diag -",
			"  lantern_4|16|a1|pire 0.43 25.0 270.0 glow_verre9 chapeau7 lantern_3|frole 10.0|axes -|diag -",
			"  lantern_5|16|a1|pire 0.43 25.0 270.0 glow_verre11 chapeau9 lantern_4|frole 10.0|axes -|diag -",
			"M chariot_grue a6844c3ed2a6ed5f",
			"  lantern_0|16|a1|pire 0.40 25.0 270.0 chapeau1 glow_verre3 glow_1|frole 10.0|axes -|diag -",
			"  lantern_1|16|a1|pire 0.40 25.0 270.0 glow_verre3 chapeau1 lantern_0|frole 10.0|axes -|diag -",
			"  lantern_2|16|a1|pire 0.40 25.0 270.0 chapeau5 glow_verre7 glow_3|frole 10.0|axes -|diag -",
			"  lantern_3|16|a1|pire 0.40 25.0 270.0 glow_verre7 chapeau5 lantern_2|frole 10.0|axes -|diag -",
			"  crate|41|a1|ok",
			"M chariot_marchand 389c316786076a77",
			"  lantern_0|9|a1|dedans 0.73 chapeau maillon_1 chain_0|pire 2.57 25.0 210.0 chapeau maillon_1 chain_0|frole 5.0|axes 5.0|diag 5.0",
			"  lantern_1|9|a1|dedans 1.39 chapeau maillon_5 chain_1|pire 2.58 25.0 0.0 glow_verre maillon_4 chain_1|frole 5.0|axes 5.0|diag 5.0",
			"M chariot_voile 6527fe96ecde3ba8",
			"  lantern_0|9|a1|dedans 2.55 socle carter body|pire 3.52 25.0 75.0 socle carter body|frole 5.0|axes 5.0|diag 5.0",
			"M charrette_voyage 64e4b023c90369ee",
			"  lantern_0|16|a1|pire 0.66 25.0 90.0 chapeau1 equerre body|frole 5.0|axes 25.0|diag -",
			"M diligence_imperiale 60f42427d641d0ca",
			"  lantern_0|16|a1|pire 2.20 25.0 120.0 socle poteau body|frole 10.0|axes -|diag 15.0",
			"  lantern_1|16|a1|pire 2.20 25.0 60.0 socle2 poteau6 body|frole 10.0|axes -|diag 15.0",
			"  lantern_2|16|a1|pire 2.20 25.0 240.0 socle4 poteau1 body|frole 10.0|axes -|diag 15.0",
			"  lantern_3|16|a1|pire 2.20 25.0 300.0 socle6 poteau7 body|frole 10.0|axes -|diag 15.0",
			"M fourgon_blinde 2ff0116f9d312a1a",
			"  lantern_0|16|a1|pire 2.65 25.0 135.0 socle angle body|frole 5.0|axes 25.0|diag 10.0",
			"  lantern_1|16|a1|pire 2.65 25.0 225.0 socle2 angle2 body|frole 5.0|axes 25.0|diag 10.0",
			"  lantern_2|16|a1|pire 1.15 25.0 195.0 socle5 cadre_guichet body|frole 20.0|axes 25.0|diag 25.0",
			"M traineau_mecanique 43b6b000f886e7b6",
			"  lantern_0|9|a1|dedans 0.82 socle mecanisme_arete_0 body|pire 6.28 25.0 165.0 socle mecanisme_z body|frole 5.0|axes 5.0|diag 5.0",
	};

	static JsonObject json(Path p) throws IOException {
		return JsonParser.parseString(Files.readString(p, StandardCharsets.UTF_8)).getAsJsonObject();
	}

	static List<Path> modeles() throws IOException {
		try (Stream<Path> files = Files.list(MODELS)) {
			return files.filter(p -> p.getFileName().toString().endsWith(".bbmodel")).sorted().toList();
		}
	}

	static String empreinte(Path p) throws IOException {
		try {
			return HexFormat.of().formatHex(MessageDigest.getInstance("SHA-256").digest(Files.readAllBytes(p))).substring(0, 16);
		} catch (NoSuchAlgorithmException e) {
			throw new IllegalStateException(e);
		}
	}

	/** Renomme à la volée les os {@code lantern_<n>} et {@code crate} en {@code swing_lantern_<n>}, {@code swing_crate}. */
	static int renomme(JsonArray children) {
		int n = 0;
		for (JsonElement c : children) {
			if (c.isJsonObject()) {
				JsonObject g = c.getAsJsonObject();
				String name = g.get("name").getAsString();
				if (name.startsWith("lantern_") || name.equals("crate")) {
					g.addProperty("name", "swing_" + name);
					n++;
				}
				if (g.has("children")) {
					n += renomme(g.getAsJsonArray("children"));
				}
			}
		}
		return n;
	}

	// ------------------------------------------------------------------ les montures

	@TestFactory
	Stream<DynamicTest> aucunOsSwingNeTraverse() throws IOException {
		List<DynamicTest> tests = new ArrayList<>();
		for (Path p : modeles()) {
			MontureVolumes m = new MontureVolumes(json(p));
			if (m.bones.stream().noneMatch(b -> MontureVolumes.swing(b.name))) {
				continue;
			}
			tests.add(DynamicTest.dynamicTest(p.getFileName().toString(), () -> {
				for (MontureVolumes.Rapport r : m.balance()) {
					System.out.println(p.getFileName() + " " + r.resume());
					assertTrue(r.dedans.isEmpty(), p.getFileName() + " " + r.bone + " : déjà dedans au repos (" + r.resume() + ")");
					assertFalse(r.traverse(), p.getFileName() + " " + r.bone + " : traverse en se balançant (" + r.resume() + ")");
				}
			}));
		}
		if (tests.isEmpty()) {
			tests.add(DynamicTest.dynamicTest("aucun os swing_ (1.54.1)", () -> {
				// rien à balancer : le balayage est validé plus bas, sur un modèle fait à la main et des lanternes renommées
			}));
		}
		return tests.stream();
	}

	@TestFactory
	Stream<DynamicTest> lesLanternesRenommeesDonnentCeQueTrouveLOutil() throws IOException {
		Map<String, String> empreintes = new LinkedHashMap<>();
		Map<String, List<String>> attendu = new LinkedHashMap<>();
		String courant = null;
		for (String l : OUTIL) {
			if (l.startsWith("M ")) {
				String[] t = l.split(" ");
				courant = t[1];
				empreintes.put(courant, t[2]);
				attendu.put(courant, new ArrayList<>());
			} else {
				attendu.get(courant).add(l.strip());
			}
		}
		List<DynamicTest> tests = new ArrayList<>();
		for (Map.Entry<String, List<String>> e : attendu.entrySet()) {
			String id = e.getKey();
			tests.add(DynamicTest.dynamicTest(id, () -> {
				Path p = MODELS.resolve(id + ".bbmodel");
				Assumptions.assumeTrue(Files.exists(p), id + " : modèle absent");
				Assumptions.assumeTrue(empreintes.get(id).equals(empreinte(p)),
						id + " : modèle changé depuis la mesure de swing_check.py : relancer l'outil (--comme lantern_,crate) et mettre OUTIL à jour");
				JsonObject json = json(p);
				assertTrue(renomme(json.getAsJsonArray("outliner")) > 0, id);
				List<String> java = new ArrayList<>();
				for (MontureVolumes.Rapport r : new MontureVolumes(json).balance()) {
					java.add(r.resume().replace("swing_", ""));
				}
				assertEquals(e.getValue(), java, id);
			}));
		}
		return tests.stream();
	}

	@Test
	void sansRenommerCommeDonneLeMeme() throws IOException {
		// l'option --comme de l'outil : traiter lantern_ comme swing_ sans rien écrire
		Path p = MODELS.resolve("charrette_voyage.bbmodel");
		Assumptions.assumeTrue(Files.exists(p));
		List<MontureVolumes.Rapport> r = new MontureVolumes(json(p)).balance("lantern_", "crate");
		JsonObject json = json(p);
		renomme(json.getAsJsonArray("outliner"));
		List<MontureVolumes.Rapport> s = new MontureVolumes(json).balance();
		assertEquals(s.size(), r.size());
		for (int i = 0; i < r.size(); i++) {
			assertEquals(s.get(i).resume().replace("swing_", ""), r.get(i).resume().replace("swing_", "")); // 1.54.3 : la charrette a un vrai swing_0
		}
	}

	// ------------------------------------------------------------------ une lanterne faite à la main

	/**
	 * Une caisse, un crochet, et une lanterne {@code swing_0} pendue à 8 px sous son pivot (anneau autour du pivot, sur le
	 * crochet) ; {@code poteau} : un poteau en diagonale de la lanterne (vers l'arrière-droite), à 1,5 px de ses flancs, loin
	 * d'elle sur les axes.
	 */
	static JsonObject lanterne(boolean poteau, boolean dedans) {
		JsonArray els = new JsonArray();
		List<Object> body = new ArrayList<>();
		body.add(MontureVolumes.cube(els, "caisse", -8, 0, -8, 8, 4, 8));
		body.add(MontureVolumes.cube(els, "crochet", -0.5, 21, -0.5, 0.5, 22.5, 0.5));
		if (poteau) {
			body.add(MontureVolumes.cube(els, "poteau", 3, 4, 3, 5, 22, 5));
		}
		if (dedans) {
			body.add(MontureVolumes.cube(els, "planche", -4, 13, -0.5, 4, 14, 0.5));
		}
		JsonObject sw = MontureVolumes.os("swing_0", 0, 20.5, 0, MontureVolumes.cube(els, "anneau", -0.5, 19.5, -0.5, 0.5, 21.5, 0.5),
				MontureVolumes.cube(els, "corps", -1.5, 12.5, -1.5, 1.5, 18.5, 1.5), MontureVolumes.cube(els, "chapeau", -1, 18.5, -1, 1, 19.5, 1));
		body.add(sw);
		return MontureVolumes.modele(els, MontureVolumes.os("body", 0, 0, 0, body.toArray()));
	}

	@Test
	void uneLanterneLibreEstOk() {
		List<MontureVolumes.Rapport> r = new MontureVolumes(lanterne(false, false)).balance();
		assertEquals(1, r.size());
		MontureVolumes.Rapport l = r.get(0);
		assertEquals("swing_0", l.bone);
		assertEquals(3, l.cubes);
		// l'anneau tient au crochet au repos : c'est l'attache, jamais signalée
		assertEquals(1, l.attache.size());
		assertFalse(l.repos.isEmpty());
		assertTrue(l.contacts.isEmpty(), l.resume());
		assertEquals("swing_0|3|a1|ok", l.resume());
	}

	@Test
	void uneLanterneQuiNeToucheQuEnDiagonaleEstVue() {
		MontureVolumes.Rapport l = new MontureVolumes(lanterne(true, false)).balance().get(0);
		assertNotNull(l.pire, l.resume());
		assertTrue(l.traverse(), l.resume());
		// sur les axes (le bas vers l'avant, l'arrière, un côté), elle passe : ce que contrôlaient les tableaux d'amplitudes
		assertTrue(Double.isNaN(l.axes), l.resume());
		assertTrue(l.diag > 0 && l.diag <= MontureVolumes.CONE, l.resume());
		assertEquals("poteau", l.pire.out(), l.resume());
		assertEquals("body", l.pire.bone(), l.resume());
		assertFalse(MontureVolumes.axe(l.pire.az()), l.resume());
		assertTrue(l.dedans.isEmpty(), l.resume());
		// moins de diagonales, plus d'inclinaisons : le même poteau, dès la même inclinaison au plus près
		MontureVolumes.Rapport g = new MontureVolumes(lanterne(true, false)).balance(MontureVolumes.JEU, 8, 25, MontureVolumes.CONE, MontureVolumes.TOL)
				.get(0);
		assertTrue(g.traverse() && Double.isNaN(g.axes), g.resume());
	}

	@Test
	void uneLanterneDejaDedansAuReposEstVue() {
		MontureVolumes.Rapport l = new MontureVolumes(lanterne(false, true)).balance().get(0);
		assertFalse(l.dedans.isEmpty(), l.resume());
		assertEquals("corps", l.dedans.get(0).in(), l.resume());
		assertEquals("planche", l.dedans.get(0).out(), l.resume());
	}

	@Test
	void lesMesuresDeBase() {
		// deux boîtes alignées : l'enfoncement est le recouvrement plus le jeu ; séparées au-delà du jeu, 0
		MontureVolumes.Box a = new MontureVolumes.Box(new double[] {0, 0, 0}, MontureVolumes.rotation(0, 0, 0), new double[] {1, 1, 1});
		MontureVolumes.Box b = new MontureVolumes.Box(new double[] {1.5, 0, 0}, MontureVolumes.rotation(0, 0, 0), new double[] {1, 1, 1});
		assertEquals(0.5 + 0.6, MontureVolumes.depth(a, b, 0.6), 1e-9);
		MontureVolumes.Box c = new MontureVolumes.Box(new double[] {2.7, 0, 0}, MontureVolumes.rotation(0, 0, 0), new double[] {1, 1, 1});
		assertEquals(0, MontureVolumes.depth(a, c, 0.6));
		// tournée de 45° autour de y, son coin avance de √2 : à 2,3 du centre, elle entre de √2 - 1,3
		MontureVolumes.Box d = new MontureVolumes.Box(new double[] {2.3, 0, 0}, MontureVolumes.rotation(0, 45, 0), new double[] {1, 1, 1});
		assertEquals(Math.sqrt(2) - 1.3, MontureVolumes.depth(a, d, 0), 1e-9);
		assertTrue(MontureVolumes.axe(0) && MontureVolumes.axe(90) && MontureVolumes.axe(270) && !MontureVolumes.axe(45) && !MontureVolumes.axe(15));
		assertEquals(0.66, MontureVolumes.round(0.6649999999, 2));
		assertEquals(2.5, MontureVolumes.round(2.45, 1)); // 2,45 vaut un peu plus de 2,45 en binaire : comme Python
	}
}
