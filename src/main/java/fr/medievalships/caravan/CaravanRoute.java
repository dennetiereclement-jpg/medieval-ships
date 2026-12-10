package fr.medievalships.caravan;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import com.mojang.brigadier.arguments.DoubleArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.fabricmc.fabric.api.event.Event;
import net.fabricmc.fabric.api.event.EventFactory;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;

import net.minecraft.component.DataComponentTypes;
import net.minecraft.component.type.LodestoneTrackerComponent;
import net.minecraft.entity.Entity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.RegistryKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.Hand;
import net.minecraft.util.PlayerInput;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.GlobalPos;
import net.minecraft.world.World;
import net.minecraft.world.WorldProperties;

import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCall;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanFollow;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanRouteAssist;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.data.ConfigManager;

/**
 * "The horse knows the way" (1.47.0, team A), server side.
 *
 * <ul>
 * <li><b>The destination</b> (per owner, saved in {@link CaravanData}, synced to his caravan): {@code /caravane destination
 * <x> <z>}, {@code maison} (his respawn point, else the world's spawn), {@code effacer}, nothing (shows it); while driving,
 * a lodestone compass held in hand (the lodestone, same world) or a recovery compass (his last death), once per compass;
 * another world: refused politely.</li>
 * <li><b>The assisted driving</b> ({@code caravanes.routeAssist}, {@link CaravanRouteAssist}): the driver not steering for a
 * second, the horse steers by itself: along the roads (the branch nearest the destination at a fork), across the country
 * towards it, round what bars its way; it walks near the destination and stops there (a chime, the driver's words, the
 * destination cleared, the event {@link #ARRIVED}); blocked for five seconds, it stops and gives the reins back.</li>
 * <li><b>"Suis-moi"</b> ({@code caravanes.followMe}, {@link CaravanFollow}): two whistles within 1.5 s of the owner on foot
 * ({@link CaravanWhistle}: a single one does what it always did); his caravan follows him a few blocks behind until he
 * boards it, whistles again, dismisses it, goes too far, or it is blocked for ten seconds.</li>
 * </ul>
 *
 * <p>Each caravan has one ({@link CaravanEntity}'s {@code route}); the static part is the data, the commands, the whistles and
 * the event.
 */
public final class CaravanRoute {
	/** Server: an owner's caravan reached its destination by the road (the driver aboard). */
	@FunctionalInterface
	public interface Arrived {
		/**
		 * @param owner     its owner (driving it)
		 * @param caravan   his caravan
		 * @param travelled the road travelled since the destination was given (blocks)
		 */
		void onArrived(ServerPlayerEntity owner, CaravanEntity caravan, double travelled);
	}

	/** Server: fired once when a caravan arrives at its owner's destination (the destination is cleared just after). */
	public static final Event<Arrived> ARRIVED = EventFactory.createArrayBacked(Arrived.class, listeners -> (owner, caravan, travelled) -> {
		for (Arrived l : listeners) {
			l.onArrived(owner, caravan, travelled);
		}
	});

	/** Where a destination came from (its message). */
	public enum Source {
		COMMAND, HOME, LODESTONE, RECOVERY, API
	}

	/** The phrases of the end of a "suis-moi": he whistled or went away (0), it is blocked (1). */
	private static final int END_WAIT = 0, END_BLOCKED = 1;
	/** The horse looks at its owner when it stops behind him, every so often at most (ticks). */
	private static final int LOOK_COOLDOWN = 300;

	/** Each player's first whistle that may become a "suis-moi" (server ticks). */
	private static final Map<UUID, Integer> FIRST = new HashMap<>();
	/** The last compass each driver's destination was taken from (once per compass). */
	private static final Map<UUID, String> LAST_COMPASS = new HashMap<>();
	/** Bumped at each change of a destination: the caravans read theirs again. */
	private static int version;
	/** Arrivals, blocked ways, "suis-moi" started and ended, destinations set (the gametest). */
	public static int arrivals, blockedWays, followsStarted, followsEnded, destinationsSet;
	/** The last arrival's road travelled (the gametest). */
	public static double lastArrivalTravel = Double.NaN;

	private final CaravanEntity caravan;
	private final CaravanRouteAssist assist = new CaravanRouteAssist();
	@Nullable
	private CaravanFollow follow;
	@Nullable
	private UUID follower;
	@Nullable
	private CaravanData.Destination dest;
	private int seenVersion = -1, refresh;
	private double pendingTravel;
	private long lastLook = Long.MIN_VALUE;
	private CaravanRouteAssist.Status lastStatus = CaravanRouteAssist.Status.NONE;
	/** The ground ahead, read by the rays (made once: its world never changes). */
	@Nullable
	private CaravanRouteAssist.Probe probe;
	/** Words said a moment after the stop (the step's "hooo" first, which would cut them short), their phrase, the ticks left. */
	@Nullable
	private CaravanChatter.Situation sayLater;
	private int sayPhrase, sayIn;
	/** The ticks the horse led, the last distance to the destination and to the followed owner (the gametest). */
	private int leadTicks, followTicks;
	private double lastDistance = Double.NaN, lastFollowDistance = Double.NaN;

	CaravanRoute(CaravanEntity caravan) {
		this.caravan = caravan;
	}

	/** Called once from {@link Caravans#onInitialize}: forgets the players who leave. */
	public static void register() {
		ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> {
			FIRST.remove(handler.player.getUuid());
			LAST_COMPASS.remove(handler.player.getUuid());
		});
	}

	// ------------------------------------------------------------------ each tick

	/**
	 * Server, each tick of its caravan: the destination synced, the compass in the driver's hand, the horse leading (this
	 * tick's input, steered and slowed), the arrival; without a driver, the following of its owner.
	 */
	CaravanMotion.Input tick(ServerWorld world, CaravanMotion m, CaravanSettings cs, boolean driven, @Nullable Entity driver, CaravanMotion.Input input) {
		// 1.49.0 (équipe O3): timed for the server bench (fr.medievalships.core.ServerPerf)
		long perf0 = System.nanoTime();
		CaravanMotion.Input perfResult = tickTimed149(world, m, cs, driven, driver, input);
		fr.medievalships.core.ServerPerf.time(fr.medievalships.core.ServerPerf.ROUTE, perf0);
		return perfResult;
	}

	private CaravanMotion.Input tickTimed149(ServerWorld world, CaravanMotion m, CaravanSettings cs, boolean driven, @Nullable Entity driver, CaravanMotion.Input input) {
		UUID owner = caravan.owner();
		if (owner == null) {
			return input;
		}
		if (sayIn > 0 && --sayIn == 0 && sayLater != null) {
			caravan.forceSituation(sayLater, sayPhrase);
			sayLater = null;
		}
		if (seenVersion != version || --refresh <= 0) {
			seenVersion = version;
			refresh = 20;
			dest = CaravanData.get(world.getServer()).destination(owner);
		}
		CaravanData.Destination d = dest != null && dest.dimension().equals(world.getRegistryKey().getValue().toString()) ? dest : null;
		// the road travelled towards it (written every second)
		if (dest != null) {
			pendingTravel += Math.abs(m.travelled);
			if (pendingTravel > 0 && world.getTime() % 20 == 0) {
				CaravanData.get(world.getServer()).addRouteTravel(owner, pendingTravel);
				pendingTravel = 0;
			}
		}
		ServerPlayerEntity sp = driven && driver instanceof ServerPlayerEntity p ? p : null;
		if (sp != null && world.getTime() % 10 == 3) {
			compass(world, sp);
		}
		int state = 0;
		double[] h = m.horseWorld();
		if (sp != null) {
			if (follow != null) {
				endFollow(world, -1); // he took the reins
			}
			CaravanRouteAssist.Order o = drive(world, m, cs, sp, d, h, input);
			input = apply(world, m, cs, sp, o, input);
			state = (d != null ? 1 : 0) | (o.leading() ? 2 : 0) | (o.leading() && o.walk() ? 4 : 0);
		} else {
			assist.reset();
			lastStatus = CaravanRouteAssist.Status.NONE;
			caravan.routePrefer(Double.NaN);
			if (follow != null) {
				input = followTick(world, m, cs, h, input);
			}
			state = (d != null ? 1 : 0) | (follow != null ? 8 : 0);
		}
		caravan.routeSync(d == null ? Float.NaN : (float) d.x(), d == null ? Float.NaN : (float) d.z(), state);
		return input;
	}

	/** The horse's order while a driver is aboard (the road's branch preferred for the next tick). */
	private CaravanRouteAssist.Order drive(ServerWorld world, CaravanMotion m, CaravanSettings cs, ServerPlayerEntity sp, @Nullable CaravanData.Destination d,
			double[] h, CaravanMotion.Input input) {
		PlayerInput in = sp.getPlayerInput();
		int manual = (in.right() ? 1 : 0) - (in.left() ? 1 : 0);
		boolean forward = Double.isNaN(input.target()) ? input.throttle() > 0 : caravan.routeGear() > CaravanGears.STOP;
		double distance = Double.NaN, destYaw = Double.NaN;
		if (d != null) {
			distance = CaravanCall.distance(h[0], h[1], m.horseYaw, d.x(), d.z());
			destYaw = ShipPose.yawOf(d.x() - h[0], d.z() - h[1]);
		}
		lastDistance = distance;
		caravan.routePrefer(d != null && cs.routeAssist ? destYaw : Double.NaN);
		double[] front = m.hoofPoints()[1];
		double hy = Double.isNaN(m.horseGround) ? m.y : m.horseGround;
		if (probe == null) {
			probe = CaravanRouteAssist.probe(new CaravanTerrain(world, caravan));
		}
		CaravanRouteAssist.Order o = assist.tick(cs.routeAssist, d != null, manual, forward, distance, destYaw, front[0], front[1], hy, m.x, m.z, m.y,
				m.horseYaw, m.speed, m.blocked, caravan.routeFollowingRoad(), probe, cs.routeParams());
		if (o.leading()) {
			leadTicks++;
		}
		if (d != null && o.status() != CaravanRouteAssist.Status.ARRIVED) {
			// the milestones: half way, one kilometre left
			CaravanRouteAssist.Milestone ms = CaravanRouteAssist.milestone(d.start(), distance, d.half(), d.km());
			if (ms != CaravanRouteAssist.Milestone.NONE) {
				boolean km = ms == CaravanRouteAssist.Milestone.LAST_KM;
				CaravanData.get(world.getServer()).markRouteMilestones(caravan.owner(), !km || distance <= d.start() / 2, km);
				bump();
				caravan.situationEvent(km ? CaravanChatter.Situation.ROUTE_LAST_KM : CaravanChatter.Situation.ROUTE_HALF);
			}
		}
		return o;
	}

	/** This tick's input with the horse's order: steered, slowed, stopped; the arrival and the blocked way told. */
	private CaravanMotion.Input apply(ServerWorld world, CaravanMotion m, CaravanSettings cs, ServerPlayerEntity sp, CaravanRouteAssist.Order o,
			CaravanMotion.Input input) {
		lastStatus = o.status();
		switch (o.status()) {
			case LEADING -> {
				CaravanMotion.Input out = input;
				if (!Double.isNaN(o.steer())) {
					out = out.steering(o.steer());
				}
				if (!Double.isNaN(out.target()) && out.target() > 0) {
					double t = out.target() * o.speedFactor();
					if (o.walk()) {
						t = Math.min(t, cs.slowSpeed * caravan.routeGroundFactor());
					}
					out = new CaravanMotion.Input(out.throttle(), out.steer(), out.driver(), t, out.fine());
				}
				return out;
			}
			case ARRIVED -> {
				arrive(world, m, sp);
				caravan.routeStop();
				return CaravanMotion.Input.toward(0, 0);
			}
			case BLOCKED -> {
				blockedWays++;
				caravan.routeStop();
				sayAfterStop(CaravanChatter.Situation.ROUTE_BLOCKED, 0);
				sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.cocher.situation.chemin_barre.1", "Le chemin est barré, à toi de mener.")
						.formatted(Formatting.YELLOW), true);
				return CaravanMotion.Input.toward(0, 0);
			}
			default -> {
				return input;
			}
		}
	}

	/** Arrived: a discreet chime, the driver's words, the destination cleared, the event. */
	private void arrive(ServerWorld world, CaravanMotion m, ServerPlayerEntity sp) {
		UUID owner = caravan.owner();
		CaravanData data = CaravanData.get(world.getServer());
		CaravanData.Destination d = data.destination(owner);
		double travelled = (d == null ? 0 : d.travelled()) + pendingTravel;
		pendingTravel = 0;
		data.clearDestination(owner);
		bump();
		dest = null;
		arrivals++;
		lastArrivalTravel = travelled;
		double[] h = m.horseWorld();
		double hy = Double.isNaN(m.horseGround) ? m.y : m.horseGround;
		world.playSound(null, h[0] + CaravanMotion.fx(m.horseYaw) * 1.6, hy + 1.8, h[1] + CaravanMotion.fz(m.horseYaw) * 1.6,
				SoundEvents.BLOCK_AMETHYST_BLOCK_CHIME, SoundCategory.NEUTRAL, 0.9f, 1.25f);
		world.playSound(null, h[0], hy + 1.8, h[1], SoundEvents.ENTITY_HORSE_AMBIENT, SoundCategory.NEUTRAL, 0.5f, 1.05f);
		sayAfterStop(CaravanChatter.Situation.ROUTE_ARRIVED, -1);
		sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.destination.arrivee", "Vous êtes arrivé à destination.")
				.formatted(Formatting.GREEN), true);
		ARRIVED.invoker().onArrived(sp, caravan, travelled);
	}

	/** The driver's words a second after the stop (the change of step's own words and its hush come first). */
	private void sayAfterStop(CaravanChatter.Situation s, int phrase) {
		sayLater = s;
		sayPhrase = phrase;
		sayIn = 20;
	}

	/** The compass in the driver's hand: its place becomes the destination (once per compass). */
	private void compass(ServerWorld world, ServerPlayerEntity sp) {
		for (Hand hand : Hand.values()) {
			ItemStack st = sp.getStackInHand(hand);
			Source source;
			GlobalPos target = null;
			if (st.isOf(Items.COMPASS)) {
				LodestoneTrackerComponent t = st.get(DataComponentTypes.LODESTONE_TRACKER);
				if (t == null || t.target().isEmpty()) {
					continue;
				}
				source = Source.LODESTONE;
				target = t.target().get();
			} else if (st.isOf(Items.RECOVERY_COMPASS)) {
				source = Source.RECOVERY;
				target = sp.getLastDeathPos().orElse(null);
			} else {
				continue;
			}
			String key = source + ":" + (target == null ? "-" : target.dimension().getValue() + "@" + target.pos().asLong());
			if (key.equals(LAST_COMPASS.get(sp.getUuid()))) {
				return;
			}
			LAST_COMPASS.put(sp.getUuid(), key);
			if (target == null) {
				sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.destination.recuperation_vide",
						"Le compas de récupération n'indique rien : vous n'avez pas de dernier lieu de mort.").formatted(Formatting.YELLOW), false);
				return;
			}
			if (!target.dimension().equals(world.getRegistryKey())) {
				otherWorld(sp);
				return;
			}
			BlockPos p = target.pos();
			set(world.getServer(), sp, world.getRegistryKey(), p.getX() + 0.5, p.getZ() + 0.5, source);
			return;
		}
	}

	// ------------------------------------------------------------------ "suis-moi"

	/** Is it following its owner on foot? */
	public boolean following() {
		return follow != null;
	}

	private void startFollow(ServerPlayerEntity player) {
		follow = new CaravanFollow();
		follower = player.getUuid();
		followsStarted++;
		caravan.routeEndCall();
		caravan.situationEvent(CaravanChatter.Situation.FOLLOW_START);
	}

	/** Ends the following; the driver says why ({@link #END_WAIT}, {@link #END_BLOCKED}; -1: nothing). */
	private void endFollow(ServerWorld world, int phrase) {
		follow = null;
		follower = null;
		followsEnded++;
		if (phrase >= 0) {
			caravan.forceSituation(CaravanChatter.Situation.FOLLOW_END, phrase);
		}
	}

	private CaravanMotion.Input followTick(ServerWorld world, CaravanMotion m, CaravanSettings cs, double[] h, CaravanMotion.Input input) {
		CaravanFollow f = follow;
		ServerPlayerEntity p = follower == null ? null : world.getServer().getPlayerManager().getPlayer(follower);
		if (f == null || p == null || p.getEntityWorld() != world || !p.isAlive() || p.isSpectator() || !cs.followMe) {
			endFollow(world, -1);
			return input;
		}
		if (p.hasVehicle()) {
			endFollow(world, -1); // he boards it (or anything else)
			return input;
		}
		double gf = caravan.routeGroundFactor();
		CaravanFollow.Order o = f.tick(h[0], h[1], m.horseYaw, p.getX(), p.getZ(), cs.mediumSpeed * gf, cs.slowSpeed * gf, m.speed, m.blocked,
				cs.followParams());
		lastFollowDistance = o.distance();
		switch (o.status()) {
			case GOING -> {
				followTicks++;
				return CaravanMotion.Input.toward(o.target(), o.steer());
			}
			case WAITING -> {
				if (o.stopped() && world.getTime() - lastLook >= LOOK_COOLDOWN) {
					lastLook = world.getTime();
					caravan.routeLookAt(world, p);
				}
				return CaravanMotion.Input.toward(0, 0);
			}
			case LOST -> {
				endFollow(world, END_WAIT);
				p.sendMessage(Text.translatableWithFallback("medievalships.caravane.suis_moi.trop_loin", "Votre caravane ne vous suit plus : vous êtes trop loin.")
						.formatted(Formatting.YELLOW), true);
			}
			case BLOCKED -> {
				endFollow(world, END_BLOCKED);
				CaravanWhistle.blocked(p);
			}
		}
		return input;
	}

	/** The first whistle of a player: two within 1.5 s make a "suis-moi" ({@link #secondWhistle}). */
	static void firstWhistle(ServerPlayerEntity player, int now) {
		FIRST.put(player.getUuid(), now);
	}

	/**
	 * A whistle before the three seconds are over: the second of two within 1.5 s (the first one being a plain whistle) makes
	 * his caravan follow him; otherwise null (ignored, as before 1.47).
	 */
	@Nullable
	static CaravanCall.Outcome secondWhistle(ServerPlayerEntity player, int now) {
		Integer first = FIRST.remove(player.getUuid());
		if (first == null || !CaravanFollow.isDouble(first, now) || !ConfigManager.server().caravanes.followMe) {
			return null;
		}
		CaravanWhistle.heard(player, now);
		CaravanCall.Outcome o = followOutcome(player);
		if (o == CaravanCall.Outcome.FOLLOWING) {
			CaravanEntity c = CaravanManager.active(player.getUuid());
			if (c != null) {
				c.route.startFollow(player);
			}
		}
		CaravanWhistle.tell(player, o);
		return o;
	}

	/** What two whistles do: the caravan follows (summoned, in his world, within the whistle's range, nobody aboard). */
	static CaravanCall.Outcome followOutcome(ServerPlayerEntity player) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		CaravanEntity c = CaravanManager.active(player.getUuid());
		if (!cs.followMe) {
			return CaravanCall.Outcome.DISABLED;
		}
		if (c == null || c.isRemoved()) {
			return CaravanCall.Outcome.NONE;
		}
		boolean sameWorld = c.getEntityWorld() == player.getEntityWorld();
		double range = cs.whistleRange + c.bondWhistleBonus();
		if (!sameWorld || !(c.callDistance(player) <= range)) {
			return CaravanCall.Outcome.TOO_FAR;
		}
		if (c.driver() != null || player.hasVehicle()) {
			return CaravanCall.Outcome.ABOARD;
		}
		return CaravanCall.Outcome.FOLLOWING;
	}

	/** A whistle (after the three seconds) while his caravan follows him: it stops and waits; null when it does not follow. */
	@Nullable
	static CaravanCall.Outcome whistleWhileFollowing(ServerPlayerEntity player) {
		CaravanEntity c = CaravanManager.active(player.getUuid());
		if (c == null || !c.route.following() || !(c.getEntityWorld() instanceof ServerWorld world)) {
			return null;
		}
		FIRST.remove(player.getUuid());
		c.route.endFollow(world, END_WAIT);
		CaravanWhistle.tell(player, CaravanCall.Outcome.STOPPED);
		return CaravanCall.Outcome.STOPPED;
	}

	// ------------------------------------------------------------------ the destination (data, commands, API)

	private static void bump() {
		version++;
	}

	/** An owner's destination (null: none). */
	@Nullable
	public static CaravanData.Destination destination(MinecraftServer server, UUID owner) {
		return CaravanData.get(server).destination(owner);
	}

	/**
	 * Gives an owner's caravan a destination in a world, and tells him (online) where it is; the driver says so on the bench.
	 * The distance at the start is measured from his caravan's horse (summoned in that world), else from him.
	 */
	public static void set(MinecraftServer server, @Nullable ServerPlayerEntity owner, UUID ownerId, RegistryKey<World> world, double x, double z,
			Source source) {
		double start = Double.NaN;
		CaravanEntity c = CaravanManager.active(ownerId);
		if (c != null && c.getEntityWorld().getRegistryKey().equals(world)) {
			double[] h = c.horseWorldXZ();
			start = CaravanCall.distance(h[0], h[1], c.horseYaw(1f), x, z);
		} else if (owner != null && owner.getEntityWorld().getRegistryKey().equals(world)) {
			start = Math.hypot(x - owner.getX(), z - owner.getZ());
		}
		CaravanData.get(server).setDestination(ownerId, world.getValue().toString(), x, z, start);
		bump();
		destinationsSet++;
		if (c != null) {
			c.route.assist.reset();
			c.situationEvent(CaravanChatter.Situation.ROUTE_SET);
		}
		if (owner != null) {
			owner.sendMessage(describe(source, x, z, start), false);
		}
	}

	private static void set(MinecraftServer server, ServerPlayerEntity owner, RegistryKey<World> world, double x, double z, Source source) {
		set(server, owner, owner.getUuid(), world, x, z, source);
	}

	/** Clears an owner's destination; false when he had none. */
	public static boolean clear(MinecraftServer server, UUID owner) {
		boolean had = CaravanData.get(server).clearDestination(owner);
		bump();
		return had;
	}

	private static Text describe(Source source, double x, double z, double distance) {
		String where = Math.round(x) + ", " + Math.round(z);
		String far = Double.isFinite(distance) ? CaravanRouteAssist.formatDistance(distance) : "?";
		return switch (source) {
			case HOME -> Text.translatableWithFallback("medievalships.caravane.destination.maison",
					"Destination de votre caravane : la maison (x, z : %s), à %s. Le cheval connaît le chemin.", where, far).formatted(Formatting.GREEN);
			case LODESTONE -> Text.translatableWithFallback("medievalships.caravane.destination.magnetite",
					"Le compas indique la magnétite (x, z : %s), à %s : le cheval connaît le chemin.", where, far).formatted(Formatting.GREEN);
			case RECOVERY -> Text.translatableWithFallback("medievalships.caravane.destination.recuperation",
					"Le compas de récupération indique le lieu de votre dernière mort (x, z : %s), à %s.", where, far).formatted(Formatting.GREEN);
			default -> Text.translatableWithFallback("medievalships.caravane.destination.donnee",
					"Destination de votre caravane : x, z : %s, à %s. Le cheval connaît le chemin.", where, far).formatted(Formatting.GREEN);
		};
	}

	private static void otherWorld(ServerPlayerEntity sp) {
		sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.destination.autre_dimension",
				"Cette destination est dans une autre dimension : le cheval ne connaît pas ce chemin-là.").formatted(Formatting.YELLOW), false);
	}

	/** {@code /caravane destination [<x> <z> | maison | effacer]}: each player for his own caravan. */
	public static LiteralArgumentBuilder<ServerCommandSource> command() {
		return CommandManager.literal("destination")
				.executes(CaravanRoute::show)
				.then(CommandManager.literal("maison").executes(CaravanRoute::home))
				.then(CommandManager.literal("effacer").executes(CaravanRoute::clearCommand))
				.then(CommandManager.argument("x", DoubleArgumentType.doubleArg(-3.0E7, 3.0E7))
						.then(CommandManager.argument("z", DoubleArgumentType.doubleArg(-3.0E7, 3.0E7))
								.executes(ctx -> {
									ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
									LAST_COMPASS.remove(p.getUuid());
									set(ctx.getSource().getServer(), p, p.getEntityWorld().getRegistryKey(), DoubleArgumentType.getDouble(ctx, "x"),
											DoubleArgumentType.getDouble(ctx, "z"), Source.COMMAND);
									return 1;
								})));
	}

	private static int show(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
		CaravanData.Destination d = destination(ctx.getSource().getServer(), p.getUuid());
		if (d == null) {
			ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.destination.aucune",
					"Votre caravane n'a pas de destination : /caravane destination <x> <z>, /caravane destination maison, ou un compas en main en conduisant."),
					false);
			return 0;
		}
		boolean here = d.dimension().equals(p.getEntityWorld().getRegistryKey().getValue().toString());
		String where = Math.round(d.x()) + ", " + Math.round(d.z());
		String far = here ? CaravanRouteAssist.formatDistance(Math.hypot(d.x() - p.getX(), d.z() - p.getZ())) : "?";
		ctx.getSource().sendFeedback(() -> here
				? Text.translatableWithFallback("medievalships.caravane.destination.actuelle", "Destination de votre caravane : x, z : %s, à %s.", where, far)
				: Text.translatableWithFallback("medievalships.caravane.destination.actuelle_ailleurs",
						"Destination de votre caravane : x, z : %s, dans une autre dimension (%s).", where, d.dimension()), false);
		return 1;
	}

	private static int home(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
		MinecraftServer server = ctx.getSource().getServer();
		ServerPlayerEntity.Respawn r = p.getRespawn();
		WorldProperties.SpawnPoint spawn = r != null ? r.respawnData() : server.getSpawnPoint();
		if (spawn == null || !spawn.getDimension().equals(p.getEntityWorld().getRegistryKey())) {
			otherWorld(p);
			return 0;
		}
		LAST_COMPASS.remove(p.getUuid());
		BlockPos pos = spawn.getPos();
		set(server, p, spawn.getDimension(), pos.getX() + 0.5, pos.getZ() + 0.5, Source.HOME);
		return 1;
	}

	private static int clearCommand(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
		LAST_COMPASS.remove(p.getUuid());
		boolean had = clear(ctx.getSource().getServer(), p.getUuid());
		ctx.getSource().sendFeedback(() -> had
				? Text.translatableWithFallback("medievalships.caravane.destination.effacee", "Destination effacée.").formatted(Formatting.GREEN)
				: Text.translatableWithFallback("medievalships.caravane.destination.aucune_effacer", "Votre caravane n'avait pas de destination."), false);
		return had ? 1 : 0;
	}

	/** {ticks led, ticks following its owner, last distance to the destination, last distance to the owner followed} (the gametest). */
	public double[] counts() {
		return new double[] {leadTicks, followTicks, lastDistance, lastFollowDistance};
	}

	/** The assistance's status at the last tick with a driver (the gametest). */
	public CaravanRouteAssist.Status status() {
		return lastStatus;
	}

	/** Test hook: the heading the horse chose last off a road (world yaw, NaN: none). */
	public double heading() {
		return assist.heading();
	}

	/** Test hook (the gametest): a compass held again counts again. */
	public static void forgetCompass(UUID player) {
		LAST_COMPASS.remove(player);
	}
}
