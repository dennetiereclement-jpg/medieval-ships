package fr.medievalships.core.monture;

import java.util.Locale;

import fr.medievalships.core.caravan.CaravanPatina;

/**
 * 1.54.0 (équipe R) : ce que les roues et les patins d'un véhicule soulèvent, que des particules vanilla, émises par chaque
 * client ({@code MontureClientFx}) d'après le bloc sous chaque roue et chaque patin :
 *
 * <ul>
 * <li>la poussière sur un sol sec et meuble (la terre, un chemin, le sable, le sable rouge, le gravier), de la couleur du sol
 * (les mêmes sols et les mêmes couleurs que la poussière des caravanes, {@link CaravanPatina#dustColor}) ; pas sous la pluie ;</li>
 * <li>la neige soulevée (couche de neige, bloc de neige, neige poudreuse), davantage par les patins ;</li>
 * <li>des éclaboussures dans l'eau peu profonde (le gué : rien en eau profonde) ;</li>
 * <li>rien ailleurs : la pierre, le bois, l'herbe, la glace, la boue.</li>
 * </ul>
 * La densité suit la vitesse (rien au pas lent, pleine au-delà de {@link #V_PLEIN}) et reste plafonnée : pour chaque véhicule
 * par {@code montures.particulesParSeconde} (au plus {@link #PLAFOND}), pour tous les véhicules d'un client à chaque tick par
 * {@link #BUDGET_TICK}. Java pur : les choix et les plafonds se vérifient sans le jeu.
 */
public final class MontureSillage {
	/** Ce qu'un sol fait voler sous une roue ou un patin. */
	public enum Sol {
		RIEN, POUSSIERE, NEIGE, EAU
	}

	/** Le plafond d'un véhicule (particules par seconde), quel que soit le réglage. */
	public static final double PLAFOND = 24;
	/** Les particules de roues et de patins de tous les véhicules d'un client, au plus, à chaque tick. */
	public static final int BUDGET_TICK = 12;
	/** La vitesse (blocs par seconde) sous laquelle rien ne vole, et celle où le débit est plein. */
	public static final double V_MIN = 0.8, V_PLEIN = 7;
	/** La dette d'un véhicule au plus (particules) : pas de bouffée après un arrêt ou un tick sauté. */
	static final double DETTE_MAX = 3;

	private MontureSillage() {
	}

	/**
	 * Ce qu'un bloc fait voler sous une roue ou un patin.
	 *
	 * @param bloc    l'identifiant du bloc sous l'appui ({@code minecraft:sand}...)
	 * @param eau     l'appui est dans une eau peu profonde (le client l'a vu ; l'eau profonde : passer {@code false} et un
	 *                bloc d'eau, qui ne fait rien voler)
	 * @param mouille il pleut sur ce sol (la terre et le sable mouillés ne font pas de poussière)
	 */
	public static Sol sol(String bloc, boolean eau, boolean mouille) {
		if (eau) {
			return Sol.EAU;
		}
		String p = path(bloc);
		if (p.equals("snow") || p.equals("snow_block") || p.equals("powder_snow")) {
			return Sol.NEIGE;
		}
		return CaravanPatina.terrain(bloc, false, mouille).dusty() ? Sol.POUSSIERE : Sol.RIEN;
	}

	/** La couleur de la poussière d'un bloc (0xRRGGBB ; 0 : il n'en fait pas), celle des caravanes. */
	public static int couleur(String bloc) {
		return CaravanPatina.dustColor(bloc);
	}

	/**
	 * Le débit d'un appui (particules par seconde) à cette vitesse : nul au pas lent ({@link #V_MIN}), plein à
	 * {@link #V_PLEIN} ; le patin soulève plus de neige et moins de poussière qu'une roue.
	 *
	 * @param vitesse la vitesse du véhicule (blocs par seconde, signée)
	 */
	public static double debit(Sol sol, boolean patin, double vitesse) {
		if (sol == null || sol == Sol.RIEN || !Double.isFinite(vitesse)) {
			return 0;
		}
		double k = clamp((Math.abs(vitesse) - V_MIN) / (V_PLEIN - V_MIN), 0, 1);
		double base = switch (sol) {
			case POUSSIERE -> patin ? 3 : 5;
			case NEIGE -> patin ? 9 : 5;
			case EAU -> 6;
			default -> 0;
		};
		return base * k;
	}

	/** Le plafond d'un véhicule (particules par seconde) : le réglage, au plus {@link #PLAFOND}, réduit par la part donnée. */
	public static double plafond(double reglage, double part) {
		return reglage > 0 && part > 0 ? Math.min(PLAFOND, reglage) * Math.min(1, part) : 0;
	}

	/** La mémoire d'un véhicule d'un tick à l'autre (chaque client) : la dette de particules, l'appui suivant. */
	public static final class Etat {
		double dette;
		int tour;

		/** Oublie la dette (à l'arrêt, loin, en l'air). */
		public void reset() {
			dette = 0;
		}

		/** L'appui suivant à servir, parmi {@code n} (tour à tour). */
		public int suivant(int n) {
			if (n <= 0) {
				return 0;
			}
			tour = (tour + 1) % n;
			return tour;
		}
	}

	/**
	 * Combien de particules ce tick (1/20 s) : le débit de tous les appuis, plafonné ({@link #plafond}) ; les fractions passent
	 * au tick suivant, sans jamais faire plus de {@link #DETTE_MAX} d'avance.
	 *
	 * @param debit   la somme des débits des appuis (particules par seconde)
	 * @param plafond le plafond du véhicule (particules par seconde)
	 */
	public static int tick(Etat e, double debit, double plafond) {
		double d = Math.min(Math.max(0, Double.isFinite(debit) ? debit : 0), Math.max(0, Double.isFinite(plafond) ? plafond : 0));
		if (d <= 0) {
			e.dette = 0;
			return 0;
		}
		e.dette = Math.min(e.dette + d / 20.0, DETTE_MAX);
		int n = (int) Math.floor(e.dette);
		e.dette -= n;
		return n;
	}

	/** Le budget de tous les véhicules d'un client, remis à {@link #BUDGET_TICK} à chaque tick du monde. */
	public static final class Budget {
		long tick = Long.MIN_VALUE;
		int reste;

		/** Prend jusqu'à {@code voulu} particules du budget de ce tick ; rend ce qui est accordé. */
		public int prendre(long maintenant, int voulu) {
			if (maintenant != tick) {
				tick = maintenant;
				reste = BUDGET_TICK;
			}
			int n = Math.max(0, Math.min(voulu, reste));
			reste -= n;
			return n;
		}
	}

	private static String path(String bloc) {
		String p = bloc == null ? "" : bloc.toLowerCase(Locale.ROOT);
		int colon = p.indexOf(':');
		return colon >= 0 ? p.substring(colon + 1) : p;
	}

	private static double clamp(double v, double lo, double hi) {
		return Double.isNaN(v) ? lo : Math.max(lo, Math.min(hi, v));
	}
}
