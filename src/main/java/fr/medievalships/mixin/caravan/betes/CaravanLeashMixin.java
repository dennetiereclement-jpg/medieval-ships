package fr.medievalships.mixin.caravan.betes;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.entity.Entity;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.entity.mob.PathAwareEntity;

import fr.medievalships.caravan.CaravanCargo;
import fr.medievalships.caravan.CaravanEntity;

/**
 * 1.47.0 (team B): a beast tied behind a caravan does not walk to its holder's middle (the vanilla walk of a short leash,
 * which would take it to the caravan's flank): {@link CaravanCargo} leads it to its place behind the rear instead. The
 * vanilla rest (the elastic pull of a long leash, the snapping) is untouched. Optional: without it, the vanilla walk stays.
 */
@Mixin({PathAwareEntity.class, MobEntity.class})
public abstract class CaravanLeashMixin {
	@Inject(method = "onShortLeashTick(Lnet/minecraft/entity/Entity;)V", at = @At("HEAD"), cancellable = true, require = 0)
	private void medievalships$walkBehindCaravan(Entity holder, CallbackInfo ci) {
		if (holder instanceof CaravanEntity) {
			CaravanCargo.leashWalksReplaced++;
			ci.cancel();
		}
	}
}
