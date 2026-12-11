package fr.medievalships.core.monture;

import java.util.LinkedHashMap;
import java.util.Locale;
import java.util.Map;

/**
 * 1.50.0 (équipe F) : les réglages des montures, la section {@code "montures"} de {@code config/medievalships.json}
 * (dans {@code "server"}) : le mouvement (serveur), l'affichage, les sons et les particules (chaque client, de son propre
 * fichier, comme les caravanes). Toutes les vitesses sont réglables : un facteur global, un plafond, et des valeurs par
 * monture qui remplacent celles de sa fiche.
 *
 * <pre>
 * "montures": {"actives": true, "vitesseGlobale": 1.0, "vitesseMax": 12.0,
 *   "vitesses": {"loup_vapeur": {"course": 9.0, "virage": 6.0}},
 *   "modeConduite": "caravanes", "sauter": true, "acquisitionParObjet": true,
 *   "cameraDistance": 1.0, "cameraHauteur": 1.0, "sons": true, "volume": 1.0,
 *   "particules": true, "particulesParSeconde": 16,
 *   "distanceRendu": 128.0, "distanceAnimation": 64.0, "distanceDetails": 40.0, "distanceLod": 48.0,
 *   "ventForce": 1.0, "ventRotationMinutes": 20.0, "moteurAppoint": 2.0, "vapeurMontee": 6.0}
 * </pre>
 */
public final class MontureSettings {
	/** Les montures utilisables (false : ni invocation ni journal ; celles qui existent sont renvoyées). */
	public boolean actives = true;
	/** Le facteur de toutes les vitesses des fiches (0.25 à 2). */
	public double vitesseGlobale = 1.0;
	/** Le plafond des vitesses, en blocs par seconde (au plus 12, le plafond du contrat). */
	public double vitesseMax = MontureFiche.VITESSE_MAX;
	/**
	 * Les vitesses par monture, qui remplacent celles de la fiche : {@code {"<id>": {"pas": .., "course": .., "acceleration": ..,
	 * "virage": .., "recul": ..}}} (blocs par seconde, blocs par seconde², degrés par tick ; une clé absente : la fiche).
	 */
	public Map<String, Map<String, Double>> vitesses = new LinkedHashMap<>();
	/**
	 * Les touches de conduite : {@code "caravanes"} (comme {@code caravanes.gearMode}, par défaut), {@code "paliers"} (une
	 * pression sur Avancer monte d'un palier, Reculer descend) ou {@code "maintenir"} (la touche tenue).
	 */
	public String modeConduite = "caravanes";
	/** Les animaux agiles (quadrupèdes, bipèdes) font un petit saut avec la touche Sauter. */
	public boolean sauter = true;
	/** Le premier usage d'un objet d'invocation ajoute la monture au journal de son porteur. */
	public boolean acquisitionParObjet = true;
	/** Facteurs de la distance et de la hauteur de la caméra de pilotage données par les fiches (client). */
	public double cameraDistance = 1.0, cameraHauteur = 1.0;
	/** Les sons des montures (pas, cris, souffle, mécanique ; client) et leur volume (0 à 2). */
	public boolean sons = true;
	public double volume = 1.0;
	/** La vapeur et la fumée aux repères {@code smoke_*} (client), et leur nombre au plus par monture et par seconde. */
	public boolean particules = true;
	public int particulesParSeconde = 16;
	/** Distances (blocs, client) : dessinée, animée, détails animés (mécanismes, lanternes, tissus), modèle simplifié au-delà. */
	public double distanceRendu = 128.0, distanceAnimation = 64.0, distanceDetails = 40.0, distanceLod = 48.0;
	/** Le vent du chariot à voile : sa force (facteur, 0 à 2) et le temps (minutes) d'un grand tour de sa direction. */
	public double ventForce = 1.0, ventRotationMinutes = 20.0;
	/** La vitesse du moteur d'appoint à manivelle du chariot à voile, sans vent (blocs par seconde, 2 à 6 : jamais bloqué). */
	public double moteurAppoint = 2.0;
	/** Le temps (secondes) que met la chaudière d'un véhicule à vapeur pour monter en pression. */
	public double vapeurMontee = 6.0;

	public MontureSettings sanitize() {
		vitesseGlobale = clamp(vitesseGlobale, 0.25, 2.0, 1.0);
		vitesseMax = clamp(vitesseMax, 1.0, MontureFiche.VITESSE_MAX, MontureFiche.VITESSE_MAX);
		Map<String, Map<String, Double>> v = new LinkedHashMap<>();
		if (vitesses != null) {
			for (Map.Entry<String, Map<String, Double>> e : vitesses.entrySet()) {
				if (e.getKey() == null || e.getValue() == null) {
					continue;
				}
				Map<String, Double> m = new LinkedHashMap<>();
				for (Map.Entry<String, Double> x : e.getValue().entrySet()) {
					if (x.getKey() != null && x.getValue() != null && Double.isFinite(x.getValue()) && x.getValue() >= 0) {
						m.put(x.getKey().toLowerCase(Locale.ROOT), x.getValue());
					}
				}
				v.put(e.getKey().toLowerCase(Locale.ROOT), m);
			}
		}
		vitesses = v;
		String mode = modeConduite == null ? "" : modeConduite.trim().toLowerCase(Locale.ROOT);
		modeConduite = mode.equals("paliers") || mode.equals("maintenir") ? mode : "caravanes";
		cameraDistance = clamp(cameraDistance, 0.3, 3.0, 1.0);
		cameraHauteur = clamp(cameraHauteur, 0.0, 3.0, 1.0);
		volume = clamp(volume, 0.0, 2.0, 1.0);
		particulesParSeconde = Math.max(0, Math.min(80, particulesParSeconde));
		distanceRendu = clamp(distanceRendu, 16, 512, 128);
		distanceAnimation = clamp(distanceAnimation, 0, 512, 64);
		distanceDetails = clamp(distanceDetails, 0, 512, 40);
		distanceLod = clamp(distanceLod, 0, 512, 48);
		ventForce = clamp(ventForce, 0.0, 2.0, 1.0);
		ventRotationMinutes = clamp(ventRotationMinutes, 1.0, 240.0, 20.0);
		moteurAppoint = clamp(moteurAppoint, 2.0, 6.0, 2.0);
		vapeurMontee = clamp(vapeurMontee, 0.5, 60.0, 6.0);
		return this;
	}

	/**
	 * Les vitesses d'une fiche avec ces réglages (les valeurs par monture, le facteur global, le plafond), en blocs par
	 * seconde.
	 */
	public MontureFiche.Vitesse vitesse(MontureFiche f) {
		MontureFiche.Vitesse b = f.vitesse();
		Map<String, Double> o = vitesses == null ? null : vitesses.get(f.id());
		double max = Math.min(MontureFiche.VITESSE_MAX, Double.isFinite(vitesseMax) ? vitesseMax : MontureFiche.VITESSE_MAX);
		double g = Double.isFinite(vitesseGlobale) ? vitesseGlobale : 1.0;
		double course = Math.min(max, over(o, "course", b.course()) * g);
		double pas = Math.min(course, over(o, "pas", b.pas()) * g);
		double recul = Math.min(course, over(o, "recul", b.recul()) * g);
		double acc = Math.max(0.1, over(o, "acceleration", b.acceleration()));
		double virage = Math.max(0.2, Math.min(25, over(o, "virage", b.virage())));
		return new MontureFiche.Vitesse(Math.max(0.1, pas), Math.max(0.2, course), acc, virage, Math.max(0, recul));
	}

	private static double over(Map<String, Double> o, String k, double def) {
		Double d = o == null ? null : o.get(k);
		return d == null ? def : d;
	}

	private static double clamp(double v, double lo, double hi, double def) {
		return Double.isNaN(v) ? def : Math.max(lo, Math.min(hi, v));
	}
}
