package fr.medievalships.network;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;

/**
 * Client -> server (1.44.0): the player pressed the key "Appeler ma caravane". It carries nothing: the server decides
 * everything (the delay between two whistles, his caravan, its world, its distance, its driver) in
 * {@link fr.medievalships.caravan.CaravanWhistle#whistle}.
 */
public record CaravanWhistlePayload() implements CustomPayload {
	public static final CustomPayload.Id<CaravanWhistlePayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "caravan_whistle"));
	public static final CaravanWhistlePayload INSTANCE = new CaravanWhistlePayload();
	public static final PacketCodec<RegistryByteBuf, CaravanWhistlePayload> CODEC = PacketCodec.unit(INSTANCE);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
