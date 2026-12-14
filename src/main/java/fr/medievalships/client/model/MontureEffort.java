package fr.medievalships.client.model;

import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;

/**
 * 1.54.0 (équipe R) : l'effort d'un animal attelé, le principe « Zelda » : au démarrage, en montée et derrière un véhicule
 * lourd, l'animal tire (il se penche en avant, baisse la tête, s'accroupit et raccourcit sa foulée en appuyant), puis se
 * redresse à vitesse établie ; au freinage il se cabre un peu en arrière et en descente il retient (le corps en arrière, les
 * postérieurs sous lui, la tête haute, des pas plus courts).
 *
 * <p>Deux nombres de 0 à 1, {@link #pull()} (il tire) et {@link #hold()} (il retient), tenus par le client d'un tick à
 * l'autre (l'entité, {@code MontureEntity}) : la phase des allures de l'animal avance avec la même foulée raccourcie
 * ({@link #strideScale}) que celle que la pose lit, ses pieds posés ne glissent pas. La pose ({@link MontureRig}) en tire le
 * corps penché, l'accroupi, la tête et les oreilles, toujours dans les bornes du contrat et sous la butée de la tête
 * ({@code MontureRig.Butee}). Java pur, rien au serveur.
 */
public final class MontureEffort {
	/** Les constantes de temps (s) : l'effort monte vite et retombe lentement (il se redresse), la retenue de même. */
	static final double PULL_UP = 0.2, PULL_DOWN = 0.8, HOLD_UP = 0.15, HOLD_DOWN = 0.5;
	/** La pente (montée par bloc parcouru) où l'effort ou la retenue commence, et celle où elle est entière. */
	static final double GRADE_FROM = 0.06, GRADE_FULL = 0.4;
	/** La part de l'accélération de la fiche du véhicule où l'effort du démarrage (ou la retenue du freinage) est entier. */
	static final double ACCEL_FULL = 0.5;
	/** Ce qu'il reste d'effort à vitesse établie derrière le véhicule le plus lourd. */
	static final double CRUISE = 0.15;
	/** Ce que la foulée perd en plein effort et en pleine retenue (parts de la foulée), et la plus courte. */
	public static final double STRIDE_PULL = 0.2, STRIDE_HOLD = 0.12, STRIDE_MIN = 0.7;
	/** Le volume du corps du véhicule par bête (rapporté à celui d'une bête) d'où il pèse, et ce qu'il lui faut de plus pour peser tout. */
	static final double MASS_FROM = 0.3, MASS_SPAN = 3.0;

	private double pull, hold, lastPull, lastHold;
	private final double[] want = new double[2];

	/** Oublie tout (un véhicule réapparu, loin). */
	public void reset() {
		pull = hold = lastPull = lastHold = 0;
	}

	/**
	 * Un tick du client.
	 *
	 * @param dt       le temps écoulé (s)
	 * @param speed    la vitesse du véhicule (blocs par tick, signée)
	 * @param ratio    celle de l'animal rapportée à sa propre course (0..1)
	 * @param accel    la variation de vitesse par tick (blocs/tick², lissée ; positive en accélérant)
	 * @param accelMax l'accélération de la fiche du véhicule (blocs/tick²)
	 * @param grade    la pente sous le véhicule (montée par bloc parcouru, positive en montée)
	 * @param charge   le poids du véhicule pour son attelage (0..1, {@link #charge})
	 */
	public void tick(double dt, double speed, double ratio, double accel, double accelMax, double grade, double charge) {
		lastPull = pull;
		lastHold = hold;
		if (!(dt > 0)) {
			return;
		}
		target(speed, ratio, accel, accelMax, grade, charge, want);
		pull = approach(pull, want[0], dt, PULL_UP, PULL_DOWN);
		hold = approach(hold, want[1], dt, HOLD_UP, HOLD_DOWN);
	}

	private static double approach(double x, double t, double dt, double up, double down) {
		return x + (t - x) * (1 - Math.exp(-dt / (t > x ? up : down)));
	}

	/** Il tire (0..1), au dernier tick. */
	public double pull() {
		return pull;
	}

	/** Il retient (0..1), au dernier tick. */
	public double hold() {
		return hold;
	}

	/** Il tire, entre les deux derniers ticks ({@code delta} : 0..1, la fraction du tick que le rendu dessine). */
	public double pull(double delta) {
		return lastPull + (pull - lastPull) * clamp(delta, 0, 1);
	}

	/** Il retient, entre les deux derniers ticks. */
	public double hold(double delta) {
		return lastHold + (hold - lastHold) * clamp(delta, 0, 1);
	}

	/** Ce qu'il reste de la foulée (STRIDE_MIN..1) : la phase et la pose la lisent toutes deux, au tick. */
	public double strideScale() {
		return strideScale(pull, hold);
	}

	/** La foulée raccourcie par l'effort et la retenue (STRIDE_MIN..1). */
	public static double strideScale(double pull, double hold) {
		return clamp(1 - STRIDE_PULL * clamp(pull, 0, 1) - STRIDE_HOLD * clamp(hold, 0, 1), STRIDE_MIN, 1);
	}

	/**
	 * Ce vers quoi vont l'effort et la retenue ({@code out} : {tire, retient}, 0..1) : le démarrage (l'accélération, moins à
	 * pleine vitesse) ou la montée, plus fort derrière un véhicule lourd, un peu d'effort qui reste à vitesse établie derrière
	 * un lourd ; le freinage ou la descente pour la retenue. En reculant : rien (le véhicule pousse l'attelage).
	 */
	public static void target(double speed, double ratio, double accel, double accelMax, double grade, double charge, double[] out) {
		out[0] = 0;
		out[1] = 0;
		if (speed < -0.003 || !Double.isFinite(speed)) {
			return;
		}
		double r = clamp(ratio, 0, 1), c = clamp(charge, 0, 1);
		double full = ACCEL_FULL * Math.max(1e-4, Double.isFinite(accelMax) ? accelMax : 0);
		double a = Double.isFinite(accel) ? accel : 0, g = Double.isFinite(grade) ? grade : 0;
		// en mouvement (la montée, la descente, le freinage, l'effort qui reste ne comptent qu'en avançant)
		double go = clamp((r - 0.01) / 0.08, 0, 1);
		double start = clamp(a / full, 0, 1) * (1 - 0.5 * r);
		double climb = clamp((g - GRADE_FROM) / (GRADE_FULL - GRADE_FROM), 0, 1) * go;
		double brake = clamp(-a / full, 0, 1) * go;
		double descent = clamp((-g - GRADE_FROM) / (GRADE_FULL - GRADE_FROM), 0, 1) * go;
		out[0] = clamp((0.45 + 0.55 * c) * Math.max(start, climb) + CRUISE * c * go, 0, 1);
		out[1] = clamp(Math.max((0.5 + 0.5 * c) * brake, (0.4 + 0.6 * c) * descent), 0, 1);
	}

	/**
	 * Le poids d'un véhicule pour son attelage (0 : rien ; 1 : très lourd), lu une fois sur les fiches et les modèles : ce que
	 * le véhicule ralentit ses animaux (son accélération et sa course rapportées aux leurs) et sa taille pour chacun d'eux (le
	 * volume de son corps rapporté au leur ; 1.54.0 : sans les brancards ni le timon, qui ne pèsent rien). La charrette est
	 * légère, le fourgon et le chariot bâché sont lourds.
	 *
	 * @param vi l'encombrement du modèle du véhicule (null : inconnu) et {@code ai} celui de l'animal
	 */
	public static double charge(MontureFiche vehicle, MontureModelInfo vi, MontureFiche animal, MontureModelInfo ai) {
		if (vehicle == null || animal == null) {
			return 0.5;
		}
		double accR = animal.vitesse().acceleration() > 0 ? vehicle.vitesse().acceleration() / animal.vitesse().acceleration() : 1;
		double runR = animal.vitesse().course() > 0 ? vehicle.vitesse().course() / animal.vitesse().course() : 1;
		double slow = clamp((1 - clamp(accR, 0, 1.5) * clamp(runR, 0, 1.5)) / 0.5, 0, 1);
		double mass = 0.5;
		double vv = vi == null ? 0 : volume(vi.bodyBounds()), va = ai == null ? 0 : volume(ai.bodyBounds()); // sans brancards ni timon
		if (vv > 0 && va > 0) {
			mass = clamp((vv / va / Math.max(1, vehicle.animaux()) - MASS_FROM) / MASS_SPAN, 0, 1);
		}
		return clamp(0.5 * slow + 0.5 * mass, 0, 1);
	}

	private static double volume(double[] b) {
		return b == null || b.length < 6 ? 0 : Math.max(0, b[3] - b[0]) * Math.max(0, b[4] - b[1]) * Math.max(0, b[5] - b[2]);
	}

	private static double clamp(double v, double lo, double hi) {
		return Double.isNaN(v) ? lo : Math.max(lo, Math.min(hi, v));
	}
}
