package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Random;
import java.util.Set;
import java.util.function.Function;
import java.util.stream.Stream;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * 1.42.0: the real profiles of {@code assets/medievalships/vehicles/sounds} (team F) read by the engine's own reader
 * ({@link VehicleSoundProfile}) without a single warning, their sounds known to sounds.json, their anchors known, every
 * ship's assigned profile present, and each profile played for a while through {@link VehicleSoundMixer} (never two
 * instances of a loop, the isolated sounds at a bearable rate).
 */
class VehicleSoundEngineProfilesTest {
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final Path DIR = ASSETS.resolve("vehicles/sounds");
	private static final Set<String> ANCHORS = Set.of("hull", "mast", "sail", "engine", "waterline", "rudder", "bow", "stern", "chimney", "horse",
			"hooves", "wheels_front", "wheels_rear", "axle", "body", "roof", "lanterns", "luggage", "fabric", "crystals");

	private static final Function<String, JsonObject> FILES = id -> {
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

	private static List<String> ids() throws IOException {
		if (!Files.isDirectory(DIR)) {
			return List.of();
		}
		try (Stream<Path> s = Files.list(DIR)) {
			return s.map(p -> p.getFileName().toString()).filter(n -> n.endsWith(".json")).map(n -> n.substring(0, n.length() - 5)).sorted().toList();
		}
	}

	private static Set<String> events() throws IOException {
		try (Reader r = Files.newBufferedReader(ASSETS.resolve("sounds.json"), StandardCharsets.UTF_8)) {
			return new HashSet<>(JsonParser.parseReader(r).getAsJsonObject().keySet());
		}
	}

	@Test
	void everyProfileReadsWithoutWarning() throws IOException {
		List<String> ids = ids();
		if (ids.isEmpty()) {
			return; // no profile yet: the engine is silent (nothing to check)
		}
		Set<String> events = events();
		for (String id : ids) {
			List<String> warnings = new ArrayList<>();
			VehicleSoundProfile p = VehicleSoundProfile.resolve(id, FILES, warnings::add);
			assertNotNull(p, id);
			assertTrue(warnings.isEmpty(), id + ": " + warnings);
			assertTrue(!p.layers().isEmpty(), id + " has layers");
			assertTrue(p.cullDistance() >= 16 && p.cullDistance() <= 128, id + " distance " + p.cullDistance());
			assertNotNull(p.impact(), id + " impact (each profile gives its own)");
			Set<String> layerIds = new HashSet<>();
			for (VehicleSoundProfile.Layer l : p.layers()) {
				assertTrue(layerIds.add(l.id()), id + ": layer " + l.id() + " twice");
				assertTrue(ANCHORS.contains(l.anchor()), id + ": unknown anchor " + l.anchor());
				if (!l.surfaceToken()) {
					checkEvent(id, l.sound(), events);
				}
			}
			checkEvent(id, p.impact().sound(), events);
			assertTrue(ANCHORS.contains(p.impact().anchor()), id + ": impact anchor " + p.impact().anchor());
		}
	}

	private static void checkEvent(String profile, String sound, Set<String> events) {
		if (sound.startsWith("medievalships:")) {
			assertTrue(events.contains(sound.substring("medievalships:".length())), profile + ": " + sound + " missing from sounds.json");
		} else {
			assertTrue(sound.startsWith("minecraft:"), profile + ": " + sound);
		}
	}

	@Test
	void everyShipHasItsProfile() throws IOException {
		if (ids().isEmpty()) {
			return;
		}
		for (ShipType t : Ships.ALL) {
			String id = ShipVehicleInfo.soundProfile(t);
			assertTrue(Files.isRegularFile(DIR.resolve(id + ".json")), t.id() + " -> " + id);
		}
	}

	@Test
	void profilesPlayWithoutDoubledLoopsAndAtABearableRate() throws IOException {
		for (String id : ids()) {
			VehicleSoundProfile p = VehicleSoundProfile.resolve(id, FILES, w -> {
			});
			VehicleSoundMixer m = new VehicleSoundMixer(p, new Random(id.hashCode()));
			VehicleSoundMixerTest.Recorder out = new VehicleSoundMixerTest.Recorder();
			double top = 0.4;
			int minutes = 0;
			// stopped 1 min, accelerating, cruising 3 min, turning, slowing down, stopped
			for (int t = 0; t < 20 * 60 * 8; t++) {
				double phase = t / (20.0 * 60);
				double speed = phase < 1 ? 0 : phase < 1.5 ? (phase - 1) * 2 * top : phase < 6 ? top : phase < 7 ? (7 - phase) * top : 0;
				double turn = phase > 4 && phase < 5 ? 3 : 0;
				m.tick(speed, top, turn, 0.2, new float[] {0f, -1f}, 1, out);
				for (VehicleSoundProfile.Layer l : p.layers()) {
					if (l.kind() == VehicleSoundProfile.Kind.LOOP) {
						assertTrue(out.live(l.id()) <= 1, id + ": two instances of " + l.id());
					}
				}
				if (t % 1200 == 0) {
					minutes++;
				}
			}
			// isolated sounds (hooves and oars excepted, they follow the gait): never a racket
			long others = out.once.stream().filter(s -> !s.startsWith("@") && !s.contains("oar.stroke") && !s.contains("horse_gallop")).count();
			assertTrue(others / (double) minutes < 150, id + ": " + others + " isolated sounds in " + minutes + " min");
			m.close(out);
			assertEquals(0, m.liveLoops());
		}
	}
}
