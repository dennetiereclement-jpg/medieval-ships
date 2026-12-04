package fr.medievalships.core;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * The functional parts of a war tent (1.41.0, {@link TenteTypes}), read from its descriptor besides what every prop has
 * ({@link TentType}: model, extent, collision boxes; its {@code "seats"} are the props' own seats, {@link TentType#seats}):
 * <ul>
 * <li>{@code "beds": [{"pos": [x, y, z], "yaw": deg}]}: where a player lies down ({@link Bed}): the centre of the mattress'
 * top, the direction from the feet to the head (Minecraft yaw: 0 = +z, 90 = -x);</li>
 * <li>{@code "npc": [{"pos": [x, y, z], "yaw": deg, "role": "medecin"}]}: the spots where an admin puts a NPC ({@link Npc});</li>
 * <li>{@code "items": [{"pos": [x, y, z], "rot": [rx, ry, rz] | ry, "scale": s | [sx, sy, sz], "category": "epee"}]}: where
 * the game draws a REAL item of a category (the arsenal's racks, {@link ItemSlot});</li>
 * <li>{@code "anvil": [x0, y0, z0, x1, y1, z1]} or a list of such boxes (or of {@code {"box": [...]}}): the forge's anvil,
 * clicked to call the repair hook;</li>
 * <li>{@code "faction": {"mask": "textures/entity/bataille_m_masque.png", "emblems": [[u0, v0, u1, v1], ...]}} (optional):
 * the mask of the faction atlas and, if given, the atlas rectangles (pixels) where the coat of arms goes.</li>
 * </ul>
 * Coordinates are prop-local blocks like the collision boxes (y = 0 the ground, +z the front, the anchor's centre at the
 * origin), facing south; {@link #beds(int)} and the others give them turned to a facing like the collision boxes. Every
 * field is optional and read leniently: an entry that cannot be read is skipped, never an error.
 */
public record TenteSpec(List<Bed> beds, List<Npc> npcs, List<ItemSlot> items, List<TentType.Box> anvils, String mask, List<int[]> emblems) {
	/** No functional part (an envelope of fallback, a descriptor without any). */
	public static final TenteSpec EMPTY = new TenteSpec(List.of(), List.of(), List.of(), List.of(), null, List.of());

	/** A bed: the centre of its mattress' top and the direction from the feet to the head (Minecraft yaw). */
	public record Bed(double x, double y, double z, float yaw) {
		/** Turned by quarter turns like the seats ({@link TentType.Seat#rotate}). */
		public Bed rotate(int quarter) {
			double[] r = TentType.rotate(x, z, quarter);
			return new Bed(r[0], y, r[1], (float) TentType.Seat.wrapYaw(yaw + 90.0 * (quarter & 3)));
		}
	}

	/** A NPC spot: where it stands (its feet), the yaw it faces, its role ({@code "officier"}, {@code "medecin"}...; may be empty). */
	public record Npc(double x, double y, double z, float yaw, String role) {
		public Npc rotate(int quarter) {
			double[] r = TentType.rotate(x, z, quarter);
			return new Npc(r[0], y, r[1], (float) TentType.Seat.wrapYaw(yaw + 90.0 * (quarter & 3)), role);
		}
	}

	/**
	 * A place where a real item is drawn: its centre (model-local, facing south: the renderer turns it with the decoration),
	 * its rotations in degrees (applied yaw, then pitch, then roll: {@code ry}, {@code rx}, {@code rz}), its scale per axis and
	 * its category ({@code epee}, {@code lance}, {@code arc}, {@code arbalete}, {@code fusil}, {@code bouclier},
	 * {@code armure_*}), lower case.
	 */
	public record ItemSlot(double x, double y, double z, float rx, float ry, float rz, float sx, float sy, float sz, String category) {
		/** The centre turned by quarter turns (for the server and the tests; the client draws in the model's own frame). */
		public double[] turned(int quarter) {
			double[] r = TentType.rotate(x, z, quarter);
			return new double[] {r[0], y, r[1]};
		}
	}

	/** The beds turned to a facing. */
	public List<Bed> beds(int quarter) {
		List<Bed> out = new ArrayList<>(beds.size());
		for (Bed b : beds) {
			out.add(b.rotate(quarter));
		}
		return out;
	}

	/** The NPC spots turned to a facing. */
	public List<Npc> npcs(int quarter) {
		List<Npc> out = new ArrayList<>(npcs.size());
		for (Npc n : npcs) {
			out.add(n.rotate(quarter));
		}
		return out;
	}

	/** The anvil boxes turned to a facing. */
	public List<TentType.Box> anvils(int quarter) {
		List<TentType.Box> out = new ArrayList<>(anvils.size());
		for (TentType.Box b : anvils) {
			out.add(TentType.rotate(b, quarter));
		}
		return out;
	}

	/** Does the tent have anything to use (a bed, an anvil, an item slot or a NPC spot)? */
	public boolean functional() {
		return !beds.isEmpty() || !anvils.isEmpty() || !items.isEmpty() || !npcs.isEmpty();
	}

	// ------------------------------------------------------------------ reading

	/** Reads the functional parts of a descriptor (absent fields: none). */
	public static TenteSpec parse(JsonObject root) {
		if (root == null) {
			return EMPTY;
		}
		List<Bed> beds = new ArrayList<>();
		for (JsonObject o : objects(root, "beds")) {
			double[] p = vec3(o.get("pos"));
			if (p != null) {
				beds.add(new Bed(p[0], p[1], p[2], (float) TentType.Seat.wrapYaw(num(o.get("yaw"), 0))));
			}
		}
		List<Npc> npcs = new ArrayList<>();
		for (JsonObject o : objects(root, "npc")) {
			double[] p = vec3(o.get("pos"));
			if (p != null) {
				String role = o.has("role") && o.get("role").isJsonPrimitive() ? o.get("role").getAsString().trim() : "";
				npcs.add(new Npc(p[0], p[1], p[2], (float) TentType.Seat.wrapYaw(num(o.get("yaw"), 0)), role));
			}
		}
		List<ItemSlot> items = new ArrayList<>();
		for (JsonObject o : objects(root, "items")) {
			double[] p = vec3(o.get("pos"));
			String cat = o.has("category") && o.get("category").isJsonPrimitive() ? o.get("category").getAsString().trim().toLowerCase(Locale.ROOT) : "";
			if (p == null || cat.isEmpty()) {
				continue;
			}
			double[] r = {0, 0, 0};
			JsonElement rot = o.get("rot");
			if (rot != null && rot.isJsonPrimitive() && rot.getAsJsonPrimitive().isNumber()) {
				r[1] = rot.getAsDouble();
			} else {
				double[] v = vec3(rot);
				if (v != null) {
					r = v;
				}
			}
			double[] s = {1, 1, 1};
			JsonElement sc = o.get("scale");
			if (sc != null && sc.isJsonPrimitive() && sc.getAsJsonPrimitive().isNumber()) {
				double k = sc.getAsDouble();
				s = new double[] {k, k, k};
			} else {
				double[] v = vec3(sc);
				if (v != null) {
					s = v;
				}
			}
			for (int i = 0; i < 3; i++) {
				s[i] = Double.isFinite(s[i]) ? Math.max(0.01, Math.min(8, s[i])) : 1;
			}
			items.add(new ItemSlot(p[0], p[1], p[2], (float) r[0], (float) r[1], (float) r[2], (float) s[0], (float) s[1], (float) s[2], cat));
		}
		List<TentType.Box> anvils = new ArrayList<>();
		JsonElement a = root.get("anvil");
		if (a != null && a.isJsonArray()) {
			TentType.Box single = box(a);
			if (single != null) {
				anvils.add(single);
			} else {
				for (JsonElement e : a.getAsJsonArray()) {
					TentType.Box b = e.isJsonObject() ? box(e.getAsJsonObject().get("box")) : box(e);
					if (b != null) {
						anvils.add(b);
					}
				}
			}
		} else if (a != null && a.isJsonObject()) {
			TentType.Box b = box(a.getAsJsonObject().get("box"));
			if (b != null) {
				anvils.add(b);
			}
		}
		String mask = null;
		List<int[]> emblems = new ArrayList<>();
		if (root.has("faction") && root.get("faction").isJsonObject()) {
			JsonObject f = root.getAsJsonObject("faction");
			if (f.has("mask") && f.get("mask").isJsonPrimitive() && !f.get("mask").getAsString().isBlank()) {
				mask = f.get("mask").getAsString().trim();
			}
			if (f.has("emblems") && f.get("emblems").isJsonArray()) {
				for (JsonElement e : f.getAsJsonArray("emblems")) {
					if (e.isJsonArray() && e.getAsJsonArray().size() == 4) {
						int[] r = new int[4];
						boolean ok = true;
						for (int i = 0; i < 4 && ok; i++) {
							JsonElement v = e.getAsJsonArray().get(i);
							ok = v.isJsonPrimitive() && v.getAsJsonPrimitive().isNumber();
							r[i] = ok ? (int) Math.round(v.getAsDouble()) : 0;
						}
						if (ok && r[2] > r[0] && r[3] > r[1]) {
							emblems.add(r);
						}
					}
				}
			}
		}
		if (beds.isEmpty() && npcs.isEmpty() && items.isEmpty() && anvils.isEmpty() && mask == null && emblems.isEmpty()) {
			return EMPTY;
		}
		return new TenteSpec(List.copyOf(beds), List.copyOf(npcs), List.copyOf(items), List.copyOf(anvils), mask, List.copyOf(emblems));
	}

	private static List<JsonObject> objects(JsonObject root, String key) {
		List<JsonObject> out = new ArrayList<>();
		if (root.has(key) && root.get(key).isJsonArray()) {
			for (JsonElement e : root.getAsJsonArray(key)) {
				if (e.isJsonObject()) {
					out.add(e.getAsJsonObject());
				}
			}
		}
		return out;
	}

	private static double num(JsonElement e, double fallback) {
		if (e != null && e.isJsonPrimitive() && e.getAsJsonPrimitive().isNumber()) {
			double v = e.getAsDouble();
			return Double.isFinite(v) ? v : fallback;
		}
		return fallback;
	}

	/** Three finite numbers, or null. */
	static double[] vec3(JsonElement e) {
		if (e == null || !e.isJsonArray() || e.getAsJsonArray().size() != 3) {
			return null;
		}
		JsonArray a = e.getAsJsonArray();
		double[] v = new double[3];
		for (int i = 0; i < 3; i++) {
			if (!a.get(i).isJsonPrimitive() || !a.get(i).getAsJsonPrimitive().isNumber() || !Double.isFinite(a.get(i).getAsDouble())) {
				return null;
			}
			v[i] = a.get(i).getAsDouble();
		}
		return v;
	}

	/** Six numbers (corners sorted, not empty), or null. */
	static TentType.Box box(JsonElement e) {
		if (e == null || !e.isJsonArray() || e.getAsJsonArray().size() != 6) {
			return null;
		}
		JsonArray a = e.getAsJsonArray();
		double[] v = new double[6];
		for (int i = 0; i < 6; i++) {
			if (!a.get(i).isJsonPrimitive() || !a.get(i).getAsJsonPrimitive().isNumber() || !Double.isFinite(a.get(i).getAsDouble())) {
				return null;
			}
			v[i] = a.get(i).getAsDouble();
		}
		TentType.Box b = new TentType.Box(Math.min(v[0], v[3]), Math.min(v[1], v[4]), Math.min(v[2], v[5]), Math.max(v[0], v[3]), Math.max(v[1], v[4]),
				Math.max(v[2], v[5]));
		return b.width() > 0 && b.height() > 0 && b.depth() > 0 ? b : null;
	}
}
