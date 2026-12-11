package fr.medievalships.client.model;

import java.util.List;
import java.util.Map;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * The harness in a barding's colours (1.49.4, team C, pure): the reins drawn from the driver's hands to the bit take the
 * leather of the barding the horse wears (its bridle, in the armour's own file, has the same), the plain leather without
 * one. Colours ARGB, multiplied with the white wool the reins are drawn with. And what an armour's file holds beyond its
 * pieces: its level of detail ({@link #lod}), its crest ({@link #crest}).
 */
public final class ArmorTrim {
	private ArmorTrim() {
	}

	/** The reins of each barding (its id, as {@code caravane_armure_<id>}). */
	static final Map<String, Integer> REINS = Map.of(
			"royale", 0xFF7E1C22,
			"guerrier", 0xFF2C1814,
			"druide", 0xFF56602A,
			"arcanique", 0xFF462A70,
			"ingenieur", 0xFF7A4E28,
			"industrielle", 0xFF3A3632,
			"ruines", 0xFF2E7E76,
			"corsaire", 0xFF8A161A,
			"archimage", 0xFF4E2C90,
			"chasseur_dragons", 0xFF5E1C14);

	/** The reins' colour for a barding (its id; null or unknown: {@code plain}, the reins without a barding). */
	public static int reinColor(String armorId, int plain) {
		if (armorId == null) {
			return plain;
		}
		Integer c = REINS.get(armorId);
		return c == null ? plain : c;
	}

	// ------------------------------------------------------------------ the level of detail, the crest

	/**
	 * The pieces an armour's level of detail leaves out (names beginning so): the bridle, the bells, the medallions, the
	 * buckles, the tassels, the stirrups, the crest's socket... a pixel or two across at the details' distance.
	 */
	public static final List<String> LOD_DROP = List.of("bride_", "muserolle", "mors", "clochette", "medaillon", "glow_medaillon",
			"croupiere_medaillon", "croupiere_boucle", "glow_croupiere", "gland_", "sangle_boucle", "etrier", "fleuron_pied", "fleuron_gemme",
			"cimier_douille", "garde_oreille", "selle_arcon_aile", "selle_trousse_aile", "selle_pommeau", "bossette", "lunettes_bride");
	/** Elements smaller than this every way (pixels) are left out of the level of detail too. */
	public static final float LOD_MIN = 0.5f;

	/** Is this element of an armour's file left out of its level of detail? */
	public static boolean lodDrops(JsonObject el) {
		String name = el.has("name") ? el.get("name").getAsString() : "";
		for (String p : LOD_DROP) {
			if (name.startsWith(p)) {
				return true;
			}
		}
		if (el.has("from") && el.has("to")) {
			JsonArray f = el.getAsJsonArray("from"), t = el.getAsJsonArray("to");
			float most = 0;
			for (int k = 0; k < 3; k++) {
				most = Math.max(most, Math.abs(t.get(k).getAsFloat() - f.get(k).getAsFloat()));
			}
			return most < LOD_MIN;
		}
		return false;
	}

	/**
	 * An armour's file without the pieces its level of detail leaves out (a copy: the file's own JSON is kept), read without
	 * its pans ({@code new BbModel(lod, null, null, false)}: the skirts baked as written, the bell's tilt included, where
	 * beyond the details' distance they hang still anyway).
	 */
	public static JsonObject lod(JsonObject json) {
		JsonObject lod = json.deepCopy();
		JsonArray kept = new JsonArray();
		for (JsonElement e : json.getAsJsonArray("elements")) {
			if (!lodDrops(e.getAsJsonObject())) {
				kept.add(e.deepCopy());
			}
		}
		lod.add("elements", kept);
		return lod;
	}

	/** Does an armour's file wear a crest on its headstall (an element named {@code cimier*} or {@code glow_cimier*})? */
	public static boolean crest(JsonObject json) {
		for (JsonElement e : json.getAsJsonArray("elements")) {
			JsonObject o = e.getAsJsonObject();
			String name = o.has("name") ? o.get("name").getAsString() : "";
			if (name.startsWith("cimier") || name.startsWith("glow_cimier")) {
				return true;
			}
		}
		return false;
	}
}
