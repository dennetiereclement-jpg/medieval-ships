package fr.medievalships.caravan;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.mojang.serialization.Codec;

import net.minecraft.server.MinecraftServer;
import net.minecraft.world.PersistentState;
import net.minecraft.world.PersistentStateType;

import fr.medievalships.MedievalShips;

/**
 * The players each owner lets into his caravan ({@code /caravane autoriser <joueur>}, 1.42.0), kept in the overworld's
 * {@code data/medievalships_caravanes.dat} (plain JSON inside, like {@code ShipData}). The caravans themselves are never
 * saved (see {@link CaravanEntity}).
 */
public final class CaravanData extends PersistentState {
	private static final Gson GSON = new GsonBuilder().create();

	/** Serialised form: owner UUID -> (authorised player UUID -> his name when added). */
	static final class Contents {
		Map<String, Map<String, String>> authorized = new LinkedHashMap<>();
	}

	private static final Codec<CaravanData> CODEC = Codec.STRING.fieldOf("json").codec().xmap(json -> {
		CaravanData d = new CaravanData();
		try {
			Contents c = GSON.fromJson(json, Contents.class);
			if (c != null && c.authorized != null) {
				d.contents = c;
			}
		} catch (Exception e) {
			MedievalShips.LOGGER.error("Could not read the caravans' data", e);
		}
		return d;
	}, d -> GSON.toJson(d.contents));

	public static final PersistentStateType<CaravanData> TYPE = new PersistentStateType<>(MedievalShips.MOD_ID + "_caravanes", CaravanData::new, CODEC,
			null);

	private Contents contents = new Contents();

	public CaravanData() {
	}

	public static CaravanData get(MinecraftServer server) {
		return server.getOverworld().getPersistentStateManager().getOrCreate(TYPE);
	}

	public boolean isAuthorized(UUID owner, UUID player) {
		Map<String, String> m = contents.authorized.get(owner.toString());
		return m != null && m.containsKey(player.toString());
	}

	/** Adds a player to an owner's list; false when he was already in it. */
	public boolean authorize(UUID owner, UUID player, String name) {
		Map<String, String> m = contents.authorized.computeIfAbsent(owner.toString(), k -> new LinkedHashMap<>());
		boolean added = !m.containsKey(player.toString());
		m.put(player.toString(), name == null ? "" : name);
		markDirty();
		return added;
	}

	/** Removes a player from an owner's list; false when he was not in it. */
	public boolean revoke(UUID owner, UUID player) {
		Map<String, String> m = contents.authorized.get(owner.toString());
		if (m == null || m.remove(player.toString()) == null) {
			return false;
		}
		if (m.isEmpty()) {
			contents.authorized.remove(owner.toString());
		}
		markDirty();
		return true;
	}

	/** Removes a player from an owner's list by the name he had when added (case ignored); false when none matched. */
	public boolean revokeByName(UUID owner, String name) {
		Map<String, String> m = contents.authorized.get(owner.toString());
		if (m == null) {
			return false;
		}
		String key = null;
		for (Map.Entry<String, String> e : m.entrySet()) {
			if (e.getValue().equalsIgnoreCase(name) || e.getKey().equalsIgnoreCase(name)) {
				key = e.getKey();
				break;
			}
		}
		return key != null && revoke(owner, UUID.fromString(key));
	}

	/** The names (or UUIDs) of the players an owner lets in. */
	public List<String> authorized(UUID owner) {
		Map<String, String> m = contents.authorized.get(owner.toString());
		List<String> out = new ArrayList<>();
		if (m != null) {
			for (Map.Entry<String, String> e : m.entrySet()) {
				out.add(e.getValue().isEmpty() ? e.getKey() : e.getValue());
			}
		}
		return out;
	}
}
