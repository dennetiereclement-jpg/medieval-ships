package fr.medievalships.core.monture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.caravan.CaravanMotion;

/**
 * 1.50.0 (équipe F) : le mouvement des montures ({@link MontureMotion}) sur un terrain simulé : vitesses de la fiche, recul,
 * virage, murs (rien ne traverse), marche de la fiche, pas de vol (la gravité ramène au sol, pas de saut infini), la
 * vapeur (pression qui monte : accélération progressive), le vent (vitesse selon l'angle, moteur d'appoint jamais sous
 * 2 b/s) et le terrain du traîneau.
 */
public class MontureMotionTest {
	/** Un sol plat à y = 64 et des blocs pleins posés dessus. */
	static final class Flat implements CaravanMotion.Terrain {
		final List<int[]> blocks = new ArrayList<>();

		Flat block(int x, int y, int z) {
			blocks.add(new int[] {x, y, z});
			return this;
		}

		Flat wall(int x1, int x2, int z, int height) {
			for (int x = x1; x <= x2; x++) {
				for (int y = 64; y < 64 + height; y++) {
					block(x, y, z);
				}
			}
			return this;
		}

		@Override
		public double ground(double x, double z, double yLow, double yHigh) {
			double best = Double.NaN;
			if (64 >= yLow && 64 <= yHigh) {
				best = 64;
			}
			int bx = (int) Math.floor(x), bz = (int) Math.floor(z);
			for (int[] b : blocks) {
				if (b[0] == bx && b[2] == bz) {
					double top = b[1] + 1;
					if (top >= yLow && top <= yHigh && (Double.isNaN(best) || top > best)) {
						best = top;
					}
				}
			}
			return best;
		}

		@Override
		public boolean solid(double minX, double minY, double minZ, double maxX, double maxY, double maxZ) {
			if (minY < 64 - 1e-9) {
				return true;
			}
			for (int[] b : blocks) {
				if (maxX > b[0] && minX < b[0] + 1 && maxY > b[1] && minY < b[1] + 1 && maxZ > b[2] && minZ < b[2] + 1) {
					return true;
				}
			}
			return false;
		}

		@Override
		public boolean deepWater(double x, double groundY, double z) {
			return false;
		}
	}

	static MontureMotion motion(MontureFiche f, MontureModelInfo info, MontureSettings s) {
		MontureFiche.Vitesse v = s.vitesse(f);
		MontureMotion m = new MontureMotion(MontureMotion.Params.of(f, v, info, null, null, s));
		m.place(0.5, 64, 0.5, 0f);
		return m;
	}

	static MontureFiche animal() throws IOException {
		return MontureFicheTest.essai("_essai_animal");
	}

	static MontureMotion.Input forward() {
		return new MontureMotion.Input(Double.NaN, 1, 0, true, false);
	}

	@Test
	void unAnimalAtteintSaVitesseDePointeSansLaDepasser() throws IOException {
		MontureFiche f = animal();
		MontureSettings s = new MontureSettings().sanitize();
		MontureMotion m = motion(f, MontureModelInfoTest.model(f), s);
		Flat t = new Flat();
		double max = 0;
		for (int i = 0; i < 200; i++) {
			m.tick(forward(), t);
			max = Math.max(max, m.speed);
		}
		assertEquals(f.vitesse().course() / 20.0, max, 1e-6, "10 b/s = 0,5 bloc par tick");
		// yaw 0 : vers +z (le sud)
		assertTrue(m.z > 60, "avancé de " + m.z);
		assertEquals(0.5, m.x, 1e-6);
		assertEquals(64, m.y, 1e-6);
		// le recul est borné par la fiche
		for (int i = 0; i < 200; i++) {
			m.tick(new MontureMotion.Input(Double.NaN, -1, 0, true, false), t);
		}
		assertEquals(-f.vitesse().recul() / 20.0, m.speed, 1e-6);
		// sans conducteur, elle s'arrête
		for (int i = 0; i < 100; i++) {
			m.tick(MontureMotion.Input.NONE, t);
		}
		assertEquals(0, m.speed, 1e-9);
	}

	@Test
	void leVirageSuitLaDirection() throws IOException {
		MontureFiche f = animal();
		MontureMotion m = motion(f, MontureModelInfoTest.model(f), new MontureSettings().sanitize());
		Flat t = new Flat();
		for (int i = 0; i < 20; i++) {
			m.tick(new MontureMotion.Input(Double.NaN, 1, 1, true, false), t);
		}
		// à droite : le lacet augmente (le jeu), au plus « virage » degrés par tick
		assertTrue(m.yaw > 20 && m.yaw <= 20 * f.vitesse().virage() + 1e-6, "lacet " + m.yaw);
	}

	@Test
	void unMurArreteLaMontureSansQuElleLeTraverse() throws IOException {
		MontureFiche f = animal();
		MontureMotion m = motion(f, MontureModelInfoTest.model(f), new MontureSettings().sanitize());
		Flat t = new Flat().wall(-5, 5, 8, 3);
		boolean blocked = false;
		for (int i = 0; i < 200; i++) {
			m.tick(forward(), t);
			blocked |= m.blocked;
			double[] box = m.params().boxes.get(0);
			// la tolérance des cellules (4 cm, comme les caravanes) : un contact, pas une traversée
			assertTrue(m.z + box[5] <= 8 + 0.05, "l'avant de la monture ne passe pas le mur : " + (m.z + box[5]));
		}
		assertTrue(blocked);
		assertTrue(m.speed < 0.05, "arrêtée contre le mur");
	}

	@Test
	void elleMonteSaMarcheMaisPasUnMur() throws IOException {
		MontureFiche f = animal();
		MontureModelInfo info = MontureModelInfoTest.model(f);
		MontureMotion m = motion(f, info, new MontureSettings().sanitize());
		// une marche d'un bloc sur toute la largeur à partir de z = 6
		Flat t = new Flat();
		for (int x = -4; x <= 4; x++) {
			for (int z = 6; z <= 40; z++) {
				t.block(x, 64, z);
			}
		}
		for (int i = 0; i < 60; i++) {
			m.tick(forward(), t);
		}
		assertTrue(m.z > 10 && m.z < 38, "a franchi la marche : z = " + m.z);
		assertEquals(65, m.y, 1e-6);
		// deux blocs : plus que pas_hauteur (1)
		MontureMotion m2 = motion(f, info, new MontureSettings().sanitize());
		Flat t2 = new Flat().wall(-4, 4, 6, 2);
		for (int x = -4; x <= 4; x++) {
			for (int z = 7; z <= 40; z++) {
				t2.block(x, 64, z).block(x, 65, z);
			}
		}
		for (int i = 0; i < 120; i++) {
			m2.tick(forward(), t2);
		}
		assertTrue(m2.z < 6, "arrêtée devant deux blocs : z = " + m2.z);
		assertEquals(64, m2.y, 1e-6);
	}

	@Test
	void pasDeVolLeSautRetombe() throws IOException {
		// un animal agile (bipède) saute un peu, retombe, et ne remonte pas en sautant sans cesse
		MontureFiche f = MontureFiche.parse("raptor", "{\"sorte\": \"animal\", \"allure\": \"bipede\", \"taille\": [1, 2], \"vitesse\": {\"course\": 11}}");
		MontureMotion m = motion(f, MontureModelInfo.fallback(f), new MontureSettings().sanitize());
		Flat t = new Flat();
		double maxY = 64;
		for (int i = 0; i < 400; i++) {
			m.tick(new MontureMotion.Input(Double.NaN, 1, 0, true, true), t);
			maxY = Math.max(maxY, m.y);
		}
		assertTrue(maxY > 64.3, "un petit saut : " + maxY);
		assertTrue(maxY < 66.5, "pas de vol : " + maxY);
		for (int i = 0; i < 60; i++) {
			m.tick(forward(), t);
		}
		assertEquals(64, m.y, 1e-6);
		assertTrue(m.onGround);
		// sans le réglage « sauter » : aucun saut
		MontureSettings s = new MontureSettings();
		s.sauter = false;
		MontureMotion m2 = motion(f, MontureModelInfo.fallback(f), s.sanitize());
		for (int i = 0; i < 100; i++) {
			m2.tick(new MontureMotion.Input(Double.NaN, 1, 0, true, true), t);
			assertEquals(64, m2.y, 1e-6);
		}
		// un animal lourd ne saute pas
		MontureFiche ours = MontureFiche.parse("ours", "{\"sorte\": \"animal\", \"allure\": \"lourd\"}");
		MontureMotion m3 = motion(ours, MontureModelInfo.fallback(ours), new MontureSettings().sanitize());
		for (int i = 0; i < 100; i++) {
			m3.tick(new MontureMotion.Input(Double.NaN, 1, 0, true, true), t);
			assertEquals(64, m3.y, 1e-6);
		}
	}

	@Test
	void elleTombeDUnRebordSansVoler() throws IOException {
		MontureFiche f = animal();
		MontureMotion m = motion(f, MontureModelInfoTest.model(f), new MontureSettings().sanitize());
		m.place(0.5, 66, 0.5, 0f); // en l'air au-dessus du sol plat
		Flat t = new Flat();
		for (int i = 0; i < 60; i++) {
			m.tick(MontureMotion.Input.NONE, t);
		}
		assertEquals(64, m.y, 1e-6);
	}

	@Test
	void laVapeurAccelereProgressivement() {
		String base = "{\"sorte\": \"autonome\", \"allure\": \"roues\", \"taille\": [1.6, 2], \"vitesse\": {\"pas\": 3, \"course\": 8, \"acceleration\": 3},"
				+ " \"propulsion\": \"%s\"}";
		MontureFiche vapeur = MontureFiche.parse("locomobile", String.format(base, "vapeur"));
		MontureFiche moteur = MontureFiche.parse("moto", String.format(base, "moteur"));
		MontureSettings s = new MontureSettings().sanitize();
		MontureMotion mv = motion(vapeur, MontureModelInfo.fallback(vapeur), s);
		MontureMotion mm = motion(moteur, MontureModelInfo.fallback(moteur), s);
		Flat t = new Flat();
		for (int i = 0; i < 40; i++) {
			mv.tick(forward(), t);
			mm.tick(forward(), t);
		}
		assertTrue(mv.speed < mm.speed * 0.8, "la vapeur part plus lentement : " + mv.speed + " contre " + mm.speed);
		assertTrue(mv.pressure > 0.2 && mv.pressure < 0.5, "la pression monte : " + mv.pressure);
		for (int i = 0; i < 400; i++) {
			mv.tick(forward(), t);
		}
		assertEquals(1.0, mv.pressure, 1e-9);
		assertEquals(8 / 20.0, mv.speed, 1e-6, "pression pleine : la vitesse de pointe");
		assertEquals(1.0, mv.engine(), 1e-9);
		// sans conducteur, la pression retombe
		for (int i = 0; i < 100; i++) {
			mv.tick(MontureMotion.Input.NONE, t);
		}
		assertTrue(mv.pressure < 1.0);
		// le moteur : le régime suit la vitesse
		assertTrue(mm.rpm > 0.9, "régime " + mm.rpm);
	}

	@Test
	void leVentDonneLaVitesseSelonLAngleEtLAppointNeLaisseJamaisBloque() {
		MontureFiche f = MontureFiche.parse("voile", "{\"sorte\": \"autonome\", \"allure\": \"roues\", \"taille\": [1.2, 2.6],"
				+ " \"vitesse\": {\"pas\": 2, \"course\": 9, \"acceleration\": 2}, \"propulsion\": \"vent\"}");
		MontureSettings s = new MontureSettings().sanitize();
		Flat t = new Flat();
		double[] speeds = new double[3];
		double[] efficiencies = {MontureWind.efficiency(0, 0), MontureWind.efficiency(0, 90), MontureWind.efficiency(0, 180)};
		for (int k = 0; k < 3; k++) {
			MontureMotion m = motion(f, MontureModelInfo.fallback(f), s);
			for (int i = 0; i < 400; i++) {
				m.sailTop = MontureWind.topSpeed(s.moteurAppoint, 2, 9, 1.0, efficiencies[k]) / 20.0;
				m.sailFill = efficiencies[k];
				m.tick(forward(), t);
			}
			speeds[k] = m.speed * 20.0;
		}
		// vent arrière, de travers, debout (la voile ne remonte pas au vent : l'appoint de 2 b/s)
		assertEquals(9.0, speeds[0], 1e-6);
		assertTrue(speeds[1] > 4 && speeds[1] < 9, "vent de travers " + speeds[1]);
		assertEquals(2.0, speeds[2], 1e-6);
		// sans vent du tout : l'appoint
		MontureMotion calme = motion(f, MontureModelInfo.fallback(f), s);
		for (int i = 0; i < 400; i++) {
			calme.sailTop = MontureWind.topSpeed(s.moteurAppoint, 2, 9, 0.0, 1.0) / 20.0;
			calme.tick(forward(), t);
		}
		assertEquals(2.0, calme.speed * 20, 1e-6);
	}

	@Test
	void leTraineauVaPlusVitesurLaNeige() {
		MontureFiche.Terrain tr = MontureFiche.Terrain.TRAINEAU;
		assertEquals(1.0, MontureMotion.sledFactor(tr, 5, 0, 0), 1e-9);
		assertEquals(1.0, MontureMotion.sledFactor(tr, 0, 5, 0), 1e-9);
		assertEquals(0.4, MontureMotion.sledFactor(tr, 0, 0, 5), 1e-9);
		assertEquals(0.7, MontureMotion.sledFactor(tr, 1, 0, 1), 1e-9);
		assertEquals(0.4, MontureMotion.sledFactor(tr, 0, 0, 0), 1e-9);
		assertEquals(1.0, MontureMotion.sledFactor(null, 0, 0, 3), 1e-9);
		// le facteur du terrain borne la vitesse de pointe
		MontureFiche f = MontureFiche.parse("traineau", "{\"sorte\": \"attele\", \"allure\": \"patins\", \"vitesse\": {\"course\": 9},"
				+ " \"attelage\": {\"animal\": \"loup\", \"nombre\": 2}}");
		MontureSettings s = new MontureSettings().sanitize();
		Flat t = new Flat();
		double[] top = new double[2];
		double[] factors = {1.0, 0.4};
		for (int k = 0; k < 2; k++) {
			MontureMotion m = motion(f, MontureModelInfo.fallback(f), s);
			for (int i = 0; i < 300; i++) {
				m.terrainFactor = factors[k];
				m.tick(forward(), t);
			}
			top[k] = m.speed * 20;
		}
		assertEquals(9.0, top[0], 1e-6);
		assertEquals(3.6, top[1], 1e-6);
	}

	@Test
	void unVehiculeAtteleTourneSurPlaceEtUnAutonomeNon() {
		MontureFiche a = MontureFiche.parse("charrette", "{\"sorte\": \"attele\", \"allure\": \"roues\", \"attelage\": {\"animal\": \"cheval\", \"nombre\": 1}}");
		MontureFiche b = MontureFiche.parse("loco", "{\"sorte\": \"autonome\", \"allure\": \"roues\", \"propulsion\": \"moteur\"}");
		MontureSettings s = new MontureSettings().sanitize();
		Flat t = new Flat();
		MontureMotion ma = motion(a, MontureModelInfo.fallback(a), s), mb = motion(b, MontureModelInfo.fallback(b), s);
		for (int i = 0; i < 10; i++) {
			ma.tick(new MontureMotion.Input(Double.NaN, 0, 1, true, false), t);
			mb.tick(new MontureMotion.Input(Double.NaN, 0, 1, true, false), t);
		}
		assertTrue(ma.yaw > 5, "l'attelage pivote à l'arrêt : " + ma.yaw);
		assertEquals(0, mb.yaw, 1e-6);
		assertFalse(mb.blocked);
	}

	@Test
	void lesReglagesDeVitesse() {
		MontureFiche f = MontureFiche.parse("cheval_mecanique", "{\"sorte\": \"animal\", \"vitesse\": {\"pas\": 4, \"course\": 9}}");
		MontureSettings s = new MontureSettings();
		s.vitesseGlobale = 1.5;
		s.vitesses.put("cheval_mecanique", new java.util.LinkedHashMap<>(java.util.Map.of("course", 10.0)));
		s.sanitize();
		MontureFiche.Vitesse v = s.vitesse(f);
		assertEquals(12.0, v.course(), 1e-9, "10 × 1,5 plafonné à 12");
		assertEquals(6.0, v.pas(), 1e-9);
		MontureSettings low = new MontureSettings();
		low.vitesseMax = 5;
		low.sanitize();
		assertEquals(5.0, low.vitesse(f).course(), 1e-9);
		MontureSettings bad = new MontureSettings();
		bad.vitesseGlobale = 50;
		bad.particulesParSeconde = 1000;
		bad.modeConduite = "n'importe";
		bad.sanitize();
		assertTrue(bad.vitesseGlobale <= 2.0);
		assertTrue(bad.particulesParSeconde <= 80);
		assertEquals("caravanes", bad.modeConduite);
	}
}
