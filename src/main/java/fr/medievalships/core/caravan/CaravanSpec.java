package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * A caravan's descriptor (1.42.0), {@code assets/medievalships/caravanes/caravane_<id>.json}, written with its model:
 *
 * <pre>{@code
 * {"seats": [{"pos": [x, y, z], "yaw": deg}, x5], "hitch": [x, y, z], "shaft_length": l, "horse_offset": [x, y, z],
 *  "reins": [x, y, z], "wheels": {"front_radius": r, "rear_radius": r}, "boxes": [[x1, y1, z1, x2, y2, z2], ...],
 *  "dimensions": [length, width, height], "camera_focus": [x, y, z], "sound_anchors": {"wheels_front": [x, y, z], ...},
 *  "lights": [[x, y, z], ...], "particles": [{"pos": [x, y, z], "kind": "fumee", "rate": n}], "sound_profile": "caravane_bois",
 *  "theme": "...", "attachments": [{"bone": "lanterne_av_g", "item": "minecraft:lantern", "fallback": null, "block": true,
 *  "state": {"hanging": "true"}, "pos": [x, y, z], "rot": [rx, ry, rz], "scale": 1.0, "light": "chaude", "hang": true,
 *  "chain": 4}, ...], "doors": [{"bone": "porte", "axis": "y", "angle": -100}, ...]}
 * }</pre>
 *
 * <p>{@code doors} (1.43.0, {@link Door}): the leaves of the rear door, groups {@code porte} / {@code porte_<suffixe>} of the
 * model turned by {@code angle} degrees (the value typed in Blockbench's rotation field for that axis to show it open) times
 * the door's opening (0..1); no {@code doors}: no animated door, no warning.
 *
 * <p>{@code dyeable} (1.47.0, team C): the names of the groups and elements of the model that are cloth (canvas, curtains,
 * hangings), dyed by the owner ({@code "toile_*"}, {@code "tissu_*"}, {@code "*rideau*"}; {@code *} any characters, a leading
 * {@code !} leaves elements out); absent: nothing to dye.
 *
 * <p>{@code attachments} (1.42.0, {@link Attachment}) are the only positions in model pixels (the frame of the
 * {@code .bbmodel}'s elements); they are drawn by the clients from the game's registries, vanilla or the installed mods'.
 *
 * <p>Every position is in blocks, in the caravan's local frame, the one its model is drawn in: <b>+Z forward</b> (the
 * horse's side, Blockbench north), <b>+Y up</b> from the ground under the body, <b>+X to the left</b> (x = -x_Blockbench / 16,
 * like every model of the mod). Seat 0 is the driver's bench at the front; seats 1 to 4 are inside. A seat's yaw is relative
 * to the caravan (0 = facing forward, +90 = facing its right side, Minecraft's sense). {@code dimensions} include the horse
 * and the shafts (what the pilot camera frames).
 *
 * <p>Reading is tolerant: a missing or wrong field takes the provisional value of {@link #fallback} and is listed in
 * {@link #warnings()} (logged once by the loader); a caravan without a descriptor works with the provisional one.
 */
public final class CaravanSpec {
	/** Number of places: the bench and four inside. */
	public static final int SEATS = 5;
	/** Index of the driver's bench. */
	public static final int DRIVER = 0;

	/** A place: where the rider's attachment point is (the seat's surface) and the way he faces, relative to the caravan. */
	public record Seat(double x, double y, double z, float yaw) {
	}

	/** A particle emitter: where, which kind ({@code fumee|vapeur|magie|turquoise|braises|lucioles}), particles per second. */
	public record Particle(double x, double y, double z, String kind, double rate) {
	}

	/** The lights of the attachments: warm, soul (turquoise), violet, copper (green-gold), none. */
	public static final List<String> LIGHTS = List.of("chaude", "ame", "violette", "cuivre", "aucune");

	/**
	 * A vanilla or mod block or item drawn on the caravan (1.42.0, {@code "attachments"}): it follows a bone of the model
	 * (the lanterns' swing, the suspension, the luggage's jolts), the client draws it from the game's registries, nothing of
	 * the mods is copied. {@code item} missing (its mod absent): {@code fallback}; neither: nothing, without error.
	 *
	 * @param bone     the bone it follows ("" or unknown: the model's frame)
	 * @param item     its id ({@code minecraft:lantern}, {@code farmersdelight:cabbage_crate}...)
	 * @param fallback the id drawn when {@code item} is not in the game, or null
	 * @param block    drawn as its block (default state with {@code state}'s properties), else as its item
	 * @param state    block state properties ({@code "hanging": "true"}...), empty when none
	 * @param pos      model pixels (the {@code .bbmodel}'s frame): the centre of its base (a block, sitting on it), its
	 *                 centre (an item), or the hook it hangs from ({@code hang})
	 * @param rot      degrees about X, Y, Z of the {@code .bbmodel}'s frame (applied Z, then Y, then X, as Blockbench)
	 * @param scale    1 = the real size of the block or item
	 * @param light    {@link #LIGHTS}: the soft halo around its flame and the flicker it casts, "aucune" for none
	 * @param hang     hangs from its hook at {@code pos} as a pendulum, a vanilla chain drawn up to the hook
	 * @param chain    the chain's length (model pixels) between the hook and the top of the block, when it hangs
	 * @param interior 1.45.0 ({@code "interior": true}): inside the body, not drawn while its door is closed and the camera
	 *                 outside it ({@code caravanes.interiorCulling}), like the model's group {@code interieur}
	 */
	public record Attachment(String bone, String item, String fallback, boolean block, Map<String, String> state, double[] pos, double[] rot,
			double scale, String light, boolean hang, double chain, boolean interior) {
		/** Not inside the body (the descriptors before 1.45.0). */
		public Attachment(String bone, String item, String fallback, boolean block, Map<String, String> state, double[] pos, double[] rot,
				double scale, String light, boolean hang, double chain) {
			this(bone, item, fallback, block, state, pos, rot, scale, light, hang, chain, false);
		}

		/** Its position in the caravan's local blocks (x = -px / 16, y = py / 16, z = -pz / 16). */
		public double[] local() {
			return new double[] {-pos[0] / 16.0, pos[1] / 16.0, -pos[2] / 16.0};
		}

		/** Does it shine (a halo, a flicker)? */
		public boolean lit() {
			return !"aucune".equals(light);
		}
	}

	public static final List<String> PARTICLE_KINDS = List.of("fumee", "vapeur", "magie", "turquoise", "braises", "lucioles");

	/**
	 * An animated door leaf (1.43.0, {@code "doors"}): a group of the model named {@code porte} or {@code porte_<suffixe>}
	 * (child of {@code caisse}, its pivot on the hinges, closed at rest) turned about one of its axes by {@code angle}
	 * degrees times the door's opening (0 closed, 1 open), in the {@code .bbmodel}'s own convention (the value typed in
	 * Blockbench's rotation field to show it open).
	 *
	 * @param bone  the group's name ({@code porte}, {@code porte_g}, {@code porte_d}...)
	 * @param axis  0 = X, 1 = Y, 2 = Z (Blockbench's axes)
	 * @param angle degrees when fully open (-180..180)
	 */
	public record Door(String bone, int axis, double angle) {
		/** {@code "x"}, {@code "y"} or {@code "z"}. */
		public String axisName() {
			return "xyz".substring(axis, axis + 1);
		}
	}

	/** The most door leaves a caravan animates (a descriptor's beyond are ignored, with a warning). */
	public static final int MAX_DOORS = 4;
	/** The opening angle a door without one takes (with a warning). */
	public static final double DEFAULT_DOOR_ANGLE = -100;

	private final CaravanType type;
	private final List<Seat> seats;
	private final double[] hitch;
	private final double shaftLength;
	private final double[] horseOffset;
	private final double[] reins;
	private final double frontRadius;
	private final double rearRadius;
	private final List<double[]> boxes;
	private final double[] dimensions;
	private final double[] cameraFocus;
	private final Map<String, double[]> soundAnchors;
	private final List<double[]> lights;
	private final List<Particle> particles;
	private final String soundProfile;
	private final String theme;
	private final boolean provisional;
	private final List<String> warnings;
	/** The blocks and items drawn on it (1.42.0), set once by {@link #parse}. */
	private List<Attachment> attachments = List.of();
	/** Its animated door leaves (1.43.0), set once by {@link #parse}. */
	private List<Door> doors = List.of();
	/** 1.47.0 (team C): the names of its cloth groups and elements ({@code "dyeable"}), set once by {@link #parse}. */
	private List<String> dyeable = List.of();

	private CaravanSpec(CaravanType type, List<Seat> seats, double[] hitch, double shaftLength, double[] horseOffset, double[] reins,
			double frontRadius, double rearRadius, List<double[]> boxes, double[] dimensions, double[] cameraFocus,
			Map<String, double[]> soundAnchors, List<double[]> lights, List<Particle> particles, String soundProfile, String theme,
			boolean provisional, List<String> warnings) {
		this.type = type;
		this.seats = List.copyOf(seats);
		this.hitch = hitch;
		this.shaftLength = shaftLength;
		this.horseOffset = horseOffset;
		this.reins = reins;
		this.frontRadius = frontRadius;
		this.rearRadius = rearRadius;
		this.boxes = List.copyOf(boxes);
		this.dimensions = dimensions;
		this.cameraFocus = cameraFocus;
		this.soundAnchors = Collections.unmodifiableMap(new LinkedHashMap<>(soundAnchors));
		this.lights = List.copyOf(lights);
		this.particles = List.copyOf(particles);
		this.soundProfile = soundProfile;
		this.theme = theme;
		this.provisional = provisional;
		this.warnings = List.copyOf(warnings);
	}

	// ------------------------------------------------------------------ the provisional caravan

	/**
	 * The provisional descriptor: the measures of the provisional wagon the client draws when the real model is missing
	 * ({@code CaravanFallbacks}): a body 2.3 wide and 4.4 long from z -2.2 to 2.2, its floor at 0.9, the bench at the front,
	 * two benches along the sides inside, the kingpin under the front, shafts 3 blocks long, the horse ahead.
	 */
	public static CaravanSpec fallback(CaravanType type) {
		List<Seat> seats = List.of(
				new Seat(0, 1.30, 1.90, 0f),
				new Seat(0.62, 1.30, 0.70, 90f), new Seat(0.62, 1.30, -0.70, 90f),
				new Seat(-0.62, 1.30, 0.70, -90f), new Seat(-0.62, 1.30, -0.70, -90f));
		Map<String, double[]> anchors = new LinkedHashMap<>();
		anchors.put("wheels_front", v(0, 0.55, 1.75));
		anchors.put("wheels_rear", v(0, 0.70, -1.45));
		anchors.put("axle", v(0, 0.60, 0.15));
		anchors.put("body", v(0, 1.60, 0));
		anchors.put("roof", v(0, 3.00, 0));
		anchors.put("lanterns", v(0, 2.20, 2.15));
		anchors.put("luggage", v(0, 3.10, -0.80));
		anchors.put("fabric", v(0, 2.70, 0));
		anchors.put("horse", v(0, 1.60, 4.30));
		anchors.put("hooves", v(0, 0.10, 4.30));
		return new CaravanSpec(type, seats, v(0, 0.55, 2.05), 3.0, v(0, 0, 4.30), v(0, 1.75, 2.30), 0.55, 0.70,
				List.of(new double[] {-1.25, 0.30, -2.25, 1.25, 3.25, 2.30}), v(8.6, 2.6, 3.4), v(0, 2.0, 1.4), anchors,
				List.of(v(1.0, 2.15, 2.15), v(-1.0, 2.15, 2.15)), List.of(), type.defaultSoundProfile(), type.id(), true, List.of());
	}

	// ------------------------------------------------------------------ reading

	/** Reads a descriptor (null: the provisional one). Never throws: the wrong fields keep their provisional values. */
	public static CaravanSpec parse(CaravanType type, JsonObject o) {
		CaravanSpec d = fallback(type);
		if (o == null) {
			return d;
		}
		List<String> w = new ArrayList<>();
		List<Seat> seats = new ArrayList<>();
		JsonArray sa = array(o, "seats", w);
		if (sa != null) {
			for (JsonElement e : sa) {
				if (!e.isJsonObject()) {
					w.add("seats: une place n'est pas un objet");
					continue;
				}
				JsonObject so = e.getAsJsonObject();
				double[] p = vec(so, "pos", null, w, "seats[" + seats.size() + "].pos");
				double yaw = number(so, "yaw", 0, w, "seats[" + seats.size() + "].yaw");
				if (p != null) {
					seats.add(new Seat(p[0], p[1], p[2], (float) yaw));
				}
			}
		}
		if (seats.size() != SEATS) {
			if (sa != null) {
				w.add("seats: " + seats.size() + " place(s) au lieu de " + SEATS + " (les places manquantes sont provisoires)");
			}
			while (seats.size() < SEATS) {
				seats.add(d.seats.get(seats.size()));
			}
			while (seats.size() > SEATS) {
				seats.remove(seats.size() - 1);
			}
		}
		double[] hitch = vec(o, "hitch", d.hitch, w, "hitch");
		double shaft = positive(o, "shaft_length", d.shaftLength, w);
		double[] horse = vec(o, "horse_offset", d.horseOffset, w, "horse_offset");
		if (horse[2] - hitch[2] < 0.5) {
			w.add("horse_offset doit être devant le point d'attelage (z plus grand) : valeur provisoire");
			horse = v(hitch[0], d.horseOffset[1], hitch[2] + (d.horseOffset[2] - d.hitch[2]));
		}
		double[] reins = vec(o, "reins", d.reins, w, "reins");
		double front = d.frontRadius, rear = d.rearRadius;
		if (o.has("wheels")) {
			if (o.get("wheels").isJsonObject()) {
				JsonObject wh = o.getAsJsonObject("wheels");
				front = positive(wh, "front_radius", front, w);
				rear = positive(wh, "rear_radius", rear, w);
			} else {
				w.add("wheels n'est pas un objet");
			}
		} else {
			w.add("wheels absent");
		}
		List<double[]> boxes = new ArrayList<>();
		JsonArray ba = array(o, "boxes", w);
		if (ba != null) {
			for (JsonElement e : ba) {
				double[] b = numbers(e, 6);
				if (b == null || b[3] <= b[0] || b[4] <= b[1] || b[5] <= b[2]) {
					w.add("boxes: boîte invalide " + e);
					continue;
				}
				boxes.add(b);
			}
		}
		if (boxes.isEmpty()) {
			boxes.addAll(d.boxes);
		}
		double[] dims = vec(o, "dimensions", d.dimensions, w, "dimensions");
		for (int a = 0; a < 3; a++) {
			if (!(dims[a] > 0.4)) {
				w.add("dimensions: valeur trop petite, provisoire");
				dims = d.dimensions;
				break;
			}
		}
		double[] focus = vec(o, "camera_focus", d.cameraFocus, w, "camera_focus");
		Map<String, double[]> anchors = new LinkedHashMap<>();
		if (o.has("sound_anchors") && o.get("sound_anchors").isJsonObject()) {
			for (Map.Entry<String, JsonElement> e : o.getAsJsonObject("sound_anchors").entrySet()) {
				double[] p = numbers(e.getValue(), 3);
				if (p == null) {
					w.add("sound_anchors." + e.getKey() + " invalide");
				} else {
					anchors.put(e.getKey(), p);
				}
			}
		} else {
			w.add("sound_anchors absent");
		}
		List<double[]> lights = new ArrayList<>();
		if (o.has("lights") && o.get("lights").isJsonArray()) {
			for (JsonElement e : o.getAsJsonArray("lights")) {
				double[] p = numbers(e, 3);
				if (p == null) {
					w.add("lights: point invalide " + e);
				} else {
					lights.add(p);
				}
			}
		}
		List<Particle> particles = new ArrayList<>();
		if (o.has("particles") && o.get("particles").isJsonArray()) {
			for (JsonElement e : o.getAsJsonArray("particles")) {
				if (!e.isJsonObject()) {
					w.add("particles: entrée invalide " + e);
					continue;
				}
				JsonObject po = e.getAsJsonObject();
				double[] p = vec(po, "pos", null, w, "particles.pos");
				String kind = string(po, "kind", "").toLowerCase(Locale.ROOT);
				double rate = number(po, "rate", 1, w, "particles.rate");
				if (p == null) {
					continue;
				}
				if (!PARTICLE_KINDS.contains(kind)) {
					w.add("particles: genre inconnu \"" + kind + "\" (" + String.join("|", PARTICLE_KINDS) + ")");
					continue;
				}
				particles.add(new Particle(p[0], p[1], p[2], kind, Math.max(0, Math.min(40, rate))));
			}
		}
		String profile = string(o, "sound_profile", type.defaultSoundProfile());
		if (profile.isBlank()) {
			profile = type.defaultSoundProfile();
		}
		String theme = string(o, "theme", type.id());
		List<Attachment> attachments = attachments(o, w);
		List<Door> doors = doors(o, w);
		List<String> dyeable = dyeable(o, w); // 1.47.0 (team C)
		CaravanSpec spec = new CaravanSpec(type, seats, hitch, shaft, horse, reins, front, rear, boxes, dims, focus, anchors, lights, particles,
				profile.trim(), theme, false, w);
		spec.attachments = List.copyOf(attachments);
		spec.doors = List.copyOf(doors);
		spec.dyeable = dyeable;
		return spec;
	}

	/**
	 * Reads the {@code "doors"} of a descriptor (1.43.0): absent gives none, without a warning; a wrong entry is skipped
	 * (or its wrong value replaced by the default) and listed in {@code w} (French). Public for the gametest and tools.
	 */
	public static List<Door> doors(JsonObject o, List<String> w) {
		List<Door> out = new ArrayList<>();
		if (o == null || !o.has("doors") || o.get("doors").isJsonNull()) {
			return out;
		}
		if (!o.get("doors").isJsonArray()) {
			w.add("doors n'est pas un tableau");
			return out;
		}
		for (JsonElement e : o.getAsJsonArray("doors")) {
			if (!e.isJsonObject()) {
				w.add("doors: entrée invalide " + e);
				continue;
			}
			if (out.size() >= MAX_DOORS) {
				w.add("doors: plus de " + MAX_DOORS + " battants, les suivants sont ignorés");
				break;
			}
			JsonObject d = e.getAsJsonObject();
			String bone = string(d, "bone", "").trim();
			String low = bone.toLowerCase(Locale.ROOT);
			if (!low.equals("porte") && !low.startsWith("porte_")) {
				w.add("doors: os \"" + bone + "\" refusé (un battant s'appelle porte ou porte_<suffixe>)");
				continue;
			}
			boolean twice = false;
			for (Door x : out) {
				twice |= x.bone().equalsIgnoreCase(bone);
			}
			if (twice) {
				w.add("doors: os \"" + bone + "\" déclaré deux fois (le second est ignoré)");
				continue;
			}
			int axis = 1;
			if (d.has("axis")) {
				String a = string(d, "axis", "").trim().toLowerCase(Locale.ROOT);
				axis = a.equals("x") ? 0 : a.equals("y") ? 1 : a.equals("z") ? 2 : -1;
				if (axis < 0) {
					w.add("doors." + bone + ".axis inconnu \"" + a + "\" (x, y ou z) : y");
					axis = 1;
				}
			}
			double angle;
			if (!d.has("angle")) {
				w.add("doors." + bone + ".angle absent : " + (int) DEFAULT_DOOR_ANGLE);
				angle = DEFAULT_DOOR_ANGLE;
			} else {
				angle = number(d, "angle", DEFAULT_DOOR_ANGLE, w, "doors." + bone + ".angle");
			}
			if (Math.abs(angle) > 180) {
				w.add("doors." + bone + ".angle hors de -180..180 (" + angle + ")");
				angle = Math.max(-180, Math.min(180, angle));
			}
			if (Math.abs(angle) < 1) {
				w.add("doors." + bone + ".angle nul : le battant ne s'ouvrira pas");
			}
			out.add(new Door(bone, axis, angle));
		}
		return out;
	}

	/** The most attachments a caravan draws (a descriptor's beyond are ignored, with a warning). */
	public static final int MAX_ATTACHMENTS = 64;

	/**
	 * Reads the {@code "attachments"} of a descriptor (1.42.0): the wrong entries are skipped and listed in {@code w}
	 * (French). Public for the gametest's own descriptor.
	 */
	public static List<Attachment> attachments(JsonObject o, List<String> w) {
		List<Attachment> out = new ArrayList<>();
		if (o == null || !o.has("attachments")) {
			return out;
		}
		if (!o.get("attachments").isJsonArray()) {
			w.add("attachments n'est pas un tableau");
			return out;
		}
		for (JsonElement e : o.getAsJsonArray("attachments")) {
			if (!e.isJsonObject()) {
				w.add("attachments: entrée invalide " + e);
				continue;
			}
			if (out.size() >= MAX_ATTACHMENTS) {
				w.add("attachments: plus de " + MAX_ATTACHMENTS + " pièces, les suivantes sont ignorées");
				break;
			}
			JsonObject a = e.getAsJsonObject();
			String item = id(string(a, "item", ""));
			String fallback = a.has("fallback") && !a.get("fallback").isJsonNull() ? id(string(a, "fallback", "")) : null;
			if (item == null) {
				w.add("attachments: \"item\" absent ou invalide " + a);
				continue;
			}
			double[] pos = vec(a, "pos", null, w, "attachments.pos");
			if (pos == null) {
				continue;
			}
			double[] rot = a.has("rot") ? vec(a, "rot", v(0, 0, 0), w, "attachments.rot") : v(0, 0, 0);
			double scale = number(a, "scale", 1, w, "attachments.scale");
			if (!(scale > 0.01 && scale <= 4)) {
				w.add("attachments.scale hors de 0,01..4 (" + scale + ")");
				scale = Math.max(0.01, Math.min(4, Double.isFinite(scale) ? scale : 1));
			}
			String light = string(a, "light", "aucune").trim().toLowerCase(Locale.ROOT);
			if (light.equals("âme")) {
				light = "ame";
			}
			if (!LIGHTS.contains(light)) {
				w.add("attachments.light inconnue \"" + light + "\" (" + String.join("|", LIGHTS) + ")");
				light = "aucune";
			}
			Map<String, String> state = new LinkedHashMap<>();
			if (a.has("state") && a.get("state").isJsonObject()) {
				for (Map.Entry<String, JsonElement> p : a.getAsJsonObject("state").entrySet()) {
					if (p.getValue().isJsonPrimitive()) {
						state.put(p.getKey(), p.getValue().getAsString());
					}
				}
			}
			boolean block = !a.has("block") || !a.get("block").isJsonPrimitive() || a.get("block").getAsBoolean();
			boolean hang = a.has("hang") && a.get("hang").isJsonPrimitive() && a.get("hang").getAsBoolean();
			double chain = Math.max(0, Math.min(48, number(a, "chain", 4, w, "attachments.chain")));
			// 1.45.0: inside the body, not drawn while the door is closed and the camera outside (caravanes.interiorCulling)
			boolean interior = a.has("interior") && a.get("interior").isJsonPrimitive() && a.get("interior").getAsBoolean();
			out.add(new Attachment(string(a, "bone", "").trim(), item, fallback, block, Collections.unmodifiableMap(state), pos, rot, scale, light,
					hang, chain, interior));
		}
		return out;
	}

	/** A namespaced id, {@code minecraft:} when none is given, lower case; null when empty or malformed. */
	static String id(String s) {
		if (s == null) {
			return null;
		}
		String t = s.trim().toLowerCase(Locale.ROOT);
		if (t.isEmpty()) {
			return null;
		}
		if (!t.contains(":")) {
			t = "minecraft:" + t;
		}
		return t.matches("[a-z0-9_.-]+:[a-z0-9_./-]+") ? t : null;
	}

	private static double[] v(double x, double y, double z) {
		return new double[] {x, y, z};
	}

	private static JsonArray array(JsonObject o, String key, List<String> w) {
		if (!o.has(key)) {
			w.add(key + " absent");
			return null;
		}
		if (!o.get(key).isJsonArray()) {
			w.add(key + " n'est pas un tableau");
			return null;
		}
		return o.getAsJsonArray(key);
	}

	/** {@code n} finite numbers of a JSON array, or null. */
	static double[] numbers(JsonElement e, int n) {
		if (e == null || !e.isJsonArray() || e.getAsJsonArray().size() != n) {
			return null;
		}
		double[] out = new double[n];
		for (int i = 0; i < n; i++) {
			JsonElement x = e.getAsJsonArray().get(i);
			if (!x.isJsonPrimitive() || !x.getAsJsonPrimitive().isNumber()) {
				return null;
			}
			out[i] = x.getAsDouble();
			if (!Double.isFinite(out[i])) {
				return null;
			}
		}
		return out;
	}

	private static double[] vec(JsonObject o, String key, double[] def, List<String> w, String label) {
		if (!o.has(key)) {
			w.add(label + " absent");
			return def;
		}
		double[] p = numbers(o.get(key), 3);
		if (p == null) {
			w.add(label + " invalide (3 nombres attendus)");
			return def;
		}
		return p;
	}

	private static double number(JsonObject o, String key, double def, List<String> w, String label) {
		if (!o.has(key)) {
			return def;
		}
		JsonElement e = o.get(key);
		if (!e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber() || !Double.isFinite(e.getAsDouble())) {
			w.add(label + " invalide");
			return def;
		}
		return e.getAsDouble();
	}

	private static double positive(JsonObject o, String key, double def, List<String> w) {
		double x = number(o, key, def, w, key);
		if (!o.has(key)) {
			w.add(key + " absent");
		}
		if (!(x > 0.05)) {
			w.add(key + " doit être positif");
			return def;
		}
		return x;
	}

	private static String string(JsonObject o, String key, String def) {
		JsonElement e = o.get(key);
		return e != null && e.isJsonPrimitive() ? e.getAsString() : def;
	}

	// ------------------------------------------------------------------ fields

	public CaravanType type() {
		return type;
	}

	/** The five places, the bench first. */
	public List<Seat> seats() {
		return seats;
	}

	public Seat seat(int index) {
		return seats.get(Math.max(0, Math.min(SEATS - 1, index)));
	}

	/** The hitch point (the kingpin the shafts turn about), local. */
	public double[] hitch() {
		return hitch.clone();
	}

	public double shaftLength() {
		return shaftLength;
	}

	/** Where the horse stands at rest (the shafts straight), local: the origin of its model. */
	public double[] horseOffset() {
		return horseOffset.clone();
	}

	/** The driver's hands (where the reins start), local. */
	public double[] reins() {
		return reins.clone();
	}

	public double frontRadius() {
		return frontRadius;
	}

	public double rearRadius() {
		return rearRadius;
	}

	/** The collision boxes of the body, local {@code {x1, y1, z1, x2, y2, z2}}. */
	public List<double[]> boxes() {
		return boxes;
	}

	/** {length, width, height} with the horse (the pilot camera frames it). */
	public double[] dimensions() {
		return dimensions.clone();
	}

	public double[] cameraFocus() {
		return cameraFocus.clone();
	}

	/** The named sound anchors of the descriptor (the horse's and the hooves' follow the horse: see {@code CaravanEntity}). */
	public Map<String, double[]> soundAnchors() {
		return soundAnchors;
	}

	public List<double[]> lights() {
		return lights;
	}

	public List<Particle> particles() {
		return particles;
	}

	/** The vanilla and mod blocks and items drawn on it (1.42.0; empty when none). */
	public List<Attachment> attachments() {
		return attachments;
	}

	/** Its animated door leaves (1.43.0; empty when the descriptor has no {@code doors}). */
	public List<Door> doors() {
		return doors;
	}

	/** 1.47.0 (team C): the names of its cloth groups and elements, dyed by the owner (empty: nothing to dye). */
	public List<String> dyeable() {
		return dyeable;
	}

	/** Reads the {@code "dyeable"} of a descriptor (1.47.0): strings only, the others skipped and listed in {@code w}. */
	public static List<String> dyeable(JsonObject o, List<String> w) {
		List<String> out = new ArrayList<>();
		if (o == null || !o.has("dyeable") || o.get("dyeable").isJsonNull()) {
			return List.copyOf(out);
		}
		if (!o.get("dyeable").isJsonArray()) {
			w.add("dyeable n'est pas un tableau");
			return List.copyOf(out);
		}
		for (JsonElement e : o.getAsJsonArray("dyeable")) {
			if (e.isJsonPrimitive() && e.getAsJsonPrimitive().isString() && !e.getAsString().isBlank()) {
				out.add(e.getAsString().trim());
			} else {
				w.add("dyeable: entrée invalide " + e);
			}
		}
		return List.copyOf(out);
	}

	public String soundProfile() {
		return soundProfile;
	}

	public String theme() {
		return theme;
	}

	/** True for the provisional descriptor (the file is missing or could not be read). */
	public boolean provisional() {
		return provisional;
	}

	/** What was wrong in the file (French, empty when nothing). */
	public List<String> warnings() {
		return warnings;
	}

	// ------------------------------------------------------------------ derived measures

	/** Horizontal distance from the hitch to the horse's origin along the shafts (at least half a block). */
	public double horseDistance() {
		return Math.max(0.5, Math.hypot(horseOffset[0] - hitch[0], horseOffset[2] - hitch[2]));
	}

	/** Extent of the body's boxes: {minX, minY, minZ, maxX, maxY, maxZ}. */
	public double[] bodyBounds() {
		double[] b = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
		for (double[] x : boxes) {
			for (int a = 0; a < 3; a++) {
				b[a] = Math.min(b[a], x[a]);
				b[a + 3] = Math.max(b[a + 3], x[a + 3]);
			}
		}
		return b;
	}

	/** The rear axle's z (the trailer's axle the body turns about): a quarter of the body's length from its rear. */
	public double rearAxleZ() {
		double[] b = bodyBounds();
		return Math.min(hitch[2] - 1.0, b[2] + 0.25 * (b[5] - b[2]));
	}

	/** The front axle's z: just behind the hitch (the kingpin is above it). */
	public double frontAxleZ() {
		return Math.max(rearAxleZ() + 0.8, hitch[2] - 0.2);
	}

	/** Half the track of the wheels (they are on the sides of the body). */
	public double halfTrack() {
		double[] b = bodyBounds();
		return Math.max(0.5, Math.min(1.5, (b[3] - b[0]) / 2 - 0.05));
	}

	/** Distance from the hitch back to the rear axle (the trailer's length for the kinematics). */
	public double trailerLength() {
		return Math.max(0.8, hitch[2] - rearAxleZ());
	}
}
