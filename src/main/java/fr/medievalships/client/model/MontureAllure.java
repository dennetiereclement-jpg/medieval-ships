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
		return 0.035 + 0.015 * clamp(g / 3, 0, 1);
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
	 * 1.52.0 : la cadence la plus vive d'une bête (foulées par seconde), celle d'un pendule de sa taille : la longueur de ses
	 * pattes, ou le tiers de sa longueur quand elle est plus grande (une tortue au long corps sur de courtes pattes ne trotte
	 * pas comme une souris). Les grands vont plus lentement.
	 *
	 * @param legLength la longueur des pattes (blocs)
	 * @param length    la longueur du modèle (blocs)
	 */
	public static double cadenceMax(double legLength, double length) {
		double size = Math.max(Math.max(0.2, legLength), 0.3 * Math.max(0, length));
		return 0.8 * Math.sqrt(9.81 / size);
	}

	/**
	 * La part d'appui la plus courte que le plafond de cadence peut donner, à l'allure {@code g} : au pas, toujours deux pieds
	 * au sol ; plus vite, des suspensions plus longues ; les lourds gardent des appuis plus longs.
	 */
	static double dutyFloor(Style st, double g) {
		boolean heavy = st == Style.OURS || st == Style.LOURD || st == Style.TORTUE;
		return Moteur.lerp4(heavy ? HEAVY_FLOOR : FLOOR, g);
	}

	private static final double[] FLOOR = {0.5, 0.34, 0.27, 0.2}, HEAVY_FLOOR = {0.52, 0.42, 0.38, 0.35};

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
		return tickStep(f, info, engine, speed, turn, ratio, pivot, 1);
	}

	/**
	 * 1.54.0 (R5) : la même avance, avec la foulée multipliée par {@code strideScale} (l'effort d'un animal attelé,
	 * {@link MontureEffort#strideScale}) puis raccourcie en virage comme la pose la raccourcit ({@link Moteur#turnStride}) :
	 * la phase avance du chemin que font ses pieds, ses pieds posés ne glissent pas.
	 */
	public static double tickStep(MontureFiche f, MontureModelInfo info, Moteur engine, double speed, double turn, double ratio, double pivot,
			double strideScale) {
		boolean legs = engine != null && engine.hasLegs();
		double k = strideScale > 0 ? strideScale : 1;
		double stride = (legs ? engine.stride(ratio, walkRatio(f)) : stride(f, info, ratio)) * k;
		double reach = legs ? engine.reach() : 0.5 * Math.max(0.5, f.hauteur()) * f.echelle();
		double lever = Math.max(0, pivot);
		if (legs) {
			double[] g = new double[2];
			engine.turnGait(stride, speed, turn, pivot, ratio, walkRatio(f), g);
			lever = g[0];
			stride = g[1];
		}
		return phaseStep(speed, turn, stride, reach + lever);
	}

	/** 1.54.0 (R5) : la part de l'écart de ses pieds gauche et droit qu'un pied posé balaie au plus en travers (ses pas ne se croisent pas). */
	public static final double SIDE_STEP = 0.75;
	/** 1.54.0 (R5) : la cadence la plus vive d'une bête attelée en virage, en parts de sa cadence la plus vive ({@link #cadenceMax}). */
	public static final double TURN_CADENCE = 1.6;

	/**
	 * 1.54.0 (R5) : la foulée d'une bête attelée dans un virage. Elle tourne autour du pivot du véhicule, à {@code pivot}
	 * blocs devant lui : ses pieds posés filent de côté (la part {@code sin} de leur chemin, avec le bras {@code reach + pivot}).
	 * Un pied posé balaie {@code duty × foulée} ; en travers, au plus {@link #SIDE_STEP} fois l'écart {@code track} de ses
	 * pieds gauche et droit : au-delà, la foulée raccourcit (des pas plus courts et plus vifs), pour que ses pas ne se
	 * croisent pas. Sans pivot (une monture montée), la foulée ne change pas.
	 *
	 * @param stride la foulée (blocs par cycle)
	 * @param speed  la vitesse du véhicule (blocs par tick)
	 * @param turn   le virage (degrés par tick)
	 * @param reach  la distance des pieds au centre de la bête (blocs)
	 * @param pivot  la distance du centre du virage derrière la bête (blocs)
	 * @param duty   la part d'appui d'un pied
	 * @param track  l'écart en travers de ses pieds gauche et droit (blocs)
	 */
	public static double turnStride(double stride, double speed, double turn, double reach, double pivot, double duty, double track) {
		if (!(pivot > 0) || !(track > 0) || !(stride > 0)) {
			return stride;
		}
		double side = Math.toRadians(Math.min(20, Math.abs(turn))) * (Math.max(0, reach) + pivot);
		double path = Math.sqrt(speed * speed + side * side);
		if (path < 1e-6) {
			return stride;
		}
		double sin = side / path;
		double cap = SIDE_STEP * track / (Math.max(0.2, duty) * Math.max(1e-3, sin));
		return Math.min(stride, cap);
	}

	/**
	 * 1.54.0 (R5) : ce que suivent les pieds d'une bête attelée dans un virage : {pivot, foulée} dans {@code out}. Elle tourne
	 * autour du pivot du véhicule ({@code pivot} blocs derrière elle) : ses pieds posés filent de côté, sa foulée raccourcit
	 * pour que ses pas ne se croisent pas ({@link #turnStride}). Sa cadence reste sous {@link #TURN_CADENCE} fois la plus vive
	 * de sa taille ({@code cadenceMax}, foulées par seconde ; jamais sous celle qu'elle aurait sans pivot) : dans un virage
	 * trop serré pour elle (au pas, la barre à fond, à cinq blocs du pivot), le pivot que suivent ses pieds se rapproche
	 * d'elle juste assez, et ses pieds glissent un peu de côté plutôt que de trottiner à huit foulées par seconde.
	 */
	public static void turnGait(double stride, double speed, double turn, double reach, double pivot, double duty, double track, double cadenceMax,
			double[] out) {
		double full = Math.max(0, pivot);
		out[0] = full;
		out[1] = stride;
		if (!(full > 0) || !(track > 0) || !(stride > 0)) {
			return;
		}
		double r = Math.max(0, reach);
		double limit = Math.max(TURN_CADENCE * Math.max(0.3, cadenceMax) / 20, phaseStep(speed, turn, stride, r));
		double st = turnStride(stride, speed, turn, r, full, duty, track);
		if (phaseStep(speed, turn, st, r + full) <= limit) {
			out[1] = st;
			return;
		}
		// la cadence croît avec le pivot (plus de chemin, une foulée plus courte) : le plus grand pivot sous la limite
		double lo = 0, hi = full;
		for (int i = 0; i < 24; i++) {
			double mid = (lo + hi) / 2;
			if (phaseStep(speed, turn, turnStride(stride, speed, turn, r, mid, duty, track), r + mid) <= limit) {
				lo = mid;
			} else {
				hi = mid;
			}
		}
		out[0] = lo;
		out[1] = turnStride(stride, speed, turn, r, lo, duty, track);
	}

	/** La vitesse d'un animal attelé rapportée à sa propre course (ses pattes vont à la vitesse du véhicule). */
	public static double animalRatio(MontureFiche vehicle, MontureFiche animal, double vehicleRatio) {
		double vc = vehicle.vitesse().course(), ac = animal.vitesse().course();
		return clamp(vc > 0 && ac > 0 ? vehicleRatio * vc / ac : vehicleRatio, 0, 1);
	}

	/** 1.52.0 : le tangage et le roulis que le sol peut donner au corps (degrés) : au-delà, la patte en butée ne trouve plus son pas. */
	static final double PITCH_T = 30, ROLL_T = 12;

	/**
	 * 1.54.18 (R24) : l'allure d'escalier ({@link Moteur#measure}, {@link Pieds#esc}). Sur un escalier pris de face (au moins deux
	 * contremarches dans le même sens sous la monture, une pente le long de son axe d'au moins {@link #ESC_PENTE}), le corps
	 * peut pencher jusqu'à {@link #PITCH_ESC} (30° et les 6,5° de l'os du corps ; les pattes gardent leurs butées de 35 et 45°)
	 * et les pieds se posent plus haut sur la pente : {@link #ESC_APPUIS}. Le tangage de 30° ne laissait à chaque patte, sur une
	 * pente de 45°, qu'une fenêtre de quelques centièmes de bloc où se poser (un pied attendait en l'air jusqu'à 1,4 s) ; à 36,5°,
	 * de 0,6 à 1,4 bloc.
	 */
	static final double PITCH_ESC = 36.5;

	/**
	 * 1.54.18 (R24) : la pente d'escalier (hauteur des contremarches sur leur écartement, le long de l'axe de la monture) au-delà
	 * de laquelle l'allure d'escalier commence, et celle où elle est entière : un escalier de face (1), pas un escalier pris de
	 * biais à 30° (0,87) ou 45° (0,71), ni un escalier de dalles (0,5).
	 */
	static final double ESC_PENTE = 0.9, ESC_PENTE_PLEINE = 0.95;

	/**
	 * 1.54.18 (R24) : sur l'escalier, où se posent les pieds (blocs vers l'avant, en plus de leur place au pas) : en montée, les
	 * pieds avant puis arrière ; en descente, les pieds avant puis arrière. Les pieds qui portent vers le haut de la pente (les
	 * arrière en montée, les avant en descente) : sans quoi ils cherchent une marche hors de portée. Un bipède prend ceux de
	 * l'avant. Les mêmes pour les dix animaux : réglés sur les mesures de R23 et R24 (docs/MONTURES.md).
	 */
	static final double[] ESC_APPUIS = {0.1, 0.4, -0.7, -0.1};

	/** 1.54.18 (R24) : le temps (s) que met l'allure d'escalier à s'installer ou à s'éteindre. */
	static final double ESC_TAU = 0.25;

	/**
	 * 1.54.18 (R24) : en descendant l'escalier, le dernier pied posé ne se lève que si sa patte le manque de (1 + ceci) fois
	 * {@link #LEVER_PX} : sinon le corps, qui descend une marche, n'avait plus aucun pied posé (un raptor, jusqu'à 2 s).
	 */
	static final double ESC_DERNIER = 2;

	/**
	 * 1.54.18 (R24) : sur l'escalier, et tant que l'allure d'escalier n'est pas tout à fait éteinte, le corps ne penche pas plus vite
	 * que ceci (degrés/s ; avant, jusqu'à 380 au pas et 580 au trot, à l'entrée comme à la sortie) et ne monte ni ne descend plus
	 * vite que {@link #ESC_VY} (blocs/s, d'autant plus vite que l'allure s'éteint : il passait d'une marche à l'autre en trois
	 * images, un smilodon au trot, 9 px d'à-coup).
	 */
	static final double ESC_VTANG = 150, ESC_VY = 8;

	/**
	 * 1.54.18 (R24) : en descendant l'escalier, le talon d'un pied avant reste au moins à ceci (px, repère du modèle) devant la
	 * pince du pied arrière du même côté ({@link Moteur#ecarte}) ; en le montant, le décalage des pieds arrière ne les rapproche
	 * pas des pieds avant sous {@link #ESC_ECART_MONTEE} px (ni sous leur écart au plat, s'il est plus petit). Les appuis décalés
	 * vers le haut de la pente rapprochent les pieds avant et arrière : sans cela, en descente, leurs sabots ou leurs doigts se
	 * traversaient (jusqu'à 2,6 px). Au-dessus de la marge du contrôle des cubes (0,35 px) : la pince et le talon de
	 * {@link Patte} sont bornés, les cubes du pied vont plus loin.
	 */
	static final double ESC_ECART = 3.75, ESC_ECART_MONTEE = 1;

	/** 1.54.18 (R24) : combien de fois, à une image, un pied levé s'écarte de l'autre et sa patte le rejoint ({@link Moteur#ecarte}). */
	static final int ESC_ECART_ESSAIS = 3;

	/**
	 * 1.54.18 (R24) : un pied écarté ({@link Moteur#ecarte}) ne revient qu'au-delà de {@link #ESC_ECART_JEU} px de place en trop,
	 * et pas plus vite que {@link #ESC_ECART_RETOUR} px/s. Sans cela, revenu d'un coup, il manquait de place à l'image suivante :
	 * il allait et venait de 5 à 6 px à chaque image (le loup, au pas, à 60 images par seconde), et les deux pieds se
	 * traversaient l'image où il était revenu.
	 */
	static final double ESC_ECART_RETOUR = 30, ESC_ECART_JEU = 0.5;

	/**
	 * 1.54.18 (R24b) : sur l'escalier, une patte en butée de hanche ({@link Moteur#angles}) prend le genou qui garde au mieux son
	 * pied à sa place, compté avec ceci fois son écart au genou de l'image d'avant (px de manque par radian) : deux genoux
	 * presque aussi bons ne se disputent plus la patte d'une image à l'autre (le genou sautait de plus de 25° et revenait : les
	 * trois quarts des sauts de patte sur l'escalier).
	 */
	static final double ESC_GENOU = 3;

	/**
	 * 1.54.18 (R24b) : sur l'escalier, la cible d'un pied levé reste au moins à l'écart de sa patte plus ceci fois sa portée
	 * sous la hanche (repère de la patte) : plus haut, l'angle de côté de la patte n'a plus de sens (la cible passe d'un côté
	 * à l'autre de la hanche). Un pied arrière levé, resté loin derrière sur la marche du haut, battait de côté jusqu'à 14 px
	 * par image (le raptor au trot) et passait sous l'autre patte (le cheval, l'ours). Le pied s'en défait à partir de
	 * {@link #ESC_HAUT_FIN} de son pas : au bout de son pas, posé ou attendant de se poser, il vise sa vraie place (abaissé, il
	 * attendait de l'atteindre jusqu'au bout de son attente et se posait dans la marche : 6,1 px).
	 */
	static final double ESC_HAUT = 0.3, ESC_HAUT_FIN = 0.7;

	/**
	 * 1.54.18 (R24b) : sur l'escalier, la patte levée d'un quadrupède ne tourne pas de côté plus vite que ceci (degrés/s) :
	 * celles de la tortue, courtes et en butée, passaient d'un côté à l'autre en une image. Pas un bipède : son pied se place
	 * sous le corps, retenu, il le portait moins (le coureur au trot, 0,28 → 0,49 s sans pied posé).
	 */
	static final double ESC_COTE_VITESSE = 600;

	/**
	 * 1.54.18 (R24b) : sur l'escalier, un pied posé le reste au moins ceci (s) avant que l'allure ne le lève : posé en retard
	 * (il attendait de pouvoir se poser), il se relevait à l'image suivante.
	 */
	static final double ESC_TENU = 0.04;

	/**
	 * 1.54.18 (R24b) : là où il n'a trouvé ni escalier ni bord (un sol qui ne monte ni ne descend de plus de
	 * {@link #ESC_RELIRE_PLAT} bloc sous la monture et devant elle), le moteur ne cherche l'escalier de nouveau
	 * ({@link Moteur#measure}) qu'une fois la monture avancée de {@link #ESC_RELIRE} bloc ou {@link #ESC_RELIRE_S} s passées :
	 * sur le plat, le chercher à chaque image coûtait huit mesures du sol par image. Près d'un bord, à chaque image : la
	 * première contremarche d'un escalier entre dans la fenêtre un bloc avant la deuxième, l'allure d'escalier ne commence pas
	 * plus tard (relire tous les demi-blocs même là la retardait : jusqu'à 0,52 s sans pied posé).
	 */
	static final double ESC_RELIRE = 0.5, ESC_RELIRE_S = 0.5, ESC_RELIRE_PLAT = 0.15;

	/**
	 * 1.54.5 (R12) : un pied posé que sa patte manque de plus que ceci (px, ou cette part de la hauteur des pattes) se lève :
	 * {@link Moteur#advance}. 1.54.8 (R14) : à l'image même où sa patte le lâche ({@link Moteur#pose}), même s'il ne reste
	 * aucun autre pied posé (un bipède, un animal plus court que la marche qu'il monte, sautent la marche).
	 */
	static final double LEVER_PX = 2.5, LEVER_PART = 0.1;

	/**
	 * 1.54.8 (R14) : un pied levé ne se pose pas tant que sa patte, pliée à sa borne, le dessinerait plus bas que ceci (px)
	 * sous l'endroit où il se pose (le haut d'une marche, le corps encore bas) : il attend en l'air que le corps monte.
	 */
	static final double POSE_TOL = 1.0;

	/** 1.54.5 (R12) : un saut du sol sous un pied posé (blocs) qu'il prend aussitôt, sans lissage : une marche. */
	static final double SAUT_SOL = 0.3;

	/**
	 * 1.54.5 (R12) : la marge (blocs) entre l'arête d'une marche et le pied levé qui se pose tout entier d'un côté (0,03 avant :
	 * le pied dessiné, à un pixel de sa cible, chevauchait encore l'arête).
	 */
	static final double BORD_MARGE = 0.1;

	/**
	 * 1.54.5 (R12) : le plus long qu'un pied levé attend en l'air de pouvoir atteindre l'endroit où il se pose (s) ; plus long
	 * s'il descend une marche, tant que deux autres pieds portent (le corps ne descend qu'une fois passé tout entier). 1.54.8
	 * (R14) : 0,8 s (0,5 avant : un sanglier, une tortue, dont le corps penche à sa borne sur une marche d'un bloc, se posaient
	 * encore 5 px dans la marche).
	 */
	static final double ATTENTE_MAX = 0.8, ATTENTE_DESCENTE = 2.5;

	/**
	 * 1.54.10 (R14b) : le temps qui reste au moins à un pied qui attend en l'air quand l'endroit où il se pose monte d'une
	 * marche (s) : le corps a ce temps pour monter avant qu'il se pose.
	 */
	static final double ATTENTE_REPRISE = 0.3;

	/**
	 * 1.52.0 : où chercher le sol sous un pied (blocs, sous et au-dessus de la monture) : le rendu le cherche entre
	 * {@code y − GROUND_DOWN} et {@code y + GROUND_UP} ; plus bas, la patte pend.
	 */
	public static final double GROUND_DOWN = 2.5, GROUND_UP = 1.2;

	/** 1.54.0 : l'accroupi d'un animal attelé qui tire ou qui retient (parts de la hauteur des pattes avant et arrière). */
	static final double PULL_BEND_FRONT = 0.05, PULL_BEND_HIND = 0.06, HOLD_BEND_FRONT = 0.015, HOLD_BEND_HIND = 0.07;

	/** 1.52.0 : le sol du monde vu du rendu : sa hauteur (blocs, monde) sous un point (x, z : blocs, repère de la monture) ; NaN : rien. */
	public interface Sol {
		double ground(double x, double z);
	}

	/**
	 * 1.52.0 : ce que le corps posé sur le sol ({@link Moteur#terrainPose}, {@code tp}) déplace un point du modèle (x, y, z,
	 * blocs, repère de la monture : x à gauche, z devant), dans {@code out} (blocs) : la place du cavalier suit sa selle.
	 */
	public static void terrainShift(double[] tp, double x, double y, double z, double[] out) {
		double a = Math.toRadians(-tp[1]), b = Math.toRadians(-tp[0]);
		double vy = y - tp[2], vz = z - tp[3];
		double x1 = x * Math.cos(a) - vy * Math.sin(a), y1 = x * Math.sin(a) + vy * Math.cos(a);
		double y2 = y1 * Math.cos(b) - vz * Math.sin(b), z2 = y1 * Math.sin(b) + vz * Math.cos(b);
		out[0] = x1 - x;
		out[1] = y2 + tp[2] + tp[4] - y;
		out[2] = z2 + tp[3] - z;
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
		return stepVolume(st, ratio, walkRatio, weight(st, 1));
	}

	/** La hauteur d'un bruit de pas : plus grave pour les lourds. */
	public static double stepPitch(Style st) {
		return stepPitch(st, weight(st, 1));
	}

	/**
	 * 1.52.0 : le poids d'un animal pour ses bruits de pas (0 léger .. 1 très lourd) : sa famille et la longueur de ses pattes
	 * (blocs, {@link Moteur#legLength}) : l'ours et le tricératops sourds et lourds, le raptor et le coureur légers.
	 */
	public static double weight(Style st, double legLength) {
		double base = switch (st) {
			case OURS, LOURD -> 0.75;
			case TORTUE -> 0.55;
			case CHEVAL, CHAMEAU -> 0.45;
			case SANGLIER -> 0.4;
			case FELIN, CANIDE -> 0.3;
			case OISEAU -> 0.15;
			default -> 0.4;
		};
		return clamp(base + 0.4 * (legLength - 1), 0, 1);
	}

	/** 1.52.0 : le volume d'un pied posé : plus fort aux allures vives et pour les lourds ({@link #weight}). */
	public static double stepVolume(Style st, double ratio, double walkRatio, double weight) {
		return 0.26 + 0.38 * clamp(weight, 0, 1) + 0.1 * gait(ratio, walkRatio);
	}

	/** 1.52.0 : la hauteur d'un pied posé : grave et sourd pour les lourds, vif pour les légers. */
	public static double stepPitch(Style st, double weight) {
		return 1.15 - 0.45 * clamp(weight, 0, 1);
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
		/** 1.54.0 (R5) : la distance du centre du virage derrière la bête que ses pieds suivent ({@link Moteur#turnGait}, blocs). */
		double pivot;
		/** La vitesse (part de la course) lissée : le corps se penche dans un virage selon elle, sans à-coup. */
		double rs;
		// --- les calculs d'une pose (réutilisés)
		final double[] off = new double[4], gz = new double[4], gx = new double[4], swz = new double[4], swx = new double[4];
		final double[] tx = new double[4], ty = new double[4], tz = new double[4], w = new double[4];
		/** Par patte levée : le pli de son genou au moins (radians), qui monte et descend en douceur pendant le pas. */
		final double[] fold = new double[4];
		/**
		 * 1.54.5 (R12) : par patte, de combien son pied dessiné est resté au-dessus (+) ou au-dessous (−) de sa cible à la
		 * dernière pose (px, repère du modèle) : la patte qui ne peut plus l'atteindre (une marche).
		 */
		final double[] miss = new double[4];
		/**
		 * 1.54.8 (R14) : par patte, de combien son pied dessiné est resté au-dessus (+) ou au-dessous (−) de sa cible, en hauteur
		 * seulement (px) ; par pied levé, de combien sa cible passe au-dessus de l'endroit où il se pose (px : le nez d'une
		 * marche qu'il franchit, la hauteur de son pas).
		 */
		final double[] missY = new double[4], clear = new double[4];
		/**
		 * 1.54.5 (R12) : par pied posé, ce que le corps doit monter de plus pour que sa patte, pliée à sa borne, l'atteigne
		 * (px ; amassé tant qu'il manque, remis à zéro quand le pied se lève) ; par pied levé, le temps qu'il attend en l'air de
		 * pouvoir se poser (s). 1.54.8 (R14) : le même temps quel que soit le nombre d'images ; il se défait quand le pied flotte ;
		 * un pied qui attend en l'air l'amasse aussi (le corps monte pour lui).
		 */
		final double[] fold2 = new double[4], hold = new double[4];
		/**
		 * 1.54.10 (R14b) : par pied levé, l'endroit où il attend de se poser a déjà changé de marche une fois (son attente est
		 * repartie : {@link Moteur#terrain}).
		 */
		final boolean[] repris = new boolean[4];
		/** 1.54.5 (R12) : par pied levé, de combien l'endroit où il va se poser est hors de portée de sa patte (px ; ≤ 0 : à portée). */
		final double[] landMiss = new double[4];
		/**
		 * 1.54.5 (R12) : la hauteur de la monture à l'image d'avant (blocs), et si un saut (la monture qui monte au-dessus de tous
		 * ses pieds) a détaché le corps de ses pieds, jusqu'à ce qu'elle se repose.
		 */
		double lastBaseY = Double.NaN;
		boolean released;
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
		double bcx = 1, bsx, bcz = 1, bsz, bty, btx, btz;
		/**
		 * Le corps que les pieds ont donné à la dernière image (px, radians) et ce qu'il en reste à celle-ci, avec la force de
		 * ce souvenir : le corps qu'aucun pied ne porte (le trot en suspension) garde sa hauteur au lieu de sauter.
		 */
		double rawTy, rawPitch, rawRoll, hTy, hPitch, hRoll, hk;
		/** Les angles d'une patte, le dernier calcul (radians) ; le déplacement de la hanche d'une patte tenue hors du corps (px). */
		double at1, at2, agam, hdx, hdy, hdz;
		// --- le sol (1.52.0) : {@link MontureRig.State#terrain}
		/** Par patte : la hauteur du sol à son point de mesure (blocs, monde ; lissée) et celle d'où son pied s'est levé. */
		final double[] gAbs = new double[4], gLift = new double[4];
		/** Par patte levée : le plus haut sol de ce qui lui reste à franchir (blocs, monde ; lissé, parti du sol qu'il a quitté). */
		final double[] gRem = new double[4];
		/** Par patte : le pas allongé (+) ou raccourci (−) pour poser le pied tout entier d'un côté du bord (px, repère du modèle ; lissé). */
		final double[] shz = new double[4];
		/**
		 * 1.54.18 (R24) : par pied levé, sur l'escalier, ce dont il s'écarte de l'autre pied du même côté (px, repère du sol, vers
		 * l'arrière pour un pied arrière, vers l'avant pour un pied avant) : il se pose là ({@link Moteur#ecarte}).
		 */
		final double[] ecz = new double[4];
		/**
		 * 1.54.18 (R24) : par pied, de combien l'allure d'escalier a déplacé le milieu de ses appuis (px, comme {@link #cz} ;
		 * 0 hors de l'escalier) : un pied posé ne se compte « trop loin » qu'à partir de ce milieu.
		 */
		final double[] ecs = new double[4];
		/**
		 * 1.54.18 (R24b) : pour la patte que l'on dessine ({@link Moteur#solve}) : le poids de son genou de l'image d'avant (0
		 * hors de l'escalier ; {@link MontureAllure#ESC_GENOU}), ce genou (radians), et la part de sa cible tenue sous la hanche
		 * (0 : aucune ; {@link MontureAllure#ESC_HAUT}).
		 */
		double genouW, genouAvant, hautW;
		/**
		 * 1.54.18 (R24b) : par pied posé, depuis combien de temps (s) ; s'il est levé en retard, l'allure ayant voulu le lever
		 * plus tôt ({@link MontureAllure#ESC_TENU}).
		 */
		final double[] tenu = new double[4];
		final boolean[] leveTard = new boolean[4];
		/**
		 * 1.54.18 (R24b) : où et quand l'escalier a été cherché la dernière fois (blocs, s ; NaN : pas encore), et si le sol était
		 * plat ({@link MontureAllure#ESC_RELIRE_PLAT}).
		 */
		double escVuD = Double.NaN, escVuT = Double.NaN;
		boolean escVuPlat;
		/** Par patte : son pied à la dernière pose, dans le repère du sol (px ; NaN : pas encore posé) : d'où part son chemin. */
		final double[] fgx = {Double.NaN, Double.NaN, Double.NaN, Double.NaN}, fgz = new double[4];
		/** Par patte, à cette image : la hauteur de son sol dans le repère du modèle, rapportée à son pied au repos (px). */
		final double[] gm = new double[4];
		/**
		 * Le corps posé sur le plan des pieds : tangage, roulis (degrés), hauteur du sol sous le pivot (blocs, monde), la part
		 * « en l'air » de l'allure (1 : un vrai saut, au-dessus du sol de tous les pieds) ; tenu ?
		 */
		double tPitch, tRoll, tY, tAir = 1;
		boolean tOn;
		/** Le tangage du sol à cette image (radians ; 0 sans mesure). */
		double tPitchNow;
		// --- les mouvements secondaires (1.52.0)
		/**
		 * Les ressorts amortis (position, vitesse) : le lever de la queue, son écart au virage, les oreilles ; ils suivent leur
		 * cible avec du retard et rebondissent à l'arrêt.
		 */
		final double[] spr = new double[6];
		/** L'essoufflement (0..1 : monte au galop et à l'élan, retombe lentement), la phase du souffle (cycles), les secondes immobile. */
		double effort, breathPh, still;
		/** Le point de mesure du sol d'une patte, le dernier calcul (px). */
		double px, pz;
		/**
		 * Les angles des pattes (radians, trois par patte) que la dernière image a montrés, ceux de cette image, et le temps
		 * écoulé : une articulation ne tourne pas plus vite qu'une vraie (une patte tendue que l'on plie d'un rien).
		 */
		final double[] prevA = new double[12], outA = new double[12];
		boolean hasPrev;
		double frameDt;
		/** 1.54.8 (R14) : la monture avance ou tourne (à la dernière image). */
		boolean marche;
		/**
		 * 1.54.18 (R24) : l'allure d'escalier, de 0 (aucune : rien ne change) à 1, lissée ; ce que la dernière mesure du sol a
		 * trouvé ({@link Moteur#measure}) ; le sens de l'escalier (1 : il monte devant la monture, −1 : il descend).
		 */
		double esc, escCible, escSens;

		/** Oublie tout (la monture est revue, la fiche a changé). */
		public void reset() {
			actif = false;
			lastTime = Double.NaN;
			escVuT = Double.NaN;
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

		/** 1.52.0 : le lever de la queue (degrés ; un ressort : en retard sur l'allure, rejetée au freinage, rebond à l'arrêt). */
		public double tailLift() {
			return spr[0];
		}

		/** 1.52.0 : l'écart de la queue au virage (degrés, ressort). */
		public double tailYaw() {
			return spr[2];
		}

		/** 1.52.0 : les oreilles couchées à l'allure (degrés, ressort). */
		public double ears() {
			return spr[4];
		}

		/** 1.52.0 : l'essoufflement (0..1). */
		public double effort() {
			return effort;
		}

		/** 1.52.0 : le tangage du sol sous la monture à la dernière pose (degrés ; 0 sans mesure). */
		public double groundPitch() {
			return Math.toDegrees(tPitchNow);
		}

		/**
		 * 1.52.0 : le souffle (px) : lent au repos, plus vif et plus profond après un galop ; caché par l'allure quand elle va
		 * vite. {@code r} : la vitesse (part de la course).
		 */
		public double breath(double r, double seed) {
			double amp = 0.3 * (1 + 1.6 * effort) * (1 - 0.6 * Math.min(1, r * 6));
			return amp * Math.sin(2 * Math.PI * breathPh + seed);
		}

		/**
		 * 1.52.0 : le poids reporté d'une patte à l'autre après un long arrêt : le corps glisse d'un côté puis de l'autre, un
		 * peu en avant puis en arrière, au-dessus de ses pattes (px ; {@code legPx} : la longueur des pattes). Un glissement
		 * plutôt qu'un roulis : une patte tendue plierait beaucoup pour une hanche qui baisse d'un rien.
		 */
		public double shiftX(double seed, double legPx) {
			return smooth(still, 2.5, 5) * 0.035 * legPx * Math.sin(2 * Math.PI * still / 9 + seed);
		}

		public double shiftZ(double seed, double legPx) {
			return smooth(still, 2.5, 5) * 0.015 * legPx * Math.sin(2 * Math.PI * still / 13 + 1.3 * seed);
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
		/** La demi-largeur du pied (px, bornée) : il pose sur le sol le plus haut de son empreinte. */
		final double halfW;
		/** De combien la patte peut se raccourcir en pliant le genou jusqu'à sa borne (px) : un sol plus haut que le plan des pieds. */
		final double foldCap;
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
			halfW = clamp((xhi - xlo) / 2 - 0.25, 0, 0.2 * height);
			double bendMax = Math.min(Math.PI, Math.abs(p) + Math.toRadians(MontureRig.KNEE_MAX));
			foldCap = knee != null && lb > 1e-3 ? Math.max(0, restLen - Math.sqrt(Math.max(0, la * la + lb * lb + 2 * la * lb * Math.cos(bendMax)))) : 0;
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
		/** 1.54.5 (R12) : un point du pied, le calcul du manque (le fil du rendu). */
		private final double[] missPt = new double[3];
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
		/** La vitesse de course de la fiche (blocs par seconde) et la cadence la plus vive de ce modèle ({@link #cadenceMax}). */
		final double course, cadenceMax;
		/** 1.54.0 (R5) : {pivot, foulée} d'une bête attelée en virage, sans allocation par image. */
		private final double[] turnOut = new double[2];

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
			course = Math.max(0, fiche.vitesse().course());
			double zlo = Double.MAX_VALUE, zhi = -Double.MAX_VALUE;
			for (BbModel.Bone b : model.bones) {
				for (BbModel.Quad q : b.quads) {
					for (int c = 0; c < 4; c++) {
						zlo = Math.min(zlo, q.pos[c * 3 + 2]);
						zhi = Math.max(zhi, q.pos[c * 3 + 2]);
					}
				}
			}
			cadenceMax = MontureAllure.cadenceMax(legLength(), zhi > zlo ? (zhi - zlo) / k16 : 0);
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

		/**
		 * 1.54.0 (R5) : l'écart en travers de ses pieds gauche et droit (blocs ; le plus étroit des deux bipèdes avant et
		 * arrière), 0 sans paire : un pied posé qui balaie de côté plus que cela croise l'autre.
		 */
		public double track() {
			double t = Double.MAX_VALUE;
			for (int i = 0; i + 1 < 4; i += 2) {
				if (pattes[i] != null && pattes[i + 1] != null) {
					t = Math.min(t, Math.abs(pattes[i].fx - pattes[i + 1].fx));
				}
			}
			return t == Double.MAX_VALUE ? 0 : t / k16;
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
			return plan(ratio, walkRatio, false);
		}

		/**
		 * 1.52.0 : la part d'appui d'un pied à cette vitesse : celle de l'allure, raccourcie quand il le faut pour que la
		 * cadence ne dépasse pas celle de la taille de la bête ({@link #cadenceMax}).
		 */
		public double duty(double ratio, double walkRatio) {
			return count == 0 ? field(style, gait(ratio, walkRatio), DUTY) : plan(ratio, walkRatio, true);
		}

		/**
		 * 1.54.0 (R5) : le pivot et la foulée que suivent les pieds d'une bête attelée dans un virage
		 * ({@link MontureAllure#turnGait}), avec sa part d'appui à cette vitesse (comme la pose la prend : celle du pas en
		 * reculant), la distance de ses pieds, leur écart et sa cadence la plus vive.
		 */
		public void turnGait(double stride, double speed, double turn, double pivot, double ratio, double walkRatio, double[] out) {
			double duty = speed < -1e-4 ? field(style, 0, DUTY) : duty(Math.abs(ratio), walkRatio);
			MontureAllure.turnGait(stride, speed, turn, reach(), pivot, duty, track(), cadenceMax, out);
		}

		/** La cadence la plus vive de ce modèle (foulées par seconde). */
		public double cadenceMax() {
			return cadenceMax;
		}

		/**
		 * La foulée (blocs) ou la part d'appui à cette vitesse. La foulée est le balayage d'un pied posé divisé par sa part
		 * d'appui ; si la cadence (la vitesse de course de la fiche fois {@code ratio}, divisée par la foulée) dépasserait
		 * {@link #cadenceMax}, le balayage s'allonge d'abord jusqu'à la course praticable des pattes, puis l'appui raccourcit (de
		 * plus longues suspensions), sans descendre sous {@link #dutyFloor}. La phase et les pieds lisent les mêmes valeurs :
		 * aucun glissement.
		 */
		private double plan(double ratio, double walkRatio, boolean wantDuty) {
			double g = gait(ratio, walkRatio);
			double duty = field(style, g, DUTY);
			double slow = slowSteps(ratio, walkRatio);
			double room = lerp4(usable, g);
			double sweep = Math.min(field(style, g, SWEEP) * legPx, room);
			double stride = sweep * slow / Math.max(0.2, duty);
			double need = Math.abs(ratio) * course / Math.max(0.3, cadenceMax) * k16;
			if (need > stride && stride > 1e-6) {
				sweep = Math.max(sweep, Math.min(room, sweep * need / stride));
				stride = sweep * slow / Math.max(0.2, duty);
				if (need > stride) {
					duty = Math.max(Math.min(duty, dutyFloor(style, g)), sweep * slow / need);
					stride = sweep * slow / Math.max(0.2, duty);
				}
			}
			return wantDuty ? duty : Math.max(0.08, stride / k16);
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
			p.duty = back ? field(style, 0, DUTY) : duty(ratio, s.walkRatio);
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
				p.ecs[i] = 0;
				if (p.esc > 0 && pattes[i] != null) {
					// 1.54.18 (R24) : sur l'escalier, les pieds se posent plus haut sur la pente
					int k = (p.escSens > 0 ? 0 : 2) + (pattes[i].front || biped ? 0 : 1);
					double d = p.esc * ESC_APPUIS[k] * k16;
					p.cz[i] -= d;
					p.ecs[i] = -d;
				}
			}
			double stride = s.stride > 0.01 ? s.stride : stride(ratio, s.walkRatio);
			// 1.54.0 (R5) : une bête attelée en virage suit le pivot du véhicule et raccourcit sa foulée (ses pas ne se
			// croisent pas), comme sa phase avance ({@link MontureAllure#tickStep})
			turnGait(stride, s.speed, s.turn, s.pivot, ratio, s.walkRatio, turnOut);
			p.pivot = turnOut[0];
			stride = turnOut[1];
			p.rate = phaseStep(s.speed, s.turn, stride, reach() + p.pivot);
			// le chemin du sol sous chaque pied pendant un appui (px)
			double w = Math.toRadians(clamp(s.turn, -20, 20));
			double zc = p.pivot * k16;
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
			if (p.esc > 0 && p.escSens > 0 && !biped) {
				appuisMontee(p);
			}
		}

		/**
		 * 1.54.18 (R24) : en montant l'escalier, le décalage des pieds arrière ({@link #ESC_APPUIS}) ne rapproche pas leur pince
		 * du talon des pieds avant, au bout de leurs appuis, sous {@link #ESC_ECART_MONTEE} px (ni sous leur écart au plat, s'il
		 * est plus petit) : le pied arrière avance d'autant moins. Un chameau au trot n'a que 2,9 px d'écart au plat.
		 */
		private void appuisMontee(Pieds p) {
			for (int f = 0; f < 4; f++) {
				for (int h = 0; h < 4; h++) {
					Patte a = pattes[f], c = pattes[h];
					if (a == null || c == null || !a.front || c.front || a.side != c.side) {
						continue;
					}
					double red = p.esc * ESC_APPUIS[1] * k16 - p.esc * ESC_APPUIS[0] * k16;
					if (red <= 0) {
						continue;
					}
					double m = (c.fz + p.cz[h] - p.swz[h] / 2 - c.toe) - (a.fz + p.cz[f] + p.swz[f] / 2 + a.heel);
					double floor = Math.min(m + red, ESC_ECART_MONTEE);
					if (m < floor) {
						double d = Math.min(red, floor - m);
						p.cz[h] += d;
						p.ecs[h] += d;
					}
				}
			}
		}

		/**
		 * 1.54.18 (R24) : en descendant l'escalier, un pied levé ne passe pas à travers l'autre pied du même côté : le talon du
		 * pied avant reste à {@link #ESC_ECART} px au moins devant la pince du pied arrière (leurs pieds tels que les pattes les
		 * dessinent, après leurs butées). Le pied arrière levé recule, sinon le pied avant levé s'avance ; sa patte le rejoint, au
		 * plus {@link #ESC_ECART_ESSAIS} fois. Il revient peu à peu quand il y a de la place ({@link #ESC_ECART_RETOUR}), et se pose
		 * là où il est ({@link Pieds#ecz}).
		 */
		private void ecarte(BbModel.Pose pose, Pieds p, double ct, double st, double cf, double sf, double air) {
			for (int f = 0; f < 4; f++) {
				for (int h = 0; h < 4; h++) {
					Patte a = pattes[f], c = pattes[h];
					if (a == null || c == null || !a.front || c.front || a.side != c.side) {
						continue;
					}
					boolean lf = p.mode[f] != 0, lh = p.mode[h] != 0;
					if (!lf && !lh) {
						continue;
					}
					double retour = ESC_ECART_RETOUR * Math.max(p.frameDt, 1 / 480.0);
					for (int k = 0; k < ESC_ECART_ESSAIS; k++) {
						footPoint(pose, f, 0, missPt);
						double zf = missPt[2];
						footPoint(pose, h, 0, missPt);
						double need = (ESC_ECART - ((missPt[2] - c.toe) - (zf + a.heel))) / Math.max(0.2, ct);
						if (need <= 0) {
							// de la place en trop : seulement au-delà du jeu
							need = Math.min(0, need + ESC_ECART_JEU / Math.max(0.2, ct));
							if (need == 0) {
								break;
							}
						}
						// qui s'écarte : le pied arrière levé (il vient vers l'avant), sinon le pied avant levé ; qui revient : celui
						// qui s'était écarté
						int i = need > 0 ? lh ? h : f : lh && p.ecz[h] > 0 ? h : lf && p.ecz[f] < 0 ? f : -1;
						if (i < 0) {
							break;
						}
						// de ce qui manque, ou de ce qu'il a de trop, sans passer de l'autre côté de sa place
						double d = i == h ? Math.max(0, p.ecz[i] + need) - p.ecz[i] : Math.min(0, p.ecz[i] - need) - p.ecz[i];
						if (need < 0) {
							// il revient peu à peu
							d = Math.copySign(Math.min(Math.abs(d), retour), d);
							retour -= Math.abs(d);
						}
						if (Math.abs(d) < 0.05) {
							break;
						}
						pousse(p, i, d, ct, st, cf, sf);
						Patte pt = pattes[i];
						double twist = style == Style.TORTUE ? -pt.side * 14 * clamp((p.tz[i] - pt.fz) / Math.max(1, 0.5 * sweepMax), -1, 1) : 0;
						solve(pose, i, p.tx[i], p.ty[i], p.tz[i], p, twist, 1 - air, 2400);
					}
				}
			}
		}

		/** 1.54.18 (R24) : le pied levé {@code i} déplacé de {@code d} px vers l'arrière dans le repère du sol, et sa cible avec lui. */
		private static void pousse(Pieds p, int i, double d, double ct, double st, double cf, double sf) {
			if (d == 0) {
				return;
			}
			p.ecz[i] += d;
			p.fgz[i] += d;
			p.tz[i] += d * ct;
			p.ty[i] += d * st * cf;
			p.tx[i] += d * st * sf;
		}

		/** Les pieds tirés de la phase (régime établi) : patte {@code i}, son mode et son décalage (dans p.dz/dx) ou son lever. */
		private void analytic(Pieds p, int i, double phase, double move) {
			double q = frac(phase - p.off[i]);
			p.leveTard[i] = false;
			p.hold[i] = 0;
			p.repris[i] = false;
			p.ecz[i] = 0;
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
			escalier(p, s);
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
				terrain(p, s, 0, true);
				secondary(p, s, 0, p.move > 0.5, true);
				store(p, s, clamp(s.air, 0, 1) * (p.tOn ? p.tAir : 1));
				return;
			}
			System.arraycopy(p.outA, 0, p.prevA, 0, 12);
			p.hasPrev = true;
			p.frameDt = dt;
			double dd = (dist - p.lastDist) * k16;
			double dpsi = Math.toRadians(clamp(s.turn, -20, 20)) * dt * 20;
			double zc = p.pivot * k16;
			double dPh = Math.max(0, ph - p.lastPhase);
			boolean moving = Math.abs(s.speed) > 2e-3 || Math.abs(s.turn) > 0.25;
			double cp = Math.cos(dpsi), sp = Math.sin(dpsi);
			double swingRate = 1 / Math.max(0.05, 1 - p.duty);
			boolean allDown = true;
			p.marche = moving;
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
					// 1.54.18 (R24b) : sur l'escalier, un pied tout juste posé n'est levé par l'allure qu'après ESC_TENU
					p.tenu[i] += dt;
					if (p.esc > 0 || p.leveTard[i]) {
						if (lift && p.esc > 0 && p.tenu[i] < ESC_TENU) {
							p.leveTard[i] = true;
							lift = false;
						} else if (p.leveTard[i] && (p.tenu[i] >= ESC_TENU || p.esc == 0)) {
							lift = true;
						}
					}
					// au bout de sa course (l'allure qui change décale les appuis : un pied posé tôt ne reste pas trop longtemps)
					double back = (p.dz[i] - p.cz[i] * p.move) * Math.signum(p.swz[i]);
					// 1.54.18 (R24) : depuis le milieu de ses appuis déplacé sur l'escalier ; la tortue, aux pattes courtes, se posait
					// au-delà et se relevait aussitôt (jusqu'à 160 pieds posés une seule image par course)
					boolean far = Math.hypot(p.ecs[i] != 0 ? p.dz[i] - p.ecs[i] * p.move : p.dz[i], p.dx[i]) > 0.8 * sweepMax
							|| moving && Math.abs(p.swz[i]) > 0.1 * legPx && back > 0.52 * lerp4(usable, p.g);
					// 1.54.5 (R12) : un pied posé que sa patte n'atteint plus (le corps est monté sur une marche, ou en descend) se
					// lève aussitôt pour se poser plus loin, plutôt que de rester en l'air ; seulement en marche. 1.54.8 (R14) :
					// même le dernier pied posé (il restait en l'air sous une patte tendue)
					boolean unreached = moving && p.tOn && p.miss[i] > lever() * dernier(p, i);
					if (lift || far || unreached) {
						double q = frac(ph - p.off[i]);
						double pr = lift && q >= p.duty ? (q - p.duty) * swingRate : 0;
						liftFoot(p, i, clamp(pr, 0, 0.9));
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
					boolean notReady = p.landMiss[i] > lever() || p.missY[i] < -POSE_TOL;
					if (biped && moving && p.tOn && strained(p, i) && p.landMiss[i] <= lever()) {
						// 1.54.5 (R12) : l'autre pied d'un bipède ne tient plus (sa patte ne l'atteint plus) : celui-ci se pose vite.
						// 1.54.8 (R14) : s'il peut se poser là où il va (sinon l'autre se lève aussi : le bipède saute la marche)
						adv = Math.max(adv, dt * 4);
					}
					p.prog[i] = Math.min(1, p.prog[i] + adv);
					// 1.54.5 (R12) : un pied qui ne peut pas atteindre l'endroit où il va se poser (le bas d'une marche, le corps
					// encore haut, ou le haut d'une marche, le corps encore bas) attend en l'air que le corps le rejoigne, un temps
					// borné (ATTENTE_MAX ; plus long en descendant, tant que deux autres pieds portent). 1.54.8 (R14) : aussi
					// tant que sa patte, à la dernière image, le dessinait sous sa cible (l'estimation de la portée ne voit ni les
					// butées des articulations ni le tangage), et un bipède aussi
					double wait = p.gAbs[i] < p.gLift[i] - SAUT_SOL && planted(p, i) >= 2 ? ATTENTE_DESCENTE : ATTENTE_MAX;
					if (p.prog[i] >= 1 && moving && p.tOn && notReady && p.hold[i] < wait) {
						p.prog[i] = 0.999;
						p.hold[i] += dt;
					}
					if (p.prog[i] >= 1) {
						p.mode[i] = 0;
						p.path[i] = 0;
						p.tenu[i] = 0;
						p.leveTard[i] = false;
						// 1.54.5 (R12) : il se pose tout entier du côté choisi du bord (le pas allongé ou raccourci en entier, pas
						// seulement ce que le lissage en a pris) : un pied posé à cheval sur l'arête entrait dans la marche
						double shift = s.terrain && Double.isFinite(s.groundY[i]) ? -s.groundShift[i] * k16 : p.shz[i];
						p.dz[i] = p.cz[i] * p.move - p.swz[i] * 0.5 + shift;
						if (p.ecz[i] != 0) {
							p.dz[i] += p.ecz[i];
							p.ecz[i] = 0;
						}
						p.shz[i] = 0;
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
					p.gLift[worst] = p.gAbs[worst];
					p.gRem[worst] = p.gAbs[worst];
					p.prog[worst] = 0;
					p.prog0[worst] = 0;
					p.rest = 0.3;
				}
			}
			p.move += ((moving ? 1 : 0) - p.move) * (1 - Math.exp(-dt / 0.2));
			p.rs += (Math.min(1, Math.abs(s.ratio)) - p.rs) * (1 - Math.exp(-dt / 0.15));
			terrain(p, s, dt, false);
			secondary(p, s, dt, moving, false);
			// en l'air : un vrai saut (une marche qu'elle monte n'en est pas un quand le sol est mesuré)
			double air = clamp(s.air, 0, 1) * (p.tOn ? p.tAir : 1);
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
			store(p, s, air);
		}

		private static void store(Pieds p, MontureRig.State s, double air) {
			p.lastTime = s.time;
			p.lastDist = s.distance;
			p.lastPhase = s.phase;
			p.lastAir = air;
		}

		/** Où mesurer le sol pour la patte {@code i} (repère du modèle, px), dans {@code p.px, p.pz} : voir {@link #probe}. */
		private void probePx(Pieds p, MontureRig.State s, int i) {
			Patte pt = pattes[i];
			double x = pt.fx, z = pt.fz;
			if (p.actif) {
				if (p.mode[i] == 0) {
					x += p.dx[i];
					z += p.dz[i];
				} else {
					// là où il se posera : sa place de pose, moins le chemin que le corps fera d'ici là
					double rem = p.rate > 1e-6 ? (1 - p.prog[i]) * (1 - p.duty) / p.rate : 0;
					x -= p.swx[i] * 0.5;
					z += p.cz[i] * p.move - p.swz[i] * 0.5 - s.speed * Math.min(rem, 40) * k16;
					if (p.ecz[i] != 0) {
						z += p.ecz[i];
					}
				}
			}
			p.px = x;
			p.pz = z;
		}

		/**
		 * 1.52.0 : où le rendu mesure le sol pour la patte {@code i} (blocs, repère de la monture : x, z dans {@code out}) : sous
		 * son pied posé, ou là où son pied levé va se poser. Lu avant {@link MontureRig#advance} (la mémoire de l'image d'avant).
		 */
		public boolean probe(Pieds p, MontureRig.State s, int i, double[] out) {
			if (i < 0 || i >= 4 || pattes[i] == null) {
				return false;
			}
			probePx(p, s, i);
			out[0] = -p.px / k16;
			out[1] = -p.pz / k16;
			return true;
		}

		/**
		 * 1.52.0 : mesure le sol sous les pieds pour {@link MontureRig#advance} ({@link MontureRig.State#groundY},
		 * {@link MontureRig.State#groundPath}) : sous chaque pied posé, ou là où chaque pied levé va se poser, le plus haut sol de
		 * son empreinte (la pince, le talon, les côtés : un sabot à cheval sur le nez d'une marche se pose dessus) ; pour un pied
		 * levé, aussi le plus haut sol du chemin qui lui reste ; et le sol au même endroit de l'autre côté
		 * ({@link MontureRig.State#groundSide}). Appelé avant {@code advance}, une fois par image.
		 */
		public void measure(Pieds p, MontureRig.State s, Sol sol) {
			escalierSol(p, s, sol);
			for (int i = 0; i < 4; i++) {
				s.groundY[i] = Double.NaN;
				s.groundPath[i] = Double.NaN;
				s.groundShift[i] = 0;
				s.groundSide[i] = Double.NaN;
				Patte pt = pattes[i];
				if (pt == null) {
					continue;
				}
				probePx(p, s, i);
				double x = -p.px / k16, z = -p.pz / k16, toe = pt.toe / k16, heel = pt.heel / k16, hw = pt.halfW / k16;
				if (p.actif && p.mode[i] == 0 && Double.isFinite(p.lastDist)) {
					// 1.54.5 (R12) : un pied posé reste où il est dans le monde ; la monture a avancé depuis la dernière pose : il est
					// d'autant plus en arrière (mesuré là où il était, sa pince passait l'arête d'une image trop tôt)
					z -= clamp(s.distance - p.lastDist, -1, 1);
					// 1.54.8 (R14) : il ne prend le haut d'une marche que s'il le touche d'au moins la marge du bord (posé tout
					// entier sur une demi-marche d'escalier, sa pince passait l'arête suivante d'un rien : il se posait sur la
					// marche d'au-dessus et flottait de 7 px)
					toe = Math.max(0, toe - BORD_MARGE);
					heel = Math.max(0, heel - BORD_MARGE);
					hw = Math.max(0, hw - BORD_MARGE);
				}
				double g = Double.NaN, gs = Double.NaN;
				for (int k = 0; k < 5; k++) {
					double ex = k == 3 ? hw : k == 4 ? -hw : 0, ez = k == 1 ? toe : k == 2 ? -heel : 0;
					g = higher(g, sol.ground(x + ex, z + ez));
					gs = higher(gs, sol.ground(-x - ex, z + ez));
				}
				s.groundY[i] = g;
				s.groundSide[i] = gs;
				if (p.actif && p.mode[i] != 0) {
					// le bord d'une marche sous l'empreinte : le pied avance ou recule du moins qu'il peut pour être tout entier
					// d'un côté (le bord cherché par dichotomie, de la pince au talon)
					double gt = sol.ground(x, z + toe), gh = sol.ground(x, z - heel);
					if (Double.isFinite(gt) && Double.isFinite(gh) && Math.abs(gt - gh) > 0.05) {
						double a = z - heel, b = z + toe;
						for (int k = 0; k < 6; k++) {
							double m = (a + b) / 2, gm = sol.ground(x, m);
							if (Double.isFinite(gm) && Math.abs(gm - gt) < Math.abs(gm - gh)) {
								b = m;
							} else {
								a = m;
							}
						}
						double e = (a + b) / 2, fwd = e - (z - heel) + BORD_MARGE, back = (z + toe) - e + BORD_MARGE;
						s.groundShift[i] = fwd <= back ? fwd : -back;
						s.groundY[i] = fwd <= back ? gt : gh;
						s.groundSide[i] = sol.ground(-x, fwd <= back ? z + toe : z - heel);
					}
				}
				if (p.actif && p.mode[i] != 0 && Double.isFinite(p.fgx[i])) {
					// le chemin : du talon du pied, où il est, à la pince, où il se pose ; un point tous les quarts de bloc
					double x0 = -p.fgx[i] / k16, z0 = -p.fgz[i] / k16, len = Math.hypot(x - x0, z - z0);
					double ux = len > 1e-6 ? (x - x0) / len : 0, uz = len > 1e-6 ? (z - z0) / len : 1;
					double a0 = -heel, a1 = len + toe;
					int n = (int) Math.min(10, Math.ceil((a1 - a0) / 0.25));
					double gp = g;
					for (int k = 0; k <= n; k++) {
						double a = a0 + (a1 - a0) * k / Math.max(1, n);
						gp = higher(gp, sol.ground(x0 + ux * a, z0 + uz * a));
					}
					s.groundPath[i] = gp;
				}
			}
		}

		/**
		 * 1.54.18 (R24) : l'escalier sous la monture ({@link Pieds#escCible}, {@link Pieds#escSens}), si {@link MontureRig.State#escalier}
		 * : le sol le long de son axe, d'un demi-bloc derrière ses pieds arrière à un bloc et demi devant ses pieds avant, tous les
		 * huitièmes de bloc. Au moins deux contremarches (plus de 0,15 bloc, au plus un bloc) dans le même sens, à moins de 1,1
		 * bloc l'une de l'autre et à 0,2 bloc au moins en moyenne ; chacune située au 1/512 de bloc près ; la pente (leur hauteur
		 * sur leur écartement) donne l'allure ({@link #ESC_PENTE}). Un seul bord (une dalle, une marche), un sol en pente douce, des
		 * marches qui montent puis descendent : aucune. D'abord tous les demi-blocs : un sol qui ne monte ni ne descend de plus de
		 * 0,3 bloc n'a pas deux contremarches aussi raides (au moins 0,36 bloc à eux deux) ; il ne coûte que ces quelques mesures.
		 * 1.54.18 (R24b) : sur un tel sol presque plat, pas à chaque image ({@link #ESC_RELIRE}).
		 */
		private void escalierSol(Pieds p, MontureRig.State s, Sol sol) {
			if (p.escCible == 0 && p.escVuPlat && s.escalier && s.terrain && Math.abs(s.distance - p.escVuD) < ESC_RELIRE
					&& Math.abs(s.time - p.escVuT) < ESC_RELIRE_S) {
				// 1.54.18 (R24b) : du plat tout à l'heure, à peine plus loin : pas encore de nouvelle recherche
				return;
			}
			p.escCible = 0;
			if (!s.escalier || !s.terrain || count == 0) {
				return;
			}
			p.escVuD = s.distance;
			p.escVuT = s.time;
			p.escVuPlat = false;
			double zb = Double.MAX_VALUE, zf = -Double.MAX_VALUE;
			for (Patte pt : pattes) {
				if (pt != null) {
					zb = Math.min(zb, -pt.fz / k16);
					zf = Math.max(zf, -pt.fz / k16);
				}
			}
			double a = zb - 0.5, prev = Double.NaN, sum = 0, first = Double.NaN, last = Double.NaN;
			int n = (int) Math.ceil((zf + 1.5 - a) * 16), nr = 0, sign = 0;
			double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
			for (int k = 0;; k = Math.min(n, k + 8)) {
				double g = sol.ground(0, a + k / 16.0);
				lo = Double.isFinite(g) ? Math.min(lo, g) : -Double.MAX_VALUE;
				hi = Double.isFinite(g) ? Math.max(hi, g) : Double.MAX_VALUE;
				if (k == n) {
					break;
				}
			}
			p.escVuPlat = hi - lo <= ESC_RELIRE_PLAT;
			if (hi - lo <= 0.3) {
				return;
			}
			for (int k = 0, kp = 0;; kp = k, k = Math.min(n, k + 2)) {
				double z = a + k / 16.0, g = sol.ground(0, z);
				if (Double.isFinite(g) && Double.isFinite(prev) && Math.abs(g - prev) > 0.15) {
					double r = g - prev;
					int sg = r > 0 ? 1 : -1;
					if (sign != 0 && sg != sign || Math.abs(r) > 1.05) {
						return;
					}
					// le bord, entre l'échantillon d'avant et celui-ci (au 1/512 de bloc)
					double z0 = a + kp / 16.0, z1 = z;
					for (int j = k - kp == 2 ? -1 : 0; j < 5; j++) {
						double m = (z0 + z1) / 2, gm = sol.ground(0, m);
						if (Double.isFinite(gm) && Math.abs(gm - prev) < Math.abs(gm - g)) {
							z0 = m;
						} else {
							z1 = m;
						}
					}
					double e = (z0 + z1) / 2;
					if (nr > 0 && e - last > 1.1) {
						return;
					}
					sign = sg;
					first = nr == 0 ? e : first;
					last = e;
					sum += Math.abs(r);
					nr++;
				}
				prev = g;
				if (k == n) {
					break;
				}
			}
			if (nr < 2) {
				return;
			}
			double span = (last - first) / (nr - 1);
			if (span < 0.2) {
				return;
			}
			p.escCible = smooth(sum / nr / span, ESC_PENTE, ESC_PENTE_PLEINE);
			p.escSens = sign;
		}

		/** 1.54.18 (R24) : l'allure d'escalier s'installe ou s'éteint en douceur ({@link #ESC_TAU}) ; d'un coup après un saut. */
		private void escalier(Pieds p, MontureRig.State s) {
			double dt = s.time - p.lastTime;
			if (!p.actif || !(dt >= 0) || dt > 0.3) {
				p.esc = p.escCible;
			} else if (p.esc != p.escCible) {
				p.esc += (p.escCible - p.esc) * (1 - Math.exp(-dt / ESC_TAU));
				if (Math.abs(p.esc - p.escCible) < 1e-4) {
					p.esc = p.escCible;
				}
			}
		}

		/**
		 * 1.54.18 (R24) : en descendant l'escalier, le dernier pied posé tient davantage ({@link #ESC_DERNIER}) ; sinon (et sur le
		 * plat), 1.
		 */
		private double dernier(Pieds p, int i) {
			return p.esc > 0 && p.escSens < 0 && planted(p, i) == 0 ? 1 + ESC_DERNIER * p.esc : 1;
		}

		private static double higher(double g, double h) {
			return Double.isFinite(h) && !(h <= g) ? h : g;
		}

		/** 1.52.0 : le pied au repos de la patte {@code i} (blocs, repère de la monture : x, z dans {@code out}) : les bruits de pas. */
		public boolean footRest(int i, double[] out) {
			if (i < 0 || i >= 4 || pattes[i] == null) {
				return false;
			}
			out[0] = -pattes[i].fx / k16;
			out[1] = -pattes[i].fz / k16;
			return true;
		}

		/**
		 * 1.54.5 (R12) : le pied de la patte {@code i} devant et derrière son appui (blocs : pince, talon dans {@code out}) : la
		 * capture {@code _10_marche} met une patte au ras d'une marche.
		 */
		public boolean footSize(int i, double[] out) {
			if (i < 0 || i >= 4 || pattes[i] == null) {
				return false;
			}
			out[0] = pattes[i].toe / k16;
			out[1] = pattes[i].heel / k16;
			return true;
		}

		/**
		 * 1.52.0 : le sol sous les pieds ({@link MontureRig.State#terrain}) : la hauteur mesurée à chaque patte, lissée (vite sous
		 * un pied posé, un peu moins là où un pied levé va se poser), puis le corps posé sur le plan des pieds (moindres carrés,
		 * tangage et roulis bornés), lissé lui aussi, dans le monde (la monture qui monte une marche d'un coup ne fait pas sauter
		 * son corps : ses pieds le portent). Au-dessus du sol de tous ses pieds (un saut), le corps n'est plus posé. Sans mesure :
		 * rien.
		 */
		private void terrain(Pieds p, MontureRig.State s, double dt, boolean reset) {
			if (!s.terrain) {
				p.tOn = false;
				p.tPitch = 0;
				p.tRoll = 0;
				p.tY = s.baseY;
				p.tAir = 1;
				for (int i = 0; i < 4; i++) {
					p.gAbs[i] = s.baseY;
					p.gLift[i] = s.baseY;
					p.gRem[i] = s.baseY;
					p.shz[i] = 0;
				}
				return;
			}
			boolean fresh = reset || !p.tOn;
			boolean[] deep = new boolean[4];
			double side = 0;
			int sideN = 0, sidePos = 0, sideNeg = 0;
			double[] hh = new double[4], zz = new double[4], xx = new double[4];
			boolean[] bear = new boolean[4], up = new boolean[4];
			double kp = 1 - Math.exp(-dt / 0.03), kl = 1 - Math.exp(-dt / 0.06), kr = 1 - Math.exp(-dt / 0.035), kd = 1 - Math.exp(-dt / 0.02);
			double top = -Double.MAX_VALUE, sw = 0, sz = 0, sx = 0, sh = 0, szz = 0, sxx = 0, szx = 0, szh = 0, sxh = 0;
			for (int i = 0; i < 4; i++) {
				if (pattes[i] == null) {
					continue;
				}
				// pas de sol à portée sous ce pied (un à-pic, le bas d'un escalier) : la patte pend, le corps se pose sur les autres
				double m = s.groundY[i];
				deep[i] = !Double.isFinite(m) || m < s.baseY - GROUND_DOWN;
				m = deep[i] ? s.baseY - GROUND_DOWN : Math.min(m, s.baseY + GROUND_UP);
				if (fresh) {
					p.gAbs[i] = m;
					p.gLift[i] = m;
				} else if (p.mode[i] == 0 && Math.abs(m - p.gAbs[i]) > SAUT_SOL) {
					// 1.54.5 (R12) : le sol d'un pied posé ne change d'une marche que s'il vient de se poser ailleurs que prévu : il
					// le prend aussitôt (lissé, il restait quelques images dans la marche ou au-dessus)
					p.gAbs[i] = m;
				} else {
					if (p.mode[i] != 0 && p.hold[i] > 0 && m > p.gAbs[i] + SAUT_SOL && !p.repris[i]) {
						// 1.54.10 (R14b) : un pied qui attend en l'air, et dont la cible (que le corps emporte) passe le bord d'une
						// marche : la première fois, il lui reste au moins ATTENTE_REPRISE à attendre que le corps monte (une tortue
						// dont l'attente s'achevait là se posait 5 px dans la marche)
						p.repris[i] = true;
						p.hold[i] = Math.min(p.hold[i], ATTENTE_MAX - ATTENTE_REPRISE);
					}
					p.gAbs[i] += (m - p.gAbs[i]) * (p.mode[i] == 0 ? kp : kl);
				}
				// le pied levé se pose tout entier d'un côté du bord
				if (fresh || p.mode[i] == 0) {
					p.shz[i] = 0;
				} else {
					p.shz[i] += (-s.groundShift[i] * k16 - p.shz[i]) * kl;
				}
				// ce qui reste à franchir : au moins là où il va ; il monte vite (le pied passe le nez de la marche), redescend
				// aussitôt passé le bord
				double rem = s.groundPath[i];
				rem = Double.isFinite(rem) ? Math.max(clamp(rem, s.baseY - GROUND_DOWN, s.baseY + GROUND_UP), p.gAbs[i]) : p.gAbs[i];
				if (fresh || !p.actif || p.mode[i] == 0) {
					p.gRem[i] = p.gAbs[i];
				} else {
					p.gRem[i] += (rem - p.gRem[i]) * (rem > p.gRem[i] ? kr : kd);
				}
				top = Math.max(top, p.gAbs[i]);
				probePx(p, s, i);
				double w = deep[i] ? 0 : 1, h = (p.gAbs[i] - s.baseY) * k16;
				hh[i] = h;
				zz[i] = p.pz;
				xx[i] = p.px;
				// les pieds qui portent, et ceux qui vont bientôt se poser : eux seuls doivent tenir entre le genou plié et la
				// patte tendue (un pied levé au début de son pas peut rester au-dessus du sol)
				bear[i] = !p.actif || p.mode[i] == 0 || (p.prog[i] - p.prog0[i]) / Math.max(1e-3, 1 - p.prog0[i]) > 0.5;
				// un pied levé qui monte (une marche devant lui) compte dès qu'il se lève : le corps se lève à temps, le pied ne
				// se posera pas dans la marche
				up[i] = bear[i] || p.gAbs[i] > p.gLift[i] + 0.05;
				double ms = s.groundSide[i];
				if (!deep[i] && Double.isFinite(ms) && Math.abs(p.px) >= 1) {
					// la pente de côté à cette patte : son sol et celui de l'autre côté, au même endroit
					double sl = (m - clamp(ms, s.baseY - GROUND_DOWN, s.baseY + GROUND_UP)) * k16 / (2 * p.px);
					side += sl;
					sideN++;
					sidePos += sl > 1e-3 ? 1 : 0;
					sideNeg += sl < -1e-3 ? 1 : 0;
				}
				sw += w;
				sz += w * p.pz;
				sx += w * p.px;
				sh += w * h;
				szz += w * p.pz * p.pz;
				sxx += w * p.px * p.px;
				szx += w * p.pz * p.px;
				szh += w * p.pz * h;
				sxh += w * p.px * h;
			}
			if (sw <= 0) {
				return;
			}
			double mz = sz / sw, mx = sx / sw, mh = sh / sw;
			double lam = sw * 0.0625 * legPx * legPx;
			double a11 = szz - sw * mz * mz + lam, a22 = sxx - sw * mx * mx + lam, a12 = szx - sw * mz * mx;
			double bz = szh - sw * mz * mh, bx = sxh - sw * mx * mh, det = a11 * a22 - a12 * a12;
			double b = det > 1e-9 ? (bz * a22 - a12 * bx) / det : 0, c = det > 1e-9 ? (a11 * bx - a12 * bz) / det : 0;
			// le roulis : pas plus que la pente de côté mesurée (un pied seul sur une marche devant lui, une diagonale de pieds
			// posés à des hauteurs différentes, ne fait pas rouler le corps : ses pattes s'en chargent)
			if (sideN > 0) {
				double cons = sidePos > 0 && sideNeg > 0 ? 0 : side / sideN;
				c = c * cons <= 0 ? 0 : Math.signum(c) * Math.min(Math.abs(c), Math.abs(cons));
			}
			double clear = s.baseY - top;
			// 1.54.5 (R12) : seul un saut (la monture qui monte au-dessus de ses pieds) détache le corps de ses pieds, jusqu'à ce
			// qu'elle se repose. Au-dessus de tous ses pieds sans être montée (le bord d'une marche la porte encore, ses pieds déjà
			// en bas), puis en tombant de ce bord, le corps reste posé sur eux : il flottait d'une marche, les pattes tendues
			if (fresh || !Double.isFinite(p.lastBaseY) || clear < 0.1) {
				p.released = false;
			} else if (s.baseY > p.lastBaseY + 1e-4) {
				p.released = true;
			}
			p.lastBaseY = s.baseY;
			p.tAir = p.released ? smooth(clear, 0.15, 0.6) : 0;
			double carried = p.released ? 1 - smooth(clear, 0.3, 0.8) : 1;
			double rollF = clamp(Math.toDegrees(Math.atan(c)), -ROLL_T, ROLL_T), bLim = Math.tan(Math.toRadians(PITCH_T + (PITCH_ESC - PITCH_T) * p.esc));
			c = Math.tan(Math.toRadians(rollF));
			b = clamp(b, -bLim, bLim);
			// le tangage : si trois pieds au moins portent et ne tiennent pas tous entre le genou plié à sa borne et la patte
			// tendue (le plan moyen ne passe pas assez près de chacun), le corps penche davantage, ou moins, jusqu'à ce qu'ils
			// tiennent, au plus près du plan moyen ; s'il n'y a pas de tel tangage, il garde celui du plan moyen. Le pli possible
			// et la portée des pattes de chaque modèle en décident. Deux pieds tiennent toujours sur une pente : la suivre ferait
			// basculer le corps à chaque pas
			int nBear = 0;
			for (int i = 0; i < 4; i++) {
				nBear += pattes[i] != null && bear[i] && !deep[i] ? 1 : 0;
			}
			if (nBear >= 3 && slack(b, c, hh, zz, xx, bear, up, deep) < 0) {
				double u0 = -bLim, u1 = bLim;
				for (int k = 0; k < 40; k++) {
					double m1 = u0 + (u1 - u0) / 3, m2 = u1 - (u1 - u0) / 3;
					if (slack(m1, c, hh, zz, xx, bear, up, deep) < slack(m2, c, hh, zz, xx, bear, up, deep)) {
						u0 = m1;
					} else {
						u1 = m2;
					}
				}
				double best = (u0 + u1) / 2;
				if (slack(best, c, hh, zz, xx, bear, up, deep) < 0) {
					b = best;
				} else {
					double v0 = b, v1 = best;
					for (int k = 0; k < 30; k++) {
						double m = (v0 + v1) / 2;
						if (slack(m, c, hh, zz, xx, bear, up, deep) >= 0) {
							v1 = m;
						} else {
							v0 = m;
						}
					}
					b = v1;
				}
			}
			double pitchF = Math.toDegrees(Math.atan(-b));
			// le plan borné passe au mieux par les pieds ; le corps au-dessus : assez haut pour que le pied le plus haut s'y pose
			// en pliant le genou jusqu'à sa borne (jamais dans la marche), sinon assez bas pour que le plus bas l'atteigne (une
			// patte ne s'allonge guère au-delà de son repos) ; plutôt un pied qui flotte qu'un pied dans le bloc. Seuls comptent
			// les pieds qui portent ou vont se poser (et, pour le genou, ceux qui montent une marche)
			double a = mh - b * mz - c * mx, lo = -Double.MAX_VALUE, hi = Double.MAX_VALUE;
			for (int i = 0; i < 4; i++) {
				if (pattes[i] != null && up[i]) {
					double r = hh[i] - (a + b * zz[i] + c * xx[i]);
					lo = Math.max(lo, r - foldRoom(i) + p.fold2[i]);
					if (bear[i] && !deep[i]) {
						hi = Math.min(hi, r + extRoom());
					}
				}
			}
			double drop = lo == -Double.MAX_VALUE ? 0 : lo > hi ? lo : clamp(0, lo, hi);
			double pitchT = pitchF * carried, rollT = rollF * carried;
			double yT = s.baseY + (a + b * oz + drop) / k16 * carried;
			if (reset) {
				p.tPitch = pitchT;
				p.tRoll = rollT;
				p.tY = yT;
			} else {
				if (!p.tOn) {
					p.tPitch = 0;
					p.tRoll = 0;
					p.tY = s.baseY;
				}
				double ka = 1 - Math.exp(-dt / 0.1), ky = 1 - Math.exp(-dt / 0.07);
				double dPitch = (pitchT - p.tPitch) * ka, dY = (yT - p.tY) * ky;
				if (p.esc > 0) {
					// 1.54.18 (R24) : sur l'escalier, le corps sans à-coup
					double vy = ESC_VY / p.esc * dt, va = ESC_VTANG * dt;
					dY = clamp(dY, -vy, vy);
					dPitch = clamp(dPitch, -va, va);
				}
				p.tPitch += dPitch;
				p.tRoll += (rollT - p.tRoll) * ka;
				p.tY += dY;
			}
			p.tOn = true;
		}

		/** De combien un pied peut monter au-dessus du plan des pieds, le genou plié (px, avec une marge). */
		private double foldRoom(int i) {
			return 0.8 * pattes[i].foldCap;
		}

		/**
		 * De combien un pied peut descendre sous le plan, la patte tendue au-delà de son repos (px). Une patte penchée descend
		 * moins : la pose le rattrape en baissant le corps, comme sur un sol plat (le plan n'en tient pas compte, sans quoi un
		 * sol plat mesuré baisserait la monture).
		 */
		private double extRoom() {
			return 0.04 * legPx;
		}

		/**
		 * Ce qui reste de jeu (px) quand le plan des pieds a la pente {@code b} (et le roulis {@code c}) : la place entre le plus
		 * haut des planchers (chaque pied qui porte, genou plié à sa borne) et le plus bas des plafonds (patte tendue) ; négatif :
		 * un pied au moins flottera ou s'enfoncera.
		 */
		private double slack(double b, double c, double[] h, double[] z, double[] x, boolean[] bear, boolean[] up, boolean[] deep) {
			double lo = -Double.MAX_VALUE, hi = Double.MAX_VALUE;
			for (int i = 0; i < 4; i++) {
				if (pattes[i] != null && up[i]) {
					double q = h[i] - b * z[i] - c * x[i];
					lo = Math.max(lo, q - foldRoom(i));
					if (bear[i] && !deep[i]) {
						hi = Math.min(hi, q + extRoom());
					}
				}
			}
			return lo == -Double.MAX_VALUE || hi == Double.MAX_VALUE ? Double.MAX_VALUE : hi - lo;
		}

		/**
		 * 1.52.0 : le corps posé sur le sol, pour le rendu : {tangage, roulis (degrés), hauteur et place du pivot (blocs),
		 * montée (blocs)} dans {@code out}, dans le repère de la monture (x à gauche, z devant) ; false : rien à faire (sol plat
		 * ou pas mesuré). Le rendu applique, avant l'échelle de la fiche : translate(0, pivot y + montée, pivot z),
		 * rotX(−tangage), rotZ(−roulis), translate(0, −pivot y, −pivot z) ; {@link MontureAllure#terrainShift} donne le même
		 * déplacement pour un point (la place du cavalier).
		 *
		 * @param baseY la hauteur de la monture dessinée (blocs, monde : {@link MontureRig.State#baseY})
		 */
		public boolean terrainPose(Pieds p, double baseY, double[] out) {
			if (!p.tOn || !p.actif) {
				return false;
			}
			double th = Math.toRadians(p.tPitch), ph = Math.toRadians(p.tRoll);
			double dy = (p.tY - baseY) * k16 - oy * (1 - Math.cos(th) * Math.cos(ph));
			out[0] = p.tPitch;
			out[1] = p.tRoll;
			out[2] = oy / k16;
			out[3] = -oz / k16;
			out[4] = dy / k16;
			return true;
		}

		/**
		 * 1.52.0 : les mouvements secondaires, d'une image à l'autre et sans dépendre de leur nombre : la queue et les oreilles en
		 * ressorts amortis (en retard sur l'allure, rebond à l'arrêt), l'essoufflement (monte au galop et à l'élan de la
		 * monture, {@link MontureRig.State#elan}, retombe en un quart de minute), la phase du souffle, le temps passé immobile.
		 */
		private void secondary(Pieds p, MontureRig.State s, double dt, boolean moving, boolean reset) {
			double r = Math.min(1, Math.abs(s.ratio));
			double kick = clamp(-s.accel * 1500, -6, 10);
			double lift = (biped ? 0 : 10 * r) + kick, yaw = clamp(clamp(s.turn, -12, 12) * 2, -12, 12), ear = -15 * r;
			if (reset) {
				p.spr[0] = lift;
				p.spr[2] = yaw;
				p.spr[4] = ear;
				p.spr[1] = p.spr[3] = p.spr[5] = 0;
				p.effort = 0;
				p.still = 0;
				return;
			}
			spring(p.spr, 0, lift, 2 * Math.PI * 1.3, 0.28, dt);
			spring(p.spr, 2, yaw, 2 * Math.PI * 1.1, 0.35, dt);
			spring(p.spr, 4, ear, 2 * Math.PI * 2.0, 0.4, dt);
			double want = Math.max(clamp((p.g - 1.5) / 1.5, 0, 1) * p.move, clamp(s.elan, 0, 1));
			p.effort += (want - p.effort) * (1 - Math.exp(-dt / (want > p.effort ? 5 : 14)));
			p.breathPh = frac(p.breathPh + (0.28 + 0.8 * p.effort) * dt);
			p.still = moving ? 0 : p.still + dt;
		}

		/** Un ressort amorti (position {@code st[k]}, vitesse {@code st[k + 1]}) vers sa cible, par pas d'au plus 1/240 s. */
		private static void spring(double[] st, int k, double target, double omega, double zeta, double dt) {
			int n = Math.max(1, Math.min(120, (int) Math.ceil(dt * 240)));
			double h = dt / n;
			for (int j = 0; j < n; j++) {
				st[k + 1] += (omega * omega * (target - st[k]) - 2 * zeta * omega * st[k + 1]) * h;
				st[k] += st[k + 1] * h;
			}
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
			// le sol (1.52.0) : le corps posé sur le plan des pieds ({@link #terrainPose}) ; les cibles des pieds, données dans le
			// repère du sol, passent dans celui du modèle
			boolean tOn = s.terrain && p.actif && p.tOn;
			double ct = 1, st = 0, cf = 1, sf = 0, dyT = 0;
			p.tPitchNow = 0;
			if (tOn) {
				double th = Math.toRadians(p.tPitch), ph = Math.toRadians(p.tRoll);
				ct = Math.cos(th);
				st = Math.sin(th);
				cf = Math.cos(ph);
				sf = Math.sin(ph);
				dyT = (p.tY - s.baseY) * k16 - oy * (1 - ct * cf);
				p.tPitchNow = th;
			}
			// un vrai saut seulement quand la monture est au-dessus du sol de tous ses pieds (une marche qu'elle monte n'en est pas un)
			double air = clamp(s.air, 0, 1) * (tOn ? p.tAir : 1);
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
				double ozz, oxx, lift = 0, wgt, u = 0;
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
						double us = q / p.duty;
						z0 = p.cz[i] * move + p.swz[i] * (us - 0.5);
						x0 = p.swx[i] * (us - 0.5);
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
					u = clamp((prog - prog0) / Math.max(1e-3, 1 - prog0), 0, 1);
					double ez = p.cz[i] * move - p.swz[i] * 0.5 + (p.actif ? p.shz[i] : 0), ex = -p.swx[i] * 0.5;
					ozz = hermite(z0, ez, u, ret);
					oxx = hermite(x0, ex, u, ret);
					if (p.actif && p.ecz[i] != 0) {
						ozz += p.ecz[i];
					}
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
				// le sol sous le pied (repère du sol, px) : posé, celui de son appui ; levé, de celui qu'il quitte à celui où il va,
				// plus tôt en montant (passer le nez de la marche), plus tard en descendant
				double gy = 0;
				if (tOn) {
					double gT = (p.gAbs[i] - s.baseY) * k16;
					if (mode == 0) {
						gy = gT;
					} else {
						double gL = (p.gLift[i] - s.baseY) * k16, d = gT - gL;
						gy = gL + d * (d > 0 ? smooth(u, 0, 0.6) : smooth(u, 0.4, 1));
						lift += 0.25 * Math.abs(d) * Math.sin(Math.PI * u);
						// pas sous ce qui lui reste à franchir (le pied levé passe au-dessus du nez des marches)
						double g0 = gy;
						gy = Math.max(gy, (p.gRem[i] - s.baseY) * k16 - lift * smooth(1 - u, 0, 0.25));
						p.clear[i] = gy - g0 + lift;
					}
				}
				// en l'air (un saut) : les pattes repliées
				if (air > 0) {
					double az = pt.front ? 0.14 * legPx : 0.2 * legPx, ay = pt.front ? 0.32 * legPx : 0.24 * legPx;
					ozz = ozz * (1 - air) + az * air;
					oxx *= 1 - air;
					lift = lift * (1 - air) + ay * air;
					wgt *= 1 - air;
					gy *= 1 - air;
				}
				double gx = pt.fx + oxx, gz = pt.fz + ozz;
				p.fgx[i] = gx;
				p.fgz[i] = gz;
				if (tOn) {
					// du repère du sol à celui du modèle : m = Rᵀ (g − pivot − montée) + pivot, R = Rx(tangage) Rz(roulis)
					double vy = pt.fy + gy + lift - oy - dyT, vz = gz - oz;
					double y1 = vy * ct + vz * st, z1 = -vy * st + vz * ct;
					p.tx[i] = gx * cf + y1 * sf;
					p.ty[i] = -gx * sf + y1 * cf + oy;
					p.tz[i] = z1 + oz;
					double yg = (vy - lift) * ct + vz * st;
					p.gm[i] = -gx * sf + yg * cf + oy - pt.fy;
				} else {
					p.tx[i] = gx;
					p.ty[i] = pt.fy + lift;
					p.tz[i] = gz;
					p.gm[i] = 0;
				}
				p.w[i] = wgt;
				// 1.54.5 (R12) : un pied levé peut-il atteindre l'endroit où il se pose (le sol au bout de son pas) ?
				p.landMiss[i] = 0;
				if (tOn && mode != 0) {
					double lz = pt.fz + p.cz[i] * move - p.swz[i] * 0.5 + (p.actif ? p.shz[i] : 0), lx = pt.fx - p.swx[i] * 0.5;
					if (p.actif && p.ecz[i] != 0) {
						lz += p.ecz[i];
					}
					double vy = pt.fy + (p.gAbs[i] - s.baseY) * k16 - oy - dyT, vz = lz - oz;
					double y1 = vy * ct + vz * st, z1 = -vy * st + vz * ct;
					double dx = lx * cf + y1 * sf - pt.hx, dy = -lx * sf + y1 * cf + oy - pt.hy, dz = z1 + oz - pt.hz;
					double len = Math.hypot(Math.sqrt(Math.max(0, dx * dx + dy * dy - pt.x0 * pt.x0)), dz);
					// trop loin pour la patte tendue, ou trop près pour la patte pliée à sa borne (le haut d'une marche, le corps
					// encore bas)
					p.landMiss[i] = Math.max(len - pt.reach, pt.restLen - pt.foldCap - len);
				}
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
				double reachWant = pt.fy + p.gm[i] + h + tipK * pt.height - pt.hy;
				// le carpe d'un cheval ne plie guère en appui : l'accroupi est surtout derrière. 1.54.0 : l'animal attelé qui tire
				// ou qui retient s'accroupit, surtout derrière ({@link MontureEffort})
				double bend = crouchK * pt.crouchK + 0.1 * p.land + effortBend(pt.front, s.pull, s.hold);
				if (!pt.front && springK > 0) {
					double u = p.actif ? clamp(p.path[i] / Math.max(1e-3, Math.hypot(p.swz[i], p.swx[i])), 0, 1)
							: frac(s.phase - p.off[i]) / p.duty;
					bend += springK * Math.sin(Math.PI * clamp(u, 0, 1));
				}
				double want = p.gm[i] + Math.min(0, Math.min(reachWant - p.gm[i], -bend * pt.height));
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
			// le souffle soulève le corps seul (une patte tendue plierait beaucoup pour un rien) : les pattes ne le suivent pas ;
			// le poids reporté d'un long arrêt fait glisser le corps au-dessus des pattes, qui le suivent
			p.bty = ty;
			p.btx = p.actif ? p.shiftX(s.seed, legPx) : 0;
			p.btz = p.actif ? p.shiftZ(s.seed, legPx) : 0;
			p.bodyPitch = pitchD;
			p.bodyRoll = rollD;
			if (body != null) {
				MontureRig.set(pose.rot, body, (float) pitchD, 0, (float) rollD);
				MontureRig.set(pose.pos, body, (float) p.btx, (float) clamp(ty + breath, -2.45, 2.45), (float) p.btz);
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
				// 1.54.5 (R12) : ce que la patte n'a pas atteint
				footPoint(pose, i, 0, missPt);
				double my = missPt[1] - p.ty[i], mh = Math.hypot(missPt[0] - p.tx[i], missPt[2] - p.tz[i]);
				// au-dessus de sa cible ou déporté de côté : ce qui manque à la patte tendue ; au-dessous : à la patte pliée
				p.miss[i] = !p.tOn ? 0 : my < 0 && -my >= mh ? my : Math.hypot(Math.max(0, my), mh);
				p.missY[i] = !p.tOn ? 0 : my;
				// 1.54.8 (R14) : le corps monte de ce qui manque au genou plié, au même rythme à 30 et à 144 images par seconde
				// (0,5 de ce qui manque par image avant) ; il redescend quand le pied flotte. Un pied levé qui attend en l'air
				// compte ce qui lui manquera une fois posé (sans la hauteur de son pas). 1.54.10 (R15) : et son pli redescend
				// aussi quand sa patte le dessine au-dessus de sa cible (il ne faisait que monter : jusqu'à deux fois la longueur
				// de la patte, il gardait le corps trop haut, et les pieds posés derrière, hors de portée, se levaient l'un
				// après l'autre ; sur une marche d'un bloc, au trot, jusqu'à 0,9 s sans aucun pied posé, 0,4 s après)
				double k2 = 1 - Math.exp(-Math.max(p.frameDt, 1 / 480.0) / 0.024);
				if (p.tOn && p.mode[i] == 0) {
					p.fold2[i] = clamp(p.fold2[i] + (Math.max(0, -my - 1) - Math.max(0, my - 1)) * k2, 0, 2 * legPx);
				} else if (p.tOn && p.hold[i] > 0) {
					p.fold2[i] = clamp(p.fold2[i] + (Math.max(0, -(my + p.clear[i]) - 1) - Math.max(0, my - 1)) * k2, 0, 2 * legPx);
				}
				// 1.54.8 (R14) : un pied posé que sa patte n'atteint plus se lève à cette image, sans attendre la suivante
				if (p.actif && p.tOn && p.marche && p.mode[i] == 0 && p.miss[i] > lever() * dernier(p, i)) {
					double keep = p.miss[i];
					liftFoot(p, i, 0);
					p.miss[i] = keep;
				}
			}
			// 1.54.18 (R24) : en descendant l'escalier, les pieds d'un même côté ne se traversent pas
			if (tOn && p.actif && p.esc > 0 && p.escSens < 0 && !biped) {
				ecarte(pose, p, ct, st, cf, sf, air);
			}
		}

		/** 1.54.5 (R12) : le manque (px) au-delà duquel un pied posé se lève : {@link Pieds#miss}. */
		private double lever() {
			return Math.max(LEVER_PX, LEVER_PART * legPx);
		}

		/**
		 * 1.54.5 (R12) : un autre pied posé que celui de la patte {@code i} attend-il de se lever (sa patte ne l'atteint plus) ?
		 * Chez un bipède, le pied levé ne l'attend pas en l'air : il se pose, l'autre se lève (il restait sur un pied hors de
		 * portée).
		 */
		private boolean strained(Pieds p, int i) {
			for (int j = 0; j < 4; j++) {
				if (j != i && pattes[j] != null && p.mode[j] == 0 && p.miss[j] > lever()) {
					return true;
				}
			}
			return false;
		}

		/** 1.54.8 (R14) : le pied {@code i} se lève, au point {@code prog} de son pas. */
		private void liftFoot(Pieds p, int i, double prog) {
			p.leveTard[i] = false;
			p.miss[i] = 0;
			p.fold2[i] = 0;
			p.hold[i] = 0;
			p.repris[i] = false;
			p.mode[i] = 1;
			p.ecz[i] = 0;
			p.sz[i] = p.dz[i];
			p.sx[i] = p.dx[i];
			p.gLift[i] = p.gAbs[i];
			p.gRem[i] = p.gAbs[i];
			p.prog[i] = prog;
			p.prog0[i] = prog;
		}

		/** 1.54.5 (R12) : les autres pieds posés que la patte {@code i}. */
		private int planted(Pieds p, int i) {
			int n = 0;
			for (int j = 0; j < 4; j++) {
				n += j != i && pattes[j] != null && p.mode[j] == 0 ? 1 : 0;
			}
			return n;
		}

		/**
		 * 1.54.0 : l'accroupi d'un animal attelé (part de la hauteur de la patte) : qui tire appuie sur ses postérieurs, qui
		 * retient s'assied un peu dessus ({@link MontureEffort}).
		 */
		static double effortBend(boolean front, double pull, double hold) {
			double pl = clamp(pull, 0, 1), hd = clamp(hold, 0, 1);
			return front ? PULL_BEND_FRONT * pl + HOLD_BEND_FRONT * hd : PULL_BEND_HIND * pl + HOLD_BEND_HIND * hd;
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
			// 1.54.18 (R24b) : sur l'escalier, le genou de l'image d'avant compte ; la cible d'un pied levé reste sous la hanche
			p.genouW = p.esc > 0 && p.hasPrev ? ESC_GENOU * p.esc : 0;
			p.genouAvant = p.prevA[3 * i + 1];
			p.hautW = p.esc > 0 && p.mode[i] != 0 ? 1 - smooth(p.prog[i], ESC_HAUT_FIN, 0.999) : 0;
			angles(pt, x, y, z, p, fold);
			double raise0 = ground > 0 && (pt.toe > 0 || pt.heel > 0) ? tipRaise(pt, p, ground) : 0;
			if (raise0 > 1e-4) {
				// la bascule du pied : le corps, la patte, le genou (le roulis de la patte est négligé). Relever le pied plie le
				// genou, qui le bascule autrement : 1.52.0, la hauteur cherchée par dichotomie, celle où le bas du pied touche
				// juste sa cible, sans dépasser la moitié de plus que la bascule de la patte non relevée (une patte droite plie
				// beaucoup pour un rien : relever, plier, basculer, relever encore...)
				double lo = 0, hi = Math.min(0.06 * pt.height, 1.5 * raise0);
				for (int k = 0; k < 7; k++) {
					double mid = (lo + hi) / 2;
					angles(pt, x, y + mid, z, p, fold);
					if (mid < tipRaise(pt, p, ground)) {
						lo = mid;
					} else {
						hi = mid;
					}
				}
				angles(pt, x, y + hi, z, p, fold);
			}
			double lim = Math.toRadians(MontureRig.LEG_MAX);
			p.at1 = clamp(p.at1, -lim, lim);
			p.agam = clamp(p.agam, -lim, lim);
			if (p.actif && p.hasPrev && p.frameDt > 0) {
				double m = Math.toRadians(speedMax) * p.frameDt;
				p.at1 = p.prevA[3 * i] + clamp(p.at1 - p.prevA[3 * i], -m, m);
				p.at2 = p.prevA[3 * i + 1] + clamp(p.at2 - p.prevA[3 * i + 1], -m, m);
				// 1.54.18 (R24b) : sur l'escalier, la patte levée d'un quadrupède tourne de côté sans à-coup (ESC_COTE_VITESSE)
				double mg = m;
				if (p.esc > 0 && p.mode[i] != 0 && !biped) {
					mg = m + (Math.min(m, Math.toRadians(ESC_COTE_VITESSE) * p.frameDt) - m) * p.esc;
				}
				p.agam = p.prevA[3 * i + 2] + clamp(p.agam - p.prevA[3 * i + 2], -mg, mg);
			}
			p.outA[3 * i] = p.at1;
			p.outA[3 * i + 1] = p.at2;
			p.outA[3 * i + 2] = p.agam;
			MontureRig.set(pose.rot, pt.leg, (float) Math.toDegrees(p.at1), (float) clamp(twist, -MontureRig.LEG_MAX, MontureRig.LEG_MAX),
					(float) Math.toDegrees(p.agam));
			if (!pt.underBody && body != null) {
				// une patte tenue hors du corps suit le corps (sa hanche se déplace avec lui) : corps et pattes restent joints
				hipShift(pt, p);
				MontureRig.set(pose.pos, pt.leg, (float) p.hdx, (float) p.hdy, (float) p.hdz);
			}
			if (pt.knee != null) {
				MontureRig.set(pose.rot, pt.knee, (float) Math.toDegrees(p.at2), 0, 0);
			}
		}

		/**
		 * 1.52.0 : le déplacement de la hanche d'une patte tenue hors du corps quand le corps bouge (sa rotation, sa hauteur),
		 * dans {@code p.hdx, hdy, hdz} (px) : la patte suit le corps comme si elle y était attachée.
		 */
		private void hipShift(Patte pt, Pieds p) {
			double vx = pt.hx - ox, vy = pt.hy - oy, vz = pt.hz - oz;
			double y1 = vy * p.bcx - vz * p.bsx, z1 = vy * p.bsx + vz * p.bcx;
			double x2 = vx * p.bcz - y1 * p.bsz, y2 = vx * p.bsz + y1 * p.bcz;
			// borné comme tout os déplacé (2,5 px) : au plus fort tangage, la hanche décolle d'un rien
			p.hdx = clamp(x2 + p.btx - vx, -2.45, 2.45);
			p.hdy = clamp(y2 + p.bty - vy, -2.45, 2.45);
			p.hdz = clamp(z1 + p.btz - vz, -2.45, 2.45);
		}

		/**
		 * Les angles de la patte {@code pt} vers (x, y, z) dans {@code p.at1} (patte), {@code p.at2} (genou), {@code p.agam}
		 * (écart) : deux segments ; hors de portée, le pied garde sa place d'avant en arrière et se soulève (il ne glisse pas).
		 */
		void angles(Patte pt, double x, double y, double z, Pieds p, double fold) {
			if (pt.underBody) {
				double vx = x - ox - p.btx, vy = y - oy - p.bty, vz = z - oz - p.btz;
				double x1 = p.bcz * vx + p.bsz * vy, y1 = -p.bsz * vx + p.bcz * vy;
				double y2 = p.bcx * y1 + p.bsx * vz, z2 = -p.bsx * y1 + p.bcx * vz;
				x = x1 + ox;
				y = y2 + oy;
				z = z2 + oz;
			} else if (body != null) {
				hipShift(pt, p);
				x -= p.hdx;
				y -= p.hdy;
				z -= p.hdz;
			}
			double dx = x - pt.hx, dy = y - pt.hy, dz = z - pt.hz;
			if (p.hautW > 0) {
				// 1.54.18 (R24b) : sur l'escalier, la cible d'un pied levé reste sous la hanche (ESC_HAUT)
				double lim = -(Math.abs(pt.x0) + ESC_HAUT * pt.reach);
				if (dy > lim) {
					dy += (lim - dy) * p.esc * p.hautW;
				}
			}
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
						double cost = limitCost(pt, p, c2, cl, sl, Y, Z);
						if (cost < best) {
							best = cost;
							t2 = c2;
						}
					}
					// 1.52.0 : affiné entre les deux pas voisins (le pied ne saute pas d'un pas de la recherche à l'autre)
					double stepK = (kneeMax + Math.abs(pt.phi)) / 24;
					double lo = clamp(t2 - stepK, -kneeMax, kneeMax), hi = clamp(t2 + stepK, -kneeMax, kneeMax);
					if (pt.sigma > 0) {
						lo = Math.max(lo, Math.min(t2, fold));
					} else {
						hi = Math.min(hi, Math.max(t2, -fold));
					}
					for (int k = 0; k < 14 && hi > lo; k++) {
						double m1 = lo + (hi - lo) / 3, m2 = hi - (hi - lo) / 3;
						if (limitCost(pt, p, m1, cl, sl, Y, Z) <= limitCost(pt, p, m2, cl, sl, Y, Z)) {
							hi = m2;
						} else {
							lo = m1;
						}
					}
					if (hi > lo && limitCost(pt, p, (lo + hi) / 2, cl, sl, Y, Z) <= best) {
						t2 = (lo + hi) / 2;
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

		/** Ce que la bascule du pied (par la pince ou le talon) l'abaisse sous son point d'appui, les angles de {@code p} (px, borné). */
		private double tipRaise(Patte pt, Pieds p, double ground) {
			double tilt = (pt.underBody ? Math.atan2(p.bsx, p.bcx) : 0) + p.at1 + p.at2 + p.tPitchNow;
			return Math.min(0.06 * pt.height, ground * (tilt > 0 ? pt.heel : pt.toe) * Math.abs(Math.sin(tilt)));
		}

		/** Le coût d'un genou {@code c2} pour la patte en butée (cos, sin de sa rotation) vers le pied (Y, Z) : sa place d'avant en arrière d'abord, puis sa hauteur. */
		private static double limitCost(Patte pt, Pieds p, double c2, double cl, double sl, double Y, double Z) {
			double vy = pt.ay + pt.by * Math.cos(c2) - pt.bz * Math.sin(c2), vz = pt.az + pt.by * Math.sin(c2) + pt.bz * Math.cos(c2);
			double fy = vy * cl - vz * sl, fz = vy * sl + vz * cl;
			double c = 2 * Math.abs(fz - Z) + (fy < Y ? Y - fy : 0.2 * (fy - Y));
			// 1.54.18 (R24b) : sur l'escalier, l'écart au genou de l'image d'avant (ESC_GENOU)
			return p.genouW > 0 ? c + p.genouW * Math.abs(c2 - p.genouAvant) : c;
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
			x = v[0] + pt.hx + pose.pos[pt.leg.index][0];
			y = v[1] + pt.hy + pose.pos[pt.leg.index][1];
			z = v[2] + pt.hz + pose.pos[pt.leg.index][2];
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
