package fr.medievalships.client.mixin.caravan;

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

import fr.medievalships.client.caravan.CaravanDriverState;

/**
 * 1.42.0: the driver of a caravan holds the reins: both arms stretched forward and a little down, the hands close together
 * in front of him (the reins are drawn from there to the horse's bit by the caravan's renderer); a slight sway with the
 * horse's steps. Applied after the vanilla riding pose, seen by everybody.
 */
@Mixin(BipedEntityModel.class)
abstract class CaravanDriverArmsMixin {
	@Shadow
	@Final
	public ModelPart rightArm;
	@Shadow
	@Final
	public ModelPart leftArm;

	@Inject(method = "setAngles(Lnet/minecraft/client/render/entity/state/BipedEntityRenderState;)V", at = @At("TAIL"))
	private void medievalships$holdReins(BipedEntityRenderState state, CallbackInfo ci) {
		if (!((CaravanDriverState) state).medievalships$holdsReins()) {
			return;
		}
		float sway = 0.04f * MathHelper.sin(state.age * 0.35f);
		rightArm.pitch = -0.95f + sway;
		leftArm.pitch = -0.95f - sway;
		rightArm.yaw = -0.18f;
		leftArm.yaw = 0.18f;
		rightArm.roll = 0f;
		leftArm.roll = 0f;
	}
}
