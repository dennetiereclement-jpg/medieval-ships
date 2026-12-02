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
 * The battlefield decorations (1.39.0): the fixed list of thirty (twenty decorations then ten modular elements, twelve in six
 * cloth colours) gives ninety ids {@code bataille_<name>[_<colour>]} in the order of the tab (each coloured one followed by
 * its colours: red, blue, green, beige, black, white), of the family "bataille", registered after the wrecks; the colours'
 * names in both languages; the same list as {@code tools/bataille/write_bataille_registry.py} and its registry files
 * (blockstates, items, item models, names, immunity tags); each object read from its descriptor when there is one, else the
 * agreed default envelope, listed as missing and refused when placed (a French message); the settings section
 * {@code bataille} (with {@code cartSmoke} off by default); the models, when present, follow the bone contract (the new
 * points {@code fx_ember}, {@code fx_blacksmoke}, {@code fx_steam}, {@code fx_cartsmoke}).
 */
public class BatailleTest {
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final List<String> KEYS = List.of("charrette_detruite", "charrette_renversee", "camp_abandonne", "tente_dechiree", "camp_soins",
			"piquets_brises", "tour_guet", "ruine_batiment", "entree_ruine", "mur_effondre", "stock_ravitaillement", "feu_camp", "poste_commandement",
			"obstacle_anticavalerie", "ratelier_armes", "banniere_bataille", "tombe_soldat", "fosse_commune", "epave_feu", "engin_siege",
			"roue_cassee", "pieu_incline", "pieu_brise", "poutre_carbonisee", "tas_gravats", "toile_dechiree", "bouclier", "epee_plantee", "casque",
			"caisses_detruites");
	/** The twelve in six colours (V of the brief). */
	private static final Set<String> COLORED = Set.of("charrette_detruite", "camp_abandonne", "tente_dechiree", "camp_soins", "piquets_brises",
			"entree_ruine", "stock_ravitaillement", "poste_commandement", "ratelier_armes", "banniere_bataille", "toile_dechiree", "bouclier");
	private static final List<String> SUFFIXES = List.of("rouge", "bleu", "vert", "beige", "noir", "blanc");

	/** The ninety ids the brief lists, in the order of the tab. */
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
	void ninetyIdsFromTheFixedList() {
		assertEquals(30, BatailleTypes.NAMES.size());
		assertEquals(20, BatailleTypes.DECORATIONS);
		assertEquals(12, BatailleTypes.NAMES.stream().filter(BatailleTypes.Name::colored).count());
		assertEquals(BatailleTypes.COLORED, BatailleTypes.NAMES.stream().filter(BatailleTypes.Name::colored).count());
		assertEquals(90, BatailleTypes.COUNT);
		assertEquals(12 * 6 + 18, BatailleTypes.COUNT);
		assertEquals(90, BatailleTypes.ALL.size());
		assertSame(BatailleTypes.ALL, TentTypes.BATAILLE);
		List<String> ids = expectedIds();
		assertEquals(90, ids.size());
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
			assertEquals(KEYS.indexOf(n.key()) >= 20, n.element(), id + " decoration or modular element");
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
		assertEquals(30, BatailleTypes.firstLooks().size());
		assertEquals("bataille_tente_dechiree_rouge", BatailleTypes.firstLooks().get(3).id());
		assertEquals("bataille_tour_guet", BatailleTypes.firstLooks().get(6).id());
		for (TentType t : TentTypes.PROPS) {
			assertFalse(t.isBataille(), t.id());
		}
		// registered after the wrecks, last
		int start = TentTypes.PROPS.size() + NecroTypes.COUNT + JungleTypes.COUNT + WreckTypes.COUNT;
		assertEquals(start + 90, TentTypes.REGISTERED.size());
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
		for (BatailleTypes.Name n : BatailleTypes.NAMES) {
			char g = a.contains(n.key()) ? 'a' : b.contains(n.key()) ? 'b' : c.contains(n.key()) ? 'c' : d.contains(n.key()) ? 'd' : 'e';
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
			TentType.Box e = t.extent();
			assertTrue(e.y0() >= -0.01 && e.y0() <= 0.01, t.id() + " on the ground " + e);
			assertTrue(e.width() <= 12 && e.depth() <= 12 && e.height() <= 10, t.id() + " a decoration, not a building " + e);
			for (TentType.Box box : t.colliders()) {
				assertTrue(box.x0() >= e.x0() - 0.05 && box.x1() <= e.x1() + 0.05 && box.z0() >= e.z0() - 0.05 && box.z1() <= e.z1() + 0.05
						&& box.y0() >= -0.01 && box.y1() <= e.y1() + 0.05, t.id() + " no invisible wall: inside the extent " + box);
			}
		}
		assertEquals(90 - present, missing.size(), "every missing one listed once: " + missing);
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
		assertEquals(30, rows.size(), "the writer lists the thirty");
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
		Set<String> dragon = tag("dragon_immune"), wither = tag("wither_immune");
		for (TentType t : BatailleTypes.ALL) {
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
		assertEquals(0.5, read.bataille.particleChance);
		assertEquals(16.0, read.bataille.effectsDistance);
		// the sample config shows the section
		JsonObject sample = json(Path.of("config/medievalships.json")).getAsJsonObject("server").getAsJsonObject("bataille");
		assertNotNull(sample, "config/medievalships.json shows the bataille section");
		for (String key : new String[] {"particles", "sounds", "animation", "particleChance", "cartSmoke", "renderDistance", "effectsDistance"}) {
			assertTrue(sample.has(key), "sample " + key);
		}
		assertFalse(sample.get("cartSmoke").getAsBoolean());
	}

	@Test
	void modelsFollowTheBoneContractWhenPresent() throws Exception {
		Pattern fx = Pattern.compile("^fx_(rise|smoke|drip|spore|soul|mist|bubble|flame|leaf|insect|glint|ember|blacksmoke|steam|cartsmoke)(_\\w+)?$");
		for (BatailleTypes.Name n : BatailleTypes.NAMES) {
			Path file = ASSETS.resolve(n.model());
			if (!Files.exists(file)) {
				continue;
			}
			BbModel m;
			try (Reader r = Files.newBufferedReader(file, StandardCharsets.UTF_8)) {
				m = new BbModel(r);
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
