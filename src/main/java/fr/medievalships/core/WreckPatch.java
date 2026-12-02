package fr.medievalships.core;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The geometric patch of a ship's wreck (1.38.0, {@code assets/medievalships/wreck/<ship>.patch.json}, written by
 * {@code tools/wreck/wrecklib.py}: the ONLY source of the wreck's geometry), and its application to the ship's own
 * Blockbench model (read as JSON, never copied into the mod a second time):
 *
 * <pre>
 * {"format": 1, "ship": "galleon", "source": "models/entity/galleon.bbmodel", "sourceElements": 6451, "sourceHash": "&lt;sha1&gt;",
 *  "remove": [[first, last], ...],        // ranges of element indices (inclusive) taken out of the ship's "elements"
 *  "add": [{element}, ...],              // whole Blockbench elements (from, to, origin, rotation, faces, name): the cut
 *                                        // pieces of the holed planks, the splinters, the moved parts, the details
 *  "groups": [{"name": "...", "origin": [x, y, z], "rotation": [x, y, z], "parent": -1, "elements": [indices into add]}, ...],
 *                                        // bones added at the root of the outliner (parent -1) or in an earlier added
 *                                        // bone: every added element is in exactly one of them
 *  "textures": [{"name": "wreck_details.png", "path": "textures/entity/wreck_details.png", "uv_width": 512, "uv_height": 512}],
 *                                        // appended to the ship's textures: an added face's "texture" index counts them
 *  "pose": {"roll": 14, "pitch": -2, "yaw": 0, "bury": 1.5, "offset": [0, 0, -12]},
 *  "tears": [{"texture": 0, "rect": [u0, v0, u1, v1], "amount": 0.4, "keep": [[u0, v0, u1, v1], ...]}, ...]}
 *                                                       // torn sails ({@link WreckTexture}); "keep" optional
 * </pre>
 *
 * The coordinates of the added elements and bones are Blockbench pixels of the ship's model space (the added elements
 * already carry their whole transform: their bone has no rotation unless it is a posed part, whose rotation about its
 * origin is the pose: a fallen mast, a lifted plank). The ship's animations are dropped (a wreck does not move but for
 * the bones of the decorations' animation contract, see {@code NecroRig}). {@link #apply} works on a parsed model and
 * returns it changed; {@code BbModel} then reads it like any model.
 */
public final class WreckPatch {
	/** The format this code reads. */
	public static final int FORMAT = 1;

	/**
	 * The resting pose of a wreck (applied by the renderer's matrix and by the collision boxes of the descriptor, computed
	 * the same way): model-local blocks (x = -bbX/16, y = bbY/16, z = -bbZ/16, the bow towards +z) turned by {@code roll}
	 * degrees about +z (the list to one side), then {@code pitch} about +x, then {@code yaw} about +y, then moved by
	 * {@code offset} and lowered by {@code bury} blocks (the keel under the anchor block's level). Right-handed rotations.
	 */
	public record Pose(double roll, double pitch, double yaw, double bury, double ox, double oy, double oz) {
		public static final Pose NONE = new Pose(0, 0, 0, 0, 0, 0, 0);

		/** A model-local point (blocks) in prop-local blocks (facing south): {x, y, z}. */
		public double[] apply(double x, double y, double z) {
			double r = Math.toRadians(roll), p = Math.toRadians(pitch), w = Math.toRadians(yaw);
			// about +z
			double x1 = x * Math.cos(r) - y * Math.sin(r), y1 = x * Math.sin(r) + y * Math.cos(r), z1 = z;
			// about +x
			double y2 = y1 * Math.cos(p) - z1 * Math.sin(p), z2 = y1 * Math.sin(p) + z1 * Math.cos(p), x2 = x1;
			// about +y
			double x3 = x2 * Math.cos(w) + z2 * Math.sin(w), z3 = -x2 * Math.sin(w) + z2 * Math.cos(w);
			return new double[] {x3 + ox, y2 + oy - bury, z3 + oz};
		}
	}

	private WreckPatch() {
	}

	/** Reads a patch from the class path ({@code /assets/medievalships/<path>}), or null when it is not there. */
	public static JsonObject read(String path) {
		try (InputStream in = WreckPatch.class.getResourceAsStream("/assets/medievalships/" + path)) {
			if (in == null) {
				return null;
			}
			try (Reader r = new InputStreamReader(in, StandardCharsets.UTF_8)) {
				return JsonParser.parseReader(r).getAsJsonObject();
			}
		} catch (Exception e) {
			return null;
		}
	}

	/** The pose of a patch ({@link Pose#NONE} when it has none). */
	public static Pose pose(JsonObject patch) {
		if (patch == null || !patch.has("pose") || !patch.get("pose").isJsonObject()) {
			return Pose.NONE;
		}
		JsonObject p = patch.getAsJsonObject("pose");
		double ox = 0, oy = 0, oz = 0;
		if (p.has("offset") && p.get("offset").isJsonArray() && p.getAsJsonArray("offset").size() == 3) {
			JsonArray o = p.getAsJsonArray("offset");
			ox = o.get(0).getAsDouble();
			oy = o.get(1).getAsDouble();
			oz = o.get(2).getAsDouble();
		}
		return new Pose(num(p, "roll"), num(p, "pitch"), num(p, "yaw"), num(p, "bury"), ox, oy, oz);
	}

	private static double num(JsonObject o, String k) {
		return o.has(k) && o.get(k).isJsonPrimitive() ? o.get(k).getAsDouble() : 0.0;
	}

	/**
	 * One torn area of a texture (texels, {@code u1}/{@code v1} exclusive) and how much of it is torn away (0-1). {@code keep}:
	 * the rectangles of the area that other faces of the wreck use (a plank or a banner that lies between two sails in the
	 * texture), never torn; null when there are none.
	 */
	public record Tear(int texture, int u0, int v0, int u1, int v1, double amount, int[][] keep) {
		public Tear(int texture, int u0, int v0, int u1, int v1, double amount) {
			this(texture, u0, v0, u1, v1, amount, null);
		}
	}

	/** The torn areas of a patch (none when it has none). */
	public static List<Tear> tears(JsonObject patch) {
		List<Tear> out = new ArrayList<>();
		if (patch == null || !patch.has("tears") || !patch.get("tears").isJsonArray()) {
			return out;
		}
		for (JsonElement e : patch.getAsJsonArray("tears")) {
			if (!e.isJsonObject()) {
				continue;
			}
			JsonObject o = e.getAsJsonObject();
			JsonArray r = o.has("rect") && o.get("rect").isJsonArray() ? o.getAsJsonArray("rect") : null;
			if (r == null || r.size() != 4) {
				continue;
			}
			int u0 = r.get(0).getAsInt(), v0 = r.get(1).getAsInt(), u1 = r.get(2).getAsInt(), v1 = r.get(3).getAsInt();
			int[][] keep = null;
			if (o.has("keep") && o.get("keep").isJsonArray()) {
				List<int[]> ps = new ArrayList<>();
				for (JsonElement pe : o.getAsJsonArray("keep")) {
					if (pe.isJsonArray() && pe.getAsJsonArray().size() == 4) {
						JsonArray pa = pe.getAsJsonArray();
						int a0 = pa.get(0).getAsInt(), b0 = pa.get(1).getAsInt(), a1 = pa.get(2).getAsInt(), b1 = pa.get(3).getAsInt();
						ps.add(new int[] {Math.min(a0, a1), Math.min(b0, b1), Math.max(a0, a1), Math.max(b0, b1)});
					}
				}
				keep = ps.toArray(new int[0][]);
			}
			out.add(new Tear(o.has("texture") ? o.get("texture").getAsInt() : 0, Math.min(u0, u1), Math.min(v0, v1), Math.max(u0, u1), Math.max(v0, v1),
					Math.max(0.0, Math.min(1.0, o.has("amount") ? o.get("amount").getAsDouble() : 0.4)), keep));
		}
		return out;
	}

	/** The paths ({@code textures/entity/...png}) of the textures a patch appends to the ship's, in order. */
	public static List<String> extraTextures(JsonObject patch) {
		List<String> out = new ArrayList<>();
		if (patch == null || !patch.has("textures") || !patch.get("textures").isJsonArray()) {
			return out;
		}
		for (JsonElement e : patch.getAsJsonArray("textures")) {
			JsonObject t = e.getAsJsonObject();
			String name = t.has("name") ? t.get("name").getAsString() : "wreck_details.png";
			out.add(t.has("path") ? t.get("path").getAsString() : "textures/entity/" + name);
		}
		return out;
	}

	/** The number of elements removed by a patch (its ranges summed). */
	public static int removedCount(JsonObject patch) {
		int n = 0;
		for (JsonElement e : patch.getAsJsonArray("remove")) {
			JsonArray r = e.getAsJsonArray();
			n += r.get(1).getAsInt() - r.get(0).getAsInt() + 1;
		}
		return n;
	}

	/**
	 * Applies a patch to a ship's parsed model, in place, and returns it: the removed elements taken out (of the element
	 * list and of the outliner), the added ones appended (uuid {@code wreck-<k>}), the added bones put in the outliner, the
	 * extra textures appended, the animations dropped.
	 *
	 * @throws IllegalArgumentException when the patch does not fit the model (another element count, an index out of range)
	 */
	public static JsonObject apply(JsonObject model, JsonObject patch) {
		JsonArray elements = model.getAsJsonArray("elements");
		int n = elements.size();
		if (patch.has("sourceElements") && patch.get("sourceElements").getAsInt() != n) {
			throw new IllegalArgumentException("patch made for " + patch.get("sourceElements").getAsInt() + " elements, the model has " + n);
		}
		boolean[] removed = new boolean[n];
		for (JsonElement e : patch.getAsJsonArray("remove")) {
			JsonArray r = e.getAsJsonArray();
			int a = r.get(0).getAsInt(), b = r.get(1).getAsInt();
			if (a < 0 || b >= n || a > b) {
				throw new IllegalArgumentException("removed range out of the model: " + a + "-" + b);
			}
			for (int i = a; i <= b; i++) {
				removed[i] = true;
			}
		}
		Set<String> gone = new HashSet<>();
		JsonArray kept = new JsonArray();
		for (int i = 0; i < n; i++) {
			JsonObject el = elements.get(i).getAsJsonObject();
			if (removed[i]) {
				if (el.has("uuid")) {
					gone.add(el.get("uuid").getAsString());
				}
			} else {
				kept.add(el);
			}
		}
		JsonArray add = patch.has("add") ? patch.getAsJsonArray("add") : new JsonArray();
		String[] uuids = new String[add.size()];
		for (int k = 0; k < add.size(); k++) {
			JsonObject el = add.get(k).getAsJsonObject().deepCopy();
			uuids[k] = "wreck-" + k;
			el.addProperty("uuid", uuids[k]);
			if (!el.has("type")) {
				el.addProperty("type", "cube");
			}
			if (!el.has("name")) {
				el.addProperty("name", "wreck_" + k);
			}
			kept.add(el);
		}
		model.add("elements", kept);
		JsonArray outliner = model.getAsJsonArray("outliner");
		prune(outliner, gone);
		// the added bones, at the root or in an earlier added bone
		List<JsonObject> groups = new ArrayList<>();
		if (patch.has("groups")) {
			for (JsonElement e : patch.getAsJsonArray("groups")) {
				JsonObject g = e.getAsJsonObject();
				JsonObject bone = new JsonObject();
				bone.addProperty("name", g.get("name").getAsString());
				bone.add("origin", g.has("origin") ? g.get("origin").deepCopy() : zero());
				bone.add("rotation", g.has("rotation") ? g.get("rotation").deepCopy() : zero());
				bone.addProperty("uuid", "wreck-bone-" + groups.size());
				JsonArray children = new JsonArray();
				if (g.has("elements")) {
					for (JsonElement i : g.getAsJsonArray("elements")) {
						int k = i.getAsInt();
						if (k < 0 || k >= uuids.length) {
							throw new IllegalArgumentException("bone " + g.get("name").getAsString() + " names an added element out of range: " + k);
						}
						children.add(uuids[k]);
					}
				}
				bone.add("children", children);
				int parent = g.has("parent") ? g.get("parent").getAsInt() : -1;
				if (parent >= 0 && parent < groups.size()) {
					groups.get(parent).getAsJsonArray("children").add(bone);
				} else {
					outliner.add(bone);
				}
				groups.add(bone);
			}
		}
		if (patch.has("textures")) {
			JsonArray textures = model.has("textures") ? model.getAsJsonArray("textures") : new JsonArray();
			for (JsonElement e : patch.getAsJsonArray("textures")) {
				JsonObject t = e.getAsJsonObject();
				JsonObject copy = new JsonObject();
				copy.addProperty("name", t.has("name") ? t.get("name").getAsString() : "wreck_details.png");
				int w = t.has("uv_width") ? t.get("uv_width").getAsInt() : 512, h = t.has("uv_height") ? t.get("uv_height").getAsInt() : 512;
				copy.addProperty("uv_width", w);
				copy.addProperty("uv_height", h);
				copy.addProperty("width", w);
				copy.addProperty("height", h);
				textures.add(copy);
			}
			model.add("textures", textures);
		}
		model.remove("animations");
		return model;
	}

	private static JsonArray zero() {
		JsonArray a = new JsonArray();
		a.add(0);
		a.add(0);
		a.add(0);
		return a;
	}

	/** Takes the removed elements' uuids out of the outliner's children, at every depth. */
	private static void prune(JsonArray children, Set<String> gone) {
		for (int i = children.size() - 1; i >= 0; i--) {
			JsonElement c = children.get(i);
			if (c.isJsonPrimitive()) {
				if (gone.contains(c.getAsString())) {
					children.remove(i);
				}
			} else if (c.isJsonObject() && c.getAsJsonObject().has("children")) {
				prune(c.getAsJsonObject().getAsJsonArray("children"), gone);
			}
		}
	}

	/** The SHA-1 of some bytes, in lower-case hexadecimal (the patch's {@code "sourceHash"} of the ship's model file). */
	public static String sha1(byte[] data) {
		try {
			byte[] d = MessageDigest.getInstance("SHA-1").digest(data);
			StringBuilder sb = new StringBuilder();
			for (byte b : d) {
				sb.append(String.format("%02x", b & 0xff));
			}
			return sb.toString();
		} catch (java.security.NoSuchAlgorithmException e) {
			throw new IllegalStateException(e);
		}
	}
}
