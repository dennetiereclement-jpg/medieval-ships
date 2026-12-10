package fr.medievalships.client.render;

import java.io.Reader;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import net.minecraft.resource.Resource;
import net.minecraft.resource.ResourceManager;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TentTypes;

/**
 * The tent models, read from {@code assets/medievalships/<TentType.model()>} like the ships' (reloaded with
 * resource packs); every tent draws the shared atlas {@code textures/entity/tents.png}, every cart
 * {@code textures/entity/carts.png} ({@link TentType#texture()}). A prop whose model is missing (not generated yet)
 * is simply not drawn (logged once). 1.34.0: the models a prop draws with its main one ({@link TentType#extraModels()},
 * the divine forge's statue and decor), each with its own atlas ({@link #extras}); a missing one is left out.
 *
 * <p>1.36.0: the models are cached by their path: a model several props name (the four variants of a necromantic
 * decoration share one, each with its own atlas) is read, parsed and baked ONCE, and the props share the same
 * {@link BbModel}. Every prop of {@link TentTypes#REGISTERED} is covered (the eighty necromantic decorations too).
 */
public final class TentModels {
	public static final List<Identifier> TEXTURES = List.of(MedievalShips.id("textures/entity/tents.png"));
	private static final Map<TentType, BbModel> LOADED = new HashMap<>();
	/** A model drawn with a prop's main one (1.34.0, JSON "extra_models"): the model and its atlas. */
	public record Extra(BbModel model, Identifier texture) {
	}

	private static final Map<TentType, List<Extra>> EXTRAS = new HashMap<>();
	private static final Map<String, Identifier> ATLASES = new HashMap<>();
	/** 1.36.0: the models read during the last reload, by path (null: missing or unreadable, so tried only once). */
	private static final Map<String, BbModel> BY_PATH = new HashMap<>();
	/** How many model files the last reload read (one per distinct path: the in-game test checks the sharing). */
	private static int reads;

	private TentModels() {
	}

	@Nullable
	public static BbModel get(TentType type) {
		return LOADED.get(type);
	}

	/** The models drawn with a prop's main one, same transform (empty for most props, or when they are missing). */
	public static List<Extra> extras(TentType type) {
		return EXTRAS.getOrDefault(type, List.of());
	}

	/** The atlas a prop's model is drawn with. */
	public static Identifier texture(TentType type) {
		// 1.41.0: a war tent of a faction slot is drawn with its faction's texture, made at the last resource reload
		Identifier faction = fr.medievalships.client.tentes.FactionTextures.texture(type);
		if (faction != null) {
			return faction;
		}
		return ATLASES.computeIfAbsent(type.texture(), MedievalShips::id);
	}

	/** The number of model files read by the last reload (each distinct path once). */
	public static int reads() {
		return reads;
	}

	/** The number of distinct model paths the last reload found (loaded or not). */
	public static int paths() {
		return BY_PATH.size();
	}

	public static void reload(ResourceManager manager) {
		LOADED.clear();
		EXTRAS.clear();
		BY_PATH.clear();
		reads = 0;
		for (TentType t : TentTypes.REGISTERED) {
			if (t.isWreck()) {
				continue; // 1.38.0: a wreck is the ship's model changed by its patch, made when first drawn (WreckModels)
			}
			for (TentType.ExtraModel extra : t.extraModels()) {
				BbModel m = model(manager, extra.model(), t, "extra model");
				if (m != null) {
					EXTRAS.computeIfAbsent(t, k -> new java.util.ArrayList<>()).add(new Extra(m, ATLASES.computeIfAbsent(extra.texture(), MedievalShips::id)));
				}
			}
			BbModel m = model(manager, t.model(), t, "model");
			if (m != null) {
				LOADED.put(t, m);
			}
		}
		MedievalShips.LOGGER.info("Prop models: {} files read for {} props", reads, LOADED.size());
	}

	// 1.49.0 (équipe O1) : ce que reload lit, pour le lire d'avance hors du fil principal (ModelPreload) : chaque chemin une fois
	static void preload(ModelPreload.Jobs jobs) {
		for (TentType t : TentTypes.REGISTERED) {
			if (t.isWreck()) {
				continue;
			}
			for (TentType.ExtraModel extra : t.extraModels()) {
				jobs.model(MedievalShips.id(extra.model()), null, false);
			}
			jobs.model(MedievalShips.id(t.model()), null, false);
		}
	}

	/** The model of a path, read the first time it is asked for during a reload (logged once), then shared. */
	@Nullable
	private static BbModel model(ResourceManager manager, String path, TentType owner, String what) {
		if (BY_PATH.containsKey(path)) {
			return BY_PATH.get(path);
		}
		BbModel m = null;
		Identifier id = MedievalShips.id(path);
		// 1.49.0 (équipe O1) : le modèle lu d'avance hors du fil principal (ModelPreload), sinon lu ici comme avant
		BbModel preloaded = ModelPreload.model(manager, id, null);
		if (preloaded != null) {
			reads++;
			MedievalShips.LOGGER.info("Loaded {} {} (first used by {}): {} bones, {} faces", what, path, owner.id(), preloaded.bones.size(), preloaded.quadCount());
			BY_PATH.put(path, preloaded);
			return preloaded;
		}
		Optional<Resource> resource = manager.getResource(id);
		if (resource.isEmpty()) {
			MedievalShips.LOGGER.warn("No {} for the prop {} ({}): it will not be drawn", what, owner.id(), id);
		} else {
			try (Reader reader = resource.get().getReader()) {
				reads++;
				m = new BbModel(reader);
				MedievalShips.LOGGER.info("Loaded {} {} (first used by {}): {} bones, {} faces", what, path, owner.id(), m.bones.size(), m.quadCount());
			} catch (Exception e) {
				MedievalShips.LOGGER.error("Could not load the {} {}", what, id, e);
			}
		}
		BY_PATH.put(path, m);
		return m;
	}
}
