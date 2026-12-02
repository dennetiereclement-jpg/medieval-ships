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
import java.util.Set;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.client.model.BbModel;

/**
 * The jungle decorations (1.37.0): the fixed list of twenty gives twenty ids {@code jungle_<name>} in the order of the
 * reference sheet (the same list as {@code tools/jungle/write_jungle_registry.py}), of the family "jungle", out of the
 * older props' list and after the necromantic decorations in the registered ones; each read from its descriptor when there
 * is one, else the agreed default envelope (and listed as missing); names, genders and registry files in both languages;
 * the settings section; the descriptors' ladders read and turned with the facing like the collision boxes, each with its
 * back rest on the side of the decoration; the models, when present, follow the bone contract.
 */
public class JungleTest {
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final List<String> KEYS = List.of("charrette_renversee", "camp_abandonne", "statue_moussue", "totem_casse", "pont_corde",
			"piege_pointes", "cage_prisonnier", "caisses_exploration", "arche_ruinee", "colonne_brisee", "autel_sacrificiel", "disque_ancien",
			"bannieres_rituelles", "lanternes_suspendues", "paniers_tresses", "plateforme_observation", "statue_serpent", "arche_naturelle",
			"epave_tente", "bassin_ancien");

	@Test
	void twentyIdsFromTheFixedList() {
		assertEquals(20, JungleTypes.NAMES.size());
		assertEquals(20, JungleTypes.COUNT);
		assertEquals(20, JungleTypes.ALL.size());
		assertSame(JungleTypes.ALL, TentTypes.JUNGLE);
		Set<String> seen = new HashSet<>();
		for (int i = 0; i < KEYS.size(); i++) {
			TentType t = JungleTypes.ALL.get(i);
			String id = "jungle_" + KEYS.get(i);
			assertEquals(id, t.id(), "the order of the reference sheet");
			assertTrue(seen.add(id));
			assertEquals(TentType.JUNGLE, t.group());
			assertTrue(t.isJungle() && t.isAnyDecoration() && !t.isNecro() && !t.isDecoration() && !t.isWorkshop() && !t.isCart(), id);
			assertSame(t, JungleTypes.get(KEYS.get(i)));
			assertSame(t, JungleTypes.byId(id));
			assertSame(t, JungleTypes.byId("medievalships:" + id.toUpperCase(java.util.Locale.ROOT)));
			assertSame(t, JungleTypes.byId(KEYS.get(i)), "without its jungle_ prefix");
			assertSame(t, TentTypes.byId(id), "the props' lookup finds it");
			assertNull(NecroTypes.variantOf(t), "no variant");
			assertNull(NecroTypes.look(t), "no variant: no only_<variant> bone hidden");
			assertTrue(t.seats().isEmpty() && !t.hasTargets() && !t.hasHazard() && t.muzzle() == null && t.profession() == null, id);
		}
		for (TentType t : TentTypes.PROPS) {
			assertFalse(t.isJungle(), t.id());
		}
		int start = TentTypes.PROPS.size() + NecroTypes.COUNT;
		assertEquals(TentTypes.JUNGLE, TentTypes.REGISTERED.subList(start, start + JungleTypes.COUNT), "registered after the necromantic ones");
		// 1.38.0: the wrecks come after them; 1.39.0: then the battlefield decorations, last
		assertEquals(TentTypes.WRECKS, TentTypes.REGISTERED.subList(start + JungleTypes.COUNT, start + JungleTypes.COUNT + WreckTypes.COUNT));
		assertEquals(TentTypes.BATAILLE, TentTypes.REGISTERED.subList(start + JungleTypes.COUNT + WreckTypes.COUNT, TentTypes.REGISTERED.size()));
		// the jungle's camp has no variant, the necromantic one always has its own
		assertSame(JungleTypes.get("camp_abandonne"), TentTypes.byId("camp_abandonne"));
		assertSame(NecroTypes.get("camp_abandonne", NecroTypes.Variant.SANG), TentTypes.byId("camp_abandonne_sang"));
		assertSame(JungleTypes.get("autel_sacrificiel"), TentTypes.byId("jungle_autel_sacrificiel"));
		assertNull(JungleTypes.byId("jungle_inconnu"));
		// every registered id is unique (the 160 necromantic, the 20 jungle and the older props)
		Set<String> all = new HashSet<>();
		for (TentType t : TentTypes.REGISTERED) {
			assertTrue(all.add(t.id()), "unique " + t.id());
		}
	}

	@Test
	void groupsSizesAndGenders() {
		String a = "charrette_renversee camp_abandonne totem_casse piege_pointes cage_prisonnier caisses_exploration epave_tente";
		String b = "statue_moussue arche_ruinee colonne_brisee autel_sacrificiel disque_ancien statue_serpent arche_naturelle";
		for (JungleTypes.Name n : JungleTypes.NAMES) {
			char g = a.contains(n.key()) ? 'a' : b.contains(n.key()) ? 'b' : 'c';
			assertEquals(g, n.group(), n.key());
			assertEquals("textures/entity/jungle_" + g + ".png", n.texture());
			assertEquals("models/entity/jungle_" + n.key() + ".bbmodel", n.model());
		}
		assertEquals(8.0, JungleTypes.name("pont_corde").width());
		assertEquals(5.0, JungleTypes.name("plateforme_observation").height());
		assertEquals("e", JungleTypes.get("charrette_renversee").agreement(), "posée");
		assertEquals("", JungleTypes.get("pont_corde").agreement(), "posé");
		assertEquals("es", JungleTypes.get("bannieres_rituelles").agreement(), "posées");
		assertEquals("s", JungleTypes.get("paniers_tresses").agreement(), "posés");
		assertEquals("charrette d'explorateur renversée", JungleTypes.get("charrette_renversee").frenchName());
		assertEquals("Overturned Explorer's Cart", JungleTypes.get("charrette_renversee").englishName());
	}

	@Test
	void descriptorsReadWhenPresent() throws Exception {
		List<String> missing = JungleTypes.missing();
		for (TentType t : JungleTypes.ALL) {
			JungleTypes.Name n = JungleTypes.nameOf(t);
			Path file = ASSETS.resolve("jungle/" + t.id() + ".json");
			boolean listed = missing.stream().anyMatch(m -> m.startsWith(t.id() + " "));
			if (!Files.exists(file)) {
				assertTrue(listed, t.id() + " no descriptor: listed as missing");
				TentType.Box e = t.extent();
				assertEquals(n.width(), e.width(), 1e-6, t.id());
				assertEquals(n.height(), e.height(), 1e-6, t.id());
				assertEquals(n.depth(), e.depth(), 1e-6, t.id());
				assertEquals(0.0, e.y0(), 1e-9);
				assertTrue(t.colliders().isEmpty() && t.ladders().isEmpty(), t.id() + " no invisible wall");
				assertEquals(n.model(), t.model());
				assertEquals(n.texture(), t.texture());
				assertEquals(n.light(), t.light());
				continue;
			}
			JsonObject root;
			try (Reader r = Files.newBufferedReader(file, StandardCharsets.UTF_8)) {
				root = JsonParser.parseReader(r).getAsJsonObject();
			}
			assertFalse(listed, t.id() + " its descriptor is read (" + missing + ")");
			assertEquals(root.get("model").getAsString(), t.model(), t.id());
			assertEquals(root.get("texture").getAsString(), t.texture(), t.id());
			assertEquals(root.has("colliders") ? root.getAsJsonArray("colliders").size() : 0, t.colliders().size(), t.id());
			assertEquals(root.has("ladders") ? root.getAsJsonArray("ladders").size() : 0, t.ladders().size(), t.id());
			if (root.has("group")) {
				assertEquals(String.valueOf(n.group()), root.get("group").getAsString(), t.id());
			}
			TentType.Box e = t.extent();
			assertTrue(e.y0() >= -0.01 && e.y0() <= 0.01, t.id() + " on the ground " + e);
			assertTrue(e.width() <= 12 && e.depth() <= 12 && e.height() <= 10, t.id() + " a decoration, not a building " + e);
			for (TentType.Box b : t.colliders()) {
				assertTrue(b.x0() >= e.x0() - 0.05 && b.x1() <= e.x1() + 0.05 && b.z0() >= e.z0() - 0.05 && b.z1() <= e.z1() + 0.05
						&& b.y0() >= -0.01 && b.y1() <= e.y1() + 0.05, t.id() + " no invisible wall: inside the extent " + b);
			}
			// a ladder near its decoration: its foot may lean a little out of the extent (the collisions' registry covers it)
			for (TentType.Box b : t.ladders()) {
				assertTrue(b.x0() >= e.x0() - 0.6 && b.x1() <= e.x1() + 0.6 && b.z0() >= e.z0() - 0.6 && b.z1() <= e.z1() + 0.6
						&& b.y0() >= -0.01 && b.y1() <= e.y1() + 0.6, t.id() + " ladder " + b);
			}
		}
		// the lookout platform has its ladder, once its descriptor is there
		if (Files.exists(ASSETS.resolve("jungle/jungle_plateforme_observation.json"))) {
			assertFalse(JungleTypes.get("plateforme_observation").ladders().isEmpty(), "the lookout platform's ladder");
		}
	}

	@Test
	void sameListAsTheRegistryWriterAndRegistryFiles() throws Exception {
		String py = Files.readString(Path.of("tools/jungle/write_jungle_registry.py"), StandardCharsets.UTF_8);
		Matcher m = Pattern.compile("\\(\\s*'([a-z_]+)'\\s*,\\s*(\"[^\"]*\"|'[^']*')\\s*,\\s*(\"[^\"]*\"|'[^']*')\\s*\\)")
				.matcher(py.substring(py.indexOf("NAMES = ["), py.indexOf("\n]", py.indexOf("NAMES = ["))));
		List<String[]> rows = new ArrayList<>();
		while (m.find()) {
			rows.add(new String[] {m.group(1), m.group(2).substring(1, m.group(2).length() - 1), m.group(3).substring(1, m.group(3).length() - 1)});
		}
		assertEquals(20, rows.size(), "the writer lists the twenty");
		for (int i = 0; i < rows.size(); i++) {
			JungleTypes.Name n = JungleTypes.NAMES.get(i);
			assertEquals(n.key(), rows.get(i)[0], "same order " + i);
			assertEquals(n.french(), rows.get(i)[1], n.key());
			assertEquals(n.english(), rows.get(i)[2], n.key());
		}
		JsonObject fr = json(ASSETS.resolve("lang/fr_fr.json")), en = json(ASSETS.resolve("lang/en_us.json"));
		assertEquals("Décorations de jungle", fr.get("itemGroup.medievalships.jungle").getAsString());
		assertEquals("Jungle Decorations", en.get("itemGroup.medievalships.jungle").getAsString());
		assertEquals("Charrette d'explorateur renversée", fr.get("block.medievalships.jungle_charrette_renversee").getAsString());
		Set<String> dragon = tag("dragon_immune"), wither = tag("wither_immune");
		for (TentType t : JungleTypes.ALL) {
			String key = "block.medievalships." + t.id();
			assertEquals(Character.toUpperCase(t.frenchName().charAt(0)) + t.frenchName().substring(1), fr.get(key).getAsString(), t.id());
			assertEquals(t.englishName(), en.get(key).getAsString(), t.id());
			JsonObject bs = json(ASSETS.resolve("blockstates/" + t.id() + ".json"));
			assertEquals(4, bs.getAsJsonObject("variants").size(), t.id() + " four facings");
			assertEquals("medievalships:block/jungle", bs.getAsJsonObject("variants").getAsJsonObject("facing=south").get("model").getAsString());
			assertTrue(Files.exists(ASSETS.resolve("items/" + t.id() + ".json")), t.id() + " item definition");
			JsonObject im = json(ASSETS.resolve("models/item/" + t.id() + ".json"));
			assertEquals("medievalships:item/" + t.id(), im.getAsJsonObject("textures").get("layer0").getAsString());
			assertTrue(dragon.contains("medievalships:" + t.id()) && wither.contains("medievalships:" + t.id()), t.id() + " immune to the dragon and the Wither");
		}
		for (TentType t : NecroTypes.ALL) {
			assertTrue(dragon.contains("medievalships:" + t.id()) && wither.contains("medievalships:" + t.id()), t.id() + " immune to the dragon and the Wither");
		}
		assertTrue(Files.exists(ASSETS.resolve("models/block/jungle.json")));
	}

	private static Set<String> tag(String name) throws Exception {
		JsonObject o = json(Path.of("src/main/resources/data/minecraft/tags/block/" + name + ".json"));
		Set<String> out = new HashSet<>();
		for (var e : o.getAsJsonArray("values")) {
			out.add(e.getAsString());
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
		for (JungleTypes.Name n : JungleTypes.NAMES) {
			JsonObject o = JsonParser.parseString(JungleTypes.fallbackJson(n)).getAsJsonObject();
			TentType t = TentType.parse(TentType.JUNGLE, n.id(), n.french(), n.english(), o);
			assertEquals(n.model(), t.model());
			assertEquals(n.texture(), t.texture());
			assertTrue(t.extent().width() > 0 && t.extent().height() > 0 && t.extent().depth() > 0, n.id());
			assertTrue(t.colliders().isEmpty() && t.ladders().isEmpty());
		}
	}

	@Test
	void settingsSection() {
		ServerSettings s = new ServerSettings();
		assertNotNull(s.jungle);
		assertTrue(s.jungle != s.necro, "its own section");
		assertEquals(NecroSettings.DEFAULT_RENDER, s.jungle.renderDistance);
		assertTrue(s.jungle.particles && s.jungle.sounds);
		s.jungle.effectsDistance = 500;
		s.jungle.renderDistance = Double.NaN;
		s.sanitize();
		assertEquals(64.0, s.jungle.effectsDistance);
		assertEquals(NecroSettings.DEFAULT_RENDER, s.jungle.renderDistance);
		s.jungle = null;
		s.sanitize();
		assertNotNull(s.jungle, "an old config without the section gets the defaults");
		JsonObject o = JsonParser.parseString("{\"necro\": {\"particles\": false}}").getAsJsonObject();
		ServerSettings read = new com.google.gson.Gson().fromJson(o, ServerSettings.class);
		read.sanitize();
		assertFalse(read.necro.particles);
		assertTrue(read.jungle.particles, "the jungle's settings are its own");
	}

	// ------------------------------------------------------------------ ladders (JSON "ladders")

	private static TentType withLadder(String ladders) {
		String json = "{\"model\": \"models/entity/x.bbmodel\", \"texture\": \"textures/entity/x.png\", \"extent\": [-1.75, 0, -1.75, 1.75, 5, 1.75],"
				+ " \"colliders\": [[-1.5, 3.0, -1.5, 1.5, 3.2, 1.5]], \"ladders\": " + ladders + "}";
		return TentType.parse(TentType.JUNGLE, "x", "x", "x", JsonParser.parseString(json).getAsJsonObject());
	}

	@Test
	void laddersReadAndTurnedLikeTheColliders() {
		// a ladder at the front of a platform (+z), from the ground to the floor + 0.2
		TentType t = withLadder("[[-0.5, 0.0, 1.5, 0.5, 3.4, 1.75]]");
		assertTrue(t.hasLadders());
		assertEquals(1, t.ladders().size());
		TentType.Box l = t.ladders().get(0);
		assertEquals(new TentType.Box(-0.5, 0.0, 1.5, 0.5, 3.4, 1.75), l);
		for (int q = 0; q < 4; q++) {
			assertEquals(TentType.rotate(l, q), t.ladders(q).get(0), "turned like a collision box, quarter " + q);
			assertEquals(TentType.rotate(t.colliders().get(0), q), t.colliders(q).get(0));
		}
		// facing west (quarter 1): local +z goes to -x
		TentType.Box w = t.ladders(TentType.WEST).get(0);
		assertEquals(-1.75, w.x0(), 1e-9);
		assertEquals(-1.5, w.x1(), 1e-9);
		assertEquals(-0.5, w.z0(), 1e-9);
		assertEquals(0.5, w.z1(), 1e-9);
		assertEquals(3.4, w.y1(), 1e-9);
		// its back rest: on the platform's side (towards the centre, -z), as high and wide as the ladder, thin
		TentType.Box back = t.ladderBacks(TentType.SOUTH).get(0);
		assertEquals(new TentType.Box(-0.5, 0.0, 1.5, 0.5, 3.4, 1.5 + TentType.LADDER_BACK), back);
		for (int q = 0; q < 4; q++) {
			assertEquals(TentType.rotate(back, q), t.ladderBacks(q).get(0), "the rest turns with it, quarter " + q);
		}
		// a ladder on the right side (+x): its rest on its -x face; a thin ladder box: at most half of it
		TentType.Box side = TentType.ladderBack(new TentType.Box(1.5, 0, -0.5, 1.6, 3, 0.5), new TentType.Box(-2, 0, -2, 2, 5, 2));
		assertEquals(new TentType.Box(1.5, 0, -0.5, 1.55, 3, 0.5), side);
		TentType.Box behind = TentType.ladderBack(new TentType.Box(-0.5, 0, -2, 0.5, 3, -1.5), new TentType.Box(-2, 0, -2, 2, 5, 2));
		assertEquals(new TentType.Box(-0.5, 0, -1.5 - TentType.LADDER_BACK, 0.5, 3, -1.5), behind, "a ladder at the back leans on its +z face");
		// corners in any order are sorted, broken entries skipped
		TentType u = withLadder("[[0.5, 3.4, 1.75, -0.5, 0.0, 1.5], [1, 2, 3], \"x\", [0, 0, 0, 0, 1, 1], [0, 0, 0, 1, 1, \"a\"]]");
		assertEquals(List.of(new TentType.Box(-0.5, 0.0, 1.5, 0.5, 3.4, 1.75)), u.ladders());
		// none: most props
		TentType none = withLadder("null");
		assertFalse(none.hasLadders());
		assertTrue(none.ladders(2).isEmpty() && none.ladderBacks(3).isEmpty());
		assertFalse(TentTypes.ADVENTURER.hasLadders());
	}

	@Test
	void modelsFollowTheBoneContractWhenPresent() throws Exception {
		Pattern fx = Pattern.compile("^fx_(rise|smoke|drip|spore|soul|mist|bubble|flame|leaf|insect|glint)(_\\w+)?$");
		for (JungleTypes.Name n : JungleTypes.NAMES) {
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
				assertNull(NecroTypes.onlyVariant(b.name), n.key() + ": no variant in the jungle: " + b.name);
			}
		}
	}

	/** The descriptors' JSON arrays, when present, are numbers only (a model generator's slip never breaks the start). */
	@Test
	void descriptorArraysAreNumbers() throws Exception {
		for (TentType t : JungleTypes.ALL) {
			Path file = ASSETS.resolve("jungle/" + t.id() + ".json");
			if (!Files.exists(file)) {
				continue;
			}
			JsonObject root = json(file);
			for (String key : new String[] {"colliders", "ladders"}) {
				if (root.has(key)) {
					for (var e : root.getAsJsonArray(key)) {
						JsonArray a = e.getAsJsonArray();
						assertEquals(6, a.size(), t.id() + " " + key);
					}
				}
			}
		}
	}
}
