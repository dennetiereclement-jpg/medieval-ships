package fr.medievalships.wreck;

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
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TentTypes;
import fr.medievalships.core.WreckTypes;

/**
 * The ship wrecks (1.38.0): their block entity type {@code medievalships:wreck} and their creative tab "Épaves de navires"
 * ({@code medievalships:wrecks}: the 142 items ship by ship, each ship's seven variants in a row, then the two ghost ships'
 * wrecks). Registered by {@code Tents.register} once their blocks ({@link WreckBlock}) and items ({@code TentItem}) exist.
 * No natural generation: a wreck exists only where a player or an admin puts it.
 */
public final class Wrecks {
	public static final Identifier ID = MedievalShips.id("wreck");
	/** The tab "Épaves de navires". */
	public static final RegistryKey<ItemGroup> GROUP = RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id("wrecks"));
	public static BlockEntityType<WreckBlockEntity> BLOCK_ENTITY;

	private Wrecks() {
	}

	/** The block entity type of the wrecks' anchor blocks (called by {@code Tents.register} with their blocks). */
	public static void registerBlockEntity(Collection<? extends Block> blocks) {
		BLOCK_ENTITY = Registry.register(Registries.BLOCK_ENTITY_TYPE, ID,
				FabricBlockEntityTypeBuilder.create(WreckBlockEntity::new, blocks.toArray(Block[]::new)).build());
	}

	/** The tab "Épaves de navires": the 142 items in the order of {@link WreckTypes#ALL}, the classic galleon's wreck as its icon. */
	public static void registerGroup(Map<TentType, Item> items) {
		TentType icon = WreckTypes.get("galleon", WreckTypes.Variant.CLASSIQUE);
		Registry.register(Registries.ITEM_GROUP, GROUP, FabricItemGroup.builder()
				.icon(() -> new ItemStack(items.get(icon == null ? TentTypes.WRECKS.get(0) : icon)))
				.displayName(Text.translatable("itemGroup.medievalships.wrecks"))
				.entries((context, entries) -> TentTypes.WRECKS.forEach(t -> entries.add(items.get(t))))
				.build());
	}
}
