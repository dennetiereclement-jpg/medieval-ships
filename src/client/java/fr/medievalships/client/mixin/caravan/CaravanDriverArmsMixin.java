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
import fr.medievalships.core.caravan.CaravanDriverGesture;

/**
 * 1.42.0: the driver of a caravan holds the reins: both arms stretched forward and a little down, the hands close together
 * in front of him (the reins are drawn from there to the horse's bit by the caravan's renderer); a slight sway with the
 * horse's steps. At a change of step, his gesture ({@link CaravanDriverGesture}): the arms raised then snapped down to speed
 * up, drawn in with the body leaning back to slow down or stop, held drawn while backing up; 1.44.0, the touch of the spurs:
 * both heels kicked back, leaning forward, the reins snapped; 1.46.0, a stroke on the neck: leaning forward, the right
 * arm patting the horse. Applied after the vanilla riding pose, seen by everybody.
 */
@Mixin(BipedEntityModel.class)
abstract class CaravanDriverArmsMixin {
	@Shadow
	@Final
	public ModelPart rightArm;
	@Shadow
	@Final
	public ModelPart leftArm;
	@Shadow
	@Final
	public ModelPart body;
	@Shadow
	@Final
	public ModelPart head;
	/** 1.44.0: the legs (the heels kicked back for the spurs). */
	@Shadow
	@Final
	public ModelPart rightLeg;
	@Shadow
	@Final
	public ModelPart leftLeg;

	@Inject(method = "setAngles(Lnet/minecraft/client/render/entity/state/BipedEntityRenderState;)V", at = @At("TAIL"))
	private void medievalships$holdReins(BipedEntityRenderState state, CallbackInfo ci) {
		CaravanDriverState s = (CaravanDriverState) state;
		if (!s.medievalships$holdsReins()) {
			return;
		}
		CaravanDriverGesture.Pose g = s.medievalships$gesture();
		float sway = g.rest() ? 0.04f * MathHelper.sin(state.age * 0.35f) : 0f;
		float arms = (float) g.arms();
		rightArm.pitch = arms + sway;
		leftArm.pitch = arms - sway;
		rightArm.yaw = -0.18f;
		leftArm.yaw = 0.18f;
		rightArm.roll = 0f;
		leftArm.roll = 0f;
		if (g.lean() != 0) {
			// leaning back on the pull: the body, and the head a little less
			body.pitch += (float) g.lean();
			head.pitch += (float) g.lean() * 0.6f;
		}
		if (g.legs() != 0) {
			// 1.44.0, the spurs: both heels kicked back and a little out
			float k = (float) g.legs();
			rightLeg.pitch += k;
			leftLeg.pitch += k;
			rightLeg.roll += k * 0.3f;
			leftLeg.roll -= k * 0.3f;
		}
		if (g.pat() != 0) {
			// 1.46.0, a stroke on the neck: the right arm alone stretched towards the horse, patting it
			rightArm.pitch += (float) g.pat();
			rightArm.yaw = -0.06f;
		}
	}
}
