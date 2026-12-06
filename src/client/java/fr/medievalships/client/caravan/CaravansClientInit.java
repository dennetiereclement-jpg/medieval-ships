package fr.medievalships.client.caravan;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.resource.v1.ResourceLoader;

import net.minecraft.resource.ResourceType;
import net.minecraft.resource.SynchronousResourceReloader;

import fr.medievalships.MedievalShips;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.Caravans;
import fr.medievalships.client.render.CaravanModels;
import fr.medievalships.client.render.CaravanRenderer;
import fr.medievalships.core.caravan.CaravanType;

/**
 * The client side of the travelling caravans (1.42.0), its own entry point ({@code fabric.mod.json}): the renderer of the ten
 * caravans (body, horse, armour, reins), their models read at each resource reload ({@link CaravanModels}), the themed
 * particles ({@link CaravanEffects}). The driver's pose holding the reins comes from the caravans' client mixins.
 */
public final class CaravansClientInit implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		for (CaravanType t : CaravanType.ALL) {
			EntityRendererRegistry.register(Caravans.entityType(t), CaravanRenderer::new);
		}
		ResourceLoader.get(ResourceType.CLIENT_RESOURCES).registerReloader(MedievalShips.id("caravan_models"),
				(SynchronousResourceReloader) CaravanModels::reload);
		CaravanEntity.clientTicker = CaravanEffects::tick;
	}
}
