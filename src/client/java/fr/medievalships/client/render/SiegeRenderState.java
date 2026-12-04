package fr.medievalships.client.render;

/**
 * 1.41.0: what a biped's render state carries of the siege (added to {@code BipedEntityRenderState} by a mixin): the
 * ammunition the player carries in his arms ({@link fr.medievalships.core.SiegeEngine.Ammo#code}, 0: none) and whether he
 * works an engine's winch (the reload's arm animation), with the age the arms swing at.
 */
public interface SiegeRenderState {
	int medievalships$ammo();

	void medievalships$setAmmo(int ammo);

	boolean medievalships$operating();

	void medievalships$setOperating(boolean operating);
}
