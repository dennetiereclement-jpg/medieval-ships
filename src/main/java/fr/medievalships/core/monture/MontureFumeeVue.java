package fr.medievalships.core.monture;

/**
 * 1.54.2 (équipe R) : la fumée et la vapeur d'une monture ne passent plus devant la caméra de celui qui la pilote.
 * <p>
 * En marche, la fumée traîne derrière la monture (elle ne suit que la moitié de sa vitesse, puis ralentit) : vers la caméra
 * de pilotage, qui suit derrière. Chez le joueur qui pilote, et seulement chez lui ({@code MontureClientFx},
 * {@code MontureVieClient}), chaque particule est d'abord suivie sur toute sa vie, l'œil avançant avec la monture. Si elle
 * passe à moins de {@link #rayon} de l'œil, elle part autrement :
 * <ol>
 * <li>portée par la monture (sa vitesse en avant) et montant un peu plus vite : elle traîne moins ;</li>
 * <li>sinon, en plus, poussée sur le côté où elle est déjà, de plus en plus fort ;</li>
 * <li>sinon, elle ne naît pas : la fumée s'efface autour de la caméra.</li>
 * </ol>
 * La caméra n'est pas touchée (hauteur, distance, souris, cadrage). Les autres joueurs voient la fumée comme avant ; le
 * pilote aussi tant qu'elle passe loin de son œil (à l'arrêt, elle monte droit : rien ne change). Java pur : les
 * trajectoires se vérifient sans le jeu.
 */
public final class MontureFumeeVue {
	/**
	 * Le mouvement des particules vanilla émises (par tick : la vitesse verticale reçoit {@code montee}, la particule avance de
	 * sa vitesse, puis la vitesse est multipliée par {@code frottement}) et leur plus longue vie (ticks).
	 */
	public enum Genre {
		/** {@code cloud} : la vapeur (de 18 à 66 ticks). */
		NUAGE(0.96, 0, 66),
		/** {@code smoke} : la fumée (de 8 à 40 ticks), qui monte d'elle-même. */
		FUMEE(0.96, 0.004, 40),
		/** {@code large_smoke} : la fumée noire (de 20 à 100 ticks). */
		GROSSE_FUMEE(0.96, 0.004, 100);

		public final double frottement, montee;
		public final int vie;

		Genre(double frottement, double montee, int vie) {
			this.frottement = frottement;
			this.montee = montee;
			this.vie = vie;
		}

		/** Le genre de la fumée d'une fiche ({@code vapeur...}, {@code noir...}/{@code charb...}, sinon la fumée grise). */
		public static Genre of(String fumee) {
			if (fumee != null && fumee.startsWith("vap")) {
				return NUAGE;
			}
			return fumee != null && (fumee.startsWith("noir") || fumee.startsWith("charb")) ? GROSSE_FUMEE : FUMEE;
		}
	}

	/** Le rayon autour de l'œil : une part de sa distance au point visé, entre deux bornes (blocs). */
	public static final double PART = 0.35, RAYON_MIN = 1.5, RAYON_MAX = 4.0;
	/** Ce que la fumée portée monte plus vite, et les poussées sur le côté essayées l'une après l'autre (blocs par tick). */
	public static final double MONTEE = 1.3;
	public static final double[] POUSSEES = {0.05, 0.1, 0.15, 0.2};

	private final Genre genre;
	private final double ex, ey, ez, mx, my, mz, cx, cz, rayon;
	private int alterne;
	/** Les particules émises telles quelles, détournées, effacées (les tests, le journal). */
	public int telles, detournees, effacees;

	/**
	 * @param genre    les particules émises
	 * @param eye      l'œil (la caméra), en blocs dans le monde
	 * @param monture  la vitesse de la monture (blocs par tick, monde) : l'œil la suit
	 * @param cote     un vecteur horizontal unitaire vers un côté de la monture (x, z)
	 * @param rayon    le rayon à garder libre autour de l'œil ({@link #rayon(double)})
	 */
	public MontureFumeeVue(Genre genre, double[] eye, double[] monture, double[] cote, double rayon) {
		this.genre = genre;
		this.ex = eye[0];
		this.ey = eye[1];
		this.ez = eye[2];
		this.mx = monture[0];
		this.my = monture[1];
		this.mz = monture[2];
		double n = Math.hypot(cote[0], cote[1]);
		this.cx = n > 1e-9 ? cote[0] / n : 1;
		this.cz = n > 1e-9 ? cote[1] / n : 0;
		this.rayon = rayon;
	}

	/** Le rayon à garder libre autour de l'œil quand il est à {@code distanceVisee} blocs du point qu'il regarde. */
	public static double rayon(double distanceVisee) {
		double r = PART * (Double.isFinite(distanceVisee) ? distanceVisee : 0);
		return Math.max(RAYON_MIN, Math.min(RAYON_MAX, r));
	}

	public double rayon() {
		return rayon;
	}

	/**
	 * La plus courte distance à l'œil (blocs) d'une particule née en {@code (px, py, pz)} à la vitesse {@code (vx, vy, vz)}
	 * (blocs par tick), sur toute sa vie, l'œil avançant à la vitesse de la monture (entre deux ticks : le segment).
	 */
	public double approche(double px, double py, double pz, double vx, double vy, double vz) {
		double rx = px - ex, ry = py - ey, rz = pz - ez;
		double best = Math.sqrt(rx * rx + ry * ry + rz * rz);
		for (int k = 0; k < genre.vie; k++) {
			vy += genre.montee;
			double dx = vx - mx, dy = vy - my, dz = vz - mz;
			double ll = dx * dx + dy * dy + dz * dz;
			if (ll > 1e-12) {
				double t = Math.max(0, Math.min(1, -(rx * dx + ry * dy + rz * dz) / ll));
				double qx = rx + t * dx, qy = ry + t * dy, qz = rz + t * dz;
				best = Math.min(best, Math.sqrt(qx * qx + qy * qy + qz * qz));
			}
			rx += dx;
			ry += dy;
			rz += dz;
			vx *= genre.frottement;
			vy *= genre.frottement;
			vz *= genre.frottement;
		}
		return best;
	}

	/**
	 * Le tir d'une particule née en {@code (px, py, pz)} qui devait partir à {@code (vx, vy, vz)} : cette vitesse si elle passe
	 * loin de l'œil ; sinon la première qui l'en tient loin ({@link MontureFumeeVue}, de la plus proche à la plus détournée) ;
	 * null : elle ne naît pas.
	 */
	public double[] tir(double px, double py, double pz, double vx, double vy, double vz) {
		if (approche(px, py, pz, vx, vy, vz) >= rayon) {
			telles++;
			return new double[] {vx, vy, vz};
		}
		// portée : en avant, la vitesse de la monture ; de côté, son petit écart au hasard
		double hx = vx, hz = vz, m = Math.hypot(mx, mz);
		if (m > 1e-9) {
			double ux = mx / m, uz = mz / m, along = vx * ux + vz * uz;
			hx += (m - along) * ux;
			hz += (m - along) * uz;
		}
		double up = vy * MONTEE;
		if (approche(px, py, pz, hx, up, hz) >= rayon) {
			detournees++;
			return new double[] {hx, up, hz};
		}
		// sur le côté où elle est déjà par rapport à l'œil (au milieu : un côté puis l'autre)
		double off = (px - ex) * cx + (pz - ez) * cz;
		double sign = Math.abs(off) > 0.15 ? Math.signum(off) : ((alterne++ & 1) == 0 ? 1 : -1);
		for (double p : POUSSEES) {
			double sx = hx + sign * p * cx, sz = hz + sign * p * cz;
			if (approche(px, py, pz, sx, up, sz) >= rayon) {
				detournees++;
				return new double[] {sx, up, sz};
			}
		}
		effacees++;
		return null;
	}
}
