package fr.medievalships.jungle;

import java.util.Map;

import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;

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
import fr.medievalships.core.JungleTypes;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TentTypes;

/**
 * The jungle decorations (1.37.0): their creative tab "Décorations de jungle" ({@code medievalships:jungle}, the twenty
 * items in the order of {@link JungleTypes#ALL}) and the sound of each one's block (wood, stone, cloth, lantern). Their
 * blocks are {@code NecroBlock}s with the necromantic decorations' block entity type ({@code medievalships:necro}),
 * renderer and client effects, registered by {@code Tents.register}. No natural generation: they exist only where a player
 * or an admin puts them.
 */
public final class Jungle {
	public static final Identifier ID = MedievalShips.id("jungle");
	/** The tab "Décorations de jungle". */
	public static final RegistryKey<ItemGroup> GROUP = RegistryKey.of(RegistryKeys.ITEM_GROUP, ID);

	private Jungle() {
	}

	/** The tab "Décorations de jungle": the twenty items, the mossy statue as its icon. */
	public static void registerGroup(Map<TentType, Item> items) {
		TentType icon = JungleTypes.get("statue_moussue");
		Registry.register(Registries.ITEM_GROUP, GROUP, FabricItemGroup.builder()
				.icon(() -> new ItemStack(items.get(icon == null ? TentTypes.JUNGLE.get(0) : icon)))
				.displayName(Text.translatable("itemGroup.medievalships.jungle"))
				.entries((context, entries) -> TentTypes.JUNGLE.forEach(t -> entries.add(items.get(t))))
				.build());
	}

	/** The sound of a decoration's block: wood for the camps, crates, bridge and platform, stone for the ruins, wool for the cloth. */
	public static BlockSoundGroup sounds(TentType type) {
		JungleTypes.Name n = JungleTypes.nameOf(type);
		if (n == null) {
			return BlockSoundGroup.WOOD;
		}
		return switch (n.key()) {
			case "statue_moussue", "arche_ruinee", "colonne_brisee", "autel_sacrificiel", "disque_ancien", "statue_serpent", "arche_naturelle",
					"bassin_ancien" -> BlockSoundGroup.STONE;
			case "bannieres_rituelles", "epave_tente" -> BlockSoundGroup.WOOL;
			case "lanternes_suspendues" -> BlockSoundGroup.LANTERN;
			default -> BlockSoundGroup.WOOD;
		};
	}
}
