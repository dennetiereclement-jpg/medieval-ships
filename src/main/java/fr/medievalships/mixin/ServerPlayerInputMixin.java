package fr.medievalships.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.Unique;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.PlayerInput;

import fr.medievalships.caravan.CaravanInputLatch;

/**
 * 1.42.0: latches each press of Forward and Back as the player's inputs arrive, for the caravans' steps (a press goes up or
 * down a step): a tap pressed and released between two ticks of the server would otherwise be missed. 1.44.0: and each press
 * of Sprint (a touch of the spurs at the gallop).
 */
@Mixin(ServerPlayerEntity.class)
abstract class ServerPlayerInputMixin implements CaravanInputLatch {
	@Shadow
	private PlayerInput playerInput;
	@Unique
	private boolean medievalships$forwardPress, medievalships$backPress;
	/** 1.44.0: Sprint (the caravans' spurs). */
	@Unique
	private boolean medievalships$sprintPress;

	@Inject(method = "setPlayerInput", at = @At("HEAD"))
	private void medievalships$latch(PlayerInput input, CallbackInfo ci) {
		PlayerInput old = playerInput;
		if (input != null) {
			medievalships$forwardPress |= input.forward() && (old == null || !old.forward());
			medievalships$backPress |= input.backward() && (old == null || !old.backward());
			medievalships$sprintPress |= input.sprint() && (old == null || !old.sprint());
		}
	}

	@Override
	public boolean medievalships$takeForwardPress() {
		boolean p = medievalships$forwardPress;
		medievalships$forwardPress = false;
		return p;
	}

	@Override
	public boolean medievalships$takeBackPress() {
		boolean p = medievalships$backPress;
		medievalships$backPress = false;
		return p;
	}

	@Override
	public boolean medievalships$takeSprintPress() {
		boolean p = medievalships$sprintPress;
		medievalships$sprintPress = false;
		return p;
	}
}
