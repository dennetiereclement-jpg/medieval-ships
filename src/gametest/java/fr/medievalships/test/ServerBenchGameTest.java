package fr.medievalships.test;

import java.lang.management.ManagementFactory;
import java.util.ArrayList;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanCollisions;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.ServerPerf;
import fr.medievalships.core.TentType;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;

/**
 * 1.49.0 (équipe O3), the server bench: numbers only, no threshold (the CI is slow and noisy: what counts is this run's
 * windows against each other and the mod's own counters, {@link ServerPerf}). On ground of its own (x 24000): ten
 * caravans side by side on ten lanes of dirt path, at night (the lanterns lit, their light on the ground), the player
 * driving the first one (the horse following the road), two cows tied behind five of them, a villager aboard four; west
 * of them a square of battlefield decorations with the siege engines (those with a model in this build). Then, over
 * {@link #TICKS} ticks, at rest and rolling, each time with the paths of before 1.49.0 ({@link ServerPerf#legacy}) and
 * the current ones: the tick time, the memory the server thread allocates per tick, a caravan's tick, the time and calls
 * of each system, the synced values (changed on the server; packets, entries and bytes received by the client), the
 * packets the client receives per tick, the saves asked for and the light blocks set. Called from
 * {@link ShipClientGameTest} with the performance benchmark, in solo and on the dedicated server.
 */
final class ServerBenchGameTest {
	private static final int X = 24000, Z = 0;
	private static final int GROUND = -60, Y = GROUND + 1;
	private static final int LANES = 10, LANE_GAP = 8, LANE_LEN = 96;
	/** The square of decorations, west of the lanes: columns and rows of this pitch. */
	private static final int PLAZA_X0 = X - 84, PLAZA_Z0 = Z + 8, PITCH = 18, PLAZA_COLS = 4, PLAZA_ROWS = 5;
	private static final int WARM = 20, TICKS = 100;
	private static final double SPEED = 0.15;
	private static final String TAG = "o3bench";

	private ServerBenchGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static long allocated(long threadId) {
		try {
			var bean = (com.sun.management.ThreadMXBean) ManagementFactory.getThreadMXBean();
			if (!bean.isThreadAllocatedMemorySupported()) {
				return -1;
			}
			if (!bean.isThreadAllocatedMemoryEnabled()) {
				bean.setThreadAllocatedMemoryEnabled(true);
			}
			return bean.getThreadAllocatedBytes(threadId);
		} catch (Throwable t) {
			return -1;
		}
	}

	private static int laneX(int i) {
		return X + 4 + i * LANE_GAP;
	}

	/** One window: {mspt, alloc KB/tick, caravan tick µs, packets/tick (client), counters delta (server), counters delta (client)}. */
	private static Object[] window(ClientGameTestContext context, TestServerContext server, boolean legacy) {
		server.computeOnServer(srv -> {
			ServerPerf.legacy = legacy;
			return null;
		});
		context.waitTicks(WARM);
		long thread = server.computeOnServer(srv -> Thread.currentThread().threadId());
		long[] s0 = server.computeOnServer(srv -> ServerPerf.snapshot());
		long[] k0 = context.computeOnClient((MinecraftClient c) -> ServerPerf.snapshot());
		long[] c0 = server.computeOnServer(srv -> CaravanCollisions.stats(false));
		long a0 = allocated(thread);
		double packets = 0;
		for (int i = 0; i < TICKS / 10; i++) {
			context.waitTicks(10);
			packets += context.computeOnClient((MinecraftClient c) -> c.getNetworkHandler() == null ? 0f
					: c.getNetworkHandler().getConnection().getAveragePacketsReceived());
		}
		long a1 = allocated(thread);
		long[] c1 = server.computeOnServer(srv -> CaravanCollisions.stats(false));
		long[] s1 = server.computeOnServer(srv -> ServerPerf.snapshot());
		long[] k1 = context.computeOnClient((MinecraftClient c) -> ServerPerf.snapshot());
		double mspt = server.computeOnServer(srv -> {
			long[] times = srv.getTickTimes();
			double sum = 0;
			int n = Math.min(TICKS, times.length);
			for (int i = 0; i < n; i++) {
				sum += times[i];
			}
			return sum / n / 1e6;
		});
		long[] ds = new long[s0.length], dk = new long[k0.length];
		for (int i = 0; i < ds.length; i++) {
			ds[i] = s1[i] - s0[i];
			dk[i] = k1[i] - k0[i];
		}
		double caravanTicks = Math.max(1, c1[6] - c0[6]);
		double caravanUs = (c1[5] - c0[5]) / 1e3 / caravanTicks;
		return new Object[] {mspt, a0 < 0 || a1 < 0 ? -1.0 : (a1 - a0) / 1024.0 / TICKS, caravanUs, packets / (TICKS / 10), ds, dk, caravanTicks / TICKS};
	}

	private static String us(long[] d, int slot) {
		return String.format(Locale.ROOT, "%s %.1f µs (%.1f/t)", ServerPerf.NAMES[slot], d[slot] / 1e3 / TICKS, d[ServerPerf.COUNT + slot] / (double) TICKS);
	}

	private static String calls(long[] d, int slot) {
		return String.format(Locale.ROOT, "%s %.1f/t", ServerPerf.NAMES[slot], d[ServerPerf.COUNT + slot] / (double) TICKS);
	}

	private static void report(Consumer<String> log, String side, String what, Object[] w) {
		long[] s = (long[]) w[4], k = (long[]) w[5];
		double caravans = (Double) w[6];
		int c = ServerPerf.COUNT;
		log.accept(String.format(Locale.ROOT, "banc serveur [%s] %s: MSPT %.2f ms, %.0f KB/tick allocated on the server thread, a caravan's tick %.1f µs (%.1f caravans "
				+ "ticking), %.1f packets/tick received by the client", side, what, (Double) w[0], (Double) w[1], (Double) w[2], caravans, (Double) w[3]));
		log.accept(String.format(Locale.ROOT, "banc serveur [%s] %s: systems per tick (all caravans): %s, %s, %s, %s, %s, %s, %s, %s, %s", side, what,
				us(s, ServerPerf.MOTION), us(s, ServerPerf.ROAD_FOLLOW), us(s, ServerPerf.LIFE), us(s, ServerPerf.LANTERNS), us(s, ServerPerf.CARGO),
				us(s, ServerPerf.ROUTE), us(s, ServerPerf.JOURNAL), us(s, ServerPerf.SIEGE), us(s, ServerPerf.PLAYERS)));
		log.accept(String.format(Locale.ROOT, "banc serveur [%s] %s: world reads per tick: %s, %s, %s, %s, %s", side, what, calls(s, ServerPerf.GROUND),
				calls(s, ServerPerf.GROUND_MEMO), calls(s, ServerPerf.SOLID), calls(s, ServerPerf.ROAD_LOOKUPS), calls(s, ServerPerf.ROAD_READS)));
		double perCaravan = Math.max(1, caravans);
		log.accept(String.format(Locale.ROOT, "banc serveur [%s] %s: synced values: %.2f changed/tick on the server (%.3f per caravan); the client received %.2f "
				+ "packets, %.2f entries, %.1f bytes of metadata per tick (%.3f packets, %.1f bytes per caravan); %d saves asked (data), %d (blocks), %d light "
				+ "blocks set in %d ticks", side, what, s[c + ServerPerf.TRACKED_SET] / (double) TICKS, s[c + ServerPerf.TRACKED_SET] / (double) TICKS / perCaravan,
				k[c + ServerPerf.META_PACKETS] / (double) TICKS, k[c + ServerPerf.META_ENTRIES] / (double) TICKS, k[c + ServerPerf.META_BYTES] / (double) TICKS,
				k[c + ServerPerf.META_PACKETS] / (double) TICKS / perCaravan, k[c + ServerPerf.META_BYTES] / (double) TICKS / perCaravan,
				s[c + ServerPerf.DATA_DIRTY], s[c + ServerPerf.BE_DIRTY], s[c + ServerPerf.LIGHT_SETS], TICKS));
	}

	private static void compare(Consumer<String> log, String side, String what, Object[] before, Object[] after) {
		long[] b = (long[]) before[4], a = (long[]) after[4];
		int c = ServerPerf.COUNT;
		double mb = b[ServerPerf.MOTION] / 1e3 / TICKS, ma = a[ServerPerf.MOTION] / 1e3 / TICKS;
		double rb = b[ServerPerf.ROAD_FOLLOW] / 1e3 / TICKS, ra = a[ServerPerf.ROAD_FOLLOW] / 1e3 / TICKS;
		log.accept(String.format(Locale.ROOT, "banc serveur [%s] %s, before 1.49.0 -> 1.49.0: MSPT %.2f -> %.2f ms, %.0f -> %.0f KB/tick, a caravan's tick %.1f -> %.1f µs, "
				+ "motion %.1f -> %.1f µs/tick, road following %.1f -> %.1f µs/tick, boxes tested %.1f -> %.1f/t, ground read %.1f -> %.1f/t, road columns read "
				+ "%.1f -> %.1f/t", side, what, (Double) before[0], (Double) after[0], (Double) before[1], (Double) after[1], (Double) before[2], (Double) after[2], mb,
				ma, rb, ra, b[c + ServerPerf.SOLID] / (double) TICKS, a[c + ServerPerf.SOLID] / (double) TICKS, b[c + ServerPerf.GROUND] / (double) TICKS,
				a[c + ServerPerf.GROUND] / (double) TICKS, b[c + ServerPerf.ROAD_READS] / (double) TICKS, a[c + ServerPerf.ROAD_READS] / (double) TICKS));
	}

	static void run(ClientGameTestContext context, TestServerContext server, String side, BiConsumer<Boolean, String> check, Consumer<String> log) {
		long wall0 = System.currentTimeMillis();
		server.runCommand("ride @p dismount");
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(player(srv).getUuid(), "renvoi");
			return null;
		});
		server.runCommand("gamemode creative @a");
		server.runCommand(String.format(Locale.ROOT, "tp @p %d %d %d 0 30", X + 40, Y + 6, Z - 6));
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", PLAZA_X0 - 12, Z - 8, laneX(LANES - 1) + 8, Z + LANE_LEN + 8));
		context.waitTicks(40);
		JungleGameTest.platform(context, server, PLAZA_X0 - 10, Z - 6, laneX(LANES - 1) + 6, Z + LANE_LEN + 6);
		server.runCommand(String.format(Locale.ROOT, "kill @e[type=!minecraft:player,x=%d,y=%d,z=%d,dx=%d,dy=20,dz=%d]", PLAZA_X0 - 12, GROUND - 2, Z - 8,
				laneX(LANES - 1) + 20 - PLAZA_X0, LANE_LEN + 16));
		for (int i = 0; i < LANES; i++) {
			int x = laneX(i);
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:dirt_path", x - 1, GROUND, Z + 2, x + 1, GROUND, Z + LANE_LEN));
		}
		// the square of decorations and siege engines
		Set<TentType> decor = new LinkedHashSet<>();
		for (String k : new String[] {"trebuchet", "baliste", "tas_boulets"}) {
			decor.add(BatailleTypes.get(k));
		}
		decor.addAll(BatailleTypes.SIEGE);
		for (String k : BatailleTypes.FIRES) {
			decor.add(BatailleTypes.get(k));
		}
		for (TentType t : BatailleTypes.ALL) {
			if (decor.size() >= PLAZA_COLS * PLAZA_ROWS + 4) {
				break;
			}
			decor.add(t);
		}
		int before = server.computeOnServer(srv -> fr.medievalships.tent.TentCollisions.count(srv.getOverworld()));
		List<int[]> spots = new ArrayList<>();
		for (TentType t : decor) {
			if (t == null || !BatailleTypes.available(t) || spots.size() >= PLAZA_COLS * PLAZA_ROWS) {
				continue;
			}
			int col = spots.size() % PLAZA_COLS, row = spots.size() / PLAZA_COLS;
			int x = PLAZA_X0 + col * PITCH, z = PLAZA_Z0 + row * PITCH;
			server.runCommand(String.format(Locale.ROOT, "bataille place %s %d %d %d south", t.id(), x, Y, z));
			spots.add(new int[] {x, Y, z});
		}
		context.waitTicks(10);
		int placed = server.computeOnServer(srv -> fr.medievalships.tent.TentCollisions.count(srv.getOverworld())) - before;
		// the caravans, facing south (+Z), at the north end of their lanes
		List<CaravanType> types = CaravanType.ALL;
		int summoned = server.computeOnServer(srv -> {
			int n = 0;
			for (int i = 0; i < LANES; i++) {
				if (CaravanManager.summonAt(player(srv), types.get(i % types.size()), srv.getOverworld(), laneX(i) + 0.5, Y, Z + 14.5, 0f, true).ok()) {
					n++;
				}
			}
			return n;
		});
		context.waitTicks(20);
		// the cows tied behind, the villagers aboard, the player on the first one's driving seat
		int[] crew = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			List<CaravanEntity> row = new ArrayList<>();
			for (CaravanEntity c : CaravanManager.all()) {
				if (!c.isRemoved() && c.getX() > X - 4 && c.getX() < laneX(LANES - 1) + 4) {
					row.add(c);
				}
			}
			row.sort((a, b) -> Double.compare(a.getX(), b.getX()));
			int tied = 0, aboard = 0;
			for (int i = 1; i < row.size(); i++) {
				CaravanEntity c = row.get(i);
				if (i <= 5) {
					for (int k = 0; k < 2; k++) {
						MobEntity cow = EntityType.COW.create(w, SpawnReason.COMMAND);
						if (cow == null) {
							continue;
						}
						cow.setPersistent();
						cow.setSilent(true);
						cow.addCommandTag(TAG);
						double[] rear = c.pose().toWorld(k == 0 ? 0.8 : -0.8, 0, c.spec().bodyBounds()[2] - 2.0);
						cow.refreshPositionAndAngles(rear[0], c.getY(), rear[2], 0f, 0f);
						w.spawnEntity(cow);
						cow.attachLeash(c, true);
						if (cow.getLeashHolder() == c) {
							tied++;
						}
					}
				} else {
					MobEntity v = EntityType.VILLAGER.create(w, SpawnReason.COMMAND);
					if (v != null) {
						v.setPersistent();
						v.setSilent(true);
						v.addCommandTag(TAG);
						v.refreshPositionAndAngles(c.getX(), c.getY(), c.getZ(), 0f, 0f);
						w.spawnEntity(v);
						if (v.startRiding(c) && v.getVehicle() == c) {
							aboard++;
						}
					}
				}
			}
			boolean driving = !row.isEmpty() && CaravanApi.board(row.get(0), player(srv), CaravanSpec.DRIVER);
			return new int[] {row.size(), tied, aboard, driving ? 1 : 0};
		});
		server.runCommand("time set 18000");
		context.waitTicks(60);
		log.accept(String.format(Locale.ROOT, "banc serveur [%s]: %d caravans summoned (%d on the lanes), %d cows tied, %d villagers aboard, the player driving %s, %d "
				+ "decorations and siege engines placed (%d with a model tried), at night", side, summoned, crew[0], crew[1], crew[2], crew[3] == 1, placed,
				spots.size()));
		check.accept(crew[0] == LANES && crew[3] == 1, String.format(Locale.ROOT, "banc serveur [%s]: the ten caravans on their lanes and the player driving (%d, %s)",
				side, crew[0], crew[3] == 1));

		Object[] restOld = window(context, server, true), restNew = window(context, server, false);
		report(log, side, "at rest, as before 1.49.0", restOld);
		report(log, side, "at rest, 1.49.0", restNew);
		compare(log, side, "at rest", restOld, restNew);
		server.computeOnServer(srv -> {
			for (CaravanEntity c : CaravanManager.all()) {
				c.testRoll(SPEED, 2 * (WARM + TICKS) + 20);
			}
			return null;
		});
		context.waitTicks(10);
		Object[] rollOld = window(context, server, true), rollNew = window(context, server, false);
		report(log, side, "rolling, as before 1.49.0", rollOld);
		report(log, side, "rolling, 1.49.0", rollNew);
		compare(log, side, "rolling", rollOld, rollNew);
		boolean following = server.computeOnServer(srv -> {
			Entity v = player(srv).getVehicle();
			return v instanceof CaravanEntity c && c.followingRoad();
		});
		double rolled = server.computeOnServer(srv -> {
			double z = 0;
			int n = 0;
			for (CaravanEntity c : CaravanManager.all()) {
				z += c.getZ() - (Z + 14.5);
				n++;
			}
			return n == 0 ? 0 : z / n;
		});
		log.accept(String.format(Locale.ROOT, "banc serveur [%s]: the caravans rolled %.1f blocks on average, the driven one's horse following the road: %s", side,
				rolled, following));
		check.accept((Double) rollNew[2] > 0 && rolled > 5, String.format(Locale.ROOT, "banc serveur [%s]: the caravans rolled and their cost is measured (%.1f "
				+ "blocks, %.1f µs)", side, rolled, (Double) rollNew[2]));

		// ---- cleanup
		server.computeOnServer(srv -> {
			ServerPerf.legacy = false;
			for (CaravanEntity c : CaravanManager.all()) {
				c.testRoll(0, 0);
			}
			return null;
		});
		server.runCommand("ride @p dismount");
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(player(srv).getUuid(), "renvoi");
			return null;
		});
		server.runCommand("kill @e[tag=" + TAG + "]");
		server.runCommand("kill @e[type=minecraft:item]");
		for (int[] p : spots) {
			server.runCommand(String.format(Locale.ROOT, "bataille remove %d %d %d", p[0], p[1], p[2]));
		}
		server.runCommand("time set 6000");
		context.waitTicks(5);
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", PLAZA_X0 - 12, Z - 8, laneX(LANES - 1) + 8, Z + LANE_LEN + 8));
		log.accept(String.format(Locale.ROOT, "banc serveur [%s]: done in %.0f s", side, (System.currentTimeMillis() - wall0) / 1000.0));
	}
}
