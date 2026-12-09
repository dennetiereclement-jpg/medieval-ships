package fr.medievalships.client.render;

import java.io.InputStream;
import java.io.Reader;
import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.texture.NativeImage;
import net.minecraft.client.texture.NativeImageBackedTexture;
import net.minecraft.resource.Resource;
import net.minecraft.resource.ResourceManager;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.client.model.CaravanDyeMask;
import fr.medievalships.core.caravan.CaravanDyes;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.data.ConfigManager;

/**
 * The dyed canvases (1.47.0, team C): for a caravan type, a texture of its body and a dye, the same texture with the texels
 * of its dyeable faces (its descriptor's {@code "dyeable"}, read on its model and its level of detail, {@link CaravanDyeMask})
 * recoloured by {@link CaravanDyes#recolor} (the weave, the folds and the shading kept). Made once, on a worker thread, the
 * first time it is drawn (the undyed texture meanwhile), registered as a {@link NativeImageBackedTexture}; at most
 * {@code caravanes.dyedTextures} kept (the least recently drawn freed first); all freed when the resources are reloaded.
 * Since the texture itself is dyed, the static mesh, the rigid groups (1.45.0), the level of detail and the weather's tint
 * (1.46.0) are drawn exactly as before.
 */
public final class CaravanDyeTextures {
	private static final ExecutorService WORKER = Executors.newSingleThreadExecutor(r -> {
		Thread t = new Thread(r, "medievalships-dyes");
		t.setDaemon(true);
		t.setPriority(Thread.NORM_PRIORITY - 1);
		return t;
	});
	/** The registered textures by key {@code type/index/dye}, in the order last drawn (render thread only). */
	private static final LinkedHashMap<String, Identifier> TEXTURES = new LinkedHashMap<>(16, 0.75f, true);
	private static final Set<String> PENDING = ConcurrentHashMap.newKeySet();
	/** Keys that cannot be dyed (no model, nothing dyeable on that texture): drawn undyed without asking again. */
	private static final Set<String> NONE = ConcurrentHashMap.newKeySet();
	/** The dyeable texels per {@code type/index} (worker thread). */
	private static final Map<String, boolean[]> MASKS = new ConcurrentHashMap<>();
	/** Textures made, freed (tests, the stats). */
	public static volatile int made, freed;
	private static volatile int generation;

	private CaravanDyeTextures() {
	}

	/**
	 * The texture to draw a caravan's body with (render thread): {@code source} (its texture {@code index}) dyed with
	 * {@code dye} when it is ready, else {@code source} itself (and its making started).
	 */
	public static Identifier texture(CaravanType type, int index, Identifier source, int dye) {
		if (!CaravanDyes.valid(dye) || !ConfigManager.server().caravanes.dyeing) {
			return source;
		}
		String key = type.id() + "/" + index + "/" + CaravanDyes.id(dye);
		Identifier id = TEXTURES.get(key);
		if (id != null) {
			return id;
		}
		if (!NONE.contains(key) && PENDING.add(key)) {
			int gen = generation;
			WORKER.execute(() -> make(key, type, index, source, dye, gen));
		}
		return source;
	}

	/** Is the dyed texture of this type, index and dye ready (the gametest)? */
	public static boolean ready(CaravanType type, int index, int dye) {
		return TEXTURES.containsKey(type.id() + "/" + index + "/" + CaravanDyes.id(dye));
	}

	/** How many dyed textures are registered now. */
	public static int count() {
		return TEXTURES.size();
	}

	/** Resources reloaded (F3+T, a resource pack): every dyed texture freed, made again when next drawn. */
	public static void reload(ResourceManager manager) {
		generation++;
		PENDING.clear();
		NONE.clear();
		MASKS.clear();
		List<Identifier> old = new ArrayList<>(TEXTURES.values());
		TEXTURES.clear();
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc != null && mc.getTextureManager() != null) {
			for (Identifier id : old) {
				mc.getTextureManager().destroyTexture(id);
			}
		}
	}

	private static void make(String key, CaravanType type, int index, Identifier source, int dye, int gen) {
		try {
			ResourceManager rm = MinecraftClient.getInstance().getResourceManager();
			Optional<Resource> r = rm.getResource(source);
			if (r.isEmpty()) {
				NONE.add(key);
				return;
			}
			int w, h;
			int[] pixels;
			try (InputStream in = r.get().getInputStream(); NativeImage image = NativeImage.read(in)) {
				w = image.getWidth();
				h = image.getHeight();
				pixels = image.copyPixelsArgb();
			}
			boolean[] mask = mask(rm, type, index, w, h);
			if (mask == null || CaravanDyes.recolor(pixels, mask, dye) == 0) {
				NONE.add(key);
				return;
			}
			int[] out = pixels;
			MinecraftClient.getInstance().execute(() -> register(key, out, w, h, gen));
		} catch (Exception e) {
			NONE.add(key);
			MedievalShips.LOGGER.warn("Caravans: dyed texture {} could not be made: {}", key, e.toString());
		} finally {
			PENDING.remove(key);
		}
	}

	/** The dyeable texels of a type's texture (its model and its level of detail), null when it has none. */
	@Nullable
	private static boolean[] mask(ResourceManager rm, CaravanType type, int index, int w, int h) {
		String mk = type.id() + "/" + index + "/" + w + "x" + h;
		boolean[] cached = MASKS.get(mk);
		if (cached != null) {
			return cached.length == 0 ? null : cached;
		}
		CaravanDyeMask dm = new CaravanDyeMask(CaravanSpecs.get(type).dyeable());
		boolean[] mask = new boolean[w * h];
		int faces = 0;
		if (!dm.isEmpty()) {
			for (String path : new String[] {type.modelPath(), type.lodModelPath()}) {
				JsonObject json = json(rm, MedievalShips.id(path));
				if (json != null) {
					faces += dm.add(json, index, mask, w, h);
				}
			}
		}
		boolean empty = faces == 0 || CaravanDyeMask.count(mask) == 0;
		MASKS.put(mk, empty ? new boolean[0] : mask);
		return empty ? null : mask;
	}

	@Nullable
	private static JsonObject json(ResourceManager rm, Identifier id) {
		Optional<Resource> r = rm.getResource(id);
		if (r.isEmpty()) {
			return null;
		}
		try (Reader reader = r.get().getReader()) {
			JsonElement e = JsonParser.parseReader(reader);
			return e.isJsonObject() ? e.getAsJsonObject() : null;
		} catch (Exception e) {
			return null;
		}
	}

	/** On the render thread: the texture registered, the least recently drawn freed beyond {@code caravanes.dyedTextures}. */
	private static void register(String key, int[] pixels, int w, int h, int gen) {
		if (gen != generation) {
			return; // the resources were reloaded meanwhile
		}
		NativeImage image = new NativeImage(w, h, false);
		for (int y = 0; y < h; y++) {
			for (int x = 0; x < w; x++) {
				image.setColorArgb(x, y, pixels[y * w + x]);
			}
		}
		Identifier id = MedievalShips.id("caravan_dyed/" + key);
		MinecraftClient mc = MinecraftClient.getInstance();
		mc.getTextureManager().registerTexture(id, new NativeImageBackedTexture(() -> "medievalships dyed caravan " + key, image));
		TEXTURES.put(key, id);
		made++;
		int max = ConfigManager.server().caravanes.dyedTextures;
		Iterator<Map.Entry<String, Identifier>> it = TEXTURES.entrySet().iterator();
		while (TEXTURES.size() > max && it.hasNext()) {
			Map.Entry<String, Identifier> e = it.next();
			if (e.getKey().equals(key)) {
				continue;
			}
			it.remove();
			mc.getTextureManager().destroyTexture(e.getValue());
			freed++;
		}
	}
}
