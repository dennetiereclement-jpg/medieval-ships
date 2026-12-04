package fr.medievalships.client.mixin.tentes;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.item.ItemModelManager;
import net.minecraft.client.render.entity.BipedEntityRenderer;
import net.minecraft.client.render.entity.state.BipedEntityRenderState;
import net.minecraft.entity.EntityPose;
import net.minecraft.entity.LivingEntity;
import net.minecraft.util.math.Direction;

import fr.medievalships.bataille.TentBedEntity;

/**
 * A player lying in a war tent's bed (1.41.0) is drawn lying along the bed, legs straight (not the riding pose), his head at
 * the bed's head end: the sleeping pose with the bed's direction (vanilla takes it from a bed block, which there is not).
 */
@Mixin(BipedEntityRenderer.class)
abstract class TentesBipedPoseMixin {
	@Inject(method = "updateBipedRenderState", at = @At("TAIL"))
	private static void medievalships$lieInTentBed(LivingEntity entity, BipedEntityRenderState state, float tickProgress, ItemModelManager itemModelResolver,
			CallbackInfo ci) {
		if (entity.getVehicle() instanceof TentBedEntity bed) {
			state.hasVehicle = false;
			state.pose = EntityPose.SLEEPING;
			state.sleepingDirection = Direction.fromHorizontalDegrees(bed.bedYaw());
		}
	}
}
