package fr.medievalships.core.monture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanRouteAssist;

/**
 * 1.54.8 (R13) : la fuite d'un animal effrayé sans cavalier ({@link MontureFuite}, {@link MontureCompagnon#fuir}), en Java
 * pur, avec le vrai mouvement des montures : elle détale à l'opposé de la menace, par le sol, s'arrête à la borne (distance,
 * durée, portée du sifflet), jamais dans l'eau profonde ni par un à-pic, se calme, puis revient vers son maître ou attend ;
 * le sifflet et la caresse la calment ; le lien raccourcit la fuite ; une attelée et une autonome ne fuient jamais.
 */
public class MontureFuiteTest {
	/** Un sol plat à 64 ; au-delà de {@code x < bord} : de l'eau profonde (fond à 61) ou un à-pic (sol à 56). */
	static final class Rive implements CaravanMotion.Terrain {
		final double bord;
		final boolean eau;

		Rive(double bord, boolean eau) {
			this.bord = bord;
			this.eau = eau;
		}

		boolean dehors(double x) {
			return x < bord;
		}

		double sol(double x) {
			return dehors(x) ? (eau ? 61 : 56) : 64;
		}

		@Override
		public double ground(double x, double z, double yLow, double yHigh) {
			double g = sol(x);
			return g >= yLow && g <= yHigh ? g : Double.NaN;
		}

		@Override
		public boolean solid(double minX, double minY, double minZ, double maxX, double maxY, double maxZ) {
			return minY < Math.max(sol(minX), sol(maxX - 1e-9)) - 1e-9;
		}

		@Override
		public boolean deepWater(double x, double groundY, double z) {
			return eau && dehors(x);
		}
	}

	/** Ce qu'une fuite a fait : ticks au galop, à se calmer, la plus grande distance de son départ, pourquoi elle s'est arrêtée, où. */
	record Trace(int fuit, int calme, double loin, MontureFuite.Fin fin, double[] arret, double[] fin2, double minX, double minY, MontureFuite.Bornes bornes,
			double away) {
	}

	static double[] front(MontureMotion m) {
		return MontureZeldaTest.front(m);
	}

	/** Une fuite jouée jusqu'au bout (ou {@code max} ticks), le maître à (px, pz) s'il est là. */
	static Trace fuir(MontureCompagnon c, MontureMotion m, CaravanMotion.Terrain t, MontureFiche f, MontureSettings s, boolean master, double px, double pz,
			double range, CaravanRouteAssist.Probe probe, int max) {
		MontureFiche.Vitesse v = s.vitesse(f);
		MontureFuite fu = c.fuite();
		assertNotNull(fu);
		double[] o = fu.origin();
		int fuit = 0, calme = 0;
		double loin = 0, minX = Double.MAX_VALUE, minY = Double.MAX_VALUE;
		double[] arret = null;
		MontureFuite.Fin fin = MontureFuite.Fin.EN_COURS;
		for (int i = 1; i <= max && c.enFuite(); i++) {
			double[] n = front(m);
			MontureCompagnon.Pas p = c.fuiteTick(n[0], n[1], m.y, m.yaw, master, px, pz, range, MontureCompagnon.galop(v, 1), v.pas() / 20.0, m.speed, m.brake(),
					m.blocked, probe, i);
			if (p.going()) {
				fuit++;
			} else if (p.status() == MontureCompagnon.Status.WAITING) {
				calme++;
			}
			if (fu.phase() != MontureFuite.Phase.FUIT && arret == null) {
				arret = n;
				fin = fu.fin();
			}
			m.tick(p.going() ? new MontureMotion.Input(p.target(), 0, p.steer(), true, false) : new MontureMotion.Input(0, 0, 0, true, false), t);
			double[] a = front(m);
			loin = Math.max(loin, Math.hypot(a[0] - o[0], a[1] - o[1]));
			minX = Math.min(minX, Math.min(m.x, a[0]));
			minY = Math.min(minY, m.y);
		}
		return new Trace(fuit, calme, loin, fin, arret, front(m), minX, minY, fu.bornes(), fu.away());
	}

	static double angle(double[] from, double[] to, double yaw) {
		return Math.abs(ShipPose.wrapDegrees(ShipPose.yawOf(to[0] - from[0], to[1] - from[1]) - yaw));
	}

	@Test
	void elleFuitALOpposeDeLaMenaceSArretePuisAttend() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = MontureZeldaTest.fiche("cheval_mecanique");
		MontureMotion m = MontureZeldaTest.motion(f, s);
		MontureMotionTest.Flat t = new MontureMotionTest.Flat();
		MontureCompagnon c = new MontureCompagnon();
		double[] n0 = front(m);
		MontureFuite.Bornes b = MontureFuite.Bornes.of(s, f, 0);
		assertEquals(MontureFuite.DISTANCE, b.distance(), 1e-9);
		assertEquals(100, b.ticks());
		assertEquals(60, b.calme());
		// un coup venu de sa gauche (+x : elle regarde vers +z) : elle se cabre, puis détale vers -x
		assertTrue(c.coup(0, true, 90));
		assertEquals(MontureSignal.PEUR, c.signal());
		assertFalse(c.coup(1, true, 90), "un sursaut à la fois");
		assertTrue(c.fuir(n0[0], n0[1], m.yaw, n0[0] + 4, n0[1], b));
		assertTrue(c.enFuite() && c.fuyante());
		assertEquals(1, c.fuites);
		assertEquals(90, ShipPose.wrapDegrees(c.fuite().away()), 1e-9, "à l'opposé : vers -x (lacet 90)");
		Trace r = fuir(c, m, t, f, s, false, 0, 0, s.siffletPortee, CaravanRouteAssist.probe(t), 400);
		double[] e = r.fin2();
		assertFalse(c.enFuite(), "calmée");
		assertTrue(e[0] < n0[0] - 7, "à l'opposé de la menace (vers -x) : " + n0[0] + " -> " + e[0]);
		assertTrue(angle(n0, e, r.away()) < 30, "dans l'axe de la fuite : " + angle(n0, e, r.away()) + "°");
		assertEquals(MontureFuite.Fin.LOIN, r.fin());
		assertTrue(r.loin() <= b.distance() + 1.5, "bornée : " + r.loin() + " blocs (borne " + b.distance() + ")");
		assertTrue(r.loin() >= b.distance() - 2.5, "jusqu'à la borne : " + r.loin());
		assertTrue(r.calme() >= b.calme() - 1, "elle se calme " + r.calme() + " ticks");
		assertTrue(Math.abs(m.speed) < 1e-3, "arrêtée : " + m.speed);
		assertFalse(c.appelee() || c.suit(), "sans maître, elle attend où elle est");
		assertEquals(0, c.retours);
		assertEquals(MontureSignal.ARRET, c.signal(), "en s'arrêtant, elle s'ébroue");
	}

	@Test
	void ensuiteElleRevientVersSonMaitre() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = MontureZeldaTest.fiche("loup_vapeur");
		MontureMotion m = MontureZeldaTest.motion(f, s);
		MontureMotionTest.Flat t = new MontureMotionTest.Flat();
		CaravanRouteAssist.Probe probe = CaravanRouteAssist.probe(t);
		MontureCompagnon c = new MontureCompagnon();
		// son maître, derrière elle, la frappe : elle détale droit devant (vers +z), puis revient vers lui
		double px = 0.5, pz = -3;
		double[] n0 = front(m);
		assertTrue(c.coup(0, true, 180));
		assertTrue(c.fuir(n0[0], n0[1], m.yaw, px, pz, MontureFuite.Bornes.of(s, f, 0)));
		Trace r = fuir(c, m, t, f, s, true, px, pz, s.siffletPortee, probe, 400);
		double away = Math.hypot(r.arret()[0] - px, r.arret()[1] - pz);
		assertTrue(r.arret()[1] > n0[1] + 6, "elle a détalé loin de lui : " + r.arret()[1]);
		assertTrue(c.appelee() && c.retour(), "calmée, elle revient (un appel discret)");
		assertEquals(1, c.retours);
		assertEquals(MontureSignal.APPEL, c.signal(), "elle le cherche du regard");
		MontureFiche.Vitesse v = s.vitesse(f);
		MontureCompagnon.Pas p = null;
		for (int i = 0; i < 800 && c.appelee(); i++) {
			double[] n = front(m);
			p = c.appelTick(n[0], n[1], m.y, m.yaw, px, pz, MontureCompagnon.trot(v, 0, 1), MontureCompagnon.galop(v, 1), v.pas() / 20.0, m.blocked,
					s.siffletPortee, probe, 1000 + i);
			if (p.going()) {
				m.tick(new MontureMotion.Input(p.target(), 0, p.steer(), true, false), t);
			}
		}
		assertNotNull(p);
		assertEquals(MontureCompagnon.Status.ARRIVED, p.status());
		double[] e = front(m);
		double back = Math.hypot(e[0] - px, e[1] - pz);
		assertTrue(back < 7 && back < away - 3, "revenue près de son maître : " + away + " -> " + back + " blocs");
		assertFalse(c.retour(), "le retour est fini");
	}

	@Test
	void elleNeFuitPasHorsDePorteeDuSifflet() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = MontureZeldaTest.fiche("cheval_mecanique");
		MontureMotion m = MontureZeldaTest.motion(f, s);
		MontureMotionTest.Flat t = new MontureMotionTest.Flat();
		MontureCompagnon c = new MontureCompagnon();
		double[] n0 = front(m);
		// son maître à 8 blocs derrière elle, un sifflet de 20 blocs : elle ne s'en éloigne pas au-delà de 12 (20 - 8)
		double px = n0[0], pz = n0[1] - 8, range = 20;
		MontureSettings loin = new MontureSettings();
		loin.fuiteDistance = 32;
		loin.fuiteSecondes = 20;
		loin.sanitize();
		assertTrue(c.fuir(n0[0], n0[1], m.yaw, n0[0], n0[1] - 2, MontureFuite.Bornes.of(loin, f, 0)));
		Trace r = fuir(c, m, t, f, loin, true, px, pz, range, CaravanRouteAssist.probe(t), 600);
		assertEquals(MontureFuite.Fin.SIFFLET, r.fin());
		double d = Math.hypot(r.fin2()[0] - px, r.fin2()[1] - pz);
		assertTrue(d <= range - MontureFuite.MARGE_SIFFLET + 1.5 && d >= range - MontureFuite.MARGE_SIFFLET - 3, "arrêtée à " + d + " blocs de son maître");
		assertTrue(d < range, "à portée du sifflet");
	}

	@Test
	void uneFuiteLenteSArreteAuBoutDeSaDuree() throws IOException {
		MontureSettings s = new MontureSettings();
		s.fuiteDistance = 32;
		s.fuiteSecondes = 3;
		s.sanitize();
		MontureFiche f = MontureZeldaTest.fiche("tortue_mecanique");
		MontureMotion m = MontureZeldaTest.motion(f, s);
		MontureMotionTest.Flat t = new MontureMotionTest.Flat();
		MontureCompagnon c = new MontureCompagnon();
		double[] n0 = front(m);
		assertTrue(c.fuir(n0[0], n0[1], m.yaw, n0[0], n0[1] - 3, MontureFuite.Bornes.of(s, f, 0)));
		Trace r = fuir(c, m, t, f, s, false, 0, 0, s.siffletPortee, CaravanRouteAssist.probe(t), 600);
		assertEquals(MontureFuite.Fin.LONGTEMPS, r.fin());
		assertEquals(60, r.fuit(), "trois secondes au galop");
		assertTrue(r.loin() > 2 && r.loin() < 32, "elle a fait " + r.loin() + " blocs");
	}

	@Test
	void jamaisDansLEauProfondeNiParUnAPic() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = MontureZeldaTest.fiche("cheval_mecanique");
		for (boolean eau : new boolean[] {true, false}) {
			// la menace sur sa gauche (+x) ; à trois blocs sur sa droite (-x), l'eau profonde ou un à-pic de huit blocs
			MontureMotion m = MontureZeldaTest.motion(f, s);
			double[] n0 = front(m);
			Rive t = new Rive(n0[0] - 3, eau);
			MontureCompagnon c = new MontureCompagnon();
			assertTrue(c.fuir(n0[0], n0[1], m.yaw, n0[0] + 4, n0[1], MontureFuite.Bornes.of(s, f, 0)));
			Trace r = fuir(c, m, t, f, s, false, 0, 0, s.siffletPortee, CaravanRouteAssist.probe(t), 400);
			String w = eau ? "l'eau profonde" : "l'à-pic";
			assertTrue(r.minX() >= t.bord - 0.05, "jamais dans " + w + " : x min " + r.minX() + " (bord " + t.bord + ")");
			assertEquals(64, r.minY(), 1e-9, "jamais tombée");
			assertTrue(r.loin() >= 4, "elle a fui le long de " + w + " : " + r.loin() + " blocs");
			// droit dessus : l'eau ou le vide arrête chaque rayon, elle ne va pas plus loin que le bord
			MontureMotion m2 = MontureZeldaTest.motion(f, s);
			m2.place(0.5, 64, 0.5, 90f); // tournée vers -x
			double[] n2 = front(m2);
			Rive t2 = new Rive(n2[0] - 1.5, eau);
			MontureCompagnon c2 = new MontureCompagnon();
			assertTrue(c2.fuir(n2[0], n2[1], m2.yaw, n2[0] + 3, n2[1], MontureFuite.Bornes.of(s, f, 0)));
			Trace r2 = fuir(c2, m2, t2, f, s, false, 0, 0, s.siffletPortee, CaravanRouteAssist.probe(t2), 400);
			assertTrue(r2.minX() >= t2.bord - 0.05, w + " devant elle : x min " + r2.minX() + " (bord " + t2.bord + ")");
			assertEquals(64, r2.minY(), 1e-9);
		}
	}

	@Test
	void sansAucunCheminElleResteAcculee() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = MontureZeldaTest.fiche("cheval_mecanique");
		MontureMotion m = MontureZeldaTest.motion(f, s);
		// enfermée de murs serrés : aucun rayon dégagé
		MontureMotionTest.Flat t = new MontureMotionTest.Flat().wall(-3, 3, 4, 3).wall(-3, 3, -3, 3);
		for (int z = -3; z <= 4; z++) {
			for (int y = 64; y < 67; y++) {
				t.block(-2, y, z).block(2, y, z);
			}
		}
		MontureCompagnon c = new MontureCompagnon();
		double[] n0 = front(m);
		assertTrue(c.fuir(n0[0], n0[1], m.yaw, n0[0] + 1, n0[1] - 2, MontureFuite.Bornes.of(s, f, 0)));
		Trace r = fuir(c, m, t, f, s, false, 0, 0, s.siffletPortee, CaravanRouteAssist.probe(t), 200);
		assertEquals(MontureFuite.Fin.ACCULEE, r.fin());
		assertTrue(r.loin() < 1, "elle n'a pas bougé : " + r.loin());
	}

	@Test
	void leSiffletOuUneCaresseLaCalment() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = MontureZeldaTest.fiche("cheval_mecanique");
		MontureFuite.Bornes b = MontureFuite.Bornes.of(s, f, 0);
		// une caresse : la fuite cesse, elle reste là (son maître est à côté d'elle)
		MontureCompagnon c = new MontureCompagnon();
		assertTrue(c.fuir(0, 0, 0, 0, -3, b));
		assertEquals(MontureCompagnon.Caresse.CALME, c.caresser(10, s.caresseSecondes, Double.NaN));
		assertFalse(c.enFuite());
		assertFalse(c.appelee() || c.suit());
		assertEquals(1, c.apaisees);
		assertEquals(MontureSignal.CALME, c.signal());
		// le sifflet : la fuite cesse, elle vient tout de suite (un vrai appel, pas un retour discret)
		MontureCompagnon w = new MontureCompagnon();
		assertTrue(w.fuir(0, 0, 0, 0, -3, b));
		w.appeler(10, 0);
		assertFalse(w.enFuite());
		assertTrue(w.appelee() && !w.retour());
		assertEquals(1, w.apaisees);
		// deux coups : elle suit
		MontureCompagnon g = new MontureCompagnon();
		assertTrue(g.fuir(0, 0, 0, 0, -3, b));
		g.suivre(10, 0);
		assertFalse(g.enFuite());
		assertTrue(g.suit());
		// un conducteur monte, elle est renvoyée : tout est oublié
		MontureCompagnon o = new MontureCompagnon();
		assertTrue(o.fuir(0, 0, 0, 0, -3, b));
		o.oublier();
		assertFalse(o.enFuite());
		assertNull(o.fuite());
	}

	@Test
	void unAppelOuUnSuiviEnCoursEstReprisApresLaFuite() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = MontureZeldaTest.fiche("cheval_mecanique");
		MontureFuite.Bornes b = new MontureFuite.Bornes(4, 40, 0);
		for (int k = 0; k < 2; k++) {
			MontureMotion m = MontureZeldaTest.motion(f, s);
			MontureMotionTest.Flat t = new MontureMotionTest.Flat();
			MontureCompagnon c = new MontureCompagnon();
			if (k == 0) {
				c.suivre(0, 0);
			} else {
				c.appeler(0, 0);
			}
			double[] n0 = front(m);
			assertTrue(c.fuir(n0[0], n0[1], m.yaw, n0[0], n0[1] - 2, b));
			assertFalse(c.suit() || c.appelee(), "suspendu pendant la fuite");
			fuir(c, m, t, f, s, true, n0[0], n0[1] + 30, s.siffletPortee, CaravanRouteAssist.probe(t), 400);
			if (k == 0) {
				assertTrue(c.suit(), "le suivi reprend");
			} else {
				assertTrue(c.appelee() && !c.retour(), "l'appel reprend (avec son message à l'arrivée)");
			}
		}
	}

	@Test
	void uneNouvelleFrayeurLaDetourne() {
		MontureCompagnon c = new MontureCompagnon();
		MontureFuite.Bornes b = new MontureFuite.Bornes(12, 100, 60);
		assertTrue(c.fuir(0, 0, 0, 0, -4, b));
		assertEquals(0, ShipPose.wrapDegrees(c.fuite().away()), 1e-9, "la menace derrière : droit devant (+z)");
		assertFalse(c.fuir(0, 0, 0, -4, 0, b), "pendant qu'elle détale : pas une seconde fuite");
		assertEquals(1, c.fuites);
		assertEquals(-90, ShipPose.wrapDegrees(c.fuite().away()), 1e-9, "elle fuit la nouvelle menace (vers +x)");
		// la menace sur elle : droit devant
		assertEquals(37, MontureFuite.opposite(0, 0, 37, 0.2, 0.1), 1e-9);
		// une fuite nulle : rien
		assertFalse(new MontureCompagnon().fuir(0, 0, 0, 0, -4, new MontureFuite.Bornes(0.5, 100, 60)));
		assertFalse(new MontureCompagnon().fuir(0, 0, 0, 0, -4, new MontureFuite.Bornes(12, 0, 60)));
	}

	@Test
	void leLienRaccourcitLaFuiteLaFicheEtLesReglagesLaBornent() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = MontureZeldaTest.fiche("cheval_mecanique");
		MontureFuite.Bornes b0 = MontureFuite.Bornes.of(s, f, 0), b5 = MontureFuite.Bornes.of(s, f, 5);
		assertEquals(MontureFuite.DISTANCE * 0.6, b5.distance(), 1e-9, "cinq cœurs : 60 %");
		assertEquals(b0.ticks(), b5.ticks());
		assertTrue(b5.calme() < b0.calme(), "et elle se calme plus vite");
		// la fiche donne la sienne
		MontureFiche ours = MontureFiche.parse("o", "{\"sorte\": \"animal\", \"allure\": \"lourd\", \"taille\": [2, 2.6], \"fuite\": {\"distance\": 6, \"secondes\": 3}}");
		assertNotNull(ours.fuite());
		assertTrue(ours.remarques().stream().noneMatch(x -> x.startsWith("fuite")), ours.remarques().toString());
		MontureFuite.Bornes bo = MontureFuite.Bornes.of(s, ours, 0);
		assertEquals(6, bo.distance(), 1e-9);
		assertEquals(60, bo.ticks());
		MontureFiche trop = MontureFiche.parse("t", "{\"sorte\": \"animal\", \"allure\": \"quadrupede\", \"taille\": [1, 1], \"fuite\": {\"distance\": 99, \"secondes\": 0}}");
		assertEquals(32, trop.fuite().distance(), 1e-9);
		assertEquals(0.5, trop.fuite().secondes(), 1e-9);
		assertEquals(2, trop.remarques().stream().filter(x -> x.startsWith("fuite")).count(), trop.remarques().toString());
		MontureFiche charrette = MontureFiche.parse("c", "{\"sorte\": \"attele\", \"allure\": \"roues\", \"taille\": [2, 2], \"fuite\": {\"distance\": 6}}");
		assertNull(charrette.fuite());
		assertTrue(charrette.remarques().stream().anyMatch(x -> x.startsWith("fuite ignorée")), charrette.remarques().toString());
		assertNull(f.fuite(), "les fiches livrées prennent les réglages");
		// les réglages sont bornés
		MontureSettings r = new MontureSettings();
		r.fuiteDistance = 99;
		r.fuiteSecondes = 0;
		r.fuiteCalmeSecondes = -4;
		r.sanitize();
		assertEquals(32, r.fuiteDistance, 1e-9);
		assertEquals(0.5, r.fuiteSecondes, 1e-9);
		assertEquals(0, r.fuiteCalmeSecondes, 1e-9);
		MontureSettings zero = new MontureSettings();
		zero.fuiteDistance = 0;
		zero.sanitize();
		assertTrue(MontureFuite.Bornes.of(zero, f, 0).nulle(), "distance nulle : pas de fuite");
	}

	@Test
	void seulUnAnimalSansPersonneABordSEnfuit() throws IOException {
		MontureFiche cheval = MontureZeldaTest.fiche("cheval_mecanique");
		MontureFiche charrette = MontureZeldaTest.fiche("charrette_voyage");
		MontureFiche locomobile = MontureZeldaTest.fiche("locomobile");
		assertTrue(MontureFuite.fuit(cheval, true, false));
		assertFalse(MontureFuite.fuit(cheval, true, true), "quelqu'un à bord");
		assertFalse(MontureFuite.fuit(cheval, false, false), "réglage coupé");
		assertTrue(MontureCompagnon.craintive(charrette), "les bêtes d'une attelée ont peur...");
		assertFalse(MontureFuite.fuit(charrette, true, false), "... mais le véhicule ne part pas avec elles");
		assertFalse(MontureFuite.fuit(locomobile, true, false), "une autonome ne fuit jamais");
		assertFalse(MontureFuite.fuit(null, true, false));
		// l'état empaqueté porte la fuite (la tête haute du client)
		assertTrue(MontureSignal.fleeing(MontureSignal.etat(0, 0, false, false, 0, 0, false, false, true)));
		assertFalse(MontureSignal.fleeing(MontureSignal.etat(0xFFF, 1, true, true, 15, 3, true, true)));
		int e = MontureSignal.etat(0, 0.4, true, false, MontureSignal.ROUTE_DEST, 2, true, true, true);
		assertTrue(MontureSignal.called(e) && MontureSignal.boosting(e) && MontureSignal.onRoad(e));
		assertEquals(2, MontureSignal.gear(e));
	}
}
