package fr.medievalships.monture;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;

import net.minecraft.entity.Entity;
import net.minecraft.entity.SpawnReason;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;

import fr.medievalships.MedievalShips;
import fr.medievalships.api.MontureApi;
import fr.medievalships.caravan.CaravanData;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.caravan.CaravanTerrain;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSeating;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureLedger;
import fr.medievalships.core.monture.MontureMotion;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.network.MontureFichesPayload;
import fr.medievalships.network.MontureJournalPayload;

/**
 * 1.50.0 (équipe F) : les montures invoquées, côté serveur : une seule active par joueur, caravanes comprises (invoquer
 * une monture renvoie la caravane, invoquer une caravane renvoie la monture), l'anti-duplication (une monture qui n'est pas
 * celle du registre disparaît à son premier tick), l'invocation devant le joueur (la place vérifiée), le renvoi, les départs
 * (déconnexion, mort du propriétaire, changement de dimension, arrêt du serveur), qui monte comme passager, le journal
 * (acquérir, retirer, l'envoyer au client).
 */
public final class MontureManager {
	private static final MontureLedger<MontureEntity> ACTIVE = new MontureLedger<>();
	private static final Map<UUID, Integer> LAST_SUMMON = new HashMap<>();

	private MontureManager() {
	}

	/** Le résultat d'une invocation : la monture, ou pourquoi pas (en français). */
	public record Result(@Nullable MontureEntity mount, String message) {
		public boolean ok() {
			return mount != null;
		}
	}

	// ------------------------------------------------------------------ état

	/** Cette monture est-elle celle de son propriétaire, et lui est-il en ligne ? */
	static boolean isActive(MontureEntity m) {
		UUID o = m.owner();
		if (o == null || !(m.getEntityWorld() instanceof ServerWorld w) || w.getServer().getPlayerManager().getPlayer(o) == null) {
			return false;
		}
		return ACTIVE.isActive(o, m);
	}

	@Nullable
	public static MontureEntity active(UUID owner) {
		MontureEntity m = ACTIVE.active(owner);
		return m != null && !m.isRemoved() ? m : null;
	}

	public static List<MontureEntity> all() {
		List<MontureEntity> out = new ArrayList<>();
		for (MontureEntity m : ACTIVE.all()) {
			if (!m.isRemoved()) {
				out.add(m);
			}
		}
		return out;
	}

	/** Partie (quelle qu'en soit la raison) : oubliée ; l'API l'apprend une fois. */
	static void removed(MontureEntity m, String reason) {
		forget(m);
		if (!m.dismissHeard) {
			m.dismissHeard = true;
			try {
				MontureApi.DISMISSED.invoker().onDismissed(m, m.owner(), reason);
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.error("Un écouteur de MontureApi.DISMISSED a échoué", e);
			}
			if (m.owner() != null && m.getEntityWorld() instanceof ServerWorld w) {
				ServerPlayerEntity p = w.getServer().getPlayerManager().getPlayer(m.owner());
				if (p != null) {
					sendJournal(p, false);
				}
			}
		}
	}

	static void forget(MontureEntity m) {
		UUID o = m.owner();
		if (o != null) {
			ACTIVE.remove(o, m);
		}
		if (!m.dismissHeard && m.getRemovalReason() != null) {
			removed(m, "dechargee");
		}
	}

	// ------------------------------------------------------------------ invoquer

	/**
	 * Invoque la monture {@code id} d'un joueur devant lui (la place vérifiée : sol, pas de mur, pas d'eau profonde), en
	 * renvoyant sa monture ou sa caravane active. {@code essai} : la commande d'essai des administrateurs (même chose, sans
	 * que la monture soit acquise : l'appelant le vérifie).
	 */
	public static Result summonInFront(ServerPlayerEntity player, String id, boolean essai) {
		if (!ConfigManager.server().montures.actives) {
			return new Result(null, "Les montures sont désactivées sur ce serveur.");
		}
		MontureFiches.Entry e = MontureFiches.get(id);
		if (e == null) {
			return new Result(null, "Monture inconnue : « " + id + " » (sa fiche n'est pas encore livrée ?).");
		}
		ServerWorld world = player.getEntityWorld();
		int now = world.getServer().getTicks();
		Integer last = LAST_SUMMON.get(player.getUuid());
		if (last != null && now - last >= 0 && now - last < 10) {
			return new Result(null, "");
		}
		LAST_SUMMON.put(player.getUuid(), now);
		float yaw = player.getYaw();
		double[] spot = findSpot(world, e, player.getX(), player.getY(), player.getZ(), yaw, active(player.getUuid()));
		if (spot == null) {
			return new Result(null, String.format(Locale.FRANCE, "Pas assez de place devant vous pour %s (un sol ferme et dégagé, hors de l'eau profonde).",
					Montures.name(id)));
		}
		return summonAt(player, id, world, spot[0], spot[1], spot[2], yaw);
	}

	/** La place où une monture tient devant un point regardant vers {@code yaw} : {x, y, z}, ou null s'il n'y en a pas. */
	@Nullable
	public static double[] findSpot(ServerWorld world, MontureFiches.Entry e, double px, double py, double pz, float yaw, @Nullable Entity ignored) {
		MontureFiches.Entry a = MontureFiches.animal(e.fiche());
		MontureMotion.Params p = MontureMotion.Params.of(e.fiche(), e.fiche().vitesse(), e.info(), a == null ? null : a.fiche(), a == null ? null : a.info(),
				ConfigManager.server().montures);
		double back = Double.MAX_VALUE;
		for (double[] b : p.boxes) {
			back = Math.min(back, b[2]);
		}
		double fx = CaravanMotion.fx(yaw), fz = CaravanMotion.fz(yaw);
		double lx = -fz, lz = fx;
		CaravanTerrain terrain = new CaravanTerrain(world, ignored);
		double[][] tries = {{0, 0}, {1, 0}, {2, 0}, {0, 1.5}, {0, -1.5}, {3, 0}, {1, 2.5}, {1, -2.5}, {4, 0}, {0, 0, 1}};
		for (double[] t : tries) {
			double ahead = t.length > 2 ? 0 : 1.2 - back + t[0];
			double x = px + fx * ahead + lx * t[1], z = pz + fz * ahead + lz * t[1];
			MontureMotion m = new MontureMotion(p);
			m.place(x, py + 1.0, z, yaw);
			if (m.settle(terrain)) {
				return new double[] {m.x, m.y, m.z};
			}
		}
		return null;
	}

	/** Invoque une monture à une place (l'API, les commandes, les tests) : la monture ou la caravane d'avant renvoyée. */
	public static Result summonAt(ServerPlayerEntity owner, String id, ServerWorld world, double x, double y, double z, float yaw) {
		String veto = null;
		try {
			veto = MontureApi.CAN_SUMMON.invoker().check(owner, id, world, x, y, z);
		} catch (RuntimeException ex) {
			MedievalShips.LOGGER.error("Un écouteur de MontureApi.CAN_SUMMON a échoué", ex);
		}
		if (veto != null) {
			return new Result(null, veto.isEmpty() ? "Vous ne pouvez pas invoquer de monture maintenant." : veto);
		}
		if (MontureFiches.get(id) == null) {
			return new Result(null, "Monture inconnue : « " + id + " ».");
		}
		// une seule monture active, caravanes comprises
		CaravanManager.dismiss(owner.getUuid(), "remplacee");
		dismiss(owner.getUuid(), "remplacee");
		MontureEntity m = Montures.ENTITY.create(world, SpawnReason.COMMAND);
		if (m == null) {
			return new Result(null, "La monture n'a pas pu être créée.");
		}
		m.setup(owner, id, x, y, z, yaw);
		MontureEntity old = ACTIVE.put(owner.getUuid(), m);
		if (old != null && !old.isRemoved()) {
			vanish(old, "remplacee");
		}
		if (!world.spawnEntity(m)) {
			ACTIVE.remove(owner.getUuid(), m);
			return new Result(null, "La monture n'a pas pu apparaître ici.");
		}
		puff(world, m);
		try {
			MontureApi.SUMMONED.invoker().onSummoned(m, owner);
		} catch (RuntimeException ex) {
			MedievalShips.LOGGER.error("Un écouteur de MontureApi.SUMMONED a échoué", ex);
		}
		sendJournal(owner, false);
		return new Result(m, Montures.name(id) + " invoquée.");
	}

	// ------------------------------------------------------------------ renvoyer

	/** Renvoie la monture d'un joueur : les passagers descendent à côté, la monture et ses animaux disparaissent. */
	public static boolean dismiss(@Nullable UUID owner, String reason) {
		if (owner == null) {
			return false;
		}
		MontureEntity m = ACTIVE.take(owner);
		if (m != null && !m.isRemoved()) {
			vanish(m, reason);
			return true;
		}
		return false;
	}

	private static void vanish(MontureEntity m, String reason) {
		m.dismissReason = reason;
		if (m.getEntityWorld() instanceof ServerWorld w) {
			puff(w, m);
		}
		m.discard();
	}

	/** Un petit nuage où elle se tenait (invoquée, renvoyée), et où se tiennent ses animaux. */
	private static void puff(ServerWorld world, MontureEntity m) {
		net.minecraft.util.math.Box b = m.getBoundingBox();
		world.spawnParticles(ParticleTypes.POOF, b.getCenter().x, m.getY() + 1.0, b.getCenter().z, 20, b.getLengthX() / 3, 0.6, b.getLengthZ() / 3, 0.02);
	}

	public static void dismissAll(String reason) {
		for (UUID o : ACTIVE.owners()) {
			dismiss(o, reason);
		}
		LAST_SUMMON.clear();
	}

	/** Un joueur s'en va : sa monture part ; s'il est sur celle d'un autre, il descend d'abord (elle reste). */
	public static void onDisconnect(ServerPlayerEntity player) {
		if (player.getVehicle() instanceof MontureEntity m && !m.isOwner(player)) {
			player.stopRiding();
		}
		dismiss(player.getUuid(), "deconnexion");
		LAST_SUMMON.remove(player.getUuid());
	}

	// ------------------------------------------------------------------ monter

	/** Ce joueur peut-il monter comme passager : les règles des caravanes (équipe, liste du propriétaire, réglage), l'API. */
	public static boolean mayBoard(MontureEntity m, ServerPlayerEntity player) {
		UUID o = m.owner();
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
				api = MontureApi.PASSENGER_CHECK.invoker().check(m, player);
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.error("Un écouteur de MontureApi.PASSENGER_CHECK a échoué", e);
			}
		}
		CaravanSeating.Mode mode = CaravanSeating.Mode.parse(ConfigManager.server().caravanPassengers);
		return CaravanSeating.mayBoard(mode, owner, team, listed, api);
	}

	/** Un joueur a pris une place : au conducteur, les touches dans la barre d'action. */
	static void mounted(MontureEntity m, ServerPlayerEntity player, int seat) {
		if (seat == 0) {
			boolean paliers = MontureEntity.gearMode(ConfigManager.server()) == CaravanGears.Mode.PALIERS;
			MontureFiche f = m.fiche();
			boolean jump = f != null && f.allure().agile() && ConfigManager.server().montures.sauter;
			player.sendMessage(Text.literal((paliers ? "Avancer : plus vite · Reculer : moins vite" : "Avancer, reculer, tourner")
					+ (jump ? " · Sauter" : "") + " · Maj : descendre").formatted(Formatting.GOLD), true);
		}
	}

	/** Serveur : met un joueur sur une monture (l'API, les tests) : la place du conducteur si c'est la sienne, sinon la première libre. */
	public static boolean board(MontureEntity m, ServerPlayerEntity player) {
		if (player.hasVehicle()) {
			player.stopRiding();
		}
		int seat = m.seatForBoarding(player);
		if (seat < 0 || !m.board(player, seat)) {
			return false;
		}
		mounted(m, player, m.seatOf(player));
		return true;
	}

	// ------------------------------------------------------------------ le journal

	/** Ajoute une monture au journal d'un joueur ({@link MontureApi#ACQUIRED}) ; vrai si elle n'y était pas. */
	public static boolean acquire(MinecraftServer server, UUID player, String id, String source) {
		if (id == null || id.isBlank()) {
			return false;
		}
		boolean added = MontureData.get(server).give(player, id);
		if (added) {
			try {
				MontureApi.ACQUIRED.invoker().onAcquired(server, player, id, source);
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.error("Un écouteur de MontureApi.ACQUIRED a échoué", e);
			}
			ServerPlayerEntity p = server.getPlayerManager().getPlayer(player);
			if (p != null) {
				sendJournal(p, false);
			}
		}
		return added;
	}

	/** Retire une monture du journal d'un joueur (et la renvoie si elle est active) ; vrai si elle y était. */
	public static boolean revoke(MinecraftServer server, UUID player, String id) {
		boolean had = MontureData.get(server).revoke(player, id);
		MontureEntity m = active(player);
		if (m != null && m.ficheId().equals(id)) {
			dismiss(player, "retiree");
		}
		ServerPlayerEntity p = server.getPlayerManager().getPlayer(player);
		if (p != null) {
			sendJournal(p, false);
		}
		return had;
	}

	/** Envoie au client son journal (les montures acquises, l'active) ; {@code open} : il ouvre l'écran. */
	public static void sendJournal(ServerPlayerEntity player, boolean open) {
		if (!ServerPlayNetworking.canSend(player, MontureJournalPayload.ID)) {
			return;
		}
		MontureEntity m = active(player.getUuid());
		ServerPlayNetworking.send(player, new MontureJournalPayload(MontureData.get(player.getEntityWorld().getServer()).of(player.getUuid()),
				m == null ? "" : m.ficheId(), open));
	}

	/** Envoie les fiches lues par le serveur à un joueur. */
	public static void sendFiches(ServerPlayerEntity player) {
		if (!ServerPlayNetworking.canSend(player, MontureFichesPayload.ID)) {
			return;
		}
		List<String> ids = new ArrayList<>(), jsons = new ArrayList<>();
		for (MontureFiches.Entry e : MontureFiches.all().values()) {
			ids.add(e.fiche().id());
			jsons.add(e.fiche().json());
		}
		ServerPlayNetworking.send(player, new MontureFichesPayload(ids, jsons));
	}
}
