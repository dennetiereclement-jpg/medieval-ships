package fr.medievalships.core.monture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.UUID;

import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanFollow;
import fr.medievalships.core.caravan.CaravanRoadFollow;
import fr.medievalships.core.caravan.CaravanRouteAssist;
import fr.medievalships.core.caravan.CaravanSpurs;
import fr.medievalships.core.caravan.HorseBond;

/**
 * 1.51.0 (équipe Z) : le principe « Zelda » des montures, en Java pur : le signal et l'état empaquetés, la voix de chaque
 * monture (les vingt, tous les événements), ce qu'elles mangent, le lien (cœurs, nom, JSON, bonus), et le compagnon : l'élan
 * et son refus sous le plafond, la route suivie, l'appel (contourner, arriver, se bloquer), le suis-moi, la peur, la caresse
 * qui calme, le repas, les pentes et les gués.
 */
public class MontureZeldaTest {
	static final Path FICHES = Path.of("src/main/resources/data/medievalships/montures");
	static final String[] IDS = {"cheval_mecanique", "sanglier_mecanique", "loup_vapeur", "ours_mecanique", "raptor_mecanique", "smilodon_vapeur",
			"coureur_vapeur", "triceratops_mecanique", "chameau_vapeur", "tortue_mecanique", "charrette_voyage", "chariot_bache", "diligence_imperiale",
			"chariot_grue", "fourgon_blinde", "chariot_marchand", "traineau_mecanique", "locomobile", "moto_vapeur", "chariot_voile"};

	static MontureFiche fiche(String id) throws IOException {
		return MontureFiche.parse(id, Files.readString(FICHES.resolve(id + ".json"), StandardCharsets.UTF_8));
	}

	static MontureFiche animalOf(MontureFiche f) throws IOException {
		return f.attelage() == null ? null : fiche(f.attelage().animal());
	}

	// ------------------------------------------------------------------ le signal

	@Test
	void leSignalEtLEtatSEmpaquettent() {
		for (MontureSignal s : MontureSignal.values()) {
			for (double look : new double[] {Double.NaN, -180, -37.4, 0, 90, 180}) {
				int c = MontureSignal.cue(s, MontureSignal.look(look));
				assertEquals(s, MontureSignal.kind(c));
				double back = MontureSignal.lookOf(MontureSignal.extra(c));
				if (Double.isNaN(look)) {
					assertTrue(Double.isNaN(back));
				} else {
					assertEquals(Math.round(look), back, 1e-9);
				}
			}
		}
		CaravanSpurs sp = new CaravanSpurs();
		sp.configure(5, 1);
		sp.addBonus();
		int e = MontureSignal.etat(sp.packed(), 0.4, true, false, MontureSignal.ROUTE_DEST | MontureSignal.ROUTE_LEADING, 3, true, false);
		assertEquals(6, MontureSignal.spursReady(e));
		assertEquals(6, MontureSignal.spursMax(e));
		assertEquals(1, MontureSignal.spursBonus(e));
		assertEquals(0.4, MontureSignal.charge(e), 0.04);
		assertTrue(MontureSignal.onRoad(e) && !MontureSignal.following(e) && MontureSignal.boosting(e) && !MontureSignal.called(e));
		assertEquals(MontureSignal.ROUTE_DEST | MontureSignal.ROUTE_LEADING, MontureSignal.route(e));
		assertEquals(3, MontureSignal.gear(e));
		assertEquals(-1, MontureSignal.gear(MontureSignal.etat(0, 0, false, false, 0, -1, false, true)));
		assertTrue(MontureSignal.called(MontureSignal.etat(0, 0, false, false, 0, -1, false, true)));
		assertEquals(MontureSignal.AUCUN, MontureSignal.of(999));
		for (MontureSignal s : MontureSignal.values()) {
			assertTrue(s == MontureSignal.AUCUN || s.seconds > 0.3 && s.seconds < 3, s.name());
		}
	}

	// ------------------------------------------------------------------ la voix

	@Test
	void chaqueMontureAUneVoixPourChaqueEvenement() throws IOException {
		for (String id : IDS) {
			MontureFiche f = fiche(id), a = animalOf(f);
			for (MontureVoix.Evenement e : MontureVoix.Evenement.values()) {
				List<MontureVoix.Couche> v = MontureVoix.voix(f, a, e);
				// une machine ne se flatte pas, n'a pas peur et ne salue pas ; le chariot à voile ne mange rien
				boolean silentOk = f.sorte() == MontureFiche.Sorte.AUTONOME && (e == MontureVoix.Evenement.FLATTE || e == MontureVoix.Evenement.PEUR
						|| e == MontureVoix.Evenement.SALUT || f.propulsion() == MontureFiche.Propulsion.VENT && e == MontureVoix.Evenement.MANGE);
				assertTrue(silentOk || !v.isEmpty(), id + " " + e);
				for (MontureVoix.Couche c : v) {
					assertTrue(c.son().contains(":"), c.son());
					assertTrue(c.volume() > 0 && c.volume() <= 2 && c.hauteur() >= 0.5 && c.hauteur() <= 2 && c.delai() >= 0 && c.delai() < 60, id + " " + c);
				}
			}
		}
		// une bête d'attelage parle pour son véhicule ; le coup de rênes claque
		MontureFiche charrette = fiche("charrette_voyage"), cheval = fiche("cheval_mecanique");
		assertEquals(MontureVoix.voix(cheval, null, MontureVoix.Evenement.APPEL), MontureVoix.voix(charrette, cheval, MontureVoix.Evenement.APPEL));
		assertTrue(MontureVoix.voix(charrette, cheval, MontureVoix.Evenement.EPERON).get(0).son().endsWith("rein_snap"));
		// le sifflet de la locomobile, la trompe aiguë de la moto, la cloche du chariot à voile
		assertTrue(MontureVoix.voix(fiche("locomobile"), null, MontureVoix.Evenement.APPEL).get(0).son().endsWith("steam.whistle"));
		assertTrue(MontureVoix.voix(fiche("moto_vapeur"), null, MontureVoix.Evenement.APPEL).get(0).hauteur() > 1.4);
		assertTrue(MontureVoix.voix(fiche("chariot_voile"), null, MontureVoix.Evenement.APPEL).get(0).son().endsWith("bell.use"));
		// une bête à vapeur crache un jet de vapeur à l'élan ; une bête mécanique pousse un piston
		assertTrue(MontureVoix.voix(fiche("loup_vapeur"), null, MontureVoix.Evenement.EPERON).stream().anyMatch(c -> c.son().endsWith("steam.hiss")));
		assertTrue(MontureVoix.voix(cheval, null, MontureVoix.Evenement.EPERON).stream().anyMatch(c -> c.son().endsWith("piston.extend")));
		assertEquals(13, MontureVoix.ids().size(), "les dix animaux et les trois autonomes ont leur voix (les attelés parlent par leurs bêtes)");
	}

	@Test
	void uneFicheInconnueEtUneFicheQuiNommeSesSons() {
		MontureFiche bete = MontureFiche.parse("bete_tierce", "{\"sorte\": \"animal\", \"allure\": \"quadrupede\", \"sons\": {\"cri\": \"minecraft:entity.cow.ambient\"}}");
		List<MontureVoix.Couche> appel = MontureVoix.voix(bete, null, MontureVoix.Evenement.APPEL);
		assertEquals("minecraft:entity.cow.ambient", appel.get(0).son());
		MontureFiche nommee = MontureFiche.parse("bete_nommee", "{\"sorte\": \"animal\", \"allure\": \"quadrupede\", \"sons\": {\"appel\": \"minecraft:entity.goat.ambient\"}}");
		assertEquals(List.of(new MontureVoix.Couche("minecraft:entity.goat.ambient", 0.85f, 1.0f, 0)), MontureVoix.voix(nommee, null, MontureVoix.Evenement.APPEL));
		MontureFiche engin = MontureFiche.parse("engin_tiers", "{\"sorte\": \"autonome\", \"allure\": \"roues\", \"propulsion\": \"moteur\"}");
		assertFalse(MontureVoix.voix(engin, null, MontureVoix.Evenement.EPERON).isEmpty());
		assertNull(MontureVoix.Evenement.of(MontureSignal.AUCUN));
		assertEquals(MontureVoix.Evenement.PEUR, MontureVoix.Evenement.of(MontureSignal.ECART));
	}

	@Test
	void lesSonsDuModExistent() throws IOException {
		JsonObject sounds = JsonParser.parseString(Files.readString(Path.of("src/main/resources/assets/medievalships/sounds.json"), StandardCharsets.UTF_8))
				.getAsJsonObject();
		for (String s : MontureVoix.allSounds()) {
			if (s.startsWith("medievalships:")) {
				assertTrue(sounds.has(s.substring("medievalships:".length())), s);
			} else {
				assertTrue(s.startsWith("minecraft:"), "jamais le son d'un autre mod : " + s);
			}
		}
	}

	/** Les sons vanilla de la table existent dans le jeu (sous Gradle seulement : le jeu est alors sur le chemin de classes). */
	@Test
	void lesSonsVanillaExistentDansLeJeu() throws IOException {
		String pool = resource("net/minecraft/sound/SoundEvents.class", StandardCharsets.ISO_8859_1);
		Assumptions.assumeTrue(pool != null, "jeu absent du chemin de classes : sons vanilla non vérifiés");
		String wolf = resource("data/minecraft/wolf_sound_variant/classic.json", StandardCharsets.UTF_8);
		List<String> missing = new ArrayList<>();
		for (String e : MontureVoix.allSounds()) {
			if (!e.startsWith("minecraft:")) {
				continue;
			}
			String path = e.substring("minecraft:".length());
			String constant = "\u0001" + (char) (path.length() >> 8) + (char) (path.length() & 0xff) + path;
			if (!pool.contains(constant) && (wolf == null || !wolf.contains("\"" + e + "\""))) {
				missing.add(e);
			}
		}
		System.out.println("MontureZeldaTest : sons vanilla manquants : " + missing);
		assertTrue(missing.isEmpty(), "sons vanilla absents du jeu : " + missing);
	}

	private static String resource(String path, java.nio.charset.Charset cs) throws IOException {
		try (InputStream in = MontureZeldaTest.class.getClassLoader().getResourceAsStream(path)) {
			return in == null ? null : new String(in.readAllBytes(), cs);
		}
	}

	// ------------------------------------------------------------------ la nourriture

	@Test
	void chacunSaNourriture() throws IOException {
		MontureFiche cheval = fiche("cheval_mecanique"), loup = fiche("loup_vapeur"), charrette = fiche("charrette_voyage"), traineau = fiche("traineau_mecanique");
		assertEquals(MontureNourriture.Regime.MECANIQUE, MontureNourriture.regime(cheval, null));
		assertEquals(MontureNourriture.Regime.VAPEUR, MontureNourriture.regime(loup, null));
		assertEquals(MontureNourriture.Regime.MECANIQUE, MontureNourriture.regime(charrette, cheval), "une attelée mange comme ses bêtes");
		assertEquals(MontureNourriture.Regime.VAPEUR, MontureNourriture.regime(traineau, loup));
		assertEquals(MontureNourriture.Regime.FOYER, MontureNourriture.regime(fiche("locomobile"), null));
		assertEquals(MontureNourriture.Regime.FOYER, MontureNourriture.regime(fiche("moto_vapeur"), null));
		assertEquals(MontureNourriture.Regime.AUCUN, MontureNourriture.regime(fiche("chariot_voile"), null));
		// le cheval : une pomme (gourmandise), un lingot de fer, pas de charbon
		MontureNourriture.Repas pomme = MontureNourriture.repas(cheval, null, "minecraft:apple");
		assertTrue(pomme != null && pomme.gourmandise() && pomme.crans() == 1 && pomme.lien() > 1);
		assertNotNull(MontureNourriture.repas(cheval, null, "iron_ingot"));
		assertNull(MontureNourriture.repas(cheval, null, "minecraft:coal"));
		// le loup : le charbon, un os ; la charrette mange comme son cheval
		assertNotNull(MontureNourriture.repas(loup, null, "minecraft:coal"));
		assertTrue(MontureNourriture.repas(loup, null, "minecraft:bone").gourmandise());
		assertNotNull(MontureNourriture.repas(charrette, cheval, "minecraft:carrot"));
		// la locomobile se ravitaille sans se lier
		MontureNourriture.Repas charbon = MontureNourriture.repas(fiche("locomobile"), null, "minecraft:coal");
		assertTrue(charbon != null && charbon.lien() == 0);
		assertFalse(MontureNourriture.seLie(fiche("locomobile")));
		assertNull(MontureNourriture.repas(fiche("chariot_voile"), null, "minecraft:coal"));
		// une pomme dorée : tous les crans et un doré
		MontureNourriture.Repas doree = MontureNourriture.repas(loup, null, "minecraft:golden_apple");
		assertTrue(doree.dore() && doree.crans() == MontureNourriture.TOUS);
		CaravanSpurs sp = new CaravanSpurs();
		sp.configure(4);
		sp.drain(4);
		assertEquals(5, MontureNourriture.nourrir(sp, doree));
		assertEquals(10, MontureNourriture.especes().size(), "une gourmandise par espèce");
	}

	// ------------------------------------------------------------------ le lien

	@Test
	void leLienSeGardeParJoueurEtParMonture() {
		MontureLiens l = new MontureLiens();
		UUID a = UUID.randomUUID(), b = UUID.randomUUID();
		double[] t = HorseBond.DEFAULT_HEARTS;
		assertEquals(1, l.add(a, "loup_vapeur", 30, t));
		assertEquals(0, l.add(a, "loup_vapeur", -10, t), "le lien ne descend jamais");
		l.add(a, "Cheval_Mecanique", 80, t);
		assertEquals("Brindille", l.name(a, "loup_vapeur", "  §aBrindille\u0000 "));
		assertNull(l.peek(b, "loup_vapeur"));
		MontureLiens back = MontureLiens.fromJson("{\"liens\": " + l.toJsonObject() + "}");
		assertEquals(1, back.of(a, "loup_vapeur").coeurs());
		assertEquals("Brindille", back.of(a, "loup_vapeur").nom());
		assertEquals(2, back.of(a, "cheval_mecanique").coeurs());
		assertEquals(List.of("cheval_mecanique", "loup_vapeur"), back.ids(a));
		assertEquals(0, MontureLiens.fromJson("{pas du json").players());
		assertEquals(0, MontureLiens.fromJson("{\"liens\": {\"pas-un-uuid\": {}}}").players());
		assertTrue(back.forget(a, "loup_vapeur") && !back.forget(a, "loup_vapeur"));
		// les bonus des cœurs
		assertEquals(64, MontureLiens.portee(64, 1), 1e-9);
		assertEquals(80, MontureLiens.portee(64, 2), 1e-9);
		assertEquals(1, MontureLiens.accourt(1), 1e-9);
		assertTrue(MontureLiens.accourt(5) > MontureLiens.accourt(2));
		assertEquals(0, MontureLiens.cransEnPlus(2));
		assertEquals(1, MontureLiens.cransEnPlus(3));
		assertEquals(1, MontureLiens.recharge(3), 1e-9);
		assertTrue(MontureLiens.recharge(4) < 1);
		assertTrue(MontureLiens.salue(5) && !MontureLiens.salue(4));
		assertTrue(MontureLiens.courage(5) < MontureLiens.courage(0));
		assertTrue(MontureLiens.frayeur(0.6, 5) > MontureLiens.frayeur(0.6, 0), "moins de peur avec le lien");
		assertEquals(1, MontureLiens.frayeur(1, 0), 1e-9);
	}

	// ------------------------------------------------------------------ le compagnon : l'élan

	static MontureMotion motion(MontureFiche f, MontureSettings s) throws IOException {
		MontureModelInfo info = MontureModelInfo.parse(Files.readString(Path.of("src/main/resources/assets/medievalships/models/entity/montures/" + f.id()
				+ ".bbmodel"), StandardCharsets.UTF_8), f.echelle());
		MontureMotion m = new MontureMotion(MontureMotion.Params.of(f, s.vitesse(f), info, null, null, s));
		m.place(0.5, 64, 0.5, 0f);
		return m;
	}

	@Test
	void lElanAccelereSousLePlafondPuisRefuse() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = fiche("cheval_mecanique");
		MontureMotion m = motion(f, s);
		MontureCompagnon c = new MontureCompagnon();
		MontureMotionTest.Flat t = new MontureMotionTest.Flat();
		double top = f.vitesse().course() / 20.0;
		// au galop
		for (int i = 0; i < 200; i++) {
			MontureCompagnon.Conduite d = c.conduire(f, s, 0, false, true, 0, m, null, m.x, m.z, i);
			m.tick(new MontureMotion.Input(top * d.factor(), 0, d.steer(), true, false), t);
		}
		assertEquals(top, m.speed, 1e-6);
		// un cran : plus vite, jamais au-delà du plafond
		double max = 0;
		long now = 200;
		MontureCompagnon.Conduite d = c.conduire(f, s, 0, true, true, 0, m, null, m.x, m.z, now);
		assertEquals(CaravanSpurs.Event.SPUR, d.event());
		assertEquals(MontureSignal.EPERON, c.signal());
		for (int i = 0; i < 40; i++) {
			m.tick(new MontureMotion.Input(top * d.factor(), 0, d.steer(), true, false), t);
			max = Math.max(max, m.speed);
			d = c.conduire(f, s, 0, false, true, 0, m, null, m.x, m.z, ++now);
		}
		assertTrue(max > top * 1.2, "l'élan : " + max + " > " + top);
		assertTrue(max <= s.vitesseMax / 20.0 + 1e-9, "sous le plafond");
		// les autres crans, puis le refus
		for (int k = 0; k < 3; k++) {
			for (int i = 0; i < 10; i++) {
				c.conduire(f, s, 0, false, true, 0, m, null, m.x, m.z, ++now);
			}
			assertEquals(CaravanSpurs.Event.SPUR, c.conduire(f, s, 0, true, true, 0, m, null, m.x, m.z, ++now).event());
		}
		for (int i = 0; i < 60; i++) {
			c.conduire(f, s, 0, false, true, 0, m, null, m.x, m.z, ++now); // la fin de l'élan
		}
		d = c.conduire(f, s, 0, true, true, 0, m, null, m.x, m.z, ++now);
		assertEquals(CaravanSpurs.Event.REFUSE, d.event());
		assertEquals(MontureSignal.REFUS, c.signal());
		assertTrue(d.factor() < 1, "le refus ralentit");
		assertEquals(4, c.elans);
		assertEquals(1, c.refus);
		// la caresse calme juste après un refus
		assertEquals(MontureCompagnon.Caresse.CALME, c.caresser(now + 5, s.caresseSecondes, Double.NaN));
		assertEquals(MontureCompagnon.Caresse.TROP_TOT, c.caresser(now + 6, s.caresseSecondes, Double.NaN));
		assertEquals(MontureCompagnon.Caresse.FLATTE, c.caresser(now + 6 + 200, s.caresseSecondes, Double.NaN));
		// le plafond réglé plus bas : l'élan s'y arrête
		MontureSettings low = new MontureSettings();
		low.vitesseMax = 9.5;
		low.sanitize();
		MontureMotion m2 = motion(f, low);
		m2.spurFactor = 2;
		assertEquals(9.5 / 20.0, m2.currentTop(), 1e-9);
		m2.spurFactor = 1;
		assertEquals(low.vitesse(f).course() / 20.0, m2.currentTop(), 1e-9, "sans élan, rien ne change");
	}

	@Test
	void parSorteLElanACommeUnNom() throws IOException {
		assertEquals(MontureCompagnon.ELAN_ATTELE, MontureCompagnon.elan(fiche("diligence_imperiale")), 1e-9);
		assertEquals(MontureCompagnon.ELAN_VENT, MontureCompagnon.elan(fiche("chariot_voile")), 1e-9);
		// la surpression de la locomobile
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche loco = fiche("locomobile");
		MontureMotion m = motion(loco, s);
		m.pressure = 0.5;
		MontureCompagnon c = new MontureCompagnon();
		c.conduire(loco, s, 0, true, true, 0, m, null, 0, 0, 1);
		assertEquals(0.5 + MontureCompagnon.SURPRESSION, m.pressure, 1e-9);
		// un autonome ne gagne pas de cran avec le lien
		c.configure(s, loco, 5);
		assertEquals(s.eperons, c.spurs.max());
		MontureCompagnon a = new MontureCompagnon();
		a.configure(s, fiche("loup_vapeur"), 5);
		assertEquals(s.eperons + 1, a.spurs.max());
	}

	// ------------------------------------------------------------------ la route

	@Test
	void laRouteSeSuitSeule() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = fiche("cheval_mecanique");
		MontureMotion m = motion(f, s);
		MontureCompagnon c = new MontureCompagnon();
		MontureMotionTest.Flat t = new MontureMotionTest.Flat();
		// une route qui tourne : tout droit vers +z, puis vers +x (à gauche du cheval qui regarde +z ? le lacet 0 : +z ; +x : sa gauche)
		CaravanRoadFollow.RoadMap road = (x, z) -> (Math.abs(x - 0.5) < 1.6 && z < 30) || (z >= 27 && z <= 31 && x >= -1 && x < 60);
		double top = f.vitesse().pas() / 20.0;
		for (int i = 0; i < 600; i++) {
			MontureCompagnon.Conduite d = c.conduire(f, s, 0, false, false, 0, m, road, m.x + 0.0, m.z + 1.2, i);
			m.tick(new MontureMotion.Input(top * d.factor(), 0, d.steer(), true, false), t);
		}
		assertTrue(c.routeTicks > 100, "suivie " + c.routeTicks);
		assertTrue(m.x > 10, "elle a pris le virage : x = " + m.x + ", z = " + m.z);
		// le réglage coupé : tout droit
		MontureSettings off = new MontureSettings();
		off.suivreRoutes = false;
		off.sanitize();
		MontureMotion m2 = motion(f, off);
		MontureCompagnon c2 = new MontureCompagnon();
		for (int i = 0; i < 600; i++) {
			MontureCompagnon.Conduite d = c2.conduire(f, off, 0, false, false, 0, m2, road, m2.x, m2.z + 1.2, i);
			m2.tick(new MontureMotion.Input(top * d.factor(), 0, d.steer(), true, false), t);
		}
		assertEquals(0, c2.routeTicks);
		assertEquals(0.5, m2.x, 1e-6);
	}

	// ------------------------------------------------------------------ l'appel et le suis-moi

	@Test
	void appeleeElleContourneLeMurEtArrive() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = fiche("loup_vapeur");
		MontureMotion m = motion(f, s);
		MontureCompagnon c = new MontureCompagnon();
		// un mur entre elle et son maître
		MontureMotionTest.Flat t = new MontureMotionTest.Flat().wall(-4, 4, 12, 3);
		CaravanRouteAssist.Probe probe = CaravanRouteAssist.probe(t);
		double px = 0.5, pz = 40;
		c.appeler(0, 0);
		assertEquals(MontureSignal.APPEL, c.signal());
		MontureFiche.Vitesse v = s.vitesse(f);
		MontureCompagnon.Pas p = null;
		boolean detour = false;
		for (int i = 1; i < 1200 && c.appelee(); i++) {
			double[] front = front(m);
			p = c.appelTick(front[0], front[1], m.y, m.yaw, px, pz, MontureCompagnon.trot(v, 0, 1), MontureCompagnon.galop(v, 1), v.pas() / 20.0, m.blocked,
					s.siffletPortee, probe, i);
			detour |= !Double.isNaN(c.cap());
			if (p.going()) {
				m.tick(new MontureMotion.Input(p.target(), 0, p.steer(), true, false), t);
			}
		}
		assertNotNull(p);
		assertEquals(MontureCompagnon.Status.ARRIVED, p.status(), "arrivée : " + m.x + ", " + m.z);
		assertTrue(detour, "elle a contourné le mur");
		assertEquals(MontureSignal.ARRIVEE, c.signal());
		assertEquals(1, c.arrivees);
	}

	static double[] front(MontureMotion m) {
		double front = -Double.MAX_VALUE;
		for (double[] b : m.params().boxes) {
			front = Math.max(front, b[5]);
		}
		return new double[] {m.x + fr.medievalships.core.caravan.CaravanMotion.fx(m.yaw) * front, m.z + fr.medievalships.core.caravan.CaravanMotion.fz(m.yaw) * front};
	}

	@Test
	void enfermeeElleSeBloqueEtReparait() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = fiche("cheval_mecanique");
		MontureMotion m = motion(f, s);
		MontureCompagnon c = new MontureCompagnon();
		// enfermée dans un enclos
		MontureMotionTest.Flat t = new MontureMotionTest.Flat().wall(-5, 5, 5, 3).wall(-5, 5, -5, 3);
		for (int z = -5; z <= 5; z++) {
			for (int y = 64; y < 67; y++) {
				t.block(-5, y, z).block(5, y, z);
			}
		}
		CaravanRouteAssist.Probe probe = CaravanRouteAssist.probe(t);
		c.appeler(0, Double.NaN);
		MontureFiche.Vitesse v = s.vitesse(f);
		MontureCompagnon.Pas p = null;
		for (int i = 1; i < 2400 && c.appelee(); i++) {
			double[] fr = front(m);
			p = c.appelTick(fr[0], fr[1], m.y, m.yaw, 0.5, 40, MontureCompagnon.trot(v, 0, 1), MontureCompagnon.galop(v, 1), v.pas() / 20.0, m.blocked,
					s.siffletPortee, probe, i);
			if (p.going()) {
				m.tick(new MontureMotion.Input(p.target(), 0, p.steer(), true, false), t);
			}
		}
		assertEquals(MontureCompagnon.Status.BLOCKED, p.status());
		assertTrue(MontureCompagnon.reparait(p.status(), true));
		assertFalse(MontureCompagnon.reparait(p.status(), false));
		assertFalse(c.appelee());
	}

	@Test
	void ceQueFaitUnCoupDeSifflet() {
		assertEquals(MontureCompagnon.Rejoindre.VIENT, MontureCompagnon.siffle(true, true, true, false, 30, 64, true));
		assertEquals(MontureCompagnon.Rejoindre.DEJA_LA, MontureCompagnon.siffle(true, true, true, false, 2, 64, true));
		assertEquals(MontureCompagnon.Rejoindre.REPARAIT, MontureCompagnon.siffle(true, true, true, false, 300, 64, true));
		assertEquals(MontureCompagnon.Rejoindre.REPARAIT, MontureCompagnon.siffle(true, true, false, false, Double.NaN, 64, true), "un autre monde");
		assertEquals(MontureCompagnon.Rejoindre.TROP_LOIN, MontureCompagnon.siffle(true, true, true, false, 300, 64, false));
		assertEquals(MontureCompagnon.Rejoindre.TROP_LOIN, MontureCompagnon.siffle(true, true, true, true, 300, 64, true), "jamais avec quelqu'un à bord");
		assertEquals(MontureCompagnon.Rejoindre.A_BORD, MontureCompagnon.siffle(true, true, true, true, 3, 64, true));
		assertEquals(MontureCompagnon.Rejoindre.AUCUNE, MontureCompagnon.siffle(true, false, false, false, Double.NaN, 64, true));
		assertEquals(MontureCompagnon.Rejoindre.DESACTIVE, MontureCompagnon.siffle(false, true, true, false, 3, 64, true));
	}

	@Test
	void suisMoiElleSuitSonMaitre() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche f = fiche("chameau_vapeur");
		MontureMotion m = motion(f, s);
		MontureCompagnon c = new MontureCompagnon();
		MontureMotionTest.Flat t = new MontureMotionTest.Flat();
		c.suivre(0, 0);
		assertTrue(c.suit());
		assertEquals(MontureSignal.SUIS_MOI, c.signal());
		MontureFiche.Vitesse v = s.vitesse(f);
		CaravanFollow.Params fp = s.suisMoiParams();
		double pz = 3;
		for (int i = 1; i < 800; i++) {
			pz = Math.min(60, pz + 0.12); // il marche vers +z, puis s'arrête
			double[] fr = front(m);
			MontureCompagnon.Pas p = c.suiviTick(fr[0], fr[1], m.y, m.yaw, 0.5, pz, MontureCompagnon.trot(v, 0, 1), v.pas() / 20.0, m.speed, m.blocked, fp,
					CaravanRouteAssist.probe(t), i);
			m.tick(p.going() ? new MontureMotion.Input(p.target(), 0, p.steer(), true, false) : MontureMotion.Input.NONE, t);
		}
		double[] fr = front(m);
		double d = Math.hypot(fr[0] - 0.5, fr[1] - 60);
		assertTrue(d < fp.far() + 2 && m.z > 40, "elle l'a suivi : à " + d + " blocs (z " + m.z + ")");
		c.oublier();
		assertFalse(c.suit());
	}

	// ------------------------------------------------------------------ la peur

	@Test
	void unMonstreLEffraieMoinsAvecLeLien() {
		MontureCompagnon c = new MontureCompagnon();
		int[] ids = {7};
		double[] near = {6};
		double[] looks = {40};
		assertEquals(7, c.monstre(100, true, 0, ids, near, looks, 1, 8, 0), "à l'arrêt aussi");
		assertEquals(MontureSignal.PEUR, c.signal());
		assertEquals(40, MontureSignal.lookOf(MontureSignal.extra(c.cue())), 1e-9);
		assertTrue(c.frayeur() >= 0);
		for (int i = 0; i < 8; i++) {
			c.fear.tick();
		}
		assertTrue(c.peur(0) < 1, "elle ralentit");
		assertTrue(c.peur(5) > c.peur(0), "moins avec le lien");
		MontureCompagnon brave = new MontureCompagnon();
		assertEquals(-1, brave.monstre(100, true, 0, ids, near, looks, 1, 8, 5), "cinq cœurs : 6 blocs ne l'effraient plus (portée 8 × 0,6)");
		// une explosion : un écart
		MontureCompagnon e = new MontureCompagnon();
		assertTrue(e.sursaut(10, true, 5, 8, 0, -30, false));
		assertEquals(MontureSignal.ECART, e.signal());
		assertFalse(e.sursaut(11, true, 5, 8, 0, -30, false), "une à la fois");
		// la caresse la calme
		assertEquals(MontureCompagnon.Caresse.CALME, e.caresser(12, 6, Double.NaN));
		assertFalse(e.fear.shying());
		assertFalse(MontureCompagnon.craintive(MontureFiche.parse("m", "{\"sorte\": \"autonome\", \"allure\": \"roues\", \"propulsion\": \"moteur\"}")));
	}

	// ------------------------------------------------------------------ le repas, le terrain, le repos

	@Test
	void leRepasLePentesEtLesGues() throws IOException {
		MontureSettings s = new MontureSettings().sanitize();
		MontureFiche ours = fiche("ours_mecanique");
		MontureCompagnon c = new MontureCompagnon();
		c.configure(s, ours, 0);
		c.spurs.drain(4);
		assertEquals(MontureCompagnon.Repas.Etat.NON, c.manger(ours, null, "minecraft:coal", 0, s.repasSecondes, 0).etat());
		MontureCompagnon.Repas r = c.manger(ours, null, "minecraft:sweet_berries", 0, s.repasSecondes, 0);
		assertEquals(MontureCompagnon.Repas.Etat.MANGE, r.etat());
		assertEquals(1, r.crans());
		assertEquals(MontureSignal.MANGE, c.signal());
		assertEquals(MontureCompagnon.Repas.Etat.PAS_FAIM, c.manger(ours, null, "minecraft:sweet_berries", 20, s.repasSecondes, 0).etat());
		// une montée raide ralentit, le gué aussi ; réglages coupés : rien
		double k = 1;
		for (int i = 0; i < 60; i++) {
			k = c.terrain(s, 64 + i * 0.25, 0.5, 0, 5);
		}
		assertTrue(k < 0.8 && k >= 1 - s.pentesRalentissement - 1e-9, "pente : " + k);
		MontureCompagnon g = new MontureCompagnon();
		assertEquals(1 - (1 - s.guesVitesse), g.terrain(s, 64, 0.3, 5, 5), 1e-9);
		MontureSettings off = new MontureSettings();
		off.pentes = false;
		off.gues = false;
		off.sanitize();
		assertEquals(1, g.terrain(off, 64, 0.3, 5, 5), 1e-9);
		// le repos
		MontureCompagnon z = new MontureCompagnon();
		for (int i = 0; i < 30; i++) {
			z.repos(0);
		}
		assertEquals(31, z.repos(0));
		assertEquals(0, z.repos(0.2));
	}

	@Test
	void lesReglagesSontBornes() {
		MontureSettings s = new MontureSettings();
		s.eperons = 99;
		s.siffletPortee = 1;
		s.suisMoiPres = 30;
		s.suisMoiLoin = 3;
		s.guesVitesse = 0;
		s.lienCoeurs = new double[] {5};
		s.sanitize();
		assertEquals(CaravanSpurs.MAX_SPURS, s.eperons);
		assertEquals(8, s.siffletPortee, 1e-9);
		assertTrue(s.suisMoiLoin > s.suisMoiPres && s.suisMoiPerdu > s.suisMoiLoin);
		assertEquals(0.2, s.guesVitesse, 1e-9);
		assertEquals(5, s.lienCoeurs.length);
	}
}
