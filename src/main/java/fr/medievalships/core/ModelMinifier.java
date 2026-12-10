package fr.medievalships.core;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.stream.Stream;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.google.gson.JsonPrimitive;

/**
 * 1.49.0 (team O1): the Blockbench models of the jar made lighter at build time ({@code processResources}, see
 * {@code build.gradle}), with nothing the game reads changed. The repository's {@code .bbmodel} files (and their copies under
 * {@code blockbench/}) stay complete, to be opened in Blockbench; a resource pack's own {@code .bbmodel} is read as before.
 * <ul>
 * <li>the fields Blockbench keeps for its editor and that no code of the mod reads are left out ({@link #ELEMENT_DROP},
 * {@link #GROUP_DROP}, {@link #TEXTURE_DROP}, {@link #KEYFRAME_DROP}: the guard of {@code ModelMinifierTest} fails if a
 * source of the mod ever names one of them);</li>
 * <li>the uuids of the elements and groups (36 random characters each, written twice: the element and its place in the
 * outliner) are replaced by short ids, the same id for the same uuid wherever it is used (outliner, animators), so that
 * every lookup by uuid finds the same element or group as before;</li>
 * <li>the JSON is written without spaces, every number written exactly as in the file (the same text, so the same float).</li>
 * </ul>
 * The elements, their order and count (a wreck's patch removes elements by index), the groups, the faces, the textures
 * (their names, sizes) and the animations are kept as they are. {@code ModelMinifierTest} checks, for every model of the
 * jar, that the model read from the minified file is the very same (bones, faces, uv, normals, animations, baked mesh).
 */
public final class ModelMinifier {
	/** Fields of an element that no code reads (Blockbench's editor state). */
	public static final Set<String> ELEMENT_DROP = Set.of("box_uv", "rescale", "locked", "render_order", "allow_mirror_modeling", "autouv", "color");
	/** Fields of a group of the outliner that no code reads. */
	public static final Set<String> GROUP_DROP = Set.of("color", "export", "mirror_uv", "isOpen", "locked", "autouv", "selected");
	/**
	 * Fields of a texture that no code reads (the game finds the textures by their names or by convention, never by these;
	 * the embedded image, {@code source}, was already emptied at packaging since 1.40.0).
	 */
	public static final Set<String> TEXTURE_DROP = Set.of("path", "folder", "namespace", "id", "group", "particle", "use_as_default", "layers_enabled",
			"sync_to_project", "render_mode", "render_sides", "frame_time", "frame_order_type", "frame_order", "frame_interpolate", "visible", "internal",
			"saved", "uuid", "relative_path", "source");
	/** Fields of an animation's keyframe that no code reads. */
	public static final Set<String> KEYFRAME_DROP = Set.of("uuid", "color");

	private ModelMinifier() {
	}

	/** The minified text of a model's JSON text. */
	public static String minify(String json) {
		JsonObject root = JsonParser.parseString(json).getAsJsonObject();
		minify(root);
		return write(root);
	}

	/** Minifies a parsed model in place (see the class), and returns it. */
	public static JsonObject minify(JsonObject root) {
		JsonArray elements = array(root, "elements");
		JsonArray outliner = array(root, "outliner");
		JsonArray animations = array(root, "animations");
		// the uuids of the elements and groups, and the strings found where a uuid is expected that are none of them (a
		// dangling reference stays as it is: no new id may be equal to it)
		Set<String> elementUuids = new HashSet<>(), groupUuids = new HashSet<>();
		if (elements != null) {
			for (JsonElement e : elements) {
				String u = uuid(e);
				if (u != null) {
					elementUuids.add(u);
				}
			}
		}
		if (outliner != null) {
			collectGroups(outliner, groupUuids);
		}
		Set<String> kept = new HashSet<>();
		if (outliner != null) {
			collectRefs(outliner, elementUuids, groupUuids, kept);
		}
		if (animations != null) {
			for (JsonElement a : animations) {
				JsonObject animators = a.isJsonObject() ? object(a.getAsJsonObject(), "animators") : null;
				if (animators != null) {
					for (String key : animators.keySet()) {
						if (!groupUuids.contains(key)) {
							kept.add(key);
						}
					}
				}
			}
		}
		Map<String, String> ids = new HashMap<>();
		int[] next = {0};
		if (elements != null) {
			for (JsonElement e : elements) {
				if (!e.isJsonObject()) {
					continue;
				}
				JsonObject o = e.getAsJsonObject();
				String u = uuid(e);
				if (u != null) {
					o.addProperty("uuid", id(u, ids, kept, next));
				}
				for (String k : ELEMENT_DROP) {
					o.remove(k);
				}
			}
		}
		if (outliner != null) {
			groups(outliner, elementUuids, groupUuids, ids, kept, next);
		}
		JsonArray textures = array(root, "textures");
		if (textures != null) {
			for (JsonElement t : textures) {
				if (t.isJsonObject()) {
					for (String k : TEXTURE_DROP) {
						t.getAsJsonObject().remove(k);
					}
				}
			}
		}
		if (animations != null) {
			for (JsonElement a : animations) {
				JsonObject animators = a.isJsonObject() ? object(a.getAsJsonObject(), "animators") : null;
				if (animators == null) {
					continue;
				}
				// the animators keyed by a group's uuid get its new id (a key that is no group's uuid is kept: it falls back to
				// the animator's name, or is its own name, exactly as before); their order is kept
				JsonObject renamed = new JsonObject();
				for (Map.Entry<String, JsonElement> e : animators.entrySet()) {
					String key = groupUuids.contains(e.getKey()) ? id(e.getKey(), ids, kept, next) : e.getKey();
					JsonElement an = e.getValue();
					JsonArray keyframes = an.isJsonObject() ? array(an.getAsJsonObject(), "keyframes") : null;
					if (keyframes != null) {
						for (JsonElement kf : keyframes) {
							if (kf.isJsonObject()) {
								for (String k : KEYFRAME_DROP) {
									kf.getAsJsonObject().remove(k);
								}
							}
						}
					}
					renamed.add(key, an);
				}
				a.getAsJsonObject().add("animators", renamed);
			}
		}
		return root;
	}

	/** The new id of a uuid: the same one each time it is met, never one of the strings kept as they are. */
	private static String id(String uuid, Map<String, String> ids, Set<String> kept, int[] next) {
		String id = ids.get(uuid);
		if (id == null) {
			do {
				id = Integer.toString(next[0]++, Character.MAX_RADIX);
			} while (kept.contains(id));
			ids.put(uuid, id);
		}
		return id;
	}

	private static void groups(JsonArray children, Set<String> elementUuids, Set<String> groupUuids, Map<String, String> ids, Set<String> kept,
			int[] next) {
		for (int i = 0; i < children.size(); i++) {
			JsonElement c = children.get(i);
			if (c.isJsonObject()) {
				JsonObject g = c.getAsJsonObject();
				String u = uuid(c);
				if (u != null) {
					g.addProperty("uuid", id(u, ids, kept, next));
				}
				for (String k : GROUP_DROP) {
					g.remove(k);
				}
				JsonArray kids = array(g, "children");
				if (kids != null) {
					groups(kids, elementUuids, groupUuids, ids, kept, next);
				}
			} else if (c.isJsonPrimitive() && c.getAsJsonPrimitive().isString()) {
				// a reference to an element (or to anything that has a uuid: the same new id); a dangling one is kept
				String s = c.getAsString();
				if (elementUuids.contains(s) || groupUuids.contains(s)) {
					children.set(i, new JsonPrimitive(id(s, ids, kept, next)));
				}
			}
		}
	}

	private static void collectGroups(JsonArray children, Set<String> out) {
		for (JsonElement c : children) {
			if (c.isJsonObject()) {
				String u = uuid(c);
				if (u != null) {
					out.add(u);
				}
				JsonArray kids = array(c.getAsJsonObject(), "children");
				if (kids != null) {
					collectGroups(kids, out);
				}
			}
		}
	}

	/** The outliner's references that are no element's nor group's uuid: kept as they are. */
	private static void collectRefs(JsonArray children, Set<String> elementUuids, Set<String> groupUuids, Set<String> kept) {
		for (JsonElement c : children) {
			if (c.isJsonObject()) {
				JsonArray kids = array(c.getAsJsonObject(), "children");
				if (kids != null) {
					collectRefs(kids, elementUuids, groupUuids, kept);
				}
			} else if (c.isJsonPrimitive() && c.getAsJsonPrimitive().isString()) {
				String s = c.getAsString();
				if (!elementUuids.contains(s) && !groupUuids.contains(s)) {
					kept.add(s);
				}
			}
		}
	}

	private static String uuid(JsonElement e) {
		if (!e.isJsonObject()) {
			return null;
		}
		JsonElement u = e.getAsJsonObject().get("uuid");
		return u != null && u.isJsonPrimitive() ? u.getAsString() : null;
	}

	private static JsonArray array(JsonObject o, String key) {
		JsonElement e = o.get(key);
		return e != null && e.isJsonArray() ? e.getAsJsonArray() : null;
	}

	private static JsonObject object(JsonObject o, String key) {
		JsonElement e = o.get(key);
		return e != null && e.isJsonObject() ? e.getAsJsonObject() : null;
	}

	/** Writes compact JSON: no spaces, the nulls kept ({@code "texture": null} is a hole), every number as it was read. */
	private static final Gson WRITER = new GsonBuilder().serializeNulls().disableHtmlEscaping().create();

	/** Compact JSON (no spaces), numbers written exactly as read, nulls kept. */
	public static String write(JsonElement e) {
		return WRITER.toJson(e);
	}

	/**
	 * Minifies every {@code .bbmodel} under a folder in place (the build's processed resources), and returns {files, bytes
	 * before, bytes after}.
	 */
	public static long[] minifyTree(Path dir) throws IOException {
		long[] stats = new long[3];
		List<Path> files;
		try (Stream<Path> s = Files.walk(dir)) {
			files = s.filter(p -> p.toString().endsWith(".bbmodel") && Files.isRegularFile(p)).sorted().toList();
		}
		for (Path p : files) {
			byte[] raw = Files.readAllBytes(p);
			byte[] out = minify(new String(raw, StandardCharsets.UTF_8)).getBytes(StandardCharsets.UTF_8);
			Files.write(p, out);
			stats[0]++;
			stats[1] += raw.length;
			stats[2] += out.length;
		}
		return stats;
	}
}
