package fr.medievalships.client.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.entity.Entity;

import fr.medievalships.client.vehicle.VehicleCamera;

/** 1.42.0: the mouse with the left button held orbits the pilot camera instead of turning the player ({@link VehicleCamera#look}). */
@Mixin(Entity.class)
abstract class PilotLookMixin {
	@Inject(method = "changeLookDirection", at = @At("HEAD"), cancellable = true)
	private void medievalships$pilotOrbit(double cursorDeltaX, double cursorDeltaY, CallbackInfo ci) {
		if (VehicleCamera.look((Entity) (Object) this, cursorDeltaX, cursorDeltaY)) {
			ci.cancel();
		}
	}
}
