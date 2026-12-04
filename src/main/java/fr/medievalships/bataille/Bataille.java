package fr.medievalships.bataille;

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
import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TentTypes;

/**
 * The battlefield decorations (1.39.0; 1.40.0, the siege): their creative tab « Décorations — Champ de bataille »
 * ({@code medievalships:bataille}, the 195 items in the order of {@link BatailleTypes#ALL}: series 1 then series 2, each its
 * twenty decorations then its ten modular elements, each coloured one followed by its colours: red, blue, green, beige,
 * black, white) and the sound of each one's block (wood, stone, cloth, metal, gravel). Their blocks are {@code NecroBlock}s with the necromantic decorations' block entity type
 * ({@code medievalships:necro}), renderer and client effects, registered by {@code Tents.register}. No natural generation:
 * they exist only where a player or an admin puts them.
 */
public final class Bataille {
	public static final Identifier ID = MedievalShips.id("bataille");
	/** The tab « Décorations — Champ de bataille ». */
	public static final RegistryKey<ItemGroup> GROUP = RegistryKey.of(RegistryKeys.ITEM_GROUP, ID);

	private Bataille() {
	}

	/**
	 * The tab « Décorations — Champ de bataille »: the 195 items, the red battle banner as its icon; 1.41.0: then the
	 * ballista's damaged and under-construction states (the carried ammunitions' models are not in it: never placed).
	 */
	public static void registerGroup(Map<TentType, Item> items) {
		TentType icon = BatailleTypes.get("banniere_bataille");
		Registry.register(Registries.ITEM_GROUP, GROUP, FabricItemGroup.builder()
				.icon(() -> new ItemStack(items.get(icon == null ? TentTypes.BATAILLE.get(0) : icon)))
				.displayName(Text.translatable("itemGroup.medievalships.bataille"))
				.entries((context, entries) -> TentTypes.BATAILLE.stream().filter(t -> !BatailleTypes.isAmmo(t)).forEach(t -> entries.add(items.get(t))))
				.build());
	}

	/**
	 * The sound of an object's block: cloth for the tents, canvas and banner, metal for the shield, sword and helmet, gravel
	 * for the graves, stone for the ruins and rubble, wood for the rest (carts, stakes, tower, crates, beams, fires). 1.40.0:
	 * cloth for the great tents, the victory flag and the rope spool, stone for the stone balls, the siege wall, the fortress
	 * gate and the field forge, wood for the engines, towers, palisades, scaffolding and the rest.
	 */
	public static BlockSoundGroup sounds(TentType type) {
		if (fr.medievalships.core.TenteTypes.contains(type)) {
			return BlockSoundGroup.WOOL; // 1.41.0: the war tents, cloth
		}
		BatailleTypes.Name n = BatailleTypes.nameOf(type);
		if (n == null) {
			return BlockSoundGroup.WOOD;
		}
		return switch (n.key()) {
			case "tente_dechiree", "toile_dechiree", "banniere_bataille" -> BlockSoundGroup.WOOL;
			// 1.40.0, the siege
			case "tente_officier", "tente_arsenal", "drapeau_victoire", "bobine_corde" -> BlockSoundGroup.WOOL;
			case "grand_boulet", "tas_boulets", "mur_siege", "porte_forteresse", "forge_campagne" -> BlockSoundGroup.STONE;
			// 1.41.0: the carried stone ball's model
			case "munition_boulet" -> BlockSoundGroup.STONE;
			case "bouclier", "epee_plantee", "casque" -> BlockSoundGroup.METAL;
			case "tombe_soldat", "fosse_commune" -> BlockSoundGroup.GRAVEL;
			case "ruine_batiment", "entree_ruine", "mur_effondre", "tas_gravats" -> BlockSoundGroup.STONE;
			default -> BlockSoundGroup.WOOD;
		};
	}
}
