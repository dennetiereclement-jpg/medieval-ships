package fr.medievalships.core;

import java.io.Reader;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Consumer;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The triggered animations of the battlefield's siege engines (1.40.0, « Champ de bataille » series 2): the trebuchet's
 * {@code tir} and {@code retour}, the ballista's {@code tension}, {@code tir} and {@code rechargement}, the ram's
 * {@code frappe}, the siege towers' {@code roues}, the great tower's {@code passerelle_ouvre} and {@code passerelle_ferme}.
 * They are keyframe animations of the model ({@code "animations"} of the {@code .bbmodel}, the Blockbench format the ship
 * models use: a name, a mode {@code "loop"}, {@code "once"} or {@code "hold"} and a length in seconds, {@link Clip}),
 * started by an admin ({@code /bataille anim}) and played by every client that sees the engine. Nothing here touches the
 * world: the projectiles are only animated geometry, without damage, block change or entity.
 *
 * <p>The block entity keeps the animation, the game tick it started at and whether the command asked for it to loop; the
 * renderer samples it ({@link #sampleTime}): a {@code loop} animation (or any one started with {@code boucle}) wraps round,
 * a {@code hold} one plays once and keeps its last pose until another command or {@code stop}, a {@code once} one plays once
 * and goes back to rest. Beyond the animation distance, or with {@code siegeAnimations} off, the engine is drawn still:
 * at rest, or in the final pose of a {@code hold} animation ({@link #frozenTime}).
 *
 * <p>The sounds and dust are the descriptor's ({@code "anims"} of {@code bataille/<id>.json}, {@link Spec}):
 * {@code {"tir": {"length": 3.5, "events": [[0.0, "creak"], [0.35, "release"], [3.3, "impact", "fx_impact_0"]]}}}, the
 * events of {@link #EVENT_TYPES} at their time (seconds) and, for {@code impact} and {@code dust}, the empty bone
 * {@code fx_impact_<n>} where they happen. The clients play them between two ticks ({@link #eventsBetween}), once per cycle
 * of a looping animation.
 */
public final class SiegeAnimation {
	/** How an animation ends, as Blockbench says it. */
	public enum Loop {
		/** Wraps round for ever. */
		LOOP,
		/** Plays once, then back to rest. */
		ONCE,
		/** Plays once, then keeps its last pose. */
		HOLD;

		/** The mode of a Blockbench {@code "loop"} value ({@code "loop"}, {@code "hold"}, anything else: once). */
		public static Loop of(String s) {
			String v = s == null ? "" : s.trim().toLowerCase(Locale.ROOT);
			return "loop".equals(v) ? LOOP : "hold".equals(v) ? HOLD : ONCE;
		}

		/** The word of the commands' messages: « en boucle », « une fois, puis pose finale gardée », « une fois ». */
		public String french() {
			return switch (this) {
				case LOOP -> "en boucle";
				case HOLD -> "une fois, pose finale gardée";
				case ONCE -> "une fois";
			};
		}
	}

	/** One animation of a model: its name, its mode and its length (seconds). */
	public record Clip(String name, Loop loop, double length) {
	}

	/** One event of the descriptor: its time (seconds from the start), its type ({@link #EVENT_TYPES}), its point (or null). */
	public record Event(double time, String type, String point) {
	}

	/** The events of one animation in the descriptor, and the length the descriptor gives it (seconds, 0 when absent). */
	public record Spec(double length, List<Event> events) {
	}

	/**
	 * The event types of the descriptors: wood creaking, the mechanism's release, the ballista's string, the projectile's
	 * whoosh, its impact (a dull blow and dust at the named point), dust alone, wooden wheels rolling, a chain.
	 */
	public static final List<String> EVENT_TYPES = List.of("creak", "release", "twang", "whoosh", "impact", "dust", "wheel", "chain");

	/** The longest animation a command may start (seconds): nothing longer is ever sampled. */
	public static final double MAX_LENGTH = 120.0;

	/** The names of the block entity's saved data. */
	public static final String KEY_ANIM = "siege_anim", KEY_START = "siege_start", KEY_LOOP = "siege_loop";

	/** The word that stops an animation in the command ({@code /bataille anim <pos> stop}); never an animation's name. */
	public static final String STOP = "stop";

	private SiegeAnimation() {
	}

	// ------------------------------------------------------------------ reading

	/**
	 * The animations of a model file ({@code "animations"} of a {@code .bbmodel}), in the file's order; empty when it has
	 * none or is not valid JSON. Only the names, modes and lengths are read (the keyframes are the renderer's).
	 */
	public static List<Clip> readClips(Reader bbmodel) {
		try {
			JsonElement e = JsonParser.parseReader(bbmodel);
			return e.isJsonObject() ? clips(e.getAsJsonObject()) : List.of();
		} catch (RuntimeException ex) {
			return List.of();
		}
	}

	/** The animations of a parsed model. */
	public static List<Clip> clips(JsonObject root) {
		List<Clip> out = new ArrayList<>();
		if (root == null || !root.has("animations") || !root.get("animations").isJsonArray()) {
			return out;
		}
		for (JsonElement e : root.getAsJsonArray("animations")) {
			if (!e.isJsonObject()) {
				continue;
			}
			JsonObject a = e.getAsJsonObject();
			if (!a.has("name") || !a.get("name").isJsonPrimitive()) {
				continue;
			}
			String name = a.get("name").getAsString().trim();
			double length = 0;
			try {
				length = a.has("length") ? a.get("length").getAsDouble() : 0;
			} catch (RuntimeException ex) {
				length = 0;
			}
			if (!name.isEmpty() && validName(name)) {
				out.add(new Clip(name, Loop.of(a.has("loop") && a.get("loop").isJsonPrimitive() ? a.get("loop").getAsString() : "once"),
						Double.isFinite(length) ? Math.max(0, Math.min(MAX_LENGTH, length)) : 0));
			}
		}
		return out;
	}

	/** Is this a name a command can give (letters, digits, {@code _} or {@code -}; never {@value #STOP})? */
	public static boolean validName(String name) {
		if (name == null || name.isEmpty() || name.length() > 64 || STOP.equals(name)) {
			return false;
		}
		for (int i = 0; i < name.length(); i++) {
			char c = name.charAt(i);
			if (!(Character.isLetterOrDigit(c) || c == '_' || c == '-')) {
				return false;
			}
		}
		return true;
	}

	/**
	 * The events of a descriptor ({@code "anims"}), by animation; empty without the field. A malformed event (not an array
	 * of a number and a type, an unknown type) is skipped, never an error: a generator's slip never stops the mod. The events
	 * of an animation are sorted by time.
	 */
	public static Map<String, Spec> readSpecs(JsonObject descriptor) {
		if (descriptor == null || !descriptor.has("anims") || !descriptor.get("anims").isJsonObject()) {
			return Map.of();
		}
		Map<String, Spec> out = new LinkedHashMap<>();
		for (Map.Entry<String, JsonElement> e : descriptor.getAsJsonObject("anims").entrySet()) {
			if (!e.getValue().isJsonObject()) {
				continue;
			}
			JsonObject o = e.getValue().getAsJsonObject();
			double length = 0;
			try {
				length = o.has("length") ? o.get("length").getAsDouble() : 0;
			} catch (RuntimeException ex) {
				length = 0;
			}
			List<Event> events = new ArrayList<>();
			if (o.has("events") && o.get("events").isJsonArray()) {
				for (JsonElement ev : o.getAsJsonArray("events")) {
					Event parsed = event(ev);
					if (parsed != null) {
						events.add(parsed);
					}
				}
			}
			events.sort((a, b) -> Double.compare(a.time(), b.time()));
			out.put(e.getKey(), new Spec(Double.isFinite(length) ? Math.max(0, Math.min(MAX_LENGTH, length)) : 0, List.copyOf(events)));
		}
		return Collections.unmodifiableMap(out);
	}

	/** One event {@code [time, "type"]} or {@code [time, "type", "point"]}, or null when it is not one. */
	static Event event(JsonElement e) {
		if (!e.isJsonArray()) {
			return null;
		}
		JsonArray a = e.getAsJsonArray();
		if (a.size() < 2 || !a.get(0).isJsonPrimitive() || !a.get(0).getAsJsonPrimitive().isNumber() || !a.get(1).isJsonPrimitive()) {
			return null;
		}
		double time = a.get(0).getAsDouble();
		String type = a.get(1).getAsString().trim().toLowerCase(Locale.ROOT);
		if (!Double.isFinite(time) || time < 0 || !EVENT_TYPES.contains(type)) {
			return null;
		}
		String point = a.size() > 2 && a.get(2).isJsonPrimitive() ? a.get(2).getAsString().trim() : null;
		return new Event(time, type, point == null || point.isEmpty() ? null : point);
	}

	// ------------------------------------------------------------------ time

	/** The seconds gone by since the start tick (never negative: a client a little behind the server sees 0). */
	public static double elapsed(double nowTicks, long startTick) {
		return Math.max(0.0, (nowTicks - startTick) / 20.0);
	}

	/** Does the animation wrap round (a {@code loop} one, or any one the command started with {@code boucle})? */
	public static boolean cycles(Loop loop, boolean forceLoop) {
		return forceLoop || loop == Loop.LOOP;
	}

	/**
	 * The time (seconds) of the animation to draw after {@code elapsed} seconds, or NaN for the rest pose: wrapped round for
	 * a looping one, clamped to its end for a {@code hold} one (its last pose kept), NaN once a {@code once} one is over. A
	 * length of 0 gives its first pose (looping), its only pose ({@code hold}) or rest ({@code once}, over at once).
	 */
	public static double sampleTime(Loop loop, double length, double elapsed, boolean forceLoop) {
		double t = Math.max(0, elapsed);
		if (cycles(loop, forceLoop)) {
			return length <= 0 ? 0 : t % length;
		}
		if (loop == Loop.HOLD) {
			return Math.min(t, Math.max(0, length));
		}
		return t < length ? t : Double.NaN;
	}

	/**
	 * The time of the still pose drawn far away or with the animations off: the last pose of a {@code hold} animation not
	 * forced to loop, else NaN (rest).
	 */
	public static double frozenTime(Loop loop, double length, boolean forceLoop) {
		return !forceLoop && loop == Loop.HOLD ? Math.max(0, length) : Double.NaN;
	}

	/** Is the animation over (a {@code once} or {@code hold} one past its length)? A looping one never is. */
	public static boolean finished(Loop loop, double length, double elapsed, boolean forceLoop) {
		return !cycles(loop, forceLoop) && elapsed >= length;
	}

	/**
	 * The events due between two moments ({@code from} excluded, {@code to} included, seconds since the start), in order,
	 * handed to {@code out}: once for an animation that plays once (none after its length), once per cycle of a looping one
	 * ({@code cycles}, of {@code length} seconds; at most the last 4 cycles when a client comes back after a long while).
	 * Nothing when {@code to <= from}.
	 */
	public static void eventsBetween(Spec spec, double length, boolean cycles, double from, double to, Consumer<Event> out) {
		if (spec == null || spec.events().isEmpty() || !(to > from)) {
			return;
		}
		if (!cycles || length <= 0) {
			for (Event e : spec.events()) {
				if (e.time() > from && e.time() <= to && (cycles || length <= 0 || e.time() <= length + 1e-6)) {
					out.accept(e);
				}
			}
			return;
		}
		// an event at the very end of a cycle (or later) comes round within the cycle: the end is the next start
		List<Event> inCycle = new ArrayList<>(spec.events());
		inCycle.sort((a, b) -> Double.compare(a.time() % length, b.time() % length));
		long first = (long) Math.floor(Math.max(from, 0) / length), last = (long) Math.floor(to / length);
		first = Math.max(first, last - 3);
		for (long k = first; k <= last; k++) {
			double base = k * length;
			for (Event e : inCycle) {
				double t = base + e.time() % length;
				if (t > from && t <= to) {
					out.accept(e);
				}
			}
		}
	}

	/** The clip of a name in a list, or null. */
	public static Clip find(List<Clip> clips, String name) {
		if (clips == null || name == null) {
			return null;
		}
		for (Clip c : clips) {
			if (c.name().equals(name)) {
				return c;
			}
		}
		return null;
	}

	/** The names of a list of clips, comma separated (« tir, retour »), or « aucune ». */
	public static String names(List<Clip> clips) {
		if (clips == null || clips.isEmpty()) {
			return "aucune";
		}
		StringBuilder b = new StringBuilder();
		for (Clip c : clips) {
			b.append(b.length() == 0 ? "" : ", ").append(c.name());
		}
		return b.toString();
	}
}
