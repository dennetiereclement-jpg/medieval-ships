package fr.medievalships.test;

import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.function.Function;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.GameOptions;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.ItemEntity;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.projectile.ArrowEntity;
import net.minecraft.entity.projectile.PersistentProjectileEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanCollisions;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanGround;
import fr.medievalships.client.caravan.CaravanTerrainClient;
import fr.medievalships.client.vehicle.VehicleCamera;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanArrows;
import fr.medievalships.core.caravan.CaravanFord;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSlope;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the ground in 1.46.0 (part of the scenario {@code caravanes}, solo and dedicated server), on a strip of
 * its own beside the caravans' platform (built here, flattened again after):
 *
 * <ul>
 * <li>slopes: a mound (one block up every three, a plateau, one block down every three) taken at the gallop with the real
 * keys: the gallop unchanged on the flat, the climb slower with the horse pulling and breathing, the descent's speed capped
 * with the driver braking and the brake's squeal playing, never stopped on the way;</li>
 * <li>a ford (a ditch of one block of water across the lane): crossed, slower in it, the splashes, the wake, the water's
 * sounds, the wheels dripping after; the ruts on sand and snow before and after it (laid, drawn, captured);</li>
 * <li>arrows: shot at the flank, planted in the body (synced, following it when it rolls, picked up as usual, dropped when
 * it goes), a snowball broken on it, an arrow at the horse fallen at its foot, the driver's own arrow passing through his
 * caravan;</li>
 * <li>what the server's part of it costs per caravan tick, against the motion's.</li>
 * </ul>
 *
 * Called from {@link CaravanGameTest}.
 */
final class CaravanTerrainGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;
	/** The mound: its height (blocks, one every three along the lane) and its plateau's length. */
	private static final int HEIGHT = 6, PLATEAU = 12;
	/** {@link #client} fields. */
	private static final int BRAKE = 0, PULL = 1, LOOPS = 4, BRAKE_TICKS = 5, BREATHS = 6, SPLASHES = 7, WAKES = 8, DRIPS = 9, FORD_SOUNDS = 10,
			LAID = 11, PRINTS = 12, DRAWN = 13;
	/** {@link #team} fields. */
	private static final int TY = 1, TZ = 2, SPEED = 3, GRADE = 4, FORD = 5;

	private CaravanTerrainGameTest() {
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

	private static void fill(TestServerContext server, int x1, int y1, int z1, int x2, int y2, int z2, String block) {
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d %s", x1, y1, z1, x2, y2, z2, block));
	}

	/** The player's caravan on the server: {x, y, z, speed, grade (synced), share in a ford (synced)}; null when none. */
	private static double[] team(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? null : new double[] {c.getX(), c.getY(), c.getZ(), c.forwardSpeed(), c.slopeGrade(), c.fordShare()};
		});
	}

	/**
	 * The client: {the driver's brake, the horse's pull, the grade, the share in a ford} of the caravan the player rides,
	 * and the counters of {@link CaravanTerrainClient}.
	 */
	private static double[] client(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> {
			double brake = 0, pull = 0, slope = 0, ford = 0;
			if (c.player != null && c.player.getVehicle() instanceof CaravanEntity ce) {
				brake = ce.ground().brake(1f);
				pull = ce.ground().pull(1f);
				slope = ce.ground().slope(1f);
				ford = ce.fordShare();
			}
			return new double[] {brake, pull, slope, ford, CaravanTerrainClient.brakeLoops, CaravanTerrainClient.brakeTicks, CaravanTerrainClient.breaths,
					CaravanTerrainClient.splashes, CaravanTerrainClient.wakes, CaravanTerrainClient.drips, CaravanTerrainClient.fordSounds,
					CaravanTerrainClient.tracksLaid, CaravanTerrainClient.printsLaid, CaravanTerrainClient.tracksDrawn};
		});
	}

	/** Summons the player's royal caravan facing +Z and seats him on its bench. */
	private static boolean summon(TestServerContext server, double x, double z) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(x, Y, z), 0f);
			return c != null && CaravanApi.board(c, player(srv));
		});
	}

	private static void dismiss(TestServerContext server) {
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			return null;
		});
	}

	/** A quick tap of a key (held two ticks), then {@code gap} ticks. */
	private static void tap(ClientGameTestContext context, Function<GameOptions, KeyBinding> key, int taps, int gap) {
		for (int i = 0; i < taps; i++) {
			context.getInput().holdKey(key);
			context.waitTicks(2);
			context.getInput().releaseKey(key);
			context.waitTicks(gap);
		}
	}

	/**
	 * A capture from the side: the pilot camera turned round the caravan by the free look (the mouse's own entry point,
	 * as {@code CaravanSolidGameTest} does), then turned back.
	 */
	private static void sideShot(ClientGameTestContext context, Consumer<String> shot, String name) {
		final int steps = 10;
		context.runOnClient((MinecraftClient c) -> {
			for (int i = 0; i < steps; i++) {
				VehicleCamera.look(c.player, 60, 0);
			}
			c.options.hudHidden = true;
		});
		context.waitTicks(6);
		shot.accept(name);
		context.runOnClient((MinecraftClient c) -> {
			for (int i = 0; i < steps; i++) {
				VehicleCamera.look(c.player, -60, 0);
			}
			c.options.hudHidden = false;
		});
	}

	/** {1.46.0's part ns, its ticks, the motion's ns, the caravans' ticks, their whole tick ns} on the server. */
	private static long[] costs(TestServerContext server) {
		return server.computeOnServer(srv -> {
			long[] s = CaravanCollisions.stats(false);
			return new long[] {CaravanGround.NANOS[0], CaravanGround.TICKS[0], s[8], s[6], s[5]};
		});
	}

	/** {planted, dropped, broken, own passed, picked up} on the server so far. */
	private static long[] arrowCounts(TestServerContext server) {
		return server.computeOnServer(srv -> new long[] {CaravanGround.PLANTED[0], CaravanGround.DROPPED[0], CaravanGround.BROKEN[0], CaravanGround.OWN[0],
				CaravanGround.PICKED[0]});
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final int sx0 = x0 + 108, sx1 = x0 + 150, sz0 = z0 - 30, sz1 = z0 + 110;
		server.runCommand("ride @p dismount");
		dismiss(server);
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", sx0, sz0, sx1, sz1));
		JungleGameTest.tp(server, x0 + 118.5, Y + 10, z0 - 20, 0, 30);
		context.waitTicks(20);
		JungleGameTest.platform(context, server, sx0, sz0, sx1, sz1);
		CaravanSettings cs = ConfigManager.server().caravanes;
		long[] cost0 = costs(server);

		slopes(context, server, check, log, shot, cs, x0 + 118, z0);
		long[] cost1 = costs(server);
		ford(context, server, check, log, shot, cs, x0 + 140, z0);
		arrows(context, server, check, log, shot, x0 + 128.5, z0 + 76.5);

		// ---- what the server's part costs (slopes and fords, each caravan tick), against the motion's, while driving
		double ticks = Math.max(1, cost1[1] - cost0[1]), caravanTicks = Math.max(1, cost1[3] - cost0[3]);
		double part = (cost1[0] - cost0[0]) / 1e3 / ticks, motion = (cost1[2] - cost0[2]) / 1e3 / caravanTicks, whole = (cost1[4] - cost0[4]) / 1e3 / caravanTicks;
		log.accept(String.format(Locale.ROOT, "caravanes 1.46: server, driving over the mound: slopes and fords %.2f µs per caravan tick (%.0f ticks), the motion "
				+ "%.1f µs, the whole tick %.1f µs (%.1f %% of it)", part, ticks, motion, whole, whole > 0 ? 100 * part / whole : 0));
		check.accept(ticks > 100 && part < 50, String.format(Locale.ROOT, "caravanes 1.46: the server's part of the slopes and fords is measured and small "
				+ "(%.2f µs per tick)", part));

		// ---- clean up: the strip flattened again
		server.runCommand("ride @p dismount");
		dismiss(server);
		server.runCommand("kill @e[type=minecraft:arrow]");
		server.runCommand("kill @e[type=minecraft:item]");
		JungleGameTest.platform(context, server, sx0, sz0, sx1, sz1);
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", sx0, sz0, sx1, sz1));
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = false;
			c.options.setPerspective(Perspective.FIRST_PERSON);
		});
		context.waitTicks(5);
		log.accept("caravanes 1.46: done");
	}

	// ------------------------------------------------------------------ slopes

	private static void slopes(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, CaravanSettings cs, int ax, int z0) {
		// a mound across the lane: one block up every three blocks, a plateau, one block down every three
		final int zA = z0 - 2, zD = zA + 3 * HEIGHT + PLATEAU, zFlat = zD + 3 * (HEIGHT - 1);
		for (int h = 1; h <= HEIGHT; h++) {
			fill(server, ax - 5, GROUND + h, zA + 3 * (h - 1), ax + 5, GROUND + h, zD + 3 * (HEIGHT - h) - 1, "minecraft:stone");
		}
		JungleGameTest.tp(server, ax + 3.5, Y, z0 - 22, 0, 0);
		context.waitTicks(5);
		boolean ok = summon(server, ax + 0.5, z0 - 26.5);
		check.accept(ok, "caravanes 1.46: a caravan before the mound, the player on its bench");
		context.waitTicks(10);
		double[] c0 = client(context);
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		tap(context, o -> o.forwardKey, 3, 2);
		double gallop = 0, maxGrade = 0, minGrade = 0, climbMin = 9, descentMax = 0, descentMin = 9, maxRise = 0, top = Y, lowest = 9, maxPull = 0,
				maxBrake = 0;
		int gallopN = 0;
		boolean climbShot = false, brakeShot = false;
		final double capGrade = -0.25, cap = cs.maxSpeed * CaravanSlope.speedFactor(capGrade, cs.slopeSlowdown) + 0.02;
		double[] s = team(server);
		double lastY = s == null ? Y : s[TY];
		for (int t = 0; t < 900 && s != null && s[TZ] < zFlat + 14; t++) {
			context.waitTick();
			s = team(server);
			if (s == null) {
				break;
			}
			double[] k = client(context);
			maxRise = Math.max(maxRise, s[TY] - lastY);
			lastY = s[TY];
			top = Math.max(top, s[TY]);
			if (s[TZ] > z0 - 16 && s[TZ] < z0 - 10) {
				gallop += s[SPEED];
				gallopN++;
			}
			maxGrade = Math.max(maxGrade, s[GRADE]);
			minGrade = Math.min(minGrade, s[GRADE]);
			if (s[GRADE] >= 0.25) {
				climbMin = Math.min(climbMin, s[SPEED]);
			}
			if (s[GRADE] <= capGrade) {
				descentMax = Math.max(descentMax, s[SPEED]);
				descentMin = Math.min(descentMin, s[SPEED]);
			}
			if (s[TZ] > zA - 6 && s[TZ] < zFlat) {
				lowest = Math.min(lowest, s[SPEED]);
			}
			maxPull = Math.max(maxPull, k[PULL]);
			maxBrake = Math.max(maxBrake, k[BRAKE]);
			boolean captured = false;
			if (!climbShot && k[PULL] > 0.5) {
				climbShot = captured = true;
				shot.accept("caravanes_24_montee");
				sideShot(context, shot, "caravanes_24_montee_cote");
			}
			if (!brakeShot && k[BRAKE] > 0.5) {
				brakeShot = captured = true;
				shot.accept("caravanes_20_descente_frein");
				sideShot(context, shot, "caravanes_20_descente_frein_cote");
			}
			if (captured) {
				// the ticks of a capture are not sampled: the next rise is measured from here
				double[] q = team(server);
				lastY = q == null ? lastY : q[TY];
			}
		}
		double[] c1 = client(context);
		double flat = gallopN == 0 ? 0 : gallop / gallopN;
		double climbRate = new CaravanMotion.Params().climbRate;
		log.accept("caravanes 1.46: mound 1:3, " + HEIGHT + " high: gallop on the flat " + f(flat) + " b/t (" + f(cs.maxSpeed) + " set); grade up to " + f(maxGrade)
				+ ", climbing at " + f(climbMin) + " b/t at the least; grade down to " + f(minGrade) + ", descending at " + f(descentMin) + " to " + f(descentMax)
				+ " b/t (cap " + f(cap) + "); slowest on the mound " + f(lowest) + "; pull up to " + f(maxPull) + ", brake up to " + f(maxBrake) + "; "
				+ (int) (c1[BREATHS] - c0[BREATHS]) + " breaths, " + (int) (c1[LOOPS] - c0[LOOPS]) + " brake loops heard " + (int) (c1[BRAKE_TICKS] - c0[BRAKE_TICKS])
				+ " ticks; at z " + (s == null ? "-" : f(s[TZ] - z0)) + " y " + (s == null ? "-" : f(s[TY] - Y)));
		check.accept(gallopN > 5 && Math.abs(flat - cs.maxSpeed) < 0.006, "caravanes 1.46: on the flat the gallop is unchanged (" + f(flat) + " b/t)");
		check.accept(top >= Y + HEIGHT - 0.01 && maxRise <= climbRate + 0.02, "caravanes 1.46: up the mound onto its plateau without a jump (top y " + f(top - Y)
				+ ", largest rise " + f(maxRise) + " per tick)");
		check.accept(maxGrade >= 0.25 && climbMin < cs.maxSpeed * 0.88 && climbMin > cs.maxSpeed * (1 - CaravanSlope.MAX_SLOWDOWN) - 0.02,
				"caravanes 1.46: slower up a marked climb (grade " + f(maxGrade) + ", " + f(climbMin) + " b/t)");
		check.accept(maxPull >= 0.35 && c1[BREATHS] > c0[BREATHS], "caravanes 1.46: the horse pulls and breathes hard up the climb (pull " + f(maxPull) + ", "
				+ (int) (c1[BREATHS] - c0[BREATHS]) + " breaths)");
		check.accept(minGrade <= capGrade && descentMax <= cap, "caravanes 1.46: down a marked descent the speed is capped (grade " + f(minGrade) + ", at most "
				+ f(descentMax) + " b/t, cap " + f(cap) + ")");
		check.accept(maxBrake >= 0.4 && c1[LOOPS] > c0[LOOPS] && c1[BRAKE_TICKS] - c0[BRAKE_TICKS] >= 10, "caravanes 1.46: the driver brakes, the brake squeals ("
				+ f(maxBrake) + ", " + (int) (c1[LOOPS] - c0[LOOPS]) + " loops, " + (int) (c1[BRAKE_TICKS] - c0[BRAKE_TICKS]) + " ticks)");
		check.accept(s != null && s[TZ] > zFlat && Math.abs(s[TY] - Y) < 0.01 && lowest > 0.08, "caravanes 1.46: over the mound and down, never stopped on it "
				+ "(slowest " + f(lowest) + " b/t)");
		check.accept(climbShot && brakeShot, "caravanes 1.46: the climb and the descent captured (" + climbShot + ", " + brakeShot + ")");
		tap(context, o -> o.backKey, 3, 3);
		context.waitTicks(40);
		dismiss(server);
		context.waitTicks(5);
	}

	// ------------------------------------------------------------------ the ford and the ruts

	private static void ford(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, CaravanSettings cs, int bx, int z0) {
		final int sand0 = z0 - 6, sand1 = z0 + 12, ford0 = z0 + 20, ford1 = z0 + 31, snow0 = z0 + 40, snow1 = z0 + 57;
		fill(server, bx - 5, GROUND, sand0, bx + 5, GROUND, sand1, "minecraft:sand");
		// a ditch of one block of water across the lane, its bed one block down (the banks hold the water)
		fill(server, bx - 5, GROUND, ford0, bx + 5, GROUND, ford1, "minecraft:water");
		fill(server, bx - 5, GROUND, snow0, bx + 5, GROUND, snow1, "minecraft:snow_block");
		JungleGameTest.tp(server, bx + 3.5, Y, z0 - 22, 0, 0);
		context.waitTicks(5);
		boolean ok = summon(server, bx + 0.5, z0 - 26.5);
		check.accept(ok, "caravanes 1.46: a caravan before the sand, the ford and the snow");
		context.waitTicks(10);
		double[] c0 = client(context);
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		tap(context, o -> o.forwardKey, 3, 2);
		double minY = 99, maxShare = 0, fordMin = 9;
		int full = 0, outTicks = -1;
		boolean fordShot = false, wasIn = false;
		double dripsOut = 0, dripsAfter = 0;
		double[] s = team(server);
		for (int t = 0; t < 900 && s != null && s[TZ] < snow1 + 6; t++) {
			context.waitTick();
			s = team(server);
			if (s == null) {
				break;
			}
			minY = Math.min(minY, s[TY]);
			maxShare = Math.max(maxShare, s[FORD]);
			if (s[FORD] >= 0.999) {
				fordMin = Math.min(fordMin, s[SPEED]);
				if (++full == 8 && !fordShot) {
					fordShot = true;
					shot.accept("caravanes_21_gue");
					sideShot(context, shot, "caravanes_21_gue_cote");
				}
			}
			if (s[FORD] > 0) {
				wasIn = true;
			} else if (wasIn && outTicks < 0) {
				outTicks = 0;
				dripsOut = client(context)[DRIPS];
			}
			if (outTicks >= 0 && ++outTicks == 60) {
				dripsAfter = client(context)[DRIPS];
			}
		}
		double[] c1 = client(context);
		double fordCap = cs.maxSpeed * CaravanFord.speedFactor(1, cs.fordSpeed) + 0.012;
		log.accept("caravanes 1.46: ford: down to y " + f(minY - Y) + ", share up to " + f(maxShare) + ", " + full + " ticks all in it, at " + f(fordMin)
				+ " b/t at the least (cap " + f(fordCap) + "); " + (int) (c1[SPLASHES] - c0[SPLASHES]) + " splashes, " + (int) (c1[WAKES] - c0[WAKES]) + " wake, "
				+ (int) (c1[FORD_SOUNDS] - c0[FORD_SOUNDS]) + " water sounds, " + (int) (dripsAfter - dripsOut) + " drops in the 3 s after; at z "
				+ (s == null ? "-" : f(s[TZ] - z0)));
		check.accept(minY <= Y - 0.9 && maxShare >= 0.999 && s != null && s[TZ] > ford1 + 8 && Math.abs(s[TY] - Y) < 0.01,
				"caravanes 1.46: a ford of one block of water is crossed (down " + f(Y - minY) + ", share " + f(maxShare) + ")");
		check.accept(full > 0 && fordMin <= fordCap && fordMin > 0.05, "caravanes 1.46: slower in the ford (" + f(fordMin) + " b/t, cap " + f(fordCap) + ")");
		check.accept(c1[SPLASHES] > c0[SPLASHES] + 20 && c1[WAKES] > c0[WAKES] && c1[FORD_SOUNDS] > c0[FORD_SOUNDS] + 1,
				"caravanes 1.46: splashes at the wheels and the hooves, a wake, the water's sounds (" + (int) (c1[SPLASHES] - c0[SPLASHES]) + ", "
						+ (int) (c1[WAKES] - c0[WAKES]) + ", " + (int) (c1[FORD_SOUNDS] - c0[FORD_SOUNDS]) + ")");
		check.accept(outTicks >= 60 && dripsAfter > dripsOut, "caravanes 1.46: the wheels drip after the ford (" + (int) (dripsAfter - dripsOut) + " drops)");
		// the ruts: laid on the sand and the snow, drawn, seen from above the snow
		tap(context, o -> o.backKey, 3, 3);
		context.waitTicks(30);
		server.runCommand("ride @p dismount");
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = true;
			c.options.setPerspective(Perspective.FIRST_PERSON);
		});
		JungleGameTest.look(server, bx + 4.5, Y + 6.5, snow1 + 7.5, bx + 0.5, Y, snow0 + 6.5);
		context.waitTicks(15);
		shot.accept("caravanes_23_ornieres");
		double[] c2 = client(context);
		log.accept("caravanes 1.46: ruts: " + (int) (c2[LAID] - c0[LAID]) + " wheel tracks and " + (int) (c2[PRINTS] - c0[PRINTS]) + " hoof prints laid, "
				+ (int) c2[DRAWN] + " marks drawn in the last frame (setting wheelTracks " + cs.wheelTracks + ", " + f(cs.wheelTrackSeconds) + " s)");
		check.accept(c2[LAID] - c0[LAID] >= 12 && c2[PRINTS] - c0[PRINTS] >= 4 && c2[DRAWN] > 0, "caravanes 1.46: ruts and hoof prints on the sand and the snow ("
				+ (int) (c2[LAID] - c0[LAID]) + " tracks, " + (int) (c2[PRINTS] - c0[PRINTS]) + " prints, " + (int) c2[DRAWN] + " drawn)");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		dismiss(server);
		context.waitTicks(5);
	}

	// ------------------------------------------------------------------ arrows

	/** An arrow from {@code from} along {@code dir} at two blocks a tick (no owner unless given); its id. */
	private static int shoot(ServerWorld w, ServerPlayerEntity owner, double[] from, double[] dir, boolean pickup) {
		ArrowEntity a = owner != null ? new ArrowEntity(w, owner, new ItemStack(Items.ARROW), null)
				: new ArrowEntity(w, from[0], from[1], from[2], new ItemStack(Items.ARROW), null);
		a.setPosition(from[0], from[1], from[2]);
		a.pickupType = pickup ? PersistentProjectileEntity.PickupPermission.ALLOWED : PersistentProjectileEntity.PickupPermission.DISALLOWED;
		a.setVelocity(dir[0], dir[1], dir[2], 2.0f, 0f);
		w.spawnEntity(a);
		return a.getId();
	}

	/** The spots planted in the player's caravan as the server syncs them. */
	private static List<CaravanArrows.Spot> spots(MinecraftServer srv) {
		CaravanEntity c = active(srv);
		return c == null ? List.of() : CaravanArrows.decode(c.stuckArrows());
	}

	private static int arrowsInInventory(ServerPlayerEntity p) {
		int n = 0;
		for (int i = 0; i < p.getInventory().size(); i++) {
			ItemStack s = p.getInventory().getStack(i);
			n += s.isOf(Items.ARROW) ? s.getCount() : 0;
		}
		return n;
	}

	private static void arrows(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, double cx, double cz) {
		JungleGameTest.tp(server, cx + 6, Y, cz, 90, 0);
		context.waitTicks(5);
		boolean ok = summon(server, cx, cz);
		context.waitTicks(10);
		// the flank: the body's outermost box at its middle, aimed at a height the boxes have there
		double[] geo = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			CaravanSpec spec = c.spec();
			double[] bb = spec.bodyBounds();
			double midZ = (bb[2] + bb[5]) / 2, flank = bb[3], y1 = bb[1], y2 = bb[4];
			for (double[] b : spec.boxes()) {
				if (b[2] <= midZ && midZ <= b[5] && b[3] >= flank - 0.01) {
					y1 = b[1];
					y2 = b[4];
				}
			}
			double ly = Math.max(y1 + 0.3, Math.min(y2 - 0.3, 1.5));
			double dz = Math.min(1.6, (bb[5] - bb[2]) / 2 - 0.5);
			double[] hl = c.horseLocal(1f);
			return new double[] {flank, ly, midZ, dz, hl[0], hl[1], hl[2], c.getId()};
		});
		check.accept(ok && geo != null, "caravanes 1.46: a caravan for the arrows, the player on its bench");
		if (geo == null) {
			return;
		}
		final double flank = geo[0], ly = geo[1], midZ = geo[2], dz = geo[3];
		final int id = (int) geo[7];
		long[] a0 = arrowCounts(server);

		// the driver's own arrow passes through his caravan
		Object[] own = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ShipPose p = c.pose();
			ServerWorld w = srv.getOverworld();
			double[] from = p.toWorld(flank + 4, ly, midZ), dir = p.dirToWorld(-1, -0.02, 0);
			return new Object[] {shoot(w, player(srv), from, dir, false)};
		});
		context.waitTicks(5);
		Object[] ownAfter = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			Entity e = srv.getOverworld().getEntityById((Integer) own[0]);
			double lx = e == null ? 99 : c.pose().toLocal(e.getX(), e.getY(), e.getZ())[0];
			return new Object[] {e != null && !e.isRemoved(), lx};
		});
		long[] a1 = arrowCounts(server);
		check.accept(a1[3] > a0[3] && a1[0] == a0[0] && Boolean.TRUE.equals(ownAfter[0]) && (Double) ownAfter[1] < flank - 2,
				"caravanes 1.46: the driver's own arrow passes through his caravan (" + (a1[3] - a0[3]) + " passes, " + (a1[0] - a0[0]) + " planted, local x "
						+ f((Double) ownAfter[1]) + ")");
		server.runCommand("kill @e[type=minecraft:arrow]");

		// on foot, behind the flank's rear corner (out of the arrows' way, far from the horse): three arrows at the flank, a
		// snowball, an arrow at the horse
		server.runCommand("ride @p dismount");
		context.waitTicks(5);
		double[] eye = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ShipPose p = c.pose();
			double[] e = p.toWorld(flank + 3.4, ly + 0.5, midZ - dz - 2.6), t = p.toWorld(flank, ly, midZ);
			return new double[] {e[0], e[1], e[2], t[0], t[1], t[2]};
		});
		JungleGameTest.look(server, eye[0], eye[1], eye[2], eye[3], eye[4], eye[5]);
		context.waitTicks(10);
		int[] ids = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ShipPose p = c.pose();
			ServerWorld w = srv.getOverworld();
			int[] out = new int[5];
			// {local z off the middle, height, sideways drift}: the front one drifts back towards the middle
			double[][] at = {{-dz, ly - 0.2, 0.05}, {0, ly + 0.25, -0.04}, {dz, ly, -0.05}};
			for (int i = 0; i < 3; i++) {
				double[] from = p.toWorld(flank + 4, at[i][1] + 0.25, midZ + at[i][0]), dir = p.dirToWorld(-1, -0.06, at[i][2]);
				out[i] = shoot(w, null, from, dir, true);
			}
			Entity snow = EntityType.SNOWBALL.create(w, SpawnReason.COMMAND);
			if (snow != null) {
				double[] from = p.toWorld(flank + 4, ly + 0.5, midZ + dz * 0.5), v = p.dirToWorld(-1.5, 0, 0);
				snow.refreshPositionAndAngles(from[0], from[1], from[2], 0, 0);
				snow.setVelocity(v[0], v[1], v[2]);
				w.spawnEntity(snow);
				out[3] = snow.getId();
			}
			double hx = geo[4], hy = geo[5], hz = geo[6];
			double[] from = p.toWorld(hx + 4, hy + 1.15, hz), dir = p.dirToWorld(-1, -0.02, 0);
			out[4] = shoot(w, null, from, dir, false);
			return out;
		});
		context.waitTicks(10);
		Object[] hit = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			CaravanEntity c = active(srv);
			int gone = 0;
			for (int i = 0; i < 4; i++) {
				Entity e = w.getEntityById(ids[i]);
				gone += e == null || e.isRemoved() ? 1 : 0;
			}
			Entity h = w.getEntityById(ids[4]);
			double hx = h == null ? 99 : c.pose().toLocal(h.getX(), h.getY(), h.getZ())[0] - geo[4];
			return new Object[] {gone, h != null && !h.isRemoved(), hx, spots(srv).size(), c.isAlive()};
		});
		long[] a2 = arrowCounts(server);
		int seen = context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			return e instanceof CaravanEntity ce ? ce.ground().stuck(ce.stuckArrows()).size() : -1;
		});
		log.accept("caravanes 1.46: arrows: " + (a2[0] - a1[0]) + " planted, " + (a2[1] - a1[1]) + " fallen at its foot, " + (a2[2] - a1[2]) + " broken; "
				+ hit[0] + " of the 4 gone; the horse's arrow at local x " + f((Double) hit[2]) + " from the horse; " + hit[3] + " synced, " + seen
				+ " seen by the client");
		check.accept(a2[0] - a1[0] == 3 && Integer.valueOf(3).equals(hit[3]) && seen == 3, "caravanes 1.46: arrows shot at the flank stick in the body, synced ("
				+ (a2[0] - a1[0]) + " planted, client " + seen + ")");
		check.accept(a2[2] - a1[2] == 1 && Integer.valueOf(4).equals(hit[0]), "caravanes 1.46: a snowball breaks on it (" + (a2[2] - a1[2]) + ", " + hit[0]
				+ " of 4 gone)");
		check.accept(a2[1] - a1[1] >= 1 && Boolean.TRUE.equals(hit[1]) && (Double) hit[2] > -0.3 && (Double) hit[2] < 3,
				"caravanes 1.46: an arrow at the horse falls at its foot, on its side (" + (a2[1] - a1[1]) + ", local x " + f((Double) hit[2]) + ")");
		check.accept(Boolean.TRUE.equals(hit[4]), "caravanes 1.46: never any damage to the caravan");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		context.waitTicks(3);
		shot.accept("caravanes_22_fleches");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);

		// they roll with it
		double[] before = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			List<CaravanArrows.Spot> sp = spots(srv);
			if (sp.isEmpty()) {
				return null;
			}
			double[] w = sp.get(0).world(c.pose());
			c.testRoll(0.06, 40);
			return new double[] {w[0], w[1], w[2], c.getX(), c.getZ()};
		});
		context.waitTicks(50);
		double[] after = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			List<CaravanArrows.Spot> sp = spots(srv);
			if (sp.isEmpty()) {
				return null;
			}
			double[] w = sp.get(0).world(c.pose());
			return new double[] {w[0], w[1], w[2], c.getX(), c.getZ(), sp.size()};
		});
		boolean followed = before != null && after != null && after[5] == 3;
		double moved = followed ? Math.hypot(after[3] - before[3], after[4] - before[4]) : 0;
		double arrowMoved = followed ? Math.hypot(after[0] - before[0], after[2] - before[2]) : 0;
		check.accept(followed && moved > 1.5 && Math.abs(arrowMoved - moved) < 0.05, "caravanes 1.46: the planted arrows roll with it (caravan " + f(moved)
				+ " blocks, arrow " + f(arrowMoved) + ")");

		// picked up as usual: the player beside the front one, out of reach of the others
		Object[] pick = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			List<CaravanArrows.Spot> sp = spots(srv);
			if (sp.isEmpty()) {
				return null;
			}
			CaravanArrows.Spot front = sp.get(0);
			for (CaravanArrows.Spot q : sp) {
				front = q.z() > front.z() ? q : front;
			}
			double[] at = c.pose().toWorld(flank + 0.5, 0, front.z() + 0.6);
			return new Object[] {at[0], c.getY(), at[2], arrowsInInventory(player(srv))};
		});
		if (pick != null) {
			JungleGameTest.tp(server, (Double) pick[0], (Double) pick[1], (Double) pick[2], 90, 20);
		}
		context.waitTicks(8);
		Object[] picked = server.computeOnServer(srv -> new Object[] {spots(srv).size(), arrowsInInventory(player(srv))});
		long[] a3 = arrowCounts(server);
		check.accept(pick != null && a3[4] - a2[4] == 1 && Integer.valueOf(2).equals(picked[0]) && (Integer) picked[1] > (Integer) pick[3],
				"caravanes 1.46: a planted arrow is picked up as usual (" + (a3[4] - a2[4]) + " picked, " + picked[0] + " left, arrows in hand "
						+ (pick == null ? "-" : pick[3]) + " -> " + picked[1] + ")");

		// the caravan goes: the arrows left fall where they were
		JungleGameTest.look(server, eye[0], eye[1], eye[2], eye[3], eye[4], eye[5]);
		context.waitTicks(3);
		double[] centre = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? null : new double[] {c.getX(), c.getY(), c.getZ()};
		});
		dismiss(server);
		context.waitTicks(3);
		int dropped = centre == null ? 0 : server.computeOnServer(srv -> srv.getOverworld().getEntitiesByClass(ItemEntity.class,
				new Box(centre[0] - 6, centre[1] - 2, centre[2] - 6, centre[0] + 6, centre[1] + 5, centre[2] + 6), e -> e.getStack().isOf(Items.ARROW)).size());
		check.accept(dropped == 2, "caravanes 1.46: dismissed, the arrows left in it fall where they were (" + dropped + " items)");
		server.runCommand("kill @e[type=minecraft:item]");
		server.runCommand("kill @e[type=minecraft:arrow]");
		context.waitTicks(3);
	}
}
