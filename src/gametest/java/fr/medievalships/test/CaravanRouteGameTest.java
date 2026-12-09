package fr.medievalships.test;

import java.util.Locale;
import java.util.Optional;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.component.DataComponentTypes;
import net.minecraft.component.type.LodestoneTrackerComponent;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Hand;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.GlobalPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanData;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanRoute;
import fr.medievalships.caravan.CaravanWhistle;
import fr.medievalships.client.caravan.CaravanAmbianceClient;
import fr.medievalships.client.caravan.CaravanRouteHud;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCall;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanRouteAssist;
import fr.medievalships.core.caravan.CaravanType;

/**
 * In-game checks of "the horse knows the way" (1.47.0, team A; part of the scenario {@code caravanes}, on a strip of its own
 * west of the platform): {@code /caravane destination <x> <z>} 40 blocks away on flat ground, the driver at a trot never
 * steering: the horse leads (the HUD's compass strip and its pictogram, a capture), walks near it, stops about five blocks
 * from it (the chime, the driver's words, the destination cleared, the event {@link CaravanRoute#ARRIVED} with the road
 * travelled); a T of {@code dirt_path} with the destination on the left branch (1.44 alone takes the right one): the left
 * branch; "suis-moi" by two presses of the real whistle key: it follows the owner walking, stops behind him when he stops,
 * a third whistle stops it; a lodestone compass held while driving: the destination is the lodestone, once; the commands
 * {@code maison}, nothing, {@code effacer}. Called from {@link CaravanGameTest}.
 */
final class CaravanRouteGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;
	private static boolean listening;
	private static int arrivedEvents;
	private static double arrivedTravel = Double.NaN;

	private CaravanRouteGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static CaravanEntity active(MinecraftServer srv) {
		return CaravanApi.active(player(srv).getUuid());
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.2f", v);
	}

	private static Object[] command(TestServerContext server, String command) {
		return server.computeOnServer(srv -> {
			try {
				return new Object[] {srv.getCommandManager().getDispatcher().execute(command, srv.getCommandSource()), ""};
			} catch (CommandSyntaxException e) {
				return new Object[] {-1, e.getRawMessage().getString()};
			} catch (Exception e) {
				return new Object[] {-1, String.valueOf(e)};
			}
		});
	}

	private static void dismiss(TestServerContext server) {
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			CaravanRoute.clear(srv, player(srv).getUuid());
			return null;
		});
	}

	/** Summons the player's royal caravan at a place facing {@code yaw}; seats him on its bench when asked. */
	private static boolean summon(TestServerContext server, double x, double z, float yaw, boolean board) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(x, Y, z), yaw);
			return c != null && (!board || CaravanApi.board(c, player(srv)));
		});
	}

	/** {horse x, z, horse yaw, speed, gear, distance from the horse's chest to (tx, tz)} on the server; null when none. */
	private static double[] team(TestServerContext server, double tx, double tz) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			double[] h = c.horseWorldXZ();
			float hy = c.horseYaw(1f);
			return new double[] {h[0], h[1], hy, c.forwardSpeed(), c.gear(), CaravanCall.distance(h[0], h[1], hy, tx, tz)};
		});
	}

	/** The destination saved for the player: {x, z} or null. */
	private static double[] saved(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanData.Destination d = CaravanRoute.destination(srv, player(srv).getUuid());
			return d == null ? null : new double[] {d.x(), d.z()};
		});
	}

	/** The client's view: {route state, route x, HUD frames, HUD frames with the horse leading, HUD text, situation said}. */
	private static Object[] client(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> {
			int state = -1;
			float x = Float.NaN;
			String said = "";
			if (c.player != null && c.player.getVehicle() instanceof CaravanEntity ce) {
				state = ce.routeState();
				x = ce.routeX();
			}
			if (c.world != null) {
				for (var e : c.world.getEntities()) {
					if (e instanceof CaravanEntity ce && ce.chatterLine().situation() != null) {
						said = ce.chatterLine().situation().name();
						state = state < 0 ? ce.routeState() : state;
					}
				}
			}
			return new Object[] {state, x, CaravanRouteHud.frames, CaravanRouteHud.leadFrames, CaravanRouteHud.lastText, said};
		});
	}

	/** A quick tap of a movement key (held two ticks), then {@code gap} ticks. */
	private static void tap(ClientGameTestContext context, java.util.function.Function<net.minecraft.client.option.GameOptions, net.minecraft.client.option.KeyBinding> key,
			int taps, int gap) {
		for (int i = 0; i < taps; i++) {
			context.getInput().holdKey(key);
			context.waitTicks(2);
			context.getInput().releaseKey(key);
			context.waitTicks(gap);
		}
	}

	/** The real key "Appeler ma caravane" pressed once (held two ticks). */
	private static void whistleKey(ClientGameTestContext context) {
		context.getInput().holdKey(CaravanAmbianceClient.whistleKey);
		context.waitTicks(2);
		context.getInput().releaseKey(CaravanAmbianceClient.whistleKey);
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		if (!listening) {
			listening = true;
			CaravanRoute.ARRIVED.register((owner, caravan, travelled) -> {
				arrivedEvents++;
				arrivedTravel = travelled;
			});
		}
		final int sx0 = x0 - 100, sx1 = x0 - 40, sz0 = z0 - 30, sz1 = z0 + 70;
		server.runCommand("ride @p dismount");
		dismiss(server);
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", sx0, sz0, sx1, sz1));
		JungleGameTest.tp(server, sx0 + 10.5, Y + 10, sz0 + 2, 0, 30);
		context.waitTicks(20);
		JungleGameTest.platform(context, server, sx0, sz0, sx1, sz1);
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);

		arrival(context, server, check, log, shot, sx0 + 30.5, sz0 + 3.5);
		fork(context, server, check, log, sx0 + 12, sz0);
		followMe(context, server, check, log, shot, sx0 + 30.5, sz0 + 4.5);
		compass(context, server, check, log, sx0 + 30.5, sz0 + 4.5);

		// ---- the commands: maison, nothing (shown), effacer
		Object[] home = command(server, "execute as @p run caravane destination maison");
		double[] h = saved(server);
		Object[] show = command(server, "execute as @p run caravane destination");
		Object[] clear = command(server, "execute as @p run caravane destination effacer");
		double[] after = saved(server);
		Object[] coords = command(server, "execute as @p run caravane destination 120 -340");
		double[] set = saved(server);
		command(server, "execute as @p run caravane destination effacer");
		log.accept("caravanes 1.47: /caravane destination maison " + home[0] + " " + home[1] + " -> " + (h == null ? "none" : f(h[0]) + ", " + f(h[1]))
				+ "; shown " + show[0] + "; effacer " + clear[0] + "; 120 -340 " + coords[0]);
		check.accept(Integer.valueOf(1).equals(home[0]) && h != null && Integer.valueOf(1).equals(show[0]) && Integer.valueOf(1).equals(clear[0])
				&& after == null, "caravanes 1.47: /caravane destination maison, shown, effacer (" + home[0] + ", " + show[0] + ", " + clear[0] + ")");
		check.accept(Integer.valueOf(1).equals(coords[0]) && set != null && Math.abs(set[0] - 120) < 1e-6 && Math.abs(set[1] + 340) < 1e-6,
				"caravanes 1.47: /caravane destination <x> <z> (" + coords[0] + ")");

		// ---- clean up
		server.runCommand("ride @p dismount");
		dismiss(server);
		server.runCommand("clear @a");
		JungleGameTest.platform(context, server, sx0, sz0, sx1, sz1);
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", sx0, sz0, sx1, sz1));
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = false;
			c.options.setPerspective(Perspective.FIRST_PERSON);
		});
		log.accept("caravanes 1.47 A: done");
	}

	/** A destination 40 blocks away on flat ground: the horse leads, walks near it, stops at it; the HUD; the event. */
	private static void arrival(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, double x, double z) {
		boolean ok = summon(server, x, z, 0f, true);
		context.waitTicks(10);
		double[] start = server.computeOnServer(srv -> active(srv).horseWorldXZ());
		double dx = start[0] - 10, dz = start[1] + 40;
		int events0 = arrivedEvents, arrivals0 = server.computeOnServer(srv -> CaravanRoute.arrivals);
		Object[] cmd = command(server, String.format(Locale.ROOT, "execute as @p run caravane destination %.1f %.1f", dx, dz));
		context.waitTicks(25);
		Object[] c0 = client(context);
		check.accept(ok && Integer.valueOf(1).equals(cmd[0]) && ((Integer) c0[0] & 1) != 0 && Math.abs((Float) c0[1] - dx) < 0.5,
				"caravanes 1.47: /caravane destination 40 blocks away, synced to the driver (" + cmd[0] + " " + cmd[1] + ", state " + c0[0] + ", x " + c0[1] + ")");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		tap(context, o -> o.forwardKey, 2, 3);
		boolean shotTaken = false, sawLead = false;
		double topNear = 0, minDistance = 999;
		double[] s = team(server, dx, dz);
		int t;
		for (t = 0; t < 900 && s != null; t++) {
			context.waitTick();
			s = team(server, dx, dz);
			if (s == null) {
				break;
			}
			minDistance = Math.min(minDistance, s[5]);
			if (s[5] < CaravanRouteAssist.DEFAULT_SLOW - 3 && s[5] > CaravanRouteAssist.DEFAULT_ARRIVE + 1) {
				topNear = Math.max(topNear, s[3]);
			}
			if (!sawLead && t % 5 == 0) {
				Object[] c = client(context);
				sawLead = ((Integer) c[0] & 2) != 0;
			}
			if (!shotTaken && t == 90) {
				shotTaken = true;
				shot.accept("caravanes_47_boussole");
			}
			int arrivals = server.computeOnServer(srv -> CaravanRoute.arrivals);
			if (arrivals > arrivals0) {
				break;
			}
		}
		context.waitTicks(30);
		Object[] c1 = client(context);
		context.waitTicks(24);
		double[] e = team(server, dx, dz);
		double[] left = saved(server);
		int arrivals = server.computeOnServer(srv -> CaravanRoute.arrivals);
		log.accept("caravanes 1.47: destination 40 blocks away: arrived " + (arrivals - arrivals0) + " after " + t + " ticks, " + (e == null ? "-" : f(e[5]))
				+ " blocks from it (closest " + f(minDistance) + "), speed near it " + f(topNear) + ", step " + (e == null ? "-" : (int) e[4]) + ", event "
				+ (arrivedEvents - events0) + " (" + f(arrivedTravel) + " blocks travelled), said " + c1[5] + ", HUD " + c0[4] + "/" + c1[4] + ", "
				+ c1[2] + " frames, " + c1[3] + " led");
		check.accept(arrivals == arrivals0 + 1 && e != null && e[5] < CaravanRouteAssist.DEFAULT_ARRIVE + 2 && Math.abs(e[3]) < 0.01
				&& (int) e[4] == CaravanGears.STOP, "caravanes 1.47: the driver never steering, the horse leads there and stops about five blocks from it ("
						+ (e == null ? "-" : f(e[5])) + " blocks, speed " + (e == null ? "-" : f(e[3])) + ")");
		check.accept(topNear > 0 && topNear <= cs().slowSpeed * 1.25 + 0.005, "caravanes 1.47: at a walk near the destination (" + f(topNear) + " b/t)");
		check.accept(sawLead && (Integer) c1[3] > (Integer) c0[3] && (Integer) c1[2] > (Integer) c0[2] && !"".equals(c0[4]),
				"caravanes 1.47: the HUD's compass strip shows the distance and the horse leading (" + c0[4] + ", " + ((Integer) c1[3] - (Integer) c0[3]) + " frames)");
		check.accept(left == null && arrivedEvents == events0 + 1 && arrivedTravel > 25 && arrivedTravel < 60 && "ROUTE_ARRIVED".equals(c1[5]),
				"caravanes 1.47: arrived: destination cleared, the event with the road travelled (" + f(arrivedTravel) + "), the driver's words (" + c1[5] + ")");
		server.runCommand("ride @p dismount");
		dismiss(server);
		context.waitTicks(5);
	}

	/** A T of dirt_path, the destination on the left branch: the horse takes the left branch (alone it takes the right one). */
	private static void fork(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log, int tx,
			int z0) {
		int bz = z0 + 36;
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:dirt_path", tx - 1, GROUND, z0 + 1, tx + 1, GROUND, bz + 1));
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:dirt_path", tx - 10, GROUND, bz - 1, tx + 46, GROUND, bz + 1));
		context.waitTicks(2);
		double dx = tx + 38.5, dz = bz + 0.5;
		boolean ok = summon(server, tx + 0.5, z0 + 3.5, 0f, true);
		context.waitTicks(5);
		Object[] cmd = command(server, String.format(Locale.ROOT, "execute as @p run caravane destination %.1f %.1f", dx, dz));
		context.waitTicks(25);
		tap(context, o -> o.forwardKey, 2, 3);
		int on = 0, n = 0, arrivals0 = server.computeOnServer(srv -> CaravanRoute.arrivals);
		double minX = Double.POSITIVE_INFINITY, maxX = Double.NEGATIVE_INFINITY; // world x (about 20900 here)
		double[] s = team(server, dx, dz);
		for (int t = 0; t < 900 && s != null; t++) {
			context.waitTick();
			s = team(server, dx, dz);
			if (s == null) {
				break;
			}
			double[] q = s;
			boolean onPath = server.computeOnServer(srv -> path(srv.getOverworld(), q[0], q[1])
					|| path(srv.getOverworld(), q[0] + 0.9 * CaravanMotion.fx(q[2]), q[1] + 0.9 * CaravanMotion.fz(q[2])));
			if (q[3] > 0.05) {
				n++;
				on += onPath ? 1 : 0;
			}
			if (q[1] > bz - 2) {
				minX = Math.min(minX, q[0]);
				maxX = Math.max(maxX, q[0]);
			}
			if (server.computeOnServer(srv -> CaravanRoute.arrivals) > arrivals0) {
				break;
			}
		}
		double share = n == 0 ? 0 : (double) on / n;
		double yaw = s == null ? 999 : ShipPose.wrapDegrees(s[2]);
		int arrived = server.computeOnServer(srv -> CaravanRoute.arrivals) - arrivals0;
		log.accept("caravanes 1.47: T road, destination on the left branch: horse at x " + (s == null ? "-" : f(s[0] - tx)) + ", z " + (s == null ? "-" : f(s[1] - bz))
				+ " (yaw " + f(yaw) + "), on the bar from x " + f(minX - tx) + " to " + f(maxX - tx) + ", on the path " + Math.round(share * 100) + " %, arrived "
				+ arrived);
		check.accept(ok && Integer.valueOf(1).equals(cmd[0]) && s != null && s[0] > tx + 20 && Math.abs(s[1] - (bz + 0.5)) < 3 && Double.isFinite(minX) && minX > tx - 4,
				"caravanes 1.47: at a T the horse takes the branch of its destination, the left one (x " + (s == null ? "-" : f(s[0] - tx)) + ", never right of "
						+ f(minX - tx) + ")");
		check.accept(share > 0.8 && arrived == 1, "caravanes 1.47: on the road all the way (" + Math.round(share * 100) + " %), and it arrives (" + arrived + ")");
		server.runCommand("ride @p dismount");
		dismiss(server);
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:stone", tx - 10, GROUND, z0 + 1, tx + 46, GROUND, bz + 1));
		context.waitTicks(5);
	}

	private static boolean path(ServerWorld w, double x, double z) {
		return w.getBlockState(BlockPos.ofFloored(x, GROUND, z)).isOf(Blocks.DIRT_PATH);
	}

	/** "Suis-moi": two presses of the whistle key; it follows the owner walking, stops when he stops; a whistle stops it. */
	private static void followMe(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, double x, double z) {
		server.runCommand("ride @p dismount");
		boolean ok = summon(server, x, z, 0f, false);
		context.waitTicks(5);
		double[] h = server.computeOnServer(srv -> active(srv).horseWorldXZ());
		double px = h[0], pz = h[1] + 7;
		JungleGameTest.tp(server, px, Y, pz, 0, 0);
		context.waitTicks(10);
		server.computeOnServer(srv -> {
			CaravanWhistle.forgetCooldown(player(srv).getUuid());
			return null;
		});
		int started0 = server.computeOnServer(srv -> CaravanRoute.followsStarted);
		whistleKey(context);
		context.waitTicks(8);
		whistleKey(context);
		context.waitTicks(5);
		boolean following = server.computeOnServer(srv -> active(srv) != null && active(srv).route().following());
		int started = server.computeOnServer(srv -> CaravanRoute.followsStarted) - started0;
		Object[] c0 = client(context);
		check.accept(ok && following && started == 1, "caravanes 1.47: two presses of the whistle key: « suis-moi » (" + following + ", " + started + ")");
		// he walks 36 blocks along +Z (an eighth of a block a tick), then stops
		double maxGap = 0;
		boolean shotTaken = false;
		for (int t = 0; t < 288; t++) {
			if (t % 4 == 0) {
				pz += 0.5;
				JungleGameTest.tp(server, px, Y, pz, 0, 0);
			}
			context.waitTick();
			if (t > 80 && t % 8 == 0) {
				double[] q = team(server, px, pz);
				if (q != null) {
					maxGap = Math.max(maxGap, q[5]);
				}
			}
			if (!shotTaken && t == 200) {
				shotTaken = true;
				context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_FRONT));
				context.waitTicks(2);
				shot.accept("caravanes_47_suis_moi");
				context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
			}
		}
		context.waitTicks(140);
		double[] s = team(server, px, pz);
		boolean still = server.computeOnServer(srv -> active(srv) != null && active(srv).route().following());
		Object[] c1 = client(context);
		log.accept("caravanes 1.47: suis-moi: the horse " + (s == null ? "-" : f(s[1] - h[1])) + " blocks on, " + (s == null ? "-" : f(s[5]))
				+ " blocks behind him when he stopped (at most " + f(maxGap) + " on the way), speed " + (s == null ? "-" : f(s[3])) + ", following " + still
				+ ", state " + c0[0] + "/" + c1[0] + ", said " + c1[5]);
		check.accept(s != null && s[1] - h[1] > 25 && maxGap < 18, "caravanes 1.47: it follows him walking (" + (s == null ? "-" : f(s[1] - h[1])) + " blocks, at most "
				+ f(maxGap) + " behind)");
		check.accept(s != null && s[5] > 4.5 && s[5] < 9 && Math.abs(s[3]) < 0.01 && still, "caravanes 1.47: it stops five to eight blocks behind him when he stops ("
				+ (s == null ? "-" : f(s[5])) + ")");
		// a third whistle: it stops following
		int ended0 = server.computeOnServer(srv -> CaravanRoute.followsEnded);
		whistleKey(context);
		context.waitTicks(10);
		boolean after = server.computeOnServer(srv -> active(srv) != null && active(srv).route().following());
		int ended = server.computeOnServer(srv -> CaravanRoute.followsEnded) - ended0;
		Object[] c2 = client(context);
		check.accept(!after && ended == 1 && "FOLLOW_END".equals(c2[5]), "caravanes 1.47: whistled again, it stops following (" + after + ", said " + c2[5] + ")");
		dismiss(server);
		context.waitTicks(5);
	}

	/** A lodestone compass held while driving: the destination is the lodestone, once. */
	private static void compass(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log, double x,
			double z) {
		BlockPos lode = BlockPos.ofFloored(x + 14, Y, z + 30);
		server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:lodestone", lode.getX(), lode.getY(), lode.getZ()));
		boolean ok = summon(server, x, z, 0f, true);
		context.waitTicks(5);
		int set0 = server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			CaravanRoute.clear(srv, p.getUuid());
			CaravanRoute.forgetCompass(p.getUuid());
			ItemStack st = new ItemStack(Items.COMPASS);
			// not tracked: the compass keeps its target whatever the lodestone's point of interest says this tick
			st.set(DataComponentTypes.LODESTONE_TRACKER, new LodestoneTrackerComponent(Optional.of(GlobalPos.create(World.OVERWORLD, lode)), false));
			p.setStackInHand(Hand.MAIN_HAND, st);
			return CaravanRoute.destinationsSet;
		});
		context.waitTicks(25);
		double[] d = saved(server);
		int set1 = server.computeOnServer(srv -> CaravanRoute.destinationsSet);
		context.waitTicks(30);
		int set2 = server.computeOnServer(srv -> CaravanRoute.destinationsSet);
		log.accept("caravanes 1.47: lodestone compass at " + lode.toShortString() + ": destination " + (d == null ? "none" : f(d[0]) + ", " + f(d[1])) + ", set "
				+ (set1 - set0) + " then " + (set2 - set1) + " more");
		check.accept(ok && d != null && Math.abs(d[0] - (lode.getX() + 0.5)) < 1e-6 && Math.abs(d[1] - (lode.getZ() + 0.5)) < 1e-6 && set1 == set0 + 1 && set2 == set1,
				"caravanes 1.47: a lodestone compass in hand while driving: the destination is the lodestone, once (" + (set1 - set0) + ", " + (set2 - set1) + ")");
		server.computeOnServer(srv -> {
			player(srv).setStackInHand(Hand.MAIN_HAND, ItemStack.EMPTY);
			return null;
		});
		server.runCommand("ride @p dismount");
		dismiss(server);
		server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:air", lode.getX(), lode.getY(), lode.getZ()));
		context.waitTicks(5);
	}

	private static fr.medievalships.core.caravan.CaravanSettings cs() {
		return fr.medievalships.data.ConfigManager.server().caravanes;
	}

}
