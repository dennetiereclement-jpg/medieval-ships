package fr.medievalships.network;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;

/**
 * Client -> server (1.49.2, équipe B): the player right-clicked a piece of a caravan's camp (the cot, a stool, a log by the
 * fire, a barrel, the pot): the caravan's entity and the piece's index in its furniture. The client picked it against the
 * pieces' boxes ({@code CampPicker}); the server checks everything again before doing anything
 * ({@link fr.medievalships.caravan.CaravanBivouac}).
 */
public record CampUsePayload(int entity, int prop) implements CustomPayload {
	public static final CustomPayload.Id<CampUsePayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "camp_use"));

	public static final PacketCodec<RegistryByteBuf, CampUsePayload> CODEC = PacketCodec.tuple(
			PacketCodecs.VAR_INT, CampUsePayload::entity,
			PacketCodecs.VAR_INT, CampUsePayload::prop,
			CampUsePayload::new);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
