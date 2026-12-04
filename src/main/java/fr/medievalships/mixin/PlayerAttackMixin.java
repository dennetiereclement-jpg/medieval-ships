package fr.medievalships.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.entity.Entity;
import net.minecraft.entity.player.PlayerEntity;

import fr.medievalships.bataille.Siege;

/**
 * 1.41.0: a player carrying a siege ammunition in his arms attacks nothing. Fabric's attack callbacks already refuse the
 * vanilla attacks; this covers the mods that call {@code PlayerEntity#attack} themselves (Better Combat's swings), on the
 * server that decides and on the client that predicts.
 */
@Mixin(PlayerEntity.class)
abstract class PlayerAttackMixin {
	@Inject(method = "attack", at = @At("HEAD"), cancellable = true)
	private void medievalships$armsFull(Entity target, CallbackInfo ci) {
		if (Siege.blocksAttack((PlayerEntity) (Object) this)) {
			ci.cancel();
		}
	}
}
