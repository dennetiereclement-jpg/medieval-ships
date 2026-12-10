package fr.medievalships.caravan;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;

import net.fabricmc.api.ModInitializer;
import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;

import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnGroup;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.text.Text;

import fr.medievalships.MedievalShips;
import fr.medievalships.command.CaravanCommands;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;

/**
 * The server side of the travelling caravans (1.42.0), their own entry point ({@code fabric.mod.json}): the ten entity types
 * {@code medievalships:caravane_<id>} (no natural spawn, no {@code /summon}: only the summoning items, the commands and the
 * API make them), the ten summoning items and their tab "Caravanes", the commands {@code /caravane}, the dismissal of a
 * player's caravan when he leaves and of every caravan when the server stops.
 */
public final class Caravans implements ModInitializer {
	private static final Map<CaravanType, EntityType<CaravanEntity>> TYPES = new EnumMap<>(CaravanType.class);
	private static final Map<CaravanType, Item> ITEMS = new EnumMap<>(CaravanType.class);

	public static EntityType<CaravanEntity> entityType(CaravanType type) {
		return TYPES.get(type);
	}

	public static Item item(CaravanType type) {
		return ITEMS.get(type);
	}

	/** The caravan type of an entity type of the mod, or null. */
	public static CaravanType typeOf(EntityType<?> entityType) {
		for (Map.Entry<CaravanType, EntityType<CaravanEntity>> e : TYPES.entrySet()) {
			if (e.getValue() == entityType) {
				return e.getKey();
			}
		}
		return null;
	}

	@Override
	public void onInitialize() {
		for (CaravanType t : CaravanType.ALL) {
			RegistryKey<EntityType<?>> key = RegistryKey.of(RegistryKeys.ENTITY_TYPE, MedievalShips.id(t.entityId()));
			EntityType<CaravanEntity> type = Registry.register(Registries.ENTITY_TYPE, key,
					EntityType.Builder.<CaravanEntity>create((et, world) -> new CaravanEntity(et, world, t), SpawnGroup.MISC)
							.dimensions(2.6f, 3.2f)
							.maxTrackingRange(10)
							.trackingTickInterval(1)
							// the clients interpolate the position and never use the velocity
							.alwaysUpdateVelocity(false)
							.disableSummon()
							.makeFireImmune()
							.build(key));
			TYPES.put(t, type);
			RegistryKey<Item> itemKey = RegistryKey.of(RegistryKeys.ITEM, MedievalShips.id(t.entityId()));
			ITEMS.put(t, Registry.register(Registries.ITEM, itemKey, new CaravanItem(t, new Item.Settings().registryKey(itemKey).maxCount(1))));
		}
		RegistryKey<ItemGroup> groupKey = RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id("caravanes"));
		Registry.register(Registries.ITEM_GROUP, groupKey, FabricItemGroup.builder()
				.icon(() -> new ItemStack(ITEMS.get(CaravanType.ROYALE)))
				.displayName(Text.translatableWithFallback("itemGroup.medievalships.caravanes", "Caravanes"))
				.entries((context, entries) -> CaravanType.ALL.forEach(t -> entries.add(ITEMS.get(t))))
				.build());
		CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) -> CaravanCommands.register(dispatcher));
		CaravanWhistle.register(); // 1.44.0: the key "Appeler ma caravane"
		CaravanBond.register(); // 1.46.0: the key "Flatter le cheval" (team A, the companion horse)
		CaravanRoute.register(); // 1.47 A: the horse knows the way, "suis-moi"
		CaravanFinery.register(); // 1.47.0 (team C): dye, finery, travel journal and advancements
		// 1.47.0 (integration): a place reached goes into the travel journal and its advancement (team A -> team C)
		CaravanRoute.ARRIVED.register((owner, caravan, travelled) -> CaravanJournalEvents.arrived(owner, travelled));
		CaravanCargo.register(); // 1.47.0 B: a click on a tied beast takes its leash back; creatures set down when their owner goes far
		CaravanLanternLights.register(); // 1.48.1 (team F): the lanterns' light blocks left by a crash taken back as their chunks load
		CaravanBivouac.register(); // 1.49.0 (équipe B): the camps' fires (protected, taken back after a crash), the seat by the fire, the night
		CaravanPatinaServer.register(); // 1.49.0 (équipe A): la patine gardée avec les caravanes du propriétaire, le lavage
		// 1.47.0 (integration): a beast tied, a creature aboard go into the owner's travel journal and advancements (team B -> team C)
		CaravanCargo.ANIMAL_TIED.register((caravan, owner, player, animal) -> CaravanJournalEvents.animalTied(
				player.getEntityWorld().getServer(), owner, Registries.ENTITY_TYPE.getId(animal.getType()).toString()));
		CaravanCargo.MOB_BOARDED.register((caravan, owner, player, mob, seat) -> CaravanJournalEvents.mobBoarded(
				player.getEntityWorld().getServer(), owner, Registries.ENTITY_TYPE.getId(mob.getType()).toString()));
		ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> CaravanManager.onDisconnect(handler.player));
		ServerLifecycleEvents.SERVER_STOPPING.register(server -> CaravanManager.dismissAll("arret"));
		// 1.44.0: solid caravans (their worlds forgotten on unload, the players standing on a roof are not flying)
		CaravanCollisions.init();
		List<String> problems = CaravanSpecs.loadAll();
		List<CaravanType> provisional = CaravanSpecs.provisional();
		if (!provisional.isEmpty()) {
			MedievalShips.LOGGER.info("{} of {} caravans without their descriptor yet (the provisional one is used): {}", provisional.size(),
					CaravanType.ALL.size(), provisional.stream().map(CaravanType::id).toList());
		}
		for (String p : problems) {
			if (!p.contains("descripteur absent")) {
				MedievalShips.LOGGER.warn("Caravan descriptor: {}", p);
			}
		}
	}
}
