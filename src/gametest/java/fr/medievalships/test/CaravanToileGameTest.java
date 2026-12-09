package fr.medievalships.test;

import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.function.Function;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.GameOptions;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.option.Perspective;
import net.minecraft.client.render.entity.state.EntityRenderState;
import net.minecraft.client.render.entity.state.LivingEntityRenderState;
import net.minecraft.entity.Entity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.model.CaravanCloth;
import fr.medievalships.client.vehicle.VehicleCamera;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanDriverGaze;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;

/**
 * In-game checks of the roof's borders and of the driver's gaze (1.48.1, team D; part of the scenario {@code caravanes}):
 * the royal caravan driven by the player, its borders read on the pose (CaravanCloth's last pose of this caravan) at a
 * standstill (hanging, swaying a little), at the walk, at the gallop (flared out, the front one trailing back), in a right
 * turn (the outer side, the left, open wider); captures of the left side, the right side and the front at the gallop and in
 * the turn. Then the driver, his camera turned 90 degrees and his aim with it: his head read on his render state, straight
 * ahead along the horse; his aim and the camera unchanged (two captures). Called from {@link CaravanGameTest}.
 */
final class CaravanToileGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;

	private CaravanToileGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	@Nullable
	private static CaravanEntity active(MinecraftServer srv) {
		return CaravanApi.active(player(srv).getUuid());
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.2f", v);
	}

	@Nullable
	private static CaravanEntity clientCaravan(MinecraftClient c, int id) {
		Entity e = c.world == null ? null : c.world.getEntityById(id);
		return e instanceof CaravanEntity ce ? ce : null;
	}

	private static void tap(ClientGameTestContext context, Function<GameOptions, KeyBinding> key, int taps, int gap) {
		for (int i = 0; i < taps; i++) {
			context.getInput().holdKey(key);
			context.waitTicks(2);
			context.getInput().releaseKey(key);
			context.waitTicks(gap);
		}
	}

	/** The borders read on the pose over {@code ticks}: {left open, right open, front rx, left rz, right rz} averaged; the posed count. */
	private static double[] sample(ClientGameTestContext context, int ticks) {
		double[] sum = new double[6];
		long p0 = context.computeOnClient((MinecraftClient c) -> CaravanCloth.posed);
		for (int i = 0; i < ticks; i++) {
			context.waitTick();
			double[] s = context.computeOnClient((MinecraftClient c) -> new double[] {CaravanCloth.lastLeftOpen, CaravanCloth.lastRightOpen,
					CaravanCloth.lastFrontRx, CaravanCloth.lastLeftRz, CaravanCloth.lastRightRz});
			for (int k = 0; k < 5; k++) {
				sum[k] += s[k] / ticks;
			}
		}
		sum[5] = context.computeOnClient((MinecraftClient c) -> CaravanCloth.posed) - p0;
		return sum;
	}

	/**
	 * Turns the driving camera round the caravan by the free look to {@code target} degrees (0 behind, 90 its left side,
	 * -90 its right side, 180 its front); its yaw reached.
	 */
	private static double orbit(ClientGameTestContext context, double target) {
		double reached = context.computeOnClient((MinecraftClient c) -> {
			for (int i = 0; i < 400; i++) {
				double err = ShipPose.wrapDegrees(target - VehicleCamera.snapshot().orbitYaw());
				if (Math.abs(err) < 2) {
					break;
				}
				double px = Math.max(-60, Math.min(60, err / 0.15));
				if (Math.abs(px) < 8) {
					px = Math.signum(err) * 8;
				}
				VehicleCamera.look(c.player, px, 0);
			}
			return VehicleCamera.snapshot().orbitYaw();
		});
		context.waitTicks(3);
		return reached;
	}

	/** Where the camera is from the caravan (degrees: 0 ahead, 90 to its left, -90 to its right, 180 behind). */
	private static double cameraSide(ClientGameTestContext context, int id) {
		return context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			if (e == null) {
				return 999.0;
			}
			Vec3d cp = c.gameRenderer.getCamera().getCameraPos();
			double yaw = Math.toRadians(e.getYaw());
			double fx = -Math.sin(yaw), fz = Math.cos(yaw), lx = Math.cos(yaw), lz = Math.sin(yaw);
			double dx = cp.x - e.getX(), dz = cp.z - e.getZ();
			return Math.toDegrees(Math.atan2(dx * lx + dz * lz, dx * fx + dz * fz));
		});
	}

	private static void sideShot(ClientGameTestContext context, Consumer<String> shot, Consumer<String> log, int id, double target, String name) {
		double o = orbit(context, target);
		double side = cameraSide(context, id);
		log.accept("caravanes 1.48.1: capture " + name + ": orbit " + f(o) + " deg, camera at " + f(side) + " deg from the caravan's front");
		shot.accept(name);
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final double lane = x0 + 42.5, startZ = z0 - 40.5;
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("weather clear");
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			return null;
		});
		context.waitTicks(5);
		boolean boarded = server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(lane, Y, startZ), 0f);
			return c != null && CaravanApi.board(c, player(srv), CaravanSpec.DRIVER);
		});
		check.accept(boarded, "caravanes 1.48.1: the royal caravan summoned, the player on its bench");
		int id = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? -1 : c.getId();
		});
		context.runOnClient((MinecraftClient c) -> {
			c.options.setPerspective(Perspective.THIRD_PERSON_BACK);
			c.options.hudHidden = true;
			CaravanCloth.watchSeed = (id % 97) * 1.37; // this caravan's own pose (CaravanRenderer: r.seed)
		});
		context.waitTicks(40);

		// ---- at a standstill: hanging, a light sway, each side outwards only
		double[] rest = sample(context, 40);
		log.accept("caravanes 1.48.1: standstill: left open " + f(rest[0]) + ", right " + f(rest[1]) + ", front rx " + f(rest[2]) + " (posed "
				+ (long) rest[5] + ")");
		check.accept(rest[5] > 10, "caravanes 1.48.1: the roof's borders posed frame by frame (" + (long) rest[5] + ")");
		check.accept(rest[0] >= 0 && rest[0] < 3 && rest[1] >= 0 && rest[1] < 3,
				"caravanes 1.48.1: at a standstill the borders hang, swaying a little (left " + f(rest[0]) + ", right " + f(rest[1]) + " deg)");
		check.accept(rest[3] <= 0 && rest[4] >= 0, "caravanes 1.48.1: each side turns outwards only, in mirror (left rz " + f(rest[3]) + ", right rz "
				+ f(rest[4]) + ")");

		// ---- at the walk
		tap(context, o -> o.forwardKey, 1, 3);
		context.waitTicks(50);
		double[] walk = sample(context, 20);
		log.accept("caravanes 1.48.1: walk: left open " + f(walk[0]) + ", right " + f(walk[1]) + ", front rx " + f(walk[2]));
		check.accept(walk[0] > rest[0] + 1 && walk[1] > rest[1] + 1, "caravanes 1.48.1: at the walk they open out a little (left " + f(walk[0])
				+ ", right " + f(walk[1]) + " deg)");
		sideShot(context, shot, log, id, 90, "caravanes_1481_pas_gauche");

		// ---- at the gallop: wide out, the front one trailing back; left side, right side, front
		tap(context, o -> o.forwardKey, 2, 3);
		context.waitTicks(70);
		double[] gallop = sample(context, 20);
		log.accept("caravanes 1.48.1: gallop: left open " + f(gallop[0]) + ", right " + f(gallop[1]) + ", front rx " + f(gallop[2]) + ", left rz "
				+ f(gallop[3]) + ", right rz " + f(gallop[4]));
		check.accept(gallop[0] > walk[0] + 4 && gallop[1] > walk[1] + 4 && gallop[0] > 10 && gallop[1] > 10,
				"caravanes 1.48.1: at the gallop they flare out wider (left " + f(gallop[0]) + ", right " + f(gallop[1]) + " deg)");
		check.accept(gallop[3] < -1 && gallop[4] > 1, "caravanes 1.48.1: the left one out to the left, the right one out to the right (rz " + f(gallop[3])
				+ ", " + f(gallop[4]) + ")");
		check.accept(Math.abs(gallop[0] - gallop[1]) < 6, "caravanes 1.48.1: both sides alike going straight (" + f(gallop[0]) + ", " + f(gallop[1]) + ")");
		check.accept(gallop[2] < -3, "caravanes 1.48.1: the front border swept back (rx " + f(gallop[2]) + ")");
		sideShot(context, shot, log, id, 90, "caravanes_1481_galop_gauche");
		sideShot(context, shot, log, id, -90, "caravanes_1481_galop_droite");
		sideShot(context, shot, log, id, 180, "caravanes_1481_galop_avant");

		// ---- a right turn: the outer side (the left) opens wider
		context.getInput().holdKey(o -> o.rightKey);
		context.waitTicks(8);
		double[] turn = sample(context, 14);
		sideShot(context, shot, log, id, 180, "caravanes_1481_virage");
		context.getInput().releaseKey(o -> o.rightKey);
		log.accept("caravanes 1.48.1: right turn: left open " + f(turn[0]) + ", right " + f(turn[1]));
		check.accept(turn[0] > turn[1] + 3, "caravanes 1.48.1: in a right turn the outer side opens wider (left " + f(turn[0]) + ", right " + f(turn[1])
				+ " deg)");
		tap(context, o -> o.backKey, 3, 3);
		context.waitTicks(60);

		// ---- the driver: his camera turned 90 degrees, his aim with it; his head straight ahead along the horse
		context.runOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			if (e != null && c.player != null) {
				float aim = e.getYaw() + 90f;
				c.player.setYaw(aim);
				c.player.setHeadYaw(aim);
			}
		});
		double cam = orbit(context, 90);
		context.waitTicks(4);
		double[] gaze = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			if (e == null || c.player == null) {
				return new double[] {999, 999, 999, 999, 0};
			}
			EntityRenderState rs = c.getEntityRenderDispatcher().getAndUpdateRenderState(c.player, 1f);
			double yaw = 999, pitch = 999;
			if (rs instanceof LivingEntityRenderState l) {
				yaw = l.relativeHeadYaw;
				pitch = l.pitch;
			}
			return new double[] {yaw, pitch, ShipPose.wrapDegrees(c.player.getYaw() - e.getYaw()), VehicleCamera.snapshot().orbitYaw(),
					e.articulation(1f)};
		});
		log.accept("caravanes 1.48.1: driver: camera orbit " + f(cam) + " -> " + f(gaze[3]) + " deg, aim " + f(gaze[2]) + " deg from the caravan; head on the"
				+ " render state: yaw " + f(gaze[0]) + ", pitch " + f(gaze[1]) + " (articulation " + f(gaze[4]) + ")");
		check.accept(Math.abs(gaze[0]) <= CaravanDriverGaze.MAX_YAW + 0.5 && Math.abs(gaze[1] - CaravanDriverGaze.PITCH) < 0.5,
				"caravanes 1.48.1: the camera turned 90 deg, the driver's head on the render state looks straight ahead (yaw " + f(gaze[0]) + ", pitch "
						+ f(gaze[1]) + ")");
		check.accept(Math.abs(gaze[2] - 90) < 3, "caravanes 1.48.1: ... his aim (the clicks) unchanged, still turned (" + f(gaze[2]) + " deg)");
		check.accept(Math.abs(gaze[3] - cam) < 2, "caravanes 1.48.1: ... the camera unchanged (" + f(cam) + " -> " + f(gaze[3]) + " deg)");
		// the captures a little lower (his head under the roof's edge), then the camera's height back
		context.runOnClient((MinecraftClient c) -> VehicleCamera.look(c.player, 0, -100));
		context.waitTicks(3);
		log.accept("caravanes 1.48.1: camera lowered for the driver's captures: orbit pitch " + f(context.computeOnClient((MinecraftClient c) -> VehicleCamera
				.snapshot().orbitPitch())));
		shot.accept("caravanes_1481_cocher_cote");
		sideShot(context, shot, log, id, 135, "caravanes_1481_cocher_trois_quarts");
		sideShot(context, shot, log, id, 180, "caravanes_1481_cocher_face");
		context.runOnClient((MinecraftClient c) -> VehicleCamera.look(c.player, 0, 100));

		// ---- clean up
		context.runOnClient((MinecraftClient c) -> {
			CaravanCloth.watchSeed = Double.NaN;
			c.options.hudHidden = false;
		});
		orbit(context, 0);
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			return null;
		});
		server.runCommand("ride @p dismount");
		context.waitTicks(5);
		log.accept("caravanes 1.48.1: roof borders and driver's gaze done");
	}
}
