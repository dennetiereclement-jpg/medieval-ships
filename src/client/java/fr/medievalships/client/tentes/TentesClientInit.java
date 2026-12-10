package fr.medievalships.client.tentes;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.world.WorldRenderEvents;
import net.fabricmc.fabric.api.resource.v1.ResourceLoader;

import net.minecraft.client.render.entity.EmptyEntityRenderer;
import net.minecraft.resource.ResourceType;
import net.minecraft.resource.SynchronousResourceReloader;

import fr.medievalships.MedievalShips;
import fr.medievalships.bataille.TentesInit;
import fr.medievalships.network.TentesConfigPayload;

/**
 * The client side of the functional war tents (1.41.0), its own entry point ({@code fabric.mod.json}): the faction textures
 * made at each resource reload ({@link FactionTextures}), the arsenal's real items ({@link ArsenalRenderer}) with the
 * server's item lists, the invisible bed entity. The beds' and anvils' clicks go through {@link TentesPicker} (mixin), the
 * lying pose through the tents' client mixin.
 */
public final class TentesClientInit implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		ResourceLoader.get(ResourceType.CLIENT_RESOURCES).registerReloader(MedievalShips.id("faction_textures"),
				fr.medievalships.client.render.LoadStats.timed("faction_textures", FactionTextures::reload)); // 1.49.0 (équipe O1)
		WorldRenderEvents.BEFORE_ENTITIES.register(ArsenalRenderer::render);
		ClientPlayNetworking.registerGlobalReceiver(TentesConfigPayload.ID, (payload, context) -> ArsenalRenderer.receive(payload.arsenal()));
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> ArsenalRenderer.clear());
		EntityRendererRegistry.register(TentesInit.BED, EmptyEntityRenderer::new);
	}
}
