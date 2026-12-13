package fr.medievalships.core.monture;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;
import java.util.UUID;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.HorseBond;
import fr.medievalships.core.caravan.HorseCare;

/**
 * 1.51.0 (équipe Z) : le lien de chaque joueur avec chacune de ses montures (les cœurs du cheval de caravane, {@link HorseBond},
 * et le nom donné), en Java pur, et sa forme JSON enregistrée par le serveur ({@code fr.medievalships.monture.MontureData}).
 * Le lien suit la monture d'une invocation à l'autre : il est au joueur et à la fiche, pas à l'entité.
 *
 * <pre>{"liens": {"&lt;uuid&gt;": {"cheval_mecanique": {"points": 82.5, "coeurs": 2, "nom": "Brindille"}}}}</pre>
 *
 * <p>Ce que donnent les cœurs (les seuils de {@code montures.lienCoeurs}) : 2 cœurs, le sifflet porte plus loin
 * ({@link #portee}) et la monture accourt plus vite ({@link #accourt}) ; 3, un cran d'élan de plus ({@link #cransEnPlus}) ;
 * 4, les crans reviennent plus vite ({@link #recharge}) ; 5, elle salue son maître ({@link #salue}). Et à chaque cœur, elle
 * a un peu moins peur ({@link #courage}).
 */
public final class MontureLiens {
	/** Le lien d'un joueur avec une monture : ses cœurs et le nom qu'il lui a donné ("" : aucun). */
	public static final class Lien {
		public final HorseBond bond;
		private String nom;

		Lien(HorseBond bond, String nom) {
			this.bond = bond;
			this.nom = nom == null ? "" : nom;
		}

		public String nom() {
			return nom;
		}

		public int coeurs() {
			return bond.hearts();
		}

		public double points() {
			return bond.points();
		}
	}

	private final Map<UUID, Map<String, Lien>> liens = new HashMap<>();

	private static String key(String id) {
		return id == null ? "" : id.trim().toLowerCase(Locale.ROOT);
	}

	/** Le lien d'un joueur avec une monture (créé vide au besoin). */
	public Lien of(UUID player, String id) {
		return liens.computeIfAbsent(player, k -> new TreeMap<>()).computeIfAbsent(key(id), k -> new Lien(new HorseBond(), ""));
	}

	/** Le lien s'il existe, sinon null (ne crée rien). */
	public Lien peek(UUID player, String id) {
		Map<String, Lien> m = player == null ? null : liens.get(player);
		return m == null ? null : m.get(key(id));
	}

	/** Ajoute des points ; renvoie les cœurs gagnés. */
	public int add(UUID player, String id, double amount, double[] thresholds) {
		if (player == null || id == null || id.isBlank()) {
			return 0;
		}
		return of(player, id).bond.add(amount, thresholds);
	}

	/** Donne un nom (nettoyé : {@link HorseCare#cleanName}) ; "" l'efface. Renvoie le nom retenu. */
	public String name(UUID player, String id, String raw) {
		String n = HorseCare.cleanName(raw);
		of(player, id).nom = n;
		return n;
	}

	/** Les montures avec lesquelles un joueur a un lien (triées). */
	public List<String> ids(UUID player) {
		Map<String, Lien> m = player == null ? null : liens.get(player);
		return m == null ? List.of() : Collections.unmodifiableList(new ArrayList<>(m.keySet()));
	}

	/** Oublie tout lien d'un joueur avec une monture (l'acquisition retirée) ; vrai s'il y en avait un. */
	public boolean forget(UUID player, String id) {
		Map<String, Lien> m = player == null ? null : liens.get(player);
		boolean r = m != null && m.remove(key(id)) != null;
		if (m != null && m.isEmpty()) {
			liens.remove(player);
		}
		return r;
	}

	public int players() {
		return liens.size();
	}

	public JsonObject toJsonObject() {
		JsonObject players = new JsonObject();
		for (Map.Entry<UUID, Map<String, Lien>> p : liens.entrySet()) {
			JsonObject mounts = new JsonObject();
			for (Map.Entry<String, Lien> e : p.getValue().entrySet()) {
				Lien l = e.getValue();
				if (l.points() <= 0 && l.coeurs() == 0 && l.nom.isEmpty()) {
					continue;
				}
				JsonObject o = new JsonObject();
				o.addProperty("points", Math.round(l.points() * 100) / 100.0);
				o.addProperty("coeurs", l.coeurs());
				if (!l.nom.isEmpty()) {
					o.addProperty("nom", l.nom);
				}
				mounts.add(e.getKey(), o);
			}
			if (mounts.size() > 0) {
				players.add(p.getKey().toString(), mounts);
			}
		}
		return players;
	}

	/** Lit l'objet {@code liens} ; ce qui est illisible est ignoré (jamais d'exception). */
	public static MontureLiens fromJson(JsonElement e) {
		MontureLiens out = new MontureLiens();
		if (e == null || !e.isJsonObject()) {
			return out;
		}
		try {
			for (Map.Entry<String, JsonElement> p : e.getAsJsonObject().entrySet()) {
				UUID u;
				try {
					u = UUID.fromString(p.getKey());
				} catch (IllegalArgumentException bad) {
					continue;
				}
				if (!p.getValue().isJsonObject()) {
					continue;
				}
				for (Map.Entry<String, JsonElement> m : p.getValue().getAsJsonObject().entrySet()) {
					if (!m.getValue().isJsonObject() || m.getKey().isBlank()) {
						continue;
					}
					JsonObject o = m.getValue().getAsJsonObject();
					double pts = num(o, "points");
					int h = (int) num(o, "coeurs");
					String nom = o.has("nom") && o.get("nom").isJsonPrimitive() ? HorseCare.cleanName(o.get("nom").getAsString()) : "";
					out.liens.computeIfAbsent(u, k -> new TreeMap<>()).put(key(m.getKey()), new Lien(new HorseBond(pts, h), nom));
				}
			}
		} catch (RuntimeException ignored) {
			// illisible : ce qui a été lu
		}
		return out;
	}

	/** Lit un texte JSON ({@code {"liens": {...}}} ou l'objet seul). */
	public static MontureLiens fromJson(String json) {
		if (json == null || json.isBlank()) {
			return new MontureLiens();
		}
		try {
			JsonElement e = JsonParser.parseString(json);
			if (e.isJsonObject() && e.getAsJsonObject().has("liens")) {
				return fromJson(e.getAsJsonObject().get("liens"));
			}
			return fromJson(e);
		} catch (RuntimeException bad) {
			return new MontureLiens();
		}
	}

	private static double num(JsonObject o, String k) {
		try {
			return o.has(k) && o.get(k).isJsonPrimitive() ? o.get(k).getAsDouble() : 0;
		} catch (RuntimeException bad) {
			return 0;
		}
	}

	// ---- ce que donnent les cœurs

	/** La portée du sifflet (blocs) : celle des réglages, plus 16 blocs dès 2 cœurs. */
	public static double portee(double base, int coeurs) {
		return base + HorseBond.whistleBonus(coeurs, HorseBond.DEFAULT_WHISTLE_BONUS);
	}

	/** L'allure d'une monture qui accourt : +6 % par cœur dès 2 cœurs. */
	public static double accourt(int coeurs) {
		return coeurs >= HorseBond.WHISTLE_HEARTS ? 1 + 0.06 * Math.min(HorseBond.MAX_HEARTS, coeurs) : 1;
	}

	/** Les crans d'élan en plus (dès 3 cœurs). */
	public static int cransEnPlus(int coeurs) {
		return HorseBond.spurBonus(coeurs, HorseBond.DEFAULT_SPUR_BONUS);
	}

	/** Le facteur de la durée de recharge d'un cran (0,8 dès 4 cœurs). */
	public static double recharge(int coeurs) {
		return HorseBond.rechargeFactor(coeurs, HorseBond.DEFAULT_RECHARGE_CUT);
	}

	/** Salue son maître quand il revient près d'elle à pied (5 cœurs). */
	public static boolean salue(int coeurs) {
		return HorseBond.greets(coeurs, true);
	}

	/**
	 * Le courage : de 1 (aucun cœur) à 0,6 (cinq cœurs). La portée de la peur est multipliée par lui, et le ralentissement
	 * d'une frayeur aussi ({@link #frayeur}).
	 */
	public static double courage(int coeurs) {
		return 1 - 0.08 * Math.max(0, Math.min(HorseBond.MAX_HEARTS, coeurs));
	}

	/** Le facteur de vitesse d'une frayeur ({@code fear}, 0,6..1 : {@code HorseFear.speedFactor}) adouci par le courage. */
	public static double frayeur(double fear, int coeurs) {
		return 1 - (1 - fear) * courage(coeurs);
	}
}
