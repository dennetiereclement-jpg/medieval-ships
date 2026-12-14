package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.util.Locale;
import java.util.function.DoubleBinaryOperator;

import org.junit.jupiter.api.Test;

import fr.medievalships.client.model.MontureAllureTest.Bete;

/**
 * 1.54.10 (R16) : le tangage des animaux sur le petit relief (la revue de la vue {@code 7_relief} trouvait l'ours de la grue
 * « très cabré » sur la dalle). Le corps est posé sur le plan de ses pieds ({@link MontureAllure.Moteur#terrainPose}), borné à
 * {@link MontureAllure#PITCH_T} ; l'os du corps y ajoute le tangage de l'allure ({@link MontureRig#BODY_MAX} au plus).
 *
 * <p>Ce que le test garde, les dix animaux au pas, au trot et à l'allure d'un attelé lancé (0,68 de sa course : l'ours de la
 * grue de la vue 7, poussée à 4,4 b/s), à 60 images par seconde :
 * <ul>
 * <li>sur une dalle (8 px), un quadrupède ne penche pas plus que la pente de la dalle sous ses pieds (8 px sur l'écart de ses
 * pieds avant et arrière), à 6° près. L'ours : 14,6° au plus pour une pente de 13,7°, 11,0° à l'allure de la grue ; le pire
 * est le loup au trot, 22,6° pour 17,7° (un pied en l'air, le plan des pieds posés penche plus que la dalle) ;</li>
 * <li>sur la marche d'un bloc, jamais plus que {@link MontureAllure#PITCH_T} (l'ours : 27°, le cheval 28°, le chameau, le
 * sanglier, le loup, le tricératops et la tortue 30°) ;</li>
 * <li>avec l'os du corps, jamais plus que {@code PITCH_T + BODY_MAX} (36,5° au pire mesuré ; l'ours 30,5°).</li>
 * </ul>
 * La vue 7 saisit l'ours l'avant sur la marche d'un bloc, les pieds arrière dans le creux entre la dalle et la marche : 16 px
 * sur 33 px d'écart des pieds, soit 26° de pente ; ce n'est pas la dalle seule.
 */
class MontureTangageTest {
	/**
	 * Une course à {@code ratio} de la course sur {@code sol}, 60 images par seconde (comme {@link MontureMarcheTest#run}) :
	 * {le tangage du corps posé le plus fort, celui du corps posé et de l'os du corps ensemble (degrés)}.
	 */
	static double[] run(Bete b, DoubleBinaryOperator sol, double ratio) {
		MontureAllure.Moteur e = b.rig().moteur();
		MontureRig.State s = new MontureRig.State();
		s.walkRatio = b.walk();
		s.seed = 1.7;
		BbModel.Pose pose = b.model().newPose();
		double v = ratio * b.fiche().vitesse().course() / 20, stride = b.stride(ratio);
		double dt = 1 / 60.0, t = 0, dist = 0, ph = 0, y = 0, vy = 0, last = 0, prev = 0, air = 0, ticks = 0;
		double[] rest = new double[2], tp = new double[5];
		double sol0 = 0, avecCorps = 0;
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
			if (t >= 1.5 && e.terrainPose(s.pieds, baseY, tp)) {
				sol0 = Math.max(sol0, Math.abs(tp[0]));
				avecCorps = Math.max(avecCorps, Math.max(Math.abs(tp[0] + s.pieds.bodyPitch), Math.abs(tp[0] - s.pieds.bodyPitch)));
			}
		}
		return new double[] {sol0, avecCorps};
	}

	/** L'écart (px) entre les pieds avant et arrière au repos ; 0 pour un bipède. */
	static double ecart(Bete b) {
		MontureAllure.Moteur e = b.rig().moteur();
		if (MontureAllure.legs(e.style()) < 4) {
			return 0;
		}
		double[] rest = new double[2];
		double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
		for (int i = 0; i < 4; i++) {
			if (e.footRest(i, rest)) {
				lo = Math.min(lo, rest[1]);
				hi = Math.max(hi, rest[1]);
			}
		}
		return hi > lo ? (hi - lo) * 16 : 0;
	}

	@Test
	void surLaDalleLeCorpsSuitLaPenteDeSesPieds() throws IOException {
		for (String id : MontureAllureTest.ANIMAUX) {
			Bete b = MontureAllureTest.bete(id);
			double ec = ecart(b), pente = ec > 0 ? Math.toDegrees(Math.atan(8 / ec)) : MontureAllure.PITCH_T;
			for (double ratio : new double[] {0.15, 0.4, 0.68}) {
				double[] d = run(b, MontureMarcheTest.DALLE, ratio), m = run(b, MontureMarcheTest.MARCHE, ratio);
				String nom = String.format(Locale.ROOT, "%s à %.2f : dalle %.1f° (pente %.1f°), avec le corps %.1f° ; marche %.1f°, avec le corps %.1f°", id,
						ratio, d[0], pente, d[1], m[0], m[1]);
				System.out.println(nom);
				assertTrue(d[0] <= Math.min(pente, MontureAllure.PITCH_T) + 6, nom + " : sur la dalle, plus penché que la dalle");
				assertTrue(m[0] <= MontureAllure.PITCH_T + 1e-6, nom + " : au-delà du tangage permis");
				assertTrue(Math.max(d[1], m[1]) <= MontureAllure.PITCH_T + MontureRig.BODY_MAX + 1e-6, nom + " : avec l'os du corps");
			}
		}
	}
}
