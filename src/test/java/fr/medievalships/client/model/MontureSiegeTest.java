package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.util.Arrays;

import org.junit.jupiter.api.Test;

/**
 * 1.54.19 (R25) : le cavalier suit sa monture ({@link MontureSiege}). Sur la moto penchée de 22 degrés, il penche de 22
 * degrés et glisse de côté avec la selle ; sur un escalier de 36,5 degrés, il bascule avec le corps posé sans quitter sa
 * place (elle suivait déjà le corps) ; à l'arrêt sur le plat, la correction est l'identité au bit près (rien n'est fait).
 */
class MontureSiegeTest {
	/** La selle de la moto : le pivot de {@code seat_0} (16,4 et 3,4 pixels), en blocs du jeu. */
	private static final double[] SELLE = {0, 16.4 / 16, -3.4 / 16};
	/** Le point d'attache d'un joueur (le point « véhicule »), depuis ses pieds. */
	private static final double[] JOUEUR = {0, 0.6, 0};

	private static double angle(double[] q) {
		return Math.toDegrees(2 * Math.atan2(Math.sqrt(q[0] * q[0] + q[1] * q[1] + q[2] * q[2]), q[3]));
	}

	/** Les pieds du passager à sa place réelle : la monture, plus la place tournée du cap, moins son point d'attache. */
	private static double[] pieds(double[] m, double yaw, double[] place, double[] a) {
		double c = Math.cos(Math.toRadians(yaw)), s = Math.sin(Math.toRadians(yaw));
		return new double[] {m[0] + place[0] * c - place[2] * s - a[0], m[1] + place[1] - a[1], m[2] + place[0] * s + place[2] * c - a[2]};
	}

	private static double[] correction(double[] seat, double yaw, double[] m, double[] place) {
		double[] p = pieds(m, yaw, place, JOUEUR), out = new double[MontureSiege.CORRECTION];
		Arrays.fill(out, Double.NaN);
		return MontureSiege.passager(seat, yaw, m[0], m[1], m[2], p[0], p[1], p[2], JOUEUR[0], JOUEUR[1], JOUEUR[2], out) ? out : null;
	}

	@Test
	void laMotoPencheeDe22DegresPencheSonCavalier() {
		double[] seat = new double[MontureSiege.TAILLE];
		MontureSiege.siege(null, null, 22, 1, SELLE[0], SELLE[1], SELLE[2], 1, seat);
		double c = Math.cos(Math.toRadians(22)), s = Math.sin(Math.toRadians(22));
		// la rotation du siège : 22 degrés autour de l'axe avant (z), comme le dessin de la moto
		assertArrayEquals(new double[] {c, -s, 0, s, c, 0, 0, 0, 1}, Arrays.copyOf(seat, 9), 1e-12);
		// la selle dessinée : partie de côté de h sin 22 (0,384 bloc) et descendue de h (1 - cos 22) (0,075 bloc)
		assertEquals(-SELLE[1] * s, seat[9], 1e-12);
		assertEquals(SELLE[1] * c, seat[10], 1e-12);
		assertEquals(SELLE[2], seat[11], 1e-12);
		assertEquals(-0.384, seat[9], 1e-3);

		// le joueur : penché de 22 degrés autour de l'axe avant, son point d'attache posé sur la selle dessinée
		double[] m = {100.5, 64, -20.5};
		double[] out = correction(seat, 0, m, SELLE);
		assertNotNull(out);
		assertEquals(22, angle(out), 1e-9);
		assertEquals(Math.sin(Math.toRadians(11)), out[2], 1e-12, "autour de z");
		assertEquals(-SELLE[1] * s, out[4] - JOUEUR[0], 1e-9, "décalage latéral de la selle");
		assertEquals(SELLE[1] * (c - 1), out[5] - JOUEUR[1], 1e-9);
		assertEquals(0, out[6] - JOUEUR[2], 1e-9);
		assertArrayEquals(new double[] {-JOUEUR[0], -JOUEUR[1], -JOUEUR[2]}, Arrays.copyOfRange(out, 7, 10), 0);

		// la moto tournée de 90 degrés : le même décalage, tourné avec elle (le cap : x' = x c - z s, z' = x s + z c)
		double[] o90 = correction(seat, 90, m, SELLE);
		assertNotNull(o90);
		assertEquals(22, angle(o90), 1e-9);
		assertEquals(0, o90[4] - JOUEUR[0], 1e-9);
		assertEquals(SELLE[1] * (c - 1), o90[5] - JOUEUR[1], 1e-9);
		assertEquals(-SELLE[1] * s, o90[6] - JOUEUR[2], 1e-9);
		assertEquals(-Math.sin(Math.toRadians(11)), o90[0], 1e-12, "l'axe avant de la moto tournée");
	}

	@Test
	void laVraieMotoPencheeDe22Degres() throws IOException {
		MontureRouesTest.V v = MontureRouesTest.vehicule("moto_vapeur");
		BbModel.Pose pose = v.model().newPose();
		MontureRig.State s = new MontureRig.State();
		s.time = 3.7;
		s.details = true;
		v.rig().pose(pose, s);
		BbModel.Bone[] bones = MontureSiege.seatBones(v.model(), v.fiche().places());
		BbModel.Bone b = MontureSiege.seatBone(bones, 0);
		assertEquals("seat_0", b.name);
		float[] d = new float[12];
		float[] delta = v.model().boneDelta(pose, b, d) ? d : null;
		double[] place = v.info().seat(0);
		assertArrayEquals(SELLE, place, 1e-6);
		double k = v.fiche().echelle();
		double[] seat = new double[MontureSiege.TAILLE];
		MontureSiege.siege(delta, null, 22, k, place[0], place[1], place[2], 1, seat);
		double[] out = correction(seat, 37, new double[] {3, 70, 9}, place);
		assertNotNull(out);
		assertEquals(22, angle(out), 1e-3);
		assertEquals(-place[1] * Math.sin(Math.toRadians(22)), seat[9], 1e-4);

		// à l'arrêt, moteur éteint, sur le plat et sans penché : la selle dessinée est la place réelle, rien n'est fait
		MontureSiege.siege(delta, null, 0, k, place[0], place[1], place[2], 1, seat);
		assertTrue(correction(seat, 37, new double[] {3, 70, 9}, place) == null, Arrays.toString(seat));
		MontureSiege.siege(delta, null, 0, k, place[0], place[1], place[2], MontureSiege.poids(0, 0, 0, null), seat);
		assertTrue(correction(seat, 37, new double[] {3, 70, 9}, place) == null);
	}

	@Test
	void surLEscalierA36Degres5IlBasculeAvecLeCorps() {
		double[] tp = {36.5, 0, 0.9, -0.15, 0.35};
		double[] seat = new double[MontureSiege.TAILLE];
		MontureSiege.siege(null, tp, 0, 1, SELLE[0], SELLE[1], SELLE[2], MontureSiege.poids(0, 0, 0, tp), seat);
		assertEquals(1.0, seat[12]);
		double c = Math.cos(Math.toRadians(36.5)), s = Math.sin(Math.toRadians(36.5));
		// Rx(-36,5) : le dessin du corps posé (MontureRenderer.terrain)
		assertArrayEquals(new double[] {1, 0, 0, 0, c, s, 0, -s, c}, Arrays.copyOf(seat, 9), 1e-12);
		// la selle dessinée est là où la place réelle la suit déjà (MontureAllure.terrainShift, getPassengerAttachmentPos)
		double[] sh = new double[3];
		MontureAllure.terrainShift(tp, SELLE[0], SELLE[1], SELLE[2], sh);
		double[] place = {SELLE[0] + sh[0], SELLE[1] + sh[1], SELLE[2] + sh[2]};
		assertArrayEquals(place, Arrays.copyOfRange(seat, 9, 12), 1e-12);
		// le joueur bascule de 36,5 degrés autour de son point d'attache, sans bouger de sa place
		double[] out = correction(seat, -63, new double[] {-7.5, 71, 12.5}, place);
		assertNotNull(out);
		assertEquals(36.5, angle(out), 1e-9);
		assertEquals(0, out[4] - JOUEUR[0], 1e-9);
		assertEquals(0, out[5] - JOUEUR[1], 1e-9);
		assertEquals(0, out[6] - JOUEUR[2], 1e-9);
		// l'axe : le côté de la monture (x local), tourné de son cap
		double cy = Math.cos(Math.toRadians(-63)), sy = Math.sin(Math.toRadians(-63)), h = Math.sin(Math.toRadians(36.5 / 2));
		assertEquals(-h * cy, out[0], 1e-12);
		assertEquals(0, out[1], 1e-12);
		assertEquals(-h * sy, out[2], 1e-12);
	}

	@Test
	void aLArretSurLePlatCEstLIdentiteAuBitPres() {
		assertEquals(0.0, MontureSiege.poids(0, 0, 0, null));
		assertEquals(0.0, MontureSiege.poids(0, 0, 0, new double[] {0, 0, 0.8, -0.2, 0}));
		double[] place = {0.35, 1.4, -0.9};
		for (double k : new double[] {1, 1.3, 2.5}) {
			double[] seat = new double[MontureSiege.TAILLE];
			MontureSiege.siege(null, null, 0, k, place[0], place[1], place[2], MontureSiege.poids(0, 0, 0, null), seat);
			assertArrayEquals(new double[] {1, 0, 0, 0, 1, 0, 0, 0, 1, place[0], place[1], place[2], 0}, seat, 0);
			for (double yaw : new double[] {0, 37.5, -151, 271}) {
				assertTrue(correction(seat, yaw, new double[] {12.25, 63, -40.75}, place) == null, "rien n'est fait (" + k + ", " + yaw + ")");
			}
			// au poids plein aussi : la selle dessinée est la place réelle
			MontureSiege.siege(null, null, 0, k, place[0], place[1], place[2], 1, seat);
			assertArrayEquals(new double[] {1, 0, 0, 0, 1, 0, 0, 0, 1, place[0], place[1], place[2], 1}, seat, 0);
			assertTrue(correction(seat, 37.5, new double[] {12.25, 63, -40.75}, place) == null);
		}
		// le poids vient à proportion (aucun saut quand elle part), plein à un dixième de sa course, un penché de 2 degrés...
		assertEquals(0.5, MontureSiege.poids(0.05, 0, 0, null), 1e-12);
		assertEquals(1.0, MontureSiege.poids(0.1, 0, 0, null));
		assertEquals(1.0, MontureSiege.poids(0, -1.5, 0, null));
		assertEquals(0.25, MontureSiege.poids(0, 0, 0.5, null), 1e-12);
		assertEquals(1.0, MontureSiege.poids(0, 0, 22, null));
		assertEquals(1.0, MontureSiege.poids(0, 0, 0, new double[] {0, 3, 0.8, -0.2, 0}));
		assertEquals(0.5, MontureSiege.poids(0, 0, 0, new double[] {0, 0, 0.8, -0.2, 0.025}), 1e-12);
		// à mi-poids : la moitié du penché et du décalage
		double[] seat = new double[MontureSiege.TAILLE];
		MontureSiege.siege(null, null, 22, 1, SELLE[0], SELLE[1], SELLE[2], 0.5, seat);
		double[] out = correction(seat, 0, new double[] {0, 64, 0}, SELLE);
		assertNotNull(out);
		assertEquals(11, angle(out), 1e-9);
		assertEquals(-0.5 * SELLE[1] * Math.sin(Math.toRadians(22)), out[4], 1e-9);
	}

	/**
	 * Un animal au trot dans un virage : la selle roule avec le corps, le cavalier aussi (une rotation de quelques degrés,
	 * pas d'un coup, son point d'attache à moins d'une demi-bloc de sa place) ; la même pose sans le corps posé ni penché.
	 */
	@Test
	void unAnimalEnViragePencheSonCavalier() throws IOException {
		MontureRouesTest.V v = MontureRouesTest.vehicule("cheval_mecanique");
		BbModel.Pose pose = v.model().newPose();
		BbModel.Bone[] bones = MontureSiege.seatBones(v.model(), v.fiche().places());
		BbModel.Bone b = MontureSiege.seatBone(bones, 0);
		assertEquals("seat_0", b.name);
		double[] place = v.info().seat(0);
		double k = v.fiche().echelle();
		MontureRig.State s = new MontureRig.State();
		double max = 0, prev = Double.NaN, jump = 0;
		for (double phase = 0; phase < 2; phase += 1 / 32.0) {
			s.ratio = 0.6;
			s.speed = 0.3;
			s.distance = 20 * phase;
			s.phase = phase;
			s.turn = 6;
			s.steer = 1;
			s.time = phase * 3;
			s.engine = 0.6;
			s.details = true;
			pose.reset();
			v.rig().pose(pose, s);
			float[] d = new float[12];
			float[] delta = v.model().boneDelta(pose, b, d) ? d : null;
			double[] seat = new double[MontureSiege.TAILLE];
			MontureSiege.siege(delta, null, 0, k, place[0], place[1], place[2], MontureSiege.poids(s.ratio, s.turn, 0, null), seat);
			double[] out = correction(seat, 15, new double[] {0, 64, 0}, place);
			assertNotNull(out);
			double a = angle(out);
			double off = Math.sqrt(Math.pow(out[4] - JOUEUR[0], 2) + Math.pow(out[5] - JOUEUR[1], 2) + Math.pow(out[6] - JOUEUR[2], 2));
			assertTrue(a < 30 && off < 0.5, "angle " + a + ", décalage " + off);
			for (double x : out) {
				assertTrue(Double.isFinite(x));
			}
			max = Math.max(max, a);
			if (!Double.isNaN(prev)) {
				jump = Math.max(jump, Math.abs(a - prev));
			}
			prev = a;
		}
		assertTrue(max > 0.5, "le corps roule dans le virage, le cavalier avec lui : " + max);
		assertTrue(jump < 3, "pas d'un coup : " + jump);
		assertFalse(Double.isNaN(max));
	}
}
