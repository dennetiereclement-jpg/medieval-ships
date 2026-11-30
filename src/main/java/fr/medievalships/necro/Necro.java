package fr.medievalships.necro;

import java.util.Collection;
import java.util.Map;

import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.fabricmc.fabric.api.object.builder.v1.block.entity.FabricBlockEntityTypeBuilder;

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
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.NecroTypes;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TentTypes;

/**
 * The necromantic decorations (1.36.0): their block entity type {@code medievalships:necro} and their creative tab
 * "Décorations nécromantiques" ({@code itemGroup.medievalships.necro}, the eighty items in the order of
 * {@link NecroTypes#ALL}), registered by {@code Tents.register} once their blocks and items exist (the blocks and items
 * are the props': {@code NecroBlock}, {@code TentItem}). Also the sound of each decoration's block (bone, crystal, stone,
 * wood, fungus). No natural generation: they exist only where a player or an admin puts them.
 */
public final class Necro {
	public static final Identifier ID = MedievalShips.id("necro");
	/** The tab "Décorations nécromantiques". */
	public static final RegistryKey<ItemGroup> GROUP = RegistryKey.of(RegistryKeys.ITEM_GROUP, ID);
	public static BlockEntityType<NecroBlockEntity> BLOCK_ENTITY;

	private Necro() {
	}

	/** The block entity type of the decorations' anchor blocks (called by {@code Tents.register} with their blocks). */
	public static void registerBlockEntity(Collection<? extends Block> blocks) {
		BLOCK_ENTITY = Registry.register(Registries.BLOCK_ENTITY_TYPE, ID,
				FabricBlockEntityTypeBuilder.create(NecroBlockEntity::new, blocks.toArray(Block[]::new)).build());
	}

	/** The tab "Décorations nécromantiques": the eighty items, the necrotic giant skull as its icon. */
	public static void registerGroup(Map<TentType, Item> items) {
		TentType icon = NecroTypes.get("crane_geant", NecroTypes.Variant.NECROTIQUE);
		Registry.register(Registries.ITEM_GROUP, GROUP, FabricItemGroup.builder()
				.icon(() -> new ItemStack(items.get(icon == null ? TentTypes.NECRO.get(0) : icon)))
				.displayName(Text.translatable("itemGroup.medievalships.necro"))
				.entries((context, entries) -> TentTypes.NECRO.forEach(t -> entries.add(items.get(t))))
				.build());
	}

	/** The sound of a decoration's block: bone for the bones, amethyst for the crystals, fungus, wood or stone for the rest. */
	public static BlockSoundGroup sounds(TentType type) {
		NecroTypes.Name n = NecroTypes.nameOf(type);
		if (n == null) {
			return BlockSoundGroup.STONE;
		}
		return switch (n.key()) {
			case "cristal_geant", "amas_cristaux", "cristaux_flottants" -> BlockSoundGroup.AMETHYST_BLOCK;
			case "champignons", "plante" -> BlockSoundGroup.FUNGUS;
			case "oeufs" -> BlockSoundGroup.FROGSPAWN;
			case "racines", "arbre_mort" -> BlockSoundGroup.NETHER_STEM;
			default -> n.group() == 'b' ? BlockSoundGroup.BONE : BlockSoundGroup.DEEPSLATE;
		};
	}
}
