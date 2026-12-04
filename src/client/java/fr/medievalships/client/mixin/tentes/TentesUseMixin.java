package fr.medievalships.client.mixin.tentes;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.util.Hand;

import fr.medievalships.client.tentes.TentesPicker;

/**
 * A right click on a war tent's bed or anvil (1.41.0) goes to the server ({@link TentesPicker}); the props' seats keep their
 * own picker (they are nearer, or the click is theirs).
 */
@Mixin(MinecraftClient.class)
abstract class TentesUseMixin {
	@Shadow
	public ClientPlayerEntity player;
	@Shadow
	private int itemUseCooldown;

	@Inject(method = "doItemUse", at = @At("HEAD"), cancellable = true)
	private void medievalships$useTentPart(CallbackInfo ci) {
		if (player != null && TentesPicker.use((MinecraftClient) (Object) this, player)) {
			itemUseCooldown = 4;
			player.swingHand(Hand.MAIN_HAND);
			ci.cancel();
		}
	}
}
