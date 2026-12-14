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
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.Random;

import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;

import fr.medievalships.core.VehicleSoundProfile;

/**
 * 1.53.0 (équipe R) : les sons des véhicules calés sur leur mouvement ({@link MontureRoulement}) : le roulement deux fois par
 * tour de roue, le halètement quatre fois par tour de la grande roue (deux au-delà de cinq par seconde), la voile qui claque
 * selon le vent, les patins sur la neige et la glace, le bois qui grince au début d'un virage serré et après le choc d'une
 * marche ; des niveaux raisonnables, des cadences plafonnées, que des événements vanilla ; et les profils n'ont plus les
 * couches au hasard qui faisaient la même chose.
 */
public class MontureRoulementTest {
	static final String[] VEHICULES = {"chariot_marchand", "diligence_imperiale", "fourgon_blinde", "charrette_voyage", "chariot_voile", "chariot_bache",
			"moto_vapeur", "traineau_mecanique", "locomobile", "chariot_grue"};

	static MontureRoulement.Forme forme(String id) throws IOException {
		MontureFiche f = MontureZeldaTest.fiche(id);
		MontureModelInfo info = MontureModelInfo.parse(
				Files.readString(Path.of("src/main/resources/assets/medievalships/models/entity/montures/" + id + ".bbmodel"), StandardCharsets.UTF_8), f.echelle());
		assertNotNull(info, id);
		return MontureRoulement.of(f, info);
	}

	/** Ce qu'une course a fait entendre : les sons par genre (et chacun dans des niveaux raisonnables). */
	static final class Ecoute implements MontureRoulement.Sortie {
		final Map<MontureRoulement.Genre, List<String>> sons = new EnumMap<>(MontureRoulement.Genre.class);
		final Map<MontureRoulement.Genre, List<Integer>> ticks = new EnumMap<>(MontureRoulement.Genre.class);
		int tick;

		@Override
		public void son(MontureRoulement.Genre genre, String son, double x, double y, double z, float volume, float hauteur) {
			assertTrue(volume > 0.02 && volume <= 0.55, genre + " volume " + volume);
			assertTrue(hauteur >= 0.5 && hauteur <= 2, genre + " hauteur " + hauteur);
			assertTrue(Double.isFinite(x) && Double.isFinite(y) && Double.isFinite(z));
			assertTrue(son == null || son.startsWith("minecraft:"), "que des événements vanilla : " + son);
			sons.computeIfAbsent(genre, k -> new ArrayList<>()).add(son);
			ticks.computeIfAbsent(genre, k -> new ArrayList<>()).add(tick);
		}

		int n(MontureRoulement.Genre g) {
			return sons.getOrDefault(g, List.of()).size();
		}

		/** Le plus de sons de ce genre en une seconde (20 ticks). */
		int parSeconde(MontureRoulement.Genre g) {
			List<Integer> t = ticks.getOrDefault(g, List.of());
			int best = 0;
			for (int i = 0, j = 0; i < t.size(); i++) {
				while (t.get(i) - t.get(j) >= 20) {
					j++;
				}
				best = Math.max(best, i - j + 1);
			}
			return best;
		}
	}

	/** Une course tout droit de {@code ticks} ticks à {@code speed} blocs par tick sur un sol. */
	static Ecoute course(MontureRoulement.Forme fo, double speed, double ratio, int ticks, MontureRoulement.Sol sol, double vent, double voile) {
		MontureRoulement.Etat e = new MontureRoulement.Etat();
		Ecoute out = new Ecoute();
		Random rnd = new Random(7);
		double d = 0;
		for (int t = 0; t < ticks; t++) {
			out.tick = t;
			MontureRoulement.tick(e, fo, d, speed, ratio, 0, ratio, 0, 0, sol, vent, voile, rnd, out);
			d += speed;
		}
		return out;
	}

	@Test
	void chaqueVehiculeASaForme() throws IOException {
		for (String id : VEHICULES) {
			MontureRoulement.Forme fo = forme(id);
			assertNotNull(fo, id);
			assertEquals(id.equals("traineau_mecanique"), fo.patins(), id + " : patins");
			assertEquals(!id.equals("traineau_mecanique"), fo.roues(), id + " : roues");
			assertEquals(id.equals("chariot_voile"), fo.voile(), id + " : voile");
			boolean vapeur = id.equals("locomobile") || id.equals("moto_vapeur") || id.equals("chariot_grue") || id.equals("fourgon_blinde");
			assertEquals(vapeur, fo.vapeur(), id + " : vapeur");
			assertEquals(!id.equals("locomobile") && !id.equals("moto_vapeur"), fo.bois(), id + " : caisse en bois");
			assertTrue(fo.rayon() > 0.2 && fo.rayon() < 1.2, id + " : rayon " + fo.rayon());
		}
		assertNull(MontureRoulement.of(MontureZeldaTest.fiche("cheval_mecanique"), MontureModelInfo.parse("{}", 1)));
	}

	/** Le roulement : deux coups par tour de roue, quelle que soit la vitesse ; rien à l'arrêt ni en l'air. */
	@Test
	void leRoulementDeuxFoisParTourDeRoue() throws IOException {
		MontureRoulement.Forme fo = forme("chariot_marchand");
		double tour = 2 * Math.PI * fo.rayon();
		for (double speed : new double[] {0.05, 0.12}) {
			int ticks = 2000;
			Ecoute c = course(fo, speed, speed / 0.4, ticks, MontureRoulement.Sol.AUTRE, 0, 0);
			double tours = speed * ticks / tour;
			assertEquals(2 * tours, c.n(MontureRoulement.Genre.ROULEMENT), 1.5, "vitesse " + speed);
			assertTrue(c.sons.get(MontureRoulement.Genre.ROULEMENT).stream().allMatch(s -> s == null), "le pas du bloc sous les roues");
			assertEquals(0, c.n(MontureRoulement.Genre.VAPEUR));
			assertEquals(0, c.n(MontureRoulement.Genre.GLISSE));
		}
		assertEquals(0, course(fo, 0, 0, 400, MontureRoulement.Sol.AUTRE, 0, 0).n(MontureRoulement.Genre.ROULEMENT), "à l'arrêt");
		assertEquals(0, course(fo, 0.1, 0.3, 400, MontureRoulement.Sol.AUCUN, 0, 0).n(MontureRoulement.Genre.ROULEMENT), "en l'air");
		Ecoute neige = course(fo, 0.1, 0.3, 400, MontureRoulement.Sol.NEIGE, 0, 0);
		assertTrue(neige.n(MontureRoulement.Genre.ROULEMENT) > 0 && neige.sons.get(MontureRoulement.Genre.ROULEMENT).stream().allMatch(MontureRoulement.NEIGE::equals));
		// vite : plafonné
		Ecoute vite = course(forme("moto_vapeur"), 0.9, 1, 400, MontureRoulement.Sol.AUTRE, 0, 0);
		assertTrue(vite.parSeconde(MontureRoulement.Genre.ROULEMENT) <= MontureRoulement.CADENCE_MAX + 1, "plafond " + vite.parSeconde(MontureRoulement.Genre.ROULEMENT));
	}

	/** Le halètement : quatre coups par tour de la grande roue au pas, deux plus vite, plafonné ; jamais sans vapeur. */
	@Test
	void leHaletementCaleSurLesToursDeRoue() throws IOException {
		MontureRoulement.Forme loco = forme("locomobile");
		double tour = 2 * Math.PI * loco.rayon();
		int ticks = 2000;
		double lent = 0.04; // moins de cinq coups par seconde
		assertTrue(lent * 20 / tour * 4 < 5);
		Ecoute a = course(loco, lent, 0.2, ticks, MontureRoulement.Sol.AUTRE, 0, 0);
		assertEquals(4 * lent * ticks / tour, a.n(MontureRoulement.Genre.VAPEUR), 1.5, "quatre par tour");
		double vif = 0.4; // plus de cinq coups par seconde à quatre par tour
		assertTrue(vif * 20 / tour * 4 > 5);
		Ecoute b = course(loco, vif, 0.8, ticks, MontureRoulement.Sol.AUTRE, 0, 0);
		assertEquals(2 * vif * ticks / tour, b.n(MontureRoulement.Genre.VAPEUR), 1.5, "deux par tour");
		assertTrue(b.sons.get(MontureRoulement.Genre.VAPEUR).stream().allMatch(MontureRoulement.VAPEUR::equals));
		Ecoute moto = course(forme("moto_vapeur"), 0.9, 1, 400, MontureRoulement.Sol.AUTRE, 0, 0);
		assertTrue(moto.parSeconde(MontureRoulement.Genre.VAPEUR) <= MontureRoulement.CADENCE_MAX + 1);
		assertTrue(course(forme("chariot_grue"), 0.1, 0.4, 400, MontureRoulement.Sol.AUTRE, 0, 0).n(MontureRoulement.Genre.VAPEUR) > 0, "le chariot-grue a sa vapeur");
		assertEquals(0, course(forme("chariot_bache"), 0.1, 0.4, 400, MontureRoulement.Sol.AUTRE, 0, 0).n(MontureRoulement.Genre.VAPEUR));
		assertEquals(0, course(loco, 0, 0, 400, MontureRoulement.Sol.AUTRE, 0, 0).n(MontureRoulement.Genre.VAPEUR), "à l'arrêt");
	}

	/** La voile claque plus par vent fort et voile mal gonflée ; pas sans vent ; seulement le chariot à voile. */
	@Test
	void laVoileClaqueSelonLeVent() throws IOException {
		MontureRoulement.Forme fo = forme("chariot_voile");
		int fort = course(fo, 0.1, 0.4, 6000, MontureRoulement.Sol.AUTRE, 0.9, 0.2).n(MontureRoulement.Genre.VOILE);
		int gonflee = course(fo, 0.1, 0.4, 6000, MontureRoulement.Sol.AUTRE, 0.9, 1).n(MontureRoulement.Genre.VOILE);
		int faible = course(fo, 0.1, 0.4, 6000, MontureRoulement.Sol.AUTRE, 0.2, 0.2).n(MontureRoulement.Genre.VOILE);
		assertTrue(fort > gonflee * 2 && gonflee > 0, "vent fort : voile mal gonflée " + fort + ", gonflée " + gonflee);
		assertTrue(fort > faible * 2 && faible > 0, "vent fort " + fort + ", faible " + faible);
		assertTrue(fort < 6000 / 20 * 1.5, "pas un vacarme : " + fort + " en 5 minutes");
		assertEquals(0, course(fo, 0.1, 0.4, 2000, MontureRoulement.Sol.AUTRE, 0, 0.2).n(MontureRoulement.Genre.VOILE));
		assertEquals(0, course(forme("chariot_marchand"), 0.1, 0.4, 2000, MontureRoulement.Sol.AUTRE, 0.9, 0.2).n(MontureRoulement.Genre.VOILE));
	}

	/** Les patins : la neige crisse, la glace siffle, ailleurs le pas du bloc ; pas de roulement. */
	@Test
	void lesPatinsGlissentSurLaNeigeEtLaGlace() throws IOException {
		MontureRoulement.Forme fo = forme("traineau_mecanique");
		Ecoute neige = course(fo, 0.15, 0.5, 400, MontureRoulement.Sol.NEIGE, 0, 0);
		Ecoute glace = course(fo, 0.15, 0.5, 400, MontureRoulement.Sol.GLACE, 0, 0);
		Ecoute terre = course(fo, 0.15, 0.5, 400, MontureRoulement.Sol.AUTRE, 0, 0);
		assertTrue(neige.n(MontureRoulement.Genre.GLISSE) > 20 && neige.sons.get(MontureRoulement.Genre.GLISSE).stream().allMatch(MontureRoulement.NEIGE::equals));
		assertTrue(glace.n(MontureRoulement.Genre.GLISSE) > 10 && glace.sons.get(MontureRoulement.Genre.GLISSE).stream().allMatch(MontureRoulement.GLACE::equals));
		assertTrue(terre.n(MontureRoulement.Genre.GLISSE) > 20 && terre.sons.get(MontureRoulement.Genre.GLISSE).stream().allMatch(s -> s == null));
		assertTrue(glace.n(MontureRoulement.Genre.GLISSE) < neige.n(MontureRoulement.Genre.GLISSE), "la glace, plus lisse");
		assertEquals(0, neige.n(MontureRoulement.Genre.ROULEMENT));
		assertEquals(0, course(fo, 0.15, 0.5, 400, MontureRoulement.Sol.AUCUN, 0, 0).n(MontureRoulement.Genre.GLISSE));
		Ecoute vite = course(fo, 0.8, 1, 400, MontureRoulement.Sol.NEIGE, 0, 0);
		assertTrue(vite.parSeconde(MontureRoulement.Genre.GLISSE) <= MontureRoulement.CADENCE_MAX + 1);
	}

	/** Le bois grince au début d'un virage serré (pas tout droit), et après le choc d'une marche ; un engin de métal cogne. */
	@Test
	void leBoisGrinceDansLesViragesEtSurLesMarches() throws IOException {
		MontureRoulement.Forme fo = forme("chariot_marchand");
		MontureRoulement.Etat e = new MontureRoulement.Etat();
		Ecoute out = new Ecoute();
		Random rnd = new Random(3);
		double d = 0;
		for (int t = 0; t < 400; t++) {
			out.tick = t;
			double turn = t >= 100 && t < 160 ? 4 : 0; // trois secondes de virage serré
			double pitch = t < 300 ? 0.2 * Math.sin(t * 0.05) : 7; // puis une marche
			MontureRoulement.tick(e, fo, d, 0.12, 0.4, turn, 0.4, pitch, 0, MontureRoulement.Sol.AUTRE, 0, 0, rnd, out);
			d += 0.12;
		}
		List<Integer> grince = out.ticks.get(MontureRoulement.Genre.GRINCEMENT);
		assertNotNull(grince);
		assertTrue(grince.get(0) == 100, "au début du virage : " + grince);
		assertTrue(grince.stream().filter(t -> t < 300).allMatch(t -> t >= 100 && t < 160), "seulement pendant le virage : " + grince);
		assertTrue(grince.stream().filter(t -> t < 300).count() <= 3, "pas trop : " + grince);
		assertEquals(List.of(300), out.ticks.get(MontureRoulement.Genre.CHOC), "le choc de la marche");
		assertTrue(grince.contains(303), "puis le bois grince : " + grince);
		assertTrue(out.sons.get(MontureRoulement.Genre.GRINCEMENT).stream().allMatch(MontureRoulement.GRINCEMENTS::contains));
		assertEquals(MontureRoulement.CHOC_BOIS, out.sons.get(MontureRoulement.Genre.CHOC).get(0));
		// une pente douce ne cogne pas ; la locomobile cogne en métal et ne grince pas
		MontureRoulement.Etat l = new MontureRoulement.Etat();
		Ecoute loco = new Ecoute();
		for (int t = 0; t < 200; t++) {
			loco.tick = t;
			double pitch = t < 100 ? t * 0.15 : 15 + (t >= 150 ? 8 : 0);
			MontureRoulement.tick(l, forme("locomobile"), t * 0.1, 0.1, 0.4, t > 20 && t < 60 ? 5 : 0, 0.4, pitch, 0, MontureRoulement.Sol.AUTRE, 0, 0, rnd, loco);
		}
		assertEquals(List.of(150), loco.ticks.get(MontureRoulement.Genre.CHOC));
		assertEquals(MontureRoulement.CHOC_METAL, loco.sons.get(MontureRoulement.Genre.CHOC).get(0));
		assertEquals(0, loco.n(MontureRoulement.Genre.GRINCEMENT));
	}

	/** Les profils n'ont plus les couches au hasard que ces sons remplacent (pas de doublon). */
	@Test
	void lesProfilsNOntPlusDeDoublons() throws IOException {
		for (String id : MontureSoundProfilesTest.PROFILES) {
			JsonObject json = MontureSoundProfilesTest.read(MontureSoundProfilesTest.ASSETS.resolve("vehicles/sounds/" + id + ".json"));
			VehicleSoundProfile p = VehicleSoundProfile.parse(id, json, w -> {
			});
			for (VehicleSoundProfile.Layer l : p.layers()) {
				if (id.equals("monture_animal")) {
					continue;
				}
				assertFalse(l.sound().startsWith("@"), id + "/" + l.id() + " : le sol sous les roues ou les patins est joué au tour de roue");
				assertFalse(l.sound().equals("medievalships:vehicle.steam.exhaust") && l.kind() == VehicleSoundProfile.Kind.RANDOM,
						id + "/" + l.id() + " : l'échappement est calé sur les tours de roue");
				assertFalse(l.id().equals("voile_claque"), id + " : la voile claque selon le vent");
			}
		}
	}

	@Test
	void queDesEvenementsVanilla() {
		for (String s : MontureRoulement.allSounds()) {
			assertTrue(s.startsWith("minecraft:"), s);
		}
	}

	/** Ces événements existent dans le jeu (sous Gradle seulement : le jeu est alors sur le chemin de classes). */
	@Test
	void lesEvenementsExistentDansLeJeu() throws IOException {
		String pool;
		try (InputStream in = MontureRoulementTest.class.getClassLoader().getResourceAsStream("net/minecraft/sound/SoundEvents.class")) {
			pool = in == null ? null : new String(in.readAllBytes(), StandardCharsets.ISO_8859_1);
		}
		Assumptions.assumeTrue(pool != null, "jeu absent du chemin de classes : sons vanilla non vérifiés");
		List<String> missing = new ArrayList<>();
		for (String e : MontureRoulement.allSounds()) {
			String path = e.substring("minecraft:".length());
			String constant = "\u0001" + (char) (path.length() >> 8) + (char) (path.length() & 0xff) + path;
			if (!pool.contains(constant)) {
				missing.add(e);
			}
		}
		assertTrue(missing.isEmpty(), "sons vanilla absents du jeu : " + missing);
	}
}
