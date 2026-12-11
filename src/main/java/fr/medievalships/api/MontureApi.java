package fr.medievalships.api;

import java.util.List;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.event.Event;
import net.fabricmc.fabric.api.event.EventFactory;

import net.minecraft.item.ItemStack;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;

import fr.medievalships.monture.MontureData;
import fr.medievalships.monture.MontureEntity;
import fr.medievalships.monture.MontureFiches;
import fr.medievalships.monture.MontureManager;
import fr.medievalships.monture.Montures;

/**
 * 1.50.0 (équipe F) : l'API des montures, pour un autre mod (un mod de montures, un marchand, des quêtes...), côté serveur.
 * Comme {@link CaravanApi} : des actions (donner, retirer, invoquer, renvoyer) et des événements (invoquée, renvoyée,
 * acquise, et un veto avant d'invoquer). Une monture est désignée par l'id de sa fiche ({@code "loup_vapeur"}...).
 *
 * <p>Exemples (le détail : {@code docs/MONTURES.md}) :
 *
 * <pre>{@code
 * // un marchand vend la moto : une fois payé (dans la monnaie de votre serveur), la monture entre au journal du joueur
 * MontureApi.give(player, "moto_vapeur");
 * // une quête l'offre en récompense, et l'invoque tout de suite
 * if (MontureApi.give(player, "loup_vapeur")) { MontureApi.summon(player, "loup_vapeur"); }
 * // pas de monture pendant une course
 * MontureApi.CAN_SUMMON.register((owner, id, world, x, y, z) -> enCourse(owner) ? "Pas de monture pendant la course." : null);
 * }</pre>
 */
public final class MontureApi {
	private MontureApi() {
	}

	// ------------------------------------------------------------------ le journal (montures acquises)

	/** Ajoute une monture au journal d'un joueur ({@link #ACQUIRED}, source {@code "api"}) ; vrai si elle n'y était pas. */
	public static boolean give(ServerPlayerEntity player, String id) {
		return MontureManager.acquire(player.getEntityWorld().getServer(), player.getUuid(), id, "api");
	}

	/** La même chose pour un joueur absent (par son UUID). */
	public static boolean give(MinecraftServer server, UUID player, String id) {
		return MontureManager.acquire(server, player, id, "api");
	}

	/** Retire une monture du journal d'un joueur (et la renvoie si c'est sa monture active) ; vrai si elle y était. */
	public static boolean revoke(MinecraftServer server, UUID player, String id) {
		return MontureManager.revoke(server, player, id);
	}

	/** Ce joueur a-t-il acquis cette monture ? */
	public static boolean owns(MinecraftServer server, UUID player, String id) {
		return MontureData.get(server).owns(player, id);
	}

	/** Les montures acquises par un joueur, dans l'ordre d'acquisition. */
	public static List<String> owned(MinecraftServer server, UUID player) {
		return MontureData.get(server).of(player);
	}

	/** Les ids de toutes les montures connues (les fiches lues). */
	public static List<String> ids() {
		return MontureFiches.ids();
	}

	/** L'objet d'invocation d'une monture (vide pour un id sans objet). */
	public static ItemStack item(String id) {
		return Montures.stack(id);
	}

	// ------------------------------------------------------------------ invoquer, renvoyer

	/**
	 * Invoque une monture pour un joueur, devant lui (sa monture ou sa caravane active est renvoyée : une seule à la fois),
	 * sans vérifier qu'il l'a acquise (à l'appelant d'en décider) ; null si elle n'a pas pu apparaître (pas de place, veto,
	 * fiche inconnue, montures désactivées).
	 */
	@Nullable
	public static MontureEntity summon(ServerPlayerEntity owner, String id) {
		return MontureManager.summonInFront(owner, id, false).mount();
	}

	/** Renvoie la monture active d'un joueur ; vrai s'il en avait une. */
	public static boolean dismiss(UUID owner) {
		return MontureManager.dismiss(owner, "api");
	}

	public static boolean dismiss(ServerPlayerEntity owner) {
		return dismiss(owner.getUuid());
	}

	/** La monture active d'un joueur, ou null. */
	@Nullable
	public static MontureEntity active(UUID owner) {
		return MontureManager.active(owner);
	}

	@Nullable
	public static MontureEntity active(ServerPlayerEntity owner) {
		return active(owner.getUuid());
	}

	/** Toutes les montures invoquées en ce moment. */
	public static List<MontureEntity> all() {
		return MontureManager.all();
	}

	// ------------------------------------------------------------------ événements

	public interface Summoned {
		void onSummoned(MontureEntity mount, ServerPlayerEntity owner);
	}

	public interface Dismissed {
		/**
		 * @param reason {@code renvoi}, {@code remplacee}, {@code caravane}, {@code deconnexion}, {@code mort}, {@code dimension},
		 *               {@code api}, {@code retiree}, {@code kill}, {@code orpheline}, {@code dechargee}, {@code arret},
		 *               {@code desactivees}, {@code supprimee}
		 */
		void onDismissed(MontureEntity mount, @Nullable UUID owner, String reason);
	}

	public interface Acquired {
		/** @param source {@code objet}, {@code commande} ou {@code api} */
		void onAcquired(MinecraftServer server, UUID player, String id, String source);
	}

	public interface CanSummon {
		/** Null : permis ; un texte : refusé, avec ce message au joueur ({@code ""} : un message général). */
		@Nullable
		String check(ServerPlayerEntity owner, String id, ServerWorld world, double x, double y, double z);
	}

	public interface PassengerCheck {
		/** Null : sans avis (les règles des caravanes décident) ; vrai : permis ; faux : refusé. */
		@Nullable
		Boolean check(MontureEntity mount, ServerPlayerEntity player);
	}

	/** Une monture vient d'apparaître pour son propriétaire. */
	public static final Event<Summoned> SUMMONED = EventFactory.createArrayBacked(Summoned.class, listeners -> (mount, owner) -> {
		for (Summoned l : listeners) {
			l.onSummoned(mount, owner);
		}
	});

	/** Une monture a disparu (une fois par monture), avec ses animaux. */
	public static final Event<Dismissed> DISMISSED = EventFactory.createArrayBacked(Dismissed.class, listeners -> (mount, owner, reason) -> {
		for (Dismissed l : listeners) {
			l.onDismissed(mount, owner, reason);
		}
	});

	/** Une monture vient d'entrer au journal d'un joueur. */
	public static final Event<Acquired> ACQUIRED = EventFactory.createArrayBacked(Acquired.class, listeners -> (server, player, id, source) -> {
		for (Acquired l : listeners) {
			l.onAcquired(server, player, id, source);
		}
	});

	/** Avant d'invoquer : le premier refus l'emporte. */
	public static final Event<CanSummon> CAN_SUMMON = EventFactory.createArrayBacked(CanSummon.class, listeners -> (owner, id, world, x, y, z) -> {
		for (CanSummon l : listeners) {
			String r = l.check(owner, id, world, x, y, z);
			if (r != null) {
				return r;
			}
		}
		return null;
	});

	/** Qui monte comme passager : le premier avis l'emporte. */
	public static final Event<PassengerCheck> PASSENGER_CHECK = EventFactory.createArrayBacked(PassengerCheck.class, listeners -> (mount, player) -> {
		for (PassengerCheck l : listeners) {
			Boolean v = l.check(mount, player);
			if (v != null) {
				return v;
			}
		}
		return null;
	});
}
