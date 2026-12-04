package fr.medievalships.mixin.tentes;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.entity.EntityPose;
import net.minecraft.entity.player.PlayerEntity;

import fr.medievalships.bataille.TentBedEntity;

/**
 * A player lying in a war tent's bed (1.41.0, riding a {@link TentBedEntity}) keeps the sleeping pose: lying body (drawn
 * along the bed by the client), eyes just above the pillow. Not vanilla's sleep: no spawn point, no night skipped, no
 * waking at dawn. Any other player's pose is vanilla's.
 */
@Mixin(PlayerEntity.class)
abstract class TentesPlayerPoseMixin {
	@Inject(method = "updatePose", at = @At("HEAD"), cancellable = true)
	private void medievalships$lieInTentBed(CallbackInfo ci) {
		PlayerEntity self = (PlayerEntity) (Object) this;
		if (self.getVehicle() instanceof TentBedEntity) {
			self.setPose(EntityPose.SLEEPING);
			ci.cancel();
		}
	}
}
