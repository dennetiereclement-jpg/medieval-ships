package fr.medievalships.core;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The functional war tents (1.41.0, « tentes de guerre »): 8 types x 3 states x 13 variants = {@value #COUNT} ids
 * {@code bataille_tente_<type>_<etat>_<variante>}, in their OWN list ({@link #ALL}), of the battlefield family
 * ({@link TentType#BATAILLE}: same block, block entity, renderer, placement, collisions, persistence, tab and command
 * {@code /bataille} as the decorations of {@link BatailleTypes}; {@link TentTypes#BATAILLE} lists them after the decorations,
 * the tab shows them in a « tentes » section after series 2). The older tents of the series stay as they are.
 *
 * <ul>
 * <li>{@link Kind}: commandement, medicale, ravitaillement, forge, soldats, arsenal, cuisine, officier (modelling groups
 * {@code m} commandement + officier, {@code n} medicale + soldats, {@code o} ravitaillement + arsenal, {@code p} forge +
 * cuisine);</li>
 * <li>{@link State}: intacte, endommagee, detruite (the three states of a type share their footprint: {@code /bataille etat}
 * swaps the id in place, {@link #inState});</li>
 * <li>{@link Variant}: the six cloth colours of the series (fixed atlases {@code bataille_<g>_<couleur>.png}) and seven faction
 * slots {@code faction1} ... {@code faction7} (atlas {@code bataille_<g>_faction.png} in grey, coloured on the client from
 * {@code factions.json} and the mask {@code bataille_<g>_masque.png}: {@link FactionPalette}, {@link FactionComposer}).</li>
 * </ul>
 * One model per type and state ({@code models/entity/bataille_tente_<type>_<etat>.bbmodel}) shared by its 13 variants.
 * Each tent is read from its descriptor {@code assets/medievalships/bataille/<id>.json}; its functional parts (beds, NPC
 * spots, item slots, anvil, faction mask) are kept in a {@link TenteSpec} ({@link #spec}). A missing or broken descriptor
 * never stops the mod: the tent is registered with a fallback envelope ({@link #fallbackJson}), listed by {@link #missing()}
 * and REFUSED when placed ({@link #unavailableMessage}), until its model is there (the models come from other branches).
 */
public final class TenteTypes {
	/** The eight functions, in the order of the tab, with their names and their fallback envelope (width, height, depth). */
	public enum Kind {
		COMMANDEMENT("commandement", "tente de commandement", "Command Tent", 'm', 10, 5.5, 8),
		MEDICALE("medicale", "tente médicale", "Medical Tent", 'n', 11, 5, 7),
		RAVITAILLEMENT("ravitaillement", "tente de ravitaillement", "Supply Tent", 'o', 9, 5, 7),
		FORGE("forge", "tente de forge", "Forge Tent", 'p', 9, 5, 7),
		SOLDATS("soldats", "tente des soldats", "Soldiers' Tent", 'n', 11, 5, 7),
		ARSENAL("arsenal", "grande tente d'arsenal", "Great Armoury Tent", 'o', 9, 5, 7),
		CUISINE("cuisine", "tente de cuisine", "Kitchen Tent", 'p', 9, 5, 7),
		OFFICIER("officier", "grande tente d'officier", "Great Officer's Tent", 'm', 9, 5.5, 7);

		private final String key, french, english;
		private final char group;
		private final double width, height, depth;

		Kind(String key, String french, String english, char group, double width, double height, double depth) {
			this.key = key;
			this.french = french;
			this.english = english;
			this.group = group;
			this.width = width;
			this.height = height;
			this.depth = depth;
		}

		public String key() {
			return key;
		}

		/** The French name, lower case: « tente médicale ». */
		public String french() {
			return french;
		}

		public String english() {
			return english;
		}

		/** The modelling group: the atlases {@code bataille_<group>_<variant>.png}. */
		public char group() {
			return group;
		}

		public double width() {
			return width;
		}

		public double height() {
			return height;
		}

		public double depth() {
			return depth;
		}

		public static Kind byKey(String s) {
			for (Kind k : values()) {
				if (k.key.equalsIgnoreCase(s)) {
					return k;
				}
			}
			return null;
		}
	}

	/** The three states: an operational camp, a damaged tent, a collapsed one. */
	public enum State {
		INTACTE("intacte", "intacte", "Intact"),
		ENDOMMAGEE("endommagee", "endommagée", "Damaged"),
		DETRUITE("detruite", "détruite", "Destroyed");

		private final String key, french, english;

		State(String key, String french, String english) {
			this.key = key;
			this.french = french;
			this.english = english;
		}

		public String key() {
			return key;
		}

		/** The French adjective (feminine: « une tente endommagée »). */
		public String french() {
			return french;
		}

		public String english() {
			return english;
		}

		public static State byKey(String s) {
			for (State st : values()) {
				if (st.key.equalsIgnoreCase(s)) {
					return st;
				}
			}
			return null;
		}
	}

	/** The thirteen variants: the six cloth colours of the series, then the seven faction slots. */
	public enum Variant {
		ROUGE(BatailleTypes.Color.ROUGE, 0), BLEU(BatailleTypes.Color.BLEU, 0), VERT(BatailleTypes.Color.VERT, 0), BEIGE(BatailleTypes.Color.BEIGE, 0),
		NOIR(BatailleTypes.Color.NOIR, 0), BLANC(BatailleTypes.Color.BLANC, 0), FACTION1(null, 1), FACTION2(null, 2), FACTION3(null, 3),
		FACTION4(null, 4), FACTION5(null, 5), FACTION6(null, 6), FACTION7(null, 7);

		private final BatailleTypes.Color color;
		private final int slot;

		Variant(BatailleTypes.Color color, int slot) {
			this.color = color;
			this.slot = slot;
		}

		/** The id suffix: {@code rouge} ... {@code blanc}, {@code faction1} ... {@code faction7}. */
		public String suffix() {
			return color != null ? color.suffix() : "faction" + slot;
		}

		/** The cloth colour of a colour variant, null for a faction slot. */
		public BatailleTypes.Color color() {
			return color;
		}

		/** The faction slot (1 to 7), 0 for a colour variant. */
		public int slot() {
			return slot;
		}

		public boolean faction() {
			return slot > 0;
		}

		/** The label in the French name: « rouge sombre », « Faction 1 » (the generic name; a resource pack renames it in game). */
		public String french() {
			return color != null ? color.french() : "Faction " + slot;
		}

		public String english() {
			return color != null ? color.english() : "Faction " + slot;
		}

		public static Variant bySuffix(String s) {
			for (Variant v : values()) {
				if (v.suffix().equalsIgnoreCase(s)) {
					return v;
				}
			}
			return null;
		}
	}

	/** The types, states and variants in the order of the tab. */
	public static final List<Kind> KINDS = List.of(Kind.values());
	public static final List<State> STATES = List.of(State.values());
	public static final List<Variant> VARIANTS = List.of(Variant.values());
	/** Number of faction slots. */
	public static final int FACTIONS = 7;
	/** Number of tents: {@code 8 * 3 * 13} = 312. */
	public static final int COUNT = 312;

	/** What a tent is: its type, state and variant. */
	public record Look(Kind kind, State state, Variant variant) {
		public String id() {
			return TenteTypes.id(kind, state, variant);
		}
	}

	private static final List<String> MISSING = Collections.synchronizedList(new ArrayList<>());
	private static final Map<TentType, Look> LOOK_OF = new IdentityHashMap<>();
	private static final Map<TentType, TenteSpec> SPECS = new IdentityHashMap<>();
	private static final Set<TentType> AVAILABLE = Collections.newSetFromMap(new IdentityHashMap<>());
	private static final Map<String, TentType> BY_ID = new java.util.HashMap<>();

	/** The 312 tents in the order of the tab: each type, its three states, each in its 13 variants. */
	public static final List<TentType> ALL;

	static {
		List<TentType> all = new ArrayList<>();
		for (Kind k : KINDS) {
			for (State s : STATES) {
				for (Variant v : VARIANTS) {
					TentType t = load(k, s, v);
					LOOK_OF.put(t, new Look(k, s, v));
					BY_ID.put(t.id(), t);
					all.add(t);
				}
			}
		}
		ALL = List.copyOf(all);
	}

	private TenteTypes() {
	}

	// ------------------------------------------------------------------ names

	/** {@code bataille_tente_<type>_<etat>_<variante>}. */
	public static String id(Kind k, State s, Variant v) {
		return "bataille_tente_" + k.key() + "_" + s.key() + "_" + v.suffix();
	}

	/** The French name (lower case first letter, like {@link TentType#frenchName()}): « tente médicale endommagée (Faction 2) ». */
	public static String frenchName(Kind k, State s, Variant v) {
		return k.french() + " " + s.french() + " (" + v.french() + ")";
	}

	/** The English name: "Damaged Medical Tent (Faction 2)". */
	public static String englishName(Kind k, State s, Variant v) {
		return s.english() + " " + k.english() + " (" + v.english() + ")";
	}

	/**
	 * The translation key of a faction tent's name pattern ({@code %s} = the faction's name, itself the translatable
	 * {@link #factionNameKey}): {@code block.medievalships.bataille_tente_<type>_<etat>_faction}.
	 */
	public static String factionPatternKey(Kind k, State s) {
		return "block.medievalships.bataille_tente_" + k.key() + "_" + s.key() + "_faction";
	}

	/** The translation key of a faction slot's name: {@code medievalships.faction.faction<n>} (« Faction n » by default). */
	public static String factionNameKey(int slot) {
		return "medievalships.faction.faction" + slot;
	}

	/** The model a type and state share: {@code models/entity/bataille_tente_<type>_<etat>.bbmodel}. */
	public static String model(Kind k, State s) {
		return "models/entity/bataille_tente_" + k.key() + "_" + s.key() + ".bbmodel";
	}

	/** The atlas of a variant: {@code textures/entity/bataille_<g>_<couleur>.png} or {@code bataille_<g>_faction.png}. */
	public static String texture(Kind k, Variant v) {
		return "textures/entity/bataille_" + k.group() + "_" + (v.faction() ? "faction" : v.suffix()) + ".png";
	}

	/** The faction mask of a faction atlas path ({@code ..._faction.png} -> {@code ..._masque.png}), or null for another path. */
	public static String maskOf(String factionTexture) {
		return factionTexture != null && factionTexture.endsWith("_faction.png")
				? factionTexture.substring(0, factionTexture.length() - "_faction.png".length()) + "_masque.png" : null;
	}

	// ------------------------------------------------------------------ queries

	/** The descriptors missing or broken at start-up ("bataille_tente_x (absent)"). */
	public static List<String> missing() {
		synchronized (MISSING) {
			return List.copyOf(MISSING);
		}
	}

	/** Is this prop one of the war tents? */
	public static boolean contains(TentType t) {
		return t != null && LOOK_OF.containsKey(t);
	}

	/** Can this tent be placed (its descriptor was read)? False for a fallback envelope and for anything else. */
	public static boolean available(TentType t) {
		return t != null && AVAILABLE.contains(t);
	}

	/** What a tent is (type, state, variant), or null. */
	public static Look lookOf(TentType t) {
		return t == null ? null : LOOK_OF.get(t);
	}

	/** The functional parts of a tent ({@link TenteSpec#EMPTY} for anything else, or a fallback envelope). */
	public static TenteSpec spec(TentType t) {
		TenteSpec s = t == null ? null : SPECS.get(t);
		return s == null ? TenteSpec.EMPTY : s;
	}

	/** The faction slot of a tent (1 to 7), 0 for a colour variant or anything else. */
	public static int factionSlot(TentType t) {
		Look l = lookOf(t);
		return l == null ? 0 : l.variant().slot();
	}

	/**
	 * Why a tent cannot be placed (French, shown in red), or null when it can: its descriptor is missing, so its model is not
	 * in this version of the mod yet. Null for anything that is not a war tent.
	 */
	public static String unavailableMessage(TentType t) {
		if (!contains(t) || available(t)) {
			return null;
		}
		String name = t.frenchName();
		return "Impossible de poser « " + Character.toUpperCase(name.charAt(0)) + name.substring(1)
				+ " » : son modèle n'est pas encore disponible dans cette version du mod (descripteur absent).";
	}

	/** The tent of a type, state and variant. */
	public static TentType get(Kind k, State s, Variant v) {
		return BY_ID.get(id(k, s, v));
	}

	/**
	 * The same tent in another state (same type and variant): what {@code /bataille etat <pos> intacte|endommagee|detruite}
	 * puts in place of a tent, keeping its position and facing (the three states share their footprint). Null when
	 * {@code t} is not a war tent or the state is unknown.
	 */
	public static TentType inState(TentType t, State s) {
		Look l = lookOf(t);
		return l == null || s == null ? null : get(l.kind(), s, l.variant());
	}

	/** The same from a state key ({@code "detruite"}); null for an unknown key. */
	public static TentType inState(TentType t, String state) {
		return inState(t, State.byKey(state == null ? "" : state.trim()));
	}

	/** The tents of a type (its 39 ids, in the order of the tab). */
	public static List<TentType> ofKind(Kind k) {
		List<TentType> out = new ArrayList<>();
		for (TentType t : ALL) {
			if (LOOK_OF.get(t).kind() == k) {
				out.add(t);
			}
		}
		return List.copyOf(out);
	}

	/** The tent of an id ({@code "medievalships:"} optional, any case, with or without its {@code bataille_} prefix), or null. */
	public static TentType byId(String id) {
		if (id == null) {
			return null;
		}
		String s = id.trim().toLowerCase(Locale.ROOT);
		if (s.startsWith("medievalships:")) {
			s = s.substring("medievalships:".length());
		}
		TentType t = BY_ID.get(s);
		return t != null ? t : BY_ID.get("bataille_" + s);
	}

	// ------------------------------------------------------------------ loading

	/**
	 * The fallback envelope of a tent whose descriptor is missing or broken: the agreed size (centred on the anchor, on the
	 * ground), no collision box, the shared model and the variant's atlas.
	 */
	public static String fallbackJson(Kind k, State s, Variant v) {
		double hx = k.width() / 2, hz = k.depth() / 2;
		return String.format(Locale.ROOT, "{\"model\": \"%s\", \"texture\": \"%s\", \"decor\": null, \"extent\": [%.3f, 0.0, %.3f, %.3f, %.3f, %.3f],"
				+ " \"colliders\": [], \"light\": 0, \"group\": \"%c\", \"variant\": \"%s\"}", model(k, s), texture(k, v), -hx, -hz, hx, k.height(), hz,
				k.group(), v.suffix());
	}

	/** Reads {@code /assets/medievalships/bataille/<id>.json}; missing or invalid: the fallback envelope, listed, not placeable. */
	static TentType load(Kind k, State s, Variant v) {
		String id = id(k, s, v);
		String french = frenchName(k, s, v), english = englishName(k, s, v);
		String resource = "/assets/medievalships/" + TentType.BATAILLE + "/" + id + ".json";
		TentType type = null;
		TenteSpec spec = TenteSpec.EMPTY;
		String problem = null;
		try (InputStream in = TentType.class.getResourceAsStream(resource)) {
			if (in == null) {
				problem = "absent";
			} else {
				try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
					JsonObject root = JsonParser.parseReader(reader).getAsJsonObject();
					type = TentType.parse(TentType.BATAILLE, id, french, english, root);
					TentType.Box e = type.extent();
					if (!(e.width() > 0) || !(e.height() > 0) || !(e.depth() > 0)) {
						problem = "enveloppe vide";
						type = null;
					} else {
						try {
							spec = TenteSpec.parse(root);
						} catch (RuntimeException ex) {
							spec = TenteSpec.EMPTY; // a malformed functional part never refuses the tent itself
						}
						try {
							// 1.41.0: the supply tent's ammunition stocks ("stocks" zones), interactive like the siege stocks
							BatailleTypes.readSiege(type, "tente", root);
						} catch (RuntimeException ex) {
							// a malformed stock never refuses the tent itself
						}
					}
				}
			}
		} catch (Exception e) {
			problem = "illisible : " + e.getClass().getSimpleName() + (e.getMessage() == null ? "" : " " + e.getMessage());
			type = null;
		}
		boolean read = type != null;
		if (!read) {
			MISSING.add(id + " (" + problem + ")");
			type = TentType.parse(TentType.BATAILLE, id, french, english, JsonParser.parseString(fallbackJson(k, s, v)).getAsJsonObject());
			spec = TenteSpec.EMPTY;
		}
		type.withGender(false, false); // « une tente » : posée
		if (read) {
			AVAILABLE.add(type);
		}
		SPECS.put(type, spec);
		return type;
	}
}
