package fr.medievalships.core;

import java.util.List;


/**
 * The forty-two tents (six camp tents, sixteen merchant tents, the three military camp tents of 1.25.0, the seventeen market
 * tents of Lion Port and the other cities of 1.26.0), the eight carts and the nomad tavern, the eight crafting
 * workshops (the jeweller's workbench of 1.22.0 the eighth), the three training areas and the medieval cannon. One line per prop: its id (block, item, model, decor and
 * tents / carts / workshops / artillery JSON are all named after it) and its names. {@link #ALL} = the tents only (their tab "Tentes": the six camp tents, the six
 * {@link #MERCHANTS}, the five {@link #MERCHANTS2}, the two {@link #MERCHANTS3}, the two {@link #MERCHANTS4}, the jeweller's
 * {@link #MERCHANTS5}, the {@link #CAMP_TENTS}, then the {@link #MARKET_TENTS}),
 * {@link #CARTS} = the carts (tab "Charrettes"), {@link #WORKSHOPS} = the workshops (tab "Ateliers"),
 * {@link #ARTILLERY} = the cannon (tab "Artillerie"), {@link #TRAINING} = the training areas (tab "Entraînement"),
 * {@link #DECORATIONS} = the eight street decorations (tab "Décorations", 1.20.0) and the defensive stake (1.25.0),
 * {@link #CAMP_TENTS} = the military camp tents (1.25.0, in {@link #ALL}), {@link #MARKET_TENTS} = the market tents (1.26.0,
 * in {@link #ALL}, last), {@link #PROPS} = all six families (registration, commands, models).
 */
public final class TentTypes {
	public static final TentType COMMAND = TentType.load("tent_command", "grande tente de commandement", "Command Tent");
	public static final TentType ADVENTURER = TentType.load("tent_adventurer", "petite tente d'aventurier", "Adventurer Tent");
	public static final TentType MARKET = TentType.load("tent_market", "grand abri de marché", "Market Awning");
	public static final TentType CAMP = TentType.load("tent_camp", "tente triangulaire de campement", "Camp Tent");
	public static final TentType DWELLING = TentType.load("tent_dwelling", "tente d'habitation", "Dwelling Tent");
	public static final TentType CHIEF = TentType.load("tent_chief", "grande tente de chef", "Chief's Pavilion");

	public static final TentType MERCHANT_ARMOURER = TentType.load("tente_armurier", "tente du marchand d'armes et d'armures",
			"Weapon & Armour Merchant Tent");
	public static final TentType MERCHANT_ALCHEMIST = TentType.load("tente_alchimiste", "tente du marchand d'alchimie", "Alchemy Merchant Tent");
	public static final TentType MERCHANT_HERBALIST = TentType.load("tente_herboriste", "tente de l'herboriste", "Herbalist Tent");
	public static final TentType MERCHANT_BLACKSMITH = TentType.load("tente_forgeron", "tente du forgeron", "Blacksmith Merchant Tent");
	public static final TentType MERCHANT_FOOD = TentType.load("tente_nourriture", "tente du marchand de nourriture", "Food Merchant Tent");
	public static final TentType MERCHANT_CLOTH = TentType.load("tente_tissus", "tente du marchand de tissus", "Cloth Merchant Tent");
	/** The six merchant tents (1.14.0): group "tents", each with its own atlas (textures/entity/<id>.png). */
	public static final List<TentType> MERCHANTS = List.of(MERCHANT_ARMOURER, MERCHANT_ALCHEMIST, MERCHANT_HERBALIST, MERCHANT_BLACKSMITH,
			MERCHANT_FOOD, MERCHANT_CLOTH);

	public static final TentType MERCHANT_BARD = TentType.load("tente_barde", "tente du vendeur de barde", "Bard Merchant Tent");
	public static final TentType MERCHANT_GUNSMITH = TentType.load("tente_fusils", "tente du vendeur de fusils", "Gunsmith Merchant Tent");
	public static final TentType MERCHANT_ARCHERY = TentType.load("tente_archer", "tente du vendeur d'archerie", "Archery Merchant Tent");
	public static final TentType MERCHANT_MAGE = TentType.load("tente_mage", "tente du vendeur de mage", "Mage Merchant Tent");
	public static final TentType MERCHANT_ARMOUR = TentType.load("tente_armures", "tente du vendeur d'armures", "Armour Merchant Tent");
	/** The merchant tents II (1.15.0): five more pavilions of tools/merchant/merchantlib.py, group "tents", each with its own atlas. */
	public static final List<TentType> MERCHANTS2 = List.of(MERCHANT_BARD, MERCHANT_GUNSMITH, MERCHANT_ARCHERY, MERCHANT_MAGE, MERCHANT_ARMOUR);

	public static final TentType MERCHANT_POISON = TentType.load("tente_poison", "tente du vendeur de poisons", "Poison Merchant Tent");
	public static final TentType MERCHANT_BUTCHER = TentType.load("tente_boucher", "tente du boucher", "Butcher's Tent");
	/** The merchant tents III (1.16.0): two gabled stalls of tools/merchant/merchantlib.py, group "tents", each with its own atlas. */
	public static final List<TentType> MERCHANTS3 = List.of(MERCHANT_POISON, MERCHANT_BUTCHER);

	public static final TentType MERCHANT_BAKER = TentType.load("tente_boulanger", "tente du boulanger", "Baker's Stall");
	public static final TentType MERCHANT_FISHMONGER = TentType.load("tente_poissonnier", "tente du poissonnier", "Fishmonger's Stall");
	/**
	 * The merchant tents IV (1.17.0): the baker's and the (longer) fishmonger's gabled stalls of
	 * tools/merchant/merchantlib.py, group "tents", each with its own atlas.
	 */
	public static final List<TentType> MERCHANTS4 = List.of(MERCHANT_BAKER, MERCHANT_FISHMONGER);

	public static final TentType MERCHANT_JEWELLER = TentType.load("tente_joaillier", "tente du joaillier", "Jeweller's Tent");
	/**
	 * The merchant tents V (1.21.0): the jeweller's tent (the gabled stall of tools/merchant/merchantlib.py with the raised
	 * pointed centre, the hipped left end and the curtain walls of tools/merchant/props_m10.py), group "tents", its own
	 * atlas, its anchor block lit (JSON "light").
	 */
	public static final List<TentType> MERCHANTS5 = List.of(MERCHANT_JEWELLER);

	public static final TentType CAMP_MILITARY = TentType.load("tente_militaire", "tente militaire", "Military Tent");
	public static final TentType CAMP_COMMAND = TentType.load("tente_commandement", "tente de commandement militaire", "Military Command Tent");
	public static final TentType CAMP_MERCHANT = TentType.load("tente_marchande", "tente marchande", "Merchant Tent");
	/**
	 * The military camp (1.25.0): the olive-green military ridge tent, the big command marquee and the striped merchant
	 * pavilion, group "tents", each with its own generator (tools/tents/generate_&lt;id&gt;.py) and atlas. New models,
	 * different from the older tent_command and tent_market.
	 */
	public static final List<TentType> CAMP_TENTS = List.of(CAMP_MILITARY, CAMP_COMMAND, CAMP_MERCHANT);

	public static final TentType MARKET_LION_PAVILION = TentType.load("tente_lion_pavillon", "pavillon au lion", "Lion Pavilion")
			.withGender(true, false);
	public static final TentType MARKET_LION_LONG = TentType.load("tente_lion_longue", "longue tente au lion", "Long Lion Tent");
	public static final TentType MARKET_IMPERIAL = TentType.load("tente_imperiale", "tente marchande impériale", "Imperial Merchant Tent");
	public static final TentType MARKET_LION_DRAPED = TentType.load("tente_lion_drapee", "tente drapée au lion", "Draped Lion Tent");
	public static final TentType MARKET_LION_MARQUEE = TentType.load("tente_lion_chapiteau", "chapiteau royal au lion", "Royal Lion Marquee")
			.withGender(true, false);
	public static final TentType MARKET_SCALES_BLUE = TentType.load("tente_balance_bleue", "tente bleue à la balance", "Blue Scales Tent");
	public static final TentType MARKET_SCALES_MARQUEE = TentType.load("tente_balance_chapiteau", "grand chapiteau à la balance",
			"Great Scales Marquee").withGender(true, false);
	public static final TentType MARKET_SCALES_IRON = TentType.load("tente_balance_fer", "pavillon à la balance et ferronnerie",
			"Wrought-Iron Scales Pavilion").withGender(true, false);
	public static final TentType MARKET_SCALES_PURSE = TentType.load("tente_balance_bourse", "tente à la balance et à la bourse",
			"Scales and Purse Tent");
	public static final TentType MARKET_SCALES_AWNING = TentType.load("tente_balance_auvent", "tente à la balance et à l'auvent",
			"Scales Tent with Awning");
	public static final TentType MARKET_SCALES_GABLED = TentType.load("tente_balance_pignon", "tente à pignon à la balance", "Gabled Scales Tent");
	public static final TentType MARKET_DRAPERY = TentType.load("tente_draperie", "tente aux draperies rouges", "Red Drapery Tent");
	public static final TentType MARKET_FLEUR_DE_LIS = TentType.load("tente_fleur_de_lys", "tente à la fleur de lys", "Fleur-de-lis Tent");
	public static final TentType MARKET_ROPES = TentType.load("tente_cordages", "tente rouge aux cordages", "Red Rope Tent");
	public static final TentType MARKET_FRONTIER = TentType.load("tente_frontiere", "tente marchande de frontière", "Frontier Merchant Tent");
	public static final TentType MARKET_SYLVAN = TentType.load("tente_sylvestre", "tente marchande sylvestre", "Sylvan Merchant Tent");
	public static final TentType MARKET_ARSENAL = TentType.load("tente_arsenal", "tente marchande de l'arsenal", "Arsenal Merchant Tent");
	/**
	 * The market tents of Lion Port and the other cities (1.26.0), in the order of the reference table: the blue and
	 * cream tents of Lion Port (groups A and B: the lion, the blue scales), the red and cream tents of the scales (C and D),
	 * the red tents of the drapery, the fleur-de-lis and the ropes (E), then the frontier, sylvan and arsenal tents (F).
	 * Group "tents", each with its own generator (tools/market/generate_&lt;id&gt;.py on its group's props_&lt;g&gt;.py),
	 * its own atlas and its anchor block lit (JSON "light"); a free 1 x 1 x 2.2 place for a merchant NPC behind the
	 * counter (docs/TENTES.md). The masculine names (pavilions, marquees) are "posé".
	 */
	public static final List<TentType> MARKET_TENTS = List.of(MARKET_LION_PAVILION, MARKET_LION_LONG, MARKET_IMPERIAL, MARKET_LION_DRAPED,
			MARKET_LION_MARQUEE, MARKET_SCALES_BLUE, MARKET_SCALES_MARQUEE, MARKET_SCALES_IRON, MARKET_SCALES_PURSE, MARKET_SCALES_AWNING,
			MARKET_SCALES_GABLED, MARKET_DRAPERY, MARKET_FLEUR_DE_LIS, MARKET_ROPES, MARKET_FRONTIER, MARKET_SYLVAN, MARKET_ARSENAL);

	/**
	 * The tents only (tab "Tentes"): the six camp tents, the six merchant tents, the five of 1.15.0, the two of 1.16.0,
	 * the two of 1.17.0, the jeweller's of 1.21.0, the three military camp tents of 1.25.0, then the seventeen market
	 * tents of 1.26.0.
	 */
	public static final List<TentType> ALL = java.util.stream.Stream.of(List.of(COMMAND, ADVENTURER, MARKET, CAMP, DWELLING, CHIEF), MERCHANTS,
			MERCHANTS2, MERCHANTS3, MERCHANTS4, MERCHANTS5, CAMP_TENTS, MARKET_TENTS).flatMap(List::stream).toList();

	public static final TentType CART_COVERED_WHITE = cart("cart_covered_white", "charrette couverte blanche", "White Covered Wagon");
	public static final TentType CART_HAY = cart("cart_hay", "charrette de foin", "Hay Cart");
	public static final TentType CART_MERCHANT_WAGON = cart("cart_merchant_wagon", "roulotte de marchand", "Merchant Wagon");
	public static final TentType CART_MARKET = cart("cart_market", "charrette de marché", "Market Cart");
	public static final TentType CART_LOGS = cart("cart_logs", "charrette de bûcheron", "Log Cart");
	public static final TentType CART_OPEN = cart("cart_open", "charrette de transport", "Open Cart");
	public static final TentType CART_COVERED_TEAL = cart("cart_covered_teal", "charrette couverte turquoise", "Teal Covered Wagon");
	public static final TentType CART_BARRELS = cart("cart_barrels", "charrette à tonneaux", "Barrel Cart");
	/**
	 * The nomad tavern (1.19.0): a big wagon with its counter, terrace, tables and stools (about 13 x 10 blocks, its own
	 * atlas), group "carts"; its JSON lists the stools' {@link TentType.Seat seats}, where a player can sit down.
	 */
	public static final TentType TAVERN = cart("taverne_nomade", "taverne nomade", "Nomad Tavern");
	/**
	 * The decorative rowboat (1.19.0): an exact copy of the sailing rowboat's model (tools/props/generate_barque_deco.py),
	 * lifted onto the ground, static; its two thwarts are seats. The sailing rowboat (an entity) stays as it is.
	 */
	public static final TentType ROWBOAT_DECO = cart("barque_deco", "barque (décor)", "Rowboat (Decoration)");
	/** The carts (tab "Charrettes"): the eight carts of 1.12.0, the nomad tavern, then the decorative rowboat. */
	public static final List<TentType> CARTS = List.of(CART_COVERED_WHITE, CART_HAY, CART_MERCHANT_WAGON, CART_MARKET, CART_LOGS, CART_OPEN,
			CART_COVERED_TEAL, CART_BARRELS, TAVERN, ROWBOAT_DECO);

	public static final TentType WORKSHOP_BLACKSMITH = workshop("workshop_blacksmith", "atelier du forgeron", "Blacksmith's Workshop");
	public static final TentType WORKSHOP_LEATHERWORKER = workshop("workshop_leatherworker", "atelier du tailleur de cuir", "Leatherworker's Workshop");
	public static final TentType WORKSHOP_TAILOR = workshop("workshop_tailor", "atelier du tailleur de lin", "Tailor's Workshop");
	public static final TentType WORKSHOP_ENGINEER = workshop("workshop_engineer", "atelier de l'ingénieur", "Engineer's Workshop");
	public static final TentType WORKSHOP_COOK = workshop("workshop_cook", "atelier du cuisinier", "Cook's Workshop");
	public static final TentType WORKSHOP_ALCHEMIST = workshop("workshop_alchemist", "atelier de l'alchimiste", "Alchemist's Workshop");
	public static final TentType WORKSHOP_ENCHANTER = workshop("workshop_enchanter", "atelier de l'enchanteur", "Enchanter's Workshop");
	/**
	 * The jeweller's workbench (1.22.0): one dark oak bench (about 2 x 1 blocks) with its gem-cutting machine, gold, gems
	 * and tools, drawn by tools/workshops/generate_workshop_jeweler.py on its own atlas (textures/entity/workshops_c.png);
	 * profession "jeweler".
	 */
	public static final TentType WORKSHOP_JEWELER = workshop("workshop_jeweler", "établi du joaillier", "Jeweller's Workbench");
	/**
	 * The crafting workshops (tab "Ateliers"), the jeweller's workbench last. Placeable props; a right click only fires
	 * the generic hook of fr.medievalships.tent.WorkshopInteraction (no recipes, no interface of the mod's own).
	 */
	public static final List<TentType> WORKSHOPS = List.of(WORKSHOP_BLACKSMITH, WORKSHOP_LEATHERWORKER, WORKSHOP_TAILOR, WORKSHOP_ENGINEER,
			WORKSHOP_COOK, WORKSHOP_ALCHEMIST, WORKSHOP_ENCHANTER, WORKSHOP_JEWELER);

	/**
	 * The medieval cannon (1.16.0): a prop like the others (one block, static model, collision boxes) on a CannonBlock
	 * whose block entity keeps a {@link CannonState} for the future firing system; its JSON has a muzzle point.
	 */
	public static final TentType CANNON = TentType.load(TentType.ARTILLERY, "canon_medieval", "canon médiéval", "Medieval Cannon");
	/** The artillery (tab "Artillerie"). */
	public static final List<TentType> ARTILLERY = List.of(CANNON);

	/**
	 * The training areas (1.18.0): fenced yards of about 7 x 7 blocks drawn as one static model (tools/training/traininglib.py),
	 * group "training", each with its own atlas, tab "Entraînement".
	 */
	public static final TentType TRAINING_DUMMY = training("training_area_dummy", "aire d'entraînement aux frappes", "Strike Training Area");
	public static final TentType TRAINING_TATAMI = training("training_area_tatami", "aire d'entraînement aux tatamis", "Tatami Training Area");
	public static final TentType TRAINING_SHIELD = training("training_area_shield", "aire d'entraînement épée et bouclier",
			"Sword & Shield Training Area");
	/** The training areas (tab "Entraînement"). */
	public static final List<TentType> TRAINING = List.of(TRAINING_DUMMY, TRAINING_TATAMI, TRAINING_SHIELD);

	/**
	 * The street decorations (1.20.0): static props of two posts (or one) with cloth, ropes, a net, herbs or a lantern,
	 * drawn as one model each (tools/deco/generate_&lt;id&gt;.py on decolib.py), group "decorations", one shared atlas
	 * (textures/entity/decorations.png), tab "Décorations". The hanging lantern and the bunting light the area round their
	 * foot (JSON "light", {@link TentType#light()}).
	 */
	public static final TentType DECO_BUNTING = decoration("deco_guirlande", "guirlande festive", "Festive Bunting", false, false);
	public static final TentType DECO_CLOTHESLINE = decoration("deco_etendoir", "étendoir à linge", "Clothesline", true, false);
	public static final TentType DECO_DRAPERY = decoration("deco_draperie", "draperie rouge", "Red Drapery", false, false);
	public static final TentType DECO_NET = decoration("deco_filet", "filet suspendu", "Hanging Net", true, false);
	public static final TentType DECO_HERBS = decoration("deco_sechoir", "séchoir à herbes", "Herb Drying Rack", true, false);
	public static final TentType DECO_LANTERN = decoration("deco_lanterne", "lanterne suspendue", "Hanging Lantern", false, false);
	public static final TentType DECO_BANNER = decoration("deco_banniere", "bannière de la Couronne", "Crown Banner", false, false);
	public static final TentType DECO_SHADE = decoration("deco_ombrage", "toiles d'ombrage", "Shade Sails", false, true);
	/**
	 * The defensive stake (1.25.0): one sharpened stake leaning about 40 degrees, its point away from the player who
	 * planted it (tools/deco/generate_pieu_defensif.py, its own atlas textures/entity/pieu_defensif.png); its JSON
	 * {@link TentType#hazard() hazard} (the point) hurts the hostile mobs that touch it: the only prop with a server ticker.
	 */
	public static final TentType STAKE = decoration("pieu_defensif", "pieu défensif", "Defensive Stake", true, false);
	/** The street decorations (tab "Décorations"), in the order of the reference sheet, then the defensive stake (1.25.0). */
	public static final List<TentType> DECORATIONS = List.of(DECO_BUNTING, DECO_CLOTHESLINE, DECO_DRAPERY, DECO_NET, DECO_HERBS, DECO_LANTERN,
			DECO_BANNER, DECO_SHADE, STAKE);

	/**
	 * The divine steampunk forge (1.34.0): a great workshop (about 13 x 10 x 6 blocks: furnace, anvil, heat columns, gears,
	 * winged statue, banners, workbenches) placed in one item like the others, group "workshops" (profession
	 * "forge_divine"), drawn from two models (the structure, and the statue and decor through {@link TentType#extraModels()})
	 * by its own animated renderer, with its own block entity (at rest or active: fr.medievalships.forge, docs/FORGE.md).
	 * It crafts nothing and is linked to nothing: a right click is the workshops' hook, {@code /forge animer} and
	 * {@code DivineForgeApi} make it active. Its JSON and models come from tools/forge/; the fallback below (the agreed
	 * envelope) only keeps the mod starting while they are missing.
	 */
	public static final TentType FORGE_DIVINE = TentType.loadOrDefault(TentType.WORKSHOPS, TentType.DIVINE_FORGE_ID, "forge divine",
			"Divine Forge", "{\"model\": \"models/entity/forge_divine.bbmodel\", \"texture\": \"textures/entity/forge_divine.png\","
					+ " \"extent\": [-6.5, 0.0, -3.0, 6.5, 10.0, 3.0], \"colliders\": [[-6.5, 0.0, -3.0, 6.5, 0.5, 3.0],"
					+ " [-2.2, 0.5, -3.0, 2.2, 6.5, 0.2]], \"light\": 15, \"profession\": \"forge_divine\", \"extra_models\":"
					+ " [{\"model\": \"models/entity/forge_divine_deco.bbmodel\", \"texture\": \"textures/entity/forge_divine_deco.png\"}]}")
			.withGender(false, false);
	/** The divine forges (1.34.0): in the tab "Ateliers" after the eight workshops, handled by {@code /workshop} too. */
	public static final List<TentType> FORGES = List.of(FORGE_DIVINE);

	/**
	 * Every one-block prop: the tents, then the carts, the workshops, the training areas, the decorations, the divine
	 * forge (1.34.0), the artillery (last).
	 */
	public static final List<TentType> PROPS = java.util.stream.Stream.of(ALL, CARTS, WORKSHOPS, TRAINING, DECORATIONS, FORGES, ARTILLERY)
			.flatMap(List::stream).toList();

	/**
	 * The necromantic decorations (1.36.0, {@link NecroTypes#ALL}: twenty decorations in four variants; 1.37.0: forty, 160
	 * objects; tab "Décorations nécromantiques" and one tab per variant, commands {@code /necro} and {@code /tent remove}).
	 * Kept out of {@link #PROPS} (whose order and size the older families rely on); {@link #REGISTERED} has them.
	 */
	public static final List<TentType> NECRO = NecroTypes.ALL;

	/**
	 * The twenty jungle decorations (1.37.0, {@link JungleTypes#ALL}: tab "Décorations de jungle", commands {@code /jungle} and
	 * {@code /tent remove}). Kept out of {@link #PROPS} like the necromantic ones; {@link #REGISTERED} has them.
	 */
	public static final List<TentType> JUNGLE = JungleTypes.ALL;

	/**
	 * The 82 ship wrecks (1.38.0, {@link WreckTypes#ALL}: the twenty ships in four variants, then the two ghost ships' wrecks;
	 * tab "Épaves de navires", commands {@code /epave} and {@code /tent remove}). Kept out of {@link #PROPS} like the
	 * decorations; {@link #REGISTERED} has them, last.
	 */
	public static final List<TentType> WRECKS = WreckTypes.ALL;

	/**
	 * The ninety battlefield decorations (1.39.0, {@link BatailleTypes#ALL}: thirty objects, twelve in six cloth colours; tab
	 * « Décorations — Champ de bataille », commands {@code /bataille} and {@code /tent remove}). Kept out of {@link #PROPS}
	 * like the other decorations; {@link #REGISTERED} has them, after the wrecks. 1.40.0: the 195 of the two series; 1.41.0:
	 * then the siege additions ({@link BatailleTypes#SIEGE}: the ballista's two states, the two carried ammunitions), then the
	 * 312 functional war tents ({@link TenteTypes#ALL}, their own list): the tab shows them in a « tentes » section,
	 * {@code /bataille} handles them too.
	 */
	public static final List<TentType> BATAILLE = java.util.stream.Stream.concat(BatailleTypes.every().stream(), TenteTypes.ALL.stream()).toList();

	/**
	 * Every prop that has a block and an item: {@link #PROPS}, then the necromantic decorations ({@link #NECRO}, 1.36.0), then
	 * the jungle decorations ({@link #JUNGLE}, 1.37.0), then the wrecks ({@link #WRECKS}, 1.38.0), then the battlefield
	 * decorations ({@link #BATAILLE}, 1.39.0).
	 */
	public static final List<TentType> REGISTERED = java.util.stream.Stream.of(PROPS, NECRO, JUNGLE, WRECKS, BATAILLE).flatMap(List::stream).toList();

	private static TentType cart(String id, String frenchName, String englishName) {
		return TentType.load(TentType.CARTS, id, frenchName, englishName);
	}

	private static TentType workshop(String id, String frenchName, String englishName) {
		return TentType.load(TentType.WORKSHOPS, id, frenchName, englishName);
	}

	private static TentType training(String id, String frenchName, String englishName) {
		return TentType.load(TentType.TRAINING, id, frenchName, englishName);
	}

	private static TentType decoration(String id, String frenchName, String englishName, boolean masculine, boolean plural) {
		return TentType.load(TentType.DECORATIONS, id, frenchName, englishName).withGender(masculine, plural);
	}

	private TentTypes() {
	}

	/**
	 * The prop of this id ("medievalships:" optional, any case) or of its short name (the id without its "tent_",
	 * "tente_", "cart_", "workshop_", "canon_", "training_area_" or "deco_" prefix), then a necromantic decoration (1.36.0, with or without
	 * its "necro_" prefix), then a jungle decoration (1.37.0, with or without its "jungle_" prefix: "camp_abandonne" is the
	 * jungle's camp, the necromantic one always has its variant), then a battlefield decoration (1.39.0, with or without its
	 * "bataille_" prefix), then a wreck, or null. The market tents (1.26.0)
	 * are looked up last, so a short name the older props already had keeps its prop ("draperie": the street drapery;
	 * the market tent is "tente_draperie").
	 */
	public static TentType byId(String id) {
		if (id == null) {
			return null;
		}
		String s = id.trim().toLowerCase(java.util.Locale.ROOT);
		if (s.startsWith("medievalships:")) {
			s = s.substring("medievalships:".length());
		}
		for (TentType t : PROPS) {
			if (!MARKET_TENTS.contains(t) && matches(t, s)) {
				return t;
			}
		}
		for (TentType t : MARKET_TENTS) {
			if (matches(t, s)) {
				return t;
			}
		}
		// the necromantic decorations (1.36.0): "necro_crane_geant_sang" or "crane_geant_sang"
		TentType necro = NecroTypes.byId(s);
		if (necro != null) {
			return necro;
		}
		// the jungle decorations (1.37.0): "jungle_pont_corde" or "pont_corde"
		TentType jungle = JungleTypes.byId(s);
		if (jungle != null) {
			return jungle;
		}
		// the battlefield decorations (1.39.0): "bataille_tente_dechiree_bleu" or "tente_dechiree_bleu" ("charrette_renversee"
		// is the jungle's cart: the battlefield's one keeps its prefix)
		TentType bataille = BatailleTypes.byId(s);
		if (bataille != null) {
			return bataille;
		}
		// 1.41.0: the war tents, "bataille_tente_medicale_intacte_bleu" or "tente_medicale_intacte_bleu"
		TentType tente = TenteTypes.byId(s);
		if (tente != null) {
			return tente;
		}
		// the wrecks (1.38.0), last: "epave_galleon_classique" or "galleon_classique"
		return WreckTypes.byId(s);
	}

	private static boolean matches(TentType t, String s) {
		return t.id().equals(s) || t.id().equals("tent_" + s) || t.id().equals("tente_" + s) || t.id().equals("cart_" + s)
				|| t.id().equals("workshop_" + s) || t.id().equals("canon_" + s) || t.id().equals("training_area_" + s)
				|| t.id().equals("deco_" + s)
				|| t.isCannon() && (s.equals("canon") || s.equals("cannon")) || t == TAVERN && (s.equals("taverne") || s.equals("tavern"))
				|| t == STAKE && (s.equals("pieu") || s.equals("stake"))
				|| t == FORGE_DIVINE && (s.equals("forge") || s.equals("divine_forge"));
	}
}
