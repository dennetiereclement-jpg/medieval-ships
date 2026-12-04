package fr.medievalships.network;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;

import fr.medievalships.MedievalShips;

/**
 * Client -> server (1.41.0): the player right-clicked a functional part of a war tent — a bed ({@link #BED}) or the forge's
 * anvil ({@link #ANVIL}) — picked by the client's ray against the descriptor's boxes ({@code TentesPicker}); the tent's anchor
 * block and the part's index in its descriptor. The server checks everything again ({@code fr.medievalships.bataille.TentBeds},
 * {@code TentAnvil}).
 */
public record TenteUsePayload(BlockPos anchor, int kind, int index) implements CustomPayload {
	public static final int BED = 0, ANVIL = 1;
	public static final CustomPayload.Id<TenteUsePayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "tente_use"));

	public static final PacketCodec<RegistryByteBuf, TenteUsePayload> CODEC = PacketCodec.tuple(
			BlockPos.PACKET_CODEC, TenteUsePayload::anchor,
			PacketCodecs.VAR_INT, TenteUsePayload::kind,
			PacketCodecs.VAR_INT, TenteUsePayload::index,
			TenteUsePayload::new);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
