package fr.medievalships.core;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.function.Consumer;
import java.util.function.Function;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * 1.42.0: a vehicle sound profile, {@code assets/medievalships/vehicles/sounds/<id>.json} (format: docs/CAMERA_ET_SONS.md),
 * read by the client's sound engine ({@code client.vehicle.VehicleSounds}, driven by {@link VehicleSoundMixer}). Pure
 * parsing (Gson), no game classes.
 *
 * <p>A profile is a list of layers — {@code loop} (one repeating instance whose volume and pitch follow the vehicle every
 * tick) or {@code random} (isolated sounds every {@code interval} ticks divided by {@code rate}) — each played at a named
 * anchor of the vehicle, plus an optional impact sound. Volume, pitch and rate are a base times curves of the vehicle's
 * normalised state ({@link Inputs}: speed, turn, acceleration, roughness). {@code include} adds the layers of other
 * profiles, recursively (their layers only: {@code cull_distance} and {@code impact} are each profile's own); a layer of
 * the same id defined later (the including profile last) replaces the earlier one.
 * Anything invalid is skipped with a warning; nothing in a profile can throw.
 */
public final class VehicleSoundProfile {
	/** {@code sound} token: the step sound of the block under the anchor (hooves). */
	public static final String SURFACE_STEP = "@surface_step";
	/** {@code sound} token: the same, lower and louder (wheels). */
	public static final String SURFACE_STEP_HEAVY = "@surface_step_heavy";
	/** Beyond this distance (blocks) nothing of a vehicle is played, unless its profile says otherwise. */
	public static final double DEFAULT_CULL_DISTANCE = 48.0;
	/** Includes deeper than this are ignored (a cycle is cut earlier, at its first repetition). */
	public static final int MAX_INCLUDE_DEPTH = 8;
	/** The inputs a curve can follow. */
	public static final List<String> INPUTS = List.of("speed", "turn", "accel", "rough");
	/**
	 * {@code accel} (-1..1) beyond which the vehicle is accelerating ({@code > this}) or slowing down ({@code < -this});
	 * in between it cruises (neither {@code "accelerating": true} nor {@code "accelerating": false} holds).
	 */
	public static final double ACCEL_THRESHOLD = 0.15;

	public enum Kind {
		LOOP, RANDOM
	}

	/** A curve: points (x, y) sorted by x, linear in between, flat beyond the ends; no points = 1. */
	public record Curve(double[] xs, double[] ys) {
		public static final Curve ONE = new Curve(new double[0], new double[0]);

		public double at(double x) {
			int n = xs.length;
			if (n == 0) {
				return 1.0;
			}
			if (x <= xs[0]) {
				return ys[0];
			}
			if (x >= xs[n - 1]) {
				return ys[n - 1];
			}
			for (int i = 1; i < n; i++) {
				if (x <= xs[i]) {
					double span = xs[i] - xs[i - 1];
					double t = span <= 0 ? 1 : (x - xs[i - 1]) / span;
					return ys[i - 1] + (ys[i] - ys[i - 1]) * t;
				}
			}
			return ys[n - 1];
		}
	}

	/**
	 * The vehicle's normalised state for one tick (see {@link VehicleSoundMixer#inputs}): {@code speed}, {@code turn},
	 * {@code rough} 0..1, {@code accel} -1..1 (negative: slowing down).
	 */
	public record Inputs(double speed, double turn, double accel, double rough, boolean moving, boolean accelerating) {
		/** Slowing down ({@code "accelerating": false} of a {@code when}). */
		public boolean slowingDown() {
			return accel < -ACCEL_THRESHOLD;
		}

		public double get(String name) {
			return switch (name) {
				case "speed" -> speed;
				case "turn" -> turn;
				case "accel" -> accel;
				case "rough" -> rough;
				default -> 0;
			};
		}
	}

	/** A value: {@code base} times every curve of an input; {@code jitter}: ± that share, drawn at each sound. */
	public record Shape(double base, double jitter, Map<String, Curve> curves) {
		public static final Shape ONE = new Shape(1, 0, Map.of());

		public double value(Inputs in) {
			double v = base;
			for (Map.Entry<String, Curve> e : curves.entrySet()) {
				v *= e.getValue().at(in.get(e.getKey()));
			}
			return v;
		}
	}

	/**
	 * When a layer plays (every condition must hold; null = either). {@code accelerating}: true = accelerating, false =
	 * <b>slowing down</b> (not merely "not accelerating": a cruising vehicle matches neither).
	 */
	public record When(double minSpeed, double maxSpeed, double minTurn, double maxTurn, double minRough, double maxRough, Boolean moving,
			Boolean accelerating) {
		public static final When ALWAYS = new When(0, Double.MAX_VALUE, 0, Double.MAX_VALUE, 0, Double.MAX_VALUE, null, null);

		public boolean test(Inputs in) {
			return in.speed() >= minSpeed && in.speed() <= maxSpeed && in.turn() >= minTurn && in.turn() <= maxTurn && in.rough() >= minRough
					&& in.rough() <= maxRough && (moving == null || moving == in.moving())
					&& (accelerating == null || (accelerating ? in.accel() > ACCEL_THRESHOLD : in.accel() < -ACCEL_THRESHOLD));
		}
	}

	/**
	 * A layer.
	 *
	 * @param id          unique within the resolved profile (the engine keeps one loop instance per id)
	 * @param sound       a sound event id ({@code medievalships:vehicle.water.lap_loop}, {@code minecraft:entity.horse.breathe}...)
	 *                    or a token ({@link #SURFACE_STEP}, {@link #SURFACE_STEP_HEAVY})
	 * @param anchor      the vehicle's anchor the sound comes from (missing on a vehicle: {@code hull}, then its origin)
	 * @param fadeTicks   loop: fade in / out length
	 * @param intervalMin random: ticks between two sounds at rate 1 (drawn in [min, max] each time)
	 * @param spread      random: half extents (local x, y, z blocks) of the random offset around the anchor
	 */
	public record Layer(String id, Kind kind, String sound, String anchor, Shape volume, Shape pitch, Shape rate, int fadeTicks,
			int intervalMin, int intervalMax, double[] spread, When when) {
		public boolean surfaceToken() {
			return sound.startsWith("@");
		}
	}

	/** The impact sound: played at a collision at least {@code min} strong (0..1), louder for a harder one. */
	public record Impact(String sound, String anchor, double min, Shape volume, Shape pitch) {
	}

	private final String id;
	private final double cullDistance;
	private final List<Layer> layers;
	private final Impact impact;

	public VehicleSoundProfile(String id, double cullDistance, List<Layer> layers, Impact impact) {
		this.id = id;
		this.cullDistance = cullDistance;
		this.layers = Collections.unmodifiableList(new ArrayList<>(layers));
		this.impact = impact;
	}

	public String id() {
		return id;
	}

	/** Beyond this distance from the listener the vehicle is silent (its controller is closed). */
	public double cullDistance() {
		return cullDistance;
	}

	public List<Layer> layers() {
		return layers;
	}

	/** May be null. */
	public Impact impact() {
		return impact;
	}

	/** Nothing to play at all. */
	public boolean silent() {
		return layers.isEmpty() && impact == null;
	}

	// ------------------------------------------------------------------ reading

	/**
	 * Reads profile {@code id} and, recursively, what it includes.
	 *
	 * @param loader the JSON of a profile by id, or null when there is none (a missing file)
	 * @param warn   receives one line per problem (missing include, cycle, invalid layer...)
	 * @return the resolved profile, or null when {@code id} itself does not exist
	 */
	public static VehicleSoundProfile resolve(String id, Function<String, JsonObject> loader, Consumer<String> warn) {
		JsonObject root = safeLoad(loader, id, warn);
		if (root == null) {
			return null;
		}
		Map<String, Layer> layers = new LinkedHashMap<>();
		double[] cull = {Double.NaN};
		Impact[] impact = {null};
		Set<String> visiting = new HashSet<>();
		collect(id, root, loader, warn, visiting, 0, layers, cull, impact);
		return new VehicleSoundProfile(id, Double.isNaN(cull[0]) ? DEFAULT_CULL_DISTANCE : cull[0], new ArrayList<>(layers.values()), impact[0]);
	}

	/** Reads one profile without includes (tests). */
	public static VehicleSoundProfile parse(String id, JsonObject root, Consumer<String> warn) {
		return resolve(id, other -> other.equals(id) ? root : null, warn);
	}

	private static JsonObject safeLoad(Function<String, JsonObject> loader, String id, Consumer<String> warn) {
		try {
			return loader.apply(id);
		} catch (RuntimeException e) {
			warn.accept("profil " + id + " illisible : " + e.getMessage());
			return null;
		}
	}

	private static void collect(String id, JsonObject root, Function<String, JsonObject> loader, Consumer<String> warn, Set<String> visiting,
			int depth, Map<String, Layer> layers, double[] cull, Impact[] impact) {
		visiting.add(id);
		// the included profiles first: this profile's own layers come after and replace theirs
		JsonArray includes = array(root, "include");
		if (includes != null) {
			for (JsonElement e : includes) {
				String other = string(e);
				if (other == null || other.isBlank()) {
					warn.accept(id + " : include invalide " + e);
					continue;
				}
				if (visiting.contains(other)) {
					warn.accept(id + " : include circulaire de " + other + " ignoré");
					continue;
				}
				if (depth + 1 > MAX_INCLUDE_DEPTH) {
					warn.accept(id + " : includes trop profonds, " + other + " ignoré");
					continue;
				}
				JsonObject sub = safeLoad(loader, other, warn);
				if (sub == null) {
					warn.accept(id + " : profil inclus introuvable " + other);
					continue;
				}
				collect(other, sub, loader, warn, visiting, depth + 1, layers, cull, impact);
			}
		}
		// the distance and the impact are each profile's own: an included profile gives its layers only
		Double c = depth == 0 ? number(root, "cull_distance") : null;
		if (c != null && c > 0) {
			cull[0] = Math.min(512, c);
		}
		JsonArray list = array(root, "layers");
		if (list != null) {
			int n = 0;
			for (JsonElement e : list) {
				n++;
				if (!e.isJsonObject()) {
					warn.accept(id + " : couche " + n + " n'est pas un objet");
					continue;
				}
				Layer l = layer(id, n, e.getAsJsonObject(), warn);
				if (l != null) {
					layers.remove(l.id()); // a later definition replaces an earlier one (and takes its place at the end)
					layers.put(l.id(), l);
				}
			}
		}
		if (depth == 0 && root.has("impact")) {
			Impact i = impact(id, root.get("impact"), warn);
			if (i != null) {
				impact[0] = i;
			}
		}
		visiting.remove(id);
	}

	private static Layer layer(String profile, int n, JsonObject o, Consumer<String> warn) {
		String sound = string(o.get("sound"));
		if (sound == null || sound.isBlank()) {
			warn.accept(profile + " : couche " + n + " sans son");
			return null;
		}
		sound = sound.trim();
		if (sound.startsWith("@") && !sound.equals(SURFACE_STEP) && !sound.equals(SURFACE_STEP_HEAVY)) {
			warn.accept(profile + " : jeton inconnu " + sound);
			return null;
		}
		String id = string(o.get("id"));
		if (id == null || id.isBlank()) {
			id = "couche_" + n;
		}
		String kindName = string(o.get("kind"));
		Kind kind;
		if (kindName == null) {
			kind = o.has("interval") ? Kind.RANDOM : Kind.LOOP;
		} else {
			switch (kindName.toLowerCase(Locale.ROOT)) {
				case "loop" -> kind = Kind.LOOP;
				case "random" -> kind = Kind.RANDOM;
				default -> {
					warn.accept(profile + " : couche " + id + " de type inconnu " + kindName);
					return null;
				}
			}
		}
		if (kind == Kind.LOOP && sound.startsWith("@")) {
			warn.accept(profile + " : couche " + id + " : un jeton de surface ne peut être qu'aléatoire (kind random)");
			return null;
		}
		String anchor = string(o.get("anchor"));
		int[] interval = {60, 200};
		JsonArray iv = array(o, "interval");
		if (iv != null && iv.size() >= 1) {
			Double a = number(iv.get(0));
			Double b = iv.size() >= 2 ? number(iv.get(1)) : a;
			if (a != null && b != null) {
				interval[0] = (int) Math.max(1, Math.round(Math.min(a, b)));
				interval[1] = (int) Math.max(interval[0], Math.round(Math.max(a, b)));
			}
		}
		double[] spread = {0, 0, 0};
		JsonArray sp = array(o, "spread");
		if (sp != null) {
			for (int k = 0; k < 3 && k < sp.size(); k++) {
				Double v = number(sp.get(k));
				spread[k] = v == null ? 0 : Math.max(0, Math.min(64, v));
			}
		}
		Double fade = number(o, "fade_ticks");
		return new Layer(id, kind, sound, anchor == null || anchor.isBlank() ? "hull" : anchor.trim(), shape(profile, id, o.get("volume"), 1, warn),
				shape(profile, id, o.get("pitch"), 1, warn), shape(profile, id, o.get("rate"), 1, warn),
				fade == null ? 10 : (int) Math.max(0, Math.min(400, Math.round(fade))), interval[0], interval[1], spread, when(o.get("when")));
	}

	private static Impact impact(String profile, JsonElement e, Consumer<String> warn) {
		if (e == null || !e.isJsonObject()) {
			warn.accept(profile + " : impact invalide");
			return null;
		}
		JsonObject o = e.getAsJsonObject();
		String sound = string(o.get("sound"));
		if (sound == null || sound.isBlank() || sound.startsWith("@")) {
			warn.accept(profile + " : impact sans son valide");
			return null;
		}
		String anchor = string(o.get("anchor"));
		Double min = number(o, "min");
		return new Impact(sound.trim(), anchor == null || anchor.isBlank() ? "bow" : anchor.trim(), min == null ? 0.1 : Math.max(0, min),
				shape(profile, "impact", o.get("volume"), 1, warn), shape(profile, "impact", o.get("pitch"), 1, warn));
	}

	private static Shape shape(String profile, String layer, JsonElement e, double defaultBase, Consumer<String> warn) {
		if (e == null || e.isJsonNull()) {
			return new Shape(defaultBase, 0, Map.of());
		}
		Double plain = number(e);
		if (plain != null) {
			return new Shape(plain, 0, Map.of());
		}
		if (!e.isJsonObject()) {
			warn.accept(profile + " : " + layer + " : valeur invalide " + e);
			return new Shape(defaultBase, 0, Map.of());
		}
		JsonObject o = e.getAsJsonObject();
		Double base = number(o, "base");
		Double jitter = number(o, "jitter");
		Map<String, Curve> curves = new LinkedHashMap<>();
		for (Map.Entry<String, JsonElement> entry : o.entrySet()) {
			String key = entry.getKey();
			if (key.equals("base") || key.equals("jitter")) {
				continue;
			}
			if (!INPUTS.contains(key)) {
				warn.accept(profile + " : " + layer + " : entrée inconnue " + key);
				continue;
			}
			Curve c = curve(entry.getValue());
			if (c == null) {
				warn.accept(profile + " : " + layer + " : courbe " + key + " invalide");
				continue;
			}
			curves.put(key, c);
		}
		return new Shape(base == null ? defaultBase : base, jitter == null ? 0 : Math.max(0, Math.min(1, jitter)), curves);
	}

	/** {@code [[x, y], ...]} (sorted here), or a single number (constant). */
	static Curve curve(JsonElement e) {
		Double plain = number(e);
		if (plain != null) {
			return new Curve(new double[] {0}, new double[] {plain});
		}
		if (e == null || !e.isJsonArray()) {
			return null;
		}
		List<double[]> points = new ArrayList<>();
		for (JsonElement p : e.getAsJsonArray()) {
			if (!p.isJsonArray() || p.getAsJsonArray().size() < 2) {
				return null;
			}
			Double x = number(p.getAsJsonArray().get(0)), y = number(p.getAsJsonArray().get(1));
			if (x == null || y == null) {
				return null;
			}
			points.add(new double[] {x, y});
		}
		if (points.isEmpty()) {
			return null;
		}
		points.sort((a, b) -> Double.compare(a[0], b[0]));
		double[] xs = new double[points.size()], ys = new double[points.size()];
		for (int i = 0; i < xs.length; i++) {
			xs[i] = points.get(i)[0];
			ys[i] = points.get(i)[1];
		}
		return new Curve(xs, ys);
	}

	private static When when(JsonElement e) {
		if (e == null || !e.isJsonObject()) {
			return When.ALWAYS;
		}
		JsonObject o = e.getAsJsonObject();
		return new When(orElse(number(o, "min_speed"), 0), orElse(number(o, "max_speed"), Double.MAX_VALUE), orElse(number(o, "min_turn"), 0),
				orElse(number(o, "max_turn"), Double.MAX_VALUE), orElse(number(o, "min_rough"), 0), orElse(number(o, "max_rough"), Double.MAX_VALUE),
				bool(o.get("moving")), bool(o.get("accelerating")));
	}

	private static double orElse(Double v, double d) {
		return v == null ? d : v;
	}

	private static Boolean bool(JsonElement e) {
		if (e == null || e.isJsonNull() || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isBoolean()) {
			return null;
		}
		return e.getAsBoolean();
	}

	private static JsonArray array(JsonObject o, String key) {
		JsonElement e = o.get(key);
		return e != null && e.isJsonArray() ? e.getAsJsonArray() : null;
	}

	private static String string(JsonElement e) {
		return e != null && e.isJsonPrimitive() && e.getAsJsonPrimitive().isString() ? e.getAsString() : null;
	}

	private static Double number(JsonObject o, String key) {
		return number(o.get(key));
	}

	private static Double number(JsonElement e) {
		if (e == null || !e.isJsonPrimitive() || !e.getAsJsonPrimitive().isNumber()) {
			return null;
		}
		double d = e.getAsDouble();
		return Double.isFinite(d) ? d : null;
	}
}
