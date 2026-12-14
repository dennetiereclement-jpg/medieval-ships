package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.util.Locale;
import java.util.function.DoubleBinaryOperator;

import org.junit.jupiter.api.Test;

import fr.medievalships.client.model.MontureAllureTest.Bete;

/**
 * 1.54.5 (équipe R, R12) : les pieds au bord d'une marche d'un bloc, avec le sol de 1.52 ({@link MontureAllure.Moteur#measure}).
 * La monture monte sur un palier d'un bloc puis en redescend ; chaque pied posé, à chaque image, ne flotte pas au-dessus du
 * sol qui est sous lui et n'entre pas dans le bloc. Avant 1.54.5, au passage de l'arête, un pied posé flottait jusqu'à 18 px
 * (la patte qui ne l'atteignait pas, le corps encore en haut) ou entrait jusqu'à 17 px dans le bloc.
 */
public class MontureMarcheTest {
	/** Un palier d'un bloc, de z = 6 à z = 14 : on y monte, on en redescend. */
	static final DoubleBinaryOperator MARCHE = (x, z) -> z >= 6 && z < 14 ? 1.0 : 0;

	/** Ce qu'une course a donné : le plus haut au-dessus du sol et le plus profond dans le bloc (px), et leurs parts. */
	record Bilan(double flotte, double entre, int n, int nFlotte, int nEntre) {
		double partFlotte() {
			return (double) nFlotte / Math.max(1, n);
		}

		double partEntre() {
			return (double) nEntre / Math.max(1, n);
		}

		@Override
		public String toString() {
			return String.format(Locale.ROOT, "flotte %.1f px (%.1f %%), entre %.1f px (%.1f %%)", flotte, 100 * partFlotte(), entre,
					100 * partEntre());
		}
	}

	/**
	 * Un point au-dessus du sol : sa hauteur (blocs) ; dans le bloc : moins sa plus courte sortie, par le haut ou par la face de
	 * la marche (un pied qui touche la face d'un rien n'est pas enfoncé d'un bloc).
	 */
	static double depth(DoubleBinaryOperator sol, double x, double z, double y) {
		double g = sol.applyAsDouble(x, z);
		if (y >= g) {
			return y - g;
		}
		double d = g - y;
		for (double e = 1 / 64.0; e < d; e += 1 / 64.0) {
			if (sol.applyAsDouble(x, z + e) <= y || sol.applyAsDouble(x, z - e) <= y || sol.applyAsDouble(x + e, z) <= y
					|| sol.applyAsDouble(x - e, z) <= y) {
				return -e;
			}
		}
		return -d;
	}

	/**
	 * Une course à {@code ratio} de la course sur {@code sol}, {@code fps} images par seconde, jusqu'à 18 blocs : la hauteur de
	 * la monture suit le plus haut sol sous ses pieds au repos (comme {@link MontureTerrainTest#run}), et chaque image se fait
	 * dans l'ordre du rendu (la distance, puis la mesure du sol, puis les pieds). Chaque pied posé : le plus bas de sa pince, de
	 * son appui et de son talon par rapport au sol sous lui ({@link #depth}). Hors du départ et des sauts.
	 */
	static Bilan run(Bete b, DoubleBinaryOperator sol, double ratio, double fps) {
		MontureAllure.Moteur e = b.rig().moteur();
		MontureRig.State s = new MontureRig.State();
		s.walkRatio = b.walk();
		s.seed = 1.7;
		BbModel.Pose pose = b.model().newPose();
		double v = ratio * b.fiche().vitesse().course() / 20, stride = b.stride(ratio);
		double dt = 1 / fps, t = 0, dist = 0, ph = 0, y = 0, vy = 0, last = 0, prev = 0, air = 0, ticks = 0;
		double[] rest = new double[2], o = new double[3], tp = new double[5], sh = new double[3];
		double flotte = 0, entre = 0;
		int n = 0, nf = 0, ne = 0;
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
			if (t < 1.5 || air > 0.5) {
				continue;
			}
			for (int i = 0; i < MontureAllure.legs(e.style()); i++) {
				if (s.pieds.mode[i] != 0 || e.pattes[i] == null) {
					continue;
				}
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
					h = Math.min(h, depth(sol, ax, dist + az, baseY + ay) * 16);
				}
				n++;
				flotte = Math.max(flotte, h);
				entre = Math.max(entre, -h);
				nf += h > 4 ? 1 : 0;
				ne += h < -4 ? 1 : 0;
			}
		}
		return new Bilan(flotte, entre, n, nf, ne);
	}

	/**
	 * À l'arrêt sur {@code sol}, la monture à la hauteur {@code baseY} : trois secondes à 60 images par seconde, puis, pendant
	 * une seconde, le plus bas et le plus haut des pieds posés par rapport au sol sous eux (px, {@link #depth}).
	 */
	static double[] still(Bete b, DoubleBinaryOperator sol, double baseY) {
		MontureAllure.Moteur e = b.rig().moteur();
		MontureRig.State s = new MontureRig.State();
		s.walkRatio = b.walk();
		s.seed = 1.7;
		BbModel.Pose pose = b.model().newPose();
		double[] o = new double[3], tp = new double[5], sh = new double[3];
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
					h = Math.min(h, depth(sol, ax, az, baseY + ay) * 16);
				}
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
	 * Les dix animaux, au pas et au trot, à 60 images par seconde : aucun pied posé ne flotte de plus de 8 px ni n'entre de plus
	 * de 8 px dans le bloc, et moins de 2 % des pieds posés sont à plus de 4 px du sol (avant 1.54.5 : jusqu'à 18 px au-dessus,
	 * 17 px dedans, et jusqu'à 8 % des pieds à plus de 4 px au-dessus).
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
				assertTrue(r.flotte() < 8, id + " : un pied posé flotte, " + r);
				assertTrue(r.entre() < 8, id + " : un pied posé entre dans la marche, " + r);
				assertTrue(r.partFlotte() < 0.02 && r.partEntre() < 0.02, id + " : trop de pieds loin du sol, " + r);
			}
		}
		System.out.print(out);
	}

	/** Pareil à 30 et à 144 images par seconde (les bornes un peu plus larges : 9 px). */
	@Test
	void auBordDUneMarcheAutantA30QuA144Images() throws IOException {
		for (String id : new String[] {"cheval_mecanique", "ours_mecanique", "smilodon_vapeur", "raptor_mecanique", "tortue_mecanique"}) {
			Bete b = MontureAllureTest.bete(id);
			for (double fps : new double[] {30, 144}) {
				for (double ratio : new double[] {0.15, 0.4}) {
					Bilan r = run(b, MARCHE, ratio, fps);
					String nom = id + " à " + ratio + ", " + (int) fps + " images/s";
					assertTrue(r.flotte() < 9 && r.entre() < 9, nom + " : " + r);
					assertTrue(r.partFlotte() < 0.02 && r.partEntre() < 0.02, nom + " : " + r);
				}
			}
		}
	}
}
