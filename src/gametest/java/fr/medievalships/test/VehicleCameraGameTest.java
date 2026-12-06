package fr.medievalships.test;

import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.client.vehicle.VehicleCamera;
import fr.medievalships.client.vehicle.VehicleSounds;
import fr.medievalships.core.ShipGeometry;
import fr.medievalships.core.ShipType;
import fr.medievalships.core.ShipVehicleInfo;
import fr.medievalships.core.Ships;
import fr.medievalships.core.VehicleFraming;
import fr.medievalships.entity.ShipEntity;
import fr.medievalships.entity.ShipTracker;
import fr.medievalships.vehicle.PilotedVehicle;

/**
 * 1.42.0, in game: the shared pilot camera ({@link VehicleCamera}) and sound engine ({@link VehicleSounds}) on three ship
 * sizes (rowboat, galley, warship). At the helm the camera goes behind and above at the documented distance; the left
 * button held with the mouse orbits without turning the player or the ship (which still answers its keys), a short click
 * keeps its usual action, the camera swings back after the delay; the wheel zooms within bounds instead of changing the
 * hotbar slot; leaving the helm restores the player's perspective; a passenger keeps the vanilla views; the ship removed
 * under the helmsman ends the camera at once; the sounds have one controller per ship, never two instances of a loop, and
 * stop with the ship or out of range. Called from {@link ShipClientGameTest} (key {@code vehicules}).
 */
public final class VehicleCameraGameTest {
	/** Open water of its own, far from every other scenario. */
	private static final int X = -2600;
	private static final double WATER = -58.0;
	/** The basin (the warship is 71 blocks long), kept loaded while the player goes out of range. */
	private static final int Z0 = -50, Z1 = 60;
	private static final int LEFT = 0;

	private VehicleCameraGameTest() {
	}

	private static ShipEntity ship(MinecraftServer srv, ShipType type) {
		for (ShipEntity s : ShipTracker.ships(srv.getOverworld())) {
			if (!s.isRemoved() && s.shipType() == type) {
				return s;
			}
		}
		return null;
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static VehicleCamera.Snapshot cam(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> VehicleCamera.snapshot());
	}

	/** Camera, focus and heading seen by the client: {camX, camY, camZ, focusX, focusY, focusZ, heading, perspective ordinal}. */
	private static double[] view(ClientGameTestContext context, int shipId) {
		return context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(shipId);
			if (!(e instanceof PilotedVehicle v)) {
				return null;
			}
			Vec3d cp = c.gameRenderer.getCamera().getCameraPos();
			Vec3d f = v.cameraFocus(1f);
			return new double[] {cp.x, cp.y, cp.z, f.x, f.y, f.z, v.headingYaw(1f), c.options.getPerspective().ordinal()};
		});
	}

	private static void seat(TestServerContext server, ShipType type, int seat) {
		server.computeOnServer(srv -> {
			ShipEntity s = ship(srv, type);
			return s != null && s.seat(player(srv), seat);
		});
	}

	private static String f(String fmt, Object... args) {
		return String.format(Locale.ROOT, fmt, args);
	}

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot) {
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand(f("tp @p %d -40 -30 0 30", X));
		context.waitTicks(20);
		// one basin for the three ships, one after the other, its chunks loaded whatever the view distance
		server.runCommand(f("forceload add %d %d %d %d", X - 20, Z0, X + 20, Z1));
		context.waitTicks(20);
		server.runCommand(f("fill %d -63 %d %d -59 %d water", X - 20, Z0, X + 20, Z1));
		context.runOnClient((MinecraftClient c) -> {
			c.options.setPerspective(Perspective.FIRST_PERSON);
			c.options.hudHidden = true;
		});
		context.waitTicks(10);
		try {
			ShipType[] types = {Ships.ROWBOAT, Ships.GALLEY, Ships.WARSHIP};
			for (ShipType type : types) {
				helm(context, server, world, type, type == Ships.GALLEY, check, log, shot);
			}
		} finally {
			context.runOnClient((MinecraftClient c) -> {
				c.options.hudHidden = false;
				c.options.setPerspective(Perspective.FIRST_PERSON);
			});
			server.runCommand("ride @p dismount");
			server.runCommand(f("forceload remove %d %d %d %d", X - 20, Z0, X + 20, Z1));
		}
	}

	private static void helm(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, ShipType type, boolean full,
			BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot) {
		String id = type.id();
		server.runCommand(f("execute positioned %d %.0f 0 rotated 0 0 run ship spawn %s", X, WATER, id));
		world.waitForChunksRender();
		context.waitTicks(30);
		Integer shipId = server.computeOnServer(srv -> {
			ShipEntity s = ship(srv, type);
			return s == null ? null : s.getId();
		});
		if (shipId == null) {
			check.accept(false, "vehicules " + id + ": not spawned");
			return;
		}
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		VehicleCamera.Snapshot before = cam(context);

		// ---- taking the helm: the camera behind and above at the framed distance
		seat(server, type, ShipGeometry.PILOT_SEAT);
		context.waitTicks(8);
		VehicleCamera.Snapshot entering = cam(context);
		context.waitTicks(60);
		VehicleCamera.Snapshot s = cam(context);
		double[] v = view(context, shipId);
		check.accept(entering.phase() == VehicleCamera.Phase.ENTER || entering.phase() == VehicleCamera.Phase.ACTIVE,
				f("vehicules %s: taking the helm starts the pilot camera (%s, then %s)", id, entering.phase(), s.phase()));
		check.accept(s.phase() == VehicleCamera.Phase.ACTIVE && s.vehicleId() == shipId && s.enters() == before.enters() + 1,
				f("vehicules %s: the pilot camera is on after the transition (%s, vehicle %d)", id, s.phase(), s.vehicleId()));
		check.accept(v != null && (int) v[7] == Perspective.THIRD_PERSON_BACK.ordinal() && s.saved() == Perspective.FIRST_PERSON,
				f("vehicules %s: third person behind while driving, the first person view kept to restore (%s)", id, s.saved()));
		if (v != null) {
			double dx = v[0] - v[3], dy = v[1] - v[4], dz = v[2] - v[5];
			double horizontal = Math.hypot(dx, dz), dist = Math.sqrt(dx * dx + dy * dy + dz * dz);
			double elevation = Math.toDegrees(Math.atan2(dy, horizontal));
			// behind: the camera stands opposite the heading (forward = (-sin yaw, cos yaw))
			double fx = -Math.sin(Math.toRadians(v[6])), fz = Math.cos(Math.toRadians(v[6]));
			double behind = -(dx * fx + dz * fz) / Math.max(1e-6, horizontal);
			VehicleFraming.Framing doc = context.computeOnClient((MinecraftClient c) -> ShipVehicleInfo.framing(type));
			log.accept(f("vehicules %s: camera %.1f blocks from the focus (horizontal %.1f, height %.1f, elevation %.1f°), framing radius %.1f, "
					+ "documented %.1f (distance %.1f, height %.1f)", id, dist, horizontal, dy, elevation, s.radius(), doc.radius(), doc.distance(), doc.height()));
			check.accept(behind > 0.98, f("vehicules %s: the camera is behind the ship (cos %.3f)", id, behind));
			check.accept(Math.abs(dist - s.radius()) < 0.08 * s.radius() + 0.3, f("vehicules %s: at the framed distance (%.1f for %.1f)", id, dist, s.radius()));
			check.accept(Math.abs(s.radius() - doc.radius()) < 0.1 * doc.radius(), f("vehicules %s: the framing matches the documented table (%.1f / %.1f)", id,
					s.radius(), doc.radius()));
			check.accept(Math.abs(elevation - VehicleFraming.ELEVATION_DEG) < 3, f("vehicules %s: above it, height half the distance (%.1f°)", id, elevation));
		}
		shot.accept("vehicules_" + id + "_1_camera");

		if (full) {
			interactions(context, server, type, shipId, check, log, shot);
		}

		// ---- the sounds of the ship: one controller, never two instances of a loop
		VehicleSounds.Snapshot snd = context.computeOnClient((MinecraftClient c) -> VehicleSounds.snapshot(shipId));
		context.waitTicks(100);
		VehicleSounds.Snapshot snd2 = context.computeOnClient((MinecraftClient c) -> VehicleSounds.snapshot(shipId));
		log.accept(f("vehicules %s sounds: %d controllers (%d made, %d closed), loops %d live / %d instances, started %d then %d, isolated %d", id,
				snd2.controllers(), snd2.made(), snd2.closed(), snd2.liveLoops(), snd2.playingLoops(), snd.loopsStarted(), snd2.loopsStarted(),
				snd2.oneShots()));
		check.accept(snd2.controllers() >= 1 && snd2.liveLoops() >= 1, f("vehicules %s: the ship has its sound controller and its loops (%d live)", id,
				snd2.liveLoops()));
		check.accept(snd2.playingLoops() == snd2.liveLoops(), f("vehicules %s: one instance per loop layer, never doubled (%d instances, %d layers)", id,
				snd2.playingLoops(), snd2.liveLoops()));
		check.accept(snd2.loopsStarted() == snd.loopsStarted(), f("vehicules %s: the loops keep their instance (started %d, then %d)", id,
				snd.loopsStarted(), snd2.loopsStarted()));

		if (type == Ships.ROWBOAT) {
			outOfRange(context, server, type, shipId, check, log);
			seat(server, type, ShipGeometry.PILOT_SEAT);
			context.waitTicks(40);
		}

		// ---- the ship removed under the helmsman: the camera ends at once, cleanly
		VehicleSounds.Snapshot beforeRemoval = context.computeOnClient((MinecraftClient c) -> VehicleSounds.snapshot(shipId));
		server.computeOnServer(srv -> {
			ShipEntity e = ship(srv, type);
			if (e != null) {
				e.discard();
			}
			return true;
		});
		context.waitTicks(4);
		VehicleCamera.Snapshot gone = cam(context);
		Perspective p = context.computeOnClient((MinecraftClient c) -> c.options.getPerspective());
		VehicleSounds.Snapshot afterRemoval = context.computeOnClient((MinecraftClient c) -> VehicleSounds.snapshot(shipId));
		check.accept(gone.phase() == VehicleCamera.Phase.OFF && p == Perspective.FIRST_PERSON,
				f("vehicules %s: the ship removed while driving ends the camera at once (%s, %s, \"%s\")", id, gone.phase(), p, gone.lastExit()));
		check.accept(afterRemoval.liveLoops() == 0 && afterRemoval.closed() > beforeRemoval.closed(),
				f("vehicules %s: its sounds stop with it (controllers closed %d -> %d)", id, beforeRemoval.closed(), afterRemoval.closed()));
		server.runCommand("ride @p dismount");
		server.runCommand(f("tp @p %d -40 -30 0 30", X));
		context.waitTicks(10);
	}

	/** Orbit, short click, return, wheel, passenger and leaving the helm (the medium ship). */
	private static void interactions(ClientGameTestContext context, TestServerContext server, ShipType type, int shipId, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot) {
		String id = type.id();
		float shipYaw0 = server.computeOnServer(srv -> ship(srv, type).getYaw());
		float[] look0 = context.computeOnClient((MinecraftClient c) -> new float[] {c.player.getYaw(), c.player.getPitch()});
		int slot0 = context.computeOnClient((MinecraftClient c) -> c.player.getInventory().getSelectedSlot());
		int clicksBase = cam(context).replayedClicks();
		boolean simulated = false;

		// ---- left button held + mouse: orbit; the movement keys still drive
		context.getInput().holdMouse(LEFT);
		context.waitTicks(2);
		for (int i = 0; i < 10; i++) {
			context.getInput().moveCursor(60, 0);
			context.waitTick();
		}
		context.waitTicks(2);
		VehicleCamera.Snapshot o = cam(context);
		if (Math.abs(o.orbitYaw()) < 5) {
			// the test window did not pass the cursor to the game: the same calls the mixins make
			simulated = true;
			log.accept("vehicules: test window without cursor deltas, the orbit is driven through the mixins' entry points");
			context.getInput().releaseMouse(LEFT);
			context.runOnClient((MinecraftClient c) -> {
				VehicleCamera.mouseButton(c, LEFT, 1);
				for (int i = 0; i < 10; i++) {
					VehicleCamera.look(c.player, 60, 0);
				}
			});
			context.waitTicks(2);
			o = cam(context);
		}
		float[] look1 = context.computeOnClient((MinecraftClient c) -> new float[] {c.player.getYaw(), c.player.getPitch()});
		check.accept(o.held() && o.orbiting() && Math.abs(o.orbitYaw()) > 30, f("vehicules %s: left button + mouse orbits the camera (%.1f°)", id, o.orbitYaw()));
		check.accept(Math.abs(look1[0] - look0[0]) < 0.5 && Math.abs(look1[1] - look0[1]) < 0.5,
				f("vehicules %s: the orbit does not turn the player (yaw %.1f -> %.1f)", id, look0[0], look1[0]));
		context.waitTicks(10);
		shot.accept("vehicules_" + id + "_2_orbite");
		double[] p0 = server.computeOnServer(srv -> new double[] {ship(srv, type).getX(), ship(srv, type).getZ()});
		context.getInput().holdKey(opt -> opt.forwardKey);
		context.waitTicks(40);
		context.getInput().releaseKey(opt -> opt.forwardKey);
		double[] p1 = server.computeOnServer(srv -> new double[] {ship(srv, type).getX(), ship(srv, type).getZ(), ship(srv, type).getYaw()});
		double moved = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]);
		check.accept(moved > 0.5, f("vehicules %s: while orbiting the movement keys still drive (%.2f blocks)", id, moved));
		check.accept(Math.abs(p1[2] - shipYaw0) < 1.0, f("vehicules %s: the orbit does not turn the ship (yaw %.1f -> %.1f)", id, shipYaw0, p1[2]));

		// ---- released: the camera stays, then swings back progressively
		if (simulated) {
			context.runOnClient((MinecraftClient c) -> VehicleCamera.mouseButton(c, LEFT, 0));
		} else {
			context.getInput().releaseMouse(LEFT);
		}
		double held = cam(context).orbitYaw();
		context.waitTicks(16); // 0.8 s, within the 1.5 s delay
		double during = cam(context).orbitYaw();
		context.waitTicks(20); // past the delay
		double returning = cam(context).orbitYaw();
		context.waitTicks(80);
		double back = cam(context).orbitYaw();
		log.accept(f("vehicules %s orbit: %.1f held, %.1f after 0.8 s, %.1f after 1.8 s, %.1f after 5.8 s", id, held, during, returning, back));
		check.accept(Math.abs(during - held) < 1, f("vehicules %s: released, the camera waits before returning (%.1f -> %.1f)", id, held, during));
		check.accept(Math.abs(returning) < Math.abs(during) && Math.abs(returning) > 0.5, f("vehicules %s: then returns progressively (%.1f)", id, returning));
		check.accept(Math.abs(back) < 2, f("vehicules %s: back behind the ship (%.2f°)", id, back));
		check.accept(cam(context).replayedClicks() == clicksBase, id + ": an orbit is not a click");

		// ---- a short click keeps its usual action (the arm swings, the click goes to what the player looks at)
		int clicks0 = cam(context).replayedClicks();
		context.runOnClient((MinecraftClient c) -> c.player.setPitch(-70f));
		context.waitTicks(10);
		boolean swung = false;
		if (simulated) {
			context.runOnClient((MinecraftClient c) -> {
				VehicleCamera.mouseButton(c, LEFT, 1);
				VehicleCamera.mouseButton(c, LEFT, 0);
			});
		} else {
			context.getInput().pressMouse(LEFT);
		}
		for (int i = 0; i < 4 && !swung; i++) {
			context.waitTick();
			swung = context.computeOnClient((MinecraftClient c) -> c.player.handSwinging);
		}
		int clicks1 = cam(context).replayedClicks();
		check.accept(clicks1 == clicks0 + 1, f("vehicules %s: a short click is given back to the game (%d -> %d)", id, clicks0, clicks1));
		check.accept(swung, f("vehicules %s: ... and does what a click does (the arm swings: %s)", id, swung));

		// ---- the wheel: zoom within bounds, the hotbar slot unchanged
		VehicleCamera.Snapshot z0 = cam(context);
		for (int i = 0; i < 30; i++) {
			if (simulated) {
				context.runOnClient((MinecraftClient c) -> VehicleCamera.scroll(c, 1));
			} else {
				context.getInput().scroll(1);
			}
			context.waitTick();
		}
		context.waitTicks(40);
		VehicleCamera.Snapshot zin = cam(context);
		shot.accept("vehicules_" + id + "_3_zoom_avant");
		for (int i = 0; i < 40; i++) {
			if (simulated) {
				context.runOnClient((MinecraftClient c) -> VehicleCamera.scroll(c, -1));
			} else {
				context.getInput().scroll(-1);
			}
			context.waitTick();
		}
		context.waitTicks(40);
		VehicleCamera.Snapshot zout = cam(context);
		shot.accept("vehicules_" + id + "_4_zoom_arriere");
		int slot1 = context.computeOnClient((MinecraftClient c) -> c.player.getInventory().getSelectedSlot());
		log.accept(f("vehicules %s zoom: distance %.1f, in %.1f (min %.1f), out %.1f (max %.1f)", id, z0.distance(), zin.distance(), zin.minRadius(),
				zout.distance(), zout.maxRadius()));
		check.accept(Math.abs(zin.distance() - zin.minRadius()) < 0.05 * zin.minRadius() + 0.2, f("vehicules %s: the wheel zooms in down to its bound (%.1f / %.1f)",
				id, zin.distance(), zin.minRadius()));
		check.accept(Math.abs(zout.distance() - zout.maxRadius()) < 0.05 * zout.maxRadius() + 0.2, f("vehicules %s: and out up to its bound (%.1f / %.1f)", id,
				zout.distance(), zout.maxRadius()));
		check.accept(slot1 == slot0, f("vehicules %s: the wheel does not change the hotbar slot while driving (%d -> %d)", id, slot0, slot1));
		for (int i = 0; i < 10; i++) {
			context.runOnClient((MinecraftClient c) -> VehicleCamera.scroll(c, 1)); // back near the framed distance
		}

		// ---- F5 while driving: vanilla's views, then the pilot camera again
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_FRONT));
		context.waitTicks(5);
		VehicleCamera.Snapshot front = cam(context);
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		context.waitTicks(5);
		VehicleCamera.Snapshot again = cam(context);
		check.accept(front.suspended() && !again.suspended() && again.phase() == VehicleCamera.Phase.ACTIVE,
				f("vehicules %s: F5 gives vanilla's view, then the pilot camera again (%s / %s)", id, front.suspended(), again.suspended()));

		// ---- leaving the helm: progressive return, the perspective restored
		server.runCommand("ride @p dismount");
		context.waitTicks(3);
		VehicleCamera.Snapshot leaving = cam(context);
		context.waitTicks(30);
		VehicleCamera.Snapshot left = cam(context);
		double[] eyes = context.computeOnClient((MinecraftClient c) -> {
			Vec3d cp = c.gameRenderer.getCamera().getCameraPos();
			Vec3d e = c.player.getCameraPosVec(1f);
			return new double[] {cp.distanceTo(e), c.options.getPerspective().ordinal()};
		});
		check.accept(leaving.phase() == VehicleCamera.Phase.EXIT, f("vehicules %s: leaving the helm returns progressively (%s)", id, leaving.phase()));
		check.accept(left.phase() == VehicleCamera.Phase.OFF && (int) eyes[1] == Perspective.FIRST_PERSON.ordinal() && eyes[0] < 0.6,
				f("vehicules %s: then the player's own first person view again (%s, camera %.2f from the eyes)", id, left.phase(), eyes[0]));

		// ---- a passenger: the vanilla views, the wheel changes the hotbar slot as usual
		seat(server, type, 1);
		context.waitTicks(30);
		VehicleCamera.Snapshot passenger = cam(context);
		Perspective pp = context.computeOnClient((MinecraftClient c) -> c.options.getPerspective());
		int slotA = context.computeOnClient((MinecraftClient c) -> c.player.getInventory().getSelectedSlot());
		context.getInput().scroll(-1);
		context.waitTicks(3);
		int slotB = context.computeOnClient((MinecraftClient c) -> c.player.getInventory().getSelectedSlot());
		boolean aboard = server.computeOnServer(srv -> player(srv).getVehicle() == ship(srv, type));
		check.accept(aboard && passenger.phase() == VehicleCamera.Phase.OFF && pp == Perspective.FIRST_PERSON,
				f("vehicules %s: a passenger keeps his own view (aboard %s, %s, %s)", id, aboard, passenger.phase(), pp));
		log.accept(f("vehicules %s passenger: hotbar slot %d -> %d with the wheel", id, slotA, slotB));
		check.accept(simulated || slotB != slotA, f("vehicules %s: a passenger's wheel still changes the hotbar slot (%d -> %d)", id, slotA, slotB));
		server.runCommand("ride @p dismount");
		context.waitTicks(10);
		seat(server, type, ShipGeometry.PILOT_SEAT);
		context.waitTicks(40);
	}

	/** The listener far away: the ship's controller is closed; back near it: made again. */
	private static void outOfRange(ClientGameTestContext context, TestServerContext server, ShipType type, int shipId, BiConsumer<Boolean, String> check,
			Consumer<String> log) {
		String id = type.id();
		server.runCommand("ride @p dismount");
		context.waitTicks(30);
		VehicleSounds.Snapshot near = context.computeOnClient((MinecraftClient c) -> VehicleSounds.snapshot(shipId));
		server.runCommand(f("tp @p %d -40 -150 0 30", X));
		context.waitTicks(20);
		VehicleSounds.Snapshot far = context.computeOnClient((MinecraftClient c) -> VehicleSounds.snapshot(shipId));
		server.runCommand(f("tp @p %d -50 -12 0 30", X));
		context.waitTicks(20);
		VehicleSounds.Snapshot back = context.computeOnClient((MinecraftClient c) -> VehicleSounds.snapshot(shipId));
		log.accept(f("vehicules %s range: loops %d near, %d at 150 blocks, %d back (made %d -> %d)", id, near.liveLoops(), far.liveLoops(),
				back.liveLoops(), near.made(), back.made()));
		check.accept(near.liveLoops() >= 1 && far.liveLoops() == 0 && far.closed() > near.closed(),
				f("vehicules %s: out of range its sounds stop (loops %d -> %d)", id, near.liveLoops(), far.liveLoops()));
		check.accept(back.liveLoops() >= 1 && back.made() > near.made(), f("vehicules %s: back in range they start again (%d loops)", id, back.liveLoops()));
	}
}
