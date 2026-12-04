package fr.medievalships.network;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import net.minecraft.network.RegistryByteBuf;
import net.minecraft.network.codec.PacketCodec;
import net.minecraft.network.codec.PacketCodecs;
import net.minecraft.network.packet.CustomPayload;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.TentesSettings;
import fr.medievalships.data.ConfigManager;

/**
 * Server -> client (1.41.0): the items the arsenal's slots show, by category ({@code "tentes": {"arsenalItems"}} of the
 * server's config), so that a client draws the items of the server's own mods. Sent at login and whenever the server's
 * config is reloaded. Two parallel lists: the categories and, for each, its item ids joined by commas.
 */
public record TentesConfigPayload(List<String> categories, List<String> items) implements CustomPayload {
	public static final CustomPayload.Id<TentesConfigPayload> ID = new CustomPayload.Id<>(Identifier.of(MedievalShips.MOD_ID, "tentes_config"));

	public static final PacketCodec<RegistryByteBuf, TentesConfigPayload> CODEC = PacketCodec.tuple(
			PacketCodecs.STRING.collect(PacketCodecs.toList()), TentesConfigPayload::categories,
			PacketCodecs.STRING.collect(PacketCodecs.toList()), TentesConfigPayload::items,
			TentesConfigPayload::new);

	/** The payload of this server's config. */
	public static TentesConfigPayload current() {
		TentesSettings s = ConfigManager.server().tentes;
		List<String> cats = new ArrayList<>(), items = new ArrayList<>();
		for (Map.Entry<String, List<String>> e : s.arsenalItems.entrySet()) {
			cats.add(e.getKey());
			items.add(String.join(",", e.getValue()));
		}
		return new TentesConfigPayload(cats, items);
	}

	/** Back to the map (category -> item ids). */
	public Map<String, List<String>> arsenal() {
		Map<String, List<String>> m = new LinkedHashMap<>();
		for (int i = 0; i < Math.min(categories.size(), items.size()); i++) {
			List<String> ids = new ArrayList<>();
			for (String s : items.get(i).split(",")) {
				if (!s.isBlank()) {
					ids.add(s.trim());
				}
			}
			m.put(categories.get(i), List.copyOf(ids));
		}
		return m;
	}

	@Override
	public Id<? extends CustomPayload> getId() {
		return ID;
	}
}
