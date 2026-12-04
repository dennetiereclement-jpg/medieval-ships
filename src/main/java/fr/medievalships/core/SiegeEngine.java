package fr.medievalships.core;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.Predicate;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * The interactive siege engines (1.41.0): the battlefield's trebuchets ({@code bataille_trebuchet_<couleur>}) and ballista
 * ({@code bataille_baliste}) fire, are reloaded with ammunition a player carries in his arms, and turn (yaw only) under a
 * player's control. Everything here is plain Java (no Minecraft class): the engine's description ({@link Spec}, the
 * descriptor's {@code "engine"} block, with the defaults of the brief while the models do not have it yet), its states
 * ({@link State}), its state machine ({@link Machine}: fire, reload, the end of each, the impact time), the yaw it turns to
 * ({@link #targetYaw}, {@link #stepYaw}) and the model-local to world transform with the facing and that yaw
 * ({@link #toWorld}). The server keeps one {@link Machine} per engine in its block entity (saved, synced).
 *
 * <p>States: {@code decharge} (the final pose of {@code tir}, no ammunition shown), {@code rechargement} (the reload
 * animation under way: nobody fires), {@code charge} (ammunition shown; trebuchet: the rest pose; ballista: the final pose of
 * {@code tension}), {@code tir} (the firing animation under way), and {@code endommage} / {@code construction}: the decorative
 * models of those states, which never fire.
 */
public final class SiegeEngine {
	/** The two kinds of engine. */
	public enum Kind {
		TREBUCHET("trebuchet"), BALISTE("baliste");

		private final String key;

		Kind(String key) {
			this.key = key;
		}

		public String key() {
			return key;
		}

		public static Kind of(String s) {
			for (Kind k : values()) {
				if (k.key.equalsIgnoreCase(s == null ? "" : s.trim())) {
					return k;
				}
			}
			return null;
		}
	}

	/** The two kinds of ammunition a player carries: the trebuchet's stone ball, the ballista's great bolt. */
	public enum Ammo {
		BOULET("boulet", "boulet de trébuchet", "munition_boulet", "grand_boulet"),
		FLECHE("fleche", "grande flèche de baliste", "munition_fleche", "fleche_baliste");

		private final String key, french, modelKey, fallbackKey;

		Ammo(String key, String french, String modelKey, String fallbackKey) {
			this.key = key;
			this.french = french;
			this.modelKey = modelKey;
			this.fallbackKey = fallbackKey;
		}

		/** {@code boulet} or {@code fleche}, as the descriptors and commands write it. */
		public String key() {
			return key;
		}

		/** « boulet de trébuchet », « grande flèche de baliste ». */
		public String french() {
			return french;
		}

		/** The battlefield key of its own model ({@code munition_boulet}): drawn in the arms and on the ground. */
		public String modelKey() {
			return modelKey;
		}

		/** The battlefield key of the model drawn while its own is missing ({@code grand_boulet}, {@code fleche_baliste}). */
		public String fallbackKey() {
			return fallbackKey;
		}

		/** 1 for a stone ball, 2 for a bolt: the value synced to the clients (0: nothing carried). */
		public int code() {
			return ordinal() + 1;
		}

		public static Ammo ofCode(int code) {
			return code >= 1 && code <= values().length ? values()[code - 1] : null;
		}

		public static Ammo of(String s) {
			String v = s == null ? "" : s.trim().toLowerCase(Locale.ROOT);
			if (v.equals("flèche")) {
				v = "fleche";
			}
			for (Ammo a : values()) {
				if (a.key.equals(v)) {
					return a;
				}
			}
			return null;
		}
	}

	/** The states of an engine (their French words are those of the commands, {@code /bataille etat}). */
	public enum State {
		DECHARGE("decharge", "déchargé"), RECHARGEMENT("rechargement", "en rechargement"), CHARGE("charge", "chargé"), TIR("tir", "en train de tirer"),
		ENDOMMAGE("endommage", "endommagé"), CONSTRUCTION("construction", "en construction");

		private final String key, french;

		State(String key, String french) {
			this.key = key;
			this.french = french;
		}

		public String key() {
			return key;
		}

		public String french() {
			return french;
		}

		/** Do the decorative models of this state replace the engine's (it never fires)? */
		public boolean decorative() {
			return this == ENDOMMAGE || this == CONSTRUCTION;
		}

		public static State of(String s) {
			String v = s == null ? "" : s.trim().toLowerCase(Locale.ROOT).replace('é', 'e');
			for (State st : values()) {
				if (st.key.equals(v)) {
					return st;
				}
			}
			return null;
		}
	}

	/**
	 * An engine's description (the descriptor's {@code "engine"}): its kind, its ammunition, the bone of the ammunition in its
	 * model, the firing animation, the reload animation, the poses held loaded ({@code "repos"}: the rest pose, or an
	 * animation's last pose) and unloaded, the named point of the impact, the yaw range around its placed facing (degrees,
	 * each way), its turning speed (degrees per second), the ids of its damaged and under-construction models.
	 */
	public record Spec(Kind kind, Ammo ammo, String ammoBone, String fire, String reload, String loadedPose, String unloadedPose, String impact,
			double yawLimit, double turnSpeed, String damaged, String construction) {
		/** Is the loaded pose the rest pose (no animation held)? */
		public boolean loadedAtRest() {
			return loadedPose == null || loadedPose.isEmpty() || REST.equals(loadedPose);
		}

		/** The same with another yaw range and speed (the config's overrides; a negative value keeps this one's). */
		public Spec withYaw(double limit, double speed) {
			return new Spec(kind, ammo, ammoBone, fire, reload, loadedPose, unloadedPose, impact, limit >= 0 ? limit : yawLimit,
					speed > 0 ? speed : turnSpeed, damaged, construction);
		}
	}

	/** The loaded pose that means "no animation": the model as it is. */
	public static final String REST = "repos";
	/** The longest yaw range an engine may have (degrees each way). */
	public static final double MAX_YAW_LIMIT = 180.0;
	/** The fastest an engine may turn (degrees per second). */
	public static final double MAX_TURN_SPEED = 360.0;

	/** The trebuchet of the brief, while its descriptor has no {@code "engine"}. */
	public static final Spec TREBUCHET = new Spec(Kind.TREBUCHET, Ammo.BOULET, "projectile", "tir", "rechargement", REST, "tir", "fx_impact_0", 30, 15,
			"bataille_trebuchet_endommage", "bataille_trebuchet_construction");
	/** The ballista of the brief, while its descriptor has no {@code "engine"}. */
	public static final Spec BALISTE = new Spec(Kind.BALISTE, Ammo.FLECHE, "carreau", "tir", "rechargement_arme", "tension", "tir", "fx_impact_0", 60, 45,
			"bataille_baliste_endommagee", "bataille_baliste_construction");

	/** The impact time (seconds after the shot) and point (model-local blocks) used while the descriptor and model lack them. */
	public static final double TREBUCHET_IMPACT_TIME = 3.3, BALISTE_IMPACT_TIME = 0.55;
	public static final double[] TREBUCHET_IMPACT_POINT = {0, 0, 14}, BALISTE_IMPACT_POINT = {0, 0.1, 18};
	/** The reload's length when the model has no reload animation at all (seconds): ~8 s for the trebuchet, ~5 s for the ballista. */
	public static final double TREBUCHET_RELOAD = 8.0, BALISTE_RELOAD = 5.0;
	/** The firing's length when the model has no firing animation (seconds). */
	public static final double TREBUCHET_FIRE = 3.5, BALISTE_FIRE = 1.0;

	private SiegeEngine() {
	}

	/** The default description of a battlefield key ({@code trebuchet}, {@code baliste}), or null for any other key. */
	public static Spec defaults(String key) {
		if ("trebuchet".equals(key)) {
			return TREBUCHET;
		}
		if ("baliste".equals(key)) {
			return BALISTE;
		}
		return null;
	}

	/**
	 * The description of an engine from its descriptor's {@code "engine"} block, each field missing taken from
	 * {@code defaults} (null: the kind's defaults, or nothing at all without kind); null when there is neither block nor
	 * default. A malformed value is a default, never an error.
	 */
	public static Spec parse(JsonObject descriptor, Spec defaults) {
		JsonObject e = descriptor != null && descriptor.has("engine") && descriptor.get("engine").isJsonObject() ? descriptor.getAsJsonObject("engine") : null;
		if (e == null) {
			return defaults;
		}
		Kind kind = Kind.of(string(e, "kind", defaults == null ? null : defaults.kind().key()));
		if (kind == null) {
			return defaults;
		}
		Spec d = defaults != null && defaults.kind() == kind ? defaults : kind == Kind.TREBUCHET ? TREBUCHET : BALISTE;
		Ammo ammo = Ammo.of(string(e, "ammo", d.ammo().key()));
		return new Spec(kind, ammo == null ? d.ammo() : ammo, string(e, "ammo_bone", d.ammoBone()), string(e, "fire", d.fire()),
				string(e, "reload", d.reload()), string(e, "loaded_pose", d.loadedPose()), string(e, "unloaded_pose", d.unloadedPose()),
				string(e, "impact", d.impact()), clamp(number(e, "yaw_limit", d.yawLimit()), 0, MAX_YAW_LIMIT, d.yawLimit()),
				clamp(number(e, "turn_speed", d.turnSpeed()), 0.1, MAX_TURN_SPEED, d.turnSpeed()), string(e, "damaged", d.damaged()),
				string(e, "construction", d.construction()));
	}

	private static String string(JsonObject o, String key, String fallback) {
		try {
			if (o.has(key) && o.get(key).isJsonPrimitive()) {
				String s = o.get(key).getAsString().trim();
				return s.isEmpty() ? fallback : s;
			}
		} catch (RuntimeException ex) {
			// a default
		}
		return fallback;
	}

	private static double number(JsonObject o, String key, double fallback) {
		try {
			if (o.has(key) && o.get(key).isJsonPrimitive() && o.get(key).getAsJsonPrimitive().isNumber()) {
				return o.get(key).getAsDouble();
			}
		} catch (RuntimeException ex) {
			// a default
		}
		return fallback;
	}

	private static double clamp(double v, double lo, double hi, double ifBad) {
		return Double.isFinite(v) ? Math.max(lo, Math.min(hi, v)) : ifBad;
	}

	// ------------------------------------------------------------------ the animations an engine plays

	/**
	 * The reload animations of an engine, in the order they play: its own ({@code rechargement} / {@code rechargement_arme})
	 * when its model has it; else the old ones: the trebuchet's {@code retour}, the ballista's {@code rechargement} then its
	 * loaded pose's animation ({@code tension}, so that it ends loaded); empty when the model has none of them (the reload
	 * then simply takes {@link #defaultReloadSeconds}).
	 */
	public static List<String> reloadSequence(Spec spec, Predicate<String> hasClip) {
		List<String> out = new ArrayList<>();
		if (spec.reload() != null && hasClip.test(spec.reload())) {
			out.add(spec.reload());
			return out;
		}
		if (spec.kind() == Kind.TREBUCHET) {
			if (hasClip.test("retour")) {
				out.add("retour");
			}
		} else {
			if (hasClip.test("rechargement")) {
				out.add("rechargement");
			}
			if (!spec.loadedAtRest() && hasClip.test(spec.loadedPose())) {
				out.add(spec.loadedPose());
			}
		}
		return out;
	}

	/** The reload's length without any reload animation (seconds). */
	public static double defaultReloadSeconds(Spec spec) {
		return spec.kind() == Kind.TREBUCHET ? TREBUCHET_RELOAD : BALISTE_RELOAD;
	}

	/** The firing's length without any firing animation (seconds). */
	public static double defaultFireSeconds(Spec spec) {
		return spec.kind() == Kind.TREBUCHET ? TREBUCHET_FIRE : BALISTE_FIRE;
	}

	/** The impact's time without any {@code "impact"} event in the descriptor (seconds after the shot). */
	public static double defaultImpactSeconds(Spec spec) {
		return spec.kind() == Kind.TREBUCHET ? TREBUCHET_IMPACT_TIME : BALISTE_IMPACT_TIME;
	}

	/** The impact's point without the named point in the model (model-local blocks). */
	public static double[] defaultImpactPoint(Spec spec) {
		return (spec.kind() == Kind.TREBUCHET ? TREBUCHET_IMPACT_POINT : BALISTE_IMPACT_POINT).clone();
	}

	/**
	 * The time of the firing animation's {@code impact} event (its descriptor's {@code "anims"}), or NaN when it has none.
	 */
	public static double impactTime(SiegeAnimation.Spec fireSpec) {
		if (fireSpec != null) {
			for (SiegeAnimation.Event e : fireSpec.events()) {
				if ("impact".equals(e.type())) {
					return e.time();
				}
			}
		}
		return Double.NaN;
	}

	// ------------------------------------------------------------------ yaw

	/**
	 * The yaw offset (degrees, from the placed facing) an engine turns towards for a player looking at {@code lookYaw}
	 * (Minecraft yaw: 0 south, 90 west), clamped to {@code ±limit}: the engine's front points where the player looks.
	 */
	public static float targetYaw(float lookYaw, int quarter, double limit) {
		float rel = wrap(lookYaw - 90f * (quarter & 3));
		float lim = (float) Math.max(0, Math.min(MAX_YAW_LIMIT, limit));
		return Math.max(-lim, Math.min(lim, rel));
	}

	/** One step of the yaw towards a target at {@code speed} degrees per second for {@code seconds} (never beyond it). */
	public static float stepYaw(float current, float target, double speed, double seconds) {
		float diff = target - current;
		float max = (float) Math.max(0, speed * seconds);
		if (Math.abs(diff) <= max) {
			return target;
		}
		return current + Math.copySign(max, diff);
	}

	/** An angle in degrees brought into [-180, 180). */
	public static float wrap(float deg) {
		float d = deg % 360f;
		if (d >= 180f) {
			d -= 360f;
		}
		if (d < -180f) {
			d += 360f;
		}
		return d;
	}

	/**
	 * A model-local point (blocks, the model's front towards +z) to an offset from the anchor block's centre (x, y, z): turned
	 * by the facing's quarter turns and the engine's yaw offset (degrees, the same sense as a Minecraft yaw: positive towards
	 * the west of a south-facing engine). The renderer turns the model the same way.
	 */
	public static double[] toWorld(double lx, double ly, double lz, int quarter, double yawDeg) {
		double phi = Math.toRadians(90.0 * (quarter & 3) + yawDeg);
		double c = Math.cos(phi), s = Math.sin(phi);
		return new double[] {lx * c - lz * s, ly, lx * s + lz * c};
	}

	// ------------------------------------------------------------------ the bones of a model (server side: impact point, muzzle)

	/**
	 * The pivots of the named groups of a {@code .bbmodel} (model-local blocks: x = -bbX/16, y = bbY/16, z = -bbZ/16), by name
	 * (the first of a name wins): what the server needs of a model without loading it (the impact point, the ammunition bone).
	 */
	public static Map<String, double[]> boneOrigins(JsonObject bbmodel) {
		Map<String, double[]> out = new HashMap<>();
		if (bbmodel == null) {
			return out;
		}
		if (bbmodel.has("groups") && bbmodel.get("groups").isJsonArray()) {
			for (JsonElement g : bbmodel.getAsJsonArray("groups")) {
				if (g.isJsonObject()) {
					origin(g.getAsJsonObject(), out);
				}
			}
		}
		if (bbmodel.has("outliner") && bbmodel.get("outliner").isJsonArray()) {
			walk(bbmodel.getAsJsonArray("outliner"), out);
		}
		return out;
	}

	private static void walk(JsonArray nodes, Map<String, double[]> out) {
		for (JsonElement e : nodes) {
			if (!e.isJsonObject()) {
				continue;
			}
			JsonObject g = e.getAsJsonObject();
			origin(g, out);
			if (g.has("children") && g.get("children").isJsonArray()) {
				walk(g.getAsJsonArray("children"), out);
			}
		}
	}

	private static void origin(JsonObject g, Map<String, double[]> out) {
		try {
			if (g.has("name") && g.has("origin") && g.get("origin").isJsonArray()) {
				JsonArray o = g.getAsJsonArray("origin");
				out.putIfAbsent(g.get("name").getAsString(), new double[] {-o.get(0).getAsDouble() / 16.0, o.get(1).getAsDouble() / 16.0,
						-o.get(2).getAsDouble() / 16.0});
			}
		} catch (RuntimeException ex) {
			// a malformed group is skipped
		}
	}

	// ------------------------------------------------------------------ the state machine

	/** What a tick of the machine brought about. */
	public enum Step {
		/** Nothing. */
		NONE,
		/** The projectile lands now (the damage, in combat mode). */
		IMPACT,
		/** The firing is over: unloaded. */
		FIRED,
		/** The reload is over: loaded. */
		RELOADED
	}

	/**
	 * One engine's state machine (server side, kept by its block entity): its state, the game tick it entered it, the lengths
	 * of the firing and of the reload under way (ticks), the impact's tick within the firing and whether it happened, and the
	 * yaw offset (degrees). Every transition is checked here: fire only when loaded, reload only when unloaded, nothing while
	 * firing or reloading, nothing at all for a decorative state.
	 */
	public static final class Machine {
		public State state = State.CHARGE;
		public long start;
		/** Length of the current firing or reload (ticks). */
		public int length;
		/** The impact's tick after the start of the firing (-1: none). */
		public int impactAt = -1;
		public boolean impactDone;
		public float yaw;

		public Machine() {
		}

		public Machine(State state) {
			this.state = state;
		}

		/** Why it cannot fire now (French, for the player's action bar), or null when it can. */
		public String fireProblem() {
			return switch (state) {
				case CHARGE -> null;
				case DECHARGE -> NEEDS_RELOAD;
				case RECHARGEMENT -> "Cet engin est en cours de rechargement.";
				case TIR -> "Cet engin est en train de tirer.";
				case ENDOMMAGE -> "Cet engin est endommagé : il ne peut pas tirer.";
				case CONSTRUCTION -> "Cet engin est en construction : il ne peut pas tirer.";
			};
		}

		/** Why it cannot be reloaded with {@code carried} (null: nothing carried) now, or null when it can. */
		public String reloadProblem(Spec spec, Ammo carried) {
			if (carried == null) {
				return "Il faut porter " + article(spec.ammo()) + " pour recharger cet engin.";
			}
			if (carried != spec.ammo()) {
				return "Cet engin se recharge avec " + article(spec.ammo()) + ", pas avec " + article(carried) + ".";
			}
			return switch (state) {
				case DECHARGE -> null;
				case CHARGE -> "Cet engin est déjà chargé.";
				case RECHARGEMENT -> "Cet engin est en cours de rechargement.";
				case TIR -> "Cet engin est en train de tirer.";
				case ENDOMMAGE -> "Cet engin est endommagé.";
				case CONSTRUCTION -> "Cet engin est en construction.";
			};
		}

		/** Does the yaw follow its pilot now (loaded or unloaded, not while firing or reloading, never a decorative state)? */
		public boolean canTurn() {
			return state == State.CHARGE || state == State.DECHARGE;
		}

		/** Fires now (the caller checked {@link #fireProblem}): {@code lengthTicks} long, the impact {@code impactTicks} after (-1: none). */
		public boolean fire(long now, int lengthTicks, int impactTicks) {
			if (fireProblem() != null) {
				return false;
			}
			state = State.TIR;
			start = now;
			length = Math.max(1, lengthTicks);
			impactAt = impactTicks < 0 ? -1 : Math.min(impactTicks, length);
			impactDone = impactAt < 0;
			return true;
		}

		/** Starts a reload now, {@code lengthTicks} long (the caller consumed the ammunition); false when it cannot. */
		public boolean reload(long now, int lengthTicks) {
			if (state != State.DECHARGE) {
				return false;
			}
			state = State.RECHARGEMENT;
			start = now;
			length = Math.max(1, lengthTicks);
			impactAt = -1;
			impactDone = true;
			return true;
		}

		/** Sets a state at once (a command, an event's reset): no firing or reload under way. */
		public void set(State s, long now) {
			state = s;
			start = now;
			length = 0;
			impactAt = -1;
			impactDone = true;
		}

		/**
		 * Moves the machine on to {@code now}: the impact when its tick has come, then the end of a firing (unloaded) or of a
		 * reload (loaded). At most one step per call (call again on the next tick for the next one).
		 */
		public Step tick(long now) {
			if (state == State.TIR) {
				if (!impactDone && impactAt >= 0 && now - start >= impactAt) {
					impactDone = true;
					return Step.IMPACT;
				}
				if (now - start >= length) {
					state = State.DECHARGE;
					start = now;
					return Step.FIRED;
				}
			} else if (state == State.RECHARGEMENT && now - start >= length) {
				state = State.CHARGE;
				start = now;
				return Step.RELOADED;
			}
			return Step.NONE;
		}
	}

	/** The action bar message of an engine fired empty. */
	public static final String NEEDS_RELOAD = "Cet engin doit être rechargé.";

	/** « un boulet de trébuchet », « une grande flèche de baliste ». */
	public static String article(Ammo a) {
		return (a == Ammo.BOULET ? "un " : "une ") + a.french();
	}
}
