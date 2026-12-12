package fr.medievalships.network;

import java.util.List;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;

/**
 * 1.50.0 (équipe F) : serveur -> client, les fiches des montures telles que le serveur les a lues (ses packs de données
 * compris) : leurs ids et leurs textes JSON, envoyés à la connexion et après un {@code /reload}.
 */
public record MontureFichesPayload(List<String> ids, List<String> jsons) implements CustomPayload {
	public static final CustomPayload.Id<MontureFichesPayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "monture_fiches"));
	public static final PacketCodec<RegistryByteBuf, MontureFichesPayload> CODEC = PacketCodec.tuple(
			PacketCodecs.STRING.collect(PacketCodecs.toList()), MontureFichesPayload::ids,
			PacketCodecs.STRING.collect(PacketCodecs.toList()), MontureFichesPayload::jsons,
			MontureFichesPayload::new);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
