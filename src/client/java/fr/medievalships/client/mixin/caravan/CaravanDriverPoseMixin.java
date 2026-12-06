package fr.medievalships.client.mixin.caravan;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.item.ItemModelManager;
import net.minecraft.client.render.entity.BipedEntityRenderer;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.entity.LivingEntity;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.caravan.CaravanDriverState;

/** 1.42.0: marks the driver of a caravan in his render state (his arms then hold the reins, {@link CaravanDriverArmsMixin}). */
@Mixin(BipedEntityRenderer.class)
abstract class CaravanDriverPoseMixin {
	@Inject(method = "updateBipedRenderState", at = @At("TAIL"))
	private static void medievalships$caravanDriver(LivingEntity entity, BipedEntityRenderState state, float tickProgress, ItemModelManager itemModelResolver,
			CallbackInfo ci) {
		((CaravanDriverState) state).medievalships$setHoldsReins(entity.getVehicle() instanceof CaravanEntity c && c.isDriver(entity));
	}
}
