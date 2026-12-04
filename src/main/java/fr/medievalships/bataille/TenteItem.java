package fr.medievalships.bataille;

import net.minecraft.item.ItemStack;
import net.minecraft.text.Text;

import fr.medievalships.core.TenteTypes;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentItem;

/**
 * The item of a war tent of a faction slot (1.41.0): a {@link TentItem} (same placement) whose name is made of the tent's
 * pattern and the faction's name, both translated by the client — « Tente médicale intacte (%s) » with
 * {@code medievalships.faction.faction<n>} — so that a resource pack renaming the factions (its lang file) renames the
 * tents too, without recompiling.
 */
public class TenteItem extends TentItem {
	private final TenteTypes.Look look;

	public TenteItem(TentBlock block, Settings settings, TenteTypes.Look look) {
		super(block, settings);
		this.look = look;
	}

	@Override
	public Text getName(ItemStack stack) {
		TenteTypes.Kind k = look.kind();
		TenteTypes.State s = look.state();
		int slot = look.variant().slot();
		String pattern = k.french() + " " + s.french() + " (%s)";
		return Text.translatableWithFallback(TenteTypes.factionPatternKey(k, s), Character.toUpperCase(pattern.charAt(0)) + pattern.substring(1),
				Text.translatableWithFallback(TenteTypes.factionNameKey(slot), "Faction " + slot));
	}
}
