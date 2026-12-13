package fr.medievalships.client.model;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;

/**
 * 1.51.0 (équipe R) : les allures des montures, sans glissement des pieds. Java pur, sans allocation par image.
 *
 * <p><b>La foulée.</b> La phase de l'allure avance de la distance parcourue divisée par la longueur de la foulée
 * ({@link #stride}), et la foulée vient de la longueur réelle des pattes (la hauteur des pivots {@code leg_*} au-dessus du
 * bas des pieds, lue dans le modèle) : un pied posé recule sous le corps exactement à la vitesse du sol. Le balayage d'un pied
 * pendant son appui vaut {@code duty × foulée} ; en virage, chaque pied balaie le chemin que le sol fait sous lui (le
 * demi-tour sur place fait piétiner).
 *
 * <p><b>Les allures</b> ({@link Style}, choisi par fiche : {@link #FICHES}, puis selon le champ {@code allure} pour une
 * fiche inconnue) : quatre colonnes par famille, pas, trot, petit galop, galop, mélangées selon la vitesse (les décalages des
 * pattes glissent d'une allure à l'autre, la pose ne saute jamais). Pas à quatre temps en séquence latérale, trot en
 * diagonales, galop avec un temps de suspension ; félins et loup au galop rotatoire bondissant (deux suspensions, le corps
 * qui tangue) ; lourds au pas lourd qui roule et au galop pesant ; chameau à l'amble (les latéraux ensemble) ; bipèdes en
 * oiseau ; tortue qui rame en diagonale.
 *
 * <p><b>Les pieds</b> ({@link Pieds}, la mémoire de chaque monture d'une image à l'autre) : un pied en appui est collé au
 * sol (il suit exactement le déplacement du sol sous le corps, virages compris), un pied levé décrit son arc jusqu'au point
 * de pose suivant ; à l'arrêt, le pied en l'air finit son pas et se pose à sa place, puis les pieds restés de travers se
 * replacent un à un ; au départ, ils reprennent l'allure en se posant au bon moment. Sans cette mémoire (un test, une
 * monture que l'on revoit), les pieds sont calculés directement de la phase (le régime établi).
 *
 * <p><b>Le corps</b> suit les pieds : sa hauteur, son tangage et son roulis sont ajustés (moindres carrés) pour que les
 * hanches restent à portée des pieds posés ; s'y ajoutent l'amorti des allures courues (les jarrets plient), le tangage
 * du galop bondissant, le roulis du pas lourd et de l'amble, la réception d'un saut. Puis chaque patte est posée par un
 * calcul à deux segments (hanche ou épaule, genou ou jarret, pied) avec les longueurs tirées des pivots du modèle : le pli
 * se fait dans le sens du modèle (un genou déjà plié garde son sens ; tout droit : vers l'arrière à l'avant, comme le
 * carpe, vers l'avant à l'arrière, comme le jarret et la cheville d'un oiseau), sans dépasser les bornes vérifiées des
 * modèles.
 *
 * <p><b>Sans à-coup.</b> Pendant le pas, le genou se plie d'abord et se déplie avant la pose (une patte tendue que l'on
 * soulève d'un rien plierait d'un coup) ; aucune articulation ne tourne plus vite qu'une vraie (3000°/s en appui, 2400°/s en
 * l'air) ; le corps qu'aucun pied ne porte (la suspension du trot) garde sa hauteur quelques dixièmes de seconde ; un pied
 * posé trop tôt quand l'allure change se lève au bout de sa course ; les mouvements réglés sur le rythme d'un groupe de
 * pattes s'éteignent quand ces pattes vont en opposition.
 */
public final class MontureAllure {
	private MontureAllure() {
	}

	/** Les familles d'allure. */
	public enum Style {
		/** Cheval (et défaut d'un quadrupède) : pas latéral, trot, galop à quatre temps croisé. */
		CHEVAL,
		/** Sanglier : courtes pattes, trot vif, galop croisé. */
		SANGLIER,
		/** Loup : galop rotatoire bondissant, deux suspensions. */
		CANIDE,
		/** Félin (smilodon) : pas bas, galop rotatoire bondissant, dos très souple. */
		FELIN,
		/** Ours : pas lourd qui roule, galop pesant. */
		OURS,
		/** Lourd (tricératops, et défaut de l'allure {@code lourd}) : pas lourd, trot sans suspension, galop pesant. */
		LOURD,
		/** Chameau : amble, les deux pattes d'un même côté ensemble ; galop croisé. */
		CHAMEAU,
		/** Bipède oiseau (raptor, grand coureur) : genou vers l'arrière, pied qui se relève, course avec suspension. */
		OISEAU,
		/** Tortue : rame en diagonale, pattes qui s'écartent en l'air. */
		TORTUE,
		/** Pas de pattes (les véhicules). */
		AUCUNE
	}

	/**
	 * La table des fiches livrées. Une fiche absente (un mod tiers) prend la famille de son champ {@code allure} :
	 * {@code quadrupede} → cheval, {@code lourd} → lourd, {@code bipede} → oiseau, {@code rampant} → tortue.
	 */
	public static final Map<String, Style> FICHES = Map.of("cheval_mecanique", Style.CHEVAL, "sanglier_mecanique", Style.SANGLIER, "loup_vapeur",
			Style.CANIDE, "smilodon_vapeur", Style.FELIN, "ours_mecanique", Style.OURS, "triceratops_mecanique", Style.LOURD, "chameau_vapeur",
			Style.CHAMEAU, "raptor_mecanique", Style.OISEAU, "coureur_vapeur", Style.OISEAU, "tortue_mecanique", Style.TORTUE);

	/** La famille d'allure d'une fiche. */
	public static Style style(MontureFiche f) {
		if (f.sorte().vehicule()) {
			return Style.AUCUNE;
		}
		Style s = FICHES.get(f.id().toLowerCase(Locale.ROOT));
		if (s != null) {
			return s;
		}
		return switch (f.allure()) {
			case BIPEDE -> Style.OISEAU;
			case LOURD -> Style.LOURD;
			case RAMPANT -> Style.TORTUE;
			default -> Style.CHEVAL;
		};
	}

	// ------------------------------------------------------------------ la table des allures

	/** Les colonnes d'une allure : décalages des quatre pattes (phase où chacune se pose), puis les réglages. */
	static final int DUTY = 4, SWEEP = 5, LIFT = 6, SPRING = 7, PITCH = 8, ROLL = 9, NOD = 10;
	/** Les quatre allures de chaque famille : pas, trot, petit galop, galop. */
	public static final int PAS = 0, TROT = 1, PETIT_GALOP = 2, GALOP = 3;
	/** Les noms des allures (les journaux, la documentation). */
	public static final String[] NOMS = {"pas", "trot", "petit galop", "galop"};

	/**
	 * Par famille, pour le pas, le trot, le petit galop et le galop : les phases où se posent les pattes (avant gauche, avant
	 * droite, arrière gauche, arrière droite ; bipède : gauche, droite), la part d'appui de chaque pied ({@code duty}), le
	 * balayage d'un pied en appui (en longueurs de patte), la levée d'un pied (en longueurs de patte), l'amorti d'une allure
	 * courue (en longueurs de patte : les jarrets plient au milieu de l'appui), le tangage (degrés, nez en haut pendant l'appui
	 * des postérieurs), le roulis (degrés, vers le côté qui porte) et le hochement du cou (degrés). Les décalages sont choisis
	 * pour qu'une allure glisse vers la suivante en déplaçant chaque patte d'un quart de cycle au plus.
	 */
	static final double[][][] TABLE = new double[Style.values().length][][];

	static {
		// pas latéral (AG, AvG, AD, AvD), trot (diagonales), petit galop (une diagonale ensemble), galop croisé (pied gauche)
		double[][] cheval = {
				{0.25, 0.75, 0.0, 0.5, 0.62, 0.80, 0.13, 0.000, 0.0, 1.0, 4.0},
				{0.50, 1.00, 0.0, 0.5, 0.42, 0.90, 0.20, 0.030, 0.0, 0.0, 1.5},
				{0.30, 1.00, 0.0, 0.7, 0.38, 0.95, 0.24, 0.030, 2.5, 0.0, 4.0},
				{0.18, 1.04, -0.16, 0.68, 0.27, 1.05, 0.26, 0.040, 3.5, 0.0, 5.0}};
		TABLE[Style.CHEVAL.ordinal()] = cheval;
		TABLE[Style.SANGLIER.ordinal()] = new double[][] {
				{0.25, 0.75, 0.0, 0.5, 0.60, 0.85, 0.12, 0.000, 0.0, 1.0, 2.0},
				{0.50, 1.00, 0.0, 0.5, 0.42, 0.95, 0.18, 0.030, 0.0, 0.0, 1.0},
				{0.30, 1.00, 0.0, 0.7, 0.38, 1.00, 0.22, 0.030, 2.5, 0.0, 2.0},
				{0.18, 1.04, -0.16, 0.68, 0.28, 1.05, 0.24, 0.040, 3.0, 0.0, 2.5}};
		// galop rotatoire (AD, AG, AvG, AvD) : deux suspensions, le dos qui ondule
		TABLE[Style.CANIDE.ordinal()] = new double[][] {
				{0.25, 0.75, 0.0, 0.5, 0.60, 0.85, 0.14, 0.000, 0.0, 0.8, 2.0},
				{0.50, 1.00, 0.0, 0.5, 0.40, 0.95, 0.20, 0.030, 0.0, 0.0, 1.0},
				{0.30, 1.00, 0.0, 0.7, 0.36, 1.00, 0.24, 0.030, 3.0, 0.0, 2.0},
				{0.20, 1.28, -0.17, 0.75, 0.26, 1.10, 0.28, 0.040, 6.5, 0.0, 3.0}};
		TABLE[Style.FELIN.ordinal()] = new double[][] {
				{0.25, 0.75, 0.0, 0.5, 0.64, 0.80, 0.12, 0.000, 0.0, 0.8, 1.5},
				{0.50, 1.00, 0.0, 0.5, 0.45, 0.90, 0.18, 0.030, 0.0, 0.0, 1.0},
				{0.30, 1.00, 0.0, 0.7, 0.36, 1.00, 0.24, 0.030, 4.0, 0.0, 1.5},
				{0.20, 1.28, -0.17, 0.75, 0.25, 1.15, 0.28, 0.050, 7.5, 0.0, 2.0}};
		// lourds : appuis longs, peu de levée, roulis ; galop pesant (presque sans suspension)
		TABLE[Style.OURS.ordinal()] = new double[][] {
				{0.25, 0.75, 0.0, 0.5, 0.70, 0.80, 0.10, 0.000, 0.0, 3.0, 2.5},
				{0.50, 1.00, 0.0, 0.5, 0.50, 0.85, 0.14, 0.030, 0.0, 1.5, 1.5},
				{0.30, 1.00, 0.0, 0.7, 0.45, 0.90, 0.18, 0.040, 3.0, 1.0, 2.0},
				{0.20, 1.28, -0.17, 0.75, 0.38, 0.95, 0.20, 0.050, 4.5, 1.0, 3.0}};
		TABLE[Style.LOURD.ordinal()] = new double[][] {
				{0.25, 0.75, 0.0, 0.5, 0.72, 0.75, 0.09, 0.000, 0.0, 2.5, 1.5},
				{0.50, 1.00, 0.0, 0.5, 0.55, 0.80, 0.12, 0.030, 0.0, 1.0, 1.0},
				{0.30, 1.00, 0.0, 0.7, 0.50, 0.85, 0.15, 0.040, 2.0, 0.5, 1.5},
				{0.18, 1.04, -0.16, 0.68, 0.45, 0.90, 0.17, 0.050, 3.0, 0.5, 2.0}};
		// amble : les latéraux ensemble (AvG avec AG, AvD avec AD), puis galop croisé
		TABLE[Style.CHAMEAU.ordinal()] = new double[][] {
				{0.04, 0.54, 0.0, 0.50, 0.60, 0.85, 0.12, 0.000, 0.0, 3.5, 3.0},
				{0.00, 0.50, 0.0, 0.50, 0.45, 0.95, 0.17, 0.020, 0.0, 3.0, 2.5},
				{0.18, 0.50, 0.0, 0.30, 0.40, 0.97, 0.20, 0.030, 1.5, 1.5, 3.0},
				{0.35, 0.47, 0.0, 0.12, 0.33, 1.00, 0.22, 0.030, 3.0, 0.5, 4.0}};
		// bipède : gauche, droite en opposition ; course avec suspension
		TABLE[Style.OISEAU.ordinal()] = new double[][] {
				{0.0, 0.5, 0.0, 0.0, 0.62, 0.85, 0.14, 0.000, 0.0, 2.5, 3.0},
				{0.0, 0.5, 0.0, 0.0, 0.40, 1.00, 0.20, 0.030, 0.0, 1.5, 1.5},
				{0.0, 0.5, 0.0, 0.0, 0.34, 1.10, 0.24, 0.040, 0.0, 1.2, 1.0},
				{0.0, 0.5, 0.0, 0.0, 0.30, 1.15, 0.26, 0.040, 0.0, 1.0, 1.0}};
		// la tortue rame en diagonale (AvG avec AD, AvD avec AG)
		TABLE[Style.TORTUE.ordinal()] = new double[][] {
				{0.0, 0.5, 0.5, 0.0, 0.75, 0.70, 0.10, 0.000, 0.0, 1.5, 1.0},
				{0.0, 0.5, 0.5, 0.0, 0.68, 0.75, 0.12, 0.000, 0.0, 1.5, 1.0},
				{0.0, 0.5, 0.5, 0.0, 0.62, 0.80, 0.13, 0.000, 0.0, 1.2, 1.0},
				{0.0, 0.5, 0.5, 0.0, 0.62, 0.80, 0.13, 0.000, 0.0, 1.2, 1.0}};
		TABLE[Style.AUCUNE.ordinal()] = cheval;
	}

	/**
	 * L'allure à cette vitesse, en continu (0 pas, 1 trot, 2 petit galop, 3 galop ; entre les deux : le mélange). Le pas va
	 * jusqu'à la vitesse du pas de la fiche ({@code walkRatio}), le galop est franc à la vitesse de course ; le recul reste au
	 * pas.
	 */
	public static double gait(double ratio, double walkRatio) {
		double r = clamp(Math.abs(ratio), 0, 1);
		double w = clamp(walkRatio, 0.05, 0.95);
		double span = 1 - w;
		return smooth(r, w * 1.03, w + 0.12 * span) + smooth(r, w + 0.42 * span, w + 0.52 * span) + smooth(r, w + 0.68 * span, w + 0.84 * span);
	}

	/** Une colonne de la table à l'allure {@code g} (interpolée entre les deux allures voisines). */
	static double field(Style st, double g, int col) {
		double[][] t = TABLE[st.ordinal()];
		int a = (int) Math.floor(clamp(g, 0, 3));
		int b = Math.min(3, a + 1);
		double k = clamp(g, 0, 3) - a;
		return t[a][col] * (1 - k) + t[b][col] * k;
	}

	/**
	 * L'accroupi d'une allure (part de la hauteur des pattes) : en marche, le corps descend un peu et les jarrets travaillent
	 * pliés ; plus aux allures vives, plus pour un félin ; à peine pour un oiseau (sa cheville pliée porterait le pied en
	 * avant). Les genoux ont peu de jeu (±45° vérifiés) : il reste de quoi lever le pied.
	 */
	static double crouch(Style st, double g) {
		double k = clamp(g / 3, 0, 1);
		return switch (st) {
			case OISEAU -> 0.005 + 0.01 * k;
			case FELIN -> 0.035 + 0.01 * k;
			case TORTUE -> 0.03;
			default -> 0.02 + 0.02 * k;
		};
	}

	/** Ce qu'un pied posé peut se soulever au bout de son appui (part de la hauteur des pattes : il se pose du talon, part de la pince). */
	static double tiptoe(double g) {
		return 0.06 + 0.03 * clamp(g / 3, 0, 1);
	}

	/**
	 * Le plus grand balayage d'un pied posé qui reste à portée (en hauteurs de patte) : la patte tendue ({@code slack} fois sa
	 * hauteur) depuis la hanche accroupie, le pied à peine soulevé aux deux bouts ; marge de 5 %.
	 */
	static double reachSweep(double slack, double crouch, double tiptoe) {
		double y = 1 - crouch - tiptoe;
		double k = Math.max(1, slack);
		return 2 * 0.95 * Math.sqrt(Math.max(0, k * k - y * y));
	}

	/** Le raccourcissement des pas quand la monture avance à peine (des petits pas plutôt qu'un ralenti). */
	static double slowSteps(double ratio, double walkRatio) {
		return 0.6 + 0.4 * smooth(Math.abs(ratio), 0, Math.max(0.05, walkRatio));
	}

	/**
	 * La longueur d'une foulée (blocs par cycle) : le balayage d'un pied en appui ({@code SWEEP} longueurs de patte, sans
	 * dépasser la portée des pattes : {@link #reachSweep}) divisé par sa part d'appui. {@code legLength} : la longueur des
	 * pattes (blocs, {@link MontureModelInfo#legLength}) ; 0 : tirée de la hauteur de la fiche. {@code slack} : ce qu'une patte
	 * tendue gagne sur sa hauteur ({@link MontureModelInfo#legSlack}, 1 pour une patte droite).
	 */
	public static double stride(Style st, double legLength, double slack, double ratio, double walkRatio) {
		double g = gait(ratio, walkRatio);
		double duty = field(st, g, DUTY);
		double sweep = Math.min(field(st, g, SWEEP), Math.max(0.3, reachSweep(slack, crouch(st, g), tiptoe(g))));
		double l = legLength > 0.05 ? legLength : 0.5;
		return Math.max(0.08, sweep * l * slowSteps(ratio, walkRatio) / Math.max(0.2, duty));
	}

	/** La foulée d'une fiche (ses pattes lues dans son modèle, ou tirées de sa hauteur). */
	public static double stride(MontureFiche f, MontureModelInfo info, double ratio) {
		boolean known = info != null && info.legLength() > 0.05;
		return stride(style(f), known ? info.legLength() : defaultLegLength(f), known ? info.legSlack() : 1, ratio, walkRatio(f));
	}

	/** La longueur de patte d'une fiche dont le modèle ne dit rien (blocs) : un peu moins de la moitié de sa hauteur. */
	public static double defaultLegLength(MontureFiche f) {
		return Math.max(0.25, f.hauteur() * (f.allure() == MontureFiche.Allure.RAMPANT ? 0.3 : 0.45)) * f.echelle();
	}

	/** La vitesse du pas rapportée à la course (le seuil de l'allure). */
	public static double walkRatio(MontureFiche f) {
		return f.vitesse().course() > 0 ? clamp(f.vitesse().pas() / f.vitesse().course(), 0.1, 0.9) : 0.4;
	}

	/**
	 * L'avance de la phase pendant un tick : le chemin des pieds (la vitesse, et en virage celle du sol sous les pieds les plus
	 * éloignés du centre du virage) divisé par la foulée. Toujours positive : en reculant, les pieds se posent derrière.
	 *
	 * @param speed  la vitesse (blocs par tick, signée)
	 * @param turn   le virage (degrés par tick)
	 * @param stride la foulée (blocs par cycle)
	 * @param reach  la distance des pieds au centre du virage (blocs)
	 */
	public static double phaseStep(double speed, double turn, double stride, double reach) {
		double w = Math.toRadians(Math.min(20, Math.abs(turn))) * Math.max(0, reach);
		double v = Math.sqrt(speed * speed + w * w);
		return v < 1e-5 ? 0 : v / Math.max(0.05, stride);
	}

	/**
	 * L'avance de la phase d'une monture ou d'un animal attelé pendant un tick, telle que le client la compte (le rendu, les
	 * pas, les sons la lisent tous) : avec les pattes de son modèle quand le rendu les a lues ({@code engine}, sinon
	 * {@code null}), à défaut avec celles que dit sa fiche.
	 *
	 * @param speed la vitesse (blocs par tick, signée)
	 * @param turn  le virage (degrés par tick)
	 * @param ratio la vitesse rapportée à sa course
	 * @param pivot la distance (blocs) du centre du virage derrière la bête (un animal attelé tourne avec son véhicule), 0
	 */
	public static double tickStep(MontureFiche f, MontureModelInfo info, Moteur engine, double speed, double turn, double ratio, double pivot) {
		boolean legs = engine != null && engine.hasLegs();
		double stride = legs ? engine.stride(ratio, walkRatio(f)) : stride(f, info, ratio);
		double reach = legs ? engine.reach() : 0.5 * Math.max(0.5, f.hauteur()) * f.echelle();
		return phaseStep(speed, turn, stride, reach + Math.max(0, pivot));
	}

	/** La vitesse d'un animal attelé rapportée à sa propre course (ses pattes vont à la vitesse du véhicule). */
	public static double animalRatio(MontureFiche vehicle, MontureFiche animal, double vehicleRatio) {
		double vc = vehicle.vitesse().course(), ac = animal.vitesse().course();
		return clamp(vc > 0 && ac > 0 ? vehicleRatio * vc / ac : vehicleRatio, 0, 1);
	}

	// ------------------------------------------------------------------ les appuis (les sons de pas)

	/** La phase où se pose la patte {@code leg} à l'allure {@code g}. */
	static double offset(Style st, double g, int leg) {
		return field(st, g, Math.max(0, Math.min(3, leg)));
	}

	/** Le nombre de pattes de cette famille. */
	public static int legs(Style st) {
		return st == Style.OISEAU ? 2 : st == Style.AUCUNE ? 0 : 4;
	}

	/** Les pieds au sol à cette phase (bit {@code i} : la patte {@code i}, 0 avant gauche, 1 avant droite, 2, 3 arrière). */
	public static int contacts(Style st, double ratio, double walkRatio, double phase) {
		double g = gait(ratio, walkRatio);
		double duty = field(st, g, DUTY);
		int mask = 0;
		for (int i = 0; i < legs(st); i++) {
			if (frac(phase - offset(st, g, i)) < duty) {
				mask |= 1 << i;
			}
		}
		return mask;
	}

	/**
	 * Les pieds qui se sont posés entre deux phases ({@code from} exclu, {@code to} compris) : bit {@code i} pour la patte
	 * {@code i}. Quatre appuis par cycle au pas d'un quadrupède, deux temps au trot et à l'amble, quatre battues rapprochées
	 * au galop, deux pour un bipède.
	 */
	public static int touchdowns(Style st, double ratio, double walkRatio, double from, double to) {
		if (!(to > from)) {
			return 0;
		}
		double g = gait(ratio, walkRatio);
		int mask = 0;
		for (int i = 0; i < legs(st); i++) {
			double o = offset(st, g, i);
			if (Math.floor(to - o) > Math.floor(from - o)) {
				mask |= 1 << i;
			}
		}
		return mask;
	}

	/** Le volume d'un bruit de pas (avant le réglage {@code volume}) : plus fort aux allures vives, plus lourd pour les lourds. */
	public static double stepVolume(Style st, double ratio, double walkRatio) {
		double g = gait(ratio, walkRatio);
		double base = switch (st) {
			case OURS, LOURD -> 0.55;
			case TORTUE -> 0.3;
			case OISEAU, FELIN -> 0.32;
			default -> 0.4;
		};
		return base + 0.1 * g;
	}

	/** La hauteur d'un bruit de pas : plus grave pour les lourds. */
	public static double stepPitch(Style st) {
		return switch (st) {
			case OURS, LOURD -> 0.78;
			case TORTUE -> 0.85;
			case OISEAU, FELIN, CANIDE -> 1.05;
			default -> 0.95;
		};
	}

	// ------------------------------------------------------------------ la mémoire des pieds

	/** Les pieds d'une monture, d'une image à l'autre ({@link Moteur#advance}) ; aussi les calculs de la pose (réutilisés). */
	public static final class Pieds {
		/** Rempli par {@link Moteur#advance} (sinon : les pieds sont tirés de la phase). */
		boolean actif;
		double lastTime = Double.NaN, lastDist, lastPhase, lastAir;
		/** Par patte : 0 en appui, 1 levée ; décalage du pied par rapport à sa place (px du modèle, z puis x). */
		final int[] mode = new int[4];
		final double[] dz = new double[4], dx = new double[4];
		/** Par patte levée : d'où elle est partie, l'avancement de son pas (0..1) et l'avancement au départ. */
		final double[] sz = new double[4], sx = new double[4], prog = new double[4], prog0 = new double[4];
		/** Par patte posée : le chemin que son pied a fait depuis qu'il s'est posé (px). */
		final double[] path = new double[4];
		/** L'allure qui s'installe (1) ou s'éteint (0), la compression d'une réception, les secondes passées à l'arrêt. */
		double move, land, rest;
		/** La vitesse (part de la course) lissée : le corps se penche dans un virage selon elle, sans à-coup. */
		double rs;
		// --- les calculs d'une pose (réutilisés)
		final double[] off = new double[4], gz = new double[4], gx = new double[4], swz = new double[4], swx = new double[4];
		final double[] tx = new double[4], ty = new double[4], tz = new double[4], w = new double[4];
		/** Par patte levée : le pli de son genou au moins (radians), qui monte et descend en douceur pendant le pas. */
		final double[] fold = new double[4];
		/** Par patte : le milieu de sa course à cette allure (px, par rapport à son pied au repos ; {@link Moteur#center}). */
		final double[] cz = new double[4];
		double g, duty, sweep, lift, spring, pitch, roll, nod, rate;
		/** Les repères de l'allure (phases : milieu de l'appui des antérieurs, des postérieurs, du côté gauche, de la première patte). */
		double cFore, cHind, cLeft, cFirst;
		/**
		 * Combien ces pattes vont ensemble (0..1 : 1 en phase, 0 en opposition, quand leur rythme commun n'existe pas) ; les
		 * mouvements réglés sur un repère en sont multipliés, ce qui les garde continus quand l'allure change.
		 */
		double aFore, aHind, aLeft;
		/** Ce que la dernière pose a donné : l'allure installée (0..1), le tangage et le roulis du corps (degrés). */
		double moveNow, bodyPitch, bodyRoll;
		double bcx = 1, bsx, bcz = 1, bsz, bty;
		/**
		 * Le corps que les pieds ont donné à la dernière image (px, radians) et ce qu'il en reste à celle-ci, avec la force de
		 * ce souvenir : le corps qu'aucun pied ne porte (le trot en suspension) garde sa hauteur au lieu de sauter.
		 */
		double rawTy, rawPitch, rawRoll, hTy, hPitch, hRoll, hk;
		/** Les angles d'une patte, le dernier calcul (radians). */
		double at1, at2, agam;
		/**
		 * Les angles des pattes (radians, trois par patte) que la dernière image a montrés, ceux de cette image, et le temps
		 * écoulé : une articulation ne tourne pas plus vite qu'une vraie (une patte tendue que l'on plie d'un rien).
		 */
		final double[] prevA = new double[12], outA = new double[12];
		boolean hasPrev;
		double frameDt;

		/** Oublie tout (la monture est revue, la fiche a changé). */
		public void reset() {
			actif = false;
			lastTime = Double.NaN;
		}

		/** Les pieds sont-ils tenus d'une image à l'autre ? */
		public boolean active() {
			return actif;
		}

		/** L'allure courante (0 pas .. 3 galop), le dernier calcul. */
		public double gait() {
			return g;
		}

		/** La vitesse lissée (part de la course, 0..1). */
		public double leanRatio() {
			return rs;
		}
	}

	// ------------------------------------------------------------------ une patte du modèle

	/** Une patte telle que le modèle la donne (pivots et pied lus au chargement). */
	static final class Patte {
		final BbModel.Bone leg, knee;
		final boolean underBody, front;
		/** −1 à gauche (−x), +1 à droite. */
		final int side;
		/** Hanche ou épaule, genou ou jarret, point d'appui du pied (px, repère du modèle au repos). */
		final double hx, hy, hz, ky, kz, fx, fy, fz;
		/** Les deux segments dans le plan (y, z) : a = genou − hanche, b = pied − genou ; leurs longueurs ; l'angle de b par rapport à a. */
		final double ay, az, by, bz, la, lb, phi;
		/** Le décalage latéral du pied, la longueur de la patte au repos (dans son plan), sa hauteur, sa portée tendue. */
		final double x0, restLen, height, reach;
		/** Le sens du pli (+1 : le pied vers l'avant, comme un jarret ; −1 : vers l'arrière, comme un carpe) ; l'amorti des pattes droites. */
		final int sigma;
		final double soft;
		/** Le pied devant et derrière son point d'appui (px, borné) : le pied basculé touche par la pince ou par le talon. */
		final double toe, heel;
		/** La part de l'accroupi que prend cette patte (le carpe d'un cheval ne plie guère en appui). */
		final double crouchK;

		Patte(BbModel.Bone leg, BbModel.Bone knee, BbModel.Bone body, boolean front, boolean biped) {
			this.leg = leg;
			this.knee = knee;
			this.front = front;
			boolean under = false;
			for (BbModel.Bone p = leg.parent(); p != null; p = p.parent()) {
				if (p == body) {
					under = true;
				}
			}
			underBody = under && body != null;
			hx = leg.origin[0];
			hy = leg.origin[1];
			hz = leg.origin[2];
			side = hx < -1e-3 ? -1 : hx > 1e-3 ? 1 : 0;
			// le bas des pieds : les sommets les plus bas des cubes de la patte (du genou s'il existe)
			double[] box = {Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE};
			bottom(knee != null ? knee : leg, box, Double.NaN);
			if (box[0] == Double.MAX_VALUE) {
				bottom(leg, box, Double.NaN);
			}
			double minY = box[0] == Double.MAX_VALUE ? Math.min(0, hy - 4) : box[0];
			double[] slice = {Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE};
			bottom(knee != null ? knee : leg, slice, minY + 1.5);
			double zlo = slice[1] == Double.MAX_VALUE ? hz - 1 : slice[1], zhi = slice[1] == Double.MAX_VALUE ? hz + 1 : slice[2];
			double xlo = slice[3] == Double.MAX_VALUE ? hx : slice[3], xhi = slice[3] == Double.MAX_VALUE ? hx : slice[4];
			double kyy = knee != null ? knee.origin[1] : (hy + minY) / 2, kzz = knee != null ? knee.origin[2] : hz;
			// le point d'appui : sur le prolongement hanche → genou, dans l'empreinte du pied
			double line = Math.abs(hy - kyy) > 1e-3 ? hz + (kzz - hz) * (hy - minY) / (hy - kyy) : hz;
			double lo = Math.min(zlo + 0.5, (zlo + zhi) / 2), hi = Math.max(zhi - 0.5, (zlo + zhi) / 2);
			fz = clamp(line, lo, hi);
			fy = minY;
			fx = (xlo + xhi) / 2;
			ky = kyy;
			kz = kzz;
			ay = ky - hy;
			az = kz - hz;
			by = fy - ky;
			bz = fz - kz;
			la = Math.max(1e-3, Math.hypot(ay, az));
			lb = knee != null ? Math.hypot(by, bz) : 0;
			double p = knee != null && lb > 1e-3 ? wrap(Math.atan2(bz, by) - Math.atan2(az, ay)) : 0;
			phi = p;
			x0 = fx - hx;
			restLen = Math.hypot(ay + by, az + bz);
			height = Math.max(1, hy - fy);
			reach = knee != null ? la + lb : restLen;
			int def = biped ? 1 : front ? -1 : 1;
			sigma = Math.abs(p) > Math.toRadians(4) ? (p > 0 ? 1 : -1) : def;
			// une patte droite plie beaucoup pour très peu : son pied s'enfonce d'un rien plutôt que le genou ne claque (un
			// carpe droit davantage, il ne plie guère en appui)
			soft = (front && sigma < 0 ? 0.03 : 0.012) * restLen * Math.max(0, 1 - Math.abs(p) / Math.toRadians(15));
			toe = clamp(fz - zlo - 0.25, 0, 0.2 * height);
			heel = clamp(zhi - fz - 0.25, 0, 0.2 * height);
			crouchK = front && sigma < 0 ? 0 : 1;
		}

		/** Le bas des cubes d'un os et de ses enfants : {minY, zMin, zMax, xMin, xMax} des sommets sous {@code below} (NaN : tous). */
		private static void bottom(BbModel.Bone b, double[] out, double below) {
			for (BbModel.Quad q : b.quads) {
				for (int k = 0; k < 4; k++) {
					double x = q.pos[k * 3], y = q.pos[k * 3 + 1], z = q.pos[k * 3 + 2];
					if (!Double.isNaN(below) && y > below) {
						continue;
					}
					out[0] = Math.min(out[0], y);
					out[1] = Math.min(out[1], z);
					out[2] = Math.max(out[2], z);
					out[3] = Math.min(out[3], x);
					out[4] = Math.max(out[4], x);
				}
			}
			for (BbModel.Bone c : b.children) {
				bottom(c, out, below);
			}
		}
	}

	// ------------------------------------------------------------------ le moteur d'une monture (un par modèle)

	/** Le moteur d'allure d'un modèle : ses pattes, la pose de ses pattes et de son corps. */
	public static final class Moteur {
		final Style style;
		final boolean biped;
		final double k16;
		final BbModel.Bone body;
		final double ox, oy, oz;
		final Patte[] pattes = new Patte[4];
		final int count;
		/** La longueur des pattes (px, la plus courte), la distance des pieds au centre (px), le plus grand balayage (px). */
		final double legPx, reachPx, sweepMax;
		/** Ce qu'une patte tendue gagne sur sa hauteur (le plus petit des pattes, ≥ 1). */
		final double slack;
		/**
		 * Par allure (pas, trot, petit galop, galop) : le balayage praticable d'un pied posé (px, le plus court des pattes) et,
		 * par patte, le milieu de sa course (px, par rapport à son pied au repos) : là où la patte, accroupie comme l'allure le
		 * veut, atteint le sol sans dépasser ses bornes (±35° la patte, ±45° le genou, dans le sens de son pli).
		 */
		final double[] usable = new double[4];
		final double[][] center = new double[4][4];
		/** Le carré moyen des bras de levier des hanches (px², en long et en travers) : le poids du souvenir du corps. */
		final double r2z, r2x;

		Moteur(BbModel model, MontureFiche fiche, BbModel.Bone body, BbModel.Bone[] legs, BbModel.Bone[] knees) {
			this.style = MontureAllure.style(fiche);
			this.biped = style == Style.OISEAU;
			double k = Double.isFinite(fiche.echelle()) && fiche.echelle() > 0 ? fiche.echelle() : 1;
			this.k16 = 16.0 / k;
			this.body = body;
			ox = body != null ? body.origin[0] : 0;
			oy = body != null ? body.origin[1] : 0;
			oz = body != null ? body.origin[2] : 0;
			int n = 0;
			double minLeg = Double.MAX_VALUE, far = 0, sl = Double.MAX_VALUE;
			if (style != Style.AUCUNE) {
				for (int i = 0; i < legs(style); i++) {
					if (legs[i] == null) {
						continue;
					}
					Patte p = new Patte(legs[i], knees[i], body, !biped && i < 2, biped);
					pattes[i] = p;
					n++;
					minLeg = Math.min(minLeg, p.height);
					far = Math.max(far, Math.hypot(p.fx, p.fz));
					sl = Math.min(sl, Math.max(1, p.reach / p.height));
				}
			}
			count = n;
			double qz = 0, qx = 0;
			for (Patte p : pattes) {
				if (p != null) {
					qz += (p.hz - oz) * (p.hz - oz) / n;
					qx += (p.hx - ox) * (p.hx - ox) / n;
				}
			}
			r2z = Math.max(1, qz);
			r2x = Math.max(1, qx);
			legPx = n == 0 ? 8 : minLeg;
			reachPx = n == 0 ? 8 : far;
			sweepMax = 1.3 * legPx;
			slack = n == 0 ? 1 : sl;
			double[] r = new double[2];
			for (int g = 0; g < 4; g++) {
				double u = Double.MAX_VALUE;
				for (int i = 0; i < 4; i++) {
					Patte p = pattes[i];
					if (p == null) {
						continue;
					}
					range(p, p.height * (1 - crouch(style, g) * p.crouchK), p.height * tiptoe(g), r);
					u = Math.min(u, r[1] - r[0]);
					center[i][g] = p.hz + (r[0] + r[1]) / 2 - p.fz;
				}
				usable[g] = n == 0 ? legPx : Math.max(0.15 * legPx, 0.92 * u);
			}
		}

		/**
		 * La course d'un pied au sol sous la hanche (px, z par rapport à la hanche, de l'avant {@code out[0]} à l'arrière
		 * {@code out[1]}) quand la hanche est à {@code ground} au-dessus du sol : les poses de la patte (pliée dans son sens
		 * jusqu'à la borne du genou, tournée jusqu'à la sienne) dont le pied touche le sol (son point le plus bas, le talon ou
		 * la pince s'il est basculé) ou s'en soulève de moins de {@code band}.
		 */
		private static void range(Patte p, double ground, double band, double[] out) {
			double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
			double kneeMax = Math.toRadians(MontureRig.KNEE_MAX), legMax = Math.toRadians(MontureRig.LEG_MAX);
			boolean knee = p.knee != null && p.lb > 1e-3;
			int steps = knee ? 24 : 0;
			for (int k = 0; k <= steps; k++) {
				double t2 = knee ? clamp(p.sigma * (kneeMax + Math.abs(p.phi)) * k / steps - p.phi, -kneeMax, kneeMax) : 0;
				double vy = knee ? p.ay + p.by * Math.cos(t2) - p.bz * Math.sin(t2) : p.ay + p.by;
				double vz = knee ? p.az + p.by * Math.sin(t2) + p.bz * Math.cos(t2) : p.az + p.bz;
				for (int j = 0; j <= 28; j++) {
					double t1 = legMax * (j / 14.0 - 1);
					double c = Math.cos(t1), sn = Math.sin(t1);
					double depth = -(vy * c - vz * sn), z = vy * sn + vz * c;
					// le point le plus bas du pied (basculé : le talon si le pied tourne vers l'avant, la pince sinon)
					double tilt = t1 + t2;
					double sole = depth + (tilt > 0 ? p.heel : p.toe) * Math.abs(Math.sin(tilt));
					if (sole <= ground + 0.25 && sole >= ground - band) {
						lo = Math.min(lo, z);
						hi = Math.max(hi, z);
					}
				}
			}
			if (lo > hi) {
				lo = hi = p.fz - p.hz;
			}
			out[0] = lo;
			out[1] = hi;
		}

		/** La longueur des pattes (blocs, dans le monde). */
		public double legLength() {
			return legPx / k16;
		}

		/** La distance des pieds au centre (blocs). */
		public double reach() {
			return reachPx / k16;
		}

		/** Ce qu'une patte tendue gagne sur sa hauteur (≥ 1). */
		public double slack() {
			return slack;
		}

		/**
		 * La foulée de ce modèle (blocs par cycle) : comme {@link MontureAllure#stride(MontureFiche, MontureModelInfo, double)},
		 * le balayage borné par la course praticable de ses pattes ({@link #usable}). La phase de la monture doit avancer de la
		 * distance divisée par cette foulée pour que ses pieds posés ne glissent pas.
		 */
		public double stride(double ratio, double walkRatio) {
			if (count == 0) {
				return MontureAllure.stride(style, legLength(), slack, ratio, walkRatio);
			}
			double g = gait(ratio, walkRatio);
			double duty = field(style, g, DUTY);
			double sweep = Math.min(field(style, g, SWEEP) * legPx, lerp4(usable, g));
			return Math.max(0.08, sweep / k16 * slowSteps(ratio, walkRatio) / Math.max(0.2, duty));
		}

		/** Une valeur par allure, à l'allure {@code g} (interpolée). */
		static double lerp4(double[] v, double g) {
			int a = (int) Math.floor(clamp(g, 0, 3));
			int b = Math.min(3, a + 1);
			double k = clamp(g, 0, 3) - a;
			return v[a] * (1 - k) + v[b] * k;
		}

		public boolean hasLegs() {
			return count > 0;
		}

		public Style style() {
			return style;
		}

		/** Les réglages de l'allure à cette vitesse, la vitesse de la phase et les repères, dans {@code p}. */
		void mix(Pieds p, MontureRig.State s) {
			double ratio = Math.abs(s.ratio);
			boolean back = s.speed < -1e-4;
			double g = back ? 0 : gait(ratio, s.walkRatio);
			p.g = g;
			p.duty = field(style, g, DUTY);
			p.sweep = field(style, g, SWEEP);
			p.lift = field(style, g, LIFT);
			p.spring = field(style, g, SPRING);
			p.pitch = field(style, g, PITCH);
			p.roll = field(style, g, ROLL);
			p.nod = field(style, g, NOD);
			int n = legs(style);
			double sf = 0, cf = 0, sh = 0, ch = 0, sl = 0, cl = 0;
			int nf = 0, nh = 0, nl = 0;
			for (int i = 0; i < 4; i++) {
				p.off[i] = i < n ? offset(style, g, i) : 0;
				if (i >= n) {
					continue;
				}
				double mid = 2 * Math.PI * (p.off[i] + p.duty / 2);
				boolean frontLeg = !biped && i < 2;
				if (frontLeg) {
					sf += Math.sin(mid);
					cf += Math.cos(mid);
					nf++;
				} else {
					sh += Math.sin(mid);
					ch += Math.cos(mid);
					nh++;
				}
				if (i % 2 == 0) {
					sl += Math.sin(mid);
					cl += Math.cos(mid);
					nl++;
				}
			}
			p.cFore = biped ? 0 : Math.atan2(sf, cf) / (2 * Math.PI);
			p.cHind = Math.atan2(sh, ch) / (2 * Math.PI);
			p.cLeft = Math.atan2(sl, cl) / (2 * Math.PI);
			p.aFore = nf > 0 ? Math.hypot(sf, cf) / nf : 0;
			p.aHind = nh > 0 ? Math.hypot(sh, ch) / nh : 0;
			p.aLeft = nl > 0 ? Math.hypot(sl, cl) / nl : 0;
			p.cFirst = n > 0 ? p.off[0] + p.duty / 2 : 0;
			for (int i = 0; i < 4; i++) {
				p.cz[i] = pattes[i] != null ? lerp4(center[i], g) : 0;
			}
			double stride = s.stride > 0.01 ? s.stride : stride(ratio, s.walkRatio);
			p.rate = phaseStep(s.speed, s.turn, stride, reach() + Math.max(0, s.pivot));
			// le chemin du sol sous chaque pied pendant un appui (px)
			double w = Math.toRadians(clamp(s.turn, -20, 20));
			double zc = s.pivot * k16;
			double t = p.rate > 1e-6 ? p.duty / p.rate : 0;
			for (int i = 0; i < 4; i++) {
				Patte pt = pattes[i];
				if (pt == null || t == 0) {
					p.swz[i] = 0;
					p.swx[i] = 0;
					continue;
				}
				double vz = s.speed * k16 - pt.fx * w;
				double vx = (pt.fz - zc) * w;
				double sz = vz * t, sx = vx * t;
				double len = Math.hypot(sz, sx);
				if (len > sweepMax) {
					sz *= sweepMax / len;
					sx *= sweepMax / len;
				}
				p.swz[i] = sz;
				p.swx[i] = sx;
			}
		}

		/** Les pieds tirés de la phase (régime établi) : patte {@code i}, son mode et son décalage (dans p.dz/dx) ou son lever. */
		private void analytic(Pieds p, int i, double phase, double move) {
			double q = frac(phase - p.off[i]);
			if (q < p.duty) {
				double u = q / p.duty;
				p.mode[i] = 0;
				p.dz[i] = p.cz[i] * move + p.swz[i] * (u - 0.5);
				p.dx[i] = p.swx[i] * (u - 0.5);
				p.path[i] = u * Math.hypot(p.swz[i], p.swx[i]);
			} else {
				p.mode[i] = 1;
				p.sz[i] = p.cz[i] * move + p.swz[i] * 0.5;
				p.sx[i] = p.swx[i] * 0.5;
				p.prog0[i] = 0;
				p.prog[i] = (q - p.duty) / Math.max(1e-3, 1 - p.duty);
			}
		}

		/**
		 * Avance la mémoire des pieds jusqu'à cette image (une fois par image, avant {@link MontureRig#pose}) : les pieds posés
		 * suivent le sol, les pieds levés avancent vers leur prochain point de pose, à l'arrêt ils finissent leur pas.
		 */
		void advance(Pieds p, MontureRig.State s) {
			if (count == 0) {
				return;
			}
			mix(p, s);
			double t = s.time, dist = s.distance, ph = s.phase;
			double dt = t - p.lastTime;
			boolean jump = !p.actif || !(dt >= 0) || dt > 0.3 || Math.abs(dist - p.lastDist) > 4 || Math.abs(ph - p.lastPhase) > 1.5;
			if (jump) {
				p.actif = true;
				p.move = Math.abs(s.speed) > 2e-3 || Math.abs(s.turn) > 0.25 ? 1 : 0;
				for (int i = 0; i < 4; i++) {
					if (pattes[i] != null) {
						analytic(p, i, ph, p.move);
					}
				}
				p.land = 0;
				p.rest = 0;
				p.rs = Math.min(1, Math.abs(s.ratio));
				p.hk = 0;
				p.hasPrev = false;
				p.hTy = 0;
				p.hPitch = 0;
				p.hRoll = 0;
				store(p, s);
				return;
			}
			System.arraycopy(p.outA, 0, p.prevA, 0, 12);
			p.hasPrev = true;
			p.frameDt = dt;
			double dd = (dist - p.lastDist) * k16;
			double dpsi = Math.toRadians(clamp(s.turn, -20, 20)) * dt * 20;
			double zc = s.pivot * k16;
			double dPh = Math.max(0, ph - p.lastPhase);
			boolean moving = Math.abs(s.speed) > 2e-3 || Math.abs(s.turn) > 0.25;
			double cp = Math.cos(dpsi), sp = Math.sin(dpsi);
			double swingRate = 1 / Math.max(0.05, 1 - p.duty);
			boolean allDown = true;
			for (int i = 0; i < 4; i++) {
				Patte pt = pattes[i];
				if (pt == null) {
					continue;
				}
				if (p.mode[i] == 0) {
					// collé au sol : le sol se déplace sous le corps
					double x = pt.fx + p.dx[i], z = pt.fz + p.dz[i] - zc;
					double nx = x * cp + z * sp - pt.fx, nz = -x * sp + z * cp + zc + dd - pt.fz;
					p.path[i] += Math.hypot(nx - p.dx[i], nz - p.dz[i]);
					p.dx[i] = nx;
					p.dz[i] = nz;
					boolean lift = dPh > 0 && crossed(p.lastPhase, ph, p.off[i] + p.duty);
					// au bout de sa course (l'allure qui change décale les appuis : un pied posé tôt ne reste pas trop longtemps)
					double back = (p.dz[i] - p.cz[i] * p.move) * Math.signum(p.swz[i]);
					boolean far = Math.hypot(p.dz[i], p.dx[i]) > 0.8 * sweepMax
							|| moving && Math.abs(p.swz[i]) > 0.1 * legPx && back > 0.52 * lerp4(usable, p.g);
					if (lift || far) {
						p.mode[i] = 1;
						p.sz[i] = p.dz[i];
						p.sx[i] = p.dx[i];
						double q = frac(ph - p.off[i]);
						double pr = lift && q >= p.duty ? (q - p.duty) * swingRate : 0;
						p.prog[i] = clamp(pr, 0, 0.9);
						p.prog0[i] = p.prog[i];
					}
				} else {
					allDown = false;
					double q = frac(ph - p.off[i]);
					double nominal = dPh * swingRate, adv = nominal;
					if (dPh > 0 && q >= p.duty) {
						// rester dans l'allure : se poser au moment où la patte doit se poser, sans courir plus de deux fois plus
						// vite (un pied levé tard, quand l'allure change, se pose un peu tard)
						double left = Math.max(1e-4, 1 - q);
						adv = Math.max(adv, Math.min((1 - p.prog[i]) * dPh / (left + dPh), 2 * nominal));
					} else if (dPh > 0) {
						adv = Math.max(adv, Math.max(2 * nominal, dt * 2.5));
					}
					if (!moving) {
						adv = Math.max(adv, dt * 3.2);
					}
					p.prog[i] = Math.min(1, p.prog[i] + adv);
					if (p.prog[i] >= 1) {
						p.mode[i] = 0;
						p.path[i] = 0;
						p.dz[i] = p.cz[i] * p.move - p.swz[i] * 0.5;
						p.dx[i] = -p.swx[i] * 0.5;
					}
				}
			}
			// à l'arrêt : les pieds restés de travers se replacent un à un
			p.rest = moving || !allDown ? 0 : p.rest + dt;
			if (!moving && allDown && p.rest > 0.45) {
				int worst = -1;
				double far = 0.07 * legPx;
				for (int i = 0; i < 4; i++) {
					if (pattes[i] != null && Math.hypot(p.dz[i], p.dx[i]) > far) {
						far = Math.hypot(p.dz[i], p.dx[i]);
						worst = i;
					}
				}
				if (worst >= 0) {
					p.mode[worst] = 1;
					p.sz[worst] = p.dz[worst];
					p.sx[worst] = p.dx[worst];
					p.prog[worst] = 0;
					p.prog0[worst] = 0;
					p.rest = 0.3;
				}
			}
			p.move += ((moving ? 1 : 0) - p.move) * (1 - Math.exp(-dt / 0.2));
			p.rs += (Math.min(1, Math.abs(s.ratio)) - p.rs) * (1 - Math.exp(-dt / 0.15));
			double air = clamp(s.air, 0, 1);
			if (air < p.lastAir - 1e-3) {
				p.land = Math.min(1, p.land + (p.lastAir - air) * 1.5);
			}
			p.land *= Math.exp(-dt / 0.16);
			// le souvenir du corps s'efface en quelques dixièmes de seconde ; sa force rend le filtre indépendant des images
			double fade = Math.exp(-dt / 0.3);
			p.hTy = p.rawTy * fade;
			p.hPitch = p.rawPitch * fade;
			p.hRoll = p.rawRoll * fade;
			p.hk = Math.min(40, 0.04 / Math.max(dt, 1 / 480.0));
			store(p, s);
		}

		private static void store(Pieds p, MontureRig.State s) {
			p.lastTime = s.time;
			p.lastDist = s.distance;
			p.lastPhase = s.phase;
			p.lastAir = clamp(s.air, 0, 1);
		}

		/**
		 * Pose le corps et les pattes de cette image. {@code extraPitch}, {@code extraRoll} (degrés) : ce que le rig ajoute au
		 * corps (virage, accélération) ; {@code breath} (px) : la respiration, montrée mais sans plier les pattes.
		 */
		void pose(BbModel.Pose pose, MontureRig.State s, Pieds p, double extraPitch, double extraRoll, double breath) {
			if (!p.actif) {
				mix(p, s);
			}
			double r = Math.abs(s.ratio);
			double air = clamp(s.air, 0, 1);
			double liftK;
			if (p.actif) {
				liftK = Math.max(0.35, p.move);
			} else {
				liftK = Math.max(smooth(r, 0.008, 0.06), smooth(Math.abs(s.turn), 0.2, 1.5));
			}
			double hs = p.lift * legPx * liftK;
			double ret = Math.min(0.5, 0.5 * (1 - p.duty) / Math.max(0.2, p.duty));
			double move = p.actif ? p.move : liftK;
			p.moveNow = move;
			// 1. où sont les pieds (repère du modèle, px)
			for (int i = 0; i < 4; i++) {
				Patte pt = pattes[i];
				if (pt == null) {
					continue;
				}
				double ozz, oxx, lift = 0, wgt;
				int mode;
				double z0, x0, prog, prog0;
				if (p.actif) {
					mode = p.mode[i];
					z0 = p.dz[i];
					x0 = p.dx[i];
					prog = p.prog[i];
					prog0 = p.prog0[i];
				} else {
					double q = frac(s.phase - p.off[i]);
					if (q < p.duty) {
						mode = 0;
						double u = q / p.duty;
						z0 = p.cz[i] * move + p.swz[i] * (u - 0.5);
						x0 = p.swx[i] * (u - 0.5);
						prog = 0;
						prog0 = 0;
					} else {
						mode = 1;
						z0 = p.cz[i] * move + p.swz[i] * 0.5;
						x0 = p.swx[i] * 0.5;
						prog = (q - p.duty) / Math.max(1e-3, 1 - p.duty);
						prog0 = 0;
					}
				}
				p.fold[i] = 0;
				if (mode == 0) {
					ozz = z0;
					oxx = x0;
					wgt = stanceWeight(p, s, i, move);
				} else {
					double u = clamp((prog - prog0) / Math.max(1e-3, 1 - prog0), 0, 1);
					double ez = p.cz[i] * move - p.swz[i] * 0.5, ex = -p.swx[i] * 0.5;
					ozz = hermite(z0, ez, u, ret);
					oxx = hermite(x0, ex, u, ret);
					double a = pt.front ? 0.72 : 0.9;
					// le pied quitte le sol et s'y repose en douceur ; le genou se plie d'abord (une patte tendue que l'on
					// soulève d'un rien plierait d'un coup) : le pli prévu du pas, que la cible du pied peut creuser davantage
					lift = hs * (pt.front ? 1.12 : 0.95) * Math.sin(Math.PI * Math.pow(u, a)) * smooth(u, 0, 0.3) * smooth(1 - u, 0, 0.2);
					p.fold[i] = swingFold(pt, p.g) * liftK * Math.sin(Math.PI * u);
					if (style == Style.TORTUE) {
						// la tortue rame : la patte s'écarte en l'air plutôt qu'elle ne se lève
						oxx += pt.side * 0.35 * legPx * liftK * Math.sin(Math.PI * u);
						lift *= 0.6;
					}
					wgt = 0;
				}
				// en l'air (un saut) : les pattes repliées
				if (air > 0) {
					double az = pt.front ? 0.14 * legPx : 0.2 * legPx, ay = pt.front ? 0.32 * legPx : 0.24 * legPx;
					ozz = ozz * (1 - air) + az * air;
					oxx *= 1 - air;
					lift = lift * (1 - air) + ay * air;
					wgt *= 1 - air;
				}
				p.tx[i] = pt.fx + oxx;
				p.ty[i] = pt.fy + lift;
				p.tz[i] = pt.fz + ozz;
				p.w[i] = wgt;
			}
			// 2. le corps suit les pieds posés (moindres carrés : hauteur, tangage, roulis ; le tangage et surtout le roulis
			// retenus, qu'ils ne sautent pas quand un pied se pose). En marche il s'accroupit un peu ; aux allures courues les
			// postérieurs (les pattes d'un bipède) plient au milieu de l'appui, et à la réception d'un saut ; le tangage du galop
			// bondissant est ce que le corps fait quand les pieds le laissent faire (seuls les postérieurs posés : le nez monte)
			double crouchK = crouch(style, p.g) * move, tipK = tiptoe(p.g) * move;
			double springK = Math.min(p.spring, Math.max(0, 0.06 - crouch(style, p.g))) * move;
			double pitchWant = Math.toRadians(move * p.pitch * p.aHind * Math.cos(2 * Math.PI * (s.phase - p.cHind)) * (1 - air));
			double kp = 0.3 * 225, kr = 3.0 * 36;
			double hk = p.actif ? p.hk : 0;
			double a00 = 0.08 + hk, a01 = 0, a02 = 0, a11 = kp + hk * r2z, a12 = 0, a22 = kr + hk * r2x;
			double b0 = hk * p.hTy, b1 = kp * pitchWant + hk * r2z * p.hPitch, b2 = hk * r2x * p.hRoll;
			int n4 = legs(style);
			for (int i = 0; i < n4; i++) {
				Patte pt = pattes[i];
				if (pt == null || p.w[i] <= 0) {
					continue;
				}
				double ddz = p.tz[i] - pt.hz, ddx = p.tx[i] - pt.hx;
				// la hanche ne peut pas être plus haut que la patte tendue au-dessus de son pied (qui peut se soulever un peu)
				double h = Math.sqrt(Math.max(0, pt.reach * pt.reach - ddz * ddz - Math.max(0, ddx * ddx - pt.x0 * pt.x0)));
				double reachWant = pt.fy + h + tipK * pt.height - pt.hy;
				// le carpe d'un cheval ne plie guère en appui : l'accroupi est surtout derrière
				double bend = crouchK * pt.crouchK + 0.1 * p.land;
				if (!pt.front && springK > 0) {
					double u = p.actif ? clamp(p.path[i] / Math.max(1e-3, Math.hypot(p.swz[i], p.swx[i])), 0, 1)
							: frac(s.phase - p.off[i]) / p.duty;
					bend += springK * Math.sin(Math.PI * clamp(u, 0, 1));
				}
				double want = Math.min(0, Math.min(reachWant, -bend * pt.height));
				double wi = p.w[i] * (pt.front ? (pt.sigma < 0 ? 3.0 : 1.5) : 1.0);
				double rz = -(pt.hz - oz), rx = pt.hx - ox;
				a00 += wi;
				a01 += wi * rz;
				a02 += wi * rx;
				a11 += wi * rz * rz;
				a12 += wi * rz * rx;
				a22 += wi * rx * rx;
				b0 += wi * want;
				b1 += wi * rz * want;
				b2 += wi * rx * want;
			}
			double det = a00 * (a11 * a22 - a12 * a12) - a01 * (a01 * a22 - a12 * a02) + a02 * (a01 * a12 - a11 * a02);
			double ty = 0, pitchR = 0, rollR = 0;
			if (Math.abs(det) > 1e-9) {
				ty = (b0 * (a11 * a22 - a12 * a12) - a01 * (b1 * a22 - a12 * b2) + a02 * (b1 * a12 - a11 * b2)) / det;
				pitchR = (a00 * (b1 * a22 - a12 * b2) - b0 * (a01 * a22 - a12 * a02) + a02 * (a01 * b2 - b1 * a02)) / det;
				rollR = (a00 * (a11 * b2 - b1 * a12) - a01 * (a01 * b2 - b1 * a02) + b0 * (a01 * a12 - a11 * a02)) / det;
			}
			p.rawTy = ty;
			p.rawPitch = pitchR;
			p.rawRoll = rollR;
			// le roulis du pas lourd et de l'amble, au rythme des appuis (les pattes l'absorbent) ; en l'air, le nez monte
			double pitchD = Math.toDegrees(pitchR) + 4 * air;
			double rollD = Math.toDegrees(rollR) + move * p.roll * p.aLeft * Math.cos(2 * Math.PI * (s.phase - p.cLeft)) * (1 - air);
			pitchD = clamp(pitchD, -6.5, 6.5) + extraPitch;
			rollD = clamp(rollD, -6, 6) + extraRoll;
			pitchD = clamp(pitchD, -MontureRig.BODY_MAX, MontureRig.BODY_MAX);
			rollD = clamp(rollD, -MontureRig.BODY_MAX, MontureRig.BODY_MAX);
			ty = clamp(ty + air * 0.4, -2.2, 0.8);
			p.bcx = Math.cos(Math.toRadians(pitchD));
			p.bsx = Math.sin(Math.toRadians(pitchD));
			p.bcz = Math.cos(Math.toRadians(rollD));
			p.bsz = Math.sin(Math.toRadians(rollD));
			p.bty = ty;
			p.bodyPitch = pitchD;
			p.bodyRoll = rollD;
			if (body != null) {
				MontureRig.set(pose.rot, body, (float) pitchD, 0, (float) rollD);
				MontureRig.set(pose.pos, body, 0, (float) clamp(ty + breath, -2.45, 2.45), 0);
			}
			// 3. chaque patte rejoint son pied
			for (int i = 0; i < 4; i++) {
				Patte pt = pattes[i];
				if (pt == null) {
					continue;
				}
				double twist = 0;
				if (style == Style.TORTUE) {
					twist = -pt.side * 14 * clamp((p.tz[i] - pt.fz) / Math.max(1, 0.5 * sweepMax), -1, 1);
				}
				// les articulations : vite en appui (le pied ne glisse pas), moins en l'air
				double speedMax = p.w[i] > 0 && air == 0 ? 3000 : 2400;
				solve(pose, i, p.tx[i], p.ty[i], p.tz[i], p, twist, 1 - air, speedMax);
			}
		}

		/** L'avancement de l'appui d'une patte posée (0 à la pose, 1 au lever), d'après la phase. */
		private static double stanceProgress(Pieds p, MontureRig.State s, int i) {
			double q = frac(s.phase - p.off[i]);
			return q < p.duty ? q / p.duty : 1;
		}

		/** Le pli du genou au milieu d'un pas (radians) : fort au carpe d'un antérieur, moindre ailleurs, un peu plus vite. */
		private double swingFold(Patte pt, double g) {
			double k = style == Style.TORTUE ? 0.25 : pt.front && pt.sigma < 0 ? 0.8 : 0.55;
			return Math.toRadians(MontureRig.KNEE_MAX) * k * (0.75 + 0.25 * clamp(g / 3, 0, 1));
		}

		/**
		 * Ce qu'une patte posée porte du corps (0..1) : rien à la pose, tout au milieu de l'appui, plus rien au lever. La
		 * montée suit le chemin fait depuis la pose, la descente le lever qui vient, de la phase ou du bout de la course (un
		 * pied posé tôt ou tard pendant un changement d'allure porte ce qu'il doit). Lent ou sur place : d'après la phase.
		 */
		private double stanceWeight(Pieds p, MontureRig.State s, int i, double move) {
			double q = frac(s.phase - p.off[i]);
			if (!p.actif) {
				double u = q / Math.max(1e-3, p.duty);
				return smooth(u, 0, 0.22) * smooth(1 - u, 0, 0.22);
			}
			if (!(Math.abs(s.speed) > 2e-3 || Math.abs(s.turn) > 0.25)) {
				return 1;
			}
			double len = Math.hypot(p.swz[i], p.swx[i]);
			if (len < 0.15 * legPx) {
				double u = stanceProgress(p, s, i);
				return smooth(u, 0, 0.22) * smooth(1 - u, 0, 0.22);
			}
			double in = p.path[i] / len;
			double back = (p.dz[i] - p.cz[i] * move) * Math.signum(p.swz[i]);
			double out = (0.52 * lerp4(usable, p.g) - back) / len;
			if (q < p.duty) {
				out = Math.min(out, (p.duty - q) / p.duty);
			}
			return smooth(in, 0, 0.22) * smooth(out, 0, 0.22);
		}
		/**
		 * La patte {@code pt} pour que son pied touche (x, y, z) (repère du modèle, px), le corps posé comme dans {@code p}.
		 * {@code ground} (0..1) : le pied basculé ne s'enfonce pas (il touche par la pince ou par le talon, le point d'appui est
		 * relevé d'autant).
		 */
		void solve(BbModel.Pose pose, int i, double x, double y, double z, Pieds p, double twist, double ground, double speedMax) {
			Patte pt = pattes[i];
			double fold = p.fold[i];
			angles(pt, x, y, z, p, fold);
			if (ground > 0 && (pt.toe > 0 || pt.heel > 0)) {
				// la bascule du pied : le corps, la patte, le genou (le roulis de la patte est négligé) ; une seule correction,
				// bornée (relever le pied plie le genou, qui bascule le pied davantage)
				double tilt = (pt.underBody ? Math.atan2(p.bsx, p.bcx) : 0) + p.at1 + p.at2;
				double raise = Math.min(0.06 * pt.height, ground * (tilt > 0 ? pt.heel : pt.toe) * Math.abs(Math.sin(tilt)));
				if (raise > 1e-4) {
					angles(pt, x, y + raise, z, p, fold);
				}
			}
			double lim = Math.toRadians(MontureRig.LEG_MAX);
			p.at1 = clamp(p.at1, -lim, lim);
			p.agam = clamp(p.agam, -lim, lim);
			if (p.actif && p.hasPrev && p.frameDt > 0) {
				double m = Math.toRadians(speedMax) * p.frameDt;
				p.at1 = p.prevA[3 * i] + clamp(p.at1 - p.prevA[3 * i], -m, m);
				p.at2 = p.prevA[3 * i + 1] + clamp(p.at2 - p.prevA[3 * i + 1], -m, m);
				p.agam = p.prevA[3 * i + 2] + clamp(p.agam - p.prevA[3 * i + 2], -m, m);
			}
			p.outA[3 * i] = p.at1;
			p.outA[3 * i + 1] = p.at2;
			p.outA[3 * i + 2] = p.agam;
			MontureRig.set(pose.rot, pt.leg, (float) Math.toDegrees(p.at1), (float) clamp(twist, -MontureRig.LEG_MAX, MontureRig.LEG_MAX),
					(float) Math.toDegrees(p.agam));
			if (pt.knee != null) {
				MontureRig.set(pose.rot, pt.knee, (float) Math.toDegrees(p.at2), 0, 0);
			}
		}

		/**
		 * Les angles de la patte {@code pt} vers (x, y, z) dans {@code p.at1} (patte), {@code p.at2} (genou), {@code p.agam}
		 * (écart) : deux segments ; hors de portée, le pied garde sa place d'avant en arrière et se soulève (il ne glisse pas).
		 */
		void angles(Patte pt, double x, double y, double z, Pieds p, double fold) {
			if (pt.underBody) {
				double vx = x - ox, vy = y - oy - p.bty, vz = z - oz;
				double x1 = p.bcz * vx + p.bsz * vy, y1 = -p.bsz * vx + p.bcz * vy;
				double y2 = p.bcx * y1 + p.bsx * vz, z2 = -p.bsx * y1 + p.bcx * vz;
				x = x1 + ox;
				y = y2 + oy;
				z = z2 + oz;
			}
			double dx = x - pt.hx, dy = y - pt.hy, dz = z - pt.hz;
			double Y = -Math.sqrt(Math.max(1e-6, dx * dx + dy * dy - pt.x0 * pt.x0));
			double gamma = wrap(Math.atan2(dy, dx) - Math.atan2(Y, pt.x0));
			double Z = dz;
			double max = pt.reach;
			if (Math.hypot(Y, Z) > max) {
				Z = clamp(Z, -0.95 * max, 0.95 * max);
				Y = -Math.sqrt(max * max - Z * Z);
			}
			double len = Math.hypot(Y, Z);
			double t1, t2 = 0;
			if (pt.knee != null && pt.lb > 1e-3) {
				if (len < pt.restLen && pt.soft > 0) {
					double sh = pt.restLen - len;
					len = pt.restLen - sh * sh / (sh + pt.soft);
				}
				double c = (len * len - pt.la * pt.la - pt.lb * pt.lb) / (2 * pt.la * pt.lb);
				double bend = pt.sigma * Math.acos(clamp(c, -1, 1));
				// le pli prévu se compte depuis la pose au repos, dans le sens du pli
				boolean folded = pt.sigma * (bend - pt.phi) < fold;
				if (folded) {
					bend = pt.phi + pt.sigma * fold;
				}
				t2 = clamp(bend - pt.phi, -Math.toRadians(MontureRig.KNEE_MAX), Math.toRadians(MontureRig.KNEE_MAX));
				double ct = Math.cos(t2), st = Math.sin(t2);
				double ey = pt.ay + pt.by * ct - pt.bz * st, ez = pt.az + pt.by * st + pt.bz * ct;
				if (folded) {
					// le genou plus plié que la cible ne le veut : le pied à sa place d'avant en arrière, plus haut
					double rr = Math.hypot(ey, ez);
					t1 = wrap(Math.PI - Math.asin(clamp(Z / Math.max(1e-6, rr), -1, 1)) - Math.atan2(ez, ey));
				} else {
					t1 = wrap(Math.atan2(Z, Y) - Math.atan2(ez, ey));
				}
				double lim = Math.toRadians(MontureRig.LEG_MAX);
				if (Math.abs(t1) > lim) {
					// la patte en butée : le genou qui garde le pied à sa place d'avant en arrière, quitte à le soulever un peu
					double tl = Math.copySign(lim, t1), kneeMax = Math.toRadians(MontureRig.KNEE_MAX);
					double cl = Math.cos(tl), sl = Math.sin(tl), best = Double.MAX_VALUE;
					for (int k = 0; k <= 24; k++) {
						double c2 = clamp(pt.sigma * (kneeMax + Math.abs(pt.phi)) * k / 24 - pt.phi, -kneeMax, kneeMax);
						if (pt.sigma * c2 < fold - 1e-6 && k < 24) {
							continue;
						}
						double vy = pt.ay + pt.by * Math.cos(c2) - pt.bz * Math.sin(c2), vz = pt.az + pt.by * Math.sin(c2) + pt.bz * Math.cos(c2);
						double fy = vy * cl - vz * sl, fz = vy * sl + vz * cl;
						double cost = 2 * Math.abs(fz - Z) + (fy < Y ? Y - fy : 0.2 * (fy - Y));
						if (cost < best) {
							best = cost;
							t2 = c2;
						}
					}
					t1 = tl;
				}
			} else {
				t1 = wrap(Math.atan2(Z, Y) - Math.atan2(pt.az + pt.bz, pt.ay + pt.by));
			}
			p.at1 = t1;
			p.at2 = t2;
			p.agam = gamma;
		}

		/** Où est le pied de la patte {@code i} dans cette pose (repère du modèle, px) : les tests, les planches. */
		public boolean foot(BbModel.Pose pose, int i, double[] out) {
			return footPoint(pose, i, 0, out);
		}

		/**
		 * Le point le plus bas du pied de la patte {@code i} dans cette pose (son point d'appui, sa pince ou son talon ; repère
		 * du modèle, px) : ce qui touche le sol.
		 */
		public boolean sole(BbModel.Pose pose, int i, double[] out) {
			Patte pt = i >= 0 && i < 4 ? pattes[i] : null;
			if (pt == null) {
				return false;
			}
			double[] o = new double[3];
			footPoint(pose, i, 0, out);
			for (double d : new double[] {-pt.toe, pt.heel}) {
				footPoint(pose, i, d, o);
				if (o[1] < out[1]) {
					System.arraycopy(o, 0, out, 0, 3);
				}
			}
			return true;
		}

		/** Un point du bas du pied, {@code dz} devant (−) ou derrière (+) son point d'appui, dans cette pose (px). */
		public boolean footPoint(BbModel.Pose pose, int i, double dz, double[] out) {
			Patte pt = i >= 0 && i < 4 ? pattes[i] : null;
			if (pt == null) {
				return false;
			}
			double x = pt.fx, y = pt.fy, z = pt.fz + dz;
			if (pt.knee != null) {
				double[] v = rotate(pose.rot[pt.knee.index], x - pt.knee.origin[0], y - pt.knee.origin[1], z - pt.knee.origin[2]);
				x = v[0] + pt.knee.origin[0];
				y = v[1] + pt.knee.origin[1];
				z = v[2] + pt.knee.origin[2];
			}
			double[] v = rotate(pose.rot[pt.leg.index], x - pt.hx, y - pt.hy, z - pt.hz);
			x = v[0] + pt.hx;
			y = v[1] + pt.hy;
			z = v[2] + pt.hz;
			if (pt.underBody && body != null) {
				v = rotate(pose.rot[body.index], x - ox, y - oy, z - oz);
				x = v[0] + ox + pose.pos[body.index][0];
				y = v[1] + oy + pose.pos[body.index][1];
				z = v[2] + oz + pose.pos[body.index][2];
			}
			out[0] = x;
			out[1] = y;
			out[2] = z;
			return true;
		}

		/** Le bas du pied de la patte {@code i} au repos (px) : le sol sous elle. */
		public double ground(int i) {
			return pattes[i] == null ? 0 : pattes[i].fy;
		}

		/** Les pattes lues (les tests, le journal) : nom de l'os, sens du pli, longueurs (px). */
		public List<String> describe() {
			List<String> out = new ArrayList<>();
			for (Patte p : pattes) {
				if (p != null) {
					out.add(String.format(Locale.ROOT, "%s pli %s haut %.1f seg %.1f/%.1f phi %.0f", p.leg.name, p.sigma > 0 ? "avant" : "arriere", p.height, p.la,
							p.lb, Math.toDegrees(p.phi)));
				}
			}
			out.add(String.format(Locale.ROOT, "balayage praticable %.1f/%.1f/%.1f/%.1f px", usable[0], usable[1], usable[2], usable[3]));
			return out;
		}

		/** Le sens du pli de la patte {@code i} (+1 le pied vers l'avant, −1 vers l'arrière, 0 : pas de patte). */
		public int fold(int i) {
			return pattes[i] == null ? 0 : pattes[i].sigma;
		}
	}

	// ------------------------------------------------------------------ outils

	/** Rotation Rz·Ry·Rx (degrés), comme {@code BbModel}. */
	static double[] rotate(float[] deg, double x, double y, double z) {
		double a = Math.toRadians(deg[0]), b = Math.toRadians(deg[1]), c = Math.toRadians(deg[2]);
		double ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), cc = Math.cos(c), sc = Math.sin(c);
		double y1 = y * ca - z * sa, z1 = y * sa + z * ca;
		double x2 = x * cb + z1 * sb, z2 = -x * sb + z1 * cb;
		double x3 = x2 * cc - y1 * sc, y3 = x2 * sc + y1 * cc;
		return new double[] {x3, y3, z2};
	}

	/** Une courbe d'Hermite de {@code a} à {@code b} : le pied part en reculant encore un peu et se pose en reculant (pas de claque). */
	static double hermite(double a, double b, double u, double ret) {
		double f = 3 * u * u - 2 * u * u * u - ret * (2 * u * u * u - 3 * u * u + u);
		return a + (b - a) * f;
	}

	/** La phase a-t-elle franchi {@code mark} (modulo 1) entre {@code from} (exclu) et {@code to} (compris) ? */
	static boolean crossed(double from, double to, double mark) {
		return to > from && Math.floor(to - mark) > Math.floor(from - mark);
	}

	static double frac(double v) {
		return v - Math.floor(v);
	}

	static double wrap(double a) {
		while (a > Math.PI) {
			a -= 2 * Math.PI;
		}
		while (a < -Math.PI) {
			a += 2 * Math.PI;
		}
		return a;
	}

	static double smooth(double v, double lo, double hi) {
		if (hi <= lo) {
			return v >= hi ? 1 : 0;
		}
		double t = clamp((v - lo) / (hi - lo), 0, 1);
		return t * t * (3 - 2 * t);
	}

	static double clamp(double v, double lo, double hi) {
		return Double.isNaN(v) ? 0 : Math.max(lo, Math.min(hi, v));
	}
}
