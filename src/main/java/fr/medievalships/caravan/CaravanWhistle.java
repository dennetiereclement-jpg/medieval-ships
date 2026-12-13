package fr.medievalships.caravan;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.PlayerLookup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;

import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.caravan.CaravanCall;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.network.CaravanWhistlePayload;
import fr.medievalships.network.CaravanWhistledPayload;

/**
 * The owner's whistle (1.44.0, server): the key "Appeler ma caravane" sends {@link CaravanWhistlePayload} (nothing in it);
 * here everything is checked: the player alive and playing, three seconds since his last whistle (sooner: ignored). Then he
 * whistles for everybody near by ({@link CaravanWhistledPayload}: the sound from his mouth, his hand raised to it) and his
 * caravan, summoned, without a driver, within {@code caravanes.whistleRange} blocks in his world, comes to him at a trot
 * ({@link CaravanEntity#startCall}); otherwise he reads why in his action bar. Never a summoning: only the item does that.
 */
public final class CaravanWhistle {
	/** Each player's last whistle (server ticks). */
	private static final Map<UUID, Integer> LAST = new HashMap<>();
	/** Whistles heard by the server, and those answered by a caravan setting off (the gametest). */
	public static int whistles, calls;

	/**
	 * 1.51.0 (équipe Z) : les montures répondent au même sifflet ({@code fr.medievalships.monture.MontureVies}). Une réponse
	 * null : pas de monture concernée, la caravane comme avant (un joueur n'a jamais une caravane et une monture à la fois).
	 */
	public interface MountAnswer {
		/** Un coup de sifflet (les trois secondes passées, déjà entendu) ; null : la caravane répond. */
		@Nullable
		CaravanCall.Outcome first(ServerPlayerEntity player, int now);

		/** Un coup avant les trois secondes (le second de deux : « suis-moi ») ; null : la caravane répond. */
		@Nullable
		CaravanCall.Outcome second(ServerPlayerEntity player, int now);
	}

	/** 1.51.0 (équipe Z) : posé par les montures (null : aucune). */
	@Nullable
	public static volatile MountAnswer mounts;

	private CaravanWhistle() {
	}

	/** The payloads and their handler. Called once from {@link Caravans#onInitialize}. */
	public static void register() {
		PayloadTypeRegistry.playC2S().register(CaravanWhistlePayload.ID, CaravanWhistlePayload.CODEC);
		PayloadTypeRegistry.playS2C().register(CaravanWhistledPayload.ID, CaravanWhistledPayload.CODEC);
		ServerPlayNetworking.registerGlobalReceiver(CaravanWhistlePayload.ID, (payload, context) -> whistle(context.player()));
		ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> LAST.remove(handler.player.getUuid()));
	}

	/**
	 * A player whistles (the key, or the API): the whistle heard near by, then his caravan's answer, told in his action bar.
	 * Null when nothing happened (too soon after his last whistle, not playing).
	 */
	@Nullable
	public static CaravanCall.Outcome whistle(ServerPlayerEntity player) {
		if (player == null || !player.isAlive() || player.isRemoved() || player.isSpectator()) {
			return null;
		}
		ServerWorld world = player.getEntityWorld();
		int now = world.getServer().getTicks();
		Integer last = LAST.get(player.getUuid());
		MountAnswer mountAnswer = mounts; // 1.51.0 (équipe Z): a monture answers first (null: the caravan as before)
		if (!CaravanCall.cooledDown(now, last == null ? -1 : last)) {
			CaravanCall.Outcome mo = mountAnswer == null ? null : mountAnswer.second(player, now);
			if (mo != null) {
				return mo;
			}
			return CaravanRoute.secondWhistle(player, now); // 1.47 A: two whistles within 1.5 s: "suis-moi" (else ignored, as before)
		}
		heard(player, now);
		CaravanCall.Outcome mo = mountAnswer == null ? null : mountAnswer.first(player, now);
		if (mo != null) {
			return mo;
		}
		CaravanCall.Outcome stop = CaravanRoute.whistleWhileFollowing(player); // 1.47 A: a whistle while it follows: it stops
		if (stop != null) {
			return stop;
		}
		CaravanCall.Outcome o = call(player);
		tell(player, o);
		CaravanRoute.firstWhistle(player, now); // 1.47 A: maybe the first of two
		return o;
	}

	/** The whistle heard near by (his mouth, the same variant for everybody); the three seconds start again (1.51.0 Z: public, the montures' second whistle). */
	public static void heard(ServerPlayerEntity player, int now) {
		ServerWorld world = player.getEntityWorld();
		LAST.put(player.getUuid(), now);
		whistles++;
		CaravanWhistledPayload heard = new CaravanWhistledPayload(player.getId(), world.random.nextInt(5));
		ServerPlayNetworking.send(player, heard);
		for (ServerPlayerEntity other : PlayerLookup.tracking(player)) {
			if (other != player && other.squaredDistanceTo(player) < 96 * 96) {
				ServerPlayNetworking.send(other, heard);
			}
		}
	}

	/** His caravan's answer to his call (no whistle, no message: the API): it sets off when it can. */
	public static CaravanCall.Outcome call(ServerPlayerEntity player) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		CaravanEntity c = CaravanManager.active(player.getUuid());
		boolean summoned = c != null && !c.isRemoved();
		if (summoned) {
			c.bivouac149().whistled(c); // 1.49.0 (équipe B): a whistle folds the camp (its call goes on once the horse is hitched)
		}
		boolean sameWorld = summoned && c.getEntityWorld() == player.getEntityWorld();
		double d = sameWorld ? c.callDistance(player) : Double.NaN;
		boolean aboard = summoned && (c.driver() != null || player.getVehicle() == c);
		double range = cs.whistleRange + (summoned ? c.bondWhistleBonus() : 0); // 1.46.0: heard farther with the bond (2 hearts)
		CaravanCall.Outcome o = CaravanCall.outcome(cs.whistle, summoned, sameWorld, aboard, d, range);
		if (o == CaravanCall.Outcome.COMING) {
			c.startCall(player);
			calls++;
		}
		MedievalShips.LOGGER.debug("Caravan whistle of {}: {} (distance {})", player.getGameProfile().name(), o, d);
		return o;
	}

	/** The action bar's line for an outcome (none when the setting is off: he only whistled). */
	static void tell(ServerPlayerEntity player, CaravanCall.Outcome o) {
		Text t = switch (o) {
			case COMING -> Text.translatableWithFallback("medievalships.caravane.appel.arrive", "Votre caravane arrive.").formatted(Formatting.GREEN);
			case ALREADY_HERE -> Text.translatableWithFallback("medievalships.caravane.appel.deja_la", "Votre caravane est déjà là.")
					.formatted(Formatting.GREEN);
			case TOO_FAR -> Text.translatableWithFallback("medievalships.caravane.appel.trop_loin", "Votre caravane est trop loin.")
					.formatted(Formatting.YELLOW);
			case NONE -> Text.translatableWithFallback("medievalships.caravane.appel.aucune", "Vous n'avez pas de caravane invoquée.")
					.formatted(Formatting.YELLOW);
			case ABOARD -> Text.translatableWithFallback("medievalships.caravane.appel.a_bord", "Vous êtes déjà à bord de votre caravane.")
					.formatted(Formatting.YELLOW);
			case DISABLED -> null;
			case FOLLOWING -> Text.translatableWithFallback("medievalships.caravane.suis_moi.debut", "Votre caravane vous suit.").formatted(Formatting.GREEN); // 1.47 A
			case STOPPED -> Text.translatableWithFallback("medievalships.caravane.suis_moi.arret", "Votre caravane s'arrête et vous attend.")
					.formatted(Formatting.GREEN); // 1.47 A
		};
		if (t != null) {
			player.sendMessage(t, true);
		}
	}

	/** "Votre caravane est bloquée" (it stopped against a wall or at deep water on its way). */
	static void blocked(@Nullable ServerPlayerEntity player) {
		if (player != null) {
			player.sendMessage(Text.translatableWithFallback("medievalships.caravane.appel.bloquee", "Votre caravane est bloquée.")
					.formatted(Formatting.RED), true);
		}
	}

	/** Did this player whistle within the last {@code ticks} (the driver's own tunes keep quiet meanwhile)? */
	static boolean whistledWithin(ServerPlayerEntity player, int ticks) {
		Integer last = LAST.get(player.getUuid());
		return last != null && player.getEntityWorld().getServer().getTicks() - last <= ticks;
	}

	/** Forgets a player's last whistle (the gametest, to whistle again at once). */
	public static void forgetCooldown(UUID player) {
		LAST.remove(player);
	}
}
