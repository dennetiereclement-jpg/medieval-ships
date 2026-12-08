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

import fr.medievalships.client.caravan.CaravanHandState;
import fr.medievalships.core.caravan.CaravanHandGesture;

/**
 * 1.46.0: the right arm's gesture ({@link CaravanHandGesture}) mixed over the arm's pose by its weight, after everything
 * else (the game's poses, the reins of {@link CaravanDriverArmsMixin}: this mixin's priority is higher, its injection runs
 * after): the hand to the mouth follows the head (like the game's horn), the raised arm is absolute; the head's nod.
 */
@Mixin(value = BipedEntityModel.class, priority = 1100)
abstract class CaravanHandArmsMixin {
	@Shadow
	@Final
	public ModelPart rightArm;
	@Shadow
	@Final
	public ModelPart head;

	@Inject(method = "setAngles(Lnet/minecraft/client/render/entity/state/BipedEntityRenderState;)V", at = @At("TAIL"))
	private void medievalships$hand(BipedEntityRenderState state, CallbackInfo ci) {
		CaravanHandGesture.Arm a = ((CaravanHandState) state).medievalships$hand();
		if (a == null || !a.active()) {
			return;
		}
		double w = a.weight();
		if (w > 1e-3) {
			double pitch = a.toMouth() ? CaravanHandGesture.mouthPitch(head.pitch, a.pitch()) : a.pitch();
			double yaw = a.toMouth() ? head.yaw + a.yaw() : a.yaw();
			rightArm.pitch = (float) CaravanHandGesture.mix(rightArm.pitch, pitch, w);
			rightArm.yaw = (float) CaravanHandGesture.mix(rightArm.yaw, yaw, w);
			rightArm.roll = (float) CaravanHandGesture.mix(rightArm.roll, a.roll(), w);
		}
		head.pitch += (float) a.head();
	}
}
