package fr.medievalships.test;

import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.client.sound.WeightedSoundSet;
import net.minecraft.entity.Entity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.MedievalShips;
import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.caravan.CaravanAmbianceClient;
import fr.medievalships.client.caravan.CaravanLifeClient;
import fr.medievalships.core.caravan.CaravanAirs;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanHandGesture;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the driver's complete airs (1.48.1, team E; part of the scenario {@code caravanes}): on a trip the server
 * starts a whole air by itself (the short tunes' words off, the airs ready), every client plays the same one from the
 * driver's mouth, the sound attached to him while the caravan rolls (its position follows), streamed, the gesture
 * following it; it stops with a short fade at a change of step, when the driver gets down, when the caravan is dismissed
 * (the sound fades where it was, not cut) and for urgent words. Called from {@link CaravanGameTest}.
 */
final class CaravanAirsGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;

	private CaravanAirsGameTest() {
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

	private static int summonAndBoard(TestServerContext server, double x, double z) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(x, Y, z), 0f);
			return c != null && CaravanApi.board(c, player(srv)) ? c.getId() : -1;
		});
	}

	/** The client's view of the last air: {state, volume, distance to the driver's eyes, airs started, airs stopped}. */
	private static Object[] airView(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> new Object[] {CaravanAmbianceClient.airState(), CaravanAmbianceClient.airVolume(),
				CaravanAmbianceClient.airDistanceToDriver(), CaravanAmbianceClient.airsStarted, CaravanAmbianceClient.airsStopped});
	}

	private static void tap(ClientGameTestContext context, boolean forward) {
		if (forward) {
			context.getInput().holdKey(o -> o.forwardKey);
		} else {
			context.getInput().holdKey(o -> o.backKey);
		}
		context.waitTicks(2);
		if (forward) {
			context.getInput().releaseKey(o -> o.forwardKey);
		} else {
			context.getInput().releaseKey(o -> o.backKey);
		}
	}

	/** Waits until the client's last air is over (at most {@code ticks}); its state then. */
	private static String waitDone(ClientGameTestContext context, int ticks) {
		String st = "?";
		for (int t = 0; t < ticks; t++) {
			context.waitTick();
			st = context.computeOnClient((MinecraftClient c) -> CaravanAmbianceClient.airState());
			if (st.equals("fini") || st.equals("aucun")) {
				return st;
			}
		}
		return st;
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final double cx = x0 + 8.5;
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("weather clear");
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		CaravanSettings cs = ConfigManager.server().caravanes;
		final boolean full = cs.fullTunes, talks = cs.driverTalks, whistles = cs.driverWhistles, situations = cs.situationTalk;
		final double min = cs.chatterMinSeconds, max = cs.chatterMaxSeconds, gap = cs.fullTuneGapSeconds;
		server.computeOnServer(srv -> {
			CaravanSettings s = ConfigManager.server().caravanes;
			s.fullTunes = true;
			s.driverWhistles = true;
			s.driverTalks = false; // every line whistled: with an air ready, the first one is an air
			s.situationTalk = false;
			s.chatterMinSeconds = 10;
			s.chatterMaxSeconds = 10;
			s.fullTuneGapSeconds = 30;
			return null;
		});

		// ---- the sounds are known to the client (sounds.json: streamed, checked by CaravanAirsTest)
		int known = context.computeOnClient((MinecraftClient c) -> {
			int found = 0;
			for (int i = 0; i < CaravanAirs.COUNT; i++) {
				WeightedSoundSet set = c.getSoundManager().get(MedievalShips.id(CaravanAirs.sound(i)));
				found += set != null ? 1 : 0;
			}
			return found;
		});
		check.accept(known == CaravanAirs.COUNT, "caravanes 1.48.1: the " + CaravanAirs.COUNT + " airs are known to the client (" + known + ")");

		// ---- on a trip, the server starts a whole air by itself
		int id = summonAndBoard(server, cx, z0 - 25.5);
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		context.waitTicks(10);
		int started0 = context.computeOnClient((MinecraftClient c) -> CaravanAmbianceClient.airsStarted);
		tap(context, true); // the walk
		int natural = -1;
		for (int t = 0; t < 700 && natural < 0; t++) {
			context.waitTick();
			if (t % 5 == 0 && server.computeOnServer(srv -> active(srv) != null && active(srv).chatterLine().kind() == CaravanChatter.AIR)) {
				natural = t;
			}
		}
		String said = server.computeOnServer(srv -> String.valueOf(active(srv).chatterLine()));
		check.accept(natural >= CaravanChatter.TRAVEL_TICKS - 20, "caravanes 1.48.1: on a trip the driver starts a whole air by himself ("
				+ (natural < 0 ? "none in 35 s" : "after " + f(natural / 20.0) + " s: " + said) + ")");
		context.waitTicks(30);
		Object[] a1 = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			Entity d = e == null ? null : e.driver();
			CaravanHandGesture.Arm hand = d instanceof net.minecraft.entity.LivingEntity le ? CaravanLifeClient.hand(le, 0f) : CaravanHandGesture.Arm.NONE;
			return new Object[] {e != null && CaravanAmbianceClient.airPlaying(e), String.valueOf(CaravanAmbianceClient.lastTune),
					CaravanAmbianceClient.airDistanceToDriver(), e == null ? "-" : String.valueOf(e.chatterLine()), hand.active(),
					e == null ? 0.0 : e.getX(), e == null ? 0.0 : e.getZ()};
		});
		int started1 = context.computeOnClient((MinecraftClient c) -> CaravanAmbianceClient.airsStarted);
		check.accept(Boolean.TRUE.equals(a1[0]) && started1 > started0 && String.valueOf(a1[1]).startsWith("air."),
				"caravanes 1.48.1: the air is played on the client (" + a1[1] + ", " + a1[3] + ")");
		check.accept(said.equals(a1[3]), "caravanes 1.48.1: the same air for everybody (server " + said + ", client " + a1[3] + ")");
		check.accept(Boolean.TRUE.equals(a1[4]), "caravanes 1.48.1: the driver's gesture follows the air (the head nodding to it)");
		// attached: the sound stays at the driver's mouth while the caravan rolls on
		context.waitTicks(40);
		Object[] a2 = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			return new Object[] {CaravanAmbianceClient.airDistanceToDriver(), e == null ? 0.0 : e.getX(), e == null ? 0.0 : e.getZ(),
					e != null && CaravanAmbianceClient.airPlaying(e)};
		});
		double moved = Math.hypot((Double) a2[1] - (Double) a1[5], (Double) a2[2] - (Double) a1[6]);
		double d1 = (Double) a1[2], d2 = (Double) a2[0];
		shot.accept("caravanes_1481_air_siffle");
		check.accept(moved > 1.0 && d1 < 0.6 && d2 < 0.6 && Boolean.TRUE.equals(a2[3]),
				"caravanes 1.48.1: the air follows the caravan (moved " + f(moved) + " blocks, the sound " + f(d1) + " then " + f(d2)
						+ " blocks from the driver's eyes)");

		// ---- a change of step: it stops with a short fade
		tap(context, false);
		context.waitTicks(4);
		Object[] g = airView(context);
		String gEnd = waitDone(context, 30);
		boolean serverStill = server.computeOnServer(srv -> active(srv).airPlaying());
		check.accept(("fondu".equals(g[0]) || "fini".equals(g[0])) && "fini".equals(gEnd) && !serverStill,
				"caravanes 1.48.1: a change of step stops the air with a short fade (" + g[0] + " vol " + f((Float) g[1]) + ", then " + gEnd + ")");
		context.waitTicks(30);

		// ---- the driver gets down: it stops
		server.computeOnServer(srv -> CaravanApi.driverAir(active(srv), 1));
		context.waitTicks(30);
		Object[] b0 = airView(context);
		server.runCommand("ride @p dismount");
		context.waitTicks(4);
		Object[] b1 = airView(context);
		String bEnd = waitDone(context, 30);
		boolean bServer = server.computeOnServer(srv -> active(srv) != null && active(srv).airPlaying());
		check.accept("joue".equals(b0[0]) && ("fondu".equals(b1[0]) || "fini".equals(b1[0])) && "fini".equals(bEnd) && !bServer,
				"caravanes 1.48.1: the driver gets down, the air stops (" + b0[0] + " -> " + b1[0] + " vol " + f((Float) b1[1]) + " -> " + bEnd + ")");

		// ---- the caravan dismissed: the sound fades where it was (not cut)
		int id2 = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c != null && CaravanApi.board(c, player(srv)) ? c.getId() : -1;
		});
		context.waitTicks(10);
		server.computeOnServer(srv -> CaravanApi.driverAir(active(srv), 2));
		context.waitTicks(30);
		Object[] r0 = airView(context);
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		context.waitTicks(3);
		Object[] r1 = airView(context);
		boolean gone = context.computeOnClient((MinecraftClient c) -> clientCaravan(c, id2) == null);
		String rEnd = waitDone(context, 30);
		float v0 = (Float) r0[1], v1 = (Float) r1[1];
		check.accept(id2 >= 0 && "joue".equals(r0[0]) && gone && "fini".equals(rEnd) && ("fini".equals(r1[0]) || v1 < v0),
				"caravanes 1.48.1: the caravan dismissed, its air fades out (" + r0[0] + " vol " + f(v0) + " -> " + r1[0] + " vol " + f(v1) + " -> "
						+ rEnd + ")");

		// ---- urgent words (a monster near) cut the air short
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.situationTalk = true;
			return null;
		});
		int id3 = summonAndBoard(server, cx, z0 + 18.5);
		context.waitTicks(10);
		server.computeOnServer(srv -> CaravanApi.driverAir(active(srv), 3));
		context.waitTicks(30);
		Object[] u0 = airView(context);
		boolean queued = server.computeOnServer(srv -> active(srv).situationEvent(CaravanChatter.Situation.MONSTERS));
		context.waitTicks(6);
		String uLine = server.computeOnServer(srv -> String.valueOf(active(srv).chatterLine()));
		boolean uPlaying = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id3);
			return e != null && CaravanAmbianceClient.airPlaying(e);
		});
		String uEnd = waitDone(context, 30);
		check.accept(queued && "joue".equals(u0[0]) && uLine.contains("kind=" + CaravanChatter.SITUATION) && !uPlaying && "fini".equals(uEnd),
				"caravanes 1.48.1: urgent words cut the air short (" + uLine + ", then " + uEnd + ")");
		int stopped = context.computeOnClient((MinecraftClient c) -> CaravanAmbianceClient.airsStopped);
		log.accept("caravanes 1.48.1: airs started " + context.computeOnClient((MinecraftClient c) -> CaravanAmbianceClient.airsStarted)
				+ ", stopped short " + stopped);

		// ---- clean up
		server.computeOnServer(srv -> {
			CaravanSettings s = ConfigManager.server().caravanes;
			s.fullTunes = full;
			s.driverTalks = talks;
			s.driverWhistles = whistles;
			s.situationTalk = situations;
			s.chatterMinSeconds = min;
			s.chatterMaxSeconds = max;
			s.fullTuneGapSeconds = gap;
			return null;
		});
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		server.runCommand("ride @p dismount");
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		log.accept("caravanes 1.48.1: airs done");
	}
}
