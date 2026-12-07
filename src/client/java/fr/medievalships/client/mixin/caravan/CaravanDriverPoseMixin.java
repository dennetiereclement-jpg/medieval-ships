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
import fr.medievalships.core.caravan.CaravanDriverGesture;

/**
 * 1.42.0: marks the driver of a caravan in his render state (his arms then hold the reins, {@link CaravanDriverArmsMixin}),
 * with his gesture at the last change of step (synced: every player near by sees it); 1.44.0: or at his last touch of the
 * spurs.
 */
@Mixin(BipedEntityRenderer.class)
abstract class CaravanDriverPoseMixin {
	@Inject(method = "updateBipedRenderState", at = @At("TAIL"))
	private static void medievalships$caravanDriver(LivingEntity entity, BipedEntityRenderState state, float tickProgress, ItemModelManager itemModelResolver,
			CallbackInfo ci) {
		CaravanDriverState s = (CaravanDriverState) state;
		if (entity.getVehicle() instanceof CaravanEntity c && c.isDriver(entity)) {
			s.medievalships$setHoldsReins(true);
			// 1.44.0: the touch of the spurs (heels and reins) when it is newer than the change of step
			s.medievalships$setGesture(c.driverGesture(tickProgress));
		} else {
			s.medievalships$setHoldsReins(false);
			s.medievalships$setGesture(CaravanDriverGesture.Pose.REST);
		}
	}
}
