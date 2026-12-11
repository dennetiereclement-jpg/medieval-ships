package fr.medievalships.client.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.util.Hand;

import fr.medievalships.client.ShipPicker;
import fr.medievalships.core.ShipGeometry;
import fr.medievalships.network.ShipInteractPayload;

/**
 * Right / left clicks on a ship part go to the server through {@link ShipInteractPayload}
 * (the vanilla packets are validated against the small entity box).
 */
@Mixin(MinecraftClient.class)
abstract class MinecraftClientMixin {
	@Shadow
	public ClientPlayerEntity player;
	@Shadow
	private int itemUseCooldown;

	@Inject(method = "doItemUse", at = @At("HEAD"), cancellable = true)
	private void medievalships$useShip(CallbackInfo ci) {
		if (player != null && fr.medievalships.client.SiegeClient.use((MinecraftClient) (Object) this)) {
			// 1.41.0: a siege engine or stock clicked, or the arms full of an ammunition: the siege's, nothing else used
			itemUseCooldown = 4;
			player.swingHand(Hand.MAIN_HAND);
			ci.cancel();
			return;
		}
		if (player != null && fr.medievalships.client.SeatPicker.use(player)) {
			// a seat of a prop (a tavern stool, a bench, 1.19.0): sit down
			itemUseCooldown = 4;
			player.swingHand(Hand.MAIN_HAND);
			ci.cancel();
			return;
		}
		if (player != null && fr.medievalships.client.caravan.CampPicker.use((MinecraftClient) (Object) this, player)) {
			// 1.49.2 (équipe B): a piece of a caravan's camp (the cot, a stool, a barrel, the pot): its use
			itemUseCooldown = 4;
			player.swingHand(Hand.MAIN_HAND);
			ci.cancel();
			return;
		}
		ShipPicker.Target t = ShipPicker.current();
		if (t == null || player == null || t.pick().kind() == ShipGeometry.PickKind.DECK) {
			return; // on the deck vanilla behaviour applies (eating, drinking...), never reaching the water below
		}
		send(t, ShipInteractPayload.USE);
		itemUseCooldown = 4;
		player.swingHand(Hand.MAIN_HAND);
		ci.cancel();
	}

	@Inject(method = "doAttack", at = @At("HEAD"), cancellable = true)
	private void medievalships$attackShip(CallbackInfoReturnable<Boolean> cir) {
		if (fr.medievalships.client.SiegeClient.attack((MinecraftClient) (Object) this)) {
			// 1.41.0: the arms full of a siege ammunition: no attack (Better Combat's included, refused by the server too)
			cir.setReturnValue(false);
			return;
		}
		ShipPicker.Target t = ShipPicker.current();
		if (t == null || player == null) {
			return;
		}
		send(t, ShipInteractPayload.ATTACK);
		player.swingHand(Hand.MAIN_HAND);
		cir.setReturnValue(false);
	}

	private static void send(ShipPicker.Target t, int action) {
		ShipGeometry.Pick p = t.pick();
		ClientPlayNetworking.send(new ShipInteractPayload(t.ship().getId(), action, p.kind().ordinal(), p.seat(),
				(float) p.lx(), (float) p.ly(), (float) p.lz()));
	}
}
