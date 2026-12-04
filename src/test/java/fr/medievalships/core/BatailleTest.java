package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.client.model.BbModel;

/**
 * The battlefield decorations (1.39.0; 1.40.0, the siege): the fixed list of sixty in two series (each twenty decorations
 * then ten modular elements; twelve of series 1 and fifteen of series 2 in six cloth colours) gives 195 ids
 * {@code bataille_<name>[_<colour>]} in the order of the tab (series 1's ninety first, unchanged, then series 2's 105; each
 * coloured one followed by its colours: red, blue, green, beige, black, white), of the family "bataille", registered after
 * the wrecks; the colours' names in both languages; the same list as {@code tools/bataille/write_bataille_registry.py} and
 * its registry files (blockstates, items, item models, names, immunity tags); each object read from its descriptor when there
 * is one, else the agreed default envelope, listed as missing and refused when placed (a French message); the settings
 * section {@code bataille} (with {@code cartSmoke} off by default; 1.40.0, {@code siegeAnimations} and {@code siegeSounds});
 * the models, when present, follow the bone contract (the points {@code fx_ember}, {@code fx_blacksmoke}, {@code fx_steam},
 * {@code fx_cartsmoke}; 1.40.0, {@code fx_spark}, the marks {@code fx_impact_<n>} and the siege engines' animations); the
 * triggered animations' timing and events ({@link SiegeAnimation}) and the pose the procedural bones of a keyframed bone
 * follow ({@code BbModel.parentDelta}).
 */
public class BatailleTest {
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final List<String> KEYS = List.of("charrette_detruite", "charrette_renversee", "camp_abandonne", "tente_dechiree", "camp_soins",
			"piquets_brises", "tour_guet", "ruine_batiment", "entree_ruine", "mur_effondre", "stock_ravitaillement", "feu_camp", "poste_commandement",
			"obstacle_anticavalerie", "ratelier_armes", "banniere_bataille", "tombe_soldat", "fosse_commune", "epave_feu", "engin_siege",
			"roue_cassee", "pieu_incline", "pieu_brise", "poutre_carbonisee", "tas_gravats", "toile_dechiree", "bouclier", "epee_plantee", "casque",
			"caisses_detruites",
			// series 2 (1.40.0)
			"trebuchet", "trebuchet_endommage", "trebuchet_construction", "baliste", "tour_roulante", "tour_mobile", "belier", "grand_camp",
			"tente_officier", "tente_arsenal", "forge_campagne", "atelier_reparation", "stock_projectiles", "obstacles_siege", "palissade_camp",
			"echafaudage_ruine", "mur_siege", "porte_forteresse", "drapeau_victoire", "campement_avance", "roue_engin", "grand_boulet", "tas_boulets",
			"fleche_baliste", "poutre_renforcee", "bobine_corde", "contrepoids", "echelle_militaire", "panneau_palissade", "pieu_defense");
	/** The twelve of series 1 and the fifteen of series 2 in six colours (V of the briefs). */
	private static final Set<String> COLORED = Set.of("charrette_detruite", "camp_abandonne", "tente_dechiree", "camp_soins", "piquets_brises",
			"entree_ruine", "stock_ravitaillement", "poste_commandement", "ratelier_armes", "banniere_bataille", "toile_dechiree", "bouclier",
			"trebuchet", "tour_roulante", "tour_mobile", "belier", "grand_camp", "tente_officier", "tente_arsenal", "forge_campagne", "atelier_reparation",
			"stock_projectiles", "palissade_camp", "mur_siege", "porte_forteresse", "drapeau_victoire", "campement_avance");
	private static final List<String> SUFFIXES = List.of("rouge", "bleu", "vert", "beige", "noir", "blanc");

	/** The 195 ids the briefs list, in the order of the tab (series 1's ninety first). */
	private static List<String> expectedIds() {
		List<String> out = new ArrayList<>();
		for (String k : KEYS) {
			if (COLORED.contains(k)) {
				for (String c : SUFFIXES) {
					out.add("bataille_" + k + "_" + c);
				}
			} else {
				out.add("bataille_" + k);
			}
		}
		return out;
	}

	@Test
	void idsFromTheFixedList() {
		assertEquals(60, BatailleTypes.NAMES.size());
		assertEquals(30, BatailleTypes.PER_SERIES);
		assertEquals(2, BatailleTypes.SERIES);
		assertEquals(20, BatailleTypes.DECORATIONS);
		assertEquals(27, BatailleTypes.NAMES.stream().filter(BatailleTypes.Name::colored).count());
		assertEquals(12, BatailleTypes.names(1).stream().filter(BatailleTypes.Name::colored).count());
		assertEquals(15, BatailleTypes.names(2).stream().filter(BatailleTypes.Name::colored).count());
		assertEquals(BatailleTypes.COLORED, BatailleTypes.NAMES.stream().filter(BatailleTypes.Name::colored).count());
		assertEquals(195, BatailleTypes.COUNT);
		assertEquals(12 * 6 + 18, BatailleTypes.COUNT_139);
		assertEquals(15 * 6 + 15, BatailleTypes.COUNT_140);
		assertEquals(BatailleTypes.COUNT_139 + BatailleTypes.COUNT_140, BatailleTypes.COUNT);
		assertEquals(195, BatailleTypes.ALL.size());
		assertEquals(90, BatailleTypes.ofSeries(1).size());
		assertEquals(105, BatailleTypes.ofSeries(2).size());
		assertEquals(BatailleTypes.ALL.subList(0, 90), BatailleTypes.ofSeries(1), "series 1 first, in its place");
		assertTrue(BatailleTypes.names(3).isEmpty() && BatailleTypes.firstLooks(0).isEmpty());
		// 1.41.0: the family registers the 195, then the siege additions (the ballista's two states, the two ammunitions), then
		// the war tents (their own list, TentesTest)
		assertEquals(BatailleTypes.ALL, TentTypes.BATAILLE.subList(0, 195));
		assertEquals(BatailleTypes.SIEGE, TentTypes.BATAILLE.subList(195, 195 + BatailleTypes.SIEGE.size()));
		assertEquals(TenteTypes.ALL, TentTypes.BATAILLE.subList(195 + BatailleTypes.SIEGE.size(), TentTypes.BATAILLE.size()));
		List<String> ids = expectedIds();
		assertEquals(195, ids.size());
		Set<String> seen = new HashSet<>();
		for (int i = 0; i < ids.size(); i++) {
			TentType t = BatailleTypes.ALL.get(i);
			String id = ids.get(i);
			assertEquals(id, t.id(), "the order of the tab, " + i);
			assertTrue(seen.add(id));
			assertEquals(TentType.BATAILLE, t.group());
			assertTrue(t.isBataille() && t.isAnyDecoration() && !t.isNecro() && !t.isJungle() && !t.isDecoration() && !t.isWreck() && !t.isWorkshop(), id);
			assertSame(t, BatailleTypes.byId(id));
			assertSame(t, BatailleTypes.byId("medievalships:" + id.toUpperCase(Locale.ROOT)));
			assertSame(t, BatailleTypes.byId(id.substring("bataille_".length())), "without its bataille_ prefix");
			assertSame(t, TentTypes.byId(id), "the props' lookup finds it");
			BatailleTypes.Name n = BatailleTypes.nameOf(t);
			assertNotNull(n, id);
			assertEquals(KEYS.indexOf(n.key()) % 30 >= 20, n.element(), id + " decoration or modular element");
			assertEquals(KEYS.indexOf(n.key()) / 30 + 1, n.series(), id + " its series");
			assertEquals(KEYS.indexOf(n.key()) % 30 + 1, n.number(), id + " its number on the sheet");
			assertEquals(i < 90 ? 1 : 2, n.series(), id + " series 1's ninety first");
			assertSame(t, BatailleTypes.get(n.key(), n.colored() ? BatailleTypes.colorOf(t) : BatailleTypes.Color.BLEU));
			assertNull(NecroTypes.variantOf(t), "no necromantic variant");
			assertNull(NecroTypes.look(t), "no necromantic variant: no only_<variant> bone hidden");
			assertNull(JungleTypes.nameOf(t));
			assertTrue(t.seats().isEmpty() && !t.hasTargets() && !t.hasHazard() && t.muzzle() == null && t.profession() == null, id);
		}
		for (int k = 0; k < KEYS.size(); k++) {
			assertEquals(KEYS.get(k), BatailleTypes.NAMES.get(k).key(), "the order of the reference sheet");
			assertEquals(COLORED.contains(KEYS.get(k)), BatailleTypes.NAMES.get(k).colored(), KEYS.get(k));
			assertEquals(COLORED.contains(KEYS.get(k)) ? 6 : 1, BatailleTypes.ofKey(KEYS.get(k)).size(), KEYS.get(k));
		}
		assertEquals(60, BatailleTypes.firstLooks().size());
		assertEquals(30, BatailleTypes.firstLooks(1).size());
		assertEquals(30, BatailleTypes.firstLooks(2).size());
		assertEquals("bataille_tente_dechiree_rouge", BatailleTypes.firstLooks().get(3).id());
		assertEquals("bataille_tour_guet", BatailleTypes.firstLooks().get(6).id());
		assertEquals("bataille_trebuchet_rouge", BatailleTypes.firstLooks(2).get(0).id());
		assertEquals("bataille_baliste", BatailleTypes.firstLooks(2).get(3).id());
		assertEquals("bataille_pieu_defense", BatailleTypes.firstLooks(2).get(29).id());
		assertEquals(BatailleTypes.firstLooks().subList(30, 60), BatailleTypes.firstLooks(2));
		// series 1's ids, the 1.39.0 ones, keep their place: the 90th is its last element, the 91st series 2's trebuchet
		assertEquals("bataille_charrette_detruite_rouge", BatailleTypes.ALL.get(0).id());
		assertEquals("bataille_caisses_detruites", BatailleTypes.ALL.get(89).id());
		assertEquals("bataille_trebuchet_rouge", BatailleTypes.ALL.get(90).id());
		assertEquals("bataille_pieu_defense", BatailleTypes.ALL.get(194).id());
		for (TentType t : TentTypes.PROPS) {
			assertFalse(t.isBataille(), t.id());
		}
		// registered after the wrecks, last
		int start = TentTypes.PROPS.size() + NecroTypes.COUNT + JungleTypes.COUNT + WreckTypes.COUNT;
		assertEquals(start + 195 + BatailleTypes.COUNT_141 + TenteTypes.COUNT, TentTypes.REGISTERED.size());
		assertEquals(TentTypes.BATAILLE, TentTypes.REGISTERED.subList(start, TentTypes.REGISTERED.size()));
		// the jungle's overturned cart keeps its short name; the battlefield's has its prefix
		assertSame(JungleTypes.get("charrette_renversee"), TentTypes.byId("charrette_renversee"));
		assertSame(BatailleTypes.get("charrette_renversee"), TentTypes.byId("bataille_charrette_renversee"));
		assertSame(JungleTypes.get("camp_abandonne"), TentTypes.byId("camp_abandonne"));
		assertSame(BatailleTypes.get("camp_abandonne", BatailleTypes.Color.NOIR), TentTypes.byId("camp_abandonne_noir"));
		assertNull(BatailleTypes.byId("bataille_inconnu"));
		assertNull(BatailleTypes.byId("bataille_tente_dechiree"), "a coloured decoration always has its colour");
		assertNull(BatailleTypes.get("inconnu"));
		Set<String> all = new HashSet<>();
		for (TentType t : TentTypes.REGISTERED) {
			assertTrue(all.add(t.id()), "unique " + t.id());
		}
	}

	@Test
	void colourNames() {
		assertEquals(6, BatailleTypes.COLORS.size());
		String[][] expected = {{"rouge", "rouge sombre", "Dark Red", "7a1c1c"}, {"bleu", "bleu sombre", "Dark Blue", "22345e"},
				{"vert", "vert militaire", "Military Green", "4b5a2c"}, {"beige", "beige", "Beige", "b9a37b"}, {"noir", "noir", "Black", "232020"},
				{"blanc", "blanc sale", "Dirty White", "d2c9b2"}};
		for (int i = 0; i < 6; i++) {
			BatailleTypes.Color c = BatailleTypes.COLORS.get(i);
			assertEquals(expected[i][0], c.suffix(), "the order of the tab");
			assertEquals(expected[i][1], c.french());
			assertEquals(expected[i][2], c.english());
			assertEquals(Integer.parseInt(expected[i][3], 16), c.rgb());
			assertSame(c, BatailleTypes.Color.bySuffix(expected[i][0].toUpperCase(Locale.ROOT)));
		}
		assertNull(BatailleTypes.Color.bySuffix("violet"));
		// the names shown: « Tente de campagne déchirée (rouge sombre) », "Torn Field Tent (Dark Red)"; one look: no colour
		TentType tent = BatailleTypes.get("tente_dechiree", BatailleTypes.Color.ROUGE);
		assertEquals("tente de campagne déchirée (rouge sombre)", tent.frenchName());
		assertEquals("Torn Field Tent (Dark Red)", tent.englishName());
		assertEquals("bouclier abandonné (blanc sale)", BatailleTypes.get("bouclier", BatailleTypes.Color.BLANC).frenchName());
		assertEquals("Abandoned Shield (Dirty White)", BatailleTypes.get("bouclier", BatailleTypes.Color.BLANC).englishName());
		assertEquals("Battle Banner (Military Green)", BatailleTypes.get("banniere_bataille", BatailleTypes.Color.VERT).englishName());
		assertEquals("tour de guet effondrée", BatailleTypes.get("tour_guet").frenchName());
		assertEquals("Collapsed Watchtower", BatailleTypes.get("tour_guet").englishName());
		// every coloured object: its six colours one after the other, in the order of the tab
		for (BatailleTypes.Name n : BatailleTypes.NAMES) {
			List<TentType> looks = BatailleTypes.ofKey(n.key());
			for (int i = 0; i < looks.size(); i++) {
				TentType t = looks.get(i);
				if (n.colored()) {
					BatailleTypes.Color c = BatailleTypes.COLORS.get(i);
					assertSame(c, BatailleTypes.colorOf(t), t.id());
					assertEquals(n.french() + " (" + c.french() + ")", t.frenchName());
					assertEquals(n.english() + " (" + c.english() + ")", t.englishName());
					assertEquals(BatailleTypes.ALL.indexOf(looks.get(0)) + i, BatailleTypes.ALL.indexOf(t), "consecutive in the tab");
				} else {
					assertNull(BatailleTypes.colorOf(t), t.id());
					assertEquals(n.french(), t.frenchName());
				}
			}
		}
	}

	@Test
	void groupsSizesAndGenders() {
		String a = "camp_abandonne tente_dechiree camp_soins poste_commandement banniere_bataille toile_dechiree";
		String b = "charrette_detruite charrette_renversee engin_siege roue_cassee caisses_detruites";
		String c = "ruine_batiment entree_ruine mur_effondre stock_ravitaillement ratelier_armes tas_gravats";
		String d = "feu_camp tombe_soldat fosse_commune epave_feu poutre_carbonisee bouclier epee_plantee casque";
		// series 2 (1.40.0)
		List<String> f = List.of("trebuchet", "trebuchet_endommage", "trebuchet_construction", "grand_boulet", "bobine_corde", "contrepoids");
		List<String> g2 = List.of("baliste", "belier", "roue_engin", "fleche_baliste", "poutre_renforcee");
		List<String> h = List.of("tour_roulante", "tour_mobile", "echelle_militaire");
		List<String> i2 = List.of("grand_camp", "tente_officier", "tente_arsenal");
		List<String> j = List.of("forge_campagne", "atelier_reparation", "campement_avance");
		List<String> k2 = List.of("stock_projectiles", "obstacles_siege", "palissade_camp", "drapeau_victoire", "tas_boulets", "panneau_palissade",
				"pieu_defense");
		List<String> l = List.of("echafaudage_ruine", "mur_siege", "porte_forteresse");
		for (BatailleTypes.Name n : BatailleTypes.NAMES) {
			char g = n.series() == 2 ? (f.contains(n.key()) ? 'f' : g2.contains(n.key()) ? 'g' : h.contains(n.key()) ? 'h' : i2.contains(n.key()) ? 'i'
					: j.contains(n.key()) ? 'j' : k2.contains(n.key()) ? 'k' : l.contains(n.key()) ? 'l' : '?')
					: a.contains(n.key()) ? 'a' : b.contains(n.key()) ? 'b' : c.contains(n.key()) ? 'c' : d.contains(n.key()) ? 'd' : 'e';
			assertEquals(g, n.group(), n.key());
			assertEquals("models/entity/bataille_" + n.key() + ".bbmodel", n.model());
			for (BatailleTypes.Color col : BatailleTypes.COLORS) {
				// one look: the group's red atlas
				assertEquals("textures/entity/bataille_" + g + "_" + (n.colored() ? col.suffix() : "rouge") + ".png", n.texture(col));
			}
			assertTrue(n.width() > 0 && n.height() > 0 && n.depth() > 0, n.key());
		}
		assertEquals(5.5, BatailleTypes.name("tour_guet").height());
		assertEquals(13, BatailleTypes.name("feu_camp").light());
		assertEquals(13, BatailleTypes.name("epave_feu").light());
		assertEquals("e", BatailleTypes.get("tente_dechiree").agreement(), "posée");
		assertEquals("", BatailleTypes.get("camp_abandonne").agreement(), "posé");
		assertEquals("s", BatailleTypes.get("piquets_brises").agreement(), "posés");
		assertEquals("", BatailleTypes.get("caisses_detruites").agreement(), "le petit tas : posé");
		assertEquals("e", BatailleTypes.get("epee_plantee").agreement(), "posée");
		// series 2
		assertEquals("", BatailleTypes.get("trebuchet").agreement(), "le trébuchet : posé");
		assertEquals("e", BatailleTypes.get("baliste").agreement(), "posée");
		assertEquals("e", BatailleTypes.get("tour_mobile").agreement(), "posée");
		assertEquals("s", BatailleTypes.get("obstacles_siege").agreement(), "posés");
		assertEquals("e", BatailleTypes.get("echelle_militaire").agreement(), "posée");
		assertEquals("", BatailleTypes.get("contrepoids").agreement(), "posé");
		assertEquals(7.0, BatailleTypes.name("trebuchet").height(), "never made smaller");
		assertEquals(7.0, BatailleTypes.name("tour_mobile").height());
		assertEquals(13, BatailleTypes.name("forge_campagne").light());
		assertTrue(BatailleTypes.FIRES.containsAll(Set.of("forge_campagne", "campement_avance")));
		assertEquals(Set.of("trebuchet", "baliste", "belier", "tour_roulante", "tour_mobile"), BatailleTypes.ANIMATIONS.keySet());
		for (String key : BatailleTypes.ANIMATIONS.keySet()) {
			assertEquals(2, BatailleTypes.name(key).series(), key);
		}
		assertTrue(BatailleTypes.FIRES.containsAll(Set.of("feu_camp", "epave_feu")));
		assertEquals(Set.of("charrette_detruite", "charrette_renversee", "engin_siege"), BatailleTypes.CART_SMOKE);
		for (String k : BatailleTypes.FIRES) {
			assertNotNull(BatailleTypes.name(k), k);
		}
	}

	@Test
	void descriptorsReadWhenPresentElseRefused() throws Exception {
		List<String> missing = BatailleTypes.missing();
		int present = 0;
		for (TentType t : BatailleTypes.ALL) {
			BatailleTypes.Name n = BatailleTypes.nameOf(t);
			BatailleTypes.Color col = n.colored() ? BatailleTypes.colorOf(t) : BatailleTypes.Color.ROUGE;
			Path file = ASSETS.resolve("bataille/" + t.id() + ".json");
			boolean listed = missing.stream().anyMatch(m -> m.startsWith(t.id() + " "));
			if (!Files.exists(file)) {
				assertTrue(listed, t.id() + " no descriptor: listed as missing");
				assertFalse(BatailleTypes.available(t), t.id() + " cannot be placed");
				String msg = BatailleTypes.unavailableMessage(t);
				assertNotNull(msg, t.id());
				assertTrue(msg.startsWith("Impossible de poser « " + Character.toUpperCase(t.frenchName().charAt(0))), msg);
				assertTrue(msg.contains("pas encore disponible"), msg);
				TentType.Box e = t.extent();
				assertEquals(n.width(), e.width(), 1e-6, t.id());
				assertEquals(n.height(), e.height(), 1e-6, t.id());
				assertEquals(n.depth(), e.depth(), 1e-6, t.id());
				assertEquals(0.0, e.y0(), 1e-9);
				assertTrue(t.colliders().isEmpty() && t.ladders().isEmpty(), t.id() + " no invisible wall");
				assertEquals(n.model(), t.model());
				assertEquals(n.texture(col), t.texture());
				assertEquals(n.light(), t.light());
				continue;
			}
			present++;
			JsonObject root = json(file);
			assertFalse(listed, t.id() + " its descriptor is read (" + missing + ")");
			assertTrue(BatailleTypes.available(t), t.id());
			assertNull(BatailleTypes.unavailableMessage(t), t.id());
			assertEquals(root.get("model").getAsString(), t.model(), t.id());
			assertEquals(n.model(), t.model(), t.id() + " the model its colours share");
			assertEquals(root.get("texture").getAsString(), t.texture(), t.id());
			assertEquals(n.texture(col), t.texture(), t.id() + " its group's atlas in its colour");
			assertEquals(root.has("colliders") ? root.getAsJsonArray("colliders").size() : 0, t.colliders().size(), t.id());
			if (root.has("group")) {
				assertEquals(String.valueOf(n.group()), root.get("group").getAsString(), t.id());
			}
			if (n.colored()) {
				assertTrue(root.has("variant") && col.suffix().equals(root.get("variant").getAsString()), t.id() + " \"variant\": its colour");
			}
			// 1.40.0: the events of its triggered animations, when it declares any
			if (root.has("anims")) {
				assertEquals(root.getAsJsonObject("anims").size(), BatailleTypes.anims(t).size(), t.id() + " every animation of \"anims\" read");
				for (var e : root.getAsJsonObject("anims").entrySet()) {
					int declared = e.getValue().getAsJsonObject().has("events") ? e.getValue().getAsJsonObject().getAsJsonArray("events").size() : 0;
					assertEquals(declared, BatailleTypes.anims(t).get(e.getKey()).events().size(), t.id() + " " + e.getKey() + ": every event valid");
				}
			} else {
				assertTrue(BatailleTypes.anims(t).isEmpty(), t.id());
			}
			TentType.Box e = t.extent();
			assertTrue(e.y0() >= -0.01 && e.y0() <= 0.01, t.id() + " on the ground " + e);
			assertTrue(e.width() <= 12 && e.depth() <= 12 && e.height() <= 10, t.id() + " a decoration, not a building " + e);
			for (TentType.Box box : t.colliders()) {
				assertTrue(box.x0() >= e.x0() - 0.05 && box.x1() <= e.x1() + 0.05 && box.z0() >= e.z0() - 0.05 && box.z1() <= e.z1() + 0.05
						&& box.y0() >= -0.01 && box.y1() <= e.y1() + 0.05, t.id() + " no invisible wall: inside the extent " + box);
			}
		}
		// 1.41.0: and the siege additions whose descriptor is not there yet
		int siegeMissing = 0;
		for (TentType t : BatailleTypes.SIEGE) {
			siegeMissing += BatailleTypes.available(t) ? 0 : 1;
		}
		assertEquals(195 - present + siegeMissing, missing.size(), "every missing one listed once: " + missing);
		// what is not a battlefield object is never refused this way
		assertNull(BatailleTypes.unavailableMessage(TentTypes.ADVENTURER));
		assertFalse(BatailleTypes.available(TentTypes.ADVENTURER));
		assertNull(BatailleTypes.unavailableMessage(null));
	}

	@Test
	void sameListAsTheRegistryWriterAndRegistryFiles() throws Exception {
		String py = Files.readString(Path.of("tools/bataille/write_bataille_registry.py"), StandardCharsets.UTF_8);
		String names = py.substring(py.indexOf("NAMES = ["), py.indexOf("\n]", py.indexOf("NAMES = [")));
		Matcher m = Pattern.compile("\\(\\s*'([a-z_]+)'\\s*,\\s*(\"[^\"]*\"|'[^']*')\\s*,\\s*(\"[^\"]*\"|'[^']*')\\s*,\\s*(True|False)\\s*\\)").matcher(names);
		List<String[]> rows = new ArrayList<>();
		while (m.find()) {
			rows.add(new String[] {m.group(1), unquote(m.group(2)), unquote(m.group(3)), m.group(4)});
		}
		assertEquals(60, rows.size(), "the writer lists the sixty");
		for (int i = 0; i < rows.size(); i++) {
			BatailleTypes.Name n = BatailleTypes.NAMES.get(i);
			assertEquals(n.key(), rows.get(i)[0], "same order " + i);
			assertEquals(n.french(), rows.get(i)[1], n.key());
			assertEquals(n.english(), rows.get(i)[2], n.key());
			assertEquals(n.colored(), Boolean.parseBoolean(rows.get(i)[3].toLowerCase(Locale.ROOT)), n.key());
		}
		String colors = py.substring(py.indexOf("COLORS = ["), py.indexOf("\n]", py.indexOf("COLORS = [")));
		Matcher cm = Pattern.compile("\\(\\s*'([a-z]+)'\\s*,\\s*'([^']*)'\\s*,\\s*'([^']*)'\\s*\\)").matcher(colors);
		int k = 0;
		while (cm.find()) {
			BatailleTypes.Color c = BatailleTypes.COLORS.get(k++);
			assertEquals(c.suffix(), cm.group(1));
			assertEquals(c.french(), cm.group(2));
			assertEquals(c.english(), cm.group(3));
		}
		assertEquals(6, k, "the writer lists the six colours");
		JsonObject fr = json(ASSETS.resolve("lang/fr_fr.json")), en = json(ASSETS.resolve("lang/en_us.json"));
		assertEquals("Décorations — Champ de bataille", fr.get("itemGroup.medievalships.bataille").getAsString());
		assertEquals("Decorations — Battlefield", en.get("itemGroup.medievalships.bataille").getAsString());
		assertEquals("Tente de campagne déchirée (rouge sombre)", fr.get("block.medievalships.bataille_tente_dechiree_rouge").getAsString());
		assertEquals("Torn Field Tent (Dark Red)", en.get("block.medievalships.bataille_tente_dechiree_rouge").getAsString());
		assertEquals("Tour de guet effondrée", fr.get("block.medievalships.bataille_tour_guet").getAsString());
		assertEquals("Trébuchet opérationnel (bleu sombre)", fr.get("block.medievalships.bataille_trebuchet_bleu").getAsString());
		assertEquals("Operational Trebuchet (Dark Blue)", en.get("block.medievalships.bataille_trebuchet_bleu").getAsString());
		assertEquals("Tente d'officier (blanc sale)", fr.get("block.medievalships.bataille_tente_officier_blanc").getAsString());
		assertEquals("Military Ladder", en.get("block.medievalships.bataille_echelle_militaire").getAsString());
		Set<String> dragon = tag("dragon_immune"), wither = tag("wither_immune");
		for (TentType t : TentTypes.BATAILLE) { // 1.41.0: the siege additions too
			String key = "block.medievalships." + t.id();
			assertNotNull(fr.get(key), key);
			assertEquals(Character.toUpperCase(t.frenchName().charAt(0)) + t.frenchName().substring(1), fr.get(key).getAsString(), t.id());
			assertEquals(t.englishName(), en.get(key).getAsString(), t.id());
			JsonObject bs = json(ASSETS.resolve("blockstates/" + t.id() + ".json"));
			assertEquals(4, bs.getAsJsonObject("variants").size(), t.id() + " four facings");
			for (String f : new String[] {"north", "south", "west", "east"}) {
				assertEquals("medievalships:block/bataille", bs.getAsJsonObject("variants").getAsJsonObject("facing=" + f).get("model").getAsString());
			}
			JsonObject item = json(ASSETS.resolve("items/" + t.id() + ".json"));
			assertEquals("medievalships:item/" + t.id(), item.getAsJsonObject("model").get("model").getAsString());
			JsonObject im = json(ASSETS.resolve("models/item/" + t.id() + ".json"));
			assertEquals("medievalships:item/" + t.id(), im.getAsJsonObject("textures").get("layer0").getAsString());
			assertTrue(dragon.contains("medievalships:" + t.id()) && wither.contains("medievalships:" + t.id()), t.id() + " immune to the dragon and the Wither");
		}
		assertTrue(Files.exists(ASSETS.resolve("models/block/bataille.json")));
		// the older families' entries are still there
		assertEquals("Décorations de jungle", fr.get("itemGroup.medievalships.jungle").getAsString());
		for (TentType t : JungleTypes.ALL) {
			assertTrue(dragon.contains("medievalships:" + t.id()), t.id());
		}
	}

	private static String unquote(String s) {
		return s.substring(1, s.length() - 1);
	}

	private static Set<String> tag(String name) throws Exception {
		JsonObject o = json(Path.of("src/main/resources/data/minecraft/tags/block/" + name + ".json"));
		Set<String> out = new HashSet<>();
		for (JsonElement e : o.getAsJsonArray("values")) {
			assertTrue(out.add(e.getAsString()), name + ": listed once " + e);
		}
		assertFalse(o.get("replace").getAsBoolean(), name + " adds to the vanilla tag");
		return out;
	}

	private static JsonObject json(Path p) throws Exception {
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}

	@Test
	void fallbackEnvelopeIsValid() {
		for (BatailleTypes.Name n : BatailleTypes.NAMES) {
			for (BatailleTypes.Color c : n.colored() ? BatailleTypes.COLORS : List.of(BatailleTypes.Color.ROUGE)) {
				JsonObject o = JsonParser.parseString(BatailleTypes.fallbackJson(n, c)).getAsJsonObject();
				TentType t = TentType.parse(TentType.BATAILLE, n.id(c), n.frenchName(c), n.englishName(c), o);
				assertEquals(n.model(), t.model());
				assertEquals(n.texture(c), t.texture());
				assertEquals(n.light(), t.light());
				assertTrue(t.extent().width() > 0 && t.extent().height() > 0 && t.extent().depth() > 0, n.id(c));
				assertTrue(t.colliders().isEmpty() && t.ladders().isEmpty());
				assertEquals(n.colored(), o.has("variant"), n.id(c));
			}
		}
	}

	@Test
	void settingsSection() throws Exception {
		ServerSettings s = new ServerSettings();
		assertNotNull(s.bataille);
		assertTrue((Object) s.bataille != s.jungle && (Object) s.bataille != s.necro, "its own section");
		assertEquals(NecroSettings.DEFAULT_RENDER, s.bataille.renderDistance);
		assertTrue(s.bataille.particles && s.bataille.sounds && s.bataille.animation);
		assertFalse(s.bataille.cartSmoke, "the burnt carts' smoke is off by default");
		assertTrue(s.bataille.siegeAnimations && s.bataille.siegeSounds, "1.40.0: the siege engines' animations and their sounds on by default");
		assertEquals(1.0, s.bataille.particleChance);
		s.bataille.effectsDistance = 500;
		s.bataille.particleChance = 9;
		s.bataille.renderDistance = Double.NaN;
		s.sanitize();
		assertEquals(64.0, s.bataille.effectsDistance);
		assertEquals(BatailleSettings.MAX_PARTICLE_CHANCE, s.bataille.particleChance);
		assertEquals(NecroSettings.DEFAULT_RENDER, s.bataille.renderDistance);
		s.bataille.particleChance = Double.NaN;
		s.sanitize();
		assertEquals(BatailleSettings.DEFAULT_PARTICLE_CHANCE, s.bataille.particleChance);
		s.bataille = null;
		s.sanitize();
		assertNotNull(s.bataille, "an old config without the section gets the defaults");
		JsonObject o = JsonParser.parseString("{\"jungle\": {\"particles\": false}, \"bataille\": {\"cartSmoke\": true, \"animation\": false,"
				+ " \"sounds\": false, \"particleChance\": 0.5, \"effectsDistance\": 16}}").getAsJsonObject();
		ServerSettings read = new com.google.gson.Gson().fromJson(o, ServerSettings.class);
		read.sanitize();
		assertFalse(read.jungle.particles);
		assertTrue(read.bataille.particles, "the battlefield's settings are its own");
		assertTrue(read.bataille.cartSmoke && !read.bataille.animation && !read.bataille.sounds);
		assertTrue(read.bataille.siegeAnimations && read.bataille.siegeSounds, "absent: the defaults");
		ServerSettings off = new com.google.gson.Gson().fromJson("{\"bataille\": {\"siegeAnimations\": false, \"siegeSounds\": false}}", ServerSettings.class);
		off.sanitize();
		assertFalse(off.bataille.siegeAnimations || off.bataille.siegeSounds);
		assertEquals(0.5, read.bataille.particleChance);
		assertEquals(16.0, read.bataille.effectsDistance);
		// the sample config shows the section
		JsonObject sample = json(Path.of("config/medievalships.json")).getAsJsonObject("server").getAsJsonObject("bataille");
		assertNotNull(sample, "config/medievalships.json shows the bataille section");
		for (String key : new String[] {"particles", "sounds", "animation", "particleChance", "cartSmoke", "renderDistance", "effectsDistance",
				"siegeAnimations", "siegeSounds"}) {
			assertTrue(sample.has(key), "sample " + key);
		}
		assertFalse(sample.get("cartSmoke").getAsBoolean());
	}

	@Test
	void modelsFollowTheBoneContractWhenPresent() throws Exception {
		Pattern fx = Pattern.compile("^fx_(rise|smoke|drip|spore|soul|mist|bubble|flame|leaf|insect|glint|ember|blacksmoke|steam|cartsmoke|spark|impact)(_\\w+)?$");
		for (BatailleTypes.Name n : BatailleTypes.NAMES) {
			Path file = ASSETS.resolve(n.model());
			if (!Files.exists(file)) {
				continue;
			}
			BbModel m;
			try (Reader r = Files.newBufferedReader(file, StandardCharsets.UTF_8)) {
				m = new BbModel(r);
			}
			// 1.40.0: the siege engines' animations, with the names and modes of the brief; the server reads the same list
			List<SiegeAnimation.Clip> clips;
			try (Reader r = Files.newBufferedReader(file, StandardCharsets.UTF_8)) {
				clips = SiegeAnimation.readClips(r);
			}
			assertEquals(m.animations.size(), clips.size(), n.key() + " the server sees the client's animations");
			for (SiegeAnimation.Clip c : clips) {
				BbModel.Animation a = m.animations.get(c.name());
				assertNotNull(a, n.key() + " " + c.name());
				assertEquals(a.length, c.length(), 1e-4, n.key() + " " + c.name());
				assertEquals(a.loop.name(), c.loop().name(), n.key() + " " + c.name());
			}
			List<String> expected = BatailleTypes.ANIMATIONS.getOrDefault(n.key(), List.of());
			for (String name : expected) {
				SiegeAnimation.Clip c = SiegeAnimation.find(clips, name);
				assertNotNull(c, n.key() + ": the animation " + name + " of the brief (" + SiegeAnimation.names(clips) + ")");
				SiegeAnimation.Loop mode = name.equals("roues") ? SiegeAnimation.Loop.LOOP : name.equals("frappe") ? SiegeAnimation.Loop.ONCE
						: SiegeAnimation.Loop.HOLD;
				assertEquals(mode, c.loop(), n.key() + " " + name + ": its mode");
				assertTrue(c.length() > 0.2 && c.length() <= 10, n.key() + " " + name + ": its length " + c.length());
			}
			assertTrue(m.quadCount() > 0, n.key() + " has faces");
			for (BbModel.Bone b : m.bones) {
				if (b.name.startsWith("fx_")) {
					assertTrue(fx.matcher(b.name).matches(), n.key() + ": an emission point of the contract: " + b.name);
				}
				if (b.name.startsWith("flip_")) {
					assertTrue(NecroAnimation.flipIndex(b.name) >= 0, n.key() + ": a frame of the contract: " + b.name);
				}
				assertNull(NecroTypes.onlyVariant(b.name), n.key() + ": no necromantic variant on the battlefield: " + b.name);
			}
			// the descriptors' events name animations of the model and marks it has
			for (BatailleTypes.Color col : n.colored() ? BatailleTypes.COLORS : List.of(BatailleTypes.Color.ROUGE)) {
				Path desc = ASSETS.resolve("bataille/" + n.id(col) + ".json");
				if (!Files.exists(desc)) {
					continue;
				}
				for (var e : SiegeAnimation.readSpecs(json(desc)).entrySet()) {
					assertNotNull(m.animations.get(e.getKey()), n.id(col) + ": \"anims\" names an animation of the model: " + e.getKey());
					for (SiegeAnimation.Event ev : e.getValue().events()) {
						assertTrue(ev.point() == null || m.hasBone(ev.point()), n.id(col) + " " + e.getKey() + ": the point " + ev.point() + " is a bone");
						assertTrue(ev.time() <= m.animations.get(e.getKey()).length + 1e-3, n.id(col) + " " + e.getKey() + ": event within the animation");
					}
				}
			}
		}
	}

	// ------------------------------------------------------------------ 1.40.0: the triggered animations

	@Test
	void triggeredAnimationTiming() {
		// a hold animation keeps its last pose, a once one goes back to rest, a looping one (or boucle) wraps round
		assertEquals(1.0, SiegeAnimation.sampleTime(SiegeAnimation.Loop.HOLD, 3.5, 1.0, false), 1e-9);
		assertEquals(3.5, SiegeAnimation.sampleTime(SiegeAnimation.Loop.HOLD, 3.5, 99, false), 1e-9);
		assertEquals(0.5, SiegeAnimation.sampleTime(SiegeAnimation.Loop.HOLD, 3.5, 4.0, true), 1e-9, "boucle: wraps round");
		assertEquals(2.0, SiegeAnimation.sampleTime(SiegeAnimation.Loop.ONCE, 2.2, 2.0, false), 1e-9);
		assertTrue(Double.isNaN(SiegeAnimation.sampleTime(SiegeAnimation.Loop.ONCE, 2.2, 2.3, false)), "over: rest");
		assertEquals(0.1, SiegeAnimation.sampleTime(SiegeAnimation.Loop.ONCE, 2.2, 2.3, true), 1e-9, "frappe en boucle");
		assertEquals(1.0, SiegeAnimation.sampleTime(SiegeAnimation.Loop.LOOP, 2.0, 5.0, false), 1e-9);
		assertEquals(0.0, SiegeAnimation.sampleTime(SiegeAnimation.Loop.LOOP, 2.0, -1, false), 1e-9, "a client a little behind: the start");
		assertEquals(0.0, SiegeAnimation.sampleTime(SiegeAnimation.Loop.LOOP, 0, 3, false), 1e-9, "no length: its first pose");
		// the still pose far away: the last pose of a hold one, else rest
		assertEquals(4.0, SiegeAnimation.frozenTime(SiegeAnimation.Loop.HOLD, 4.0, false), 1e-9);
		assertTrue(Double.isNaN(SiegeAnimation.frozenTime(SiegeAnimation.Loop.HOLD, 4.0, true)));
		assertTrue(Double.isNaN(SiegeAnimation.frozenTime(SiegeAnimation.Loop.LOOP, 2.0, false)));
		assertTrue(Double.isNaN(SiegeAnimation.frozenTime(SiegeAnimation.Loop.ONCE, 2.2, false)));
		assertTrue(SiegeAnimation.finished(SiegeAnimation.Loop.HOLD, 3.5, 3.5, false));
		assertFalse(SiegeAnimation.finished(SiegeAnimation.Loop.HOLD, 3.5, 3.4, false));
		assertFalse(SiegeAnimation.finished(SiegeAnimation.Loop.LOOP, 2, 100, false));
		assertFalse(SiegeAnimation.finished(SiegeAnimation.Loop.ONCE, 2, 100, true));
		assertEquals(1.5, SiegeAnimation.elapsed(130, 100), 1e-9);
		assertEquals(0.0, SiegeAnimation.elapsed(90, 100), 1e-9);
		assertSame(SiegeAnimation.Loop.HOLD, SiegeAnimation.Loop.of("hold"));
		assertSame(SiegeAnimation.Loop.LOOP, SiegeAnimation.Loop.of("LOOP"));
		assertSame(SiegeAnimation.Loop.ONCE, SiegeAnimation.Loop.of(null));
		assertTrue(SiegeAnimation.validName("passerelle_ouvre"));
		assertFalse(SiegeAnimation.validName("stop"), "stop is the command's word");
		assertFalse(SiegeAnimation.validName("tir rapide"));
		assertFalse(SiegeAnimation.validName(""));
	}

	@Test
	void triggeredAnimationEvents() {
		JsonObject desc = JsonParser.parseString("{\"anims\": {\"tir\": {\"length\": 3.5, \"events\": [[0.35, \"release\"], [0.0, \"creak\"],"
				+ " [3.3, \"impact\", \"fx_impact_0\"], [1.0, \"explosion\"], [\"x\", \"creak\"], 5, [-1, \"dust\"]]},"
				+ " \"roues\": {\"length\": 2, \"events\": [[0.0, \"wheel\"], [1.0, \"WHEEL\"], [2.0, \"chain\"]]}, \"vide\": {}, \"faux\": 3}}")
				.getAsJsonObject();
		var specs = SiegeAnimation.readSpecs(desc);
		assertEquals(List.of("tir", "roues", "vide"), new ArrayList<>(specs.keySet()), "the malformed animation skipped");
		SiegeAnimation.Spec tir = specs.get("tir");
		assertEquals(3.5, tir.length(), 1e-9);
		assertEquals(3, tir.events().size(), "unknown types, non-numbers and negative times skipped");
		assertEquals("creak", tir.events().get(0).type(), "sorted by time");
		assertEquals("fx_impact_0", tir.events().get(2).point());
		assertNull(tir.events().get(0).point());
		assertTrue(specs.get("vide").events().isEmpty());
		assertTrue(SiegeAnimation.readSpecs(new JsonObject()).isEmpty());
		assertTrue(SiegeAnimation.readSpecs(null).isEmpty());
		// played once: each event once, never after the end, the start included from just before 0
		List<String> got = new ArrayList<>();
		SiegeAnimation.eventsBetween(tir, 3.5, false, -1e-3, 0.4, e -> got.add(e.type()));
		assertEquals(List.of("creak", "release"), got);
		got.clear();
		SiegeAnimation.eventsBetween(tir, 3.5, false, 0.4, 0.4, e -> got.add(e.type()));
		assertTrue(got.isEmpty(), "nothing between a moment and itself");
		SiegeAnimation.eventsBetween(tir, 3.5, false, 0.4, 100, e -> got.add(e.type()));
		assertEquals(List.of("impact"), got);
		got.clear();
		SiegeAnimation.eventsBetween(tir, 3.5, false, 3.4, 100, e -> got.add(e.type()));
		assertTrue(got.isEmpty(), "a hold animation over: nothing more");
		// looping: once per cycle; an event at the very end comes at the next start
		SiegeAnimation.Spec roues = specs.get("roues");
		got.clear();
		SiegeAnimation.eventsBetween(roues, 2, true, -1e-3, 4.5, e -> got.add(e.type()));
		assertEquals(List.of("wheel", "chain", "wheel", "wheel", "chain", "wheel", "wheel", "chain"), got);
		got.clear();
		SiegeAnimation.eventsBetween(roues, 2, true, 1000.5, 1001.5, e -> got.add(e.type()));
		assertEquals(List.of("wheel"), got, "the cycle under way");
		got.clear();
		SiegeAnimation.eventsBetween(roues, 2, true, 0, 1000, e -> got.add(e.type()));
		assertTrue(got.size() <= 4 * 3, "a client back after a long while: at most the last cycles (" + got.size() + ")");
		// a once animation started with boucle loops its events too
		got.clear();
		SiegeAnimation.eventsBetween(tir, 3.5, true, 3.4, 6.9, e -> got.add(e.type()));
		assertEquals(List.of("creak", "release", "impact"), got);
		assertEquals(List.of("creak", "release", "twang", "whoosh", "impact", "dust", "wheel", "chain"), SiegeAnimation.EVENT_TYPES);
	}

	@Test
	void clipsReadLikeTheModel() throws Exception {
		Path galley = ASSETS.resolve("models/entity/galley.bbmodel");
		List<SiegeAnimation.Clip> clips;
		try (Reader r = Files.newBufferedReader(galley, StandardCharsets.UTF_8)) {
			clips = SiegeAnimation.readClips(r);
		}
		BbModel m;
		try (Reader r = Files.newBufferedReader(galley, StandardCharsets.UTF_8)) {
			m = new BbModel(r);
		}
		assertFalse(clips.isEmpty(), "the galley has animations");
		assertEquals(m.animations.size(), clips.size());
		for (SiegeAnimation.Clip c : clips) {
			assertEquals(m.animations.get(c.name()).loop.name(), c.loop().name(), c.name());
			assertEquals(m.animations.get(c.name()).length, c.length(), 1e-4, c.name());
		}
		assertTrue(SiegeAnimation.readClips(new java.io.StringReader("pas du json")).isEmpty());
		assertTrue(SiegeAnimation.readClips(new java.io.StringReader("{\"elements\": []}")).isEmpty());
		assertEquals("aucune", SiegeAnimation.names(List.of()));
		// an object whose model is not there has none; what is not a battlefield object neither, and is refused in French
		for (TentType t : BatailleTypes.ALL) {
			if (!BatailleTypes.available(t)) {
				assertTrue(BatailleTypes.clips(t).isEmpty(), t.id());
				assertNotNull(BatailleTypes.animationProblem(t, "tir"), t.id());
			}
		}
		assertTrue(BatailleTypes.clips(TentTypes.ADVENTURER).isEmpty());
		assertEquals("Ce n'est pas une décoration de champ de bataille.", BatailleTypes.animationProblem(TentTypes.ADVENTURER, "tir"));
		TentType wall = BatailleTypes.get("mur_effondre");
		if (BatailleTypes.available(wall) && BatailleTypes.clips(wall).isEmpty()) {
			assertEquals("« Mur effondré » n'a aucune animation.", BatailleTypes.animationProblem(wall, "tir"));
		}
		for (String key : BatailleTypes.ANIMATIONS.keySet()) {
			TentType engine = BatailleTypes.get(key);
			if (BatailleTypes.available(engine) && !BatailleTypes.clips(engine).isEmpty()) {
				String msg = BatailleTypes.animationProblem(engine, "inconnue");
				assertTrue(msg.contains("n'a pas d'animation « inconnue »") && msg.contains(BatailleTypes.ANIMATIONS.get(key).get(0)), msg);
				assertNull(BatailleTypes.animationProblem(engine, BatailleTypes.ANIMATIONS.get(key).get(0)));
			}
		}
	}

	/** The procedural bones a keyframed bone carries follow its pose: moved at rest by the parents' delta, as the full render. */
	@Test
	void procedureBonesFollowTheirKeyframedParents() {
		String model = "{\"resolution\": {\"width\": 16, \"height\": 16}, \"elements\": [{\"uuid\": \"c1\", \"name\": \"flag\","
				+ " \"from\": [-1, 16, -1], \"to\": [1, 24, 0], \"origin\": [0, 0, 0], \"faces\": {\"north\": {\"uv\": [0, 0, 2, 8],"
				+ " \"texture\": 0}, \"south\": {\"uv\": [0, 0, 2, 8], \"texture\": 0}}}], \"outliner\": [{\"name\": \"bras\", \"uuid\": \"b1\","
				+ " \"origin\": [0, 4, 0], \"rotation\": [0, 15, 0], \"children\": [{\"name\": \"wave_1\", \"uuid\": \"b2\", \"origin\": [0, 16, 0],"
				+ " \"children\": [\"c1\"]}]}], \"animations\": [{\"name\": \"tir\", \"loop\": \"hold\", \"length\": 1, \"animators\": {\"b1\":"
				+ " {\"name\": \"bras\", \"type\": \"bone\", \"keyframes\": [{\"channel\": \"rotation\", \"time\": 0, \"data_points\": [{\"x\": 0,"
				+ " \"y\": 0, \"z\": 0}]}, {\"channel\": \"rotation\", \"time\": 1, \"data_points\": [{\"x\": -70, \"y\": 10, \"z\": 20}]},"
				+ " {\"channel\": \"position\", \"time\": 1, \"data_points\": [{\"x\": 3, \"y\": 5, \"z\": -2}]}]}}}]}";
		BbModel m = new BbModel(new java.io.StringReader(model));
		BbModel.Bone wave = m.bonesByName.get("wave_1");
		assertTrue(wave.isAnimated(), "carried by the animated arm");
		assertTrue(m.animations.get("tir").animatesAny("bras") && !m.animations.get("tir").animatesAny("projectile"));
		BbModel.Pose rest = m.newPose();
		float[] none = m.parentDelta(rest, wave);
		assertNotNull(none);
		float[] identity = {1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0};
		for (int i = 0; i < 12; i++) {
			assertEquals(identity[i], none[i], 1e-4, "at rest: no delta, " + i);
		}
		assertNull(m.parentDelta(rest, m.bonesByName.get("bras")), "a root has no parent to follow");
		BbModel.Pose pose = m.newPose();
		m.apply(pose, "tir", 1f, 1f);
		float[] d = m.parentDelta(pose, wave);
		List<float[]> full = new ArrayList<>(), part = new ArrayList<>();
		m.render(pose, (p, uv, n, glow) -> full.add(p.clone()));
		m.renderPart(pose, wave, (p, uv, n, glow) -> part.add(p.clone()));
		assertEquals(full.size(), part.size());
		assertEquals(2, full.size());
		// the renderer's conversion of the delta (Blockbench pixels) into model-local blocks: x = -bbX/16, y = bbY/16, z = -bbZ/16
		float[] sign = {-1, 1, -1};
		for (int q = 0; q < full.size(); q++) {
			for (int k = 0; k < 4; k++) {
				float[] v = {part.get(q)[k * 3], part.get(q)[k * 3 + 1], part.get(q)[k * 3 + 2]};
				for (int i = 0; i < 3; i++) {
					float out = sign[i] * d[i * 4 + 3] / 16f;
					for (int j = 0; j < 3; j++) {
						out += sign[i] * sign[j] * d[i * 4 + j] * v[j];
					}
					assertEquals(full.get(q)[k * 3 + i], out, 1e-4, "quad " + q + " corner " + k + " axis " + i);
				}
			}
		}
	}

	/** The descriptors' JSON arrays, when present, are boxes of six numbers (a model generator's slip never breaks the start). */
	@Test
	void descriptorArraysAreNumbers() throws Exception {
		for (TentType t : BatailleTypes.ALL) {
			Path file = ASSETS.resolve("bataille/" + t.id() + ".json");
			if (!Files.exists(file)) {
				continue;
			}
			JsonObject root = json(file);
			assertEquals(6, root.getAsJsonArray("extent").size(), t.id() + " extent");
			for (String key : new String[] {"colliders", "ladders"}) {
				if (root.has(key) && root.get(key).isJsonArray()) {
					for (JsonElement e : root.getAsJsonArray(key)) {
						JsonArray a = e.getAsJsonArray();
						assertEquals(6, a.size(), t.id() + " " + key);
						for (JsonElement v : a) {
							assertTrue(v.isJsonPrimitive() && v.getAsJsonPrimitive().isNumber(), t.id() + " " + key + " " + a);
						}
					}
				}
			}
		}
	}
}
