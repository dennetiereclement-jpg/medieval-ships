package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.function.DoubleBinaryOperator;

import org.junit.jupiter.api.Test;

import fr.medievalships.client.model.MontureAllureTest.Bete;

/**
 * 1.52.0 (équipe R) : les montures sur un sol accidenté ({@link MontureAllure.Moteur#measure}, {@link MontureRig.State#terrain}) :
 * sans mesure rien ne change ; sur un sol plat mesuré non plus ; sur des dalles le corps prend la pente et chaque pied posé
 * touche le vrai sol (ni dans la marche ni au-dessus), au même point à 30 et à 144 images par seconde ; sur une marche de
 * côté le corps roule du bon côté. Aussi : le plafond de cadence, les ressorts, le souffle, le poids des bruits de pas.
 */
public class MontureTerrainTest {
	/** Une dalle (0,5 bloc) tous les 4 blocs : on y monte, on en redescend. */
	static final DoubleBinaryOperator DALLES = (x, z) -> z > 3 && ((int) Math.floor(z / 4)) % 2 == 1 ? 0.5 : 0;
	/** Une marche de côté : la gauche (x > 0) 0,5 bloc plus haut. */
	static final DoubleBinaryOperator COTE = (x, z) -> x > 0 ? 0.5 : 0;
	static final DoubleBinaryOperator PLAT = (x, z) -> 0;

	/** Ce qu'une course sur un sol a donné : la hauteur des pieds posés au-dessus du vrai sol (px), le roulis du corps. */
	record Bilan(List<Double> heights, double maxRoll, double minRoll, MontureRig.State last, BbModel.Pose pose) {
		double pct(double q) {
			List<Double> h = new ArrayList<>(heights);
			Collections.sort(h);
			return h.get((int) Math.min(h.size() - 1, Math.floor(q * h.size())));
		}
	}

	/**
	 * Une course à {@code ratio} de la course sur {@code sol}, {@code fps} images par seconde : la hauteur de la monture suit
	 * le plus haut sol sous ses pieds au repos (montée d'un demi-bloc par tick au plus, chute avec la gravité, comme l'entité),
	 * le sol est mesuré sous chaque pied comme le rendu le mesure.
	 */
	static Bilan run(Bete b, DoubleBinaryOperator sol, double ratio, double fps, boolean terrain) {
		MontureAllure.Moteur e = b.rig().moteur();
		MontureRig.State s = new MontureRig.State();
		s.walkRatio = b.walk();
		s.seed = 1.7;
		BbModel.Pose pose = b.model().newPose();
		double v = ratio * b.fiche().vitesse().course() / 20, stride = b.stride(ratio);
		double dt = 1 / fps, t = 0, dist = 0, ph = 0, y = 0, vy = 0, last = 0, prev = 0, air = 0, ticks = 0;
		double[] rest = new double[2], o = new double[3], tp = new double[5], sh = new double[3];
		List<Double> hs = new ArrayList<>();
		double maxRoll = 0, minRoll = 0;
		for (int k = 0; k < (int) (10 * fps); k++) {
			t += dt;
			dist += v * dt * 20;
			ph += MontureAllure.phaseStep(v, 0, stride, e.reach()) * dt * 20;
			ticks += dt * 20;
			while (ticks >= 1) {
				ticks -= 1;
				double top = -99;
				for (int i = 0; i < 4; i++) {
					if (e.footRest(i, rest)) {
						top = Math.max(top, sol.applyAsDouble(rest[0], dist + rest[1]));
					}
				}
				prev = y;
				if (top >= y - 1e-3 && vy <= 0) {
					y = Math.min(top, y + 0.5);
					vy = 0;
				} else {
					vy = Math.max(vy - 0.08, -1.5);
					y = Math.max(top, y + vy);
					if (y <= top) {
						vy = 0;
					}
				}
				air += ((Math.abs(y - last) > 0.06 ? 1 : 0) - air) * 0.3;
				last = y;
			}
			double baseY = prev + (y - prev) * ticks, d0 = dist;
			s.terrain = terrain;
			s.baseY = baseY;
			if (terrain) {
				e.measure(s.pieds, s, (gx, gz) -> {
					double g = sol.applyAsDouble(gx, d0 + gz);
					return g >= baseY - MontureAllure.GROUND_DOWN && g <= baseY + MontureAllure.GROUND_UP ? g : Double.NaN;
				});
			}
			s.time = t;
			s.distance = dist;
			s.speed = v;
			s.ratio = ratio;
			s.phase = ph;
			s.stride = stride;
			s.air = air;
			b.rig().advance(s);
			pose.reset();
			b.rig().pose(pose, s);
			boolean on = e.terrainPose(s.pieds, baseY, tp);
			if (on) {
				maxRoll = Math.max(maxRoll, tp[1]);
				minRoll = Math.min(minRoll, tp[1]);
			}
			if (t < 1.5 || air > 0.5) {
				continue;
			}
			for (int i = 0; i < MontureAllure.legs(e.style()); i++) {
				if (s.pieds.mode[i] != 0 || e.pattes[i] == null) {
					continue;
				}
				// le bas du pied (pince, appui, talon) au-dessus du sol qui est sous lui
				double h = Double.MAX_VALUE;
				for (double dz : new double[] {-e.pattes[i].toe, 0, e.pattes[i].heel}) {
					e.footPoint(pose, i, dz, o);
					double ax = -o[0] / e.k16, ay = o[1] / e.k16, az = -o[2] / e.k16;
					if (on) {
						MontureAllure.terrainShift(tp, ax, ay, az, sh);
						ax += sh[0];
						ay += sh[1];
						az += sh[2];
					}
					h = Math.min(h, (baseY + ay - sol.applyAsDouble(ax, dist + az)) * 16);
				}
				hs.add(h);
			}
		}
		return new Bilan(hs, maxRoll, minRoll, s, pose);
	}

	/** Sans mesure (par défaut), des hauteurs de sol données ne changent rien : les véhicules, les anciennes montures. */
	@Test
	void sansMesureRienNeChange() throws IOException {
		Bete b = MontureAllureTest.bete("cheval_mecanique");
		MontureAllureTest.Course c1 = new MontureAllureTest.Course(b);
		Bete b2 = MontureAllureTest.bete("cheval_mecanique");
		MontureAllureTest.Course c2 = new MontureAllureTest.Course(b2);
		double top = b.fiche().vitesse().course() / 20;
		double[] tp = new double[5];
		for (int k = 0; k < 120 * 4; k++) {
			double v = k < 240 ? top * 0.6 : 0;
			c2.s.baseY = 3.7;
			for (int i = 0; i < 4; i++) {
				c2.s.groundY[i] = 4.2 + i;
				c2.s.groundPath[i] = 5;
				c2.s.groundShift[i] = 0.3;
			}
			c1.step(v, 0, 0);
			c2.step(v, 0, 0);
			for (int j = 0; j < c1.pose.rot.length; j++) {
				assertArrayEquals(c1.pose.rot[j], c2.pose.rot[j], "image " + k);
				assertArrayEquals(c1.pose.pos[j], c2.pose.pos[j], "image " + k);
			}
			assertFalse(b2.rig().moteur().terrainPose(c2.s.pieds, 3.7, tp));
		}
	}

	/** Un sol plat mesuré : le corps ne penche pas, les pieds restent posés comme sans mesure. */
	@Test
	void unSolPlatMesureNeChangePresqueRien() throws IOException {
		for (Bete b : MontureAllureTest.betes()) {
			Bilan on = run(b, PLAT, 0.4, 120, true);
			double[] tp = new double[5];
			if (b.rig().moteur().terrainPose(on.last().pieds, 0, tp)) {
				assertEquals(0, tp[0], 0.05, b.fiche().id() + " : tangage");
				assertEquals(0, tp[1], 0.05, b.fiche().id() + " : roulis");
				assertEquals(0, tp[4], 0.01, b.fiche().id() + " : hauteur");
			}
			assertTrue(on.pct(0.05) > -1.2 && on.pct(0.95) < 0.6, b.fiche().id() + " : pieds " + on.pct(0.05) + " .. " + on.pct(0.95));
		}
	}

	/**
	 * Des dalles : chaque pied posé touche le vrai sol, au pas et au trot (ni dans la dalle, ni au-dessus) ; le sol ne penche
	 * que devant : le corps ne roule pas (un pied seul sur la dalle ne le fait pas pencher de côté).
	 */
	@Test
	void surLesDallesLesPiedsTouchentLeSol() throws IOException {
		for (Bete b : MontureAllureTest.betes()) {
			for (double ratio : new double[] {0.15, 0.4}) {
				Bilan on = run(b, DALLES, ratio, 120, true);
				Bilan off = run(b, DALLES, ratio, 120, false);
				String id = b.fiche().id() + " à " + ratio;
				assertTrue(on.pct(0.05) > -1.6, id + " : un pied dans la dalle de " + on.pct(0.05) + " px");
				assertTrue(on.pct(0.95) < 3.0, id + " : un pied au-dessus du sol de " + on.pct(0.95) + " px");
				assertTrue(on.minRoll() > -1 && on.maxRoll() < 1, id + " : roulis " + on.minRoll() + " " + on.maxRoll());
				// sans mesure, des pieds flottent au-dessus des dalles ; sauf quand l'allure les y pose déjà presque toujours (un
				// bipède aux pieds côte à côte passe le bord des deux pieds presque ensemble : 95 % de ses pieds à moins de 1,5 px ;
				// 1.52.1, le raptor aux pattes longues : 1,1 px sans mesure, 1,25 mesuré, bien sous les 3 px exigés plus haut)
				assertTrue(off.pct(0.95) > on.pct(0.95) || off.pct(0.95) < 1.5, id + " : sans mesure " + off.pct(0.95) + ", mesuré " + on.pct(0.95));
			}
		}
	}

	/** Le sol suivi ne dépend pas du nombre d'images par seconde. */
	@Test
	void leSolSuitAutantA30QuA144Images() throws IOException {
		for (String id : new String[] {"cheval_mecanique", "ours_mecanique", "raptor_mecanique"}) {
			Bete b = MontureAllureTest.bete(id);
			Bilan lent = run(b, DALLES, 0.15, 30, true);
			Bilan vite = run(b, DALLES, 0.15, 144, true);
			assertEquals(lent.pct(0.5), vite.pct(0.5), 0.3, id + " : médiane");
			assertEquals(lent.pct(0.95), vite.pct(0.95), 1.0, id + " : 95 %");
			assertEquals(lent.pct(0.05), vite.pct(0.05), 1.0, id + " : 5 %");
		}
	}

	/** Une marche de côté : le corps roule vers le côté bas (le côté haut se lève), sans dépasser sa borne. */
	@Test
	void uneMarcheDeCoteFaitRouler() throws IOException {
		for (String id : new String[] {"cheval_mecanique", "triceratops_mecanique", "chameau_vapeur"}) {
			Bete b = MontureAllureTest.bete(id);
			Bilan on = run(b, COTE, 0.15, 120, true);
			// la gauche (+x) plus haute : le roulis lève le côté +x... vers la droite du modèle (−x) : roulis négatif
			assertTrue(on.minRoll() < -4, id + " : roulis " + on.minRoll());
			assertTrue(on.minRoll() >= -MontureAllure.ROLL_T - 1e-6 && on.maxRoll() < 1, id + " : roulis borné " + on.minRoll() + " " + on.maxRoll());
			assertTrue(on.pct(0.05) > -3.5, id + " : pied dans la marche de " + on.pct(0.05) + " px");
		}
	}

	/**
	 * Le plafond de cadence : les grands animaux ne trottinent pas (le galop à 5 Hz du raptor et de la tortue est fini) ; le
	 * galop reste près du plafond de sa taille (au-dessus seulement quand ses pattes ne peuvent pas allonger le pas davantage
	 * sans glisser : le loup, court sur pattes).
	 */
	@Test
	void laCadenceResteSousSonPlafond() throws IOException {
		Bete cheval = MontureAllureTest.bete("cheval_mecanique"), sanglier = MontureAllureTest.bete("sanglier_mecanique");
		assertTrue(cheval.rig().moteur().cadenceMax() < sanglier.rig().moteur().cadenceMax(), "le grand plus lent");
		for (Bete b : MontureAllureTest.betes()) {
			MontureAllure.Moteur e = b.rig().moteur();
			double cap = e.cadenceMax();
			assertTrue(cap > 1.2 && cap < 4.5, b.fiche().id() + " : plafond " + cap);
			for (double ratio : new double[] {b.walk(), 0.6, 1}) {
				double v = ratio * b.fiche().vitesse().course();
				double hz = v / Math.max(1e-6, e.stride(ratio, b.walk()));
				assertTrue(hz <= 3.1, String.format("%s à %.2f : %.2f Hz", b.fiche().id(), ratio, hz));
				if (ratio == 1) {
					assertTrue(hz <= cap * 1.12, String.format("%s au galop : %.2f Hz (plafond %.2f)", b.fiche().id(), hz, cap));
				}
			}
		}
	}

	/** La queue et les oreilles en ressorts : bornées ; le souffle plus profond après un galop, puis il retombe. */
	@Test
	void ressortsEtSouffleRestentBornes() throws IOException {
		for (Bete b : MontureAllureTest.betes()) {
			MontureAllureTest.Course c = new MontureAllureTest.Course(b);
			double top = b.fiche().vitesse().course() / 20, breathRest = 0, breathAfter = 0, effortMax = 0;
			for (int k = 0; k < 120 * 30; k++) {
				double v = k < 120 * 5 ? 0 : k < 120 * 15 ? top : 0;
				c.s.accel = k == 120 * 15 ? -0.05 : 0;
				c.step(v, 0, 0);
				MontureAllure.Pieds p = c.s.pieds;
				assertTrue(Math.abs(p.tailLift()) < 25 && Math.abs(p.tailYaw()) < 15 && Math.abs(p.ears()) < 25, b.fiche().id() + " : ressorts");
				double br = Math.abs(p.breath(0, 0));
				assertTrue(br < 1, b.fiche().id() + " : souffle " + br);
				if (k < 120 * 5) {
					breathRest = Math.max(breathRest, br);
				} else if (k > 120 * 15 && k < 120 * 18) {
					breathAfter = Math.max(breathAfter, br);
				}
				effortMax = Math.max(effortMax, p.effort());
			}
			assertTrue(breathAfter > 1.3 * breathRest, b.fiche().id() + " : essoufflé " + breathAfter + " / " + breathRest);
			assertTrue(c.s.pieds.effort() < effortMax, b.fiche().id() + " : le souffle retombe");
		}
	}

	/** Le poids des bruits de pas : l'ours et le tricératops lourds et graves, le raptor et le coureur légers et vifs. */
	@Test
	void lesLourdsSonnentLourd() throws IOException {
		double ours = weight("ours_mecanique"), tri = weight("triceratops_mecanique"), raptor = weight("raptor_mecanique"), coureur = weight("coureur_vapeur");
		double cheval = weight("cheval_mecanique");
		assertTrue(ours > cheval && tri > cheval, "lourds " + ours + " " + tri + " / " + cheval);
		assertTrue(raptor < cheval && coureur < cheval, "légers " + raptor + " " + coureur + " / " + cheval);
		MontureAllure.Style st = MontureAllure.Style.CHEVAL;
		assertTrue(MontureAllure.stepPitch(st, ours) < MontureAllure.stepPitch(st, raptor));
		assertTrue(MontureAllure.stepVolume(st, 0.5, 0.3, ours) > MontureAllure.stepVolume(st, 0.5, 0.3, raptor));
	}

	private static double weight(String id) throws IOException {
		Bete b = MontureAllureTest.bete(id);
		return MontureAllure.weight(b.rig().moteur().style(), b.rig().moteur().legLength());
	}
}
