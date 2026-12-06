package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.function.Function;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.VehicleSoundProfile.Inputs;
import fr.medievalships.core.VehicleSoundProfile.Kind;
import fr.medievalships.core.VehicleSoundProfile.Layer;

/** 1.42.0: the vehicles' sound profiles ({@link VehicleSoundProfile}): curves, reading, recursive includes. */
class VehicleSoundProfileTest {
	private static final Path DIR = Path.of("src/test/resources/vehicle_sounds");

	/** The test profiles of src/test/resources/vehicle_sounds (vanilla sound events only). */
	static final Function<String, JsonObject> FILES = id -> {
		Path p = DIR.resolve(id + ".json");
		if (!Files.isRegularFile(p)) {
			return null;
		}
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		} catch (IOException e) {
			throw new IllegalStateException(e);
		}
	};

	private static JsonObject json(String s) {
		return JsonParser.parseString(s).getAsJsonObject();
	}

	private static Inputs in(double speed, double turn, double rough) {
		return new Inputs(speed, turn, 0, rough, speed > 0.02, false);
	}

	@Test
	void curvesInterpolateLinearlyAndClampAtTheEnds() {
		VehicleSoundProfile.Curve c = VehicleSoundProfile.curve(JsonParser.parseString("[[1, 1.2], [0, 0.6], [0.5, 0.9]]"));
		assertNotNull(c);
		assertArrayEquals(new double[] {0, 0.5, 1}, c.xs(), "sorted by x");
		assertEquals(0.6, c.at(-1), 1e-12);
		assertEquals(0.6, c.at(0), 1e-12);
		assertEquals(0.75, c.at(0.25), 1e-12);
		assertEquals(0.9, c.at(0.5), 1e-12);
		assertEquals(1.05, c.at(0.75), 1e-12);
		assertEquals(1.2, c.at(1), 1e-12);
		assertEquals(1.2, c.at(7), 1e-12);
		assertEquals(1.0, VehicleSoundProfile.Curve.ONE.at(0.3), 1e-12);
		assertEquals(0.4, VehicleSoundProfile.curve(JsonParser.parseString("0.4")).at(0.9), 1e-12, "a number is a constant");
		assertNull(VehicleSoundProfile.curve(JsonParser.parseString("[[0]]")));
		assertNull(VehicleSoundProfile.curve(JsonParser.parseString("\"x\"")));
		assertNull(VehicleSoundProfile.curve(JsonParser.parseString("[]")));
	}

	@Test
	void readsTheBriefExample() {
		List<String> warnings = new ArrayList<>();
		VehicleSoundProfile p = VehicleSoundProfile.resolve("test_base", FILES, warnings::add);
		assertNotNull(p);
		assertTrue(warnings.isEmpty(), warnings.toString());
		assertEquals(40, p.cullDistance(), 1e-12);
		assertEquals(2, p.layers().size());
		Layer lap = p.layers().get(0);
		assertEquals("clapotis", lap.id());
		assertEquals(Kind.LOOP, lap.kind());
		assertEquals("waterline", lap.anchor());
		assertEquals(20, lap.fadeTicks());
		// volume: 0.5 x speed curve x rough curve
		assertEquals(0.5 * 0.6 * 1.0, lap.volume().value(in(0, 0, 0)), 1e-12);
		assertEquals(0.5 * 1.2 * 1.6, lap.volume().value(in(1, 0, 1)), 1e-12);
		assertEquals(0.5 * 0.9 * 1.3, lap.volume().value(in(0.5, 0, 0.5)), 1e-12);
		assertEquals(1.1, lap.pitch().value(in(1, 0, 0)), 1e-12);
		Layer creak = p.layers().get(1);
		assertEquals(Kind.RANDOM, creak.kind());
		assertEquals(60, creak.intervalMin());
		assertEquals(220, creak.intervalMax());
		assertArrayEquals(new double[] {3, 1, 8}, creak.spread(), 1e-12);
		assertEquals(0.15, creak.volume().jitter(), 1e-12);
		assertEquals(0.6 * 3 * 2, creak.rate().value(in(0, 1, 1)), 1e-12);
		assertTrue(creak.when().test(in(0.5, 0.5, 0)), "null conditions are either");
		assertNotNull(p.impact());
		assertEquals("bow", p.impact().anchor());
		assertEquals(0.1, p.impact().min(), 1e-12);
		assertFalse(p.silent());
	}

	@Test
	void includesAreRecursiveAndLaterLayersReplaceEarlierOnes() {
		List<String> warnings = new ArrayList<>();
		VehicleSoundProfile p = VehicleSoundProfile.resolve("test_navire", FILES, warnings::add);
		assertNotNull(p);
		// the included profile gives its layers only (its creak replaced by this profile's); its distance and its impact are
		// its own (team F's convention, docs/SONS_VEHICULES.md)
		assertEquals(VehicleSoundProfile.DEFAULT_CULL_DISTANCE, p.cullDistance(), 1e-12);
		assertNull(p.impact());
		assertEquals(List.of("clapotis", "vent", "craquement"), p.layers().stream().map(Layer::id).toList());
		Layer creak = p.layers().get(2);
		assertEquals("minecraft:block.wood.place", creak.sound());
		assertEquals(20, creak.intervalMin());
		assertEquals("hull", creak.anchor(), "default anchor");
		Layer wind = p.layers().get(1);
		assertEquals(Boolean.TRUE, wind.when().moving());
		assertFalse(wind.when().test(in(0, 0, 0)));
		assertTrue(wind.when().test(in(0.5, 0, 0)));
		// the missing include: a warning, nothing else
		assertEquals(1, warnings.size(), warnings.toString());
		assertTrue(warnings.get(0).contains("test_absent"));
	}

	@Test
	void cyclesAndDepthAreCut() {
		List<String> warnings = new ArrayList<>();
		VehicleSoundProfile p = VehicleSoundProfile.resolve("test_cycle_a", FILES, warnings::add);
		assertNotNull(p);
		assertEquals(List.of("b", "a"), p.layers().stream().map(Layer::id).toList());
		assertEquals(VehicleSoundProfile.DEFAULT_CULL_DISTANCE, p.cullDistance(), 1e-12, "b's distance is b's own");
		assertEquals(20, VehicleSoundProfile.resolve("test_cycle_b", FILES, w -> {
		}).cullDistance(), 1e-12);
		assertTrue(warnings.stream().anyMatch(w -> w.contains("circulaire")), warnings.toString());
		// a chain deeper than the limit stops there
		List<String> deep = new ArrayList<>();
		Function<String, JsonObject> chain = id -> {
			int n = Integer.parseInt(id.substring(1));
			return json("{\"include\": [\"p" + (n + 1) + "\"], \"layers\": [{\"id\": \"l" + n + "\", \"sound\": \"minecraft:a\"}]}");
		};
		VehicleSoundProfile d = VehicleSoundProfile.resolve("p0", chain, deep::add);
		assertEquals(VehicleSoundProfile.MAX_INCLUDE_DEPTH + 1, d.layers().size());
		assertTrue(deep.stream().anyMatch(w -> w.contains("trop profonds")));
	}

	@Test
	void absentOrBrokenProfilesNeverThrow() {
		List<String> warnings = new ArrayList<>();
		assertNull(VehicleSoundProfile.resolve("inexistant", FILES, warnings::add), "no profile: silence");
		assertNull(VehicleSoundProfile.resolve("x", id -> {
			throw new IllegalStateException("disque");
		}, warnings::add));
		VehicleSoundProfile p = VehicleSoundProfile.parse("casse", json("""
				{"cull_distance": "loin", "layers": [
				  1,
				  {"id": "sans_son"},
				  {"id": "jeton", "sound": "@inconnu"},
				  {"id": "boucle_surface", "kind": "loop", "sound": "@surface_step"},
				  {"id": "type", "kind": "rebond", "sound": "minecraft:a"},
				  {"id": "ok", "sound": "@surface_step_heavy", "interval": [30, 10], "volume": {"vitesse": [[0, 1]], "speed": "x"}},
				  {"id": "pas", "kind": "random", "sound": "@surface_step", "spread": [-1, 100, "z"], "fade_ticks": 9999}
				],
				"impact": {"sound": "@surface_step"}}"""), warnings::add);
		assertNotNull(p);
		assertEquals(VehicleSoundProfile.DEFAULT_CULL_DISTANCE, p.cullDistance(), 1e-12);
		assertEquals(List.of("ok", "pas"), p.layers().stream().map(Layer::id).toList());
		Layer ok = p.layers().get(0);
		assertEquals(Kind.RANDOM, ok.kind(), "an interval makes a random layer");
		assertTrue(ok.surfaceToken());
		assertEquals(10, ok.intervalMin());
		assertEquals(30, ok.intervalMax());
		assertEquals(1.0, ok.volume().value(in(1, 1, 1)), 1e-12, "unknown inputs and broken curves ignored");
		assertArrayEquals(new double[] {0, 64, 0}, p.layers().get(1).spread(), 1e-12);
		assertNull(p.impact());
		assertTrue(warnings.size() >= 8, warnings.toString());
		// empty: silent
		assertTrue(VehicleSoundProfile.parse("vide", json("{}"), w -> {
		}).silent());
	}

	@Test
	void whenConditions() {
		VehicleSoundProfile p = VehicleSoundProfile.parse("w", json("""
				{"layers": [{"id": "x", "sound": "minecraft:a",
				  "when": {"min_speed": 0.2, "max_speed": 0.8, "min_turn": 0.1, "accelerating": false}}]}"""), w -> {
				});
		VehicleSoundProfile.When when = p.layers().get(0).when();
		assertFalse(when.test(new Inputs(0.1, 0.5, -0.5, 0, true, false)));
		assertFalse(when.test(new Inputs(0.9, 0.5, -0.5, 0, true, false)));
		assertFalse(when.test(new Inputs(0.5, 0.0, -0.5, 0, true, false)));
		assertFalse(when.test(new Inputs(0.5, 0.5, 0.5, 0, true, true)));
		assertTrue(when.test(new Inputs(0.5, 0.5, -0.5, 0, true, false)));
		// "accelerating": false is slowing down, not merely "not accelerating": a cruising vehicle matches neither
		assertFalse(when.test(new Inputs(0.5, 0.5, 0, 0, true, false)), "cruising is not slowing down");
		assertTrue(new Inputs(0.5, 0.5, -0.5, 0, true, false).slowingDown());
		VehicleSoundProfile.When up = VehicleSoundProfile.parse("u", json("""
				{"layers": [{"id": "x", "sound": "minecraft:a", "when": {"accelerating": true}}]}"""), w -> {
				}).layers().get(0).when();
		assertTrue(up.test(new Inputs(0.5, 0, 0.5, 0, true, true)));
		assertFalse(up.test(new Inputs(0.5, 0, 0, 0, true, false)));
		assertFalse(up.test(new Inputs(0.5, 0, -0.5, 0, true, false)));
	}
}
