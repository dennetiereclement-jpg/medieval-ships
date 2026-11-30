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
import java.util.List;
import java.util.Set;

import javax.imageio.ImageIO;

import org.junit.jupiter.api.Test;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The three necromantic liquids (1.36.0): their ids, the {@code "liquids"} section of the config (defaults, reading, clamps,
 * the sample file in sync), the contact rules (who is affected, when an effect or a hit is due, how deep a body is) and the
 * physics (slow sinking, swimming up, braked walking, climbing out, items floating, the flow's push), and their resources
 * (animated textures with many frames, bucket icons, models, block states, sounds, translations, the fluid tag that is not
 * the water's, the damage types).
 */
public class NecroFluidsTest {
	private static final Gson GSON = new GsonBuilder().setPrettyPrinting().create();
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final Path DATA = Path.of("src/main/resources/data/medievalships");

	private static JsonObject json(String s) {
		return JsonParser.parseString(s).getAsJsonObject();
	}

	private static JsonObject read(Path p) throws Exception {
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}

	// ------------------------------------------------------------------ ids

	@Test
	void idsOfTheThreeLiquids() {
		assertEquals(3, NecroFluidKind.values().length);
		assertEquals("sang", NecroFluidKind.SANG.id());
		assertEquals("seau_sang", NecroFluidKind.SANG.bucketId());
		assertEquals("sang_ecoulement", NecroFluidKind.SANG.flowingId());
		assertEquals("seau_corruption_impie", NecroFluidKind.CORRUPTION_IMPIE.bucketId());
		assertEquals("seau_essence_necrotique", NecroFluidKind.ESSENCE_NECROTIQUE.bucketId());
		assertSame(NecroFluidKind.SANG, NecroFluidKind.byId("medievalships:seau_sang"));
		assertSame(NecroFluidKind.CORRUPTION_IMPIE, NecroFluidKind.byId("corruption_impie_ecoulement"));
		assertSame(NecroFluidKind.ESSENCE_NECROTIQUE, NecroFluidKind.byId(" ESSENCE_NECROTIQUE "));
		assertNull(NecroFluidKind.byId("water"));
		assertNull(NecroFluidKind.byId(null));
	}

	@Test
	void slowerThanWaterAndOnlyTheEssenceGlows() {
		for (NecroFluidKind k : NecroFluidKind.values()) {
			assertTrue(k.defaultFlowTicks() > 5, k + " flows more slowly than water (5 ticks)");
		}
		assertTrue(NecroFluidKind.SANG.defaultFlowTicks() >= NecroFluidKind.CORRUPTION_IMPIE.defaultFlowTicks());
		assertTrue(NecroFluidKind.SANG.defaultFlowTicks() >= NecroFluidKind.ESSENCE_NECROTIQUE.defaultFlowTicks());
		assertEquals(0, NecroFluidKind.SANG.luminance());
		assertEquals(0, NecroFluidKind.CORRUPTION_IMPIE.luminance());
		int l = NecroFluidKind.ESSENCE_NECROTIQUE.luminance();
		assertTrue(l > 0 && l <= 7, "the essence's light is faint (" + l + ")");
		// the veil is translucent, the fog closes in within a few blocks
		for (NecroFluidKind k : NecroFluidKind.values()) {
			int a = k.veilArgb() >>> 24;
			assertTrue(a > 0x20 && a < 0xA0, k + " veil alpha " + a);
			assertTrue(k.fogEnd() >= 2 && k.fogEnd() <= 8, k + " fog end " + k.fogEnd());
		}
	}

	// ------------------------------------------------------------------ config

	@Test
	void defaults() {
		NecroFluidSettings s = new NecroFluidSettings();
		NecroFluidSettings.Liquid sang = s.get(NecroFluidKind.SANG);
		assertFalse(sang.hurts());
		assertTrue(sang.activeEffects().isEmpty(), "blood gives nothing by default");
		assertEquals("minecraft:hunger", sang.effectList.get(0).effect, "an example effect ready to switch on");
		assertEquals(10, sang.flowTicks);
		NecroFluidSettings.Liquid corr = s.get("corruption_impie");
		List<NecroFluidSettings.Effect> e = corr.activeEffects();
		assertEquals(2, e.size());
		assertEquals("minecraft:poison", e.get(0).effect);
		assertEquals(0, e.get(0).amplifier());
		assertEquals(80, e.get(0).durationTicks());
		assertEquals("minecraft:slowness", e.get(1).effect);
		NecroFluidSettings.Liquid ess = s.get(NecroFluidKind.ESSENCE_NECROTIQUE);
		assertEquals("minecraft:weakness", ess.activeEffects().get(0).effect);
		for (NecroFluidKind k : NecroFluidKind.values()) {
			NecroFluidSettings.Liquid l = s.get(k);
			assertFalse(l.damage, k + ": no damage by default");
			assertFalse(l.infiniteSources, k + ": no infinite source by default");
			assertTrue(l.sounds && l.particles && l.extinguishFire && l.affectMobs, k + ": sounds, particles, fire out, mobs");
			assertEquals(k.defaultFlowTicks(), l.flowTicks);
		}
		assertNull(s.get("water"));
	}

	@Test
	void readsTheFileOverTheDefaults() {
		NecroFluidSettings s = NecroFluidSettings.fromJson(GSON, json("""
				{"corruption_impie": {"effects": false, "damage": true, "damageAmount": 3.5, "unknownKey": 1},
				 "essence_necrotique": {"effectList": [{"effect": "wither", "level": 2, "durationSeconds": 2.5},
				                                      {"effect": "Bad Id!", "level": 1}, {"effect": "minecraft:nausea", "enabled": false}],
				                        "infiniteSources": true, "flowTicks": 12},
				 "sang": {"damageIntervalTicks": "oops"}, "lave": {"damage": true}}"""));
		NecroFluidSettings.Liquid corr = s.get(NecroFluidKind.CORRUPTION_IMPIE);
		assertTrue(corr.activeEffects().isEmpty(), "the master switch turns every effect off");
		assertEquals(2, corr.effectList.size(), "the list itself is kept");
		assertTrue(corr.hurts());
		assertEquals(3.5, corr.damageAmount, 1e-9);
		assertEquals(20, corr.damageIntervalTicks, "a key missing from the file keeps its default");
		NecroFluidSettings.Liquid ess = s.get(NecroFluidKind.ESSENCE_NECROTIQUE);
		assertEquals(2, ess.effectList.size(), "the invalid id is dropped");
		List<NecroFluidSettings.Effect> active = ess.activeEffects();
		assertEquals(1, active.size(), "the disabled entry is not given");
		assertEquals("minecraft:wither", active.get(0).effect, "minecraft: assumed");
		assertEquals(1, active.get(0).amplifier());
		assertEquals(50, active.get(0).durationTicks());
		assertTrue(ess.infiniteSources);
		assertEquals(12, ess.flowTicks);
		// a wrong type: that liquid keeps all its defaults
		NecroFluidSettings.Liquid sang = s.get(NecroFluidKind.SANG);
		assertEquals(20, sang.damageIntervalTicks);
		assertEquals(10, sang.flowTicks);
		// null section: defaults
		assertEquals(2, NecroFluidSettings.fromJson(GSON, null).get(NecroFluidKind.CORRUPTION_IMPIE).activeEffects().size());
	}

	@Test
	void clampsTheValues() {
		NecroFluidSettings s = NecroFluidSettings.fromJson(GSON, json("""
				{"sang": {"damageAmount": 500, "damageIntervalTicks": 0, "effectIntervalTicks": 99999, "flowTicks": 1,
				          "effects": true, "effectList": [{"effect": "minecraft:hunger", "level": 0, "durationSeconds": 0}, null]},
				 "corruption_impie": {"flowTicks": 0, "effectList": [{"effect": "minecraft:poison", "level": 99, "durationSeconds": 99999}]},
				 "essence_necrotique": {"damageAmount": -2, "flowTicks": 500, "effectList": null}}"""));
		NecroFluidSettings.Liquid sang = s.get(NecroFluidKind.SANG);
		assertEquals(NecroFluidSettings.Liquid.MAX_DAMAGE, sang.damageAmount, 1e-9);
		assertEquals(1, sang.damageIntervalTicks);
		assertEquals(1200, sang.effectIntervalTicks);
		assertEquals(2, sang.flowTicks);
		assertEquals(1, sang.effectList.size(), "the null entry is dropped");
		assertEquals(1, sang.effectList.get(0).level);
		assertEquals(1, sang.effectList.get(0).durationTicks());
		NecroFluidSettings.Liquid corr = s.get(NecroFluidKind.CORRUPTION_IMPIE);
		assertEquals(NecroFluidKind.CORRUPTION_IMPIE.defaultFlowTicks(), corr.flowTicks, "0 means the default");
		assertEquals(10, corr.effectList.get(0).level);
		assertEquals(72000, corr.effectList.get(0).durationTicks());
		NecroFluidSettings.Liquid ess = s.get(NecroFluidKind.ESSENCE_NECROTIQUE);
		assertEquals(0.0, ess.damageAmount, 1e-9);
		assertFalse(ess.hurts() && ess.damage, "no damage with an amount of 0");
		assertEquals(60, ess.flowTicks);
		assertTrue(ess.effectList.isEmpty());
	}

	@Test
	void writesEveryKeyAndReadsItBack() {
		NecroFluidSettings s = new NecroFluidSettings();
		s.get(NecroFluidKind.SANG).damage = true;
		s.get(NecroFluidKind.ESSENCE_NECROTIQUE).particles = false;
		JsonObject o = s.toJson(GSON);
		assertEquals(3, o.size());
		for (String key : new String[] {"damage", "damageAmount", "damageIntervalTicks", "effects", "effectIntervalTicks", "effectList", "affectMobs",
				"sounds", "particles", "extinguishFire", "infiniteSources", "flowTicks"}) {
			assertTrue(o.getAsJsonObject("corruption_impie").has(key), key);
		}
		NecroFluidSettings back = NecroFluidSettings.fromJson(GSON, json(GSON.toJson(o)));
		assertTrue(back.get(NecroFluidKind.SANG).damage);
		assertFalse(back.get(NecroFluidKind.ESSENCE_NECROTIQUE).particles);
		assertEquals(GSON.toJson(o), GSON.toJson(back.toJson(GSON)));
	}

	@Test
	void theSampleConfigHasTheDefaults() throws Exception {
		JsonObject root = read(Path.of("config/medievalships.json"));
		assertTrue(root.has("liquids"), "config/medievalships.json shows the liquids section");
		JsonObject defaults = new NecroFluidSettings().toJson(GSON);
		assertEquals(GSON.toJson(defaults), GSON.toJson(root.getAsJsonObject("liquids")), "the sample file is in sync with the defaults");
	}

	@Test
	void switchesSentToTheClients() {
		NecroFluidSettings s = new NecroFluidSettings();
		assertEquals(NecroFluidSettings.ALL_CLIENT_FLAGS, s.clientFlags());
		s.get(NecroFluidKind.CORRUPTION_IMPIE).sounds = false;
		s.get(NecroFluidKind.SANG).particles = false;
		int f = s.clientFlags();
		assertFalse(NecroFluidSettings.particles(f, NecroFluidKind.SANG));
		assertTrue(NecroFluidSettings.sounds(f, NecroFluidKind.SANG));
		assertTrue(NecroFluidSettings.particles(f, NecroFluidKind.CORRUPTION_IMPIE));
		assertFalse(NecroFluidSettings.sounds(f, NecroFluidKind.CORRUPTION_IMPIE));
		assertTrue(NecroFluidSettings.particles(f, NecroFluidKind.ESSENCE_NECROTIQUE));
		assertTrue(NecroFluidSettings.sounds(f, NecroFluidKind.ESSENCE_NECROTIQUE));
	}

	@Test
	void normalisesIds() {
		assertEquals("minecraft:poison", NecroFluidSettings.normalizeId(" Poison "));
		assertEquals("mymod:dark/curse", NecroFluidSettings.normalizeId("mymod:dark/curse"));
		assertNull(NecroFluidSettings.normalizeId(""));
		assertNull(NecroFluidSettings.normalizeId(":poison"));
		assertNull(NecroFluidSettings.normalizeId("minecraft:"));
		assertNull(NecroFluidSettings.normalizeId("bad id"));
		assertNull(NecroFluidSettings.normalizeId("my/mod:x"));
	}

	// ------------------------------------------------------------------ contact rules

	@Test
	void whoIsAffectedAndWhen() {
		assertTrue(NecroFluidRules.affects(true, true, false, false), "a survival player, even with mobs off");
		assertFalse(NecroFluidRules.affects(true, true, true, true), "never in creative or spectator mode");
		assertTrue(NecroFluidRules.affects(true, false, false, true));
		assertFalse(NecroFluidRules.affects(true, false, false, false), "mobs spared when affectMobs is off");
		assertFalse(NecroFluidRules.affects(false, false, false, true), "an item or a boat is not hurt");

		assertTrue(NecroFluidRules.due(NecroFluidRules.NEVER, 100, 20), "the first contact applies at once");
		assertFalse(NecroFluidRules.due(100, 119, 20));
		assertTrue(NecroFluidRules.due(100, 120, 20));
		assertTrue(NecroFluidRules.due(100, 50, 20), "a clock set back");
		assertTrue(NecroFluidRules.due(100, 100, 0) == false && NecroFluidRules.due(100, 101, 0), "an interval below 1 tick counts as 1");
	}

	@Test
	void submersion() {
		assertEquals(0.5, NecroFluidRules.submersion(64.0, 1.8, 64.9), 1e-9);
		assertEquals(1.0, NecroFluidRules.submersion(64.0, 1.8, 70.0), 1e-9);
		assertEquals(0.0, NecroFluidRules.submersion(66.0, 1.8, 64.9), 1e-9);
		assertEquals(0.0, NecroFluidRules.submersion(64.0, 1.8, Double.NaN), 1e-9);
		assertEquals(0.0, NecroFluidRules.submersion(64.0, 0.0, 65.0), 1e-9);
	}

	@Test
	void sinksSlowlyAndSwimsUp() {
		double freeFall = -3.92; // vanilla terminal speed in the air, blocks per tick
		for (NecroFluidKind k : NecroFluidKind.values()) {
			double sink = NecroFluidRules.steadyVerticalSpeed(k, false);
			double rise = NecroFluidRules.steadyVerticalSpeed(k, true);
			assertTrue(sink < 0 && sink > -0.03, k + ": sinks slowly (" + sink * 20 + " blocks/s)");
			assertTrue(sink > freeFall / 10, k + ": far slower than a fall");
			assertTrue(rise > 0.035 && rise < 0.1, k + ": rises about one block per second with the jump key (" + rise * 20 + ")");
		}
		assertTrue(NecroFluidRules.steadyVerticalSpeed(NecroFluidKind.SANG, false) > NecroFluidRules.steadyVerticalSpeed(NecroFluidKind.CORRUPTION_IMPIE, false),
				"blood is the thickest: a body sinks in it the slowest");
	}

	@Test
	void walkingIsBraked() {
		double dry = NecroFluidRules.steadyWalkingSpeed(null, 0.1);
		assertEquals(0.1 / (1 - 0.546), dry, 1e-6, "4.4 blocks per second on dry ground");
		double blood = NecroFluidRules.steadyWalkingSpeed(NecroFluidKind.SANG, 0.1);
		double corr = NecroFluidRules.steadyWalkingSpeed(NecroFluidKind.CORRUPTION_IMPIE, 0.1);
		double ess = NecroFluidRules.steadyWalkingSpeed(NecroFluidKind.ESSENCE_NECROTIQUE, 0.1);
		assertTrue(blood < corr && corr < ess && ess < dry, blood + " < " + corr + " < " + ess + " < " + dry);
		assertTrue(blood / dry > 0.45 && blood / dry < 0.52, "blood: about half the walking speed (" + blood / dry + ")");
		assertTrue(ess / dry < 0.62, "even the essence brakes (" + ess / dry + ")");
		// floating: about one block per second (vanilla air control 0.02, air drag 0.91, then the liquid)
		for (NecroFluidKind k : NecroFluidKind.values()) {
			double v = 0, moved = 0;
			for (int i = 0; i < 2000; i++) {
				moved = v + 0.02;
				v = NecroFluidRules.velocity(k, new double[] {moved * 0.91, 0, 0}, 1.0, false, false, false, true, null)[0];
			}
			assertTrue(moved * 20 > 0.7 && moved * 20 < 1.4, k + " floats at " + moved * 20 + " blocks/s");
		}
		// out of the liquid nothing changes
		double[] v = NecroFluidRules.velocity(NecroFluidKind.SANG, new double[] {0.2, -0.3, 0.1}, 0.0, true, true, false, true, null);
		assertEquals(0.2, v[0], 1e-12);
		assertEquals(-0.3, v[1], 1e-12);
		assertEquals(0.1, v[2], 1e-12);
	}

	@Test
	void climbsOutFloatsItemsAndFollowsTheFlow() {
		double[] v = NecroFluidRules.velocity(NecroFluidKind.SANG, new double[] {0.05, -0.05, 0}, 0.6, false, false, true, true, null);
		assertEquals(NecroFluidRules.CLIMB_SPEED, v[1], 1e-12, "pushing against a bank with room above: climbs out, as in water");
		// an item in the liquid rises to the surface
		double vy = 0;
		for (int i = 0; i < 200; i++) {
			vy = (vy - 0.04) * 0.98;
			vy = NecroFluidRules.velocity(NecroFluidKind.CORRUPTION_IMPIE, new double[] {0, vy, 0}, 1.0, false, false, false, false, null)[1];
		}
		assertTrue(vy > 0, "an item floats up (" + vy + ")");
		// the flow pushes along its direction, more in a deeper liquid
		double[] f1 = NecroFluidRules.velocity(NecroFluidKind.ESSENCE_NECROTIQUE, new double[] {0, 0, 0}, 1.0, false, false, false, true, new double[] {1, 0});
		double[] f2 = NecroFluidRules.velocity(NecroFluidKind.ESSENCE_NECROTIQUE, new double[] {0, 0, 0}, 0.3, false, false, false, true, new double[] {1, 0});
		assertTrue(f1[0] > f2[0] && f2[0] > 0 && f1[2] == 0);
		assertTrue(f1[0] < 0.014, "gentler than water's current");
	}

	// ------------------------------------------------------------------ resources

	private static int frames(Path png, int size) throws Exception {
		BufferedImage im = ImageIO.read(png.toFile());
		assertNotNull(im, png.toString());
		assertEquals(size, im.getWidth(), png + " width");
		assertEquals(0, im.getHeight() % size, png + " height is a whole number of frames");
		return im.getHeight() / size;
	}

	@Test
	void animatedTexturesOfTheirOwn() throws Exception {
		for (NecroFluidKind k : NecroFluidKind.values()) {
			Path still = ASSETS.resolve("textures/block/" + k.id() + "_still.png");
			Path flow = ASSETS.resolve("textures/block/" + k.id() + "_flow.png");
			assertTrue(frames(still, 16) >= 16, k + ": the still texture has many frames");
			assertTrue(frames(flow, 32) >= 16, k + ": the flowing texture has many frames (32 x 32, like water_flow)");
			for (Path p : new Path[] {still, flow}) {
				JsonObject meta = read(Path.of(p + ".mcmeta"));
				assertTrue(meta.getAsJsonObject("animation").get("frametime").getAsInt() >= 2, p + ": animated, not faster than water");
			}
			BufferedImage icon = ImageIO.read(ASSETS.resolve("textures/item/" + k.bucketId() + ".png").toFile());
			assertEquals(16, icon.getWidth());
			assertEquals(16, icon.getHeight());
			// the block model's particle is the liquid's own texture, never the water's
			String model = Files.readString(ASSETS.resolve("models/block/" + k.id() + ".json"));
			assertTrue(model.contains("medievalships:block/" + k.id() + "_still") && !model.contains("water"));
			assertTrue(read(ASSETS.resolve("blockstates/" + k.id() + ".json")).getAsJsonObject("variants").has(""));
			JsonObject item = read(ASSETS.resolve("items/" + k.bucketId() + ".json"));
			assertEquals("medievalships:item/" + k.bucketId(), item.getAsJsonObject("model").get("model").getAsString());
			assertEquals("medievalships:item/" + k.bucketId(),
					read(ASSETS.resolve("models/item/" + k.bucketId() + ".json")).getAsJsonObject("textures").get("layer0").getAsString());
		}
	}

	@Test
	void ownTagNotWater() throws Exception {
		JsonObject tag = read(DATA.resolve("tags/fluid/liquides_necrotiques.json"));
		Set<String> values = new HashSet<>();
		for (JsonElement e : tag.getAsJsonArray("values")) {
			values.add(e.getAsString());
		}
		assertEquals(6, values.size());
		for (NecroFluidKind k : NecroFluidKind.values()) {
			assertTrue(values.contains("medievalships:" + k.id()) && values.contains("medievalships:" + k.flowingId()), k.id());
			JsonObject damage = read(DATA.resolve("damage_type/" + k.id() + ".json"));
			assertEquals("medievalships." + k.id(), damage.get("message_id").getAsString());
		}
		// never in the water or lava tags of the game (they would make them behave as water: obsidian, swimming...)
		assertFalse(Files.exists(Path.of("src/main/resources/data/minecraft/tags/fluid")), "no vanilla fluid tag is extended");
	}

	@Test
	void soundsAndTranslations() throws Exception {
		JsonObject sounds = read(ASSETS.resolve("sounds.json"));
		JsonObject fr = read(ASSETS.resolve("lang/fr_fr.json"));
		JsonObject en = read(ASSETS.resolve("lang/en_us.json"));
		for (NecroFluidKind k : NecroFluidKind.values()) {
			String ambient = k == NecroFluidKind.ESSENCE_NECROTIQUE ? "ambiance" : "bulles";
			for (String s : new String[] {"ecoulement", ambient, "seau"}) {
				String key = "liquide." + k.id() + "." + s;
				assertTrue(sounds.has(key), key);
				JsonObject ev = sounds.getAsJsonObject(key);
				JsonArray list = ev.getAsJsonArray("sounds");
				assertTrue(list.size() >= 1, key);
				for (JsonElement e : list) {
					// vanilla sound events lowered / raised (type "event"): no sound file to ship
					assertEquals("event", e.getAsJsonObject().get("type").getAsString(), key);
					assertTrue(e.getAsJsonObject().get("name").getAsString().startsWith("minecraft:"), key);
				}
				String subtitle = ev.get("subtitle").getAsString();
				assertTrue(fr.has(subtitle) && en.has(subtitle), subtitle);
			}
			for (String key : new String[] {"block.medievalships." + k.id(), "item.medievalships." + k.bucketId(),
					"death.attack.medievalships." + k.id(), "death.attack.medievalships." + k.id() + ".player"}) {
				assertTrue(fr.has(key), "fr_fr: " + key);
				assertTrue(en.has(key), "en_us: " + key);
			}
		}
		assertEquals("Seau de sang", fr.get("item.medievalships.seau_sang").getAsString());
		assertEquals("Seau de corruption impie", fr.get("item.medievalships.seau_corruption_impie").getAsString());
		assertEquals("Seau d'essence nécrotique", fr.get("item.medievalships.seau_essence_necrotique").getAsString());
	}
}
