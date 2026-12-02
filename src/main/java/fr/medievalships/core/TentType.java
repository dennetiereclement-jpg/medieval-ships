package fr.medievalships.core;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.io.UncheckedIOException;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * A tent: ONE block, drawn as a big static model (like the ships) from its anchor block, its furniture from the
 * decoration mods embedded visually, its posts and platforms solid through the entity collision mixin.
 *
 * <p>Everything geometric is read from {@code assets/medievalships/tents/<id>.json}, written by the tent's Python
 * generator ({@code tools/tents/generate_<id>.py}): the model path, the decor file, the extent box (the room the
 * tent takes: the free-area check before placing, the render distance) and the collision boxes. Coordinates are
 * tent-local blocks: y up, +z the tent's front (towards the player who placed it), the anchor block's centre at
 * (0, 0, 0) on the ground. Facing the block towards a direction turns the model by a quarter turn
 * ({@link #rotate}); nothing else moves, nothing ticks.
 *
 * <p>To add a tent: write its generator (the model, the decor JSON and the tents JSON come out of
 * {@code tentlib.export}), then add one {@link #load} line to {@link TentTypes#ALL}, the two names in the lang
 * files, and run the generator (it also paints the item icon).
 *
 * <p>The carts are the same kind of prop in a second family ({@link #group()} {@code "carts"}): their files are
 * {@code assets/medievalships/carts/<id>.json} (written by {@code tools/carts/generate_<id>.py}), their atlas
 * {@code textures/entity/carts.png} (the JSON's {@code "texture"}), their items in the tab "Charrettes"
 * ({@link TentTypes#CARTS}). Same block, block entity, renderer, collisions and commands as the tents.
 *
 * <p>The crafting workshops are the third family ({@link #group()} {@code "workshops"}, {@link TentTypes#WORKSHOPS}, tab
 * "Ateliers"): files {@code assets/medievalships/workshops/<id>.json}, plus an optional {@code "particles"} list
 * ({@link Particle}: a forge's smoke, an altar's glow) drawn client-side by the anchor block's random display ticks.
 *
 * <p>The artillery is the fourth family ({@link #group()} {@code "artillery"}, {@link TentTypes#ARTILLERY}, tab
 * "Artillerie"): files {@code assets/medievalships/artillery/<id>.json} (written by
 * {@code tools/merchant/generate_<id>.py}), its own atlas, a {@code CannonBlock} and a {@code CannonBlockEntity} (block
 * entity type {@code medievalships:cannon}) that keeps a {@link CannonState}, plus the optional {@code "muzzle"}
 * point and {@code "muzzle_dir"} direction ({@link Muzzle}) where a future shot's smoke and projectile will start.
 *
 * <p>The training areas are the fifth family ({@link #group()} {@code "training"}, {@link TentTypes#TRAINING}, tab
 * "Entraînement"): fenced yards of about 7 x 7 blocks (dummies, punching bag, tatamis, racks) drawn as one static model
 * like the others, files {@code assets/medievalships/training/<id>.json} (written by
 * {@code tools/training/generate_<id>.py}), each with its own atlas.
 *
 * <p>The street decorations are the sixth family (1.20.0, {@link #group()} {@code "decorations"},
 * {@link TentTypes#DECORATIONS}, tab "Décorations"): bunting, clothesline, drapery, net, herb rack, hanging lantern, banner,
 * shade sails, files {@code assets/medievalships/decorations/<id>.json} (written by {@code tools/deco/generate_<id>.py}
 * on {@code tools/deco/decolib.py}), one shared atlas {@code textures/entity/decorations.png}, plus the optional
 * {@code "light"} (0-15, {@link #light()}): the luminance of the anchor block, lit by the vanilla light engine.
 *
 * <p>A prop may hurt (1.25.0, the defensive stake {@code pieu_defensif}): the optional JSON {@code "hazard"}
 * ({@link Hazard}: a box in prop-local blocks, turned with the facing like the collision boxes, plus the model's damage,
 * knockback and cooldown). Only the props with a hazard get a server ticker (the hostile mobs touching the box are hurt
 * and pushed outward); every other prop stays without ticker.
 *
 * <p>A prop may be drawn from several models (1.34.0, the divine forge): the optional JSON {@code "extra_models"}
 * ({@link ExtraModel}: {@code [{"model": "models/entity/x_deco.bbmodel", "texture": "textures/entity/x_deco.png"}]}), each
 * drawn with its own atlas and the same transform as the main model (same origin, same facing); the collision boxes and
 * the extent stay the JSON's own.
 *
 * <p>The necromantic decorations are the seventh family (1.36.0, {@link #group()} {@code "necro"}, {@link NecroTypes},
 * tab "Décorations nécromantiques"): eighty decorations (twenty in four variants) of the same kind as the street
 * decorations, files {@code assets/medievalships/necro/necro_<name>_<variant>.json}, the four variants of a decoration
 * sharing one model and each drawing its own atlas; their anchor block has its own block entity type and a client ticker
 * (the animated bones and the effects, nothing on the server). 1.37.0: 160 of them (forty decorations in four variants).
 *
 * <p>The jungle decorations are the eighth family (1.37.0, {@link #group()} {@code "jungle"}, {@link JungleTypes}, tab
 * "Décorations de jungle"): twenty decorations of one look, files {@code assets/medievalships/jungle/jungle_<name>.json},
 * on the same block, block entity, renderer and client effects as the necromantic ones.
 *
 * <p>The battlefield decorations are the tenth family (1.39.0, {@link #group()} {@code "bataille"}, {@link BatailleTypes},
 * tab « Décorations — Champ de bataille »): thirty objects, twelve of them in six cloth colours (90), files
 * {@code assets/medievalships/bataille/bataille_<name>[_<colour>].json}, on the same block, block entity, renderer and client
 * effects as the necromantic and jungle ones; one whose descriptor is missing cannot be placed.
 *
 * <p>A prop may have ladders (1.37.0, JSON {@code "ladders"}: boxes in prop-local blocks, turned with the facing like the
 * collision boxes, {@link #ladders(int)}): a player or a mob inside one climbs as on a vanilla ladder; each has a thin back
 * rest ({@link #ladderBacks(int)}) to push against.
 */
public final class TentType {
	/**
	 * A particle source of a prop (JSON {@code "particles": [{"type": "flame", "pos": [x, y, z], "chance": 0.5, "count": 1}]}):
	 * a vanilla particle type among {@link #PARTICLE_TYPES}, a prop-local point (turned with the facing like the
	 * collision boxes), the probability that it emits at each random display tick of the anchor block (vanilla calls
	 * it about once every 2 s for a block near the player) and how many particles it then emits.
	 */
	public record Particle(String type, double x, double y, double z, double chance, int count) {
		/** Is the type one the block knows how to spawn? (unknown types are ignored in game) */
		public boolean known() {
			return PARTICLE_TYPES.contains(type);
		}

		/** The source turned by quarter turns (see {@link TentType#rotate(double, double, int)}). */
		public Particle rotate(int quarter) {
			double[] r = TentType.rotate(x, z, quarter);
			return new Particle(type, r[0], y, r[1], chance, count);
		}
	}

	/**
	 * A model drawn with the main one (1.34.0, JSON {@code "extra_models": [{"model": ..., "texture": ...}]}): paths
	 * relative to {@code assets/medievalships/}, the texture defaulting to the prop's own atlas. Same origin and facing as
	 * the main model; it has no collision of its own.
	 */
	public record ExtraModel(String model, String texture) {
	}

	/** The id of the divine forge (1.34.0): a workshop with its own block, block entity and animated renderer. */
	public static final String DIVINE_FORGE_ID = "forge_divine";

	/**
	 * The mouth of a cannon's barrel (JSON {@code "muzzle": [x, y, z], "muzzle_dir": [dx, dy, dz]}): the prop-local point
	 * at the centre of the bore's opening and the unit direction a shot leaves along (normalised on reading; facing
	 * south like everything in the JSON, turned with the facing by {@link #rotate(int)}). Read for the future firing
	 * system (smoke, flash, projectile spawn); nothing uses it in game yet.
	 */
	public record Muzzle(double x, double y, double z, double dx, double dy, double dz) {
		/** The muzzle turned by quarter turns (point and direction alike). */
		public Muzzle rotate(int quarter) {
			double[] p = TentType.rotate(x, z, quarter);
			double[] d = TentType.rotate(dx, dz, quarter);
			return new Muzzle(p[0], y, p[1], d[0], dy, d[1]);
		}
	}

	/**
	 * The dangerous part of a prop (1.25.0, JSON {@code "hazard": {"box": [x0, y0, z0, x1, y1, z1], "damage": 4.0,
	 * "knockback": 0.4, "cooldown": 20}}): the defensive stake's point. The box is prop-local (facing south like everything
	 * in the JSON) and turns with the facing ({@link #rotate(int)}); (dirX, dirZ) is the horizontal unit direction the
	 * point aims at (from the anchor to the box's centre), along which a hurt mob is pushed. Damage (half hearts),
	 * knockback (vanilla strength) and cooldown (ticks between two hits on the same entity) are the model's defaults; the
	 * server config ({@link StakeSettings}) overrides them for the whole server.
	 */
	public record Hazard(Box box, double damage, double knockback, int cooldown, double dirX, double dirZ) {
		/** The hazard turned by quarter turns (box and direction alike). */
		public Hazard rotate(int quarter) {
			double[] d = TentType.rotate(dirX, dirZ, quarter);
			return new Hazard(TentType.rotate(box, quarter), damage, knockback, cooldown, d[0], d[1]);
		}

		/** Is a prop-local point inside the box (bounds included)? */
		public boolean contains(double x, double y, double z) {
			return x >= box.x0() && x <= box.x1() && y >= box.y0() && y <= box.y1() && z >= box.z0() && z <= box.z1();
		}
	}

	/** Bounds of a hazard's values read from the JSON: damage (half hearts), knockback (vanilla strength), cooldown (ticks). */
	public static final double MAX_HAZARD_DAMAGE = 100.0, MAX_HAZARD_KNOCKBACK = 4.0;
	public static final int MIN_HAZARD_COOLDOWN = 1, MAX_HAZARD_COOLDOWN = 1200;

	/** The particle types a prop's JSON may name (vanilla ids, {@code minecraft:} optional). */
	public static final List<String> PARTICLE_TYPES = List.of("flame", "smoke", "campfire_smoke", "enchant", "witch", "portal", "end_rod",
			"electric_spark", "small_flame", "glow");

	/** A box in tent-local blocks: x0, y0, z0, x1, y1, z1. */
	public record Box(double x0, double y0, double z0, double x1, double y1, double z1) {
		public double width() {
			return x1 - x0;
		}

		public double height() {
			return y1 - y0;
		}

		public double depth() {
			return z1 - z0;
		}
	}

	/** Quarter turns of the horizontal facings, as Minecraft counts them: south 0, west 1, north 2, east 3. */
	public static final int SOUTH = 0, WEST = 1, NORTH = 2, EAST = 3;

	/** The three families of one-block props: their JSON folder under {@code assets/medievalships/} and their creative tab. */
	public static final String TENTS = "tents", CARTS = "carts", WORKSHOPS = "workshops";
	/** The fourth family: the artillery (the medieval cannon), tab "Artillerie". */
	public static final String ARTILLERY = "artillery";
	/** The fifth family: the training areas (1.18.0), tab "Entraînement". */
	public static final String TRAINING = "training";
	/** The sixth family: the street decorations (1.20.0), tab "Décorations". */
	public static final String DECORATIONS = "decorations";
	/** The seventh family: the necromantic decorations (1.36.0, {@link NecroTypes}), tab "Décorations nécromantiques". */
	public static final String NECRO = "necro";
	/** The eighth family: the jungle decorations (1.37.0, {@link JungleTypes}), tab "Décorations de jungle". */
	public static final String JUNGLE = "jungle";
	/**
	 * The ninth family: the ship wrecks (1.38.0, {@link WreckTypes}), tab "Épaves de navires": descriptors
	 * {@code assets/medievalships/wreck/epave_<ship>_<variant>.json}, drawn from the ship's own model and a geometric patch.
	 */
	public static final String WRECK = "wreck";
	/**
	 * The tenth family: the battlefield decorations (1.39.0, {@link BatailleTypes}), tab « Décorations — Champ de bataille »:
	 * descriptors {@code assets/medievalships/bataille/bataille_<name>[_<colour>].json}.
	 */
	public static final String BATAILLE = "bataille";
	/** The step of the compact collision boxes {@code "colliders_q"} (1.38.0, the wrecks): integers in quarters of a block. */
	public static final double COLLIDER_QUANTUM = 0.25;
	/**
	 * Thickness of the rest at the back of a ladder box ({@link #ladderBacks}, 1.37.0): a thin solid plate against which a
	 * climber pushes, like the wall behind a vanilla ladder (blocks).
	 */
	public static final double LADDER_BACK = 0.125;
	/** The brightest light a prop's anchor block may give (a torch, a lantern: 15, vanilla's maximum). */
	public static final int MAX_LIGHT = 15;
	/** The atlas a prop's model is drawn with when its JSON names none (the tents'). */
	public static final String DEFAULT_TEXTURE = "textures/entity/tents.png";

	private final String group;
	private final String texture;
	private final String id;
	private final String frenchName;
	private final String englishName;
	private final String model;
	private final String decor;
	private final Box extent;
	/**
	 * The collision boxes and their turned copies (1.38.0: turned the first time a facing asks for them, and shared by the
	 * four variants of a wreck, whose thousands of boxes are the same).
	 */
	private ColliderSet colliderSet;
	private final Box[] rotatedExtent = new Box[4];
	private final List<Particle> particles;
	/** The particle sources already turned to each facing (index = quarter turns). */
	private final List<List<Particle>> rotatedParticles = new ArrayList<>();
	/** The muzzle turned to each facing (index = quarter turns), or null for a prop that is not a gun. */
	private final Muzzle[] rotatedMuzzle = new Muzzle[4];
	private final Muzzle muzzle;
	/** The anchor block's luminance (JSON "light", 0-15, default 0): the vanilla light engine lights the area round it. */
	private int light;
	/** Null: the family decides ({@link #masculine()}); else this prop's own French gender (the decorations, 1.20.0). */
	private Boolean masculine;
	private boolean plural;
	/** A workshop's profession id (JSON "profession", 1.22.0; default: the id without "workshop_"); null for the other props. */
	private String profession;
	/** The hazard turned to each facing (index = quarter turns), or all null for a prop that hurts nobody (1.25.0). */
	private final Hazard[] rotatedHazard = new Hazard[4];
	/** The models drawn with the main one (JSON "extra_models", 1.34.0); empty for most props. */
	private List<ExtraModel> extraModels = List.of();
	/** The interactive training targets (JSON "targets", 1.19.0) turned to each facing (index = quarter turns); empty lists for most props. */
	private List<List<TrainingTarget>> targets = List.of(List.of(), List.of(), List.of(), List.of());

	TentType(String group, String texture, String id, String frenchName, String englishName, String model, String decor, Box extent,
			List<Box> colliders, List<Particle> particles, Muzzle muzzle) {
		this.group = group;
		this.texture = texture;
		this.id = id;
		this.frenchName = frenchName;
		this.englishName = englishName;
		this.model = model;
		this.decor = decor;
		this.extent = extent;
		this.colliderSet = new ColliderSet(colliders);
		this.particles = List.copyOf(particles);
		this.muzzle = muzzle;
		for (int q = 0; q < 4; q++) {
			rotatedMuzzle[q] = muzzle == null ? null : muzzle.rotate(q);
			rotatedExtent[q] = rotate(extent, q);
			List<Particle> ps = new ArrayList<>();
			for (Particle p : particles) {
				ps.add(p.rotate(q));
			}
			rotatedParticles.add(List.copyOf(ps));
		}
	}

	/** A prop's collision boxes (facing south) and their copies turned to each facing, made the first time they are asked for. */
	static final class ColliderSet {
		final List<Box> base;
		@SuppressWarnings("unchecked")
		private final List<Box>[] turned = new List[4];

		ColliderSet(List<Box> boxes) {
			base = List.copyOf(boxes);
			turned[0] = base;
		}

		List<Box> turned(int quarter) {
			int q = quarter & 3;
			List<Box> l = turned[q];
			if (l == null) {
				synchronized (this) {
					l = turned[q];
					if (l == null) {
						List<Box> list = new ArrayList<>(base.size());
						for (Box b : base) {
							list.add(rotate(b, q));
						}
						l = turned[q] = List.copyOf(list);
					}
				}
			}
			return l;
		}
	}

	/**
	 * Gives this prop the very collision boxes of another (1.38.0: the four variants of a wreck share their thousands of
	 * boxes, read once).
	 */
	TentType shareColliders(TentType other) {
		this.colliderSet = other.colliderSet;
		return this;
	}

	public String id() {
		return id;
	}

	/**
	 * {@link #TENTS}, {@link #CARTS}, {@link #WORKSHOPS}, {@link #ARTILLERY}, {@link #TRAINING}, {@link #DECORATIONS},
	 * {@link #NECRO}, {@link #JUNGLE}, {@link #WRECK} or {@link #BATAILLE}: the JSON folder and the creative tab.
	 */
	public String group() {
		return group;
	}

	public boolean isCart() {
		return CARTS.equals(group);
	}

	public boolean isWorkshop() {
		return WORKSHOPS.equals(group);
	}

	/** A piece of artillery (the medieval cannon): a CannonBlock with its own block entity type. */
	public boolean isCannon() {
		return ARTILLERY.equals(group);
	}

	/** A training area (1.18.0): "l'aire d'entraînement", feminine like a tent. */
	public boolean isTraining() {
		return TRAINING.equals(group);
	}

	/** A street decoration (1.20.0): bunting, clothesline, drapery, net, herb rack, lantern, banner, shade sails. */
	public boolean isDecoration() {
		return DECORATIONS.equals(group);
	}

	/**
	 * A necromantic decoration (1.36.0, {@link NecroTypes}): a decoration of its own family (placement, collisions, light,
	 * commands like the street decorations), its own block entity type, animated and with effects on the client.
	 */
	public boolean isNecro() {
		return NECRO.equals(group);
	}

	/**
	 * A jungle decoration (1.37.0, {@link JungleTypes}): a decoration of its own family drawn, animated and with effects
	 * like the necromantic ones (same block, block entity, renderer), in one look only (no variant).
	 */
	public boolean isJungle() {
		return JUNGLE.equals(group);
	}

	/**
	 * A ship wreck (1.38.0, {@link WreckTypes}): one of the twenty ships' wrecks in four variants, or a ghost ship's wreck;
	 * its own block (waterloggable), block entity type and renderer (the ship's model with the wreck's patch).
	 */
	public boolean isWreck() {
		return WRECK.equals(group);
	}

	/**
	 * A battlefield decoration (1.39.0, {@link BatailleTypes}): a decoration of its own family drawn, animated and with
	 * effects like the necromantic and jungle ones (same block, block entity, renderer), some in six cloth colours.
	 */
	public boolean isBataille() {
		return BATAILLE.equals(group);
	}

	/**
	 * A decoration of the street, necromantic, jungle or (1.39.0) battlefield families (their French gender and messages: "la
	 * décoration").
	 */
	public boolean isAnyDecoration() {
		return isDecoration() || isNecro() || isJungle() || isBataille();
	}

	/** The divine forge (1.34.0): a workshop with its own block entity (at rest or active) and animated renderer. */
	public boolean isDivineForge() {
		return DIVINE_FORGE_ID.equals(id) && isWorkshop();
	}

	/** The models drawn with the main one, same transform (JSON {@code "extra_models"}, 1.34.0); empty for most props. */
	public List<ExtraModel> extraModels() {
		return extraModels;
	}

	/**
	 * Reads the JSON's {@code "extra_models"}: absent or not a list gives none; an entry is an object with a
	 * {@code "model"} path (else skipped) and an optional {@code "texture"} (else {@code defaultTexture}), or just a model
	 * path.
	 */
	static List<ExtraModel> parseExtraModels(JsonObject root, String defaultTexture) {
		List<ExtraModel> out = new ArrayList<>();
		if (!root.has("extra_models") || !root.get("extra_models").isJsonArray()) {
			return out;
		}
		for (JsonElement e : root.getAsJsonArray("extra_models")) {
			if (e.isJsonPrimitive() && e.getAsJsonPrimitive().isString() && !e.getAsString().isBlank()) {
				out.add(new ExtraModel(e.getAsString().trim(), defaultTexture));
				continue;
			}
			if (!e.isJsonObject()) {
				continue;
			}
			JsonObject o = e.getAsJsonObject();
			if (!o.has("model") || !o.get("model").isJsonPrimitive() || o.get("model").getAsString().isBlank()) {
				continue;
			}
			String texture = o.has("texture") && o.get("texture").isJsonPrimitive() && !o.get("texture").getAsString().isBlank()
					? o.get("texture").getAsString().trim() : defaultTexture;
			out.add(new ExtraModel(o.get("model").getAsString().trim(), texture));
		}
		return out;
	}

	/**
	 * The light the anchor block gives (JSON {@code "light"}, clamped to 0-{@link #MAX_LIGHT}, 0 when absent): its block
	 * state's luminance, so the vanilla light engine lights the area round the prop's foot (nothing is computed per tick).
	 */
	public int light() {
		return light;
	}

	/** Is the French name masculine ("posé", "le canon", "l'atelier") rather than feminine ("posée", "la tente")? */
	public boolean masculine() {
		return masculine != null ? masculine : isWorkshop() || isCannon();
	}

	/** Is the French name plural ("les toiles d'ombrage")? Only some decorations are. */
	public boolean plural() {
		return plural;
	}

	/** The French past participle's ending for this prop: "" (posé), "e" (posée), "s" (posés) or "es" (posées). */
	public String agreement() {
		return (masculine() ? "" : "e") + (plural ? "s" : "");
	}

	/** Sets the French gender and number of this prop's name (the decorations' names are of both genders). */
	TentType withGender(boolean masculine, boolean plural) {
		this.masculine = masculine;
		this.plural = plural;
		return this;
	}

	/**
	 * The profession a workshop belongs to (1.22.0): JSON {@code "profession"} (trimmed, lower case), else the id without
	 * its {@code workshop_} prefix ({@code workshop_jeweler} -> {@code jeweler}). It is the key of the server setting
	 * {@code workshopCommands} and the argument of the {@code WorkshopUseCallback} event. Null for every prop that is not a
	 * workshop.
	 */
	public String profession() {
		return profession;
	}

	/** A workshop's profession when its JSON names none: its id without the {@code workshop_} prefix. */
	public static String defaultProfession(String id) {
		return id.startsWith("workshop_") ? id.substring("workshop_".length()) : id;
	}

	/** Reads the JSON's {@code "profession"} (a non-blank string, trimmed, lower case), else {@link #defaultProfession}. */
	static String parseProfession(String id, JsonObject root) {
		if (root.has("profession") && root.get("profession").isJsonPrimitive()) {
			String p = root.get("profession").getAsString().trim().toLowerCase(Locale.ROOT);
			if (!p.isEmpty()) {
				return p;
			}
		}
		return defaultProfession(id);
	}

	/** Reads the JSON's {@code "light"}: absent, null or not a number gives 0; clamped to 0-{@link #MAX_LIGHT}. */
	static int parseLight(JsonObject root) {
		if (!root.has("light") || !root.get("light").isJsonPrimitive() || !root.get("light").getAsJsonPrimitive().isNumber()) {
			return 0;
		}
		return Math.max(0, Math.min(MAX_LIGHT, (int) Math.round(root.get("light").getAsDouble())));
	}

	/** The muzzle of a gun (facing south), or null when the JSON has none. */
	public Muzzle muzzle() {
		return muzzle;
	}

	/** The training targets (facing south), see {@link TrainingTarget}; empty for every prop but the training areas. */
	public List<TrainingTarget> targets() {
		return targets.get(0);
	}

	/** The training targets turned to a facing. */
	public List<TrainingTarget> targets(int quarter) {
		return targets.get(quarter & 3);
	}

	public boolean hasTargets() {
		return !targets.get(0).isEmpty();
	}

	/** The muzzle turned to a facing, or null. */
	public Muzzle muzzle(int quarter) {
		return rotatedMuzzle[quarter & 3];
	}

	/** The hazard (facing south), or null: only the defensive stake has one (1.25.0). */
	public Hazard hazard() {
		return rotatedHazard[0];
	}

	/** The hazard turned to a facing, or null. */
	public Hazard hazard(int quarter) {
		return rotatedHazard[quarter & 3];
	}

	/** Does this prop hurt (a hazard in its JSON)? Only those get a server ticker. */
	public boolean hasHazard() {
		return rotatedHazard[0] != null;
	}

	/**
	 * Reads the JSON's {@code "hazard"}: null when absent, not an object or without a six-number {@code "box"}; the box's
	 * corners are sorted, damage clamped to 0-{@link #MAX_HAZARD_DAMAGE} (default 4), knockback to
	 * 0-{@link #MAX_HAZARD_KNOCKBACK} (default 0.4), cooldown to {@link #MIN_HAZARD_COOLDOWN}-{@link #MAX_HAZARD_COOLDOWN}
	 * ticks (default 20); the direction points from the anchor to the box's centre, horizontally (towards -z, the back,
	 * when the box is centred on the anchor).
	 */
	static Hazard parseHazard(JsonObject root) {
		if (!root.has("hazard") || !root.get("hazard").isJsonObject()) {
			return null;
		}
		JsonObject o = root.getAsJsonObject("hazard");
		if (!o.has("box") || !o.get("box").isJsonArray() || o.getAsJsonArray("box").size() != 6) {
			return null;
		}
		JsonArray a = o.getAsJsonArray("box");
		double[] v = new double[6];
		for (int i = 0; i < 6; i++) {
			if (!a.get(i).isJsonPrimitive() || !a.get(i).getAsJsonPrimitive().isNumber()) {
				return null;
			}
			v[i] = a.get(i).getAsDouble();
		}
		Box box = new Box(Math.min(v[0], v[3]), Math.min(v[1], v[4]), Math.min(v[2], v[5]), Math.max(v[0], v[3]), Math.max(v[1], v[4]),
				Math.max(v[2], v[5]));
		double damage = clamp(number(o, "damage", 4.0), 0.0, MAX_HAZARD_DAMAGE, 4.0);
		double knockback = clamp(number(o, "knockback", 0.4), 0.0, MAX_HAZARD_KNOCKBACK, 0.4);
		int cooldown = (int) Math.round(clamp(number(o, "cooldown", 20), MIN_HAZARD_COOLDOWN, MAX_HAZARD_COOLDOWN, 20));
		double cx = (box.x0() + box.x1()) / 2, cz = (box.z0() + box.z1()) / 2, len = Math.hypot(cx, cz);
		double dx = len < 1e-6 ? 0 : cx / len, dz = len < 1e-6 ? -1 : cz / len;
		return new Hazard(box, damage, knockback, cooldown, dx, dz);
	}

	private static double number(JsonObject o, String key, double fallback) {
		return o.has(key) && o.get(key).isJsonPrimitive() && o.get(key).getAsJsonPrimitive().isNumber() ? o.get(key).getAsDouble() : fallback;
	}

	private static double clamp(double v, double lo, double hi, double ifNaN) {
		return Double.isNaN(v) ? ifNaN : Math.max(lo, Math.min(hi, v));
	}

	/** The atlas of the model, relative to {@code assets/medievalships/} ({@code textures/entity/tents.png} or {@code carts.png}). */
	public String texture() {
		return texture;
	}

	public String frenchName() {
		return frenchName;
	}

	public String englishName() {
		return englishName;
	}

	/** The model, relative to {@code assets/medievalships/} ({@code models/entity/<id>.bbmodel}). */
	public String model() {
		return model;
	}

	/** The furniture file as a class-path resource ({@code /assets/medievalships/interiors/<id>_decor.json}), or null. */
	public String decor() {
		return decor;
	}

	/** The room the tent takes, tent-local (facing south). */
	public Box extent() {
		return extent;
	}

	/** Tent-local collision boxes (facing south). */
	public List<Box> colliders() {
		return colliderSet.base;
	}

	/** The extent turned to a facing (quarter turns, see {@link #SOUTH}...). */
	public Box extent(int quarter) {
		return rotatedExtent[quarter & 3];
	}

	/** The collision boxes turned to a facing. */
	public List<Box> colliders(int quarter) {
		return colliderSet.turned(quarter);
	}

	// ---- ladders (1.37.0): JSON "ladders", volumes climbed like a vanilla ladder

	private List<Box> ladders = List.of();
	/** The ladder boxes and their back rests already turned to each facing (index = quarter turns). */
	private List<List<Box>> rotatedLadders = List.of(List.of(), List.of(), List.of(), List.of());
	private List<List<Box>> rotatedLadderBacks = List.of(List.of(), List.of(), List.of(), List.of());

	/**
	 * The ladder boxes (JSON {@code "ladders"}, 1.37.0, facing south): volumes where a player or a mob climbs as on a vanilla
	 * ladder (the lookout platform's ladder, from the ground to its floor plus a little). Empty for most props.
	 */
	public List<Box> ladders() {
		return ladders;
	}

	/** The ladder boxes turned to a facing, like the collision boxes. */
	public List<Box> ladders(int quarter) {
		return rotatedLadders.get(quarter & 3);
	}

	/** Does this prop have ladders? */
	public boolean hasLadders() {
		return !ladders.isEmpty();
	}

	/**
	 * The back rest of each ladder box turned to a facing ({@link #ladderBack}): a thin solid plate the collisions add to the
	 * prop's own boxes, so that walking into the ladder pushes against something and climbs, as against the wall behind a
	 * vanilla ladder.
	 */
	public List<Box> ladderBacks(int quarter) {
		return rotatedLadderBacks.get(quarter & 3);
	}

	/**
	 * The back rest of a ladder box (prop-local, facing south): a plate {@link #LADDER_BACK} thick (at most half the box)
	 * inside the box, along its face turned towards the centre of the prop's extent (the side the ladder leans against:
	 * the platform), over the box's whole height and width. The climber comes from the other side.
	 */
	public static Box ladderBack(Box ladder, Box extent) {
		double lx = (ladder.x0() + ladder.x1()) / 2, lz = (ladder.z0() + ladder.z1()) / 2;
		double ex = (extent.x0() + extent.x1()) / 2, ez = (extent.z0() + extent.z1()) / 2;
		double dx = ex - lx, dz = ez - lz;
		if (Math.abs(dx) > Math.abs(dz)) {
			double t = Math.min(LADDER_BACK, ladder.width() / 2);
			return dx > 0 ? new Box(ladder.x1() - t, ladder.y0(), ladder.z0(), ladder.x1(), ladder.y1(), ladder.z1())
					: new Box(ladder.x0(), ladder.y0(), ladder.z0(), ladder.x0() + t, ladder.y1(), ladder.z1());
		}
		double t = Math.min(LADDER_BACK, ladder.depth() / 2);
		// towards the centre along z (and, centred, towards the back: a ladder at the front of a platform)
		return dz >= 0 ? new Box(ladder.x0(), ladder.y0(), ladder.z1() - t, ladder.x1(), ladder.y1(), ladder.z1())
				: new Box(ladder.x0(), ladder.y0(), ladder.z0(), ladder.x1(), ladder.y1(), ladder.z0() + t);
	}

	private TentType withLadders(List<Box> list) {
		ladders = List.copyOf(list);
		List<List<Box>> turned = new ArrayList<>(), backs = new ArrayList<>();
		for (int q = 0; q < 4; q++) {
			List<Box> l = new ArrayList<>(), b = new ArrayList<>();
			for (Box box : ladders) {
				l.add(rotate(box, q));
				b.add(rotate(ladderBack(box, extent), q));
			}
			turned.add(List.copyOf(l));
			backs.add(List.copyOf(b));
		}
		rotatedLadders = List.copyOf(turned);
		rotatedLadderBacks = List.copyOf(backs);
		return this;
	}

	/**
	 * The JSON's {@code "ladders"} (absent or not a list: none): six-number boxes, their corners sorted; an entry that is not
	 * six numbers, or an empty box, is skipped.
	 */
	static List<Box> parseLadders(JsonObject root) {
		List<Box> out = new ArrayList<>();
		if (!root.has("ladders") || !root.get("ladders").isJsonArray()) {
			return out;
		}
		for (JsonElement e : root.getAsJsonArray("ladders")) {
			if (!e.isJsonArray() || e.getAsJsonArray().size() != 6) {
				continue;
			}
			JsonArray a = e.getAsJsonArray();
			double[] v = new double[6];
			boolean ok = true;
			for (int i = 0; i < 6 && ok; i++) {
				ok = a.get(i).isJsonPrimitive() && a.get(i).getAsJsonPrimitive().isNumber();
				v[i] = ok ? a.get(i).getAsDouble() : 0;
			}
			Box b = ok ? new Box(Math.min(v[0], v[3]), Math.min(v[1], v[4]), Math.min(v[2], v[5]), Math.max(v[0], v[3]), Math.max(v[1], v[4]),
					Math.max(v[2], v[5])) : null;
			if (b != null && b.width() > 0 && b.height() > 0 && b.depth() > 0) {
				out.add(b);
			}
		}
		return out;
	}

	/** Prop-local particle sources (facing south); empty for most props. */
	public List<Particle> particles() {
		return particles;
	}

	/** The particle sources turned to a facing. */
	public List<Particle> particles(int quarter) {
		return rotatedParticles.get(quarter & 3);
	}

	/**
	 * Turns a tent-local point by quarter turns about the vertical: the same rotation as the renderer's
	 * (yaw of the facing: south 0, west 90, north 180, east 270; local +z goes to the facing).
	 */
	public static double[] rotate(double x, double z, int quarter) {
		for (int k = 0; k < (quarter & 3); k++) {
			double nx = -z;
			z = x;
			x = nx;
		}
		return new double[] {x, z};
	}

	/** A box turned by quarter turns (its corners turned, then sorted). */
	public static Box rotate(Box b, int quarter) {
		double[] a = rotate(b.x0, b.z0, quarter);
		double[] c = rotate(b.x1, b.z1, quarter);
		return new Box(Math.min(a[0], c[0]), b.y0, Math.min(a[1], c[1]), Math.max(a[0], c[0]), b.y1, Math.max(a[1], c[1]));
	}

	/** Reads {@code /assets/medievalships/tents/<id>.json} from the class path (the mod jar). */
	public static TentType load(String id, String frenchName, String englishName) {
		return load(TENTS, id, frenchName, englishName);
	}

	/** Reads {@code /assets/medievalships/<group>/<id>.json} from the class path (the mod jar). */
	public static TentType load(String group, String id, String frenchName, String englishName) {
		String resource = "/assets/medievalships/" + group + "/" + id + ".json";
		try (InputStream in = TentType.class.getResourceAsStream(resource)) {
			if (in == null) {
				throw new IllegalStateException("missing tent geometry " + resource);
			}
			try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
				return parse(group, id, frenchName, englishName, JsonParser.parseReader(reader).getAsJsonObject());
			}
		} catch (IOException e) {
			throw new UncheckedIOException(e);
		}
	}

	/**
	 * Like {@link #load(String, String, String, String)}, but a missing JSON (a model not generated yet) gives the prop
	 * described by {@code fallback} instead of an error: the 1.34.0 divine forge, whose files come from its own generators,
	 * must never stop the mod from starting.
	 */
	public static TentType loadOrDefault(String group, String id, String frenchName, String englishName, String fallback) {
		String resource = "/assets/medievalships/" + group + "/" + id + ".json";
		try (InputStream in = TentType.class.getResourceAsStream(resource)) {
			if (in != null) {
				try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
					return parse(group, id, frenchName, englishName, JsonParser.parseReader(reader).getAsJsonObject());
				}
			}
		} catch (IOException | RuntimeException e) {
			// a broken file: the fallback below
		}
		return parse(group, id, frenchName, englishName, JsonParser.parseString(fallback).getAsJsonObject());
	}

	static TentType parse(String id, String frenchName, String englishName, JsonObject root) {
		return parse(TENTS, id, frenchName, englishName, root);
	}

	static TentType parse(String group, String id, String frenchName, String englishName, JsonObject root) {
		String texture = root.has("texture") && !root.get("texture").isJsonNull() ? root.get("texture").getAsString() : DEFAULT_TEXTURE;
		String model = root.has("model") && !root.get("model").isJsonNull() ? root.get("model").getAsString() : "models/entity/" + id + ".bbmodel";
		String decor = root.has("decor") && !root.get("decor").isJsonNull() ? root.get("decor").getAsString() : null;
		Box extent = box(root.getAsJsonArray("extent"));
		List<Box> colliders = new ArrayList<>();
		if (root.has("colliders")) {
			for (JsonElement e : root.getAsJsonArray("colliders")) {
				colliders.add(box(e.getAsJsonArray()));
			}
		}
		colliders.addAll(parseQuantized(root));
		List<Particle> particles = new ArrayList<>();
		if (root.has("particles") && root.get("particles").isJsonArray()) {
			for (JsonElement e : root.getAsJsonArray("particles")) {
				JsonObject o = e.getAsJsonObject();
				String type = o.get("type").getAsString().trim().toLowerCase(Locale.ROOT);
				if (type.startsWith("minecraft:")) {
					type = type.substring("minecraft:".length());
				}
				JsonArray pos = o.getAsJsonArray("pos");
				double chance = o.has("chance") ? Math.max(0.0, Math.min(1.0, o.get("chance").getAsDouble())) : 1.0;
				int count = o.has("count") ? Math.max(1, Math.min(16, o.get("count").getAsInt())) : 1;
				particles.add(new Particle(type, pos.get(0).getAsDouble(), pos.get(1).getAsDouble(), pos.get(2).getAsDouble(), chance, count));
			}
		}
		Muzzle muzzle = null;
		if (root.has("muzzle") && root.get("muzzle").isJsonArray()) {
			JsonArray m = root.getAsJsonArray("muzzle");
			double dx = 0, dy = 0, dz = 1;
			if (root.has("muzzle_dir") && root.get("muzzle_dir").isJsonArray()) {
				JsonArray d = root.getAsJsonArray("muzzle_dir");
				dx = d.get(0).getAsDouble();
				dy = d.get(1).getAsDouble();
				dz = d.get(2).getAsDouble();
			}
			double len = Math.sqrt(dx * dx + dy * dy + dz * dz);
			if (len < 1e-9) {
				dx = 0;
				dy = 0;
				dz = 1;
				len = 1;
			}
			muzzle = new Muzzle(m.get(0).getAsDouble(), m.get(1).getAsDouble(), m.get(2).getAsDouble(), dx / len, dy / len, dz / len);
		}
		TentType type = new TentType(group, texture, id, frenchName, englishName, model, decor, extent, colliders, particles, muzzle);
		type.targets = TrainingTarget.parseAll(root);
		type.light = parseLight(root);
		Hazard hazard = parseHazard(root);
		for (int q = 0; q < 4; q++) {
			type.rotatedHazard[q] = hazard == null ? null : hazard.rotate(q);
		}
		type.profession = WORKSHOPS.equals(group) ? parseProfession(id, root) : null;
		type.extraModels = List.copyOf(parseExtraModels(root, texture));
		type.withLadders(parseLadders(root));
		return type.withSeats(parseSeats(root));
	}

	/**
	 * The compact collision boxes (1.38.0, JSON {@code "colliders_q"}: a flat list of integers, six per box, in quarters of a
	 * block, {@link #COLLIDER_QUANTUM}): a wreck has thousands of small boxes (its hull voxelised at a quarter of a block and
	 * merged), written this way to keep its descriptors small. Absent or not a list: none; a trailing incomplete box or an
	 * empty one is skipped, the corners sorted.
	 */
	static List<Box> parseQuantized(JsonObject root) {
		List<Box> out = new ArrayList<>();
		if (!root.has("colliders_q") || !root.get("colliders_q").isJsonArray()) {
			return out;
		}
		JsonArray a = root.getAsJsonArray("colliders_q");
		double q = COLLIDER_QUANTUM;
		for (int i = 0; i + 5 < a.size(); i += 6) {
			double x0 = a.get(i).getAsInt() * q, y0 = a.get(i + 1).getAsInt() * q, z0 = a.get(i + 2).getAsInt() * q;
			double x1 = a.get(i + 3).getAsInt() * q, y1 = a.get(i + 4).getAsInt() * q, z1 = a.get(i + 5).getAsInt() * q;
			Box b = new Box(Math.min(x0, x1), Math.min(y0, y1), Math.min(z0, z1), Math.max(x0, x1), Math.max(y0, y1), Math.max(z0, z1));
			if (b.width() > 0 && b.height() > 0 && b.depth() > 0) {
				out.add(b);
			}
		}
		return out;
	}

	private static Box box(JsonArray a) {
		return new Box(a.get(0).getAsDouble(), a.get(1).getAsDouble(), a.get(2).getAsDouble(), a.get(3).getAsDouble(), a.get(4).getAsDouble(),
				a.get(5).getAsDouble());
	}

	// ---- seats (1.19.0): where a player can sit down (fr.medievalships.tent.SeatEntity), JSON "seats"

	/**
	 * A place to sit (JSON {@code "seats": [{"pos": [x, y, z], "yaw": deg}, ...]}, written by the model generators): the
	 * centre of the seat's surface (the top of the stool or bench, prop-local blocks: y = 0 the ground, +z the front) and
	 * the direction the sitter faces, prop-local, in Minecraft's convention (0 = +z, 90 = -x, 180 = -z, 270 = +x). A bench
	 * has one entry per place. Both turn with the prop's facing like the collision boxes ({@link #rotate(int)}).
	 */
	public record Seat(double x, double y, double z, float yaw) {
		/** The seat turned by quarter turns: the point like the collision boxes, the yaw by 90 degrees per quarter. */
		public Seat rotate(int quarter) {
			double[] r = TentType.rotate(x, z, quarter);
			return new Seat(r[0], y, r[1], (float) wrapYaw(yaw + 90.0 * (quarter & 3)));
		}

		/** A yaw in [0, 360). */
		public static double wrapYaw(double yaw) {
			double w = yaw % 360.0;
			return w < 0 ? w + 360.0 : w;
		}
	}

	private List<Seat> seats = List.of();
	/** The seats turned to each facing (index = quarter turns). */
	private List<List<Seat>> rotatedSeats = List.of(List.of(), List.of(), List.of(), List.of());

	/** The places to sit (facing south); empty for most props. */
	public List<Seat> seats() {
		return seats;
	}

	/** The places to sit turned to a facing (same order: a seat's index is its place in the JSON). */
	public List<Seat> seats(int quarter) {
		return rotatedSeats.get(quarter & 3);
	}

	private TentType withSeats(List<Seat> list) {
		seats = List.copyOf(list);
		List<List<Seat>> turned = new ArrayList<>();
		for (int q = 0; q < 4; q++) {
			List<Seat> l = new ArrayList<>();
			for (Seat s : seats) {
				l.add(s.rotate(q));
			}
			turned.add(List.copyOf(l));
		}
		rotatedSeats = List.copyOf(turned);
		return this;
	}

	/** The JSON's {@code "seats"} (absent: none); an entry without a three-number {@code "pos"} is skipped, the yaw defaults to 0. */
	static List<Seat> parseSeats(JsonObject root) {
		List<Seat> out = new ArrayList<>();
		if (!root.has("seats") || !root.get("seats").isJsonArray()) {
			return out;
		}
		for (JsonElement e : root.getAsJsonArray("seats")) {
			if (!e.isJsonObject() || !e.getAsJsonObject().has("pos") || !e.getAsJsonObject().get("pos").isJsonArray()) {
				continue;
			}
			JsonObject o = e.getAsJsonObject();
			JsonArray p = o.getAsJsonArray("pos");
			if (p.size() != 3) {
				continue;
			}
			float yaw = o.has("yaw") && o.get("yaw").isJsonPrimitive() ? o.get("yaw").getAsFloat() : 0f;
			out.add(new Seat(p.get(0).getAsDouble(), p.get(1).getAsDouble(), p.get(2).getAsDouble(), (float) Seat.wrapYaw(yaw)));
		}
		return out;
	}

	@Override
	public String toString() {
		return id;
	}
}
