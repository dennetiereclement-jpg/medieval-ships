package fr.medievalships.client.model;

import java.util.Locale;
import java.util.Set;

import fr.medievalships.core.monture.MontureFiche;

/**
 * 1.54.2 (équipe R) : la vie de la gueule des animaux à mâchoire (os {@code jaw}), principe « Zelda » : de petits gestes
 * lisibles, la mâchoire toujours entre 0 et 25° d'ouverture ({@link MontureRig#HEAD_MAX}, l'ouverture que
 * {@code MontureMachoireTest} vérifie sans jour à la charnière).
 * <ul>
 * <li>le loup et le smilodon halètent après une course (l'essoufflement, {@link MontureAllure.Pieds#effort()}) ou par forte
 * chaleur ({@link MontureRig.State#chaleur}) : la bouche entrouverte, un petit rythme ;</li>
 * <li>tous bâillent, rarement, à l'arrêt prolongé : la gueule grande ouverte, la tête relevée, les oreilles en arrière ;</li>
 * <li>le raptor claque des mâchoires, deux coups brefs, dans une frayeur ou un écart (une monture ne prend pas de coups :
 * l'explosion, le feu, la foudre en tiennent lieu) ;</li>
 * <li>le tricératops et la tortue mâchent plus lentement, en mangeant comme en broutant.</li>
 * </ul>
 * Rien de nouveau pour les animaux sans os {@code jaw} ni pour les véhicules ({@link #of} : null). Tout se calcule à l'image,
 * chez le client, du temps, du repos et de l'âge de la réaction : aucun état de plus, rien au serveur.
 */
public final class MontureGueule {
	/** Le halètement : l'ouverture moyenne et son rythme (degrés), sa fréquence (Hz). */
	public static final double HALETE = 6, HALETE_RYTHME = 2.5, HALETE_HZ = 2.4;
	/** L'essoufflement à partir duquel il halète, et celui où il halète tout à fait (0..1). */
	public static final double SOUFFLE_DEBUT = 0.15, SOUFFLE_PLEIN = 0.6;
	/** Par forte chaleur, il halète à cette part. */
	public static final double CHALEUR_PART = 0.8;
	/**
	 * Le bâillement : après tant de secondes immobile, une chance sur trois environ toutes les 37 secondes, 3,2 secondes
	 * pendant lesquelles la gueule s'ouvre de 22° au plus ; la tête se relève (degrés), les oreilles se couchent.
	 */
	public static final double BAILLE_APRES = 12, BAILLE_TOUS = 37, BAILLE_DUREE = 3.2, BAILLE_CHANCE = 0.35, BAILLE = 22, BAILLE_TETE = 10,
			BAILLE_OREILLES = 10;
	/** Le claquement : l'ouverture de chaque coup (degrés) ; tout est fini après {@link #CLAQUE_FIN} ticks. */
	public static final double CLAQUE = 20, CLAQUE_FIN = 9;
	/** Les animaux qui mâchent lentement, à cette part de la cadence des autres. */
	public static final double LENT = 0.4;
	/** Ceux qui claquent des mâchoires (le raptor seul : le coureur a la même allure d'oiseau, pas ce caractère). */
	static final Set<String> CLAQUENT = Set.of("raptor_mecanique");

	/** Halète-t-il, claque-t-il des mâchoires ; sa cadence de mastication (1 : celle de tous). */
	public final boolean halete, claque;
	public final double mastication;

	MontureGueule(boolean halete, boolean claque, double mastication) {
		this.halete = halete;
		this.claque = claque;
		this.mastication = mastication;
	}

	/** La gueule d'une fiche dont le modèle a un os {@code jaw} ({@code machoire}) ; null : un véhicule, ou pas de mâchoire. */
	public static MontureGueule of(MontureFiche f, boolean machoire) {
		if (!machoire || f.sorte().vehicule()) {
			return null;
		}
		MontureAllure.Style st = MontureAllure.style(f);
		boolean halete = st == MontureAllure.Style.CANIDE || st == MontureAllure.Style.FELIN;
		boolean lent = st == MontureAllure.Style.LOURD || st == MontureAllure.Style.TORTUE;
		return new MontureGueule(halete, CLAQUENT.contains(f.id().toLowerCase(Locale.ROOT)), lent ? LENT : 1);
	}

	/** La température d'un biome à partir de laquelle il fait chaud, et celle où il fait tout à fait chaud (le désert : 2). */
	public static final double CHAUD = 1.0, TORRIDE = 1.8;

	/**
	 * La chaleur (0..1) d'un lieu de cette température de biome : 0 dans la plaine (0,8) ou la jungle (0,95), 1 dans le désert,
	 * la savane, les badlands, le Nether (2).
	 */
	public static double chaleur(double temperature) {
		return Double.isFinite(temperature) ? clamp((temperature - CHAUD) / (TORRIDE - CHAUD), 0, 1) : 0;
	}

	/** L'envie de haleter (0..1) : après une course ({@code effort}, l'essoufflement) ou par forte chaleur (0..1). */
	public static double haletement(double effort, double chaleur) {
		double course = smooth((effort - SOUFFLE_DEBUT) / (SOUFFLE_PLEIN - SOUFFLE_DEBUT));
		return Math.max(course, CHALEUR_PART * clamp(chaleur, 0, 1));
	}

	/** L'ouverture (degrés, 0 à {@code HALETE + HALETE_RYTHME}) du halètement d'envie {@code h} au temps {@code t} (secondes). */
	public static double halete(double h, double t, double seed) {
		if (!(h > 0)) {
			return 0;
		}
		return Math.min(1, h) * (HALETE + HALETE_RYTHME * Math.sin(2 * Math.PI * HALETE_HZ * t + seed * 4));
	}

	/**
	 * Le bâillement (0..1) après {@code rest} secondes immobile : des créneaux de {@link #BAILLE_TOUS} secondes, propres à la
	 * monture ({@code seed}), dont un sur trois environ commence par un bâillement ; le premier ne commence qu'après
	 * {@link #BAILLE_APRES} secondes (jamais en cours de route). Lent à s'ouvrir, tenu, plus vif à se refermer.
	 */
	public static double baille(double rest, double seed) {
		if (!(rest > BAILLE_APRES) || !Double.isFinite(rest)) {
			return 0;
		}
		double phase = frac(seed * 0.618) * BAILLE_TOUS;
		double clock = rest - BAILLE_APRES + phase;
		long k = (long) Math.floor(clock / BAILLE_TOUS);
		double u = (clock - k * BAILLE_TOUS) / BAILLE_DUREE;
		if (k < 1 || u >= 1 || MontureRig.hash(k * 31 + 5, seed) >= BAILLE_CHANCE) {
			return 0;
		}
		return u < PLEIN_DEBUT ? smooth(u / PLEIN_DEBUT) : u < PLEIN_FIN ? 1 : smooth((1 - u) / (1 - PLEIN_FIN));
	}

	/** La part du bâillement où la gueule est grande ouverte (de 0,45 à 0,7 de sa durée). */
	public static final double PLEIN_DEBUT = 0.45, PLEIN_FIN = 0.7;

	/**
	 * 1.54.5 (R11) : le premier repos (secondes immobile, au moins {@code depuis}) où un bâillement de cette monture est grand
	 * ouvert ({@link #baille} vaut 1 pendant {@code (PLEIN_FIN - PLEIN_DEBUT) * BAILLE_DUREE} secondes) ; NaN : aucun avant
	 * une journée. Les captures en jeu de la gueule s'en servent pour la montrer ouverte.
	 */
	public static double pleinBaillement(double depuis, double seed) {
		double phase = frac(seed * 0.618) * BAILLE_TOUS;
		for (long k = 1; k < 100_000 / BAILLE_TOUS; k++) {
			double plein = BAILLE_APRES + k * BAILLE_TOUS - phase + PLEIN_DEBUT * BAILLE_DUREE;
			if (plein >= depuis && MontureRig.hash(k * 31 + 5, seed) < BAILLE_CHANCE) {
				return plein;
			}
		}
		return Double.NaN;
	}

	/**
	 * Le claquement (degrés) {@code age} ticks après le début d'une frayeur : deux coups, chacun ouvert en 3 ticks et refermé
	 * d'un coup sec en 1,5 tick ; 0 ensuite.
	 */
	public static double claque(double age) {
		return CLAQUE * (coup(age, 0, 3, 1.5) + 0.85 * coup(age, 5, 2.5, 1.5));
	}

	private static double coup(double x, double debut, double monte, double tombe) {
		double u = x - debut;
		if (!(u > 0) || u >= monte + tombe) {
			return 0;
		}
		return u < monte ? u / monte : 1 - (u - monte) / tombe;
	}

	static double smooth(double a) {
		a = clamp(a, 0, 1);
		return a * a * (3 - 2 * a);
	}

	private static double frac(double v) {
		return v - Math.floor(v);
	}

	private static double clamp(double v, double lo, double hi) {
		return Double.isNaN(v) ? lo : Math.max(lo, Math.min(hi, v));
	}
}
