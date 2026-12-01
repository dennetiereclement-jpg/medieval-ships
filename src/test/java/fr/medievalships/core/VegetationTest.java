package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.awt.image.BufferedImage;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;

import javax.imageio.ImageIO;

import org.junit.jupiter.api.Test;

import com.google.gson.Gson;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.VegetationTypes.Form;
import fr.medievalships.core.VegetationTypes.Model;
import fr.medievalships.core.VegetationTypes.Plant;
import fr.medievalships.core.VegetationTypes.Variant;

/**
 * The necromantic vegetation (1.37.0): the forty-four ids (exact, for the building tools' patterns), the names in both
 * languages, the {@code "vegetation"} section of the config (defaults, clamps, reading, the sample file), and the resources
 * written by {@code tools/vegetation/generate_vegetation.py}: block states (three shapes, four rotations, the two halves of the
 * tall grass drawing the same entry), block and item models, textures (cut out: each texel opaque or empty; spectral: partly
 * transparent; the glowing texture never over a texel of the plant's), animated glows, loot tables, tags.
 */
public class VegetationTest {
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final Path DATA = Path.of("src/main/resources/data/medievalships");
	private static final Path MC_DATA = Path.of("src/main/resources/data/minecraft");
	private static final Pattern ID = Pattern.compile("[a-z_]+");

	private static JsonObject read(Path p) throws Exception {
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}

	private static Set<String> values(Path tag) throws Exception {
		Set<String> out = new HashSet<>();
		for (JsonElement e : read(tag).getAsJsonArray("values")) {
			out.add(e.getAsString());
		}
		return out;
	}

	// ------------------------------------------------------------------ ids and names

	@Test
	void fortyFourIds() {
		assertEquals(10, Model.values().length);
		assertEquals(4, Variant.values().length);
		assertEquals(40, VegetationTypes.PLANTS.size());
		List<String> ids = VegetationTypes.allIds();
		assertEquals(44, ids.size());
		assertEquals(44, new LinkedHashSet<>(ids).size(), "no id twice");
		for (String id : ids) {
			assertTrue(ID.matcher(id).matches(), id);
		}
		assertEquals("herbe_courte_sang", ids.get(0));
		assertEquals("ronces_corrompues_spectral", ids.get(39));
		assertEquals(List.of("terre_sanguine", "terre_impie", "terre_necrotique", "terre_spectrale"), ids.subList(40, 44));
		for (String m : List.of("herbe_courte", "herbe_moyenne", "herbe_haute", "touffe_herbe", "fougere_corrompue", "plante_epineuse",
				"buisson_mort", "fleurs_necromantiques", "racines_rampantes", "ronces_corrompues")) {
			for (String v : List.of("sang", "impie", "necrotique", "spectral")) {
				assertTrue(ids.contains(m + "_" + v), m + "_" + v);
			}
		}
		Plant p = VegetationTypes.byId("medievalships:Fleurs_Necromantiques_Spectral");
		assertNotNull(p);
		assertSame(Model.FLEURS_NECROMANTIQUES, p.model());
		assertSame(Variant.SPECTRAL, p.variant());
		assertNull(VegetationTypes.byId("herbe_courte"));
		assertNull(VegetationTypes.byId(null));
		assertSame(Variant.NECROTIQUE, VegetationTypes.soilVariant("medievalships:terre_necrotique"));
		assertNull(VegetationTypes.soilVariant("terre"));
		assertEquals(10, VegetationTypes.plants(Variant.IMPIE).size());
		assertEquals("necro_sang", Variant.SANG.tabPath());
	}

	@Test
	void formsAndBehaviour() {
		for (Model m : Model.values()) {
			assertEquals(m == Model.HERBE_HAUTE ? Form.DOUBLE : m == Model.RACINES_RAMPANTES ? Form.FLAT : Form.CROSS, m.form(), m.key());
			assertTrue(m.outlineWidth() > 0 && m.outlineWidth() <= 16 && m.outlineHeight() >= 1 && m.outlineHeight() <= 16, m.key());
			boolean grass = m.key().startsWith("herbe_") || m == Model.TOUFFE_HERBE;
			assertEquals(grass, m.replaceable(), m.key());
			assertEquals(grass, m.needsShears(), m.key());
		}
		assertEquals(1, Model.RACINES_RAMPANTES.outlineHeight(), "a thin plate on the ground");
		Set<Model> particles = new HashSet<>();
		for (Model m : Model.values()) {
			if (m.particles()) {
				particles.add(m);
			}
		}
		assertEquals(Set.of(Model.FLEURS_NECROMANTIQUES, Model.TOUFFE_HERBE, Model.PLANTE_EPINEUSE), particles, "a small part of the models only");
		assertTrue(Variant.SPECTRAL.translucent());
		assertFalse(Variant.SANG.translucent() || Variant.IMPIE.translucent() || Variant.NECROTIQUE.translucent());
	}

	@Test
	void namesInBothLanguages() throws Exception {
		JsonObject fr = read(ASSETS.resolve("lang/fr_fr.json")), en = read(ASSETS.resolve("lang/en_us.json"));
		assertEquals("Herbe courte (sang)", fr.get("block.medievalships.herbe_courte_sang").getAsString());
		assertEquals("Fougère corrompue (nécrotique)", fr.get("block.medievalships.fougere_corrompue_necrotique").getAsString());
		assertEquals("Touffe d'herbe dense (impie)", fr.get("block.medievalships.touffe_herbe_impie").getAsString());
		assertEquals("Terre sanguine", fr.get("block.medievalships.terre_sanguine").getAsString());
		assertEquals("Short Grass (Blood)", en.get("block.medievalships.herbe_courte_sang").getAsString());
		for (Plant p : VegetationTypes.PLANTS) {
			assertEquals(p.french(), fr.get("block.medievalships." + p.id()).getAsString(), p.id());
			assertEquals(p.english(), en.get("block.medievalships." + p.id()).getAsString(), p.id());
		}
		for (Variant v : Variant.values()) {
			assertEquals(v.soilFrench(), fr.get("block.medievalships." + v.soilId()).getAsString());
			assertEquals(v.soilEnglish(), en.get("block.medievalships." + v.soilId()).getAsString());
		}
		assertEquals(fr.keySet(), en.keySet(), "the same keys in both languages");
	}

	// ------------------------------------------------------------------ config

	@Test
	void settingsDefaultsAndClamps() {
		VegetationSettings s = new VegetationSettings();
		assertTrue(s.particles);
		assertEquals(0.01, s.particleChance, 1e-12);
		assertTrue(s.emits(0.005));
		assertFalse(s.emits(0.02));
		s.particleChance = 5.0;
		assertTrue(s.emits(0.2), "clamped to the maximum even without sanitize");
		assertFalse(s.emits(0.3));
		s.sanitize();
		assertEquals(VegetationSettings.MAX_PARTICLE_CHANCE, s.particleChance, 1e-12);
		s.particleChance = -1;
		s.sanitize();
		assertEquals(0.0, s.particleChance, 1e-12);
		assertFalse(s.emits(0.0), "chance 0: never");
		s.particleChance = Double.NaN;
		s.sanitize();
		assertEquals(VegetationSettings.DEFAULT_PARTICLE_CHANCE, s.particleChance, 1e-12);
		s.particles = false;
		assertFalse(s.emits(0.0), "switched off: never");
	}

	@Test
	void settingsReadFromTheConfig() throws Exception {
		// as ConfigManager reads the "server" section: Gson, then sanitize
		Gson gson = new Gson();
		ServerSettings s = gson.fromJson("{\"vegetation\": {\"particles\": false, \"particleChance\": 0.9}}", ServerSettings.class);
		s.sanitize();
		assertFalse(s.vegetation.particles);
		assertEquals(VegetationSettings.MAX_PARTICLE_CHANCE, s.vegetation.particleChance, 1e-12);
		s = gson.fromJson("{\"vegetation\": null}", ServerSettings.class);
		s.sanitize();
		assertNotNull(s.vegetation, "a null section gives the defaults");
		assertTrue(s.vegetation.particles);
		s = gson.fromJson("{\"announceRadius\": 12.0}", ServerSettings.class);
		s.sanitize();
		assertNotNull(s.vegetation, "an old config without the section gets the defaults");
		JsonObject written = gson.toJsonTree(new ServerSettings()).getAsJsonObject().getAsJsonObject("vegetation");
		assertTrue(written.get("particles").getAsBoolean());
		assertEquals(0.01, written.get("particleChance").getAsDouble(), 1e-12);
		JsonObject sample = read(Path.of("config/medievalships.json")).getAsJsonObject("server").getAsJsonObject("vegetation");
		assertNotNull(sample, "config/medievalships.json shows the vegetation section");
		assertEquals(gson.toJson(written), gson.toJson(sample), "the sample file shows the defaults");
	}

	// ------------------------------------------------------------------ resources

	private static int[] rgba(BufferedImage im, int x, int y) {
		int c = im.getRGB(x, y);
		return new int[] {(c >> 16) & 0xFF, (c >> 8) & 0xFF, c & 0xFF, (c >>> 24) & 0xFF};
	}

	private static Path texture(String ref) {
		assertTrue(ref.startsWith("medievalships:block/"), ref);
		return ASSETS.resolve("textures/" + ref.substring("medievalships:".length()) + ".png");
	}

	/** Checks a plant's block model, its textures, and returns whether it has a glowing layer. */
	private static boolean checkPlantModel(String modelRef, Plant plant) throws Exception {
		assertTrue(modelRef.startsWith("medievalships:block/vegetation/"), modelRef);
		JsonObject model = read(ASSETS.resolve("models/" + modelRef.substring("medievalships:".length()) + ".json"));
		JsonObject textures = model.getAsJsonObject("textures");
		Path base = texture(textures.get("cross").getAsString());
		assertTrue(Files.exists(base), base.toString());
		BufferedImage im = ImageIO.read(base.toFile());
		assertEquals(16, im.getWidth(), base.toString());
		assertEquals(16, im.getHeight(), base.toString());
		int opaque = 0;
		for (int y = 0; y < 16; y++) {
			for (int x = 0; x < 16; x++) {
				int a = rgba(im, x, y)[3];
				if (plant.variant().translucent()) {
					assertTrue(a == 0 || (a >= 140 && a <= 240), base + ": a ghostly alpha " + a);
				} else {
					assertTrue(a == 0 || a == 255, base + ": cut out, alpha " + a + " at " + x + "," + y);
				}
				if (a > 0) {
					opaque++;
				}
			}
		}
		assertTrue(opaque >= 3, base + " is not empty");
		JsonArray elements = model.getAsJsonArray("elements");
		boolean glow = textures.has("lueur");
		int expected = plant.model().form() == Form.FLAT ? 1 : 2;
		assertEquals(glow ? 2 * expected : expected, elements.size(), modelRef);
		if (glow) {
			Path lueur = texture(textures.get("lueur").getAsString());
			BufferedImage g = ImageIO.read(lueur.toFile());
			assertEquals(16, g.getWidth());
			assertEquals(64, g.getHeight(), lueur + ": four frames");
			assertTrue(Files.exists(Path.of(lueur + ".mcmeta")), lueur + ".mcmeta");
			JsonObject anim = read(Path.of(lueur + ".mcmeta")).getAsJsonObject("animation");
			assertTrue(anim.get("frametime").getAsInt() >= 8, "a slow animation");
			int lit = 0;
			for (int f = 0; f < 4; f++) {
				for (int y = 0; y < 16; y++) {
					for (int x = 0; x < 16; x++) {
						int a = rgba(g, x, f * 16 + y)[3];
						assertTrue(a == 0 || a == 255, lueur + ": alpha " + a);
						if (a > 0) {
							assertEquals(0, rgba(im, x, y)[3], lueur + ": a glowing texel over the plant's own at " + x + "," + y);
							lit++;
						}
					}
				}
			}
			assertTrue(lit > 0, lueur + " lights something");
			// the glowing elements: the same planes as the plant's, with light_emission
			for (int i = expected; i < elements.size(); i++) {
				JsonObject e = elements.get(i).getAsJsonObject(), twin = elements.get(i - expected).getAsJsonObject();
				assertTrue(e.get("light_emission").getAsInt() >= 1 && e.get("light_emission").getAsInt() <= 15, modelRef);
				assertEquals(twin.get("from"), e.get("from"), modelRef + ": the same plane");
				assertEquals(twin.get("to"), e.get("to"), modelRef + ": the same plane");
				assertEquals(twin.get("rotation"), e.get("rotation"), modelRef + ": the same plane");
			}
		}
		return glow;
	}

	@Test
	void plantResources() throws Exception {
		int glowing = 0;
		for (Plant p : VegetationTypes.PLANTS) {
			String id = p.id();
			JsonObject variants = read(ASSETS.resolve("blockstates/" + id + ".json")).getAsJsonObject("variants");
			if (p.model().form() == Form.DOUBLE) {
				JsonArray lower = variants.getAsJsonArray("half=lower"), upper = variants.getAsJsonArray("half=upper");
				assertEquals(12, lower.size(), id);
				assertEquals(12, upper.size(), id);
				for (int i = 0; i < 12; i++) {
					JsonObject lo = lower.get(i).getAsJsonObject(), up = upper.get(i).getAsJsonObject();
					// the same seed for both halves picks the same index: the halves of each entry must match
					assertEquals(lo.get("model").getAsString().replaceAll("_bas$", ""), up.get("model").getAsString().replaceAll("_haut$", ""),
							id + " entry " + i);
					assertEquals(String.valueOf(lo.get("y")), String.valueOf(up.get("y")), id + " entry " + i);
					checkPlantModel(lo.get("model").getAsString(), p);
					if (checkPlantModel(up.get("model").getAsString(), p)) {
						glowing++;
					}
				}
			} else {
				JsonArray all = variants.getAsJsonArray("");
				assertEquals(12, all.size(), id + ": three shapes, four rotations");
				Set<String> shapes = new HashSet<>();
				for (JsonElement e : all) {
					String m = e.getAsJsonObject().get("model").getAsString();
					shapes.add(m);
					if (checkPlantModel(m, p)) {
						glowing++;
					}
				}
				assertEquals(3, shapes.size(), id + ": three different shapes");
			}
			JsonObject item = read(ASSETS.resolve("items/" + id + ".json"));
			assertEquals("medievalships:item/" + id, item.getAsJsonObject("model").get("model").getAsString());
			JsonObject im = read(ASSETS.resolve("models/item/" + id + ".json"));
			assertEquals("medievalships:item/vegetation/" + id, im.getAsJsonObject("textures").get("layer0").getAsString());
			BufferedImage icon = ImageIO.read(ASSETS.resolve("textures/item/vegetation/" + id + ".png").toFile());
			assertEquals(16, icon.getWidth());
			assertEquals(16, icon.getHeight());
			JsonObject loot = read(DATA.resolve("loot_table/blocks/" + id + ".json"));
			String text = loot.toString();
			assertTrue(text.contains("\"medievalships:" + id + "\""), id + " drops itself");
			assertEquals(p.model().needsShears(), text.contains("minecraft:shears"), id + ": shears for the grasses only");
			assertEquals(p.model().needsShears(), text.contains("minecraft:silk_touch"), id + ": or Silk Touch");
		}
		assertTrue(glowing > 0);
	}

	@Test
	void soilResources() throws Exception {
		for (Variant v : Variant.values()) {
			String id = v.soilId();
			JsonArray all = read(ASSETS.resolve("blockstates/" + id + ".json")).getAsJsonObject("variants").getAsJsonArray("");
			assertEquals(8, all.size(), id + ": four rotations, plain and mirrored");
			JsonObject model = read(ASSETS.resolve("models/block/vegetation/" + id + ".json"));
			assertEquals("minecraft:block/block", model.get("parent").getAsString());
			BufferedImage base = ImageIO.read(texture(model.getAsJsonObject("textures").get("all").getAsString()).toFile());
			BufferedImage cracks = ImageIO.read(texture(model.getAsJsonObject("textures").get("lueur").getAsString()).toFile());
			int lit = 0;
			for (int y = 0; y < 16; y++) {
				for (int x = 0; x < 16; x++) {
					assertEquals(255, rgba(base, x, y)[3], id + ": an opaque soil");
					int a = rgba(cracks, x, y)[3];
					assertTrue(a == 0 || a == 255);
					lit += a > 0 ? 1 : 0;
				}
			}
			assertTrue(lit > 0 && lit < 40, id + ": a few glowing cracks (" + lit + ")");
			assertTrue(model.getAsJsonArray("elements").get(1).getAsJsonObject().get("light_emission").getAsInt() > 0);
			assertTrue(Files.exists(ASSETS.resolve("models/block/vegetation/" + id + "_miroir.json")));
			assertEquals("medievalships:block/vegetation/" + id,
					read(ASSETS.resolve("items/" + id + ".json")).getAsJsonObject("model").get("model").getAsString());
			assertTrue(read(DATA.resolve("loot_table/blocks/" + id + ".json")).toString().contains("\"medievalships:" + id + "\""));
		}
	}

	@Test
	void tags() throws Exception {
		Set<String> soil = values(DATA.resolve("tags/block/sol_vegetation_necromantique.json"));
		for (String s : List.of("#minecraft:dirt", "#minecraft:base_stone_overworld", "#minecraft:base_stone_nether", "#minecraft:sand",
				"minecraft:cobblestone", "minecraft:mossy_cobblestone", "minecraft:gravel", "minecraft:soul_sand", "minecraft:soul_soil",
				"minecraft:mud")) {
			assertTrue(soil.contains(s), s);
		}
		for (Variant v : Variant.values()) {
			assertTrue(soil.contains("medievalships:" + v.soilId()));
			assertTrue(values(MC_DATA.resolve("tags/block/mineable/shovel.json")).contains("medievalships:" + v.soilId()));
		}
		assertFalse(soil.contains("minecraft:glass"));
		Set<String> sword = values(MC_DATA.resolve("tags/block/sword_efficient.json"));
		Set<String> replaceable = values(MC_DATA.resolve("tags/block/replaceable.json"));
		for (Plant p : VegetationTypes.PLANTS) {
			assertTrue(sword.contains("medievalships:" + p.id()), p.id());
			assertEquals(p.model().replaceable(), replaceable.contains("medievalships:" + p.id()), p.id());
		}
		Path holdable = MC_DATA.resolve("tags/block/enderman_holdable.json");
		assertTrue(!Files.exists(holdable) || !Files.readString(holdable).contains("medievalships:"), "no enderman carries them");
		for (Path p : List.of(MC_DATA.resolve("tags/block/sword_efficient.json"), MC_DATA.resolve("tags/block/replaceable.json"),
				MC_DATA.resolve("tags/block/mineable/shovel.json"), MC_DATA.resolve("tags/block/replaceable_by_trees.json"))) {
			assertFalse(read(p).get("replace").getAsBoolean(), p + " adds to the vanilla tag");
		}
	}
}
