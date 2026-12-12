package fr.medievalships.client.render;

import java.io.Reader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import net.minecraft.client.MinecraftClient;
import net.minecraft.resource.Resource;
import net.minecraft.resource.ResourceManager;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.MontureRig;
import fr.medievalships.core.monture.MontureFallbackModel;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;
import fr.medievalships.monture.MontureFiches;

/**
 * 1.50.0 (équipe F) : les modèles des montures côté client, lus à la première image où l'on en voit une, gardés jusqu'au
 * prochain rechargement des ressources (F3+T) ou des fiches.
 *
 * <ul>
 * <li>le modèle : {@code assets/<espace>/models/entity/<modele>.bbmodel} de la fiche, préparé pour l'animation procédurale
 * ({@link MontureRig#prepare}) ; absent ou illisible : le modèle de secours ({@link MontureFallbackModel}), une ligne de
 * journal ;</li>
 * <li>son niveau de détail, s'il existe : {@code <modele>_lod.bbmodel}, dessiné au-delà de {@code montures.distanceLod} ;</li>
 * <li>ses textures, par indice, d'après leurs noms dans le modèle : {@code textures/entity/montures/<nom>.png}, puis
 * {@code textures/entity/<nom>.png}, puis la texture de la fiche ({@code textures/entity/<modele>.png}), enfin une texture
 * du jeu de base ; un nom qui porte un espace ({@code minecraft:...}) est pris tel quel.</li>
 * </ul>
 */
public final class MontureModels {
	/** Un modèle prêt à dessiner. */
	public record Model(MontureFiche fiche, BbModel model, MontureRig rig, @Nullable BbModel lod, @Nullable MontureRig lodRig, List<Identifier> textures,
			MontureModelInfo info, boolean fallback) {
	}

	private static final Identifier LAST_RESORT = Identifier.of("minecraft", "textures/block/iron_block.png");
	private static final Map<String, Optional<Model>> CACHE = new HashMap<>();
	private static int generation = Integer.MIN_VALUE;
	/** Lus depuis le dernier rechargement (le test en jeu), dont de secours. */
	public static int loaded, fallbacks;

	private MontureModels() {
	}

	/** Oublie tout (F3+T, déconnexion). */
	public static synchronized void clear() {
		CACHE.clear();
		loaded = 0;
		fallbacks = 0;
	}

	/** Le modèle d'une fiche (lu à la première demande), ou null s'il ne se lit même pas en secours. */
	@Nullable
	public static synchronized Model of(MontureFiche f) {
		int g = MontureFiches.generation();
		if (g != generation) {
			generation = g;
			CACHE.clear();
		}
		Optional<Model> m = CACHE.get(f.id());
		if (m == null) {
			m = Optional.ofNullable(load(f));
			CACHE.put(f.id(), m);
		}
		return m.orElse(null);
	}

	@Nullable
	private static Model load(MontureFiche f) {
		ResourceManager manager = MinecraftClient.getInstance().getResourceManager();
		Identifier id = Identifier.tryParse(f.modeleNamespace() + ":" + f.modelePath());
		JsonObject json = id == null ? null : json(manager, id);
		boolean fallback = json == null;
		if (fallback) {
			MedievalShips.LOGGER.info("Montures : pas de modèle {} : le modèle de secours est dessiné pour {}", id, f.id());
			json = MontureFallbackModel.build(f);
		}
		try {
			Model m = build(manager, f, json, fallback);
			loaded++;
			if (fallback) {
				fallbacks++;
			}
			return m;
		} catch (RuntimeException e) {
			MedievalShips.LOGGER.warn("Montures : modèle de {} inutilisable ({}) : modèle de secours", f.id(), e.toString());
			if (fallback) {
				return null;
			}
			try {
				Model m = build(manager, f, MontureFallbackModel.build(f), true);
				loaded++;
				fallbacks++;
				return m;
			} catch (RuntimeException e2) {
				MedievalShips.LOGGER.warn("Montures : même le modèle de secours de {} ne se lit pas : {}", f.id(), e2.toString());
				return null;
			}
		}
	}

	private static Model build(ResourceManager manager, MontureFiche f, JsonObject json, boolean fallback) {
		MontureModelInfo info = MontureModelInfo.of(json, f.echelle());
		List<Identifier> textures = textures(manager, f, json);
		MontureRig.prepare(json);
		BbModel model = new BbModel(json, null, null);
		model.rigidGroups = true; // comme les caravanes : un os animé et ce qu'il porte sans piste propre bougent d'un bloc
		MontureRig rig = new MontureRig(model, f, bone -> info.wheelRadius(bone, 0.4));
		BbModel lod = null;
		MontureRig lodRig = null;
		if (!fallback) {
			Identifier lodId = Identifier.tryParse(f.modeleNamespace() + ":" + f.modeleLodPath());
			JsonObject lodJson = lodId == null ? null : json(manager, lodId);
			if (lodJson != null) {
				try {
					MontureModelInfo lodInfo = MontureModelInfo.of(lodJson, f.echelle());
					MontureRig.prepare(lodJson);
					lod = new BbModel(lodJson, null, null);
					lod.rigidGroups = true;
					lodRig = new MontureRig(lod, f, bone -> lodInfo.wheelRadius(bone, info.wheelRadius(bone, 0.4)));
				} catch (RuntimeException e) {
					MedievalShips.LOGGER.warn("Montures : niveau de détail de {} illisible : {}", f.id(), e.toString());
					lod = null;
					lodRig = null;
				}
			}
		}
		return new Model(f, model, rig, lod, lodRig, List.copyOf(textures), info, fallback);
	}

	@Nullable
	private static JsonObject json(ResourceManager manager, Identifier id) {
		Optional<Resource> r = manager.getResource(id);
		if (r.isEmpty()) {
			return null;
		}
		try (Reader reader = r.get().getReader()) {
			JsonElement e = JsonParser.parseReader(reader);
			return e != null && e.isJsonObject() ? e.getAsJsonObject() : null;
		} catch (Exception e) {
			MedievalShips.LOGGER.warn("Montures : {} illisible : {}", id, e.toString());
			return null;
		}
	}

	private static boolean exists(ResourceManager manager, @Nullable Identifier id) {
		return id != null && manager.getResource(id).isPresent();
	}

	/** Les textures du modèle par indice (voir la classe). */
	private static List<Identifier> textures(ResourceManager manager, MontureFiche f, JsonObject bbmodel) {
		String ns = f.modeleNamespace();
		String modele = f.modele().substring(f.modele().indexOf(':') + 1);
		Identifier own = Identifier.tryParse(ns + ":textures/entity/" + modele + ".png");
		List<Identifier> out = new ArrayList<>();
		if (bbmodel.has("textures") && bbmodel.get("textures").isJsonArray()) {
			for (JsonElement e : bbmodel.getAsJsonArray("textures")) {
				String name = null;
				if (e.isJsonObject() && e.getAsJsonObject().has("name") && e.getAsJsonObject().get("name").isJsonPrimitive()) {
					name = e.getAsJsonObject().get("name").getAsString();
				}
				out.add(texture(manager, ns, name, own));
			}
		}
		if (out.isEmpty()) {
			out.add(exists(manager, own) ? own : LAST_RESORT);
		}
		return out;
	}

	private static Identifier texture(ResourceManager manager, String ns, @Nullable String name, @Nullable Identifier own) {
		if (name != null) {
			String n = name.trim().toLowerCase(Locale.ROOT);
			if (n.contains(":")) {
				Identifier full = Identifier.tryParse(n.endsWith(".png") ? n : n + ".png");
				if (exists(manager, full)) {
					return full;
				}
			} else {
				if (n.endsWith(".png")) {
					n = n.substring(0, n.length() - 4);
				}
				int slash = n.lastIndexOf('/');
				if (slash >= 0) {
					n = n.substring(slash + 1);
				}
				Identifier a = Identifier.tryParse(ns + ":textures/entity/montures/" + n + ".png");
				if (exists(manager, a)) {
					return a;
				}
				Identifier b = Identifier.tryParse(ns + ":textures/entity/" + n + ".png");
				if (exists(manager, b)) {
					return b;
				}
			}
		}
		if (exists(manager, own)) {
			return own;
		}
		MedievalShips.LOGGER.warn("Montures : texture {} absente (ni {}) : texture du jeu de base", name, own);
		return LAST_RESORT;
	}
}
