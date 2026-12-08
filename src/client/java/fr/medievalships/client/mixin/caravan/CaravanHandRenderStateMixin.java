package fr.medievalships.client.mixin.caravan;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

import net.minecraft.client.render.entity.state.BipedEntityRenderState;

import fr.medievalships.client.caravan.CaravanHandState;
import fr.medievalships.core.caravan.CaravanHandGesture;

/** 1.46.0: a biped's render state keeps his right arm's gesture (see {@link CaravanHandPoseMixin}, {@link CaravanHandArmsMixin}). */
@Mixin(BipedEntityRenderState.class)
abstract class CaravanHandRenderStateMixin implements CaravanHandState {
	@Unique
	private CaravanHandGesture.Arm medievalships$hand = CaravanHandGesture.Arm.NONE;

	@Override
	public CaravanHandGesture.Arm medievalships$hand() {
		return medievalships$hand;
	}

	@Override
	public void medievalships$setHand(CaravanHandGesture.Arm arm) {
		medievalships$hand = arm == null ? CaravanHandGesture.Arm.NONE : arm;
	}
}
