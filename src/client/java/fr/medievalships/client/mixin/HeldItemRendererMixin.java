package fr.medievalships.client.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.item.HeldItemRenderer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.Arm;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.RotationAxis;

import fr.medievalships.bataille.SiegeCarrying;
import fr.medievalships.client.render.SiegeAmmoRender;
import fr.medievalships.core.SiegeEngine;

/**
 * 1.41.0, first person: a player carrying a siege ammunition sees it in front of him, held by both his arms (a stone ball
 * low in the middle, a great bolt across), and nothing else in his hands; a player working an engine's winch sees his two
 * arms turning it.
 */
@Mixin(HeldItemRenderer.class)
abstract class HeldItemRendererMixin {
	@Shadow
	private void renderArmHoldingItem(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, float equipProgress, float swingProgress, Arm arm) {
		throw new AssertionError();
	}

	@Inject(method = "renderItem(FLnet/minecraft/client/util/math/MatrixStack;Lnet/minecraft/client/render/command/OrderedRenderCommandQueue;"
			+ "Lnet/minecraft/client/network/ClientPlayerEntity;I)V", at = @At("HEAD"), cancellable = true)
	private void medievalships$carriedAmmo(float tickProgress, MatrixStack matrices, OrderedRenderCommandQueue queue, ClientPlayerEntity player, int light,
			CallbackInfo ci) {
		SiegeEngine.Ammo ammo = SiegeCarrying.ammo(player);
		boolean operating = ammo == null && SiegeCarrying.operating(player, player.getEntityWorld().getTime());
		if (ammo == null && !operating) {
			return;
		}
		float swing = operating ? 0.5f + 0.5f * MathHelper.sin((player.age + tickProgress) * 0.45f) : 0f;
		for (Arm arm : Arm.values()) {
			matrices.push();
			float side = arm == Arm.RIGHT ? 1f : -1f;
			// the arms closer together, a little lower and turned inwards: holding something in front
			matrices.translate(-side * 0.18f, operating ? -0.05f * (arm == Arm.RIGHT ? swing : 1f - swing) : 0.02f, 0.05f);
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(side * 12f));
			renderArmHoldingItem(matrices, queue, light, 0f, 0f, arm);
			matrices.pop();
		}
		if (ammo != null) {
			matrices.push();
			boolean bolt = ammo == SiegeEngine.Ammo.FLECHE;
			matrices.translate(0f, bolt ? -0.42f : -0.5f, bolt ? -0.85f : -0.75f);
			if (bolt) {
				matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(8f));
			}
			if (SiegeAmmoRender.render(matrices, queue, ammo, light, bolt ? 1.4f : 0.5f)) {
				SiegeAmmoRender.drawnFirstPerson++;
			}
			matrices.pop();
		}
		ci.cancel();
	}
}
