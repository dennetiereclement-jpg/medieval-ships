package fr.medievalships.caravan;

import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.minecraft.entity.EntityType;
import net.minecraft.registry.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;

import fr.medievalships.core.caravan.CaravanJournal;
import fr.medievalships.data.ConfigManager;

/**
 * The travel journal's hooks for what other parts of the mod see (1.47.0, team C): a place reached, a beast tied to the
 * caravan, a mob carried aboard. Static calls, server side, that the integration wires where these things happen; each one
 * writes into the owner's {@link CaravanJournal} (saved) and grants the advancements of the "Caravanes" tab it earns.
 *
 * <pre>{@code
 * CaravanJournalEvents.arrived(owner, 1250.0);                    // a place reached, 1250 blocks from where he set off
 * CaravanJournalEvents.animalTied(owner, EntityType.COW);         // a beast tied behind the caravan
 * CaravanJournalEvents.mobBoarded(owner, EntityType.VILLAGER);    // a mob carried aboard
 * }</pre>
 * Nothing happens when the journal is turned off ({@code caravanes.journal}), for a null owner or a server that is not
 * running; the calls are cheap (a map lookup, a few fields) and can come from any server-thread code.
 */
public final class CaravanJournalEvents {
	/** What came in (the gametest): places reached, beasts tied, mobs boarded. */
	public static int arrivals, animalsTied, mobsBoarded;

	private CaravanJournalEvents() {
	}

	/** A place reached by {@code owner}'s caravan, {@code distance} blocks from where the journey started (0 if unknown). */
	public static void arrived(@Nullable ServerPlayerEntity owner, double distance) {
		if (owner != null) {
			arrived(owner.getEntityWorld().getServer(), owner.getUuid(), distance);
		}
	}

	/** A place reached by the caravan of {@code owner} (a UUID: he may be away). */
	public static void arrived(@Nullable MinecraftServer server, @Nullable UUID owner, double distance) {
		CaravanJournal j = journal(server, owner);
		if (j == null) {
			return;
		}
		arrivals++;
		j.arrived(distance);
		CaravanFinery.changed(server, owner, j);
	}

	/** A beast of this type tied to {@code owner}'s caravan. */
	public static void animalTied(@Nullable ServerPlayerEntity owner, @Nullable EntityType<?> type) {
		if (owner != null) {
			animalTied(owner.getEntityWorld().getServer(), owner.getUuid(), id(type));
		}
	}

	/** A beast tied to the caravan of {@code owner}; {@code type} an entity id ({@code "minecraft:cow"}), "" if unknown. */
	public static void animalTied(@Nullable MinecraftServer server, @Nullable UUID owner, @Nullable String type) {
		CaravanJournal j = journal(server, owner);
		if (j == null) {
			return;
		}
		animalsTied++;
		j.animalTied(type == null ? "" : type);
		CaravanFinery.changed(server, owner, j);
	}

	/** A mob of this type carried aboard {@code owner}'s caravan. */
	public static void mobBoarded(@Nullable ServerPlayerEntity owner, @Nullable EntityType<?> type) {
		if (owner != null) {
			mobBoarded(owner.getEntityWorld().getServer(), owner.getUuid(), id(type));
		}
	}

	/** A mob carried aboard the caravan of {@code owner}; {@code type} an entity id, "" if unknown. */
	public static void mobBoarded(@Nullable MinecraftServer server, @Nullable UUID owner, @Nullable String type) {
		CaravanJournal j = journal(server, owner);
		if (j == null) {
			return;
		}
		mobsBoarded++;
		j.mobBoarded(type == null ? "" : type);
		CaravanFinery.changed(server, owner, j);
	}

	@Nullable
	private static CaravanJournal journal(@Nullable MinecraftServer server, @Nullable UUID owner) {
		if (server == null || owner == null || !ConfigManager.server().caravanes.journal) {
			return null;
		}
		return CaravanData.get(server).journal(owner);
	}

	private static String id(@Nullable EntityType<?> type) {
		return type == null ? "" : Registries.ENTITY_TYPE.getId(type).toString();
	}
}
