package fr.medievalships.network;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;

/**
 * Client -> server (1.46.0, team A): the driver pressed the key "Flatter le cheval". It carries nothing: the server decides
 * everything (his caravan, that he drives it, the delay between two strokes) in {@link fr.medievalships.caravan.CaravanBond#pet}.
 */
public record CaravanPetPayload() implements CustomPayload {
	public static final CustomPayload.Id<CaravanPetPayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "caravan_pet"));
	public static final CaravanPetPayload INSTANCE = new CaravanPetPayload();
	public static final PacketCodec<RegistryByteBuf, CaravanPetPayload> CODEC = PacketCodec.unit(INSTANCE);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
