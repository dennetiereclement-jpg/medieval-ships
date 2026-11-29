package fr.medievalships.test;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.registry.Registries;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;

import fr.medievalships.MedievalShips;
import fr.medievalships.client.GhostEffects;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.render.RenderStats;
import fr.medievalships.client.render.ShipModels;
import fr.medievalships.core.GhostShips;
import fr.medievalships.core.HullShape;
import fr.medievalships.core.ShipGeometry;
import fr.medievalships.core.ShipMover;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.ShipType;
import fr.medievalships.core.Ships;
import fr.medievalships.entity.ShipEntity;
import fr.medievalships.entity.ShipTracker;

/**
 * In-game checks of the two ghost ships (1.35.0), each in turn in a basin of its own (x 10380..10430, far from every
 * other scenario), about a minute of game time each: put on the water by {@code /ship spawn}, its own entity type, it
 * floats at its base ship's waterline inside nothing; the model loaded on the client is its base ship's very instance
 * with the ghost texture, its sails pass and its emissive pass; its settings are its base's; the cost of drawing it
 * against its base ship from the same camera (numbers, no threshold); views by day and at night ({@code /time set
 * midnight}) from three quarters and from the side, beside its original; the client effects near it (more at night),
 * none far away nor with the minimal particle setting; a survival player falls onto the deck and walks on it, sits on
 * a bench, takes the helm and sails (it moves forward and turns); its autopilot follows a route; its item by
 * {@code /ship give} and {@code /give}, placed on the water with a right click; {@code /summon medievalships:<id>}; the
 * original still there and unchanged. Called once from {@link ShipClientGameTest}, solo and on the dedicated server.
 */
public final class GhostShipGameTest {
	private static final int X0 = 10380, X1 = 10430, Z0 = -70, Z1 = 70, TOP = -50;
	/** Where the ghost and its original are put (bow to the south), and the stone pad the item is used from. */
	private static final int GHOST_X = 10412, ORIGINAL_X = 10394, SPAWN_Z = -40, PAD_Z = 45;
	private static final int PERF_FRAMES = 120;
	private static final long PERF_MILLIS = 5000;

	private GhostShipGameTest() {
	}

	private static List<ShipEntity> ships(ServerWorld world, ShipType type) {
		List<ShipEntity> out = new ArrayList<>();
		for (ShipEntity s : ShipTracker.ships(world)) {
			if (!s.isRemoved() && s.shipType() == type && s.getX() > X0 - 40 && s.getX() < X1 + 40) {
				out.add(s);
			}
		}
		return out;
	}

	private static ShipPose pose(TestServerContext server, ShipType type) {
		return server.computeOnServer(srv -> {
			List<ShipEntity> l = ships(srv.getOverworld(), type);
			return l.isEmpty() ? null : l.get(0).pose();
		});
	}

	private static int count(TestServerContext server, ShipType type) {
		return server.computeOnServer(srv -> ships(srv.getOverworld(), type).size());
	}

	private static void discard(TestServerContext server, ShipType... types) {
		server.computeOnServer(srv -> {
			for (ShipType t : types) {
				for (ShipEntity s : ships(srv.getOverworld(), t)) {
					s.removeAllPassengers();
					s.discard();
				}
			}
			return null;
		});
	}

	private static int collisions(TestServerContext server, ShipType type) {
		return server.computeOnServer(srv -> {
			List<ShipEntity> l = ships(srv.getOverworld(), type);
			if (l.isEmpty()) {
				return -1;
			}
			ShipEntity s = l.get(0);
			ServerWorld w = srv.getOverworld();
			return ShipMover.countCollisions(s.geometry(), s.pose(), (x, y, z) -> {
				BlockPos pos = BlockPos.ofFloored(x, y, z);
				return !w.getBlockState(pos).getCollisionShape(w, pos).isEmpty();
			});
		});
	}

	private static double[] playerLocal(ClientGameTestContext context, ShipPose pose) {
		double[] p = context.computeOnClient((MinecraftClient c) -> new double[] {c.player.getX(), c.player.getY(), c.player.getZ(),
				c.player.isOnGround() ? 1 : 0});
		double[] l = pose.toLocal(p[0], p[1], p[2]);
		return new double[] {l[0], l[1], l[2], p[3]};
	}

	private static void tpLocal(TestServerContext server, ShipPose pose, double lx, double ly, double lz, float localYaw, float pitch) {
		double[] w = pose.toWorld(lx, ly, lz);
		server.runCommand(String.format(Locale.ROOT, "tp @p %.3f %.3f %.3f %.1f %.1f", w[0], w[1], w[2], (float) (pose.yaw() + localYaw), pitch));
	}

	private static void lookLocal(TestServerContext server, ShipPose pose, double ex, double ey, double ez, double tx, double ty, double tz) {
		double[] e = pose.toWorld(ex, ey, ez), t = pose.toWorld(tx, ty, tz);
		double dx = t[0] - e[0], dy = t[1] - e[1], dz = t[2] - e[2];
		float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz));
		float pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.hypot(dx, dz)));
		server.runCommand(String.format(Locale.ROOT, "tp @p %.3f %.3f %.3f %.1f %.1f", e[0], e[1] - 1.62, e[2], yaw, pitch));
	}

	/** Frames from the current camera: {frames, emitNanos, quads}. */
	private static long[] frames(ClientGameTestContext context) {
		context.runOnClient(c -> RenderStats.reset());
		context.waitTicks(5);
		context.runOnClient(c -> RenderStats.reset());
		long start = System.currentTimeMillis();
		long[] s;
		do {
			context.waitTick();
			s = context.computeOnClient(c -> RenderStats.snapshot());
		} while (s[0] < PERF_FRAMES && System.currentTimeMillis() - start < PERF_MILLIS);
		return new long[] {s[0], s[2], s[3]};
	}

	/** Particles of the ghost effects over {@code ticks}. */
	private static long effects(ClientGameTestContext context, int ticks) {
		long a = context.computeOnClient(c -> GhostEffects.spawned);
		context.waitTicks(ticks);
		return context.computeOnClient(c -> GhostEffects.spawned) - a;
	}

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world,
			BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot) {
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode spectator @a");
		server.runCommand(String.format(Locale.ROOT, "tp @p %d -30 %d 0 30", (X0 + X1) / 2, Z0 - 10));
		context.waitTicks(20);
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X0, Z0, X1, Z1));
		context.waitTicks(20);
		server.runCommand(String.format(Locale.ROOT, "fill %d -63 %d %d %d %d glass", X0, Z0, X1, TOP, Z0));
		server.runCommand(String.format(Locale.ROOT, "fill %d -63 %d %d %d %d glass", X0, Z1, X1, TOP, Z1));
		server.runCommand(String.format(Locale.ROOT, "fill %d -63 %d %d %d %d glass", X0, Z0, X0, TOP, Z1));
		server.runCommand(String.format(Locale.ROOT, "fill %d -63 %d %d %d %d glass", X1, Z0, X1, TOP, Z1));
		for (int z = Z0 + 1; z < Z1; z += 30) {
			server.runCommand(String.format(Locale.ROOT, "fill %d -63 %d %d -50 %d water", X0 + 1, z, X1 - 1, Math.min(Z1 - 1, z + 29)));
			server.runCommand(String.format(Locale.ROOT, "fill %d -49 %d %d -30 %d air", X0 + 1, z, X1 - 1, Math.min(Z1 - 1, z + 29)));
		}
		// the stone pad at the east wall the item is used from
		server.runCommand(String.format(Locale.ROOT, "fill %d -63 %d %d -50 %d stone", X1 - 3, PAD_Z - 1, X1 - 1, PAD_Z + 1));
		world.waitForChunksRender();
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		double surface = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			BlockPos pos = new BlockPos(GHOST_X, -50, 0);
			return pos.getY() + (double) w.getFluidState(pos).getHeight(w, pos);
		});
		// the client knows the two ghosts' looks: their base's model, their own texture
		boolean looks = context.computeOnClient(mc -> ShipModels.ghost(ShipModels.MEDIEVAL_GALLEY) == null && ShipModels.ghost(ShipModels.TRADE_SLOOP) == null
				&& ShipModels.ghost(ShipModels.GHOST_VIKING) != null && ShipModels.ghost(ShipModels.GHOST_SLOOP) != null);
		check.accept(looks, "ghost ships: the two ghosts have their look, the originals none (drawn as before)");
		for (ShipType ghost : Ships.GHOSTS) {
			try {
				one(context, server, world, check, log, shot, ghost, ghost.base(), surface);
			} finally {
				server.runCommand("ride @p dismount");
				discard(server, ghost, ghost.base());
				server.runCommand("time set 6000");
				server.runCommand("gamemode spectator @a");
				context.waitTicks(10);
			}
		}
		server.runCommand("clear @a");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X0, Z0, X1, Z1));
		server.runCommand("gamemode survival @a");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		context.waitTicks(10);
	}

	private static void one(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot, ShipType ghost, ShipType base, double surface) {
		String id = ghost.id();
		ShipGeometry g = ghost.geometry();
		HullShape h = g.hull();
		ShipModels.Visual visual = ghost == Ships.GHOST_VIKING ? ShipModels.GHOST_VIKING : ShipModels.GHOST_SLOOP;
		ShipModels.Visual baseVisual = ghost == Ships.GHOST_VIKING ? ShipModels.MEDIEVAL_GALLEY : ShipModels.TRADE_SLOOP;
		// the cameras frame the whole vessel: its length, or its mast for the short sloop
		double L = Math.max(h.tip, 0.9 * g.topY()), top = Math.max(8, L * 0.5);
		server.runCommand("gamemode spectator @a");

		// ---- the cost of drawing it: its base ship, then the ghost, alone at the same place, from the same camera
		server.runCommand(String.format(Locale.ROOT, "execute positioned %d -50 %d rotated 0 0 run ship spawn %s", GHOST_X, SPAWN_Z, base.id()));
		context.waitTicks(30);
		ShipPose bp = pose(server, base);
		long[] perfBase = null, perfGhost = null;
		if (bp != null) {
			lookLocal(server, bp, 1.25 * L, 0.75 * top, 1.3 * L, 0, 0.4 * top, 0);
			context.waitTicks(20);
			perfBase = frames(context);
			discard(server, base);
			context.waitTicks(5);
		}

		// ---- put on the water by the command
		server.runCommand(String.format(Locale.ROOT, "execute positioned %d -50 %d rotated 0 0 run ship spawn %s", GHOST_X, SPAWN_Z, id));
		world.waitForChunksRender();
		context.waitTicks(40);
		ShipPose p0 = pose(server, ghost);
		check.accept(p0 != null, id + ": /ship spawn " + id + " puts it on the water");
		if (p0 == null) {
			return;
		}
		String entityId = server.computeOnServer(srv -> {
			ShipEntity s = ships(srv.getOverworld(), ghost).get(0);
			return Registries.ENTITY_TYPE.getId(s.getType()) + " " + s.getClass().getSimpleName() + " " + Registries.ITEM.getId(s.item());
		});
		check.accept(entityId.equals("medievalships:" + id + " " + (ghost == Ships.GHOST_VIKING ? "GhostVikingEntity" : "GhostSloopEntity") + " medievalships:" + id),
				id + ": an entity type and an item of its own (" + entityId + ")");
		check.accept(Math.abs(p0.y() + h.waterlineY - surface) < 0.25,
				String.format(Locale.ROOT, "%s floats at its base ship's waterline (water line %.2f, surface %.2f)", id, p0.y() + h.waterlineY, surface));
		check.accept(collisions(server, ghost) == 0, id + " placed: inside nothing");
		String cfg = server.computeOnServer(srv -> {
			com.google.gson.Gson gson = new com.google.gson.Gson();
			return gson.toJson(fr.medievalships.data.ConfigManager.ship(ghost)).equals(gson.toJson(fr.medievalships.data.ConfigManager.ship(base)))
					? "same" : gson.toJson(fr.medievalships.data.ConfigManager.ship(ghost));
		});
		check.accept(cfg.equals("same"), id + ": the settings of " + base.id() + " (physics, gaits, autopilot): " + cfg);
		// the client: the same type, its base ship's very model with the ghost texture, the sails pass, the emissive pass
		String model = context.computeOnClient(mc -> {
			ShipEntity s = null;
			for (ShipEntity e : ShipTracker.ships(mc.world)) {
				if (!e.isRemoved() && e.shipType() == ghost) {
					s = e;
				}
			}
			BbModel m = ShipModels.get(visual), b = ShipModels.get(baseVisual), glow = ShipModels.glowModel(visual);
			ShipModels.Ghost look = ShipModels.ghost(visual);
			StringBuilder sb = new StringBuilder();
			sb.append(s == null ? "no ghost on the client; " : "");
			sb.append(m == null || m != b ? "not its base's model; " : "");
			sb.append(!visual.textures().equals(List.of(MedievalShips.id("textures/entity/" + id + ".png"))) ? "texture " + visual.textures() + "; " : "");
			sb.append(mc.getResourceManager().getResource(visual.textures().get(0)).isEmpty() ? "texture missing; " : "");
			sb.append(!baseVisual.textures().equals(List.of(MedievalShips.id("textures/entity/" + base.id() + ".png"))) ? "base texture changed; " : "");
			sb.append(look == null || !look.translucent().equals(GhostShips.translucentBones(ghost)) ? "sails; " : "");
			if (m != null && look != null) {
				for (String bone : look.translucent()) {
					sb.append(m.hasBone(bone) ? "" : "no bone " + bone + "; ");
				}
			}
			sb.append(glow == null ? "no emissive pass; " : glow.quadCount() >= (m == null ? 0 : m.quadCount()) ? "emissive pass not trimmed; " : "");
			return sb.length() == 0 ? "ok " + (glow == null ? 0 : glow.quadCount()) + "/" + (m == null ? 0 : m.quadCount()) : sb.toString();
		});
		check.accept(model.startsWith("ok"), id + ": the client draws " + base.id() + "'s model with the ghost texture, its sails pass and its emissive mask ("
				+ model + " faces in the emissive pass)");

		// ---- the cost of drawing it (same camera as its base ship above)
		lookLocal(server, p0, 1.25 * L, 0.75 * top, 1.3 * L, 0, 0.4 * top, 0);
		context.waitTicks(20);
		perfGhost = frames(context);
		if (perfBase != null) {
			// per frame (the two measures do not draw the same number of frames)
			check.accept(perfGhost[0] > 0 && perfBase[0] > 0 && perfGhost[2] * perfBase[0] > perfBase[2] * perfGhost[0], String.format(Locale.ROOT,
					"perf %s: %d + %d frames, %d quads/frame vs %d for %s, vertex emission %.3f ms/frame vs %.3f (x %.2f)", id, perfBase[0], perfGhost[0],
					perfGhost[0] == 0 ? 0 : perfGhost[2] / perfGhost[0], perfBase[0] == 0 ? 0 : perfBase[2] / perfBase[0], base.id(),
					perfGhost[0] == 0 ? 0 : perfGhost[1] / 1e6 / perfGhost[0], perfBase[0] == 0 ? 0 : perfBase[1] / 1e6 / perfBase[0],
					perfBase[1] == 0 || perfGhost[0] == 0 || perfBase[0] == 0 ? 0 : (perfGhost[1] / (double) perfGhost[0]) / (perfBase[1] / (double) perfBase[0])));
		}

		// ---- its original beside it, unchanged
		server.runCommand(String.format(Locale.ROOT, "execute positioned %d -50 %d rotated 0 0 run ship spawn %s", ORIGINAL_X, SPAWN_Z, base.id()));
		context.waitTicks(30);
		String original = context.computeOnClient(mc -> {
			int n = 0;
			for (ShipEntity e : ShipTracker.ships(mc.world)) {
				if (!e.isRemoved() && e.shipType() == base && !e.shipType().isVariant()) {
					n++;
				}
			}
			return n + " " + (ShipModels.ghost(baseVisual) == null) + " " + baseVisual.textures();
		});
		check.accept(original.startsWith("1 true"), id + ": its original " + base.id() + " beside it, drawn as before (" + original + ")");

		// ---- views by day and at night, from three quarters and from the side (the original further on), sails set (they
		// furl after 5 s at rest otherwise: the translucent sails would hardly show)
		boolean[] furl = server.computeOnServer(srv -> {
			boolean[] was = {fr.medievalships.data.ConfigManager.ship(ghost).furlSailWhenStopped, fr.medievalships.data.ConfigManager.ship(base).furlSailWhenStopped};
			fr.medievalships.data.ConfigManager.ship(ghost).furlSailWhenStopped = false;
			fr.medievalships.data.ConfigManager.ship(base).furlSailWhenStopped = false;
			return was;
		});
		context.waitTicks(60);
		double[][] eyes = {{1.25 * L, 0.75 * top, 1.3 * L}, {1.75 * L, 0.4 * top, 0.2}};
		String[] names = {"3quarts", "cote"};
		for (String time : new String[] {"jour", "nuit"}) {
			server.runCommand(time.equals("jour") ? "time set 6000" : "time set midnight");
			for (int k = 0; k < eyes.length; k++) {
				lookLocal(server, p0, eyes[k][0], eyes[k][1], eyes[k][2], 0, 0.4 * top, 0);
				context.waitTicks(k == 0 ? 40 : 20);
				shot.accept("fantome_" + id + "_" + time + "_" + names[k]);
			}
		}
		server.runCommand("time set 6000");
		lookLocal(server, p0, 2.2 * L, 0.9 * top, 1.6 * L, -9, 0.3 * top, 0);
		context.waitTicks(20);
		shot.accept("fantome_" + id + "_et_" + base.id());
		server.runOnServer(srv -> {
			fr.medievalships.data.ConfigManager.ship(ghost).furlSailWhenStopped = furl[0];
			fr.medievalships.data.ConfigManager.ship(base).furlSailWhenStopped = furl[1];
		});

		// ---- the client effects: near it, more at night; none far away, none with the minimal particle setting
		lookLocal(server, p0, 1.25 * L, 0.75 * top, 1.3 * L, 0, 0.4 * top, 0);
		context.waitTicks(25);
		long day = effects(context, 100);
		server.runCommand("time set midnight");
		context.waitTicks(25); // the client's clock follows (time packets once a second)
		long night = effects(context, 100);
		shot.accept("fantome_" + id + "_nuit_effets");
		server.runCommand("time set 6000");
		log.accept(String.format(Locale.ROOT, "%s effects: %d particles in 5 s by day, %d at night", id, day, night));
		check.accept(day > 5 && night > day, String.format(Locale.ROOT, "%s: spectral particles near it, more at night (%d by day, %d at night in 5 s)", id, day, night));
		server.runCommand(String.format(Locale.ROOT, "tp @p %.1f -40 %.1f", p0.x() + 90, p0.z()));
		context.waitTicks(10);
		long far = effects(context, 40);
		check.accept(far == 0, String.format(Locale.ROOT, "%s: no effect 90 blocks away (%d particles)", id, far));
		Object mode = context.computeOnClient(mc -> mc.options.getParticles().getValue());
		context.runOnClient(mc -> mc.options.getParticles().setValue(net.minecraft.particle.ParticlesMode.values()[2]));
		lookLocal(server, p0, 1.25 * L, 0.75 * top, 1.3 * L, 0, 0.4 * top, 0);
		context.waitTicks(10);
		long minimal = effects(context, 40);
		context.runOnClient(mc -> mc.options.getParticles().setValue((net.minecraft.particle.ParticlesMode) mode));
		check.accept(minimal == 0, String.format(Locale.ROOT, "%s: no effect with the minimal particle setting (%d particles)", id, minimal));

		// ---- a survival player falls onto the deck, stands and walks on it
		server.runCommand("gamemode survival @a");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");
		ShipPose p = pose(server, ghost);
		double[] spot = g.boardingSpot(h.maxHalfWidth + 0.5, -1.0);
		tpLocal(server, p, spot[0], h.mainDeckY + 4, spot[2], 0, 30);
		context.waitTicks(60);
		double[] l = playerLocal(context, pose(server, ghost));
		check.accept(Math.abs(l[1] - h.mainDeckY) < 0.08 && l[3] > 0,
				String.format(Locale.ROOT, "%s: falling, the player lands and stands on the deck (local y %.3f, deck %.2f)", id, l[1], h.mainDeckY));
		context.getInput().holdKeyFor(o -> o.forwardKey, 10);
		context.waitTicks(10);
		l = playerLocal(context, pose(server, ghost));
		check.accept(g.inCarryVolume(l[0], l[1], l[2]) && Math.abs(l[1] - h.mainDeckY) < 0.08,
				String.format(Locale.ROOT, "%s: walks on the deck (local %.2f %.2f %.2f)", id, l[0], l[1], l[2]));

		// ---- a bench, then the helm: it moves forward and turns
		int[] bench = server.computeOnServer(srv -> {
			ServerPlayerEntity player = srv.getPlayerManager().getPlayerList().get(0);
			ShipEntity s = ships(srv.getOverworld(), ghost).get(0);
			boolean ok = s.seat(player, 1);
			return new int[] {ok ? 1 : 0, player.getVehicle() == s ? 1 : 0, s.seatOf(player)};
		});
		check.accept(bench[0] == 1 && bench[1] == 1 && bench[2] == 1, String.format(Locale.ROOT, "%s: the player sits on a bench (seat %d)", id, bench[2]));
		boolean pilot = server.computeOnServer(srv -> {
			ServerPlayerEntity player = srv.getPlayerManager().getPlayerList().get(0);
			ShipEntity s = ships(srv.getOverworld(), ghost).get(0);
			player.stopRiding();
			return s.seat(player, ShipGeometry.PILOT_SEAT);
		});
		check.accept(pilot, id + ": the player takes the helm");
		context.waitTicks(10);
		ShipPose start = pose(server, ghost);
		context.getInput().holdKey(o -> o.forwardKey);
		context.waitTicks(80);
		context.getInput().releaseKey(o -> o.forwardKey);
		ShipPose run = pose(server, ghost);
		context.getInput().holdKey(o -> o.leftKey);
		context.waitTicks(50);
		context.getInput().releaseKey(o -> o.leftKey);
		ShipPose turned = pose(server, ghost);
		double dist = Math.hypot(run.x() - start.x(), run.z() - start.z());
		double turn = Math.abs(ShipPose.wrapDegrees(turned.yaw() - run.yaw()));
		log.accept(String.format(Locale.ROOT, "%s at the helm: %.2f blocks in 4 s, %.1f deg in 2.5 s", id, dist, turn));
		check.accept(dist > 2.0, String.format(Locale.ROOT, "%s sails under the player's command (%.2f blocks in 4 s)", id, dist));
		check.accept(turn > 3.0, String.format(Locale.ROOT, "%s turns under command (%.1f deg)", id, turn));
		check.accept(collisions(server, ghost) == 0, id + " under way: inside nothing");
		server.runCommand("ride @p dismount");
		context.waitTicks(10);
		l = playerLocal(context, pose(server, ghost));
		check.accept(g.inCarryVolume(l[0], l[1], l[2]), String.format(Locale.ROOT, "%s: the pilot steps off onto the deck (local %.2f %.2f %.2f)", id, l[0],
				l[1], l[2]));

		// ---- its autopilot follows a route (two points, the second one 30 blocks further south)
		server.runCommand("gamemode spectator @a");
		ShipPose a = pose(server, ghost);
		double[] goal = {a.x(), -50, Math.min(Z1 - 25, a.z() + 30)};
		String route = "essai_" + id;
		server.runCommand("ship route delete " + route);
		server.runCommand("ship route create " + route + " once");
		server.runCommand(String.format(Locale.ROOT, "execute positioned %.1f -50 %.1f run ship route addpoint %s", a.x(), a.z(), route));
		server.runCommand(String.format(Locale.ROOT, "execute positioned %.1f -50 %.1f run ship route addpoint %s", goal[0], goal[2], route));
		server.runCommand(String.format(Locale.ROOT, "execute positioned %.1f -50 %.1f run ship route assign %s", a.x(), a.z(), route));
		double before = Math.hypot(a.x() - goal[0], a.z() - goal[2]);
		context.waitTicks(300);
		ShipPose b = pose(server, ghost);
		double after = Math.hypot(b.x() - goal[0], b.z() - goal[2]);
		check.accept(after < before - 8, String.format(Locale.ROOT, "%s autopilot: follows its route (%.1f -> %.1f blocks)", id, before, after));
		server.runCommand(String.format(Locale.ROOT, "execute positioned %.1f %.1f %.1f run ship ai disable", b.x(), b.y(), b.z()));
		server.runCommand("ship route delete " + route);
		discard(server, ghost);

		// ---- its item: /ship give, /give, then placed on the water with a right click from the stone pad
		server.runCommand("clear @a");
		server.runCommand("ship give " + id + " @p");
		server.runCommand("give @p medievalships:" + id);
		Integer items = server.computeOnServer(srv -> srv.getPlayerManager().getPlayerList().get(0).getInventory().count(MedievalShips.item(ghost)));
		check.accept(items != null && items == 2, String.format(Locale.ROOT, "%s item: /ship give %s and /give @p medievalships:%s give it (%s)", id, id, id, items));
		server.runCommand("clear @a");
		server.runCommand("gamemode creative @a");
		server.runCommand(String.format(Locale.ROOT, "tp @p %.1f -49 %.1f 90 35", X1 - 1.5, PAD_Z + 0.5));
		server.runCommand("item replace entity @p weapon.mainhand with medievalships:" + id);
		context.waitTicks(25);
		int n0 = count(server, ghost);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(30);
		List<UUID> placed = server.computeOnServer(srv -> {
			List<UUID> u = new ArrayList<>();
			for (ShipEntity s : ships(srv.getOverworld(), ghost)) {
				u.add(s.getUuid());
			}
			return u;
		});
		ShipPose ip = pose(server, ghost);
		check.accept(placed.size() == n0 + 1 && ip != null && Math.abs(ip.y() + h.waterlineY - surface) < 0.3, String.format(Locale.ROOT,
				"%s item: a right click on the water puts it there (%d -> %d, at %s)", id, n0, placed.size(), ip));
		server.runCommand("gamemode spectator @a");
		if (ip != null) {
			lookLocal(server, ip, 1.25 * L, 0.75 * top, -1.3 * L, 0, 0.4 * top, 0);
			context.waitTicks(20);
			shot.accept("fantome_" + id + "_pose_par_objet");
		}
		discard(server, ghost);
		server.runCommand("clear @a");

		// ---- /summon medievalships:<id> x y z
		int s0 = count(server, ghost);
		server.runCommand(String.format(Locale.ROOT, "summon medievalships:%s %d %.2f %d", id, GHOST_X, surface - h.waterlineY, 10));
		context.waitTicks(40);
		ShipPose sp = pose(server, ghost);
		int s1 = count(server, ghost);
		boolean seen = context.computeOnClient(mc -> {
			for (ShipEntity e : ShipTracker.ships(mc.world)) {
				if (!e.isRemoved() && e.shipType() == ghost) {
					return true;
				}
			}
			return false;
		});
		check.accept(s1 == s0 + 1 && sp != null && seen && Math.abs(sp.y() + h.waterlineY - surface) < 0.3, String.format(Locale.ROOT,
				"%s: /summon medievalships:%s ~ ~ ~ makes one, afloat, seen by the client (%d -> %d, %s)", id, id, s0, s1, sp));
		discard(server, ghost);

		// ---- its original is still there and unchanged
		ShipPose op = pose(server, base);
		boolean baseOk = server.computeOnServer(srv -> {
			List<ShipEntity> l2 = ships(srv.getOverworld(), base);
			return l2.size() == 1 && Registries.ENTITY_TYPE.getId(l2.get(0).getType()).toString().equals("medievalships:" + base.id())
					&& l2.get(0).geometry() == base.geometry();
		});
		check.accept(baseOk && op != null && Math.abs(op.y() + h.waterlineY - surface) < 0.25,
				String.format(Locale.ROOT, "%s: its original %s is still afloat and unchanged (%s)", id, base.id(), op));
	}
}
