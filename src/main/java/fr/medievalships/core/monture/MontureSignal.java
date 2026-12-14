package fr.medievalships.core.monture;

import fr.medievalships.core.caravan.CaravanSpurs;

/**
 * 1.51.0 (équipe Z) : ce qu'une monture vient de vivre (le principe « Zelda »), envoyé aux clients par une seule valeur
 * synchronisée (le dernier signal et son tick) : chaque client en joue l'animation ({@code MontureRig.poseCues}) et la voix
 * ({@link MontureVoix}), le même pour tous. Java pur.
 *
 * <p>Aussi l'état de conduite empaqueté en un entier ({@link #etat}) : les crans d'élan, la recharge, la route, la
 * destination, l'allure ; le HUD des montures le lit.
 */
public enum MontureSignal {
	AUCUN(0),
	/** Elle vient d'apparaître (invoquée). */
	INVOQUE(1.4),
	/** Elle a entendu le sifflet et se met en route. */
	APPEL(1.3),
	/** Elle arrive auprès de son maître (fin de l'appel, regard vers lui). */
	ARRIVEE(1.6),
	/** Trop loin ou injoignable : elle apparaît près de son maître. */
	REJOINT(1.4),
	/** Un cran d'élan : éperon, coup de rênes, surpression, accélérateur, rafale. */
	EPERON(1.0),
	/** Plus de cran : elle refuse (secoue la tête, s'ébroue ; le véhicule hoquette). */
	REFUS(1.1),
	/** Flattée par son cavalier. */
	FLATTE(1.7),
	/** Flattée juste après un refus ou une frayeur : calmée. */
	CALME(1.9),
	/** Elle mange (l'objet en extra). */
	MANGE(2.4),
	/** Un monstre hostile proche (le regard vers lui en extra). */
	PEUR(2.2),
	/** Une explosion, le feu, la foudre : elle fait un écart, se cabre à demi. */
	ECART(1.6),
	/** Cinq cœurs : elle salue son maître qui revient à pied. */
	SALUT(1.6),
	/** Changements d'allure : départ de l'arrêt, plus vite, moins vite, arrêt. */
	DEPART(0.9), ACCELERE(0.7), RALENTIT(0.7), ARRET(1.2),
	/** Arrivée à destination. */
	DESTINATION(1.8),
	/** Le chemin est barré (destination, appel, suis-moi). */
	BLOQUE(1.2),
	/** Deux coups de sifflet : elle suit son maître à pied. */
	SUIS_MOI(1.3),
	/** Son maître lui donne un nom. */
	NOMME(1.6),
	/** Un cœur de lien de plus. */
	COEUR(1.6);

	private static final MontureSignal[] ALL = values();

	/** La durée de la réaction (secondes). */
	public final double seconds;

	MontureSignal(double seconds) {
		this.seconds = seconds;
	}

	public static MontureSignal of(int ordinal) {
		return ordinal >= 0 && ordinal < ALL.length ? ALL[ordinal] : AUCUN;
	}

	// ------------------------------------------------------------------ le signal empaqueté

	/** Un signal et son extra (un angle en degrés, l'objet mangé...) en une valeur. */
	public static int cue(MontureSignal s, int extra) {
		return extra << 8 | (s == null ? 0 : s.ordinal()) & 0xFF;
	}

	public static MontureSignal kind(int cue) {
		return of(cue & 0xFF);
	}

	public static int extra(int cue) {
		return cue >> 8;
	}

	/** Un regard (degrés, positif à gauche) en extra ; NaN : aucun ({@link #NO_LOOK}). */
	public static int look(double degrees) {
		return Double.isFinite(degrees) ? (int) Math.round(Math.max(-180, Math.min(180, degrees))) : NO_LOOK;
	}

	/** L'extra d'un signal sans regard. */
	public static final int NO_LOOK = 4096;

	/** Le regard d'un extra (NaN : aucun). */
	public static double lookOf(int extra) {
		return extra == NO_LOOK || extra < -180 || extra > 180 ? Double.NaN : extra;
	}

	/** Les signaux qui sont des frayeurs (la peur du client en vient). */
	public boolean fright() {
		return this == PEUR || this == ECART;
	}

	/** Les signaux qui calment (la peur retombe). */
	public boolean soothing() {
		return this == FLATTE || this == CALME || this == MANGE || this == NOMME;
	}

	// ------------------------------------------------------------------ l'état de conduite empaqueté

	/** Bits de {@link #etat}. */
	public static final int ROUTE_DEST = 1, ROUTE_LEADING = 2, ROUTE_WALK = 4, ROUTE_FOLLOW = 8;

	/**
	 * L'état de conduite en un entier : les crans ({@link CaravanSpurs#packed()} : prêts, total, doré), la recharge du
	 * suivant (0..15), sur une route, la suit seule, la destination ({@code ROUTE_*}), l'allure (-1..3), un élan en cours,
	 * appelée par le sifflet.
	 */
	public static int etat(int spursPacked, double charge, boolean onRoad, boolean following, int route, int gear, boolean boosting, boolean called) {
		return etat(spursPacked, charge, onRoad, following, route, gear, boosting, called, false);
	}

	/** 1.54.8 (R13) : le même, et la monture qui s'enfuit, effrayée ({@link MontureFuite}) : le client lui donne la tête haute. */
	public static int etat(int spursPacked, double charge, boolean onRoad, boolean following, int route, int gear, boolean boosting, boolean called,
			boolean fleeing) {
		int c = (int) Math.round(Math.max(0, Math.min(1, Double.isFinite(charge) ? charge : 0)) * 15);
		int g = Math.max(0, Math.min(4, gear + 1));
		return (spursPacked & 0xFFF) | c << 12 | (onRoad ? 1 : 0) << 16 | (following ? 1 : 0) << 17 | (route & 15) << 18 | g << 22 | (boosting ? 1 : 0) << 25
				| (called ? 1 : 0) << 26 | (fleeing ? 1 : 0) << 27;
	}

	public static int spursReady(int etat) {
		return CaravanSpurs.packedAvailable(etat & 0xFFF);
	}

	public static int spursMax(int etat) {
		return CaravanSpurs.packedMax(etat & 0xFFF);
	}

	public static int spursBonus(int etat) {
		return CaravanSpurs.packedBonus(etat & 0xFFF);
	}

	public static double charge(int etat) {
		return (etat >> 12 & 15) / 15.0;
	}

	public static boolean onRoad(int etat) {
		return (etat >> 16 & 1) != 0;
	}

	public static boolean following(int etat) {
		return (etat >> 17 & 1) != 0;
	}

	public static int route(int etat) {
		return etat >> 18 & 15;
	}

	public static int gear(int etat) {
		return (etat >> 22 & 7) - 1;
	}

	public static boolean boosting(int etat) {
		return (etat >> 25 & 1) != 0;
	}

	public static boolean called(int etat) {
		return (etat >> 26 & 1) != 0;
	}

	/** 1.54.8 (R13) : elle s'enfuit. */
	public static boolean fleeing(int etat) {
		return (etat >> 27 & 1) != 0;
	}
}
