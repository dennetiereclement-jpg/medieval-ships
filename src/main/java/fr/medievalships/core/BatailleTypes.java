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
 * The battlefield decorations (« Champ de bataille »), in two series of thirty, each in the order of its reference sheet
 * ({@link #NAMES}): 1.39.0, twenty decorations (destroyed carts, torn tents, ruins, a military campfire, graves, a burning
 * wreckage, a destroyed siege engine...) then ten modular elements (a broken wheel, stakes, a charred beam, rubble, a torn
 * canvas, a shield, a sword, a helmet, broken crates); 1.40.0, the siege (series 2): twenty decorations (trebuchets, a
 * ballista, siege towers, a battering ram, great tents, a field forge, a repair workshop, stockpiles, palisades, a broken
 * siege wall, a destroyed fortress gate, a victory flag, a forward camp) then ten modular elements (an engine wheel, stone
 * balls, a ballista bolt, a reinforced beam, a rope spool, a counterweight, a ladder, a palisade panel, a defensive stake).
 * Twelve of the first series and fifteen of the second come in six cloth colours ({@link Color}: dark red, dark blue,
 * military green, beige, black, dirty white): only their cloth changes (canvas, banners, ribbons, the cart's tarpaulin, the
 * shield's paint, the map's cloth, the ram's roof). 12 x 6 + 18 = 90 objects in the first series, 15 x 6 + 15 = 105 in the
 * second: {@value #COUNT}, one {@link TentType} each, of their own family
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
 * {@code fx_cartsmoke}; 1.40.0, {@code fx_spark}). 1.40.0: the siege engines have triggered animations
 * ({@link SiegeAnimation}, {@link #clips}, {@link #anims}: {@code /bataille anim}). A missing or broken descriptor never
 * stops the mod: the object is registered all the same with a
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
	 * One of the sixty: its key, its French and English names, the gender and number of its French name ("posé", "posée",
	 * "posés"), its modelling group (series 1: {@code 'a'} tents, canvas, banner; {@code 'b'} carts, siege engine, wheel,
	 * crates; {@code 'c'} stone, ruins, supplies, rack, rubble; {@code 'd'} fires, graves, weapons, beam; {@code 'e'}
	 * palisade, tower, barricade, stakes; series 2: {@code 'f'} trebuchets; {@code 'g'} ballista, ram and their parts;
	 * {@code 'h'} siege towers, ladder; {@code 'i'} great tents; {@code 'j'} forge, workshop, forward camp; {@code 'k'}
	 * stockpile, obstacles, palisade, flag and parts; {@code 'l'} scaffolding, wall, gate: the atlas
	 * {@code bataille_<group>_<colour>.png}), whether it comes in the six cloth colours, and the agreed envelope used when
	 * its descriptor is missing (width x, height y, depth z, in blocks; the anchor's light).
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

		/** Is it one of the ten modular elements of its series (21 to 30) rather than one of its twenty decorations? */
		public boolean element() {
			int i = NAMES.indexOf(this);
			return i >= 0 && i % PER_SERIES >= DECORATIONS;
		}

		/** Its series: 1 (1.39.0) or 2 (1.40.0, the siege). */
		public int series() {
			int i = NAMES.indexOf(this);
			return i < 0 ? 0 : i / PER_SERIES + 1;
		}

		/** Its number on its series' reference sheet (1 to 30). */
		public int number() {
			int i = NAMES.indexOf(this);
			return i < 0 ? 0 : i % PER_SERIES + 1;
		}
	}

	/**
	 * The sixty, series after series, each in the order of its reference sheet: its twenty decorations (1 to 20), then its
	 * ten modular elements (21 to 30). Series 1 (1.39.0) keeps its place and order: its ninety ids never change.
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
			new Name("caisses_detruites", "petit tas de caisses détruites", "Pile of Broken Crates", true, false, 'b', false, 1.8, 1.2, 1.4, 0),
			// ---- series 2 (1.40.0): the siege; the twenty decorations
			new Name("trebuchet", "trébuchet opérationnel", "Operational Trebuchet", true, false, 'f', true, 6, 7, 4, 0),
			new Name("trebuchet_endommage", "trébuchet endommagé", "Damaged Trebuchet", true, false, 'f', false, 6.5, 4.5, 4, 0),
			new Name("trebuchet_construction", "trébuchet en construction", "Trebuchet Under Construction", true, false, 'f', false, 6, 5, 4, 0),
			new Name("baliste", "baliste de siège", "Siege Ballista", false, false, 'g', false, 4, 2.2, 3.5, 0),
			new Name("tour_roulante", "tour de siège roulante", "Rolling Siege Tower", false, false, 'h', true, 4.5, 6.5, 4.5, 0),
			new Name("tour_mobile", "grande tour de siège mobile", "Great Mobile Siege Tower", false, false, 'h', true, 4.5, 7, 4.5, 0),
			new Name("belier", "bélier de siège", "Battering Ram", true, false, 'g', true, 5.5, 3.5, 3, 0),
			new Name("grand_camp", "grand camp de siège", "Great Siege Camp", true, false, 'i', true, 7, 5, 5, 0),
			new Name("tente_officier", "tente d'officier", "Officer's Tent", false, false, 'i', true, 5, 4.5, 4.5, 0),
			new Name("tente_arsenal", "tente d'arsenal", "Armoury Tent", false, false, 'i', true, 5.5, 4, 4, 0),
			new Name("forge_campagne", "forge de campagne", "Field Forge", false, false, 'j', true, 5, 3.5, 3.5, 13),
			new Name("atelier_reparation", "atelier de réparation", "Siege Repair Workshop", true, false, 'j', true, 5.5, 3.5, 3.5, 0),
			new Name("stock_projectiles", "stock de projectiles", "Ammunition Stockpile", true, false, 'k', true, 5, 2.8, 3, 0),
			new Name("obstacles_siege", "obstacles de siège", "Siege Obstacles", true, true, 'k', false, 6, 2, 2, 0),
			new Name("palissade_camp", "palissade de camp", "Camp Palisade", false, false, 'k', true, 6, 3.2, 1.2, 0),
			new Name("echafaudage_ruine", "échafaudage de ruine", "Ruin Scaffolding", true, false, 'l', false, 5.5, 5, 3, 0),
			new Name("mur_siege", "mur de siège brisé", "Broken Siege Wall", true, false, 'l', true, 6, 4, 2.5, 0),
			new Name("porte_forteresse", "porte de forteresse détruite", "Destroyed Fortress Gate", false, false, 'l', true, 6, 4.8, 2.5, 0),
			new Name("drapeau_victoire", "drapeau de victoire", "Victory Flag", true, false, 'k', true, 3.5, 4.5, 2, 0),
			new Name("campement_avance", "campement avancé", "Forward Camp", true, false, 'j', true, 5, 3.5, 3.5, 13),
			// the ten modular elements of series 2
			new Name("roue_engin", "roue d'engin de siège", "Siege Engine Wheel", false, false, 'g', false, 1.4, 1.4, 0.5, 0),
			new Name("grand_boulet", "grand boulet en pierre", "Large Stone Ball", true, false, 'f', false, 0.9, 0.9, 0.9, 0),
			new Name("tas_boulets", "tas de boulets", "Pile of Stone Balls", true, false, 'k', false, 2, 1.2, 1.6, 0),
			new Name("fleche_baliste", "grande flèche de baliste", "Large Ballista Bolt", false, false, 'g', false, 2.5, 0.5, 0.6, 0),
			new Name("poutre_renforcee", "poutre renforcée", "Reinforced Beam", false, false, 'g', false, 3, 0.6, 0.8, 0),
			new Name("bobine_corde", "bobine de corde", "Rope Spool", false, false, 'f', false, 1, 1, 1, 0),
			new Name("contrepoids", "contrepoids de trébuchet", "Trebuchet Counterweight", true, false, 'f', false, 1.3, 1.4, 1.3, 0),
			new Name("echelle_militaire", "échelle militaire", "Military Ladder", false, false, 'h', false, 1, 3.2, 1, 0),
			new Name("panneau_palissade", "panneau de palissade", "Palisade Panel", true, false, 'k', false, 2, 2.6, 0.6, 0),
			new Name("pieu_defense", "pieu de défense", "Defensive Stake", true, false, 'k', false, 0.6, 2, 1, 0));

	/**
	 * 1.41.0, the interactive siege: the ballista's two decorative states (the models the engine takes when an event or
	 * {@code /bataille etat} damages it or puts it back under construction; it never fires in them) and the two carried
	 * ammunitions' models (drawn in the arms of the player who carries one and on the ground when he drops it; they are not
	 * placed as decorations). Their ids are registered with the family (block, item, tab after series 2), their models come
	 * from the siege models' branch: while a descriptor is missing the object cannot be placed (the ammunition is drawn with
	 * the large stone ball's or the ballista bolt's model, {@link SiegeEngine.Ammo#fallbackKey}).
	 */
	public static final List<Name> SIEGE_NAMES = List.of(
			new Name("baliste_endommagee", "baliste endommagée", "Damaged Ballista", false, false, 'g', false, 4, 1.8, 3.5, 0),
			new Name("baliste_construction", "baliste en construction", "Ballista Under Construction", false, false, 'g', false, 4, 2.0, 3.5, 0),
			new Name("munition_boulet", "boulet de trébuchet (munition portée)", "Trebuchet Stone Ball (carried)", true, false, 'f', false, 0.8, 0.8, 0.8, 0),
			new Name("munition_fleche", "grande flèche de baliste (munition portée)", "Large Ballista Bolt (carried)", false, false, 'g', false, 2.4, 0.5, 0.5, 0));

	/** The keys of {@link #SIEGE_NAMES} that are carried ammunitions, never placed as decorations nor shown in the tab. */
	public static final Set<String> AMMO_KEYS = Set.of("munition_boulet", "munition_fleche");

	/** How many siege additions (1.41.0): the ballista's two states and the two ammunitions. */
	public static final int COUNT_141 = 4;

	/** How many names a series has on its reference sheet (twenty decorations, ten modular elements). */
	public static final int PER_SERIES = 30;

	/** How many series: 1 (1.39.0), 2 (1.40.0, the siege). */
	public static final int SERIES = 2;

	/** How many names of a series are decorations (its first ones); the others are its modular elements. */
	public static final int DECORATIONS = 20;

	/** The six colours, in the order of the tab: red, blue, green, beige, black, white. */
	public static final List<Color> COLORS = List.of(Color.values());

	/** How many of the sixty come in the six colours: 12 of series 1, 15 of series 2. */
	public static final int COLORED = 27;

	/** Number of objects of series 1 (1.39.0): 12 in six colours and 18 of one look, {@code 12 * 6 + 18} = 90. */
	public static final int COUNT_139 = 90;

	/** Number of objects of series 2 (1.40.0): 15 in six colours and 15 of one look, {@code 15 * 6 + 15} = 105. */
	public static final int COUNT_140 = 105;

	/** Number of objects: {@code 90 + 105} = 195. */
	public static final int COUNT = 195;

	/**
	 * The siege engines' triggered animations (1.40.0), by key, as the brief names them: what {@code /bataille anim} expects
	 * of their models (the models' own list is the reference: {@link #clips}).
	 */
	public static final Map<String, List<String>> ANIMATIONS = Map.of("trebuchet", List.of("tir", "retour"), "baliste",
			List.of("tension", "tir", "rechargement"), "belier", List.of("frappe"), "tour_roulante", List.of("roues"), "tour_mobile",
			List.of("roues", "passerelle_ouvre", "passerelle_ferme"));

	/**
	 * The keys whose decoration has real flames or embers (campfire, burning wreckage, abandoned camp; 1.40.0, the field forge
	 * and the forward camp's braziers): the soft crackle of a campfire now and then near them. Any other model with
	 * {@code fx_ember}, {@code fx_flame} or {@code fx_spark} points, flickering or frame-by-frame flames crackles as well.
	 */
	public static final Set<String> FIRES = Set.of("feu_camp", "epave_feu", "camp_abandonne", "forge_campagne", "campement_avance");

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
	/** The events of each object's triggered animations (1.40.0, the descriptor's {@code "anims"}; absent: none). */
	private static final Map<TentType, Map<String, SiegeAnimation.Spec>> ANIMS = new IdentityHashMap<>();
	/** The animations of each model file (read once, on first demand: {@link #clips}). */
	private static final Map<String, List<SiegeAnimation.Clip>> CLIPS = new java.util.concurrent.ConcurrentHashMap<>();
	/** 1.41.0: the siege engines' descriptions (the descriptor's {@code "engine"}, or the defaults of the trebuchet and ballista). */
	private static final Map<TentType, SiegeEngine.Spec> ENGINES = new IdentityHashMap<>();
	/** 1.41.0: the stocks' zones (the descriptor's {@code "stocks"}, or the defaults of the pile and stockpile). */
	private static final Map<TentType, List<SiegeStock.Zone>> STOCKS = new IdentityHashMap<>();
	/** 1.41.0: the pivots of the named bones of each model file (read once, on the server too: {@link #bone}). */
	private static final Map<String, Map<String, double[]>> BONES = new java.util.concurrent.ConcurrentHashMap<>();

	/**
	 * The 195, in the order of the tab: series 1 then series 2, each name in turn, a coloured one in its six colours (red,
	 * blue, green, beige, black, white). The first ninety are series 1's, as in 1.39.0.
	 */
	public static final List<TentType> ALL;

	/**
	 * 1.41.0, the siege additions ({@link #SIEGE_NAMES}): registered with the family after the 195 ({@code TentTypes.BATAILLE}),
	 * in this order: the damaged ballista, the ballista under construction, the two ammunitions.
	 */
	public static final List<TentType> SIEGE;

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
		List<TentType> siege = new ArrayList<>();
		for (Name n : SIEGE_NAMES) {
			TentType t = load(n, Color.ROUGE);
			NAME_OF.put(t, n);
			siege.add(t);
		}
		SIEGE = List.copyOf(siege);
	}



	private BatailleTypes() {
	}

	/** The descriptors missing or broken at start-up ("bataille_x (absent)"), empty when every one was read. */
	public static List<String> missing() {
		synchronized (MISSING) {
			return List.copyOf(MISSING);
		}
	}

	/** Is this prop one of the battlefield objects? */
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
		if (isAmmo(t)) {
			// 1.41.0: a carried ammunition's model is never placed: it is taken from a stock
			return "Une munition de siège ne se pose pas : prenez-la sur un stock (clic droit, mains libres) et portez-la jusqu'à l'engin.";
		}
		if (!contains(t) || available(t)) {
			return null;
		}
		String name = t.frenchName();
		return "Impossible de poser « " + Character.toUpperCase(name.charAt(0)) + name.substring(1)
				+ " » : son modèle n'est pas encore disponible dans cette version du mod (descripteur absent).";
	}

	/** The name of a battlefield object, or null. */
	public static Name nameOf(TentType t) {
		return t == null ? null : NAME_OF.get(t);
	}

	/** The colour of a battlefield object, or null (an object of one look, or not a battlefield object). */
	public static Color colorOf(TentType t) {
		return t == null ? null : COLOR_OF.get(t);
	}

	/** The name of a key ({@code "tente_dechiree"}; 1.41.0: also the siege additions'), or null. */
	public static Name name(String key) {
		for (Name n : NAMES) {
			if (n.key().equals(key)) {
				return n;
			}
		}
		for (Name n : SIEGE_NAMES) {
			if (n.key().equals(key)) {
				return n;
			}
		}
		return null;
	}

	/** Every object of the family: the 195, then the siege additions (1.41.0). */
	public static List<TentType> every() {
		List<TentType> out = new ArrayList<>(ALL);
		out.addAll(SIEGE);
		return List.copyOf(out);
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
		for (TentType t : SIEGE) {
			if (NAME_OF.get(t) == n) {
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
		for (TentType t : every()) {
			if (n != null && NAME_OF.get(t) == n) {
				out.add(t);
			}
		}
		return List.copyOf(out);
	}

	/** The sixty objects of the two reference sheets, each in its first look (the red one of a coloured decoration). */
	public static List<TentType> firstLooks() {
		List<TentType> out = new ArrayList<>();
		for (Name n : NAMES) {
			out.add(get(n.key()));
		}
		return List.copyOf(out);
	}

	/** The thirty objects of a series' reference sheet (1 or 2), each in its first look; empty for another number. */
	public static List<TentType> firstLooks(int series) {
		List<TentType> out = new ArrayList<>();
		for (Name n : names(series)) {
			out.add(get(n.key()));
		}
		return List.copyOf(out);
	}

	/** The names of a series (1 or 2), in the order of its sheet; empty for another number. */
	public static List<Name> names(int series) {
		return series < 1 || series > SERIES ? List.of() : NAMES.subList((series - 1) * PER_SERIES, series * PER_SERIES);
	}

	/** The objects of a series (1: the first ninety, 2: the 105 others), in the order of the tab. */
	public static List<TentType> ofSeries(int series) {
		List<TentType> out = new ArrayList<>();
		for (TentType t : ALL) {
			if (NAME_OF.get(t).series() == series) {
				out.add(t);
			}
		}
		return List.copyOf(out);
	}

	// ------------------------------------------------------------------ 1.40.0: the triggered animations

	/**
	 * The events of an object's triggered animations, by animation (its descriptor's {@code "anims"}, {@link SiegeAnimation}):
	 * empty for one without, for one whose descriptor is missing and for anything that is not a battlefield object.
	 */
	public static Map<String, SiegeAnimation.Spec> anims(TentType t) {
		Map<String, SiegeAnimation.Spec> m = t == null ? null : ANIMS.get(t);
		return m == null ? Map.of() : m;
	}

	/**
	 * The triggered animations of an object's model (the {@code "animations"} of its {@code .bbmodel}, read once from the
	 * mod's files, on the server as on the client), in the file's order: empty for a model without any, for an object whose
	 * descriptor is missing (it is never placed) and for anything that is not a battlefield object.
	 */
	public static List<SiegeAnimation.Clip> clips(TentType t) {
		if (!available(t)) {
			return List.of();
		}
		return CLIPS.computeIfAbsent(t.model(), path -> {
			try (InputStream in = TentType.class.getResourceAsStream("/assets/medievalships/" + path)) {
				if (in == null) {
					return List.of();
				}
				try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
					return List.copyOf(SiegeAnimation.readClips(reader));
				}
			} catch (Exception e) {
				return List.of();
			}
		});
	}

	/**
	 * The animation names known without reading any model (the command's suggestions): those of {@link #ANIMATIONS} and of
	 * the models already read.
	 */
	public static java.util.Set<String> knownAnimationNames() {
		java.util.Set<String> out = new java.util.TreeSet<>();
		ANIMATIONS.values().forEach(out::addAll);
		for (List<SiegeAnimation.Clip> clips : CLIPS.values()) {
			for (SiegeAnimation.Clip c : clips) {
				out.add(c.name());
			}
		}
		return out;
	}

	/** An object's animation of that name, or null (no such animation in its model). */
	public static SiegeAnimation.Clip clip(TentType t, String name) {
		return SiegeAnimation.find(clips(t), name);
	}

	/**
	 * Why an object cannot play an animation (French, shown in red), or null when it can: not a battlefield object, a model
	 * without any animation, a model without that one (its animations listed).
	 */
	public static String animationProblem(TentType t, String name) {
		if (!contains(t)) {
			return "Ce n'est pas une décoration de champ de bataille.";
		}
		String fr = t.frenchName();
		String label = Character.toUpperCase(fr.charAt(0)) + fr.substring(1);
		List<SiegeAnimation.Clip> clips = clips(t);
		if (clips.isEmpty()) {
			return "« " + label + " » n'a aucune animation.";
		}
		if (SiegeAnimation.find(clips, name) == null) {
			return "« " + label + " » n'a pas d'animation « " + name + " » (animations : " + SiegeAnimation.names(clips) + ").";
		}
		return null;
	}

	// ------------------------------------------------------------------ 1.41.0: the interactive siege

	/**
	 * Reads the siege parts of a battlefield object's descriptor (its {@code "engine"} and {@code "stocks"}, the defaults of
	 * its key when absent: the trebuchets and ballista are engines, the pile of stone balls and the stockpile are stocks).
	 * Called for every object this class loads; another list of the family (the war tents' own) calls it with its
	 * descriptors so that their {@code "stocks"} work the same way. {@code descriptor} may be null (the defaults only).
	 */
	public static void readSiege(TentType type, String key, JsonObject descriptor) {
		if (type == null) {
			return;
		}
		SiegeEngine.Spec engine = SiegeEngine.parse(descriptor, SiegeEngine.defaults(key));
		if (engine != null) {
			ENGINES.put(type, engine);
		} else {
			ENGINES.remove(type);
		}
		List<SiegeStock.Zone> zones = SiegeStock.parse(descriptor);
		if (zones.isEmpty()) {
			zones = SiegeStock.defaults(key, type.extent());
		}
		if (zones.isEmpty()) {
			STOCKS.remove(type);
		} else {
			STOCKS.put(type, List.copyOf(zones));
		}
	}

	/**
	 * The siege engine description of an object (a trebuchet, the ballista, or any object whose descriptor has an
	 * {@code "engine"}), or null.
	 */
	public static SiegeEngine.Spec engine(TentType t) {
		return t == null ? null : ENGINES.get(t);
	}

	/** The stock zones of an object (empty for one that is no stock). */
	public static List<SiegeStock.Zone> stocks(TentType t) {
		List<SiegeStock.Zone> z = t == null ? null : STOCKS.get(t);
		return z == null ? List.of() : z;
	}

	/** Is it one of the carried ammunitions' models (never placed, not in the tab)? */
	public static boolean isAmmo(TentType t) {
		Name n = nameOf(t);
		return n != null && AMMO_KEYS.contains(n.key());
	}

	/**
	 * The model of an ammunition: its own when its descriptor is there, else the fallback's (the large stone ball, the
	 * ballista bolt).
	 */
	public static TentType ammoModel(SiegeEngine.Ammo a) {
		TentType own = get(a.modelKey());
		return available(own) ? own : get(a.fallbackKey());
	}

	/**
	 * The operational engine a decorative state belongs to: the operational type of a damaged or under-construction model
	 * (the trebuchet's: its red look), or null when {@code t} is no such state.
	 */
	public static TentType operationalOf(TentType t) {
		if (t == null) {
			return null;
		}
		for (TentType o : ALL) {
			SiegeEngine.Spec spec = ENGINES.get(o);
			if (spec != null && (t.id().equals(spec.damaged()) || t.id().equals(spec.construction()))) {
				Name n = nameOf(o);
				return n == null ? o : get(n.key());
			}
		}
		return null;
	}

	/**
	 * The pivot of a named bone of an object's model (model-local blocks), or null: read once from the mod's model file, on
	 * the server as on the client (the impact point, the ammunition bone).
	 */
	public static double[] bone(TentType t, String name) {
		if (t == null || name == null) {
			return null;
		}
		Map<String, double[]> bones = BONES.computeIfAbsent(t.model(), path -> {
			try (InputStream in = TentType.class.getResourceAsStream("/assets/medievalships/" + path)) {
				if (in == null) {
					return Map.of();
				}
				try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
					return Map.copyOf(SiegeEngine.boneOrigins(JsonParser.parseReader(reader).getAsJsonObject()));
				}
			} catch (Exception e) {
				return Map.of();
			}
		});
		double[] o = bones.get(name);
		return o == null ? null : o.clone();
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
		for (TentType t : every()) {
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
		if (read) {
			// 1.40.0: the events of its triggered animations, when it has any
			try (InputStream in = TentType.class.getResourceAsStream(resource)) {
				if (in != null) {
					try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
						Map<String, SiegeAnimation.Spec> anims = SiegeAnimation.readSpecs(JsonParser.parseReader(reader).getAsJsonObject());
						if (!anims.isEmpty()) {
							ANIMS.put(type, anims);
						}
					}
				}
			} catch (Exception e) {
				// a malformed "anims" field is no reason to refuse the decoration: it simply plays its animations silently
			}
			// 1.41.0: its engine and stocks, when it has any
			try (InputStream in = TentType.class.getResourceAsStream(resource)) {
				if (in != null) {
					try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
						readSiege(type, n.key(), JsonParser.parseReader(reader).getAsJsonObject());
					}
				}
			} catch (Exception e) {
				// a malformed "engine" or "stocks" field: the defaults of the key (if any)
				readSiege(type, n.key(), null);
			}
		}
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
