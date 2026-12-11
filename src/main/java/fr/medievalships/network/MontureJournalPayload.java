package fr.medievalships.network;

import java.util.List;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;

/**
 * 1.50.0 (équipe F) : serveur -> client, le journal des montures du joueur : les montures qu'il a acquises (dans l'ordre),
 * celle qui est active ({@code ""} : aucune), et s'il faut ouvrir l'écran ({@code /monture}, la touche) ou seulement le
 * mettre à jour.
 */
public record MontureJournalPayload(List<String> owned, String active, boolean open) implements CustomPayload {
	public static final CustomPayload.Id<MontureJournalPayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "monture_journal"));
	public static final PacketCodec<RegistryByteBuf, MontureJournalPayload> CODEC = PacketCodec.tuple(
			PacketCodecs.STRING.collect(PacketCodecs.toList()), MontureJournalPayload::owned,
			PacketCodecs.STRING, MontureJournalPayload::active,
			PacketCodecs.BOOLEAN, MontureJournalPayload::open,
			MontureJournalPayload::new);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
