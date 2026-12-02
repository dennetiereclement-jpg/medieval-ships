package fr.medievalships.vegetation;

import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;

import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.MapColor;
import net.minecraft.block.piston.PistonBehavior;
import net.minecraft.item.BlockItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemGroups;
import net.minecraft.item.Items;
import net.minecraft.item.TallBlockItem;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.registry.tag.TagKey;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.util.shape.VoxelShape;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.VegetationSettings;
import fr.medievalships.core.VegetationTypes;
import fr.medievalships.core.VegetationTypes.Model;
import fr.medievalships.core.VegetationTypes.Plant;
import fr.medievalships.core.VegetationTypes.Variant;
import fr.medievalships.data.ConfigManager;

/**
 * The necromantic vegetation (1.37.0): the forty plants ({@link VegetationTypes#PLANTS}, {@link NecroPlantBlock} and, for the
 * tall grass, {@link NecroTallPlantBlock}) and the four soils (plain full blocks, mined with a shovel), their items, and their
 * places in the creative tabs: each variant's ten plants and soil in that variant's tab of necromantic decorations
 * ({@code medievalships:necro_<variant>}, whenever that tab is registered: the event only fires for an existing tab), and the
 * forty-four in the vanilla tab "Natural Blocks" (the plants after the dead bush, the soils after the rooted dirt).
 *
 * <p>Real blocks with simple states (none, or {@code half} for the tall grass), so the building tools (Axiom, WorldEdit) place
 * them like any vanilla block, in patterns of thousands. No natural generation, no spreading, no random tick, no block entity;
 * the models, textures, loot tables and tags are resources ({@code tools/vegetation/generate_vegetation.py}).
 */
public final class Vegetation {
	/** The blocks a necromantic plant stands on: dirt, stone, sand, gravel, the nether's soils, the four soils of the mod... */
	public static final TagKey<Block> SOIL = TagKey.of(RegistryKeys.BLOCK, MedievalShips.id("sol_vegetation_necromantique"));

	private static final Map<Plant, Block> PLANT_BLOCKS = new LinkedHashMap<>();
	private static final Map<Plant, Item> PLANT_ITEMS = new LinkedHashMap<>();
	private static final Map<Variant, Block> SOIL_BLOCKS = new EnumMap<>(Variant.class);
	private static final Map<Variant, Item> SOIL_ITEMS = new EnumMap<>(Variant.class);

	private Vegetation() {
	}

	public static Block block(Plant plant) {
		return PLANT_BLOCKS.get(plant);
	}

	public static Item item(Plant plant) {
		return PLANT_ITEMS.get(plant);
	}

	public static Block soil(Variant variant) {
		return SOIL_BLOCKS.get(variant);
	}

	public static Item soilItem(Variant variant) {
		return SOIL_ITEMS.get(variant);
	}

	/** The forty plant blocks, in the order of {@link VegetationTypes#PLANTS}. */
	public static List<Block> plantBlocks() {
		return Collections.unmodifiableList(new ArrayList<>(PLANT_BLOCKS.values()));
	}

	/** The four soil blocks. */
	public static List<Block> soilBlocks() {
		return Collections.unmodifiableList(new ArrayList<>(SOIL_BLOCKS.values()));
	}

	/** This client's settings ({@code "server": {"vegetation": ...}} of its own config file). */
	public static VegetationSettings settings() {
		VegetationSettings s = ConfigManager.server().vegetation;
		return s == null ? new VegetationSettings() : s;
	}

	/** The tab of a variant's necromantic decorations ({@code medievalships:necro_<variant>}). */
	public static RegistryKey<ItemGroup> tab(Variant variant) {
		return RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id(variant.tabPath()));
	}

	public static void register() {
		for (Plant plant : VegetationTypes.PLANTS) {
			RegistryKey<Block> blockKey = RegistryKey.of(RegistryKeys.BLOCK, MedievalShips.id(plant.id()));
			Model model = plant.model();
			// the settings of vanilla grass: no collision, broken at once, destroyed by a piston; never burnt by lava
			AbstractBlock.Settings settings = AbstractBlock.Settings.create().registryKey(blockKey).mapColor(plantColour(plant.variant()))
					.noCollision().breakInstantly().sounds(sounds(model)).pistonBehavior(PistonBehavior.DESTROY);
			if (model.form() != VegetationTypes.Form.FLAT) {
				// a random horizontal shift of the model, as for vanilla grass, so that a field does not show the block grid
				settings.offset(AbstractBlock.OffsetType.XZ);
			}
			if (model.replaceable()) {
				settings.replaceable();
			}
			Block block = model.form() == VegetationTypes.Form.DOUBLE ? new NecroTallPlantBlock(plant, settings) : new NecroPlantBlock(plant, settings);
			PLANT_BLOCKS.put(plant, Registry.register(Registries.BLOCK, blockKey, block));

			RegistryKey<Item> itemKey = RegistryKey.of(RegistryKeys.ITEM, MedievalShips.id(plant.id()));
			Item.Settings itemSettings = new Item.Settings().registryKey(itemKey).useBlockPrefixedTranslationKey();
			BlockItem item = model.form() == VegetationTypes.Form.DOUBLE ? new TallBlockItem(block, itemSettings) : new BlockItem(block, itemSettings);
			PLANT_ITEMS.put(plant, registerBlockItem(itemKey, item));
		}
		for (Variant variant : Variant.values()) {
			RegistryKey<Block> blockKey = RegistryKey.of(RegistryKeys.BLOCK, MedievalShips.id(variant.soilId()));
			// a soil like vanilla dirt (mined with a shovel), with the sound of its rot
			AbstractBlock.Settings settings = AbstractBlock.Settings.create().registryKey(blockKey).mapColor(soilColour(variant))
					.strength(0.5f).sounds(soilSounds(variant));
			Block block = Registry.register(Registries.BLOCK, blockKey, new Block(settings));
			SOIL_BLOCKS.put(variant, block);
			RegistryKey<Item> itemKey = RegistryKey.of(RegistryKeys.ITEM, MedievalShips.id(variant.soilId()));
			SOIL_ITEMS.put(variant, registerBlockItem(itemKey, new BlockItem(block, new Item.Settings().registryKey(itemKey).useBlockPrefixedTranslationKey())));
		}

		// the tab of each variant (registered by the necromantic decorations): its ten plants, then its soil
		for (Variant variant : Variant.values()) {
			List<Item> items = new ArrayList<>();
			for (Plant plant : VegetationTypes.plants(variant)) {
				items.add(PLANT_ITEMS.get(plant));
			}
			items.add(SOIL_ITEMS.get(variant));
			ItemGroupEvents.modifyEntriesEvent(tab(variant)).register(entries -> items.forEach(entries::add));
		}
		// the vanilla tab "Natural Blocks": the soils after the rooted dirt, the plants after the dead bush
		Item[] plants = PLANT_ITEMS.values().toArray(Item[]::new);
		Item[] soils = SOIL_ITEMS.values().toArray(Item[]::new);
		ItemGroupEvents.modifyEntriesEvent(ItemGroups.NATURAL).register(entries -> {
			entries.addAfter(Items.ROOTED_DIRT, soils);
			entries.addAfter(Items.DEAD_BUSH, plants);
		});
	}

	/** Registers a block item and puts it in the block-to-item table (the pick-block key, a block's own item). */
	private static Item registerBlockItem(RegistryKey<Item> key, BlockItem item) {
		Item registered = Registry.register(Registries.ITEM, key, item);
		item.appendBlocks(Item.BLOCK_ITEMS, registered);
		return registered;
	}

	/** The outline of a model (pixels): centred, its width and height; the upper half of the tall grass one pixel lower. */
	static VoxelShape outline(Model model, boolean upper) {
		double half = model.outlineWidth() / 2.0;
		double height = upper ? model.outlineHeight() - 1 : model.outlineHeight();
		return Block.createCuboidShape(8 - half, 0, 8 - half, 8 + half, Math.max(1, height), 8 + half);
	}

	private static BlockSoundGroup sounds(Model model) {
		return switch (model) {
			case PLANTE_EPINEUSE, RONCES_CORROMPUES -> BlockSoundGroup.SWEET_BERRY_BUSH;
			case RACINES_RAMPANTES -> BlockSoundGroup.HANGING_ROOTS;
			case BUISSON_MORT -> BlockSoundGroup.NETHER_SPROUTS;
			default -> BlockSoundGroup.GRASS;
		};
	}

	private static BlockSoundGroup soilSounds(Variant variant) {
		return switch (variant) {
			case SANG -> BlockSoundGroup.ROOTED_DIRT;
			case IMPIE -> BlockSoundGroup.MUD;
			case NECROTIQUE -> BlockSoundGroup.GRAVEL;
			case SPECTRAL -> BlockSoundGroup.SOUL_SOIL;
		};
	}

	private static MapColor plantColour(Variant variant) {
		return switch (variant) {
			case SANG -> MapColor.DARK_RED;
			case IMPIE -> MapColor.DARK_GREEN;
			case NECROTIQUE -> MapColor.PURPLE;
			case SPECTRAL -> MapColor.CYAN;
		};
	}

	private static MapColor soilColour(Variant variant) {
		return switch (variant) {
			case SANG -> MapColor.TERRACOTTA_RED;
			case IMPIE -> MapColor.TERRACOTTA_GREEN;
			case NECROTIQUE -> MapColor.TERRACOTTA_PURPLE;
			case SPECTRAL -> MapColor.TERRACOTTA_CYAN;
		};
	}
}
