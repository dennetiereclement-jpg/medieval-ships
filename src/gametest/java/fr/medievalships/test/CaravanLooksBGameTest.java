package fr.medievalships.test;

import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.render.CaravanLifeView;
import fr.medievalships.core.caravan.CaravanLanterns;
import fr.medievalships.core.caravan.CaravanType;

/**
 * The looks of the caravans 6 to 10 (1.48.0, team B; part of the scenario {@code caravanes}, on a strip of its own south of
 * the terrain's): each of them summoned alone on a flat stone floor and captured from the same five places, in caravan
 * coordinates (+X its left, +Z its front): three quarters from the front left, the left profile, three quarters from the
 * rear right seen low (the underside, the wheels), the night (its lanterns and windows lit), the snow on its roof (the
 * 1.46 snow still lying on the roof boxes of the new models). The captures are named {@code caravanes_148_b_<id>_<view>}.
 * Called from {@link CaravanGameTest}.
 */
final class CaravanLooksBGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;
	private static final List<CaravanType> MINE = List.of(CaravanType.INDUSTRIELLE, CaravanType.RUINES, CaravanType.CORSAIRE,
			CaravanType.ARCHIMAGE, CaravanType.CHASSEUR_DRAGONS);

	private CaravanLooksBGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	/** Eye and target in world coordinates from caravan coordinates {eye x, y, z, target x, y, z}; null without a caravan. */
	private static double[] view(TestServerContext server, double ex, double ey, double ez, double tx, double ty, double tz) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.active(player(srv));
			if (c == null) {
				return null;
			}
			double[] e = c.pose().toWorld(ex, ey, ez);
			double[] t = c.pose().toWorld(tx, ty, tz);
			return new double[] {e[0], e[1], e[2], t[0], t[1], t[2]};
		});
	}

	private static boolean capture(ClientGameTestContext context, TestServerContext server, Consumer<String> shot, String name,
			double ex, double ey, double ez, double tx, double ty, double tz, int wait) {
		double[] v = view(server, ex, ey, ez, tx, ty, tz);
		if (v == null) {
			return false;
		}
		JungleGameTest.look(server, v[0], v[1], v[2], v[3], v[4], v[5]);
		context.waitTicks(wait);
		shot.accept(name);
		return true;
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final int sx0 = x0 + 108, sx1 = x0 + 148, sz0 = z0 + 130, sz1 = z0 + 170;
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
		server.runCommand("gamemode spectator @a");
		context.runOnClient((MinecraftClient c) -> {
			c.options.setPerspective(Perspective.FIRST_PERSON);
			c.options.hudHidden = true;
		});
		int shots = 0;
		for (CaravanType type : MINE) {
			String n = "caravanes_148_b_" + type.id() + "_";
			server.runCommand("time set 6000");
			boolean summoned = server.computeOnServer(srv -> CaravanApi.summon(player(srv), type, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f) != null);
			check.accept(summoned, "caravanes 1.48 (B): " + type.id() + " summoned on its strip");
			if (!summoned) {
				continue;
			}
			JungleGameTest.tp(server, cx + 8, Y + 3, cz + 6, 120, 15);
			context.waitTicks(40);
			// by day: three quarters front left, left profile, three quarters rear right seen low
			shots += capture(context, server, shot, n + "avant", 4.3, 3.4, 5.6, 0.0, 2.1, 0.4, 30) ? 1 : 0;
			shots += capture(context, server, shot, n + "profil", 6.4, 2.5, -0.1, 0.0, 2.2, -0.1, 20) ? 1 : 0;
			shots += capture(context, server, shot, n + "arriere_basse", -3.6, 0.75, -4.9, 0.0, 1.8, -0.7, 20) ? 1 : 0;
			// the snow on the roof, seen from above the rear left
			long s0 = context.computeOnClient((MinecraftClient c) -> CaravanLifeView.snowQuads);
			server.computeOnServer(srv -> {
				CaravanApi.active(player(srv)).testWeather(1, 0, 0, true);
				return null;
			});
			shots += capture(context, server, shot, n + "neige", 3.4, 6.2, -4.3, 0.0, 3.3, -0.4, 30) ? 1 : 0;
			long s1 = context.computeOnClient((MinecraftClient c) -> CaravanLifeView.snowQuads);
			check.accept(s1 > s0, "caravanes 1.48 (B): " + type.id() + ": the snow lies on its roof (" + (s1 - s0) + " quads)");
			server.computeOnServer(srv -> {
				CaravanApi.active(player(srv)).testWeather(0, 0, 0, true);
				return null;
			});
			// the night: its lanterns and its windows lit (somebody inside), three quarters front right
			server.runCommand("time set 18000");
			boolean lit = server.computeOnServer(srv -> {
				CaravanEntity c = CaravanApi.active(player(srv));
				c.testLights(true, true);
				return CaravanLanterns.outsideLit(c.lightsPacked());
			});
			check.accept(lit, "caravanes 1.48 (B): " + type.id() + ": its lanterns lit at night");
			shots += capture(context, server, shot, n + "nuit", -4.4, 2.9, 4.8, 0.0, 2.1, 0.0, 40) ? 1 : 0;
			server.computeOnServer(srv -> {
				CaravanEntity c = CaravanApi.active(player(srv));
				c.testLights(true, null);
				return null;
			});
			server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
			context.waitTicks(10);
		}
		log.accept("caravanes 1.48 (B): " + shots + " captures of the caravans 6 to 10");
		check.accept(shots == 5 * MINE.size(), "caravanes 1.48 (B): the five views of each of the five caravans captured (" + shots + ")");

		// ---- clean up
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		server.runCommand("time set 6000");
		server.runCommand("gamemode creative @a");
		JungleGameTest.tp(server, cx, Y, cz, 0, 0);
		context.waitTicks(5);
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", sx0, sz0, sx1, sz1));
	}
}
