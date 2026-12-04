package fr.medievalships.bataille;

import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerBlockEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.AttackBlockCallback;
import net.fabricmc.fabric.api.event.player.AttackEntityCallback;
import net.fabricmc.fabric.api.event.player.UseBlockCallback;
import net.fabricmc.fabric.api.event.player.UseEntityCallback;
import net.fabricmc.fabric.api.event.player.UseItemCallback;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;

import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnGroup;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.ActionResult;

import fr.medievalships.MedievalShips;
import fr.medievalships.necro.NecroBlockEntity;
import fr.medievalships.network.SiegeInteractPayload;

/**
 * The interactive siege (1.41.0), registered once at start-up ({@link #register}): the click payload and its handler
 * ({@link SiegeEngines#handle}), the players' arms ({@link SiegeCarrying}), the ground ammunition's entity type
 * ({@code medievalships:munition_siege}, {@link AmmoEntity}), the commands ({@code /bataille etat}, {@code /bataille
 * evenement}, {@code /bataille stock}, {@code /bataille munition}, {@code /bataille engin}: {@code SiegeCommands}) and the
 * hooks: a player carrying an ammunition attacks nothing (Fabric's attack callbacks here, {@code PlayerEntity#attack}
 * cancelled by a mixin for the mods that call it directly, such as Better Combat), uses no item (nor a spell cast from an
 * item, Spell Engine) and walks slower without sprinting; when he dies or logs out his ammunition is laid on the ground where
 * he was and his engine let go; the battle events' changes reach the objects of the chunks that load later.
 */
public final class Siege {
	/** {@code medievalships:munition_siege}: a siege ammunition on the ground (saved, never summoned). */
	public static EntityType<AmmoEntity> AMMO;

	private Siege() {
	}

	public static void register() {
		SiegeCarrying.register();
		RegistryKey<EntityType<?>> key = RegistryKey.of(RegistryKeys.ENTITY_TYPE, MedievalShips.id("munition_siege"));
		AMMO = Registry.register(Registries.ENTITY_TYPE, key, EntityType.Builder.<AmmoEntity>create(AmmoEntity::new, SpawnGroup.MISC)
				.dimensions(0.8f, 0.6f)
				.disableSummon()
				.makeFireImmune()
				.maxTrackingRange(8)
				.trackingTickInterval(5)
				.build(key));
		PayloadTypeRegistry.playC2S().register(SiegeInteractPayload.ID, SiegeInteractPayload.CODEC);
		ServerPlayNetworking.registerGlobalReceiver(SiegeInteractPayload.ID, (payload, context) -> SiegeEngines.handle(payload, context.player()));

		// a player carrying an ammunition: no attack, no item used (both sides; the server decides)
		AttackEntityCallback.EVENT.register((player, world, hand, entity, hit) -> SiegeCarrying.carrying(player) ? ActionResult.FAIL : ActionResult.PASS);
		AttackBlockCallback.EVENT.register((player, world, hand, pos, dir) -> SiegeCarrying.carrying(player) ? ActionResult.FAIL : ActionResult.PASS);
		UseItemCallback.EVENT.register((player, world, hand) -> SiegeCarrying.carrying(player) ? ActionResult.FAIL : ActionResult.PASS);
		UseEntityCallback.EVENT.register((player, world, hand, entity, hit) -> SiegeCarrying.carrying(player) ? ActionResult.FAIL : ActionResult.PASS);
		UseBlockCallback.EVENT.register((player, world, hand, hit) -> {
			if (!SiegeCarrying.carrying(player)) {
				return ActionResult.PASS;
			}
			// Shift + right click on the ground lays it down (the client sends it as a siege click too)
			if (player.isSneaking() && player instanceof ServerPlayerEntity sp) {
				SiegeCarrying.drop(sp, hit.getPos(), "depose");
				return ActionResult.SUCCESS;
			}
			return player.isSneaking() ? ActionResult.SUCCESS : ActionResult.FAIL;
		});

		// death, disconnection: the ammunition on the ground where he was, his engine let go
		ServerLivingEntityEvents.AFTER_DEATH.register((entity, source) -> {
			if (entity instanceof ServerPlayerEntity p) {
				SiegeCarrying.drop(p, null, "mort");
				SiegeEngines.releasePlayer(p);
			}
		});
		ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> {
			ServerPlayerEntity p = handler.player;
			SiegeCarrying.drop(p, null, "deconnexion");
			SiegeEngines.releasePlayer(p);
		});
		net.fabricmc.fabric.api.entity.event.v1.ServerPlayerEvents.AFTER_RESPAWN.register((oldPlayer, newPlayer, alive) -> {
			SiegeCarrying.updateSpeed(newPlayer);
		});

		// every tick: the players' arms (no sprint, the winch), the events' pending changes
		ServerTickEvents.END_SERVER_TICK.register(server -> {
			long now = server.getOverworld().getTime();
			for (ServerPlayerEntity p : server.getPlayerManager().getPlayerList()) {
				SiegeCarrying.tick(p, now);
			}
			BatailleEventsServer.tick(server);
		});
		ServerBlockEntityEvents.BLOCK_ENTITY_LOAD.register((be, world) -> {
			if (be instanceof NecroBlockEntity n && n.tentType() != null && n.tentType().isBataille()) {
				BatailleEventsServer.blockEntityLoaded(world, be.getPos());
			}
		});
		ServerEntityEvents.ENTITY_LOAD.register((entity, world) -> {
			if (entity instanceof AmmoEntity) {
				BatailleEventsServer.entityLoaded(world, entity.getUuid());
			}
		});
	}

	/** A ground ammunition picked up: no longer linked to an event. */
	static void forgetEntityLink(ServerWorld world, java.util.UUID id) {
		BatailleEventsServer.forgetEntity(world.getServer(), id);
	}

	/** Does this player carry an ammunition (both sides: the {@code PlayerEntity#attack} mixin asks)? */
	public static boolean blocksAttack(PlayerEntity player) {
		return SiegeCarrying.carrying(player);
	}
}
