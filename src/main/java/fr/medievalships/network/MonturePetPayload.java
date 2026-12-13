package fr.medievalships.network;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;

/**
 * 1.51.0 (équipe Z) : client -> serveur, le conducteur d'une monture a pressé la touche « Flatter le cheval » (la même que
 * pour la caravane). Rien dedans : le serveur décide de tout (sa monture, qu'il la conduit, le délai entre deux caresses) dans
 * {@link fr.medievalships.monture.MontureVies#pet}.
 */
public record MonturePetPayload() implements CustomPayload {
	public static final CustomPayload.Id<MonturePetPayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "monture_pet"));
	public static final MonturePetPayload INSTANCE = new MonturePetPayload();
	public static final PacketCodec<RegistryByteBuf, MonturePetPayload> CODEC = PacketCodec.unit(INSTANCE);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
