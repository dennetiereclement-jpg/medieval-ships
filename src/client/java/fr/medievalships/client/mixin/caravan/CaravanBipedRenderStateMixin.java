package fr.medievalships.client.mixin.caravan;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

import net.minecraft.client.render.entity.state.BipedEntityRenderState;

import fr.medievalships.client.caravan.CaravanDriverState;

/** 1.42.0: a biped's render state knows whether he drives a caravan (see {@link CaravanDriverPoseMixin}). */
@Mixin(BipedEntityRenderState.class)
abstract class CaravanBipedRenderStateMixin implements CaravanDriverState {
	@Unique
	private boolean medievalships$reins;

	@Override
	public boolean medievalships$holdsReins() {
		return medievalships$reins;
	}

	@Override
	public void medievalships$setHoldsReins(boolean reins) {
		medievalships$reins = reins;
	}
}
