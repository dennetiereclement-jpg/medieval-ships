package fr.medievalships.client.mixin.caravan;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

import net.minecraft.client.render.entity.state.BipedEntityRenderState;

import fr.medievalships.client.caravan.CaravanDriverState;
import fr.medievalships.core.caravan.CaravanDriverGesture;

/** 1.42.0: a biped's render state knows whether he drives a caravan, and his gesture (see {@link CaravanDriverPoseMixin}). */
@Mixin(BipedEntityRenderState.class)
abstract class CaravanBipedRenderStateMixin implements CaravanDriverState {
	@Unique
	private boolean medievalships$reins;
	@Unique
	private CaravanDriverGesture.Pose medievalships$gesture = CaravanDriverGesture.Pose.REST;

	@Override
	public boolean medievalships$holdsReins() {
		return medievalships$reins;
	}

	@Override
	public void medievalships$setHoldsReins(boolean reins) {
		medievalships$reins = reins;
	}

	@Override
	public CaravanDriverGesture.Pose medievalships$gesture() {
		return medievalships$gesture;
	}

	@Override
	public void medievalships$setGesture(CaravanDriverGesture.Pose gesture) {
		medievalships$gesture = gesture == null ? CaravanDriverGesture.Pose.REST : gesture;
	}
}
