package fr.medievalships.client.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.render.entity.LivingEntityRenderer;
import net.minecraft.client.render.entity.state.LivingEntityRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.LivingEntity;

import fr.medievalships.client.render.MontureCavalier;

/**
 * 1.54.19 (R25) : le passager d'une monture dessiné assis sur le siège tel qu'il est dessiné ({@link MontureCavalier}) :
 * la correction lue à la fin de l'état de dessin, faite au début de ses transformations (avant qu'il soit tourné de son cap).
 */
@Mixin(LivingEntityRenderer.class)
abstract class MontureCavalierRendererMixin {
	@Inject(method = "updateRenderState(Lnet/minecraft/entity/LivingEntity;Lnet/minecraft/client/render/entity/state/LivingEntityRenderState;F)V",
			at = @At("TAIL"))
	private void medievalships$cavalier(LivingEntity entity, LivingEntityRenderState state, float tickProgress, CallbackInfo ci) {
		MontureCavalier.update(entity, state, tickProgress);
	}

	@Inject(method = "setupTransforms(Lnet/minecraft/client/render/entity/state/LivingEntityRenderState;Lnet/minecraft/client/util/math/MatrixStack;FF)V",
			at = @At("HEAD"))
	private void medievalships$surLeSiege(LivingEntityRenderState state, MatrixStack matrices, float bodyYaw, float baseHeight, CallbackInfo ci) {
		MontureCavalier.apply(state, matrices);
	}
}
