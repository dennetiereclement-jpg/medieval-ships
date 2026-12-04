package fr.medievalships.core;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * The functional war tents' settings (1.41.0, {@code "server": {"tentes": {...}}} of {@code config/medievalships.json},
 * {@link TenteTypes}): read by the server; the arsenal's item lists are also sent to the clients (they draw the items).
 *
 * <pre>{@code
 * "tentes": {
 *   "bedHealing": true,                 // the beds heal a player lying out of combat
 *   "bedHealPerSecond": 1.0,            // health points per second (1 = half a heart)
 *   "bedCombatCooldownSeconds": 10,     // no damage taken nor dealt for that long before the healing starts
 *   "anvilCommand": "",                 // run as the player who clicks a forge's anvil (e.g. "trigger reparation")
 *   "arsenalItems": {"epee": ["minecraft:iron_sword", "monmod:epee_longue"], ...}
 * }
 * }</pre>
 */
public final class TentesSettings {
	public static final double DEFAULT_HEAL_PER_SECOND = 1.0, MAX_HEAL_PER_SECOND = 20.0;
	public static final int DEFAULT_COMBAT_COOLDOWN = 10, MAX_COMBAT_COOLDOWN = 3600;

	/** The categories of the arsenal's item slots and their vanilla items, in this order. */
	public static final Map<String, List<String>> DEFAULT_ARSENAL;

	static {
		Map<String, List<String>> m = new LinkedHashMap<>();
		m.put("epee", List.of("minecraft:iron_sword", "minecraft:stone_sword", "minecraft:diamond_sword"));
		m.put("lance", List.of("minecraft:iron_spear", "minecraft:trident"));
		m.put("arc", List.of("minecraft:bow"));
		m.put("arbalete", List.of("minecraft:crossbow"));
		m.put("fusil", List.of("minecraft:crossbow"));
		m.put("bouclier", List.of("minecraft:shield"));
		m.put("armure", List.of("minecraft:iron_chestplate"));
		m.put("armure_casque", List.of("minecraft:iron_helmet"));
		m.put("armure_plastron", List.of("minecraft:iron_chestplate"));
		m.put("armure_jambieres", List.of("minecraft:iron_leggings"));
		m.put("armure_bottes", List.of("minecraft:iron_boots"));
		DEFAULT_ARSENAL = java.util.Collections.unmodifiableMap(m);
	}

	/** The beds heal a player lying out of combat (the API and {@code /bataille tentes soins} can stop it for a while). */
	public boolean bedHealing = true;
	/** Health points healed per second while lying out of combat (1 = half a heart). */
	public double bedHealPerSecond = DEFAULT_HEAL_PER_SECOND;
	/** Seconds without damage taken or dealt before the healing starts. */
	public int bedCombatCooldownSeconds = DEFAULT_COMBAT_COOLDOWN;
	/**
	 * The command run as the player (permission level 2, silently, at the player's position) who right-clicks the anvil of a
	 * forge tent, when no API listener handled the click: the bridge to a repair system. Empty: a short message only.
	 */
	public String anvilCommand = "";
	/**
	 * The items drawn on the arsenal's slots, by category (item ids; the slots of a category take them in turn). A category
	 * missing here uses the vanilla defaults ({@link #DEFAULT_ARSENAL}).
	 */
	public Map<String, List<String>> arsenalItems = new LinkedHashMap<>(DEFAULT_ARSENAL);

	/** Clamps the values, cleans the command and the item lists (lower-case categories, trimmed ids, blanks dropped). */
	public TentesSettings sanitize() {
		bedHealPerSecond = Double.isNaN(bedHealPerSecond) ? DEFAULT_HEAL_PER_SECOND : Math.max(0.0, Math.min(MAX_HEAL_PER_SECOND, bedHealPerSecond));
		bedCombatCooldownSeconds = Math.max(0, Math.min(MAX_COMBAT_COOLDOWN, bedCombatCooldownSeconds));
		anvilCommand = anvilCommand == null ? "" : anvilCommand.trim();
		if (anvilCommand.startsWith("/")) {
			anvilCommand = anvilCommand.substring(1).trim();
		}
		Map<String, List<String>> clean = new LinkedHashMap<>();
		if (arsenalItems != null) {
			for (Map.Entry<String, List<String>> e : arsenalItems.entrySet()) {
				if (e.getKey() == null || e.getKey().isBlank() || e.getValue() == null) {
					continue;
				}
				List<String> ids = new ArrayList<>();
				for (String s : e.getValue()) {
					if (s != null && !s.isBlank()) {
						String id = s.trim().toLowerCase(Locale.ROOT);
						ids.add(id.contains(":") ? id : "minecraft:" + id);
					}
				}
				if (!ids.isEmpty()) {
					clean.put(e.getKey().trim().toLowerCase(Locale.ROOT), List.copyOf(ids));
				}
			}
		}
		arsenalItems = clean;
		return this;
	}

	/**
	 * The item ids of a category, in the order its slots take them: the configured list (any case), else for an
	 * {@code armure_<piece>} the configured {@code armure}, else the vanilla defaults (the same fallbacks); empty for an unknown
	 * category.
	 */
	public static List<String> itemsFor(Map<String, List<String>> configured, String category) {
		String c = category == null ? "" : category.trim().toLowerCase(Locale.ROOT);
		List<String> l = lookup(configured, c);
		if (l == null) {
			l = lookup(DEFAULT_ARSENAL, c);
		}
		return l == null ? List.of() : l;
	}

	private static List<String> lookup(Map<String, List<String>> m, String c) {
		if (m == null) {
			return null;
		}
		List<String> l = m.get(c);
		if ((l == null || l.isEmpty()) && c.startsWith("armure_")) {
			l = m.get("armure");
		}
		return l == null || l.isEmpty() ? null : l;
	}

	/** Is the command set (an anvil click runs it)? */
	public boolean hasAnvilCommand() {
		return anvilCommand != null && !anvilCommand.isBlank();
	}
}
