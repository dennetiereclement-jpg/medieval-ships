package fr.medievalships.client.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.item.ItemModelManager;
import net.minecraft.client.render.entity.BipedEntityRenderer;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.player.PlayerEntity;

import fr.medievalships.bataille.SiegeCarrying;
import fr.medievalships.client.render.SiegeRenderState;
import fr.medievalships.entity.ShipEntity;

/**
 * A player holding the helm of a vessel stands at the wheel instead of sitting. 1.41.0: a player carrying a siege
 * ammunition holds it in both arms (the ammunition drawn by {@code CarriedAmmoFeature}, the arms posed by
 * {@code BipedEntityModelMixin}, nothing else in his hands), a player working an engine's winch turns it.
 */
@Mixin(BipedEntityRenderer.class)
abstract class BipedEntityRendererMixin {
	@Inject(method = "updateBipedRenderState", at = @At("TAIL"))
	private static void medievalships$standAtTheHelm(LivingEntity entity, BipedEntityRenderState state, float tickProgress,
			ItemModelManager itemModelResolver, CallbackInfo ci) {
		if (entity.getVehicle() instanceof ShipEntity ship && ship.standsAtHelm(entity)) {
			state.hasVehicle = false;
		}
		SiegeRenderState siege = (SiegeRenderState) state;
		if (entity instanceof PlayerEntity player) {
			var ammo = SiegeCarrying.ammo(player);
			siege.medievalships$setAmmo(ammo == null ? 0 : ammo.code());
			siege.medievalships$setOperating(SiegeCarrying.operating(player, player.getEntityWorld().getTime()));
			if (ammo != null) {
				state.rightHandItemState.clear();
				state.leftHandItemState.clear();
			}
		} else {
			siege.medievalships$setAmmo(0);
			siege.medievalships$setOperating(false);
		}
	}
}
