package fr.medievalships.client.fluid;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.enums.CameraSubmersionType;
import net.minecraft.client.render.Camera;
import net.minecraft.client.render.RenderTickCounter;
import net.minecraft.client.render.fog.FogData;
import net.minecraft.client.render.fog.FogModifier;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LivingEntity;

import fr.medievalships.core.NecroFluidKind;

/**
 * The fog seen from inside a necromantic liquid (1.36.0): the liquid's colour, clear at the eye and closing in within a few
 * blocks (blood 2.5, corruption 4, essence 5; a spectator sees as far as half the view distance, as in lava), the sky
 * and the clouds hidden as well. It applies only while the camera is under the surface of one of the liquids
 * ({@link NecroFluidsClient#cameraKind}); the game asks it once per frame, after lava, powder snow, blindness and darkness.
 */
final class NecroFogModifier extends FogModifier {
	@Override
	public boolean shouldApply(@Nullable CameraSubmersionType submersionType, Entity cameraEntity) {
		return NecroFluidsClient.cameraKind() != null;
	}

	@Override
	public void applyStartEndModifier(FogData data, Camera camera, ClientWorld world, float viewDistance, RenderTickCounter tickCounter) {
		NecroFluidKind kind = NecroFluidsClient.cameraKind();
		float end = kind == null ? 8.0f : kind.fogEnd();
		Entity entity = camera.getFocusedEntity();
		if (entity != null && entity.isSpectator()) {
			data.environmentalStart = -8.0f;
			data.environmentalEnd = Math.max(end, viewDistance * 0.5f);
		} else {
			data.environmentalStart = 0.0f;
			data.environmentalEnd = end;
		}
		data.skyEnd = data.environmentalEnd;
		data.cloudEnd = data.environmentalEnd;
	}

	@Override
	public int getFogColor(ClientWorld world, Camera camera, int viewDistance, float skyDarkness) {
		NecroFluidKind kind = NecroFluidsClient.cameraKind();
		return 0xFF000000 | (kind == null ? 0x200010 : kind.fogColor());
	}

	@Override
	public boolean isColorSource() {
		return true;
	}

	@Override
	public boolean isDarknessModifier() {
		return false;
	}

	@Override
	public float applyDarknessModifier(LivingEntity cameraEntity, float darkness, float tickProgress) {
		return darkness;
	}
}
