package fr.medievalships.network;

import java.util.List;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;

/**
 * 1.51.0 (équipe Z) : serveur -> client, le lien du joueur avec chacune de ses montures (le journal en montre les cœurs et
 * le nom) : une entrée par monture, {@code id}, le niveau (cœurs pleins plus la part du suivant, 0..5) et le nom donné, séparés
 * par {@link #SEP}. Envoyé à la connexion et à chaque changement.
 */
public record MontureLiensPayload(List<String> entries) implements CustomPayload {
	public static final char SEP = '\u001f';
	public static final CustomPayload.Id<MontureLiensPayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "monture_liens"));
	public static final PacketCodec<RegistryByteBuf, MontureLiensPayload> CODEC = PacketCodec.tuple(
			PacketCodecs.STRING.collect(PacketCodecs.toList()), MontureLiensPayload::entries,
			MontureLiensPayload::new);

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
