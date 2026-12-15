package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assertions.fail;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;
import java.util.function.DoubleBinaryOperator;
import java.util.stream.IntStream;

import org.junit.jupiter.api.Test;

import fr.medievalships.client.model.MontureAllureTest.Bete;

/**
 * 1.54.5 (équipe R, R12) : les pieds au bord d'une marche d'un bloc, avec le sol de 1.52 ({@link MontureAllure.Moteur#measure}).
 * La monture monte sur un palier d'un bloc puis en redescend ; chaque pied posé, à chaque image, ne flotte pas au-dessus du
 * sol qui est sous lui et n'entre pas dans le bloc. Avant 1.54.5, au passage de l'arête, un pied posé flottait jusqu'à 18 px
 * (la patte qui ne l'atteignait pas, le corps encore en haut) ou entrait jusqu'à 17 px dans le bloc. 1.54.8 (R14) : moins de
 * 4 px sur la marche, à 30, 60 et 144 images par seconde, et les demi-blocs (dalle, neige, tapis, chemin de terre, escalier de
 * face et de biais). 1.54.10 (R15) : le temps sans aucun pied posé (sur le plat, jamais au pas ni au trot ; sur la marche, la
 * dalle et l'escalier, des bornes qui ne doivent pas reculer), l'escalier aussi à 30° et à 30 et 144 images par seconde.
 * 1.54.18 (R24) : l'allure d'escalier ({@link MontureAllure#PITCH_ESC}) : sur l'escalier de face, au pas, jamais plus de 0,3 s
 * sans aucun pied posé à 60 et 144 images par seconde, le corps ne penche pas plus vite que {@link MontureAllure#ESC_VTANG} ;
 * ailleurs (le plat, les pentes douces, la marche, la dalle, l'escalier de biais), les mêmes poses au bit près.
 */
public class MontureMarcheTest {
	/** Un palier d'un bloc, de z = 6 à z = 14 : on y monte, on en redescend. */
	static final DoubleBinaryOperator MARCHE = (x, z) -> z >= 6 && z < 14 ? 1.0 : 0;

	/** 1.54.8 (R14) : une dalle (un demi-bloc), de z = 6 à z = 14. */
	static final DoubleBinaryOperator DALLE = (x, z) -> z >= 6 && z < 14 ? 0.5 : 0;

	/**
	 * 1.54.8 (R14) : deux couches de neige (2/16 de bloc : une seule couche n'a pas de hauteur de collision, la monture marche
	 * sur le bloc dessous), un tapis (1/16), un chemin de terre (15/16 : un seizième sous l'herbe qui l'entoure).
	 */
	static final DoubleBinaryOperator NEIGE = (x, z) -> z >= 6 && z < 14 ? 2 / 16.0 : 0, TAPIS = (x, z) -> z >= 6 && z < 14 ? 1 / 16.0 : 0,
			CHEMIN = (x, z) -> z >= 6 && z < 14 ? -1 / 16.0 : 0;

	/**
	 * 1.54.8 (R14) : un escalier le long de {@code u} : quatre blocs de marches (deux demi-marches de 8 px par bloc, la pente
	 * de 45° des escaliers du jeu) de u = 6 à u = 10, un palier jusqu'à 12, et autant de marches pour redescendre jusqu'à 16.
	 */
	static double marches(double u) {
		if (u >= 6 && u < 10) {
			return (Math.floor((u - 6) * 2) + 1) / 2;
		}
		if (u >= 10 && u < 12) {
			return 4;
		}
		return u >= 12 && u < 16 ? marches(22 - u) : 0;
	}

	/**
	 * 1.54.10 (R15) : le plus long moment sans aucun pied posé, au pas et au trot (s). Sur le plat, aucun (une image de marge).
	 * Ailleurs, ce que R15 mesure, qui ne doit pas reculer. Le but est 0,25 s partout ; il n'est pas atteint (docs/MONTURES.md) :
	 * sur la marche 0,60 s au plus (0,90 en 1.54.8), sur la dalle 0,63 (0,85), sur l'escalier 1,8 s (de face, à 45° de pente,
	 * un corps long qui ne penche pas au-delà de 30° ne peut pas garder un pied posé à chaque marche).
	 */
	static final double SANS_PIED_MARCHE = 0.65, SANS_PIED_DALLE = 0.7, SANS_PIED_ESCALIER = 2.0;
	/**
	 * 1.54.10 (R15) : la part du temps sans aucun pied posé sur l'escalier de face, en moyenne sur les dix animaux, au pas et au
	 * trot (mesuré : 20 et 49 %). Le but (moins de 10 %) n'est pas atteint. 1.54.18 (R24) : avec l'allure d'escalier, 8,7 et
	 * 24,1 % ; R24b : 9,0 et 22,1 %.
	 */
	static final double SANS_PIED_FACE_PAS = 0.12, SANS_PIED_FACE_TROT = 0.30;
	/**
	 * 1.54.18 (R24) : sur l'escalier de face, au pas, à 60 et 144 images par seconde, le plus long moment sans aucun pied posé (s),
	 * en montée comme en descente, pour les dix animaux (avant : jusqu'à 1,38 s ; après : 0,29 s au plus).
	 */
	static final double SANS_PIED_FACE_PAS_MAX = 0.3;

	/** L'escalier monté de face ({@code biais} = 0) ou de biais (la monture va à {@code biais} degrés de la pente). */
	static DoubleBinaryOperator escalier(double biais) {
		double c = Math.cos(Math.toRadians(biais)), sn = Math.sin(Math.toRadians(biais));
		return (x, z) -> marches(z * c + x * sn);
	}

	/**
	 * Ce qu'une course a donné : le plus haut au-dessus du sol et le plus profond dans le bloc (px), leurs parts, et l'écart
	 * le plus grand du corps à sa hauteur moyenne sur un quart de seconde (px : un corps qui monte par à-coups). 1.54.10 (R15) :
	 * la part du temps sans aucun pied posé sur l'obstacle (la monture entre 5 et 17 blocs), et le plus long moment sans aucun
	 * pied posé (s, hors du départ). 1.54.18 (R24) : le plus grand tangage du corps (degrés), le plus vite qu'il a changé
	 * (degrés/s), et le plus fort de l'allure d'escalier ({@link MontureAllure.Pieds#esc}), hors du départ.
	 */
	record Bilan(double flotte, double entre, int n, int nFlotte, int nEntre, double saccade, double vol, double volMax, double tangage, double vTangage,
			double esc) {
		double partFlotte() {
			return (double) nFlotte / Math.max(1, n);
		}

		double partEntre() {
			return (double) nEntre / Math.max(1, n);
		}

		@Override
		public String toString() {
			return String.format(Locale.ROOT, "flotte %.1f px (%.1f %%), entre %.1f px (%.1f %%), corps à %.1f px de sa moyenne, sans pied %.1f %% (%.2f s d'affilée), tangage %.1f° (%.0f°/s), "
					+ "allure d'escalier %.3f", flotte, 100 * partFlotte(), entre, 100 * partEntre(), saccade, 100 * vol, volMax, tangage, vTangage, esc);
		}
	}

	/**
	 * Un point au-dessus du sol : sa hauteur (blocs) ; dans un bloc : moins sa plus courte sortie à l'air libre, dans toutes
	 * les directions (par le haut, par la face de la marche, et en biais : 1.54.8, R14 ; une pince au coin rentrant d'une
	 * marche, d'un rien dans la face et d'un rien sous le sol d'en bas, n'est pas enfoncée d'un bloc).
	 */
	static double depth(DoubleBinaryOperator sol, double x, double z, double y) {
		double g = sol.applyAsDouble(x, z);
		if (y >= g) {
			return y - g;
		}
		double d = g - y;
		for (double e = 1 / 128.0; e < d; e += 1 / 128.0) {
			for (int k = 0; k < 24; k++) {
				double a = Math.PI * 2 * k / 24, hx = Math.cos(a), hz = Math.sin(a);
				for (int l = 0; l < 4; l++) {
					double el = l * Math.PI / 8, c = Math.cos(el);
					if (sol.applyAsDouble(x + hx * c * e, z + hz * c * e) <= y + Math.sin(el) * e) {
						return -e;
					}
				}
			}
		}
		return -d;
	}

	/**
	 * Le pied posé de la patte {@code i} par rapport au sol (px, {@link #depth}) : le plus bas de sa semelle (sa pince, son
	 * appui et son talon, au milieu et sur ses deux côtés : 1.54.8, R14 ; sur un escalier pris de biais, un côté du pied se
	 * pose sur la marche, l'autre au-dessus de celle d'en dessous).
	 */
	static double sole(MontureAllure.Moteur e, BbModel.Pose pose, int i, boolean on, double[] tp, DoubleBinaryOperator sol, double dist,
			double baseY) {
		double[] o = new double[3], sh = new double[3];
		double h = Double.MAX_VALUE;
		for (double dz : new double[] {-e.pattes[i].toe, 0, e.pattes[i].heel}) {
			e.footPoint(pose, i, dz, o);
			for (double dx : new double[] {-e.pattes[i].halfW, 0, e.pattes[i].halfW}) {
				double ax = -(o[0] + dx) / e.k16, ay = o[1] / e.k16, az = -o[2] / e.k16;
				if (on) {
					MontureAllure.terrainShift(tp, ax, ay, az, sh);
					ax += sh[0];
					ay += sh[1];
					az += sh[2];
				}
				h = Math.min(h, depth(sol, ax, dist + az, baseY + ay) * 16);
			}
		}
		return h;
	}

	/**
	 * Une course à {@code ratio} de la course sur {@code sol}, {@code fps} images par seconde, jusqu'à 18 blocs : la hauteur de
	 * la monture suit le plus haut sol sous ses pieds au repos (comme {@link MontureTerrainTest#run}), et chaque image se fait
	 * dans l'ordre du rendu (la distance, puis la mesure du sol, puis les pieds). Chaque pied posé : sa semelle par rapport au
	 * sol sous elle ({@link #sole}). Hors du départ et des sauts. 1.54.10 (R15) : le temps sans aucun pied posé
	 * ({@link Bilan#vol}, {@link Bilan#volMax}). 1.54.18 (R24) : l'allure d'escalier permise, comme pour une monture en jeu.
	 */
	static Bilan run(Bete b, DoubleBinaryOperator sol, double ratio, double fps) {
		return run(b, sol, ratio, fps, true, null);
	}

	/** 1.54.18 (R24) : chaque image d'une course ({@link #run}), après la pose. */
	interface Image {
		void voir(MontureRig.State s, BbModel.Pose pose, boolean on, double[] tp);
	}

	/**
	 * 1.54.18 (R24) : {@link #run}, l'allure d'escalier permise ou non ({@link MontureRig.State#escalier} : une monture, pas un
	 * véhicule), et chaque image montrée à {@code image} s'il y en a une.
	 */
	static Bilan run(Bete b, DoubleBinaryOperator sol, double ratio, double fps, boolean escalier, Image image) {
		MontureAllure.Moteur e = b.rig().moteur();
		MontureRig.State s = new MontureRig.State();
		s.escalier = escalier;
		s.walkRatio = b.walk();
		s.seed = 1.7;
		BbModel.Pose pose = b.model().newPose();
		double v = ratio * b.fiche().vitesse().course() / 20, stride = b.stride(ratio);
		double dt = 1 / fps, t = 0, dist = 0, ph = 0, y = 0, vy = 0, last = 0, prev = 0, air = 0, ticks = 0;
		double[] rest = new double[2], tp = new double[5];
		double flotte = 0, entre = 0, sans = 0, sansMax = 0, tObs = 0, tSans = 0, tang = 0, vTang = 0, esc = 0, lastP = Double.NaN;
		int n = 0, nf = 0, ne = 0;
		List<double[]> corps = new ArrayList<>();
		while (dist < 18 && t < 40) {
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
			s.time = t;
			s.distance = dist;
			s.speed = v;
			s.ratio = ratio;
			s.phase = ph;
			s.stride = stride;
			s.air = air;
			s.terrain = true;
			s.baseY = baseY;
			e.measure(s.pieds, s, (gx, gz) -> {
				double g = sol.applyAsDouble(gx, d0 + gz);
				return g >= baseY - MontureAllure.GROUND_DOWN && g <= baseY + MontureAllure.GROUND_UP ? g : Double.NaN;
			});
			b.rig().advance(s);
			pose.reset();
			b.rig().pose(pose, s);
			boolean on = e.terrainPose(s.pieds, baseY, tp);
			if (image != null) {
				image.voir(s, pose, on, tp);
			}
			corps.add(new double[] {t, baseY + (on ? tp[4] : 0)});
			double pt = on ? tp[0] : 0;
			if (t >= 1.5) {
				tang = Math.max(tang, Math.abs(pt));
				vTang = Double.isFinite(lastP) ? Math.max(vTang, Math.abs(pt - lastP) / dt) : vTang;
				esc = Math.max(esc, s.pieds.esc);
				int np = 0;
				for (int i = 0; i < MontureAllure.legs(e.style()); i++) {
					np += e.pattes[i] != null && s.pieds.mode[i] == 0 ? 1 : 0;
				}
				sans = np == 0 ? sans + dt : 0;
				sansMax = Math.max(sansMax, sans);
				if (dist >= 5 && dist <= 17) {
					tObs += dt;
					tSans += np == 0 ? dt : 0;
				}
			}
			lastP = pt;
			if (t < 1.5 || air > 0.5) {
				continue;
			}
			for (int i = 0; i < MontureAllure.legs(e.style()); i++) {
				if (s.pieds.mode[i] != 0 || e.pattes[i] == null) {
					continue;
				}
				double h = sole(e, pose, i, on, tp, sol, dist, baseY);
				n++;
				flotte = Math.max(flotte, h);
				entre = Math.max(entre, -h);
				nf += h > 4 ? 1 : 0;
				ne += h < -4 ? 1 : 0;
			}
		}
		// le corps : son écart à sa hauteur moyenne sur un quart de seconde, hors du départ
		int w = (int) Math.round(fps * 0.125);
		double saccade = 0;
		for (int k = w; k < corps.size() - w; k++) {
			if (corps.get(k)[0] < 1.5) {
				continue;
			}
			double m = 0;
			for (int j = -w; j <= w; j++) {
				m += corps.get(k + j)[1];
			}
			saccade = Math.max(saccade, Math.abs(corps.get(k)[1] - m / (2 * w + 1)) * 16);
		}
		return new Bilan(flotte, entre, n, nf, ne, saccade, tSans / Math.max(1e-9, tObs), sansMax, tang, vTang, esc);
	}

	/**
	 * À l'arrêt sur {@code sol}, la monture à la hauteur {@code baseY} : trois secondes à 60 images par seconde, puis, pendant
	 * une seconde, le plus bas et le plus haut des pieds posés par rapport au sol sous eux (px, {@link #sole}).
	 */
	static double[] still(Bete b, DoubleBinaryOperator sol, double baseY) {
		MontureAllure.Moteur e = b.rig().moteur();
		MontureRig.State s = new MontureRig.State();
		s.walkRatio = b.walk();
		s.seed = 1.7;
		BbModel.Pose pose = b.model().newPose();
		double[] tp = new double[5];
		double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
		for (int k = 1; k <= 240; k++) {
			s.time = k / 60.0;
			s.terrain = true;
			s.baseY = baseY;
			e.measure(s.pieds, s, (gx, gz) -> sol.applyAsDouble(gx, gz));
			b.rig().advance(s);
			pose.reset();
			b.rig().pose(pose, s);
			boolean on = e.terrainPose(s.pieds, baseY, tp);
			if (k <= 180) {
				continue;
			}
			for (int i = 0; i < MontureAllure.legs(e.style()); i++) {
				if (s.pieds.mode[i] != 0 || e.pattes[i] == null) {
					continue;
				}
				double h = sole(e, pose, i, on, tp, sol, 0, baseY);
				lo = Math.min(lo, h);
				hi = Math.max(hi, h);
			}
		}
		return new double[] {lo, hi};
	}

	/**
	 * La vue {@code _10_marche} : à l'arrêt, la pince d'un pied de devant au ras d'une marche d'un bloc. En haut, la pince
	 * au-dessus du vide : le pied reste posé sur le bord ; en bas, la pince contre la contremarche : il reste en bas. Ni l'un ni
	 * l'autre ne flotte ni n'entre de plus de 2 px.
	 */
	@Test
	void aLArretUnePatteAuRasDUneMarche() throws IOException {
		double[] rest = new double[2], size = new double[2];
		for (Bete b : MontureAllureTest.betes()) {
			MontureAllure.Moteur e = b.rig().moteur();
			double front = -Double.MAX_VALUE, toe = 0;
			for (int i = 0; i < 4; i++) {
				if (e.footRest(i, rest) && e.footSize(i, size) && rest[1] > front) {
					front = rest[1];
					toe = size[0];
				}
			}
			double bord = front + toe / 2, pied = front + toe + 1 / 32.0;
			double[] haut = still(MontureAllureTest.bete(b.fiche().id()), (x, z) -> z < bord ? 1.0 : 0, 1);
			double[] bas = still(MontureAllureTest.bete(b.fiche().id()), (x, z) -> z >= pied ? 1.0 : 0, 0);
			String id = b.fiche().id();
			System.out.printf(Locale.ROOT, "%s à l'arrêt : en haut %.2f .. %.2f px, en bas %.2f .. %.2f px%n", id, haut[0], haut[1], bas[0], bas[1]);
			assertTrue(haut[0] > -2 && haut[1] < 2, id + " : en haut, la pince au-dessus du vide : " + haut[0] + " .. " + haut[1] + " px");
			assertTrue(bas[0] > -2 && bas[1] < 2, id + " : en bas, la pince contre la marche : " + bas[0] + " .. " + bas[1] + " px");
		}
	}

	/**
	 * Les dix animaux, au pas et au trot, à 60 images par seconde : aucun pied posé ne flotte de 4,5 px ni n'entre de 4,5 px
	 * dans le bloc, et pas plus de deux pieds posés sur mille à plus de 4 px (avant 1.54.5 : jusqu'à 18 px au-dessus, 17 px
	 * dedans ; en 1.54.7 : jusqu'à 6 px au-dessus et 8 px dedans, une à trois images à la montée ; en 1.54.8 : 4,0 px au plus).
	 */
	@Test
	void auBordDUneMarcheLesPiedsNeFlottentNiNEntrent() throws IOException {
		StringBuilder out = new StringBuilder();
		for (Bete b : MontureAllureTest.betes()) {
			for (double ratio : new double[] {0.15, 0.4}) {
				Bilan r = run(b, MARCHE, ratio, 60);
				String id = b.fiche().id() + " à " + ratio;
				out.append(id).append(" : ").append(r).append('\n');
				assertTrue(r.n() > 100, id + " : trop peu de pieds posés mesurés (" + r.n() + ")");
				assertTrue(r.flotte() < 4.5, id + " : un pied posé flotte, " + r);
				assertTrue(r.entre() < 4.5, id + " : un pied posé entre dans la marche, " + r);
				assertTrue(r.partFlotte() <= 0.002 && r.partEntre() <= 0.002, id + " : trop de pieds loin du sol, " + r);
				assertTrue(r.volMax() <= SANS_PIED_MARCHE, id + " : trop longtemps sans aucun pied posé, " + r);
			}
		}
		System.out.print(out);
	}

	/**
	 * Pareil à 30 et à 144 images par seconde, les dix animaux (le coureur aussi) : moins de 4,5 px, et pas plus de deux pieds
	 * posés sur mille à plus de 4 px (une tortue au trot, à 30 images par seconde, se pose une image à 4,1 px dans la marche
	 * quand son attente en l'air s'achève).
	 */
	@Test
	void auBordDUneMarcheAutantA30QuA144Images() throws IOException {
		StringBuilder out = new StringBuilder();
		for (Bete b : MontureAllureTest.betes()) {
			for (double fps : new double[] {30, 144}) {
				for (double ratio : new double[] {0.15, 0.4}) {
					Bilan r = run(b, MARCHE, ratio, fps);
					String nom = b.fiche().id() + " à " + ratio + ", " + (int) fps + " images/s";
					out.append(nom).append(" : ").append(r).append('\n');
					assertTrue(r.flotte() < 4.5 && r.entre() < 4.5, nom + " : " + r);
					assertTrue(r.partFlotte() <= 0.002 && r.partEntre() <= 0.002, nom + " : " + r);
					assertTrue(r.volMax() <= SANS_PIED_MARCHE, nom + " : trop longtemps sans aucun pied posé, " + r);
				}
			}
		}
		System.out.print(out);
	}

	/**
	 * 1.54.8 (R14) : les demi-blocs, les dix animaux à 60 images par seconde : une dalle (au pas et au trot), deux couches de
	 * neige, un tapis, un chemin de terre (au trot) ; aucun pied posé à 4 px du sol (avant : jusqu'à 4,4 px au-dessus d'une
	 * dalle et 5,8 px dedans ; 3,2 px au plus après).
	 */
	@Test
	void surLesDemiBlocsLesPiedsNeFlottentNiNEntrent() throws IOException {
		StringBuilder out = new StringBuilder();
		for (Bete b : MontureAllureTest.betes()) {
			for (double ratio : new double[] {0.15, 0.4}) {
				Bilan r = run(b, DALLE, ratio, 60);
				String id = b.fiche().id() + " sur une dalle à " + ratio;
				out.append(id).append(" : ").append(r).append('\n');
				assertTrue(r.n() > 100 && r.flotte() < 4 && r.entre() < 4, id + " : " + r);
				assertTrue(r.volMax() <= SANS_PIED_DALLE, id + " : trop longtemps sans aucun pied posé, " + r);
			}
			String[] noms = {"de la neige", "un tapis", "un chemin de terre"};
			DoubleBinaryOperator[] sols = {NEIGE, TAPIS, CHEMIN};
			for (int k = 0; k < sols.length; k++) {
				Bilan r = run(b, sols[k], 0.4, 60);
				String id = b.fiche().id() + " sur " + noms[k];
				out.append(id).append(" : ").append(r).append('\n');
				assertTrue(r.n() > 100 && r.flotte() < 4 && r.entre() < 4, id + " : " + r);
			}
		}
		System.out.print(out);
	}

	/**
	 * 1.54.10 (R15) : sur le plat, les dix animaux au pas et au trot, à 30, 60 et 144 images par seconde : toujours un pied posé
	 * (le galop seul a un temps de suspension).
	 */
	@Test
	void surLePlatToujoursUnPiedPose() throws IOException {
		for (Bete b : MontureAllureTest.betes()) {
			for (double fps : new double[] {30, 60, 144}) {
				for (double ratio : new double[] {0.15, 0.4}) {
					Bilan r = run(b, (x, z) -> 0, ratio, fps);
					String nom = b.fiche().id() + " sur le plat à " + ratio + ", " + (int) fps + " images/s";
					assertTrue(r.volMax() < 1.5 / fps, nom + " : sans aucun pied posé, " + r);
				}
			}
		}
	}

	/** 1.54.10 (R15) : un cas de {@link #surUnEscalierDeFaceEtDeBiais}. */
	record Marches(String id, double biais, double ratio, double fps) {
		@Override
		public String toString() {
			return id + " sur un escalier à " + (int) biais + "°, " + ratio + ", " + (int) fps + " images/s";
		}
	}

	/**
	 * 1.54.8 (R14) : un escalier monté puis descendu, de face et de biais (45°), les dix animaux au pas et au trot, à 60
	 * images par seconde. La pente (45°) est plus raide que ce que le corps peut prendre (30°) : des pieds attendent en l'air
	 * plus souvent. Les pieds posés restent à moins de 6 px du sol, pas plus d'un sur cent à plus de 4 px (avant : jusqu'à
	 * 38 px au-dessus et 11 px dedans ; après : 5,0 px au plus), et le corps monte sans à-coups : à moins de 7 px de sa
	 * hauteur moyenne sur un quart de seconde (avant : jusqu'à 7,1 px ; après : 5,9 px au plus). 1.54.10 (R15) : aussi de biais
	 * à 30° (pas plus de deux pieds sur cent à plus de 4 px : un smilodon au trot, 5,3 px, 1,4 %), et à 30 et 144 images par
	 * seconde (les pieds posés mesurés comptés selon les images) ; le temps sans aucun pied posé ({@link #SANS_PIED_ESCALIER},
	 * {@link #SANS_PIED_FACE_PAS}, {@link #SANS_PIED_FACE_TROT}). Les 180 courses en parallèle. 1.54.18 (R24) : de face, l'allure
	 * d'escalier installée (à plus de 90 %), le corps penché de {@link MontureAllure#PITCH_ESC} au plus et jamais plus vite que
	 * {@link MontureAllure#ESC_VTANG} (avant : jusqu'à 380°/s au pas, 580 au trot), et au pas, à 60 et 144 images par seconde,
	 * {@link #SANS_PIED_FACE_PAS_MAX} au plus sans aucun pied posé ; de biais, aucune allure d'escalier (les mêmes poses
	 * qu'avant : {@link #horsDeLEscalierDeFaceLesMemesPoses}).
	 */
	@Test
	void surUnEscalierDeFaceEtDeBiais() throws IOException {
		List<Marches> cas = new ArrayList<>();
		for (String id : MontureAllureTest.ANIMAUX) {
			for (double biais : new double[] {0, 30, 45}) {
				for (double fps : new double[] {30, 60, 144}) {
					for (double ratio : new double[] {0.15, 0.4}) {
						cas.add(new Marches(id, biais, ratio, fps));
					}
				}
			}
		}
		Bilan[] res = new Bilan[cas.size()];
		IntStream.range(0, cas.size()).parallel().forEach(k -> {
			Marches c = cas.get(k);
			try {
				res[k] = run(MontureAllureTest.bete(c.id()), escalier(c.biais()), c.ratio(), c.fps());
			} catch (IOException ex) {
				throw new UncheckedIOException(ex);
			}
		});
		StringBuilder out = new StringBuilder();
		double[] face = new double[2], nFace = new double[2];
		for (int k = 0; k < cas.size(); k++) {
			Marches c = cas.get(k);
			Bilan r = res[k];
			out.append(c).append(" : ").append(r).append('\n');
			assertTrue(r.n() > 50 * c.fps() / 60, c + " : trop peu de pieds posés mesurés (" + r.n() + ")");
			assertTrue(r.flotte() < 6 && r.entre() < 6, c + " : " + r);
			assertTrue(r.partFlotte() + r.partEntre() <= (c.biais() == 30 ? 0.02 : 0.01), c + " : " + r);
			assertTrue(r.saccade() < 7, c + " : le corps monte par à-coups, " + r);
			assertTrue(r.volMax() <= SANS_PIED_ESCALIER, c + " : trop longtemps sans aucun pied posé, " + r);
			if (c.biais() == 0) {
				int g = c.ratio() < 0.2 ? 0 : 1;
				face[g] += r.vol();
				nFace[g]++;
				assertTrue(r.esc() > 0.9, c + " : l'allure d'escalier, " + r.esc());
				assertTrue(r.tangage() <= MontureAllure.PITCH_ESC + 1e-9, c + " : le corps penche trop, " + r);
				assertTrue(r.vTangage() <= MontureAllure.ESC_VTANG + 1e-6, c + " : le corps penche par à-coups, " + r);
				assertTrue(c.ratio() > 0.2 || c.fps() < 60 || r.volMax() <= SANS_PIED_FACE_PAS_MAX, c + " : trop longtemps sans aucun pied posé, " + r);
			} else {
				assertEquals(0, r.esc(), c + " : l'allure d'escalier");
			}
		}
		System.out.print(out);
		System.out.printf(Locale.ROOT, "escalier de face, sans aucun pied posé : %.1f %% du temps au pas, %.1f %% au trot%n", 100 * face[0] / nFace[0], 100 * face[1] / nFace[1]);
		assertTrue(face[0] / nFace[0] <= SANS_PIED_FACE_PAS, "au pas, sur l'escalier de face : " + face[0] / nFace[0]);
		assertTrue(face[1] / nFace[1] <= SANS_PIED_FACE_TROT, "au trot, sur l'escalier de face : " + face[1] / nFace[1]);
	}

	/**
	 * 1.54.18 (R24) : hors de l'escalier de face, l'allure d'escalier ne change rien : les dix animaux, au pas et au trot, à 30,
	 * 60 et 144 images par seconde, sur le plat, une pente douce (14°), un escalier de dalles (une pente de 27°), la marche, la
	 * dalle, la neige et l'escalier pris de biais à 30° et 45° : les mêmes poses (os, pieds, corps), image par image, au bit
	 * près, qu'elle soit permise ou non (un véhicule ne l'a jamais), et elle ne s'installe jamais.
	 */
	@Test
	void horsDeLEscalierDeFaceLesMemesPoses() throws IOException {
		String[] noms = {"le plat", "une pente douce", "un escalier de dalles", "la marche", "la dalle", "la neige", "l'escalier à 30°", "l'escalier à 45°"};
		List<DoubleBinaryOperator> sols = List.of((x, z) -> 0, (x, z) -> Math.max(0, Math.min(2, (z - 6) * 0.25)),
				(x, z) -> z < 6 ? 0 : Math.min(4, Math.floor(z - 6) + 1) / 2, MARCHE, DALLE, NEIGE, escalier(30), escalier(45));
		List<String> cas = new ArrayList<>();
		for (String id : MontureAllureTest.ANIMAUX) {
			for (int k = 0; k < sols.size(); k++) {
				for (double fps : new double[] {30, 60, 144}) {
					for (double ratio : new double[] {0.15, 0.4}) {
						cas.add(id + ";" + k + ";" + fps + ";" + ratio);
					}
				}
			}
		}
		String[] res = new String[cas.size()];
		IntStream.range(0, cas.size()).parallel().forEach(c -> {
			String[] a = cas.get(c).split(";");
			int k = Integer.parseInt(a[1]);
			double fps = Double.parseDouble(a[2]), ratio = Double.parseDouble(a[3]);
			String nom = a[0] + " sur " + noms[k] + " à " + ratio + ", " + (int) fps + " images/s";
			try {
				List<int[]> sans = new ArrayList<>();
				run(MontureAllureTest.bete(a[0]), sols.get(k), ratio, fps, false, (s, pose, on, tp) -> sans.add(image(s, pose, on, tp)));
				int[] i = {0};
				double[] esc = {0};
				run(MontureAllureTest.bete(a[0]), sols.get(k), ratio, fps, true, (s, pose, on, tp) -> {
					if (i[0] < sans.size() && !Arrays.equals(sans.get(i[0]), image(s, pose, on, tp)) && res[c] == null) {
						res[c] = nom + " : une autre pose à l'image " + i[0];
					}
					i[0]++;
					esc[0] = Math.max(esc[0], s.pieds.esc);
				});
				if (res[c] == null && (i[0] != sans.size() || esc[0] != 0)) {
					res[c] = nom + " : " + i[0] + " images contre " + sans.size() + ", allure d'escalier " + esc[0];
				}
			} catch (IOException ex) {
				throw new UncheckedIOException(ex);
			}
		});
		for (String r : res) {
			if (r != null) {
				fail(r);
			}
		}
	}

	/**
	 * Une image d'une course, bit à bit : les os de la pose, le corps posé sur le sol ({@link MontureAllure.Moteur#terrainPose}),
	 * les pieds.
	 */
	private static int[] image(MontureRig.State s, BbModel.Pose pose, boolean on, double[] tp) {
		int n = 0;
		for (float[][] a : List.of(pose.rot, pose.pos, pose.scale)) {
			for (float[] r : a) {
				n += r.length;
			}
		}
		int[] out = new int[n + 2 * tp.length + 1 + 4];
		int k = 0;
		for (float[][] a : List.of(pose.rot, pose.pos, pose.scale)) {
			for (float[] r : a) {
				for (float x : r) {
					out[k++] = Float.floatToRawIntBits(x);
				}
			}
		}
		for (double x : tp) {
			long l = Double.doubleToRawLongBits(on ? x : 0);
			out[k++] = (int) l;
			out[k++] = (int) (l >>> 32);
		}
		out[k++] = on ? 1 : 0;
		for (int i = 0; i < 4; i++) {
			out[k++] = s.pieds.mode[i];
		}
		return out;
	}
}
