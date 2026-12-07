package fr.medievalships.test;

import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.caravan.CaravanGearHud;
import fr.medievalships.client.render.CaravanAnim;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the caravans' driving in 1.44.0 (part of the scenario {@code caravanes}, solo and dedicated server, on
 * its platform): the spurs with the player's real Sprint key at the gallop (the burst's speed beyond the gallop, four spurs
 * then the horse's refusal and its small slowing down, a spur coming back about six seconds after the burst, the rowels on
 * the HUD, the horse's answer and its sounds on the client, the mode {@code maintenir}); the roads followed by the horse
 * alone, launched with no direction on an L and a T of {@code dirt_path} (it takes the turn and stays on the road, the
 * driver's key taking the reins back and the following coming back, the HUD's road sign moving). Called from
 * {@link CaravanGameTest}.
 */
final class CaravanDriveGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;

	private CaravanDriveGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static CaravanEntity active(MinecraftServer srv) {
		return CaravanApi.active(player(srv).getUuid());
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.3f", v);
	}

	/** The player's caravan on the server: {x, z, body yaw, horse yaw, speed, gear, front hooves x, z}; null when none. */
	private static double[] team(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			double[] hl = c.horseLocal(1f);
			double[] hw = c.pose().toWorld(hl[0], 0, hl[2]);
			float hy = c.horseYaw(1f);
			return new double[] {c.getX(), c.getZ(), c.getYaw(), hy, c.forwardSpeed(), c.gear(), hw[0] + 0.9 * CaravanMotion.fx(hy),
					hw[2] + 0.9 * CaravanMotion.fz(hy), hw[0], hw[2]};
		});
	}

	/** The player's caravan's speed on the server (0 when none). */
	private static double speed(TestServerContext server) {
		double[] t = team(server);
		return t == null ? 0 : t[4];
	}

	/** {touches, refusals, spurs ready, ticks followed, burst (1/0)} of the player's caravan on the server. */
	private static int[] counts(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? new int[] {-1, -1, -1, -1, -1} : c.drivingCounts();
		});
	}

	/** {following (synced), spurs ready (synced), spur charge, HUD follow frames, HUD spur frames, HUD spurs shown, spurs answered, spur sounds}. */
	private static Object[] client(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> {
			boolean following = false;
			int ready = -1;
			float charge = 0;
			if (c.player != null && c.player.getVehicle() instanceof CaravanEntity ce) {
				following = ce.followingRoad();
				ready = ce.spursReady();
				charge = ce.spurCharge();
			}
			return new Object[] {following, ready, charge, CaravanGearHud.followFrames, CaravanGearHud.spurFrames, CaravanGearHud.lastSpursShown,
					CaravanAnim.spursSeen, CaravanAnim.spurSounds};
		});
	}

	/** Summons the player's royal caravan at a place, facing {@code yaw}, and seats him on its bench. */
	private static boolean summon(TestServerContext server, double x, double z, float yaw) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(x, Y, z), yaw);
			return c != null && CaravanApi.board(c, player(srv));
		});
	}

	/** A quick tap of a key (held two ticks), then {@code gap} ticks. */
	private static void tap(ClientGameTestContext context, java.util.function.Function<net.minecraft.client.option.GameOptions, net.minecraft.client.option.KeyBinding> key,
			int taps, int gap) {
		for (int i = 0; i < taps; i++) {
			context.getInput().holdKey(key);
			context.waitTicks(2);
			context.getInput().releaseKey(key);
			context.waitTicks(gap);
		}
	}

	/** Is this world column a path block at the platform's ground? */
	private static boolean path(ServerWorld w, double x, double z) {
		return w.getBlockState(BlockPos.ofFloored(x, GROUND, z)).isOf(Blocks.DIRT_PATH);
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			return null;
		});
		server.runCommand("ride @p dismount");
		context.waitTicks(5);
		CaravanSettings cs = ConfigManager.server().caravanes;
		double gallopSpeed = cs.maxSpeed, boost = cs.spurBoost;

		// ---- the spurs, by the real Sprint key at the gallop, on stone (no road: the plain's speeds)
		int lane = x0 + 36;
		boolean ok = summon(server, lane + 0.5, z0 - 26.5, 0f);
		check.accept(ok, "caravanes 1.44: a caravan for the spurs, the player on its bench");
		context.waitTicks(10);
		Object[] c0 = client(context);
		// below the gallop the key does nothing
		tap(context, o -> o.forwardKey, 1, 6);
		tap(context, o -> o.sprintKey, 1, 6);
		int[] k0 = counts(server);
		check.accept(k0[0] == 0 && k0[1] == 0 && k0[2] == cs.spurs, "caravanes 1.44: below the gallop Sprint does nothing (" + k0[0] + " touches, " + k0[1]
				+ " refusals, " + k0[2] + " ready)");
		tap(context, o -> o.forwardKey, 2, 3);
		context.waitTicks(80);
		double gallop = 0;
		for (int t = 0; t < 10; t++) {
			context.waitTick();
			gallop += speed(server) / 10;
		}
		double[] g = team(server);
		int gearNow = g == null ? -9 : (int) g[5];
		// one touch: the burst
		tap(context, o -> o.sprintKey, 1, 0);
		double peak = 0, burstSum = 0;
		for (int t = 0; t < 38; t++) {
			context.waitTick();
			double v = speed(server);
			peak = Math.max(peak, v);
			if (t >= 10) {
				burstSum += v / 28;
			}
		}
		int[] k1 = counts(server);
		log.accept("caravanes 1.44: gallop " + f(gallop) + " b/t (step " + gearNow + "), with a spur: top " + f(peak) + ", mean " + f(burstSum) + " b/t, "
				+ k1[2] + " spurs left");
		check.accept(gearNow == CaravanGears.FAST && Math.abs(gallop - gallopSpeed) < 0.01, "caravanes 1.44: galloping first (" + f(gallop) + " b/t)");
		check.accept(k1[0] == 1 && k1[2] == cs.spurs - 1, "caravanes 1.44: the real Sprint key gives a touch of the spurs (" + k1[0] + " touches, " + k1[2]
				+ " left)");
		check.accept(peak > gallop * 1.3 && burstSum > gallop * 1.25, "caravanes 1.44: the burst goes beyond the gallop (top " + f(peak) + ", mean "
				+ f(burstSum) + " against " + f(gallop) + " b/t; +" + Math.round(boost * 100) + " % asked)");
		// the rowels on the HUD (first person), and the horse's answer on the client
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		tap(context, o -> o.sprintKey, 1, 3);
		context.waitTicks(4);
		shot.accept("caravanes_14_eperons_hud");
		Object[] c1 = client(context);
		check.accept((Integer) c1[4] > (Integer) c0[4] && Integer.valueOf(cs.spurs - 2).equals(c1[5]), "caravanes 1.44: the spurs' rowels on the HUD ("
				+ c1[5] + " ready shown)");
		check.accept((Integer) c1[6] >= (Integer) c0[6] + 2 && (Integer) c1[7] >= (Integer) c0[7] + 2,
				"caravanes 1.44: the horse answers each touch and its sounds are played (" + ((Integer) c1[6] - (Integer) c0[6]) + " answers, "
						+ ((Integer) c1[7] - (Integer) c0[7]) + " sounds)");
		// the last two, then none left: the horse refuses and slows down a little
		tap(context, o -> o.sprintKey, 2, 10);
		int[] k2 = counts(server);
		long burstEnd = -1;
		for (int t = 0; t < 80 && burstEnd < 0; t++) {
			context.waitTick();
			if (counts(server)[4] == 0) {
				burstEnd = t;
			}
		}
		context.waitTicks(15);
		double before = speed(server);
		tap(context, o -> o.sprintKey, 1, 0);
		double lowest = before;
		for (int t = 0; t < 22; t++) {
			context.waitTick();
			lowest = Math.min(lowest, speed(server));
		}
		int[] k3 = counts(server);
		log.accept("caravanes 1.44: four spurs spent (" + k2[0] + " touches, " + k2[2] + " left), burst over " + burstEnd + " ticks after the last; refused: "
				+ f(before) + " -> " + f(lowest) + " b/t");
		check.accept(k2[0] == 4 && k2[2] == 0, "caravanes 1.44: four spurs, spent one per touch (" + k2[0] + ", " + k2[2] + " left)");
		check.accept(k3[1] == 1 && k3[0] == 4, "caravanes 1.44: with none left the horse refuses (" + k3[1] + " refusal)");
		check.accept(lowest < before * 0.95 && lowest > before * 0.75, "caravanes 1.44: and slows down a little (" + f(before) + " -> " + f(lowest) + " b/t)");
		// stopped; a spur comes back about six seconds after the burst
		tap(context, o -> o.backKey, 3, 3);
		int back = -1;
		for (int t = 0; t < 200 && back < 0; t++) {
			context.waitTick();
			if (counts(server)[2] >= 1) {
				back = t;
			}
		}
		context.waitTicks(3);
		Object[] c2 = client(context);
		log.accept("caravanes 1.44: a spur back " + back + " ticks after the stop began (the burst ended about 60 ticks before), client sees " + c2[1]
				+ " ready, charge " + c2[2]);
		check.accept(back >= 0 && Integer.valueOf(1).equals(c2[1]), "caravanes 1.44: a spur comes back after a while, seen by the client (" + back
				+ " ticks, " + c2[1] + ")");
		// the mode "maintenir": Forward held to the gallop, then Sprint
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.gearMode = CaravanGears.Mode.MAINTENIR.id;
			CaravanApi.dismiss(player(srv));
			return null;
		});
		context.waitTicks(3);
		ok = summon(server, x0 + 48.5, z0 - 26.5, 0f);
		context.waitTicks(10);
		context.getInput().holdKey(o -> o.forwardKey);
		context.waitTicks(70);
		double heldGallop = speed(server);
		tap(context, o -> o.sprintKey, 1, 0);
		double heldPeak = 0;
		for (int t = 0; t < 20; t++) {
			context.waitTick();
			heldPeak = Math.max(heldPeak, speed(server));
		}
		int[] k4 = counts(server);
		context.getInput().releaseKey(o -> o.forwardKey);
		context.getInput().holdKey(o -> o.backKey);
		context.waitTicks(30);
		context.getInput().releaseKey(o -> o.backKey);
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.gearMode = CaravanGears.Mode.PALIERS.id;
			CaravanApi.dismiss(player(srv));
			return null;
		});
		check.accept(ok && k4[0] == 1 && heldPeak > heldGallop * 1.2, "caravanes 1.44: mode \"maintenir\": Sprint at the gallop spurs too (" + f(heldGallop)
				+ " -> " + f(heldPeak) + " b/t, " + k4[0] + " touch)");
		context.waitTicks(5);

		// ---- the roads followed: an L of dirt_path (3 wide), turning left; launched with no direction
		int lx = x0, cz = z0 + 11;
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:dirt_path", lx - 1, GROUND, z0 - 29, lx + 1, GROUND, cz + 1));
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:dirt_path", lx - 1, GROUND, cz - 1, lx + 44, GROUND, cz + 1));
		context.waitTicks(2);
		ok = summon(server, lx + 0.5, z0 - 26.5, 0f);
		check.accept(ok, "caravanes 1.44: a caravan at the start of the L road");
		context.waitTicks(10);
		Object[] c3 = client(context);
		tap(context, o -> o.forwardKey, 2, 3);
		int on = 0, n = 0;
		boolean sawFollow = false, shotTurn = false;
		double maxArt = 0;
		double[] s = team(server);
		for (int t = 0; t < 640 && s != null && s[8] < lx + 30; t++) {
			context.waitTick();
			s = team(server);
			if (s == null) {
				break;
			}
			double[] q = s;
			boolean onPath = server.computeOnServer(srv -> path(srv.getOverworld(), q[6], q[7]) || path(srv.getOverworld(), q[8], q[9]));
			if (q[4] > 0.05) {
				n++;
				on += onPath ? 1 : 0;
			}
			maxArt = Math.max(maxArt, Math.abs(ShipPose.wrapDegrees(q[3] - q[2])));
			if (!sawFollow && Boolean.TRUE.equals(client(context)[0])) {
				sawFollow = true;
			}
			if (!shotTurn && ShipPose.wrapDegrees(q[3]) < -40) {
				shotTurn = true;
				context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
				context.waitTicks(3);
				shot.accept("caravanes_15_suivi_virage");
			}
		}
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		context.waitTicks(3);
		shot.accept("caravanes_16_suivi_hud");
		Object[] c4 = client(context);
		int[] k5 = counts(server);
		double share = n == 0 ? 0 : (double) on / n;
		double yawEnd = s == null ? 999 : ShipPose.wrapDegrees(s[3]);
		log.accept("caravanes 1.44: L road: horse on the path " + Math.round(share * 100) + " % of " + n + " ticks, followed " + k5[3] + " ticks, final yaw "
				+ f(yawEnd) + " (body " + (s == null ? "-" : f(ShipPose.wrapDegrees(s[2]))) + "), at x " + (s == null ? "-" : f(s[8] - lx)) + " z "
				+ (s == null ? "-" : f(s[9] - z0)) + ", articulation up to " + f(maxArt));
		check.accept(s != null && Math.abs(yawEnd + 90) < 10 && s[8] > lx + 20 && Math.abs(s[9] - (cz + 0.5)) < 2.5,
				"caravanes 1.44: launched with no direction, the horse follows the L road's turn (yaw " + f(yawEnd) + ", on the second leg)");
		check.accept(share > 0.85, "caravanes 1.44: and stays on the road (horse on the path " + Math.round(share * 100) + " % of the way)");
		check.accept(sawFollow && (Integer) c4[3] > (Integer) c3[3], "caravanes 1.44: the HUD's road sign moves while the horse follows (" + sawFollow + ", "
				+ ((Integer) c4[3] - (Integer) c3[3]) + " frames)");
		// the driver's key takes the reins back at once; released, the following comes back after half a second
		context.getInput().holdKey(o -> o.rightKey);
		context.waitTicks(6);
		boolean followingHeld = Boolean.TRUE.equals(client(context)[0]);
		double[] held = team(server);
		double yawHeld = held == null ? -999 : ShipPose.wrapDegrees(held[3]);
		context.getInput().releaseKey(o -> o.rightKey);
		int resumed = -1;
		for (int t = 0; t < 40 && resumed < 0; t++) {
			context.waitTick();
			if (Boolean.TRUE.equals(client(context)[0])) {
				resumed = t;
			}
		}
		log.accept("caravanes 1.44: right held: yaw " + f(yawEnd) + " -> " + f(yawHeld) + ", following " + followingHeld + "; released, following again after "
				+ resumed + " ticks");
		check.accept(!followingHeld && yawHeld > yawEnd + 3, "caravanes 1.44: the Right key takes the reins back at once (yaw " + f(yawEnd) + " -> " + f(yawHeld)
				+ ")");
		check.accept(resumed >= 6 && resumed <= 25, "caravanes 1.44: released, the horse follows the road again after about half a second (" + resumed + " ticks)");
		tap(context, o -> o.backKey, 2, 3);
		context.waitTicks(30);
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			return null;
		});
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:stone", lx - 1, GROUND, z0 - 29, lx + 44, GROUND, cz + 1));

		// ---- a T: the stem along +Z, the bar across; the horse turns onto the bar and stays on the road
		int tx = x0 + 20, bz = z0 + 21;
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:dirt_path", tx - 1, GROUND, z0 - 29, tx + 1, GROUND, bz + 1));
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:dirt_path", tx - 28, GROUND, bz - 1, tx + 28, GROUND, bz + 1));
		context.waitTicks(2);
		ok = summon(server, tx + 0.5, z0 - 26.5, 0f);
		context.waitTicks(10);
		tap(context, o -> o.forwardKey, 2, 3);
		on = 0;
		n = 0;
		s = team(server);
		for (int t = 0; t < 640 && s != null && Math.abs(s[8] - tx) < 20; t++) {
			context.waitTick();
			s = team(server);
			if (s == null) {
				break;
			}
			double[] q = s;
			boolean onPath = server.computeOnServer(srv -> path(srv.getOverworld(), q[6], q[7]) || path(srv.getOverworld(), q[8], q[9]));
			if (q[4] > 0.05) {
				n++;
				on += onPath ? 1 : 0;
			}
		}
		double tShare = n == 0 ? 0 : (double) on / n;
		double tYaw = s == null ? 999 : ShipPose.wrapDegrees(s[3]);
		log.accept("caravanes 1.44: T road: horse on the path " + Math.round(tShare * 100) + " %, final yaw " + f(tYaw) + " (" + (tYaw > 0 ? "right" : "left")
				+ "), z " + (s == null ? "-" : f(s[9] - z0)));
		check.accept(ok && s != null && Math.abs(Math.abs(tYaw) - 90) < 10 && Math.abs(s[9] - (bz + 0.5)) < 2.5 && tShare > 0.85,
				"caravanes 1.44: at a T the horse turns onto the bar and stays on the road (yaw " + f(tYaw) + ", " + Math.round(tShare * 100) + " % on the path)");
		tap(context, o -> o.backKey, 2, 3);
		context.waitTicks(30);
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			return null;
		});
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:stone", tx - 28, GROUND, z0 - 29, tx + 28, GROUND, bz + 1));
		context.waitTicks(5);
		log.accept("caravanes 1.44: done");
	}
}
