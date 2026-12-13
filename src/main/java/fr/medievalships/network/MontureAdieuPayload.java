package fr.medievalships.network;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;

/**
 * 1.51.0 (équipe Z) : serveur -> clients qui la voient, une monture renvoyée : sa fiche et sa place, pour sa voix d'adieu
 * (l'entité est déjà partie quand le client l'apprend).
 */
public record MontureAdieuPayload(String fiche, double x, double y, double z) implements CustomPayload {
	public static final CustomPayload.Id<MontureAdieuPayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "monture_adieu"));
	public static final PacketCodec<RegistryByteBuf, MontureAdieuPayload> CODEC = PacketCodec.tuple(
			PacketCodecs.STRING, MontureAdieuPayload::fiche,
			PacketCodecs.DOUBLE, MontureAdieuPayload::x,
			PacketCodecs.DOUBLE, MontureAdieuPayload::y,
			PacketCodecs.DOUBLE, MontureAdieuPayload::z,
			MontureAdieuPayload::new);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
