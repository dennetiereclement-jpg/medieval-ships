package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.Reader;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.client.model.BbModel;

/**
 * The ship wrecks (1.38.0): the fixed list gives exactly 82 ids (the twenty ships of {@code Ships.ALL} in four variants,
 * then the two ghost ships), every ship of the mod has its wrecks, the names follow the ship types' names, the registry
 * files and the names in both languages exist; the bones of a variant are told apart ({@code only_<key>_*}, longest key
 * first, the group "seche", the retired cursed colours drawn by none); the textures of the variants are computed by the SAME algorithm as
 * {@code tools/wreck/wreck_texture.py} (digests of the fixture it wrote); and for every ship whose patch exists: the patch
 * fits the ship's current model ({@code sourceHash}, {@code sourceElements}: a ship model changed without regenerating
 * its wreck fails here), it applies and the result loads as a model, its four descriptors (and its ghost's) name it and
 * have collision boxes inside their extent. Ships whose generator has not been run yet are listed as missing, their
 * wrecks still registered (and refused when placed).
 */
public class WreckTest {
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final List<String> SUFFIXES = List.of("classique", "sous_marine", "jungle", "maudite");

	@Test
	void idsFromTheFixedList() {
		assertEquals(20, WreckTypes.SHIPS.size());
		assertEquals(4, WreckTypes.VARIANTS.size());
		assertEquals(2, WreckTypes.GHOSTS.size());
		assertEquals(82, WreckTypes.COUNT);
		assertEquals(82, WreckTypes.ALL.size());
		assertEquals(82, TentTypes.WRECKS.size());
		Set<String> seen = new HashSet<>();
		int k = 0;
		for (WreckTypes.Ship s : WreckTypes.SHIPS) {
			for (String suffix : SUFFIXES) {
				TentType t = WreckTypes.ALL.get(k++);
				assertEquals("epave_" + s.id() + "_" + suffix, t.id(), "ship by ship, variants in order");
				assertTrue(seen.add(t.id()));
				assertTrue(t.isWreck(), t.id());
				assertEquals(TentType.WRECK, t.group());
				assertSame(s, WreckTypes.shipOf(t));
				assertEquals(suffix, WreckTypes.variantOf(t).key());
				assertNull(WreckTypes.ghostOf(t));
				assertSame(t, WreckTypes.byId(t.id()));
				assertSame(t, WreckTypes.byId("medievalships:" + t.id()));
				assertSame(t, WreckTypes.byId(s.id() + "_" + suffix), "without the epave_ prefix");
				assertSame(t, TentTypes.byId(t.id()), "the props' lookup finds it");
				assertEquals("e", t.agreement(), "posée");
				assertFalse(t.isAnyDecoration() || t.isNecro() || t.isJungle(), t.id());
			}
		}
		assertEquals("epave_ghost_viking", WreckTypes.ALL.get(80).id());
		assertEquals("epave_ghost_sloop", WreckTypes.ALL.get(81).id());
		assertEquals("medieval_galley", WreckTypes.shipOf(WreckTypes.ALL.get(80)).id());
		assertEquals("trade_sloop", WreckTypes.shipOf(WreckTypes.ALL.get(81)).id());
		assertEquals(WreckTypes.Variant.FANTOME, WreckTypes.variantOf(WreckTypes.ALL.get(81)));
		assertEquals("ghost_sloop", WreckTypes.ghostOf(WreckTypes.ALL.get(81)).ghost());
		for (TentType t : TentTypes.PROPS) {
			assertFalse(t.isWreck(), t.id());
		}
		assertEquals(4, WreckTypes.ofShip("galleon").size());
		assertNull(WreckTypes.byId("epave_inconnue"));
		assertNull(WreckTypes.byId("epave_galleon_maudite_sang"), "the retired cursed colours are no wrecks any more");
	}

	@Test
	void everyShipOfTheModHasItsWrecks() {
		Set<String> wrecked = new HashSet<>();
		for (WreckTypes.Ship s : WreckTypes.SHIPS) {
			wrecked.add(s.id());
		}
		int i = 0;
		for (ShipType t : Ships.ALL) {
			if (t.isVariant()) {
				boolean found = false;
				for (WreckTypes.Ghost g : WreckTypes.GHOSTS) {
					found |= g.ghost().equals(t.id()) && g.base().equals(t.baseId());
				}
				assertTrue(found, "the ghost ship " + t.id() + " has its wreck");
				continue;
			}
			assertTrue(wrecked.contains(t.id()), "the ship " + t.id() + " has its wrecks");
			WreckTypes.Ship s = WreckTypes.ship(t.id());
			assertEquals(WreckTypes.SHIPS.get(i++), s, "the order of Ships.ALL");
			// the French name of the ship type (its first letter lower-cased when it is a common noun)
			assertEquals(t.frenchName().substring(1), s.french().substring(1), t.id());
			assertEquals(Character.toLowerCase(t.frenchName().charAt(0)), Character.toLowerCase(s.french().charAt(0)), t.id());
			assertEquals(4, WreckTypes.ofShip(t.id()).size());
		}
		assertEquals(20, i);
		assertEquals("épave de grand galion (classique)", WreckTypes.get("galleon", WreckTypes.Variant.CLASSIQUE).frenchName());
		assertEquals("épave de grand galion (sous-marine)", WreckTypes.get("galleon", WreckTypes.Variant.SOUS_MARINE).frenchName());
		assertEquals("épave de dirigeable steampunk (maudite)", WreckTypes.get("steampunk_airship", WreckTypes.Variant.MAUDITE).frenchName());
		assertEquals("Great Galleon Wreck (Classic)", WreckTypes.get("galleon", WreckTypes.Variant.CLASSIQUE).englishName());
		assertEquals("Great Galleon Wreck (Cursed)", WreckTypes.get("galleon", WreckTypes.Variant.MAUDITE).englishName());
		assertEquals("épave de drakkar fantôme", WreckTypes.ALL.get(80).frenchName());
	}

	@Test
	void registryFilesAndNames() throws Exception {
		JsonObject fr = read(ASSETS.resolve("lang/fr_fr.json"));
		JsonObject en = read(ASSETS.resolve("lang/en_us.json"));
		assertEquals("Épaves de navires", fr.get("itemGroup.medievalships.wrecks").getAsString());
		assertEquals("Ship Wrecks", en.get("itemGroup.medievalships.wrecks").getAsString());
		String dragon = Files.readString(Path.of("src/main/resources/data/minecraft/tags/block/dragon_immune.json"));
		String wither = Files.readString(Path.of("src/main/resources/data/minecraft/tags/block/wither_immune.json"));
		for (TentType t : WreckTypes.ALL) {
			String id = t.id();
			assertTrue(Files.exists(ASSETS.resolve("blockstates/" + id + ".json")), id);
			assertTrue(Files.exists(ASSETS.resolve("items/" + id + ".json")), id);
			assertTrue(Files.exists(ASSETS.resolve("models/item/" + id + ".json")), id);
			assertTrue(Files.exists(ASSETS.resolve("textures/item/" + id + ".png")), "its icon " + id);
			String name = t.frenchName();
			assertEquals(Character.toUpperCase(name.charAt(0)) + name.substring(1), fr.get("block.medievalships." + id).getAsString(), id);
			assertEquals(t.englishName(), en.get("block.medievalships." + id).getAsString(), id);
			assertTrue(dragon.contains("\"medievalships:" + id + "\""), "dragon_immune " + id);
			assertTrue(wither.contains("\"medievalships:" + id + "\""), "wither_immune " + id);
		}
		// nothing left of the retired cursed colours (seven variants in the first drafts)
		for (WreckTypes.Ship s : WreckTypes.SHIPS) {
			for (String old : List.of("maudite_sang", "maudite_impie", "maudite_necrotique", "maudite_spectral")) {
				String id = "epave_" + s.id() + "_" + old;
				assertFalse(fr.has("block.medievalships." + id) || en.has("block.medievalships." + id), id);
				assertFalse(Files.exists(ASSETS.resolve("blockstates/" + id + ".json")) || Files.exists(ASSETS.resolve("items/" + id + ".json"))
						|| Files.exists(ASSETS.resolve("models/item/" + id + ".json")) || Files.exists(ASSETS.resolve("textures/item/" + id + ".png"))
						|| Files.exists(ASSETS.resolve("wreck/" + id + ".json")), id);
				assertFalse(dragon.contains("\"medievalships:" + id + "\"") || wither.contains("\"medievalships:" + id + "\""), id);
			}
		}
		assertTrue(Files.exists(ASSETS.resolve("models/block/wreck.json")));
		assertTrue(Files.exists(ASSETS.resolve("textures/entity/wreck_details.png")), "the shared atlas of the details");
	}

	@Test
	void variantBones() {
		assertEquals("classique", WreckTypes.onlyKey("only_classique_cordages"));
		assertEquals("sous_marine", WreckTypes.onlyKey("only_sous_marine_algues_3"));
		assertEquals("maudite", WreckTypes.onlyKey("only_maudite_flammes"));
		assertEquals("maudite", WreckTypes.onlyKey("only_maudite_necrotique_cristaux"), "the old necrotic key: the cursed variant's");
		assertEquals("maudite_sang", WreckTypes.onlyKey("only_maudite_sang_cristaux"), "a retired key, still recognised");
		assertEquals("seche", WreckTypes.onlyKey("only_seche_cordages"));
		assertEquals("fantome", WreckTypes.onlyKey("only_fantome"));
		assertNull(WreckTypes.onlyKey("only_inconnue_x"));
		assertNull(WreckTypes.onlyKey("hull"));
		assertTrue(WreckTypes.shownFor("hull", WreckTypes.Variant.JUNGLE));
		assertTrue(WreckTypes.shownFor("only_maudite_x", WreckTypes.Variant.MAUDITE));
		assertFalse(WreckTypes.shownFor("only_maudite_x", WreckTypes.Variant.CLASSIQUE));
		assertTrue(WreckTypes.shownFor("only_maudite_necrotique_x", WreckTypes.Variant.MAUDITE));
		assertTrue(WreckTypes.shownFor("only_seche_x", WreckTypes.Variant.FANTOME));
		assertTrue(WreckTypes.shownFor("only_seche_x", WreckTypes.Variant.MAUDITE));
		assertFalse(WreckTypes.shownFor("only_seche_x", WreckTypes.Variant.SOUS_MARINE));
		for (WreckTypes.Variant v : WreckTypes.Variant.values()) {
			for (String old : List.of("only_maudite_sang_x", "only_maudite_impie_x", "only_maudite_spectral_x")) {
				assertFalse(WreckTypes.shownFor(old, v), old + " is drawn by no variant (" + v + ")");
			}
		}
		assertEquals(0x9B3BFF, WreckTypes.Variant.MAUDITE.primary(), "the necrotic violet, the necromantic decorations' own");
		assertEquals(NecroTypes.Variant.NECROTIQUE, WreckTypes.Variant.MAUDITE.curse());
		assertEquals(NecroTypes.Variant.NECROTIQUE.primary(), WreckTypes.Variant.MAUDITE.primary());
	}

	/** The synthetic image of wreck_texture.synthetic(): the same texels in Java and in Python. */
	static int[] synthetic(int w, int h) {
		int[] out = new int[w * h];
		for (int y = 0; y < h; y++) {
			for (int x = 0; x < w; x++) {
				int r = (x * 7 + y * 3) % 256, g = (x * 2 + y * 11 + 40) % 256, b = (x * 5 + y * 5 + 90) % 256;
				int a = (x + y) % 17 == 0 ? 0 : 255;
				out[y * w + x] = (a << 24) | (r << 16) | (g << 8) | b;
			}
		}
		return out;
	}

	@Test
	void texturesComputedLikeThePythonTools() throws Exception {
		JsonObject fx = read(Path.of("src/test/resources/wreck_texture_fixture.json"));
		int w = fx.get("w").getAsInt(), h = fx.get("h").getAsInt();
		JsonArray tr = fx.getAsJsonArray("tear");
		WreckPatch.Tear tear = new WreckPatch.Tear(0, tr.get(0).getAsInt(), tr.get(1).getAsInt(), tr.get(2).getAsInt(), tr.get(3).getAsInt(),
				tr.get(4).getAsDouble());
		int[] img = synthetic(w, h);
		for (WreckTypes.Variant v : WreckTypes.Variant.values()) {
			int[] out = WreckTexture.transform(img, w, h, v, WreckTexture.seed(fx.get("ship").getAsString(), fx.get("texture").getAsInt(), v), List.of(tear));
			ByteBuffer bb = ByteBuffer.allocate(out.length * 4);
			for (int p : out) {
				bb.putInt(p);
			}
			assertEquals(fx.getAsJsonObject("digests").get(v.key()).getAsString(), WreckPatch.sha1(bb.array()),
					"the variant " + v.key() + " gives exactly the texels of tools/wreck/wreck_texture.py");
			for (int p : out) {
				int a = p >>> 24;
				assertTrue(a == 0 || a == 255, "alpha 0 or 255 only");
			}
		}
		assertEquals(0x85c522c9, WreckTexture.fnv1a("galleon"), "the seed of a ship: FNV-1a of its id, as wreck_texture.fnv1a");
		// soft edges (intermediate alpha): thresholded to 0 or 255, in a variant and in the ghost look, as in Python
		if (fx.has("soft_digests")) {
			int[] soft = synthetic(w, h);
			for (int y = 0; y < h; y++) {
				for (int x = 0; x < w; x++) {
					soft[y * w + x] = (soft[y * w + x] & 0x00ffffff) | (((x * 37 + y * 11) % 256) << 24);
				}
			}
			for (WreckTypes.Variant v : List.of(WreckTypes.Variant.CLASSIQUE, WreckTypes.Variant.FANTOME)) {
				int[] out = WreckTexture.transform(soft, w, h, v, WreckTexture.seed("galleon", 0, v), List.of());
				ByteBuffer bb = ByteBuffer.allocate(out.length * 4);
				for (int p : out) {
					bb.putInt(p);
					assertTrue((p >>> 24) == 0 || (p >>> 24) == 255, "alpha thresholded");
				}
				assertEquals(fx.getAsJsonObject("soft_digests").get(v.key()).getAsString(), WreckPatch.sha1(bb.array()), "soft edges " + v.key());
			}
		}
		// a torn area with rectangles kept for other faces: never torn
		if (fx.has("tear_keep")) {
			JsonObject tp = fx.getAsJsonObject("tear_keep");
			JsonArray r = tp.getAsJsonArray("rect");
			List<int[]> parts = new ArrayList<>();
			for (JsonElement p : tp.getAsJsonArray("keep")) {
				JsonArray a = p.getAsJsonArray();
				parts.add(new int[] {a.get(0).getAsInt(), a.get(1).getAsInt(), a.get(2).getAsInt(), a.get(3).getAsInt()});
			}
			WreckPatch.Tear pt = new WreckPatch.Tear(0, r.get(0).getAsInt(), r.get(1).getAsInt(), r.get(2).getAsInt(), r.get(3).getAsInt(),
					tp.get("amount").getAsDouble(), parts.toArray(new int[0][]));
			int[] out = WreckTexture.transform(img, w, h, WreckTypes.Variant.CLASSIQUE, WreckTexture.seed("galleon", 0, WreckTypes.Variant.CLASSIQUE),
					List.of(pt));
			ByteBuffer bb = ByteBuffer.allocate(out.length * 4);
			for (int p : out) {
				bb.putInt(p);
			}
			assertEquals(fx.get("keep_digest").getAsString(), WreckPatch.sha1(bb.array()), "a torn area with kept rectangles, as in Python");
			int[] k = parts.get(0);
			for (int y = k[1]; y < k[3]; y++) {
				for (int x = k[0]; x < k[2]; x++) {
					assertEquals(img[y * w + x] >>> 24 == 0 ? 0 : 255, out[y * w + x] >>> 24, "a kept texel is never torn");
				}
			}
		}
		// the galleon's real texture with its patch's torn sails (big holes, frayed bottoms, burnt borders): the same texels
		if (fx.has("galleon_classique_0")) {
			java.awt.image.BufferedImage png = javax.imageio.ImageIO.read(ASSETS.resolve("textures/entity/galleon.png").toFile());
			int w2 = png.getWidth(), h2 = png.getHeight();
			int[] px = png.getRGB(0, 0, w2, h2, null, 0, w2);
			List<WreckPatch.Tear> tears = new ArrayList<>();
			for (WreckPatch.Tear t : WreckPatch.tears(read(ASSETS.resolve("wreck/galleon.patch.json")))) {
				if (t.texture() == 0) {
					tears.add(t);
				}
			}
			int[] out = WreckTexture.transform(px, w2, h2, WreckTypes.Variant.CLASSIQUE, WreckTexture.seed("galleon", 0, WreckTypes.Variant.CLASSIQUE), tears);
			ByteBuffer bb = ByteBuffer.allocate(out.length * 4);
			for (int p : out) {
				bb.putInt(p);
			}
			assertEquals(fx.get("galleon_classique_0").getAsString(), WreckPatch.sha1(bb.array()),
					"the galleon's classic texture, torn, is the one tools/wreck/wreck_texture.py computes");
		}
	}

	@Test
	void settingsClamped() {
		WreckSettings s = new WreckSettings();
		s.renderDistance = 5000;
		s.detailDistance = Double.NaN;
		s.particleChance = 99;
		s.effectsDistance = -3;
		s.sanitize();
		assertEquals(512, s.renderDistance);
		assertEquals(WreckSettings.DEFAULT_DETAIL, s.detailDistance);
		assertEquals(WreckSettings.MAX_PARTICLE_CHANCE, s.particleChance);
		assertEquals(0, s.effectsDistance);
		ServerSettings server = new ServerSettings();
		server.wrecks = null;
		server.sanitize();
		assertNotNull(server.wrecks);
	}

	@Test
	void poseLikeTheRenderer() {
		WreckPatch.Pose p = new WreckPatch.Pose(90, 0, 0, 1.0, 0, 0, 0);
		double[] q = p.apply(1, 0, 0);
		assertEquals(0, q[0], 1e-9);
		assertEquals(1 - 1.0, q[1], 1e-9, "roll about +z turns +x up, then the bury lowers it");
		WreckPatch.Pose y = new WreckPatch.Pose(0, 0, 90, 0, 2, 0, 3);
		double[] r = y.apply(0, 0, 1);
		assertEquals(1 + 2, r[0], 1e-9, "yaw about +y turns +z towards +x");
		assertEquals(3, r[2], 1e-9);
	}

	/** The ships whose wreck patch exists: the pilots and every ship generated since. */
	static List<WreckTypes.Ship> generated() {
		List<WreckTypes.Ship> out = new ArrayList<>();
		for (WreckTypes.Ship s : WreckTypes.SHIPS) {
			if (Files.exists(ASSETS.resolve(s.patch()))) {
				out.add(s);
			}
		}
		return out;
	}

	@Test
	void pilotsAreGenerated() {
		List<String> ids = generated().stream().map(WreckTypes.Ship::id).toList();
		assertTrue(ids.contains("galleon"), "the galleon's wreck (pilot) is generated");
		assertTrue(ids.contains("steampunk_airship"), "the steampunk airship's wreck (pilot) is generated");
		for (TentType t : WreckTypes.ALL) {
			WreckTypes.Ship s = WreckTypes.shipOf(t);
			boolean has = ids.contains(s.id());
			assertEquals(has, WreckTypes.available(t), t.id() + " available exactly when its ship's patch and descriptor exist");
			assertEquals(has, WreckTypes.unavailable(t) == null, t.id());
			if (!has) {
				assertTrue(WreckTypes.unavailable(t).contains("pas encore disponible"), "a French message for the player");
				assertTrue(WreckTypes.missing().stream().anyMatch(m -> m.startsWith(t.id() + " ")), t.id() + " listed as missing");
			}
		}
	}

	@Test
	void patchesFitTheShipsAndLoad() throws Exception {
		for (WreckTypes.Ship s : generated()) {
			Path model = ASSETS.resolve(s.model());
			// the twenty models one at a time, nothing kept from one ship to the next (the Nautilus' alone is 16 MB of JSON)
			byte[] raw = Files.readAllBytes(model);
			JsonObject patch = read(ASSETS.resolve(s.patch()));
			assertEquals(s.id(), patch.get("ship").getAsString());
			assertEquals(WreckPatch.FORMAT, patch.get("format").getAsInt());
			assertEquals(s.model(), patch.get("source").getAsString());
			assertEquals(WreckPatch.sha1(raw), patch.get("sourceHash").getAsString(),
					"the patch of " + s.id() + " was made for this very model: regenerate it with tools/wreck/generate_wreck_" + s.id() + ".py");
			JsonObject m;
			try (Reader r = new java.io.InputStreamReader(new java.io.ByteArrayInputStream(raw), StandardCharsets.UTF_8)) {
				m = JsonParser.parseReader(r).getAsJsonObject();
			}
			raw = null;
			int n = m.getAsJsonArray("elements").size();
			assertEquals(n, patch.get("sourceElements").getAsInt(), s.id());
			int removed = WreckPatch.removedCount(patch);
			int added = patch.getAsJsonArray("add").size();
			assertTrue(removed > 0 && added > 0, s.id() + ": real damage (elements removed and added)");
			// every added element in exactly one added bone
			Set<Integer> placed = new HashSet<>();
			for (JsonElement g : patch.getAsJsonArray("groups")) {
				for (JsonElement i : g.getAsJsonObject().getAsJsonArray("elements")) {
					assertTrue(placed.add(i.getAsInt()), s.id() + ": added element in one bone only");
				}
			}
			assertEquals(added, placed.size(), s.id() + ": every added element has its bone");
			// variant bones of every variant
			Set<String> keys = new HashSet<>();
			for (JsonElement g : patch.getAsJsonArray("groups")) {
				String k = WreckTypes.onlyKey(g.getAsJsonObject().get("name").getAsString());
				if (k != null) {
					keys.add(k);
				}
			}
			for (String v : List.of("sous_marine", "jungle")) {
				assertTrue(keys.contains(v), s.id() + ": details of the variant " + v);
			}
			assertTrue(keys.contains("maudite"), s.id() + ": details of the cursed variant");
			WreckPatch.Pose pose = WreckPatch.pose(patch);
			assertTrue(Math.abs(pose.roll()) <= 40 && Math.abs(pose.pitch()) <= 30 && pose.bury() >= 0 && pose.bury() < 8, s.id() + ": a sane pose");
			for (WreckPatch.Tear t : WreckPatch.tears(patch)) {
				assertTrue(t.u1() > t.u0() && t.v1() > t.v0() && t.amount() > 0 && t.amount() < 1, s.id());
			}
			int shipTextures = m.getAsJsonArray("textures").size();
			JsonObject applied = WreckPatch.apply(m, patch);
			assertEquals(n - removed + added, applied.getAsJsonArray("elements").size());
			assertFalse(applied.has("animations"), "a wreck does not move but for its animated bones");
			BbModel b = new BbModel(applied, null, null);
			assertTrue(b.quadCount() > 1000, s.id() + " loads: " + b.quadCount() + " faces");
			assertTrue(b.staticQuadCount() > 0);
			assertEquals(shipTextures + WreckPatch.extraTextures(patch).size(), b.textureCount(), "the ship's textures, then the patch's own");
		}
	}

	@Test
	void descriptorsOfTheGeneratedShips() throws Exception {
		for (WreckTypes.Ship s : generated()) {
			List<TentType> four = WreckTypes.ofShip(s.id());
			assertEquals(4, four.size());
			TentType first = four.get(0);
			assertTrue(first.colliders().size() > 20, s.id() + ": collision boxes (" + first.colliders().size() + ")");
			for (TentType t : four) {
				assertTrue(WreckTypes.available(t), t.id());
				JsonObject d = read(ASSETS.resolve("wreck/" + t.id() + ".json"));
				assertEquals(s.id(), d.get("ship").getAsString());
				assertEquals(WreckTypes.variantOf(t).key(), d.get("variant").getAsString());
				assertEquals(s.patch(), d.get("patch").getAsString());
				assertEquals(s.model(), t.model());
				assertSame(first.colliders(), t.colliders(), "the four variants share their boxes");
				TentType.Box e = t.extent();
				assertTrue(e.width() > 2 && e.depth() > 2 && e.height() > 1, t.id());
				for (TentType.Box b : t.colliders()) {
					assertTrue(b.x0() >= e.x0() - 0.5 && b.x1() <= e.x1() + 0.5 && b.z0() >= e.z0() - 0.5 && b.z1() <= e.z1() + 0.5
							&& b.y0() >= -0.01 && b.y1() <= e.y1() + 0.5, t.id() + ": box inside the extent " + b);
				}
				assertTrue(d.has("spots"), t.id() + ": named spots for the in-game test");
			}
			// turned like the other props
			assertEquals(first.colliders().size(), first.colliders(TentType.WEST).size());
			// the ghost ship's wreck of a generated base ship (the red galley, the trade sloop) comes with it
			for (WreckTypes.Ghost g : WreckTypes.GHOSTS) {
				if (g.base().equals(s.id())) {
					TentType ghost = WreckTypes.byId(g.wreckId());
					assertTrue(WreckTypes.available(ghost), g.wreckId() + " is written by the generator of " + s.id());
					assertSame(first.colliders(), ghost.colliders(), "the ghost's wreck shares its base ship's boxes");
					JsonObject d = read(ASSETS.resolve("wreck/" + g.wreckId() + ".json"));
					assertEquals("fantome", d.get("variant").getAsString());
					assertEquals(g.ghost(), d.get("ghost").getAsString());
				}
			}
		}
	}

	private static JsonObject read(Path p) throws Exception {
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}
}
