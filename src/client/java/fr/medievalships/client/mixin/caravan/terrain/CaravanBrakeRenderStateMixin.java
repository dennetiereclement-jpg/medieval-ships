package fr.medievalships.client.mixin.caravan.terrain;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

import net.minecraft.client.render.entity.state.BipedEntityRenderState;

import fr.medievalships.client.caravan.CaravanBrakeState;

/** 1.46.0: a biped's render state knows how hard he pulls a caravan's brake (see {@link CaravanBrakePoseMixin}). */
@Mixin(BipedEntityRenderState.class)
abstract class CaravanBrakeRenderStateMixin implements CaravanBrakeState {
	@Unique
	private float medievalships$brake;

	@Override
	public float medievalships$brake() {
		return medievalships$brake;
	}

	@Override
	public void medievalships$setBrake(float brake) {
		medievalships$brake = brake;
	}
}
