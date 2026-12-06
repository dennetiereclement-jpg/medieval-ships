package fr.medievalships.client.model;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.TreeMap;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonPrimitive;

/**
 * Reads a model of the Bedrock / GeckoLib format (1.42.0: the caravans' horse, read at run time from the horse mod the player
 * has installed, never copied into this mod) and turns it into the mod's own model ({@link BbModel}), exactly as Blockbench
 * imports such a file:
 *
 * <ul>
 * <li>geometry {@code minecraft:geometry} (or the old {@code geometry.<name>} objects): bones with their {@code parent},
 * {@code pivot}, {@code rotation}, {@code mirror}, {@code inflate}; cubes with {@code origin}, {@code size}, {@code inflate},
 * {@code pivot}, {@code rotation}, {@code mirror} and their UV as a box ({@code "uv": [u, v]}) or per face
 * ({@code "uv": {"north": {"uv": [u, v], "uv_size": [w, h]}, ...}}). Bedrock x is mirrored (x = -x), the rotations about
 * x and y reversed, as Blockbench does;</li>
 * <li>animations {@code animations.<name>.bones.<bone>.rotation|position|scale}: a value (a number, an array of three
 * numbers), or key frames by time ({@code "0.5": [x, y, z]}, {@code {"vector": [...], "easing": "easeInSine"}},
 * {@code {"pre": ..., "post": ..., "lerp_mode": "catmullrom"}}); {@code loop} true / false / {@code "hold_on_last_frame"};
 * linear, {@code catmullrom} and {@code step} interpolation; the GeckoLib easings ({@code easeInSine}...) are sampled into
 * linear segments. A Molang expression (a string that is not a number) counts as 0 and is reported.</li>
 * </ul>
 *
 * <p>Pure Java (Gson): the JUnit tests read a small model written for them, and a local test reads the real horse when
 * it is given ({@code -Dmedievalships.test.swem=<folder>}).
 */
public final class BedrockGeo {
	/** What a reading found (logged by the client in one line). */
	public static final class Report {
		public String identifier = "";
		public int textureWidth, textureHeight;
		public int bones, cubes, animations, keyframes;
		/** Strings in the animations that are not numbers (Molang), read as 0. */
		public int molang;
		/** Constant expressions in strings ({@code "-0.5-2"}), evaluated. */
		public int expressions;
		/** Eased key frames sampled into linear segments. */
		public int eased;
		/** Unknown easings, read as linear. */
		public int unknownEasings;
		/** Poly meshes and other unsupported parts, skipped. */
		public int unsupported;
		/** Bones whose parent is missing (attached to the root). */
		public int orphans;
		public final List<String> warnings = new ArrayList<>();

		@Override
		public String toString() {
			return String.format(Locale.ROOT, "%s : %d os, %d cubes, %d animations (%d clés), texture %dx%d%s%s%s%s%s", identifier, bones, cubes,
					animations, keyframes, textureWidth, textureHeight, molang > 0 ? ", " + molang + " expressions Molang lues comme 0" : "",
					expressions > 0 ? ", " + expressions + " expressions constantes calculées" : "",
					eased > 0 ? ", " + eased + " clés adoucies échantillonnées" : "", unsupported > 0 ? ", " + unsupported + " parties non gérées" : "",
					orphans > 0 ? ", " + orphans + " os sans parent" : "");
		}
	}

	/** Linear segments an eased key frame is sampled into. */
	static final int EASE_STEPS = 8;
	/** Time between the {@code pre} and the {@code post} value of a key frame with a jump (seconds). */
	static final float JUMP = 0.001f;

	private BedrockGeo() {
	}

	/** A model of the mod from a Bedrock geometry and (optionally) its animations. */
	public static BbModel load(JsonObject geometry, JsonObject animations, Report report) {
		return new BbModel(toBbModel(geometry, animations, report), null, null);
	}

	/**
	 * The {@code .bbmodel} JSON (the subset {@link BbModel} reads) of a Bedrock geometry and its animations.
	 *
	 * @throws IllegalArgumentException when the file holds no geometry
	 */
	public static JsonObject toBbModel(JsonObject geometry, JsonObject animations, Report report) {
		Report r = report != null ? report : new Report();
		JsonObject geo = findGeometry(geometry);
		if (geo == null) {
			throw new IllegalArgumentException("aucune géométrie (minecraft:geometry) dans ce fichier");
		}
		JsonObject desc = geo.has("description") && geo.get("description").isJsonObject() ? geo.getAsJsonObject("description") : geo;
		r.identifier = string(desc, "identifier", "?");
		r.textureWidth = (int) num(desc, desc.has("texture_width") ? "texture_width" : "texturewidth", 64);
		r.textureHeight = (int) num(desc, desc.has("texture_height") ? "texture_height" : "textureheight", 64);
		JsonObject out = new JsonObject();
		JsonObject meta = new JsonObject();
		meta.addProperty("format_version", "4.10");
		meta.addProperty("model_format", "bedrock");
		meta.addProperty("box_uv", false);
		out.add("meta", meta);
		out.addProperty("name", r.identifier);
		JsonObject res = new JsonObject();
		res.addProperty("width", r.textureWidth);
		res.addProperty("height", r.textureHeight);
		out.add("resolution", res);
		JsonArray elements = new JsonArray();
		JsonArray outliner = new JsonArray();
		// the bones, then their nesting (a bone may come before its parent)
		Map<String, JsonObject> groups = new LinkedHashMap<>();
		Map<String, String> parents = new HashMap<>();
		JsonArray bones = geo.has("bones") && geo.get("bones").isJsonArray() ? geo.getAsJsonArray("bones") : new JsonArray();
		int cubeIndex = 0;
		for (JsonElement be : bones) {
			if (!be.isJsonObject()) {
				continue;
			}
			JsonObject b = be.getAsJsonObject();
			String name = string(b, "name", "bone" + groups.size());
			if (groups.containsKey(name)) {
				r.warnings.add("os en double : " + name);
				name = name + "_" + groups.size();
			}
			double[] pivot = vec3(b.get("pivot"), 0);
			double[] rot = vec3(b.get("rotation"), 0);
			JsonObject g = new JsonObject();
			g.addProperty("name", name);
			g.addProperty("uuid", "g_" + name);
			g.add("origin", arr(-pivot[0], pivot[1], pivot[2]));
			g.add("rotation", arr(-rot[0], -rot[1], rot[2]));
			g.add("children", new JsonArray());
			groups.put(name, g);
			if (b.has("parent") && b.get("parent").isJsonPrimitive()) {
				parents.put(name, b.get("parent").getAsString());
			}
			boolean boneMirror = bool(b, "mirror");
			double boneInflate = num(b, "inflate", 0);
			if (b.has("poly_mesh") || b.has("texture_meshes")) {
				r.unsupported++;
			}
			if (b.has("cubes") && b.get("cubes").isJsonArray()) {
				for (JsonElement ce : b.getAsJsonArray("cubes")) {
					if (!ce.isJsonObject()) {
						continue;
					}
					JsonObject el = cube(ce.getAsJsonObject(), "c" + cubeIndex + "_" + name, boneMirror, boneInflate, r);
					if (el != null) {
						elements.add(el);
						g.getAsJsonArray("children").add(el.get("uuid").getAsString());
						cubeIndex++;
						r.cubes++;
					}
				}
			}
			r.bones++;
		}
		for (Map.Entry<String, JsonObject> e : groups.entrySet()) {
			String parent = parents.get(e.getKey());
			JsonObject pg = parent != null ? groups.get(parent) : null;
			if (parent != null && (pg == null || isAncestor(e.getKey(), parent, parents))) {
				r.orphans++;
				r.warnings.add("parent introuvable pour " + e.getKey() + " : " + parent);
				pg = null;
			}
			if (pg != null) {
				pg.getAsJsonArray("children").add(e.getValue());
			} else {
				outliner.add(e.getValue());
			}
		}
		out.add("elements", elements);
		out.add("outliner", outliner);
		JsonArray anims = new JsonArray();
		if (animations != null) {
			JsonObject all = animations.has("animations") && animations.get("animations").isJsonObject()
					? animations.getAsJsonObject("animations") : animations;
			for (Map.Entry<String, JsonElement> e : all.entrySet()) {
				if (e.getValue().isJsonObject()) {
					anims.add(animation(e.getKey(), e.getValue().getAsJsonObject(), r));
					r.animations++;
				}
			}
		}
		out.add("animations", anims);
		return out;
	}

	private static boolean isAncestor(String bone, String parent, Map<String, String> parents) {
		// a cycle (a bone its own ancestor) would loop forever: such a bone goes to the root
		String p = parent;
		for (int i = 0; p != null && i < 10_000; i++) {
			if (p.equals(bone)) {
				return true;
			}
			p = parents.get(p);
		}
		return false;
	}

	/** The geometry object of a file: the first of {@code minecraft:geometry}, else the first {@code geometry.*} object. */
	static JsonObject findGeometry(JsonObject root) {
		if (root == null) {
			return null;
		}
		if (root.has("minecraft:geometry") && root.get("minecraft:geometry").isJsonArray()) {
			for (JsonElement e : root.getAsJsonArray("minecraft:geometry")) {
				if (e.isJsonObject()) {
					return e.getAsJsonObject();
				}
			}
		}
		for (Map.Entry<String, JsonElement> e : root.entrySet()) {
			if (e.getKey().startsWith("geometry.") && e.getValue().isJsonObject()) {
				return e.getValue().getAsJsonObject();
			}
		}
		if (root.has("bones")) {
			return root;
		}
		return null;
	}

	// ------------------------------------------------------------------ cubes

	/** Blockbench's box UV layout of a cube of size (x, y, z): face -> {u, v, du, dv} relative to the cube's uv offset. */
	static double[][] boxFaces(double sx, double sy, double sz, boolean mirror) {
		// north, south, west, east, up, down (the order of BbModel's faces)
		double[][] f = {
				{sz, sz, sx, sy}, // north
				{2 * sz + sx, sz, sx, sy}, // south
				{sz + sx, sz, sz, sy}, // west
				{0, sz, sz, sy}, // east
				{sz + sx, sz, -sx, -sz}, // up
				{sz + 2 * sx, 0, -sx, sz}}; // down
		if (mirror) {
			for (double[] a : f) {
				a[0] += a[2];
				a[2] = -a[2];
			}
			double[] east = f[3];
			f[3] = f[2];
			f[2] = east;
		}
		return f;
	}

	private static final String[] FACES = {"north", "south", "west", "east", "up", "down"};

	private static JsonObject cube(JsonObject c, String uuid, boolean boneMirror, double boneInflate, Report r) {
		double[] origin = vec3(c.get("origin"), 0);
		double[] size = vec3(c.get("size"), 0);
		double inflate = c.has("inflate") ? num(c, "inflate", 0) : boneInflate;
		boolean mirror = c.has("mirror") ? bool(c, "mirror") : boneMirror;
		JsonObject el = new JsonObject();
		el.addProperty("name", uuid);
		el.addProperty("uuid", uuid);
		el.addProperty("type", "cube");
		double fx = -(origin[0] + size[0]);
		el.add("from", arr(fx, origin[1], origin[2]));
		el.add("to", arr(fx + size[0], origin[1] + size[1], origin[2] + size[2]));
		if (inflate != 0) {
			el.addProperty("inflate", inflate);
		}
		if (c.has("pivot") || c.has("rotation")) {
			double[] p = vec3(c.get("pivot"), 0);
			double[] rot = vec3(c.get("rotation"), 0);
			el.add("origin", arr(-p[0], p[1], p[2]));
			el.add("rotation", arr(-rot[0], -rot[1], rot[2]));
		} else {
			el.add("origin", arr(0, 0, 0));
		}
		JsonObject faces = new JsonObject();
		JsonElement uv = c.get("uv");
		if (uv == null || uv.isJsonArray()) {
			double[] off = vec2(uv);
			// the box UV uses the whole pixels of the size, as Blockbench (and the game) do
			double sx = Math.floor(size[0] + 1e-4), sy = Math.floor(size[1] + 1e-4), sz = Math.floor(size[2] + 1e-4);
			double[][] f = boxFaces(sx, sy, sz, mirror);
			for (int i = 0; i < 6; i++) {
				JsonObject face = new JsonObject();
				double u = off[0] + f[i][0], v = off[1] + f[i][1];
				face.add("uv", arr(u, v, u + f[i][2], v + f[i][3]));
				face.addProperty("texture", 0);
				faces.add(FACES[i], face);
			}
		} else if (uv.isJsonObject()) {
			JsonObject per = uv.getAsJsonObject();
			for (String name : FACES) {
				if (!per.has(name) || !per.get(name).isJsonObject()) {
					continue; // a face without uv is not drawn
				}
				JsonObject pf = per.getAsJsonObject(name);
				double[] st = vec2(pf.get("uv"));
				double[] sz = pf.has("uv_size") ? vec2(pf.get("uv_size")) : new double[] {0, 0};
				double[] q = {st[0], st[1], st[0] + sz[0], st[1] + sz[1]};
				if (name.equals("up") || name.equals("down")) {
					// Blockbench reads the top and bottom faces of a per-face UV flipped
					q = new double[] {q[2], q[3], q[0], q[1]};
				}
				JsonObject face = new JsonObject();
				face.add("uv", arr(q[0], q[1], q[2], q[3]));
				face.addProperty("texture", 0);
				if (pf.has("uv_rotation")) {
					face.addProperty("rotation", (int) num(pf, "uv_rotation", 0));
				}
				faces.add(name, face);
			}
		} else {
			r.unsupported++;
			return null;
		}
		el.add("faces", faces);
		return el;
	}

	// ------------------------------------------------------------------ animations

	private static JsonObject animation(String name, JsonObject a, Report r) {
		JsonObject out = new JsonObject();
		out.addProperty("name", name);
		JsonElement loop = a.get("loop");
		String mode = "once";
		if (loop != null && loop.isJsonPrimitive()) {
			JsonPrimitive p = loop.getAsJsonPrimitive();
			if (p.isBoolean() ? p.getAsBoolean() : "true".equalsIgnoreCase(p.getAsString())) {
				mode = "loop";
			} else if (p.isString() && "hold_on_last_frame".equals(p.getAsString())) {
				mode = "hold";
			}
		}
		out.addProperty("loop", mode);
		double length = a.has("animation_length") ? num(a, "animation_length", 0) : 0;
		double maxTime = 0;
		JsonObject animators = new JsonObject();
		if (a.has("bones") && a.get("bones").isJsonObject()) {
			for (Map.Entry<String, JsonElement> be : a.getAsJsonObject("bones").entrySet()) {
				if (!be.getValue().isJsonObject()) {
					continue;
				}
				JsonArray kfs = new JsonArray();
				for (String channel : new String[] {"rotation", "position", "scale"}) {
					JsonElement ch = be.getValue().getAsJsonObject().get(channel);
					if (ch != null && !ch.isJsonNull()) {
						maxTime = Math.max(maxTime, channel(channel, ch, kfs, r));
					}
				}
				if (!kfs.isEmpty()) {
					JsonObject an = new JsonObject();
					an.addProperty("name", be.getKey());
					an.addProperty("type", "bone");
					an.add("keyframes", kfs);
					animators.add(be.getKey(), an);
				}
			}
		}
		out.addProperty("length", length > 0 ? length : maxTime);
		out.add("animators", animators);
		return out;
	}

	/** A raw key frame: time, the value arriving ({@code pre}) and leaving ({@code post}), catmullrom, the easing into it. */
	private record Key(double time, double[] pre, double[] post, boolean catmull, String easing, double[] easingArgs) {
	}

	/** Adds the key frames of one channel of a bone; returns the last time. */
	private static double channel(String channel, JsonElement ch, JsonArray out, Report r) {
		TreeMap<Double, Key> keys = new TreeMap<>();
		if (ch.isJsonObject() && !isValueObject(ch.getAsJsonObject())) {
			for (Map.Entry<String, JsonElement> e : ch.getAsJsonObject().entrySet()) {
				double t;
				try {
					t = Double.parseDouble(e.getKey().trim());
				} catch (NumberFormatException ex) {
					r.warnings.add("temps illisible : " + e.getKey());
					continue;
				}
				Key k = key(t, channel, e.getValue(), r);
				if (k != null) {
					keys.put(t, k);
				}
			}
		} else {
			Key k = key(0, channel, ch, r);
			if (k != null) {
				keys.put(0.0, k);
			}
		}
		if (keys.isEmpty()) {
			return 0;
		}
		List<Key> list = new ArrayList<>(keys.values());
		Key prev = null;
		for (Key k : list) {
			String ease = k.easing() == null ? "linear" : k.easing();
			if (prev != null && !isPlainEasing(ease)) {
				// an eased segment: sampled into linear pieces between the previous key's post and this key's pre
				r.eased++;
				for (int s = 1; s < EASE_STEPS; s++) {
					double f = (double) s / EASE_STEPS;
					double e = ease(ease, f, k.easingArgs(), r);
					double[] v = new double[3];
					for (int a = 0; a < 3; a++) {
						v[a] = prev.post()[a] + (k.pre()[a] - prev.post()[a]) * e;
					}
					add(out, channel, prev.time() + (k.time() - prev.time()) * f, v, "linear");
				}
			}
			String interp = k.catmull() || "catmullrom".equalsIgnoreCase(ease) ? "catmullrom" : "step".equalsIgnoreCase(ease) ? "step" : "linear";
			boolean jump = !java.util.Arrays.equals(k.pre(), k.post());
			if (jump && prev != null) {
				add(out, channel, k.time(), k.pre(), interp);
				add(out, channel, k.time() + JUMP, k.post(), interp);
			} else {
				add(out, channel, k.time(), k.post(), interp);
			}
			r.keyframes++;
			prev = k;
		}
		return list.get(list.size() - 1).time();
	}

	/** A key frame's value written as an object: {@code {"vector": ...}} or {@code {"pre": ..., "post": ...}}. */
	private static boolean isValueObject(JsonObject o) {
		return o.has("vector") || o.has("post") || o.has("pre");
	}

	private static Key key(double t, String channel, JsonElement v, Report r) {
		double[] pre, post;
		boolean catmull = false;
		String easing = null;
		double[] args = null;
		if (v.isJsonObject() && isValueObject(v.getAsJsonObject())) {
			JsonObject o = v.getAsJsonObject();
			if (o.has("vector")) {
				pre = post = value(channel, o.get("vector"), r);
			} else {
				post = o.has("post") ? value(channel, o.get("post"), r) : null;
				pre = o.has("pre") ? value(channel, o.get("pre"), r) : null;
				if (post == null) {
					post = pre;
				}
				if (pre == null) {
					pre = post;
				}
			}
			catmull = o.has("lerp_mode") && "catmullrom".equalsIgnoreCase(o.get("lerp_mode").getAsString());
			if (o.has("easing") && o.get("easing").isJsonPrimitive()) {
				easing = o.get("easing").getAsString();
			}
			if (o.has("easingArgs") && o.get("easingArgs").isJsonArray()) {
				JsonArray ea = o.getAsJsonArray("easingArgs");
				args = new double[ea.size()];
				for (int i = 0; i < args.length; i++) {
					args[i] = number(ea.get(i), 0, r);
				}
			}
		} else {
			pre = post = value(channel, v, r);
		}
		if (pre == null) {
			return null;
		}
		return new Key(t, pre, post, catmull, easing, args);
	}

	/**
	 * A value of a channel, in the mod's model convention: Blockbench shows a Bedrock rotation (x, y, z) as (-x, -y, z) and a
	 * position (x, y, z) as (-x, y, z) (the mirrored x); {@link BbModel} adds the values as they are.
	 */
	private static double[] value(String channel, JsonElement e, Report r) {
		if (e == null || e.isJsonNull()) {
			return null;
		}
		if (e.isJsonObject()) {
			JsonObject o = e.getAsJsonObject();
			return o.has("vector") ? value(channel, o.get("vector"), r) : null;
		}
		double fallback = channel.equals("scale") ? 1 : 0;
		double[] v;
		if (e.isJsonArray()) {
			JsonArray a = e.getAsJsonArray();
			v = new double[3];
			for (int i = 0; i < 3; i++) {
				v[i] = i < a.size() ? number(a.get(i), fallback, r) : (a.size() == 1 ? v[0] : fallback);
			}
		} else {
			double s = number(e, fallback, r);
			v = new double[] {s, s, s};
		}
		switch (channel) {
			case "rotation" -> {
				v[0] = -v[0];
				v[1] = -v[1];
			}
			case "position" -> v[0] = -v[0];
			default -> {
			}
		}
		return v;
	}

	private static double number(JsonElement e, double fallback, Report r) {
		if (e == null || !e.isJsonPrimitive()) {
			return fallback;
		}
		JsonPrimitive p = e.getAsJsonPrimitive();
		if (p.isNumber()) {
			return p.getAsDouble();
		}
		if (p.isBoolean()) {
			return fallback;
		}
		String s = p.getAsString().trim();
		if (s.isEmpty()) {
			return fallback;
		}
		try {
			return Double.parseDouble(s);
		} catch (NumberFormatException ex) {
			// a constant expression ("-0.5333-2"): evaluated like Blockbench; anything else (a query, a variable) reads as 0
			double v = constant(s);
			if (Double.isNaN(v)) {
				r.molang++;
				return 0;
			}
			r.expressions++;
			return v;
		}
	}

	/** The value of a constant arithmetic expression (numbers, + - * /, parentheses), NaN for anything else. */
	static double constant(String s) {
		int[] at = {0};
		String t = s.replace(" ", "");
		double v = sum(t, at);
		return at[0] == t.length() ? v : Double.NaN;
	}

	private static double sum(String s, int[] at) {
		double v = product(s, at);
		while (at[0] < s.length() && !Double.isNaN(v)) {
			char c = s.charAt(at[0]);
			if (c != '+' && c != '-') {
				break;
			}
			at[0]++;
			double w = product(s, at);
			v = c == '+' ? v + w : v - w;
		}
		return v;
	}

	private static double product(String s, int[] at) {
		double v = factor(s, at);
		while (at[0] < s.length() && !Double.isNaN(v)) {
			char c = s.charAt(at[0]);
			if (c != '*' && c != '/') {
				break;
			}
			at[0]++;
			double w = factor(s, at);
			v = c == '*' ? v * w : (w == 0 ? Double.NaN : v / w);
		}
		return v;
	}

	private static double factor(String s, int[] at) {
		if (at[0] >= s.length()) {
			return Double.NaN;
		}
		char c = s.charAt(at[0]);
		if (c == '-' || c == '+') {
			at[0]++;
			double v = factor(s, at);
			return c == '-' ? -v : v;
		}
		if (c == '(') {
			at[0]++;
			double v = sum(s, at);
			if (at[0] >= s.length() || s.charAt(at[0]) != ')') {
				return Double.NaN;
			}
			at[0]++;
			return v;
		}
		int start = at[0];
		while (at[0] < s.length() && (Character.isDigit(s.charAt(at[0])) || s.charAt(at[0]) == '.')) {
			at[0]++;
		}
		if (start == at[0]) {
			return Double.NaN;
		}
		try {
			return Double.parseDouble(s.substring(start, at[0]));
		} catch (NumberFormatException e) {
			return Double.NaN;
		}
	}

	private static void add(JsonArray out, String channel, double time, double[] v, String interpolation) {
		JsonObject kf = new JsonObject();
		kf.addProperty("channel", channel);
		kf.addProperty("time", time);
		kf.addProperty("interpolation", interpolation);
		JsonArray dps = new JsonArray();
		JsonObject dp = new JsonObject();
		dp.addProperty("x", v[0]);
		dp.addProperty("y", v[1]);
		dp.addProperty("z", v[2]);
		dps.add(dp);
		kf.add("data_points", dps);
		out.add(kf);
	}

	private static boolean isPlainEasing(String e) {
		String k = e.toLowerCase(Locale.ROOT);
		return k.equals("linear") || k.equals("catmullrom") || k.equals("step");
	}

	/** The GeckoLib easings (those of easings.net), 0..1 to 0..1; an unknown name is linear (and reported). */
	static double ease(String name, double x, double[] args, Report r) {
		double arg = args != null && args.length > 0 ? args[0] : Double.NaN;
		String k = name.toLowerCase(Locale.ROOT);
		boolean in = k.startsWith("easein") && !k.startsWith("easeinout"), out = k.startsWith("easeout"), inOut = k.startsWith("easeinout");
		String base = k.replace("easeinout", "").replace("easein", "").replace("easeout", "");
		java.util.function.DoubleUnaryOperator f = switch (base) {
			case "sine" -> t -> 1 - Math.cos(t * Math.PI / 2);
			case "quad" -> t -> t * t;
			case "cubic" -> t -> t * t * t;
			case "quart" -> t -> t * t * t * t;
			case "quint" -> t -> t * t * t * t * t;
			case "expo" -> t -> t == 0 ? 0 : Math.pow(2, 10 * t - 10);
			case "circ" -> t -> 1 - Math.sqrt(1 - t * t);
			case "back" -> {
				double c = Double.isNaN(arg) ? 1.70158 : arg;
				yield t -> (c + 1) * t * t * t - c * t * t;
			}
			case "elastic" -> {
				double c = 2 * Math.PI / 3;
				yield t -> t == 0 || t == 1 ? t : -Math.pow(2, 10 * t - 10) * Math.sin((t * 10 - 10.75) * c);
			}
			case "bounce" -> t -> 1 - bounceOut(1 - t);
			default -> null;
		};
		if (f == null || !(in || out || inOut)) {
			if (r != null) {
				r.unknownEasings++;
			}
			return x;
		}
		if (in) {
			return f.applyAsDouble(x);
		}
		if (out) {
			return 1 - f.applyAsDouble(1 - x);
		}
		return x < 0.5 ? f.applyAsDouble(2 * x) / 2 : 1 - f.applyAsDouble(2 - 2 * x) / 2;
	}

	private static double bounceOut(double x) {
		double n = 7.5625, d = 2.75;
		if (x < 1 / d) {
			return n * x * x;
		}
		if (x < 2 / d) {
			x -= 1.5 / d;
			return n * x * x + 0.75;
		}
		if (x < 2.5 / d) {
			x -= 2.25 / d;
			return n * x * x + 0.9375;
		}
		x -= 2.625 / d;
		return n * x * x + 0.984375;
	}

	// ------------------------------------------------------------------ JSON helpers

	private static JsonArray arr(double... v) {
		JsonArray a = new JsonArray();
		for (double d : v) {
			a.add(d);
		}
		return a;
	}

	private static double[] vec3(JsonElement e, double fallback) {
		double[] v = {fallback, fallback, fallback};
		if (e != null && e.isJsonArray()) {
			JsonArray a = e.getAsJsonArray();
			for (int i = 0; i < Math.min(3, a.size()); i++) {
				v[i] = number(a.get(i), fallback, new Report());
			}
		} else if (e != null && e.isJsonPrimitive() && e.getAsJsonPrimitive().isNumber()) {
			double s = e.getAsDouble();
			v[0] = v[1] = v[2] = s;
		}
		return v;
	}

	private static double[] vec2(JsonElement e) {
		double[] v = {0, 0};
		if (e != null && e.isJsonArray()) {
			JsonArray a = e.getAsJsonArray();
			for (int i = 0; i < Math.min(2, a.size()); i++) {
				v[i] = number(a.get(i), 0, new Report());
			}
		}
		return v;
	}

	private static double num(JsonObject o, String key, double def) {
		JsonElement e = o.get(key);
		return e != null && e.isJsonPrimitive() && e.getAsJsonPrimitive().isNumber() ? e.getAsDouble() : def;
	}

	private static String string(JsonObject o, String key, String def) {
		JsonElement e = o.get(key);
		return e != null && e.isJsonPrimitive() ? e.getAsString() : def;
	}

	private static boolean bool(JsonObject o, String key) {
		JsonElement e = o.get(key);
		return e != null && e.isJsonPrimitive() && (e.getAsJsonPrimitive().isBoolean() ? e.getAsBoolean() : "true".equals(e.getAsString()));
	}
}
