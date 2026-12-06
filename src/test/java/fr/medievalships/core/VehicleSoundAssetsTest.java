package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assertions.fail;

import java.io.IOException;
import java.io.InputStream;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.stream.Stream;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * 1.42.0: the resources of the vehicle sounds (synthesised by {@code tools/audio/vehicle_sounds.py}) and the sound
 * profiles the client sound engine reads ({@code assets/medievalships/vehicles/sounds/<id>.json}, written by
 * {@code tools/audio/vehicle_profiles.py}): every Ogg file sounds.json names exists and is a mono Vorbis stream, every
 * vehicle event has its subtitles, every profile is valid JSON with the fields of the format, and the caravans follow the
 * 1.42.0 gears (driver and lantern events, wheel loops by speed band, no hoof layer). The full validator is
 * {@code tools/audio/check_profiles.py}.
 */
public class VehicleSoundAssetsTest {
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final List<String> PROFILES = List.of("navire_petit", "navire_moyen", "navire_grand", "navire_vapeur",
			"navire_fantome", "dirigeable_vapeur", "dirigeable_cristal", "montgolfiere", "leviathan", "nautilus", "caravane_base",
			"caravane_bois", "caravane_magique", "caravane_vapeur", "caravane_ruines", "caravane_dragon");
	private static final Set<String> TOKENS = Set.of("@surface_step", "@surface_step_heavy");

	private static JsonObject read(Path p) throws IOException {
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}

	private static JsonObject sounds() throws IOException {
		return read(ASSETS.resolve("sounds.json"));
	}

	/** Channel count from the Vorbis identification header of the first Ogg page, or -1 when it is not Ogg Vorbis. */
	private static int vorbisChannels(Path p) throws IOException {
		byte[] head = new byte[512];
		int n;
		try (InputStream in = Files.newInputStream(p)) {
			n = in.readNBytes(head, 0, head.length);
		}
		if (n < 64 || head[0] != 'O' || head[1] != 'g' || head[2] != 'g' || head[3] != 'S') {
			return -1;
		}
		int off = 27 + (head[26] & 0xff);
		if (head[off] != 1 || !new String(head, off + 1, 6, StandardCharsets.US_ASCII).equals("vorbis")) {
			return -1;
		}
		return head[off + 11] & 0xff;
	}

	@Test
	void everyOggFileOfSoundsJsonExistsAndIsMono() throws IOException {
		JsonObject sounds = sounds();
		int files = 0;
		for (String key : sounds.keySet()) {
			for (JsonElement e : sounds.getAsJsonObject(key).getAsJsonArray("sounds")) {
				String name;
				if (e.isJsonPrimitive()) {
					name = e.getAsString();
				} else {
					JsonObject o = e.getAsJsonObject();
					if (o.has("type") && o.get("type").getAsString().equals("event")) {
						continue;
					}
					name = o.get("name").getAsString();
				}
				String ns = name.contains(":") ? name.substring(0, name.indexOf(':')) : "minecraft";
				String path = name.substring(name.indexOf(':') + 1);
				Path ogg = Path.of("src/main/resources/assets", ns, "sounds", path + ".ogg");
				assertTrue(Files.isRegularFile(ogg), key + ": missing " + ogg);
				assertEquals(1, vorbisChannels(ogg), ogg + " must be a mono Ogg Vorbis file (positional sound)");
				files++;
			}
		}
		assertTrue(files >= 200, "the vehicle sounds have hundreds of variants (" + files + ")");
	}

	@Test
	void vehicleEventsHaveVariantsSubtitlesAndStayInBudget() throws IOException {
		JsonObject sounds = sounds();
		JsonObject fr = read(ASSETS.resolve("lang/fr_fr.json"));
		JsonObject en = read(ASSETS.resolve("lang/en_us.json"));
		int events = 0;
		for (String key : sounds.keySet()) {
			if (!key.startsWith("vehicle.")) {
				continue;
			}
			events++;
			JsonObject ev = sounds.getAsJsonObject(key);
			String sub = ev.get("subtitle").getAsString();
			assertEquals("subtitles.medievalships." + key, sub);
			assertTrue(fr.has(sub) && en.has(sub), "subtitle " + sub + " in fr_fr and en_us");
			int own = 0;
			for (JsonElement e : ev.getAsJsonArray("sounds")) {
				if (e.isJsonPrimitive() || !e.getAsJsonObject().has("type")) {
					own++;
				}
			}
			assertTrue(own == 0 || (own >= 3 && own <= 6), key + ": 3 to 6 variants (" + own + ")");
		}
		assertTrue(events >= 60, "vehicle events (" + events + ")");
		long size;
		try (Stream<Path> s = Files.walk(ASSETS.resolve("sounds/vehicle"))) {
			size = s.filter(Files::isRegularFile).mapToLong(p -> p.toFile().length()).sum();
		}
		assertTrue(size <= 8L * 1024 * 1024, "vehicle sounds within 8 MB (" + size + " bytes)");
	}

	@Test
	void profilesAreValidJsonWithTheRequiredFields() throws IOException {
		JsonObject sounds = sounds();
		for (String id : PROFILES) {
			Path p = ASSETS.resolve("vehicles/sounds/" + id + ".json");
			assertTrue(Files.isRegularFile(p), "profile " + id);
			JsonObject profile = read(p);
			assertTrue(profile.has("cull_distance") && profile.get("cull_distance").getAsDouble() > 0, id + ": cull_distance");
			assertTrue(profile.has("layers") && profile.get("layers").isJsonArray(), id + ": layers");
			if (profile.has("include")) {
				for (JsonElement inc : profile.getAsJsonArray("include")) {
					assertTrue(Files.isRegularFile(ASSETS.resolve("vehicles/sounds/" + inc.getAsString() + ".json")),
							id + ": include " + inc);
				}
			}
			Set<String> ids = new HashSet<>();
			for (JsonElement le : resolvedLayers(id)) {
				JsonObject layer = le.getAsJsonObject();
				String lid = layer.get("id").getAsString();
				assertTrue(ids.add(lid), id + ": duplicate layer id " + lid);
				String kind = layer.get("kind").getAsString();
				assertTrue(kind.equals("loop") || kind.equals("random"), id + "/" + lid + ": kind");
				assertSoundKnown(sounds, id + "/" + lid, layer.get("sound").getAsString());
				assertFalse(layer.get("anchor").getAsString().isEmpty(), id + "/" + lid + ": anchor");
				assertTrue(layer.getAsJsonObject("volume").has("base"), id + "/" + lid + ": volume.base");
				if (kind.equals("random")) {
					JsonArray iv = layer.getAsJsonArray("interval");
					assertEquals(2, iv.size(), id + "/" + lid + ": interval");
					assertTrue(iv.get(0).getAsInt() >= 1 && iv.get(0).getAsInt() <= iv.get(1).getAsInt(), id + "/" + lid);
				} else {
					assertTrue(layer.has("fade_ticks"), id + "/" + lid + ": fade_ticks");
				}
			}
			assertFalse(ids.isEmpty(), id + ": at least one layer");
			JsonObject impact = profile.getAsJsonObject("impact");
			assertSoundKnown(sounds, id + "/impact", impact.get("sound").getAsString());
			assertTrue(impact.has("anchor") && impact.has("min"), id + ": impact anchor and min");
		}
	}

	/** The driver's reactions (played by the caravan code at a change of speed), the lanterns, the gravel, the wheels by gait. */
	@Test
	void driverLanternAndGaitEventsExist() throws IOException {
		JsonObject sounds = sounds();
		for (String key : List.of("vehicle.driver.click", "vehicle.driver.kiss", "vehicle.driver.rein_snap", "vehicle.driver.whistle",
				"vehicle.driver.whoa")) {
			assertTrue(sounds.has(key), key);
			int own = sounds.getAsJsonObject(key).getAsJsonArray("sounds").size();
			assertTrue(own >= 4 && own <= 6, key + ": 4 to 6 variants (" + own + ")");
		}
		for (String key : List.of("vehicle.lantern.clink", "vehicle.lantern.chain", "vehicle.lantern.flame", "vehicle.caravan.gravel",
				"vehicle.caravan.wheels_slow_loop", "vehicle.caravan.wheels_medium_loop", "vehicle.caravan.wheels_fast_loop",
				"vehicle.caravan.horse_snort")) {
			assertTrue(sounds.has(key), key);
		}
	}

	/**
	 * 1.42.0 caravans: no hoof layer (the caravan code plays the steps at each animated hoof contact), wheel loops gated by
	 * speed bands covering walk, trot and gallop, the lanterns at their anchor.
	 */
	@Test
	void caravanProfilesFollowTheGearsAndLeaveTheHoovesToTheCode() throws IOException {
		for (String id : PROFILES) {
			if (!id.startsWith("caravane")) {
				continue;
			}
			JsonArray layers = resolvedLayers(id);
			List<double[]> bands = new ArrayList<>();
			Set<String> lanterns = new HashSet<>();
			for (JsonElement le : layers) {
				JsonObject l = le.getAsJsonObject();
				String sound = l.get("sound").getAsString();
				String kind = l.get("kind").getAsString();
				String anchor = l.get("anchor").getAsString();
				if (kind.equals("random")) {
					assertFalse(sound.equals("@surface_step") || anchor.equals("hooves") || sound.endsWith("horse.gallop")
							|| sound.endsWith("horse_gallop"), id + "/" + l.get("id").getAsString() + ": no hoof layer in a profile");
				}
				if (kind.equals("loop") && sound.startsWith("medievalships:vehicle.caravan.wheels_")) {
					JsonObject w = l.has("when") ? l.getAsJsonObject("when") : new JsonObject();
					double lo = w.has("min_speed") && !w.get("min_speed").isJsonNull() ? w.get("min_speed").getAsDouble() : 0;
					double hi = w.has("max_speed") && !w.get("max_speed").isJsonNull() ? w.get("max_speed").getAsDouble() : 1;
					bands.add(new double[] {lo, hi});
				}
				if (sound.startsWith("medievalships:vehicle.lantern.") && anchor.equals("lanterns")) {
					lanterns.add(sound.substring("medievalships:vehicle.lantern.".length()));
				}
			}
			assertTrue(bands.size() >= 3, id + ": three wheel loops (walk, trot, gallop)");
			for (int x = 3; x <= 100; x++) {
				double s = x / 100.0;
				assertTrue(bands.stream().anyMatch(b -> b[0] <= s && s <= b[1]), id + ": a wheel loop at speed " + s);
			}
			assertEquals(Set.of("clink", "chain", "flame"), lanterns, id + ": lantern layers at the lanterns anchor");
		}
	}

	private static void assertSoundKnown(JsonObject sounds, String where, String sound) {
		if (TOKENS.contains(sound) || sound.startsWith("minecraft:")) {
			return;
		}
		if (!sound.startsWith("medievalships:") || !sounds.has(sound.substring("medievalships:".length()))) {
			fail(where + ": sound " + sound + " is not an event of sounds.json");
		}
	}

	/** The layers of a profile and of the profiles it includes (recursively; a cycle fails the test). */
	private static JsonArray resolvedLayers(String id) throws IOException {
		JsonArray out = new JsonArray();
		Deque<String> stack = new ArrayDeque<>();
		collect(id, stack, out);
		return out;
	}

	private static void collect(String id, Deque<String> stack, JsonArray out) throws IOException {
		assertFalse(stack.contains(id), "include cycle through " + id);
		stack.push(id);
		JsonObject p = read(ASSETS.resolve("vehicles/sounds/" + id + ".json"));
		if (p.has("include")) {
			for (JsonElement inc : p.getAsJsonArray("include")) {
				collect(inc.getAsString(), stack, out);
			}
		}
		out.addAll(p.getAsJsonArray("layers"));
		stack.pop();
	}
}
