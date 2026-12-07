package fr.medievalships.caravan;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.minecraft.entity.Entity;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;

import fr.medievalships.MedievalShips;
import fr.medievalships.api.CaravanApi;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSeating;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.data.ConfigManager;

/**
 * Who has which caravan (1.42.0), server side, like a mount: each player has at most one summoned caravan (plus the row of
 * {@code /caravane test}), known here only while it exists. A caravan that is not its owner's active one, or whose owner is
 * offline, removes itself at its next tick ({@link CaravanEntity}); the owner's disconnection dismisses it; the passengers
 * always step down beside it first.
 */
public final class CaravanManager {
	/** The summoned caravan of each player. */
	private static final Map<UUID, CaravanEntity> ACTIVE = new HashMap<>();
	/** The caravans of {@code /caravane test}, by the player who asked. */
	private static final Map<UUID, List<CaravanEntity>> TEST = new HashMap<>();
	/** The last summoning of each player (server ticks): one every half second at most. */
	private static final Map<UUID, Integer> LAST_SUMMON = new HashMap<>();

	private CaravanManager() {
	}

	/** A summoning's outcome: the caravan, or why not (French). */
	public record Result(@Nullable CaravanEntity caravan, String message) {
		public boolean ok() {
			return caravan != null;
		}
	}

	// ------------------------------------------------------------------ state

	/** Is this caravan its owner's (active or test), its owner online? */
	static boolean isActive(CaravanEntity c) {
		UUID o = c.owner();
		if (o == null || !(c.getEntityWorld() instanceof ServerWorld w) || w.getServer().getPlayerManager().getPlayer(o) == null) {
			return false;
		}
		if (ACTIVE.get(o) == c) {
			return true;
		}
		List<CaravanEntity> t = TEST.get(o);
		return t != null && t.contains(c);
	}

	/** A player's summoned caravan (null when none, or not loaded any more). */
	@Nullable
	public static CaravanEntity active(UUID owner) {
		CaravanEntity c = ACTIVE.get(owner);
		return c != null && !c.isRemoved() ? c : null;
	}

	/** Every caravan that exists now (the summoned ones, then the test rows). */
	public static List<CaravanEntity> all() {
		List<CaravanEntity> out = new ArrayList<>();
		for (CaravanEntity c : ACTIVE.values()) {
			if (!c.isRemoved()) {
				out.add(c);
			}
		}
		for (List<CaravanEntity> l : TEST.values()) {
			for (CaravanEntity c : l) {
				if (!c.isRemoved()) {
					out.add(c);
				}
			}
		}
		return out;
	}

	/** The caravan was removed (any reason): it is forgotten; the API hears of it once. */
	static void removed(CaravanEntity c, String reason) {
		forget(c);
		if (!c.dismissHeard) {
			c.dismissHeard = true;
			try {
				CaravanApi.DISMISSED.invoker().onDismissed(c, c.owner(), reason);
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.error("A CaravanApi.DISMISSED listener failed", e);
			}
		}
	}

	/** Forgets a caravan (its removal: dismissed, killed, unloaded with its chunk). */
	static void forget(CaravanEntity c) {
		UUID o = c.owner();
		if (o == null) {
			return;
		}
		ACTIVE.remove(o, c);
		List<CaravanEntity> t = TEST.get(o);
		if (t != null) {
			t.remove(c);
			if (t.isEmpty()) {
				TEST.remove(o);
			}
		}
		if (!c.dismissHeard && c.getRemovalReason() != null) {
			removed(c, "dechargee");
		}
	}

	// ------------------------------------------------------------------ summoning

	/**
	 * Summons a player's caravan in front of him (the place checked free: ground, no wall, no deep water), dismissing his
	 * previous one; never consumes anything.
	 */
	public static Result summonInFront(ServerPlayerEntity player, CaravanType type) {
		ServerWorld world = player.getEntityWorld();
		int now = world.getServer().getTicks();
		Integer last = LAST_SUMMON.get(player.getUuid());
		if (last != null && now - last >= 0 && now - last < 10) {
			return new Result(null, "");
		}
		LAST_SUMMON.put(player.getUuid(), now);
		float yaw = player.getYaw();
		double[] spot = findSpot(world, CaravanSpecs.get(type), player.getX(), player.getY(), player.getZ(), yaw, ignoredBy(player));
		if (spot == null) {
			return new Result(null, String.format(Locale.FRANCE,
					"Pas assez de place devant vous pour la caravane (environ %.0f × 3 blocs dégagés, sur un sol ferme, hors de l'eau profonde).",
					CaravanSpecs.get(type).dimensions()[0]));
		}
		return summonAt(player, type, world, spot[0], spot[1], spot[2], yaw, false);
	}

	private static CaravanEntity ignoredBy(ServerPlayerEntity player) {
		return active(player.getUuid());
	}

	/**
	 * Finds where a caravan can stand in front of a point looking at {@code yaw}: its rear a block and a half ahead, then a
	 * little further or to the sides; {x, y, z} of the body's origin, or null when there is no room.
	 */
	@Nullable
	public static double[] findSpot(ServerWorld world, CaravanSpec spec, double px, double py, double pz, float yaw, @Nullable Entity ignored) {
		double[] b = spec.bodyBounds();
		double fx = CaravanMotion.fx(yaw), fz = CaravanMotion.fz(yaw);
		double lx = -fz, lz = fx; // left of the facing (+x local)
		CaravanTerrain terrain = new CaravanTerrain(world, ignored);
		double[][] tries = {{0, 0}, {1, 0}, {2, 0}, {0, 1.5}, {0, -1.5}, {3, 0}, {1, 2.5}, {1, -2.5}, {4, 0}};
		for (double[] t : tries) {
			double ahead = 1.5 - b[2] + t[0];
			double x = px + fx * ahead + lx * t[1], z = pz + fz * ahead + lz * t[1];
			CaravanMotion m = new CaravanMotion(spec, ConfigManager.server().caravanes.motionParams());
			m.place(x, py + 1.0, z, yaw);
			if (m.settle(terrain)) {
				return new double[] {m.x, m.y, m.z};
			}
		}
		return null;
	}

	/**
	 * Summons a player's caravan at a place (the API, the commands): his previous one dismissed first. {@code test}: one of
	 * the row of {@code /caravane test} (several at once; dismissed with his caravan).
	 */
	public static Result summonAt(ServerPlayerEntity owner, CaravanType type, ServerWorld world, double x, double y, double z, float yaw, boolean test) {
		String veto = null;
		try {
			veto = CaravanApi.SUMMON_CHECK.invoker().check(owner, type, world, x, y, z);
		} catch (RuntimeException e) {
			MedievalShips.LOGGER.error("A CaravanApi.SUMMON_CHECK listener failed", e);
		}
		if (veto != null) {
			return new Result(null, veto.isEmpty() ? "Vous ne pouvez pas invoquer de caravane maintenant." : veto);
		}
		if (!test) {
			dismiss(owner.getUuid(), "remplacee");
		}
		CaravanEntity c = Caravans.entityType(type).create(world, net.minecraft.entity.SpawnReason.COMMAND);
		if (c == null) {
			return new Result(null, "La caravane n'a pas pu être créée.");
		}
		c.setup(owner, x, y, z, yaw);
		if (test) {
			TEST.computeIfAbsent(owner.getUuid(), k -> new ArrayList<>()).add(c);
		} else {
			ACTIVE.put(owner.getUuid(), c);
		}
		if (!world.spawnEntity(c)) {
			forget(c);
			return new Result(null, "La caravane n'a pas pu apparaître ici.");
		}
		puff(world, c);
		try {
			CaravanApi.SUMMONED.invoker().onSummoned(c, owner);
		} catch (RuntimeException e) {
			MedievalShips.LOGGER.error("A CaravanApi.SUMMONED listener failed", e);
		}
		return new Result(c, type.nameFr() + " invoquée.");
	}

	// ------------------------------------------------------------------ dismissal

	/**
	 * Dismisses a player's caravan and his test row: the passengers step down beside it, the horse and the caravan vanish
	 * together. True when there was one.
	 */
	public static boolean dismiss(UUID owner, String reason) {
		boolean any = false;
		CaravanEntity c = ACTIVE.remove(owner);
		if (c != null && !c.isRemoved()) {
			vanish(c, reason);
			any = true;
		}
		List<CaravanEntity> t = TEST.remove(owner);
		if (t != null) {
			for (CaravanEntity e : t) {
				if (!e.isRemoved()) {
					vanish(e, reason);
					any = true;
				}
			}
		}
		return any;
	}

	private static void vanish(CaravanEntity c, String reason) {
		c.dismissReason = reason;
		if (c.getEntityWorld() instanceof ServerWorld w) {
			puff(w, c);
		}
		c.discard();
	}

	/** A small cloud where the body and the horse stand (summoned, dismissed). */
	private static void puff(ServerWorld world, CaravanEntity c) {
		double[] h = c.horseLocal(1f);
		double[] hw = c.pose().toWorld(h[0], h[1], h[2]);
		world.spawnParticles(ParticleTypes.POOF, c.getX(), c.getY() + 1.5, c.getZ(), 24, 1.0, 0.8, 1.6, 0.02);
		world.spawnParticles(ParticleTypes.POOF, hw[0], hw[1] + 1.2, hw[2], 14, 0.5, 0.6, 0.9, 0.02);
	}

	/** Every caravan dismissed (the server stopping). */
	public static void dismissAll(String reason) {
		for (UUID o : new ArrayList<>(ACTIVE.keySet())) {
			dismiss(o, reason);
		}
		for (UUID o : new ArrayList<>(TEST.keySet())) {
			dismiss(o, reason);
		}
		LAST_SUMMON.clear();
	}

	/** A player leaves: his caravan is dismissed; if he rides someone else's, he steps down first (it stays). */
	public static void onDisconnect(ServerPlayerEntity player) {
		if (player.getVehicle() instanceof CaravanEntity c && !c.isOwner(player)) {
			player.stopRiding();
		}
		dismiss(player.getUuid(), "deconnexion");
		LAST_SUMMON.remove(player.getUuid());
	}

	// ------------------------------------------------------------------ boarding

	/** May this player board this caravan: owner, same team, listed by the owner, the API, or the setting {@code "tous"}. */
	public static boolean mayBoard(CaravanEntity c, ServerPlayerEntity player) {
		UUID o = c.owner();
		boolean owner = o != null && o.equals(player.getUuid());
		boolean team = false, listed = false;
		if (!owner && o != null) {
			MinecraftServer server = player.getEntityWorld().getServer();
			ServerPlayerEntity op = server.getPlayerManager().getPlayer(o);
			team = op != null && op.getScoreboardTeam() != null && op.isTeammate(player);
			listed = CaravanData.get(server).isAuthorized(o, player.getUuid());
		}
		Boolean api = null;
		if (!owner) {
			try {
				api = CaravanApi.PASSENGER_CHECK.invoker().check(c, player);
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.error("A CaravanApi.PASSENGER_CHECK listener failed", e);
			}
		}
		CaravanSeating.Mode mode = CaravanSeating.Mode.parse(ConfigManager.server().caravanPassengers);
		return CaravanSeating.mayBoard(mode, owner, team, listed, api);
	}

	/** A player took a seat. */
	static void mounted(CaravanEntity c, ServerPlayerEntity player, int seat) {
		if (seat == CaravanSpec.DRIVER) {
			// Short enough to fit the action bar on a small window (the long version was cut off on both sides).
			boolean paliers = ConfigManager.server().caravanes.gearMode() == fr.medievalships.core.caravan.CaravanGears.Mode.PALIERS;
			player.sendMessage(net.minecraft.text.Text.literal(paliers
					? "Avancer : plus vite · Reculer : moins vite · Maj : descendre"
					: "Avancer, reculer, tourner · Maj : descendre").formatted(net.minecraft.util.Formatting.GOLD), true);
		}
		try {
			CaravanApi.MOUNTED.invoker().onMounted(c, player, seat);
		} catch (RuntimeException e) {
			MedievalShips.LOGGER.error("A CaravanApi.MOUNTED listener failed", e);
		}
	}

	/** Server: puts a player on a seat of a caravan (the API, the tests): bench if free and his, else the first free one. */
	public static boolean board(CaravanEntity c, ServerPlayerEntity player) {
		if (player.hasVehicle()) {
			player.stopRiding();
		}
		int seat = c.seatForBoarding(player);
		if (seat < 0 || !c.board(player, seat)) {
			return false;
		}
		mounted(c, player, c.seatOf(player));
		return true;
	}

	/**
	 * Server: puts a player on a given seat (1.43.0: the API, the tests): 1 to 4 inside, 0 the driver's bench (its owner
	 * only); false when that seat is taken or not his.
	 */
	public static boolean board(CaravanEntity c, ServerPlayerEntity player, int seat) {
		if (seat < 0 || seat >= CaravanSpec.SEATS || (seat == CaravanSpec.DRIVER && !c.isOwner(player)) || c.seatTaken(seat)) {
			return false;
		}
		if (player.hasVehicle()) {
			player.stopRiding();
		}
		if (!c.board(player, seat) || c.seatOf(player) != seat) {
			return false;
		}
		mounted(c, player, seat);
		return true;
	}
}
