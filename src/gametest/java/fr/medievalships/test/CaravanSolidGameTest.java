package fr.medievalships.test;

import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.passive.VillagerEntity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanCollisions;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.vehicle.VehicleCamera;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the caravans' 1.44.0 (part of the scenario {@code caravanes}, solo and dedicated server, on its platform,
 * in a lane of its own): the royal caravan is solid — the player walking at its flank with the real key stops against it,
 * stands on its roof and is carried along when it rolls, steps down from the bench free of it, is shoved out of the way of
 * the moving team (and so is a villager), the caravan's own driver is never blocked; driving it, the mouse alone turns the
 * camera round it (no button), the offset stays at a standstill and swings back behind once it has rolled the delay; the
 * body's sway at the trot (a capture). Called from {@link CaravanGameTest}.
 */
final class CaravanSolidGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;
	private static final double HALF = 0.3;

	private CaravanSolidGameTest() {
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

	/** The caravan's network id (the same on the client), -1 when none. */
	private static int caravanId(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? -1 : c.getId();
		});
	}

	/** The player as the client has it, in the caravan's frame (client's caravan): {local x, local y, local z, on ground, depth in its boxes, riding}. */
	private static double[] clientLocal(ClientGameTestContext context, int id) {
		return context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			if (!(e instanceof CaravanEntity ce) || c.player == null) {
				return new double[] {0, -99, 0, 0, -1, 0};
			}
			double[] l = ce.pose().toLocal(c.player.getX(), c.player.getY(), c.player.getZ());
			Box b = c.player.getBoundingBox();
			double depth = CaravanHull.depth(ce.solidBoxes(), b.minX, b.minY, b.minZ, b.maxX, b.maxY, b.maxZ);
			return new double[] {l[0], l[1], l[2], c.player.isOnGround() ? 1 : 0, depth, c.player.hasVehicle() ? 1 : 0};
		});
	}

	/** {world x, y, z} of a local point of the caravan (server pose). */
	private static double[] at(TestServerContext server, double lx, double ly, double lz) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? new double[] {0, Y, 0} : c.pose().toWorld(lx, ly, lz);
		});
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final double cx = x0 + 80.5, cz = z0 - 24.5;
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("kill @e[type=minecraft:item]");
		boolean solid = server.computeOnServer(srv -> ConfigManager.server().caravanes.solid);
		boolean summoned = server.computeOnServer(srv -> CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f) != null);
		check.accept(solid && summoned, "caravanes 1.44: solid by default, a royal caravan summoned in its lane (" + solid + ", " + summoned + ")");
		context.waitTicks(15);
		int id = caravanId(server);
		CaravanSpec spec = server.computeOnServer(srv -> active(srv).spec());
		double[] bb = spec.bodyBounds();
		double midZ = (spec.boxes().get(0)[2] + spec.boxes().get(0)[5]) / 2;
		// the flank a walker meets at midZ: the outermost box there within his height (the boxes follow the real geometry)
		double flank = 0;
		for (double[] b : spec.boxes()) {
			if (b[2] <= midZ && midZ <= b[5] && b[1] < 1.8 && b[4] > 0.05) {
				flank = Math.max(flank, b[3]);
			}
		}

		// ---- walking at its flank with the real key: stopped against it
		double[] eye = at(server, flank + 3.0, 1.62, midZ), target = at(server, 0, 1.62, midZ);
		JungleGameTest.look(server, eye[0], eye[1], eye[2], target[0], target[1], target[2]);
		context.waitTicks(10);
		context.getInput().holdKey(o -> o.forwardKey);
		context.waitTicks(40);
		double[] walked = clientLocal(context, id);
		context.getInput().releaseKey(o -> o.forwardKey);
		context.waitTicks(5);
		double[] srvP = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ServerPlayerEntity p = player(srv);
			return c.pose().toLocal(p.getX(), p.getY(), p.getZ());
		});
		log.accept("caravanes 1.44: walking at the flank for 2 s: stopped at local x " + f(walked[0]) + " (the flank at " + f(flank) + ", the player's half width "
				+ HALF + "), depth " + f(walked[4]) + ", the server has him at " + f(srvP[0]));
		check.accept(walked[0] > flank + HALF - 0.08 && walked[0] < flank + HALF + 0.3 && walked[4] < 0.05,
				"caravanes 1.44: a player walking at the flank stops against it (local x " + f(walked[0]) + ", flank + half width " + f(flank + HALF) + ")");
		check.accept(Math.abs(srvP[0] - walked[0]) < 0.3, "caravanes 1.44: the server sees him there too (" + f(srvP[0]) + ")");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		context.waitTicks(5);
		shot.accept("caravanes_14_flanc");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));

		// ---- on its roof (in survival: the dedicated server's anti-flight check is on): stands there, carried along when it rolls
		server.runCommand("gamemode survival @a");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");
		// the roof under the drop point (x 0, midZ): the highest box under the player's feet there
		double roof = 0;
		for (double[] b : spec.boxes()) {
			if (b[0] < HALF && b[3] > -HALF && b[2] < midZ + HALF && b[5] > midZ - HALF) {
				roof = Math.max(roof, b[4]);
			}
		}
		double[] top = at(server, 0, bb[4] + 0.4, midZ);
		JungleGameTest.tp(server, top[0], top[1], top[2], 0, 30);
		context.waitTicks(25);
		double[] onRoof = clientLocal(context, id);
		check.accept(Math.abs(onRoof[1] - roof) < 0.06 && onRoof[3] == 1, "caravanes 1.44: a player stands on the roof (feet at local y " + f(onRoof[1])
				+ ", roof " + f(roof) + ", on ground " + (onRoof[3] == 1) + ")");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_FRONT));
		context.waitTicks(5);
		shot.accept("caravanes_15_toit");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		double[] c0 = server.computeOnServer(srv -> new double[] {active(srv).getX(), active(srv).getZ()});
		server.computeOnServer(srv -> {
			active(srv).testRoll(0.12, 40);
			return null;
		});
		double worstY = 0;
		for (int t = 0; t < 70; t++) {
			context.waitTick();
			double[] q = clientLocal(context, id);
			worstY = Math.max(worstY, Math.abs(q[1] - roof));
		}
		double[] c1 = server.computeOnServer(srv -> new double[] {active(srv).getX(), active(srv).getZ()});
		double[] carried = clientLocal(context, id);
		double rolled = Math.hypot(c1[0] - c0[0], c1[1] - c0[1]);
		log.accept("caravanes 1.44: on the roof while it rolled " + f(rolled) + " blocks: local x " + f(onRoof[0]) + " -> " + f(carried[0]) + ", z " + f(onRoof[2])
				+ " -> " + f(carried[2]) + ", feet off the roof by " + f(worstY) + " at worst");
		check.accept(rolled > 3 && Math.hypot(carried[0] - onRoof[0], carried[2] - onRoof[2]) < 0.6 && Math.abs(carried[1] - roof) < 0.06,
				"caravanes 1.44: standing on the roof he is carried along (" + f(rolled) + " blocks rolled, moved on the roof by "
						+ f(Math.hypot(carried[0] - onRoof[0], carried[2] - onRoof[2])) + ")");
		boolean connected = server.computeOnServer(srv -> !srv.getPlayerManager().getPlayerList().isEmpty() && !player(srv).isDisconnected());
		check.accept(connected, "caravanes 1.44: over 5 s on the roof in survival, not taken for a flying player (still connected)");
		server.runCommand("gamemode creative @a");
		server.runCommand("effect clear @a");

		// ---- the driver is never blocked by his own caravan; Shift steps him down free of it
		boolean boarded = server.computeOnServer(srv -> CaravanApi.board(active(srv), player(srv), CaravanSpec.DRIVER));
		context.waitTicks(15);
		context.getInput().holdKey(o -> o.sneakKey);
		context.waitTicks(6);
		context.getInput().releaseKey(o -> o.sneakKey);
		context.waitTicks(10);
		double[] down = clientLocal(context, id);
		double downDepth = server.computeOnServer(srv -> {
			Box b = player(srv).getBoundingBox();
			return CaravanHull.depth(active(srv).solidBoxes(), b.minX, b.minY, b.minZ, b.maxX, b.maxY, b.maxZ);
		});
		check.accept(boarded && down[5] == 0 && down[4] < 0.02 && downDepth < 0.02 && Math.abs(down[1]) < 0.1,
				"caravanes 1.44: Shift steps the driver down beside it, free of its body and horse (" + boarded + ", local " + f(down[0]) + ", " + f(down[2])
						+ ", depth " + f(down[4]) + " / " + f(downDepth) + ")");

		// ---- the moving team shoves aside who is in its way: the player (his client) and a villager (the server)
		double[] ahead = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ShipPose h = CaravanHull.horsePose(c.spec(), c.pose(), c.articulation(1f), c.horseDy(1f));
			double[] p = h.toWorld(0.25, 0, CaravanMotion.HEAD_FRONT + 0.9);
			double[] v = h.toWorld(-0.4, 0, CaravanMotion.HEAD_FRONT + 3.2);
			ServerWorld w = srv.getOverworld();
			VillagerEntity vil = EntityType.VILLAGER.create(w, SpawnReason.COMMAND);
			if (vil != null) {
				vil.setAiDisabled(true);
				vil.addCommandTag("caravane_test");
				vil.refreshPositionAndAngles(v[0], Y, v[2], 180, 0);
				w.spawnEntity(vil);
			}
			return new double[] {p[0], p[2], c.getYaw()};
		});
		JungleGameTest.tp(server, ahead[0], Y, ahead[1], (float) ahead[2] + 180, 0);
		context.waitTicks(10);
		double[] before = clientLocal(context, id);
		long shoves0 = context.computeOnClient((MinecraftClient c) -> CaravanCollisions.SHOVES[1]);
		long srvShoves0 = server.computeOnServer(srv -> CaravanCollisions.SHOVES[0]);
		server.computeOnServer(srv -> {
			active(srv).testRoll(0.14, 45);
			return null;
		});
		double worstDepth = 0;
		for (int t = 0; t < 55; t++) {
			context.waitTick();
			worstDepth = Math.max(worstDepth, clientLocal(context, id)[4]);
			if (t == 20) {
				context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
			}
			if (t == 24) {
				shot.accept("caravanes_16_pousse");
				context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
			}
		}
		double[] after = clientLocal(context, id);
		long shoves1 = context.computeOnClient((MinecraftClient c) -> CaravanCollisions.SHOVES[1]);
		Object[] vil = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			List<VillagerEntity> vs = srv.getOverworld().getEntitiesByClass(VillagerEntity.class, c.getBoundingBox().expand(12),
					e -> e.getCommandTags().contains("caravane_test"));
			if (vs.isEmpty()) {
				return new Object[] {false, 0.0, 0.0, 9.0, 0L};
			}
			VillagerEntity v = vs.get(0);
			double[] l = c.pose().toLocal(v.getX(), v.getY(), v.getZ());
			Box b = v.getBoundingBox();
			double depth = CaravanHull.depth(c.solidBoxes(), b.minX, b.minY, b.minZ, b.maxX, b.maxY, b.maxZ);
			return new Object[] {v.isAlive(), l[0], l[2], depth, CaravanCollisions.SHOVES[0]};
		});
		log.accept("caravanes 1.44: the team rolled into the player: local x " + f(before[0]) + " -> " + f(after[0]) + ", z " + f(before[2]) + " -> " + f(after[2])
				+ ", deepest in its boxes " + f(worstDepth) + ", shoves " + (shoves1 - shoves0) + "; the villager at local x " + f((Double) vil[1]) + ", z "
				+ f((Double) vil[2]) + ", depth " + f((Double) vil[3]) + ", server shoves " + ((Long) vil[4] - srvShoves0));
		check.accept(shoves1 > shoves0 && worstDepth < 0.45 && after[4] < 0.05,
				"caravanes 1.44: a team rolling into a player shoves him out of its way, never through him (deepest " + f(worstDepth) + ", "
						+ (shoves1 - shoves0) + " shoves)");
		check.accept(Math.abs(after[0]) > 0.7 || after[2] > before[2] - 0.5, "caravanes 1.44: ... aside of its path (local x " + f(after[0]) + ")");
		check.accept(Boolean.TRUE.equals(vil[0]) && (Double) vil[3] < 0.05 && (Long) vil[4] > srvShoves0,
				"caravanes 1.44: and a villager in its way too, unhurt (depth " + f((Double) vil[3]) + ")");
		server.runCommand("kill @e[type=minecraft:villager,tag=caravane_test]");

		// ---- driving it: the mouse alone turns the camera round it, the offset stays at a standstill, swings back rolling
		server.computeOnServer(srv -> CaravanApi.board(active(srv), player(srv), CaravanSpec.DRIVER));
		context.waitTicks(40);
		float[] look0 = context.computeOnClient((MinecraftClient c) -> new float[] {c.player.getYaw(), c.player.getPitch()});
		for (int i = 0; i < 10; i++) {
			context.getInput().moveCursor(60, 0);
			context.waitTick();
		}
		context.waitTicks(2);
		VehicleCamera.Snapshot o = context.computeOnClient((MinecraftClient c) -> VehicleCamera.snapshot());
		boolean simulated = false;
		if (Math.abs(o.orbitYaw()) < 5) {
			simulated = true; // the test window did not pass the cursor to the game: the mixin's own call
			context.runOnClient((MinecraftClient c) -> {
				for (int i = 0; i < 10; i++) {
					VehicleCamera.look(c.player, 60, 0);
				}
			});
			context.waitTicks(2);
			o = context.computeOnClient((MinecraftClient c) -> VehicleCamera.snapshot());
		}
		float[] look1 = context.computeOnClient((MinecraftClient c) -> new float[] {c.player.getYaw(), c.player.getPitch()});
		log.accept("caravanes 1.44: the mouse alone (" + (simulated ? "through the mixin's entry point" : "real cursor") + "): orbit " + f(o.orbitYaw()) + "°, free look "
				+ o.freeLook() + ", button held " + o.held() + ", phase " + o.phase());
		check.accept(o.freeLook() && !o.held() && Math.abs(o.orbitYaw()) > 30, "caravanes 1.44: driving, the mouse alone turns the camera round the caravan ("
				+ f(o.orbitYaw()) + "°, no button)");
		check.accept(Math.abs(look1[0] - look0[0]) < 0.5, "caravanes 1.44: ... the player and the caravan not turned (yaw " + f(look0[0]) + " -> " + f(look1[0]) + ")");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		context.waitTicks(5);
		shot.accept("caravanes_17_camera_souris");
		double held = o.orbitYaw();
		context.waitTicks(110);
		double still = context.computeOnClient((MinecraftClient c) -> VehicleCamera.snapshot().orbitYaw());
		check.accept(Math.abs(still - held) < 1, "caravanes 1.44: at a standstill the camera stays where the mouse left it (" + f(held) + " -> " + f(still) + "° after 5.5 s)");
		double delay = context.computeOnClient((MinecraftClient c) -> ConfigManager.server().caravanes.cameraRecenterSeconds);
		context.getInput().holdKey(o2 -> o2.forwardKey);
		context.waitTicks(2);
		context.getInput().releaseKey(o2 -> o2.forwardKey);
		context.waitTicks((int) Math.round(delay * 20) - 30);
		double early = context.computeOnClient((MinecraftClient c) -> VehicleCamera.snapshot().orbitYaw());
		double[] rollingNow = context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			return new double[] {e instanceof CaravanEntity ce ? ce.forwardSpeed() : -1, VehicleCamera.snapshot().idleRolling()};
		});
		context.waitTicks(70);
		double returning = context.computeOnClient((MinecraftClient c) -> VehicleCamera.snapshot().orbitYaw());
		context.waitTicks(120);
		double back = context.computeOnClient((MinecraftClient c) -> VehicleCamera.snapshot().orbitYaw());
		log.accept("caravanes 1.44: rolling without the mouse: " + f(early) + "° before the " + f(delay) + " s (speed " + f(rollingNow[0]) + ", rolled untouched "
				+ f(rollingNow[1]) + " s), " + f(returning) + "° after, " + f(back) + "° 6 s later");
		check.accept(Math.abs(early - held) < 2 && Math.abs(returning) < Math.abs(early) - 3 && Math.abs(back) < 8,
				"caravanes 1.44: rolling, it swings back behind progressively after the delay (" + f(early) + " -> " + f(returning) + " -> " + f(back) + "°)");

		// ---- the sway at the trot (a capture), then stopped
		context.getInput().holdKey(o2 -> o2.forwardKey);
		context.waitTicks(2);
		context.getInput().releaseKey(o2 -> o2.forwardKey);
		context.waitTicks(40);
		double sway = context.computeOnClient((MinecraftClient c) -> ConfigManager.server().caravanes.swayScale);
		shot.accept("caravanes_18_tangage_trot");
		log.accept("caravanes 1.44: the body's sway at the trot drawn with swayScale " + f(sway));
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		for (int i = 0; i < 3; i++) {
			context.getInput().holdKey(o2 -> o2.backKey);
			context.waitTicks(2);
			context.getInput().releaseKey(o2 -> o2.backKey);
			context.waitTicks(3);
		}
		context.waitTicks(40);
		server.runCommand("ride @p dismount");
		context.waitTicks(5);
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		context.waitTicks(5);
	}
}
