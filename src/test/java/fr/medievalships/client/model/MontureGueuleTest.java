package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonParser;

import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;
import fr.medievalships.core.monture.MontureSignal;

/**
 * 1.54.2 (équipe R) : la vie de la gueule ({@link MontureGueule}) : le loup et le smilodon halètent après une course ou par
 * forte chaleur, les animaux à mâchoire bâillent rarement à l'arrêt prolongé, le raptor claque des mâchoires dans une
 * frayeur, le tricératops et la tortue mâchent plus lentement ; la mâchoire reste entre 0 et 25° d'ouverture ; rien de
 * nouveau pour les animaux sans os {@code jaw}.
 */
public class MontureGueuleTest {
	static final Set<String> MACHOIRES = Set.of("chameau_vapeur", "coureur_vapeur", "loup_vapeur", "raptor_mecanique", "smilodon_vapeur",
			"tortue_mecanique", "triceratops_mecanique");
	static final String[] SANS_MACHOIRE = {"cheval_mecanique", "ours_mecanique", "sanglier_mecanique"};
	static final double DT = 0.05, SEED = 5.7;
	/** Une période de la petite ouverture de la mâchoire au repos (l'allure : {@code sin(0,9 t)}) : les moyennes s'y comparent. */
	static final double PERIODE = 2 * Math.PI / 0.9;

	static MontureRigTest.Loaded reel(String id) throws IOException {
		MontureFiche f = MontureFiche.parse(id, Files.readString(MontureRigCuesTest.FICHES.resolve(id + ".json"), StandardCharsets.UTF_8));
		return MontureRigTest.load(f,
				JsonParser.parseString(Files.readString(MontureRigCuesTest.MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8)).getAsJsonObject());
	}

	static List<String> fiches() throws IOException {
		List<String> ids = new ArrayList<>();
		try (var files = Files.list(MontureRigCuesTest.FICHES)) {
			for (Path p : files.sorted().toList()) {
				ids.add(p.getFileName().toString().replace(".json", ""));
			}
		}
		return ids;
	}

	/** Une monture qui court, s'arrête, se repose, image par image (20 par seconde), sa mémoire des pieds avancée. */
	static final class Course {
		final MontureRigTest.Loaded l;
		final MontureRig.State s = new MontureRig.State();
		final BbModel.Pose pose;
		double t = 1, dist, phase;

		Course(MontureRigTest.Loaded l) {
			this.l = l;
			this.pose = l.model().newPose();
			s.seed = SEED;
		}

		void image(double ratio) {
			t += DT;
			s.time = t;
			s.ratio = ratio;
			s.speed = 0.4 * ratio;
			dist += s.speed * 20 * DT;
			phase += 2 * ratio * DT;
			s.distance = dist;
			s.phase = phase;
			s.rest = ratio > 0 ? 0 : s.rest + DT;
			l.rig().advance(s);
		}

		/** L'ouverture de la mâchoire à cette image (degrés, positive ouverte). */
		double ouverture() {
			pose.reset();
			l.rig().pose(pose, s);
			BbModel.Bone jaw = l.model().bonesByName.get("jaw");
			assertEquals(0, pose.rot[jaw.index][1], 0);
			assertEquals(0, pose.rot[jaw.index][2], 0);
			return -pose.rot[jaw.index][0];
		}

		/** Pendant {@code secondes} à {@code ratio} : {moyenne, min, max} de l'ouverture. */
		double[] pendant(double secondes, double ratio) {
			double sum = 0, min = 99, max = -99;
			int n = 0;
			for (double k = 0; k < secondes - 1e-9; k += DT) {
				image(ratio);
				double o = ouverture();
				sum += o;
				min = Math.min(min, o);
				max = Math.max(max, o);
				n++;
			}
			return new double[] {sum / n, min, max};
		}
	}

	/** L'ouverture de la mâchoire (degrés) que donnent les seules réactions, sur une pose au repos. */
	static double reaction(MontureRigTest.Loaded l, MontureRig.State d) {
		BbModel.Pose c = l.model().newPose();
		c.reset();
		l.rig().poseCues(c, d);
		return -c.rot[l.model().bonesByName.get("jaw").index][0];
	}

	static MontureRig.State cue(MontureSignal sig, double age) {
		MontureRig.State d = new MontureRig.State();
		d.seed = SEED;
		d.time = 3;
		d.cue = sig.ordinal();
		d.cueAge = age;
		d.cueTicks = sig.seconds * 20;
		return d;
	}

	@Test
	void chaqueAnimalSaGueule() throws IOException {
		for (String id : fiches()) {
			MontureRigTest.Loaded l = reel(id);
			MontureGueule g = l.rig().gueule();
			assertEquals(MACHOIRES.contains(id), g != null, id + " : une gueule si et seulement si un animal à mâchoire");
			if (g == null) {
				continue;
			}
			assertEquals(id.equals("loup_vapeur") || id.equals("smilodon_vapeur"), g.halete, id + " halète ?");
			assertEquals(id.equals("raptor_mecanique"), g.claque, id + " claque ?");
			boolean lent = id.equals("triceratops_mecanique") || id.equals("tortue_mecanique");
			assertEquals(lent ? MontureGueule.LENT : 1, g.mastication, 0, id + " mâche");
		}
	}

	@Test
	void leLoupEtLeSmilodonHaletentApresUneCourse() throws IOException {
		for (String id : new String[] {"loup_vapeur", "smilodon_vapeur", "chameau_vapeur"}) {
			Course c = new Course(reel(id));
			c.pendant(1, 0);
			double[] avant = c.pendant(PERIODE, 0);
			c.pendant(10, 1); // un galop de dix secondes
			assertTrue(c.s.pieds.effort() > 0.7, id + " essoufflé");
			double[] apres = c.pendant(PERIODE, 0);
			c.pendant(60, 0);
			double[] repose = c.pendant(PERIODE, 0);
			String msg = String.format("%s : avant %.2f°, après la course %.2f° (%.2f..%.2f), une minute plus tard %.2f°", id, avant[0], apres[0], apres[1],
					apres[2], repose[0]);
			System.out.println(msg);
			if (id.equals("chameau_vapeur")) {
				// une mâchoire, mais il ne halète pas
				assertEquals(avant[0], apres[0], 0.5, msg);
				continue;
			}
			assertTrue(avant[0] < 1.5, msg);
			assertTrue(apres[0] > 4.5, "la bouche entrouverte : " + msg);
			assertTrue(apres[1] > 2.5 && apres[2] - apres[1] > 3, "un petit rythme : " + msg);
			assertTrue(apres[2] <= MontureGueule.HALETE + MontureGueule.HALETE_RYTHME + 1e-3, "entrouverte, pas plus : " + msg);
			assertTrue(repose[0] < 1.5, "il a repris son souffle : " + msg);
		}
	}

	@Test
	void parForteChaleurIlsHaletent() throws IOException {
		for (String id : MACHOIRES) {
			Course froid = new Course(reel(id)), chaud = new Course(reel(id));
			chaud.s.chaleur = 1;
			froid.pendant(1, 0);
			chaud.pendant(1, 0);
			double[] f = froid.pendant(PERIODE, 0), c = chaud.pendant(PERIODE, 0);
			if (id.equals("loup_vapeur") || id.equals("smilodon_vapeur")) {
				assertTrue(c[0] > 3.5 && f[0] < 1.5, id + " : " + f[0] + " → " + c[0]);
			} else {
				assertEquals(f[0], c[0], 0, id + " ne halète pas");
			}
		}
		assertEquals(0, MontureGueule.chaleur(0.8), 0, "la plaine");
		assertEquals(0, MontureGueule.chaleur(0.95), 0, "la jungle");
		assertEquals(1, MontureGueule.chaleur(2.0), 0, "le désert");
		assertEquals(0, MontureGueule.chaleur(-0.5), 0, "la neige");
		assertEquals(0, MontureGueule.chaleur(Double.NaN), 0);
		assertEquals(0, MontureGueule.haletement(0, 0), 0);
		assertEquals(1, MontureGueule.haletement(1, 0), 0);
		assertEquals(MontureGueule.CHALEUR_PART, MontureGueule.haletement(0, 1), 1e-12);
	}

	@Test
	void unBaillementRareALArretProlonge() {
		double total = 0;
		for (int i = 0; i < 20; i++) {
			double seed = i * 1.37 - 4;
			assertEquals(0, MontureGueule.baille(MontureGueule.BAILLE_APRES, seed), 0);
			assertEquals(0, MontureGueule.baille(MontureGueule.BAILLE_APRES + 1e-6, seed), 0, "jamais en cours de route");
			int baillements = 0;
			double prev = 0, temps = 0, saut = 0;
			for (double r = 0; r < 3600; r += DT) {
				double b = MontureGueule.baille(r, seed);
				assertTrue(b >= 0 && b <= 1);
				if (b > 0 && prev == 0) {
					baillements++;
				}
				saut = Math.max(saut, Math.abs(b - prev));
				temps += b > 0 ? DT : 0;
				prev = b;
			}
			assertTrue(baillements >= 5 && baillements <= 60, seed + " : " + baillements + " bâillements en une heure");
			assertTrue(temps / 3600 < 0.05, "rare : " + temps + " s en une heure");
			assertTrue(saut < 0.1, "il s'ouvre et se ferme sans à-coup : " + saut);
			total += baillements;
		}
		System.out.println("bâillements par heure d'arrêt, en moyenne : " + total / 20);
	}

	@Test
	void lesAnimauxAMachoireBaillent() throws IOException {
		double pic = Double.NaN;
		for (double r = MontureGueule.BAILLE_APRES; r < 3600 && Double.isNaN(pic); r += DT) {
			if (MontureGueule.baille(r, SEED) == 1) {
				pic = r;
			}
		}
		assertFalse(Double.isNaN(pic));
		for (String id : MACHOIRES) {
			Course c = new Course(reel(id));
			c.s.idle = true;
			c.s.rest = pic;
			double o = c.ouverture();
			assertTrue(o >= MontureGueule.BAILLE - 1e-3 && o <= MontureRig.HEAD_MAX + 1e-3, id + " bâille : " + o + "°");
			// pas de bâillement en mouvement, ni sans la vie au repos
			c.s.idle = false;
			assertTrue(c.ouverture() < MontureGueule.BAILLE - 5, id);
		}
	}

	@Test
	void leRaptorClaqueDesMachoires() throws IOException {
		MontureRigTest.Loaded raptor = reel("raptor_mecanique"), coureur = reel("coureur_vapeur");
		for (MontureSignal sig : new MontureSignal[] {MontureSignal.PEUR, MontureSignal.ECART}) {
			int coups = 0;
			double prev = 0, montee = 0, max = 0;
			for (double age = 0; age < 30; age += 0.25) {
				double r = reaction(raptor, cue(sig, age)), k = reaction(coureur, cue(sig, age));
				// le coureur, la même allure d'oiseau, ne claque pas
				assertTrue(r >= k - 1e-4, sig + " " + age + " : " + r + " < " + k);
				if (age >= MontureGueule.CLAQUE_FIN) {
					assertEquals(k, r, 1e-4, sig + " : fini à " + age);
				}
				if (r > prev) {
					montee = r;
				} else if (r < prev && montee > 15) {
					coups++;
					montee = 0;
				}
				max = Math.max(max, r);
				prev = r;
			}
			assertEquals(2, coups, sig + " : deux coups secs");
			assertTrue(max <= MontureRig.HEAD_MAX, sig + " : " + max);
		}
		assertEquals(0, MontureGueule.claque(0), 0);
		assertEquals(MontureGueule.CLAQUE, MontureGueule.claque(3), 1e-9);
		assertEquals(0, MontureGueule.claque(MontureGueule.CLAQUE_FIN), 0);
		assertEquals(0, MontureGueule.claque(-1), 0);
	}

	/** Le nombre de coups de mâchoire (ses ouvertures les plus grandes, au-delà de {@code seuil} degrés) d'une suite. */
	static int coups(double[] o, double seuil) {
		int n = 0;
		for (int i = 1; i + 1 < o.length; i++) {
			if (o[i] > seuil && o[i] >= o[i - 1] && o[i] > o[i + 1]) {
				n++;
			}
		}
		return n;
	}

	@Test
	void leTriceratopsEtLaTortueMachentLentement() throws IOException {
		MontureRigTest.Loaded chameau = reel("chameau_vapeur");
		int[] mange = new int[2], broute = new int[2];
		for (String id : new String[] {"triceratops_mecanique", "tortue_mecanique"}) {
			MontureRigTest.Loaded l = reel(id);
			// en mangeant : la même réaction, la même durée
			for (int a = 0; a < 2; a++) {
				MontureRigTest.Loaded x = a == 0 ? l : chameau;
				double[] o = new double[48 * 10];
				for (int i = 0; i < o.length; i++) {
					o[i] = reaction(x, cue(MontureSignal.MANGE, i * 0.1));
				}
				mange[a] = coups(o, 0.5);
			}
			// en broutant, au repos : la même vie au repos (la même graine), mais pas la même cadence
			for (int a = 0; a < 2; a++) {
				MontureRigTest.Loaded x = a == 0 ? l : chameau;
				double[] o = new double[(int) (300 / 0.02)];
				for (int i = 0; i < o.length; i++) {
					MontureRig.State d = new MontureRig.State();
					d.seed = SEED;
					d.idle = true;
					d.rest = 3 + i * 0.02;
					d.time = d.rest;
					o[i] = reaction(x, d);
				}
				broute[a] = coups(o, 0.3);
			}
			System.out.printf("%s : %d coups en mangeant (chameau %d), %d en broutant (chameau %d)%n", id, mange[0], mange[1], broute[0], broute[1]);
			assertTrue(mange[0] >= 2 && mange[0] <= 0.55 * mange[1], id + " mange : " + mange[0] + " contre " + mange[1]);
			assertTrue(broute[0] >= 2 && broute[0] <= 0.6 * broute[1], id + " broute : " + broute[0] + " contre " + broute[1]);
		}
	}

	@Test
	void laMachoireResteEntre0Et25() throws IOException {
		for (String id : MACHOIRES) {
			Course c = new Course(reel(id));
			c.s.idle = true;
			c.s.chaleur = 1;
			double max = 0;
			MontureSignal[] cues = {MontureSignal.EPERON, MontureSignal.PEUR, MontureSignal.ECART, MontureSignal.REFUS, MontureSignal.MANGE};
			for (int i = 0; i < 20 * 600; i++) {
				double sec = i * DT;
				double ratio = sec < 8 ? 1 : sec < 12 ? 0.5 : 0;
				c.s.elan = sec < 8 ? 1 : 0;
				int k = (int) (sec / 2.5);
				if (sec < 40 && sec - k * 2.5 < DT) {
					MontureSignal sig = cues[k % cues.length];
					c.s.cue = sig.ordinal();
					c.s.cueTicks = sig.seconds * 20;
					c.s.cueAge = 0;
				} else {
					c.s.cueAge += 1;
				}
				c.s.fear = MontureSignal.of(c.s.cue).fright() ? Math.max(0, 1 - c.s.cueAge / c.s.cueTicks) : 0;
				c.image(ratio);
				double o = c.ouverture();
				assertTrue(o >= -1e-4 && o <= MontureRig.HEAD_MAX + 1e-4, id + " à " + sec + " s : " + o + "°");
				max = Math.max(max, o);
			}
			assertTrue(max > 20, id + " : " + max);
		}
	}

	@Test
	void rienDeNouveauSansMachoire() throws IOException {
		for (String id : SANS_MACHOIRE) {
			MontureRigTest.Loaded l = reel(id);
			assertNull(l.rig().gueule(), id);
			assertNull(l.model().bonesByName.get("jaw"), id);
			// la chaleur ne change rien, au bit près, en course comme au repos
			Course a = new Course(l), b = new Course(reel(id));
			a.s.idle = b.s.idle = true;
			b.s.chaleur = 1;
			for (int i = 0; i < 20 * 120; i++) {
				double ratio = i < 200 ? 1 : 0;
				a.image(ratio);
				b.image(ratio);
				a.pose.reset();
				b.pose.reset();
				a.l.rig().pose(a.pose, a.s);
				b.l.rig().pose(b.pose, b.s);
				for (BbModel.Bone bone : l.model().bones) {
					for (int x = 0; x < 3; x++) {
						assertEquals(a.pose.rot[bone.index][x], b.pose.rot[bone.index][x], 0f, id + " " + bone.name);
						assertEquals(a.pose.pos[bone.index][x], b.pose.pos[bone.index][x], 0f, id + " " + bone.name);
					}
				}
			}
		}
		// les véhicules non plus
		assertNull(reel("locomobile").rig().gueule());
		assertNotNull(reel("loup_vapeur").rig().gueule());
	}

	@Test
	void lesBetesDAttelageOntChaudAussi() {
		MontureRig.State a = new MontureRig.State(), b = new MontureRig.State();
		a.chaleur = 0.7;
		b.copyFrom(a);
		assertEquals(0.7, b.chaleur, 0);
	}

	// ------------------------------------------------------------------ 1.54.5 (R11) : les captures de la tête

	@Test
	void lePleinDuProchainBaillement() {
		double plateau = (MontureGueule.PLEIN_FIN - MontureGueule.PLEIN_DEBUT) * MontureGueule.BAILLE_DUREE;
		assertEquals(0.8, plateau, 1e-9, "16 ticks grand ouverts");
		for (int i = 0; i < 40; i++) {
			double seed = i * 2.43 - 7;
			for (double depuis : new double[] {0, MontureGueule.BAILLE_APRES + 1, 33.3, 120, 900}) {
				double plein = MontureGueule.pleinBaillement(depuis, seed);
				assertFalse(Double.isNaN(plein), seed + " / " + depuis);
				assertTrue(plein >= depuis && plein > MontureGueule.BAILLE_APRES, seed + " / " + depuis + " : " + plein);
				assertEquals(1, MontureGueule.baille(plein + 1e-6, seed), 0, "grand ouverte au plein");
				assertEquals(1, MontureGueule.baille(plein + plateau / 2, seed), 0, "et au milieu du plateau (la capture)");
				assertEquals(1, MontureGueule.baille(plein + plateau - 1e-6, seed), 0, "jusqu'au bout du plateau");
				assertTrue(MontureGueule.baille(plein - 0.05, seed) < 1, "le plateau commence là");
				assertTrue(MontureGueule.baille(plein + plateau + 0.05, seed) < 1, "et finit là");
				// c'est bien le premier plateau qui commence après « depuis »
				double prev = MontureGueule.baille(depuis, seed);
				for (double r = depuis + DT; r < plein - DT; r += DT) {
					double b = MontureGueule.baille(r, seed);
					assertFalse(b == 1 && prev < 1, seed + " / " + depuis + " : un plateau à " + r + " avant " + plein);
					prev = b;
				}
			}
		}
	}

	@Test
	void laGraineDUneMonture() {
		assertEquals(0, MontureRig.seed(0), 0);
		assertEquals(97, MontureRig.seed(0xFFFF), 1e-12);
		assertEquals(97, MontureRig.seed(-1L), 1e-12, "seuls les 16 bits bas comptent");
		assertEquals(0, MontureRig.seed(0x7ABC0000L), 0);
		assertEquals(MontureRig.seed(0x1234), MontureRig.seed(0x55551234L), 0);
		for (long b = 0; b <= 0xFFFF; b += 977) {
			double s = MontureRig.seed(b);
			assertTrue(s >= 0 && s <= 97, b + " : " + s);
			assertTrue(MontureRig.seed(b + 1) > s, "croissante sur les bits bas");
		}
	}

	@Test
	void laTeteDeChaqueAnimalPourLesCaptures() throws IOException {
		int animaux = 0;
		for (String id : fiches()) {
			MontureFiche f = MontureFiche.parse(id, Files.readString(MontureRigCuesTest.FICHES.resolve(id + ".json"), StandardCharsets.UTF_8));
			MontureModelInfo info = MontureModelInfo.of(
					JsonParser.parseString(Files.readString(MontureRigCuesTest.MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8)).getAsJsonObject(),
					f.echelle());
			assertNotNull(info, id);
			double[] h = info.headBounds();
			assertEquals(info.has("head"), h != null, id + " : une tête à cadrer si et seulement si un os head");
			if (f.sorte().vehicule()) {
				continue;
			}
			animaux++;
			assertNotNull(h, id + " : un animal a une tête");
			double[] b = info.bounds(), body = info.bodyBounds();
			for (int i = 0; i < 3; i++) {
				assertTrue(h[i] < h[i + 3], id + " : une tête qui a un volume");
				assertTrue(h[i] >= b[i] - 1e-9 && h[i + 3] <= b[i + 3] + 1e-9, id + " : dans l'encombrement du modèle");
			}
			double hz = (h[2] + h[5]) / 2, cz = (body[2] + body[5]) / 2;
			assertTrue(hz > cz, id + " : la tête devant le milieu du corps (" + hz + " / " + cz + ")");
			assertTrue(h[4] > f.hauteur() * 0.3, id + " : la tête n'est pas au ras du sol (" + h[4] + ")");
			assertTrue(Math.abs(h[0] + h[3]) < 0.2, id + " : la tête dans l'axe");
			if (MACHOIRES.contains(id)) {
				assertTrue(info.has("jaw"), id);
			}
			info.headBounds()[0] = 99;
			assertEquals(h[0], info.headBounds()[0], 0, "une copie : on ne change pas la tête du modèle");
			System.out.printf(java.util.Locale.ROOT, "tête %s : x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f%n", id, h[0], h[3], h[1], h[4], h[2], h[5]);
		}
		assertEquals(MACHOIRES.size() + SANS_MACHOIRE.length, animaux, "tous les animaux");
	}
}
