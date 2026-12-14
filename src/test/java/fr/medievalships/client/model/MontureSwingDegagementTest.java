package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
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
 * 1.54.2 (R10) : les {@code lantern_*} restées lanternes (hors d'un {@code swing_*}) ne font plus que frémir
 * ({@link MontureRig#LANTERN_MAX}) ; balayées dans ce petit cône, elles ne traversent pas non plus. La comparaison à l'outil
 * se fait sur des modèles faits à la main, figés ici ({@link #BANC}) : une retouche de monture ne la fait plus sauter (la
 * table de la 1.54.1, liée à l'empreinte de chaque modèle, sautait à chaque retouche). Le Java fait foi ; l'outil reste pour
 * les équipes.
 */
public class MontureSwingDegagementTest {
	static final Path MODELS = MontureRouesTest.MODELS;

	/**
	 * La sortie de {@code swing_check.py} (réglages par défaut) sur les lanternes faites à la main de ce test
	 * ({@link #lanterne}, écrites telles quelles en {@code .bbmodel}), os par os : cubes, attache, ce qui est déjà dedans au
	 * repos, la pire pose (profondeur, inclinaison, azimut, cube de l'os, cube touché, son os), dès quelle inclinaison il frôle,
	 * traverse sur les axes et en diagonale. Ces modèles ne changent pas avec les montures : la comparaison ne saute jamais.
	 */
	static final String[][] BANC = {
			{"libre", "swing_0|3|a1|ok"},
			{"poteau", "swing_0|3|a1|pire 1.39 25.0 135.0 corps poteau body|frole 10.0|axes -|diag 20.0"},
			{"planche", "swing_0|3|a1|dedans 2.10 corps planche body|ok"},
	};

	static JsonObject json(Path p) throws IOException {
		return JsonParser.parseString(Files.readString(p, StandardCharsets.UTF_8)).getAsJsonObject();
	}

	static List<Path> modeles() throws IOException {
		try (Stream<Path> files = Files.list(MODELS)) {
			return files.filter(p -> p.getFileName().toString().endsWith(".bbmodel")).sorted().toList();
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

	/** Les os {@code lantern_*} qui ne sont dans aucun {@code swing_*} : ceux qui frémissent d'eux-mêmes. */
	static List<String> lanternesLibres(MontureVolumes m) {
		List<String> out = new ArrayList<>();
		for (MontureVolumes.Os b : m.bones) {
			if (!b.name.startsWith("lantern_")) {
				continue;
			}
			boolean porte = false;
			for (int p = b.parent; p >= 0 && !porte; p = m.bones.get(p).parent) {
				porte = m.bones.get(p).name.startsWith("swing_");
			}
			if (!porte) {
				out.add(b.name);
			}
		}
		return out;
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
		assertFalse(tests.isEmpty(), "aucun os swing_ dans les montures (1.54.2 : le chariot marchand et le traîneau en ont)");
		return tests.stream();
	}

	/**
	 * 1.54.2 : chaque lanterne restée {@code lantern_*}, balayée dans le cône de son frémissement ({@link MontureRig#LANTERN_MAX}),
	 * ne traverse rien de plus qu'au repos. Ce qui la touche déjà au repos (sa tige dans son chapeau) n'est pas son mouvement :
	 * signalé, pas refusé.
	 */
	@TestFactory
	Stream<DynamicTest> aucuneLanterneNeTraverseEnFremissant() throws IOException {
		List<DynamicTest> tests = new ArrayList<>();
		for (Path p : modeles()) {
			MontureVolumes m = new MontureVolumes(json(p));
			List<String> libres = lanternesLibres(m);
			if (libres.isEmpty()) {
				continue;
			}
			tests.add(DynamicTest.dynamicTest(p.getFileName().toString(), () -> {
				List<MontureVolumes.Rapport> res = m.balance(MontureVolumes.JEU, 24, 5, MontureRig.LANTERN_MAX, MontureVolumes.TOL,
						libres.toArray(new String[0]));
				int vues = 0;
				for (MontureVolumes.Rapport r : res) {
					if (!libres.contains(r.bone)) {
						continue;
					}
					vues++;
					System.out.println(p.getFileName() + " (" + MontureRig.LANTERN_MAX + "°) " + r.resume());
					assertFalse(r.traverse(), p.getFileName() + " " + r.bone + " : traverse en frémissant (" + r.resume() + ")");
				}
				assertEquals(libres.size(), vues);
			}));
		}
		assertFalse(tests.isEmpty());
		return tests.stream();
	}

	@Test
	void leJavaDonneCeQueTrouveLOutil() {
		for (String[] b : BANC) {
			JsonObject j = switch (b[0]) {
				case "libre" -> lanterne(false, false);
				case "poteau" -> lanterne(true, false);
				default -> lanterne(false, true);
			};
			List<MontureVolumes.Rapport> r = new MontureVolumes(j).balance();
			assertEquals(1, r.size(), b[0]);
			assertEquals(b[1], r.get(0).resume(), b[0]);
		}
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
