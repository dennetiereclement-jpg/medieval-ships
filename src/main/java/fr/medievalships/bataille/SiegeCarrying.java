package fr.medievalships.bataille;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.attachment.v1.AttachmentRegistry;
import net.fabricmc.fabric.api.attachment.v1.AttachmentSyncPredicate;
import net.fabricmc.fabric.api.attachment.v1.AttachmentType;

import net.minecraft.entity.attribute.EntityAttributeInstance;
import net.minecraft.entity.attribute.EntityAttributeModifier;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.MedievalShips;
import fr.medievalships.api.BatailleApi;
import fr.medievalships.core.SiegeCarry;
import fr.medievalships.core.SiegeEngine;
import fr.medievalships.data.ConfigManager;

/**
 * The arms of the players (1.41.0): what a player carries ({@link Hands}: a siege ammunition, never an inventory item) and
 * whether he is working an engine's winch (the reload's arm animation), a Fabric attachment of the player kept by the
 * server only (never saved: a player who logs out or dies lays his ammunition on the ground first, {@link Siege}) and
 * synced to every client that sees him (the ammunition drawn in his arms, the arms' pose, his own first-person view). While
 * he carries one: 25 % slower (an attribute modifier, the config's {@code carrySlowdown}), no sprint, no attack, no item
 * used ({@link Siege}'s callbacks and the {@code PlayerEntity#attack} mixin).
 */
public final class SiegeCarrying {
	/**
	 * What a player's arms hold: the ammunition's code ({@link SiegeEngine.Ammo#code}, 0: nothing), the game tick until
	 * which he works a winch (0: not), and where the ammunition came from (server side only: the stock, for an event's reset).
	 */
	public record Hands(int ammo, long operateUntil, @Nullable String sourceDim, long sourcePos) {
		public boolean empty() {
			return ammo == 0 && operateUntil == 0;
		}
	}

	/** Sent to the clients: the ammunition and the winch, never the source. */
	public static final PacketCodec<RegistryByteBuf, Hands> CODEC = PacketCodec.tuple(PacketCodecs.VAR_INT, Hands::ammo, PacketCodecs.VAR_LONG,
			Hands::operateUntil, (a, o) -> new Hands(a, o, null, 0L));

	/** {@code medievalships:siege_hands}, synced to the player and to every client tracking him. */
	public static AttachmentType<Hands> HANDS;

	/** The id of the walking speed modifier while carrying. */
	public static final Identifier SLOW = MedievalShips.id("siege_carry");

	private SiegeCarrying() {
	}

	static void register() {
		HANDS = AttachmentRegistry.<Hands>create(MedievalShips.id("siege_hands"), builder -> builder.syncWith(CODEC, AttachmentSyncPredicate.all()));
	}

	@Nullable
	public static Hands hands(PlayerEntity player) {
		return HANDS == null || player == null ? null : player.getAttached(HANDS);
	}

	/** The ammunition a player carries (client or server), or null. */
	@Nullable
	public static SiegeEngine.Ammo ammo(PlayerEntity player) {
		Hands h = hands(player);
		return h == null ? null : SiegeEngine.Ammo.ofCode(h.ammo());
	}

	/** Does the player carry an ammunition (client or server)? */
	public static boolean carrying(PlayerEntity player) {
		return ammo(player) != null;
	}

	/** Is he working a winch at that game tick (client or server)? */
	public static boolean operating(PlayerEntity player, long now) {
		Hands h = hands(player);
		return h != null && h.operateUntil() > now;
	}

	/** What a player carries, with its source (server side), or null. */
	@Nullable
	public static SiegeCarry.Load carried(PlayerEntity player) {
		Hands h = hands(player);
		SiegeEngine.Ammo a = h == null ? null : SiegeEngine.Ammo.ofCode(h.ammo());
		if (a == null) {
			return null;
		}
		return new SiegeCarry.Load(a, h.sourceDim() == null ? null : new SiegeCarry.Source(h.sourceDim(), h.sourcePos()));
	}

	/** Sets what he carries (null: nothing), his winch kept; the walking speed follows. */
	public static void setCarried(ServerPlayerEntity player, @Nullable SiegeCarry.Load load) {
		Hands h = hands(player);
		long operate = h == null ? 0 : h.operateUntil();
		Hands next = load == null ? new Hands(0, operate, null, 0L)
				: new Hands(load.ammo().code(), operate, load.source() == null ? null : load.source().dimension(), load.source() == null ? 0L : load.source().pos());
		put(player, next);
		updateSpeed(player);
	}

	/** He works a winch until that game tick (the reload's arm animation). */
	public static void operate(ServerPlayerEntity player, long until) {
		Hands h = hands(player);
		put(player, h == null ? new Hands(0, until, null, 0L) : new Hands(h.ammo(), until, h.sourceDim(), h.sourcePos()));
	}

	private static void put(ServerPlayerEntity player, Hands h) {
		if (h.empty()) {
			player.removeAttached(HANDS);
		} else {
			player.setAttached(HANDS, h);
		}
	}

	/** The arms of a player, for the transitions of {@link SiegeCarry} (server side). */
	public static SiegeCarry.Arms arms(ServerPlayerEntity player) {
		return new SiegeCarry.Arms() {
			@Override
			public SiegeCarry.Load carried() {
				return SiegeCarrying.carried(player);
			}

			@Override
			public void carry(SiegeCarry.Load load) {
				setCarried(player, load);
			}
		};
	}

	/** The walking speed: 25 % slower (the config's value) while carrying, normal otherwise. */
	public static void updateSpeed(ServerPlayerEntity player) {
		EntityAttributeInstance speed = player.getAttributeInstance(EntityAttributes.MOVEMENT_SPEED);
		if (speed == null) {
			return;
		}
		boolean carrying = carrying(player);
		double slow = ConfigManager.server().bataille.carrySlowdown;
		EntityAttributeModifier current = speed.getModifier(SLOW);
		if (carrying && slow > 0) {
			if (current == null || current.value() != -slow) {
				speed.removeModifier(SLOW);
				speed.addTemporaryModifier(new EntityAttributeModifier(SLOW, -slow, EntityAttributeModifier.Operation.ADD_MULTIPLIED_TOTAL));
			}
		} else if (current != null) {
			speed.removeModifier(SLOW);
		}
	}

	/** Every server tick for every player: no sprint while carrying, the winch's end, the speed kept right. */
	static void tick(ServerPlayerEntity player, long now) {
		Hands h = hands(player);
		if (h == null) {
			if (player.getAttributeInstance(EntityAttributes.MOVEMENT_SPEED) != null
					&& player.getAttributeInstance(EntityAttributes.MOVEMENT_SPEED).getModifier(SLOW) != null) {
				updateSpeed(player);
			}
			return;
		}
		if (h.operateUntil() != 0 && h.operateUntil() <= now) {
			put(player, new Hands(h.ammo(), 0, h.sourceDim(), h.sourcePos()));
		}
		if (h.ammo() != 0) {
			if (player.isSprinting()) {
				player.setSprinting(false);
			}
			updateSpeed(player);
		}
	}

	/**
	 * Lays what a player carries on the ground at {@code at} (his feet when null): the arms emptied and one ground
	 * ammunition made, in the same step. Null when he carried nothing.
	 */
	@Nullable
	public static AmmoEntity drop(ServerPlayerEntity player, @Nullable Vec3d at, String why) {
		SiegeCarry.Load load = SiegeCarry.drop(arms(player));
		if (load == null) {
			return null;
		}
		ServerWorld world = (ServerWorld) player.getEntityWorld();
		Vec3d p = at != null ? at : new Vec3d(player.getX(), player.getY(), player.getZ());
		AmmoEntity e = AmmoEntity.create(world, p, load);
		world.spawnEntity(e);
		BatailleApi.MUNITION_DEPOSEE.invoker().onDropped(world, player, e, why);
		return e;
	}
}
