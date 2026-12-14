package fr.medievalships.core.monture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Stream;

import org.junit.jupiter.api.Test;

/**
 * 1.50.0 (équipe F) : la lecture des fiches des montures ({@link MontureFiche}, contrat §1.4) : les fiches d'essai, les
 * valeurs par défaut, les bornes (12 b/s, 5 places, 4 animaux), les erreurs qui écartent une fiche et celles qui ne font
 * qu'une remarque ; et toutes les fiches livrées dans le jar se lisent.
 */
public class MontureFicheTest {
	static final Path ESSAI = Path.of("src/gametest/resources/data/medievalships/montures");
	static final Path MAIN = Path.of("src/main/resources/data/medievalships/montures");

	static String read(Path p) throws IOException {
		return Files.readString(p, StandardCharsets.UTF_8);
	}

	static MontureFiche essai(String id) throws IOException {
		return MontureFiche.parse(id, read(ESSAI.resolve(id + ".json")));
	}

	@Test
	void lesFichesDEssaiSeLisentSansRemarque() throws IOException {
		MontureFiche a = essai("_essai_animal");
		assertEquals(MontureFiche.Sorte.ANIMAL, a.sorte());
		assertEquals(MontureFiche.Allure.QUADRUPEDE, a.allure());
		assertEquals(10.0, a.vitesse().course(), 1e-9);
		assertEquals(4.0, a.vitesse().pas(), 1e-9);
		assertEquals(1, a.places());
		assertEquals("minecraft:entity.horse.step", a.son("pas"));
		assertEquals("vapeur", a.fumee());
		assertEquals("medievalships", a.modeleNamespace());
		assertEquals("models/entity/montures/_essai_animal.bbmodel", a.modelePath());
		assertTrue(a.remarques().isEmpty(), a.remarques().toString());

		MontureFiche s = essai("_essai_attele");
		assertEquals(MontureFiche.Sorte.ATTELE, s.sorte());
		assertEquals(MontureFiche.Allure.PATINS, s.allure());
		assertEquals("_essai_animal", s.attelage().animal());
		assertEquals(2, s.animaux());
		assertEquals(2, s.attelage().positions().size());
		assertEquals(-3.2, s.attelage().positions().get(0)[2], 1e-9);
		assertNotNull(s.terrain());
		assertEquals(0.4, s.terrain().ailleurs(), 1e-9);
		assertTrue(s.remarques().isEmpty(), s.remarques().toString());

		MontureFiche v = essai("_essai_autonome");
		assertEquals(MontureFiche.Sorte.AUTONOME, v.sorte());
		assertEquals(MontureFiche.Propulsion.VENT, v.propulsion());
		assertEquals(2, v.places());
		assertNull(v.terrain());
		assertTrue(v.remarques().isEmpty(), v.remarques().toString());
	}

	@Test
	void lExempleDuContratSeLit() {
		String json = "{\"id\": \"loup_vapeur\", \"sorte\": \"animal\", \"modele\": \"medievalships:montures/loup_vapeur\", \"taille\": [1.2, 1.5],"
				+ " \"echelle\": 1.0, \"allure\": \"quadrupede\", \"vitesse\": {\"pas\": 4.0, \"course\": 10.0, \"acceleration\": 3.0, \"virage\": 7.0,"
				+ " \"recul\": 2.0}, \"pas_hauteur\": 1.0, \"places\": 1, \"camera\": {\"distance\": 6.0, \"hauteur\": 2.2},"
				+ " \"sons\": {\"pas\": \"minecraft:entity.wolf.step\", \"cri\": \"minecraft:entity.wolf.ambient\", \"souffle\": \"minecraft:entity.wolf.pant\"},"
				+ " \"fumee\": \"vapeur\"}";
		MontureFiche f = MontureFiche.parse("loup_vapeur", json);
		assertEquals("loup_vapeur", f.id());
		assertEquals(7.0, f.vitesse().virage(), 1e-9);
		assertEquals(6.0, f.camera().distance(), 1e-9);
		assertEquals(2.2, f.camera().hauteur(), 1e-9);
		assertTrue(f.remarques().isEmpty(), f.remarques().toString());
	}

	@Test
	void lesBornesDuContrat() {
		MontureFiche f = MontureFiche.parse("rapide", "{\"sorte\": \"autonome\", \"allure\": \"roues\", \"propulsion\": \"moteur\", \"taille\": [1, 1.5],"
				+ " \"vitesse\": {\"pas\": 30, \"course\": 40, \"recul\": 20}, \"places\": 9}");
		assertEquals(MontureFiche.VITESSE_MAX, f.vitesse().course(), 1e-9);
		assertTrue(f.vitesse().pas() <= f.vitesse().course());
		assertTrue(f.vitesse().recul() <= 6.0);
		assertEquals(MontureFiche.PLACES_MAX, f.places());
		assertFalse(f.remarques().isEmpty());
		MontureFiche t = MontureFiche.parse("train", "{\"sorte\": \"attele\", \"allure\": \"roues\", \"attelage\": {\"animal\": \"x\", \"nombre\": 9}}");
		assertEquals(MontureFiche.ATTELAGE_MAX, t.animaux());
	}

	@Test
	void lesValeursParDefaut() {
		MontureFiche f = MontureFiche.parse("nu", "{\"sorte\": \"animal\"}");
		assertEquals(MontureFiche.Allure.QUADRUPEDE, f.allure());
		assertEquals(8.0, f.vitesse().course(), 1e-9);
		assertEquals(4.0, f.vitesse().pas(), 1e-9);
		assertEquals(1, f.places());
		assertEquals("medievalships:montures/nu", f.modele());
		assertEquals(1.0, f.pasHauteur(), 1e-9);
		assertNull(f.attelage());
		assertEquals(MontureFiche.Propulsion.AUCUNE, f.propulsion());
		// un traîneau sans terrain prend celui du contrat : vitesse pleine sur neige et glace, 0,4 ailleurs
		MontureFiche s = MontureFiche.parse("traineau", "{\"sorte\": \"attele\", \"allure\": \"patins\", \"attelage\": {\"animal\": \"loup\", \"nombre\": 2}}");
		assertEquals(MontureFiche.Terrain.TRAINEAU, s.terrain());
		// un son sans espace de noms est du jeu de base
		MontureFiche b = MontureFiche.parse("b", "{\"sorte\": \"animal\", \"sons\": {\"pas\": \"entity.horse.step\"}}");
		assertEquals("minecraft:entity.horse.step", b.son("pas"));
	}

	@Test
	void lesErreursQuiEcartentUneFiche() {
		assertThrows(IllegalArgumentException.class, () -> MontureFiche.parse("x", "{pas du json"));
		assertThrows(IllegalArgumentException.class, () -> MontureFiche.parse("x", "[1, 2]"));
		assertThrows(IllegalArgumentException.class, () -> MontureFiche.parse("x", "{\"sorte\": \"dragon\"}"));
		assertThrows(IllegalArgumentException.class, () -> MontureFiche.parse("X Y", "{\"sorte\": \"animal\"}"));
	}

	@Test
	void lesIncoherencesNeFontQueDesRemarques() {
		// une allure de véhicule pour un animal, une propulsion pour un animal, un id différent du fichier
		MontureFiche f = MontureFiche.parse("cheval", "{\"id\": \"autre\", \"sorte\": \"animal\", \"allure\": \"roues\", \"propulsion\": \"vapeur\"}");
		assertEquals("cheval", f.id());
		assertEquals(MontureFiche.Allure.QUADRUPEDE, f.allure());
		assertEquals(MontureFiche.Propulsion.AUCUNE, f.propulsion());
		assertTrue(f.remarques().size() >= 3, f.remarques().toString());
	}

	/**
	 * 1.54.10 (R16) : la voile, carrée ou aurique : aurique par défaut (la loi d'avant), lue seulement pour un véhicule poussé
	 * par le vent ; le chariot à voile livré a une voile carrée.
	 */
	@Test
	void laVoileCarreeOuAurique() throws IOException {
		String base = "{\"sorte\": \"autonome\", \"allure\": \"roues\", \"propulsion\": \"vent\", \"taille\": [1, 1.5], \"vitesse\": {}";
		MontureFiche f = MontureFiche.parse("v", base + "}");
		assertEquals(MontureFiche.Voile.AURIQUE, f.voile());
		assertEquals(MontureFiche.Voile.CARREE, MontureFiche.parse("v", base + ", \"voile\": \"carree\"}").voile());
		assertEquals(MontureFiche.Voile.CARREE, MontureFiche.parse("v", base + ", \"voile\": \"Carrée\"}").voile());
		assertEquals(MontureFiche.Voile.AURIQUE, MontureFiche.parse("v", base + ", \"voile\": \"aurique\"}").voile());
		MontureFiche bad = MontureFiche.parse("v", base + ", \"voile\": \"latine\"}");
		assertEquals(MontureFiche.Voile.AURIQUE, bad.voile());
		assertTrue(bad.remarques().stream().anyMatch(r -> r.contains("voile")), bad.remarques().toString());
		MontureFiche moteur = MontureFiche.parse("m", "{\"sorte\": \"autonome\", \"propulsion\": \"moteur\", \"voile\": \"carree\"}");
		assertEquals(MontureFiche.Voile.AURIQUE, moteur.voile());
		assertTrue(moteur.remarques().stream().anyMatch(r -> r.contains("voile ignorée")), moteur.remarques().toString());
		assertEquals(MontureFiche.Voile.CARREE, MontureFiche.parse("chariot_voile", read(MAIN.resolve("chariot_voile.json"))).voile());
	}

	/** Toutes les fiches livrées (les 20 du contrat à l'intégration) se lisent et respectent le contrat. */
	@Test
	void toutesLesFichesLivreesSeLisent() throws IOException {
		List<Path> files = new ArrayList<>();
		for (Path dir : new Path[] {MAIN, ESSAI}) {
			if (Files.isDirectory(dir)) {
				try (Stream<Path> s = Files.list(dir)) {
					s.filter(p -> p.toString().endsWith(".json")).forEach(files::add);
				}
			}
		}
		assertTrue(files.size() >= 3);
		for (Path p : files) {
			String id = p.getFileName().toString().replace(".json", "");
			MontureFiche f = MontureFiche.parse(id, read(p));
			assertTrue(f.vitesse().course() <= MontureFiche.VITESSE_MAX, id);
			assertTrue(f.places() >= 1 && f.places() <= MontureFiche.PLACES_MAX, id);
			if (f.sorte() == MontureFiche.Sorte.ATTELE) {
				assertNotNull(f.attelage(), id + " : un véhicule attelé a son attelage");
			}
		}
	}
}
