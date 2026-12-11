package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assertions.fail;

import java.io.StringReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Stream;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.ModelMinifier;
import fr.medievalships.core.ShipBoats;
import fr.medievalships.core.WreckPatch;
import fr.medievalships.core.WreckTypes;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;

/**
 * 1.49.0 (team O1): the models of the jar are minified at build time ({@link ModelMinifier}, {@code processResources}); every
 * one of them must be read exactly as before. For each {@code .bbmodel} of the resources, as the jar had it until 1.48.1 (the
 * embedded texture emptied) and minified: the same JSON but for the fields left out and the uuids renamed one for one, and
 * the same model read from it (bones, faces with their corners, uv, normals and flags, animations, the baked mesh, every quad
 * a full render emits), also through the caravans' preparation, the armours' pans, the ships' boat splits and the wrecks'
 * patches. And a guard: no source of the mod reads a field the minifier leaves out.
 */
class ModelMinifierTest {
	private static final Path RESOURCES = Path.of("src/main/resources");
	private static final Path MODELS = RESOURCES.resolve("assets/medievalships/models/entity");

	/** The text of a model as the jar had it before 1.49.0 (build.gradle's filter of the embedded textures). */
	static String jarText(Path p) throws Exception {
		String t = Files.readString(p, StandardCharsets.UTF_8);
		return t.replaceAll("\"source\"\\s*:\\s*\"data:image/[^\"]*\"", "\"source\": \"\"");
	}

	static List<Path> models() throws Exception {
		try (Stream<Path> s = Files.walk(RESOURCES)) {
			return s.filter(p -> p.toString().endsWith(".bbmodel")).sorted().toList();
		}
	}

	// ------------------------------------------------------------------ the JSON: only the fields left out and the uuids differ

	/**
	 * Walks the original and the minified JSON together: every field of the minified one is in the original with the same
	 * value (numbers and strings by their text), every field of the original missing from the minified one is a field the
	 * minifier leaves out at that level, and the uuids (and the references to them) are renamed one for one.
	 */
	private static void sameBut(JsonElement a, JsonElement b, String level, Map<String, String> fwd, Map<String, String> back, String where) {
		if (a.isJsonPrimitive() || a.isJsonNull()) {
			assertEquals(a.isJsonNull(), b.isJsonNull(), where);
			if (a.isJsonPrimitive()) {
				assertTrue(b.isJsonPrimitive(), where);
				assertEquals(a.getAsJsonPrimitive().isNumber(), b.getAsJsonPrimitive().isNumber(), where);
				assertEquals(a.getAsJsonPrimitive().isBoolean(), b.getAsJsonPrimitive().isBoolean(), where);
				if (level.equals("uuid")) {
					bijection(a.getAsString(), b.getAsString(), fwd, back, where);
				} else {
					assertEquals(a.getAsString(), b.getAsString(), where);
				}
			}
			return;
		}
		if (a.isJsonArray()) {
			assertTrue(b.isJsonArray(), where);
			assertEquals(a.getAsJsonArray().size(), b.getAsJsonArray().size(), where);
			for (int i = 0; i < a.getAsJsonArray().size(); i++) {
				JsonElement x = a.getAsJsonArray().get(i), y = b.getAsJsonArray().get(i);
				String l = level;
				if (level.equals("children")) {
					l = x.isJsonObject() ? "group" : "uuid"; // a group, or the reference of an element
				}
				sameBut(x, y, l, fwd, back, where + "[" + i + "]");
			}
			return;
		}
		assertTrue(b.isJsonObject(), where);
		JsonObject o = a.getAsJsonObject(), m = b.getAsJsonObject();
		Set<String> drop = switch (level) {
			case "element" -> ModelMinifier.ELEMENT_DROP;
			case "group" -> ModelMinifier.GROUP_DROP;
			case "texture" -> ModelMinifier.TEXTURE_DROP;
			case "keyframe" -> ModelMinifier.KEYFRAME_DROP;
			default -> Set.of();
		};
		if (level.equals("animators")) {
			// keyed by the groups' uuids (renamed) or by anything else (kept); same order, same count
			List<String> ka = new ArrayList<>(o.keySet()), kb = new ArrayList<>(m.keySet());
			assertEquals(ka.size(), kb.size(), where);
			for (int i = 0; i < ka.size(); i++) {
				if (!ka.get(i).equals(kb.get(i))) {
					bijection(ka.get(i), kb.get(i), fwd, back, where + " animator key");
				}
				sameBut(o.get(ka.get(i)), m.get(kb.get(i)), "animator", fwd, back, where + "." + ka.get(i));
			}
			return;
		}
		for (String k : o.keySet()) {
			if (!m.has(k)) {
				assertTrue(drop.contains(k), where + ": " + k + " left out at the level " + level);
			}
		}
		List<String> km = new ArrayList<>(m.keySet());
		List<String> kept = new ArrayList<>(o.keySet());
		kept.removeIf(k -> !m.has(k));
		assertEquals(kept, km, where + ": the same fields in the same order");
		for (String k : km) {
			assertTrue(!drop.contains(k), where + ": " + k + " kept");
			String l = switch (level + "/" + k) {
				case "root/elements" -> "elements";
				case "root/outliner" -> "children";
				case "root/textures" -> "textures";
				case "root/animations" -> "animations";
				case "element/uuid", "group/uuid" -> "uuid";
				case "group/children" -> "children";
				case "animation/animators" -> "animators";
				case "animator/keyframes" -> "keyframes";
				default -> "value";
			};
			if (l.equals("elements")) {
				sameArray(o.get(k), m.get(k), "element", fwd, back, where + "." + k);
			} else if (l.equals("textures")) {
				sameArray(o.get(k), m.get(k), "texture", fwd, back, where + "." + k);
			} else if (l.equals("animations")) {
				sameArray(o.get(k), m.get(k), "animation", fwd, back, where + "." + k);
			} else if (l.equals("keyframes")) {
				sameArray(o.get(k), m.get(k), "keyframe", fwd, back, where + "." + k);
			} else {
				sameBut(o.get(k), m.get(k), l, fwd, back, where + "." + k);
			}
		}
	}

	private static void sameArray(JsonElement a, JsonElement b, String level, Map<String, String> fwd, Map<String, String> back, String where) {
		assertTrue(a.isJsonArray() && b.isJsonArray(), where);
		assertEquals(a.getAsJsonArray().size(), b.getAsJsonArray().size(), where);
		for (int i = 0; i < a.getAsJsonArray().size(); i++) {
			sameBut(a.getAsJsonArray().get(i), b.getAsJsonArray().get(i), level, fwd, back, where + "[" + i + "]");
		}
	}

	private static void bijection(String a, String b, Map<String, String> fwd, Map<String, String> back, String where) {
		String f = fwd.putIfAbsent(a, b), r = back.putIfAbsent(b, a);
		assertTrue(f == null || f.equals(b), where + ": " + a + " renamed twice");
		assertTrue(r == null || r.equals(a), where + ": " + b + " given to two uuids");
	}

	// ------------------------------------------------------------------ the model read: the very same

	private static void sameModel(BbModel a, BbModel b, String what) {
		assertEquals(a.textureWidth, b.textureWidth, what);
		assertEquals(a.textureHeight, b.textureHeight, what);
		assertEquals(a.textureCount(), b.textureCount(), what);
		assertEquals(a.quadCount(), b.quadCount(), what);
		assertEquals(a.bones.size(), b.bones.size(), what);
		for (int i = 0; i < a.bones.size(); i++) {
			BbModel.Bone x = a.bones.get(i), y = b.bones.get(i);
			String w = what + " bone " + x.name;
			assertEquals(x.name, y.name, w);
			assertEquals(x.index, y.index, w);
			assertArrayEquals(x.origin, y.origin, w);
			assertArrayEquals(x.rotation, y.rotation, w);
			assertEquals(x.parent == null ? -1 : x.parent.index, y.parent == null ? -1 : y.parent.index, w);
			assertEquals(x.fx, y.fx, w);
			assertEquals(x.animated, y.animated, w);
			assertEquals(x.track, y.track, w);
			assertEquals(x.children.size(), y.children.size(), w);
			for (int c = 0; c < x.children.size(); c++) {
				assertEquals(x.children.get(c).index, y.children.get(c).index, w);
			}
			assertEquals(x.quads.size(), y.quads.size(), w);
			for (int q = 0; q < x.quads.size(); q++) {
				BbModel.Quad p = x.quads.get(q), r = y.quads.get(q);
				assertArrayEquals(p.pos, r.pos, w + " quad " + q);
				assertArrayEquals(p.uv, r.uv, w + " quad " + q);
				assertArrayEquals(p.normal, r.normal, w + " quad " + q);
				assertEquals(p.glow, r.glow, w);
				assertEquals(p.lit, r.lit, w);
				assertEquals(p.twoSided, r.twoSided, w);
				assertEquals(p.texture, r.texture, w);
			}
		}
		assertEquals(a.roots().size(), b.roots().size(), what);
		for (int i = 0; i < a.roots().size(); i++) {
			assertEquals(a.roots().get(i).index, b.roots().get(i).index, what);
		}
		assertEquals(a.bonesByName.keySet(), b.bonesByName.keySet(), what);
		a.bonesByName.forEach((k, v) -> assertEquals(v.index, b.bonesByName.get(k).index, what + " " + k));
		assertEquals(a.animations.keySet(), b.animations.keySet(), what);
		for (String n : a.animations.keySet()) {
			BbModel.Animation x = a.animations.get(n), y = b.animations.get(n);
			assertEquals(x.length, y.length, what + " " + n);
			assertSame(x.loop, y.loop, what + " " + n);
			assertEquals(x.tracks.keySet(), y.tracks.keySet(), what + " " + n);
			for (String t : x.tracks.keySet()) {
				BbModel.Channel[] cx = x.tracks.get(t), cy = y.tracks.get(t);
				for (int c = 0; c < 3; c++) {
					if (cx[c] == null) {
						assertNull(cy[c], what);
						continue;
					}
					assertNotNull(cy[c], what);
					assertArrayEquals(cx[c].times, cy[c].times, what + " " + n + " " + t);
					assertArrayEquals(cx[c].interpolation, cy[c].interpolation, what + " " + n + " " + t);
					assertEquals(cx[c].values.length, cy[c].values.length, what);
					for (int k = 0; k < cx[c].values.length; k++) {
						assertArrayEquals(cx[c].values[k], cy[c].values[k], what + " " + n + " " + t);
					}
				}
			}
		}
		// the baked static mesh
		BbModel.StaticMesh ma = a.mesh(), mb = b.mesh();
		assertArrayEquals(ma.data, mb.data, what + " baked mesh");
		assertArrayEquals(ma.bounds, mb.bounds, what + " baked cells");
		assertArrayEquals(ma.ranges, mb.ranges, what + " baked runs");
		assertEquals(ma.perCell, mb.perCell, what);
		assertEquals(ma.cells, mb.cells, what);
		// every quad a full render emits, in order
		List<float[]> ea = emitted(a), eb = emitted(b);
		assertEquals(ea.size(), eb.size(), what + " quads drawn");
		for (int i = 0; i < ea.size(); i++) {
			assertArrayEquals(ea.get(i), eb.get(i), what + " quad drawn " + i);
		}
	}

	private static List<float[]> emitted(BbModel m) {
		List<float[]> out = new ArrayList<>();
		m.render(m.newPose(), new BbModel.QuadSink() {
			@Override
			public void quad(float[] p, float[] uv, float[] n, boolean glow) {
				quad(p, uv, n, glow, false, false);
			}

			@Override
			public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit, boolean twoSided) {
				float[] q = new float[24];
				System.arraycopy(p, 0, q, 0, 12);
				System.arraycopy(uv, 0, q, 12, 8);
				System.arraycopy(n, 0, q, 20, 3);
				q[23] = (glow ? 1 : 0) + (lit ? 2 : 0) + (twoSided ? 4 : 0);
				out.add(q);
			}
		});
		return out;
	}

	private static BbModel.Split boatSplit(String file) {
		String id = file.substring(0, file.length() - ".bbmodel".length());
		ShipBoats.Spec boat = ShipBoats.of(id);
		return boat == null || boat.splitParent() == null ? null : new BbModel.Split(boat.splitParent(), boat.bone(), ShipBoats.SPLIT_PREFIX, ShipBoats.SPLIT_KEEP);
	}

	// ------------------------------------------------------------------ the tests

	@Test
	void everyModelOfTheJarIsReadTheSameOnceMinified() throws Exception {
		List<Path> files = models();
		assertTrue(files.size() >= 300, "the models of the jar: " + files.size());
		long before = 0, after = 0;
		int caravans = 0, armours = 0, splits = 0;
		for (Path p : files) {
			String name = p.getFileName().toString();
			String jar = jarText(p);
			String min = ModelMinifier.minify(jar);
			before += jar.getBytes(StandardCharsets.UTF_8).length;
			after += min.getBytes(StandardCharsets.UTF_8).length;
			JsonObject ja = JsonParser.parseString(jar).getAsJsonObject(), jb = JsonParser.parseString(min).getAsJsonObject();
			sameBut(ja, jb, "root", new HashMap<>(), new HashMap<>(), name);
			assertEquals(min, ModelMinifier.minify(min), name + ": minifying again changes nothing");
			// read as the ships, props, doors and gangplanks are (with a ship's boat split when it has one)
			BbModel.Split split = boatSplit(name);
			splits += split == null ? 0 : 1;
			sameModel(new BbModel(new StringReader(jar), split), new BbModel(new StringReader(min), split), name);
			if (name.startsWith("caravane_armure_")) {
				// the armours: their pans of cloth read as bones of their own
				sameModel(new BbModel(JsonParser.parseString(jar).getAsJsonObject(), null, null, true),
						new BbModel(JsonParser.parseString(min).getAsJsonObject(), null, null, true), name + " (pans)");
				armours++;
			} else if (name.startsWith("caravane_")) {
				// the caravans: prepared (the procedural bones, the windows' groups) before they are read
				JsonObject pa = JsonParser.parseString(jar).getAsJsonObject(), pb = JsonParser.parseString(min).getAsJsonObject();
				assertEquals(CaravanRig.prepare(pa), CaravanRig.prepare(pb), name);
				assertEquals(CaravanShades.prepareWindows(pa), CaravanShades.prepareWindows(pb), name);
				sameModel(new BbModel(pa, null, null), new BbModel(pb, null, null), name + " (prepared)");
				caravans++;
			}
		}
		System.out.printf(java.util.Locale.ROOT, "models minified: %d files, %.1f MB -> %.1f MB (%d caravans, %d armours, %d boat splits)%n", files.size(),
				before / 1e6, after / 1e6, caravans, armours, splits);
		assertTrue(caravans >= 10 && armours >= 10 && splits >= 1, "the caravans, armours and splits are covered");
		assertTrue(after < before * 0.8, "the minified models are lighter: " + before + " -> " + after);
	}

	/** Every quad's uv and normal arrays, distinct instances counted. */
	private static long[] arrays(BbModel m) {
		Set<float[]> distinct = java.util.Collections.newSetFromMap(new java.util.IdentityHashMap<>());
		long quads = 0;
		for (BbModel.Bone b : m.bones) {
			for (BbModel.Quad q : b.quads) {
				distinct.add(q.uv);
				distinct.add(q.normal);
				quads++;
			}
		}
		return new long[] {quads * 2, distinct.size()};
	}

	@Test
	void sharingTheUvAndNormalArraysChangesNothing() throws Exception {
		// 1.49.0 (team O1): the faces with the same uv or normal share one array; read as until 1.48.1 (nothing shared) and
		// now, every model of the jar (as the game reads it: split, pans, prepared caravans) is the very same
		long arraysBefore = 0, arraysAfter = 0;
		try {
			for (Path p : models()) {
				String name = p.getFileName().toString();
				String jar = ModelMinifier.minify(jarText(p));
				BbModel.Split split = boatSplit(name);
				BbModel.shareArrays = false;
				BbModel plain = new BbModel(new StringReader(jar), split);
				BbModel.shareArrays = true;
				BbModel shared = new BbModel(new StringReader(jar), split);
				sameModel(plain, shared, name + " (arrays shared)");
				arraysBefore += arrays(plain)[1];
				arraysAfter += arrays(shared)[1];
				if (name.startsWith("caravane_armure_")) {
					BbModel.shareArrays = false;
					BbModel a = new BbModel(JsonParser.parseString(jar).getAsJsonObject(), null, null, true);
					BbModel.shareArrays = true;
					sameModel(a, new BbModel(JsonParser.parseString(jar).getAsJsonObject(), null, null, true), name + " (pans, arrays shared)");
				} else if (name.startsWith("caravane_")) {
					JsonObject pa = JsonParser.parseString(jar).getAsJsonObject(), pb = JsonParser.parseString(jar).getAsJsonObject();
					CaravanRig.prepare(pa);
					CaravanShades.prepareWindows(pa);
					CaravanRig.prepare(pb);
					CaravanShades.prepareWindows(pb);
					BbModel.shareArrays = false;
					BbModel a = new BbModel(pa, null, null);
					BbModel.shareArrays = true;
					sameModel(a, new BbModel(pb, null, null), name + " (prepared, arrays shared)");
				}
			}
		} finally {
			BbModel.shareArrays = true;
		}
		System.out.printf(java.util.Locale.ROOT, "uv and normal arrays: %d -> %d distinct%n", arraysBefore, arraysAfter);
		assertTrue(arraysAfter < arraysBefore * 0.5, "the arrays are shared: " + arraysBefore + " -> " + arraysAfter);
	}

	@Test
	void theCaravansDyeMasksAreTheSame() throws Exception {
		for (CaravanType t : CaravanType.ALL) {
			Path p = RESOURCES.resolve("assets/medievalships/" + t.modelPath());
			if (!Files.exists(p)) {
				continue;
			}
			String jar = jarText(p);
			JsonObject a = JsonParser.parseString(jar).getAsJsonObject(), b = JsonParser.parseString(ModelMinifier.minify(jar)).getAsJsonObject();
			CaravanDyeMask dm = new CaravanDyeMask(CaravanSpecs.get(t).dyeable());
			for (int tex = 0; tex < 3; tex++) {
				boolean[] ma = new boolean[256 * 256], mb = new boolean[256 * 256];
				assertEquals(dm.add(a, tex, ma, 256, 256), dm.add(b, tex, mb, 256, 256), t.id());
				assertArrayEquals(ma, mb, t.id() + " texture " + tex);
			}
		}
	}

	@Test
	void theWrecksPatchTheMinifiedShipsTheSame() throws Exception {
		int n = 0;
		for (WreckTypes.Ship s : WreckTypes.SHIPS) {
			Path patchFile = RESOURCES.resolve("assets/medievalships/" + s.patch());
			Path model = RESOURCES.resolve("assets/medievalships/" + s.model());
			if (!Files.exists(patchFile) || !Files.exists(model)) {
				continue;
			}
			JsonObject patch = JsonParser.parseString(Files.readString(patchFile)).getAsJsonObject();
			String jar = jarText(model);
			JsonObject a = WreckPatch.apply(JsonParser.parseString(jar).getAsJsonObject(), patch);
			JsonObject b = WreckPatch.apply(JsonParser.parseString(ModelMinifier.minify(jar)).getAsJsonObject(), patch);
			jar = null;
			sameModel(new BbModel(a, null, null), new BbModel(b, null, null), "wreck of " + s.id());
			n++;
		}
		assertTrue(n >= 10, "the wrecks: " + n);
	}

	@Test
	void uuidsAreRenamedOneForOneAndDanglingReferencesKept() {
		String json = """
				{"elements": [
				   {"uuid": "aaaa-1", "name": "a", "box_uv": false, "locked": true, "from": [0, 0, 0], "to": [1.50, 1, 1], "faces": {"north": {"uv": [0, 0, 1, 1], "texture": 0}, "south": {"uv": [0, 0, 1, 1], "texture": null}}},
				   {"uuid": "aaaa-1", "name": "twin", "from": [0, 0, 0], "to": [1, 1, 1], "faces": {}},
				   {"uuid": "bbbb-2", "name": "b", "from": [-0.0, 0, 0], "to": [1e-3, 1, 1], "faces": {}}],
				 "outliner": [{"name": "root", "uuid": "gggg-1", "isOpen": true, "visibility": true, "children": ["aaaa-1", "0", "bbbb-2", {"name": "sub", "uuid": "aaaa-1", "children": []}]}],
				 "textures": [{"name": "x.png", "uv_width": 64, "uv_height": 32, "relative_path": "../x.png", "uuid": "t"}],
				 "animations": [{"name": "an", "uuid": "keep-me", "animators": {"gggg-1": {"name": "root", "keyframes": [{"channel": "rotation", "time": 0, "uuid": "k", "color": -1, "data_points": [{"x": "1", "y": 0, "z": 0}]}]}, "0": {"keyframes": []}, "1": {"name": "x", "keyframes": []}}}]}
				""";
		String min = ModelMinifier.minify(json);
		JsonObject o = JsonParser.parseString(min).getAsJsonObject();
		var els = o.getAsJsonArray("elements");
		String a = els.get(0).getAsJsonObject().get("uuid").getAsString();
		assertEquals(a, els.get(1).getAsJsonObject().get("uuid").getAsString(), "the same uuid, the same id");
		String b = els.get(2).getAsJsonObject().get("uuid").getAsString();
		assertTrue(!a.equals(b) && a.length() <= 2 && b.length() <= 2, a + " " + b);
		assertTrue(!a.equals("0") && !b.equals("0") && !a.equals("1") && !b.equals("1"), "no new id equal to a string kept: " + a + " " + b);
		var children = o.getAsJsonArray("outliner").get(0).getAsJsonObject().getAsJsonArray("children");
		assertEquals(a, children.get(0).getAsString());
		assertEquals("0", children.get(1).getAsString(), "a dangling reference kept");
		assertEquals(b, children.get(2).getAsString());
		assertEquals(a, children.get(3).getAsJsonObject().get("uuid").getAsString(), "a group sharing an element's uuid: the same id");
		JsonObject root = o.getAsJsonArray("outliner").get(0).getAsJsonObject();
		assertTrue(!root.has("isOpen") && root.has("visibility"), root.toString());
		JsonObject animators = o.getAsJsonArray("animations").get(0).getAsJsonObject().getAsJsonObject("animators");
		assertEquals(List.of(root.get("uuid").getAsString(), "0", "1"), new ArrayList<>(animators.keySet()), "a group's uuid renamed, the other keys kept");
		assertEquals("keep-me", o.getAsJsonArray("animations").get(0).getAsJsonObject().get("uuid").getAsString());
		assertTrue(min.contains("\"texture\":null"), "the holes kept: " + min);
		assertTrue(min.contains("[1.50,1,1]") && min.contains("[-0.0,0,0]") && min.contains("1e-3"), "the numbers as written: " + min);
		assertTrue(!min.contains("relative_path") && !min.contains("box_uv") && !min.contains("\"color\"") && min.contains("uv_width"), min);
		// and the model read is the same
		sameModel(new BbModel(new StringReader(json)), new BbModel(new StringReader(min)), "sample");
	}

	/**
	 * The guard: the fields the minifier leaves out are read by no code of the mod (a new reader of one of them must be told
	 * of the minifier: take the field out of its lists). The unambiguous names must appear nowhere; the common ones only where
	 * they mean something else (another JSON, a command).
	 */
	@Test
	void noSourceReadsAFieldTheMinifierLeavesOut() throws Exception {
		Map<String, Set<String>> elsewhere = Map.of(
				"locked", Set.of("DoorAccess.java"), // a door's access keyword
				"path", Set.of("WreckPatch.java"), // the textures a wreck's patch adds
				"source", Set.of("WreckPatch.java"), // the patch's own field
				"id", Set.of("SiegeCommands.java", "DrawbridgeCommands.java", "VehicleSoundProfile.java", // command arguments, sound layers
						"MontureCommands.java", "MontureFiche.java"), // 1.50.0 (équipe F) : l'argument de /monture, la clé d'une fiche de monture
				"box_uv", Set.of("BedrockGeo.java")); // written (a Bedrock horse converted), never read
		Set<String> all = new java.util.TreeSet<>();
		all.addAll(ModelMinifier.ELEMENT_DROP);
		all.addAll(ModelMinifier.GROUP_DROP);
		all.addAll(ModelMinifier.TEXTURE_DROP);
		all.addAll(ModelMinifier.KEYFRAME_DROP);
		all.remove("uuid"); // the textures' and keyframes' uuids are left out; the elements' and groups' are renamed, not left out
		List<String> found = new ArrayList<>();
		for (String dir : List.of("src/main/java", "src/client/java", "src/gametest/java")) {
			try (Stream<Path> s = Files.walk(Path.of(dir))) {
				for (Path p : s.filter(f -> f.toString().endsWith(".java")).toList()) {
					String name = p.getFileName().toString();
					if (name.equals("ModelMinifier.java")) {
						continue;
					}
					String src = Files.readString(p);
					for (String k : all) {
						if (src.contains("\"" + k + "\"") && !elsewhere.getOrDefault(k, Set.of()).contains(name)) {
							found.add(name + " names \"" + k + "\"");
						}
					}
				}
			}
		}
		if (!found.isEmpty()) {
			fail("fields left out of the jar's models by ModelMinifier but named by the code (keep them in the minifier): " + found);
		}
	}
}
