package fr.medievalships.client.mixin.caravan.terrain;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.item.ItemModelManager;
import net.minecraft.client.render.entity.BipedEntityRenderer;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.entity.LivingEntity;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.caravan.CaravanBrakeState;

/** 1.46.0: the driver of a caravan going down a marked slope pulls the brake: how hard, in his render state (synced slope). */
@Mixin(BipedEntityRenderer.class)
abstract class CaravanBrakePoseMixin {
	@Inject(method = "updateBipedRenderState", at = @At("TAIL"))
	private static void medievalships$caravanBrake(LivingEntity entity, BipedEntityRenderState state, float tickProgress, ItemModelManager itemModelResolver,
			CallbackInfo ci) {
		float brake = 0f;
		if (entity.getVehicle() instanceof CaravanEntity c && c.isDriver(entity)) {
			brake = (float) c.ground().brake(tickProgress);
		}
		((CaravanBrakeState) state).medievalships$setBrake(brake);
	}
}
