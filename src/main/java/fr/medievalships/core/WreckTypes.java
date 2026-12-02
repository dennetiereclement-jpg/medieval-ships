package fr.medievalships.core;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The ship wrecks (1.38.0): a fixed list of the twenty ships of the mod ({@link #SHIPS}, in the order of {@code Ships.ALL})
 * times four variants ({@link Variant}: classic, sunken, jungle, and cursed in the necrotic violet of the necromantic
 * decorations), plus the wrecks of the two ghost ships ({@link #GHOSTS}): 82 {@link TentType}s of their own family
 * ({@link TentType#WRECK}), registered from this list (block, item {@code medievalships:epave_<ship>_<variant>} or
 * {@code epave_<ghost>}, tab "Épaves de navires").
 *
 * <p>A wreck is drawn from its ship's own model ({@code models/entity/<ship>.bbmodel}, never copied) changed by the ship's
 * geometric patch ({@code wreck/<ship>.patch.json}, written by {@code tools/wreck/}: elements removed and added, posed
 * bones, the wreck's resting pose), with textures computed from the ship's own by {@link WreckTexture}. Its descriptor
 * ({@code assets/medievalships/wreck/<id>.json}, the format of the props plus {@code "ship"}, {@code "variant"},
 * {@code "patch"} and the compact collision boxes {@code "colliders_q"}) is written by the same tools. The four
 * variants of a ship share one geometry and one pose: only their {@code only_<variant>_*} bones and their textures differ.
 *
 * <p>A wreck whose descriptor or patch is not there yet (its ship's generator has not been run) is registered all the
 * same, with a default envelope and no collision, and listed by {@link #missing()}: its item exists, but placing it is
 * refused with a French message ({@link #unavailable}).
 */
public final class WreckTypes {
	/** The folder of the descriptors and patches under {@code assets/medievalships/}. */
	public static final String FOLDER = TentType.WRECK;

	/**
	 * The variants: the id suffix, the bone key ({@code only_<key>_*}), the French and English labels, and for the cursed
	 * one the necromantic variant whose colours it takes (the necrotic violet: crystals, veins, flames, particles).
	 * {@link #FANTOME} is the look of the two ghost ships' wrecks, not one of the four.
	 */
	public enum Variant {
		CLASSIQUE("classique", "classique", "Classic", null),
		SOUS_MARINE("sous_marine", "sous-marine", "Sunken", null),
		JUNGLE("jungle", "jungle", "Jungle", null),
		MAUDITE("maudite", "maudite", "Cursed", NecroTypes.Variant.NECROTIQUE),
		FANTOME("fantome", "fantôme", "Ghost", null);

		private final String key, french, english;
		private final NecroTypes.Variant curse;

		Variant(String key, String french, String english, NecroTypes.Variant curse) {
			this.key = key;
			this.french = french;
			this.english = english;
			this.curse = curse;
		}

		/** The id suffix ({@code epave_<ship>_<key>}), the descriptor's {@code "variant"} and the bone key ({@code only_<key>_*}). */
		public String key() {
			return key;
		}

		/** The French label: "classique", "sous-marine", "jungle", "maudite", "fantôme". */
		public String french() {
			return french;
		}

		public String english() {
			return english;
		}

		/** The cursed variant? */
		public boolean cursed() {
			return curse != null;
		}

		/** The necromantic variant whose colours the cursed variant takes (the necrotic one), or null. */
		public NecroTypes.Variant curse() {
			return curse;
		}

		/** The main colour of the cursed variant (RGB: veins, crystals, flames: the necrotic violet), else 0. */
		public int primary() {
			return curse == null ? 0 : curse.primary();
		}

		/** The variant of a key (any case), or null. */
		public static Variant byKey(String s) {
			for (Variant v : values()) {
				if (v.key.equalsIgnoreCase(s)) {
					return v;
				}
			}
			return null;
		}
	}

	/** The four variants of a ship, in the order of the tab: classic, sunken, jungle, cursed. */
	public static final List<Variant> VARIANTS = List.of(Variant.CLASSIQUE, Variant.SOUS_MARINE, Variant.JUNGLE, Variant.MAUDITE);

	/**
	 * The group of variants a bone may belong to besides a single variant: {@code only_seche_*} (every variant out of the
	 * water: all but the sunken one, the ghost included). A bone key is matched longest first.
	 */
	public static final String GROUP_DRY = "seche";

	/**
	 * The keys of the cursed variants of the first drafts (seven variants, until the four colours were dropped for the
	 * necrotic one alone): a bone {@code only_maudite_sang_*}, {@code only_maudite_impie_*} or {@code only_maudite_spectral_*}
	 * left in an older patch is drawn by no variant, {@code only_maudite_necrotique_*} by the cursed one.
	 */
	static final List<String> RETIRED = List.of("maudite_sang", "maudite_impie", "maudite_spectral");
	static final String NECROTIC_ALIAS = "maudite_necrotique";

	/**
	 * One of the twenty ships: its id (the ship's, {@code Ships.ALL}), its French name (the ship type's, as in "Épave de grand
	 * galion"), its English name ("Great Galleon Wreck"), and the agreed envelope used while its descriptor is missing (width
	 * x, height y, depth z, in blocks).
	 */
	public record Ship(String id, String french, String english, double width, double height, double depth) {
		/** The id of its wreck in a variant: {@code epave_<id>_<suffix>}. */
		public String wreckId(Variant v) {
			return "epave_" + id + "_" + v.key();
		}

		/** The model the wreck is drawn from: the ship's own, relative to {@code assets/medievalships/}. */
		public String model() {
			return "models/entity/" + id + ".bbmodel";
		}

		/** Its geometric patch, relative to {@code assets/medievalships/}. */
		public String patch() {
			return FOLDER + "/" + id + ".patch.json";
		}

		/** "épave de grand galion (classique)", "épave de grand galion (maudite)" (lower case first letter, like the props). */
		public String frenchName(Variant v) {
			return "épave de " + french + " (" + v.french() + ")";
		}

		/** "Great Galleon Wreck (Classic)", "Great Galleon Wreck (Cursed)". */
		public String englishName(Variant v) {
			return english + " Wreck (" + v.english() + ")";
		}
	}

	/** The twenty ships, in the order of {@code Ships.ALL} (the tab is sorted ship by ship). */
	public static final List<Ship> SHIPS = List.of(
			new Ship("galley", "galère", "Medieval Galley", 6, 9, 22),
			new Ship("galleon", "grand galion", "Great Galleon", 12, 26, 44),
			new Ship("warship", "grand vaisseau de guerre", "Great Warship", 18, 36, 72),
			new Ship("medieval_galley", "galère rouge", "Red Medieval Galley", 8, 12, 28),
			new Ship("steam_paddleboat", "bateau à roue à vapeur", "Steam Paddleboat", 10, 10, 26),
			new Ship("elven_sailboat", "voilier elfique", "Elven Sailboat", 8, 16, 30),
			new Ship("steampunk_airship", "dirigeable steampunk", "Steampunk Airship", 12, 12, 34),
			new Ship("nautilus", "Nautilus", "Nautilus", 14, 14, 90),
			new Ship("old_corsair", "Vieux Corsaire", "Old Corsair", 14, 32, 60),
			new Ship("sky_leviathan", "Léviathan des Cieux", "Sky Leviathan", 30, 26, 70),
			new Ship("crystal_airship", "Grand Dirigeable de Cristal", "Crystal Airship", 30, 30, 76),
			new Ship("rustic_skiff", "Navire Volant Rustique", "Rustic Skyskiff", 20, 16, 46),
			new Ship("dragon_junk", "Jonque du Dragon", "Dragon Junk", 16, 22, 50),
			new Ship("hot_air_balloon", "montgolfière steampunk", "Steampunk Hot-Air Balloon", 10, 16, 12),
			new Ship("blue_frigate", "grand navire aux voiles bleues", "Blue-Sailed Frigate", 14, 30, 58),
			new Ship("rowboat", "petite barque", "Rowboat", 3, 2, 7),
			new Ship("trade_sloop", "petit voilier de commerce", "Trade Sloop", 8, 14, 24),
			new Ship("royal_lion_ship", "navire royal au lion", "Royal Lion Ship", 16, 32, 62),
			new Ship("fortress_ship", "navire forteresse", "Fortress Ship", 16, 32, 62),
			new Ship("gear_steamship", "navire à vapeur à engrenages", "Gear Steamship", 16, 28, 58));

	/**
	 * The wreck of a ghost ship: its id ({@code epave_<ghost>}), the ghost ship's id (its texture and emissive mask, those of
	 * {@code GhostShips}), the ship whose wreck geometry it shares (the red galley's, the trade sloop's) and its names.
	 */
	public record Ghost(String ghost, String base, String french, String english) {
		public String wreckId() {
			return "epave_" + ghost;
		}

		public String frenchName() {
			return "épave de " + french;
		}

		public String englishName() {
			return english + " Wreck";
		}
	}

	/** The two ghost ships' wrecks: the geometry of the red galley's and of the trade sloop's, the ghost's spectral look. */
	public static final List<Ghost> GHOSTS = List.of(new Ghost("ghost_viking", "medieval_galley", "drakkar fantôme", "Ghost Viking Ship"),
			new Ghost("ghost_sloop", "trade_sloop", "sloop fantôme", "Ghost Sloop"));

	/** Number of wrecks: 20 ships x 4 variants + 2 ghost ships = 82. */
	public static final int COUNT = 82;

	private static final List<String> MISSING = Collections.synchronizedList(new ArrayList<>());
	private static final Map<TentType, Ship> SHIP_OF = new IdentityHashMap<>();
	private static final Map<TentType, Variant> VARIANT_OF = new IdentityHashMap<>();
	private static final Map<TentType, Ghost> GHOST_OF = new IdentityHashMap<>();
	private static final Map<TentType, Boolean> AVAILABLE = new IdentityHashMap<>();
	/** The first wreck read of each ship (its collision boxes, shared by the other variants). */
	private static final Map<String, TentType> FIRST_OF_SHIP = new HashMap<>();

	/** The 82 wrecks: each ship in turn in its four variants, then the two ghost ships' wrecks. */
	public static final List<TentType> ALL;

	static {
		List<TentType> all = new ArrayList<>();
		for (Ship s : SHIPS) {
			for (Variant v : VARIANTS) {
				TentType t = load(s, v, null);
				SHIP_OF.put(t, s);
				VARIANT_OF.put(t, v);
				all.add(t);
			}
		}
		for (Ghost g : GHOSTS) {
			Ship base = ship(g.base());
			TentType t = load(base, Variant.FANTOME, g);
			SHIP_OF.put(t, base);
			VARIANT_OF.put(t, Variant.FANTOME);
			GHOST_OF.put(t, g);
			all.add(t);
		}
		ALL = List.copyOf(all);
	}

	private WreckTypes() {
	}

	/** The wrecks whose descriptor or patch was missing or broken at start-up ("epave_x_y (absent)"), empty when all were read. */
	public static List<String> missing() {
		synchronized (MISSING) {
			return List.copyOf(MISSING);
		}
	}

	/** Is this prop one of the wrecks? */
	public static boolean contains(TentType t) {
		return t != null && SHIP_OF.containsKey(t);
	}

	/** May this wreck be placed (its descriptor and its patch were read)? False for any other prop. */
	public static boolean available(TentType t) {
		return t != null && Boolean.TRUE.equals(AVAILABLE.get(t));
	}

	/**
	 * Why a wreck cannot be placed yet (French, for the player), or null when it can: its ship's geometric patch has not
	 * been generated yet.
	 */
	public static String unavailable(TentType t) {
		if (!contains(t) || available(t)) {
			return null;
		}
		Ship s = shipOf(t);
		return capitalize(t.frenchName()) + " n'est pas encore disponible : la géométrie de l'épave de ce navire ("
				+ s.patch() + ") n'a pas encore été générée. L'objet existe, il ne peut pas encore être posé.";
	}

	/** The ship of a wreck (the base ship for a ghost ship's wreck), or null. */
	public static Ship shipOf(TentType t) {
		return t == null ? null : SHIP_OF.get(t);
	}

	/** The variant of a wreck ({@link Variant#FANTOME} for a ghost ship's), or null. */
	public static Variant variantOf(TentType t) {
		return t == null ? null : VARIANT_OF.get(t);
	}

	/** The ghost ship of a ghost ship's wreck, or null. */
	public static Ghost ghostOf(TentType t) {
		return t == null ? null : GHOST_OF.get(t);
	}

	/** The ship of an id ({@code "galleon"}), or null. */
	public static Ship ship(String id) {
		for (Ship s : SHIPS) {
			if (s.id().equals(id)) {
				return s;
			}
		}
		return null;
	}

	/** The wreck of a ship id in a variant, or null. */
	public static TentType get(String ship, Variant v) {
		for (TentType t : ALL) {
			if (SHIP_OF.get(t).id().equals(ship) && VARIANT_OF.get(t) == v) {
				return t;
			}
		}
		return null;
	}

	/** The four wrecks of a ship (empty for an unknown id), in the order of {@link #VARIANTS}. */
	public static List<TentType> ofShip(String ship) {
		List<TentType> out = new ArrayList<>();
		for (TentType t : ALL) {
			if (SHIP_OF.get(t).id().equals(ship) && VARIANT_OF.get(t) != Variant.FANTOME) {
				out.add(t);
			}
		}
		return List.copyOf(out);
	}

	/**
	 * The wreck of an id ({@code "medievalships:"} optional, any case), with or without its {@code epave_} prefix, or null.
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
			if (t.id().equals(s) || t.id().equals("epave_" + s)) {
				return t;
			}
		}
		return null;
	}

	/**
	 * The variant (or group of variants) a bone of a wreck belongs to: {@code only_<key>_<name>} (or {@code only_<key>}),
	 * the key matched longest first among the four variants, {@code fantome}, the group {@link #GROUP_DRY} and the
	 * {@link #RETIRED} keys ({@code maudite_necrotique} read as {@code maudite}); null for any other name (a bone every
	 * variant draws). Returned: the key.
	 */
	public static String onlyKey(String bone) {
		if (bone == null || !bone.startsWith("only_")) {
			return null;
		}
		String rest = bone.substring("only_".length());
		String best = null;
		for (String k : KEYS) {
			if ((rest.equals(k) || rest.startsWith(k + "_")) && (best == null || k.length() > best.length())) {
				best = k;
			}
		}
		return NECROTIC_ALIAS.equals(best) ? Variant.MAUDITE.key() : best;
	}

	private static final List<String> KEYS;

	static {
		List<String> keys = new ArrayList<>();
		for (Variant v : Variant.values()) {
			keys.add(v.key());
		}
		keys.add(GROUP_DRY);
		keys.addAll(RETIRED);
		keys.add(NECROTIC_ALIAS);
		KEYS = List.copyOf(keys);
	}

	/**
	 * Is a bone of a wreck drawn for a variant? Every bone is, but the {@code only_*} bones of other variants or groups (and
	 * those of the {@link #RETIRED} cursed colours, drawn by none).
	 */
	public static boolean shownFor(String bone, Variant v) {
		String k = onlyKey(bone);
		if (k == null) {
			return true;
		}
		if (k.equals(GROUP_DRY)) {
			return v != Variant.SOUS_MARINE;
		}
		return k.equals(v.key());
	}

	/**
	 * The default envelope of a wreck whose descriptor or patch is missing (the agreed size, centred on the anchor, on the
	 * ground, no collision box).
	 */
	public static String fallbackJson(Ship s, Variant v) {
		double hx = s.width() / 2, hz = s.depth() / 2;
		return String.format(Locale.ROOT, "{\"model\": \"%s\", \"texture\": \"textures/entity/%s.png\", \"decor\": null, \"extent\": [%.3f, 0.0, %.3f, %.3f, %.3f, %.3f],"
				+ " \"colliders\": [], \"light\": 0, \"ship\": \"%s\", \"variant\": \"%s\", \"patch\": \"%s\"}", s.model(), s.id(), -hx, -hz, hx,
				s.height(), hz, s.id(), v.key(), s.patch());
	}

	private static final Map<String, Map<String, double[]>> SPOTS = new java.util.concurrent.ConcurrentHashMap<>();

	/**
	 * The named spots of a wreck's descriptor ({@code "spots": {"trou_dehors": [x, y, z], ...}}, prop-local blocks facing
	 * south, written by {@code tools/wreck/}): where the in-game test walks on the deck and enters the hold. Empty when there
	 * are none or for a wreck not generated yet.
	 */
	public static Map<String, double[]> spots(TentType t) {
		if (!contains(t)) {
			return Map.of();
		}
		return SPOTS.computeIfAbsent(t.id(), id -> {
			Map<String, double[]> out = new java.util.LinkedHashMap<>();
			try (InputStream in = TentType.class.getResourceAsStream("/assets/medievalships/" + FOLDER + "/" + id + ".json")) {
				if (in != null) {
					try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
						JsonObject root = JsonParser.parseReader(reader).getAsJsonObject();
						if (root.has("spots") && root.get("spots").isJsonObject()) {
							for (Map.Entry<String, com.google.gson.JsonElement> e : root.getAsJsonObject("spots").entrySet()) {
								com.google.gson.JsonArray a = e.getValue().getAsJsonArray();
								out.put(e.getKey(), new double[] {a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble()});
							}
						}
					}
				}
			} catch (Exception e) {
				// no spots
			}
			return Map.copyOf(out);
		});
	}

	/** Does a resource of the mod exist on the class path ({@code assets/medievalships/<path>})? */
	static boolean exists(String path) {
		URL u = TentType.class.getResource("/assets/medievalships/" + path);
		return u != null;
	}

	/**
	 * Reads {@code /assets/medievalships/wreck/<id>.json}; a missing, unreadable or invalid file, or a missing patch, gives
	 * the {@link #fallbackJson default envelope} and is listed by {@link #missing()}. The collision boxes of a ship are read
	 * once and shared by its four variants (and its ghost's wreck).
	 */
	static TentType load(Ship s, Variant v, Ghost ghost) {
		String id = ghost != null ? ghost.wreckId() : s.wreckId(v);
		String french = ghost != null ? ghost.frenchName() : s.frenchName(v);
		String english = ghost != null ? ghost.englishName() : s.englishName(v);
		String resource = "/assets/medievalships/" + FOLDER + "/" + id + ".json";
		TentType type = null;
		String problem = null;
		try (InputStream in = TentType.class.getResourceAsStream(resource)) {
			if (in == null) {
				problem = "descripteur absent";
			} else if (!exists(s.patch())) {
				problem = "patch absent : " + s.patch();
			} else {
				try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
					JsonObject root = JsonParser.parseReader(reader).getAsJsonObject();
					TentType first = FIRST_OF_SHIP.get(s.id());
					if (first != null) {
						root.remove("colliders_q"); // the same boxes as the ship's other variants: shared below
						root.remove("colliders");
					}
					type = TentType.parse(TentType.WRECK, id, french, english, root);
					if (first != null) {
						type.shareColliders(first);
					}
					TentType.Box e = type.extent();
					if (!(e.width() > 0) || !(e.height() > 0) || !(e.depth() > 0)) {
						problem = "enveloppe vide";
						type = null;
					} else if (first == null) {
						FIRST_OF_SHIP.put(s.id(), type);
					}
				}
			}
		} catch (Exception e) {
			problem = "illisible : " + e.getClass().getSimpleName() + (e.getMessage() == null ? "" : " " + e.getMessage());
			type = null;
		}
		boolean ok = type != null;
		if (!ok) {
			MISSING.add(id + " (" + problem + ")");
			type = TentType.parse(TentType.WRECK, id, french, english, JsonParser.parseString(fallbackJson(s, v)).getAsJsonObject());
		}
		AVAILABLE.put(type, ok);
		return type.withGender(false, false);
	}

	private static String capitalize(String s) {
		return s.isEmpty() ? s : Character.toUpperCase(s.charAt(0)) + s.substring(1);
	}
}
