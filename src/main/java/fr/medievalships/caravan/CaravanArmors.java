package fr.medievalships.caravan;

import java.util.UUID;

import net.minecraft.server.MinecraftServer;
import net.minecraft.text.MutableText;
import net.minecraft.text.Text;

import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseArmorStyle;
import fr.medievalships.data.ConfigManager;

/**
 * The armour each owner chose for his horse (1.48.0, team C, server): {@code /caravane armure}. Saved with his other caravan
 * data ({@link CaravanData#armor}), given to each caravan he summons and changed at once on those he has out (synced to
 * every client near by, who draws that barding on whichever horse is there, {@link HorseArmorStyle}). With the setting
 * {@code caravanes.armorChoice} off, every horse wears its caravan's own barding (the choices stay saved).
 */
public final class CaravanArmors {
	private CaravanArmors() {
	}

	/** The armour an owner's horses wear now: his choice, automatic when the server does not allow choosing. */
	public static HorseArmorStyle.Choice get(MinecraftServer server, UUID owner) {
		if (!ConfigManager.server().caravanes.armorChoice) {
			return HorseArmorStyle.Choice.AUTO;
		}
		return CaravanData.get(server).armor(owner);
	}

	/** "Barde royale", "aucune armure", "celle de chaque caravane" in the reader's language (French without the mod's files). */
	public static MutableText describe(HorseArmorStyle.Choice c) {
		HorseArmorStyle.Choice choice = c == null ? HorseArmorStyle.Choice.AUTO : c;
		return Text.translatableWithFallback(HorseArmorStyle.nameKey(choice), HorseArmorStyle.describeFr(choice));
	}

	/** The ten styles, "royale (Barde royale), guerrier (...)" in the reader's language, then auto and aucune. */
	public static MutableText list() {
		MutableText t = Text.empty();
		for (CaravanType type : CaravanType.ALL) {
			HorseArmorStyle.Choice c = HorseArmorStyle.Choice.of(type);
			t.append(Text.literal(type.id() + " (")).append(describe(c)).append(Text.literal("), "));
		}
		t.append(Text.literal(HorseArmorStyle.AUTO + " (")).append(describe(HorseArmorStyle.Choice.AUTO)).append(Text.literal("), "));
		t.append(Text.literal(HorseArmorStyle.NONE + " (")).append(describe(HorseArmorStyle.Choice.NONE)).append(Text.literal(")"));
		return t;
	}

	/** Saves an owner's choice and shows it on his caravans out now; false when it did not change. */
	public static boolean set(MinecraftServer server, UUID owner, HorseArmorStyle.Choice choice) {
		HorseArmorStyle.Choice c = choice == null ? HorseArmorStyle.Choice.AUTO : choice;
		boolean changed = CaravanData.get(server).setArmor(owner, c);
		HorseArmorStyle.Choice shown = get(server, owner);
		for (CaravanEntity e : CaravanManager.all()) {
			if (owner.equals(e.owner())) {
				e.showArmor148(shown);
			}
		}
		return changed;
	}
}
