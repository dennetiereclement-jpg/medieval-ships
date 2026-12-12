package fr.medievalships.core.monture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.file.Path;
import java.util.List;

import org.junit.jupiter.api.Test;

/**
 * 1.50.0 (équipe F) : ce que le jeu lit des modèles des montures ({@link MontureModelInfo}) : les os obligatoires du contrat
 * (§1.3) dans les modèles d'essai, leurs repères (places, attelage, fumée), le rayon des roues ; et le modèle de secours
 * ({@link MontureFallbackModel}) a tous les os obligatoires pour chaque sorte et chaque allure.
 */
public class MontureModelInfoTest {
	static final Path MODELS = Path.of("src/gametest/resources/assets/medievalships/models/entity/montures");

	static MontureModelInfo model(MontureFiche f) throws IOException {
		MontureModelInfo i = MontureModelInfo.parse(MontureFicheTest.read(MODELS.resolve(f.id() + ".bbmodel")), f.echelle());
		assertNotNull(i, f.id());
		return i;
	}

	@Test
	void lesModelesDEssaiOntTousLesOsObligatoires() throws IOException {
		for (String id : new String[] {"_essai_animal", "_essai_attele", "_essai_autonome"}) {
			MontureFiche f = MontureFicheTest.essai(id);
			MontureModelInfo i = model(f);
			assertTrue(i.missing(f).isEmpty(), id + " : " + i.missing(f));
			assertTrue(i.has("root") && i.has("body") && i.has("seat_0"), id);
			assertTrue(i.seatCount() >= f.places(), id + " : une place marquée par place de la fiche");
			assertTrue(i.cubes() > 10, id);
		}
	}

	@Test
	void lesRepereDesModelesDEssai() throws IOException {
		MontureFiche a = MontureFicheTest.essai("_essai_animal");
		MontureModelInfo ai = model(a);
		assertTrue(ai.has("neck") && ai.has("head") && ai.has("leg_fl_low") && ai.has("tail_3"));
		assertTrue(ai.has("hitch_0"));
		assertEquals(1, ai.smokes().size());
		double[] seat = ai.seat(0);
		assertTrue(seat[1] > 1.0 && seat[1] < a.hauteur(), "la selle au-dessus des pattes, sous le haut de la boîte");

		MontureFiche s = MontureFicheTest.essai("_essai_attele");
		MontureModelInfo si = model(s);
		assertEquals(2, si.hitches().size());
		// le repère hitch_0 (Blockbench -12, 0, -51,2 px) : à gauche (+x) et devant (+z) dans le repère du jeu
		double[] h0 = si.hitches().get(0);
		assertEquals(0.75, h0[0], 1e-6);
		assertEquals(3.2, h0[2], 1e-6);
		// les positions de la fiche donnent les mêmes places
		List<double[]> pos = MontureMotion.animalPositions(s, si);
		assertEquals(2, pos.size());
		assertEquals(h0[0], pos.get(0)[0], 1e-6);
		assertEquals(h0[2], pos.get(0)[2], 1e-6);

		MontureFiche v = MontureFicheTest.essai("_essai_autonome");
		MontureModelInfo vi = model(v);
		assertTrue(vi.hasPrefix("wheel_"));
		for (String w : vi.wheelRadii().keySet()) {
			double r = vi.wheelRadius(w, -1);
			assertTrue(r > 0.1 && r < 1.0, w + " " + r);
		}
		assertTrue(vi.has("mast") && vi.has("boom") && vi.has("sail"));
	}

	@Test
	void unModeleIllisibleDonneNull() {
		assertNull(MontureModelInfo.parse("{pas un modèle", 1.0));
	}

	/** Le modèle de secours a les os obligatoires de chaque sorte et allure du contrat (les 20 fiches tomberaient dessus). */
	@Test
	void leModeleDeSecoursEstComplet() {
		String[][] cas = {
				{"animal", "quadrupede", ""}, {"animal", "bipede", ""}, {"animal", "lourd", ""}, {"animal", "rampant", ""},
				{"attele", "roues", ""}, {"attele", "patins", ""}, {"autonome", "roues", "vapeur"}, {"autonome", "roues", "moteur"},
				{"autonome", "roues", "vent"}};
		for (String[] c : cas) {
			String json = "{\"sorte\": \"" + c[0] + "\", \"allure\": \"" + c[1] + "\", \"taille\": [1.4, 1.8], \"places\": 2"
					+ (c[2].isEmpty() ? "" : ", \"propulsion\": \"" + c[2] + "\"")
					+ (c[0].equals("attele") ? ", \"attelage\": {\"animal\": \"a\", \"nombre\": 2}" : "") + "}";
			MontureFiche f = MontureFiche.parse("secours", json);
			MontureModelInfo i = MontureModelInfo.fallback(f);
			assertTrue(i.missing(f).isEmpty(), String.join("/", c) + " : " + i.missing(f));
			assertTrue(i.seatCount() >= f.places(), String.join("/", c));
			assertTrue(i.cubes() > 3, String.join("/", c));
			double[] b = i.bounds();
			assertTrue(b[4] <= f.hauteur() * 1.6 + 0.01, String.join("/", c) + " : pas plus haut que la boîte (le mât excepté)");
			if (f.animaux() > 0) {
				assertEquals(f.animaux(), i.hitches().size());
			}
		}
		// la moto : deux roues et un guidon
		MontureFiche moto = MontureFiche.parse("moto", "{\"sorte\": \"autonome\", \"allure\": \"roues\", \"propulsion\": \"moteur\", \"places\": 1}");
		MontureModelInfo mi = MontureModelInfo.fallback(moto);
		assertTrue(mi.has("wheel_f") && mi.has("wheel_b") && mi.has("handlebar") && mi.has("fork"));
		// l'échelle s'applique au secours comme à un vrai modèle
		MontureFiche big = MontureFiche.parse("grand", "{\"sorte\": \"animal\", \"taille\": [2, 3], \"echelle\": 2.0}");
		MontureModelInfo bi = MontureModelInfo.fallback(big);
		assertTrue(bi.bounds()[4] > 2.0 && bi.bounds()[4] < 3.3, "hauteur " + bi.bounds()[4]);
	}
}
