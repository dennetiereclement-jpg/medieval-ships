package fr.medievalships.test;

import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.block.Blocks;
import net.minecraft.block.entity.CampfireBlockEntity;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.LightType;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanBivouac;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanWhistle;
import fr.medievalships.client.render.CaravanCampPropsView;
import fr.medievalships.core.caravan.CaravanCamp;
import fr.medievalships.core.caravan.CaravanCampProps;
import fr.medievalships.core.caravan.CaravanCampProps.Kind;
import fr.medievalships.core.caravan.CaravanCampProps.Prop;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.data.ConfigManager;

/**
 * 1.49.2 (équipe B): the furnished camp, in the real client: the furniture out at the pitching (the server's list the
 * client's), drawn, solid (a player walks into the cot), the real right clicks on the trunk's barrel (the trunk opens), the
 * water barrel (a bucket filled), the ale barrel, a stool and the cot (seated, up beside them), the horse at its hay and
 * its trough, the lantern lit at night (a light block, taken back), the night on the cot, all put away at the folding;
 * three more caravans' own pieces (the warrior's spit turning, the druid's moss, the archmage's cauldron and lectern); the
 * settings off. Captures of each.
 */
final class CaravanCampFurnitureGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;

	private CaravanCampFurnitureGameTest() {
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

	private static int phase(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? -1 : c.bivouac149().state(c).phase();
		});
	}

	private static boolean waitPhase(ClientGameTestContext context, TestServerContext server, int want, int max) {
		for (int t = 0; t < max; t += 5) {
			if (phase(server) == want) {
				return true;
			}
			context.waitTicks(5);
		}
		return phase(server) == want;
	}

	private static int[] counters(TestServerContext server) {
		return server.computeOnServer(srv -> CaravanBivouac.testFurnitureCounters());
	}

	/** A piece of the camp of the player's caravan (server), null when none. */
	@Nullable
	private static Prop piece(MinecraftServer srv, Kind kind) {
		CaravanEntity c = active(srv);
		return c == null ? null : CaravanCampProps.find(c.bivouac149().props(c), kind);
	}

	/** Looks from a point of the caravan's frame at another (a spectator, held there), waits, captures; back in creative. */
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
		if (v != null) {
			JungleGameTest.look(server, v[0], v[1], v[2], v[3], v[4], v[5]);
			context.waitTicks(wait);
			shot.accept(name);
		}
		server.runCommand("gamemode creative @a");
		context.waitTicks(2);
	}

	/**
	 * Where to stand to click a piece (world {eye, target}): about it, on foot, out of the body and of every piece, the look
	 * from the eye meeting that piece first (not the body, not another); null when none.
	 */
	@Nullable
	private static double[] aimAt(TestServerContext server, Kind kind) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			CaravanBivouac b = c.bivouac149();
			List<Prop> props = b.props(c);
			Prop p = CaravanCampProps.find(props, kind);
			if (p == null) {
				return null;
			}
			CaravanCamp.Layout l = b.layout(c, b.state(c).side());
			int index = props.indexOf(p);
			double ty = p.y() + (kind == Kind.COT ? p.height() - 0.15 : Math.min(p.height(), 1.0) * 0.6);
			double[] hit = new double[1];
			for (double d : new double[] {1.7, 2.1, 2.5}) {
				for (int k = 0; k < 16; k++) {
					double a = Math.PI * 2 * k / 16;
					double ex = p.x() + Math.cos(a) * (d + Math.max(p.halfX(), p.halfZ()) * 0.5), ez = p.z() + Math.sin(a) * (d + Math.max(p.halfX(), p.halfZ()) * 0.5);
					double ey = p.y() + 1.62;
					if (l.inBody(ex, ez, 0.5) || l.inShafts(ex, ez, 0.3)) {
						continue;
					}
					boolean onAPiece = false;
					for (Prop o : props) {
						onAPiece |= o.kind() != Kind.RUG && o.kind() != Kind.LINE && o.covers(ex, ez, 0.4);
					}
					if (onAPiece || CaravanCampProps.pick(props, ex, ey, ez, p.x() - ex, ty - ey, p.z() - ez, CaravanCampProps.REACH, hit) != index) {
						continue;
					}
					double len = Math.sqrt((p.x() - ex) * (p.x() - ex) + (ty - ey) * (ty - ey) + (p.z() - ez) * (p.z() - ez));
					if (CaravanCampProps.hitBody(c.spec().boxes(), ex, ey, ez, (p.x() - ex) / len, (ty - ey) / len, (p.z() - ez) / len, 9) < hit[0]) {
						continue;
					}
					double[] e = c.pose().toWorld(ex, ey, ez), t = c.pose().toWorld(p.x(), ty, p.z());
					return new double[] {e[0], e[1], e[2], t[0], t[1], t[2]};
				}
			}
			return null;
		});
	}

	/** The real right click on a piece (on foot); false when nowhere to stand. */
	private static boolean clickOn(ClientGameTestContext context, TestServerContext server, Kind kind) {
		double[] v = aimAt(server, kind);
		if (v == null) {
			return false;
		}
		JungleGameTest.look(server, v[0], v[1], v[2], v[3], v[4], v[5]);
		context.waitTicks(12);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(8);
		return true;
	}

	private static void standUp(ClientGameTestContext context) {
		context.getInput().holdKey(o -> o.sneakKey);
		context.waitTicks(6);
		context.getInput().releaseKey(o -> o.sneakKey);
		context.waitTicks(10);
	}

	/** Is the player inside the body or a solid piece (server)? */
	private static boolean stuck(MinecraftServer srv) {
		CaravanEntity c = active(srv);
		ServerPlayerEntity p = player(srv);
		return c != null && (CaravanHull.overlaps(c.solidBoxes(), p.getX(), p.getY() + 0.05, p.getZ(), p.getWidth() / 2 - 0.02, p.getHeight() - 0.1)
				|| CaravanHull.overlaps(c.bivouac149().propBoxes(c), p.getX(), p.getY() + 0.05, p.getZ(), p.getWidth() / 2 - 0.02, p.getHeight() - 0.1));
	}

	/** Summons a caravan of that type at the strip's middle and pitches its camp; true when it stands, its fire lit. */
	private static boolean camp(ClientGameTestContext context, TestServerContext server, CaravanType type, double cx, double cz) {
		server.runCommand("ride @p dismount");
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		server.runCommand("kill @e[type=minecraft:item]");
		context.waitTicks(5);
		JungleGameTest.tp(server, cx + 6, Y, cz - 9, 0, 0);
		Integer id = server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), type, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
			return c == null ? null : c.getId();
		});
		if (id == null) {
			return false;
		}
		context.waitTicks(10);
		server.runCommand("execute as @p run caravane camp");
		context.waitTicks(3);
		if (!waitPhase(context, server, CaravanCamp.UP, 140)) {
			return false;
		}
		for (int i = 0; i < 20; i++) {
			context.waitTicks(5);
			if (server.computeOnServer(srv -> active(srv).bivouac149().testFire() != null)) {
				break;
			}
		}
		context.waitTicks(30);
		return true;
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
		server.runCommand("gamerule advance_time false");
		server.runCommand("gamerule doDaylightCycle false");
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", sx0, sz0, sx1, sz1));
		JungleGameTest.tp(server, cx + 6, Y + 10, cz, 90, 30);
		context.waitTicks(20);
		JungleGameTest.platform(context, server, sx0, sz0, sx1, sz1);
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d grass_block", sx0 + 2, GROUND, sz0 + 2, sx1 - 2, GROUND, sz1 - 2));
		server.runCommand("clear @a");
		context.runOnClient((MinecraftClient c) -> {
			c.options.setPerspective(Perspective.FIRST_PERSON);
			c.options.hudHidden = true;
		});
		check.accept(cs().campProps && cs().campBed, "caravanes 1.49.2 (B): the camp's furniture and its cot on by default (campProps, campBed)");
		int[] k0 = counters(server);

		// ---- the royal camp, furnished: its pieces out one by one at the pitching
		server.runCommand("ride @p dismount");
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		JungleGameTest.tp(server, cx + 6, Y, cz - 9, 0, 0);
		Integer id = server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
			return c == null ? null : c.getId();
		});
		check.accept(id != null, "caravanes 1.49.2 (B): a royal caravan at a stop");
		if (id == null) {
			return;
		}
		context.waitTicks(10);
		server.runCommand("execute as @p run caravane camp");
		context.waitTicks(36);
		int side0 = server.computeOnServer(srv -> active(srv).bivouac149().state(active(srv)).side());
		view(context, server, shot, "caravanes_1492_b_montage", side0 * 7.5, 3.4, 6.5, side0 * 2.4, 0.6, -0.8, 2);
		boolean up = waitPhase(context, server, CaravanCamp.UP, 140);
		context.waitTicks(60);
		Object[] f = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			CaravanBivouac b = c.bivouac149();
			CaravanCamp.State s = b.state(c);
			List<Prop> props = b.props(c);
			StringBuilder kinds = new StringBuilder();
			for (Prop p : props) {
				kinds.append(' ').append(p.kind());
			}
			return new Object[] {s.furnished(), s.bed(), props.size(), b.propBoxes(c).size(), kinds.toString(), b.testFire() != null, s.side()};
		});
		log.accept("caravanes 1.49.2 (B): the royal camp's pieces:" + f[4]);
		check.accept(up && Boolean.TRUE.equals(f[0]) && Boolean.TRUE.equals(f[1]), "caravanes 1.49.2 (B): the camp is furnished, with its cot (" + f[0] + ", "
				+ f[1] + ")");
		check.accept((Integer) f[2] >= 15 && (Integer) f[3] >= 8, "caravanes 1.49.2 (B): " + f[2] + " pieces, " + f[3] + " of them solid");
		check.accept(Boolean.TRUE.equals(f[5]), "caravanes 1.49.2 (B): its fire lit (the pieces about it out)");
		int s = (Integer) f[6];
		// the client knows the same pieces, draws them
		int drawn0 = context.computeOnClient((MinecraftClient c) -> CaravanCampPropsView.drawnPieces);
		context.waitTicks(10);
		int[] client = context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			return e instanceof CaravanEntity ce ? new int[] {ce.bivouac149().props(ce).size(), CaravanCampPropsView.drawnPieces, CaravanCampPropsView.lastParts}
					: new int[] {-1, 0, 0};
		});
		check.accept(client[0] == (Integer) f[2], "caravanes 1.49.2 (B): the client has the same pieces as the server (" + client[0] + " / " + f[2] + ")");
		check.accept(client[1] > drawn0 && client[2] > 20, "caravanes 1.49.2 (B): the client draws them (" + (client[1] - drawn0) + " pieces drawn, "
				+ client[2] + " parts a frame)");

		// ---- the captures by day: the camp, the barrels, the cot, the pot on the fire
		double[] at = server.computeOnServer(srv -> {
			Prop store = piece(srv, Kind.BARREL_STORE), cot = piece(srv, Kind.COT), pot = piece(srv, Kind.POT), hay = piece(srv, Kind.HAY),
					table = piece(srv, Kind.TABLE);
			Prop cook = pot != null ? pot : piece(srv, Kind.SPIT);
			return new double[] {store == null ? 0 : store.x(), store == null ? 0 : store.z(), cot == null ? 0 : cot.x(), cot == null ? 0 : cot.z(),
					cook == null ? 0 : cook.x(), cook == null ? 0 : cook.y(), cook == null ? 0 : cook.z(), hay == null ? 0 : hay.x(), hay == null ? 0 : hay.z(),
					table == null ? 0 : table.x(), table == null ? 0 : table.z()};
		});
		view(context, server, shot, "caravanes_1492_b_camp_jour", s * 8.6, 3.6, 5.8, s * 2.6, 0.5, -0.6, 30);
		view(context, server, shot, "caravanes_1492_b_tonneaux", at[0] + s * 1.3, 1.9, at[1] - 2.6, at[0] + s * 0.8, 0.5, at[1], 20);
		view(context, server, shot, "caravanes_1492_b_lit", at[2] + s * 2.2, 2.0, at[3] + 1.6, at[2], 0.4, at[3] - 0.2, 20);
		view(context, server, shot, "caravanes_1492_b_table", at[9] + s * 1.6, 1.9, at[10] + 1.9, at[9] - s * 0.4, 0.5, at[10] - 0.3, 20);
		view(context, server, shot, "caravanes_1492_b_marmite", at[4] + s * 2.0, at[5] + 1.8, at[6] + 2.2, at[4], at[5] + 0.8, at[6], 20);

		// ---- solid: a player walking into the cot is stopped by it
		Object[] walk = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			Prop cot = piece(srv, Kind.COT);
			if (cot == null) {
				return null;
			}
			CaravanCamp.Layout l = c.bivouac149().layout(c, s);
			for (double across : new double[] {1.25, -1.25}) {
				double[] p = cot.body(across, 0);
				if (!l.inBody(p[0], p[1], 0.5) && !CaravanCampProps.inTheWay(c.bivouac149().props(c), p[0], p[1], 0.4)) {
					double[] w = c.pose().toWorld(p[0], 0, p[1]), t = c.pose().toWorld(cot.x(), 0, cot.z());
					return new Object[] {w[0], w[2], t[0], t[2]};
				}
			}
			return null;
		});
		if (walk != null) {
			double wx = (Double) walk[0], wz = (Double) walk[1], tx = (Double) walk[2], tz = (Double) walk[3];
			JungleGameTest.look(server, wx, Y + 1.62, wz, tx, Y + 1.0, tz);
			context.waitTicks(10);
			context.getInput().holdKey(o -> o.forwardKey);
			context.waitTicks(25);
			context.getInput().releaseKey(o -> o.forwardKey);
			context.waitTicks(5);
			Object[] after = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				Prop cot = piece(srv, Kind.COT);
				ServerPlayerEntity p = player(srv);
				double[] lp = c.pose().toLocal(p.getX(), p.getY(), p.getZ());
				return new Object[] {cot != null && cot.covers(lp[0], lp[2], -0.05), p.getY() - c.getY(), Math.hypot(p.getX() - wx, p.getZ() - wz)};
			});
			check.accept(Boolean.FALSE.equals(after[0]) && (Double) after[1] < 0.3 && (Double) after[2] > 0.15,
					"caravanes 1.49.2 (B): the cot is solid: walking into it he stops at its side (on it " + after[0] + ", height " + f((Double) after[1])
							+ ", walked " + f((Double) after[2]) + ")");
		} else {
			check.accept(false, "caravanes 1.49.2 (B): a place beside the cot to walk into it");
		}

		// ---- the trunk's barrel: a right click opens the caravan's trunk
		server.runCommand("clear @a");
		int uses0 = counters(server)[0];
		boolean stood = clickOn(context, server, Kind.BARREL_STORE);
		context.waitTicks(5);
		boolean trunk = context.computeOnClient((MinecraftClient c) -> {
			boolean open = c.currentScreen != null;
			if (open && c.player != null) {
				c.player.closeHandledScreen();
			}
			return open;
		});
		context.waitTicks(5);
		check.accept(stood && trunk && counters(server)[0] > uses0, "caravanes 1.49.2 (B): a right click on the trunk's barrel opens the trunk (" + stood
				+ ", " + trunk + ")");
		// the water barrel: a bucket filled
		server.runCommand("item replace entity @p weapon.mainhand with minecraft:bucket");
		context.waitTicks(3);
		boolean stoodW = clickOn(context, server, Kind.BARREL_WATER);
		context.waitTicks(5);
		boolean filled = server.computeOnServer(srv -> {
			// in creative the empty bucket stays in the hand, the full one goes into the inventory (as at any water)
			ServerPlayerEntity p = player(srv);
			for (int i = 0; i < p.getInventory().size(); i++) {
				if (p.getInventory().getStack(i).isOf(Items.WATER_BUCKET)) {
					return true;
				}
			}
			return false;
		});
		check.accept(stoodW && filled, "caravanes 1.49.2 (B): a bucket filled at the water barrel (" + stoodW + ", " + filled + ")");
		server.runCommand("clear @a");
		// the ale barrel: a drink
		int uses1 = counters(server)[0];
		boolean stoodA = clickOn(context, server, Kind.BARREL_ALE);
		context.waitTicks(5);
		check.accept(stoodA && counters(server)[0] > uses1, "caravanes 1.49.2 (B): a drink at the ale barrel (" + stoodA + ")");

		// ---- a stool: seated on it (a seat of the caravan given to it), up beside it
		boolean stoodS = clickOn(context, server, Kind.STOOL);
		context.waitTicks(10);
		Object[] seated = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ServerPlayerEntity p = player(srv);
			int seat = c.seatOf(p);
			int place = CaravanCampProps.place(c.bivouac149().testPlaces(), seat);
			Prop stool = null;
			for (Prop q : CaravanCampProps.seats(c.bivouac149().props(c))) {
				if (place - CaravanCampProps.FIRST_SEAT == q.seat()) {
					stool = q;
				}
			}
			double off = -1;
			if (stool != null) {
				double[] w = c.pose().toWorld(stool.x(), 0, stool.z());
				off = Math.hypot(p.getX() - w[0], p.getZ() - w[2]);
			}
			return new Object[] {p.getVehicle() == c, seat, place, off, c.isDriver(p)};
		});
		boolean clientSeated = context.computeOnClient((MinecraftClient c) -> c.player != null && c.player.getVehicle() instanceof CaravanEntity);
		check.accept(stoodS && Boolean.TRUE.equals(seated[0]) && (Integer) seated[2] >= CaravanCampProps.FIRST_SEAT && (Double) seated[3] >= 0
				&& (Double) seated[3] < 0.5 && clientSeated && Boolean.FALSE.equals(seated[4]),
				"caravanes 1.49.2 (B): a click on a stool seats him on it (aboard " + seated[0] + ", seat " + seated[1] + ", place " + seated[2] + ", "
						+ f((Double) seated[3]) + " from it, client " + clientSeated + ")");
		if (Boolean.TRUE.equals(seated[0])) {
			context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
			context.waitTicks(10);
			shot.accept("caravanes_1492_b_assis_tabouret");
			context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
			standUp(context);
			Object[] up1 = server.computeOnServer(srv -> new Object[] {player(srv).hasVehicle(), stuck(srv), active(srv).bivouac149().testPlaces()});
			check.accept(Boolean.FALSE.equals(up1[0]) && Boolean.FALSE.equals(up1[1]) && Integer.valueOf(0).equals(up1[2]),
					"caravanes 1.49.2 (B): Shift gets him up beside the stool, in nothing (riding " + up1[0] + ", stuck " + up1[1] + ")");
		}
		// the cot by day: he sits on it
		boolean stoodC = clickOn(context, server, Kind.COT);
		context.waitTicks(10);
		Object[] onCot = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ServerPlayerEntity p = player(srv);
			return new Object[] {p.getVehicle() == c, CaravanCampProps.place(c.bivouac149().testPlaces(), c.seatOf(p)), p.isSleeping()};
		});
		check.accept(stoodC && Boolean.TRUE.equals(onCot[0]) && Integer.valueOf(CaravanCampProps.ON_COT).equals(onCot[1]) && Boolean.FALSE.equals(onCot[2]),
				"caravanes 1.49.2 (B): by day a click on the cot seats him on it (" + onCot[0] + ", place " + onCot[1] + ")");
		standUp(context);
		boolean free = server.computeOnServer(srv -> !player(srv).hasVehicle() && !stuck(srv));
		check.accept(free, "caravanes 1.49.2 (B): up from the cot, beside it");

		// ---- the horse at its hay, at its trough
		int[] k1 = counters(server);
		server.computeOnServer(srv -> {
			active(srv).bivouac149().testMeal(1);
			return null;
		});
		boolean ate = false;
		for (int i = 0; i < 100 && !ate; i++) {
			context.waitTicks(5);
			ate = counters(server)[3] > k1[3];
		}
		context.waitTicks(35); // it turns to face its hay first
		double[] horse = server.computeOnServer(srv -> active(srv).bivouac149().testHorse());
		check.accept(ate && horse != null && horse[4] == CaravanCamp.GRAZE, "caravanes 1.49.2 (B): the horse goes to its hay and eats there (" + ate
				+ ", activity " + (horse == null ? -1 : horse[4]) + ")");
		// from its side, outwards: the horse facing its hay, its head down at it
		view(context, server, shot, "caravanes_1492_b_cheval_foin", at[7] - s * 3.4, 1.9, at[8] + 1.0, at[7] + s * 0.2, 0.7, at[8] + 0.9, 10);
		server.computeOnServer(srv -> {
			active(srv).bivouac149().testMeal(2);
			return null;
		});
		boolean drank = false;
		for (int i = 0; i < 100 && !drank; i++) {
			context.waitTicks(5);
			drank = counters(server)[4] > k1[4];
		}
		check.accept(drank, "caravanes 1.49.2 (B): the horse goes to its trough and drinks there");

		// ---- the night: the lantern lit (a light block), the camp lit, the night on the cot
		server.runCommand("time set 18000");
		context.waitTicks(20);
		for (int i = 0; i < 40 && server.computeOnServer(srv -> active(srv).bivouac149().testLamp() == null); i++) {
			context.waitTicks(5); // the caravan's lanterns lit with the dark, then the camp's
		}
		Object[] lamp = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			BlockPos cell = c.bivouac149().testLamp();
			ServerWorld w = srv.getOverworld();
			return new Object[] {cell, cell != null && w.getBlockState(cell).isOf(Blocks.LIGHT), cell == null ? 0 : w.getLightLevel(LightType.BLOCK, cell)};
		});
		check.accept(lamp[0] != null && Boolean.TRUE.equals(lamp[1]) && (Integer) lamp[2] >= 10,
				"caravanes 1.49.2 (B): at night the lantern lights the camp (a light block " + lamp[0] + ", level " + lamp[2] + ")");
		view(context, server, shot, "caravanes_1492_b_camp_nuit", s * 8.6, 3.6, 5.8, s * 2.6, 0.5, -0.6, 30);
		int slept0 = counters(server)[2];
		boolean stoodN = clickOn(context, server, Kind.COT);
		context.waitTicks(10);
		Object[] sleep = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ServerPlayerEntity p = player(srv);
			BlockPos at0 = p.getSleepingPosition().orElse(null);
			Prop cot = piece(srv, Kind.COT);
			boolean onIt = false;
			if (cot != null) {
				double[] lp = c.pose().toLocal(p.getX(), p.getY(), p.getZ());
				onIt = cot.covers(lp[0], lp[2], 0.1);
			}
			return new Object[] {p.isSleeping(), at0, onIt, CaravanBivouac.testFurnitureCounters()[2]};
		});
		boolean clientSleeps = context.computeOnClient((MinecraftClient c) -> c.player != null && c.player.isSleeping());
		check.accept(stoodN && Boolean.TRUE.equals(sleep[0]) && Boolean.TRUE.equals(sleep[2]) && (Integer) sleep[3] > slept0 && clientSleeps,
				"caravanes 1.49.2 (B): at night a click on the cot lies him down on it (server " + sleep[0] + " at " + sleep[1] + ", on the cot " + sleep[2]
						+ ", client " + clientSleeps + ")");
		if (Boolean.TRUE.equals(sleep[0])) {
			context.runOnClient((MinecraftClient c) -> {
				c.inGameHud.getChatHud().clear(false);
				c.options.setPerspective(Perspective.THIRD_PERSON_BACK);
			});
			context.waitTicks(20);
			shot.accept("caravanes_1492_b_lit_nuit");
			context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
			boolean woke = false;
			for (int i = 0; i < 30 && !woke; i++) {
				context.waitTicks(10);
				woke = server.computeOnServer(srv -> !player(srv).isSleeping());
			}
			context.waitTicks(5);
			boolean clear = server.computeOnServer(srv -> !stuck(srv));
			check.accept(woke && clear, "caravanes 1.49.2 (B): the night over, he wakes beside the cot, in nothing (woke " + woke + ", clear " + clear + ")");
		}

		// ---- folded: every piece put away, the lantern's light taken back, nothing left
		int out0 = counters(server)[6];
		BlockPos lampAt = server.computeOnServer(srv -> active(srv).bivouac149().testLamp()); // the caravan's own lanterns keep theirs
		server.computeOnServer(srv -> CaravanWhistle.call(player(srv)));
		context.waitTicks(14);
		view(context, server, shot, "caravanes_1492_b_repli", s * 8.6, 3.6, 5.8, s * 2.6, 0.5, -0.6, 1);
		boolean folded = waitPhase(context, server, CaravanCamp.NONE, 420);
		Object[] after = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ServerWorld w = srv.getOverworld();
			int lights = 0;
			int bx = (int) Math.floor(c.getX()), bz = (int) Math.floor(c.getZ());
			for (int dx = -12; dx <= 12; dx++) {
				for (int dz = -12; dz <= 12; dz++) {
					for (int y = Y - 2; y <= Y + 5; y++) {
						lights += w.getBlockState(new BlockPos(bx + dx, y, bz + dz)).isOf(Blocks.LIGHT) ? 1 : 0;
					}
				}
			}
			boolean lampLeft = lampAt != null && w.getBlockState(lampAt).isOf(Blocks.LIGHT);
			return new Object[] {c.bivouac149().testLamp(), lights, c.bivouac149().props(c).size(), c.bivouac149().propBoxes(c).size(),
					CaravanBivouac.testFurnitureCounters()[6], lampLeft};
		});
		check.accept(folded && lampAt != null && after[0] == null && Boolean.FALSE.equals(after[5]) && (Integer) after[4] > out0,
				"caravanes 1.49.2 (B): folded, the camp lantern's light is taken back (its block at " + lampAt + " left " + after[5] + "; "
						+ after[1] + " light blocks about, the caravan's own lanterns')");
		check.accept(Integer.valueOf(0).equals(after[2]) && Integer.valueOf(0).equals(after[3]),
				"caravanes 1.49.2 (B): folded, no piece left, nothing solid (" + after[2] + ", " + after[3] + ")");
		server.runCommand("time set 6000");
		context.waitTicks(5);

		// ---- three caravans' own pieces: the warrior's spit turning over the food, the druid's moss, the archmage's cauldron
		if (camp(context, server, CaravanType.GUERRIER, cx, cz)) {
			Object[] g = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				BlockPos fire = c.bivouac149().testFire();
				boolean food = fire != null && srv.getOverworld().getBlockEntity(fire) instanceof CampfireBlockEntity be
						&& be.addItem(srv.getOverworld(), player(srv), new ItemStack(Items.BEEF));
				return new Object[] {piece(srv, Kind.SPIT) != null, piece(srv, Kind.GRINDSTONE) != null, food};
			});
			int cook0 = context.computeOnClient((MinecraftClient c) -> CaravanCampPropsView.cookingFrames);
			context.waitTicks(30);
			int cook1 = context.computeOnClient((MinecraftClient c) -> CaravanCampPropsView.cookingFrames);
			check.accept(Boolean.TRUE.equals(g[0]) && Boolean.TRUE.equals(g[1]), "caravanes 1.49.2 (B): the warrior's camp: its spit, its grindstone");
			check.accept(Boolean.TRUE.equals(g[2]) && cook1 > cook0, "caravanes 1.49.2 (B): the spit turns while food cooks on the fire (" + (cook1 - cook0)
					+ " frames)");
			int gs = server.computeOnServer(srv -> active(srv).bivouac149().state(active(srv)).side());
			double[] spit = server.computeOnServer(srv -> {
				Prop p = piece(srv, Kind.SPIT);
				return p == null ? new double[] {gs * 5.7, 0, -0.4} : new double[] {p.x(), p.y(), p.z()};
			});
			// from the side away from the rack (+s), over the log in front
			view(context, server, shot, "caravanes_1492_b_broche", spit[0] - gs * 1.0, spit[1] + 1.55, spit[2] + 2.3, spit[0], spit[1] + 0.8, spit[2], 10);
			view(context, server, shot, "caravanes_1492_b_theme_guerrier", gs * 8.6, 3.6, 5.8, gs * 2.6, 0.5, -0.6, 10);
		} else {
			check.accept(false, "caravanes 1.49.2 (B): the warrior's camp stands");
		}
		if (camp(context, server, CaravanType.DRUIDE, cx, cz)) {
			Prop rug = server.computeOnServer(srv -> piece(srv, Kind.RUG));
			check.accept(rug != null && rug.variant() == CaravanCampProps.MOSS, "caravanes 1.49.2 (B): the druid's camp: its moss");
			int ds = server.computeOnServer(srv -> active(srv).bivouac149().state(active(srv)).side());
			view(context, server, shot, "caravanes_1492_b_theme_druide", ds * 8.6, 3.6, 5.8, ds * 2.6, 0.5, -0.6, 10);
		} else {
			check.accept(false, "caravanes 1.49.2 (B): the druid's camp stands");
		}
		if (camp(context, server, CaravanType.ARCHIMAGE, cx, cz)) {
			Object[] a = server.computeOnServer(srv -> new Object[] {piece(srv, Kind.CAULDRON) != null, piece(srv, Kind.LECTERN) != null});
			check.accept(Boolean.TRUE.equals(a[0]) && Boolean.TRUE.equals(a[1]), "caravanes 1.49.2 (B): the archmage's camp: its cauldron, its lectern");
			int as = server.computeOnServer(srv -> active(srv).bivouac149().state(active(srv)).side());
			double[] pot = server.computeOnServer(srv -> {
				Prop p = piece(srv, Kind.CAULDRON);
				return p == null ? new double[] {as * 5.6, 0, -0.5} : new double[] {p.x(), p.y(), p.z()};
			});
			view(context, server, shot, "caravanes_1492_b_theme_archimage", as * 8.6, 3.6, 5.8, as * 2.6, 0.5, -0.6, 10);
			view(context, server, shot, "caravanes_1492_b_chaudron", pot[0] + as * 1.9, pot[1] + 1.7, pot[2] + 1.9, pot[0], pot[1] + 0.9, pot[2], 10);
		} else {
			check.accept(false, "caravanes 1.49.2 (B): the archmage's camp stands");
		}

		// ---- the settings off: the 1.49.0 camp (no furniture), the furniture without its cot
		server.computeOnServer(srv -> {
			cs().campProps = false;
			return null;
		});
		boolean bare = camp(context, server, CaravanType.ROYALE, cx, cz);
		Object[] none = server.computeOnServer(srv -> new Object[] {active(srv).bivouac149().state(active(srv)).furnished(),
				active(srv).bivouac149().props(active(srv)).size(), active(srv).bivouac149().propBoxes(active(srv)).size()});
		server.computeOnServer(srv -> {
			cs().campProps = true;
			cs().campBed = false;
			return null;
		});
		boolean noBed = camp(context, server, CaravanType.ROYALE, cx, cz);
		Object[] nb = server.computeOnServer(srv -> new Object[] {active(srv).bivouac149().state(active(srv)).furnished(),
				active(srv).bivouac149().state(active(srv)).bed(), piece(srv, Kind.COT) == null});
		server.computeOnServer(srv -> {
			cs().campBed = true;
			return null;
		});
		check.accept(bare && Boolean.FALSE.equals(none[0]) && Integer.valueOf(0).equals(none[1]) && Integer.valueOf(0).equals(none[2]),
				"caravanes 1.49.2 (B): the setting campProps off: the camp without furniture (" + none[1] + " pieces)");
		check.accept(noBed && Boolean.TRUE.equals(nb[0]) && Boolean.FALSE.equals(nb[1]) && Boolean.TRUE.equals(nb[2]),
				"caravanes 1.49.2 (B): the setting campBed off: furnished, no cot");

		// ---- the cost of drawing it
		Object[] cost = context.computeOnClient((MinecraftClient c) -> new Object[] {CaravanCampPropsView.frames, CaravanCampPropsView.nanos,
				CaravanCampPropsView.drawnParts});
		int frames = (Integer) cost[0];
		log.accept(String.format(Locale.ROOT, "caravanes 1.49.2 (B): the furniture drawn in %d frames, %.1f µs and %.0f parts a frame (submission)", frames,
				frames == 0 ? 0 : (Long) cost[1] / 1000.0 / frames, frames == 0 ? 0 : (Integer) cost[2] / (double) frames));
		int[] k2 = counters(server);
		log.accept("caravanes 1.49.2 (B): pieces clicked " + (k2[0] - k0[0]) + ", seated " + (k2[1] - k0[1]) + ", on the cot " + (k2[2] - k0[2])
				+ ", at the hay " + (k2[3] - k0[3]) + ", at the trough " + (k2[4] - k0[4]) + ", lights set " + (k2[5] - k0[5]) + ", taken back "
				+ (k2[6] - k0[6]));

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
		log.accept("caravanes 1.49.2 (B): done");
	}
}
