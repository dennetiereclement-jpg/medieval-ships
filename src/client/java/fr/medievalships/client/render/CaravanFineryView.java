package fr.medievalships.client.render;

import java.io.Reader;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonElement;
import com.google.gson.JsonParser;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.resource.Resource;
import net.minecraft.resource.ResourceManager;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.HorseRig;
import fr.medievalships.core.caravan.CaravanDyes;
import fr.medievalships.core.caravan.HorseFinery;
import fr.medievalships.core.caravan.HorseGait;
import fr.medievalships.data.ConfigManager;

/**
 * The horse's finery drawn (1.47.0, team C): {@code models/entity/caravane_parure.bbmodel} (ours, {@code
 * tools/caravanes_chevaux/parure.py}) fitted on the horse like the armours ({@link HorseRig#attach}: each top-level group
 * follows the horse bone of its name, on the fallback horse as on the external one), each piece with a VANILLA texture
 * read at run time: the plume ({@code item/feather}, tinted by its dye), the garland's flowers (each flower's own block
 * texture, a poppy's when it has none), the bells ({@code item/bell}). One draw per piece worn; nothing worn: nothing.
 */
public final class CaravanFineryView {
	public static final Identifier MODEL = MedievalShips.id("models/entity/caravane_parure.bbmodel");
	static final Identifier FEATHER = Identifier.ofVanilla("textures/item/feather.png");
	static final Identifier BELL = Identifier.ofVanilla("textures/item/bell.png");
	static final Identifier POPPY = Identifier.ofVanilla("textures/block/poppy.png");
	/** The model's texture indices: the plume, the first flower (then the two others), the bells. */
	static final int PLUME = 0, FLOWER = 1, BELLS = 4;
	private static final int WHITE = 0xFFFFFFFF;

	@Nullable
	private static BbModel model;
	/** The model fitted on each horse (the fallback and the external one), made when first drawn. */
	private static final Map<CaravanModels.Horse, HorseRig.Armor> FITS = new IdentityHashMap<>();
	/** A flower's item id -> its texture (render thread). */
	private static final Map<String, Identifier> FLOWERS = new HashMap<>();
	private static final HorseRig.TransformSink SINK = new HorseRig.TransformSink(null);
	/** Pieces drawn (the gametest, the stats). */
	public static int piecesDrawn;

	private CaravanFineryView() {
	}

	/** Resources reloaded: the model read again, the fits and the flowers' textures found again when next drawn. */
	public static void reload(ResourceManager manager) {
		FITS.clear();
		FLOWERS.clear();
		model = null;
		Optional<Resource> r = manager.getResource(MODEL);
		if (r.isEmpty()) {
			MedievalShips.LOGGER.warn("Caravans: no {} (the horses' finery is not drawn)", MODEL);
			return;
		}
		try (Reader reader = r.get().getReader()) {
			JsonElement e = JsonParser.parseReader(reader);
			model = new BbModel(e.getAsJsonObject(), null, null);
		} catch (Exception e) {
			MedievalShips.LOGGER.warn("Caravans: {} unreadable: {}", MODEL, e.toString());
		}
	}

	/** Is the finery's model loaded (the gametest)? */
	public static boolean loaded() {
		return model != null;
	}

	@Nullable
	static HorseRig.Armor fit(CaravanModels.Horse horse) {
		BbModel m = model;
		if (m == null) {
			return null;
		}
		return FITS.computeIfAbsent(horse, h -> h.rig().attach(m));
	}

	/** The texture of a flower of the garland: its block texture, else its item texture, else a poppy's. */
	static Identifier flowerTexture(String item) {
		return FLOWERS.computeIfAbsent(item == null ? "" : item, s -> {
			Identifier id = Identifier.tryParse(s);
			if (id != null) {
				ResourceManager rm = MinecraftClient.getInstance().getResourceManager();
				for (String folder : new String[] {"textures/block/", "textures/item/"}) {
					Identifier t = Identifier.of(id.getNamespace(), folder + id.getPath() + ".png");
					if (rm.getResource(t).isPresent()) {
						return t;
					}
				}
			}
			return POPPY;
		});
	}

	/** The plume's colour: its dye's, white (the feather's own) when undyed. */
	static int plumeColor(int dye) {
		return CaravanDyes.valid(dye) ? CaravanDyes.argb(dye) : WHITE;
	}

	/**
	 * Submits the finery a horse wears (in the horse's frame, after its armour): one command per piece. {@code light} the
	 * horse's light, {@code glow} full light.
	 */
	static void submit(OrderedRenderCommandQueue queue, MatrixStack matrices, MeshEmitter emitter, CaravanModels.Horse horse,
			List<HorseGait.Layer> layers, @Nullable HorseFinery finery, int light, int glow) {
		submit(queue, matrices, emitter, horse, layers, finery, light, glow, false);
	}

	/** 1.49.4 (équipe C): {@code crest}: the horse's armour wears a crest on its headstall, the plume is left out (it would stand in it). */
	static void submit(OrderedRenderCommandQueue queue, MatrixStack matrices, MeshEmitter emitter, CaravanModels.Horse horse,
			List<HorseGait.Layer> layers, @Nullable HorseFinery finery, int light, int glow, boolean crest) {
		if (finery == null || finery.isEmpty() || !ConfigManager.server().caravanes.finery) {
			return;
		}
		HorseRig.Armor fit = fit(horse);
		if (fit == null || fit.parts.isEmpty()) {
			return;
		}
		if (finery.hasPlume() && !crest) {
			piece(queue, matrices, emitter, horse, layers, fit, PLUME, FEATHER, plumeColor(finery.plumeDye()), light, glow);
		}
		for (int k = 0; k < Math.min(HorseFinery.MAX_FLOWERS, finery.flowers()); k++) {
			piece(queue, matrices, emitter, horse, layers, fit, FLOWER + k, flowerTexture(finery.flower(k)), WHITE, light, glow);
		}
		if (finery.hasBells()) {
			piece(queue, matrices, emitter, horse, layers, fit, BELLS, BELL, WHITE, light, glow);
		}
	}

	private static void piece(OrderedRenderCommandQueue queue, MatrixStack matrices, MeshEmitter emitter, CaravanModels.Horse horse,
			List<HorseGait.Layer> layers, HorseRig.Armor fit, int texture, Identifier id, int color, int light, int glow) {
		queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(id), (entry, vertices) -> {
			BbModel.Pose pose = horse.model().scratchPose();
			horse.rig().pose(pose, layers);
			BbModel.Pose finePose = fit.model.scratchPose();
			SINK.target = emitter.begin(entry, vertices, light, light, glow, true, false, true, color);
			for (int i = 0; i < fit.parts.size(); i++) {
				SINK.matrix = horse.rig().armorTransform(pose, fit, i);
				fit.model.renderPart(finePose, fit.parts.get(i), texture, SINK);
			}
			piecesDrawn++;
		});
	}
}
