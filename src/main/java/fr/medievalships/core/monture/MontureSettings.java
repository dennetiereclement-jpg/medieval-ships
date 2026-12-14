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
 *   "ventForce": 1.0, "ventRotationMinutes": 20.0, "moteurAppoint": 2.0, "vapeurMontee": 6.0,
 *   "sifflet": true, "siffletPortee": 64.0, "siffletRejoindre": true, "suivreRoutes": true,
 *   "eperons": 4, "eperonBoost": 0.35, "eperonSecondes": 2.5, "eperonRecharge": 6.0,
 *   "lien": true, "lienParBloc": 0.05, "lienParCaresse": 1.5, "lienParRepas": 4.0, "lienCoeurs": [25, 75, 160, 300, 500],
 *   "caresseSecondes": 6.0, "repasSecondes": 15.0, "peur": true, "peurPortee": 8.0, "destination": true,
 *   "suisMoi": true, "suisMoiPres": 4.0, "suisMoiLoin": 7.0, "suisMoiPerdu": 48.0,
 *   "pentes": true, "pentesRalentissement": 0.4, "gues": true, "guesVitesse": 0.6, "vieAuRepos": true, "hud": true,
 *   "fuite": true, "fuiteDistance": 12.0, "fuiteSecondes": 5.0, "fuiteCalmeSecondes": 3.0}
 * </pre>
 * Depuis 1.51.0 (équipe Z), la seconde moitié : le principe « Zelda » (docs/MONTURES.md) ; 1.54.8 (R13), la fuite.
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

	// ---- 1.51.0 (équipe Z) : le principe « Zelda » (docs/MONTURES.md, « Le principe Zelda »)
	/** Le sifflet des caravanes (touche « Appeler ma caravane ») appelle aussi la monture ; deux coups : « suis-moi ». */
	public boolean sifflet = true;
	/** La portée de l'appel par le sol (blocs, depuis le poitrail ; plus loin : elle apparaît près du joueur). */
	public double siffletPortee = 64.0;
	/** Trop loin, injoignable (bloquée en chemin) : elle apparaît près du joueur comme à l'invocation (false : un message). */
	public boolean siffletRejoindre = true;
	/** Avant tenu sans tourner, la monture suit les routes et chemins toute seule. */
	public boolean suivreRoutes = true;
	/** Les crans d'élan (éperons, surpression, accélérateur, rafale : 0 à 8 ; 0 coupe la fonction), leur pointe, sa durée, leur recharge. */
	public int eperons = 4;
	public double eperonBoost = 0.35, eperonSecondes = 2.5, eperonRecharge = 6.0;
	/** Le lien (animaux et bêtes d'attelage) : points par bloc fait ensemble, par caresse, par repas simple ; les seuils des cinq cœurs. */
	public boolean lien = true;
	public double lienParBloc = 0.05, lienParCaresse = 1.5, lienParRepas = 4.0;
	public double[] lienCoeurs = {25, 75, 160, 300, 500};
	/** Délais entre deux caresses et entre deux repas (secondes). */
	public double caresseSecondes = 6.0, repasSecondes = 15.0;
	/** La peur (animaux et bêtes d'attelage) : monstres proches, explosions, feu, foudre ; et sa portée (blocs). */
	public boolean peur = true;
	public double peurPortee = 8.0;
	/** La monture mène vers la destination de son maître (celle des caravanes, {@code /monture destination}). */
	public boolean destination = true;
	/** « Suis-moi » (deux coups de sifflet à pied) : s'arrête à {@code suisMoiPres}, repart au-delà de {@code suisMoiLoin}, abandonne au-delà de {@code suisMoiPerdu}. */
	public boolean suisMoi = true;
	public double suisMoiPres = 4.0, suisMoiLoin = 7.0, suisMoiPerdu = 48.0;
	/** Pentes (ralentit en montée marquée, retient en descente) et gués (plus lent dans un bloc d'eau). */
	public boolean pentes = true;
	public double pentesRalentissement = 0.4;
	public boolean gues = true;
	public double guesVitesse = 0.6;
	/** Client : la vie au repos (gestes, sons discrets), le HUD des montures (allure, élan, route, cœurs, boussole). */
	public boolean vieAuRepos = true;
	public boolean hud = true;
	/**
	 * 1.54.8 (R13) : un animal effrayé sans cavalier s'enfuit ({@link MontureFuite}) : au plus {@code fuiteDistance} blocs et
	 * {@code fuiteSecondes} secondes (une fiche peut donner les siennes), se calme {@code fuiteCalmeSecondes} secondes, puis
	 * revient vers son maître (false : il se cabre sur place, comme avant).
	 */
	public boolean fuite = true;
	public double fuiteDistance = MontureFuite.DISTANCE, fuiteSecondes = MontureFuite.SECONDES, fuiteCalmeSecondes = MontureFuite.CALME;

	/** Ce qu'il faut du sifflet et du « suis-moi » : la monture s'arrête à {@link #suisMoiPres}, etc. (ticks pour bloquée). */
	public fr.medievalships.core.caravan.CaravanFollow.Params suisMoiParams() {
		return new fr.medievalships.core.caravan.CaravanFollow.Params(suisMoiPres, suisMoiLoin, suisMoiPerdu, fr.medievalships.core.caravan.CaravanFollow.DEFAULT_BLOCKED_TICKS);
	}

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
		// 1.51.0 (équipe Z)
		siffletPortee = clamp(siffletPortee, 8.0, 256.0, 64.0);
		eperons = Math.max(0, Math.min(fr.medievalships.core.caravan.CaravanSpurs.MAX_SPURS, eperons));
		eperonBoost = clamp(eperonBoost, 0.0, 1.0, 0.35);
		eperonSecondes = clamp(eperonSecondes, 0.5, 10.0, 2.5);
		eperonRecharge = clamp(eperonRecharge, 1.0, 60.0, 6.0);
		lienParBloc = clamp(lienParBloc, 0.0, 1.0, 0.05);
		lienParCaresse = clamp(lienParCaresse, 0.0, 50.0, 1.5);
		lienParRepas = clamp(lienParRepas, 0.0, 100.0, 4.0);
		lienCoeurs = fr.medievalships.core.caravan.HorseBond.sanitize(lienCoeurs);
		caresseSecondes = clamp(caresseSecondes, 0.0, 600.0, 6.0);
		repasSecondes = clamp(repasSecondes, 0.0, 600.0, 15.0);
		peurPortee = clamp(peurPortee, 2.0, 32.0, 8.0);
		suisMoiPres = clamp(suisMoiPres, 2.0, 16.0, 4.0);
		suisMoiLoin = clamp(suisMoiLoin, suisMoiPres + 1, 32.0, Math.max(7.0, suisMoiPres + 1));
		suisMoiPerdu = clamp(suisMoiPerdu, Math.max(16.0, suisMoiLoin + 8), 128.0, 48.0);
		pentesRalentissement = clamp(pentesRalentissement, 0.0, fr.medievalships.core.caravan.CaravanSlope.MAX_SLOWDOWN, 0.4);
		guesVitesse = clamp(guesVitesse, 0.2, 1.0, 0.6);
		// 1.54.8 (R13)
		fuiteDistance = clamp(fuiteDistance, 0.0, 32.0, MontureFuite.DISTANCE);
		fuiteSecondes = clamp(fuiteSecondes, 0.5, 20.0, MontureFuite.SECONDES);
		fuiteCalmeSecondes = clamp(fuiteCalmeSecondes, 0.0, 30.0, MontureFuite.CALME);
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
