package fr.medievalships.client.model;

import java.util.List;
import java.util.Locale;
import java.util.regex.Pattern;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * Which texels of a caravan's texture are its cloth (1.47.0, team C, pure): the faces of the elements its descriptor
 * declares dyeable ({@code "dyeable"}: names of groups or of elements, {@code *} for any characters, a leading {@code !}
 * leaves elements out; a group's name takes all its elements and its sub-groups'), drawn with the model's texture
 * {@code texture} (index), set in a mask of the image (a texel is in a face when its centre is in the face's uv
 * rectangle). The full model and its level of detail add up into one mask: the same texture, recoloured once
 * ({@code CaravanDyes}), dyes both. A texel shared with another face (a bundle cut from the same canvas) is dyed with it.
 */
public final class CaravanDyeMask {
	private final Pattern[] include, exclude;

	public CaravanDyeMask(List<String> patterns) {
		int in = 0, ex = 0;
		for (String p : patterns) {
			if (p != null && !p.isBlank()) {
				if (p.trim().startsWith("!")) {
					ex++;
				} else {
					in++;
				}
			}
		}
		include = new Pattern[in];
		exclude = new Pattern[ex];
		in = 0;
		ex = 0;
		for (String p : patterns) {
			if (p == null || p.isBlank()) {
				continue;
			}
			String t = p.trim();
			if (t.startsWith("!")) {
				exclude[ex++] = glob(t.substring(1));
			} else {
				include[in++] = glob(t);
			}
		}
	}

	/** A name pattern ({@code *}: any characters), case ignored. */
	static Pattern glob(String g) {
		String[] parts = g.toLowerCase(Locale.ROOT).split("\\*", -1);
		StringBuilder sb = new StringBuilder();
		for (int i = 0; i < parts.length; i++) {
			if (i > 0) {
				sb.append(".*");
			}
			sb.append(Pattern.quote(parts[i]));
		}
		return Pattern.compile(sb.toString());
	}

	private static boolean any(Pattern[] ps, String name) {
		String n = name.toLowerCase(Locale.ROOT);
		for (Pattern p : ps) {
			if (p.matcher(n).matches()) {
				return true;
			}
		}
		return false;
	}

	/** Is an element (its name, and whether one of its groups is declared) dyeable? */
	public boolean dyeable(String element, boolean inDyeableGroup) {
		return (inDyeableGroup || any(include, element)) && !any(exclude, element);
	}

	/** Is a group declared (all its elements dyeable)? */
	public boolean groupDyeable(String group) {
		return any(include, group);
	}

	public boolean isEmpty() {
		return include.length == 0;
	}

	/**
	 * Adds to {@code mask} (an image {@code w} x {@code h}, row by row) the texels of the dyeable faces of a model ({@code bbmodel}
	 * JSON) drawn with its texture {@code texture}; returns how many faces were taken.
	 */
	public int add(JsonObject bbmodel, int texture, boolean[] mask, int w, int h) {
		if (bbmodel == null || isEmpty() || !bbmodel.has("elements") || !bbmodel.has("outliner")) {
			return 0;
		}
		double uvW = w, uvH = h;
		JsonObject res = bbmodel.has("resolution") ? bbmodel.getAsJsonObject("resolution") : null;
		if (res != null && res.has("width")) {
			uvW = res.get("width").getAsDouble();
			uvH = res.get("height").getAsDouble();
		}
		if (bbmodel.has("textures") && bbmodel.getAsJsonArray("textures").size() > texture) {
			JsonObject t = bbmodel.getAsJsonArray("textures").get(texture).getAsJsonObject();
			if (t.has("uv_width")) {
				uvW = t.get("uv_width").getAsDouble();
			}
			if (t.has("uv_height")) {
				uvH = t.get("uv_height").getAsDouble();
			}
		}
		java.util.Map<String, JsonObject> elements = new java.util.HashMap<>();
		for (JsonElement e : bbmodel.getAsJsonArray("elements")) {
			JsonObject o = e.getAsJsonObject();
			if (o.has("uuid")) {
				elements.put(o.get("uuid").getAsString(), o);
			}
		}
		int[] faces = {0};
		double sx = w / uvW, sy = h / uvH;
		for (JsonElement g : bbmodel.getAsJsonArray("outliner")) {
			if (g.isJsonObject()) {
				walk(g.getAsJsonObject(), false, elements, texture, mask, w, h, sx, sy, faces);
			}
		}
		return faces[0];
	}

	private void walk(JsonObject g, boolean inherited, java.util.Map<String, JsonObject> elements, int texture, boolean[] mask, int w, int h, double sx,
			double sy, int[] faces) {
		boolean mine = inherited || (g.has("name") && groupDyeable(g.get("name").getAsString()));
		if (!g.has("children")) {
			return;
		}
		for (JsonElement c : g.getAsJsonArray("children")) {
			if (c.isJsonObject()) {
				walk(c.getAsJsonObject(), mine, elements, texture, mask, w, h, sx, sy, faces);
				continue;
			}
			JsonObject el = elements.get(c.getAsString());
			if (el == null || !el.has("faces") || !dyeable(el.has("name") ? el.get("name").getAsString() : "", mine)) {
				continue;
			}
			for (java.util.Map.Entry<String, JsonElement> f : el.getAsJsonObject("faces").entrySet()) {
				JsonObject face = f.getValue().getAsJsonObject();
				if (!face.has("texture") || face.get("texture").isJsonNull() || !face.has("uv")) {
					continue;
				}
				JsonElement t = face.get("texture");
				int tex = t.isJsonPrimitive() && t.getAsJsonPrimitive().isNumber() ? t.getAsInt() : 0;
				if (tex != texture) {
					continue;
				}
				JsonArray uv = face.getAsJsonArray("uv");
				double u1 = uv.get(0).getAsDouble() * sx, v1 = uv.get(1).getAsDouble() * sy;
				double u2 = uv.get(2).getAsDouble() * sx, v2 = uv.get(3).getAsDouble() * sy;
				if (fill(mask, w, h, Math.min(u1, u2), Math.min(v1, v2), Math.max(u1, u2), Math.max(v1, v2))) {
					faces[0]++;
				}
			}
		}
	}

	/** Sets the texels whose centre is in [x0, x1) x [y0, y1) (image pixels); false when none is. */
	static boolean fill(boolean[] mask, int w, int h, double x0, double y0, double x1, double y1) {
		int i0 = Math.max(0, (int) Math.ceil(x0 - 0.5)), i1 = Math.min(w, (int) Math.ceil(x1 - 0.5));
		int j0 = Math.max(0, (int) Math.ceil(y0 - 0.5)), j1 = Math.min(h, (int) Math.ceil(y1 - 0.5));
		if (i1 <= i0 || j1 <= j0) {
			return false;
		}
		for (int j = j0; j < j1; j++) {
			int row = j * w;
			for (int i = i0; i < i1; i++) {
				mask[row + i] = true;
			}
		}
		return true;
	}

	/** How many texels a mask holds. */
	public static int count(boolean[] mask) {
		int n = 0;
		for (boolean b : mask) {
			if (b) {
				n++;
			}
		}
		return n;
	}
}
