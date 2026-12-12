package fr.medievalships.network;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;

/**
 * 1.50.0 (équipe F) : client -> serveur, une action du journal des montures : {@link #OPEN} (la touche : le journal, s'il
 * vous plaît), {@link #SUMMON} (invoquer la monture {@code id}, qui doit être acquise) ou {@link #DISMISS} (renvoyer la
 * monture active).
 */
public record MontureActionPayload(int action, String id) implements CustomPayload {
	public static final int OPEN = 0, SUMMON = 1, DISMISS = 2;
	public static final CustomPayload.Id<MontureActionPayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "monture_action"));
	public static final PacketCodec<RegistryByteBuf, MontureActionPayload> CODEC = PacketCodec.tuple(
			PacketCodecs.VAR_INT, MontureActionPayload::action,
			PacketCodecs.STRING, MontureActionPayload::id,
			MontureActionPayload::new);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
