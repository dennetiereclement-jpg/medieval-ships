package fr.medievalships.monture;

import java.util.List;
import java.util.UUID;

import com.mojang.serialization.Codec;

import net.minecraft.server.MinecraftServer;
import net.minecraft.world.PersistentState;
import net.minecraft.world.PersistentStateType;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.monture.MontureAcquisitions;

/**
 * 1.50.0 (équipe F) : ce que le serveur garde des montures : le journal de chaque joueur (les montures qu'il a acquises),
 * dans les données du monde ({@code data/medievalships_montures.dat}). Les montures elles-mêmes ne sont jamais enregistrées
 * (comme les caravanes, une monture ne survit pas à la session de son propriétaire).
 */
public final class MontureData extends PersistentState {
	private static final Codec<MontureData> CODEC = Codec.STRING.fieldOf("json").codec().xmap(json -> {
		MontureData d = new MontureData();
		d.owned = MontureAcquisitions.fromJson(json);
		return d;
	}, d -> d.owned.toJson());

	public static final PersistentStateType<MontureData> TYPE = new PersistentStateType<>(MedievalShips.MOD_ID + "_montures", MontureData::new, CODEC,
			null);

	private MontureAcquisitions owned = new MontureAcquisitions();

	public MontureData() {
	}

	public static MontureData get(MinecraftServer server) {
		return server.getOverworld().getPersistentStateManager().getOrCreate(TYPE);
	}

	public boolean give(UUID player, String id) {
		boolean r = owned.give(player, id);
		if (r) {
			markDirty();
		}
		return r;
	}

	public boolean revoke(UUID player, String id) {
		boolean r = owned.revoke(player, id);
		if (r) {
			markDirty();
		}
		return r;
	}

	public boolean owns(UUID player, String id) {
		return owned.owns(player, id);
	}

	public List<String> of(UUID player) {
		return owned.of(player);
	}
}
