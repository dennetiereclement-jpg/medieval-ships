package fr.medievalships.core.monture;

import java.util.ArrayList;
import java.util.List;
import java.util.Random;

/**
 * 1.54.2 (équipe R) : la fumée et la vapeur d'une monture ne passent plus devant la caméra de celui qui la pilote.
 * <p>
 * En marche, la fumée traîne derrière la monture (elle ne suit que la moitié de sa vitesse, puis ralentit) : vers la caméra
 * de pilotage, qui suit derrière. Chez le joueur qui pilote, et seulement chez lui ({@code MontureClientFx},
 * {@code MontureVieClient}), chaque particule est d'abord suivie sur toute sa vie, l'œil avançant avec la monture. Si elle
 * passe à moins de {@link #rayon} de l'œil, elle part autrement :
 * <ol>
 * <li>portée par la monture (sa vitesse en avant) et montant un peu plus vite : elle traîne moins ;</li>
 * <li>sinon, en plus, poussée sur le côté où elle est déjà, de plus en plus fort ; 1.54.10 (R16) : puis à l'opposé de l'œil,
 * puis entre les deux ; mais jamais au point de coucher le panache : elle monte toujours à moins de {@link #PENTE_ARRET} de la
 * verticale à l'arrêt, {@link #PENTE_MARCHE} en marche (par rapport à la monture : sans la traîne que lui donne sa vitesse)
 * ;</li>
 * <li>1.54.13 (R18) : sinon, les deux mêmes essais en montant plus vite encore ({@link #MONTEES}) ;</li>
 * <li>R21 : en marche, ces essais se font d'abord avec des poussées bornées à {@link #PENTE_DOUCE}, puis seulement avec
 * celles qui vont jusqu'à {@link #PENTE_MARCHE} : le panache du fourgon ne se couche plus à l'écran ;</li>
 * <li>V2o : l'ordre de ces essais va de ce qui penche le moins à l'écran à ce qui penche le plus : portée à chacune des
 * {@link #MONTEES} sans poussée, puis poussée à l'opposé de l'œil (le long de la visée : le panache ne penche pas à l'écran),
 * entre les deux, enfin sur le côté, chaque direction à chaque montée. Poussé sur le côté avant de monter à 2,6, le panache
 * du chameau, de la locomobile, du loup, du sanglier, du smilodon et du tricératops penchait de 30 à 43° à l'écran à leur
 * course ;</li>
 * <li>sinon, elle ne naît pas : la fumée s'efface autour de la caméra.</li>
 * </ol>
 * La caméra n'est pas touchée (hauteur, distance, souris, cadrage). Les autres joueurs voient la fumée comme avant ; le
 * pilote aussi tant qu'elle passe loin de son œil (à l'arrêt, elle monte droit : rien ne change). Java pur : les
 * trajectoires se vérifient sans le jeu.
 * <p>
 * 1.54.11 (R17) : chez tout le monde, la vapeur qui passerait près des pieds d'un cavalier part en fumée blanche
 * ({@link #lancer}, {@link #attiree}). Le nuage du jeu ({@code cloud}) descend vers les pieds du joueur le plus proche, à
 * moins de {@link #ATTIRANCE} de lui : la vapeur de la grue, sortie à hauteur de la tête du pilote, tombait jusqu'à ses
 * pieds puis traînait au ras du sol (captures {@code 3_mouvement} de 1.54.11).
 * <p>
 * R21 : une bouffée détournée en fumée blanche sort {@link #BLANCHES} flocons au lieu d'un ({@link #bouffee}) : un seul
 * flocon, plus petit et plus bref que le nuage, ne laissait presque rien voir de la vapeur en marche (revues A2k et V2m).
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

		/**
		 * Le genre de la fumée d'une fiche ({@code vapeur...}, {@code noir...}/{@code charb...}, sinon la fumée grise). 1.54.11
		 * (R17) : la fumée blanche ({@code white_smoke}, qui remplace un nuage près d'un cavalier) va comme {@link #FUMEE}.
		 */
		public static Genre of(String fumee) {
			if (fumee != null && fumee.startsWith("vap")) {
				return NUAGE;
			}
			return fumee != null && (fumee.startsWith("noir") || fumee.startsWith("charb")) ? GROSSE_FUMEE : FUMEE;
		}
	}

	/** Le rayon autour de l'œil : une part de sa distance au point visé, entre deux bornes (blocs). */
	public static final double PART = 0.35, RAYON_MIN = 1.5, RAYON_MAX = 4.0;
	/**
	 * Ce que la fumée portée monte plus vite. 1.54.10 (R16) : 1,8 (1,3 avant) : elle s'écarte de l'œil en montant plutôt que
	 * de côté.
	 */
	public static final double MONTEE = 1.8;
	/**
	 * 1.54.13 (R18) : les montées essayées l'une après l'autre, avec chacune la fumée portée puis les poussées sur le côté :
	 * {@link #MONTEE} d'abord (rien ne change pour ce qu'elle suffit à écarter), puis 2,6 ; V2o : toutes deux sans poussée avant
	 * la moindre poussée ({@link #tir(Genre, double, double, double, double, double, double)}). En marche, la caméra reculée de
	 * quelques crans de molette rattrapait toute la vapeur de la locomobile, du loup ou de la moto, que ni la montée de 1,8
	 * ni la poussée bornée par {@link #PENTE_MARCHE} n'écartaient assez : le pilote n'en voyait plus rien.
	 */
	public static final double[] MONTEES = {MONTEE, 2.6};
	/**
	 * 1.54.10 (R16) : la pente la plus forte (degrés, depuis la verticale) que la poussée sur le côté donne au panache, à l'arrêt
	 * et en marche, avec une marge sous 30 et 45°. Avant, des poussées fixes de 0,05 à 0,2 bloc par tick contre une montée de
	 * 0,08 à 0,14 couchaient la fumée à 55–68° (revue A2j, captures {@code 3_mouvement} de 1.54.9 : sur le fourgon, et
	 * jusqu'au sol sur la grue).
	 */
	public static final double PENTE_ARRET = 25, PENTE_MARCHE = 40;
	/**
	 * R21 : en marche, la pente essayée d'abord (degrés) : toutes les montées ({@link #MONTEES}) et toutes les poussées bornées
	 * à cette pente, puis seulement les poussées jusqu'à {@link #PENTE_MARCHE}. Le premier essai qui suffisait à écarter la
	 * fumée de l'œil était une poussée d'un tiers de celle que permettaient 40° : vue du pilote, le panache du fourgon penchait
	 * d'environ 45° à l'écran à sa course (revue A2k, captures {@code 3_mouvement} de 1.54.14). Abaisser {@link #PENTE_MARCHE}
	 * à 25 ou 30° le redressait, mais des caméras de la plage (molette reculée) ne voyaient plus rien
	 * de la vapeur de la locomobile, du loup, de la moto ou du smilodon : la pente de 40° reste le dernier recours.
	 */
	public static final double PENTE_DOUCE = 30;
	/** 1.54.10 (R16) : en dessous de cette vitesse (blocs par tick), la monture est à l'arrêt. */
	public static final double ARRET = 0.02;
	/** Les poussées sur le côté essayées l'une après l'autre : des parts de la plus forte que permet la pente. */
	public static final double[] POUSSEES = {1 / 3.0, 2 / 3.0, 1};

	/**
	 * 1.54.11 (R17) : le nuage du jeu ({@code cloud}) au-dessus des pieds du joueur le plus proche, à moins de
	 * {@code ATTIRANCE} blocs de lui, descend vers eux d'un cinquième de l'écart à chaque tick, et sa vitesse verticale prend
	 * celle du joueur ; {@code ATTIRANCE_MARGE} : ce que {@link #attiree} garde en plus (blocs).
	 */
	public static final double ATTIRANCE = 2.0, ATTIRANCE_MARGE = 0.3;

	/**
	 * 1.54.11 (R17) : ce que le client lance pour une particule : sa vitesse (blocs par tick) et si c'est de la fumée blanche
	 * ({@code white_smoke}) au lieu de la particule de sa fiche.
	 */
	public record Lancer(double vx, double vy, double vz, boolean blanche) {
	}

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
		return approche(genre, px, py, pz, vx, vy, vz);
	}

	/** 1.54.11 (R17) : comme {@link #approche(double, double, double, double, double, double)}, pour une particule de ce genre. */
	public double approche(Genre g, double px, double py, double pz, double vx, double vy, double vz) {
		double rx = px - ex, ry = py - ey, rz = pz - ez;
		double best = Math.sqrt(rx * rx + ry * ry + rz * rz);
		for (int k = 0; k < g.vie; k++) {
			vy += g.montee;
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
			vx *= g.frottement;
			vy *= g.frottement;
			vz *= g.frottement;
		}
		return best;
	}

	/**
	 * Le tir d'une particule née en {@code (px, py, pz)} qui devait partir à {@code (vx, vy, vz)} : cette vitesse si elle passe
	 * loin de l'œil ; sinon la première qui l'en tient loin ({@link MontureFumeeVue}, de la plus proche à la plus détournée) ;
	 * null : elle ne naît pas.
	 */
	public double[] tir(double px, double py, double pz, double vx, double vy, double vz) {
		return tir(genre, px, py, pz, vx, vy, vz);
	}

	/** 1.54.11 (R17) : comme {@link #tir(double, double, double, double, double, double)}, pour une particule de ce genre. */
	public double[] tir(Genre g, double px, double py, double pz, double vx, double vy, double vz) {
		if (approche(g, px, py, pz, vx, vy, vz) >= rayon) {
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
		// 1.54.13 (R18) : montant 1,8 fois plus vite, puis, si rien ne suffit, plus vite encore (MONTEES). V2o : toutes les
		// montées sans poussée d'abord ; la poussée sur le côté, essayée à 1,8 avant la montée de 2,6, couchait le panache à
		// l'écran (la traîne et la perspective la grossissent : 25° de côté en faisaient 43 à l'écran chez le chameau à sa course)
		for (double f : MONTEES) {
			if (approche(g, px, py, pz, hx, vy * f, hz) >= rayon) {
				detournees++;
				return new double[] {hx, vy * f, hz};
			}
		}
		// R21 : en marche, les poussées bornées à PENTE_DOUCE d'abord, puis à PENTE_MARCHE ; V2o : direction par direction (à
		// l'opposé de l'œil d'abord, cotes), chacune à chaque montée
		double[][] dirs = cotes(px, pz);
		for (double pente : pentes()) {
			for (double[] d : dirs) {
				for (double f : MONTEES) {
					double up = vy * f, pmax = pousseeMax(hx, up, hz, d[0], d[1], pente);
					for (double k : POUSSEES) {
						double p = k * pmax;
						if (p <= 1e-9) {
							break;
						}
						double sx = hx + p * d[0], sz = hz + p * d[1];
						if (approche(g, px, py, pz, sx, up, sz) >= rayon) {
							detournees++;
							return new double[] {sx, up, sz};
						}
					}
				}
			}
		}
		effacees++;
		return null;
	}

	/**
	 * Les directions (horizontales, unitaires) des poussées pour une particule née en {@code (px, pz)} : sur le côté où elle
	 * est déjà par rapport à l'œil (au milieu : un côté puis l'autre) ; 1.54.10 (R16) : puis à l'opposé de l'œil (à plat),
	 * puis entre ce côté et l'opposé de l'œil. V2o : l'opposé de l'œil d'abord, puis entre les deux, le côté en dernier :
	 * poussée le long de la visée, la particule s'éloigne de l'œil sans pencher à l'écran ; en travers, elle penche le plus.
	 */
	private double[][] cotes(double px, double pz) {
		double off = (px - ex) * cx + (pz - ez) * cz;
		double sign = Math.abs(off) > 0.15 ? Math.signum(off) : ((alterne++ & 1) == 0 ? 1 : -1);
		double ax = px - ex, az = pz - ez, an = Math.hypot(ax, az);
		ax = an > 1e-9 ? ax / an : sign * cx;
		az = an > 1e-9 ? az / an : sign * cz;
		double bx = sign * cx + ax, bz = sign * cz + az, bn = Math.hypot(bx, bz);
		return new double[][] {{ax, az}, {bn > 1e-9 ? bx / bn : ax, bn > 1e-9 ? bz / bn : az}, {sign * cx, sign * cz}};
	}

	/**
	 * 1.54.11 (R17) : si un nuage ({@code cloud}) né en {@code (px, py, pz)} et lancé à {@code (vx, vy, vz)} passerait, sur sa
	 * vie, au-dessus des pieds d'un cavalier et à moins de {@link #ATTIRANCE} (plus {@link #ATTIRANCE_MARGE}) d'eux : le jeu
	 * le tirerait alors vers ses pieds. Les pieds ({@code pieds} : leurs positions au départ) vont avec la monture
	 * ({@code monture}, blocs par tick).
	 */
	public static boolean attiree(double px, double py, double pz, double vx, double vy, double vz, double[] monture, List<double[]> pieds) {
		if (pieds == null || pieds.isEmpty()) {
			return false;
		}
		double lim = (ATTIRANCE + ATTIRANCE_MARGE) * (ATTIRANCE + ATTIRANCE_MARGE), x = px, y = py, z = pz;
		Genre g = Genre.NUAGE;
		for (int k = 0; k <= g.vie; k++) {
			for (double[] f : pieds) {
				double dx = x - f[0] - monture[0] * k, dy = y - f[1] - monture[1] * k, dz = z - f[2] - monture[2] * k;
				if (dy > 0 && dx * dx + dy * dy + dz * dz < lim) {
					return true;
				}
			}
			vy += g.montee;
			x += vx;
			y += vy;
			z += vz;
			vx *= g.frottement;
			vy *= g.frottement;
			vz *= g.frottement;
		}
		return false;
	}

	/**
	 * 1.54.11 (R17) : la particule que le client lance, chez tout le monde : une vapeur ({@code genre} {@link Genre#NUAGE}) qui
	 * passerait près des pieds d'un cavalier ({@link #attiree}) part en fumée blanche, qui monte d'elle-même et qu'aucun
	 * joueur n'attire ; chez le pilote ({@code vue} non nulle), elle est ensuite tirée loin de son œil
	 * ({@link #tir(Genre, double, double, double, double, double, double)}) avec le mouvement de ce qu'elle sera, et si la
	 * vapeur détournée passerait près d'un cavalier, elle part aussi en fumée blanche, tirée de nouveau. Null : elle ne naît
	 * pas.
	 */
	public static Lancer lancer(MontureFumeeVue vue, Genre genre, double px, double py, double pz, double vx, double vy, double vz, double[] monture,
			List<double[]> pieds) {
		boolean nuage = genre == Genre.NUAGE, blanche = nuage && attiree(px, py, pz, vx, vy, vz, monture, pieds);
		double[] v = {vx, vy, vz};
		if (vue != null) {
			v = vue.tir(blanche ? Genre.FUMEE : genre, px, py, pz, vx, vy, vz);
			if (v != null && nuage && !blanche && attiree(px, py, pz, v[0], v[1], v[2], monture, pieds)) {
				blanche = true;
				v = vue.tir(Genre.FUMEE, px, py, pz, vx, vy, vz);
			}
			if (v == null) {
				return null;
			}
		}
		return new Lancer(v[0], v[1], v[2], blanche);
	}

	/**
	 * R21 : les fumées blanches lancées pour une vapeur qui part en fumée blanche ({@link #bouffee}). Une fumée blanche
	 * ({@code white_smoke}) est 2,5 fois plus petite qu'un nuage ({@code cloud} : taille 0,75 contre 1,875 fois celle d'une
	 * particule) et vit deux fois moins (16 ticks en moyenne, contre 32) : il en faut une douzaine pour couvrir l'image autant
	 * qu'un nuage. Une seule par nuage (R17), la vapeur des montures montées et de la grue ne se voyait presque plus (revues
	 * A2k et V2m : 84 px blancs contre 993 sur la grue en {@code 3_mouvement}, 130 contre 2 936 sur le chameau). Dix : la
	 * bouffée couvre environ 80 % de ce que couvrait le nuage, sans le dépasser.
	 */
	public static final int BLANCHES = 10;
	/** R21 : l'écart des fumées blanches d'une bouffée à leur point de départ (blocs, au plus, à plat ; vers le haut seulement). */
	public static final double ECART_BLANCHES = 0.12;
	/** R21 : la part de couverture d'une fumée blanche par rapport à un nuage (surface × durée de vie : 0,16 × 0,5). */
	public static final double COUVERTURE_BLANCHE = 0.08;

	/**
	 * R21 : ce que le client lance pour une particule émise en {@code (px, py, pz)} à {@code (vx, vy, vz)} : {@link #lancer},
	 * puis, si elle part en fumée blanche, {@link #BLANCHES} − 1 autres autour, nées jusqu'à {@link #ECART_BLANCHES} de son
	 * point de départ (à plat, et plus haut, jamais plus bas), un peu plus ou moins vite ; chacune, chez le pilote, tirée loin
	 * de son œil ({@link #tir(Genre, double, double, double, double, double, double)}), ou elle ne naît pas. Chaque élément :
	 * {@code {x, y, z, vx, vy, vz, blanche ? 1 : 0}}. Vide : rien ne naît.
	 */
	public static List<double[]> bouffee(MontureFumeeVue vue, Genre genre, double px, double py, double pz, double vx, double vy, double vz, double[] monture,
			List<double[]> pieds, Random r) {
		List<double[]> out = new ArrayList<>();
		Lancer t = lancer(vue, genre, px, py, pz, vx, vy, vz, monture, pieds);
		if (t == null) {
			return out;
		}
		out.add(new double[] {px, py, pz, t.vx(), t.vy(), t.vz(), t.blanche() ? 1 : 0});
		if (!t.blanche()) {
			return out;
		}
		for (int k = 1; k < BLANCHES; k++) {
			double qx = px + (r.nextDouble() * 2 - 1) * ECART_BLANCHES, qy = py + r.nextDouble() * ECART_BLANCHES;
			double qz = pz + (r.nextDouble() * 2 - 1) * ECART_BLANCHES;
			double wx = vx + (r.nextDouble() * 2 - 1) * 0.01, wy = vy * (0.85 + 0.3 * r.nextDouble()), wz = vz + (r.nextDouble() * 2 - 1) * 0.01;
			double[] v = vue == null ? new double[] {wx, wy, wz} : vue.tir(Genre.FUMEE, qx, qy, qz, wx, wy, wz);
			if (v != null) {
				out.add(new double[] {qx, qy, qz, v[0], v[1], v[2], 1});
			}
		}
		return out;
	}

	/**
	 * 1.54.10 (R16) : la pente du panache (degrés, depuis la verticale) d'une particule tirée à {@code (vx, vy, vz)}, par
	 * rapport à la monture.
	 */
	public double pente(double vx, double vy, double vz) {
		double h = Math.hypot(vx - mx, vz - mz), v = vy - my;
		return v <= 1e-12 ? 90 : Math.toDegrees(Math.atan2(h, v));
	}

	/** 1.54.10 (R16) : la pente permise ici : {@link #PENTE_ARRET} à l'arrêt, {@link #PENTE_MARCHE} en marche. */
	public double penteMax() {
		return Math.hypot(mx, mz) < ARRET ? PENTE_ARRET : PENTE_MARCHE;
	}

	/** R21 : les pentes essayées l'une après l'autre : {@link #PENTE_ARRET} à l'arrêt ; {@link #PENTE_DOUCE} puis {@link #PENTE_MARCHE} en marche. */
	public double[] pentes() {
		return Math.hypot(mx, mz) < ARRET ? new double[] {PENTE_ARRET} : new double[] {PENTE_DOUCE, PENTE_MARCHE};
	}

	/**
	 * 1.54.10 (R16) : la plus forte poussée dans la direction horizontale unitaire {@code (dx, dz)} qui laisse la particule
	 * tirée à {@code (hx, up, hz)} à {@code pente} degrés de la verticale au plus (blocs par tick ; 0 : aucune) ; R21 : la pente
	 * en paramètre ({@link #pentes()}), {@link #penteMax()} avant.
	 */
	private double pousseeMax(double hx, double up, double hz, double dx, double dz, double pente) {
		double v = up - my;
		if (v <= 1e-9) {
			return 0;
		}
		// |r + p d| = lim, r la vitesse à plat par rapport à la monture
		double rx = hx - mx, rz = hz - mz, rd = rx * dx + rz * dz, lim = Math.tan(Math.toRadians(pente)) * v;
		double disc = rd * rd - (rx * rx + rz * rz) + lim * lim;
		return disc <= 0 ? 0 : Math.max(0, -rd + Math.sqrt(disc));
	}
}
