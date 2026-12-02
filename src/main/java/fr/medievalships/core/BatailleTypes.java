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
 * The battlefield decorations (1.39.0, « Champ de bataille »): twenty decorations (destroyed carts, torn tents, ruins, a
 * military campfire, graves, a burning wreckage, a destroyed siege engine...) then ten modular elements (a broken wheel,
 * stakes, a charred beam, rubble, a torn canvas, a shield, a sword, a helmet, broken crates), in the order of the reference
 * sheet ({@link #NAMES}). Twelve of them come in six cloth colours ({@link Color}: dark red, dark blue, military green,
 * beige, black, dirty white): only their cloth changes (canvas, banners, ribbons, the cart's tarpaulin, the shield's paint,
 * the map's cloth). 12 x 6 + 18 = {@value #COUNT} objects, one {@link TentType} each, of their own family
 * ({@link TentType#BATAILLE}: same block, placement, collisions, persistence and commands as the other decorations),
 * registered automatically from this list (block, item {@code medievalships:bataille_<key>} or
 * {@code bataille_<key>_<colour>}, tab « Décorations — Champ de bataille », command {@code /bataille}).
 *
 * <p>Each one is read from its descriptor {@code assets/medievalships/bataille/<id>.json} (the format of the decorations:
 * model, texture, extent, colliders, light, optional ladders), written by the model generators of {@code tools/bataille/}:
 * ONE model per decoration ({@code models/entity/bataille_<key>.bbmodel}, shared by its six colours), the atlas of its
 * modelling group in the colour ({@code textures/entity/bataille_<group>_<colour>.png}; an object without colours uses the
 * red one). They are drawn, animated and given their effects by the necromantic decorations' block entity, renderer and
 * client effects (bones {@code wave_}, {@code sway_}, {@code flicker_}, {@code flip_}, {@code pulse_}..., points
 * {@code fx_*}, among them the battlefield's own {@code fx_ember}, {@code fx_blacksmoke}, {@code fx_steam} and
 * {@code fx_cartsmoke}). A missing or broken descriptor never stops the mod: the object is registered all the same with a
 * default envelope ({@link #fallbackJson}: the agreed size, no collision), listed by {@link #missing()} and REFUSED when
 * placed ({@link #unavailableMessage}: a red French message), until its model is there.
 */
public final class BatailleTypes {
	/**
	 * The six cloth colours (id suffix, French and English labels, base colour of the cloth, RGB), in the order of the tab:
	 * dark red, dark blue, military green, beige, black, dirty white.
	 */
	public enum Color {
		ROUGE("rouge", "rouge sombre", "Dark Red", 0x7A1C1C),
		BLEU("bleu", "bleu sombre", "Dark Blue", 0x22345E),
		VERT("vert", "vert militaire", "Military Green", 0x4B5A2C),
		BEIGE("beige", "beige", "Beige", 0xB9A37B),
		NOIR("noir", "noir", "Black", 0x232020),
		BLANC("blanc", "blanc sale", "Dirty White", 0xD2C9B2);

		private final String suffix, french, english;
		private final int rgb;

		Color(String suffix, String french, String english, int rgb) {
			this.suffix = suffix;
			this.french = french;
			this.english = english;
			this.rgb = rgb;
		}

		/** The id suffix ({@code bataille_<key>_<suffix>}) and the descriptor's {@code "variant"}. */
		public String suffix() {
			return suffix;
		}

		/** The French label, as in « Tente de campagne déchirée (rouge sombre) ». */
		public String french() {
			return french;
		}

		/** The English label, as in "Torn Field Tent (Dark Red)". */
		public String english() {
			return english;
		}

		/** The base colour of the cloth (RGB). */
		public int rgb() {
			return rgb;
		}

		/** The colour of an id suffix (any case), or null. */
		public static Color bySuffix(String s) {
			for (Color c : values()) {
				if (c.suffix.equalsIgnoreCase(s)) {
					return c;
				}
			}
			return null;
		}
	}

	/**
	 * One of the thirty: its key, its French and English names, the gender and number of its French name ("posé", "posée",
	 * "posés"), its modelling group ({@code 'a'} tents, canvas, banner; {@code 'b'} carts, siege engine, wheel, crates;
	 * {@code 'c'} stone, ruins, supplies, rack, rubble; {@code 'd'} fires, graves, weapons, beam; {@code 'e'} palisade, tower,
	 * barricade, stakes: the atlas {@code bataille_<group>_<colour>.png}), whether it comes in the six cloth colours, and the
	 * agreed envelope used when its descriptor is missing (width x, height y, depth z, in blocks; the anchor's light).
	 */
	public record Name(String key, String french, String english, boolean masculine, boolean plural, char group, boolean colored, double width,
			double height, double depth, int light) {
		/** The id of this object in a colour: {@code bataille_<key>_<suffix>}, or {@code bataille_<key>} without colours. */
		public String id(Color c) {
			return colored ? "bataille_" + key + "_" + c.suffix() : "bataille_" + key;
		}

		/** The id of an object without colours ({@code bataille_<key>}); for a coloured one, its red id. */
		public String id() {
			return id(Color.ROUGE);
		}

		/** The model all its colours share, relative to {@code assets/medievalships/}. */
		public String model() {
			return "models/entity/bataille_" + key + ".bbmodel";
		}

		/** The atlas of a colour: the group's, {@code textures/entity/bataille_<group>_<colour>.png} (red without colours). */
		public String texture(Color c) {
			return "textures/entity/bataille_" + group + "_" + (colored ? c : Color.ROUGE).suffix() + ".png";
		}

		/** The French name in a colour (lower case, as {@link TentType#frenchName()}): « tente de campagne déchirée (rouge sombre) ». */
		public String frenchName(Color c) {
			return colored ? french + " (" + c.french() + ")" : french;
		}

		/** The English name in a colour: "Torn Field Tent (Dark Red)". */
		public String englishName(Color c) {
			return colored ? english + " (" + c.english() + ")" : english;
		}

		/** Is it one of the ten modular elements (21 to 30) rather than one of the twenty decorations? */
		public boolean element() {
			return NAMES.indexOf(this) >= DECORATIONS;
		}
	}

	/**
	 * The thirty, in the order of the reference sheet: the twenty decorations (1 to 20), then the ten modular elements (21
	 * to 30).
	 */
	public static final List<Name> NAMES = List.of(
			new Name("charrette_detruite", "charrette détruite", "Destroyed Cart", false, false, 'b', true, 4, 3, 2.5, 0),
			new Name("charrette_renversee", "charrette renversée", "Overturned Cart", false, false, 'b', false, 4.5, 2.2, 3, 0),
			new Name("camp_abandonne", "camp abandonné", "Abandoned Camp", true, false, 'a', true, 4.5, 3.5, 3.5, 0),
			new Name("tente_dechiree", "tente de campagne déchirée", "Torn Field Tent", false, false, 'a', true, 5, 3.2, 4, 0),
			new Name("camp_soins", "camp de soins détruit", "Destroyed Medical Camp", true, false, 'a', true, 5, 3.5, 4, 0),
			new Name("piquets_brises", "piquets brisés", "Broken Stakes", true, true, 'e', true, 5, 2.8, 1.2, 0),
			new Name("tour_guet", "tour de guet effondrée", "Collapsed Watchtower", false, false, 'e', false, 3.5, 5.5, 3.5, 0),
			new Name("ruine_batiment", "ruine de bâtiment", "Building Ruin", false, false, 'c', false, 5.5, 4.5, 2.5, 0),
			new Name("entree_ruine", "entrée en ruine", "Ruined Gateway", false, false, 'c', true, 5.5, 4.5, 2.5, 0),
			new Name("mur_effondre", "mur effondré", "Collapsed Wall", true, false, 'c', false, 5, 4, 2.5, 0),
			new Name("stock_ravitaillement", "stock de ravitaillement", "Supply Cache", true, false, 'c', true, 4.5, 3.5, 2.5, 0),
			new Name("feu_camp", "feu de camp militaire", "Military Campfire", true, false, 'd', false, 4, 3, 2.5, 13),
			new Name("poste_commandement", "poste de commandement", "Command Post", true, false, 'a', true, 5.5, 3.8, 4, 0),
			new Name("obstacle_anticavalerie", "obstacle anti-cavalerie", "Anti-Cavalry Barricade", true, false, 'e', false, 5, 2.5, 2, 0),
			new Name("ratelier_armes", "râtelier d'armes abandonné", "Abandoned Weapon Rack", true, false, 'c', true, 4, 3.5, 1.8, 0),
			new Name("banniere_bataille", "bannière de bataille", "Battle Banner", false, false, 'a', true, 3, 4, 2, 0),
			new Name("tombe_soldat", "tombe de soldat", "Soldier's Grave", false, false, 'd', false, 3, 2.5, 2.5, 0),
			new Name("fosse_commune", "fosse commune", "Mass Grave", false, false, 'd', false, 4.5, 2.2, 3, 0),
			new Name("epave_feu", "épave en feu", "Burning Wreckage", false, false, 'd', false, 4, 2, 3, 13),
			new Name("engin_siege", "engin de siège détruit", "Destroyed Siege Engine", true, false, 'b', false, 5, 3.5, 3, 0),
			// the ten modular elements
			new Name("roue_cassee", "roue de charrette cassée", "Broken Cart Wheel", false, false, 'b', false, 1.3, 1.3, 0.4, 0),
			new Name("pieu_incline", "pieu en bois incliné", "Leaning Wooden Stake", true, false, 'e', false, 0.6, 2.6, 1.2, 0),
			new Name("pieu_brise", "pieu brisé", "Broken Stake", true, false, 'e', false, 0.6, 1.4, 0.6, 0),
			new Name("poutre_carbonisee", "poutre carbonisée", "Charred Beam", false, false, 'd', false, 2.5, 0.8, 1, 0),
			new Name("tas_gravats", "tas de gravats", "Rubble Pile", true, false, 'c', false, 2, 0.9, 1.6, 0),
			new Name("toile_dechiree", "toile militaire déchirée", "Torn Military Canvas", false, false, 'a', true, 2.5, 2.2, 0.6, 0),
			new Name("bouclier", "bouclier abandonné", "Abandoned Shield", true, false, 'd', true, 1, 1.1, 0.6, 0),
			new Name("epee_plantee", "épée plantée dans le sol", "Sword in the Ground", false, false, 'd', false, 0.4, 1.6, 0.3, 0),
			new Name("casque", "casque abandonné", "Abandoned Helmet", true, false, 'd', false, 0.6, 0.5, 0.6, 0),
			new Name("caisses_detruites", "petit tas de caisses détruites", "Pile of Broken Crates", true, false, 'b', false, 1.8, 1.2, 1.4, 0));

	/** How many of {@link #NAMES} are decorations (the first ones); the others are the modular elements. */
	public static final int DECORATIONS = 20;

	/** The six colours, in the order of the tab: red, blue, green, beige, black, white. */
	public static final List<Color> COLORS = List.of(Color.values());

	/** How many of the thirty come in the six colours. */
	public static final int COLORED = 12;

	/** Number of objects: 12 decorations in six colours and 18 of one look, {@code 12 * 6 + 18} = 90. */
	public static final int COUNT = 90;

	/**
	 * The keys whose decoration has real flames or embers (campfire, burning wreckage, abandoned camp): the soft crackle of a
	 * campfire now and then near them. Any other model with {@code fx_ember} or {@code fx_flame} points, flickering or
	 * frame-by-frame flames crackles as well.
	 */
	public static final Set<String> FIRES = Set.of("feu_camp", "epave_feu", "camp_abandonne");

	/**
	 * The keys whose {@code fx_cartsmoke} points smoke when the setting {@code cartSmoke} is on (the burnt carts and siege
	 * engine).
	 */
	public static final Set<String> CART_SMOKE = Set.of("charrette_detruite", "charrette_renversee", "engin_siege");

	/** The descriptors that were missing or broken (id and why), their object registered with the default envelope. */
	private static final List<String> MISSING = Collections.synchronizedList(new ArrayList<>());
	private static final Map<TentType, Name> NAME_OF = new IdentityHashMap<>();
	private static final Map<TentType, Color> COLOR_OF = new IdentityHashMap<>();
	/** The objects whose descriptor was read (the others cannot be placed). */
	private static final Set<TentType> AVAILABLE = Collections.newSetFromMap(new IdentityHashMap<>());

	/**
	 * The ninety, in the order of the tab: each name in turn, a coloured one in its six colours (red, blue, green, beige,
	 * black, white).
	 */
	public static final List<TentType> ALL;

	static {
		List<TentType> all = new ArrayList<>();
		for (Name n : NAMES) {
			for (Color c : n.colored() ? COLORS : List.of(Color.ROUGE)) {
				TentType t = load(n, c);
				NAME_OF.put(t, n);
				if (n.colored()) {
					COLOR_OF.put(t, c);
				}
				all.add(t);
			}
		}
		ALL = List.copyOf(all);
	}

	private BatailleTypes() {
	}

	/** The descriptors missing or broken at start-up ("bataille_x (absent)"), empty when every one was read. */
	public static List<String> missing() {
		synchronized (MISSING) {
			return List.copyOf(MISSING);
		}
	}

	/** Is this prop one of the ninety? */
	public static boolean contains(TentType t) {
		return t != null && NAME_OF.containsKey(t);
	}

	/**
	 * Can this battlefield object be placed: was its descriptor read? False for one registered with the default envelope
	 * (its model is not there yet) and for anything that is not a battlefield object.
	 */
	public static boolean available(TentType t) {
		return t != null && AVAILABLE.contains(t);
	}

	/**
	 * Why a battlefield object cannot be placed (French, shown in red), or null when it can: its descriptor is missing, so
	 * its model is not in this version of the mod yet. Null for any other prop.
	 */
	public static String unavailableMessage(TentType t) {
		if (!contains(t) || available(t)) {
			return null;
		}
		String name = t.frenchName();
		return "Impossible de poser « " + Character.toUpperCase(name.charAt(0)) + name.substring(1)
				+ " » : son modèle n'est pas encore disponible dans cette version du mod (descripteur absent).";
	}

	/** The name of one of the ninety, or null. */
	public static Name nameOf(TentType t) {
		return t == null ? null : NAME_OF.get(t);
	}

	/** The colour of one of the ninety, or null (an object of one look, or not a battlefield object). */
	public static Color colorOf(TentType t) {
		return t == null ? null : COLOR_OF.get(t);
	}

	/** The name of a key ({@code "tente_dechiree"}), or null. */
	public static Name name(String key) {
		for (Name n : NAMES) {
			if (n.key().equals(key)) {
				return n;
			}
		}
		return null;
	}

	/** The object of a key in a colour ({@code "tente_dechiree", BLEU}; the colour is ignored for an object of one look), or null. */
	public static TentType get(String key, Color c) {
		Name n = name(key);
		if (n == null) {
			return null;
		}
		for (TentType t : ALL) {
			if (NAME_OF.get(t) == n && (!n.colored() || COLOR_OF.get(t) == c)) {
				return t;
			}
		}
		return null;
	}

	/** The object of a key: the one of one look, or the red one of a coloured decoration; null for an unknown key. */
	public static TentType get(String key) {
		return get(key, Color.ROUGE);
	}

	/** The looks of a key's object, in the order of the tab ({@code ofKey("tente_dechiree")}: six; one for one look). */
	public static List<TentType> ofKey(String key) {
		List<TentType> out = new ArrayList<>();
		Name n = name(key);
		for (TentType t : ALL) {
			if (n != null && NAME_OF.get(t) == n) {
				out.add(t);
			}
		}
		return List.copyOf(out);
	}

	/** The thirty objects of the reference sheet, each in its first look (the red one of a coloured decoration). */
	public static List<TentType> firstLooks() {
		List<TentType> out = new ArrayList<>();
		for (Name n : NAMES) {
			out.add(get(n.key()));
		}
		return List.copyOf(out);
	}

	/**
	 * The object of an id ({@code "medievalships:"} optional, any case), or of the id without its {@code bataille_} prefix,
	 * or null.
	 */
	public static TentType byId(String id) {
		if (id == null) {
			return null;
		}
		String s = id.trim().toLowerCase(Locale.ROOT);
		if (s.startsWith("medievalships:")) {
			s = s.substring("medievalships:".length());
		}
		for (TentType t : ALL) {
			if (t.id().equals(s) || t.id().equals("bataille_" + s)) {
				return t;
			}
		}
		return null;
	}

	/**
	 * The default envelope of an object whose descriptor is missing or broken (the agreed size of the brief, centred on the
	 * anchor, on the ground, no collision box: nothing invisible stands in the way), with the shared model and the colour's
	 * atlas.
	 */
	public static String fallbackJson(Name n, Color c) {
		double hx = n.width() / 2, hz = n.depth() / 2;
		String variant = n.colored() ? String.format(Locale.ROOT, ", \"variant\": \"%s\"", c.suffix()) : "";
		return String.format(Locale.ROOT, "{\"model\": \"%s\", \"texture\": \"%s\", \"decor\": null, \"extent\": [%.3f, 0.0, %.3f, %.3f, %.3f, %.3f],"
				+ " \"colliders\": [], \"light\": %d, \"group\": \"%c\"%s}", n.model(), n.texture(c), -hx, -hz, hx, n.height(), hz, n.light(), n.group(),
				variant);
	}

	/**
	 * Reads {@code /assets/medievalships/bataille/<id>.json} from the class path; a missing, unreadable or invalid file gives
	 * the {@link #fallbackJson default envelope}, is listed by {@link #missing()} and its object cannot be placed.
	 */
	static TentType load(Name n, Color c) {
		String id = n.id(c);
		String french = n.frenchName(c), english = n.englishName(c);
		String resource = "/assets/medievalships/" + TentType.BATAILLE + "/" + id + ".json";
		TentType type = null;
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
			type = TentType.parse(TentType.BATAILLE, id, french, english, JsonParser.parseString(fallbackJson(n, c)).getAsJsonObject());
		}
		type.withGender(n.masculine(), n.plural());
		if (read) {
			AVAILABLE.add(type);
		}
		return type;
	}
}
