package fr.medievalships.client;

import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.EntityRendererRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.fabricmc.fabric.api.client.rendering.v1.world.WorldRenderEvents;
import net.fabricmc.fabric.api.resource.v1.ResourceLoader;

import net.minecraft.resource.ResourceType;
import net.minecraft.resource.SynchronousResourceReloader;

import fr.medievalships.MedievalShips;
import fr.medievalships.client.render.ShipModels;
import fr.medievalships.client.render.ShipRenderer;
import fr.medievalships.data.SyncedConfig;
import fr.medievalships.entity.ShipTracker;
import fr.medievalships.network.ServerConfigPayload;

public final class MedievalShipsClient implements ClientModInitializer {
	@Override
	public void onInitializeClient() {
		for (ShipModels.Visual visual : ShipModels.ALL) {
			EntityRendererRegistry.register(MedievalShips.entityType(visual.type()), ctx -> new ShipRenderer(ctx, visual));
		}
		// 1.49.0 (équipe O1) : chaque rechargement du mod est chronométré (LoadStats, mesure du chargement en jeu)
		ResourceLoader.get(ResourceType.CLIENT_RESOURCES).registerReloader(MedievalShips.id("galley_model"),
				fr.medievalships.client.render.LoadStats.timed("ships", ShipModels::reload));
		// the tents: drawn from their anchor block, their collision boxes known while their chunks are loaded
		net.minecraft.client.render.block.entity.BlockEntityRendererFactories.register(fr.medievalships.tent.Tents.BLOCK_ENTITY,
				ctx -> new fr.medievalships.client.render.TentBlockEntityRenderer());
		// the cannon has its own block entity type (its persisted state) but is drawn exactly like the tents
		net.minecraft.client.render.block.entity.BlockEntityRendererFactories
				.<fr.medievalships.tent.TentBlockEntity, fr.medievalships.client.render.TentBlockEntityRenderer.State>register(
						fr.medievalships.tent.Tents.CANNON_BLOCK_ENTITY, ctx -> new fr.medievalships.client.render.TentBlockEntityRenderer());
		ResourceLoader.get(ResourceType.CLIENT_RESOURCES).registerReloader(MedievalShips.id("tent_models"),
				fr.medievalships.client.render.LoadStats.timed("props", fr.medievalships.client.render.TentModels::reload)); // 1.49.0 (équipe O1)
		// the doors (1.31.0): drawn from their controller block, their models reloaded with the resource packs
		net.minecraft.client.render.block.entity.BlockEntityRendererFactories.register(fr.medievalships.door.Doors.BLOCK_ENTITY,
				ctx -> new fr.medievalships.client.render.DoorRenderer());
		ResourceLoader.get(ResourceType.CLIENT_RESOURCES).registerReloader(MedievalShips.id("door_models"),
				fr.medievalships.client.render.LoadStats.timed("doors", fr.medievalships.client.render.DoorModels::reload)); // 1.49.0 (équipe O1)
		// 1.49.0 (équipe O1) : les modèles des navires, accessoires, portes et caravanes lus d'avance hors du fil principal,
		// pendant l'étape de préparation du rechargement, puis pris par leurs rechargements (appliqués avant son nettoyage)
		ResourceLoader.get(ResourceType.CLIENT_RESOURCES).registerReloader(fr.medievalships.client.render.ModelPreload.ID,
				new fr.medievalships.client.render.ModelPreload());
		for (String consumer : java.util.List.of("galley_model", "tent_models", "door_models", "caravan_models")) {
			ResourceLoader.get(ResourceType.CLIENT_RESOURCES).addReloaderOrdering(MedievalShips.id(consumer), fr.medievalships.client.render.ModelPreload.ID);
		}
		// the clock the doors are drawn with (1.33.0): the server's time followed smoothly (its time packets never make a
		// door jump)
		ClientTickEvents.END_CLIENT_TICK.register(fr.medievalships.client.render.DoorClientClock::tick);
		// the divine forge (1.34.0): its animated renderer (its two models are the props' own, TentModels) and its effects
		// near the player
		net.minecraft.client.render.block.entity.BlockEntityRendererFactories.register(fr.medievalships.forge.DivineForge.BLOCK_ENTITY,
				ctx -> new fr.medievalships.client.render.DivineForgeRenderer());
		DivineForgeEffects.install();
		// the necromantic decorations (1.36.0): their animated renderer (their models are the props', TentModels, one per
		// decoration shared by its four variants) and their discreet effects near the player; 1.37.0: the jungle decorations
		// share the block entity type, the renderer and the effects (their own settings, no variant)
		net.minecraft.client.render.block.entity.BlockEntityRendererFactories.register(fr.medievalships.necro.Necro.BLOCK_ENTITY,
				ctx -> new fr.medievalships.client.render.NecroRenderer());
		NecroEffects.install();
		// the ship wrecks (1.38.0): their renderer (each ship's model changed by its wreck's patch, its textures computed for
		// the variant, made when first drawn), their effects near the player, their placement preview
		net.minecraft.client.render.block.entity.BlockEntityRendererFactories.register(fr.medievalships.wreck.Wrecks.BLOCK_ENTITY,
				ctx -> new fr.medievalships.client.render.WreckRenderer());
		ResourceLoader.get(ResourceType.CLIENT_RESOURCES).registerReloader(MedievalShips.id("wreck_models"),
				fr.medievalships.client.render.LoadStats.timed("wrecks", fr.medievalships.client.render.WreckModels::reload)); // 1.49.0 (équipe O1)
		WreckEffects.install();
		ClientTickEvents.END_CLIENT_TICK.register(WreckPreview::tick);
		WorldRenderEvents.BEFORE_ENTITIES.register(WreckPreview::render);
		// the battlefield decorations (1.39.0): drawn and animated by the necromantic renderer, their effects in NecroEffects;
		// their placement preview
		ClientTickEvents.END_CLIENT_TICK.register(BataillePreview::tick);
		WorldRenderEvents.BEFORE_ENTITIES.register(BataillePreview::render);
		// the interactive siege (1.41.0): the ground ammunition, the ammunition carried in the players' arms (seen by all),
		// the game menu letting go of an engine
		EntityRendererRegistry.register(fr.medievalships.bataille.Siege.AMMO, fr.medievalships.client.render.AmmoEntityRenderer::new);
		net.fabricmc.fabric.api.client.rendering.v1.LivingEntityFeatureRendererRegistrationCallback.EVENT.register(
				(entityType, entityRenderer, helper, context) -> {
					if (entityType == net.minecraft.entity.EntityType.PLAYER
							&& entityRenderer.createRenderState() instanceof net.minecraft.client.render.entity.state.BipedEntityRenderState) {
						helper.register(carriedAmmoFeature(entityRenderer));
					}
				});
		ClientTickEvents.END_CLIENT_TICK.register(SiegeClient::tick);
		net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientBlockEntityEvents.BLOCK_ENTITY_LOAD.register((be, world) -> {
			if (be instanceof fr.medievalships.tent.TentBlockEntity tent && tent.tentType() != null) {
				fr.medievalships.tent.TentCollisions.add(world, be.getPos(), tent.tentType(), tent.quarter());
			}
		});
		net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientBlockEntityEvents.BLOCK_ENTITY_UNLOAD.register((be, world) -> {
			if (be instanceof fr.medievalships.tent.TentBlockEntity) {
				fr.medievalships.tent.TentCollisions.remove(world, be.getPos());
			}
		});
		// 1.38.0: the props anchored in a chunk the client unloads are forgotten with it, and a chunk received again without a
		// prop's block entity drops that prop's boxes (a wreck removed while its chunk was out of reach leaves no invisible walls)
		net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientChunkEvents.CHUNK_UNLOAD
				.register((world, chunk) -> fr.medievalships.tent.TentCollisions.removeAnchoredIn(world, chunk.getPos(), null));
		net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientChunkEvents.CHUNK_LOAD.register((world, chunk) -> fr.medievalships.tent.TentCollisions
				.removeAnchoredIn(world, chunk.getPos(), pos -> chunk.getBlockEntity(pos) instanceof fr.medievalships.tent.TentBlockEntity));
		// the invisible seat a player sits on (1.19.0): nothing to draw
		EntityRendererRegistry.register(fr.medievalships.tent.Seats.SEAT, net.minecraft.client.render.entity.EmptyEntityRenderer::new);
		// the training targets (1.19.0): drawn by their entity from the area's model, their reaction read from it
		EntityRendererRegistry.register(fr.medievalships.training.TrainingTargets.TYPE, fr.medievalships.client.render.TrainingTargetRenderer::new);
		fr.medievalships.training.TrainingTargetEntity.joints = fr.medievalships.client.render.TrainingTargetRenderer::joints;
		net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientEntityEvents.ENTITY_LOAD
				.register((entity, world) -> fr.medievalships.client.render.TrainingTargetRenderer.loaded(entity));
		net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientEntityEvents.ENTITY_UNLOAD
				.register((entity, world) -> fr.medievalships.client.render.TrainingTargetRenderer.unloaded(entity));
		// the water of the world is not drawn in the dry rooms (1.28.0; 1.28.1: through Fabric API's fluid render handler,
		// the path Sodium honours too; hooked again on joining a world, in case a mod loaded after this one replaced it)
		fr.medievalships.client.render.DryWater.init();
		ClientPlayConnectionEvents.JOIN.register((handler, sender, client) -> fr.medievalships.client.render.DryWater.joined());
		// the three necromantic liquids (1.36.0): their textures through Fabric API's fluid render handler, their fog and veil
		// under the surface, the server's particles / sounds switches
		fr.medievalships.client.fluid.NecroFluidsClient.init();
		// the necromantic vegetation (1.37.0): the plants cut out (the spectral ones translucent), the soils' glowing cracks
		fr.medievalships.client.vegetation.VegetationClient.init();
		ClientTickEvents.END_WORLD_TICK.register(ClientShipEvents::endWorldTick);
		// several players on moving decks (1.30.0): this client's frame, the others drawn on the decks (after the carry)
		DeckClient.init();
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> {
			ShipTracker.clearClientWorlds();
			fr.medievalships.client.render.DryWater.clear();
			fr.medievalships.tent.TentCollisions.clearClientWorlds();
			fr.medievalships.client.bridge.DrawbridgeClient.clear();
			fr.medievalships.bridge.DrawbridgeCollisions.clearClientWorlds();
			fr.medievalships.client.render.TrainingTargetRenderer.clear();
			fr.medievalships.client.render.DoorClientClock.clear();
			SyncedConfig.clear();
		});
		// the server's settings that change what this client shows (preview, bank, pilot's panel)
		ClientPlayNetworking.registerGlobalReceiver(ServerConfigPayload.ID, (payload, context) -> SyncedConfig.receive(payload));
		// the ghost of the vessel whose item the player holds, and the pilot's panel
		WorldRenderEvents.BEFORE_ENTITIES.register(PlacementPreview::render);
		// the drawbridges (1.24.0): what the server sends, drawn and solid on this client
		ClientPlayNetworking.registerGlobalReceiver(fr.medievalships.network.DrawbridgeSyncPayload.ID,
				(payload, context) -> fr.medievalships.client.bridge.DrawbridgeClient.receive(payload, context.client().world));
		WorldRenderEvents.AFTER_ENTITIES.register(fr.medievalships.client.bridge.DrawbridgeRenderer::render);
		HudElementRegistry.attachElementBefore(VanillaHudElements.CHAT, MedievalShips.id("pilot_panel"), PilotHudOverlay::render);
		// the frame clock and counters of the in-game benchmark (1.29.0)
		fr.medievalships.client.render.RenderStats.install();
		// the pilot camera and the vehicles' sounds (1.42.0), shared by every PilotedVehicle (ships, caravans): 100 % client
		installVehicles();
	}

	/** 1.42.0: the pilot camera ({@code VehicleCamera} + its mixins) and the vehicles' sound engine ({@code VehicleSounds}). */
	private static void installVehicles() {
		// the camera frames the drawn model (masts and sails included), the geometry until the models are loaded
		fr.medievalships.core.ShipVehicleInfo.setModelBounds(ShipModels::bounds);
		ClientTickEvents.END_CLIENT_TICK.register(fr.medievalships.client.vehicle.VehicleCamera::tick);
		ClientTickEvents.END_CLIENT_TICK.register(fr.medievalships.client.vehicle.VehicleSounds::tick);
		net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientEntityEvents.ENTITY_LOAD
				.register((entity, world) -> fr.medievalships.client.vehicle.VehicleSounds.loaded(entity));
		net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientEntityEvents.ENTITY_UNLOAD
				.register((entity, world) -> fr.medievalships.client.vehicle.VehicleSounds.unloaded(entity));
		ResourceLoader.get(ResourceType.CLIENT_RESOURCES).registerReloader(MedievalShips.id("vehicle_sounds"),
				fr.medievalships.client.render.LoadStats.timed("vehicle_sounds", fr.medievalships.client.vehicle.VehicleSounds::reload)); // 1.49.0 (équipe O1)
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> {
			fr.medievalships.client.vehicle.VehicleCamera.disconnected(client);
			fr.medievalships.client.vehicle.VehicleSounds.clear();
		});
	}

	/** 1.41.0: the feature drawing the siege ammunition in a player's arms, for a player renderer. */
	@SuppressWarnings({"unchecked", "rawtypes"})
	private static net.minecraft.client.render.entity.feature.FeatureRenderer carriedAmmoFeature(
			net.minecraft.client.render.entity.LivingEntityRenderer<?, ?, ?> renderer) {
		return new fr.medievalships.client.render.CarriedAmmoFeature((net.minecraft.client.render.entity.feature.FeatureRendererContext) renderer);
	}
}
