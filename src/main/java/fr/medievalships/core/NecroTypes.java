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
 * The necromantic decorations: a fixed list of forty decorations ({@link #NAMES}, the twenty of 1.36.0 in the order of
 * their reference sheet, then the twenty of 1.37.0 in the order of theirs) times four variants ({@link Variant}: necrotic
 * violet, blood red, unholy green, spectral turquoise), one {@link TentType} each (160), of their own family
 * ({@link TentType#NECRO}, a family of decorations: same block, placement, collisions, persistence and commands as the
 * street decorations), registered automatically from this list (block, item {@code medievalships:necro_<name>_<variant>},
 * tab "Décorations nécromantiques" and, 1.37.0, one tab per variant).
 *
 * <p>Each one is read from its descriptor {@code assets/medievalships/necro/necro_<name>_<variant>.json} (the format of the
 * decorations: model, texture, extent, colliders, light, optional ladders), written by the model generators of
 * {@code tools/necro/}. The four variants of a decoration share ONE model ({@code models/entity/necro_<name>.bbmodel},
 * loaded once by the client) and each draws its own atlas ({@code textures/entity/necro_<group>_<variant>.png}, the atlas
 * of the decoration's modelling group, a to c for 1.36.0, d to f for 1.37.0, and of the variant). A missing or broken
 * descriptor never stops the mod: the decoration is registered all the same with a default envelope ({@link #fallbackJson}:
 * the agreed size, no collision) and listed by {@link #missing()} (the server logs a warning for each).
 *
 * <p>A shared model may hold bones of one variant only: {@code only_<variant>_<name>} (e.g. {@code only_impie_mousse}, the
 * unholy variant's moss), drawn for that variant and hidden for the three others ({@link #shownFor}); the variant is the
 * descriptor's {@code "variant"}, else the id's suffix ({@link #look}). The model stays loaded and baked once.
 */
public final class NecroTypes {
	/**
	 * The four variants (id suffix, French and English labels) and their colours: the primary one (crystals, veins, glows,
	 * particles) and the secondary one (the dark of the particles: smoke, dust, fading motes), RGB.
	 */
	public enum Variant {
		NECROTIQUE("necrotique", "nécrotique", "Necrotic", 0x9B3BFF, 0x1A0826),
		SANG("sang", "sang", "Blood", 0xC0121E, 0x3A0306),
		IMPIE("impie", "impie", "Unholy", 0x66D42A, 0x1C3A08),
		SPECTRAL("spectral", "spectral", "Spectral", 0x35E6D8, 0xC8FFF9);

		private final String suffix, french, english;
		private final int primary, secondary;

		Variant(String suffix, String french, String english, int primary, int secondary) {
			this.suffix = suffix;
			this.french = french;
			this.english = english;
			this.primary = primary;
			this.secondary = secondary;
		}

		/** The id suffix ({@code necro_<name>_<suffix>}) and the descriptor's {@code "variant"}. */
		public String suffix() {
			return suffix;
		}

		/** The French label, as in "Crâne géant (sang)". */
		public String french() {
			return french;
		}

		/** The English label, as in "Giant Skull (Blood)". */
		public String english() {
			return english;
		}

		/** The variant's main colour (RGB): its crystals, veins and glows, the colour of its particles. */
		public int primary() {
			return primary;
		}

		/** The variant's dark colour (RGB): smoke, dust and the fading end of its particles. */
		public int secondary() {
			return secondary;
		}

		/** The variant of an id suffix (any case), or null. */
		public static Variant bySuffix(String s) {
			for (Variant v : values()) {
				if (v.suffix.equalsIgnoreCase(s)) {
					return v;
				}
			}
			return null;
		}
	}

	/**
	 * One of the forty decorations: its key ({@code necro_<key>_<variant>}), its French and English names, the gender and
	 * number of its French name ("posé", "posée", "posés", "posées"), its modelling group (1.36.0: {@code 'a'} crystals and
	 * magic, {@code 'b'} bones, {@code 'c'} corrupted nature and ruins; 1.37.0: {@code 'd'} wood and camp, {@code 'e'}
	 * graves and steles, {@code 'f'} monuments and rituals: the atlas {@code necro_<group>_<variant>.png}) and the agreed
	 * envelope used when its descriptor is missing (width x, height y, depth z, in blocks; the anchor's light).
	 */
	public record Name(String key, String french, String english, boolean masculine, boolean plural, char group, double width, double height,
			double depth, int light) {
		/** The id of this decoration in a variant: {@code necro_<key>_<suffix>}. */
		public String id(Variant v) {
			return "necro_" + key + "_" + v.suffix();
		}

		/** The model all four variants share, relative to {@code assets/medievalships/}. */
		public String model() {
			return "models/entity/necro_" + key + ".bbmodel";
		}

		/** The atlas of a variant: the group's, {@code textures/entity/necro_<group>_<variant>.png}. */
		public String texture(Variant v) {
			return "textures/entity/necro_" + group + "_" + v.suffix() + ".png";
		}

		/** The French name of a variant (lower case, as {@link TentType#frenchName()}): "crâne géant (sang)". */
		public String frenchName(Variant v) {
			return french + " (" + v.french() + ")";
		}

		/** The English name of a variant: "Giant Skull (Blood)". */
		public String englishName(Variant v) {
			return english + " (" + v.english() + ")";
		}
	}

	/**
	 * The forty decorations: the twenty of 1.36.0 in the order of their reference sheet (1 to 20), then the twenty of
	 * 1.37.0 in the order of theirs (21 to 40; groups d, e, f).
	 */
	public static final List<Name> NAMES = List.of(
			new Name("cristal_geant", "cristal géant", "Giant Crystal", true, false, 'a', 2, 4, 2, 10),
			new Name("amas_cristaux", "amas de cristaux", "Crystal Cluster", true, false, 'a', 3, 3, 3, 9),
			new Name("cristaux_flottants", "cristaux flottants", "Floating Crystals", true, true, 'a', 2, 3.5, 2, 9),
			new Name("obelisque", "obélisque", "Obelisk", true, false, 'a', 2, 5, 2, 8),
			new Name("fissure", "fissure lumineuse", "Glowing Rift", false, false, 'a', 4, 0.3, 3, 9),
			new Name("racines", "racines tordues", "Twisted Roots", false, true, 'c', 4, 1.5, 4, 5),
			new Name("crane_geant", "crâne géant", "Giant Skull", true, false, 'b', 4, 4, 4, 6),
			new Name("crane_dragon", "crâne de dragon", "Dragon Skull", true, false, 'b', 6, 3, 4, 6),
			new Name("cage_thoracique", "cage thoracique", "Ribcage", false, false, 'b', 7, 4, 4, 5),
			new Name("main_squelettique", "main squelettique", "Skeletal Hand", false, false, 'b', 3, 4, 3, 4),
			new Name("monticule_ossements", "monticule d'ossements", "Bone Pile", true, false, 'b', 4, 2, 3, 4),
			new Name("colonne_vertebrale", "colonne vertébrale", "Giant Spine", false, false, 'b', 6, 3, 2, 4),
			new Name("arbre_mort", "arbre mort", "Dead Tree", true, false, 'c', 5, 6, 5, 5),
			new Name("champignons", "champignons lumineux", "Glowing Mushrooms", true, true, 'a', 3, 3, 3, 9),
			new Name("plante", "plante griffue", "Clawed Plant", false, false, 'a', 2, 2, 2, 7),
			new Name("oeufs", "œufs de corruption", "Corruption Eggs", true, true, 'a', 3, 1.5, 3, 8),
			new Name("statue", "statue encapuchonnée", "Hooded Statue", false, false, 'c', 2, 4, 2, 4),
			new Name("sarcophage", "sarcophage ouvert", "Open Sarcophagus", true, false, 'c', 3, 2, 2, 10),
			new Name("puits", "puits maudit", "Cursed Well", true, false, 'c', 3, 4, 3, 8),
			new Name("arche", "arche en ruine", "Ruined Arch", false, false, 'c', 4, 5, 2, 5),
			// 1.37.0: the twenty of the second sheet
			new Name("charrette_brisee", "charrette brisée", "Broken Cart", false, false, 'd', 4.5, 2.5, 2.5, 3),
			new Name("camp_abandonne", "camp abandonné", "Abandoned Camp", true, false, 'd', 4.5, 3, 4, 4),
			new Name("statue_gardien", "statue du gardien", "Guardian Statue", false, false, 'f', 2.5, 4.5, 2.5, 8),
			new Name("autel_sacrificiel", "autel sacrificiel", "Sacrificial Altar", true, false, 'f', 4, 2.5, 2.5, 7),
			new Name("ensemble_tombes", "ensemble de tombes", "Set of Graves", true, false, 'e', 4, 3, 2, 4),
			new Name("panneau_funeraire", "panneau funéraire", "Funeral Signpost", true, false, 'd', 2.5, 3, 1, 3),
			new Name("caisses_eventrees", "caisses éventrées", "Gutted Crates", false, true, 'd', 4, 2.5, 3, 3),
			new Name("petit_mausolee", "petit mausolée", "Small Mausoleum", true, false, 'f', 4, 4.5, 4, 6),
			new Name("stele_necromancienne", "stèle nécromancienne", "Necromancer Stele", false, false, 'e', 3.5, 3.5, 1.5, 6),
			new Name("groupement_tombes", "groupement de tombes", "Cluster of Graves", true, false, 'e', 4.5, 3, 2.5, 4),
			new Name("groupement_bougies", "groupement de bougies", "Cluster of Candles", true, false, 'd', 3.5, 2, 3, 10),
			new Name("potence", "potence", "Gallows", false, false, 'd', 4, 4, 2, 3),
			new Name("sarcophage_entrouvert", "sarcophage entrouvert", "Ajar Sarcophagus", true, false, 'f', 3.5, 1.8, 2, 8),
			new Name("table_necromantique", "table nécromantique", "Necromantic Table", false, false, 'd', 3.5, 2, 2, 8),
			new Name("trone_ruine", "trône en ruine", "Ruined Throne", true, false, 'f', 3, 3.5, 3, 5),
			new Name("cercle_rituel", "cercle rituel brisé", "Broken Ritual Circle", true, false, 'f', 5, 1.5, 5, 9),
			new Name("tombe_effondree", "tombe effondrée", "Collapsed Grave", false, false, 'e', 4, 2, 3, 4),
			new Name("ensemble_steles", "ensemble de stèles", "Set of Steles", true, false, 'e', 5, 3.5, 2, 6),
			new Name("tombes_niche", "tombes à niche", "Niche Tombs", false, true, 'e', 5, 3, 1.5, 8),
			new Name("tombe_monumentale", "tombe monumentale", "Monumental Tomb", false, false, 'e', 4, 3, 2.5, 6));

	/** How many of {@link #NAMES} came with 1.36.0 (the first ones); the others came with 1.37.0. */
	public static final int NAMES_136 = 20;

	/** The four variants, in the order of the tab: necrotic, blood, unholy, spectral. */
	public static final List<Variant> VARIANTS = List.of(Variant.values());

	/** Number of decorations: {@code NAMES.size() * VARIANTS.size()} = 160 (80 of 1.36.0, 80 of 1.37.0). */
	public static final int COUNT = 160;

	/** The descriptors that were missing or broken (id and why), their decoration registered with the default envelope. */
	private static final List<String> MISSING = Collections.synchronizedList(new ArrayList<>());
	private static final Map<TentType, Name> NAME_OF = new IdentityHashMap<>();
	private static final Map<TentType, Variant> VARIANT_OF = new IdentityHashMap<>();
	/** The variant each descriptor names ({@code "variant"}), by id: the {@code only_<variant>_*} bones it shows. */
	private static final Map<String, Variant> LOOK_BY_ID = new java.util.HashMap<>();

	/** The 160 decorations: each name in turn, in its four variants (necrotic, blood, unholy, spectral). */
	public static final List<TentType> ALL;

	static {
		List<TentType> all = new ArrayList<>();
		for (Name n : NAMES) {
			for (Variant v : VARIANTS) {
				TentType t = load(n, v);
				NAME_OF.put(t, n);
				VARIANT_OF.put(t, v);
				all.add(t);
			}
		}
		ALL = List.copyOf(all);
	}

	private NecroTypes() {
	}

	/** The descriptors missing or broken at start-up ("necro_x_y (absent)"), empty when every one was read. */
	public static List<String> missing() {
		synchronized (MISSING) {
			return List.copyOf(MISSING);
		}
	}

	/** Is this prop one of the necromantic decorations? */
	public static boolean contains(TentType t) {
		return t != null && NAME_OF.containsKey(t);
	}

	/** The decoration (name) of a necromantic decoration, or null. */
	public static Name nameOf(TentType t) {
		return t == null ? null : NAME_OF.get(t);
	}

	/** The variant of a necromantic decoration, or null. */
	public static Variant variantOf(TentType t) {
		return t == null ? null : VARIANT_OF.get(t);
	}

	/**
	 * The variant a decoration is drawn as (which {@code only_<variant>_*} bones of its shared model it shows): its
	 * descriptor's {@code "variant"} when it names one of the four, else its id's suffix ({@link #variantOf}); null for a
	 * prop that is not a necromantic decoration.
	 */
	public static Variant look(TentType t) {
		Variant v = variantOf(t);
		return v == null ? null : LOOK_BY_ID.getOrDefault(t.id(), v);
	}

	/**
	 * The variant a bone of a shared model belongs to: {@code only_<variant>_<name>} (or just {@code only_<variant>}) gives
	 * that variant, any other name null (a bone of every variant).
	 */
	public static Variant onlyVariant(String bone) {
		if (bone == null || !bone.startsWith("only_")) {
			return null;
		}
		String rest = bone.substring("only_".length());
		for (Variant v : Variant.values()) {
			if (rest.equals(v.suffix()) || rest.startsWith(v.suffix() + "_")) {
				return v;
			}
		}
		return null;
	}

	/** Is a bone of a shared model drawn for a variant? Every bone is, but the {@code only_<other variant>_*} ones. */
	public static boolean shownFor(String bone, Variant v) {
		Variant only = onlyVariant(bone);
		return only == null || only == v;
	}

	/** The decorations of a variant, in the order of {@link #NAMES} (the forty of its tab, 1.37.0). */
	public static List<TentType> ofVariant(Variant v) {
		List<TentType> out = new ArrayList<>();
		for (TentType t : ALL) {
			if (VARIANT_OF.get(t) == v) {
				out.add(t);
			}
		}
		return List.copyOf(out);
	}

	/** The decoration of a key ({@code "crane_geant"}) in a variant, or null. */
	public static TentType get(String key, Variant v) {
		for (TentType t : ALL) {
			Name n = NAME_OF.get(t);
			if (n.key().equals(key) && VARIANT_OF.get(t) == v) {
				return t;
			}
		}
		return null;
	}

	/** The name of a key ({@code "crane_geant"}), or null. */
	public static Name name(String key) {
		for (Name n : NAMES) {
			if (n.key().equals(key)) {
				return n;
			}
		}
		return null;
	}

	/**
	 * The decoration of an id ({@code "medievalships:"} optional, any case), or of the id without its {@code necro_} prefix,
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
			if (t.id().equals(s) || t.id().equals("necro_" + s)) {
				return t;
			}
		}
		return null;
	}

	/**
	 * The default envelope of a decoration whose descriptor is missing or broken (the agreed size of the brief, centred on
	 * the anchor, on the ground, no collision box: nothing invisible stands in the way), with the shared model and the
	 * variant's atlas.
	 */
	public static String fallbackJson(Name n, Variant v) {
		double hx = n.width() / 2, hz = n.depth() / 2;
		return String.format(Locale.ROOT, "{\"model\": \"%s\", \"texture\": \"%s\", \"decor\": null, \"extent\": [%.3f, 0.0, %.3f, %.3f, %.3f, %.3f],"
				+ " \"colliders\": [], \"light\": %d, \"variant\": \"%s\", \"group\": \"%c\"}", n.model(), n.texture(v), -hx, -hz, hx, n.height(), hz,
				n.light(), v.suffix(), n.group());
	}

	/**
	 * Reads {@code /assets/medievalships/necro/<id>.json} from the class path; a missing, unreadable or invalid file gives
	 * the {@link #fallbackJson default envelope} and is listed by {@link #missing()}.
	 */
	static TentType load(Name n, Variant v) {
		String id = n.id(v);
		String resource = "/assets/medievalships/" + TentType.NECRO + "/" + id + ".json";
		TentType type = null;
		String problem = null;
		try (InputStream in = TentType.class.getResourceAsStream(resource)) {
			if (in == null) {
				problem = "absent";
			} else {
				try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
					JsonObject root = JsonParser.parseReader(reader).getAsJsonObject();
					type = TentType.parse(TentType.NECRO, id, n.frenchName(v), n.englishName(v), root);
					Variant look = root.has("variant") && root.get("variant").isJsonPrimitive() ? Variant.bySuffix(root.get("variant").getAsString().trim())
							: null;
					if (look != null) {
						LOOK_BY_ID.put(id, look);
					}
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
			type = TentType.parse(TentType.NECRO, id, n.frenchName(v), n.englishName(v), JsonParser.parseString(fallbackJson(n, v)).getAsJsonObject());
		}
		return type.withGender(n.masculine(), n.plural());
	}
}
