package fr.medievalships.client.render;

import java.io.InputStream;
import java.io.Reader;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.texture.NativeImage;
import net.minecraft.client.texture.NativeImageBackedTexture;
import net.minecraft.resource.Resource;
import net.minecraft.resource.ResourceManager;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.TexelMask;
import fr.medievalships.core.ShipType;
import fr.medievalships.core.Ships;
import fr.medievalships.core.WreckPatch;
import fr.medievalships.core.WreckTexture;
import fr.medievalships.core.WreckTypes;

/**
 * The wrecks' models and textures on the client (1.38.0), made the first time a wreck of a ship is drawn, off the render
 * thread (one worker thread: reading a ship's model, applying its patch, baking its static mesh can take a moment for the
 * biggest ones), then kept until the resources reload:
 * <ul>
 * <li>one {@link Entry} per ship: its model read from the ship's own {@code .bbmodel} changed by the wreck's patch
 * ({@link WreckPatch#apply}), baked once and shared by its seven variants (and its ghost ship's wreck), with the pose, the
 * torn areas and the textures the patch adds;</li>
 * <li>one dynamic texture per ship, variant and texture of the ship ({@link WreckTexture#transform} of the ship's own
 * texture, registered as a {@link NativeImageBackedTexture}), the textures the patch adds (the shared atlas of the wrecks'
 * details) used as they are;</li>
 * <li>for a ghost ship's wreck, the emissive pass of its mask ({@link #glow}): the wreck's model kept to the faces the
 * ghost's mask shines on, like the ghost ship's own.</li>
 * </ul>
 * Until something is ready, {@link #get} and {@link #texture} answer null and the wreck is simply not drawn yet. A patch
 * that does not fit the ship's model (made for another version of it) is logged once and the wreck is not drawn.
 */
public final class WreckModels {
	/** A ship's wreck model: the model, its pose, its torn areas, how many textures are the ship's, the paths of the patch's own. */
	public record Entry(String ship, BbModel model, WreckPatch.Pose pose, List<WreckPatch.Tear> tears, int shipTextures, List<Identifier> extra,
			WreckRig rig) {
	}

	private static final ExecutorService WORKER = Executors.newSingleThreadExecutor(r -> {
		Thread t = new Thread(r, "medievalships-wrecks");
		t.setDaemon(true);
		t.setPriority(Thread.NORM_PRIORITY - 1);
		return t;
	});
	private static final Map<String, CompletableFuture<Entry>> MODELS = new ConcurrentHashMap<>();
	private static final Map<String, CompletableFuture<BbModel>> GLOWS = new ConcurrentHashMap<>();
	/** The dynamic textures by key {@code ship/variant/index}: null while computed, the id once registered. */
	private static final Map<String, Identifier> TEXTURES = new ConcurrentHashMap<>();
	private static final Map<String, Boolean> PENDING = new ConcurrentHashMap<>();
	/** How many wreck models were built (tests). */
	public static volatile int built;
	/** How many dynamic textures were registered (tests). */
	public static volatile int texturesMade;
	/** The generation of the cache: bumped by each reload, so a texture finished for an older one is thrown away. */
	private static volatile int generation;

	private WreckModels() {
	}

	/** Resources reloaded (F3+T, a resource pack): every model, emissive pass and texture is made again when next drawn. */
	public static void reload(ResourceManager manager) {
		generation++;
		MODELS.clear();
		GLOWS.clear();
		PENDING.clear();
		READY.clear();
		List<Identifier> old = new ArrayList<>(TEXTURES.values());
		TEXTURES.clear();
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc != null && mc.getTextureManager() != null) {
			for (Identifier id : old) {
				mc.getTextureManager().destroyTexture(id);
			}
		}
	}

	/** The wreck model of a ship, or null while it is made (it starts being made at the first call) or when it cannot be. */
	@Nullable
	public static Entry get(String ship) {
		CompletableFuture<Entry> f = MODELS.computeIfAbsent(ship, s -> CompletableFuture.supplyAsync(() -> load(s), WORKER));
		return f.isDone() && !f.isCompletedExceptionally() ? f.getNow(null) : null;
	}

	/** Is a wreck model made already (no wait)? */
	public static boolean ready(String ship) {
		CompletableFuture<Entry> f = MODELS.get(ship);
		return f != null && f.isDone() && !f.isCompletedExceptionally() && f.getNow(null) != null;
	}

	private static ResourceManager resources() {
		return MinecraftClient.getInstance().getResourceManager();
	}

	@Nullable
	private static JsonObject json(Identifier id) {
		Optional<Resource> r = resources().getResource(id);
		if (r.isEmpty()) {
			return null;
		}
		try (Reader reader = r.get().getReader()) {
			return JsonParser.parseReader(reader).getAsJsonObject();
		} catch (Exception e) {
			MedievalShips.LOGGER.error("Wreck: could not read {}", id, e);
			return null;
		}
	}

	/** The patched model JSON of a ship's wreck and its patch, or null. */
	@Nullable
	private static JsonObject[] patched(String ship) {
		WreckTypes.Ship s = WreckTypes.ship(ship);
		if (s == null) {
			return null;
		}
		JsonObject patch = json(MedievalShips.id(s.patch()));
		JsonObject model = json(MedievalShips.id(s.model()));
		if (patch == null || model == null) {
			MedievalShips.LOGGER.warn("Wreck of {}: {} missing, not drawn", ship, patch == null ? s.patch() : s.model());
			return null;
		}
		try {
			return new JsonObject[] {WreckPatch.apply(model, patch), patch};
		} catch (IllegalArgumentException e) {
			MedievalShips.LOGGER.error("Wreck of {}: its patch does not fit the ship's model ({}); regenerate it with tools/wreck", ship, e.getMessage());
			return null;
		}
	}

	@Nullable
	private static Entry load(String ship) {
		long t0 = System.nanoTime();
		JsonObject[] p = patched(ship);
		if (p == null) {
			return null;
		}
		JsonObject patch = p[1];
		int shipTextures = Math.max(1, p[0].has("textures") ? p[0].getAsJsonArray("textures").size() - WreckPatch.extraTextures(patch).size() : 1);
		BbModel model = new BbModel(p[0], null, null);
		model.staticQuadCount(); // baked here, off the render thread
		List<Identifier> extra = new ArrayList<>();
		for (String path : WreckPatch.extraTextures(patch)) {
			extra.add(MedievalShips.id(path));
		}
		Entry e = new Entry(ship, model, WreckPatch.pose(patch), WreckPatch.tears(patch), shipTextures, List.copyOf(extra), WreckRig.of(model));
		built++;
		MedievalShips.LOGGER.info("Wreck model of {}: {} bones, {} faces ({} static in {} cells), built in {} ms", ship, model.bones.size(), model.quadCount(),
				model.staticQuadCount(), model.staticCellCount(), (System.nanoTime() - t0) / 1_000_000);
		return e;
	}

	/**
	 * The emissive pass of a ghost ship's wreck (the wreck's model kept to the faces the ghost's mask shines on), or null while
	 * it is made or when the ghost has no mask.
	 */
	@Nullable
	public static BbModel glow(WreckTypes.Ghost ghost) {
		CompletableFuture<BbModel> f = GLOWS.computeIfAbsent(ghost.ghost(), g -> CompletableFuture.supplyAsync(() -> loadGlow(ghost), WORKER));
		return f.isDone() && !f.isCompletedExceptionally() ? f.getNow(null) : null;
	}

	/** The emissive mask texture of a ghost ship ({@code textures/entity/<ghost>_glow.png}). */
	public static Identifier glowTexture(WreckTypes.Ghost ghost) {
		ShipType t = shipType(ghost.ghost());
		return MedievalShips.id("textures/entity/" + (t != null ? fr.medievalships.core.GhostShips.glowTexture(t) : ghost.ghost() + "_glow") + ".png");
	}

	@Nullable
	private static BbModel loadGlow(WreckTypes.Ghost ghost) {
		Optional<Resource> r = resources().getResource(glowTexture(ghost));
		if (r.isEmpty()) {
			return null;
		}
		TexelMask mask;
		try (InputStream in = r.get().getInputStream(); NativeImage image = NativeImage.read(in)) {
			mask = TexelMask.fromAlpha(image.getWidth(), image.getHeight(), image.copyPixelsArgb(), 0, 0);
		} catch (Exception e) {
			MedievalShips.LOGGER.warn("Ghost wreck {}: could not read its mask", ghost.ghost(), e);
			return null;
		}
		JsonObject[] p = patched(ghost.base());
		if (p == null || mask.count() == 0) {
			return null;
		}
		BbModel m = new BbModel(p[0], null, mask);
		m.staticQuadCount();
		return m;
	}

	/** A ship type by id (the twenty ships and the two ghost ships), or null. */
	@Nullable
	static ShipType shipType(String id) {
		for (ShipType t : Ships.ALL) {
			if (t.id().equals(id)) {
				return t;
			}
		}
		return null;
	}

	/** The ship's own texture {@code index} of a wreck (the ghost ship's own for a ghost ship's wreck). */
	@Nullable
	static Identifier sourceTexture(String ship, WreckTypes.Ghost ghost, int index) {
		ShipType t = shipType(ghost != null ? ghost.ghost() : ship);
		ShipModels.Visual v = t == null ? null : ShipModels.of(t);
		if (v == null || v.textures().isEmpty()) {
			return null;
		}
		return v.textures().get(Math.min(index, v.textures().size() - 1));
	}

	/** The complete texture lists of the wrecks drawn so far (no lookup per frame once ready), forgotten on reload. */
	private static final Map<fr.medievalships.core.TentType, Identifier[]> READY = new ConcurrentHashMap<>();

	/**
	 * Every texture a wreck is drawn with (index = the model's texture index), or null while one of them is still computed.
	 */
	@Nullable
	public static Identifier[] textures(Entry e, fr.medievalships.core.TentType type, WreckTypes.Variant variant, WreckTypes.Ghost ghost) {
		Identifier[] ids = READY.get(type);
		if (ids != null) {
			return ids;
		}
		int n = e.model().textureCount();
		ids = new Identifier[n];
		for (int t = 0; t < n; t++) {
			ids[t] = texture(e, variant, ghost, t);
			if (ids[t] == null) {
				return null;
			}
		}
		READY.put(type, ids);
		return ids;
	}

	/**
	 * The texture a wreck's faces of texture {@code index} are drawn with, or null while it is computed (it starts being
	 * computed at the first call): a texture of the patch's own as it is, a ship's texture transformed for the variant.
	 */
	@Nullable
	public static Identifier texture(Entry e, WreckTypes.Variant variant, WreckTypes.Ghost ghost, int index) {
		if (index >= e.shipTextures()) {
			int k = index - e.shipTextures();
			return k < e.extra().size() ? e.extra().get(k) : null;
		}
		String owner = ghost != null ? ghost.ghost() : e.ship();
		String key = owner + "/" + variant.key() + "/" + index;
		Identifier id = TEXTURES.get(key);
		if (id != null) {
			return id;
		}
		if (PENDING.putIfAbsent(key, Boolean.TRUE) == null) {
			int gen = generation;
			Identifier source = sourceTexture(e.ship(), ghost, index);
			List<WreckPatch.Tear> tears = new ArrayList<>();
			for (WreckPatch.Tear t : e.tears()) {
				if (t.texture() == index) {
					tears.add(t);
				}
			}
			WORKER.execute(() -> makeTexture(key, owner, source, variant, index, tears, gen));
		}
		return null;
	}

	private static void makeTexture(String key, String owner, @Nullable Identifier source, WreckTypes.Variant variant, int index,
			List<WreckPatch.Tear> tears, int gen) {
		if (source == null) {
			return;
		}
		Optional<Resource> r = resources().getResource(source);
		if (r.isEmpty()) {
			MedievalShips.LOGGER.warn("Wreck texture {}: no source texture {}", key, source);
			return;
		}
		int w, h;
		int[] out;
		try (InputStream in = r.get().getInputStream(); NativeImage image = NativeImage.read(in)) {
			w = image.getWidth();
			h = image.getHeight();
			out = WreckTexture.transform(image.copyPixelsArgb(), w, h, variant, WreckTexture.seed(owner, index, variant), tears);
		} catch (Exception ex) {
			MedievalShips.LOGGER.error("Wreck texture {}: could not be made", key, ex);
			return;
		}
		int[] pixels = out;
		MinecraftClient.getInstance().execute(() -> {
			if (gen != generation) {
				return; // the resources were reloaded meanwhile
			}
			NativeImage image = new NativeImage(w, h, false);
			for (int y = 0; y < h; y++) {
				for (int x = 0; x < w; x++) {
					image.setColorArgb(x, y, pixels[y * w + x]);
				}
			}
			Identifier id = MedievalShips.id("wreck_dynamic/" + key);
			MinecraftClient.getInstance().getTextureManager().registerTexture(id, new NativeImageBackedTexture(() -> "medievalships wreck " + key, image));
			TEXTURES.put(key, id);
			texturesMade++;
		});
	}
}
