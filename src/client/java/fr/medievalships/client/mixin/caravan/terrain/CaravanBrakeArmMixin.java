package fr.medievalships.client.mixin.caravan.terrain;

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

import fr.medievalships.client.caravan.CaravanBrakeState;

/**
 * 1.46.0: on a marked descent the driver pulls the brake lever at his right: his right arm goes down and out to it (the
 * left hand keeps both reins, drawn in a little by the caravan's renderer), the body leans back, braced. Applied after the
 * reins' pose ({@code CaravanDriverArmsMixin}, the default priority), blended by how hard he brakes.
 */
@Mixin(value = BipedEntityModel.class, priority = 1100)
abstract class CaravanBrakeArmMixin {
	@Shadow
	@Final
	public ModelPart rightArm;
	@Shadow
	@Final
	public ModelPart body;
	@Shadow
	@Final
	public ModelPart head;

	@Inject(method = "setAngles(Lnet/minecraft/client/render/entity/state/BipedEntityRenderState;)V", at = @At("TAIL"))
	private void medievalships$pullBrake(BipedEntityRenderState state, CallbackInfo ci) {
		float k = ((CaravanBrakeState) state).medievalships$brake();
		if (!(k > 0.01f)) {
			return;
		}
		k = Math.min(1f, k);
		// the hand on the lever beside the bench, pulling it back with a slight tremor of the effort
		float tremor = 0.03f * MathHelper.sin(state.age * 1.7f) * k;
		rightArm.pitch = MathHelper.lerp(k, rightArm.pitch, -0.3f + tremor);
		rightArm.yaw = MathHelper.lerp(k, rightArm.yaw, 0.1f);
		rightArm.roll = MathHelper.lerp(k, rightArm.roll, 0.38f);
		body.pitch -= 0.12f * k;
		head.pitch -= 0.07f * k;
	}
}
