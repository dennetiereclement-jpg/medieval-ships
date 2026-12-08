package fr.medievalships.caravan;

import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.event.Event;
import net.fabricmc.fabric.api.event.EventFactory;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;

import net.minecraft.entity.Entity;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;

import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.HorseBond;
import fr.medievalships.core.caravan.HorseCare;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.network.CaravanPetPayload;

/**
 * The companion horse (1.46.0, team A), server side: the bond between an owner and his caravan's horse (0 to 5 hearts,
 * {@link HorseBond}), its name, and what happens to it (a heart gained, a meal, a stroke, a fright, a greeting), for the
 * driver's words ({@code CaravanChatter}, team C) and for a server's own mods. Every method and event runs on the server
 * thread. The bond and the name belong to the owner (like his horse's coat and his trunk): his ten caravans share them,
 * saved with the world ({@link CaravanData}).
 *
 * <pre>{@code
 * // the driver says something when a heart fills
 * CaravanBond.HEART_GAINED.register((server, owner, caravan, hearts, reason) -> { if (caravan != null) say(caravan, hearts); });
 * // or everything at once
 * CaravanBond.listen(new CaravanBond.Listener() {
 *     public void spooked(CaravanEntity c, CaravanBond.Fright f, Entity cause) { calmDown(c); }
 * });
 * }</pre>
 */
public final class CaravanBond {
	/** Strokes and meals accepted by the server, and hearts gained (the gametest). */
	public static int pets, meals, hearts;

	private CaravanBond() {
	}

	/** Why the bond grew. */
	public enum Reason {
		/** The road driven together (the owner on the driver's bench). */
		ROAD,
		/** A stroke on the neck (the key "Flatter le cheval"). */
		PET,
		/** A meal from the hand. */
		MEAL,
		/** {@link #addPoints}. */
		API
	}

	/** What frightened the horse. */
	public enum Fright {
		/** A hostile monster near the moving team at night: ears pinned, a snort, it looks at it. */
		MONSTER,
		/** An explosion near by: it shies (a brief slowdown) and neighs anxiously. */
		EXPLOSION
	}

	// ------------------------------------------------------------------ events

	public interface HeartGained {
		/**
		 * A heart filled (the HUD's little flash): {@code hearts} now (1..5); {@code caravan} the owner's caravan when it is
		 * summoned (null otherwise: {@link #addPoints} while it is not). Once per gain, even when several hearts fill at once
		 * (a large {@link #addPoints}).
		 */
		void onHeartGained(MinecraftServer server, UUID owner, @Nullable CaravanEntity caravan, int hearts, Reason reason);
	}

	public interface Fed {
		/** A player fed the horse ({@code spursBack}: the spurs that came back, the bonus one included). */
		void onFed(CaravanEntity caravan, ServerPlayerEntity player, HorseCare.Food food, int spursBack);
	}

	public interface Petted {
		/** The driver stroked its neck; {@code calmed}: right after a refusal of the spurs (the next one comes back faster). */
		void onPetted(CaravanEntity caravan, ServerPlayerEntity driver, boolean calmed);
	}

	public interface Spooked {
		/** The horse took fright: the monster ({@code cause}, else null) or the explosion at x, y, z. */
		void onSpooked(CaravanEntity caravan, Fright fright, @Nullable Entity cause, double x, double y, double z);
	}

	public interface Greeted {
		/** Five hearts: the horse greeted its owner coming near (a neigh, its head turned to him). */
		void onGreeted(CaravanEntity caravan, ServerPlayerEntity owner);
	}

	public interface Named {
		/** An owner named his horse ({@code name}; "" when he cleared it). */
		void onNamed(MinecraftServer server, UUID owner, String name);
	}

	public static final Event<HeartGained> HEART_GAINED = EventFactory.createArrayBacked(HeartGained.class,
			listeners -> (server, owner, caravan, h, reason) -> {
				for (HeartGained l : listeners) {
					l.onHeartGained(server, owner, caravan, h, reason);
				}
			});

	public static final Event<Fed> FED = EventFactory.createArrayBacked(Fed.class, listeners -> (caravan, player, food, back) -> {
		for (Fed l : listeners) {
			l.onFed(caravan, player, food, back);
		}
	});

	public static final Event<Petted> PETTED = EventFactory.createArrayBacked(Petted.class, listeners -> (caravan, driver, calmed) -> {
		for (Petted l : listeners) {
			l.onPetted(caravan, driver, calmed);
		}
	});

	public static final Event<Spooked> SPOOKED = EventFactory.createArrayBacked(Spooked.class, listeners -> (caravan, fright, cause, x, y, z) -> {
		for (Spooked l : listeners) {
			l.onSpooked(caravan, fright, cause, x, y, z);
		}
	});

	public static final Event<Greeted> GREETED = EventFactory.createArrayBacked(Greeted.class, listeners -> (caravan, owner) -> {
		for (Greeted l : listeners) {
			l.onGreeted(caravan, owner);
		}
	});

	public static final Event<Named> NAMED = EventFactory.createArrayBacked(Named.class, listeners -> (server, owner, name) -> {
		for (Named l : listeners) {
			l.onNamed(server, owner, name);
		}
	});

	/** All the events at once (the driver's words, team C): override what you need. */
	public interface Listener {
		default void heartGained(MinecraftServer server, UUID owner, @Nullable CaravanEntity caravan, int hearts, Reason reason) {
		}

		default void fed(CaravanEntity caravan, ServerPlayerEntity player, HorseCare.Food food, int spursBack) {
		}

		default void petted(CaravanEntity caravan, ServerPlayerEntity driver, boolean calmed) {
		}

		default void spooked(CaravanEntity caravan, Fright fright, @Nullable Entity cause) {
		}

		default void greeted(CaravanEntity caravan, ServerPlayerEntity owner) {
		}
	}

	/** Registers a {@link Listener} on every event. */
	public static void listen(Listener l) {
		HEART_GAINED.register(l::heartGained);
		FED.register(l::fed);
		PETTED.register(l::petted);
		SPOOKED.register((caravan, fright, cause, x, y, z) -> l.spooked(caravan, fright, cause));
		GREETED.register(l::greeted);
	}

	// ------------------------------------------------------------------ the bond and the name

	/** An owner's hearts (0..5), online or not. */
	public static int hearts(MinecraftServer server, UUID owner) {
		return CaravanData.get(server).bond(owner).hearts();
	}

	/** An owner's bond points. */
	public static double points(MinecraftServer server, UUID owner) {
		return CaravanData.get(server).bond(owner).points();
	}

	/** The hearts and the next one's fill as one number (2.4: two hearts, the third 40 % full). */
	public static double level(MinecraftServer server, UUID owner) {
		return CaravanData.get(server).bond(owner).level(settings().bondHearts);
	}

	/** The name an owner gave his horse ("" for none). */
	public static String name(MinecraftServer server, UUID owner) {
		return CaravanData.get(server).horseName(owner);
	}

	/** A caravan's hearts as everybody sees them (synced: server or client). */
	public static int hearts(CaravanEntity caravan) {
		return caravan.bondHearts();
	}

	/** A caravan's horse's name as everybody sees it (synced; "" for none). */
	public static String name(CaravanEntity caravan) {
		return caravan.horseName();
	}

	/**
	 * Adds points to an owner's bond (never down: a negative amount does nothing); returns the hearts gained, each one told
	 * by {@link #HEART_GAINED} and shown by his caravan when it is summoned.
	 */
	public static int addPoints(MinecraftServer server, UUID owner, double amount) {
		return gain(server, owner, amount, Reason.API);
	}

	/** Names an owner's horse ("" clears it; cleaned, at most {@value HorseCare#NAME_MAX} characters); false when unchanged. */
	public static boolean setName(MinecraftServer server, UUID owner, String name) {
		CaravanData d = CaravanData.get(server);
		if (!d.setHorseName(owner, name)) {
			return false;
		}
		CaravanEntity c = CaravanManager.active(owner);
		if (c != null && !c.isRemoved()) {
			c.refreshBond();
		}
		NAMED.invoker().onNamed(server, owner, d.horseName(owner));
		return true;
	}

	/** Test hook (the gametest): forgets an owner's bond and name (the bond never goes down otherwise). */
	public static void testForget(MinecraftServer server, UUID owner) {
		CaravanData.get(server).forgetHorse(owner);
		CaravanEntity c = CaravanManager.active(owner);
		if (c != null && !c.isRemoved()) {
			c.refreshBond();
		}
	}

	/** Server: the bond grows; the hearts gained are told and shown. */
	static int gain(MinecraftServer server, UUID owner, double amount, Reason reason) {
		CaravanSettings cs = settings();
		int gained = CaravanData.get(server).addBond(owner, amount, cs.bondHearts);
		CaravanEntity c = CaravanManager.active(owner);
		if (c != null && c.isRemoved()) {
			c = null;
		}
		if (c != null) {
			c.refreshBond();
			if (gained > 0) {
				c.heartGained();
			}
		}
		if (gained > 0) {
			hearts += gained;
			int now = CaravanData.get(server).bond(owner).hearts();
			HEART_GAINED.invoker().onHeartGained(server, owner, c, now, reason);
		}
		return gained;
	}

	/** The food an item stack is for the horse, or null. */
	@Nullable
	public static HorseCare.Food food(ItemStack stack) {
		if (stack == null || stack.isEmpty()) {
			return null;
		}
		return HorseCare.Food.of(Registries.ITEM.getId(stack.getItem()).toString());
	}

	static CaravanSettings settings() {
		return ConfigManager.server().caravanes;
	}

	// ------------------------------------------------------------------ the stroke (the key)

	/** The payload and its handler. Called once from {@link Caravans#onInitialize}. */
	public static void register() {
		PayloadTypeRegistry.playC2S().register(CaravanPetPayload.ID, CaravanPetPayload.CODEC);
		ServerPlayNetworking.registerGlobalReceiver(CaravanPetPayload.ID, (payload, context) -> pet(context.player()));
		// 1.46.0 (integration): the driver's words on the horse's events (CaravanChatterEvents, team C)
		CaravanChatterEvents.horseName = CaravanBond::name;
		HEART_GAINED.register((server, owner, caravan, h, reason) -> {
			if (caravan != null) {
				CaravanChatterEvents.heartGained(caravan, h);
			}
		});
		FED.register((caravan, player, food, back) -> CaravanChatterEvents.meal(caravan, food.name().toLowerCase(java.util.Locale.ROOT)));
		SPOOKED.register((caravan, fright, cause, x, y, z) -> CaravanChatterEvents.fright(caravan, fright == Fright.EXPLOSION));
	}

	/**
	 * The driver strokes his horse's neck (the key "Flatter le cheval", or the API): only while he drives his caravan, once
	 * every {@code caravanes.petCooldownSeconds}. False when nothing happened.
	 */
	public static boolean pet(ServerPlayerEntity player) {
		if (player == null || !player.isAlive() || player.isRemoved() || player.isSpectator()) {
			return false;
		}
		if (!(player.getVehicle() instanceof CaravanEntity c) || c.driver() != player) {
			return false;
		}
		boolean done = c.pet(player);
		if (done) {
			pets++;
		}
		return done;
	}
}
