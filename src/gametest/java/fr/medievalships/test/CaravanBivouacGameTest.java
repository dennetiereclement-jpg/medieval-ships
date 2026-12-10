package fr.medievalships.test;

import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.CampfireBlock;
import net.minecraft.block.entity.CampfireBlockEntity;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.entity.ItemEntity;
import net.minecraft.inventory.SimpleInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.LightType;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanBivouac;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanTrunk;
import fr.medievalships.caravan.CaravanWhistle;
import fr.medievalships.client.render.CaravanCampView;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCamp;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseCare;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the caravan's camp (1.49.0, équipe B; part of the scenario {@code caravanes}, on a grass strip of its
 * own beside the platform, solo and dedicated server): pitched by the real Shift + right click on the horse at a stop (the
 * trunk not opened); the horse out of the shafts, on its lead about its stake, grazing (and drinking at the pool); the
 * awning open (drawn by the client); a real campfire lit in front of it (its light, the clients see it), protected from
 * breaking; food cooked on it; the owner's empty hand on the fire seats him by it (not driving: no pilot view); a click on
 * the inside at night lies him down (the night skipped as in a bed), by day a seat inside; the caravan never moved; folded by
 * the real click on the bench (the food left on the fire into the trunk, the horse back in the shafts, no block left); by
 * the whistle, by {@code /caravane camp}, by going far away, dismissed while it camps (nothing left); a fire left as by a
 * crash taken back. Captures: {@code caravanes_149_b_camp_jour}, {@code caravanes_149_b_auvent}, {@code caravanes_149_b_camp_nuit},
 * {@code caravanes_149_b_feu_nuit}, {@code caravanes_149_b_assis_feu}, {@code caravanes_149_b_repli}. Called from
 * {@link CaravanGameTest}.
 */
final class CaravanBivouacGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;

	private CaravanBivouacGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	@Nullable
	private static CaravanEntity active(MinecraftServer srv) {
		return CaravanApi.active(player(srv).getUuid());
	}

	private static CaravanSettings cs() {
		return ConfigManager.server().caravanes;
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.2f", v);
	}

	/** The camp's phase as the server has it (-1: no caravan). */
	private static int phase(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? -1 : c.bivouac149().state(c).phase();
		});
	}

	/** Waits until the camp has a phase (at most {@code max} ticks, by 5); true when it came. */
	private static boolean waitPhase(ClientGameTestContext context, TestServerContext server, int want, int max) {
		for (int t = 0; t < max; t += 5) {
			if (phase(server) == want) {
				return true;
			}
			context.waitTicks(5);
		}
		return phase(server) == want;
	}

	/** The campfires in a box about a point (the strip has none of its own). */
	private static int campfiresAbout(ServerWorld w, double x, double z, int r) {
		int n = 0;
		int x0 = (int) Math.floor(x), z0 = (int) Math.floor(z);
		for (int dx = -r; dx <= r; dx++) {
			for (int dz = -r; dz <= r; dz++) {
				for (int y = Y - 3; y <= Y + 4; y++) {
					if (w.getBlockState(new BlockPos(x0 + dx, y, z0 + dz)).getBlock() instanceof CampfireBlock) {
						n++;
					}
				}
			}
		}
		return n;
	}

	/** The horse's body box's middle (world). */
	private static double[] horseMiddle(CaravanEntity c) {
		CaravanHull.OBox horse = null;
		double vol = -1;
		for (CaravanHull.OBox b : c.solidBoxes()) {
			if (!b.body()) {
				double v = Math.abs((b.x2() - b.x1()) * (b.y2() - b.y1()) * (b.z2() - b.z1()));
				if (v > vol) {
					vol = v;
					horse = b;
				}
			}
		}
		if (horse == null) {
			double[] h = c.horseWorldXZ();
			return new double[] {h[0], c.getY() + 1.2, h[1]};
		}
		ShipPose p = horse.pose();
		return p.toWorld((horse.x1() + horse.x2()) / 2, (horse.y1() + horse.y2()) / 2, (horse.z1() + horse.z2()) / 2);
	}

	/** An eye beside the horse (its left) whose look lands on the horse rather than on the body: {eye, target}, null when none. */
	@Nullable
	private static double[] horseAim(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			List<CaravanHull.OBox> boxes = c.solidBoxes();
			double[] mid = horseMiddle(c);
			double yaw = Math.toRadians(c.horseYaw(1f));
			double fx = -Math.sin(yaw), fz = Math.cos(yaw), lx = fz, lz = -fx;
			double ey = c.getY() + 1.62;
			for (double back : new double[] {0.0, 0.4, -0.4, 0.8}) {
				for (double d : new double[] {1.7, 1.9, 2.1, 2.4}) {
					double ex = mid[0] + lx * d - fx * back, ez = mid[2] + lz * d - fz * back;
					double dx = mid[0] - ex, dy = mid[1] - ey, dz = mid[2] - ez;
					if (Math.sqrt(dx * dx + dy * dy + dz * dz) < 2.7 && HorseCare.looksAtHorse(boxes, ex, ey, ez, dx, dy, dz, HorseCare.REACH)) {
						return new double[] {ex, ey, ez, mid[0], mid[1], mid[2]};
					}
				}
			}
			return null;
		});
	}

	/** Looks from a point to another of the caravan's frame (as a spectator, held in the air), waits, captures; back in creative. */
	private static void view(ClientGameTestContext context, TestServerContext server, Consumer<String> shot, String name, double ex, double ey, double ez,
			double tx, double ty, double tz, int wait) {
		server.runCommand("gamemode spectator @a");
		double[] v = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			double[] e = c.pose().toWorld(ex, ey, ez), t = c.pose().toWorld(tx, ty, tz);
			return new double[] {e[0], e[1], e[2], t[0], t[1], t[2]};
		});
		if (v == null) {
			server.runCommand("gamemode creative @a");
			return;
		}
		JungleGameTest.look(server, v[0], v[1], v[2], v[3], v[4], v[5]);
		context.waitTicks(wait);
		shot.accept(name);
		server.runCommand("gamemode creative @a");
		context.waitTicks(2);
	}

	/** The real right click on a point of the caravan's frame, from an eye of its frame (on foot). */
	private static void click(ClientGameTestContext context, TestServerContext server, double ex, double ey, double ez, double tx, double ty, double tz,
			boolean sneak) {
		double[] v = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			double[] e = c.pose().toWorld(ex, ey, ez), t = c.pose().toWorld(tx, ty, tz);
			return new double[] {e[0], e[1], e[2], t[0], t[1], t[2]};
		});
		if (v == null) {
			return;
		}
		JungleGameTest.look(server, v[0], v[1], v[2], v[3], v[4], v[5]);
		context.waitTicks(12);
		press(context, sneak);
	}

	private static void press(ClientGameTestContext context, boolean sneak) {
		if (sneak) {
			context.getInput().holdKey(o -> o.sneakKey);
			context.waitTicks(5);
		}
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(8);
		if (sneak) {
			context.getInput().releaseKey(o -> o.sneakKey);
			context.waitTicks(5);
		}
	}

	/** Pitches camp with {@code /caravane camp} as the player; true when it stands. */
	private static boolean pitchByCommand(ClientGameTestContext context, TestServerContext server) {
		server.runCommand("execute as @p run caravane camp");
		context.waitTicks(3);
		return phase(server) == CaravanCamp.PITCHING || phase(server) == CaravanCamp.UP;
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final int sx0 = x0 + 210, sx1 = x0 + 250, sz0 = z0 + 120, sz1 = z0 + 160;
		final double cx = sx0 + 20.5, cz = sz0 + 18.5;
		server.runCommand("ride @p dismount");
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("weather clear");
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", sx0, sz0, sx1, sz1));
		JungleGameTest.tp(server, cx + 6, Y + 10, cz, 90, 30);
		context.waitTicks(20);
		JungleGameTest.platform(context, server, sx0, sz0, sx1, sz1);
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d grass_block", sx0 + 2, GROUND, sz0 + 2, sx1 - 2, GROUND, sz1 - 2));
		server.runCommand("kill @e[type=minecraft:item]");
		context.runOnClient((MinecraftClient c) -> {
			c.options.setPerspective(Perspective.FIRST_PERSON);
			c.options.hudHidden = true;
		});
		check.accept(cs().camp && cs().campFire && cs().campSleep, "caravanes 1.49 (B): the camp's settings on by default (camp, campFire, campSleep)");
		int[] n0 = server.computeOnServer(srv -> CaravanBivouac.testCounters());

		// ---- a royal caravan at a stop, a pool on its right by the front (the horse may drink)
		Integer id = server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
			return c == null ? null : c.getId();
		});
		check.accept(id != null, "caravanes 1.49 (B): a royal caravan at a stop on the grass");
		if (id == null) {
			return;
		}
		server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			for (double[] p : new double[][] {{-6.0, 3.6}, {-7.0, 3.6}, {-6.0, 4.6}, {-7.0, 4.6}}) {
				double[] w = c.pose().toWorld(p[0], 0, p[1]);
				srv.getOverworld().setBlockState(BlockPos.ofFloored(w[0], GROUND, w[2]), Blocks.WATER.getDefaultState());
			}
			return null;
		});
		context.waitTicks(10);
		double[] start = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return new double[] {c.getX(), c.getY(), c.getZ(), c.getYaw()};
		});

		// ---- pitched by the real Shift + right click on the horse (empty hand)
		server.runCommand("clear @a");
		double[] aim = horseAim(server);
		check.accept(aim != null, "caravanes 1.49 (B): a place beside the horse to click it");
		if (aim != null) {
			JungleGameTest.look(server, aim[0], aim[1], aim[2], aim[3], aim[4], aim[5]);
			context.waitTicks(12);
			press(context, true);
		}
		boolean trunk = context.computeOnClient((MinecraftClient c) -> {
			boolean open = c.currentScreen != null;
			if (open && c.player != null) {
				c.player.closeHandledScreen();
			}
			return open;
		});
		int ph = phase(server);
		if (ph != CaravanCamp.PITCHING && ph != CaravanCamp.UP) {
			log.accept("caravanes 1.49 (B): the click did not pitch camp (phase " + ph + ", trunk " + trunk + "): /caravane camp instead");
			pitchByCommand(context, server);
		}
		check.accept(ph == CaravanCamp.PITCHING || ph == CaravanCamp.UP, "caravanes 1.49 (B): Shift + right click on the horse pitches camp (phase " + ph + ")");
		check.accept(!trunk, "caravanes 1.49 (B): the click on the horse did not open the trunk");
		context.waitTicks(20);
		view(context, server, shot, "caravanes_149_b_montage", 8.5, 3.0, 7.5, 1.5, 1.3, 0.5, 5);
		boolean up = waitPhase(context, server, CaravanCamp.UP, 120);
		check.accept(up, "caravanes 1.49 (B): the camp stands after its pitching (" + phase(server) + ")");

		// ---- the horse out on its lead, the awning open, the fire lit
		context.waitTicks(60);
		Object[] camp = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			CaravanBivouac b = c.bivouac149();
			CaravanCamp.State s = b.state(c);
			CaravanCamp.Layout l = b.layout(c, s.side());
			double[] h = b.testHorse();
			double fromStake = h == null ? -1 : Math.hypot(h[0] - l.stakeX(), h[2] - l.stakeZ());
			double[] harness = CaravanMotion.horseLocal(c.spec(), c.harnessArticulation149(1f));
			double fromShafts = h == null ? -1 : Math.hypot(h[0] - harness[0], h[2] - harness[1]);
			boolean clear = h != null && !l.inShafts(h[0], h[2], 0) && !l.inBody(h[0], h[2], 0.2);
			BlockPos fire = b.testFire();
			ServerWorld w = srv.getOverworld();
			BlockState fs = fire == null ? null : w.getBlockState(fire);
			boolean lit = fs != null && fs.isOf(Blocks.CAMPFIRE) && fs.get(CampfireBlock.LIT);
			int light = fire == null ? 0 : w.getLightLevel(LightType.BLOCK, fire.up());
			double[] fl = fire == null ? null : c.pose().toLocal(fire.getX() + 0.5, fire.getY(), fire.getZ() + 0.5);
			boolean fireClear = fl != null && !l.inBody(fl[0], fl[2], 0.5) && !l.underAwning(fl[0], fl[2], 0.2);
			return new Object[] {b.testStage(), fromStake, fromShafts, clear, fire, lit, light, CaravanBivouac.testSavedFires(srv), fireClear, s.side(),
					c.isDriver(player(srv))};
		});
		check.accept(Integer.valueOf(CaravanBivouac.FREE).equals(camp[0]) && (Boolean) camp[3],
				"caravanes 1.49 (B): the horse is out of the shafts, free on its lead (stage " + camp[0] + ", clear of the shafts and the body " + camp[3] + ")");
		check.accept((Double) camp[1] >= 0 && (Double) camp[1] <= CaravanCamp.LEAD + 0.6 && (Double) camp[2] > 2.0,
				"caravanes 1.49 (B): the horse within its lead of the stake (" + f((Double) camp[1]) + " blocks), away from the shafts (" + f((Double) camp[2]) + ")");
		check.accept(camp[4] != null && Boolean.TRUE.equals(camp[5]), "caravanes 1.49 (B): a real campfire lit in front of the awning (" + camp[4] + ")");
		check.accept((Integer) camp[6] >= 13, "caravanes 1.49 (B): the fire lights the ground about it (block light " + camp[6] + ")");
		check.accept(Integer.valueOf(1).equals(camp[7]) && Boolean.TRUE.equals(camp[8]),
				"caravanes 1.49 (B): the fire is saved in the caravans' data, away from the body and the awning (" + camp[7] + " saved)");
		BlockPos fire = (BlockPos) camp[4];
		// what the client sees: the camp, the horse out, the awning drawn, the fire
		int drawn0 = context.computeOnClient((MinecraftClient c) -> CaravanCampView.drawn);
		context.waitTicks(10);
		Object[] client = context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			if (!(e instanceof CaravanEntity ce)) {
				return new Object[] {false, false, -1, false};
			}
			CaravanCamp.State s = ce.bivouac149().state(ce);
			boolean fireSeen = fire != null && c.world.getBlockState(fire).isOf(Blocks.CAMPFIRE);
			return new Object[] {ce.bivouac149().horseOut(ce), fireSeen, s.phase(), CaravanCampView.drawn};
		});
		check.accept(Boolean.TRUE.equals(client[0]) && Integer.valueOf(CaravanCamp.UP).equals(client[2]),
				"caravanes 1.49 (B): the client sees the camp up and the horse out (" + client[0] + ", phase " + client[2] + ")");
		check.accept((Integer) client[3] > drawn0, "caravanes 1.49 (B): the client draws the awning and the lead (" + ((Integer) client[3] - drawn0) + " frames)");
		check.accept(Boolean.TRUE.equals(client[1]), "caravanes 1.49 (B): the client sees the campfire");
		// nobody can break it
		boolean broke = fire != null && server.computeOnServer(srv -> player(srv).interactionManager.tryBreakBlock(fire));
		boolean still = fire != null && server.computeOnServer(srv -> srv.getOverworld().getBlockState(fire).isOf(Blocks.CAMPFIRE));
		check.accept(!broke && still, "caravanes 1.49 (B): the camp's fire cannot be broken (" + broke + ", still there " + still + ")");
		// the captures by day: the whole camp, the awning from under its edge
		view(context, server, shot, "caravanes_149_b_camp_jour", 9.5, 3.4, 8.0, 1.8, 1.2, 0.0, 30);
		view(context, server, shot, "caravanes_149_b_auvent", 7.6, 1.9, -3.8, 2.4, 1.9, 0.2, 20);

		// ---- food on the fire (as a player puts it): cooking
		int onFire = fire == null ? 0 : server.computeOnServer(srv -> {
			if (!(srv.getOverworld().getBlockEntity(fire) instanceof CampfireBlockEntity be)) {
				return 0;
			}
			int k = 0;
			k += be.addItem(srv.getOverworld(), player(srv), new ItemStack(Items.BEEF)) ? 1 : 0;
			k += be.addItem(srv.getOverworld(), player(srv), new ItemStack(Items.COD)) ? 1 : 0;
			return k;
		});
		check.accept(onFire == 2, "caravanes 1.49 (B): food goes on the camp's fire (" + onFire + " of 2)");
		long cookStart = server.computeOnServer(srv -> srv.getOverworld().getTime());

		// ---- the horse's life while it cooks: grazing, drinking (looked at every second for 20 seconds)
		boolean grazed = false, drank = false, movedAway = false;
		double worstLead = 0;
		for (int i = 0; i < 20; i++) {
			context.waitTicks(20);
			double[] h = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				double[] hh = c.bivouac149().testHorse();
				CaravanCamp.Layout l = c.bivouac149().layout(c, c.bivouac149().state(c).side());
				return hh == null ? new double[] {-1, -1} : new double[] {hh[4], Math.hypot(hh[0] - l.stakeX(), hh[2] - l.stakeZ())};
			});
			grazed |= h[0] == CaravanCamp.GRAZE;
			drank |= h[0] == CaravanCamp.DRINK;
			movedAway |= h[0] == CaravanCamp.WALK;
			worstLead = Math.max(worstLead, h[1]);
		}
		log.accept("caravanes 1.49 (B): the horse grazed " + grazed + ", drank " + drank + ", walked " + movedAway + ", at most " + f(worstLead)
				+ " blocks from its stake");
		check.accept(grazed || drank, "caravanes 1.49 (B): the horse grazes (or drinks) at the camp (" + grazed + ", " + drank + ")");
		check.accept(worstLead <= CaravanCamp.LEAD + 0.6, "caravanes 1.49 (B): it never goes beyond its lead (" + f(worstLead) + " blocks)");

		// ---- the cooking done (30 seconds a food), before the night: the cooked food comes off the fire, nobody by it to take it
		long cooked = server.computeOnServer(srv -> srv.getOverworld().getTime()) - cookStart;
		if (cooked < 640) {
			context.waitTicks((int) (640 - cooked));
		}
		Object[] cook = fire == null ? new Object[] {0, 0, 0, 0, 0, 0, ""} : server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			int near = 0, farther = 0;
			StringBuilder where = new StringBuilder();
			for (ItemEntity it : w.getEntitiesByClass(ItemEntity.class, new Box(fire).expand(24), e -> true)) {
				if (it.getStack().isOf(Items.COOKED_BEEF) || it.getStack().isOf(Items.COOKED_COD)) {
					boolean close = it.getBoundingBox().intersects(new Box(fire).expand(3));
					near += close ? it.getStack().getCount() : 0;
					farther += close ? 0 : it.getStack().getCount();
					where.append(String.format(Locale.ROOT, " %s@%.1f,%.1f,%.1f", it.getStack().getItem(), it.getX() - fire.getX() - 0.5,
							it.getY() - fire.getY(), it.getZ() - fire.getZ() - 0.5));
				}
			}
			int carried = player(srv).getInventory().count(Items.COOKED_BEEF) + player(srv).getInventory().count(Items.COOKED_COD);
			SimpleInventory chest = CaravanTrunk.of(srv, player(srv).getUuid());
			int stowed = chest.count(Items.COOKED_BEEF) + chest.count(Items.COOKED_COD);
			int raw = w.getBlockEntity(fire) instanceof CampfireBlockEntity be ? (int) be.getItemsBeingCooked().stream().filter(s -> !s.isEmpty()).count() : -1;
			return new Object[] {near + farther + carried, raw, near, farther, carried, stowed, where.toString()};
		});
		log.accept("caravanes 1.49 (B): cooked by the fire " + cook[2] + ", farther " + cook[3] + ", carried " + cook[4] + ", in the trunk " + cook[5] + ","
				+ cook[6]);
		check.accept(Integer.valueOf(2).equals(cook[0]) && Integer.valueOf(0).equals(cook[1]),
				"caravanes 1.49 (B): the fire cooks the food (" + cook[0] + " cooked, " + cook[1] + " still on it)");
		server.runCommand("kill @e[type=minecraft:item]");
		server.runCommand("clear @a"); // what he picked up would fill the hand the fire wants empty

		// ---- the night: the captures, the cocher by the fire, the night in the caravan
		server.runCommand("time set 18000");
		context.waitTicks(40);
		view(context, server, shot, "caravanes_149_b_camp_nuit", 10.0, 3.0, 6.5, 2.0, 1.2, -0.3, 30);
		if (fire != null) {
			double[] fl = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				return c.pose().toLocal(fire.getX() + 0.5, fire.getY() + 0.3, fire.getZ() + 0.5);
			});
			view(context, server, shot, "caravanes_149_b_feu_nuit", fl[0] + 2.6, 1.9, fl[2] + 2.8, fl[0] - 1.8, 1.0, fl[2] - 1.2, 20);
			// the owner's empty hand on the fire: he sits by it, not driving
			click(context, server, fl[0] + 1.6, 1.62, fl[2] + 1.6, fl[0], fl[1] - 0.1, fl[2], false);
			context.waitTicks(10);
			Object[] seated = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				ServerPlayerEntity p = player(srv);
				CaravanSpec.Seat seat = c.bivouac149().fireSeat(c);
				double[] w = c.pose().toWorld(seat.x(), seat.y(), seat.z());
				double off = Math.hypot(p.getX() - w[0], p.getZ() - w[2]);
				return new Object[] {p.getVehicle() == c, c.bivouac149().cocherAtFire(c), c.isDriver(p), off};
			});
			Object[] cseated = context.computeOnClient((MinecraftClient c) -> {
				Entity e = c.world == null ? null : c.world.getEntityById(id);
				return e instanceof CaravanEntity ce && c.player != null ? new Object[] {ce.isDriver(c.player), c.player.getVehicle() == ce}
						: new Object[] {true, false};
			});
			check.accept(Boolean.TRUE.equals(seated[0]) && Boolean.TRUE.equals(seated[1]) && (Double) seated[3] < 0.6,
					"caravanes 1.49 (B): a right click on the fire seats the owner by it (aboard " + seated[0] + ", cocher at the fire " + seated[1] + ", "
							+ f((Double) seated[3]) + " from the log)");
			check.accept(Boolean.FALSE.equals(seated[2]) && Boolean.FALSE.equals(cseated[0]) && Boolean.TRUE.equals(cseated[1]),
					"caravanes 1.49 (B): sitting by the fire he does not drive (no pilot view: server " + seated[2] + ", client " + cseated[0] + ")");
			context.waitTicks(10);
			context.runOnClient((MinecraftClient c) -> {
				if (c.player != null) {
					double dx = fire.getX() + 0.5 - c.player.getX(), dz = fire.getZ() + 0.5 - c.player.getZ();
					float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz)) + 30f; // the fire a little aside, not hidden behind him
					c.player.setYaw(yaw);
					c.player.setHeadYaw(yaw);
					c.player.setPitch(28f);
				}
				c.options.setPerspective(Perspective.THIRD_PERSON_BACK);
			});
			context.waitTicks(10);
			shot.accept("caravanes_149_b_assis_feu");
			context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
			int stayed = phase(server);
			check.accept(stayed == CaravanCamp.UP, "caravanes 1.49 (B): the camp stands while he sits by the fire (" + stayed + ")");
			// Shift: he gets up beside his log
			context.getInput().holdKey(o -> o.sneakKey);
			context.waitTicks(6);
			context.getInput().releaseKey(o -> o.sneakKey);
			context.waitTicks(10);
			boolean standing = server.computeOnServer(srv -> !player(srv).hasVehicle() && !active(srv).bivouac149().cocherAtFire(active(srv)));
			check.accept(standing, "caravanes 1.49 (B): Shift gets him up from the fire");
		}
		// a click on the inside at night: he lies down in it (the day's cycle on meanwhile: the night skipped is seen)
		server.runCommand("gamerule advance_time true");
		server.runCommand("gamerule doDaylightCycle true");
		double[] b = server.computeOnServer(srv -> active(srv).spec().bodyBounds());
		double midZ = (b[2] + b[5]) / 2;
		click(context, server, b[3] + 2.0, 1.62, midZ - 0.6, b[3] - 0.2, 0.9 + 0.6, midZ - 0.6, false);
		context.waitTicks(10);
		Object[] sleep = server.computeOnServer(srv -> new Object[] {player(srv).isSleeping(), CaravanBivouac.testCounters()[5],
				srv.getOverworld().getTimeOfDay() % 24000});
		boolean clientSleeps = context.computeOnClient((MinecraftClient c) -> c.player != null && c.player.isSleeping());
		check.accept(Boolean.TRUE.equals(sleep[0]) && (Integer) sleep[1] > n0[5] && clientSleeps,
				"caravanes 1.49 (B): at night a click on the inside lies him down in it (server " + sleep[0] + ", client " + clientSleeps + ")");
		if (Boolean.TRUE.equals(sleep[0])) {
			context.runOnClient((MinecraftClient c) -> c.inGameHud.getChatHud().clear(false));
			context.waitTicks(30);
			shot.accept("caravanes_149_b_couche");
			boolean stillLying = server.computeOnServer(srv -> player(srv).isSleeping());
			check.accept(stillLying, "caravanes 1.49 (B): he stays lying (not shoved out of the body)");
			// as in a bed: alone in the world, the night passes once he has slept long enough (or he wakes when it does)
			boolean woke = false;
			for (int i = 0; i < 20 && !woke; i++) {
				context.waitTicks(10);
				woke = server.computeOnServer(srv -> !player(srv).isSleeping());
			}
			Object[] after = server.computeOnServer(srv -> {
				ServerPlayerEntity p = player(srv);
				CaravanEntity c = active(srv);
				boolean inside = CaravanHull.overlaps(c.solidBoxes(), p.getX(), p.getY(), p.getZ(), p.getWidth() / 2, p.getHeight());
				return new Object[] {srv.getOverworld().getTimeOfDay() % 24000, inside};
			});
			log.accept("caravanes 1.49 (B): time of day before " + sleep[2] + ", after " + after[0]);
			// the day's cycle on: the morning; off (neither rule known), the time stays but the sleepers are woken all the same
			long t = (Long) after[0];
			check.accept(woke && (t < 12000 || t == (Long) sleep[2]), "caravanes 1.49 (B): the night is skipped as in a bed (woke " + woke + ", time "
					+ sleep[2] + " -> " + t + ")");
			check.accept(Boolean.FALSE.equals(after[1]), "caravanes 1.49 (B): he wakes standing beside the body, not inside it");
		}
		server.runCommand("gamerule advance_time false");
		server.runCommand("gamerule doDaylightCycle false");
		server.runCommand("time set 6000");
		context.waitTicks(10);

		// ---- by day a click on the inside: a seat inside (the camp stands)
		click(context, server, b[3] + 2.0, 1.62, midZ - 0.6, b[3] - 0.2, 1.5, midZ - 0.6, false);
		context.waitTicks(10);
		Object[] seat = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return new Object[] {c.seatOf(player(srv)), c.bivouac149().state(c).phase()};
		});
		check.accept((Integer) seat[0] > CaravanSpec.DRIVER && Integer.valueOf(CaravanCamp.UP).equals(seat[1]),
				"caravanes 1.49 (B): by day a click on the inside gives a seat inside, the camp stands (seat " + seat[0] + ", phase " + seat[1] + ")");
		context.getInput().holdKey(o -> o.sneakKey);
		context.waitTicks(6);
		context.getInput().releaseKey(o -> o.sneakKey);
		context.waitTicks(10);

		double[] moved = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return new double[] {Math.hypot(c.getX() - start[0], c.getZ() - start[2]), Math.abs(ShipPose.wrapDegrees(c.getYaw() - start[3]))};
		});
		check.accept(moved[0] < 0.01 && moved[1] < 0.1, "caravanes 1.49 (B): the caravan has not moved while it camps (" + f(moved[0]) + " blocks, "
				+ f(moved[1]) + " degrees)");

		// ---- folded by the real click on the bench: the food left on the fire into the trunk, the horse back, nothing left
		int porkBefore = server.computeOnServer(srv -> CaravanTrunk.of(srv, player(srv).getUuid()).count(Items.PORKCHOP));
		boolean porkOn = fire != null && server.computeOnServer(srv -> srv.getOverworld().getBlockEntity(fire) instanceof CampfireBlockEntity be
				&& be.addItem(srv.getOverworld(), player(srv), new ItemStack(Items.PORKCHOP)));
		check.accept(porkOn, "caravanes 1.49 (B): a porkchop on the fire before folding");
		double[] bench = server.computeOnServer(srv -> {
			CaravanSpec.Seat s = active(srv).spec().seat(CaravanSpec.DRIVER);
			return new double[] {s.x(), s.y(), s.z()};
		});
		click(context, server, b[3] + 1.8, 1.62, bench[2] + 0.4, bench[0], bench[1] + 0.1, bench[2], false);
		context.waitTicks(5);
		Object[] fold = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ServerWorld w = srv.getOverworld();
			return new Object[] {c.bivouac149().state(c).phase(), c.bivouac149().testLastFold(), c.seatOf(player(srv)), fire == null || w.getBlockState(fire).isAir(),
					CaravanTrunk.of(srv, player(srv).getUuid()).count(Items.PORKCHOP), CaravanBivouac.testSavedFires(srv)};
		});
		check.accept(Integer.valueOf(CaravanCamp.FOLDING).equals(fold[0]) && "banc".equals(fold[1]) && Integer.valueOf(CaravanSpec.DRIVER).equals(fold[2]),
				"caravanes 1.49 (B): the owner on the bench folds the camp (phase " + fold[0] + ", " + fold[1] + ", seat " + fold[2] + ")");
		check.accept(Boolean.TRUE.equals(fold[3]) && Integer.valueOf(0).equals(fold[5]), "caravanes 1.49 (B): the fire is out at once, its block plain air, nothing saved ("
				+ fold[5] + ")");
		check.accept((Integer) fold[4] == porkBefore + 1, "caravanes 1.49 (B): the food left on the fire went to the trunk (" + porkBefore + " -> " + fold[4] + ")");
		// the driver's keys do nothing while the horse comes back
		context.getInput().holdKey(o -> o.forwardKey);
		context.waitTicks(10);
		context.getInput().releaseKey(o -> o.forwardKey);
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		context.waitTicks(10);
		shot.accept("caravanes_149_b_repli");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		boolean off = waitPhase(context, server, CaravanCamp.NONE, 420);
		Object[] done = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] harness = CaravanMotion.horseLocal(c.spec(), c.articulation(1f));
			double[] h = c.horseLocal(1f);
			return new Object[] {c.bivouac149().testStage(), c.bivouac149().horseOut(c), Math.hypot(h[0] - harness[0], h[2] - harness[1]),
					Math.hypot(c.getX() - start[0], c.getZ() - start[2]), campfiresAbout(srv.getOverworld(), cx, cz, 14)};
		});
		check.accept(off && Integer.valueOf(CaravanBivouac.HITCHED).equals(done[0]) && Boolean.FALSE.equals(done[1]) && (Double) done[2] < 0.05,
				"caravanes 1.49 (B): folded, the horse is back in the shafts (stage " + done[0] + ", " + f((Double) done[2]) + " off)");
		check.accept((Double) done[3] < 0.01, "caravanes 1.49 (B): it did not move while the horse came back (" + f((Double) done[3]) + " blocks)");
		check.accept(Integer.valueOf(0).equals(done[4]), "caravanes 1.49 (B): no campfire left about it (" + done[4] + ")");
		boolean clientOff = false;
		for (int i = 0; i < 20 && !clientOff; i++) {
			context.waitTicks(2);
			clientOff = context.computeOnClient((MinecraftClient c) -> {
				Entity e = c.world == null ? null : c.world.getEntityById(id);
				return e instanceof CaravanEntity ce && !ce.bivouac149().active(ce) && !ce.bivouac149().horseOut(ce);
			});
		}
		check.accept(clientOff, "caravanes 1.49 (B): the client sees the camp folded (no awning, the horse hitched)");
		// back on the road
		server.runCommand("ride @p dismount");
		context.waitTicks(10);

		// ---- the whistle folds it; /caravane camp pitches it
		boolean byCommand = pitchByCommand(context, server);
		check.accept(byCommand, "caravanes 1.49 (B): /caravane camp pitches camp");
		waitPhase(context, server, CaravanCamp.UP, 120);
		context.waitTicks(30);
		server.computeOnServer(srv -> CaravanWhistle.call(player(srv)));
		context.waitTicks(3);
		Object[] whistle = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return new Object[] {c.bivouac149().state(c).phase(), c.bivouac149().testLastFold(), CaravanBivouac.testSavedFires(srv)};
		});
		check.accept(Integer.valueOf(CaravanCamp.FOLDING).equals(whistle[0]) && "sifflet".equals(whistle[1]) && Integer.valueOf(0).equals(whistle[2]),
				"caravanes 1.49 (B): the whistle folds the camp (phase " + whistle[0] + ", " + whistle[1] + ")");
		waitPhase(context, server, CaravanCamp.NONE, 420);

		// ---- far away: it folds by itself (the whistle's call first brings the caravan: no camp until it stops)
		boolean again = pitchByCommand(context, server);
		for (int i = 0; i < 30 && !again; i++) {
			context.waitTicks(10);
			again = pitchByCommand(context, server);
		}
		waitPhase(context, server, CaravanCamp.UP, 120);
		context.waitTicks(20);
		double[] at = server.computeOnServer(srv -> new double[] {active(srv).getX(), active(srv).getZ()});
		JungleGameTest.tp(server, at[0] + 20, Y + 2, at[1] + 50, 0, 0);
		context.waitTicks(10);
		Object[] far = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return new Object[] {c.bivouac149().state(c).phase(), c.bivouac149().testLastFold()};
		});
		check.accept(Integer.valueOf(CaravanCamp.FOLDING).equals(far[0]) && "loin".equals(far[1]),
				"caravanes 1.49 (B): going farther than " + (int) CaravanCamp.FOLD_DISTANCE + " blocks folds the camp (phase " + far[0] + ", " + far[1] + ")");
		waitPhase(context, server, CaravanCamp.NONE, 420);
		JungleGameTest.tp(server, cx + 6, Y, cz, 90, 0);
		context.waitTicks(10);

		// ---- dismissed while it camps: nothing left
		pitchByCommand(context, server);
		waitPhase(context, server, CaravanCamp.UP, 120);
		context.waitTicks(30);
		BlockPos lastFire = server.computeOnServer(srv -> active(srv).bivouac149().testFire());
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		context.waitTicks(5);
		Object[] gone = server.computeOnServer(srv -> new Object[] {campfiresAbout(srv.getOverworld(), cx, cz, 14), CaravanBivouac.testSavedFires(srv)});
		check.accept(lastFire != null && Integer.valueOf(0).equals(gone[0]) && Integer.valueOf(0).equals(gone[1]),
				"caravanes 1.49 (B): dismissed while it camps, its fire is taken back at once (" + gone[0] + " left, " + gone[1] + " saved)");

		// ---- the setting off: no camp
		server.computeOnServer(srv -> {
			cs().camp = false;
			CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
			return null;
		});
		context.waitTicks(5);
		boolean refused = !pitchByCommand(context, server);
		server.computeOnServer(srv -> {
			cs().camp = true;
			return null;
		});
		check.accept(refused, "caravanes 1.49 (B): the setting camp off: no camp");

		// ---- a fire left as by a crash: taken back once its chunk is loaded
		BlockPos orphan = new BlockPos((int) Math.floor(cx) - 8, Y, (int) Math.floor(cz) + 8);
		boolean set = server.computeOnServer(srv -> CaravanBivouac.testOrphan(srv.getOverworld(), orphan));
		boolean cleaned = false;
		for (int i = 0; i < 8 && !cleaned; i++) {
			context.waitTicks(10);
			cleaned = server.computeOnServer(srv -> srv.getOverworld().getBlockState(orphan).isAir() && CaravanBivouac.testSavedFires(srv) == 0);
		}
		check.accept(set && cleaned, "caravanes 1.49 (B): a camp's fire left by a crash is taken back (" + set + ", " + cleaned + ")");
		int[] n1 = server.computeOnServer(srv -> CaravanBivouac.testCounters());
		log.accept("caravanes 1.49 (B): pitched " + (n1[0] - n0[0]) + ", folded " + (n1[1] - n0[1]) + ", fires lit " + (n1[2] - n0[2]) + ", put out "
				+ (n1[3] - n0[3]) + ", cleaned " + (n1[4] - n0[4]) + ", laid down " + (n1[5] - n0[5]) + ", foods kept " + (n1[6] - n0[6]));

		// ---- clean up
		server.runCommand("ride @p dismount");
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		server.runCommand("kill @e[type=minecraft:item]");
		server.runCommand("clear @a");
		server.runCommand("time set 6000");
		server.runCommand("gamemode creative @a");
		JungleGameTest.platform(context, server, sx0, sz0, sx1, sz1);
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", sx0, sz0, sx1, sz1));
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = false;
			c.options.setPerspective(Perspective.FIRST_PERSON);
		});
		context.waitTicks(5);
		log.accept("caravanes 1.49 (B): done");
	}
}
