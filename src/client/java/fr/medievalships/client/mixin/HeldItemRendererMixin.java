package fr.medievalships.client.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

import net.minecraft.client.network.AbstractClientPlayerEntity;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.item.HeldItemRenderer;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.item.ItemStack;
import net.minecraft.util.Arm;
import net.minecraft.util.Hand;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.RotationAxis;

import fr.medievalships.bataille.SiegeCarrying;
import fr.medievalships.client.render.SiegeAmmoRender;
import fr.medievalships.core.SiegeEngine;

/**
 * 1.41.0, first person: a player carrying a siege ammunition sees it in front of him, held by both his arms (a stone ball
 * low in the middle, a great bolt across), and nothing else in his hands; a player working an engine's winch sees his two
 * arms turning it. Drawn where vanilla draws the main hand (its empty arm), the off hand drawing nothing meanwhile.
 */
@Mixin(HeldItemRenderer.class)
abstract class HeldItemRendererMixin {
	@Shadow
	private void renderArmHoldingItem(MatrixStack matrices, OrderedRenderCommandQueue queue, int light, float equipProgress, float swingProgress, Arm arm) {
		throw new AssertionError();
	}

	@Inject(method = "renderFirstPersonItem", at = @At("HEAD"), cancellable = true)
	private void medievalships$carriedAmmo(AbstractClientPlayerEntity player, float tickProgress, float pitch, Hand hand, float swingProgress, ItemStack item,
			float equipProgress, MatrixStack matrices, OrderedRenderCommandQueue queue, int light, CallbackInfo ci) {
		SiegeEngine.Ammo ammo = SiegeCarrying.ammo(player);
		boolean operating = ammo == null && SiegeCarrying.operating(player, player.getEntityWorld().getTime());
		if (ammo == null && !operating) {
			return;
		}
		ci.cancel();
		if (hand != Hand.MAIN_HAND) {
			return; // both arms are drawn with the main hand
		}
		float swing = operating ? 0.5f + 0.5f * MathHelper.sin((player.age + tickProgress) * 0.45f) : 0f;
		for (Arm arm : Arm.values()) {
			matrices.push();
			float side = arm == Arm.RIGHT ? 1f : -1f;
			// the arms closer together, turned inwards: holding something in front (turning a winch: one after the other)
			matrices.translate(-side * 0.12f, operating ? -0.08f * (arm == Arm.RIGHT ? swing : 1f - swing) : 0f, 0f);
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(side * 8f));
			renderArmHoldingItem(matrices, queue, light, 0f, 0f, arm);
			matrices.pop();
		}
		if (ammo != null) {
			matrices.push();
			boolean bolt = ammo == SiegeEngine.Ammo.FLECHE;
			matrices.translate(0f, bolt ? -0.3f : -0.28f, bolt ? -0.9f : -0.75f);
			if (bolt) {
				matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(8f));
			}
			if (SiegeAmmoRender.render(matrices, queue, ammo, light, bolt ? 1.3f : 0.42f)) {
				SiegeAmmoRender.drawnFirstPerson++;
			}
			matrices.pop();
		}
	}
}
