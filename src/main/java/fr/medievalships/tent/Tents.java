package fr.medievalships.tent;

import java.util.LinkedHashMap;
import java.util.Map;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerBlockEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerWorldEvents;
import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.fabricmc.fabric.api.object.builder.v1.block.entity.FabricBlockEntityTypeBuilder;

import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.entity.BlockEntityType;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.text.Text;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TentTypes;

/**
 * Registration of the tents, the carts, the workshops and the artillery: one block and one block item per
 * {@link TentType} ({@code medievalships:<id>}, {@link TentTypes#PROPS}; a {@link WorkshopBlock} for a workshop, a
 * {@link CannonBlock} for the cannon), one block entity type {@code tent} for all of them but the cannon, which has
 * its own ({@code cannon}, {@link CannonBlockEntity}: a persisted state), the creative tabs "Tentes", "Charrettes",
 * "Ateliers", "Entraînement", "Décorations" (1.20.0; a decoration's block gives the light of its JSON) and "Artillerie", and the collision registry fed by the block entity load / unload events (chunks loading
 * and unloading; placing and breaking go through the block itself). 1.34.0: the divine forge, a workshop with its own
 * block ({@code DivineForgeBlock}) and block entity type ({@code medievalships:forge_divine}), in the tab "Ateliers".
 * 1.36.0: the eighty necromantic decorations ({@link TentTypes#NECRO}, registered from their fixed list after the other
 * props): a {@code NecroBlock} each, their own block entity type ({@code medievalships:necro}) and their tab
 * "Décorations nécromantiques"; a missing descriptor only logs a warning (the decoration gets the default envelope).
 * 1.37.0: 160 necromantic decorations and their four variant tabs; the twenty jungle decorations ({@link TentTypes#JUNGLE}),
 * {@code NecroBlock}s too (same settings, block entity type, renderer and effects), their tab "Décorations de jungle".
 * 1.39.0: the ninety battlefield decorations ({@link TentTypes#BATAILLE}), {@code NecroBlock}s too, their tab « Décorations —
 * Champ de bataille »; one whose descriptor is missing exists as an item and a block but cannot be placed.
 */
public final class Tents {
	public static BlockEntityType<TentBlockEntity> BLOCK_ENTITY;
	/** The cannon's block entity type ({@code medievalships:cannon}), drawn by the same renderer as the tents. */
	public static BlockEntityType<CannonBlockEntity> CANNON_BLOCK_ENTITY;
	private static final Map<TentType, TentBlock> BLOCKS = new LinkedHashMap<>();
	private static final Map<TentType, Item> ITEMS = new LinkedHashMap<>();

	private Tents() {
	}

	public static TentBlock block(TentType type) {
		return BLOCKS.get(type);
	}

	public static Item item(TentType type) {
		return ITEMS.get(type);
	}

	public static Map<TentType, Item> items() {
		return ITEMS;
	}

	@Nullable
	public static TentType typeOf(Block block) {
		return block instanceof TentBlock t ? t.tentType() : null;
	}

	public static void register() {
		for (String missing : fr.medievalships.core.NecroTypes.missing()) {
			MedievalShips.LOGGER.warn("Necromantic decoration without a valid descriptor, default envelope used: {}", missing);
		}
		for (String missing : fr.medievalships.core.JungleTypes.missing()) {
			MedievalShips.LOGGER.warn("Jungle decoration without a valid descriptor, default envelope used: {}", missing);
		}
		// 1.39.0: the battlefield decorations whose model is not there yet exist as items but cannot be placed
		java.util.List<String> batailleMissing = fr.medievalships.core.BatailleTypes.missing();
		if (!batailleMissing.isEmpty()) {
			MedievalShips.LOGGER.info("{} of {} battlefield decorations without their descriptor yet (they cannot be placed): {}", batailleMissing.size(),
					fr.medievalships.core.BatailleTypes.COUNT, batailleMissing.size() > 12 ? batailleMissing.subList(0, 12) + "..." : batailleMissing);
		}
		// 1.38.0: the wrecks whose ship's geometry is not generated yet exist as items but cannot be placed
		java.util.List<String> wrecksMissing = fr.medievalships.core.WreckTypes.missing();
		if (!wrecksMissing.isEmpty()) {
			MedievalShips.LOGGER.info("{} of {} ship wrecks without their geometry yet (they cannot be placed): {}", wrecksMissing.size(),
					fr.medievalships.core.WreckTypes.COUNT, wrecksMissing.size() > 12 ? wrecksMissing.subList(0, 12) + "..." : wrecksMissing);
		}
		for (TentType type : TentTypes.REGISTERED) {
			RegistryKey<Block> blockKey = RegistryKey.of(RegistryKeys.BLOCK, MedievalShips.id(type.id()));
			// solid(): its collision shape is a thin floor, which vanilla would count as "not solid" and let flowing
			// water wash the prop away; a tent, a cart or a workshop at the water's edge must stay
			boolean wooden = type.isCart() || type.isWorkshop() || type.isCannon() || type.isTraining() || type.isDecoration();
			boolean forge = type.isDivineForge();
			// 1.36.0: a necromantic decoration breaks like a street decoration, with the sound of what it is made of;
			// 1.37.0: a jungle decoration is the same kind of block (its own sounds); 1.39.0: a battlefield decoration too
			boolean necro = type.isNecro() || type.isJungle() || type.isBataille();
			AbstractBlock.Settings settings = AbstractBlock.Settings.create().registryKey(blockKey)
					.strength(forge ? 2.0f : type.isCannon() ? 2.0f : wooden || necro ? 1.0f : 0.6f)
					.sounds(forge ? BlockSoundGroup.STONE : type.isJungle() ? fr.medievalships.jungle.Jungle.sounds(type)
							: type.isBataille() ? fr.medievalships.bataille.Bataille.sounds(type)
							: necro ? fr.medievalships.necro.Necro.sounds(type) : wooden ? BlockSoundGroup.WOOD
							: BlockSoundGroup.WOOL).nonOpaque().solid();
			// 1.34.0: the divine forge lights like a beacon (light 15) whatever its JSON says
			int lightLevel = forge ? TentType.MAX_LIGHT : type.light();
			if (lightLevel > 0) {
				// 1.20.0: a decoration with a lantern lights the area through its anchor block's luminance (the vanilla
				// light engine; the lantern itself is drawn full bright by the renderer), nothing computed per tick
				int light = lightLevel;
				settings.luminance(state -> light);
			}
			if (necro) {
				// 1.36.0: the necromantic decorations (1.37.0: and the jungle ones) resist explosions (creepers, TNT, wind
				// charges, the Wither) and pistons; they still break by hand in survival and creative (adventure cannot break
				// blocks at all)
				settings.strength(1.0f, 3600000.0f).pistonBehavior(net.minecraft.block.piston.PistonBehavior.BLOCK);
			}
			if (type.isTraining()) {
				// 1.19.0: the training areas cannot be broken in survival nor blown up nor pushed (creative or /tent remove)
				settings.strength(-1.0f, 3600000.0f).pistonBehavior(net.minecraft.block.piston.PistonBehavior.BLOCK);
			}
			boolean wreck = type.isWreck();
			if (wreck) {
				// 1.38.0: a wreck is a piece of scenery an admin lays: not broken in survival or adventure, not blown up (TNT,
				// creepers, the Wither, the dragon: tags dragon_immune / wither_immune) nor pushed; creative or /epave remove
				settings.strength(-1.0f, 3600000.0f).pistonBehavior(net.minecraft.block.piston.PistonBehavior.BLOCK).sounds(BlockSoundGroup.WOOD);
			}
			// the workshops: the same block, plus their particles (forge smoke, enchanting glyphs...); the cannon: its
			// own block entity (the state of the future firing system)
			TentBlock block = Registry.register(Registries.BLOCK, blockKey, wreck ? new fr.medievalships.wreck.WreckBlock(type, settings)
					: necro ? new fr.medievalships.necro.NecroBlock(type, settings)
					: forge ? new fr.medievalships.forge.DivineForgeBlock(type, settings)
					: type.isWorkshop() ? new WorkshopBlock(type, settings)
					: type.isCannon() ? new CannonBlock(type, settings) : type.isTraining() ? new TrainingAreaBlock(type, settings)
					: new TentBlock(type, settings));
			BLOCKS.put(type, block);
			RegistryKey<Item> itemKey = RegistryKey.of(RegistryKeys.ITEM, MedievalShips.id(type.id()));
			ITEMS.put(type, Registry.register(Registries.ITEM, itemKey,
					fr.medievalships.bataille.TentesInit.item(block, new Item.Settings().registryKey(itemKey).maxCount(16).useBlockPrefixedTranslationKey())));
		}
		BLOCK_ENTITY = Registry.register(Registries.BLOCK_ENTITY_TYPE, MedievalShips.id("tent"), FabricBlockEntityTypeBuilder
				.create(TentBlockEntity::new, BLOCKS.values().stream().filter(b -> !(b instanceof CannonBlock)
						&& !(b instanceof fr.medievalships.forge.DivineForgeBlock) && !(b instanceof fr.medievalships.necro.NecroBlock)
						&& !(b instanceof fr.medievalships.wreck.WreckBlock))
						.toArray(Block[]::new)).build());
		// 1.38.0: the wrecks have their own block entity type (a client ticker for their effects, their own renderer)
		fr.medievalships.wreck.Wrecks.registerBlockEntity(BLOCKS.values().stream().filter(b -> b instanceof fr.medievalships.wreck.WreckBlock).toList());
		// 1.34.0: the divine forge has its own block entity type (at rest or active), drawn by its own renderer
		fr.medievalships.forge.DivineForge.registerBlockEntity(BLOCKS.values().stream()
				.filter(b -> b instanceof fr.medievalships.forge.DivineForgeBlock).toList());
		// 1.36.0: the necromantic decorations have their own block entity type (a client ticker for their effects); 1.37.0:
		// the jungle decorations share it
		fr.medievalships.necro.Necro.registerBlockEntity(BLOCKS.values().stream().filter(b -> b instanceof fr.medievalships.necro.NecroBlock).toList());
		CANNON_BLOCK_ENTITY = Registry.register(Registries.BLOCK_ENTITY_TYPE, MedievalShips.id("cannon"), FabricBlockEntityTypeBuilder
				.create(CannonBlockEntity::new, BLOCKS.values().stream().filter(b -> b instanceof CannonBlock).toArray(Block[]::new)).build());

		RegistryKey<ItemGroup> groupKey = RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id("tents"));
		Registry.register(Registries.ITEM_GROUP, groupKey, FabricItemGroup.builder()
				.icon(() -> new ItemStack(ITEMS.get(TentTypes.ADVENTURER)))
				.displayName(Text.translatable("itemGroup.medievalships.tents"))
				.entries((context, entries) -> TentTypes.ALL.forEach(t -> entries.add(ITEMS.get(t))))
				.build());
		RegistryKey<ItemGroup> cartsKey = RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id("carts"));
		Registry.register(Registries.ITEM_GROUP, cartsKey, FabricItemGroup.builder()
				.icon(() -> new ItemStack(ITEMS.get(TentTypes.CART_OPEN)))
				.displayName(Text.translatable("itemGroup.medievalships.carts"))
				.entries((context, entries) -> TentTypes.CARTS.forEach(t -> entries.add(ITEMS.get(t))))
				.build());
		RegistryKey<ItemGroup> workshopsKey = RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id("workshops"));
		Registry.register(Registries.ITEM_GROUP, workshopsKey, FabricItemGroup.builder()
				.icon(() -> new ItemStack(ITEMS.get(TentTypes.WORKSHOP_BLACKSMITH)))
				.displayName(Text.translatable("itemGroup.medievalships.workshops"))
				.entries((context, entries) -> {
					TentTypes.WORKSHOPS.forEach(t -> entries.add(ITEMS.get(t)));
					TentTypes.FORGES.forEach(t -> entries.add(ITEMS.get(t))); // the divine forge (1.34.0), after the eight workshops
				})
				.build());
		RegistryKey<ItemGroup> trainingKey = RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id("training"));
		Registry.register(Registries.ITEM_GROUP, trainingKey, FabricItemGroup.builder()
				.icon(() -> new ItemStack(ITEMS.get(TentTypes.TRAINING_DUMMY)))
				.displayName(Text.translatable("itemGroup.medievalships.training"))
				.entries((context, entries) -> TentTypes.TRAINING.forEach(t -> entries.add(ITEMS.get(t))))
				.build());
		RegistryKey<ItemGroup> decorationsKey = RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id("decorations"));
		Registry.register(Registries.ITEM_GROUP, decorationsKey, FabricItemGroup.builder()
				.icon(() -> new ItemStack(ITEMS.get(TentTypes.DECO_BUNTING)))
				.displayName(Text.translatable("itemGroup.medievalships.decorations"))
				.entries((context, entries) -> TentTypes.DECORATIONS.forEach(t -> entries.add(ITEMS.get(t))))
				.build());
		// 1.36.0: the tab "Décorations nécromantiques", right after the street decorations; 1.37.0: then its four variant
		// tabs and the tab "Décorations de jungle"
		fr.medievalships.necro.Necro.registerGroup(ITEMS);
		fr.medievalships.jungle.Jungle.registerGroup(ITEMS);
		// 1.38.0: the tab "Épaves de navires"
		fr.medievalships.wreck.Wrecks.registerGroup(ITEMS);
		// 1.39.0: the tab « Décorations — Champ de bataille »
		fr.medievalships.bataille.Bataille.registerGroup(ITEMS);
		RegistryKey<ItemGroup> artilleryKey = RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id("artillery"));
		Registry.register(Registries.ITEM_GROUP, artilleryKey, FabricItemGroup.builder()
				.icon(() -> new ItemStack(ITEMS.get(TentTypes.CANNON)))
				.displayName(Text.translatable("itemGroup.medievalships.artillery"))
				.entries((context, entries) -> TentTypes.ARTILLERY.forEach(t -> entries.add(ITEMS.get(t))))
				.build());

		// the collision boxes follow the chunks: known while the tent's chunk is loaded, forgotten with it
		ServerBlockEntityEvents.BLOCK_ENTITY_LOAD.register((be, world) -> {
			if (be instanceof TentBlockEntity tent && tent.tentType() != null) {
				TentCollisions.add(world, be.getPos(), tent.tentType(), tent.quarter());
			}
		});
		ServerBlockEntityEvents.BLOCK_ENTITY_UNLOAD.register((be, world) -> {
			if (be instanceof TentBlockEntity) {
				TentCollisions.remove(world, be.getPos());
			}
		});
		ServerWorldEvents.UNLOAD.register((server, world) -> TentCollisions.clear(world));
		Seats.register(); // sitting on the props' seats (1.19.0): the seat entity, the sit request
		// the training areas' targets (1.19.0)
		fr.medievalships.training.TrainingTargets.register();
	}
}
