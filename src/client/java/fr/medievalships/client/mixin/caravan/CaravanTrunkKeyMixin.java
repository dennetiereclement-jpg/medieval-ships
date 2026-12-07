package fr.medievalships.client.mixin.caravan;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayerInteractionManager;

import fr.medievalships.caravan.CaravanEntity;

/**
 * 1.43.0: aboard a caravan the inventory key opens its trunk (the caravan is a {@code RideableInventory}, like a horse);
 * when the server has the trunk turned off (setting {@code caravanes.trunk}, synced), the key opens the player's own
 * inventory as usual.
 */
@Mixin(ClientPlayerInteractionManager.class)
abstract class CaravanTrunkKeyMixin {
	@Inject(method = "hasRidingInventory", at = @At("HEAD"), cancellable = true)
	private void medievalships$caravanTrunk(CallbackInfoReturnable<Boolean> cir) {
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc.player != null && mc.player.getVehicle() instanceof CaravanEntity c && !c.trunkEnabled()) {
			cir.setReturnValue(false);
		}
	}
}
