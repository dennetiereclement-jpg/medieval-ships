package fr.medievalships.necro;

import java.util.Collection;
import java.util.EnumMap;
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
 * The necromantic decorations (1.36.0): their block entity type {@code medievalships:necro} (1.37.0: shared by the jungle
 * decorations, drawn and animated by the same renderer) and their creative tabs: "Décorations nécromantiques"
 * ({@code itemGroup.medievalships.necro}: every necromantic decoration in the order of {@link NecroTypes#ALL}, 160 since
 * 1.37.0; the three liquids' buckets join it) and, 1.37.0, one tab per variant ({@link #variantGroup}: "Décorations
 * nécromantiques – Nécrotique / – Sang / – Impie / – Spectral", ids {@code medievalships:necro_<variant>}, the forty
 * decorations of that variant; the necromantic vegetation adds its plants and soil to them through
 * {@code ItemGroupEvents.modifyEntriesEvent(Necro.variantGroup(v))}). Registered by {@code Tents.register} once their
 * blocks and items exist (the blocks and items are the props': {@code NecroBlock}, {@code TentItem}). Also the sound of
 * each decoration's block (bone, crystal, stone, wood, fungus...). No natural generation: they exist only where a player or
 * an admin puts them.
 */
public final class Necro {
	public static final Identifier ID = MedievalShips.id("necro");
	/** The tab "Décorations nécromantiques" (all of them, and the liquids' buckets). */
	public static final RegistryKey<ItemGroup> GROUP = RegistryKey.of(RegistryKeys.ITEM_GROUP, ID);
	/** The tabs of the four variants (1.37.0): {@code medievalships:necro_necrotique}, {@code necro_sang}, {@code necro_impie}, {@code necro_spectral}. */
	private static final Map<NecroTypes.Variant, RegistryKey<ItemGroup>> VARIANT_GROUPS = new EnumMap<>(NecroTypes.Variant.class);
	public static BlockEntityType<NecroBlockEntity> BLOCK_ENTITY;

	static {
		for (NecroTypes.Variant v : NecroTypes.Variant.values()) {
			VARIANT_GROUPS.put(v, RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id("necro_" + v.suffix())));
		}
	}

	private Necro() {
	}

	/**
	 * The tab of a variant (1.37.0): "Décorations nécromantiques – Sang" is {@code variantGroup(Variant.SANG)}, key
	 * {@code medievalships:necro_sang}. Its entries: the forty decorations of that variant, then whatever other features add
	 * to it ({@code ItemGroupEvents.modifyEntriesEvent}).
	 */
	public static RegistryKey<ItemGroup> variantGroup(NecroTypes.Variant v) {
		return VARIANT_GROUPS.get(v);
	}

	/** The block entity type of the decorations' anchor blocks (called by {@code Tents.register} with their blocks). */
	public static void registerBlockEntity(Collection<? extends Block> blocks) {
		BLOCK_ENTITY = Registry.register(Registries.BLOCK_ENTITY_TYPE, ID,
				FabricBlockEntityTypeBuilder.create(NecroBlockEntity::new, blocks.toArray(Block[]::new)).build());
	}

	/**
	 * The tab "Décorations nécromantiques" (every necromantic decoration, the necrotic giant skull as its icon), then the four
	 * tabs of the variants (each its forty, its giant skull as its icon).
	 */
	public static void registerGroup(Map<TentType, Item> items) {
		TentType icon = NecroTypes.get("crane_geant", NecroTypes.Variant.NECROTIQUE);
		Registry.register(Registries.ITEM_GROUP, GROUP, FabricItemGroup.builder()
				.icon(() -> new ItemStack(items.get(icon == null ? TentTypes.NECRO.get(0) : icon)))
				.displayName(Text.translatable("itemGroup.medievalships.necro"))
				.entries((context, entries) -> TentTypes.NECRO.forEach(t -> entries.add(items.get(t))))
				.build());
		for (NecroTypes.Variant v : NecroTypes.VARIANTS) {
			TentType skull = NecroTypes.get("crane_geant", v);
			java.util.List<TentType> mine = NecroTypes.ofVariant(v);
			Registry.register(Registries.ITEM_GROUP, variantGroup(v), FabricItemGroup.builder()
					.icon(() -> new ItemStack(items.get(skull == null ? mine.get(0) : skull)))
					.displayName(Text.translatable("itemGroup.medievalships.necro_" + v.suffix()))
					.entries((context, entries) -> mine.forEach(t -> entries.add(items.get(t))))
					.build());
		}
	}

	/** The sound of a decoration's block: bone for the bones, amethyst for the crystals, fungus, wood, candles or stone for the rest. */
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
			// 1.37.0: the wooden ones (cart, camp, signpost, crates, gallows, table), the candles
			case "charrette_brisee", "camp_abandonne", "panneau_funeraire", "caisses_eventrees", "potence", "table_necromantique" -> BlockSoundGroup.WOOD;
			case "groupement_bougies" -> BlockSoundGroup.CANDLE;
			default -> n.group() == 'b' ? BlockSoundGroup.BONE : BlockSoundGroup.DEEPSLATE;
		};
	}
}
