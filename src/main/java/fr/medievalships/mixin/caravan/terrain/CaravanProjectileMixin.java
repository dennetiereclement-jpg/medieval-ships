package fr.medievalships.mixin.caravan.terrain;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.entity.projectile.PersistentProjectileEntity;
import net.minecraft.entity.projectile.ProjectileEntity;
import net.minecraft.entity.projectile.thrown.ThrownEntity;

import fr.medievalships.caravan.CaravanProjectiles;

/**
 * 1.46.0: arrows, bolts and tridents ({@link PersistentProjectileEntity}), snowballs and eggs ({@link ThrownEntity}) hit
 * a caravan's body and horse instead of flying through ({@link CaravanProjectiles}, server only).
 */
@Mixin({PersistentProjectileEntity.class, ThrownEntity.class})
public abstract class CaravanProjectileMixin {
	@Inject(method = "tick", at = @At("HEAD"), cancellable = true)
	private void medievalships$hitCaravan(CallbackInfo ci) {
		if (CaravanProjectiles.intercept((ProjectileEntity) (Object) this)) {
			ci.cancel();
		}
	}
}
