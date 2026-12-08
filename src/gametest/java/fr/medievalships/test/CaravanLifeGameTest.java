package fr.medievalships.test;

import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanChatterEvents;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.caravan.CaravanWhistle;
import fr.medievalships.client.caravan.CaravanLifeClient;
import fr.medievalships.client.render.CaravanChatterView;
import fr.medievalships.client.render.CaravanLifeView;
import fr.medievalships.client.render.CaravanRenderer;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanChatter.Situation;
import fr.medievalships.core.caravan.CaravanLanterns;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.CaravanWeather;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of life aboard and the weather (1.46.0, team C; part of the scenario {@code caravanes}, on its platform):
 * the lanterns lit at dusk one after the other (the striker heard, the driver's arm raised, his words), out by day, the
 * inside one while somebody sits inside at night, always lit with {@code lanternsAuto} off; the rain setting in noticed and
 * the driver's words about it in his bubble; the body wet under the rain; the snow on the roof, the wet and muddy body
 * drawn; the hand to the mouth of the player who whistles; the horse's companion events ({@link CaravanChatterEvents}).
 * Captures: {@code caravanes_18_parole_pluie}, {@code caravanes_19_lanternes_jour}, {@code caravanes_19_lanternes_nuit} (the
 * royal caravan's hanging lanterns), {@code caravanes_19_lanternes_verre_jour}, {@code caravanes_19_lanternes_verre_nuit} (the
 * archmage's, with glass of their own), {@code caravanes_20_neige_toit}, {@code caravanes_20_mouillee_boueuse}, {@code caravanes_21_geste_sifflet}. Called from
 * {@link CaravanGameTest}.
 */
final class CaravanLifeGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;

	private CaravanLifeGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static CaravanEntity active(MinecraftServer srv) {
		return CaravanApi.active(player(srv).getUuid());
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.2f", v);
	}

	private static CaravanEntity clientCaravan(MinecraftClient c, int id) {
		Entity e = c.world == null ? null : c.world.getEntityById(id);
		return e instanceof CaravanEntity ce ? ce : null;
	}

	/** Beside the caravan (its left, {@code d} blocks, {@code up} above its floor), looking at its middle: {eye, target}. */
	private static double[] beside(TestServerContext server, double d, double up, double targetUp) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] eye = c.pose().toWorld(d, up, -0.8);
			double[] at = c.pose().toWorld(0, targetUp, 0.3);
			return new double[] {eye[0], eye[1], eye[2], at[0], at[1], at[2]};
		});
	}

	/** The same beside a caravan of the world by its id (the side away from the player's own: {@code d} negative). */
	private static double[] besideOf(TestServerContext server, int id, double d, double up, double targetUp) {
		return server.computeOnServer(srv -> {
			if (!(srv.getOverworld().getEntityById(id) instanceof CaravanEntity c)) {
				return null;
			}
			double[] eye = c.pose().toWorld(d, up, -0.8);
			double[] at = c.pose().toWorld(0, targetUp, 0.3);
			return new double[] {eye[0], eye[1], eye[2], at[0], at[1], at[2]};
		});
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final double cx = x0 + 8.5, cz = z0 + 18.5;
		boolean auto = ConfigManager.server().caravanes.lanternsAuto;
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("weather clear");
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.lanternsAuto = true;
			ConfigManager.server().caravanes.situationTalk = true;
			CaravanApi.dismiss(player(srv));
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
			return c != null && CaravanApi.board(c, player(srv));
		});
		// a caravan whose lanterns have glass of their own (the archmage's), on the other side of the royal one, nobody aboard
		int glassId = server.computeOnServer(srv -> {
			double[] at = active(srv).pose().toWorld(-7.5, 0, 0);
			CaravanManager.Result r = CaravanManager.summonAt(player(srv), CaravanType.ARCHIMAGE, srv.getOverworld(), at[0], Y, at[2], 0f, true);
			return r.ok() ? r.caravan().getId() : -1;
		});
		check.accept(glassId >= 0, "caravanes 1.46: the archmage's caravan beside, for its lanterns' glass");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		// the driver busy a moment after boarding (QUIET_TICKS), the lanterns looked at (every second)
		context.waitTicks(80);
		int id = server.computeOnServer(srv -> active(srv).getId());
		boolean outByDay = server.computeOnServer(srv -> !CaravanLanterns.outsideLit(active(srv).lightsPacked()));
		check.accept(outByDay, "caravanes 1.46: by day the outside lanterns are out");

		// ---- dusk: lit one after the other, the striker heard, the driver's arm raised, his words
		long[] c0 = context.computeOnClient((MinecraftClient c) -> new long[] {CaravanLifeClient.strikes, CaravanLifeView.lanternsLit});
		server.runCommand("time set 13000");
		long seenTime = -1;
		double arm = 0;
		for (int t = 0; t < 60 && seenTime < 0; t++) {
			context.waitTick();
			seenTime = context.computeOnClient((MinecraftClient c) -> {
				CaravanEntity e = clientCaravan(c, id);
				return e != null && CaravanLanterns.outsideLit(e.lightsPacked()) && e.lightsTime() >= 0 ? e.lightsTime() : -1L;
			});
		}
		context.waitTicks(8);
		arm = context.computeOnClient((MinecraftClient c) -> c.player == null ? 0 : CaravanLifeClient.hand(c.player, 0f).weight());
		String cause = server.computeOnServer(srv -> String.valueOf(CaravanLanterns.cause(active(srv).lightsPacked())));
		check.accept(seenTime >= 0 && "DUSK".equals(cause), "caravanes 1.46: at dusk the lanterns are lit (" + cause + ")");
		check.accept(arm > 0.5, "caravanes 1.46: the driver raises his arm to light them (" + f(arm) + ")");
		// his words: « La nuit tombe… allumons les lanternes. » or another of dusk's
		String dusk = "-";
		for (int t = 0; t < 120; t += 5) {
			context.waitTicks(5);
			dusk = server.computeOnServer(srv -> {
				CaravanChatter.Line l = active(srv).chatterLine();
				return l.situation() == null ? "-" : l.situation().name();
			});
			if ("DUSK".equals(dusk)) {
				break;
			}
		}
		check.accept("DUSK".equals(dusk), "caravanes 1.46: the driver says so at dusk (" + dusk + ")");
		context.waitTicks(40);
		long[] c1 = context.computeOnClient((MinecraftClient c) -> new long[] {CaravanLifeClient.strikes, CaravanLifeView.lanternsLit});
		check.accept(c1[0] > c0[0], "caravanes 1.46: the striker is heard at each lantern (" + (c1[0] - c0[0]) + ")");
		check.accept(c1[1] > c0[1], "caravanes 1.46: the lanterns are drawn lit (" + (c1[1] - c0[1]) + ")");

		// the inside one: while somebody sits inside at night
		boolean[] inside = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			c.testLights(false, true);
			boolean on = CaravanLanterns.insideLit(c.lightsPacked());
			c.testLights(false, false);
			boolean off = !CaravanLanterns.insideLit(c.lightsPacked());
			c.testLights(false, null);
			return new boolean[] {on, off};
		});
		check.accept(inside[0] && inside[1], "caravanes 1.46: at night the inside lantern is lit while somebody sits inside, out otherwise");

		// the night's capture: from beside, on foot (the pilot camera gives the perspective back as the client sees him get off)
		server.runCommand("ride @p dismount");
		context.waitTicks(10);
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = true;
			c.options.setPerspective(Perspective.FIRST_PERSON);
		});
		double[] side = beside(server, 5.5, 2.2, 1.6);
		JungleGameTest.look(server, side[0], side[1], side[2], side[3], side[4], side[5]);
		context.waitTicks(30);
		shot.accept("caravanes_19_lanternes_nuit");
		double[] glassSide = glassId < 0 ? null : besideOf(server, glassId, -5.5, 2.2, 1.6);
		if (glassSide != null) {
			JungleGameTest.look(server, glassSide[0], glassSide[1], glassSide[2], glassSide[3], glassSide[4], glassSide[5]);
			context.waitTicks(20);
			shot.accept("caravanes_19_lanternes_verre_nuit");
			JungleGameTest.look(server, side[0], side[1], side[2], side[3], side[4], side[5]);
			context.waitTicks(10);
		}

		// ---- dawn, day: out (the snuffed flames heard), drawn out
		long[] d0 = context.computeOnClient((MinecraftClient c) -> new long[] {CaravanLifeClient.snuffs, CaravanLifeView.lanternsOut, CaravanLifeView.lightsOut});
		server.runCommand("time set 6000");
		context.waitTicks(70);
		long[] d1 = context.computeOnClient((MinecraftClient c) -> new long[] {CaravanLifeClient.snuffs, CaravanLifeView.lanternsOut, CaravanLifeView.lightsOut});
		boolean outAgain = server.computeOnServer(srv -> !CaravanLanterns.outsideLit(active(srv).lightsPacked()));
		check.accept(outAgain && d1[0] > d0[0], "caravanes 1.46: by day they are put out again, a snuffed flame heard at each (" + (d1[0] - d0[0]) + ")");
		check.accept(d1[1] > d0[1] || d1[2] > d0[2], "caravanes 1.46: drawn out by day (lanterns " + (d1[1] - d0[1]) + ", hanging lights " + (d1[2] - d0[2]) + ")");
		shot.accept("caravanes_19_lanternes_jour");
		if (glassSide != null) {
			JungleGameTest.look(server, glassSide[0], glassSide[1], glassSide[2], glassSide[3], glassSide[4], glassSide[5]);
			context.waitTicks(20);
			shot.accept("caravanes_19_lanternes_verre_jour");
		}

		// lanternsAuto off: always lit, as in 1.45.0
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.lanternsAuto = false;
			return null;
		});
		context.waitTicks(30);
		int always = server.computeOnServer(srv -> active(srv).lightsPacked());
		check.accept(CaravanLanterns.outsideLit(always) && CaravanLanterns.insideLit(always), "caravanes 1.46: caravanes.lanternsAuto false: always lit");
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.lanternsAuto = true;
			return null;
		});
		context.waitTicks(30);

		// ---- the rain setting in: noticed by the driver; his words in the bubble; the body wet
		server.computeOnServer(srv -> CaravanApi.board(active(srv), player(srv)));
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		context.waitTicks(80);
		server.runCommand("weather rain");
		String noticed = "-";
		for (int t = 0; t < 240; t += 5) {
			context.waitTicks(5);
			noticed = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				Situation p = c.pendingSituation();
				Situation s = c.chatterLine().situation();
				return p == Situation.RAIN || s == Situation.RAIN ? "RAIN" : p + "/" + s;
			});
			if ("RAIN".equals(noticed)) {
				break;
			}
		}
		boolean rains = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return srv.getOverworld().hasRain(BlockPos.ofFloored(c.getX(), c.getY() + 4, c.getZ()));
		});
		if (rains) {
			check.accept("RAIN".equals(noticed), "caravanes 1.46: the rain setting in is noticed by the driver (" + noticed + ")");
		} else {
			log.accept("caravanes 1.46: no rain falls on the caravan here: the rain's words are only forced (" + noticed + ")");
		}
		int w0 = context.computeOnClient((MinecraftClient c) -> CaravanChatterView.wordsShown);
		String forced = server.computeOnServer(srv -> String.valueOf(active(srv).forceSituation(Situation.RAIN, 1)));
		context.waitTicks(10);
		Object[] bubble = context.computeOnClient((MinecraftClient c) -> new Object[] {CaravanChatterView.wordsShown, String.valueOf(CaravanRenderer.lastBubble),
				Text.translatable("medievalships.caravane.cocher.situation.crepuscule.1").getString()});
		shot.accept("caravanes_18_parole_pluie");
		check.accept((Integer) bubble[0] > w0 && "medievalships.caravane.cocher.situation.pluie.2".equals(bubble[1]),
				"caravanes 1.46: the rain's words in the driver's bubble (" + forced + ", « " + bubble[1] + " »)");
		check.accept("La nuit tombe… allumons les lanternes.".equals(bubble[2]), "caravanes 1.46: the words in French in every language (« " + bubble[2] + " »)");
		double wet = 0;
		if (rains) {
			for (int t = 0; t < 400 && wet < 0.9; t += 20) {
				context.waitTicks(20);
				wet = server.computeOnServer(srv -> active(srv).testWeatherLevels()[1]);
			}
			check.accept(wet >= 0.9, "caravanes 1.46: under the rain the body gets wet (" + f(wet) + ")");
		}
		server.runCommand("weather clear");

		// ---- the snow on the roof (its level set), the wet and muddy body: drawn (the rain stopped: its gradient, 100 ticks)
		server.runCommand("ride @p dismount");
		context.waitTicks(110);
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		server.computeOnServer(srv -> {
			active(srv).testWeather(1, 0, 0, true);
			return null;
		});
		long s0 = context.computeOnClient((MinecraftClient c) -> CaravanLifeView.snowQuads);
		// from above the roof, standing on a barrier (invisible)
		double[] above = beside(server, 4.5, 5.6, 2.4);
		int bx = (int) Math.floor(above[0]), by = (int) Math.floor(above[1] - 1.62) - 1, bz = (int) Math.floor(above[2]);
		String barrier = bx + " " + by + " " + bz;
		server.runCommand("setblock " + barrier + " minecraft:barrier");
		JungleGameTest.look(server, bx + 0.5, by + 1 + 1.62, bz + 0.5, above[3], above[4], above[5]);
		context.waitTicks(30);
		Object[] snow = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			return new Object[] {CaravanLifeView.snowQuads, e == null ? -1.0 : CaravanWeather.snow(e.weatherPacked())};
		});
		shot.accept("caravanes_20_neige_toit");
		server.runCommand("setblock " + barrier + " minecraft:air");
		check.accept((Long) snow[0] > s0 && (Double) snow[1] > 0.99, "caravanes 1.46: the snow lies on the roof and the luggage (" + ((Long) snow[0] - s0)
				+ " quads, level " + f((Double) snow[1]) + ")");
		server.computeOnServer(srv -> {
			active(srv).testWeather(0, 1, 1, true);
			return null;
		});
		double[] low = beside(server, 4.0, 1.62, 0.6);
		JungleGameTest.look(server, low[0], low[1], low[2], low[3], low[4], low[5]);
		context.waitTicks(30);
		double[] wm = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			return e == null ? new double[] {-1, -1} : new double[] {CaravanWeather.wet(e.weatherPacked()), CaravanWeather.mud(e.weatherPacked())};
		});
		shot.accept("caravanes_20_mouillee_boueuse");
		check.accept(wm[0] > 0.99 && wm[1] > 0.99, "caravanes 1.46: wet and muddy, synced to the client (" + f(wm[0]) + ", " + f(wm[1]) + ")");
		// the weather simulated again: it dries in the sun
		server.computeOnServer(srv -> {
			active(srv).testWeather(0, 1, 0, false);
			return null;
		});
		context.waitTicks(100);
		double dried = server.computeOnServer(srv -> active(srv).testWeatherLevels()[1]);
		check.accept(dried < 0.97, "caravanes 1.46: it dries in the sun (" + f(dried) + " after 5 s)");

		// ---- the horse's companion events (the bond's API, team A): the driver's words; its name
		Object[] events = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			boolean meal = CaravanChatterEvents.meal(c, "minecraft:apple");
			Situation p = c.pendingSituation();
			CaravanChatterEvents.horseName = k -> "Tonnerre";
			return new Object[] {meal, String.valueOf(p)};
		});
		check.accept(Boolean.TRUE.equals(events[0]) && "MEAL".equals(events[1]), "caravanes 1.46: the bond's meal: the driver's thanks queued (" + events[1] + ")");
		context.waitTicks(110);
		server.computeOnServer(srv -> String.valueOf(active(srv).forceSituation(Situation.NAME, 0)));
		context.waitTicks(8);
		String[] name = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			return new String[] {e == null ? "-" : e.spokenName(), String.valueOf(CaravanRenderer.lastBubble),
					e == null ? "-" : Text.translatable("medievalships.caravane.cocher.situation.nom.1", CaravanChatterView.horseName(e)).getString()};
		});
		check.accept("Tonnerre".equals(name[0]) && name[2].contains("Tonnerre"), "caravanes 1.46: a named horse called by its name (« " + name[2] + " »)");
		CaravanChatterEvents.horseName = k -> "";

		// ---- the hand to the mouth of the player who whistles
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		JungleGameTest.tp(server, cx, Y, cz, 180, 0);
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_FRONT));
		context.waitTicks(10);
		int h0 = context.computeOnClient((MinecraftClient c) -> CaravanLifeClient.whistleHands);
		server.computeOnServer(srv -> {
			CaravanWhistle.forgetCooldown(player(srv).getUuid());
			return CaravanApi.whistle(player(srv));
		});
		context.waitTicks(8);
		shot.accept("caravanes_21_geste_sifflet");
		// the render state's gesture set while he was drawn (third person), then the gesture itself
		int h1 = context.computeOnClient((MinecraftClient c) -> CaravanLifeClient.whistleHands);
		double hand = context.computeOnClient((MinecraftClient c) -> c.player == null ? 0 : CaravanLifeClient.hand(c.player, 0f).weight());
		check.accept(hand > 0.8 && h1 > h0, "caravanes 1.46: the player who whistles brings his hand to his mouth (" + f(hand) + ")");

		// ---- clean up
		context.runOnClient((MinecraftClient c) -> {
			c.options.setPerspective(Perspective.FIRST_PERSON);
			c.options.hudHidden = false;
		});
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.lanternsAuto = auto;
			return null;
		});
		server.runCommand("ride @p dismount");
		server.runCommand("weather clear");
		server.runCommand("time set 6000");
		log.accept("caravanes 1.46: life aboard and the weather done (" + CaravanChatter.SITUATION_PHRASES + " words in context)");
	}
}
