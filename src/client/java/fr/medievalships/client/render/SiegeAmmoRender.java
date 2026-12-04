package fr.medievalships.client.render;

import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.util.math.MatrixStack;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.SiegeEngine;
import fr.medievalships.core.TentType;

/**
 * Draws a siege ammunition's model (1.41.0): its own ({@code bataille_munition_boulet} / {@code bataille_munition_fleche})
 * once its descriptor and model are there, else the large stone ball's or the ballista bolt's
 * ({@link BatailleTypes#ammoModel}), centred on the origin of the matrices and scaled so that its largest side is
 * {@code size} blocks: in a player's arms (third and first person) and on the ground.
 */
public final class SiegeAmmoRender {
	/** Frames that drew an ammunition (tests). */
	public static long drawn, drawnArms, drawnFirstPerson, drawnGround;

	private static final MeshEmitter EMITTER = new MeshEmitter();

	private SiegeAmmoRender() {
	}

	/** The model type drawn for an ammunition (its own, or the fallback's), or null when none is loaded. */
	public static TentType modelType(SiegeEngine.Ammo ammo) {
		TentType own = BatailleTypes.get(ammo.modelKey());
		if (own != null && TentModels.get(own) != null) {
			return own;
		}
		TentType fallback = BatailleTypes.get(ammo.fallbackKey());
		return fallback != null && TentModels.get(fallback) != null ? fallback : null;
	}

	/** Draws it (y up, its front towards +z); false when no model is loaded. */
	public static boolean render(MatrixStack matrices, OrderedRenderCommandQueue queue, SiegeEngine.Ammo ammo, int light, float size) {
		TentType type = ammo == null ? null : modelType(ammo);
		BbModel model = type == null ? null : TentModels.get(type);
		if (model == null) {
			return false;
		}
		TentType.Box e = type.extent();
		double largest = Math.max(e.width(), Math.max(e.height(), e.depth()));
		float scale = (float) (largest > 0.01 ? size / largest : 1.0);
		matrices.push();
		if (ammo == SiegeEngine.Ammo.FLECHE && e.depth() > e.width()) {
			// a bolt modelled along z (its own model) lies across like one modelled along x (the ballista bolt's)
			matrices.multiply(net.minecraft.util.math.RotationAxis.POSITIVE_Y.rotationDegrees(90f));
		}
		matrices.scale(scale, scale, scale);
		matrices.translate(-(e.x0() + e.x1()) / 2, -(e.y0() + e.y1()) / 2, -(e.z0() + e.z1()) / 2);
		int glow = LightmapTextureManager.MAX_LIGHT_COORDINATE;
		queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(TentModels.texture(type)), (entry, vertices) -> {
			BbModel.Pose pose = model.scratchPose();
			model.render(pose, EMITTER.begin(entry, vertices, light, light, glow, false, false, true));
		});
		matrices.pop();
		drawn++;
		return true;
	}
}
