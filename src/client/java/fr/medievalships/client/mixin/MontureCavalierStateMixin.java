package fr.medievalships.client.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

import net.minecraft.client.render.entity.state.LivingEntityRenderState;

import fr.medievalships.client.render.CavalierRenderState;

/** 1.54.19 (R25) : la part de la monture dans l'état de dessin d'un être vivant (le cavalier suit sa monture). */
@Mixin(LivingEntityRenderState.class)
abstract class MontureCavalierStateMixin implements CavalierRenderState {
	@Unique
	private float[] medievalships$cavalier;

	@Override
	public float[] medievalships$cavalier() {
		return medievalships$cavalier;
	}

	@Override
	public void medievalships$setCavalier(float[] correction) {
		medievalships$cavalier = correction;
	}
}
