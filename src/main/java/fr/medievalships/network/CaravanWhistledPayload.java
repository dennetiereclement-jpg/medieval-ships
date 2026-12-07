package fr.medievalships.network;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;

/**
 * Server -> clients (1.44.0): a player whistled for his caravan (his entity id and the whistle's variant): each client near
 * by plays the whistle from his mouth and raises his hand to it ({@code CaravanAmbianceClient}).
 */
public record CaravanWhistledPayload(int entityId, int variant) implements CustomPayload {
	public static final CustomPayload.Id<CaravanWhistledPayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "caravan_whistled"));
	public static final PacketCodec<RegistryByteBuf, CaravanWhistledPayload> CODEC = PacketCodec.tuple(
			PacketCodecs.VAR_INT, CaravanWhistledPayload::entityId,
			PacketCodecs.VAR_INT, CaravanWhistledPayload::variant,
			CaravanWhistledPayload::new);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
