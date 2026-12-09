package fr.medievalships.api;

import java.util.List;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.event.Event;
import net.fabricmc.fabric.api.event.EventFactory;

import net.minecraft.inventory.SimpleInventory;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.caravan.CaravanCoats;
import fr.medievalships.caravan.CaravanData;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.caravan.CaravanTrunk;
import fr.medievalships.caravan.CaravanWhistle;
import fr.medievalships.core.caravan.CaravanCall;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseCoat;

/**
 * The travelling caravans' Java API (1.42.0), for a server's own mods (mounts, groups, quests, shops): every method and
 * event runs on the server thread. A caravan is summoned like a mount: one per player, bound to him, dismissed when he
 * leaves; the callbacks let a mounts or parties mod decide who may summon and who may board.
 *
 * <pre>{@code
 * // the members of a party may ride in each other's caravans; nobody else (unless the owner listed him)
 * CaravanApi.PASSENGER_CHECK.register((caravan, player) -> MyParties.sameParty(caravan.owner(), player.getUuid()) ? Boolean.TRUE : null);
 * // no summoning in combat (a French message tells why)
 * CaravanApi.SUMMON_CHECK.register((owner, type, world, x, y, z) -> MyCombat.inCombat(owner) ? "Pas de caravane en plein combat." : null);
 * // the mounts mod hears of them
 * CaravanApi.SUMMONED.register((caravan, owner) -> MyMounts.onSummon(owner, caravan.caravanType().id()));
 * CaravanApi.DISMISSED.register((caravan, owner, reason) -> MyMounts.onDismiss(owner));
 * CaravanApi.MOUNTED.register((caravan, player, seat) -> MyQuests.onBoard(player, seat == 0));
 * }</pre>
 */
public final class CaravanApi {
	private CaravanApi() {
	}

	// ------------------------------------------------------------------ actions

	/**
	 * Summons a player's caravan in front of him (the place checked free), dismissing his previous one; null when it could
	 * not (no room, refused by {@link #SUMMON_CHECK}).
	 */
	@Nullable
	public static CaravanEntity summon(ServerPlayerEntity owner, CaravanType type) {
		return CaravanManager.summonInFront(owner, type).caravan();
	}

	/** Same at a given place and heading (no free-space check: the caller chose the spot). */
	@Nullable
	public static CaravanEntity summon(ServerPlayerEntity owner, CaravanType type, ServerWorld world, Vec3d pos, float yaw) {
		return CaravanManager.summonAt(owner, type, world, pos.x, pos.y, pos.z, yaw, false).caravan();
	}

	/** Dismisses a player's caravan (passengers set down beside it, horse and caravan gone together); false when he had none. */
	public static boolean dismiss(UUID owner) {
		return CaravanManager.dismiss(owner, "api");
	}

	/** {@link #dismiss(UUID)} for an online player. */
	public static boolean dismiss(ServerPlayerEntity owner) {
		return dismiss(owner.getUuid());
	}

	/** A player's summoned caravan, or null. */
	@Nullable
	public static CaravanEntity active(UUID owner) {
		return CaravanManager.active(owner);
	}

	/** {@link #active(UUID)} for an online player. */
	@Nullable
	public static CaravanEntity active(ServerPlayerEntity owner) {
		return active(owner.getUuid());
	}

	/** Every caravan that exists now. */
	public static List<CaravanEntity> all() {
		return CaravanManager.all();
	}

	/** Puts a player on a seat (the bench for the owner when free, else the first free seat), whoever he is; false when full. */
	public static boolean board(CaravanEntity caravan, ServerPlayerEntity player) {
		return CaravanManager.board(caravan, player);
	}

	/** Would this player be let in (owner, team, list, {@link #PASSENGER_CHECK}, setting {@code caravanPassengers})? */
	public static boolean mayBoard(CaravanEntity caravan, ServerPlayerEntity player) {
		return CaravanManager.mayBoard(caravan, player);
	}

	/** Adds a player to an owner's list ({@code /caravane autoriser}); false when already in it. */
	public static boolean authorize(MinecraftServer server, UUID owner, UUID player, String name) {
		return CaravanData.get(server).authorize(owner, player, name);
	}

	/** Removes a player from an owner's list ({@code /caravane retirer}); false when he was not in it. */
	public static boolean revoke(MinecraftServer server, UUID owner, UUID player) {
		return CaravanData.get(server).revoke(owner, player);
	}

	/**
	 * Puts a player on a given seat (1.43.0): 1 to 4 inside, 0 the driver's bench (its owner only); false when that seat is
	 * taken or not his. Like {@link #board(CaravanEntity, ServerPlayerEntity)}, whoever he is.
	 */
	public static boolean board(CaravanEntity caravan, ServerPlayerEntity player, int seat) {
		return CaravanManager.board(caravan, player, seat);
	}

	// ------------------------------------------------------------------ the travelling trunk (1.43.0)

	/**
	 * An owner's travelling trunk, live, to read or change (online or not; shared by his ten caravans; saved with the world):
	 * {@value CaravanTrunk#SIZE} slots, of which the screen shows the first {@link #trunkSize()} (and any further slot that
	 * holds something). Every change is seen at once by the players who have it open and is saved. Mind not to duplicate
	 * items: take them out ({@code removeStack}) before giving them elsewhere.
	 *
	 * <pre>{@code
	 * SimpleInventory trunk = CaravanApi.trunk(server, owner);
	 * ItemStack rest = trunk.addStack(new ItemStack(Items.BREAD, 16)); // what did not fit
	 * }</pre>
	 */
	public static SimpleInventory trunk(MinecraftServer server, UUID owner) {
		return CaravanTrunk.of(server, owner);
	}

	/** The slots a trunk's screen shows (the setting {@code caravanes.trunkRows} times nine). */
	public static int trunkSize() {
		return CaravanTrunk.size();
	}

	/**
	 * Opens a caravan's trunk for a player as Shift + right click does (the setting {@code caravanes.trunk}, near enough or
	 * aboard, allowed to board); false (and he is told why) when not.
	 */
	public static boolean openTrunk(CaravanEntity caravan, ServerPlayerEntity player) {
		return CaravanTrunk.open(caravan, player);
	}

	/** May this player use this caravan's trunk now (the checks of {@link #openTrunk}, made each tick while it is open)? */
	public static boolean mayUseTrunk(CaravanEntity caravan, ServerPlayerEntity player) {
		return CaravanTrunk.mayUse(caravan, player);
	}

	// ------------------------------------------------------------------ 1.44.0: the whistle, the coat, the driver's chatter

	/**
	 * The player whistles as with the key "Appeler ma caravane" (heard near by, three seconds between two, told in his
	 * action bar): his caravan comes when it can. Null when he could not whistle now (too soon, not playing).
	 */
	@Nullable
	public static CaravanCall.Outcome whistle(ServerPlayerEntity player) {
		return CaravanWhistle.whistle(player);
	}

	/**
	 * His caravan's answer to a call, without the whistle nor the message (a quest, a mounts mod): {@code COMING} when it
	 * sets off towards him; {@code TOO_FAR}, {@code NONE}, {@code ABOARD}, {@code ALREADY_HERE}, {@code DISABLED} otherwise.
	 * Never a summoning.
	 */
	public static CaravanCall.Outcome call(ServerPlayerEntity player) {
		return CaravanWhistle.call(player);
	}

	/** The coat an owner chose for his horse ({@code "bai"}, {@code "noir/balzanes"}; {@code ""}: each caravan's own). */
	public static String coat(MinecraftServer server, UUID owner) {
		return CaravanCoats.get(server, owner).encode();
	}

	/**
	 * Sets the coat of an owner's horse ({@link #coats()}, null or {@code "defaut"}: each caravan's own) and its markings
	 * ({@link #markings()}, null or empty: none), saved and shown at once on his caravan; false for an unknown word.
	 */
	public static boolean setCoat(MinecraftServer server, UUID owner, @Nullable String robe, @Nullable String marks) {
		HorseCoat.Robe r = null;
		if (robe != null && !robe.isBlank() && !robe.equalsIgnoreCase("defaut")) {
			r = HorseCoat.Robe.byId(robe);
			if (r == null) {
				return false;
			}
		}
		HorseCoat.Marks m = HorseCoat.Marks.byId(marks == null ? "" : marks);
		if (m == null) {
			return false;
		}
		CaravanCoats.set(server, owner, new HorseCoat.Choice(r, m));
		return true;
	}

	/** The coats one may choose ({@code "defaut"} first). */
	public static List<String> coats() {
		return HorseCoat.robeWords();
	}

	/** The markings one may choose ({@code "aucune"} first). */
	public static List<String> markings() {
		return HorseCoat.marksWords();
	}

	/**
	 * The driver whistles a tune ({@code tune} true) or says a word to his horse now, for everybody near by (index: the
	 * tune 0-5 or the words 0-17, -1 drawn); the settings and the trip are not checked. The line started.
	 */
	public static CaravanChatter.Line driverChatter(CaravanEntity caravan, boolean tune, int index) {
		return caravan.forceChatter(tune ? CaravanChatter.TUNE : CaravanChatter.TALK, index);
	}

	/**
	 * 1.48.1: the driver whistles a complete air now, for everybody near by ({@link fr.medievalships.core.caravan.CaravanAirs}:
	 * index 0-8, -1 drawn among those not heard yet); the settings and the trip are not checked. The line started. It stops
	 * (a short fade) when he gets down, at a change of step, a spur, a whistle, urgent words, or when the caravan goes.
	 */
	public static CaravanChatter.Line driverAir(CaravanEntity caravan, int index) {
		return caravan.forceAir(index);
	}

	// ------------------------------------------------------------------ the companion horse (1.46.0, team A)

	/**
	 * An owner's bond with his horse, 0 to 5 hearts (online or not; shared by his ten caravans). Its events (a heart gained,
	 * a meal, a stroke, a fright, a greeting, a name) are {@link fr.medievalships.caravan.CaravanBond}'s.
	 */
	public static int horseHearts(MinecraftServer server, UUID owner) {
		return fr.medievalships.caravan.CaravanBond.hearts(server, owner);
	}

	/** Adds points to an owner's bond (never down); the hearts gained. */
	public static int addHorseBond(MinecraftServer server, UUID owner, double points) {
		return fr.medievalships.caravan.CaravanBond.addPoints(server, owner, points);
	}

	/** The name an owner gave his horse ("" for none). */
	public static String horseName(MinecraftServer server, UUID owner) {
		return fr.medievalships.caravan.CaravanBond.name(server, owner);
	}

	/** Names an owner's horse ("" clears it); false when unchanged. */
	public static boolean setHorseName(MinecraftServer server, UUID owner, String name) {
		return fr.medievalships.caravan.CaravanBond.setName(server, owner, name);
	}

	/** The driver strokes his horse's neck as the key "Flatter le cheval" does; false when nothing happened. */
	public static boolean petHorse(ServerPlayerEntity driver) {
		return fr.medievalships.caravan.CaravanBond.pet(driver);
	}

	// ------------------------------------------------------------------ events

	@FunctionalInterface
	public interface Summoned {
		void onSummoned(CaravanEntity caravan, ServerPlayerEntity owner);
	}

	@FunctionalInterface
	public interface Dismissed {
		/**
		 * @param reason {@code renvoi} (item, command), {@code remplacee} (another one summoned), {@code deconnexion},
		 *               {@code api}, {@code kill}, {@code orpheline} (owner gone), {@code dechargee} (its chunk unloaded),
		 *               {@code arret} (server stopping), {@code supprimee} (anything else)
		 */
		void onDismissed(CaravanEntity caravan, @Nullable UUID owner, String reason);
	}

	@FunctionalInterface
	public interface Mounted {
		/** @param seat 0 the driver's bench, 1 to 4 inside */
		void onMounted(CaravanEntity caravan, ServerPlayerEntity player, int seat);
	}

	@FunctionalInterface
	public interface PassengerCheck {
		/** TRUE lets the player in, FALSE keeps him out (never the owner), null: no opinion (the other rules decide). */
		@Nullable
		Boolean check(CaravanEntity caravan, ServerPlayerEntity player);
	}

	@FunctionalInterface
	public interface SummonCheck {
		/** Null lets the summoning go on; a text (French, may be empty) refuses it and is shown to the player. */
		@Nullable
		String check(ServerPlayerEntity owner, CaravanType type, ServerWorld world, double x, double y, double z);
	}

	/** A caravan was summoned (item, command, API). */
	public static final Event<Summoned> SUMMONED = EventFactory.createArrayBacked(Summoned.class, listeners -> (caravan, owner) -> {
		for (Summoned l : listeners) {
			l.onSummoned(caravan, owner);
		}
	});

	/** A caravan is gone, with its horse (once per caravan). */
	public static final Event<Dismissed> DISMISSED = EventFactory.createArrayBacked(Dismissed.class, listeners -> (caravan, owner, reason) -> {
		for (Dismissed l : listeners) {
			l.onDismissed(caravan, owner, reason);
		}
	});

	/** A player took a seat. */
	public static final Event<Mounted> MOUNTED = EventFactory.createArrayBacked(Mounted.class, listeners -> (caravan, player, seat) -> {
		for (Mounted l : listeners) {
			l.onMounted(caravan, player, seat);
		}
	});

	/** Who may board besides the owner: one listener's FALSE keeps the player out, else one TRUE lets him in, else the other rules. */
	public static final Event<PassengerCheck> PASSENGER_CHECK = EventFactory.createArrayBacked(PassengerCheck.class, listeners -> (caravan, player) -> {
		Boolean verdict = null;
		for (PassengerCheck l : listeners) {
			Boolean v = l.check(caravan, player);
			if (v != null) {
				if (!v) {
					return Boolean.FALSE;
				}
				verdict = Boolean.TRUE;
			}
		}
		return verdict;
	});

	/** May a player summon now (a mounts mod: combat, zones, cooldowns)? The first refusal wins. */
	public static final Event<SummonCheck> SUMMON_CHECK = EventFactory.createArrayBacked(SummonCheck.class, listeners -> (owner, type, world, x, y, z) -> {
		for (SummonCheck l : listeners) {
			String r = l.check(owner, type, world, x, y, z);
			if (r != null) {
				return r;
			}
		}
		return null;
	});
}
