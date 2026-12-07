package fr.medievalships.test;

import java.awt.image.BufferedImage;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import javax.imageio.ImageIO;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.passive.SheepEntity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanCollisions;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.client.render.CaravanAttachments;
import fr.medievalships.client.render.CaravanPerf;
import fr.medievalships.client.render.CaravanRenderStats;
import fr.medievalships.client.render.CaravanRenderer;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;

/**
 * 1.45.0: what the caravans cost (part of the scenario {@code caravanes}, solo only): the ten caravans in a row facing the
 * player, measured from 13 blocks (the row's middle; its ends at 20) and from 40, by day and by night, drawn as 1.44.0 drew
 * them ({@link CaravanPerf#legacy}) and with the optimisations of 1.45.0, in the same run: the render thread's time on them
 * per frame (mean, 95th percentile), the quads they emit, the attachments they submit, how many were drawn with their level
 * of detail or without their interior; the two ways captured with their animations frozen and compared pixel for pixel.
 * Then their inside (a piece {@code "interior"} of the gametest in each): left out seen from outside with the doors closed,
 * drawn through an open rear door and from a seat, the picture as 1.44.0's. Then the server's side: a caravan's tick and the
 * collisions of the mobs about them, still and rolling, the boxes' queries cached or not ({@link CaravanHull#cached}).
 * Called from {@link CaravanGameTest}.
 */
final class CaravanPerfGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;
	/** Ticks to settle, ticks measured. */
	private static final int WARM = 30, MEASURE = 100;

	private CaravanPerfGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.2f", v);
	}

	/** Measures the scene as it is: {frames, mean ms, p95 ms, quads, attachments, caravans, lod, without interior, with it}. */
	private static double[] measure(ClientGameTestContext context, boolean legacy) {
		context.runOnClient((MinecraftClient c) -> CaravanPerf.legacy = legacy);
		context.waitTicks(WARM);
		context.runOnClient((MinecraftClient c) -> CaravanRenderStats.reset());
		context.waitTicks(MEASURE);
		return context.computeOnClient((MinecraftClient c) -> CaravanRenderStats.summary());
	}

	private static String line(double[] s) {
		return String.format(Locale.ROOT, "%.1f ms/frame on average, %.1f at the 95th percentile, %.0f quads, %.0f attachments, %.1f caravans drawn (%.1f with "
				+ "their level of detail, %.1f without their interior, %.1f with it), %.0f frames", s[1], s[2], s[3], s[4], s[5], s[6], s[7], s[8], s[0]);
	}

	/** Share of the pixels of two captures that differ (more than a rounding: a sum of 48 over the three channels). */
	private static double difference(Path a, Path b) {
		try {
			BufferedImage x = ImageIO.read(a.toFile()), y = ImageIO.read(b.toFile());
			if (x == null || y == null || x.getWidth() != y.getWidth() || x.getHeight() != y.getHeight()) {
				return 1;
			}
			long diff = 0, n = (long) x.getWidth() * x.getHeight();
			for (int j = 0; j < x.getHeight(); j++) {
				for (int i = 0; i < x.getWidth(); i++) {
					int p = x.getRGB(i, j), q = y.getRGB(i, j);
					int d = Math.abs((p >> 16 & 255) - (q >> 16 & 255)) + Math.abs((p >> 8 & 255) - (q >> 8 & 255)) + Math.abs((p & 255) - (q & 255));
					if (d > 48) {
						diff++;
					}
				}
			}
			return diff / (double) n;
		} catch (Exception e) {
			return 1;
		}
	}

	/** The same view drawn as 1.44.0 and as 1.45.0, the animations frozen: the share of pixels that differ. */
	private static double paired(ClientGameTestContext context, Consumer<String> shot, String name) {
		context.runOnClient((MinecraftClient c) -> {
			CaravanPerf.testTime = 12.5;
			CaravanPerf.legacy = true;
		});
		context.waitTicks(8);
		shot.accept(name + "_avant");
		Path before = DryWaterGameTest.lastScreenshot;
		context.runOnClient((MinecraftClient c) -> CaravanPerf.legacy = false);
		context.waitTicks(8);
		shot.accept(name + "_apres");
		Path after = DryWaterGameTest.lastScreenshot;
		context.runOnClient((MinecraftClient c) -> CaravanPerf.testTime = Double.NaN);
		return before == null || after == null ? 1 : difference(before, after);
	}

	/** The paired captures of a view, logged and checked (no pixel of more than a rounding's difference but 0.5 %). */
	private static void same(ClientGameTestContext context, BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot, String name,
			String what) {
		double d = paired(context, shot, "caravanes_19_perf_" + name);
		log.accept(String.format(Locale.ROOT, "caravanes 1.45: %s: %.3f %% of the pixels differ between the two ways", name, 100 * d));
		check.accept(d < 0.005, String.format(Locale.ROOT, "caravanes 1.45: %s, the picture does not change (%.3f %% of the pixels)", what, 100 * d));
	}

	/** A client caravan's rear door opening (-1: not found) and is the camera inside its body. */
	private static Object[] clientView(ClientGameTestContext context, int id) {
		return context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			if (!(e instanceof CaravanEntity ce)) {
				return new Object[] {-1.0, false};
			}
			return new Object[] {ce.doorOpenness(1f), CaravanRenderer.cameraInside(ce.spec(), ce.pose(1f))};
		});
	}

	/**
	 * The server's side for some ticks, the boxes' queries cached or not: {a caravan's tick µs, its vanilla part, its motion,
	 * its shoving and carrying, collisions µs per tick, queries, µs per query, boxes given, shoves}.
	 */
	private static double[] serverMeasure(ClientGameTestContext context, TestServerContext server, boolean cached) {
		server.computeOnServer(srv -> {
			CaravanHull.cached = cached;
			return null;
		});
		context.waitTicks(5);
		long[] a = server.computeOnServer(srv -> CaravanCollisions.stats(false));
		context.waitTicks(MEASURE);
		long[] b = server.computeOnServer(srv -> CaravanCollisions.stats(false));
		double ticks = Math.max(1, b[6] - a[6]), queries = b[0] - a[0];
		return new double[] {(b[5] - a[5]) / 1e3 / ticks, (b[7] - a[7]) / 1e3 / ticks, (b[8] - a[8]) / 1e3 / ticks, (b[9] - a[9]) / 1e3 / ticks,
				(b[4] - a[4]) / 1e3 / MEASURE, queries, (b[4] - a[4]) / 1e3 / Math.max(1, queries), b[1] - a[1], b[2] - a[2]};
	}

	private static String serverLine(double[] s) {
		return String.format(Locale.ROOT, "a caravan's tick %.1f µs (vanilla entity %.1f, motion %.1f, shoving and carrying %.1f); the boxes given to the movement "
				+ "code %.1f µs per tick (%.0f queries, %.2f µs each, %.0f boxes, %.0f shoves in %d ticks)", s[0], s[1], s[2], s[3], s[4], s[5], s[6], s[7], s[8],
				MEASURE);
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		boolean dedicated = server.computeOnServer(srv -> srv.isDedicated());
		if (dedicated) {
			return; // the frames are measured once, in solo
		}
		final double rowZ = z0 + 25.5, nearZ = rowZ + 13, farZ = rowZ + 40, midX = x0 + 26.5;
		server.runCommand("ride @p dismount");
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(player(srv).getUuid(), "renvoi");
			return null;
		});
		server.runCommand("gamemode creative @a");
		server.runCommand("kill @e[type=minecraft:item]");
		// a clear ground for the row and the two places it is looked at from
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d stone", x0 + 4, GROUND, z0 + 16, x0 + 49, GROUND, z0 + 69));
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d air", x0 + 4, Y, z0 + 16, x0 + 49, Y + 9, z0 + 69));
		List<CaravanType> types = CaravanType.ALL;
		int summoned = server.computeOnServer(srv -> {
			int n = 0;
			for (int i = 0; i < types.size(); i++) {
				double x = midX + (i - (types.size() - 1) / 2.0) * 3.4;
				// facing the player (south, yaw 0), in a row
				if (CaravanManager.summonAt(player(srv), types.get(i), srv.getOverworld(), x, Y, rowZ, 0f, true).ok()) {
					n++;
				}
			}
			return n;
		});
		check.accept(summoned == types.size(), "caravanes 1.45: the ten caravans in a row for the measure (" + summoned + ")");
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = true;
			c.options.setPerspective(Perspective.FIRST_PERSON);
		});

		String[] names = {"pres_jour", "pres_nuit", "loin_jour", "loin_nuit"};
		double[][] legacy = new double[4][], now = new double[4][];
		for (int k = 0; k < 4; k++) {
			boolean near = k < 2;
			server.runCommand(k % 2 == 0 ? "time set 6000" : "time set 18000");
			double eyeZ = near ? nearZ : farZ;
			JungleGameTest.look(server, midX, Y + 1.62 + (near ? 0.4 : 1.5), eyeZ, midX, Y + 1.8, rowZ);
			context.waitTicks(10);
			legacy[k] = measure(context, true);
			now[k] = measure(context, false);
			log.accept("caravanes 1.45: " + names[k] + " (" + (near ? "13" : "40") + " blocks), as 1.44.0: " + line(legacy[k]));
			log.accept("caravanes 1.45: " + names[k] + " (" + (near ? "13" : "40") + " blocks), 1.45.0: " + line(now[k]));
			double gain = legacy[k][1] > 0 ? 100 * (1 - now[k][1] / legacy[k][1]) : 0;
			double gain95 = legacy[k][2] > 0 ? 100 * (1 - now[k][2] / legacy[k][2]) : 0;
			double quads = legacy[k][3] > 0 ? 100 * (1 - now[k][3] / legacy[k][3]) : 0;
			log.accept(String.format(Locale.ROOT, "caravanes 1.45: %s: %.0f %% less time (%.0f %% at the 95th percentile), %.0f %% fewer quads", names[k], gain,
					gain95, quads));
			check.accept(legacy[k][5] > 9.5 && now[k][5] > 9.5, "caravanes 1.45: " + names[k] + ": the ten caravans are drawn both ways (" + f(legacy[k][5]) + ", "
					+ f(now[k][5]) + ")");
			if (k == 0) {
				same(context, check, log, shot, names[k], "at 13 blocks");
			} else if (k == 2) {
				double d = paired(context, shot, "caravanes_19_perf_" + names[k]);
				log.accept(String.format(Locale.ROOT, "caravanes 1.45: %s: %.3f %% of the pixels differ between the two ways", names[k], 100 * d));
			}
		}
		server.runCommand("time set 6000");

		// ---- the inside: a piece "interior" of the gametest in every caravan (a barrel in the middle of the body)
		CaravanType kType = types.contains(CaravanType.ROYALE) ? CaravanType.ROYALE : types.get(0);
		CaravanSpec kSpec = CaravanSpecs.get(kType);
		double[] bb = kSpec.bodyBounds();
		final double cxl = (bb[0] + bb[3]) / 2, cyl = bb[1] + 1.2, czl = (bb[2] + bb[5]) / 2, rearZ = bb[2];
		List<CaravanSpec.Attachment> inside = List.of(new CaravanSpec.Attachment("", "minecraft:barrel", null, true, Map.of(),
				new double[] {-cxl * 16, cyl * 16, -czl * 16}, new double[] {0, 0, 0}, 0.8, "aucune", false, 0, true));
		context.runOnClient((MinecraftClient c) -> CaravanAttachments.testOverride = inside);
		JungleGameTest.look(server, midX, Y + 2.02, nearZ, midX, Y + 1.8, rowZ);
		context.waitTicks(10);
		double[] closed = measure(context, false);
		log.accept("caravanes 1.45: a piece \"interior\" in each, the doors closed, from 13 blocks: " + line(closed));
		check.accept(closed[7] > 9.5 && closed[8] < 0.5, "caravanes 1.45: the doors closed, seen from outside, the insides are left out (" + f(closed[7])
				+ " caravans without, " + f(closed[8]) + " with)");
		Object[] k = server.computeOnServer(srv -> {
			for (CaravanEntity c : CaravanManager.all()) {
				if (c.caravanType() == kType && !c.isRemoved()) {
					ShipPose p = c.pose();
					double[] from = p.toWorld(cxl, 0, rearZ - 1.9), at = p.toWorld(cxl, cyl + 0.3, rearZ + 1.2);
					return new Object[] {c.getId(), new double[] {from[0], c.getY() + 1.62, from[2], at[0], c.getY() + cyl + 0.3, at[2]}};
				}
			}
			return null;
		});
		check.accept(k != null, "caravanes 1.45: the " + kType.id() + " caravan of the row");
		if (k != null) {
			int id = (Integer) k[0];
			double[] v = (double[]) k[1];
			// its owner at its rear, on foot: its door opens by itself
			JungleGameTest.look(server, v[0], v[1], v[2], v[3], v[4], v[5]);
			context.waitTicks(40);
			Object[] seen = clientView(context, id);
			double[] door = measure(context, false);
			log.accept("caravanes 1.45: its owner at the rear of the " + kType.id() + " caravan (door " + f((Double) seen[0]) + ", camera inside " + seen[1] + "): "
					+ line(door));
			check.accept((Double) seen[0] > 0.9 && door[8] >= 0.9, "caravanes 1.45: through the open rear door, the inside is drawn (door " + f((Double) seen[0])
					+ ", " + f(door[8]) + " caravans with their inside)");
			same(context, check, log, shot, "porte_ouverte", "through the open rear door");
			// seated inside: the door closes again behind him, the inside stays drawn
			boolean seated = server.computeOnServer(srv -> {
				for (CaravanEntity c : CaravanManager.all()) {
					if (c.getId() == id) {
						return CaravanApi.board(c, player(srv), 1);
					}
				}
				return false;
			});
			context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
			context.waitTicks(80);
			Object[] seat = clientView(context, id);
			double[] sat = measure(context, false);
			log.accept("caravanes 1.45: seated in the " + kType.id() + " caravan (door " + f((Double) seat[0]) + ", camera inside " + seat[1] + "): " + line(sat));
			check.accept(seated && sat[8] >= 0.9, "caravanes 1.45: seated inside, the inside is drawn (seated " + seated + ", door " + f((Double) seat[0])
					+ ", camera inside " + seat[1] + ", " + f(sat[8]) + " caravans with their inside)");
			same(context, check, log, shot, "siege", "seated inside");
			server.runCommand("ride @p dismount");
		}
		context.runOnClient((MinecraftClient c) -> CaravanAttachments.testOverride = null);

		// ---- the server: a caravan's tick and the collisions of the mobs about them, still then rolling, as 1.44.0 then cached
		JungleGameTest.look(server, midX, Y + 3.12, farZ, midX, Y + 1.8, rowZ);
		context.waitTicks(10);
		double[] stillOld = serverMeasure(context, server, false), stillNew = serverMeasure(context, server, true);
		log.accept("caravanes 1.45: server, still, as 1.44.0: " + serverLine(stillOld));
		log.accept("caravanes 1.45: server, still, 1.45.0: " + serverLine(stillNew));
		int sheep = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			int n = 0;
			for (int i = 0; i < 20; i++) {
				SheepEntity e = EntityType.SHEEP.create(w, SpawnReason.COMMAND);
				if (e != null) {
					e.addCommandTag("caravane_perf");
					e.refreshPositionAndAngles(midX + (i - 9.5) * 1.7, Y, rowZ + 6.5 + (i % 3), 0, 0);
					w.spawnEntity(e);
					n++;
				}
			}
			for (CaravanEntity c : CaravanManager.all()) {
				c.testRoll(0.06, 2 * MEASURE + 40);
			}
			return n;
		});
		context.waitTicks(10);
		double[] rollOld = serverMeasure(context, server, false), rollNew = serverMeasure(context, server, true);
		log.accept("caravanes 1.45: server, rolling among " + sheep + " sheep, as 1.44.0: " + serverLine(rollOld));
		log.accept("caravanes 1.45: server, rolling among " + sheep + " sheep, 1.45.0: " + serverLine(rollNew));
		check.accept(stillNew[0] > 0 && rollNew[0] > 0 && rollOld[5] > 0, "caravanes 1.45: the server's cost of the caravans is measured (" + f(rollOld[5])
				+ " queries as 1.44.0, " + f(rollNew[5]) + " cached)");

		// ---- clean up
		server.computeOnServer(srv -> {
			CaravanHull.cached = true;
			return null;
		});
		server.runCommand("kill @e[type=minecraft:sheep,tag=caravane_perf]");
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(player(srv).getUuid(), "renvoi");
			return null;
		});
		server.runCommand("gamemode creative @a");
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = false;
			CaravanPerf.legacy = false;
			CaravanPerf.testTime = Double.NaN;
			CaravanAttachments.testOverride = null;
		});
		context.waitTicks(5);
	}
}
