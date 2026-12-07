package fr.medievalships.test;

import java.awt.image.BufferedImage;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import javax.imageio.ImageIO;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.passive.SheepEntity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;

import fr.medievalships.caravan.CaravanCollisions;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.client.render.CaravanPerf;
import fr.medievalships.client.render.CaravanRenderStats;
import fr.medievalships.core.caravan.CaravanType;

/**
 * 1.45.0: what the caravans cost (part of the scenario {@code caravanes}, solo only): the ten caravans in a row facing the
 * player, measured from 13 blocks (the row's middle; its ends at 20) and from 40, by day and by night, drawn as 1.44.0 drew
 * them ({@link CaravanPerf#legacy}) and with the optimisations of 1.45.0, in the same run: the render thread's time on them
 * per frame (mean, 95th percentile), the quads they emit, the attachments they submit, how many were drawn with their level
 * of detail or without their interior; the two ways captured with their animations frozen and compared pixel for pixel.
 * Then the server's side: a caravan's tick and the collisions of the mobs about them, still and rolling. Called from
 * {@link CaravanGameTest}.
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

	/** Measures the scene as it is: {frames, mean ms, p95 ms, quads, attachments, caravans, lod, without interior}. */
	private static double[] measure(ClientGameTestContext context, boolean legacy) {
		context.runOnClient((MinecraftClient c) -> CaravanPerf.legacy = legacy);
		context.waitTicks(WARM);
		context.runOnClient((MinecraftClient c) -> CaravanRenderStats.reset());
		context.waitTicks(MEASURE);
		return context.computeOnClient((MinecraftClient c) -> CaravanRenderStats.summary());
	}

	private static String line(double[] s) {
		return String.format(Locale.ROOT, "%.1f ms/frame on average, %.1f at the 95th percentile, %.0f quads, %.0f attachments, %.1f caravans drawn (%.1f with "
				+ "their level of detail, %.1f without their interior), %.0f frames", s[1], s[2], s[3], s[4], s[5], s[6], s[7], s[0]);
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
			double quads = legacy[k][3] > 0 ? 100 * (1 - now[k][3] / legacy[k][3]) : 0;
			log.accept(String.format(Locale.ROOT, "caravanes 1.45: %s: %.0f %% less time, %.0f %% fewer quads", names[k], gain, quads));
			check.accept(legacy[k][5] > 9.5 && now[k][5] > 9.5, "caravanes 1.45: " + names[k] + ": the ten caravans are drawn both ways (" + f(legacy[k][5]) + ", "
					+ f(now[k][5]) + ")");
			if (k == 0 || k == 2) {
				double d = paired(context, shot, "caravanes_19_perf_" + names[k]);
				log.accept(String.format(Locale.ROOT, "caravanes 1.45: %s: %.3f %% of the pixels differ between the two ways", names[k], 100 * d));
				if (near) {
					check.accept(d < 0.005, String.format(Locale.ROOT, "caravanes 1.45: at 13 blocks the picture does not change (%.3f %% of the pixels)", 100 * d));
				}
			}
		}
		server.runCommand("time set 6000");

		// ---- the server: a caravan's tick and the collisions of the mobs about them, still then rolling
		long[] s0 = server.computeOnServer(srv -> CaravanCollisions.stats(false));
		context.waitTicks(MEASURE);
		long[] s1 = server.computeOnServer(srv -> CaravanCollisions.stats(false));
		double stillTick = (s1[5] - s0[5]) / 1e3 / Math.max(1, s1[6] - s0[6]);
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
				c.testRoll(0.06, MEASURE + 20);
			}
			return n;
		});
		context.waitTicks(10);
		long[] r0 = server.computeOnServer(srv -> CaravanCollisions.stats(false));
		context.waitTicks(MEASURE);
		long[] r1 = server.computeOnServer(srv -> CaravanCollisions.stats(false));
		double rollTick = (r1[5] - r0[5]) / 1e3 / Math.max(1, r1[6] - r0[6]);
		double collide = (r1[4] - r0[4]) / 1e3 / MEASURE;
		long queries = r1[0] - r0[0];
		log.accept(String.format(Locale.ROOT, "caravanes 1.45: server, a caravan's tick: %.1f µs still, %.1f µs rolling among %d sheep; the caravans' boxes given to "
				+ "the movement code: %.1f µs per tick (%d queries, %d boxes, %d shoves in %d ticks)", stillTick, rollTick, sheep, collide, queries, r1[1] - r0[1],
				r1[2] - r0[2], MEASURE));
		check.accept(stillTick > 0 && rollTick > 0, "caravanes 1.45: the server's cost of the caravans is measured");

		// ---- clean up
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
		});
		context.waitTicks(5);
	}
}
