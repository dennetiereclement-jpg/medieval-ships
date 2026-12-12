package fr.medievalships.core.monture;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * 1.50.0 (équipe F) : les montures acquises par chaque joueur (son journal des montures), en Java pur : qui possède quoi,
 * dans l'ordre d'acquisition, et sa forme JSON enregistrée par le serveur ({@code fr.medievalships.monture.MontureData}).
 *
 * <pre>{"joueurs": {"&lt;uuid&gt;": ["loup_vapeur", "moto_vapeur"]}}</pre>
 */
public final class MontureAcquisitions {
	private final Map<UUID, LinkedHashSet<String>> owned = new HashMap<>();

	/** Ajoute une monture au journal d'un joueur ; vrai si elle n'y était pas. */
	public boolean give(UUID player, String id) {
		if (player == null || id == null || id.isBlank()) {
			return false;
		}
		return owned.computeIfAbsent(player, k -> new LinkedHashSet<>()).add(id.trim().toLowerCase(Locale.ROOT));
	}

	/** Retire une monture du journal d'un joueur ; vrai si elle y était. */
	public boolean revoke(UUID player, String id) {
		Set<String> s = player == null || id == null ? null : owned.get(player);
		boolean r = s != null && s.remove(id.trim().toLowerCase(Locale.ROOT));
		if (s != null && s.isEmpty()) {
			owned.remove(player);
		}
		return r;
	}

	public boolean owns(UUID player, String id) {
		Set<String> s = player == null || id == null ? null : owned.get(player);
		return s != null && s.contains(id.trim().toLowerCase(Locale.ROOT));
	}

	/** Les montures d'un joueur, dans l'ordre d'acquisition. */
	public List<String> of(UUID player) {
		Set<String> s = player == null ? null : owned.get(player);
		return s == null ? List.of() : Collections.unmodifiableList(new ArrayList<>(s));
	}

	public int players() {
		return owned.size();
	}

	public String toJson() {
		JsonObject root = new JsonObject();
		JsonObject players = new JsonObject();
		for (Map.Entry<UUID, LinkedHashSet<String>> e : owned.entrySet()) {
			JsonArray a = new JsonArray();
			e.getValue().forEach(a::add);
			players.add(e.getKey().toString(), a);
		}
		root.add("joueurs", players);
		return root.toString();
	}

	/** Lit la forme JSON ; un texte illisible donne un journal vide (jamais d'exception). */
	public static MontureAcquisitions fromJson(String json) {
		MontureAcquisitions out = new MontureAcquisitions();
		if (json == null || json.isBlank()) {
			return out;
		}
		try {
			JsonElement e = JsonParser.parseString(json);
			if (!e.isJsonObject() || !e.getAsJsonObject().has("joueurs") || !e.getAsJsonObject().get("joueurs").isJsonObject()) {
				return out;
			}
			for (Map.Entry<String, JsonElement> p : e.getAsJsonObject().getAsJsonObject("joueurs").entrySet()) {
				UUID u;
				try {
					u = UUID.fromString(p.getKey());
				} catch (IllegalArgumentException bad) {
					continue;
				}
				if (p.getValue().isJsonArray()) {
					for (JsonElement id : p.getValue().getAsJsonArray()) {
						if (id.isJsonPrimitive()) {
							out.give(u, id.getAsString());
						}
					}
				}
			}
		} catch (RuntimeException ignored) {
			// illisible : vide
		}
		return out;
	}
}
