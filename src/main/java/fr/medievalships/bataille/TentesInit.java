package fr.medievalships.bataille;

import java.util.List;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;

import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnGroup;
import net.minecraft.item.Item;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.ServerSettings;
import fr.medievalships.core.TenteTypes;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.network.TenteUsePayload;
import fr.medievalships.network.TentesConfigPayload;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentItem;

/**
 * The server side of the functional war tents (1.41.0, {@link TenteTypes}), its own entry point ({@code fabric.mod.json},
 * after the mod's main one: the tents' blocks and items themselves are registered with the battlefield family by
 * {@code Tents.register}): the bed entity ({@code medievalships:tente_lit}), the click on a bed or an anvil from the client
 * ({@link TenteUsePayload}), the arsenal's item lists sent to the clients ({@link TentesConfigPayload}, at login and when
 * the config is reloaded), the beds' healing tick and the combat tracking, the commands {@code /bataille tentes}.
 */
public final class TentesInit implements ModInitializer {
	/** {@code medievalships:tente_lit}: never saved, never summoned (see {@link TentBedEntity}). */
	public static EntityType<TentBedEntity> BED;
	/** The settings the clients last got (a reload makes a new object: they get the new lists). */
	private static ServerSettings sent;

	@Override
	public void onInitialize() {
		RegistryKey<EntityType<?>> key = RegistryKey.of(RegistryKeys.ENTITY_TYPE, MedievalShips.id("tente_lit"));
		BED = Registry.register(Registries.ENTITY_TYPE, key, EntityType.Builder.<TentBedEntity>create(TentBedEntity::new, SpawnGroup.MISC)
				.dimensions(0.25f, 0.25f)
				.disableSummon()
				.makeFireImmune()
				.maxTrackingRange(10)
				.trackingTickInterval(10)
				.build(key));
		PayloadTypeRegistry.playC2S().register(TenteUsePayload.ID, TenteUsePayload.CODEC);
		PayloadTypeRegistry.playS2C().register(TentesConfigPayload.ID, TentesConfigPayload.CODEC);
		ServerPlayNetworking.registerGlobalReceiver(TenteUsePayload.ID, (payload, context) -> {
			ServerPlayerEntity player = context.player();
			if (payload.kind() == TenteUsePayload.BED) {
				TentBeds.use(player, payload.anchor(), payload.index());
			} else if (payload.kind() == TenteUsePayload.ANVIL) {
				TentAnvil.use(player, payload.anchor(), payload.index());
			}
		});
		CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) -> TentesCommands.register(dispatcher));
		ServerTickEvents.END_SERVER_TICK.register(TentesInit::tick);
		ServerLivingEntityEvents.AFTER_DAMAGE.register((entity, source, baseDamage, damage, blocked) -> {
			if (damage > 0) {
				TentBeds.onDamage(entity, source.getAttacker());
			}
		});
		ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> {
			if (ServerPlayNetworking.canSend(handler.player, TentesConfigPayload.ID)) {
				sender.sendPacket(TentesConfigPayload.current());
			}
		});
		ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> {
			TentBeds.standUp(handler.player);
			TentBeds.forget(handler.player);
		});
		List<String> missing = TenteTypes.missing();
		if (!missing.isEmpty()) {
			MedievalShips.LOGGER.info("{} of {} war tents without their descriptor yet (they cannot be placed): {}", missing.size(), TenteTypes.COUNT,
					missing.size() > 8 ? missing.subList(0, 8) + "..." : missing);
		}
	}

	/** The item of a prop: a {@link TenteItem} for a war tent of a faction slot (its name follows the resource pack), else a {@link TentItem}. */
	public static TentItem item(TentBlock block, Item.Settings settings) {
		TenteTypes.Look look = TenteTypes.lookOf(block.tentType());
		return look != null && look.variant().faction() ? new TenteItem(block, settings, look) : new TentItem(block, settings);
	}

	private static void tick(MinecraftServer server) {
		TentBeds.tick(server);
		ServerSettings now = ConfigManager.server();
		if (now != sent) {
			// first tick, or /ship reload: the clients draw the arsenal with the new lists
			boolean first = sent == null;
			sent = now;
			if (!first) {
				sendConfig(server);
			}
		}
	}

	/** Sends the arsenal's item lists to every player. */
	public static void sendConfig(MinecraftServer server) {
		TentesConfigPayload payload = TentesConfigPayload.current();
		for (ServerPlayerEntity p : server.getPlayerManager().getPlayerList()) {
			if (ServerPlayNetworking.canSend(p, TentesConfigPayload.ID)) {
				ServerPlayNetworking.send(p, payload);
			}
		}
	}
}
