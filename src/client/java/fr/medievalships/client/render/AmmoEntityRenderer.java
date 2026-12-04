package fr.medievalships.client.render;

import org.jetbrains.annotations.Nullable;

import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.entity.state.EntityRenderState;
import net.minecraft.client.render.state.CameraRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.RotationAxis;

import fr.medievalships.bataille.AmmoEntity;
import fr.medievalships.core.SiegeEngine;

/** 1.41.0: a siege ammunition on the ground, drawn with its model (a stone ball, a great bolt lying flat). */
public class AmmoEntityRenderer extends EntityRenderer<AmmoEntity, AmmoEntityRenderer.State> {
	public static class State extends EntityRenderState {
		@Nullable
		SiegeEngine.Ammo ammo;
		float yaw;
	}

	public AmmoEntityRenderer(EntityRendererFactory.Context context) {
		super(context);
		this.shadowRadius = 0.3f;
	}

	@Override
	public State createRenderState() {
		return new State();
	}

	@Override
	public void updateRenderState(AmmoEntity entity, State state, float tickProgress) {
		super.updateRenderState(entity, state, tickProgress);
		state.ammo = entity.ammo();
		state.yaw = entity.getYaw();
	}

	@Override
	public void render(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState cameraState) {
		if (state.ammo == null) {
			return;
		}
		boolean bolt = state.ammo == SiegeEngine.Ammo.FLECHE;
		matrices.push();
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-state.yaw));
		matrices.translate(0f, bolt ? 0.13f : 0.47f, 0f);
		if (SiegeAmmoRender.render(matrices, queue, state.ammo, state.light, bolt ? 1.4f : 0.95f)) {
			SiegeAmmoRender.drawnGround++;
		}
		matrices.pop();
		super.render(state, matrices, queue, cameraState);
	}
}
