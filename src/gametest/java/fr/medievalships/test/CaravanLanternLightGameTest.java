package fr.medievalships.test;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.block.BlockState;
import net.minecraft.block.LightBlock;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.registry.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.state.property.Properties;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.LightType;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.client.render.CaravanLifeView;
import fr.medievalships.core.caravan.CaravanLanterns;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the lanterns that light up by themselves and really light the ground (1.48.1, team F; part of the
 * scenario {@code caravanes}, on its platform, solo and dedicated server): a caravan parked without a driver lit at midnight
 * with its light blocks (block light of the ground along its sides at least 10, on the server and on the client), out at
 * noon with no light block left; summoned at night: lit at once; a thunderstorm, a roof; the windows out by day, lit at
 * night; the lights moving with it; never in place of a block, a cobweb, a snow layer; no observer fired; a player's block
 * put in a light's cell never touched; dismissed at night: no light block left; a light left as by a crash taken back.
 * Captures: {@code caravanes_22_lumiere_nuit_avant} (without the light blocks, as 1.48.0), {@code caravanes_22_lumiere_nuit_apres},
 * {@code caravanes_22_lumiere_nuit_corsaire}, {@code caravanes_22_eteintes_jour}. Called from {@link CaravanGameTest}.
 */
final class CaravanLanternLightGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;

	private CaravanLanternLightGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static CaravanEntity active(MinecraftServer srv) {
		return CaravanApi.active(player(srv).getUuid());
	}

	private static CaravanSettings cs() {
		return ConfigManager.server().caravanes;
	}

	private static String id(BlockState s) {
		return Registries.BLOCK.getId(s.getBlock()).toString();
	}

	/** The light blocks in a box about a point (the platform has none of its own). */
	private static List<BlockPos> lightsAbout(ServerWorld w, double x, double z, int r) {
		List<BlockPos> out = new ArrayList<>();
		int x0 = (int) Math.floor(x), z0 = (int) Math.floor(z);
		for (int dx = -r; dx <= r; dx++) {
			for (int dz = -r; dz <= r; dz++) {
				for (int y = Y - 1; y <= Y + 9; y++) {
					BlockPos p = new BlockPos(x0 + dx, y, z0 + dz);
					if ("minecraft:light".equals(id(w.getBlockState(p)))) {
						out.add(p);
					}
				}
			}
		}
		return out;
	}

	/** The block light of the ground beside the parked caravan: its left and right sides at its middle, front, rear (server). */
	private static int[] groundLight(ServerWorld w, CaravanEntity c) {
		double[][] at = {{2.4, 0.2, 0}, {-2.4, 0.2, 0}, {0, 0.2, 3.7}, {0, 0.2, -3.6}};
		int[] out = new int[at.length];
		for (int i = 0; i < at.length; i++) {
			double[] p = c.pose().toWorld(at[i][0], at[i][1], at[i][2]);
			out[i] = w.getLightLevel(LightType.BLOCK, BlockPos.ofFloored(p[0], p[1], p[2]));
		}
		return out;
	}

	private static String str(int[] a) {
		return java.util.Arrays.toString(a);
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final double cx = x0 + 8.5, cz = z0 + 18.5;
		boolean auto = cs().lanternsAuto, light = cs().lanternLight;
		int level = cs().lanternLightLevel;
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("weather clear");
		server.runCommand("time set 6000");
		server.computeOnServer(srv -> {
			cs().lanternsAuto = true;
			cs().lanternLight = true;
			cs().lanternLightLevel = 13;
			CaravanManager.dismiss(player(srv).getUuid(), "renvoi");
			return null;
		});
		context.waitTicks(5);
		// ---- a caravan parked without a driver, by day: out, no light block
		Integer id = server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
			return c == null ? null : c.getId();
		});
		check.accept(id != null, "caravanes 1.48.1: a royal caravan parked, nobody aboard");
		if (id == null) {
			return;
		}
		// summoned by day: out at once (no lit lanterns a second long, the first look made at its first tick)
		context.waitTicks(3);
		boolean outAtOnce = server.computeOnServer(srv -> !CaravanLanterns.outsideLit(active(srv).lightsPacked()));
		check.accept(outAtOnce, "caravanes 1.48.1: summoned by day, its lanterns are out at once");
		context.waitTicks(30);
		Object[] day = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return new Object[] {CaravanLanterns.outsideLit(c.lightsPacked()), c.testLanternLightCells().size(), lightsAbout(srv.getOverworld(), cx, cz, 12).size()};
		});
		check.accept(Boolean.FALSE.equals(day[0]) && Integer.valueOf(0).equals(day[1]) && Integer.valueOf(0).equals(day[2]),
				"caravanes 1.48.1: by day, out and no light block (" + day[1] + " held, " + day[2] + " about)");
		// its windows out by day (the client draws them so), the capture by day from beside, on foot
		long[] w0 = context.computeOnClient((MinecraftClient c) -> new long[] {CaravanLifeView.windowsOut, CaravanLifeView.windowsLit});
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = true;
			c.options.setPerspective(Perspective.FIRST_PERSON);
		});
		double[] view = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] e = c.pose().toWorld(6.5, 0, 5.0), t = c.pose().toWorld(0, 1.2, 0.2);
			return new double[] {e[0], c.getY() + 1.62, e[2], t[0], t[1], t[2]};
		});
		JungleGameTest.look(server, view[0], view[1], view[2], view[3], view[4], view[5]);
		context.waitTicks(25);
		long[] w1 = context.computeOnClient((MinecraftClient c) -> new long[] {CaravanLifeView.windowsOut, CaravanLifeView.windowsLit});
		check.accept(w1[0] > w0[0], "caravanes 1.48.1: by day its windows are drawn out (" + (w1[0] - w0[0]) + " frames)");
		shot.accept("caravanes_22_eteintes_jour");

		// ---- midnight, without the light blocks (as 1.48.0): lit, but nothing lit about it
		server.computeOnServer(srv -> {
			cs().lanternLight = false;
			return null;
		});
		server.runCommand("time set 18000");
		context.waitTicks(50);
		Object[] before = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return new Object[] {CaravanLanterns.outsideLit(c.lightsPacked()), c.testLanternLightCells().size(), groundLight(srv.getOverworld(), c)};
		});
		check.accept(Boolean.TRUE.equals(before[0]) && Integer.valueOf(0).equals(before[1]),
				"caravanes 1.48.1: midnight, parked without a driver: lit (lanternLight off: no light block)");
		long[] w2 = context.computeOnClient((MinecraftClient c) -> new long[] {CaravanLifeView.windowsOut, CaravanLifeView.windowsLit});
		context.waitTicks(10);
		shot.accept("caravanes_22_lumiere_nuit_avant");
		long[] w3 = context.computeOnClient((MinecraftClient c) -> new long[] {CaravanLifeView.windowsOut, CaravanLifeView.windowsLit});
		check.accept(w3[1] > w2[1], "caravanes 1.48.1: at night its windows are drawn lit (" + (w3[1] - w2[1]) + " frames)");

		// ---- midnight with the light blocks: the ground about it lit, on the server and on the client
		server.computeOnServer(srv -> {
			cs().lanternLight = true;
			return null;
		});
		context.waitTicks(40);
		Object[] after = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ServerWorld w = srv.getOverworld();
			List<BlockPos> cells = c.testLanternLightCells();
			int ok = 0;
			for (BlockPos p : cells) {
				BlockState s = w.getBlockState(p);
				ok += "minecraft:light".equals(id(s)) && s.get(LightBlock.LEVEL_15) == 13 ? 1 : 0;
			}
			return new Object[] {cells, ok, groundLight(w, c), lightsAbout(w, cx, cz, 12).size()};
		});
		@SuppressWarnings("unchecked")
		List<BlockPos> cells = (List<BlockPos>) after[0];
		int[] ground = (int[]) after[2];
		check.accept(cells.size() == 3 && Integer.valueOf(3).equals(after[1]) && Integer.valueOf(3).equals(after[3]),
				"caravanes 1.48.1: three light blocks of level 13 at its lanterns and its middle (" + cells + ", " + after[3] + " about)");
		check.accept(ground[0] >= 10 && ground[1] >= 10, "caravanes 1.48.1: the ground along its sides lit (block light left, right, front, rear "
				+ str(ground) + ", without: " + str((int[]) before[2]) + ")");
		int[] clientGround = context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			if (!(e instanceof CaravanEntity ce)) {
				return new int[] {-1, -1};
			}
			double[] l = ce.pose().toWorld(2.4, 0.2, 0), r = ce.pose().toWorld(-2.4, 0.2, 0);
			return new int[] {c.world.getLightLevel(LightType.BLOCK, BlockPos.ofFloored(l[0], l[1], l[2])),
					c.world.getLightLevel(LightType.BLOCK, BlockPos.ofFloored(r[0], r[1], r[2]))};
		});
		check.accept(clientGround[0] >= 10 && clientGround[1] >= 10, "caravanes 1.48.1: the client sees the ground lit too " + str(clientGround));
		JungleGameTest.look(server, view[0], view[1], view[2], view[3], view[4], view[5]);
		context.waitTicks(20);
		shot.accept("caravanes_22_lumiere_nuit_apres");

		// ---- no observer fired, no redstone: observers watching the light cells while the lights come and go
		server.computeOnServer(srv -> {
			cs().lanternLight = false;
			return null;
		});
		context.waitTicks(6);
		for (BlockPos p : cells) {
			server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:observer[facing=west]", p.getX() + 1, p.getY(), p.getZ()));
		}
		context.waitTicks(10);
		int fired = 0;
		server.computeOnServer(srv -> {
			cs().lanternLight = true;
			return null;
		});
		for (int t = 0; t < 24; t++) {
			if (t == 12) {
				server.computeOnServer(srv -> {
					cs().lanternLight = false;
					return null;
				});
			}
			context.waitTick();
			fired += server.computeOnServer(srv -> {
				int n = 0;
				for (BlockPos p : cells) {
					BlockState o = srv.getOverworld().getBlockState(p.east());
					n += "minecraft:observer".equals(id(o)) && o.get(Properties.POWERED) ? 1 : 0;
				}
				return n;
			});
		}
		check.accept(fired == 0, "caravanes 1.48.1: set and taken back, the lights fire no observer (" + fired + ")");
		for (BlockPos p : cells) {
			server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:air", p.getX() + 1, p.getY(), p.getZ()));
		}

		// ---- plain air only: a glass block in the middle light's cell, a cobweb above, a snow layer below: two above
		BlockPos mid = cells.get(cells.size() - 1);
		server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:glass", mid.getX(), mid.getY(), mid.getZ()));
		server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:cobweb", mid.getX(), mid.getY() + 1, mid.getZ()));
		server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:snow", mid.getX(), mid.getY() - 1, mid.getZ()));
		context.waitTicks(4);
		server.computeOnServer(srv -> {
			cs().lanternLight = true;
			return null;
		});
		context.waitTicks(10);
		Object[] air = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			return new Object[] {active(srv).testLanternLightCells().contains(mid.up(2)), id(w.getBlockState(mid)), id(w.getBlockState(mid.up())),
					id(w.getBlockState(mid.down())), id(w.getBlockState(mid.up(2)))};
		});
		check.accept(Boolean.TRUE.equals(air[0]) && "minecraft:glass".equals(air[1]) && "minecraft:cobweb".equals(air[2]) && "minecraft:snow".equals(air[3])
				&& "minecraft:light".equals(air[4]), "caravanes 1.48.1: never in place of a block, a cobweb, a snow layer: two above ("
						+ air[1] + ", " + air[2] + ", " + air[3] + ", " + air[4] + ")");
		// a player's block put in a light's cell: never touched (the light forgotten, set again above)
		BlockPos front = cells.get(0);
		server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:oak_planks", front.getX(), front.getY(), front.getZ()));
		context.waitTicks(50);
		server.computeOnServer(srv -> {
			cs().lanternLight = false;
			return null;
		});
		context.waitTicks(6);
		String[] kept = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			return new String[] {id(w.getBlockState(front)), id(w.getBlockState(mid)), id(w.getBlockState(mid.up())), id(w.getBlockState(mid.down())),
					id(w.getBlockState(mid.up(2))), String.valueOf(lightsAbout(w, cx, cz, 12).size())};
		});
		check.accept("minecraft:oak_planks".equals(kept[0]) && "minecraft:glass".equals(kept[1]) && "minecraft:cobweb".equals(kept[2])
				&& "minecraft:snow".equals(kept[3]) && "minecraft:air".equals(kept[4]) && "0".equals(kept[5]),
				"caravanes 1.48.1: the lights taken back, the blocks put there kept (" + String.join(", ", kept) + ")");
		for (BlockPos p : new BlockPos[] {front, mid, mid.up(), mid.down()}) {
			server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:air", p.getX(), p.getY(), p.getZ()));
		}
		server.computeOnServer(srv -> {
			cs().lanternLight = true;
			return null;
		});
		context.waitTicks(10);

		// ---- the lights follow it: rolled forward, they move, none left behind
		server.computeOnServer(srv -> {
			active(srv).testRoll(0.15, 40);
			return null;
		});
		context.waitTicks(60);
		Object[] moved = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			List<BlockPos> now = c.testLanternLightCells();
			int left = 0;
			for (BlockPos p : cells) {
				left += now.contains(p) || !"minecraft:light".equals(id(srv.getOverworld().getBlockState(p))) ? 0 : 1;
			}
			return new Object[] {now.size(), left, lightsAbout(srv.getOverworld(), c.getX(), c.getZ(), 14).size(), c.testLanternLightCounts()};
		});
		int[] counts = (int[]) moved[3];
		check.accept(Integer.valueOf(3).equals(moved[0]) && Integer.valueOf(0).equals(moved[1]) && Integer.valueOf(3).equals(moved[2]),
				"caravanes 1.48.1: rolled 6 blocks, its lights follow it, none left behind (" + moved[0] + " held, " + moved[1] + " left, " + moved[2]
						+ " about; set " + counts[1] + ", taken back " + counts[2] + ")");

		// ---- summoned at night: lit at once, its lights with it; a corsair beside for the capture
		Integer corsair = server.computeOnServer(srv -> {
			double[] at = active(srv).pose().toWorld(-9, 0, 0);
			CaravanManager.Result r = CaravanManager.summonAt(player(srv), CaravanType.CORSAIRE, srv.getOverworld(), at[0], Y, at[2], 0f, true);
			return r.ok() ? r.caravan().getId() : null;
		});
		context.waitTicks(3);
		Object[] atOnce = server.computeOnServer(srv -> {
			if (corsair == null || !(srv.getOverworld().getEntityById(corsair) instanceof CaravanEntity c)) {
				return new Object[] {false, -2L, 0};
			}
			return new Object[] {CaravanLanterns.outsideLit(c.lightsPacked()), c.lightsTime(), c.testLanternLightCells().size()};
		});
		check.accept(Boolean.TRUE.equals(atOnce[0]) && Long.valueOf(-1L).equals(atOnce[1]) && (Integer) atOnce[2] >= 1,
				"caravanes 1.48.1: summoned at night: lit at once, without waiting for the driver (" + atOnce[1] + ", " + atOnce[2] + " lights)");
		context.waitTicks(10);
		boolean clientLit = context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null || corsair == null ? null : c.world.getEntityById(corsair);
			return e instanceof CaravanEntity ce && CaravanLanterns.outsideLit(ce.lightsPacked());
		});
		check.accept(clientLit, "caravanes 1.48.1: the client that sees it come at night sees it lit");
		context.waitTicks(30);
		double[] cview = corsair == null ? null : server.computeOnServer(srv -> {
			if (!(srv.getOverworld().getEntityById(corsair) instanceof CaravanEntity c)) {
				return null;
			}
			double[] e = c.pose().toWorld(-6.5, 0, 5.0), t = c.pose().toWorld(0, 1.2, 0.2);
			return new double[] {e[0], c.getY() + 1.62, e[2], t[0], t[1], t[2]};
		});
		if (cview != null) {
			JungleGameTest.look(server, cview[0], cview[1], cview[2], cview[3], cview[4], cview[5]);
			context.waitTicks(20);
			shot.accept("caravanes_22_lumiere_nuit_corsaire");
		}

		// ---- noon: out, no light block left about either
		server.runCommand("time set 6000");
		context.waitTicks(50);
		Object[] noon = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return new Object[] {CaravanLanterns.outsideLit(c.lightsPacked()), lightsAbout(srv.getOverworld(), c.getX(), c.getZ(), 22).size()};
		});
		check.accept(Boolean.FALSE.equals(noon[0]) && Integer.valueOf(0).equals(noon[1]), "caravanes 1.48.1: noon: out, no light block left ("
				+ noon[1] + ")");

		// ---- a roof over it at noon: lit (dark under it), out again once it is gone
		double[] here = server.computeOnServer(srv -> new double[] {active(srv).getX(), active(srv).getZ()});
		int hx = (int) Math.floor(here[0]), hz = (int) Math.floor(here[1]);
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:stone", hx - 12, Y + 7, hz - 13, hx + 12, Y + 7, hz + 13));
		context.waitTicks(50);
		Object[] roof = server.computeOnServer(srv -> new Object[] {CaravanLanterns.outsideLit(active(srv).lightsPacked()),
				active(srv).testLanternLightCells().size()});
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:air", hx - 12, Y + 7, hz - 13, hx + 12, Y + 7, hz + 13));
		context.waitTicks(50);
		boolean roofOff = server.computeOnServer(srv -> !CaravanLanterns.outsideLit(active(srv).lightsPacked())
				&& active(srv).testLanternLightCells().isEmpty());
		check.accept(Boolean.TRUE.equals(roof[0]) && (Integer) roof[1] >= 1 && roofOff, "caravanes 1.48.1: under a roof at noon: lit with its lights ("
				+ roof[1] + "); the roof gone: out");

		// ---- a thunderstorm at noon: lit; clear again: out
		server.runCommand("weather thunder");
		context.waitTicks(160);
		boolean storm = server.computeOnServer(srv -> CaravanLanterns.outsideLit(active(srv).lightsPacked()));
		server.runCommand("weather clear");
		context.waitTicks(160);
		boolean cleared = server.computeOnServer(srv -> !CaravanLanterns.outsideLit(active(srv).lightsPacked()));
		check.accept(storm && cleared, "caravanes 1.48.1: a thunderstorm at noon lights them, clear weather puts them out (" + storm + ", " + cleared + ")");

		// ---- dismissed at night: no light block left
		server.runCommand("time set 18000");
		context.waitTicks(50);
		int litBefore = server.computeOnServer(srv -> active(srv).testLanternLightCells().size());
		double[] last = server.computeOnServer(srv -> new double[] {active(srv).getX(), active(srv).getZ()});
		server.computeOnServer(srv -> CaravanManager.dismiss(player(srv).getUuid(), "renvoi"));
		context.waitTicks(5);
		int[] gone = server.computeOnServer(srv -> new int[] {lightsAbout(srv.getOverworld(), last[0], last[1], 22).size(),
				CaravanEntity.testLightLedger(srv)[0]});
		check.accept(litBefore >= 1 && gone[0] == 0 && gone[1] == 0, "caravanes 1.48.1: dismissed at night (" + litBefore
				+ " lights): no light block left, none saved (" + gone[0] + ", " + gone[1] + ")");

		// ---- the safety net: a light left as by a crash, taken back once its chunk is loaded (here at once)
		BlockPos orphan = BlockPos.ofFloored(cx + 20, Y + 2, cz);
		boolean set = server.computeOnServer(srv -> CaravanEntity.testOrphanLight(srv.getOverworld(), orphan, 13));
		int cleaned0 = server.computeOnServer(srv -> CaravanEntity.testLightLedger(srv)[1]);
		context.waitTicks(90);
		Object[] net = server.computeOnServer(srv -> new Object[] {id(srv.getOverworld().getBlockState(orphan)), CaravanEntity.testLightLedger(srv)});
		int[] ledger = (int[]) net[1];
		check.accept(set && "minecraft:air".equals(net[0]) && ledger[0] == 0 && ledger[1] > cleaned0,
				"caravanes 1.48.1: a light block left by a crash is taken back by the cleanup (" + net[0] + ", " + ledger[0] + " saved)");

		// ---- clean up
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		server.computeOnServer(srv -> {
			cs().lanternsAuto = auto;
			cs().lanternLight = light;
			cs().lanternLightLevel = level;
			return null;
		});
		server.runCommand("weather clear");
		server.runCommand("time set 6000");
		log.accept("caravanes 1.48.1: the lanterns' light done (ground " + str(ground) + ", " + counts[1] + " set, " + counts[2] + " taken back)");
	}
}
