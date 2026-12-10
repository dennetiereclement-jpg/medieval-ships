package fr.medievalships.caravan;

import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.event.Event;
import net.fabricmc.fabric.api.event.EventFactory;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.player.UseEntityCallback;

import net.minecraft.entity.Entity;
import net.minecraft.entity.attribute.EntityAttributes;
import net.minecraft.entity.ai.brain.EntityLookTarget;
import net.minecraft.entity.ai.brain.MemoryModuleType;
import net.minecraft.entity.ai.brain.WalkTarget;
import net.minecraft.entity.ai.pathing.EntityNavigation;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.entity.mob.Monster;
import net.minecraft.entity.passive.AnimalEntity;
import net.minecraft.entity.passive.AxolotlEntity;
import net.minecraft.entity.passive.IronGolemEntity;
import net.minecraft.entity.passive.MerchantEntity;
import net.minecraft.entity.passive.TameableEntity;
import net.minecraft.entity.passive.VillagerEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Formatting;
import net.minecraft.util.Hand;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCargoRules;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSeating;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.HorseCare;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.tent.Seats;

/**
 * Beasts, passengers and villages (1.47.0, team B), server side; one per caravan ({@link CaravanEntity#cargo}).
 *
 * <ul>
 * <li><b>Beasts tied behind</b>: a lead in hand and beasts held on a leash, a right click on the caravan (on foot): the
 * leashes go to the caravan (the vanilla rope, drawn to the rear of the body: {@link CaravanEntity#getLeashPos}),
 * {@code maxLeashed} at most. The beasts walk behind it, each at its place ({@link CaravanCargoRules#slots}), led by their
 * own navigation (the vanilla walk to the holder is replaced for them: {@code CaravanLeashMixin}); with beasts tied, the
 * step is held at {@code leashedMaxTier} and the driver says so. A click on a beast takes its leash back (as from a
 * fence). Dismissed, its owner gone, removed: the leashes go back to the owner when he is near, else they fall as lead
 * items at the beasts' feet (never lost, never doubled).</li>
 * <li><b>Passengers</b>: Shift + right click with a lead in hand: the villagers and small animals held on a leash board
 * (their lead back in the player's inventory), else the nearest villager; seats 1 to 4 only, never a hostile monster,
 * the players always first (a player boarding a full caravan sets a creature down). Shift + right click with an empty
 * hand on the rear door by its owner: they step down at the door. Its owner far away: they step down beside it.</li>
 * <li><b>Villages</b> ({@code villageLife}): rolling through a village, the villagers near by turn their heads to it, a
 * couple of children run beside it a few seconds (never out of the village), a golem may hold a flower out to a horse
 * whose bond is full. A scan every second, bounded, only while it rolls.</li>
 * </ul>
 */
public final class CaravanCargo {
	// ------------------------------------------------------------------ events (server)

	public interface AnimalTied {
		/** A player tied a beast behind a caravan ({@code owner}: the caravan's). */
		void onAnimalTied(CaravanEntity caravan, @Nullable UUID owner, ServerPlayerEntity player, MobEntity animal);
	}

	public interface MobBoarded {
		/** A creature (not a player) boarded a caravan, on seat {@code seat} (1 to 4), put there by {@code player}. */
		void onMobBoarded(CaravanEntity caravan, @Nullable UUID owner, ServerPlayerEntity player, MobEntity mob, int seat);
	}

	public static final Event<AnimalTied> ANIMAL_TIED = EventFactory.createArrayBacked(AnimalTied.class, listeners -> (caravan, owner, player, animal) -> {
		for (AnimalTied l : listeners) {
			l.onAnimalTied(caravan, owner, player, animal);
		}
	});

	public static final Event<MobBoarded> MOB_BOARDED = EventFactory.createArrayBacked(MobBoarded.class,
			listeners -> (caravan, owner, player, mob, seat) -> {
				for (MobBoarded l : listeners) {
					l.onMobBoarded(caravan, owner, player, mob, seat);
				}
			});

	/** Gametest: the vanilla walk to the holder replaced for a tied beast (the mixin works), how many times. */
	public static int leashWalksReplaced;
	/** Gametest: counted as in a village (true/false) instead of the villages' points of interest (null). */
	@Nullable
	public static Boolean testVillage;

	/** A tied beast lagging this far behind its place is brought back to it at once (blocks). */
	private static final double LEASH_RETURN_RANGE = 10.0;
	private static final int MAX_TIED = CaravanCargoRules.MAX_LEASHED;

	private final CaravanEntity caravan;
	/** The beasts tied behind (their UUIDs, in the order they were tied). */
	private final List<UUID> tied = new ArrayList<>(MAX_TIED);
	/** This tick's tied beasts found in the world, and their places (local {x, z}). */
	private final MobEntity[] live = new MobEntity[MAX_TIED];
	private int liveCount;
	private double[][] slots = new double[0][];
	private final int[] slotIds = new int[MAX_TIED];
	private int slotCount = -1;
	/** Each beast's last path: when, and to where. */
	private final long[] pathAt = new long[MAX_TIED];
	private final double[] pathX = new double[MAX_TIED], pathZ = new double[MAX_TIED];
	private int ticks;
	private int packedSent = -1;
	private long capToldAt = Long.MIN_VALUE;
	@Nullable
	private double[] body;
	// villages
	private final VillagerEntity[] kids = new VillagerEntity[CaravanCargoRules.MAX_CHILDREN];
	private final long[] kidUntil = new long[CaravanCargoRules.MAX_CHILDREN];
	@Nullable
	private IronGolemEntity golem;
	private long golemUntil, golemNext;
	// the gametest's counts
	private int tiedTotal, untiedTotal, toOwner, dropped, boardedTotal, unloadedAtDoor, setDown, capRefusals, looks, kidRuns, flowers, fetched;

	CaravanCargo(CaravanEntity caravan) {
		this.caravan = caravan;
	}

	private double[] body() {
		if (body == null) {
			body = caravan.spec().bodyBounds();
		}
		return body;
	}

	/** Server, at the mod's start: a click on a tied beast takes its leash back; creatures set down when their owner goes far. */
	static void register() {
		UseEntityCallback.EVENT.register((player, world, hand, entity, hit) -> {
			// the position-less click only (the one that follows the click "at" a place): acted on once
			if (world.isClient() || hit != null || hand != Hand.MAIN_HAND || !(entity instanceof MobEntity mob) || player.isSpectator()
					|| !(mob.getLeashHolder() instanceof CaravanEntity c) || !(player instanceof ServerPlayerEntity sp)) {
				return ActionResult.PASS;
			}
			ItemStack st = player.getMainHandStack();
			if (!st.isEmpty() && !st.isOf(Items.LEAD)) {
				return ActionResult.PASS;
			}
			if (!c.isOwner(sp) && !CaravanManager.mayBoard(c, sp)) {
				sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.betes.pas_a_vous", "Cette bête est attachée à la caravane de %s.",
						c.ownerName()).formatted(Formatting.RED), true);
				return ActionResult.FAIL;
			}
			c.cargo.untie(mob, sp);
			return ActionResult.SUCCESS;
		});
		ServerTickEvents.END_SERVER_TICK.register(CaravanCargo::serverTick);
	}

	private static void serverTick(MinecraftServer server) {
		if (server.getTicks() % 20 != 7) {
			return;
		}
		CaravanSettings cs = ConfigManager.server().caravanes;
		for (CaravanEntity c : CaravanManager.all()) {
			c.cargo.guard(server, cs);
		}
	}

	// ------------------------------------------------------------------ clicks on the caravan

	/**
	 * A right click on the caravan ({@link CaravanEntity#interact}, first): beasts tied, creatures boarding or stepping down
	 * at the door; null when this is none of those (everything else as before: boarding, the trunk, the horse's care).
	 */
	@Nullable
	public static ActionResult interact(CaravanEntity c, PlayerEntity player, Hand hand) {
		if (hand != Hand.MAIN_HAND || player.hasVehicle() || player.isSpectator() || c.getEntityWorld().isClient()
				|| !(player instanceof ServerPlayerEntity sp) || !(c.getEntityWorld() instanceof ServerWorld world)) {
			return null; // the client's own answer stays as before; the server decides
		}
		CaravanSettings cs = ConfigManager.server().caravanes;
		ItemStack st = sp.getMainHandStack();
		if (st.isOf(Items.LEAD)) {
			List<MobEntity> held = heldBy(world, sp);
			if (held.isEmpty()) {
				if (sp.isSneaking() && cs.mobPassengers && (c.isOwner(sp) || CaravanManager.mayBoard(c, sp))) {
					return c.cargo.boardVillager(world, sp);
				}
				return null;
			}
			if (sp.isSneaking() ? !cs.mobPassengers : !cs.leashBeasts || cs.maxLeashed <= 0) {
				return null;
			}
			if (!c.isOwner(sp) && !CaravanManager.mayBoard(c, sp)) {
				sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.betes.refus", "Vous n'êtes pas autorisé à charger la caravane de %s.",
						c.ownerName()).formatted(Formatting.RED), true);
				return ActionResult.FAIL;
			}
			return sp.isSneaking() ? c.cargo.boardHeld(sp, held) : c.cargo.tie(world, sp, held, cs);
		}
		if (sp.isSneaking() && st.isEmpty() && c.isOwner(sp) && c.cargo.riders() > 0) {
			Vec3d eye = sp.getEyePos(), dir = sp.getRotationVector();
			if (CaravanCargoRules.doorClick(c.solidBoxes(), c.cargo.body()[2], eye.x, eye.y, eye.z, dir.x, dir.y, dir.z, HorseCare.REACH)) {
				return c.cargo.unloadAtDoor(world, sp);
			}
		}
		return null;
	}

	/** The mobs a player holds on a leash near him, nearest first. */
	private static List<MobEntity> heldBy(ServerWorld world, ServerPlayerEntity sp) {
		List<MobEntity> l = world.getEntitiesByClass(MobEntity.class, sp.getBoundingBox().expand(12), e -> e.isAlive() && e.getLeashHolder() == sp);
		l.sort(Comparator.comparingDouble(e -> e.squaredDistanceTo(sp)));
		return l;
	}

	/** Lead in hand, beasts held: they are tied behind (as many as there is room for). */
	private ActionResult tie(ServerWorld world, ServerPlayerEntity sp, List<MobEntity> held, CaravanSettings cs) {
		int room = cs.maxLeashed - tied.size();
		int done = 0, far = 0;
		double[] hook = rearWorld(1.0);
		double reach = CaravanCargoRules.FETCH_DISTANCE * CaravanCargoRules.FETCH_DISTANCE;
		for (MobEntity mob : held) {
			if (done >= room) {
				break;
			}
			if (mob.hasPassengers() || tied.contains(mob.getUuid())) {
				continue;
			}
			if (mob.squaredDistanceTo(hook[0], hook[1], hook[2]) > reach) {
				far++; // too far from the rear: the vanilla leash would snap at once; it stays with the player
				continue;
			}
			mob.attachLeash(caravan, true);
			if (mob.getLeashHolder() != caravan) {
				continue;
			}
			tied.add(mob.getUuid());
			slotCount = -1;
			done++;
			tiedTotal++;
			try {
				ANIMAL_TIED.invoker().onAnimalTied(caravan, caravan.owner(), sp, mob);
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.error("A CaravanCargo.ANIMAL_TIED listener failed", e);
			}
		}
		if (done == 0) {
			sp.sendMessage((far > 0 && room > 0 ? Text.translatableWithFallback("medievalships.caravane.betes.trop_loin",
					"Approchez vos bêtes de l'arrière de la caravane pour les attacher.")
					: Text.translatableWithFallback("medievalships.caravane.betes.plein", "Pas plus de %s bêtes attachées derrière la caravane.",
							cs.maxLeashed)).formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		world.playSound(null, hook[0], hook[1], hook[2], SoundEvents.ITEM_LEAD_TIED, SoundCategory.NEUTRAL, 1.0f, 1.0f);
		int tier = CaravanCargoRules.capTier(cs.leashedMaxTier);
		String pace = tier == CaravanGears.SLOW ? "au pas" : tier == CaravanGears.MEDIUM ? "au trot" : "";
		if (done < held.size() && tied.size() >= cs.maxLeashed) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.betes.attachees_plein",
					"%s bête(s) attachée(s) derrière (pas plus de %s).", done, cs.maxLeashed).formatted(Formatting.YELLOW), true);
		} else if (pace.isEmpty()) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.betes.attachees", "%s bête(s) attachée(s) derrière la caravane.", done)
					.formatted(Formatting.GREEN), true);
		} else {
			sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.betes.attachees_allure",
					"%s bête(s) attachée(s) derrière la caravane : on ira %s.", done, pace).formatted(Formatting.GREEN), true);
		}
		caravan.situationEvent(CaravanChatter.Situation.TIED);
		return ActionResult.SUCCESS;
	}

	/** A click on a tied beast: its leash back in the player's hand (as from a fence). */
	void untie(MobEntity mob, ServerPlayerEntity sp) {
		mob.attachLeash(sp, true);
		tied.remove(mob.getUuid());
		slotCount = -1;
		untiedTotal++;
		mob.getNavigation().stop();
		sp.getEntityWorld().playSound(null, mob.getX(), mob.getY() + 0.5, mob.getZ(), SoundEvents.ITEM_LEAD_UNTIED, SoundCategory.NEUTRAL, 0.8f, 1.0f);
	}

	/** Shift + right click, lead in hand, creatures held: those who may ride board (their lead given back). */
	private ActionResult boardHeld(ServerPlayerEntity sp, List<MobEntity> held) {
		int boarded = 0;
		boolean other = false, full = false;
		for (MobEntity mob : held) {
			if (!eligible(mob)) {
				other = true;
				continue;
			}
			if (CaravanSeating.seatForCreature(occupied()) < 0) {
				full = true;
				break;
			}
			if (boardMob(sp, mob, true)) {
				boarded++;
			}
		}
		if (boarded > 0) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.passagers.montes", "%s passager(s) à bord.", boarded)
					.formatted(Formatting.GREEN), true);
			return ActionResult.SUCCESS;
		}
		sp.sendMessage((full ? Text.translatableWithFallback("medievalships.caravane.passagers.plein", "Plus de place à l'intérieur.")
				: other ? Text.translatableWithFallback("medievalships.caravane.passagers.trop_grand",
						"Cette bête ne monte pas à l'intérieur : attachez-la derrière (clic droit sans Maj).")
						: Text.translatableWithFallback("medievalships.caravane.passagers.refus", "Personne ne peut monter."))
				.formatted(Formatting.YELLOW), true);
		return ActionResult.FAIL;
	}

	/** Shift + right click, lead in hand, nobody held: the nearest villager (within 4 blocks) boards; null when none. */
	@Nullable
	private ActionResult boardVillager(ServerWorld world, ServerPlayerEntity sp) {
		List<MerchantEntity> l = world.getEntitiesByClass(MerchantEntity.class, sp.getBoundingBox().expand(4, 2, 4),
				v -> v.isAlive() && !v.hasVehicle() && !v.isSleeping() && !v.hasCustomer());
		if (l.isEmpty()) {
			return null;
		}
		l.sort(Comparator.comparingDouble(e -> e.squaredDistanceTo(sp)));
		if (CaravanSeating.seatForCreature(occupied()) < 0) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.passagers.plein", "Plus de place à l'intérieur.").formatted(Formatting.YELLOW),
					true);
			return ActionResult.FAIL;
		}
		if (!boardMob(sp, l.get(0), false)) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.passagers.refus", "Personne ne peut monter.").formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.passagers.montes", "%s passager(s) à bord.", 1).formatted(Formatting.GREEN), true);
		return ActionResult.SUCCESS;
	}

	/** A creature boards (its leash off first, its lead back to the player unless in creative); false when it could not. */
	private boolean boardMob(ServerPlayerEntity sp, MobEntity mob, boolean leashed) {
		if (leashed) {
			mob.detachLeashWithoutDrop();
		}
		boolean ok = mob.startRiding(caravan) && mob.getVehicle() == caravan;
		if (!ok) {
			if (leashed) {
				mob.attachLeash(sp, true);
			}
			return false;
		}
		if (leashed && !sp.isCreative()) {
			sp.getInventory().offerOrDrop(new ItemStack(Items.LEAD));
		}
		boardedTotal++;
		try {
			MOB_BOARDED.invoker().onMobBoarded(caravan, caravan.owner(), sp, mob, caravan.seatOf(mob));
		} catch (RuntimeException e) {
			MedievalShips.LOGGER.error("A CaravanCargo.MOB_BOARDED listener failed", e);
		}
		caravan.situationEvent(CaravanChatter.Situation.BOARDED);
		return true;
	}

	/** The owner, Shift + right click with an empty hand on the rear door: the creatures step down at the door. */
	private ActionResult unloadAtDoor(ServerWorld world, ServerPlayerEntity sp) {
		double[][] spots = CaravanCargoRules.doorSpots(body()[2]);
		ShipPose p = caravan.pose();
		int k = 0;
		for (Entity e : List.copyOf(caravan.getPassengerList())) {
			if (e instanceof PlayerEntity) {
				continue;
			}
			e.stopRiding();
			unloadedAtDoor++;
			while (k < spots.length) {
				double[] w = p.toWorld(spots[k][0], 0, spots[k][1]);
				k++;
				Vec3d spot = Seats.standingSpot(world, e, w[0], caravan.getY() + 1.6, w[2], caravan.getYaw(), caravan.getY());
				if (spot != null && Math.abs(spot.y - caravan.getY()) < 2.5
						&& !CaravanHull.overlaps(caravan.solidBoxes(), spot.x, spot.y, spot.z, e.getWidth() / 2 + 0.05, e.getHeight())) {
					e.requestTeleport(spot.x, spot.y, spot.z);
					break;
				}
			}
		}
		sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.passagers.descendent", "Les passagers descendent à la porte.")
				.formatted(Formatting.GREEN), true);
		return ActionResult.SUCCESS;
	}

	// ------------------------------------------------------------------ seats (CaravanEntity)

	/** Server: the seats held now (one entry per seat). */
	private boolean[] occupied() {
		boolean[] o = new boolean[CaravanSpec.SEATS];
		for (Entity e : caravan.getPassengerList()) {
			int s = caravan.seatOf(e);
			if (s >= 0 && s < o.length) {
				o[s] = true;
			}
		}
		return o;
	}

	/** Server: the seats held by creatures (not players), one entry per seat. */
	boolean[] beastSeats() {
		boolean[] o = new boolean[CaravanSpec.SEATS];
		for (Entity e : caravan.getPassengerList()) {
			int s = caravan.seatOf(e);
			if (!(e instanceof PlayerEntity) && s >= 0 && s < o.length) {
				o[s] = true;
			}
		}
		return o;
	}

	/** The creatures (not players) aboard. */
	public int riders() {
		int n = 0;
		for (Entity e : caravan.getPassengerList()) {
			if (!(e instanceof PlayerEntity)) {
				n++;
			}
		}
		return n;
	}

	/** Server: a player is about to take this seat: a creature on it steps down for him (players first). */
	void makeRoom(int seat) {
		if (seat <= CaravanSpec.DRIVER) {
			return;
		}
		for (Entity e : List.copyOf(caravan.getPassengerList())) {
			if (!(e instanceof PlayerEntity) && caravan.seatOf(e) == seat) {
				e.stopRiding();
				setDown++;
			}
		}
	}

	/** May this creature board now (a creature that may ride, a free seat inside, passengers allowed)? Players: as before. */
	boolean mayCarry(Entity passenger) {
		if (passenger instanceof PlayerEntity) {
			return true;
		}
		return ConfigManager.server().caravanes.mobPassengers && eligible(passenger) && (caravan.getEntityWorld().isClient()
				|| CaravanSeating.seatForCreature(occupied()) >= 0);
	}

	/** May this creature sit inside (a villager or a small animal, never a hostile monster)? */
	public static boolean eligible(Entity e) {
		return e instanceof MobEntity && CaravanCargoRules.mayRide(e instanceof Monster, e instanceof MerchantEntity, e instanceof AnimalEntity,
				e instanceof AxolotlEntity, e.getWidth(), e.getHeight());
	}

	/**
	 * The height a creature's riding point is raised by on its seat (0 for a player): a villager sits like a player, a small
	 * animal on the bench, whatever its own riding point.
	 */
	static double seatLift(Entity passenger, Entity vehicle) {
		if (passenger instanceof PlayerEntity) {
			return 0;
		}
		return CaravanCargoRules.feetDrop(passenger instanceof MerchantEntity) + passenger.getVehicleAttachmentPos(vehicle).y;
	}

	/** Server: a creature took a seat: a dog, a cat, a parrot sits. */
	void tookSeat(Entity passenger) {
		if (passenger instanceof TameableEntity t) {
			t.setInSittingPose(true);
		}
	}

	/** Server: a creature left its seat: it sits again only if it was told to sit. */
	void leftSeat(Entity passenger) {
		if (passenger instanceof TameableEntity t) {
			t.setInSittingPose(t.isSitting());
		}
	}

	/** Every second (the server's tick): the creatures step down when the owner is gone far, or when passengers are off. */
	private void guard(MinecraftServer server, CaravanSettings cs) {
		if (riders() == 0 || !(caravan.getEntityWorld() instanceof ServerWorld world)) {
			return;
		}
		UUID o = caravan.owner();
		ServerPlayerEntity p = o == null ? null : server.getPlayerManager().getPlayer(o);
		double r = cs.passengersStayRange;
		if (cs.mobPassengers && p != null && p.getEntityWorld() == world && p.squaredDistanceTo(caravan) <= r * r) {
			return;
		}
		for (Entity e : List.copyOf(caravan.getPassengerList())) {
			if (!(e instanceof PlayerEntity)) {
				e.stopRiding();
				setDown++;
			}
		}
	}

	// ------------------------------------------------------------------ driving with beasts tied

	/**
	 * Server, the driver's keys read: with beasts tied, the step held at {@code leashedMaxTier} (a press over it undone,
	 * the driver says why); the input to use.
	 */
	CaravanMotion.Input capDriving(ServerWorld world, @Nullable Entity driver, CaravanGears gears, CaravanGears.Mode mode, CaravanMotion.Input input,
			CaravanSettings cs, double groundFactor, int steer, double speed) {
		int max = CaravanCargoRules.capTier(cs.leashedMaxTier);
		if (liveCount == 0 || max >= CaravanGears.FAST) {
			return input;
		}
		if (mode == CaravanGears.Mode.PALIERS) {
			if (!gears.cap(max)) {
				return input;
			}
			capRefusals++;
			tellCap(world, driver, max);
			return CaravanMotion.Input.toward(cs.stepSpeed(gears.gear()) * groundFactor, steer);
		}
		double top = cs.stepSpeed(max) * groundFactor;
		if (input.throttle() > 0 && speed >= top - 0.005) {
			return CaravanMotion.Input.toward(top, steer);
		}
		return input;
	}

	private void tellCap(ServerWorld world, @Nullable Entity driver, int max) {
		long now = world.getTime();
		if (now - capToldAt < 60) {
			return;
		}
		capToldAt = now;
		caravan.situationEvent(CaravanChatter.Situation.CAPPED);
		if (driver instanceof ServerPlayerEntity sp) {
			sp.sendMessage(Text.translatableWithFallback(max == CaravanGears.SLOW ? "medievalships.caravane.betes.plafond_pas" : "medievalships.caravane.betes.plafond",
					max == CaravanGears.SLOW ? "Des bêtes sont attachées derrière : pas plus vite que le pas." : "Des bêtes sont attachées derrière : pas plus vite que le trot.")
					.formatted(Formatting.GOLD), true);
		}
	}

	// ------------------------------------------------------------------ each tick

	/** Server, each tick of its caravan: the tied beasts led to their places, the creatures aboard, village life, the HUD's word. */
	void tick(ServerWorld world, CaravanMotion m, CaravanSettings cs, boolean driven) {
		// 1.49.0 (équipe O3): timed for the server bench (fr.medievalships.core.ServerPerf)
		long perf0 = System.nanoTime();
		tickTimed149(world, m, cs, driven);
		fr.medievalships.core.ServerPerf.time(fr.medievalships.core.ServerPerf.CARGO, perf0);
	}

	private void tickTimed149(ServerWorld world, CaravanMotion m, CaravanSettings cs, boolean driven) {
		ticks++;
		resolve(world, cs);
		if (liveCount > 0) {
			lead(world, m);
		}
		if (ticks % 20 == 3) {
			for (Entity e : caravan.getPassengerList()) {
				if (e instanceof TameableEntity t && !t.isInSittingPose()) {
					t.setInSittingPose(true);
				}
			}
		}
		village(world, m, cs);
		int riders = riders();
		int packed = CaravanCargoRules.pack(liveCount, liveCount > 0 ? CaravanCargoRules.capTier(cs.leashedMaxTier) : 0, riders);
		if (packed != packedSent) {
			packedSent = packed;
			caravan.cargoSync(packed);
		}
	}

	/** The tied beasts found in the world this tick (gone, freed by the vanilla rules: forgotten); a beast come back adopted. */
	private void resolve(ServerWorld world, CaravanSettings cs) {
		liveCount = 0;
		for (int i = 0; i < tied.size(); i++) {
			Entity e = world.getEntity(tied.get(i));
			if (!(e instanceof MobEntity mob) || !mob.isAlive() || mob.getLeashHolder() != caravan) {
				tied.remove(i--);
				slotCount = -1;
				continue;
			}
			if (liveCount < live.length) {
				live[liveCount++] = mob;
			}
		}
		if (ticks % 40 == 11 && tied.size() < MAX_TIED) {
			// a beast whose chunk was unloaded and loaded again finds its holder by itself: led again
			for (MobEntity mob : world.getEntitiesByClass(MobEntity.class, new Box(caravan.getBlockPos()).expand(16, 8, 16),
					e -> e.isAlive() && e.getLeashHolder() == caravan)) {
				if (!tied.contains(mob.getUuid()) && tied.size() < MAX_TIED) {
					tied.add(mob.getUuid());
					slotCount = -1;
				}
			}
		}
		if (liveCount > 0 && (!cs.leashBeasts || cs.maxLeashed <= 0)) {
			release("reglage");
		}
	}

	/** The tied beasts walk to their places behind the body (their own navigation, at the team's pace). */
	private void lead(ServerWorld world, CaravanMotion m) {
		if (slotCount != liveCount || !sameIds()) {
			double[] w = new double[liveCount];
			for (int i = 0; i < liveCount; i++) {
				w[i] = live[i].getWidth();
				slotIds[i] = live[i].getId();
			}
			double[] b = body();
			slots = CaravanCargoRules.slots(b[2], w, b[3] - b[0]);
			slotCount = liveCount;
		}
		ShipPose p = caravan.pose();
		double c = p.cos(), s = p.sin();
		double speed = m.speed;
		boolean moving = Math.abs(speed) > 0.02;
		long now = world.getTime();
		double fx = CaravanMotion.fx(caravan.getYaw()), fz = CaravanMotion.fz(caravan.getYaw());
		for (int i = 0; i < liveCount; i++) {
			MobEntity mob = live[i];
			double lx = slots[i][0], lz = slots[i][1];
			double sx = p.x() + lx * c - lz * s, sz = p.z() + lx * s + lz * c;
			double dx = sx - mob.getX(), dz = sz - mob.getZ();
			double dist = Math.sqrt(dx * dx + dz * dz);
			if (mob instanceof TameableEntity t && t.isSitting()) {
				continue; // told to sit: it stays (the vanilla rule)
			}
			EntityNavigation nav = mob.getNavigation();
			if (dist > CaravanCargoRules.FETCH_DISTANCE && (now + i) % 10 == 0) {
				Vec3d spot = Seats.standingSpot(world, mob, sx, caravan.getY() + 1.6, sz, caravan.getYaw(), caravan.getY());
				if (spot != null && Math.abs(spot.y - caravan.getY()) < 3
						&& !CaravanHull.overlaps(caravan.solidBoxes(), spot.x, spot.y, spot.z, mob.getWidth() / 2 + 0.05, mob.getHeight())) {
					mob.refreshPositionAndAngles(spot.x, spot.y, spot.z, caravan.getYaw(), 0f);
					nav.stop();
					fetched++;
					continue;
				}
			}
			if (dist < 0.7 && !moving) {
				if (!nav.isIdle()) {
					nav.stop();
				}
				continue;
			}
			double ahead = moving ? speed * 4 : 0;
			double tx = sx + fx * ahead, tz = sz + fz * ahead;
			double walk = CaravanCargoRules.navSpeed(speed, dist, mob.getAttributeValue(EntityAttributes.MOVEMENT_SPEED));
			double moved = Math.hypot(tx - pathX[i], tz - pathZ[i]);
			if (nav.isIdle() || now - pathAt[i] >= 5 || moved > 1.2) {
				nav.startMovingTo(tx, caravan.getY(), tz, walk);
				pathAt[i] = now;
				pathX[i] = tx;
				pathZ[i] = tz;
			} else {
				nav.setSpeed(walk);
			}
		}
	}

	private boolean sameIds() {
		for (int i = 0; i < liveCount; i++) {
			if (slotIds[i] != live[i].getId()) {
				return false;
			}
		}
		return true;
	}

	/**
	 * The caravan goes (dismissed, its owner gone, removed): its leashes go back to the owner when he is near and staying,
	 * else they fall as lead items at the beasts' feet. Never lost, never doubled.
	 */
	void release(@Nullable String reason) {
		if (tied.isEmpty() || !(caravan.getEntityWorld() instanceof ServerWorld world)) {
			return;
		}
		UUID o = caravan.owner();
		ServerPlayerEntity p = o == null ? null : world.getServer().getPlayerManager().getPlayer(o);
		boolean leaving = "deconnexion".equals(reason) || p != null && p.isRemoved();
		int back = 0, fell = 0;
		for (UUID u : List.copyOf(tied)) {
			Entity e = world.getEntity(u);
			if (!(e instanceof MobEntity mob) || mob.isRemoved() || mob.getLeashHolder() != caravan) {
				continue; // gone with its chunk: it finds no holder when it comes back and drops its lead itself
			}
			if (p != null && CaravanCargoRules.backToOwner(true, p.getEntityWorld() == world, p.isSpectator(), leaving, mob.distanceTo(p), LEASH_RETURN_RANGE)) {
				mob.attachLeash(p, true);
				back++;
			} else {
				mob.detachLeashWithoutDrop();
				mob.dropStack(world, new ItemStack(Items.LEAD));
				fell++;
			}
			mob.getNavigation().stop();
		}
		tied.clear();
		liveCount = 0;
		slotCount = -1;
		toOwner += back;
		dropped += fell;
		if (p != null && !leaving && (back > 0 || fell > 0)) {
			p.sendMessage((back > 0 ? Text.translatableWithFallback("medievalships.caravane.betes.rendues", "Vos bêtes vous reviennent en laisse.")
					: Text.translatableWithFallback("medievalships.caravane.betes.tombees", "Les laisses de vos bêtes sont tombées près d'elles."))
					.formatted(Formatting.YELLOW), true);
		}
	}

	// ------------------------------------------------------------------ villages

	private boolean inVillage(ServerWorld world, double x, double y, double z) {
		Boolean t = testVillage;
		return t != null ? t : world.isNearOccupiedPointOfInterest(BlockPos.ofFloored(x, y, z), 2);
	}

	/** Rolling through a village: heads turned, children running beside it, a golem's flower (a scan every second, bounded). */
	private void village(ServerWorld world, CaravanMotion m, CaravanSettings cs) {
		boolean moving = Math.abs(m.speed) > 0.03;
		long now = world.getTime();
		if (!cs.villageLife || !moving) {
			endKids();
			if (golem != null && (!cs.villageLife || now >= golemUntil)) {
				endGolem();
			}
			return;
		}
		if (ticks % 10 == 5) {
			runKids(world, m, now);
			runGolem(world, now);
		}
		if (ticks % 20 != 0 || !inVillage(world, caravan.getX(), caravan.getY() + 1, caravan.getZ())) {
			return;
		}
		double r = CaravanCargoRules.VILLAGE_RADIUS;
		Box box = new Box(caravan.getX() - r, caravan.getY() - 6, caravan.getZ() - r, caravan.getX() + r, caravan.getY() + 6, caravan.getZ() + r);
		List<VillagerEntity> vs = world.getEntitiesByClass(VillagerEntity.class, box, v -> v.isAlive() && !v.isSleeping() && !v.hasVehicle());
		int n = Math.min(vs.size(), 16);
		List<CaravanHull.OBox> hull = caravan.solidBoxes();
		double[] dist = new double[n];
		boolean[] child = new boolean[n], inside = new boolean[n], running = new boolean[n];
		for (int i = 0; i < n; i++) {
			VillagerEntity v = vs.get(i);
			v.getBrain().remember(MemoryModuleType.LOOK_TARGET, new EntityLookTarget(caravan, true), 40L);
			v.getLookControl().lookAt(caravan.getX(), caravan.getY() + 2.0, caravan.getZ());
			looks++;
			dist[i] = Math.sqrt(v.squaredDistanceTo(caravan));
			child[i] = v.isBaby();
			inside[i] = inVillage(world, v.getX(), v.getY(), v.getZ());
			running[i] = isRunning(v);
			if (CaravanHull.overlaps(hull, v.getX(), v.getY(), v.getZ(), CaravanCargoRules.CHILD_CLEARANCE, v.getHeight())) {
				dist[i] = 0; // right against the body: never one under the wheels
			}
		}
		int room = 0;
		for (VillagerEntity k : kids) {
			if (k == null) {
				room++;
			}
		}
		if (room > 0) {
			for (int idx : CaravanCargoRules.pickChildren(dist, child, inside, running, 0.5, room)) {
				startKid(vs.get(idx), now);
			}
		}
		if (golem == null && caravan.bondHearts() >= 5 && now >= golemNext) {
			IronGolemEntity g = null;
			double best = Double.MAX_VALUE;
			for (IronGolemEntity e : world.getEntitiesByClass(IronGolemEntity.class, box, e -> e.isAlive() && e.getTarget() == null)) {
				double d = e.squaredDistanceTo(caravan);
				if (d < best) {
					best = d;
					g = e;
				}
			}
			if (g != null) {
				golem = g;
				golemUntil = now + 100;
				golemNext = now + 20L * 180;
				g.setLookingAtVillager(true);
				flowers++;
				caravan.situationEvent(CaravanChatter.Situation.GOLEM);
			}
		}
	}

	private boolean isRunning(VillagerEntity v) {
		for (VillagerEntity k : kids) {
			if (k == v) {
				return true;
			}
		}
		return false;
	}

	private void startKid(VillagerEntity v, long now) {
		for (int i = 0; i < kids.length; i++) {
			if (kids[i] == null) {
				kids[i] = v;
				kidUntil[i] = now + CaravanCargoRules.CHILD_RUN_TICKS + v.getRandom().nextInt(40);
				kidRuns++;
				caravan.situationEvent(CaravanChatter.Situation.CHILDREN);
				return;
			}
		}
	}

	/** The running children head for their place beside the flank; their run over (or leaving the village): back to play. */
	private void runKids(ServerWorld world, CaravanMotion m, long now) {
		ShipPose p = caravan.pose();
		double[] b = body();
		for (int i = 0; i < kids.length; i++) {
			VillagerEntity k = kids[i];
			if (k == null) {
				continue;
			}
			double[] local = p.toLocal(k.getX(), k.getY(), k.getZ());
			double[] t = CaravanCargoRules.childTarget(b, local[0] >= 0, m.speed);
			double[] w = p.toWorld(t[0], 0, t[1]);
			if (!k.isAlive() || k.hasVehicle() || now >= kidUntil[i] || k.squaredDistanceTo(caravan) > 24 * 24 || !inVillage(world, w[0], caravan.getY(), w[2])) {
				endKid(i);
				continue;
			}
			double walk = CaravanCargoRules.walkSpeed(m.speed, Math.hypot(w[0] - k.getX(), w[2] - k.getZ()), 0.5, 0.45, 0.9);
			k.getBrain().remember(MemoryModuleType.WALK_TARGET, new WalkTarget(new Vec3d(w[0], caravan.getY(), w[2]), (float) walk, 1));
			k.getBrain().remember(MemoryModuleType.LOOK_TARGET, new EntityLookTarget(caravan, true), 20L);
		}
	}

	private void endKid(int i) {
		VillagerEntity k = kids[i];
		kids[i] = null;
		if (k != null && k.isAlive()) {
			k.getBrain().forget(MemoryModuleType.WALK_TARGET);
		}
	}

	private void endKids() {
		for (int i = 0; i < kids.length; i++) {
			if (kids[i] != null) {
				endKid(i);
			}
		}
	}

	/** The golem holds its flower out to the horse a few seconds, coming near it. */
	private void runGolem(ServerWorld world, long now) {
		IronGolemEntity g = golem;
		if (g == null) {
			return;
		}
		if (!g.isAlive() || now >= golemUntil || g.getTarget() != null) {
			endGolem();
			return;
		}
		double[] h = caravan.horseWorldXZ();
		double hy = caravan.getY() + caravan.horseDy(1f);
		g.getLookControl().lookAt(h[0], hy + 1.8, h[1]);
		if (g.squaredDistanceTo(h[0], hy, h[1]) > 9) {
			g.getNavigation().startMovingTo(h[0], hy, h[1], 0.6);
		} else {
			g.getNavigation().stop();
		}
	}

	private void endGolem() {
		IronGolemEntity g = golem;
		golem = null;
		if (g != null && g.isAlive()) {
			g.setLookingAtVillager(false);
			g.getNavigation().stop();
		}
	}

	// ------------------------------------------------------------------ geometry

	/** The rear's hook in the world at a height (the beasts' rope, the knot's sound). */
	private double[] rearWorld(double up) {
		return caravan.pose().toWorld(0, up, body()[2]);
	}

	// ------------------------------------------------------------------ the gametest

	/** Server: the beasts tied now (found in the world this tick). */
	public List<MobEntity> tiedNow() {
		List<MobEntity> l = new ArrayList<>(liveCount);
		for (int i = 0; i < liveCount; i++) {
			l.add(live[i]);
		}
		return l;
	}

	/** Server: a tied beast's place (local {x, z}), null when it is not tied. */
	@Nullable
	public double[] placeOf(MobEntity mob) {
		for (int i = 0; i < liveCount && i < slots.length; i++) {
			if (live[i] == mob) {
				return slots[i].clone();
			}
		}
		return null;
	}

	/**
	 * Server: {tied, untied, leashes back to the owner, fallen, boarded, set down at the door, set down (players first, owner
	 * far), refusals of the step, heads turned, children's runs, golem's flowers, beasts brought back, children running}.
	 */
	public int[] counts() {
		int running = 0;
		for (VillagerEntity k : kids) {
			if (k != null) {
				running++;
			}
		}
		return new int[] {tiedTotal, untiedTotal, toOwner, dropped, boardedTotal, unloadedAtDoor, setDown, capRefusals, looks, kidRuns, flowers, fetched,
				running};
	}
}
