package fr.medievalships.client.caravan;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.fabricmc.fabric.api.resource.v1.ResourceLoader;

import net.minecraft.resource.ResourceType;
import net.minecraft.resource.SynchronousResourceReloader;

import fr.medievalships.MedievalShips;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.Caravans;
import fr.medievalships.client.render.CaravanAnim;
import fr.medievalships.client.render.CaravanAttachments;
import fr.medievalships.client.render.CaravanModels;
import fr.medievalships.client.render.CaravanRenderer;
import fr.medievalships.core.caravan.CaravanType;

/**
 * The client side of the travelling caravans (1.42.0), its own entry point ({@code fabric.mod.json}): the renderer of the ten
 * caravans (body, horse, armour, reins, attachments, the driver's words), their models read at each resource reload
 * ({@link CaravanModels}, the attachments resolved again), each caravan's client tick (its themed particles
 * {@link CaravanEffects}, its sounds and dust {@link CaravanAnim}), the steps' horseshoes on the driver's HUD
 * ({@link CaravanGearHud}). The driver's pose holding the reins comes from the caravans' client mixins.
 */
public final class CaravansClientInit implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		for (CaravanType t : CaravanType.ALL) {
			EntityRendererRegistry.register(Caravans.entityType(t), CaravanRenderer::new);
		}
		// 1.49.0 (équipe O1) : chronométré (LoadStats)
		ResourceLoader.get(ResourceType.CLIENT_RESOURCES).registerReloader(MedievalShips.id("caravan_models"), fr.medievalships.client.render.LoadStats.timed("caravans", manager -> {
			CaravanModels.reload(manager);
			CaravanAttachments.clear();
			fr.medievalships.client.render.CaravanLifeView.clear(); // 1.46.0 (team C): the lanterns' shades and turns, the roofs' snow
			fr.medievalships.client.render.CaravanDyeTextures.reload(manager); // 1.47.0 (team C): the dyed canvases made again
			fr.medievalships.client.render.CaravanFineryView.reload(manager); // 1.47.0 (team C): the horse's finery
			fr.medievalships.client.render.CaravanPatinaView.clear(); // 1.49.0 (équipe A): les masques de la patine
		}));
		CaravanEntity.clientTicker = c -> {
			CaravanEffects.tick(c);
			CaravanAnim.tick(c);
		};
		ClientTickEvents.END_CLIENT_TICK.register(client -> CaravanSoundsOnce.tick());
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> {
			CaravanSoundsOnce.clear();
			CaravanAttachments.clear();
		});
		// 1.44.0: solid caravans: this client's player carried on a roof, shoved out of the way of a moving team
		ClientTickEvents.END_WORLD_TICK.register(CaravanSolidClient::endWorldTick);
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> CaravanSolidClient.clear());
		HudElementRegistry.attachElementAfter(VanillaHudElements.HOTBAR, MedievalShips.id("caravan_gears"), CaravanGearHud::render);
		CaravanAmbianceClient.init(); // 1.44.0: the whistle's key, the rain on the canvas, the driver's tunes and words
		CaravanBondClient.init(); // 1.46.0: the key "Flatter le cheval", the companion horse's meals, strokes and frights (team A)
		CaravanTerrainClient.init(); // 1.46.0: slopes (brake, pull), fords, ruts
		fr.medievalships.client.render.CaravanRenderStats.install(); // 1.45.0: the cost of the caravans per frame (the in-game measure)
		CaravanLifeClient.init(); // 1.46.0 (team C): the lanterns heard at dusk and dawn, the arms' gestures
		// 1.47 A: the horse knows the way: the driver's compass strip (the destination's direction and distance)
		HudElementRegistry.attachElementAfter(VanillaHudElements.HOTBAR, MedievalShips.id("caravan_route"), CaravanRouteHud::render);
		ClientTickEvents.END_CLIENT_TICK.register(CaravanRouteHud::tick);
		fr.medievalships.client.render.CaravanPatinaEffects.init(); // 1.49.0 (équipe A): poussière, éclaboussures, buée, neige au galop
	}
}
