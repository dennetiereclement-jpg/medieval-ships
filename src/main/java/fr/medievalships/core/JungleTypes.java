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

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The twenty jungle decorations (1.37.0): an ancient civilisation and lost expeditions — an overturned explorer's cart,
 * camps, mossy statues, totems, a collapsed rope bridge, traps, cages, ruined arches, a lookout platform with its ladder, an
 * ancient basin... A fixed list ({@link #NAMES}, in the order of the reference sheet), one {@link TentType} each, of their
 * own family ({@link TentType#JUNGLE}: same block, placement, collisions, persistence and commands as the other
 * decorations), registered automatically from this list (block, item {@code medievalships:jungle_<name>}, tab "Décorations
 * de jungle", command {@code /jungle}). One look only: no variant.
 *
 * <p>Each one is read from its descriptor {@code assets/medievalships/jungle/jungle_<name>.json} (the format of the
 * decorations: model, texture, extent, colliders, light, optional ladders), written by the model generators of
 * {@code tools/jungle/}: model {@code models/entity/jungle_<name>.bbmodel}, atlas of its modelling group
 * {@code textures/entity/jungle_<a|b|c>.png}. They are drawn, animated and given their effects by the necromantic
 * decorations' block entity, renderer and client effects (bones {@code float_}, {@code pulse_}, {@code sway_},
 * {@code wave_}, {@code flicker_}, {@code bob_}, {@code flip_}..., points {@code fx_*}), in their natural colours. A
 * missing or broken descriptor never stops the mod: the decoration is registered all the same with a default envelope
 * ({@link #fallbackJson}: the agreed size, no collision) and listed by {@link #missing()} (the server logs a warning).
 */
public final class JungleTypes {
	/** The colour of the jungle's runes (the ancient disc's, the altar's): turquoise, RGB. */
	public static final int RUNE_COLOR = 0x3FE6CF;
	/** The pale end of the jungle's rune motes, RGB. */
	public static final int RUNE_PALE = 0xC8FFF2;

	/**
	 * One of the twenty decorations: its key ({@code jungle_<key>}), its French and English names, the gender and number of
	 * its French name, its modelling group ({@code 'a'} camps and expeditions, {@code 'b'} stone and ruins, {@code 'c'}
	 * ropes, cloth, baskets and water: the atlas {@code jungle_<group>.png}) and the agreed envelope used when its
	 * descriptor is missing (width x, height y, depth z, in blocks; the anchor's light).
	 */
	public record Name(String key, String french, String english, boolean masculine, boolean plural, char group, double width, double height,
			double depth, int light) {
		/** The id of this decoration: {@code jungle_<key>}. */
		public String id() {
			return "jungle_" + key;
		}

		/** Its model, relative to {@code assets/medievalships/}. */
		public String model() {
			return "models/entity/jungle_" + key + ".bbmodel";
		}

		/** Its atlas: its group's, {@code textures/entity/jungle_<group>.png}. */
		public String texture() {
			return "textures/entity/jungle_" + group + ".png";
		}
	}

	/** The twenty decorations, in the order of the reference sheet (1 to 20). */
	public static final List<Name> NAMES = List.of(
			new Name("charrette_renversee", "charrette d'explorateur renversée", "Overturned Explorer's Cart", false, false, 'a', 4, 2.5, 3, 0),
			new Name("camp_abandonne", "petit camp abandonné", "Small Abandoned Camp", true, false, 'a', 4.5, 3, 4, 0),
			new Name("statue_moussue", "statue ancienne moussue", "Mossy Ancient Statue", false, false, 'b', 3, 4.5, 3, 0),
			new Name("totem_casse", "totem tribal cassé", "Broken Tribal Totem", true, false, 'a', 2.5, 4.5, 2.5, 0),
			new Name("pont_corde", "pont de corde effondré", "Collapsed Rope Bridge", true, false, 'c', 8, 3.5, 3, 0),
			new Name("piege_pointes", "piège à pointes", "Spike Trap", true, false, 'a', 4, 1.6, 3, 0),
			new Name("cage_prisonnier", "cage de prisonnier", "Prisoner Cage", false, false, 'a', 3.5, 4, 2, 0),
			new Name("caisses_exploration", "caisses d'exploration", "Expedition Crates", false, true, 'a', 4, 2.5, 3, 0),
			new Name("arche_ruinee", "arche ruinée", "Ruined Arch", false, false, 'b', 5, 5, 2, 0),
			new Name("colonne_brisee", "colonne brisée", "Broken Column", false, false, 'b', 5, 4, 2.5, 0),
			new Name("autel_sacrificiel", "autel sacrificiel", "Sacrificial Altar", true, false, 'b', 4, 2.5, 2.5, 8),
			new Name("disque_ancien", "disque ancien", "Ancient Disc", true, false, 'b', 4, 4, 1.5, 5),
			new Name("bannieres_rituelles", "bannières rituelles", "Ritual Banners", false, true, 'c', 4, 4, 1, 0),
			new Name("lanternes_suspendues", "lanternes suspendues", "Hanging Lanterns", false, true, 'c', 4, 3.5, 1, 12),
			new Name("paniers_tresses", "paniers tressés", "Woven Baskets", true, true, 'c', 3.5, 2, 2.5, 0),
			new Name("plateforme_observation", "plateforme d'observation", "Lookout Platform", false, false, 'c', 3.5, 5, 3.5, 0),
			new Name("statue_serpent", "statue serpent", "Serpent Statue", false, false, 'b', 4, 3.5, 4, 0),
			new Name("arche_naturelle", "arche naturelle", "Natural Arch", false, false, 'b', 4.5, 3.5, 3, 0),
			new Name("epave_tente", "épave de tente", "Tent Wreck", false, false, 'a', 4, 3, 3.5, 0),
			new Name("bassin_ancien", "bassin ancien", "Ancient Basin", true, false, 'c', 4, 1.3, 4, 0));

	/** Number of decorations: 20. */
	public static final int COUNT = 20;

	/** The descriptors that were missing or broken (id and why), their decoration registered with the default envelope. */
	private static final List<String> MISSING = Collections.synchronizedList(new ArrayList<>());
	private static final Map<TentType, Name> NAME_OF = new IdentityHashMap<>();

	/** The twenty decorations, in the order of {@link #NAMES}. */
	public static final List<TentType> ALL;

	static {
		List<TentType> all = new ArrayList<>();
		for (Name n : NAMES) {
			TentType t = load(n);
			NAME_OF.put(t, n);
			all.add(t);
		}
		ALL = List.copyOf(all);
	}

	private JungleTypes() {
	}

	/** The descriptors missing or broken at start-up ("jungle_x (absent)"), empty when every one was read. */
	public static List<String> missing() {
		synchronized (MISSING) {
			return List.copyOf(MISSING);
		}
	}

	/** Is this prop one of the twenty? */
	public static boolean contains(TentType t) {
		return t != null && NAME_OF.containsKey(t);
	}

	/** The decoration (name) of one of the twenty, or null. */
	public static Name nameOf(TentType t) {
		return t == null ? null : NAME_OF.get(t);
	}

	/** The name of a key ({@code "pont_corde"}), or null. */
	public static Name name(String key) {
		for (Name n : NAMES) {
			if (n.key().equals(key)) {
				return n;
			}
		}
		return null;
	}

	/** The decoration of a key ({@code "pont_corde"}), or null. */
	public static TentType get(String key) {
		for (TentType t : ALL) {
			if (NAME_OF.get(t).key().equals(key)) {
				return t;
			}
		}
		return null;
	}

	/**
	 * The decoration of an id ({@code "medievalships:"} optional, any case), or of the id without its {@code jungle_} prefix,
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
			if (t.id().equals(s) || t.id().equals("jungle_" + s)) {
				return t;
			}
		}
		return null;
	}

	/**
	 * The default envelope of a decoration whose descriptor is missing or broken (the agreed size of the brief, centred on
	 * the anchor, on the ground, no collision box: nothing invisible stands in the way), with its model and its group's atlas.
	 */
	public static String fallbackJson(Name n) {
		double hx = n.width() / 2, hz = n.depth() / 2;
		return String.format(Locale.ROOT, "{\"model\": \"%s\", \"texture\": \"%s\", \"decor\": null, \"extent\": [%.3f, 0.0, %.3f, %.3f, %.3f, %.3f],"
				+ " \"colliders\": [], \"light\": %d, \"group\": \"%c\"}", n.model(), n.texture(), -hx, -hz, hx, n.height(), hz, n.light(), n.group());
	}

	/**
	 * Reads {@code /assets/medievalships/jungle/<id>.json} from the class path; a missing, unreadable or invalid file gives
	 * the {@link #fallbackJson default envelope} and is listed by {@link #missing()}.
	 */
	static TentType load(Name n) {
		String id = n.id();
		String french = n.french(), english = n.english();
		String resource = "/assets/medievalships/" + TentType.JUNGLE + "/" + id + ".json";
		TentType type = null;
		String problem = null;
		try (InputStream in = TentType.class.getResourceAsStream(resource)) {
			if (in == null) {
				problem = "absent";
			} else {
				try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
					JsonObject root = JsonParser.parseReader(reader).getAsJsonObject();
					type = TentType.parse(TentType.JUNGLE, id, french, english, root);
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
		if (type == null) {
			MISSING.add(id + " (" + problem + ")");
			type = TentType.parse(TentType.JUNGLE, id, french, english, JsonParser.parseString(fallbackJson(n)).getAsJsonObject());
		}
		return type.withGender(n.masculine(), n.plural());
	}
}
