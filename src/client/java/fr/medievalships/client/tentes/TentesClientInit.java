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
		// 1.49.0 (équipe O1) : les textures composées pendant la préparation du rechargement (hors du fil principal), seulement
		// enregistrées à son application ; chronométré (LoadStats)
		ResourceLoader.get(ResourceType.CLIENT_RESOURCES).registerReloader(MedievalShips.id("faction_textures"),
				new net.minecraft.resource.SinglePreparationResourceReloader<FactionTextures.Made>() {
					@Override
					protected FactionTextures.Made prepare(net.minecraft.resource.ResourceManager manager, net.minecraft.util.profiler.Profiler profiler) {
						if (fr.medievalships.client.render.LoadStats.legacy) {
							return null; // the in-game measure's comparison: all in the apply stage, as in 1.48.1
						}
						long t0 = System.nanoTime();
						FactionTextures.Made made = FactionTextures.prepare(manager);
						fr.medievalships.client.render.LoadStats.prepare("faction_textures", System.nanoTime() - t0);
						return made;
					}

					@Override
					protected void apply(FactionTextures.Made made, net.minecraft.resource.ResourceManager manager, net.minecraft.util.profiler.Profiler profiler) {
						long t0 = System.nanoTime();
						if (made == null) {
							FactionTextures.reload(manager);
						} else {
							FactionTextures.apply(made);
						}
						fr.medievalships.client.render.LoadStats.apply("faction_textures", System.nanoTime() - t0);
					}
				});
		WorldRenderEvents.BEFORE_ENTITIES.register(ArsenalRenderer::render);
		ClientPlayNetworking.registerGlobalReceiver(TentesConfigPayload.ID, (payload, context) -> ArsenalRenderer.receive(payload.arsenal()));
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> ArsenalRenderer.clear());
		EntityRendererRegistry.register(TentesInit.BED, EmptyEntityRenderer::new);
	}
}
