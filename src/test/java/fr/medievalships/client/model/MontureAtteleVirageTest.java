package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonParser;

import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;
import fr.medievalships.core.monture.MontureMotion;

/**
 * 1.54.0 (équipe R, R5) : les bêtes attelées tournent avec leur véhicule, autour de son pivot (son essieu arrière), et plus
 * autour de leur propre centre : leurs pieds posés suivent le sol qui file de côté, leur foulée raccourcit pour que leurs pas
 * ne se croisent pas, leur cadence reste celle d'une bête de leur taille ; ce qu'elle ne peut pas suivre (un virage serré
 * au pas, la barre à fond) glisse un peu, toujours moins qu'avant.
 */
class MontureAtteleVirageTest {
	static final Path FICHES = Path.of("src/main/resources/data/medievalships/montures");
	static final Path MODELS = Path.of("src/main/resources/assets/medievalships/models/entity/montures");
	static final String[] ATTELES = {"charrette_voyage", "diligence_imperiale", "chariot_marchand", "chariot_bache", "chariot_grue", "fourgon_blinde",
			"traineau_mecanique"};
	static final double DT = 1 / 120.0;

	@Test
	void laFouleeEnVirageNeCroisePasLesPas() {
		for (double stride : new double[] {0.6, 1.2, 2.8}) {
			for (double speed : new double[] {0, 0.05, 0.15, 0.4}) {
				for (double turn : new double[] {0, 1, 3, 6, 30}) {
					for (double pivot : new double[] {0, 2, 5}) {
						for (double duty : new double[] {0.35, 0.65}) {
							double track = 0.6, reach = 0.5;
							double st = MontureAllure.turnStride(stride, speed, turn, reach, pivot, duty, track);
							assertTrue(st <= stride + 1e-12 && st > 0, "jamais plus longue");
							if (pivot == 0 || turn == 0) {
								assertEquals(stride, st, 0, "sans pivot ou tout droit, la foulée ne change pas");
								continue;
							}
							double side = Math.toRadians(Math.min(20, turn)) * (reach + pivot);
							double sin = side / Math.hypot(speed, side);
							// en travers, un pied posé balaie au plus SIDE_STEP fois l'écart de ses pieds (ou sa foulée n'a pas changé)
							assertTrue(st == stride || Math.abs(duty * st * sin - MontureAllure.SIDE_STEP * track) < 1e-9, "le balayage en travers borné");
							assertTrue(duty * st * sin <= MontureAllure.SIDE_STEP * track + 1e-9 || st == stride);
						}
					}
				}
			}
		}
	}

	@Test
	void laCadenceResteCelleDUneBeteDeSaTaille() {
		double[] g = new double[2];
		double cmax = 2.2, track = 0.7, reach = 0.5, duty = 0.6;
		for (double stride : new double[] {0.8, 1.6, 2.8}) {
			for (double speed : new double[] {0, 0.075, 0.15, 0.3}) {
				for (double turn : new double[] {0, 0.9, 1.75, 5}) {
					double last = -1;
					for (double pivot : new double[] {0, 1, 2, 4, 6}) {
						MontureAllure.turnGait(stride, speed, turn, reach, pivot, duty, track, cmax, g);
						assertTrue(g[0] >= 0 && g[0] <= pivot + 1e-12, "le pivot des pieds, jamais plus loin que le vrai");
						assertTrue(g[1] > 0 && g[1] <= stride + 1e-12);
						assertTrue(g[0] >= last - 1e-5, "un pivot plus loin ne rapproche pas celui des pieds");
						last = g[0];
						double limit = Math.max(MontureAllure.TURN_CADENCE * cmax / 20, MontureAllure.phaseStep(speed, turn, stride, reach));
						assertTrue(MontureAllure.phaseStep(speed, turn, g[1], reach + g[0]) <= limit + 1e-9, "la cadence bornée");
						if (pivot == 0) {
							assertEquals(0, g[0], 0);
							assertEquals(stride, g[1], 0, "une monture montée : rien ne change");
						}
						if (turn == 0) {
							assertEquals(pivot, g[0], 0);
							assertEquals(stride, g[1], 0, "tout droit : rien ne change");
						}
						double full = MontureAllure.turnStride(stride, speed, turn, reach, pivot, duty, track);
						if (MontureAllure.phaseStep(speed, turn, full, reach + pivot) <= limit) {
							assertEquals(pivot, g[0], 0, "sous la limite : le vrai pivot");
						}
					}
				}
			}
		}
		// sur place, un demi-tour doux : le vrai pivot, la bête fait le tour à pied
		MontureAllure.turnGait(1.0, 0, 1.75, reach, 3.9, duty, track, cmax, g);
		assertEquals(3.9, g[0], 1e-12);
	}

	/**
	 * Les sept attelages, sur place, au demi-pas et au pas, la barre à fond : les pieds posés suivent le sol (moins de 8 %
	 * de glissement), les pas ne se croisent pas, les os restent dans leurs bornes, la cadence reste sous la limite, et la
	 * bête glisse de côté moins qu'avant (sur place, presque plus).
	 */
	@Test
	void lesBetesAtteleesTournentAutourDuPivotSansCroiserLeursPas() throws IOException {
		for (String id : ATTELES) {
			MontureFiche f = MontureFiche.parse(id, Files.readString(FICHES.resolve(id + ".json"), StandardCharsets.UTF_8));
			MontureModelInfo vi = MontureModelInfo.of(JsonParser.parseString(Files.readString(MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8))
					.getAsJsonObject(), f.echelle());
			double d = MontureMotion.animalTurnPivot(f, vi);
			MontureAllureTest.Bete b = MontureAllureTest.bete(f.attelage().animal());
			MontureMotion.Params p = MontureMotion.Params.of(f, f.vitesse(), vi, null, null, null);
			double ref = Math.max(0.02, Math.min(p.walk, p.top * 0.5));
			for (double v : new double[] {0, 0.5 * p.walk, p.walk}) {
				double turn = p.turn * Math.max(0.35, Math.min(1, v / ref)); // la barre à fond (MontureMotion)
				String t = String.format("%s, %s à %.1f b/s et %.1f°/tick : ", id, b.fiche().id(), v * 20, turn);
				double[] r = course(b, f, v, turn, d, p.top);
				assertTrue(r[0] < 0.08, t + "un pied posé glisse de " + r[0] * 100 + " %");
				assertTrue(r[1] > 0.15, t + "les pas se croisent presque (" + r[1] + " de l'écart au repos)");
				assertFalse(r[2] > 0, t + "un os hors de ses bornes");
				assertTrue(r[3] <= MontureAllure.TURN_CADENCE * b.rig().moteur().cadenceMax() * 1.05 + 1e-9 || r[3] <= r[5] * 1.05,
						t + "la cadence " + r[3] + " foulées/s");
				double before = d * Math.toRadians(turn) * 20, now = r[4];
				assertTrue(now < before, t + "elle glisse de côté de " + now + " b/s (avant : " + before + ")");
				if (v == 0) {
					assertTrue(now <= 0.25 * before, t + "sur place, elle fait le tour à pied (reste " + now + " b/s, avant " + before + ")");
				}
			}
		}
	}

	/**
	 * Quatre secondes d'un virage établi : {glissement des pieds posés (part du chemin du sol), plus petit écart gauche-droite
	 * des pieds rapporté au repos, os hors bornes, cadence (foulées/s), ce qui glisse encore de côté (b/s), cadence sans pivot}.
	 */
	static double[] course(MontureAllureTest.Bete b, MontureFiche vf, double speed, double turn, double pivot, double top) {
		MontureAllure.Moteur mo = b.rig().moteur();
		MontureRig.State s = new MontureRig.State();
		BbModel.Pose pose = b.model().newPose();
		s.walkRatio = b.walk();
		s.seed = 1.7;
		double ratio = MontureAllure.animalRatio(vf, b.fiche(), Math.min(1, Math.abs(speed) / top));
		double stride = b.stride(ratio);
		double[] o = new double[3], g = new double[2];
		s.stride = stride;
		s.ratio = ratio;
		s.pivot = pivot;
		b.rig().advance(s);
		pose.reset();
		b.rig().pose(pose, s);
		double[] x0 = new double[4];
		for (int i = 0; i < 4; i++) {
			mo.foot(pose, i, o);
			x0[i] = o[0];
		}
		double rest0 = x0[0] - x0[1], rest1 = x0[2] - x0[3];
		double t = 0, dist = 0, phase = 0, turnS = 0, phase0 = 0, t0 = 0, slip = 0, travel = 0, gap = 9, out = 0, resid = 0, plain = 0;
		double[][] last = new double[4][2];
		int[] lastMode = {-1, -1, -1, -1};
		int frames = 480, from = 240;
		for (int k = 0; k < frames; k++) {
			t += DT;
			double dd = speed * DT * 20;
			dist += dd;
			turnS += (turn - turnS) * (1 - Math.pow(0.75, DT * 20));
			// la phase comme l'entité la compte (MontureAllure.tickStep) : le pivot et la foulée de turnGait
			mo.turnGait(stride, speed, turnS, pivot, ratio, b.walk(), g);
			phase += MontureAllure.phaseStep(speed, turnS, g[1], mo.reach() + g[0]) * DT * 20;
			s.time = t;
			s.distance = dist;
			s.speed = speed;
			s.turn = turnS;
			s.phase = phase;
			b.rig().advance(s);
			pose.reset();
			b.rig().pose(pose, s);
			boolean measure = k >= from;
			if (k == from) {
				phase0 = phase;
				t0 = t;
			}
			double dpsi = Math.toRadians(Math.max(-20, Math.min(20, turnS))) * DT * 20, cp = Math.cos(dpsi), sp = Math.sin(dpsi);
			double zc = s.pieds.pivot * mo.k16;
			double[] xs = new double[4];
			for (int i = 0; i < 4; i++) {
				if (!mo.foot(pose, i, o)) {
					continue;
				}
				xs[i] = o[0];
				int mode = s.pieds.mode[i];
				if (measure && mode == 0 && lastMode[i] == 0) {
					// le sol sous un pied posé : tourné autour du pivot que ses pieds suivent, avancé du chemin
					double x = last[i][0], z = last[i][1] - zc;
					double ex = x * cp + z * sp, ez = -x * sp + z * cp + zc + dd * mo.k16;
					slip += Math.hypot(o[0] - ex, o[2] - ez);
					travel += Math.hypot(ex - x, ez - last[i][1]);
				}
				last[i][0] = o[0];
				last[i][1] = o[2];
				lastMode[i] = mode;
			}
			if (measure) {
				gap = Math.min(gap, Math.min((xs[0] - xs[1]) / rest0, (xs[2] - xs[3]) / rest1));
				resid = Math.max(resid, (pivot - s.pieds.pivot) * Math.toRadians(Math.min(20, Math.abs(turnS))) * 20);
				plain = Math.max(plain, MontureAllure.phaseStep(speed, turnS, stride, mo.reach()) * 20);
				for (BbModel.Bone bone : b.model().bones) {
					double lim = MontureRigTest.limit(bone.name);
					for (int a = 0; a < 3; a++) {
						if (!Double.isNaN(lim) && Math.abs(pose.rot[bone.index][a]) > lim + 1e-3 || Math.abs(pose.pos[bone.index][a]) > 2.5) {
							out++;
						}
					}
				}
			}
		}
		return new double[] {travel > 1e-6 ? slip / travel : 0, gap, out, (phase - phase0) / (t - t0), resid, plain};
	}
}
