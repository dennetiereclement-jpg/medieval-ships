package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.Reader;
import java.io.StringReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.Gson;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The functional war tents (1.41.0, {@link TenteTypes}): the 312 ids of their own list in the order of the tab, of the
 * battlefield family after the decorations; their names (generic faction names) and registry files, the same list as
 * {@code tools/bataille/write_bataille_tentes_registry.py}; the fallback envelope of a missing descriptor (listed, refused);
 * the functional parts of a descriptor ({@link TenteSpec}: beds, NPC spots, item slots, anvil, faction mask) and their
 * rotation; the faction palette ({@link FactionPalette}, the shipped {@code factions.json} and blasons) and the faction
 * texture ({@link FactionComposer}); the walk simulation ({@link TenteWalk}); the settings ({@link TentesSettings}).
 */
public class TentesTest {
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final List<String> KINDS = List.of("commandement", "medicale", "ravitaillement", "forge", "soldats", "arsenal", "cuisine", "officier");
	private static final List<String> STATES = List.of("intacte", "endommagee", "detruite");
	private static final List<String> VARIANTS = List.of("rouge", "bleu", "vert", "beige", "noir", "blanc", "faction1", "faction2", "faction3", "faction4",
			"faction5", "faction6", "faction7");

	private static JsonObject json(Path p) throws Exception {
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}

	@Test
	void idsOfTheirOwnList() {
		assertEquals(312, TenteTypes.COUNT);
		assertEquals(8 * 3 * 13, TenteTypes.ALL.size());
		List<String> expected = new ArrayList<>();
		for (String k : KINDS) {
			for (String s : STATES) {
				for (String v : VARIANTS) {
					expected.add("bataille_tente_" + k + "_" + s + "_" + v);
				}
			}
		}
		Set<String> seen = new HashSet<>();
		for (int i = 0; i < expected.size(); i++) {
			TentType t = TenteTypes.ALL.get(i);
			String id = expected.get(i);
			assertEquals(id, t.id(), "the order of the tab, " + i);
			assertTrue(seen.add(id));
			assertEquals(TentType.BATAILLE, t.group(), "same family as the decorations");
			assertTrue(t.isBataille() && t.isAnyDecoration() && !t.isNecro() && !t.isWreck(), id);
			assertTrue(TenteTypes.contains(t) && !BatailleTypes.contains(t), id + " in its own list, not the decorations'");
			assertSame(t, TenteTypes.byId(id));
			assertSame(t, TenteTypes.byId("medievalships:" + id.toUpperCase(Locale.ROOT)));
			assertSame(t, TenteTypes.byId(id.substring("bataille_".length())));
			assertSame(t, TentTypes.byId(id), "the props' lookup finds it");
			TenteTypes.Look l = TenteTypes.lookOf(t);
			assertEquals(id, l.id());
			assertSame(t, TenteTypes.get(l.kind(), l.state(), l.variant()));
			assertEquals(l.variant().slot(), TenteTypes.factionSlot(t));
			assertEquals(TenteTypes.model(l.kind(), l.state()), "models/entity/bataille_tente_" + l.kind().key() + "_" + l.state().key() + ".bbmodel");
			assertFalse(t.masculine(), "« une tente » : posée");
			assertEquals("e", t.agreement());
		}
		// the family: the decorations, then the tents, registered last
		assertEquals(BatailleTypes.COUNT + BatailleTypes.COUNT_141 + TenteTypes.COUNT, TentTypes.BATAILLE.size());
		assertEquals(TenteTypes.ALL, TentTypes.BATAILLE.subList(BatailleTypes.COUNT + BatailleTypes.COUNT_141, TentTypes.BATAILLE.size()));
		assertEquals(TenteTypes.ALL, TentTypes.REGISTERED.subList(TentTypes.REGISTERED.size() - TenteTypes.COUNT, TentTypes.REGISTERED.size()));
		// the older tents of the series keep their ids and lookups
		assertSame(BatailleTypes.get("tente_arsenal", BatailleTypes.Color.ROUGE), TentTypes.byId("bataille_tente_arsenal_rouge"));
		assertSame(BatailleTypes.get("tente_officier", BatailleTypes.Color.BLEU), TentTypes.byId("tente_officier_bleu"));
		assertNull(TenteTypes.byId("bataille_tente_arsenal_rouge"));
		assertNull(TenteTypes.byId("bataille_tente_medicale_intacte"));
		Set<String> all = new HashSet<>();
		for (TentType t : TentTypes.REGISTERED) {
			assertTrue(all.add(t.id()), "registered once: " + t.id());
		}
		// states: same type and variant
		TentType med = TenteTypes.get(TenteTypes.Kind.MEDICALE, TenteTypes.State.INTACTE, TenteTypes.Variant.FACTION3);
		assertEquals("bataille_tente_medicale_detruite_faction3", TenteTypes.inState(med, "detruite").id());
		assertEquals("bataille_tente_medicale_endommagee_faction3", TenteTypes.inState(med, TenteTypes.State.ENDOMMAGEE).id());
		assertNull(TenteTypes.inState(med, "brulee"));
		assertNull(TenteTypes.inState(TentTypes.ADVENTURER, "detruite"));
		assertEquals(39, TenteTypes.ofKind(TenteTypes.Kind.FORGE).size());
	}

	@Test
	void namesAndRegistryFiles() throws Exception {
		TentType t = TenteTypes.get(TenteTypes.Kind.MEDICALE, TenteTypes.State.ENDOMMAGEE, TenteTypes.Variant.BLEU);
		assertEquals("tente médicale endommagée (bleu sombre)", t.frenchName());
		assertEquals("Damaged Medical Tent (Dark Blue)", t.englishName());
		TentType f = TenteTypes.get(TenteTypes.Kind.ARSENAL, TenteTypes.State.INTACTE, TenteTypes.Variant.FACTION1);
		assertEquals("grande tente d'arsenal intacte (Faction 1)", f.frenchName());
		JsonObject fr = json(ASSETS.resolve("lang/fr_fr.json")), en = json(ASSETS.resolve("lang/en_us.json"));
		Set<String> dragon = tag("dragon_immune"), wither = tag("wither_immune");
		for (TentType x : TenteTypes.ALL) {
			String key = "block.medievalships." + x.id();
			assertEquals(Character.toUpperCase(x.frenchName().charAt(0)) + x.frenchName().substring(1), fr.get(key).getAsString(), x.id());
			assertEquals(x.englishName(), en.get(key).getAsString(), x.id());
			JsonObject bs = json(ASSETS.resolve("blockstates/" + x.id() + ".json"));
			assertEquals(4, bs.getAsJsonObject("variants").size());
			assertEquals("medievalships:block/bataille", bs.getAsJsonObject("variants").getAsJsonObject("facing=north").get("model").getAsString());
			assertEquals("medievalships:item/" + x.id(), json(ASSETS.resolve("items/" + x.id() + ".json")).getAsJsonObject("model").get("model").getAsString());
			assertEquals("medievalships:item/" + x.id(),
					json(ASSETS.resolve("models/item/" + x.id() + ".json")).getAsJsonObject("textures").get("layer0").getAsString());
			assertTrue(dragon.contains("medievalships:" + x.id()) && wither.contains("medievalships:" + x.id()), x.id());
		}
		for (TenteTypes.Kind k : TenteTypes.KINDS) {
			for (TenteTypes.State s : TenteTypes.STATES) {
				String key = TenteTypes.factionPatternKey(k, s);
				assertTrue(fr.get(key).getAsString().endsWith("(%s)"), key);
				assertTrue(en.get(key).getAsString().endsWith("(%s)"), key);
			}
		}
		for (int n = 1; n <= 7; n++) {
			// GENERIC names only: the real ones come from the user's resource pack
			assertEquals("Faction " + n, fr.get(TenteTypes.factionNameKey(n)).getAsString());
			assertEquals("Faction " + n, en.get(TenteTypes.factionNameKey(n)).getAsString());
		}
		// the writer has the same list
		String py = Files.readString(Path.of("tools/bataille/write_bataille_tentes_registry.py"), StandardCharsets.UTF_8);
		for (TenteTypes.Kind k : TenteTypes.KINDS) {
			assertTrue(py.contains("('" + k.key() + "', " + pyString(k.french()) + ", " + pyString(k.english()) + ")"), k.key());
		}
		for (TenteTypes.State s : TenteTypes.STATES) {
			assertTrue(py.contains("('" + s.key() + "', '" + s.french() + "', '" + s.english() + "')"), s.key());
		}
	}

	private static String pyString(String s) {
		return s.contains("'") ? "\"" + s + "\"" : "'" + s + "'";
	}

	private static Set<String> tag(String name) throws Exception {
		JsonObject o = json(Path.of("src/main/resources/data/minecraft/tags/block/" + name + ".json"));
		Set<String> out = new HashSet<>();
		for (JsonElement e : o.getAsJsonArray("values")) {
			assertTrue(out.add(e.getAsString()), name + ": listed once " + e);
		}
		return out;
	}

	@Test
	void missingDescriptorsAreRefused() {
		for (TentType t : TenteTypes.ALL) {
			TenteTypes.Look l = TenteTypes.lookOf(t);
			boolean present = Files.exists(ASSETS.resolve("bataille/" + t.id() + ".json"));
			if (!present) {
				assertFalse(TenteTypes.available(t), t.id());
				String m = TenteTypes.unavailableMessage(t);
				assertNotNull(m);
				assertTrue(m.startsWith("Impossible de poser « " + Character.toUpperCase(t.frenchName().charAt(0))), m);
				assertTrue(TenteTypes.missing().stream().anyMatch(s -> s.startsWith(t.id() + " (")), t.id());
				assertTrue(t.colliders().isEmpty(), "a fallback envelope blocks nothing");
				assertEquals(l.kind().width(), t.extent().width(), 1e-6);
				assertEquals(TenteTypes.texture(l.kind(), l.variant()), t.texture());
				assertSame(TenteSpec.EMPTY, TenteTypes.spec(t));
			} else {
				assertTrue(TenteTypes.available(t), t.id());
				assertNull(TenteTypes.unavailableMessage(t));
			}
		}
		assertNull(TenteTypes.unavailableMessage(TentTypes.ADVENTURER));
		assertNull(TenteTypes.unavailableMessage(null));
		// every fallback envelope is a valid descriptor
		for (TenteTypes.Kind k : TenteTypes.KINDS) {
			for (TenteTypes.Variant v : TenteTypes.VARIANTS) {
				JsonObject o = JsonParser.parseString(TenteTypes.fallbackJson(k, TenteTypes.State.DETRUITE, v)).getAsJsonObject();
				TentType t = TentType.parse(TentType.BATAILLE, "x", "x", "x", o);
				assertTrue(t.extent().height() > 2.6, "room to stand inside");
				assertEquals(v.faction() ? "textures/entity/bataille_" + k.group() + "_faction.png" : "textures/entity/bataille_" + k.group() + "_" + v.suffix() + ".png",
						o.get("texture").getAsString());
			}
		}
		assertEquals("textures/entity/bataille_m_masque.png", TenteTypes.maskOf("textures/entity/bataille_m_faction.png"));
		assertNull(TenteTypes.maskOf("textures/entity/bataille_m_rouge.png"));
	}

	@Test
	void functionalPartsAndTheirRotation() {
		String d = "{\"extent\": [-4, 0, -3, 4, 5, 3], \"colliders\": [],"
				+ "\"seats\": [{\"pos\": [1, 0.5, 0], \"yaw\": 90}],"
				+ "\"beds\": [{\"pos\": [-2, 0.5, -1], \"yaw\": 0}, {\"pos\": [2, 0.5], \"yaw\": 0}, {\"pos\": [3, 0.5, 1]}],"
				+ "\"npc\": [{\"pos\": [0, 0, -2], \"yaw\": 180, \"role\": \"medecin\"}],"
				+ "\"items\": [{\"pos\": [1, 1.5, -2.5], \"rot\": [0, 90, 45], \"scale\": 0.8, \"category\": \"Epee\"}, {\"pos\": [1, 1.5, -2.5], \"rot\": 30,"
				+ " \"scale\": [1, 2, 1], \"category\": \"armure_casque\"}, {\"pos\": [0, 0, 0]}],"
				+ "\"anvil\": [0.5, 0, 0.5, 1.5, 1, 1.5], \"faction\": {\"mask\": \"textures/entity/bataille_p_masque.png\", \"emblems\": [[0, 0, 16, 16], [5, 5, 1, 1]]}}";
		JsonObject root = JsonParser.parseString(d).getAsJsonObject();
		TenteSpec s = TenteSpec.parse(root);
		assertEquals(2, s.beds().size(), "an entry without a three-number pos is skipped");
		assertEquals(new TenteSpec.Bed(-2, 0.5, -1, 0f), s.beds().get(0));
		assertEquals(1, s.npcs().size());
		assertEquals("medecin", s.npcs().get(0).role());
		assertEquals(2, s.items().size(), "an item slot without category is skipped");
		TenteSpec.ItemSlot a = s.items().get(0), b = s.items().get(1);
		assertEquals("epee", a.category());
		assertEquals(90f, a.ry());
		assertEquals(45f, a.rz());
		assertEquals(0.8f, a.sx(), 1e-6);
		assertEquals(30f, b.ry(), "a single number is the yaw");
		assertEquals(2f, b.sy());
		assertEquals(1, s.anvils().size());
		assertEquals("textures/entity/bataille_p_masque.png", s.mask());
		assertEquals(1, s.emblems().size(), "an empty rectangle is skipped");
		assertTrue(s.functional());
		// turned like the collision boxes and the seats: a quarter turn west takes (x, z) to (-z, x), the yaw + 90
		TenteSpec.Bed w = s.beds(TentType.WEST).get(0);
		assertEquals(1, w.x(), 1e-9);
		assertEquals(-2, w.z(), 1e-9);
		assertEquals(90f, w.yaw());
		TentType.Seat seat = new TentType.Seat(-2, 0.5, -1, 0f).rotate(TentType.WEST);
		assertEquals(seat.x(), w.x(), 1e-9);
		assertEquals(seat.z(), w.z(), 1e-9);
		assertEquals(seat.yaw(), w.yaw());
		assertEquals(90f, s.npcs(TentType.EAST).get(0).yaw(), "180 + 270");
		TentType.Box an = s.anvils(TentType.NORTH).get(0);
		assertEquals(new TentType.Box(-1.5, 0, -1.5, -0.5, 1, -0.5), an);
		double[] it = a.turned(TentType.NORTH);
		assertEquals(-1, it[0], 1e-9);
		assertEquals(2.5, it[2], 1e-9);
		// several anvil boxes, as arrays or objects
		TenteSpec many = TenteSpec.parse(JsonParser.parseString("{\"anvil\": [[0, 0, 0, 1, 1, 1], {\"box\": [2, 0, 2, 3, 1, 3]}, [1, 2]]}").getAsJsonObject());
		assertEquals(2, many.anvils().size());
		assertSame(TenteSpec.EMPTY, TenteSpec.parse(JsonParser.parseString("{\"beds\": 3, \"npc\": [1, 2]}").getAsJsonObject()));
		// a descriptor with these parts still gives a valid prop (its seats are the props' own)
		TentType t = TentType.parse(TentType.BATAILLE, "x", "x", "x", root);
		assertEquals(1, t.seats().size());
	}

	@Test
	void paletteAndShippedFiles() throws Exception {
		List<FactionPalette.Faction> def = FactionPalette.DEFAULTS;
		assertEquals(7, def.size());
		int[][] brief = {{0x8b1a1a, 0xe8d9a8, 0xd4a017}, {0x1d3b6e, 0xc9ced6, 0xc0c0c0}, {0x2f5d2a, 0xe0d7b5, 0xb8860b}, {0x4a2a5e, 0xd8c8e0, 0xd4a017},
				{0x6b4a1e, 0xe9d8a6, 0x8b0000}, {0x0f4c5c, 0xe6e1cf, 0xd4a017}, {0x2b2b2b, 0xb33a3a, 0xd4a017}};
		for (int i = 0; i < 7; i++) {
			assertEquals(brief[i][0], def.get(i).main());
			assertEquals(brief[i][1], def.get(i).secondary());
			assertEquals(brief[i][2], def.get(i).trim());
			assertEquals("medievalships.faction.faction" + (i + 1), def.get(i).nameKey());
		}
		// the shipped palette is the generic one
		List<FactionPalette.Faction> shipped;
		try (Reader r = Files.newBufferedReader(ASSETS.resolve("bataille/factions.json"), StandardCharsets.UTF_8)) {
			shipped = FactionPalette.read(r);
		}
		assertEquals(def, shipped);
		for (int n = 1; n <= 7; n++) {
			Path png = ASSETS.resolve("textures/faction/faction" + n + ".png");
			assertTrue(Files.exists(png), png.toString());
			byte[] b = Files.readAllBytes(png);
			assertEquals(32, ((b[16] & 0xFF) << 24) | ((b[17] & 0xFF) << 16) | ((b[18] & 0xFF) << 8) | (b[19] & 0xFF), "32 wide");
			assertEquals(32, ((b[20] & 0xFF) << 24) | ((b[21] & 0xFF) << 16) | ((b[22] & 0xFF) << 8) | (b[23] & 0xFF), "32 high");
		}
		// a pack that changes one slot, partly; a list form; a broken file
		List<FactionPalette.Faction> p = FactionPalette.read(new StringReader(
				"{\"factions\": {\"faction2\": {\"main\": \"#112233\", \"name\": \"monpack.faction.a\", \"emblem\": \"monpack:textures/faction/a.png\"}}}"));
		assertEquals(0x112233, p.get(1).main());
		assertEquals(0xC9CED6, p.get(1).secondary(), "a field missing keeps the default");
		assertEquals("monpack.faction.a", p.get(1).nameKey());
		assertEquals("monpack:textures/faction/a.png", p.get(1).emblem());
		assertEquals(def.get(0), p.get(0));
		List<FactionPalette.Faction> l = FactionPalette.read(new StringReader("{\"factions\": [{\"slot\": 7, \"trim\": \"fff\"}, {\"main\": 255}]}"));
		assertEquals(0xFFFFFF, l.get(6).trim());
		assertEquals(255, l.get(1).main(), "without slot: its place in the list");
		assertEquals(def, FactionPalette.read(new StringReader("{ broken")));
		assertEquals(0xABCDEF, FactionPalette.color(JsonParser.parseString("\"0xabcdef\""), 0));
		assertEquals(7, FactionPalette.color(JsonParser.parseString("\"#12\""), 7));
		assertEquals("#8b1a1a", FactionPalette.hex(0x8b1a1a));
	}

	@Test
	void factionTextureComposed() {
		int w = 8, h = 4;
		int[] gray = new int[w * h], mask = new int[w * h];
		for (int i = 0; i < w * h; i++) {
			gray[i] = 0xFFC8C8C8; // mid-light grey cloth everywhere
			mask[i] = 0xFF000000; // keep
		}
		// row 0: main, row 1: secondary, row 2: trim (x < 4) and an emblem area 4x2 (x 4-7, rows 2-3); row 3 x<4: kept wood
		for (int x = 0; x < w; x++) {
			mask[x] = 0xFFFF0000;
			mask[w + x] = 0xFF00FF00;
		}
		for (int x = 0; x < 4; x++) {
			mask[2 * w + x] = 0xFF0000FF;
			gray[3 * w + x] = 0xFF6B4A2A; // wood, coloured
		}
		for (int y = 2; y < 4; y++) {
			for (int x = 4; x < 8; x++) {
				mask[y * w + x] = 0xFFFFFF00;
			}
		}
		gray[0] = 0xFFFFFFFF; // a highlight on the main colour...
		gray[3] = 0xFF919191; // ...and a fold as much darker: the mean grey stays 200
		gray[1] = 0x00C8C8C8; // a transparent pixel stays transparent
		FactionPalette.Faction f = FactionPalette.defaults(1);
		int[] emblem = new int[4];
		emblem[0] = 0xFF0000FF; // blue top-left, the rest transparent
		int[] out = FactionComposer.compose(gray, w, h, mask, w, h, f, emblem, 2, 2, List.of());
		assertEquals(0xFF000000 | f.main(), out[2], "the average cloth is exactly the palette's colour");
		assertTrue(((out[0] >> 16) & 0xFF) > ((f.main() >> 16) & 0xFF), "a highlight is lighter");
		assertEquals(0, out[1] >>> 24, "alpha kept");
		assertEquals(0xFF000000 | f.secondary(), out[w + 3]);
		assertEquals(0xFF000000 | f.trim(), out[2 * w + 1]);
		assertEquals(0xFF6B4A2A, out[3 * w + 1], "outside the mask: the atlas as it is");
		// the emblem area 4x2 gets the 2x2 blason fitted (2x2 pixels, centred: x 5-6): blue top-left, main colour elsewhere
		assertEquals(0xFF000000 | f.main(), out[2 * w + 4], "beside the fitted blason: the main colour");
		int blue = out[2 * w + 5];
		assertTrue((blue & 0xFF) > 150 && ((blue >> 16) & 0xFF) < 60, Integer.toHexString(blue));
		assertEquals(0xFF000000 | f.main(), out[2 * w + 6], "a transparent blason pixel shows the main colour");
		List<int[]> areas = FactionComposer.areas(FactionComposer.classifyAll(mask), w, h);
		assertEquals(1, areas.size());
		assertEquals(List.of(4, 2, 8, 4), List.of(areas.get(0)[0], areas.get(0)[1], areas.get(0)[2], areas.get(0)[3]));
		// a mask of half the size is read scaled; explicit rectangles; no blason: the trim colour
		int[] small = new int[(w / 2) * (h / 2)];
		java.util.Arrays.fill(small, 0xFFFF0000);
		int[] scaled = FactionComposer.compose(gray, w, h, small, w / 2, h / 2, f, null, 0, 0, List.of());
		int sc = scaled[3 * w + 7];
		assertTrue(((sc >> 16) & 0xFF) > 2 * ((sc >> 8) & 0xFF), "a half-size mask, all red: the main colour " + Integer.toHexString(sc));
		int[] rect = FactionComposer.compose(gray, w, h, mask, w, h, f, null, 0, 0, List.<int[]>of(new int[] {0, 0, 2, 2}));
		assertEquals(0xFF000000 | f.trim(), rect[w + 1] | 0xFF000000, "a rectangle without yellow: filled with the blason (here the trim)");
		// anti-aliased mask values still count
		assertEquals(FactionComposer.MAIN, FactionComposer.classify(0xFFE01010));
		assertEquals(FactionComposer.EMBLEM, FactionComposer.classify(0xFFF0F020));
		assertEquals(FactionComposer.KEEP, FactionComposer.classify(0xFF808080));
		assertEquals(FactionComposer.KEEP, FactionComposer.classify(0x10FF0000));
	}

	@Test
	void walkSimulation() {
		// a tent 8 x 6, a table in the middle (1.2 high), two beds at the back (0.5 high: stepped over), posts at the corners
		String d = "{\"extent\": [-4, 0, -3, 4, 5, 3], \"colliders\": [[-1, 0, -0.8, 1, 1.2, 0.8], [-3.9, 0, -2.9, -3.6, 4, -2.6], [3.6, 0, -2.9, 3.9, 4, -2.6],"
				+ " [-3, 0, -2.8, -1.8, 0.5, -0.8], [-4, 0, -3, 4, 4, -2.9]],"
				+ "\"seats\": [{\"pos\": [0, 0.5, 1.2], \"yaw\": 180}], \"beds\": [{\"pos\": [-2.4, 0.5, -1.8], \"yaw\": 180}],"
				+ "\"npc\": [{\"pos\": [2, 0, -1], \"role\": \"officier\"}, {\"pos\": [0, 0, 0]}], \"anvil\": [2, 0, 1, 3, 1, 2]}";
		JsonObject root = JsonParser.parseString(d).getAsJsonObject();
		TentType t = TentType.parse(TentType.BATAILLE, "x", "x", "x", root);
		TenteWalk.Result r = TenteWalk.walk(t, TenteSpec.parse(root));
		assertEquals(List.of("PNJ 1"), r.unreached(), "the NPC spot inside the table is not reachable, the rest is");
		assertTrue(r.reachedShare() > 0.95, "the inside is walkable: " + r.reachedShare());
		assertTrue(r.straightDepth() > 4, "a straight way in from the front: " + r.straightDepth());
		// a wall across the entrance closes everything
		String closed = "{\"extent\": [-4, 0, -3, 4, 5, 3], \"colliders\": [[-4, 0, 2.6, 4, 3, 3], [-4, 0, -3, -3.6, 3, 3], [3.6, 0, -3, 4, 3, 3],"
				+ " [-4, 0, -3, 4, 3, -2.6]], \"beds\": [{\"pos\": [0, 0.5, 0]}]}";
		JsonObject c = JsonParser.parseString(closed).getAsJsonObject();
		TenteWalk.Result rc = TenteWalk.walk(TentType.parse(TentType.BATAILLE, "y", "y", "y", c), TenteSpec.parse(c));
		assertEquals(List.of("lit 0"), rc.unreached());
		assertFalse(rc.ok(0.8));
		assertTrue(rc.straightDepth() < 0.5);
	}

	@Test
	void settings() {
		TentesSettings s = new TentesSettings();
		assertTrue(s.bedHealing);
		assertEquals(1.0, s.bedHealPerSecond);
		assertEquals(10, s.bedCombatCooldownSeconds);
		assertFalse(s.hasAnvilCommand());
		assertEquals(List.of("minecraft:bow"), TentesSettings.itemsFor(s.arsenalItems, "arc"));
		Gson gson = new Gson();
		TentesSettings r = gson.fromJson("{\"bedHealPerSecond\": 99, \"bedCombatCooldownSeconds\": -3, \"anvilCommand\": \" /trigger reparation \","
				+ " \"arsenalItems\": {\"Epee\": [\" MonMod:Epee_Longue \", \"\", \"iron_sword\"], \"armure\": [\"monmod:cuirasse\"], \"vide\": []}}",
				TentesSettings.class).sanitize();
		assertEquals(TentesSettings.MAX_HEAL_PER_SECOND, r.bedHealPerSecond);
		assertEquals(0, r.bedCombatCooldownSeconds);
		assertEquals("trigger reparation", r.anvilCommand);
		assertTrue(r.hasAnvilCommand());
		assertEquals(List.of("monmod:epee_longue", "minecraft:iron_sword"), TentesSettings.itemsFor(r.arsenalItems, "EPEE"));
		assertEquals(List.of("monmod:cuirasse"), TentesSettings.itemsFor(r.arsenalItems, "armure_plastron"), "an armour piece falls back on « armure »");
		assertEquals(List.of("minecraft:crossbow"), TentesSettings.itemsFor(r.arsenalItems, "arbalete"), "a category the config lacks: the defaults");
		assertEquals(List.of(), TentesSettings.itemsFor(r.arsenalItems, "inconnue"));
		assertFalse(r.arsenalItems.containsKey("vide"));
		// in the server settings, sanitised with them
		ServerSettings srv = new ServerSettings();
		srv.tentes = null;
		srv.sanitize();
		assertNotNull(srv.tentes);
		for (Map.Entry<String, List<String>> e : TentesSettings.DEFAULT_ARSENAL.entrySet()) {
			assertFalse(e.getValue().isEmpty(), e.getKey());
		}
	}
}
