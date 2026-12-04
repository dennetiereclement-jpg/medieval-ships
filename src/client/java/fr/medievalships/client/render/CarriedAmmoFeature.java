package fr.medievalships.client.render;

import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.feature.FeatureRenderer;
import net.minecraft.client.render.entity.feature.FeatureRendererContext;
import net.minecraft.client.render.entity.model.EntityModel;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.RotationAxis;

import fr.medievalships.core.SiegeEngine;

/**
 * 1.41.0: the siege ammunition a player carries, drawn in front of him in both arms (a stone ball against the chest, a
 * great bolt across, horizontal), seen by every player around (the arms' pose: {@code BipedEntityModelMixin}). Registered
 * on the players' renderers ({@code LivingEntityFeatureRendererRegistrationCallback}).
 */
public class CarriedAmmoFeature<S extends BipedEntityRenderState, M extends EntityModel<? super S>> extends FeatureRenderer<S, M> {
	public CarriedAmmoFeature(FeatureRendererContext<S, M> context) {
		super(context);
	}

	@Override
	public void render(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, S state, float limbAngle, float limbDistance) {
		int code = ((SiegeRenderState) state).medievalships$ammo();
		SiegeEngine.Ammo ammo = SiegeEngine.Ammo.ofCode(code);
		if (ammo == null || state.invisible) {
			return;
		}
		boolean bolt = ammo == SiegeEngine.Ammo.FLECHE;
		matrices.push();
		// the model's space: y down from the neck, the front towards -z; the ammunition before the chest
		matrices.translate(0f, bolt ? 0.55f : 0.5f, bolt ? -0.5f : -0.48f);
		if (state.isInSneakingPose) {
			matrices.translate(0f, 0.1f, 0.12f);
		}
		matrices.scale(-1f, -1f, 1f);
		if (bolt) {
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(4f));
		}
		if (SiegeAmmoRender.render(matrices, queue, ammo, light, bolt ? 1.4f : 0.7f)) {
			SiegeAmmoRender.drawnArms++;
		}
		matrices.pop();
	}
}
