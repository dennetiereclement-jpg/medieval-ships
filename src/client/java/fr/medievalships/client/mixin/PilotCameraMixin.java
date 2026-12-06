package fr.medievalships.client.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.render.Camera;
import net.minecraft.entity.Entity;
import net.minecraft.world.World;

import fr.medievalships.client.vehicle.VehicleCamera;
import fr.medievalships.core.PilotCameraRig;

/** 1.42.0: the pilot camera places the camera once vanilla has (see {@link VehicleCamera#apply}). */
@Mixin(Camera.class)
abstract class PilotCameraMixin {
	@Shadow
	private boolean thirdPerson;

	@Shadow
	protected abstract void setRotation(float yaw, float pitch);

	@Shadow
	protected abstract void setPos(double x, double y, double z);

	@Inject(method = "update", at = @At("TAIL"))
	private void medievalships$pilotCamera(World area, Entity focusedEntity, boolean thirdPersonView, boolean inverseView, float tickProgress,
			CallbackInfo ci) {
		PilotCameraRig.Pose pose = VehicleCamera.apply((Camera) (Object) this, focusedEntity, tickProgress);
		if (pose != null) {
			setRotation((float) pose.yaw(), (float) pose.pitch());
			setPos(pose.x(), pose.y(), pose.z());
			thirdPerson = VehicleCamera.drawsPlayer();
		}
	}
}
