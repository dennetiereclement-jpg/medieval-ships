package fr.medievalships.core;

import java.io.Reader;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The seven faction slots of the war tents (1.41.0, {@link TenteTypes.Variant#FACTION1} ...): their colours, their name's
 * translation key and their coat of arms, read on the client from {@code assets/medievalships/bataille/factions.json} (the
 * mod ships GENERIC values, {@link #DEFAULTS}; a resource pack replaces the file, its blasons
 * {@code textures/faction/faction<n>.png} and, through its own lang files, the names — no recompiling).
 *
 * <pre>{@code
 * {"factions": {
 *   "faction1": {"name": "medievalships.faction.faction1", "main": "#8b1a1a", "secondary": "#e8d9a8", "trim": "#d4a017",
 *                "emblem": "medievalships:textures/faction/faction1.png"},
 *   ...
 * }}
 * }</pre>
 * {@code "factions"} may also be a list of objects with a {@code "slot"} (1 to 7). A slot or a field missing from the file
 * keeps the mod's default. Colours are {@code "#rrggbb"} (or {@code "rrggbb"}, or an integer).
 */
public final class FactionPalette {
	/** One slot: main colour, secondary colour, trim (gold) colour (RGB), name translation key, emblem texture id. */
	public record Faction(int slot, int main, int secondary, int trim, String nameKey, String emblem) {
	}

	/** The mod's generic values (principale / secondaire / galon) of the brief, blasons cross, chevron, star, tower, sun, wave, crown. */
	public static final List<Faction> DEFAULTS = List.of(
			new Faction(1, 0x8B1A1A, 0xE8D9A8, 0xD4A017, TenteTypes.factionNameKey(1), emblemId(1)),
			new Faction(2, 0x1D3B6E, 0xC9CED6, 0xC0C0C0, TenteTypes.factionNameKey(2), emblemId(2)),
			new Faction(3, 0x2F5D2A, 0xE0D7B5, 0xB8860B, TenteTypes.factionNameKey(3), emblemId(3)),
			new Faction(4, 0x4A2A5E, 0xD8C8E0, 0xD4A017, TenteTypes.factionNameKey(4), emblemId(4)),
			new Faction(5, 0x6B4A1E, 0xE9D8A6, 0x8B0000, TenteTypes.factionNameKey(5), emblemId(5)),
			new Faction(6, 0x0F4C5C, 0xE6E1CF, 0xD4A017, TenteTypes.factionNameKey(6), emblemId(6)),
			new Faction(7, 0x2B2B2B, 0xB33A3A, 0xD4A017, TenteTypes.factionNameKey(7), emblemId(7)));

	/** The generic blasons' shapes, slot by slot (for the docs and the generator). */
	public static final List<String> DEFAULT_EMBLEMS = List.of("croix", "chevron", "étoile", "tour", "soleil", "vague", "couronne");

	/** The palette file, relative to {@code assets/medievalships/}. */
	public static final String FILE = "bataille/factions.json";

	private FactionPalette() {
	}

	/** {@code medievalships:textures/faction/faction<n>.png}. */
	public static String emblemId(int slot) {
		return "medievalships:textures/faction/faction" + slot + ".png";
	}

	/** The default of a slot (1 to 7). */
	public static Faction defaults(int slot) {
		return DEFAULTS.get(Math.max(1, Math.min(TenteTypes.FACTIONS, slot)) - 1);
	}

	/** Reads a palette file: the seven slots, in order, each field the file's or the default. A broken file gives the defaults. */
	public static List<Faction> read(Reader reader) {
		try {
			JsonElement root = JsonParser.parseReader(reader);
			return root != null && root.isJsonObject() ? parse(root.getAsJsonObject()) : DEFAULTS;
		} catch (RuntimeException e) {
			return DEFAULTS;
		}
	}

	/** The seven slots of a palette tree (see the class comment). */
	public static List<Faction> parse(JsonObject root) {
		List<Faction> out = new ArrayList<>(DEFAULTS);
		JsonElement f = root == null ? null : root.get("factions");
		if (f != null && f.isJsonObject()) {
			for (int n = 1; n <= TenteTypes.FACTIONS; n++) {
				JsonElement e = f.getAsJsonObject().get("faction" + n);
				if (e != null && e.isJsonObject()) {
					out.set(n - 1, merge(defaults(n), e.getAsJsonObject()));
				}
			}
		} else if (f != null && f.isJsonArray()) {
			JsonArray a = f.getAsJsonArray();
			for (int i = 0; i < a.size(); i++) {
				if (!a.get(i).isJsonObject()) {
					continue;
				}
				JsonObject o = a.get(i).getAsJsonObject();
				int n = o.has("slot") && o.get("slot").isJsonPrimitive() && o.get("slot").getAsJsonPrimitive().isNumber() ? o.get("slot").getAsInt() : i + 1;
				if (n >= 1 && n <= TenteTypes.FACTIONS) {
					out.set(n - 1, merge(defaults(n), o));
				}
			}
		}
		return List.copyOf(out);
	}

	private static Faction merge(Faction d, JsonObject o) {
		int main = color(o.get("main"), d.main());
		int secondary = color(o.get("secondary"), d.secondary());
		int trim = color(o.get("trim"), d.trim());
		String name = string(o.get("name"), d.nameKey());
		String emblem = string(o.get("emblem"), d.emblem());
		return new Faction(d.slot(), main, secondary, trim, name, emblem);
	}

	private static String string(JsonElement e, String fallback) {
		return e != null && e.isJsonPrimitive() && !e.getAsString().isBlank() ? e.getAsString().trim() : fallback;
	}

	/** {@code "#rrggbb"}, {@code "rrggbb"}, {@code "0xrrggbb"} or an integer, as RGB; anything else gives the fallback. */
	public static int color(JsonElement e, int fallback) {
		if (e == null || !e.isJsonPrimitive()) {
			return fallback;
		}
		if (e.getAsJsonPrimitive().isNumber()) {
			return e.getAsInt() & 0xFFFFFF;
		}
		String s = e.getAsString().trim().toLowerCase(Locale.ROOT);
		if (s.startsWith("#")) {
			s = s.substring(1);
		} else if (s.startsWith("0x")) {
			s = s.substring(2);
		}
		if (s.length() == 3) {
			s = "" + s.charAt(0) + s.charAt(0) + s.charAt(1) + s.charAt(1) + s.charAt(2) + s.charAt(2);
		}
		if (s.length() != 6) {
			return fallback;
		}
		try {
			return Integer.parseInt(s, 16);
		} catch (NumberFormatException ex) {
			return fallback;
		}
	}

	/** {@code #rrggbb}. */
	public static String hex(int rgb) {
		return String.format(Locale.ROOT, "#%06x", rgb & 0xFFFFFF);
	}
}
