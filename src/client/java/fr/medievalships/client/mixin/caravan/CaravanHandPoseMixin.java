package fr.medievalships.client.mixin.caravan;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.item.ItemModelManager;
import net.minecraft.client.render.entity.BipedEntityRenderer;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.entity.LivingEntity;

import fr.medievalships.client.caravan.CaravanHandState;
import fr.medievalships.client.caravan.CaravanLifeClient;

/**
 * 1.46.0: a biped's right arm gesture in his render state ({@link CaravanLifeClient#hand}): the player who whistles for his
 * caravan brings his hand to his mouth; its driver does it discreetly when he whistles a tune, and raises his arm to light
 * the lanterns. Seen by everybody (the whistle and the lanterns are synced), in the third person.
 */
@Mixin(BipedEntityRenderer.class)
abstract class CaravanHandPoseMixin {
	@Inject(method = "updateBipedRenderState", at = @At("TAIL"))
	private static void medievalships$caravanHand(LivingEntity entity, BipedEntityRenderState state, float tickProgress, ItemModelManager itemModelResolver,
			CallbackInfo ci) {
		((CaravanHandState) state).medievalships$setHand(CaravanLifeClient.hand(entity, tickProgress));
	}
}
