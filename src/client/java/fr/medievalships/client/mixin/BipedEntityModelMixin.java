package fr.medievalships.client.mixin;

import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.model.ModelPart;
import net.minecraft.client.render.entity.model.BipedEntityModel;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.util.math.MathHelper;

import fr.medievalships.client.render.SiegeRenderState;
import fr.medievalships.core.SiegeEngine;

/**
 * 1.41.0: the arms of a player carrying a siege ammunition hold it in front of him, both of them (a stone ball against the
 * chest, a great bolt across); the arms of a player working an engine's winch turn it, one after the other. Applied after
 * the vanilla pose (walking, sneaking...), seen by everybody.
 */
@Mixin(BipedEntityModel.class)
abstract class BipedEntityModelMixin {
	@Shadow
	@Final
	public ModelPart rightArm;
	@Shadow
	@Final
	public ModelPart leftArm;

	@Inject(method = "setAngles(Lnet/minecraft/client/render/entity/state/BipedEntityRenderState;)V", at = @At("TAIL"))
	private void medievalships$siegeArms(BipedEntityRenderState state, CallbackInfo ci) {
		SiegeRenderState siege = (SiegeRenderState) state;
		int ammo = siege.medievalships$ammo();
		if (ammo != 0) {
			boolean bolt = ammo == SiegeEngine.Ammo.FLECHE.code();
			float pitch = bolt ? -1.05f : -0.95f;
			float yaw = bolt ? 0.12f : 0.42f;
			rightArm.pitch = pitch;
			rightArm.yaw = -yaw;
			rightArm.roll = 0f;
			leftArm.pitch = pitch;
			leftArm.yaw = yaw;
			leftArm.roll = 0f;
		} else if (siege.medievalships$operating()) {
			// turning a winch: the two arms forward, going round in turn
			float t = state.age * 0.45f;
			rightArm.pitch = -1.25f + 0.45f * MathHelper.sin(t);
			leftArm.pitch = -1.25f + 0.45f * MathHelper.sin(t + MathHelper.PI);
			rightArm.yaw = -0.25f;
			leftArm.yaw = 0.25f;
			rightArm.roll = 0f;
			leftArm.roll = 0f;
		}
	}
}
