package fr.medievalships.caravan;

import java.util.UUID;

import java.util.Locale;

import net.minecraft.server.MinecraftServer;
import net.minecraft.text.MutableText;
import net.minecraft.text.Text;

import fr.medievalships.core.caravan.HorseCoat;

/**
 * The coat each owner chose for his horse (1.44.0, server): saved with his other caravan data ({@link CaravanData}), given
 * to each caravan he summons and changed at once on those he has out (synced to every client near by, who draws it on
 * whichever horse is there, {@link HorseCoat}).
 */
public final class CaravanCoats {
	private CaravanCoats() {
	}

	public static HorseCoat.Choice get(MinecraftServer server, UUID owner) {
		return CaravanData.get(server).coat(owner);
	}

	/** "bai, balzanes et liste" in the reader's language (French when the client has not the mod's language files). */
	public static MutableText describe(HorseCoat.Choice c) {
		HorseCoat.Choice choice = c == null ? HorseCoat.Choice.DEFAULT : c;
		MutableText t = choice.robe() == null
				? Text.translatableWithFallback("medievalships.caravane.robe.nom.defaut", "celle de chaque caravane")
				: Text.translatableWithFallback("medievalships.caravane.robe.nom." + choice.robe().id(), choice.robe().nameFr().toLowerCase(Locale.ROOT));
		if (choice.marks() != HorseCoat.Marks.AUCUNE) {
			t = t.append(", ").append(Text.translatableWithFallback("medievalships.caravane.robe.marques." + choice.marks().id(),
					choice.marks().nameFr().toLowerCase(Locale.ROOT)));
		}
		return t;
	}

	/** Saves an owner's choice and shows it on his caravans out now. */
	public static void set(MinecraftServer server, UUID owner, HorseCoat.Choice choice) {
		HorseCoat.Choice c = choice == null ? HorseCoat.Choice.DEFAULT : choice;
		CaravanData.get(server).setCoat(owner, c);
		for (CaravanEntity e : CaravanManager.all()) {
			if (owner.equals(e.owner())) {
				e.setCoat(c);
			}
		}
	}
}
