package fr.medievalships.test;

import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.function.Function;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.GameOptions;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.Hand;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.biome.Biome;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanPatinaServer;
import fr.medievalships.client.render.CaravanPatinaEffects;
import fr.medievalships.client.render.CaravanPatinaView;
import fr.medievalships.client.vehicle.VehicleCamera;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanPatina;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.CaravanWeather;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the patina in 1.49.0 (team A; part of the scenario {@code caravanes}, on a strip of its own south of the
 * caravans' platform, built here and flattened again after):
 *
 * <ul>
 * <li>a drive at the gallop with the real keys over sand, then mud, then a clear ford, snow on the roof: the dust gathers on
 * the sand (a cloud of it behind the wheels), the mud on the mud (covering some of the dust), the ford washes it, the snow
 * falls off at the gallop (a burst, clumps); no breath by day in a mild country;</li>
 * <li>kept with the owner's caravans: dismissed, summoned again, the same patina;</li>
 * <li>seen: clean, muddy, dusty, snowy (the client's overlay quads), synced to the client;</li>
 * <li>washed by its owner's real right click: a water bucket (kept), a dry sponge (wet after);</li>
 * <li>the horse's breath at night in a cool country (none there by day);</li>
 * <li>what it costs: the client's overlay per caravan and frame, the server's step per caravan.</li>
 * </ul>
 *
 * The patina is off for the tests before it ({@link #off}, their captures as in 1.48.1), on here, then as it was. The
 * captures are named {@code caravanes_149_<view>}. Called from {@link CaravanGameTest}.
 */
final class CaravanPatinaGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;
	/** {@link #team} fields. */
	private static final int TZ = 2, SPEED = 3, MUD = 4, DUST = 5, SNOW = 6;
	/** The patina's setting before {@link #off}. */
	private static boolean patinaBefore = true;

	private CaravanPatinaGameTest() {
	}

	/** At the start of the scenario: the patina off for the tests before 1.49 (their captures as they were); {@link #run} puts it back. */
	static void off() {
		CaravanSettings cs = ConfigManager.server().caravanes;
		patinaBefore = cs.patina;
		cs.patina = false;
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static CaravanEntity active(MinecraftServer srv) {
		return CaravanApi.active(player(srv).getUuid());
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.3f", v);
	}

	private static void fill(TestServerContext server, int x1, int y1, int z1, int x2, int y2, int z2, String block) {
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d %s", x1, y1, z1, x2, y2, z2, block));
	}

	/** The player's caravan on the server: {x, y, z, speed, mud, dust, snow}; null when none. */
	private static double[] team(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			double[] l = CaravanPatinaServer.levels(c);
			return new double[] {c.getX(), c.getY(), c.getZ(), c.forwardSpeed(), l[0], l[1], l[2]};
		});
	}

	/** The patina's levels on the server {mud, dust, snow, wash ticks left, kept (1/0)}; null without a caravan. */
	private static double[] levels(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? null : CaravanPatinaServer.levels(c);
		});
	}

	/** Sets the patina of the player's caravan (and its snow), synced at once, the weather frozen or not. */
	private static void set(TestServerContext server, double mud, double dust, double snow, boolean frozen) {
		server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c != null) {
				CaravanPatinaServer.test(c, mud, dust, snow, frozen);
			}
			return null;
		});
	}

	/** The client's counters: {dust clouds, spray, breaths, clumps, snow bursts, bodies, horses, ns, dirt quads, snow quads}. */
	private static long[] client(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> new long[] {CaravanPatinaEffects.dust, CaravanPatinaEffects.spray, CaravanPatinaEffects.breaths,
				CaravanPatinaEffects.clumps, CaravanPatinaEffects.snowBursts, CaravanPatinaView.bodies, CaravanPatinaView.horses, CaravanPatinaView.nanos,
				CaravanPatinaView.dirtQuads(), CaravanPatinaView.snowQuads()});
	}

	/** The weather's number of the player's caravan as the client has it (-1 when it has none yet). */
	private static long clientWeather(ClientGameTestContext context, int id) {
		return context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			return e instanceof CaravanEntity ce ? ce.weatherPacked() & 0xFFFFFFFFL : -1L;
		});
	}

	/** Summons the player's royal caravan facing +Z at (x, z); seats him on its bench when {@code board}; its id (-1: none). */
	private static int summon(TestServerContext server, double x, double z, boolean board) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(x, Y, z), 0f);
			if (c == null || board && !CaravanApi.board(c, player(srv))) {
				return -1;
			}
			return c.getId();
		});
	}

	private static void dismiss(TestServerContext server) {
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			return null;
		});
	}

	/** A quick tap of a key (held two ticks), then {@code gap} ticks. */
	private static void tap(ClientGameTestContext context, Function<GameOptions, KeyBinding> key, int taps, int gap) {
		for (int i = 0; i < taps; i++) {
			context.getInput().holdKey(key);
			context.waitTicks(2);
			context.getInput().releaseKey(key);
			context.waitTicks(gap);
		}
	}

	/** A capture from the side while driving: the pilot camera turned round by the free look, then turned back. */
	private static void sideShot(ClientGameTestContext context, Consumer<String> shot, String name) {
		final int steps = 10;
		context.runOnClient((MinecraftClient c) -> {
			for (int i = 0; i < steps; i++) {
				VehicleCamera.look(c.player, 60, 0);
			}
		});
		context.waitTicks(4);
		shot.accept(name);
		context.runOnClient((MinecraftClient c) -> {
			for (int i = 0; i < steps; i++) {
				VehicleCamera.look(c.player, -60, 0);
			}
		});
	}

	/** A capture from caravan coordinates (+X its left, +Z its front): the eye, the point looked at; false without a caravan. */
	private static boolean capture(ClientGameTestContext context, TestServerContext server, Consumer<String> shot, String name, double ex, double ey,
			double ez, double tx, double ty, double tz, int wait) {
		double[] v = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			double[] e = c.pose().toWorld(ex, ey, ez);
			double[] t = c.pose().toWorld(tx, ty, tz);
			return new double[] {e[0], e[1], e[2], t[0], t[1], t[2]};
		});
		if (v == null) {
			return false;
		}
		JungleGameTest.look(server, v[0], v[1], v[2], v[3], v[4], v[5]);
		context.waitTicks(wait);
		shot.accept(name);
		return true;
	}

	/** The real right click on the body's left side, from two blocks away (the finery's way). */
	private static void clickBody(ClientGameTestContext context, TestServerContext server) {
		double[] e = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] b = c.spec().bodyBounds();
			double cz = (b[2] + b[5]) / 2;
			ShipPose p = c.pose();
			double[] eye = p.toWorld(b[3] + 2.0, 0, cz);
			double[] target = p.toWorld(b[3] - 0.2, 0, cz);
			return new double[] {eye[0], c.getY() + 1.62, eye[2], target[0], c.getY() + 0.9, target[2]};
		});
		JungleGameTest.look(server, e[0], e[1], e[2], e[3], e[4], e[5]);
		context.waitTicks(10);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(3);
	}

	private static void hold(TestServerContext server, ItemStack stack) {
		server.computeOnServer(srv -> {
			player(srv).setStackInHand(Hand.MAIN_HAND, stack.copy());
			return null;
		});
	}

	private static String hand(TestServerContext server) {
		return server.computeOnServer(srv -> {
			ItemStack s = player(srv).getMainHandStack();
			return s.isEmpty() ? "-" : String.valueOf(s.getItem());
		});
	}

	/** The biome at a place (its id) and its temperature, on the server. */
	private static Object[] biome(TestServerContext server, int x, int z) {
		return server.computeOnServer(srv -> {
			var e = srv.getOverworld().getBiome(new BlockPos(x, Y + 1, z));
			Biome b = e.value();
			return new Object[] {e.getKey().map(k -> k.getValue().toString()).orElse("minecraft:plains"), b.getTemperature(),
					b.isCold(new BlockPos(x, Y + 1, z), srv.getOverworld().getSeaLevel())};
		});
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final int sx0 = x0 + 20, sx1 = x0 + 70, sz0 = z0 + 190, sz1 = z0 + 330;
		// the lane: stone to break into a gallop, sand, mud, stone, a clear ford (its bed stone), stone to stop
		final int lx = x0 + 32, sand0 = sz0 + 20, sand1 = sand0 + 29, mud0 = sand1 + 1, mud1 = mud0 + 29, ford0 = mud1 + 5, ford1 = ford0 + 13;
		// the spot: a cool country (taiga) for the captures, the washing and the breath
		final int px = x0 + 58, pz = sz0 + 30, bx0 = x0 + 46, bx1 = x0 + 70, bz0 = sz0 + 14, bz1 = sz0 + 46;
		CaravanSettings cs = ConfigManager.server().caravanes;
		final double speedBefore = cs.patinaSpeed;
		final boolean washBefore = cs.patinaWash, particlesBefore = cs.patinaParticles;
		cs.patina = true;
		cs.patinaWash = true;
		cs.patinaParticles = true;
		server.runCommand("ride @p dismount");
		dismiss(server);
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("weather clear");
		server.runCommand("clear @a");
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", sx0, sz0, sx1, sz1));
		JungleGameTest.tp(server, lx + 0.5, Y + 10, sz0 + 2, 0, 30);
		context.waitTicks(20);
		JungleGameTest.platform(context, server, sx0, sz0, sx1, sz1);
		server.computeOnServer(srv -> {
			CaravanPatinaServer.forget(srv.getOverworld(), player(srv).getUuid());
			return null;
		});
		Object[] laneBiome = biome(server, lx, sand0);
		final String spotBiome = String.valueOf(biome(server, px, pz)[0]);
		long steps0 = CaravanPatinaServer.steps149, stepNs0 = CaravanPatinaServer.stepNanos;

		// ---- the drive: sand, mud, a ford, snow on the roof, at the gallop with the real keys
		cs.patinaSpeed = 2.5;
		fill(server, lx - 5, GROUND, sand0, lx + 5, GROUND, sand1, "minecraft:sand");
		fill(server, lx - 5, GROUND, mud0, lx + 5, GROUND, mud1, "minecraft:mud");
		fill(server, lx - 5, GROUND, ford0, lx + 5, GROUND, ford1, "minecraft:water");
		JungleGameTest.tp(server, lx + 3.5, Y, sz0 + 2, 0, 0);
		context.waitTicks(5);
		int id = summon(server, lx + 0.5, sz0 + 6.5, true);
		check.accept(id >= 0, "caravanes 1.49 (A): a royal caravan at the start of the lane, the player on its bench");
		context.waitTicks(10);
		set(server, 0, 0, 0.8, false);
		context.waitTicks(4);
		double[] start = team(server);
		long[] k0 = client(context);
		long bursts0 = CaravanPatinaServer.snowBursts;
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		tap(context, o -> o.forwardKey, 3, 2);
		double maxDust = 0, dustAtMud = -1, mudAtFord = -1, dustAtFord = -1, gallopSpeed = 0;
		long[] kSand0 = null, kSand1 = null;
		boolean dustShot = false;
		double[] s = team(server);
		for (int t = 0; t < 1400 && s != null && s[TZ] < ford1 + 4; t++) {
			context.waitTick();
			s = team(server);
			if (s == null) {
				break;
			}
			maxDust = Math.max(maxDust, s[DUST]);
			gallopSpeed = Math.max(gallopSpeed, s[SPEED]);
			if (kSand0 == null && s[TZ] >= sand0) {
				kSand0 = client(context);
			}
			if (kSand1 == null && s[TZ] >= sand1) {
				kSand1 = client(context);
			}
			if (dustAtMud < 0 && s[TZ] >= mud0 - 1) {
				dustAtMud = s[DUST];
			}
			if (mudAtFord < 0 && s[TZ] >= ford0 - 2) {
				mudAtFord = s[MUD];
				dustAtFord = s[DUST];
			}
			if (!dustShot && s[TZ] >= sand0 + 9) {
				dustShot = true;
				context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
				shot.accept("caravanes_149_poussiere_galop");
				sideShot(context, shot, "caravanes_149_poussiere_galop_cote");
				context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
			}
		}
		double[] end = team(server);
		long[] k1 = client(context);
		long bursts1 = CaravanPatinaServer.snowBursts;
		log.accept("caravanes 1.49 (A): the drive (patinaSpeed 2.5, " + laneBiome[0] + " " + laneBiome[1] + "): gallop " + f(gallopSpeed) + " b/t; dust "
				+ f(maxDust) + " after the sand, " + f(dustAtFord) + " after the mud; mud " + f(mudAtFord) + " before the ford, "
				+ (end == null ? "-" : f(end[MUD])) + " after it; snow " + (start == null ? "-" : f(start[SNOW])) + " -> " + (end == null ? "-" : f(end[SNOW]))
				+ "; " + (bursts1 - bursts0) + " bursts (server), " + (k1[4] - k0[4]) + " (client), " + (k1[3] - k0[3]) + " clumps; "
				+ (kSand0 == null || kSand1 == null ? "-" : String.valueOf(kSand1[0] - kSand0[0])) + " dust clouds on the sand, " + (k1[0] - k0[0])
				+ " in all; " + (k1[2] - k0[2]) + " breaths; at z " + (end == null ? "-" : f(end[TZ] - sz0)));
		check.accept(end != null && end[TZ] >= ford1 + 3, "caravanes 1.49 (A): the lane driven to its end, through the ford");
		check.accept(maxDust >= 0.2 && dustAtMud >= 0.2, "caravanes 1.49 (A): the dust gathers on the sand (" + f(maxDust) + ")");
		check.accept(kSand0 != null && kSand1 != null && kSand1[0] - kSand0[0] >= 10, "caravanes 1.49 (A): a cloud of dust behind the wheels on the "
				+ "sand at the gallop (" + (kSand0 == null || kSand1 == null ? "-" : String.valueOf(kSand1[0] - kSand0[0])) + " puffs)");
		check.accept(mudAtFord >= 0.4, "caravanes 1.49 (A): the mud gathers on the mud (" + f(mudAtFord) + ")");
		check.accept(dustAtFord >= 0 && dustAtFord < maxDust - 0.1, "caravanes 1.49 (A): the mud covers some of the dust (" + f(maxDust) + " -> "
				+ f(dustAtFord) + ")");
		check.accept(end != null && mudAtFord - end[MUD] >= 0.2, "caravanes 1.49 (A): the clear ford washes the mud (" + f(mudAtFord) + " -> "
				+ (end == null ? "-" : f(end[MUD])) + ")");
		check.accept(start != null && end != null && start[SNOW] - end[SNOW] >= 0.2 && bursts1 > bursts0,
				"caravanes 1.49 (A): the roof's snow falls off at the gallop, a burst first (" + (start == null ? "-" : f(start[SNOW])) + " -> "
						+ (end == null ? "-" : f(end[SNOW])) + ", " + (bursts1 - bursts0) + " bursts)");
		check.accept(k1[3] - k0[3] > 0, "caravanes 1.49 (A): clumps of snow seen falling off the roof (" + (k1[3] - k0[3]) + ")");
		boolean mild = laneBiome[1] instanceof Float tl && tl >= CaravanPatina.COOL_TEMPERATURE && !Boolean.TRUE.equals(laneBiome[2]);
		check.accept(!mild || k1[2] == k0[2], "caravanes 1.49 (A): no breath by day in a mild country (" + (k1[2] - k0[2]) + ")");
		tap(context, o -> o.backKey, 3, 3);
		context.waitTicks(40);

		// ---- kept with the owner's caravans: dismissed, summoned again (on the spot), the same patina
		set(server, 0.62, 0.35, 0.4, true);
		context.waitTicks(2);
		Object[] kept = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			double[] l = CaravanPatinaServer.levels(c);
			CaravanApi.dismiss(player(srv));
			return new Object[] {l, CaravanPatinaServer.saved(c)};
		});
		server.runCommand("ride @p dismount");
		server.runCommand(String.format(Locale.ROOT, "fillbiome %d %d %d %d %d %d minecraft:taiga", bx0, -64, bz0, bx1, GROUND + 20, bz1));
		JungleGameTest.tp(server, px + 6.5, Y, pz - 4, 0, 0);
		context.waitTicks(10);
		long restores0 = CaravanPatinaServer.restores;
		id = summon(server, px + 0.5, pz + 0.5, false);
		double[] back = levels(server);
		double[] before = kept == null ? null : (double[]) kept[0];
		String saved = kept == null ? "-" : String.valueOf(kept[1]);
		log.accept("caravanes 1.49 (A): kept: " + (before == null ? "-" : f(before[0]) + " " + f(before[1]) + " " + f(before[2])) + " saved \"" + saved
				+ "\", back " + (back == null ? "-" : f(back[0]) + " " + f(back[1]) + " " + f(back[2]) + " (kept " + (int) back[4] + ")"));
		check.accept(before != null && !saved.isEmpty() && !"-".equals(saved), "caravanes 1.49 (A): the patina saved when the caravan is dismissed (\""
				+ saved + "\")");
		check.accept(before != null && back != null && Math.abs(back[0] - before[0]) < 0.011 && Math.abs(back[1] - before[1]) < 0.011
				&& Math.abs(back[2] - before[2]) < 0.011 && back[4] == 1 && CaravanPatinaServer.restores > restores0,
				"caravanes 1.49 (A): summoned again, the same mud, dust and snow");

		// ---- seen: clean, muddy, dusty, snowy (the same views), synced to the client
		server.runCommand("gamemode spectator @a");
		context.runOnClient((MinecraftClient c) -> {
			c.options.setPerspective(Perspective.FIRST_PERSON);
			c.options.hudHidden = true;
		});
		set(server, 0, 0, 0, true);
		context.waitTicks(10);
		long[] c0 = client(context);
		boolean shots = capture(context, server, shot, "caravanes_149_propre", 5.6, 1.6, 4.4, 0.0, 0.9, 0.3, 30);
		long[] c1 = client(context);
		check.accept(shots && c1[8] == c0[8] && c1[9] == c0[9], "caravanes 1.49 (A): a clean caravan has no patina drawn (" + (c1[8] - c0[8]) + ")");

		set(server, 0.85, 0.1, 0, true);
		context.waitTicks(4);
		long w = clientWeather(context, id);
		check.accept(w >= 0 && Math.abs(CaravanWeather.mud((int) w) - 0.85) < 0.011, "caravanes 1.49 (A): the mud synced to the client ("
				+ (w < 0 ? "-" : f(CaravanWeather.mud((int) w))) + ")");
		shots &= capture(context, server, shot, "caravanes_149_boueuse", 5.6, 1.6, 4.4, 0.0, 0.9, 0.3, 20);
		shots &= capture(context, server, shot, "caravanes_149_boueuse_profil", 6.2, 1.1, -0.3, 0.0, 0.8, -0.3, 15);
		long[] c2 = client(context);
		check.accept(c2[8] > c1[8] && c2[6] > c1[6], "caravanes 1.49 (A): the mud drawn on the wheels, the body and the horse's legs (" + (c2[8] - c1[8])
				+ " quads, " + (c2[6] - c1[6]) + " horses)");

		set(server, 0, 0.8, 0, true);
		context.waitTicks(4);
		w = clientWeather(context, id);
		check.accept(w >= 0 && Math.abs(CaravanPatina.dust((int) w) - 0.8) < 0.011, "caravanes 1.49 (A): the dust synced to the client ("
				+ (w < 0 ? "-" : f(CaravanPatina.dust((int) w))) + ")");
		long[] c3 = client(context);
		shots &= capture(context, server, shot, "caravanes_149_poussiereuse", 5.6, 1.6, 4.4, 0.0, 0.9, 0.3, 20);
		long[] c4 = client(context);
		check.accept(c4[8] > c3[8], "caravanes 1.49 (A): the dust drawn (" + (c4[8] - c3[8]) + " quads)");

		set(server, 0, 0, 1, true);
		long[] c5 = client(context);
		shots &= capture(context, server, shot, "caravanes_149_enneigee", 3.6, 6.0, -4.6, 0.0, 2.8, -0.4, 30);
		long[] c6 = client(context);
		check.accept(c6[9] > c5[9], "caravanes 1.49 (A): the snow lies on the up faces of the caravan (" + (c6[9] - c5[9]) + " quads)");

		// ---- what it costs on the client: muddy, dusty and snowy at once, the same view, a while
		long[] b0 = context.computeOnClient((MinecraftClient c) -> new long[] {CaravanPatinaView.rebakes(), CaravanPatinaView.bakeNanos()});
		set(server, 0.8, 0.5, 0.8, true);
		capture(context, server, s2 -> {
		}, "-", 5.6, 1.6, 4.4, 0.0, 0.9, 0.3, 20);
		long[] b1 = context.computeOnClient((MinecraftClient c) -> new long[] {CaravanPatinaView.rebakes(), CaravanPatinaView.bakeNanos()});
		double bake = (b1[1] - b0[1]) / 1e3 / Math.max(1, b1[0] - b0[0]);
		long[] m0 = client(context);
		context.waitTicks(80);
		long[] m1 = client(context);
		double passes = Math.max(1, m1[5] - m0[5]);
		double perCaravan = (m1[7] - m0[7]) / 1e3 / passes;
		double quads = ((m1[8] - m0[8]) + (m1[9] - m0[9])) / passes;
		long steps1 = CaravanPatinaServer.steps149, stepNs1 = CaravanPatinaServer.stepNanos;
		double step = (stepNs1 - stepNs0) / 1e3 / Math.max(1, steps1 - steps0);
		log.accept(String.format(Locale.ROOT, "caravanes 1.49 (A): cost: the client's patina %.1f µs per caravan and frame (body and horse, %.0f frames, %.0f "
				+ "quads), %.0f µs to make its layer again when a level changes (%d times); the server's step %.2f µs per caravan every half second (%d "
				+ "steps)", perCaravan, passes, quads, bake, b1[0] - b0[0], step, steps1 - steps0));
		check.accept(m1[5] - m0[5] >= 20 && perCaravan < 1000, String.format(Locale.ROOT, "caravanes 1.49 (A): the client's patina is measured (%.1f µs per "
				+ "caravan and frame)", perCaravan));
		check.accept(steps1 > steps0 && step < 200, String.format(Locale.ROOT, "caravanes 1.49 (A): the server's step is measured and small (%.2f µs)", step));

		// ---- washed by its owner: a water bucket (kept), then a dry sponge (wet after)
		set(server, 0.8, 0.5, 0.3, true);
		server.runCommand("gamemode survival @a");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		hold(server, new ItemStack(Items.WATER_BUCKET));
		context.waitTicks(3);
		long washes0 = CaravanPatinaServer.washes;
		clickBody(context, server);
		double[] washing = levels(server);
		server.runCommand("gamemode spectator @a");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		shots &= capture(context, server, shot, "caravanes_149_lavage", 5.6, 1.6, 4.4, 0.0, 0.9, 0.3, 5);
		context.waitTicks(40);
		double[] washed = levels(server);
		server.runCommand("gamemode survival @a");
		context.waitTicks(3);
		String bucket = hand(server);
		log.accept("caravanes 1.49 (A): the bucket: " + (washing == null ? "-" : f(washing[0]) + " " + f(washing[1]) + " " + f(washing[2]) + ", "
				+ (int) washing[3] + " ticks left") + " -> " + (washed == null ? "-" : f(washed[0]) + " " + f(washed[1]) + " " + f(washed[2])) + ", "
				+ (CaravanPatinaServer.washes - washes0) + " washes, hand " + bucket);
		check.accept(washing != null && washing[3] > 0 && CaravanPatinaServer.washes > washes0, "caravanes 1.49 (A): the owner's water bucket starts "
				+ "a wash (" + (CaravanPatinaServer.washes - washes0) + ")");
		check.accept(washed != null && washed[0] < 0.02 && washed[1] < 0.02 && washed[2] < 0.05, "caravanes 1.49 (A): washed clean, its snow too ("
				+ (washed == null ? "-" : f(washed[0]) + " " + f(washed[1]) + " " + f(washed[2])) + ")");
		check.accept(String.valueOf(Items.WATER_BUCKET).equals(bucket), "caravanes 1.49 (A): the bucket kept full (" + bucket + ")");

		set(server, 0.5, 0.3, 0, true);
		hold(server, new ItemStack(Items.SPONGE));
		context.waitTicks(3);
		clickBody(context, server);
		context.waitTicks(40);
		double[] sponged = levels(server);
		String sponge = hand(server);
		check.accept(sponged != null && sponged[0] < 0.02 && sponged[1] < 0.02 && String.valueOf(Items.WET_SPONGE).equals(sponge),
				"caravanes 1.49 (A): a dry sponge washes it too, and comes back wet (" + (sponged == null ? "-" : f(sponged[0]) + " " + f(sponged[1]))
						+ ", hand " + sponge + ")");
		server.runCommand("clear @a");

		// ---- the breath: none by day in a cool country, at night yes
		server.runCommand("gamemode spectator @a");
		Object[] spot = biome(server, px, pz);
		JungleGameTest.tp(server, px + 6.5, Y + 1, pz + 6, 120, 10);
		context.waitTicks(10);
		long[] d0 = client(context);
		context.waitTicks(150);
		long[] d1 = client(context);
		server.runCommand("time set 18000");
		context.waitTicks(10);
		double[] horse = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			CaravanSpec sp = c.spec();
			return new double[] {sp.hitch()[2] + sp.horseDistance()};
		});
		double hz = horse == null ? 4 : horse[0];
		double[] v = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			double[] e = c.pose().toWorld(2.6, 2.0, hz + 3.0);
			double[] t = c.pose().toWorld(0, 1.5, hz + 1.1);
			return new double[] {e[0], e[1], e[2], t[0], t[1], t[2]};
		});
		boolean breathShot = false;
		long[] n0 = client(context);
		if (v != null) {
			JungleGameTest.look(server, v[0], v[1], v[2], v[3], v[4], v[5]);
			context.waitTicks(5);
			long last = client(context)[2];
			for (int t = 0; t < 300 && !breathShot; t++) {
				context.waitTick();
				long now = client(context)[2];
				if (now > last) {
					context.waitTicks(3);
					shot.accept("caravanes_149_buee_nuit");
					breathShot = true;
				}
				last = now;
			}
		}
		long[] n1 = client(context);
		log.accept("caravanes 1.49 (A): the breath at the spot (" + spot[0] + " " + spot[1] + "): " + (d1[2] - d0[2]) + " by day, " + (n1[2] - n0[2])
				+ " at night");
		check.accept(d1[2] == d0[2], "caravanes 1.49 (A): no breath by day in a cool country (" + (d1[2] - d0[2]) + ")");
		check.accept(breathShot && n1[2] > n0[2], "caravanes 1.49 (A): the horse's breath shows at night in a cool country, captured (" + (n1[2] - n0[2])
				+ ")");
		check.accept(shots, "caravanes 1.49 (A): the patina's views captured");

		// ---- clean up: the saved patina forgotten, the strip as it was, the settings back
		server.runCommand("time set 6000");
		dismiss(server);
		server.computeOnServer(srv -> {
			CaravanPatinaServer.forget(srv.getOverworld(), player(srv).getUuid());
			return null;
		});
		server.runCommand(String.format(Locale.ROOT, "fillbiome %d %d %d %d %d %d %s", bx0, -64, bz0, bx1, GROUND + 20, bz1, spotBiome));
		server.runCommand("gamemode creative @a");
		server.runCommand("clear @a");
		JungleGameTest.platform(context, server, sx0, sz0, sx1, sz1);
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", sx0, sz0, sx1, sz1));
		cs.patinaSpeed = speedBefore;
		cs.patinaWash = washBefore;
		cs.patinaParticles = particlesBefore;
		cs.patina = patinaBefore;
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = false;
			c.options.setPerspective(Perspective.FIRST_PERSON);
		});
		context.waitTicks(5);
		log.accept("caravanes 1.49 (A): done");
	}
}
