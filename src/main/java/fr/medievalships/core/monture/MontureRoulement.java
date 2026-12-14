package fr.medievalships.core.monture;

import java.util.List;
import java.util.Map;
import java.util.Random;

/**
 * 1.53.0 (équipe R) : les sons d'un véhicule calés sur son mouvement, que des événements vanilla (le pas du bloc sous les
 * roues compris), joués par chaque client ({@code MontureClientFx}) en plus de son profil ({@code vehicles/sounds/monture_*.json},
 * ses boucles de roues et de machine, d'où les couches au hasard qui faisaient la même chose sont retirées) :
 *
 * <ul>
 * <li>le roulement : le pas du bloc sous les roues arrière, deux fois par tour de roue (gauche, droite), plus fort avec la
 * vitesse ;</li>
 * <li>le glissement des patins (le traîneau) au chemin parcouru : la neige crisse, la glace siffle, ailleurs le pas du bloc ;</li>
 * <li>le halètement de vapeur : quatre coups par tour de la grande roue (deux au-delà de cinq par seconde), pour un véhicule à
 * vapeur ou à moteur et pour un véhicule qui a de la vapeur ({@code fumee}) ;</li>
 * <li>le claquement de la voile : d'autant plus souvent que le vent est fort et la voile mal gonflée ;</li>
 * <li>le grincement du bois quand un virage serré commence (et de temps en temps tant qu'il dure), et le choc d'une marche (le
 * châssis qui bascule d'un coup), suivi d'un grincement pour une caisse en bois.</li>
 * </ul>
 * Java pur : la cadence se vérifie sans le jeu, les événements contre les sons du jeu sous Gradle.
 */
public final class MontureRoulement {
	/** Le sol sous le véhicule. */
	public enum Sol {
		AUTRE, NEIGE, GLACE, AUCUN
	}

	/** Ce que fait entendre un son. */
	public enum Genre {
		ROULEMENT, GLISSE, VAPEUR, VOILE, GRINCEMENT, CHOC
	}

	/**
	 * Un son à jouer : son genre, l'événement (null : le pas du bloc sous ce point), sa place (blocs, repère du véhicule : x à
	 * gauche, y en haut, z devant), son volume et sa hauteur.
	 */
	public interface Sortie {
		void son(Genre genre, String son, double x, double y, double z, float volume, float hauteur);
	}

	public static final String NEIGE = "minecraft:block.snow.step", GLACE = "minecraft:item.brush.brushing.generic",
			VAPEUR = "minecraft:block.fire.extinguish", VOILE = "minecraft:entity.ender_dragon.flap", CHOC_BOIS = "minecraft:block.wood.fall",
			CHOC_METAL = "minecraft:block.metal.fall";
	public static final List<String> GRINCEMENTS = List.of("minecraft:block.wooden_door.open", "minecraft:block.fence_gate.open",
			"minecraft:block.wooden_trapdoor.open");

	/** Les coups par seconde au plus, pour chaque genre au chemin parcouru. */
	public static final double CADENCE_MAX = 7;
	/** Le virage serré (degrés par tick) : un grincement quand il commence ; il cesse sous {@link #VIRAGE_FIN}. */
	public static final double VIRAGE = 2.2, VIRAGE_FIN = 1.4;
	/** Le choc d'une marche : le châssis qui bascule d'au moins tant en un tick (degrés, tangage et roulis). */
	public static final double CHOC = 3.0;

	private MontureRoulement() {
	}

	/** Ce qu'un véhicule fait entendre, lu une fois sur sa fiche et son modèle. */
	public record Forme(boolean roues, boolean patins, boolean vapeur, boolean voile, boolean bois, boolean lourd, double rayon, double cote,
			double arriere, double[] cheminee, double mat) {
	}

	/** La forme d'une fiche de véhicule (null : un animal). */
	public static Forme of(MontureFiche f, MontureModelInfo info) {
		if (f == null || !f.sorte().vehicule()) {
			return null;
		}
		double r = 0;
		for (Map.Entry<String, Double> w : info.wheelRadii().entrySet()) {
			r = Math.max(r, w.getValue());
		}
		boolean patins = f.allure() == MontureFiche.Allure.PATINS;
		boolean roues = !patins && (r > 0 || info.hasPrefix("wheel_"));
		if (!(r > 0.05)) {
			r = 0.4;
		}
		MontureFiche.Propulsion p = f.propulsion();
		boolean moteur = f.sorte() == MontureFiche.Sorte.AUTONOME && (p == MontureFiche.Propulsion.VAPEUR || p == MontureFiche.Propulsion.MOTEUR);
		boolean vapeur = moteur || (f.fumee() != null && f.fumee().startsWith("vap"));
		double[] b = info.bodyBounds(); // 1.54.0 : le corps, sans les brancards ni le timon
		double cote = Math.max(0.2, Math.min(1.6, f.largeur() / 2 - 0.2));
		double arriere = b[5] > b[2] ? b[2] + 0.25 * (b[5] - b[2]) : -0.5;
		double[] cheminee = info.smokes().isEmpty() ? new double[] {0, Math.max(1, f.hauteur() * 0.8), 0} : info.smokes().get(0).clone();
		double mat = Math.max(1.5, (b[4] > b[1] ? b[4] : f.hauteur()) * 0.7);
		// lourd : les chariots, la locomobile (un roulement plus grave) ; la moto et le traîneau, légers
		boolean lourd = !patins && (!moteur || p == MontureFiche.Propulsion.VAPEUR);
		return new Forme(roues, patins, vapeur, p == MontureFiche.Propulsion.VENT, !moteur, lourd, r, cote, arriere, cheminee, mat);
	}

	/** La mémoire d'un véhicule d'un tick à l'autre (chaque client). */
	public static final class Etat {
		double last = Double.NaN, roule, glisse, vapeur, pitch = Double.NaN, roll = Double.NaN;
		boolean gauche, virage;
		int grince, apres = -1, repos;

		/** Oublie le mouvement (le véhicule n'est plus entendu : loin de la caméra). */
		public void reset() {
			last = Double.NaN;
			pitch = Double.NaN;
			roll = Double.NaN;
			virage = false;
			apres = -1;
		}
	}

	/**
	 * Un tick du client.
	 *
	 * @param chemin  la distance parcourue depuis l'apparition (blocs, signée)
	 * @param speed   la vitesse (blocs par tick, signée) et {@code ratio} sa part de la vitesse de pointe (0..1)
	 * @param turn    le virage (degrés par tick, positif à droite)
	 * @param engine  la mécanique (0..1)
	 * @param pitch   le tangage et le roulis du châssis posé sur le sol (degrés ; NaN : pas dessiné)
	 * @param sol     le sol sous le véhicule
	 * @param vent    la force du vent (0..1) et {@code voile} le remplissage de la voile (0..1)
	 */
	public static void tick(Etat e, Forme fo, double chemin, double speed, double ratio, double turn, double engine, double pitch, double roll, Sol sol,
			double vent, double voile, Random rnd, Sortie out) {
		double d = Double.isNaN(e.last) ? 0 : Math.abs(chemin - e.last);
		e.last = chemin;
		if (d > 4) {
			d = 0; // un saut (téléporté) : rien
		}
		double ratioC = Math.max(0, Math.min(1, ratio));
		double perSec = d * 20;
		// le roulement : deux coups par tour de roue, sur le bloc sous chaque roue arrière tour à tour
		if (fo.roues() && sol != Sol.AUCUN && d > 0) {
			double turns = d / (2 * Math.PI * fo.rayon());
			double per = Math.min(2, CADENCE_MAX / Math.max(1e-6, turns * 20));
			e.roule += turns * per;
			while (e.roule >= 1) {
				e.roule -= 1;
				e.gauche = !e.gauche;
				float vol = (float) ((0.1 + 0.18 * ratioC) * (fo.lourd() ? 1.15 : 1.0));
				float hau = (float) ((fo.lourd() ? 0.85 : 1.0) + 0.06 * (rnd.nextDouble() - 0.5) * 2);
				out.son(Genre.ROULEMENT, sol == Sol.NEIGE ? NEIGE : null, e.gauche ? fo.cote() : -fo.cote(), 0, fo.arriere(), vol, hau);
			}
		}
		// les patins : la neige, la glace, ailleurs le pas du bloc
		if (fo.patins() && sol != Sol.AUCUN && d > 0) {
			double pas = sol == Sol.NEIGE ? 0.8 : sol == Sol.GLACE ? 1.2 : 0.6;
			pas = Math.max(pas, perSec / CADENCE_MAX);
			e.glisse += d / pas;
			while (e.glisse >= 1) {
				e.glisse -= 1;
				e.gauche = !e.gauche;
				double x = (e.gauche ? 1 : -1) * fo.cote() * 0.8;
				if (sol == Sol.NEIGE) {
					out.son(Genre.GLISSE, NEIGE, x, 0, 0, (float) (0.16 + 0.2 * ratioC), (float) (0.8 + 0.15 * ratioC + 0.05 * rnd.nextDouble()));
				} else if (sol == Sol.GLACE) {
					out.son(Genre.GLISSE, GLACE, x, 0, 0, (float) (0.1 + 0.12 * ratioC), (float) (1.45 + 0.1 * rnd.nextDouble()));
				} else {
					out.son(Genre.GLISSE, null, x, 0, 0, (float) (0.12 + 0.12 * ratioC), (float) (1.1 + 0.1 * rnd.nextDouble()));
				}
			}
		}
		// le halètement : quatre coups par tour de la grande roue (deux s'ils dépassent cinq par seconde)
		if (fo.vapeur() && d > 0 && Math.abs(speed) > 0.004) {
			double turns = d / (2 * Math.PI * fo.rayon());
			double per = turns * 20 * 4 > 5 ? 2 : 4;
			per = Math.min(per, CADENCE_MAX / Math.max(1e-6, turns * 20));
			e.vapeur += turns * per;
			while (e.vapeur >= 1) {
				e.vapeur -= 1;
				double[] c = fo.cheminee();
				float vol = (float) (0.1 + 0.16 * Math.max(ratioC, Math.max(0, Math.min(1, engine))));
				out.son(Genre.VAPEUR, VAPEUR, c[0], c[1], c[2], vol, (float) (1.45 + 0.25 * ratioC + 0.05 * rnd.nextDouble()));
			}
		}
		// la voile claque : d'autant plus que le vent est fort et la voile mal gonflée
		if (fo.voile()) {
			double v = Math.max(0, Math.min(1, vent)), g = Math.max(0, Math.min(1, voile));
			double lambda = v < 0.08 ? 0 : v * (0.2 + 1.1 * (1 - g)); // claquements par seconde
			if (rnd.nextDouble() < lambda / 20) {
				out.son(Genre.VOILE, VOILE, 0, fo.mat(), 0, (float) (0.1 + 0.22 * v), (float) (1.4 - 0.3 * v + 0.1 * rnd.nextDouble()));
			}
		}
		// le bois grince : un virage serré qui commence, puis de temps en temps tant qu'il dure
		boolean moving = Math.abs(speed) > 0.02;
		double t = Math.abs(turn);
		boolean serre = moving && (e.virage ? t > VIRAGE_FIN : t >= VIRAGE);
		if (fo.bois() && serre) {
			if (!e.virage || --e.grince <= 0) {
				grince(fo, rnd, out, (float) (0.12 + 0.1 * Math.min(1, t / 6)));
				e.grince = 50 + rnd.nextInt(60);
			}
		}
		e.virage = serre;
		// une marche : le châssis bascule d'un coup (un choc, puis le bois grince)
		if (e.repos > 0) {
			e.repos--;
		}
		if (Double.isFinite(pitch) && Double.isFinite(roll)) {
			if (Double.isFinite(e.pitch)) {
				double j = Math.abs(pitch - e.pitch) + Math.abs(roll - e.roll);
				if (j >= CHOC && e.repos == 0) {
					out.son(Genre.CHOC, fo.bois() ? CHOC_BOIS : CHOC_METAL, 0, 0.3, 0, (float) Math.min(0.5, 0.15 + 0.03 * j), (float) (0.75 + 0.1 * rnd.nextDouble()));
					e.repos = 8;
					if (fo.bois()) {
						e.apres = 3;
					}
				}
			}
			e.pitch = pitch;
			e.roll = roll;
		} else {
			e.pitch = Double.NaN;
			e.roll = Double.NaN;
		}
		if (e.apres >= 0 && e.apres-- == 0) {
			grince(fo, rnd, out, 0.16f);
		}
	}

	private static void grince(Forme fo, Random rnd, Sortie out, float vol) {
		String s = GRINCEMENTS.get(rnd.nextInt(GRINCEMENTS.size()));
		out.son(Genre.GRINCEMENT, s, (rnd.nextBoolean() ? 1 : -1) * fo.cote() * 0.6, 0.6, 0, vol, (float) (0.55 + 0.12 * rnd.nextDouble()));
	}

	/** Tous les événements nommés (les essais : vanilla, et présents dans le jeu). */
	public static List<String> allSounds() {
		List<String> out = new java.util.ArrayList<>(List.of(NEIGE, GLACE, VAPEUR, VOILE, CHOC_BOIS, CHOC_METAL));
		out.addAll(GRINCEMENTS);
		return out;
	}
}
