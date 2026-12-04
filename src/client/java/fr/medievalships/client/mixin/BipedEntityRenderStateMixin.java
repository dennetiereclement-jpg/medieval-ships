package fr.medievalships.client.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Unique;

import net.minecraft.client.render.entity.state.BipedEntityRenderState;

import fr.medievalships.client.render.SiegeRenderState;

/** 1.41.0: the siege's part of a biped's render state (the ammunition carried, the winch). */
@Mixin(BipedEntityRenderState.class)
abstract class BipedEntityRenderStateMixin implements SiegeRenderState {
	@Unique
	private int medievalships$ammo;
	@Unique
	private boolean medievalships$operating;

	@Override
	public int medievalships$ammo() {
		return medievalships$ammo;
	}

	@Override
	public void medievalships$setAmmo(int ammo) {
		medievalships$ammo = ammo;
	}

	@Override
	public boolean medievalships$operating() {
		return medievalships$operating;
	}

	@Override
	public void medievalships$setOperating(boolean operating) {
		medievalships$operating = operating;
	}
}
