package fr.medievalships.network;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;

import fr.medievalships.MedievalShips;

/**
 * Client -> server (1.41.0): a click on a battlefield siege engine or ammunition stock, picked by the client against the
 * object's collision boxes and interaction zones ({@code SiegePicker}): the object's anchor, what was done ({@link #USE}: a
 * right click, {@link #SNEAK_USE}: Shift + right click, {@link #DROP}: lay the carried ammunition down at the point,
 * {@link #RELEASE}: let go of the engine one turns, Esc), the stock zone clicked (-1: the engine itself) and the point hit
 * (world). The server checks everything again ({@code SiegeEngines#handle}).
 */
public record SiegeInteractPayload(BlockPos anchor, int action, int zone, float x, float y, float z) implements CustomPayload {
	public static final int USE = 0, SNEAK_USE = 1, DROP = 2, RELEASE = 3;

	public static final CustomPayload.Id<SiegeInteractPayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "siege_interact"));

	public static final PacketCodec<RegistryByteBuf, SiegeInteractPayload> CODEC = PacketCodec.tuple(
			BlockPos.PACKET_CODEC, SiegeInteractPayload::anchor,
			PacketCodecs.VAR_INT, SiegeInteractPayload::action,
			PacketCodecs.VAR_INT, SiegeInteractPayload::zone,
			PacketCodecs.FLOAT, SiegeInteractPayload::x,
			PacketCodecs.FLOAT, SiegeInteractPayload::y,
			PacketCodecs.FLOAT, SiegeInteractPayload::z,
			SiegeInteractPayload::new);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
