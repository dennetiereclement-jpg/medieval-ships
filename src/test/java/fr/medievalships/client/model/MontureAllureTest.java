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

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;

/**
 * 1.51.0 (équipe R) : les allures des montures ({@link MontureAllure}) sur les dix animaux livrés : un pied posé ne glisse
 * pas (il recule à la vitesse du sol), il touche le sol sans s'y enfoncer, les appuis suivent l'allure (pas à quatre temps,
 * trot en diagonales, amble du chameau, bipède, galop avec suspension), les os restent dans leurs bornes, la pose ne saute
 * jamais d'une image à l'autre (départ, galop, freinage, demi-tour sur place, recul, saut), l'arrêt revient au repos, et les
 * bruits de pas tombent sur les appuis.
 */
public class MontureAllureTest {
	static final Path FICHES = Path.of("src/main/resources/data/medievalships/montures");
	static final Path MODELS = Path.of("src/main/resources/assets/medievalships/models/entity/montures");
	static final String[] ANIMAUX = {"cheval_mecanique", "sanglier_mecanique", "loup_vapeur", "smilodon_vapeur", "ours_mecanique", "triceratops_mecanique",
			"chameau_vapeur", "raptor_mecanique", "coureur_vapeur", "tortue_mecanique"};
	/** Le pas de temps des essais (secondes) : 120 images par seconde. */
	static final double DT = 1 / 120.0;

	record Bete(MontureFiche fiche, MontureModelInfo info, BbModel model, MontureRig rig) {
		double walk() {
			return MontureAllure.walkRatio(fiche);
		}

		double stride(double ratio) {
			return rig.moteur().stride(ratio, walk());
		}
	}

	static Bete bete(String id) throws IOException {
		MontureFiche f = MontureFiche.parse(id, Files.readString(FICHES.resolve(id + ".json"), StandardCharsets.UTF_8));
		JsonObject json = JsonParser.parseString(Files.readString(MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8)).getAsJsonObject();
		MontureModelInfo info = MontureModelInfo.of(json, f.echelle());
		MontureRig.prepare(json);
		BbModel m = new BbModel(json, null, null);
		MontureRig rig = new MontureRig(m, f, b -> info.wheelRadius(b, 0.4));
		assertNotNull(rig.moteur(), id);
		assertTrue(rig.moteur().hasLegs(), id + " : des pattes");
		return new Bete(f, info, m, rig);
	}

	static List<Bete> betes() throws IOException {
		List<Bete> out = new ArrayList<>();
		for (String id : ANIMAUX) {
			out.add(bete(id));
		}
		return out;
	}

	/** Une monture qui roule à une vitesse (blocs par tick), comme le client : la phase avance de la distance / la foulée. */
	static final class Course {
		final Bete b;
		final MontureRig.State s = new MontureRig.State();
		final BbModel.Pose pose;
		double t, dist, phase, turnS;

		Course(Bete b) {
			this.b = b;
			pose = b.model().newPose();
			s.walkRatio = b.walk();
			s.seed = 1.7;
		}

		/** Une image de plus à cette vitesse (blocs par tick, signée), ce virage (degrés par tick), en l'air (0..1). */
		void step(double speed, double turn, double air) {
			double ratio = Math.min(1, Math.abs(speed) * 20 / b.fiche().vitesse().course());
			double stride = b.stride(ratio);
			t += DT;
			dist += speed * DT * 20;
			// le virage lissé comme le client le lisse (un quart par tick)
			turnS += (turn - turnS) * (1 - Math.pow(0.75, DT * 20));
			phase += MontureAllure.phaseStep(speed, turnS, stride, b.rig().moteur().reach()) * DT * 20;
			s.time = t;
			s.distance = dist;
			s.speed = speed;
			s.ratio = ratio;
			s.turn = turnS;
			s.phase = phase;
			s.stride = stride;
			s.air = air;
			b.rig().advance(s);
			pose.reset();
			b.rig().pose(pose, s);
		}
	}

	/** Un pied posé recule exactement à la vitesse du sol : sa position dans le monde ne bouge presque pas. */
	@Test
	void unPiedPoseNeGlissePas() throws IOException {
		double[] o = new double[3];
		for (Bete b : betes()) {
			MontureAllure.Moteur mo = b.rig().moteur();
			for (double ratio : new double[] {b.walk(), b.walk() + 0.4 * (1 - b.walk()), 1}) {
				Course c = new Course(b);
				double v = ratio * b.fiche().vitesse().course() / 20;
				double[] last = new double[4];
				int[] lastMode = {-1, -1, -1, -1};
				double slip = 0, travel = 0, deepest = 0;
				for (int k = 0; k < 600; k++) {
					double before = c.dist;
					c.step(v, 0, 0);
					boolean measure = k > 240;
					for (int i = 0; i < 4; i++) {
						if (!mo.foot(c.pose, i, o)) {
							continue;
						}
						double wz = o[2] - c.dist * mo.k16;
						int mode = c.s.pieds.mode[i];
						if (measure && mode == 0 && lastMode[i] == 0) {
							slip += Math.abs(wz - last[i]);
							travel += Math.abs(c.dist - before) * mo.k16;
							mo.sole(c.pose, i, o);
							deepest = Math.min(deepest, o[1] - mo.ground(i));
						}
						last[i] = wz;
						lastMode[i] = mode;
					}
				}
				assertTrue(travel > 1, b.fiche().id() + " : des appuis mesurés");
				double rate = slip / travel;
				assertTrue(rate < 0.12, String.format("%s à %.2f : un pied posé glisse de %.1f %% du chemin parcouru", b.fiche().id(), ratio, rate * 100));
				assertTrue(deepest > -1.6, String.format("%s à %.2f : un pied s'enfonce de %.2f px", b.fiche().id(), ratio, -deepest));
			}
		}
	}

	/** Les séquences d'appuis des allures : pas à quatre temps latéral, trot en diagonales, amble, bipède, galop suspendu. */
	@Test
	void lesAppuisSuiventLAllure() {
		MontureAllure.Style cheval = MontureAllure.Style.CHEVAL;
		double w = 0.4;
		// au pas : quatre poses par cycle, une à la fois, dans l'ordre arrière gauche, avant gauche, arrière droit, avant droit
		List<Integer> order = new ArrayList<>();
		double from = 0;
		for (int k = 1; k <= 1000; k++) {
			double ph = k / 1000.0;
			int td = MontureAllure.touchdowns(cheval, w * 0.9, w, from, ph);
			assertTrue(Integer.bitCount(td) <= 1, "au pas, une patte se pose à la fois");
			if (td != 0) {
				order.add(Integer.numberOfTrailingZeros(td));
			}
			from = ph;
		}
		assertEquals(4, order.size(), "quatre temps au pas : " + order);
		int start = order.indexOf(2);
		int[] expect = {2, 0, 3, 1};
		for (int k = 0; k < 4; k++) {
			assertEquals(expect[k], order.get((start + k) % 4), "séquence latérale du pas : " + order);
		}
		// au trot : les diagonales ensemble (avant gauche avec arrière droit)
		assertDiagonal(cheval, w + 0.3 * (1 - w), w, 0b1001, 0b0110);
		// la tortue rame en diagonale ; le chameau va l'amble (avant gauche avec arrière gauche)
		assertDiagonal(MontureAllure.Style.TORTUE, 0.5, 0.4, 0b1001, 0b0110);
		assertDiagonal(MontureAllure.Style.CHAMEAU, 0.43 + 0.3 * 0.57, 0.43, 0b0101, 0b1010);
		// le bipède : gauche, droite
		int left = 0, right = 0;
		from = 0;
		for (int k = 1; k <= 300; k++) {
			double ph = k / 100.0;
			int td = MontureAllure.touchdowns(MontureAllure.Style.OISEAU, 0.5, 0.36, from, ph);
			left += td & 1;
			right += (td >> 1) & 1;
			assertEquals(0, td & ~3, "un bipède n'a que deux pattes");
			from = ph;
		}
		assertEquals(3, left);
		assertEquals(3, right);
		// au galop : un temps de suspension (aucun pied au sol) ; le loup en a deux (galop rotatoire)
		assertTrue(suspensions(cheval, 1, w) >= 1, "le cheval au galop quitte le sol");
		assertTrue(suspensions(MontureAllure.Style.CANIDE, 1, w) >= 2, "le loup au galop rotatoire quitte deux fois le sol");
		// au pas : jamais moins de deux pieds au sol
		for (double ph = 0; ph < 1; ph += 0.005) {
			assertTrue(Integer.bitCount(MontureAllure.contacts(cheval, w * 0.9, w, ph)) >= 2, "au pas, deux pieds au moins au sol");
		}
	}

	private static void assertDiagonal(MontureAllure.Style st, double ratio, double w, int pairA, int pairB) {
		double from = 0;
		int beats = 0;
		for (int k = 1; k <= 1000; k++) {
			double ph = k / 1000.0;
			int td = MontureAllure.touchdowns(st, ratio, w, from, ph);
			if (td != 0) {
				assertTrue(td == pairA || td == pairB, st + " : " + Integer.toBinaryString(td));
				beats++;
			}
			from = ph;
		}
		assertEquals(2, beats, st + " : deux temps par cycle");
	}

	private static int suspensions(MontureAllure.Style st, double ratio, double w) {
		int n = 0;
		boolean wasAir = MontureAllure.contacts(st, ratio, w, 0) == 0;
		for (double ph = 0.002; ph < 1.0001; ph += 0.002) {
			boolean air = MontureAllure.contacts(st, ratio, w, ph) == 0;
			if (air && !wasAir) {
				n++;
			}
			wasAir = air;
		}
		return n;
	}

	/** Un scénario complet : départ, galop, freinage, arrêt, demi-tour sur place, recul, saut ; bornes et continuité. */
	@Test
	void lesOsRestentBornesEtLaPoseNeSautePas() throws IOException {
		for (Bete b : betes()) {
			Course c = new Course(b);
			double top = b.fiche().vitesse().course() / 20;
			float[][] prev = null;
			for (int k = 0; k < 120 * 16; k++) {
				double tt = k * DT;
				double speed, turn = 0, air = 0;
				if (tt < 6) {
					speed = top * Math.min(1, tt / 5);
				} else if (tt < 8) {
					speed = top * Math.max(0, 1 - (tt - 6) / 1.2);
					turn = 3;
				} else if (tt < 10) {
					speed = 0;
				} else if (tt < 12) {
					speed = 0;
					turn = 8;
				} else if (tt < 14) {
					speed = -0.06;
				} else {
					speed = -0.06 + (top * 0.6 + 0.06) * Math.min(1, (tt - 14) / 0.8);
					air = tt > 14.5 && tt < 15.1 ? Math.sin(Math.PI * (tt - 14.5) / 0.6) : 0;
				}
				c.step(speed, turn, air);
				for (BbModel.Bone bone : b.model().bones) {
					double lim = MontureRigTest.limit(bone.name);
					for (int a = 0; a < 3; a++) {
						float r = c.pose.rot[bone.index][a];
						assertFalse(Float.isNaN(r) || Float.isNaN(c.pose.pos[bone.index][a]), b.fiche().id() + " " + bone.name);
						if (!Double.isNaN(lim)) {
							assertTrue(Math.abs(r) <= lim + 1e-3, b.fiche().id() + " : " + bone.name + " à " + r + "° (borne " + lim + ")");
						}
						assertTrue(Math.abs(c.pose.pos[bone.index][a]) <= 2.5, b.fiche().id() + " : " + bone.name + " déplacé");
					}
					if (prev != null && (bone.name.startsWith("leg_") || bone.name.equals("body"))) {
						// une articulation tourne au plus de 3000°/s (25° par image à 120 images par seconde)
						double maxStep = bone.name.equals("body") ? 3 : 25.5;
						for (int a = 0; a < 3; a++) {
							double d = Math.abs(c.pose.rot[bone.index][a] - prev[bone.index][a]);
							assertTrue(d <= maxStep, String.format("%s à %.2f s : %s saute de %.1f° d'une image à l'autre", b.fiche().id(), tt, bone.name, d));
						}
					}
				}
				if (prev == null) {
					prev = new float[c.pose.rot.length][3];
				}
				for (int i = 0; i < prev.length; i++) {
					System.arraycopy(c.pose.rot[i], 0, prev[i], 0, 3);
				}
			}
		}
	}

	/** À l'arrêt, le dernier pied en l'air se pose, les pieds de travers se replacent : la monture revient au repos. */
	@Test
	void lArretRevientAuRepos() throws IOException {
		for (Bete b : betes()) {
			Course c = new Course(b);
			double top = b.fiche().vitesse().course() / 20;
			for (int k = 0; k < 120 * 3; k++) {
				c.step(top * 0.7, 0, 0);
			}
			for (int k = 0; k < 120 * 6; k++) {
				c.step(0, 0, 0);
			}
			MontureAllure.Pieds p = c.s.pieds;
			for (int i = 0; i < MontureAllure.legs(b.rig().moteur().style()); i++) {
				assertEquals(0, p.mode[i], b.fiche().id() + " : la patte " + i + " est posée");
				double off = Math.hypot(p.dz[i], p.dx[i]);
				assertTrue(off <= 0.08 * b.rig().moteur().legPx + 1e-6, b.fiche().id() + " : la patte " + i + " reste de travers de " + off + " px");
			}
			for (String n : new String[] {"leg_fl", "leg_fr", "leg_bl", "leg_br", "leg_l", "leg_r"}) {
				BbModel.Bone bone = b.model().bonesByName.get(n);
				if (bone != null) {
					assertTrue(Math.abs(c.pose.rot[bone.index][0]) < 6, b.fiche().id() + " : " + n + " à " + c.pose.rot[bone.index][0] + "° au repos");
				}
			}
		}
	}

	/** Le demi-tour sur place fait piétiner (la phase avance, des pieds se lèvent), et le pied posé suit le sol qui tourne. */
	@Test
	void leDemiTourSurPlacePietine() throws IOException {
		Bete b = bete("cheval_mecanique");
		Course c = new Course(b);
		boolean lifted = false;
		for (int k = 0; k < 120 * 3; k++) {
			c.step(0, 8, 0);
			for (int i = 0; i < 4; i++) {
				lifted |= c.s.pieds.mode[i] == 1;
			}
		}
		assertTrue(c.phase > 1, "la phase avance en tournant sur place : " + c.phase);
		assertTrue(lifted, "les pieds se lèvent");
	}

	/** Les foulées : tirées des pattes du modèle, plus longues aux allures vives ; le modèle lit la longueur des pattes. */
	@Test
	void lesFouleesViennentDesPattes() throws IOException {
		for (Bete b : betes()) {
			double walk = b.stride(b.walk()), gallop = b.stride(1);
			assertTrue(walk > 0.2 && gallop > walk, b.fiche().id() + " : foulées " + walk + " / " + gallop);
			// la cadence reste vivante sans être frénétique (cycles par seconde)
			double hz = b.fiche().vitesse().course() / gallop;
			assertTrue(hz > 0.8 && hz < 7, b.fiche().id() + " : " + hz + " foulées par seconde au galop");
			assertEquals(b.info().legLength(), b.rig().moteur().legLength(), 0.35 * b.info().legLength(), b.fiche().id() + " : la longueur des pattes");
			assertTrue(b.info().legSlack() >= 1, b.fiche().id());
		}
		Bete cheval = bete("cheval_mecanique");
		assertEquals(21.4 / 16, cheval.info().legLength(), 0.15, "le cheval : 21,4 px de la hanche au sabot");
		// sans modèle : la foulée tirée de la hauteur de la fiche
		assertTrue(MontureRig.stride(cheval.fiche(), 1) > MontureRig.stride(cheval.fiche(), 0.1));
	}

	/** Les bruits de pas : quatre au pas d'un quadrupède, deux temps au trot, sur les mêmes phases que les pieds posés. */
	@Test
	void lesPasTombentSurLesAppuis() throws IOException {
		Bete b = bete("cheval_mecanique");
		MontureFiche f = b.fiche();
		int walk = 0, trot = 0;
		double w = b.walk();
		for (int k = 1; k <= 200; k++) {
			double ph = k / 100.0, prev = (k - 1) / 100.0;
			walk += Integer.bitCount(MontureRig.touchdowns(f, w * 0.9, prev, ph));
			trot += Integer.bitCount(MontureRig.touchdowns(f, w + 0.3 * (1 - w), prev, ph));
		}
		assertEquals(8, walk, "quatre pas par cycle au pas");
		assertEquals(8, trot, "deux battues de deux pieds par cycle au trot");
		// chaque pose de pied est un pied qui vient d'arriver au sol
		for (double ph = 0.003; ph < 3; ph += 0.003) {
			int td = MontureRig.touchdowns(f, 0.3, ph - 0.003, ph);
			int now = MontureRig.contacts(f, 0.3, ph);
			assertEquals(td, td & now, "un pied qui se pose est au sol");
		}
		// en reculant ou à l'arrêt, pas de temps qui saute : rien ne se pose si la phase ne bouge pas
		assertEquals(0, MontureRig.touchdowns(f, 0.3, 1.2, 1.2));
		// le volume : plus fort au galop, plus lourd pour les lourds
		assertTrue(MontureAllure.stepVolume(MontureAllure.Style.CHEVAL, 1, w) > MontureAllure.stepVolume(MontureAllure.Style.CHEVAL, 0.2, w));
		assertTrue(MontureAllure.stepVolume(MontureAllure.Style.LOURD, 0.3, w) > MontureAllure.stepVolume(MontureAllure.Style.CHEVAL, 0.3, w));
		assertTrue(MontureAllure.stepPitch(MontureAllure.Style.OURS) < MontureAllure.stepPitch(MontureAllure.Style.CHEVAL));
	}

	/** La table des familles : chaque animal livré a la sienne, une fiche inconnue prend celle de son allure. */
	@Test
	void chaqueFicheASonAllure() throws IOException {
		assertEquals(MontureAllure.Style.CHAMEAU, bete("chameau_vapeur").rig().moteur().style());
		assertEquals(MontureAllure.Style.OISEAU, bete("raptor_mecanique").rig().moteur().style());
		assertEquals(MontureAllure.Style.TORTUE, bete("tortue_mecanique").rig().moteur().style());
		MontureFiche inconnue = MontureFiche.parse("autre_mod", "{\"sorte\": \"animal\", \"allure\": \"bipede\"}");
		assertEquals(MontureAllure.Style.OISEAU, MontureAllure.style(inconnue));
		MontureFiche lourde = MontureFiche.parse("autre_mod", "{\"sorte\": \"animal\", \"allure\": \"lourd\"}");
		assertEquals(MontureAllure.Style.LOURD, MontureAllure.style(lourde));
		MontureFiche quad = MontureFiche.parse("autre_mod", "{\"sorte\": \"animal\"}");
		assertEquals(MontureAllure.Style.CHEVAL, MontureAllure.style(quad));
		// le sens du pli lu sur les pivots : le genou de l'antérieur du cheval plie vers l'arrière, le jarret vers l'avant
		MontureAllure.Moteur cheval = bete("cheval_mecanique").rig().moteur();
		assertEquals(-1, cheval.fold(0));
		assertEquals(1, cheval.fold(2));
		assertEquals(1, bete("raptor_mecanique").rig().moteur().fold(0), "l'oiseau : la cheville vers l'arrière, le pied vers l'avant");
	}

	/** La plus grande déviation de côté (degrés, cumulée sur la chaîne tail, tail_2, tail_3) en 6 s à cette part de la course. */
	static double queueDeCote(Bete b, double ratio) {
		Course c = new Course(b);
		double top = b.fiche().vitesse().course() / 20, max = 0;
		for (int k = 0; k < 120 * 8; k++) {
			c.step(top * ratio, 0, 0);
			if (k < 240) {
				continue;
			}
			double y = 0;
			for (String t : new String[] {"tail", "tail_2", "tail_3"}) {
				BbModel.Bone bo = b.model().bonesByName.get(t);
				y += bo == null ? 0 : c.pose.rot[bo.index][1];
			}
			max = Math.max(max, Math.abs(y));
		}
		return max;
	}

	/**
	 * 1.54.5 (R11) : la queue d'un bipède (le balancier du raptor, l'éventail de plumes du coureur) ne fouette pas comme celle
	 * d'un cheval : à l'arrêt elle bouge à peine, en course pas plus loin de côté que celle du cheval (les captures montraient
	 * l'éventail du coureur jeté de côté, jusqu'à 72° sur la chaîne).
	 */
	@Test
	void laQueueDUnBipedeNeFouettePas() throws IOException {
		Bete cheval = bete("cheval_mecanique");
		for (String id : new String[] {"raptor_mecanique", "coureur_vapeur"}) {
			Bete b = bete(id);
			assertTrue(b.rig().moteur().biped, id);
			double repos = queueDeCote(b, 0);
			assertTrue(repos < 8, id + " à l'arrêt : " + repos + "°");
			assertTrue(repos < queueDeCote(cheval, 0) / 2, id + " à l'arrêt, moins que le cheval : " + repos + "°");
			for (double ratio : new double[] {0.15, 0.4, 0.8}) {
				double q = queueDeCote(b, ratio), ref = queueDeCote(cheval, ratio);
				assertTrue(q > 3, id + " à " + ratio + " : elle balance encore contre les pas (" + q + "°)");
				assertTrue(q <= Math.max(ref, 30) + 1e-9, id + " à " + ratio + " : " + q + "° de côté (le cheval " + ref + "°)");
			}
		}
	}
}
