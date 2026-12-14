package fr.medievalships.client.model;

/**
 * 1.54.0 (équipe R, R7) : les choses pendues se balancent (le principe « Zelda »). Un os {@code swing_<n>} est un pendule
 * accroché à son pivot, ses cubes pendus dessous : une lanterne, la caisse d'une grue, un seau, une sacoche. Il pend
 * d'aplomb, quelle que soit l'assiette de ce qui le porte. Il part en arrière quand le véhicule accélère, en avant quand il
 * freine, vers l'extérieur dans un virage, et les cahots du relief et le tangage de la caisse le secouent. Puis il revient,
 * amorti.
 *
 * <p>Un pendule simple sur deux axes, dans le monde : {@code θ'' = −(g + aHaut)/L · sin θ − aCôté/L · cos θ − 2ζω₀ θ'}, où
 * {@code a} est l'accélération de son point d'attache. Les angles suivent le sens des rotations Blockbench : x positif, le
 * bas part vers l'avant (le nez se lève) ; z positif, le bas part vers la droite (le flanc droit se lève). L'os tourne de
 * l'angle du pendule moins l'assiette de ce qui le porte, borné en douceur à {@link #MAX} (en tout : un cône). Tout est
 * côté client : le serveur n'en sait rien. Rien ne bouge sans os {@code swing_*}, sauf la voile ({@code sail}) qui suit le
 * virage.
 *
 * <p>Fonctions pures, sans état caché ni allocation par image ({@link Etat} est la mémoire d'une monture).
 */
public final class MontureBalancier {
	private MontureBalancier() {
	}

	/** La pesanteur (blocs/s²) : la vraie, un balancement lent et lisible (une lanterne de 5 px bat à peu près une fois par seconde). */
	public static final double GRAVITE = 9.81;
	/** La part de l'amortissement critique : une lanterne lâchée bat trois ou quatre fois avant de s'arrêter. */
	public static final double AMORTI = 0.12;
	/** L'angle de l'os par rapport à ce qui le porte (degrés) : jamais au-delà ({@link #soft}) ; linéaire jusqu'à {@link #LINEAIRE}. */
	public static final double MAX = MontureRig.SWING_MAX, LINEAIRE = 0.6 * MAX;
	/** L'angle du pendule dans le monde (degrés) : la butée qui l'empêche de faire le tour. */
	public static final double ARRET = 80;
	/** Le sous-pas d'intégration (s) : le même mouvement à 5 et à 240 images par seconde. */
	public static final double PAS = 1 / 240.0;
	/** Au-delà de cet écart entre deux images (s : une pause, une monture qui revient en vue), le pendule repart du repos. */
	public static final double TROU = 0.25;
	/** L'accélération d'un point d'attache (blocs/s²), au plus : un choc ne lance pas le pendule par-dessus la butée. */
	public static final double ACC_MAX = 3 * GRAVITE;
	/**
	 * Les cahots : ce que bouge le point d'attache quand la caisse tangue, roule ou monte, en parts (la caisse et ses
	 * attaches en amortissent la moitié), et au plus par image (degrés, blocs : au-delà, un saut de la pose, pas un cahot).
	 */
	public static final double CAHOTS = 0.5, SAUT_ANGLE = 15, SAUT_HAUTEUR = 0.5;
	/** La longueur d'un pendule (blocs : de son pivot au milieu de ses cubes), bornée. */
	public static final double LONG_MIN = 0.06, LONG_MAX = 2;
	/**
	 * 1.54.1 : la part des forces qui mènent les pendules (l'accélération, le virage, les cahots), le seul réglage de
	 * l'ensemble : 1 tel quel, 0,5 deux fois moins de balancement. La pièce pend toujours d'aplomb quand ce qui la porte
	 * penche.
	 */
	public static final double FORCE = 1;
	/** Les pendules d'une monture ({@code swing_0..swing_15}), plus un pour la voile. */
	public static final int SLOTS = 16, VOILE = SLOTS;
	/** Ce que la voile tourne (degrés de lacet) par degré du pendule qui la mène, et au plus. */
	public static final double VOILE_PART = 0.5, VOILE_MAX = 8;

	/**
	 * La mémoire des pendules d'une monture d'une image à l'autre (un par monture, jamais copiée) : l'instant, l'assiette des
	 * deux porteurs (0 : la caisse, {@code body} ; 1 : le châssis seul) et leurs vitesses, et par pendule
	 * {θx, ωx, θz, ωz} (radians, dans le monde).
	 */
	public static final class Etat {
		double last = Double.NaN;
		/** Les vitesses des porteurs sont-elles lues (une image après le repos) ? Avant, pas de cahot. */
		boolean primed;
		/** Par porteur : {tangage, roulis (degrés), hauteur (blocs)}, leurs vitesses sur la dernière image, ce qu'elles ont changé. */
		final double[] pose = new double[6], vit = new double[6], dv = new double[6];
		final double[] st = new double[4 * (SLOTS + 1)];

		/** Le pendule {@code slot} : son angle dans le monde (degrés), x (avant) ou z (droite). */
		public double angle(int slot, int axis) {
			return Math.toDegrees(st[4 * slot + (axis == 0 ? 0 : 2)]);
		}

		/** L'assiette du porteur {@code c} (0 : la caisse, 1 : le châssis) à la dernière image : tangage, roulis (degrés). */
		public double carrier(int c, int axis) {
			return pose[3 * c + (axis == 0 ? 0 : 1)];
		}

		/** Oublie tout : le prochain {@link MontureBalancier#advance} repart du repos. */
		public void reset() {
			last = Double.NaN;
			primed = false;
			java.util.Arrays.fill(st, 0);
			java.util.Arrays.fill(pose, 0);
			java.util.Arrays.fill(vit, 0);
			java.util.Arrays.fill(dv, 0);
		}
	}

	/**
	 * Avance un pendule de {@code dt} secondes (en sous-pas de {@link #PAS} au plus), les accélérations de son point d'attache
	 * tenues pendant ce temps.
	 *
	 * @param st     {θx, ωx, θz, ωz} à partir de {@code o} (radians, rad/s ; dans le monde)
	 * @param length sa longueur (blocs)
	 * @param fwd    l'accélération de son point d'attache vers l'avant (blocs/s²)
	 * @param right  vers la droite (blocs/s²)
	 * @param up     vers le haut (blocs/s²) : elle s'ajoute à la pesanteur
	 */
	public static void step(double[] st, int o, double length, double fwd, double right, double up, double dt) {
		if (!(dt > 0)) {
			return;
		}
		double l = clamp(length, LONG_MIN, LONG_MAX);
		double g = clamp(GRAVITE + clamp(up, -ACC_MAX, ACC_MAX), 0.2 * GRAVITE, 3 * GRAVITE);
		double f = clamp(fwd, -ACC_MAX, ACC_MAX), r = clamp(right, -ACC_MAX, ACC_MAX);
		double w0 = Math.sqrt(GRAVITE / l), c = 2 * AMORTI * w0, stop = Math.toRadians(ARRET);
		int steps = Math.max(1, Math.min(240, (int) Math.ceil(dt / PAS)));
		double h = dt / steps;
		for (int k = 0; k < steps; k++) {
			for (int a = 0; a < 2; a++) {
				int i = o + 2 * a;
				double th = st[i], om = st[i + 1], drive = a == 0 ? f : r;
				om += (-(g / l) * Math.sin(th) - (drive / l) * Math.cos(th) - c * om) * h;
				th += om * h;
				if (Math.abs(th) > stop) {
					th = Math.copySign(stop, th);
					om = 0;
				}
				st[i] = th;
				st[i + 1] = om;
			}
		}
	}

	/**
	 * Le point d'attache change de vitesse d'un coup ({@code dFwd, dRight, dUp} : blocs/s) : le pendule garde la sienne, sa
	 * vitesse angulaire change d'autant (la part perpendiculaire à sa tige). Un cahot est une suite de ces coups : le même
	 * déplacement du pendule à toutes les cadences d'image.
	 */
	public static void kick(double[] st, int o, double length, double dFwd, double dRight, double dUp) {
		double l = clamp(length, LONG_MIN, LONG_MAX);
		st[o + 1] -= (dFwd * Math.cos(st[o]) + dUp * Math.sin(st[o])) / l;
		st[o + 3] -= (dRight * Math.cos(st[o + 2]) + dUp * Math.sin(st[o + 2])) / l;
	}

	/** Le pendule au repos sous ces accélérations (sans vitesse) : l'angle où la pesanteur et l'accélération s'équilibrent. */
	public static void rest(double[] st, int o, double fwd, double right, double up) {
		double g = clamp(GRAVITE + clamp(up, -ACC_MAX, ACC_MAX), 0.2 * GRAVITE, 3 * GRAVITE), stop = Math.toRadians(ARRET);
		st[o] = clamp(Math.atan2(-clamp(fwd, -ACC_MAX, ACC_MAX), g), -stop, stop);
		st[o + 2] = clamp(Math.atan2(-clamp(right, -ACC_MAX, ACC_MAX), g), -stop, stop);
		st[o + 1] = st[o + 3] = 0;
	}

	/**
	 * Avance tous les pendules d'une monture jusqu'à l'instant {@code t} (secondes ; une fois par image).
	 *
	 * @param fwd     l'accélération de la monture vers l'avant (blocs/s² ; négative en freinant)
	 * @param right   vers la droite (blocs/s² : vitesse × vitesse de virage, positive dans un virage à droite)
	 * @param carrier l'assiette des deux porteurs dans le monde : {tangage, roulis (degrés, sens Blockbench), hauteur (blocs)}
	 *                de la caisse, puis du châssis
	 * @param piv     par pendule ({@code slot}) : {longueur, hauteur, avance, droite du pivot (blocs : la hauteur au-dessus du
	 *                sol, l'avance devant le centre du tangage), porteur (0 ou 1)} ; null : pas de pendule
	 */
	public static void advance(Etat e, double t, double fwd, double right, double[] carrier, double[][] piv) {
		fwd *= FORCE;
		right *= FORCE;
		double dt = t - e.last;
		boolean fresh = Double.isNaN(e.last) || !(dt >= 0) || dt > TROU;
		if (!fresh && dt < 1e-5) {
			return;
		}
		if (fresh) {
			System.arraycopy(carrier, 0, e.pose, 0, 6);
			java.util.Arrays.fill(e.vit, 0);
			java.util.Arrays.fill(e.dv, 0);
			e.primed = false;
		} else {
			// les cahots : la vitesse des porteurs sur cette image (un saut de la pose borné), ce qu'elle a changé
			for (int i = 0; i < 6; i++) {
				double lim = i % 3 == 2 ? SAUT_HAUTEUR : SAUT_ANGLE;
				double v = clamp(carrier[i] - e.pose[i], -lim, lim) / dt;
				e.dv[i] = e.primed ? v - e.vit[i] : 0;
				e.vit[i] = v;
				e.pose[i] = carrier[i];
			}
			e.primed = true;
		}
		e.last = t;
		for (int s = 0; s < piv.length && s <= SLOTS; s++) {
			double[] p = piv[s];
			if (p == null) {
				continue;
			}
			if (fresh) {
				rest(e.st, 4 * s, fwd, right, 0);
				continue;
			}
			int c = p[4] > 0.5 ? 1 : 0;
			double dp = Math.toRadians(e.dv[3 * c]), dr = Math.toRadians(e.dv[3 * c + 1]), dy = e.dv[3 * c + 2];
			// le point d'attache, à sa hauteur au-dessus du centre du tangage : il recule quand le nez se lève, part à gauche
			// quand le flanc droit se lève, et monte avec l'avant (le tangage) ou la droite (le roulis)
			double k = CAHOTS * FORCE;
			kick(e.st, 4 * s, p[0], -k * p[1] * dp, -k * p[1] * dr, k * (dy + p[2] * dp + p[3] * dr));
			step(e.st, 4 * s, p[0], fwd, right, 0, dt);
		}
	}

	/**
	 * L'angle de l'os (degrés) : celui du pendule dans le monde moins l'assiette de ce qui le porte, borné en douceur à
	 * {@link #MAX} ({@link #soft}). La borne vaut pour l'inclinaison totale (un cône de {@link #MAX} autour de la verticale
	 * du porteur) : en freinant dans un virage, l'os ne va pas à fond sur les deux axes à la fois.
	 */
	public static double bone(Etat e, int slot, int axis, int carrier) {
		return cone(relative(e, slot, 0, carrier), relative(e, slot, 2, carrier), axis);
	}

	/** L'angle du pendule par rapport à ce qui le porte (degrés, sans borne), x (avant) ou z (droite). */
	public static double relative(Etat e, int slot, int axis, int carrier) {
		return e.angle(slot, axis) - e.carrier(carrier, axis);
	}

	/** (x, z) ramenés en douceur dans le cône de {@link #MAX} (linéaire jusqu'à {@link #LINEAIRE}) : x ou z (degrés). */
	public static double cone(double x, double z, int axis) {
		double m = Math.hypot(x, z);
		if (!(m > LINEAIRE)) {
			double v = axis == 0 ? x : z;
			return Double.isNaN(m) ? 0 : v;
		}
		return (axis == 0 ? x : z) * (soft(m) / m);
	}

	/**
	 * 1.54.1 : un pendule pendu sous un os animé (la tête, le cou d'un animal). {@code (x, z)} est l'angle voulu par rapport
	 * au porteur ; l'os, lui, tourne par rapport à son parent, que les os animés entre eux ont tourné. Le résultat est l'angle
	 * (x, z) par rapport au parent qui donne la même direction du bas dans le monde : la pièce reste d'aplomb quand la tête
	 * hoche. Seule la direction du bas compte : la pièce tourne en lacet avec la tête, comme une lanterne sur son crochet.
	 *
	 * @param moved la rotation du parent de l'os dans le repère du porteur, dans cette pose (3 × 3, par lignes)
	 * @param rest  la même au repos (à la pose du modèle, l'os ne tourne pas)
	 * @param out   {x, z} par rapport au parent (degrés), sans borne ({@link #cone} ensuite)
	 */
	public static void inParent(double x, double z, double[] moved, double[] rest, double[] out) {
		double rx = Math.toRadians(x), rz = Math.toRadians(z);
		// le bas de l'os dans le repère du porteur (rotation Blockbench (x, 0, z) de (0, −1, 0)), puis du parent
		double dx = Math.sin(rz) * Math.cos(rx), dy = -Math.cos(rz) * Math.cos(rx), dz = -Math.sin(rx);
		double vx = rest[0] * dx + rest[1] * dy + rest[2] * dz;
		double vy = rest[3] * dx + rest[4] * dy + rest[5] * dz;
		double vz = rest[6] * dx + rest[7] * dy + rest[8] * dz;
		double px = moved[0] * vx + moved[3] * vy + moved[6] * vz;
		double py = moved[1] * vx + moved[4] * vy + moved[7] * vz;
		double pz = moved[2] * vx + moved[5] * vy + moved[8] * vz;
		out[0] = Math.toDegrees(Math.asin(clamp(-pz, -1, 1)));
		out[1] = Math.toDegrees(Math.atan2(px, -py));
	}

	/** La rotation Blockbench (degrés, Rz · Ry · Rx, comme {@code BbModel}) multipliée à droite de {@code m} (3 × 3, par lignes). */
	public static void rotate(double[] m, double ax, double ay, double az, double[] tmp) {
		double a = Math.toRadians(ax), b = Math.toRadians(ay), c = Math.toRadians(az);
		double ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), cc = Math.cos(c), sc = Math.sin(c);
		double r0 = cc * cb, r1 = cc * sb * sa - sc * ca, r2 = cc * sb * ca + sc * sa;
		double r3 = sc * cb, r4 = sc * sb * sa + cc * ca, r5 = sc * sb * ca - cc * sa;
		double r6 = -sb, r7 = cb * sa, r8 = cb * ca;
		for (int i = 0; i < 3; i++) {
			double m0 = m[3 * i], m1 = m[3 * i + 1], m2 = m[3 * i + 2];
			tmp[3 * i] = m0 * r0 + m1 * r3 + m2 * r6;
			tmp[3 * i + 1] = m0 * r1 + m1 * r4 + m2 * r7;
			tmp[3 * i + 2] = m0 * r2 + m1 * r5 + m2 * r8;
		}
		System.arraycopy(tmp, 0, m, 0, 9);
	}

	/** La matrice identité dans {@code m} (3 × 3, par lignes). */
	public static void identity(double[] m) {
		java.util.Arrays.fill(m, 0);
		m[0] = m[4] = m[8] = 1;
	}

	/** Linéaire jusqu'à {@link #LINEAIRE}, puis l'angle s'approche de {@link #MAX} sans l'atteindre (dérivée continue). */
	public static double soft(double deg) {
		double a = Math.abs(deg);
		if (!(a > LINEAIRE)) {
			return Double.isNaN(deg) ? 0 : deg;
		}
		double span = MAX - LINEAIRE;
		return Math.copySign(LINEAIRE + span * Math.tanh((a - LINEAIRE) / span), deg);
	}

	/** Le lacet que la voile prend dans un virage (degrés, positif à gauche) : elle reste en arrière, vers l'extérieur. */
	public static double sailYaw(Etat e) {
		return clamp(-VOILE_PART * e.angle(VOILE, 1), -VOILE_MAX, VOILE_MAX);
	}

	private static double clamp(double v, double lo, double hi) {
		return Double.isNaN(v) ? 0 : Math.max(lo, Math.min(hi, v));
	}
}
