package fr.medievalships.client.mixin;

import org.spongepowered.asm.mixin.Final;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.Mouse;
import net.minecraft.client.input.MouseInput;

import fr.medievalships.client.vehicle.VehicleCamera;

/**
 * 1.42.0: while a player drives a vehicle with the pilot camera, the left button held orbits the camera (a short click keeps
 * its action) and the wheel zooms instead of changing the hotbar slot ({@link VehicleCamera}).
 */
@Mixin(Mouse.class)
abstract class PilotMouseMixin {
	@Shadow
	@Final
	private MinecraftClient client;

	@Inject(method = "onMouseButton", at = @At("HEAD"), cancellable = true)
	private void medievalships$pilotButton(long window, MouseInput input, int action, CallbackInfo ci) {
		if (client.getWindow() != null && window == client.getWindow().getHandle() && VehicleCamera.mouseButton(client, input.button(), action)) {
			ci.cancel();
		}
	}

	@Inject(method = "onMouseScroll", at = @At("HEAD"), cancellable = true)
	private void medievalships$pilotZoom(long window, double horizontal, double vertical, CallbackInfo ci) {
		if (client.getWindow() != null && window == client.getWindow().getHandle() && VehicleCamera.scroll(client, vertical)) {
			ci.cancel();
		}
	}
}
