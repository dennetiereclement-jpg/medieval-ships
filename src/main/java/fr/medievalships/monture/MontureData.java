package fr.medievalships.monture;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import com.mojang.serialization.Codec;

import net.minecraft.server.MinecraftServer;
import net.minecraft.world.PersistentState;
import net.minecraft.world.PersistentStateType;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.monture.MontureAcquisitions;
import fr.medievalships.core.monture.MontureLiens;

/**
 * 1.50.0 (équipe F) : ce que le serveur garde des montures : le journal de chaque joueur (les montures qu'il a acquises),
 * dans les données du monde ({@code data/medievalships_montures.dat}). Les montures elles-mêmes ne sont jamais enregistrées
 * (comme les caravanes, une monture ne survit pas à la session de son propriétaire).
 *
 * <p>1.51.0 (équipe Z) : dans le même texte JSON, sous {@code "liens"}, le lien de chaque joueur avec chacune de ses montures
 * (ses cœurs, le nom qu'il lui a donné : {@link MontureLiens}) et, sous {@code "destinations"}, la destination de sa
 * monture ({@code /monture destination}). Un ancien fichier (sans ces clés) se lit tel quel.
 */
public final class MontureData extends PersistentState {
	private static final Codec<MontureData> CODEC = Codec.STRING.fieldOf("json").codec().xmap(MontureData::fromJson, MontureData::toJson);

	public static final PersistentStateType<MontureData> TYPE = new PersistentStateType<>(MedievalShips.MOD_ID + "_montures", MontureData::new, CODEC,
			null);

	private MontureAcquisitions owned = new MontureAcquisitions();
	/** 1.51.0 (équipe Z) : les liens, les destinations. */
	private MontureLiens liens = new MontureLiens();
	private final Map<UUID, Destination> destinations = new HashMap<>();
	/** Augmenté à chaque changement d'un lien, d'un nom ou d'une destination : les montures relisent les leurs. */
	private static int version;

	/** La destination d'une monture : la dimension, le point, la distance au départ. */
	public record Destination(String dimension, double x, double z, double start) {
	}

	public MontureData() {
	}

	public static MontureData get(MinecraftServer server) {
		return server.getOverworld().getPersistentStateManager().getOrCreate(TYPE);
	}

	private static MontureData fromJson(String json) {
		MontureData d = new MontureData();
		d.owned = MontureAcquisitions.fromJson(json);
		try {
			JsonElement e = json == null || json.isBlank() ? null : JsonParser.parseString(json);
			if (e != null && e.isJsonObject()) {
				JsonObject root = e.getAsJsonObject();
				if (root.has("liens")) {
					d.liens = MontureLiens.fromJson(root.get("liens"));
				}
				if (root.has("destinations") && root.get("destinations").isJsonObject()) {
					for (Map.Entry<String, JsonElement> p : root.getAsJsonObject("destinations").entrySet()) {
						try {
							JsonObject o = p.getValue().getAsJsonObject();
							d.destinations.put(UUID.fromString(p.getKey()), new Destination(o.get("dimension").getAsString(), o.get("x").getAsDouble(),
									o.get("z").getAsDouble(), o.has("depart") ? o.get("depart").getAsDouble() : Double.NaN));
						} catch (RuntimeException bad) {
							// illisible : ignorée
						}
					}
				}
			}
		} catch (RuntimeException bad) {
			// illisible : le journal seul
		}
		return d;
	}

	private String toJson() {
		JsonObject root;
		try {
			root = JsonParser.parseString(owned.toJson()).getAsJsonObject();
		} catch (RuntimeException bad) {
			root = new JsonObject();
		}
		JsonObject l = liens.toJsonObject();
		if (l.size() > 0) {
			root.add("liens", l);
		}
		if (!destinations.isEmpty()) {
			JsonObject ds = new JsonObject();
			for (Map.Entry<UUID, Destination> e : destinations.entrySet()) {
				JsonObject o = new JsonObject();
				o.addProperty("dimension", e.getValue().dimension());
				o.addProperty("x", e.getValue().x());
				o.addProperty("z", e.getValue().z());
				if (Double.isFinite(e.getValue().start())) {
					o.addProperty("depart", Math.round(e.getValue().start() * 10) / 10.0);
				}
				ds.add(e.getKey().toString(), o);
			}
			root.add("destinations", ds);
		}
		return root.toString();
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

	// ------------------------------------------------------------------ 1.51.0 (équipe Z) : les liens et les destinations

	/** La version des liens et des destinations (relus quand elle change). */
	public static int version() {
		return version;
	}

	/** Le lien d'un joueur avec une monture, ou null s'il n'en a pas encore (ne crée rien). */
	@Nullable
	public MontureLiens.Lien lien(UUID player, String id) {
		return liens.peek(player, id);
	}

	/** Les montures avec lesquelles un joueur a un lien. */
	public List<String> liens(UUID player) {
		return liens.ids(player);
	}

	/** Des points de lien ; rend les cœurs gagnés. */
	public int addBond(UUID player, String id, double amount, double[] thresholds) {
		int h = liens.add(player, id, amount, thresholds);
		markDirty();
		version++;
		return h;
	}

	/** Le nom donné par un joueur à une monture ("" l'efface) ; rend le nom retenu. */
	public String name(UUID player, String id, String raw) {
		String n = liens.name(player, id, raw);
		markDirty();
		version++;
		return n;
	}

	@Nullable
	public Destination destination(UUID player) {
		return destinations.get(player);
	}

	public void setDestination(UUID player, String dimension, double x, double z, double start) {
		destinations.put(player, new Destination(dimension, x, z, start));
		markDirty();
		version++;
	}

	public boolean clearDestination(UUID player) {
		boolean had = destinations.remove(player) != null;
		if (had) {
			markDirty();
		}
		version++;
		return had;
	}
}
