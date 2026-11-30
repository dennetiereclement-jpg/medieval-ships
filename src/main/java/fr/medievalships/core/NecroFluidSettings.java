package fr.medievalships.core;

import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * The necromantic liquids' settings (1.36.0): the {@code "liquids"} section of {@code config/medievalships.json}, one object
 * per liquid keyed by its id ({@code "sang"}, {@code "corruption_impie"}, {@code "essence_necrotique"}):
 *
 * <pre>
 * "liquids": {
 *   "corruption_impie": {
 *     "damage": false, "damageAmount": 1.0, "damageIntervalTicks": 20,
 *     "effects": true, "effectIntervalTicks": 20,
 *     "effectList": [ {"effect": "minecraft:poison", "level": 1, "durationSeconds": 4.0, "enabled": true}, ... ],
 *     "affectMobs": true, "sounds": true, "particles": true, "extinguishFire": true,
 *     "infiniteSources": false, "flowTicks": 8
 *   }, ...
 * }
 * </pre>
 *
 * A liquid missing from the file, or a key missing from a liquid, keeps its default ({@link #defaults}); unknown keys are
 * ignored; {@link Liquid#sanitize} clamps the values. Damage and effects are applied by the server (on contact, at most
 * every {@code damageIntervalTicks} / {@code effectIntervalTicks} per entity); the sounds and the particles are the
 * client's (a dedicated server sends its two switches to the players, see {@link #clientFlags}); {@code flowTicks} and
 * {@code infiniteSources} are read by the flowing logic on the server.
 */
public final class NecroFluidSettings {
	private final Map<NecroFluidKind, Liquid> liquids = new EnumMap<>(NecroFluidKind.class);

	public NecroFluidSettings() {
		for (NecroFluidKind k : NecroFluidKind.values()) {
			liquids.put(k, defaults(k));
		}
	}

	/** The settings of a liquid (never null). */
	public Liquid get(NecroFluidKind kind) {
		return liquids.computeIfAbsent(kind, NecroFluidSettings::defaults);
	}

	/** The settings of a liquid by id ({@code "sang"}...), or null for an unknown id. */
	public Liquid get(String id) {
		NecroFluidKind k = NecroFluidKind.byId(id);
		return k == null ? null : get(k);
	}

	/** One liquid's options. */
	public static final class Liquid {
		public static final double MAX_DAMAGE = 100.0;
		public static final int MIN_INTERVAL = 1, MAX_INTERVAL = 1200;
		public static final int MIN_FLOW_TICKS = 2, MAX_FLOW_TICKS = 60;

		/** Does the liquid hurt the entities in it? (the damage type {@code medievalships:<id>}: its own death message) */
		public boolean damage = false;
		/** Damage of one hit (half hearts), 0-100. */
		public double damageAmount = 1.0;
		/** Ticks between two hits on the same entity (20 = one second), 1-1200. */
		public int damageIntervalTicks = 20;
		/** Are the effects of {@link #effectList} given? (the master switch) */
		public boolean effects = true;
		/** Ticks between two refreshes of the effects on the same entity, 1-1200. */
		public int effectIntervalTicks = 20;
		/** The status effects given on contact (each with its own switch). */
		public List<Effect> effectList = new ArrayList<>();
		/** Are mobs affected too? (players always are, unless in creative or spectator mode) */
		public boolean affectMobs = true;
		/** Ambient sounds (flow, bubbles, mystic hum) on the clients. */
		public boolean sounds = true;
		/** Particles (bubbles, smoke, drips, sparks) on the clients. */
		public boolean particles = true;
		/** Does the liquid put out burning entities, like water? */
		public boolean extinguishFire = true;
		/** Do two sources make a third one between them, like water? (false: like lava in the Overworld) */
		public boolean infiniteSources = false;
		/** Ticks between two steps of the flow (water: 5), 2-60. */
		public int flowTicks = 5;

		/** Clamps the values (NaN gives the default), cleans the effect list. */
		public Liquid sanitize(NecroFluidKind kind) {
			damageAmount = Double.isNaN(damageAmount) ? 1.0 : Math.max(0.0, Math.min(MAX_DAMAGE, damageAmount));
			damageIntervalTicks = clamp(damageIntervalTicks, MIN_INTERVAL, MAX_INTERVAL);
			effectIntervalTicks = clamp(effectIntervalTicks, MIN_INTERVAL, MAX_INTERVAL);
			flowTicks = flowTicks <= 0 ? kind.defaultFlowTicks() : clamp(flowTicks, MIN_FLOW_TICKS, MAX_FLOW_TICKS);
			List<Effect> clean = new ArrayList<>();
			if (effectList != null) {
				for (Effect e : effectList) {
					if (e != null && e.sanitize() != null) {
						clean.add(e);
					}
				}
			}
			effectList = clean;
			return this;
		}

		/** The effects actually given: none when {@link #effects} is off, else the enabled entries. */
		public List<Effect> activeEffects() {
			List<Effect> out = new ArrayList<>();
			if (effects && effectList != null) {
				for (Effect e : effectList) {
					if (e != null && e.enabled && e.effect != null) {
						out.add(e);
					}
				}
			}
			return out;
		}

		/** Does the liquid hurt? (switch on and an amount above zero) */
		public boolean hurts() {
			return damage && damageAmount > 0;
		}
	}

	/** A status effect given on contact. */
	public static final class Effect {
		public static final int MAX_LEVEL = 10;
		public static final double MAX_DURATION_SECONDS = 3600.0;

		/** The effect's id ({@code minecraft:poison}; without a namespace, {@code minecraft:} is assumed). */
		public String effect = "minecraft:poison";
		/** Level 1 = the base effect (amplifier 0), 1-10. */
		public int level = 1;
		/** How long the effect lasts after the last contact (seconds), 0.05-3600. */
		public double durationSeconds = 4.0;
		/** This entry's own switch. */
		public boolean enabled = true;

		public Effect() {
		}

		public Effect(String effect, int level, double durationSeconds, boolean enabled) {
			this.effect = effect;
			this.level = level;
			this.durationSeconds = durationSeconds;
			this.enabled = enabled;
		}

		/** Cleans the entry; null when its id is not a valid identifier (the entry is then dropped). */
		public Effect sanitize() {
			effect = normalizeId(effect);
			if (effect == null) {
				return null;
			}
			level = clamp(level, 1, MAX_LEVEL);
			durationSeconds = Double.isNaN(durationSeconds) ? 4.0 : Math.max(0.05, Math.min(MAX_DURATION_SECONDS, durationSeconds));
			return this;
		}

		/** The vanilla amplifier (level - 1). */
		public int amplifier() {
			return Math.max(0, level - 1);
		}

		/** The duration in ticks (at least one). */
		public int durationTicks() {
			return Math.max(1, (int) Math.round(durationSeconds * 20.0));
		}
	}

	/** The defaults of a liquid: corruption poisons and slows, essence weakens, blood only hungers when switched on. */
	public static Liquid defaults(NecroFluidKind kind) {
		Liquid l = new Liquid();
		l.flowTicks = kind.defaultFlowTicks();
		switch (kind) {
			case SANG -> {
				l.effects = false; // nothing by default; "effects": true gives the hunger below
				l.effectList.add(new Effect("minecraft:hunger", 1, 5.0, true));
			}
			case CORRUPTION_IMPIE -> {
				l.effectList.add(new Effect("minecraft:poison", 1, 4.0, true));
				l.effectList.add(new Effect("minecraft:slowness", 1, 3.0, true));
			}
			case ESSENCE_NECROTIQUE -> l.effectList.add(new Effect("minecraft:weakness", 1, 6.0, true));
		}
		return l.sanitize(kind);
	}

	/**
	 * Reads the {@code "liquids"} section (null = defaults): each liquid starts from its defaults, overridden by the keys the
	 * file has (a malformed liquid keeps its defaults).
	 */
	public static NecroFluidSettings fromJson(Gson gson, JsonObject section) {
		NecroFluidSettings s = new NecroFluidSettings();
		if (section == null) {
			return s;
		}
		for (NecroFluidKind k : NecroFluidKind.values()) {
			JsonElement e = section.get(k.id());
			if (e == null || !e.isJsonObject()) {
				continue;
			}
			try {
				JsonObject base = gson.toJsonTree(defaults(k)).getAsJsonObject();
				for (Map.Entry<String, JsonElement> v : e.getAsJsonObject().entrySet()) {
					if (base.has(v.getKey())) {
						base.add(v.getKey(), v.getValue());
					}
				}
				Liquid l = gson.fromJson(base, Liquid.class);
				if (l != null) {
					s.liquids.put(k, l.sanitize(k));
				}
			} catch (RuntimeException ex) {
				// a wrong type somewhere: this liquid keeps its defaults
			}
		}
		return s;
	}

	/** The section as written to the file: every liquid with every key. */
	public JsonObject toJson(Gson gson) {
		JsonObject o = new JsonObject();
		for (NecroFluidKind k : NecroFluidKind.values()) {
			o.add(k.id(), gson.toJsonTree(get(k)));
		}
		return o;
	}

	/**
	 * The switches the clients need, packed: for the kind of ordinal {@code i}, bit {@code 2i} = particles, bit
	 * {@code 2i + 1} = sounds ({@link #particles(int, NecroFluidKind)}, {@link #sounds(int, NecroFluidKind)}).
	 */
	public int clientFlags() {
		int f = 0;
		for (NecroFluidKind k : NecroFluidKind.values()) {
			Liquid l = get(k);
			if (l.particles) {
				f |= 1 << (2 * k.ordinal());
			}
			if (l.sounds) {
				f |= 1 << (2 * k.ordinal() + 1);
			}
		}
		return f;
	}

	/** All the switches on (what a client assumes until the server has sent its own). */
	public static final int ALL_CLIENT_FLAGS = (1 << (2 * NecroFluidKind.values().length)) - 1;

	public static boolean particles(int flags, NecroFluidKind kind) {
		return (flags & (1 << (2 * kind.ordinal()))) != 0;
	}

	public static boolean sounds(int flags, NecroFluidKind kind) {
		return (flags & (1 << (2 * kind.ordinal() + 1))) != 0;
	}

	/**
	 * An identifier as the game reads it: trimmed, lower case, {@code minecraft:} when no namespace is given; null when it is
	 * blank or holds a character an identifier cannot have (namespace {@code [a-z0-9_.-]}, path {@code [a-z0-9_./-]}).
	 */
	public static String normalizeId(String id) {
		if (id == null) {
			return null;
		}
		String s = id.trim().toLowerCase(Locale.ROOT);
		if (s.isEmpty()) {
			return null;
		}
		int colon = s.indexOf(':');
		String ns = colon < 0 ? "minecraft" : s.substring(0, colon);
		String path = colon < 0 ? s : s.substring(colon + 1);
		if (ns.isEmpty() || path.isEmpty()) {
			return null;
		}
		for (int i = 0; i < ns.length(); i++) {
			char c = ns.charAt(i);
			if (!(c >= 'a' && c <= 'z' || c >= '0' && c <= '9' || c == '_' || c == '.' || c == '-')) {
				return null;
			}
		}
		for (int i = 0; i < path.length(); i++) {
			char c = path.charAt(i);
			if (!(c >= 'a' && c <= 'z' || c >= '0' && c <= '9' || c == '_' || c == '.' || c == '-' || c == '/')) {
				return null;
			}
		}
		return ns + ":" + path;
	}

	private static int clamp(int v, int lo, int hi) {
		return Math.max(lo, Math.min(hi, v));
	}
}
