package fr.medievalships.core.monture;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * 1.50.0 (équipe F) : la fiche d'une monture, {@code data/medievalships/montures/<id>.json} (le contrat commun du lot,
 * {@code docs/MONTURES.md}) : ce qu'elle est (animal, véhicule attelé, véhicule autonome), son modèle, sa taille, son allure,
 * ses vitesses (blocs par seconde, plafonnées à {@link #VITESSE_MAX}), ses places, sa caméra, ses sons, son attelage, sa
 * propulsion (1.54.10 : et sa voile, carrée ou aurique), son terrain (le traîneau) et sa fumée.
 *
 * <p>Java pur (sans Minecraft) : le serveur et le client la lisent de la même façon, les tests aussi. Une valeur absente
 * prend sa valeur par défaut, une valeur hors bornes est ramenée dans ses bornes ; chaque correction est notée dans
 * {@link #remarques()} (journal du serveur, test du contrat). Seuls un JSON illisible ou une {@code sorte} inconnue
 * refusent la fiche ({@link IllegalArgumentException}, message en français).
 */
public final class MontureFiche {
	/** Le plafond absolu des vitesses (blocs par seconde), quelle que soit la fiche ou le réglage. */
	public static final double VITESSE_MAX = 12.0;
	/** Le nombre de places au plus (conducteur compris) et d'animaux attelés au plus. */
	public static final int PLACES_MAX = 5, ATTELAGE_MAX = 4;

	public enum Sorte {
		ANIMAL, ATTELE, AUTONOME;

		public String id() {
			return name().toLowerCase(Locale.ROOT);
		}

		public boolean vehicule() {
			return this != ANIMAL;
		}
	}

	public enum Allure {
		QUADRUPEDE, BIPEDE, LOURD, RAMPANT, ROUES, PATINS;

		public String id() {
			return name().toLowerCase(Locale.ROOT);
		}

		/** Une allure d'animal (pattes) ? */
		public boolean animal() {
			return this != ROUES && this != PATINS;
		}

		/** Peut faire un petit saut (les animaux agiles : quadrupèdes et bipèdes) ? */
		public boolean agile() {
			return this == QUADRUPEDE || this == BIPEDE;
		}
	}

	public enum Propulsion {
		AUCUNE, VAPEUR, MOTEUR, VENT;

		public String id() {
			return name().toLowerCase(Locale.ROOT);
		}
	}

	/**
	 * 1.54.10 (R16) : la voile d'un véhicule poussé par le vent. {@code AURIQUE} (par défaut, la loi d'avant) : une bôme dans
	 * l'axe, sortie vent arrière, rentrée vent debout ; {@code CARREE} : une vergue en travers, face au vent arrière, brassée
	 * de 32° au plus.
	 */
	public enum Voile {
		AURIQUE, CARREE;

		public String id() {
			return name().toLowerCase(Locale.ROOT);
		}
	}

	/** Les vitesses (blocs par seconde ; accélération en blocs par seconde² ; virage en degrés par tick). */
	public record Vitesse(double pas, double course, double acceleration, double virage, double recul) {
	}

	/** La caméra de pilotage : distance (blocs, à l'horizontale) et hauteur au-dessus du point visé. */
	public record Camera(double distance, double hauteur) {
	}

	/** L'attelage d'un véhicule attelé : l'animal (id d'une fiche animal), combien, et où chacun se tient (blocs, repère Blockbench). */
	public record Attelage(String animal, int nombre, List<double[]> positions) {
	}

	/** Le terrain du traîneau : le facteur de vitesse sur la neige, sur la glace, ailleurs. */
	public record Terrain(double neige, double glace, double ailleurs) {
		public static final Terrain TRAINEAU = new Terrain(1.0, 1.0, 0.4);
	}

	/**
	 * 1.54.8 (R13) : la fuite d'un animal effrayé sans cavalier, si sa fiche la donne : la distance au plus (blocs) et la durée au
	 * plus (secondes) ; absente, celles des réglages ({@code fuiteDistance}, {@code fuiteSecondes}).
	 */
	public record Fuite(double distance, double secondes) {
	}

	private final String id;
	private final Sorte sorte;
	private final String modele;
	private final double largeur, hauteur;
	private final double echelle;
	private final Allure allure;
	private final Vitesse vitesse;
	private final double pasHauteur;
	private final int places;
	private final Camera camera;
	private final Map<String, String> sons;
	private final Attelage attelage;
	private final Propulsion propulsion;
	private final Voile voile;
	private final Terrain terrain;
	private final String fumee;
	private final Fuite fuite;
	private final List<String> remarques;
	private final String json;

	private MontureFiche(String id, Sorte sorte, String modele, double largeur, double hauteur, double echelle, Allure allure, Vitesse vitesse,
			double pasHauteur, int places, Camera camera, Map<String, String> sons, Attelage attelage, Propulsion propulsion, Voile voile,
			Terrain terrain, String fumee, Fuite fuite, List<String> remarques, String json) {
		this.id = id;
		this.sorte = sorte;
		this.modele = modele;
		this.largeur = largeur;
		this.hauteur = hauteur;
		this.echelle = echelle;
		this.allure = allure;
		this.vitesse = vitesse;
		this.pasHauteur = pasHauteur;
		this.places = places;
		this.camera = camera;
		this.sons = sons;
		this.attelage = attelage;
		this.propulsion = propulsion;
		this.voile = voile;
		this.terrain = terrain;
		this.fumee = fumee;
		this.fuite = fuite;
		this.remarques = remarques;
		this.json = json;
	}

	// ------------------------------------------------------------------ lecture

	/** Lit une fiche de son texte JSON ; {@code idFichier} : le nom du fichier sans {@code .json} (l'id qui compte). */
	public static MontureFiche parse(String idFichier, String texte) {
		JsonElement e;
		try {
			e = JsonParser.parseString(texte);
		} catch (RuntimeException ex) {
			throw new IllegalArgumentException("fiche " + idFichier + " : JSON illisible (" + ex.getMessage() + ")");
		}
		if (e == null || !e.isJsonObject()) {
			throw new IllegalArgumentException("fiche " + idFichier + " : un objet JSON est attendu");
		}
		return parse(idFichier, e.getAsJsonObject());
	}

	/** Lit une fiche de son objet JSON. */
	public static MontureFiche parse(String idFichier, JsonObject o) {
		List<String> rq = new ArrayList<>();
		String id = idFichier == null || idFichier.isBlank() ? str(o, "id", "") : idFichier;
		id = id.trim().toLowerCase(Locale.ROOT);
		if (id.isEmpty() || !id.matches("[a-z0-9_.-]+")) {
			throw new IllegalArgumentException("fiche « " + id + " » : id invalide (minuscules, chiffres, _ . -)");
		}
		String declared = str(o, "id", id);
		if (!declared.equals(id)) {
			rq.add("l'id « " + declared + " » diffère du nom du fichier : « " + id + " » est utilisé");
		}
		String sorteStr = str(o, "sorte", "");
		Sorte sorte = switch (sorteStr.toLowerCase(Locale.ROOT)) {
			case "animal" -> Sorte.ANIMAL;
			case "attele", "attelé" -> Sorte.ATTELE;
			case "autonome" -> Sorte.AUTONOME;
			default -> throw new IllegalArgumentException("fiche " + id + " : sorte « " + sorteStr + " » inconnue (animal, attele, autonome)");
		};
		String modele = str(o, "modele", "medievalships:montures/" + id);
		if (!modele.contains(":")) {
			modele = "medievalships:" + modele;
		}
		double largeur = 1.2, hauteur = 1.5;
		if (o.has("taille") && o.get("taille").isJsonArray() && o.getAsJsonArray("taille").size() >= 2) {
			JsonArray t = o.getAsJsonArray("taille");
			largeur = clamp(rq, "taille[0]", num(t.get(0), 1.2), 0.3, 8.0);
			hauteur = clamp(rq, "taille[1]", num(t.get(1), 1.5), 0.3, 8.0);
		} else {
			rq.add("taille absente : [1.2, 1.5]");
		}
		double echelle = clamp(rq, "echelle", dbl(o, "echelle", 1.0), 0.1, 5.0);
		Allure defAllure = sorte == Sorte.ANIMAL ? Allure.QUADRUPEDE : Allure.ROUES;
		String allureStr = str(o, "allure", defAllure.id());
		Allure allure = defAllure;
		for (Allure a : Allure.values()) {
			if (a.id().equals(allureStr.toLowerCase(Locale.ROOT))) {
				allure = a;
			}
		}
		if (allure.animal() != (sorte == Sorte.ANIMAL)) {
			rq.add("allure « " + allureStr + " » impossible pour la sorte " + sorte.id() + " : « " + defAllure.id() + " »");
			allure = defAllure;
		} else if (!allure.id().equals(allureStr.toLowerCase(Locale.ROOT))) {
			rq.add("allure « " + allureStr + " » inconnue : « " + allure.id() + " »");
		}
		JsonObject v = obj(o, "vitesse");
		if (v == null) {
			rq.add("vitesse absente : valeurs par défaut");
			v = new JsonObject();
		}
		double course = clamp(rq, "vitesse.course", dbl(v, "course", 8.0), 0.5, VITESSE_MAX);
		double pas = clamp(rq, "vitesse.pas", dbl(v, "pas", Math.min(4.0, course)), 0.2, course);
		double acc = clamp(rq, "vitesse.acceleration", dbl(v, "acceleration", 3.0), 0.2, 30.0);
		double virage = clamp(rq, "vitesse.virage", dbl(v, "virage", 6.0), 0.5, 20.0);
		double recul = clamp(rq, "vitesse.recul", dbl(v, "recul", Math.min(2.0, pas)), 0.0, Math.max(0.0, Math.min(course, 6.0)));
		Vitesse vitesse = new Vitesse(pas, course, acc, virage, recul);
		double pasHauteur = clamp(rq, "pas_hauteur", dbl(o, "pas_hauteur", 1.0), 0.3, 1.6);
		int places = (int) Math.round(clamp(rq, "places", dbl(o, "places", 1), 1, PLACES_MAX));
		JsonObject c = obj(o, "camera");
		Camera camera = new Camera(clamp(rq, "camera.distance", c == null ? 6.0 : dbl(c, "distance", 6.0), 2.0, 40.0),
				clamp(rq, "camera.hauteur", c == null ? 2.2 : dbl(c, "hauteur", 2.2), 0.0, 20.0));
		Map<String, String> sons = new LinkedHashMap<>();
		JsonObject s = obj(o, "sons");
		if (s != null) {
			for (Map.Entry<String, JsonElement> en : s.entrySet()) {
				if (en.getValue().isJsonPrimitive()) {
					String val = en.getValue().getAsString().trim();
					if (!val.isEmpty()) {
						sons.put(en.getKey().toLowerCase(Locale.ROOT), val.contains(":") ? val : "minecraft:" + val);
					}
				}
			}
		}
		Attelage attelage = null;
		JsonObject at = obj(o, "attelage");
		if (sorte == Sorte.ATTELE) {
			if (at == null) {
				rq.add("attelage absent pour un véhicule attelé : aucun animal dessiné");
			} else {
				String animal = str(at, "animal", "").toLowerCase(Locale.ROOT);
				int nombre = (int) Math.round(clamp(rq, "attelage.nombre", dbl(at, "nombre", 1), 1, ATTELAGE_MAX));
				List<double[]> pos = new ArrayList<>();
				if (at.has("positions") && at.get("positions").isJsonArray()) {
					for (JsonElement pe : at.getAsJsonArray("positions")) {
						if (pe.isJsonArray() && pe.getAsJsonArray().size() >= 3) {
							JsonArray pa = pe.getAsJsonArray();
							pos.add(new double[] {num(pa.get(0), 0), num(pa.get(1), 0), num(pa.get(2), 0)});
						}
					}
				}
				if (pos.size() != nombre) {
					rq.add("attelage : " + pos.size() + " position(s) pour " + nombre + " animal(aux) : les repères hitch_* du modèle complètent");
				}
				if (animal.isEmpty()) {
					rq.add("attelage.animal absent");
				}
				attelage = new Attelage(animal, nombre, Collections.unmodifiableList(pos));
			}
		} else if (at != null) {
			rq.add("attelage ignoré (sorte " + sorte.id() + ")");
		}
		Propulsion propulsion = Propulsion.AUCUNE;
		if (sorte == Sorte.AUTONOME) {
			String p = str(o, "propulsion", "").toLowerCase(Locale.ROOT);
			propulsion = switch (p) {
				case "vapeur" -> Propulsion.VAPEUR;
				case "moteur" -> Propulsion.MOTEUR;
				case "vent" -> Propulsion.VENT;
				default -> {
					rq.add("propulsion « " + p + " » inconnue pour un véhicule autonome : moteur");
					yield Propulsion.MOTEUR;
				}
			};
		} else if (o.has("propulsion")) {
			rq.add("propulsion ignorée (sorte " + sorte.id() + ")");
		}
		// 1.54.10 (R16) : la voile (un véhicule poussé par le vent seulement)
		Voile voile = Voile.AURIQUE;
		if (propulsion == Propulsion.VENT) {
			String vo = str(o, "voile", "aurique").toLowerCase(Locale.ROOT);
			switch (vo) {
				case "carree", "carrée" -> voile = Voile.CARREE;
				case "aurique" -> voile = Voile.AURIQUE;
				default -> rq.add("voile « " + vo + " » inconnue (carree, aurique) : aurique");
			}
		} else if (o.has("voile")) {
			rq.add("voile ignorée (sans propulsion vent)");
		}
		Terrain terrain = null;
		JsonObject te = obj(o, "terrain");
		if (te != null) {
			terrain = new Terrain(clamp(rq, "terrain.neige", dbl(te, "neige", 1.0), 0.05, 2.0), clamp(rq, "terrain.glace", dbl(te, "glace", 1.0), 0.05, 2.0),
					clamp(rq, "terrain.ailleurs", dbl(te, "ailleurs", 0.4), 0.05, 2.0));
		} else if (allure == Allure.PATINS) {
			terrain = Terrain.TRAINEAU;
		}
		String fumee = o.has("fumee") && o.get("fumee").isJsonPrimitive() ? o.get("fumee").getAsString().trim().toLowerCase(Locale.ROOT) : null;
		if (fumee != null && fumee.isEmpty()) {
			fumee = null;
		}
		// 1.54.8 (R13) : la fuite (un animal seulement : les bêtes d'une attelée ne partent pas, une autonome n'a pas peur)
		Fuite fuite = null;
		JsonObject fu = obj(o, "fuite");
		if (fu != null && sorte == Sorte.ANIMAL) {
			fuite = new Fuite(clamp(rq, "fuite.distance", dbl(fu, "distance", 12.0), 0.0, 32.0), clamp(rq, "fuite.secondes", dbl(fu, "secondes", 5.0), 0.5, 20.0));
		} else if (fu != null) {
			rq.add("fuite ignorée (sorte " + sorte.id() + ")");
		}
		return new MontureFiche(id, sorte, modele, largeur, hauteur, echelle, allure, vitesse, pasHauteur, places, camera,
				Collections.unmodifiableMap(sons), attelage, propulsion, voile, terrain, fumee, fuite, Collections.unmodifiableList(rq), o.toString());
	}

	// ------------------------------------------------------------------ accès

	public String id() {
		return id;
	}

	public Sorte sorte() {
		return sorte;
	}

	/** L'identifiant du modèle, {@code medievalships:montures/<id>}. */
	public String modele() {
		return modele;
	}

	/** L'espace de noms du modèle. */
	public String modeleNamespace() {
		return modele.substring(0, modele.indexOf(':'));
	}

	/** Le chemin du modèle dans les ressources, {@code models/entity/montures/<id>.bbmodel}. */
	public String modelePath() {
		return "models/entity/" + modele.substring(modele.indexOf(':') + 1) + ".bbmodel";
	}

	/** Le chemin du modèle simplifié de loin (facultatif), {@code models/entity/montures/<id>_lod.bbmodel}. */
	public String modeleLodPath() {
		return "models/entity/" + modele.substring(modele.indexOf(':') + 1) + "_lod.bbmodel";
	}

	/** La largeur de la boîte de collision (blocs, déjà à l'échelle de la fiche : la taille est celle de la monture en jeu). */
	public double largeur() {
		return largeur;
	}

	public double hauteur() {
		return hauteur;
	}

	public double echelle() {
		return echelle;
	}

	public Allure allure() {
		return allure;
	}

	public Vitesse vitesse() {
		return vitesse;
	}

	public double pasHauteur() {
		return pasHauteur;
	}

	public int places() {
		return places;
	}

	public Camera camera() {
		return camera;
	}

	/** Les sons ({@code pas}, {@code cri}, {@code souffle}, {@code meca}...) : identifiants d'événements sonores. */
	public Map<String, String> sons() {
		return sons;
	}

	/** Un son de la fiche, ou null. */
	public String son(String nom) {
		return sons.get(nom);
	}

	/** L'attelage (véhicule attelé seulement), ou null. */
	public Attelage attelage() {
		return attelage;
	}

	public Propulsion propulsion() {
		return propulsion;
	}

	/** 1.54.10 (R16) : la voile ({@link Voile#AURIQUE} sans propulsion vent ou sans le champ {@code voile}). */
	public Voile voile() {
		return voile;
	}

	/** Le terrain (le traîneau), ou null : partout la même vitesse. */
	public Terrain terrain() {
		return terrain;
	}

	/** Le genre de fumée émise aux repères {@code smoke_*} ({@code vapeur}, {@code fumee}...), ou null : aucune. */
	public String fumee() {
		return fumee;
	}

	/** 1.54.8 (R13) : la fuite de cet animal (sa distance, sa durée), ou null : celle des réglages. */
	public Fuite fuite() {
		return fuite;
	}

	/** Les corrections faites à la lecture (valeurs absentes ou hors bornes), en français. */
	public List<String> remarques() {
		return remarques;
	}

	/** Le texte JSON lu (envoyé tel quel aux clients). */
	public String json() {
		return json;
	}

	/** Le nombre d'animaux attelés (0 hors véhicule attelé). */
	public int animaux() {
		return attelage == null ? 0 : attelage.nombre();
	}

	@Override
	public String toString() {
		return "MontureFiche[" + id + ", " + sorte.id() + ", " + allure.id() + ", " + vitesse.course() + " b/s, " + places + " place(s)]";
	}

	// ------------------------------------------------------------------ outils

	private static JsonObject obj(JsonObject o, String k) {
		return o.has(k) && o.get(k).isJsonObject() ? o.getAsJsonObject(k) : null;
	}

	private static String str(JsonObject o, String k, String def) {
		return o.has(k) && o.get(k).isJsonPrimitive() ? o.get(k).getAsString().trim() : def;
	}

	private static double dbl(JsonObject o, String k, double def) {
		return o.has(k) ? num(o.get(k), def) : def;
	}

	private static double num(JsonElement e, double def) {
		try {
			if (e != null && e.isJsonPrimitive() && e.getAsJsonPrimitive().isNumber()) {
				double d = e.getAsDouble();
				return Double.isFinite(d) ? d : def;
			}
		} catch (RuntimeException ignored) {
			// non numérique : la valeur par défaut
		}
		return def;
	}

	private static double clamp(List<String> rq, String nom, double v, double lo, double hi) {
		if (v < lo || v > hi) {
			double c = Math.max(lo, Math.min(hi, v));
			rq.add(String.format(Locale.ROOT, "%s = %s hors bornes [%s, %s] : %s", nom, fmt(v), fmt(lo), fmt(hi), fmt(c)));
			return c;
		}
		return v;
	}

	private static String fmt(double d) {
		return d == Math.rint(d) ? String.valueOf((long) d) : String.format(Locale.ROOT, "%.2f", d);
	}
}
