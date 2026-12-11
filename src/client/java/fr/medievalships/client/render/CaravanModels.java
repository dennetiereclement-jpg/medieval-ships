package fr.medievalships.client.render;

import java.io.Reader;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import net.minecraft.resource.Resource;
import net.minecraft.resource.ResourceManager;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.BedrockGeo;
import fr.medievalships.client.model.CaravanFallbacks;
import fr.medievalships.client.model.CaravanRig;
import fr.medievalships.client.model.HorseRig;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseCoat;
import fr.medievalships.core.caravan.HorseGait;
import fr.medievalships.data.ConfigManager;

/**
 * The caravans' models (1.42.0), read at each resource reload:
 * <ul>
 * <li>the body of each caravan, {@code models/entity/caravane_<id>.bbmodel} (its textures: {@code textures/entity/<name>.png}
 * after the names of the model's textures, else {@code caravane_<id>.png}); missing: the provisional wagon
 * ({@link CaravanFallbacks}, vanilla textures);</li>
 * <li>the horse, after {@code caravanes/chevaux.json}: the external horse mod's model and animations (Bedrock / GeckoLib,
 * read by {@link BedrockGeo}) when that mod is installed, else the mod's own horse {@code models/entity/caravane_cheval.bbmodel},
 * else a provisional horse built in (vanilla horse coats);</li>
 * <li>the horse's armour of each caravan, {@code models/entity/caravane_armure_<id>.bbmodel}, fitted on whichever horse is
 * drawn ({@link HorseRig#attach}).</li>
 * </ul>
 * Each missing or unreadable file is told in one line of the log; nothing is ever fatal.
 */
public final class CaravanModels {
	public static final Identifier CONFIG = MedievalShips.id("caravanes/chevaux.json");
	public static final Identifier FALLBACK_HORSE = MedievalShips.id("models/entity/caravane_cheval.bbmodel");

	/**
	 * A caravan's body: its model, its procedural animation, its texture per texture index; 1.45.0: its level of detail
	 * ({@code caravane_<id>_lod.bbmodel} and its rig, null when it has none) and the bones of the inside of each model (the
	 * groups {@code interieur}, empty when none).
	 */
	public record Body(BbModel model, CaravanRig rig, List<Identifier> textures, boolean provisional, @Nullable BbModel lod, @Nullable CaravanRig lodRig,
			int[] interior, int[] lodInterior) {
		public Body(BbModel model, CaravanRig rig, List<Identifier> textures, boolean provisional) {
			this(model, rig, textures, provisional, null, null, interiorBones(model), new int[0]);
		}
	}

	/**
	 * 1.45.0: the bones of a model's inside: the groups named {@code interieur} or {@code interieur_...} (any case), hidden
	 * with their children while the door is closed and the camera outside ({@code caravanes.interiorCulling}).
	 */
	public static int[] interiorBones(BbModel m) {
		List<Integer> out = new ArrayList<>();
		for (BbModel.Bone b : m.bones) {
			String n = b.name.toLowerCase(java.util.Locale.ROOT);
			if (n.equals("interieur") || n.startsWith("interieur_")) {
				out.add(b.index);
			}
		}
		int[] a = new int[out.size()];
		for (int i = 0; i < a.length; i++) {
			a[i] = out.get(i);
		}
		return a;
	}

	/** A horse: its model and rig, its natural speeds, where it comes from. */
	public record Horse(BbModel model, HorseRig rig, HorseGait.Speeds speeds, String source, boolean external, @Nullable Identifier texture) {
		public double length(String animation) {
			BbModel.Animation a = model.animations.get(animation);
			return a == null ? 0 : a.length;
		}
	}

	/**
	 * An armour fitted on a horse, and its textures. 1.49.4 (équipe C): {@code lod} the same armour without its small pieces
	 * and with its skirts baked as written (drawn beyond the details' distance, where they hang still), {@code crest}: it
	 * wears a crest on its headstall (the finery's plume is then left out).
	 */
	public record Armor(HorseRig.Armor fit, List<Identifier> textures, @Nullable HorseRig.Armor lod, boolean crest) {
		public Armor(HorseRig.Armor fit, List<Identifier> textures) {
			this(fit, textures, null, false);
		}

		/** 1.49.4 (équipe C): the armour drawn within the details' distance, or its level of detail beyond. */
		public HorseRig.Armor at(boolean details) {
			return details || lod == null ? fit : lod;
		}
	}

	// 1.49.4 (équipe C): the armours' level of detail and crest: ArmorTrim.lod, ArmorTrim.crest

	private static final Map<CaravanType, Body> BODIES = new EnumMap<>(CaravanType.class);
	private static final Map<CaravanType, BbModel> ARMOR_MODELS = new EnumMap<>(CaravanType.class);
	private static final Map<CaravanType, List<Identifier>> ARMOR_TEXTURES = new EnumMap<>(CaravanType.class);
	private static final Map<CaravanType, Armor> ARMORS_EXTERNAL = new EnumMap<>(CaravanType.class);
	private static final Map<CaravanType, Armor> ARMORS_FALLBACK = new EnumMap<>(CaravanType.class);
	private static final Map<CaravanType, Identifier> COATS = new EnumMap<>(CaravanType.class);
	private static final Map<CaravanType, Identifier> COATS_FALLBACK = new EnumMap<>(CaravanType.class);
	@Nullable
	private static Horse external;
	@Nullable
	private static Horse fallback;
	/** What the last reload found (the in-game test's log). */
	private static final List<String> SUMMARY = new ArrayList<>();
	@Nullable
	private static BedrockGeo.Report externalReport;

	private CaravanModels() {
	}

	@Nullable
	public static Body body(CaravanType type) {
		return BODIES.get(type);
	}

	/** The horse drawn now: the external one when it is there and allowed, else the fallback. */
	@Nullable
	public static Horse horse() {
		if (external != null && ConfigManager.server().caravanes.externalHorse) {
			return external;
		}
		return fallback;
	}

	/** The coat of a caravan's horse for a horse. */
	@Nullable
	public static Identifier coat(CaravanType type, Horse horse) {
		if (horse.external()) {
			return COATS.get(type);
		}
		Identifier c = COATS_FALLBACK.get(type);
		return c != null ? c : horse.texture();
	}

	/** A caravan's armour fitted on a horse, or null. */
	@Nullable
	public static Armor armor(CaravanType type, Horse horse) {
		return horse.external() ? ARMORS_EXTERNAL.get(type) : ARMORS_FALLBACK.get(type);
	}

	public static List<String> summary() {
		return List.copyOf(SUMMARY);
	}

	@Nullable
	public static BedrockGeo.Report externalReport() {
		return externalReport;
	}

	// ------------------------------------------------------------------ reload

	public static void reload(ResourceManager manager) {
		BODIES.clear();
		ARMOR_MODELS.clear();
		ARMOR_TEXTURES.clear();
		ARMORS_EXTERNAL.clear();
		ARMORS_FALLBACK.clear();
		COATS.clear();
		COATS_FALLBACK.clear();
		SUMMARY.clear();
		external = null;
		fallback = null;
		externalReport = null;
		try {
			reloadHorses(manager);
		} catch (RuntimeException e) {
			MedievalShips.LOGGER.error("Caravans: the horses could not be read", e);
		}
		for (CaravanType t : CaravanType.ALL) {
			try {
				loadBody(manager, t);
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.error("Caravans: the model of {} could not be read", t.entityId(), e);
			}
			try {
				loadArmor(manager, t);
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.error("Caravans: the horse armour of {} could not be read", t.entityId(), e);
			}
		}
		long real = BODIES.values().stream().filter(b -> !b.provisional()).count();
		long doors = BODIES.values().stream().filter(b -> b.rig().doorCount() > 0).count();
		String line = String.format("Caravans: %d of %d models, %d armours, %d with a swinging door, horse: %s", real, CaravanType.ALL.size(),
				ARMOR_MODELS.size(), doors, horse() == null ? "none" : horse().source());
		SUMMARY.add(0, line);
		MedievalShips.LOGGER.info(line);
	}

	@Nullable
	private static JsonObject json(ResourceManager manager, Identifier id) {
		// 1.49.0 (équipe O1) : l'arbre JSON lu d'avance hors du fil principal (ModelPreload), sinon lu ici comme avant ; il est
		// préparé (CaravanRig.prepare, CaravanShades.prepareWindows) puis lu en modèle ici, sur le fil principal, comme avant
		JsonObject preloaded = ModelPreload.json(manager, id);
		if (preloaded != null) {
			return preloaded;
		}
		Optional<Resource> r = manager.getResource(id);
		if (r.isEmpty()) {
			return null;
		}
		try (Reader reader = r.get().getReader()) {
			JsonElement e = JsonParser.parseReader(reader);
			return e.isJsonObject() ? e.getAsJsonObject() : null;
		} catch (Exception e) {
			MedievalShips.LOGGER.warn("Caravans: {} unreadable: {}", id, e.toString());
			return null;
		}
	}

	// 1.49.0 (équipe O1) : ce que reload lit, pour le lire d'avance hors du fil principal (ModelPreload) : les arbres JSON des
	// caisses, de leur niveau de détail et des armures (pas les chevaux, petits, ni la configuration, lue deux fois)
	static void preload(ModelPreload.Jobs jobs) {
		for (CaravanType t : CaravanType.ALL) {
			jobs.json(MedievalShips.id(t.modelPath()));
			jobs.json(MedievalShips.id(t.lodModelPath()));
			jobs.json(MedievalShips.id(t.armorPath()));
		}
	}

	private static boolean exists(ResourceManager manager, Identifier id) {
		return id != null && manager.getResource(id).isPresent();
	}

	@Nullable
	private static Identifier id(String s) {
		if (s == null || s.isBlank()) {
			return null;
		}
		return Identifier.tryParse(s.trim());
	}

	private static String string(JsonObject o, String key) {
		return o != null && o.has(key) && o.get(key).isJsonPrimitive() ? o.get(key).getAsString() : null;
	}

	private static double number(JsonObject o, String key, double def) {
		try {
			return o != null && o.has(key) && o.get(key).isJsonPrimitive() ? o.get(key).getAsDouble() : def;
		} catch (RuntimeException e) {
			return def;
		}
	}

	private static JsonObject object(JsonObject o, String key) {
		return o != null && o.has(key) && o.get(key).isJsonObject() ? o.getAsJsonObject(key) : null;
	}

	private static void reloadHorses(ResourceManager manager) {
		reloadChosenCoats(manager); // 1.44.0
		JsonObject cfg = json(manager, CONFIG);
		if (cfg == null) {
			MedievalShips.LOGGER.warn("Caravans: no {}: the external horse mod's default paths and the provisional coats are used", CONFIG);
			cfg = new JsonObject();
		}
		JsonObject ext = object(cfg, "externe"), sec = object(cfg, "secours");
		// the external horse (read from the installed horse mod's resources, never shipped with this mod)
		Identifier geo = id(ext != null && string(ext, "modele") != null ? string(ext, "modele")
				: "autonomous_colored_horses:geckolib/models/entity/swem_horse.geo.json");
		Identifier anim = id(ext != null && string(ext, "animations") != null ? string(ext, "animations")
				: "autonomous_colored_horses:geckolib/animations/entity/swem_horse.animation.json");
		JsonObject geoJson = geo == null ? null : json(manager, geo);
		if (geoJson == null) {
			String line = "Caravans: external horse " + geo + " absent (horse mod not installed): the mod's own horse is drawn";
			MedievalShips.LOGGER.info(line);
			SUMMARY.add(line);
		} else {
			JsonObject animJson = anim == null ? null : json(manager, anim);
			BedrockGeo.Report report = new BedrockGeo.Report();
			try {
				BbModel m = BedrockGeo.load(geoJson, animJson, report);
				HorseRig rig = new HorseRig(m, number(ext, "echelle", 1.0), true);
				HorseGait.Speeds speeds = new HorseGait.Speeds();
				speeds(object(ext, "allures"), speeds);
				measure(rig, speeds, object(ext, "allures"), "external");
				external = new Horse(m, rig, speeds, "externe (" + geo + ")", true, null);
				externalReport = report;
				String line = "Caravans: external horse read: " + report.bones + " bones, " + report.cubes + " cubes, " + report.animations + " animations"
						+ (animJson == null ? " (no animation file: a still horse)" : "") + (report.warnings.isEmpty() ? "" : ", " + report.warnings.size()
						+ " warning(s): " + report.warnings.get(0));
				MedievalShips.LOGGER.info(line);
				SUMMARY.add(line);
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.warn("Caravans: external horse {} unreadable ({}): the mod's own horse is drawn", geo, e.toString());
			}
		}
		// the coats of the external horse
		JsonObject coats = object(cfg, "robes"), coatsFb = object(cfg, "robes_secours");
		for (CaravanType t : CaravanType.ALL) {
			Identifier c = id(string(coats, t.id()));
			if (c == null) {
				c = Identifier.of("autonomous_colored_horses", "textures/entity/horse/coats/" + t.defaultCoat() + ".png");
			}
			if (external != null && !exists(manager, c)) {
				MedievalShips.LOGGER.warn("Caravans: coat {} of {} absent", c, t.entityId());
			}
			COATS.put(t, c);
			Identifier f = id(string(coatsFb, t.id()));
			if (f != null) {
				COATS_FALLBACK.put(t, f);
			}
		}
		// the mod's own horse (team of the armours), else the provisional one built in
		Identifier fbPath = id(sec != null && string(sec, "modele") != null ? string(sec, "modele") : FALLBACK_HORSE.toString());
		JsonObject fbJson = fbPath == null ? null : json(manager, fbPath);
		if (fbJson != null) {
			try {
				BbModel m = new BbModel(fbJson, null, null);
				HorseRig rig = new HorseRig(m, number(sec, "echelle", 1.0));
				HorseGait.Speeds speeds = new HorseGait.Speeds();
				speeds(object(sec, "allures"), speeds);
				measure(rig, speeds, object(sec, "allures"), "mod's");
				List<Identifier> tex = textures(manager, fbJson, "caravane_cheval", fbPath.toString());
				Identifier explicit = id(string(sec, "texture"));
				fallback = new Horse(m, rig, speeds, "secours (" + fbPath + ")", false, explicit != null ? explicit : tex.get(0));
				MedievalShips.LOGGER.info("Caravans: the mod's horse {} read: {} bones, {} animations", fbPath, m.bones.size(), m.animations.size());
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.warn("Caravans: the mod's horse {} unreadable ({}): the provisional horse is drawn", fbPath, e.toString());
			}
		} else {
			MedievalShips.LOGGER.info("Caravans: no {} yet: the provisional horse (built in) is drawn when the external one is absent", fbPath);
		}
		if (fallback == null) {
			BedrockGeo.Report report = new BedrockGeo.Report();
			BbModel m = BedrockGeo.load(CaravanFallbacks.horseGeometry(), CaravanFallbacks.horseAnimations(), report);
			HorseGait.Speeds speeds = new HorseGait.Speeds();
			speeds.walk = 0.045;
			speeds.trot = 0.13;
			speeds.canter = 0.2;
			speeds.gallop = 0.32;
			speeds.back = 0.04;
			fallback = new Horse(m, new HorseRig(m, 1.0, true), speeds, "provisoire (intégré)", false, null);
			for (CaravanType t : CaravanType.ALL) {
				COATS_FALLBACK.putIfAbsent(t, Identifier.of(CaravanFallbacks.horseTexture(t.defaultCoat())));
			}
		}
	}

	/**
	 * The natural speed of each gait {@code chevaux.json} does not give, measured on the model's own strides (no sliding
	 * hooves whatever horse is drawn); a cycle made the other way round is played backwards. One log line.
	 */
	private static void measure(HorseRig rig, HorseGait.Speeds speeds, @Nullable JsonObject given, String which) {
		StringBuilder sb = new StringBuilder();
		for (String g : List.of(HorseGait.WALK, HorseGait.TROT, HorseGait.CANTER, HorseGait.GALLOP, HorseGait.BACK)) {
			if (given != null && given.has(g)) {
				continue;
			}
			double v = rig.naturalSpeed(g);
			if (!Double.isFinite(v)) {
				continue;
			}
			// the backing-up cycle's own way is backward: its hooves move forward under the body
			double own = g.equals(HorseGait.BACK) ? -v : v;
			speeds.set(g, own);
			sb.append(String.format(java.util.Locale.ROOT, " %s %.3f%s", g, Math.abs(own), own < 0 ? " (joué à rebours)" : ""));
		}
		if (sb.length() > 0) {
			MedievalShips.LOGGER.info("Caravans: gaits of the {} horse measured on its strides (blocks/tick):{}", which, sb);
		}
	}

	private static void speeds(JsonObject o, HorseGait.Speeds speeds) {
		if (o == null) {
			return;
		}
		for (Map.Entry<String, JsonElement> e : o.entrySet()) {
			try {
				speeds.set(e.getKey(), e.getValue().getAsDouble());
			} catch (RuntimeException ignored) {
				// not a number: the default kept
			}
		}
	}

	/**
	 * The textures of a model by index: {@code medievalships:textures/entity/<name>.png} after the names of its textures when
	 * that file exists, else {@code <fallbackName>.png}; one line of log for each missing one.
	 */
	private static List<Identifier> textures(ResourceManager manager, JsonObject bbmodel, String fallbackName, String what) {
		List<Identifier> out = new ArrayList<>();
		Identifier fb = MedievalShips.id("textures/entity/" + fallbackName + ".png");
		if (bbmodel.has("textures") && bbmodel.get("textures").isJsonArray()) {
			for (JsonElement e : bbmodel.getAsJsonArray("textures")) {
				String name = e.isJsonObject() ? string(e.getAsJsonObject(), "name") : null;
				Identifier id = null;
				if (name != null) {
					String n = name.trim().toLowerCase(java.util.Locale.ROOT);
					if (n.endsWith(".png")) {
						n = n.substring(0, n.length() - 4);
					}
					id = Identifier.tryParse("medievalships:textures/entity/" + n + ".png");
				}
				if (id == null || !exists(manager, id)) {
					if (!exists(manager, fb)) {
						MedievalShips.LOGGER.warn("Caravans: texture {} of {} absent (nor {})", id, what, fb);
					}
					id = fb;
				}
				out.add(id);
			}
		}
		if (out.isEmpty()) {
			if (!exists(manager, fb)) {
				MedievalShips.LOGGER.warn("Caravans: texture {} of {} absent", fb, what);
			}
			out.add(fb);
		}
		return out;
	}

	private static void loadBody(ResourceManager manager, CaravanType t) {
		var spec = CaravanSpecs.get(t);
		Identifier id = MedievalShips.id(t.modelPath());
		JsonObject json = json(manager, id);
		boolean provisional = json == null;
		List<Identifier> tex;
		if (json == null) {
			MedievalShips.LOGGER.info("Caravans: no {} yet: the provisional wagon is drawn for {}", id, t.entityId());
			json = CaravanFallbacks.wagon(spec);
			tex = new ArrayList<>();
			for (String s : CaravanFallbacks.WAGON_TEXTURES) {
				tex.add(Identifier.of(s));
			}
		} else {
			tex = textures(manager, json, t.entityId(), id.toString());
		}
		CaravanRig.prepare(json);
		fr.medievalships.client.model.CaravanShades.prepareWindows(json); // 1.48.1 (team F): its windows out by day, lit at night
		BbModel m = new BbModel(json, null, null);
		CaravanRig rig = new CaravanRig(m, spec.frontRadius(), spec.rearRadius(), spec.doors());
		if (!provisional && !rig.missingBones().isEmpty()) {
			MedievalShips.LOGGER.warn("Caravans: {} has no bone {} (drawn without their movement)", id, rig.missingBones());
		}
		if (!rig.missingDoors().isEmpty()) {
			// 1.43.0: a door the descriptor declares but the model lacks: nothing swings there
			MedievalShips.LOGGER.warn("Caravans: {} has no door bone {} declared by its descriptor (no door swings there)", id, rig.missingDoors());
		}
		// 1.45.0: its level of detail, when there is one (the same frame, textures and moving bones; drawn far away)
		BbModel lod = null;
		CaravanRig lodRig = null;
		Identifier lodId = MedievalShips.id(t.lodModelPath());
		JsonObject lodJson = provisional ? null : json(manager, lodId);
		if (lodJson != null) {
			CaravanRig.prepare(lodJson);
			fr.medievalships.client.model.CaravanShades.prepareWindows(lodJson); // 1.48.1 (team F)
			BbModel l = new BbModel(lodJson, null, null);
			CaravanRig lr = new CaravanRig(l, spec.frontRadius(), spec.rearRadius(), spec.doors());
			List<String> lacks = new ArrayList<>(lr.missingBones());
			lacks.removeAll(rig.missingBones());
			if (!lacks.isEmpty() || lr.doorCount() != rig.doorCount()) {
				MedievalShips.LOGGER.warn("Caravans: {} ignored: it lacks the moving bones {} or the doors ({} of {}) of {}", lodId, lacks, lr.doorCount(),
						rig.doorCount(), id);
			} else {
				lod = l;
				lodRig = lr;
				l.rigidGroups = true;
				MedievalShips.LOGGER.info("Caravans: level of detail {} ({} quads, {} for the full model)", lodId, l.quadCount(), m.quadCount());
			}
		}
		m.rigidGroups = true; // 1.45.0: the body and what it carries baked in its frame (CaravanPerf.legacy draws as 1.44.0)
		BODIES.put(t, new Body(m, rig, tex, provisional, lod, lodRig, interiorBones(m), lod == null ? new int[0] : interiorBones(lod)));
	}

	private static void loadArmor(ResourceManager manager, CaravanType t) {
		Identifier id = MedievalShips.id(t.armorPath());
		JsonObject json = json(manager, id);
		if (json == null) {
			return; // the armours come with the horses' team: the horse is drawn bare meanwhile (told in the summary)
		}
		BbModel m = new BbModel(json, null, null, true); // 1.48.0 (team C): its pan_* elements float with the gait (ArmorCloth)
		ARMOR_MODELS.put(t, m);
		// 1.49.4 (équipe C): its level of detail (the skirts baked as written), its crest
		BbModel lodModel = new BbModel(fr.medievalships.client.model.ArmorTrim.lod(json), null, null, false);
		boolean crest = fr.medievalships.client.model.ArmorTrim.crest(json);
		List<Identifier> tex = textures(manager, json, "caravane_armure_" + t.id(), id.toString());
		ARMOR_TEXTURES.put(t, tex);
		for (int pass = 0; pass < 2; pass++) {
			Horse h = pass == 0 ? external : fallback;
			if (h == null) {
				continue;
			}
			HorseRig.Armor fit = h.rig().attach(m);
			HorseRig.Armor lodFit = h.rig().attach(lodModel); // 1.49.4 (équipe C)
			(pass == 0 ? ARMORS_EXTERNAL : ARMORS_FALLBACK).put(t, new Armor(fit, tex, lodFit, crest));
			if (!fit.unmatched.isEmpty()) {
				MedievalShips.LOGGER.warn("Caravans: armour {} on the {} horse: groups named like no bone {} (they follow its body)", id,
						h.external() ? "external" : "mod's", fit.unmatched);
			}
		}
	}

	// ------------------------------------------------------------------ 1.44.0: the coat each owner chose (team Z2)

	/** The chosen coats of the external horse (its mod's, read at run time only) and of the mod's horse, its markings. */
	private static final Map<HorseCoat.Robe, Identifier> CHOSEN_EXTERNAL = new EnumMap<>(HorseCoat.Robe.class);
	private static final Map<HorseCoat.Robe, Identifier> CHOSEN_FALLBACK = new EnumMap<>(HorseCoat.Robe.class);
	private static final Map<HorseCoat.Marks, Identifier> MARKS_FALLBACK = new EnumMap<>(HorseCoat.Marks.class);

	/**
	 * Reads {@code chevaux.json}'s {@code robes_au_choix} (the defaults of {@link HorseCoat} for what it leaves out): the
	 * mod's own coats and markings that are there; the external horse's coats are only referenced (its mod's files).
	 */
	private static void reloadChosenCoats(ResourceManager manager) {
		CHOSEN_EXTERNAL.clear();
		CHOSEN_FALLBACK.clear();
		MARKS_FALLBACK.clear();
		JsonObject cfg = json(manager, CONFIG);
		JsonObject chosen = object(cfg, "robes_au_choix");
		JsonObject ext = object(chosen, "externe"), fb = object(chosen, "secours"), marks = object(chosen, "marques_secours");
		int missing = 0;
		for (HorseCoat.Robe r : HorseCoat.Robe.values()) {
			Identifier e = id(string(ext, r.id()));
			CHOSEN_EXTERNAL.put(r, e != null ? e : Identifier.of(r.externalTexture()));
			Identifier f = id(string(fb, r.id()));
			f = f != null ? f : Identifier.of(r.fallbackTexture());
			if (exists(manager, f)) {
				CHOSEN_FALLBACK.put(r, f);
			} else {
				missing++;
			}
		}
		for (HorseCoat.Marks m : HorseCoat.Marks.values()) {
			if (m.fallbackTexture() == null) {
				continue;
			}
			Identifier f = id(string(marks, m.id()));
			f = f != null ? f : Identifier.of(m.fallbackTexture());
			if (exists(manager, f)) {
				MARKS_FALLBACK.put(m, f);
			} else {
				missing++;
			}
		}
		if (missing > 0) {
			MedievalShips.LOGGER.warn("Caravans: {} chosen coat(s) or marking(s) of the mod's horse absent (the caravan's own coat is drawn)", missing);
		}
	}

	/**
	 * The coat of a caravan's horse with its owner's choice: the external horse's coat of that name (its mod's file), the
	 * mod's horse's own, the nearest vanilla coat on the provisional horse built in; the caravan's own when nothing is
	 * chosen or the chosen one is missing.
	 */
	@Nullable
	public static Identifier coat(CaravanType type, Horse horse, @Nullable HorseCoat.Choice choice) {
		if (choice == null || choice.robe() == null) {
			return coat(type, horse);
		}
		HorseCoat.Robe r = choice.robe();
		Identifier c;
		if (horse.external()) {
			c = CHOSEN_EXTERNAL.get(r);
		} else if (horse.texture() == null) {
			c = Identifier.of(r.vanillaTexture()); // the provisional horse: vanilla layout
		} else {
			c = CHOSEN_FALLBACK.get(r);
		}
		return c != null ? c : coat(type, horse);
	}

	/**
	 * The markings over the coat, or null: the mod's horse's own overlays, vanilla's on the provisional horse (the paint
	 * wears its white patches); none on the external horse (its coats have theirs painted in).
	 */
	@Nullable
	public static Identifier marks(CaravanType type, Horse horse, @Nullable HorseCoat.Choice choice) {
		if (horse.external() || choice == null) {
			return null;
		}
		HorseCoat.Marks m = choice.marks();
		if (horse.texture() == null) {
			if (m == HorseCoat.Marks.AUCUNE && choice.robe() != null) {
				m = choice.robe().vanillaImplicitMarks();
			}
			return m.vanillaTexture() == null ? null : Identifier.of(m.vanillaTexture());
		}
		return MARKS_FALLBACK.get(m);
	}
}
