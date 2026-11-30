package fr.medievalships.fluid;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.NecroFluidSettings;
import fr.medievalships.data.ConfigManager;

/**
 * Server -> client (1.36.0): the server's particles and sounds switches of the necromantic liquids, packed as
 * {@link NecroFluidSettings#clientFlags}, sent when a player joins and after {@code /ship reload}. A client shows a
 * liquid's particles (plays its sounds) when both its own config and the server allow it.
 */
public record FluidConfigPayload(int flags) implements CustomPayload {
	public static final CustomPayload.Id<FluidConfigPayload> ID = new CustomPayload.Id<>(MedievalShips.id("liquids_config"));
	public static final PacketCodec<RegistryByteBuf, FluidConfigPayload> CODEC = PacketCodec.tuple(
			PacketCodecs.VAR_INT, FluidConfigPayload::flags,
			FluidConfigPayload::new);

	/** This server's switches. */
	public static FluidConfigPayload current() {
		return new FluidConfigPayload(ConfigManager.liquids().clientFlags());
	}

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
