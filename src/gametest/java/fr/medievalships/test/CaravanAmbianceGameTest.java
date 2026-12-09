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
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanWhistle;
import fr.medievalships.client.caravan.CaravanAmbianceClient;
import fr.medievalships.client.render.CaravanChatterView;
import fr.medievalships.client.render.CaravanModels;
import fr.medievalships.client.render.CaravanRenderer;
import fr.medievalships.core.caravan.CaravanCall;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanRain;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseCoat;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the caravans' 1.44.0 ambience (part of the scenario {@code caravanes}, on its platform): the key "Appeler
 * ma caravane" makes the owner's caravan come from 20 blocks at a trot and stop a few blocks from him (the distance
 * measured), the horse neighing; too far, none, aboard, too soon: told, nothing moves; a wall on the way: it stops, he is
 * told; the coat chosen by {@code /caravane robe}, synced and drawn (two captures), kept for his next caravan; the rain
 * drumming on the canvas inside, louder in a thunderstorm, the drops off the eaves; the driver's tunes and words on the
 * way (drawn by the server after 20 s of travel, forced by the API), the bubble, the tune stopping at a change of step, the
 * horse's answer. Called from {@link CaravanGameTest}.
 */
final class CaravanAmbianceGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;

	private CaravanAmbianceGameTest() {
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

	/** The key "Appeler ma caravane" tapped by the player (held two ticks, as a player does). */
	private static void whistleKey(ClientGameTestContext context) {
		context.getInput().holdKey(CaravanAmbianceClient.whistleKey);
		context.waitTicks(2);
		context.getInput().releaseKey(CaravanAmbianceClient.whistleKey);
	}

	/** The client's copy of the player's caravan, or null. */
	private static CaravanEntity clientCaravan(MinecraftClient c, int id) {
		Entity e = c.world == null ? null : c.world.getEntityById(id);
		return e instanceof CaravanEntity ce ? ce : null;
	}

	private static int caravanId(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? -1 : c.getId();
		});
	}

	/** The eye beside the horse (the side, {@code d} blocks), looking at its shoulder: {eye x, y, z, target x, y, z}. */
	private static double[] besideHorse(TestServerContext server, double d) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] h = c.horseWorldXZ();
			double yaw = Math.toRadians(c.horseYaw(1f));
			double fx = -Math.sin(yaw), fz = Math.cos(yaw);
			// to its left (+X local), a little ahead of its middle
			double lx = fz, lz = -fx;
			double mx = h[0] + fx * 0.9, mz = h[1] + fz * 0.9;
			return new double[] {mx + lx * d - fx * 1.5, c.getY() + 1.9, mz + lz * d - fz * 1.5, mx, c.getY() + 1.2, mz};
		});
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final double cx = x0 + 8.5, cz = z0 + 18.5;
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("weather clear");
		server.runCommand("caravane robe defaut");
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		String bound = context.computeOnClient((MinecraftClient c) -> CaravanAmbianceClient.whistleKey == null ? "absent"
				: CaravanAmbianceClient.whistleKey.getBoundKeyLocalizedText().getString());
		check.accept(CaravanAmbianceClient.whistleKey != null, "caravanes 1.44: the key \"Appeler ma caravane\" is registered (" + bound + ")");

		// ---- none summoned: told, nothing summoned
		server.computeOnServer(srv -> {
			CaravanWhistle.forgetCooldown(player(srv).getUuid());
			return null;
		});
		String none = server.computeOnServer(srv -> String.valueOf(CaravanApi.whistle(player(srv))));
		boolean stillNone = server.computeOnServer(srv -> active(srv) == null);
		check.accept("NONE".equals(none) && stillNone, "caravanes 1.44: a whistle without a caravan summoned: told, none summoned (" + none + ")");

		// ---- the call from 20 blocks: it comes at a trot, straight, and stops a few blocks from him
		boolean summoned = server.computeOnServer(srv -> CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f) != null);
		context.waitTicks(10);
		double[] chest = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] h = c.horseWorldXZ();
			return new double[] {h[0], h[1]};
		});
		// the player 20 blocks ahead of the horse's chest, facing it
		double px = chest[0], pz = chest[1] + CaravanCall.CHEST + 20;
		JungleGameTest.tp(server, px, Y, pz, 180, 15);
		context.waitTicks(10);
		double startDistance = server.computeOnServer(srv -> active(srv).callDistance(player(srv)));
		int[] before = context.computeOnClient((MinecraftClient c) -> new int[] {CaravanAmbianceClient.whistlesSent, CaravanAmbianceClient.whistlesHeard});
		int calls0 = server.computeOnServer(srv -> CaravanWhistle.calls);
		server.computeOnServer(srv -> {
			CaravanWhistle.forgetCooldown(player(srv).getUuid());
			return null;
		});
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		whistleKey(context);
		context.waitTicks(3);
		boolean called = server.computeOnServer(srv -> active(srv).called());
		int calls1 = server.computeOnServer(srv -> CaravanWhistle.calls);
		check.accept(summoned && called && calls1 == calls0 + 1, "caravanes 1.44: the key makes the caravan set off towards its owner, " + f(startDistance)
				+ " blocks away (call " + called + ")");
		int[] after = context.computeOnClient((MinecraftClient c) -> new int[] {CaravanAmbianceClient.whistlesSent, CaravanAmbianceClient.whistlesHeard});
		check.accept(after[0] > before[0] && after[1] > before[1], "caravanes 1.44: the whistle sent and heard (" + (after[0] - before[0]) + " sent, "
				+ (after[1] - before[1]) + " heard)");
		double topSpeed = 0, lateral = 0;
		boolean midShot = false;
		int ticks = 0;
		double[] counts = {0, 0, Double.NaN};
		for (; ticks < 400; ticks++) {
			context.waitTick();
			double[] st = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				double[] k = c.callCounts();
				return new double[] {c.forwardSpeed(), c.getX(), k[0], k[1], c.callDistance(player(srv)), c.called() ? 1 : 0};
			});
			topSpeed = Math.max(topSpeed, st[0]);
			lateral = Math.max(lateral, Math.abs(st[1] - cx));
			if (!midShot && st[4] < 11) {
				midShot = true;
				shot.accept("caravanes_14_appel_en_route");
			}
			if (st[5] < 0.5) {
				counts = new double[] {st[2], st[3], st[4]};
				break;
			}
		}
		context.waitTicks(30);
		double[] end = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return new double[] {c.callDistance(player(srv)), c.forwardSpeed(), c.callCounts()[0]};
		});
		shot.accept("caravanes_14_appel_arrivee");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		log.accept("caravanes 1.44: called from " + f(startDistance) + " blocks, arrived in " + ticks + " ticks at " + f(end[0])
				+ " blocks from the horse's chest (top speed " + f(topSpeed) + " b/t, " + f(lateral) + " blocks aside at most)");
		check.accept(end[2] >= 1 && end[0] < 6 && end[0] > 2 && Math.abs(end[1]) < 0.02, "caravanes 1.44: it stops a few blocks from him (" + f(end[0])
				+ " blocks, arrivals " + (int) end[2] + ", speed " + f(end[1]) + ")");
		CaravanSettings cs = ConfigManager.server().caravanes;
		check.accept(topSpeed > cs.slowSpeed * 1.3 && lateral < 1.0, "caravanes 1.44: it came at a trot, straight (" + f(topSpeed) + " b/t, " + f(lateral)
				+ " aside)");

		// ---- already here, too soon, too far, aboard: told, nothing moves
		Object[] outcomes = server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			double[] h = active(srv).horseWorldXZ();
			p.requestTeleport(h[0], p.getY(), h[1] + CaravanCall.CHEST + 2.5);
			CaravanWhistle.forgetCooldown(p.getUuid());
			boolean followMe = ConfigManager.server().caravanes.followMe;
			ConfigManager.server().caravanes.followMe = false; // 1.47 A: two whistles at once now make a "suis-moi"; the 1.44 rule alone here
			String here = String.valueOf(CaravanApi.whistle(p));
			String soon = String.valueOf(CaravanApi.whistle(p));
			ConfigManager.server().caravanes.followMe = followMe;
			double range = ConfigManager.server().caravanes.whistleRange;
			ConfigManager.server().caravanes.whistleRange = 8;
			p.requestTeleport(p.getX(), p.getY(), p.getZ() + 10);
			CaravanWhistle.forgetCooldown(p.getUuid());
			String far = String.valueOf(CaravanApi.whistle(p));
			boolean moving = active(srv).called();
			ConfigManager.server().caravanes.whistleRange = range;
			CaravanApi.board(active(srv), p);
			CaravanWhistle.forgetCooldown(p.getUuid());
			String aboard = String.valueOf(CaravanApi.whistle(p));
			return new Object[] {here, soon, far, moving, aboard};
		});
		check.accept("ALREADY_HERE".equals(outcomes[0]) && "null".equals(outcomes[1]), "caravanes 1.44: already there: told; again at once: ignored ("
				+ outcomes[0] + ", " + outcomes[1] + ")");
		check.accept("TOO_FAR".equals(outcomes[2]) && Boolean.FALSE.equals(outcomes[3]), "caravanes 1.44: beyond caravanes.whistleRange: « trop loin », it stays ("
				+ outcomes[2] + ")");
		check.accept("ABOARD".equals(outcomes[4]), "caravanes 1.44: aboard: told (" + outcomes[4] + ")");
		server.runCommand("ride @p dismount");
		context.waitTicks(5);

		// ---- a wall on its way: it stops before it, he is told
		server.computeOnServer(srv -> CaravanApi.summon(player(srv), CaravanType.DRUIDE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f) != null);
		context.waitTicks(5);
		double[] chest2 = server.computeOnServer(srv -> active(srv).horseWorldXZ());
		int wallZ = (int) Math.floor(chest2[1]) + 8;
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d stone", (int) cx - 6, Y, wallZ, (int) cx + 6, Y + 3, wallZ));
		JungleGameTest.tp(server, cx, Y, wallZ + 6.5, 180, 10);
		context.waitTicks(5);
		server.computeOnServer(srv -> {
			CaravanWhistle.forgetCooldown(player(srv).getUuid());
			return CaravanApi.whistle(player(srv));
		});
		double[] blocked = {0, 0, 0};
		for (int t = 0; t < 400; t++) {
			context.waitTick();
			blocked = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				double[] h = c.horseWorldXZ();
				return new double[] {c.callCounts()[1], c.called() ? 1 : 0, h[1]};
			});
			if (blocked[1] < 0.5) {
				break;
			}
		}
		check.accept(blocked[0] >= 1 && blocked[2] < wallZ, "caravanes 1.44: a wall on its way: it stops before it, « bloquée » (blocks " + (int) blocked[0]
				+ ", horse at z " + f(blocked[2]) + ", wall at " + wallZ + ")");
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d air", (int) cx - 6, Y, wallZ, (int) cx + 6, Y + 3, wallZ));

		// ---- the coat: /caravane robe, synced, drawn; kept for his next caravan
		server.computeOnServer(srv -> CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f) != null);
		context.waitTicks(5);
		server.runCommand("execute as @p run caravane robe noir");
		context.waitTicks(10);
		int id = caravanId(server);
		Object[] black = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			CaravanModels.Horse h = CaravanModels.horse();
			if (e == null || h == null) {
				return new Object[] {"-", "-", "-"};
			}
			Identifier t = CaravanModels.coat(e.caravanType(), h, e.coatChoice());
			Identifier m = CaravanModels.marks(e.caravanType(), h, e.coatChoice());
			return new Object[] {e.coat(), String.valueOf(t), String.valueOf(m)};
		});
		check.accept("noir".equals(black[0]) && (String.valueOf(black[1]).contains("noir") || String.valueOf(black[1]).contains("black")),
				"caravanes 1.44: /caravane robe noir: synced to the client, drawn (" + black[0] + ", " + black[1] + ")");
		double[] eye = besideHorse(server, 4.5);
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		JungleGameTest.look(server, eye[0], eye[1], eye[2], eye[3], eye[4], eye[5]);
		context.waitTicks(20);
		shot.accept("caravanes_15_robe_noir");
		server.runCommand("execute as @p run caravane robe palomino balzanes");
		context.waitTicks(15);
		Object[] pal = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			CaravanModels.Horse h = CaravanModels.horse();
			if (e == null || h == null) {
				return new Object[] {"-", "-", "-"};
			}
			return new Object[] {e.coat(), String.valueOf(CaravanModels.coat(e.caravanType(), h, e.coatChoice())),
					String.valueOf(CaravanModels.marks(e.caravanType(), h, e.coatChoice())), h.external()};
		});
		shot.accept("caravanes_15_robe_palomino_balzanes");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		boolean external = pal.length > 3 && Boolean.TRUE.equals(pal[3]);
		check.accept("palomino/balzanes".equals(pal[0]) && String.valueOf(pal[1]).contains("palomino")
				&& (external ? "null".equals(pal[2]) : String.valueOf(pal[2]).contains("balzanes") || String.valueOf(pal[2]).contains("markings_white")),
				"caravanes 1.44: /caravane robe palomino balzanes: the coat and its markings drawn (" + pal[0] + ", " + pal[1] + ", " + pal[2] + ")");
		String kept = server.computeOnServer(srv -> {
			CaravanEntity g = CaravanApi.summon(player(srv), CaravanType.GUERRIER, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
			return g == null ? "-" : g.coat() + " / " + CaravanApi.coat(srv, player(srv).getUuid());
		});
		check.accept("palomino/balzanes / palomino/balzanes".equals(kept), "caravanes 1.44: the coat is saved, his next caravan wears it (" + kept + ")");
		boolean api = server.computeOnServer(srv -> CaravanApi.setCoat(srv, player(srv).getUuid(), "gris", null)
				&& !CaravanApi.setCoat(srv, player(srv).getUuid(), "licorne", null) && "gris".equals(active(srv).coat()));
		check.accept(api, "caravanes 1.44: CaravanApi.setCoat sets a coat at once, refuses an unknown one");
		server.runCommand("execute as @p run caravane robe defaut");
		context.waitTicks(3);

		// ---- the rain: on the canvas inside (louder in a thunderstorm), the drops off the eaves
		server.computeOnServer(srv -> CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f) != null);
		server.runCommand("weather rain");
		// the rain sets in slowly (World.isRaining: its gradient above 0.2, some 20 ticks)
		boolean rains = false;
		for (int t = 0; t < 120 && !rains; t += 5) {
			context.waitTicks(5);
			rains = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				return srv.getOverworld().hasRain(BlockPos.ofFloored(c.getX(), c.getY() + CaravanRain.eaves(c.spec()).top() + 0.6, c.getZ()));
			});
		}
		if (!rains) {
			String biome = server.computeOnServer(srv -> srv.getOverworld().getBiome(BlockPos.ofFloored(cx, Y + 4, cz)).getKey()
					.map(k -> k.getValue().toString()).orElse("?") + ", raining " + srv.getOverworld().isRaining());
			log.accept("caravanes 1.44: no rain falls on the caravan (biome " + biome + "): the rain's checks are skipped");
		} else {
			boolean seated = server.computeOnServer(srv -> CaravanApi.board(active(srv), player(srv), 1));
			int drips0 = context.computeOnClient((MinecraftClient c) -> CaravanAmbianceClient.drips);
			context.waitTicks(130);
			float rainVol = context.computeOnClient((MinecraftClient c) -> CaravanAmbianceClient.rainVolume);
			server.runCommand("weather thunder");
			context.waitTicks(130);
			Object[] storm = context.computeOnClient((MinecraftClient c) -> new Object[] {CaravanAmbianceClient.rainVolume, CaravanAmbianceClient.rainLoops,
					CaravanAmbianceClient.drips});
			check.accept(seated && rainVol > 0.2f, "caravanes 1.44: seated inside in the rain, the rain on the canvas is heard (volume " + f(rainVol) + ")");
			check.accept((Float) storm[0] > rainVol * 1.2f, "caravanes 1.44: louder in a thunderstorm (" + f(rainVol) + " -> " + f((Float) storm[0]) + ")");
			check.accept((Integer) storm[2] > drips0 + 10, "caravanes 1.44: drops drip off the eaves (" + ((Integer) storm[2] - drips0) + " in 13 s)");
			server.runCommand("ride @p dismount");
			double[] look = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				CaravanRain.Eaves e = CaravanRain.eaves(c.spec());
				double[] at = c.pose().toWorld(e.x(), e.y(), (e.zMin() + e.zMax()) / 2);
				double[] from = c.pose().toWorld(e.x() + 3.5, e.y() - 0.6, (e.zMin() + e.zMax()) / 2 - 1.5);
				return new double[] {from[0], from[1], from[2], at[0], at[1] - 0.6, at[2]};
			});
			context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
			JungleGameTest.look(server, look[0], look[1], look[2], look[3], look[4], look[5]);
			context.waitTicks(80);
			float outside = context.computeOnClient((MinecraftClient c) -> CaravanAmbianceClient.rainVolume);
			shot.accept("caravanes_17_pluie_gouttes");
			context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
			check.accept(outside < 0.05f, "caravanes 1.44: outside, the canvas' rain fades away (" + f(outside) + ")");
			log.accept("caravanes 1.44: rain on the canvas " + f(rainVol) + ", in the thunderstorm " + f((Float) storm[0]) + ", loops started " + storm[1]);
		}
		server.runCommand("weather clear");

		// ---- the driver's tunes and words: drawn by the server after 20 s of travel
		double min = cs.chatterMinSeconds, max = cs.chatterMaxSeconds;
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.chatterMinSeconds = 10;
			ConfigManager.server().caravanes.chatterMaxSeconds = 10;
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, z0 - 25.5), 0f);
			return c != null && CaravanApi.board(c, player(srv));
		});
		context.waitTicks(10);
		int lines0 = server.computeOnServer(srv -> active(srv).chatterLines());
		context.getInput().holdKey(o -> o.forwardKey);
		context.waitTicks(2);
		context.getInput().releaseKey(o -> o.forwardKey);
		int natural = -1;
		for (int t = 0; t < 560; t++) {
			context.waitTick();
			if (t % 10 == 0) {
				int n = server.computeOnServer(srv -> active(srv).chatterLines());
				if (n > lines0) {
					natural = t;
					break;
				}
			}
		}
		String said = server.computeOnServer(srv -> String.valueOf(active(srv).chatterLine()));
		check.accept(natural >= CaravanChatter.TRAVEL_TICKS - 20, "caravanes 1.44: on a trip, the driver whistles or talks by himself after 20 s of travel ("
				+ (natural < 0 ? "nothing in 28 s" : "after " + f(natural / 20.0) + " s: " + said) + ")");
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.chatterMinSeconds = min;
			ConfigManager.server().caravanes.chatterMaxSeconds = max;
			return null;
		});
		// stop the team (two taps back would be the gear's business: dismount and board again at rest)
		server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
			return c != null && CaravanApi.board(c, player(srv));
		});
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		context.waitTicks(10);
		int cid = caravanId(server);

		// a tune forced by the API: the same on the client, from the driver's mouth, notes rising
		int[] c0 = context.computeOnClient((MinecraftClient c) -> new int[] {CaravanAmbianceClient.tunesStarted, CaravanAmbianceClient.notes,
				CaravanAmbianceClient.wordsStarted, CaravanChatterView.wordsShown, CaravanAmbianceClient.answers, CaravanAmbianceClient.tunesStopped});
		String tune = server.computeOnServer(srv -> String.valueOf(CaravanApi.driverChatter(active(srv), true, 2)));
		context.waitTicks(40);
		Object[] tc = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, cid);
			return new Object[] {CaravanAmbianceClient.tunesStarted, String.valueOf(CaravanAmbianceClient.lastTune), e != null && CaravanAmbianceClient.tunePlaying(e),
					CaravanAmbianceClient.notes, e == null ? "-" : String.valueOf(e.chatterLine())};
		});
		shot.accept("caravanes_16_cocher_sifflote");
		check.accept((Integer) tc[0] > c0[0] && "vehicle.driver.tune_3".equals(tc[1]) && Boolean.TRUE.equals(tc[2]),
				"caravanes 1.44: a tune forced by the API is played on the client (" + tc[1] + ", playing " + tc[2] + ")");
		check.accept(tune.equals(tc[4]), "caravanes 1.44: the same tune for everybody (server " + tune + ", client " + tc[4] + ")");
		check.accept((Integer) tc[3] > c0[1], "caravanes 1.44: notes rise from the driver while he whistles (" + ((Integer) tc[3] - c0[1]) + ")");
		// a change of step: he stops whistling at once
		context.getInput().holdKey(o -> o.forwardKey);
		context.waitTicks(2);
		context.getInput().releaseKey(o -> o.forwardKey);
		context.waitTicks(8);
		Object[] hushed = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, cid);
			return new Object[] {e != null && CaravanAmbianceClient.tunePlaying(e), e == null ? "-" : String.valueOf(e.chatterLine())};
		});
		check.accept(Boolean.FALSE.equals(hushed[0]), "caravanes 1.44: a change of step stops the tune at once (" + hushed[1] + ")");
		context.getInput().holdKey(o -> o.backKey);
		context.waitTicks(2);
		context.getInput().releaseKey(o -> o.backKey);
		context.waitTicks(40);

		// words to the horse: the bubble, in the reader's language; the horse answers now and then
		String words = server.computeOnServer(srv -> String.valueOf(CaravanApi.driverChatter(active(srv), false, 0)));
		context.waitTicks(12);
		Object[] wc = context.computeOnClient((MinecraftClient c) -> new Object[] {CaravanAmbianceClient.wordsStarted, CaravanChatterView.wordsShown,
				String.valueOf(CaravanRenderer.lastBubble)});
		shot.accept("caravanes_16_cocher_parle");
		check.accept((Integer) wc[0] > c0[2] && (Integer) wc[1] > c0[3] && "medievalships.caravane.cocher.parole.1".equals(wc[2]),
				"caravanes 1.44: words to the horse in the driver's bubble (" + words + ", « " + wc[2] + " »)");
		int answers = c0[4];
		for (int k = 0; k < 8 && answers <= c0[4]; k++) {
			int idx = 1 + k;
			server.computeOnServer(srv -> CaravanApi.driverChatter(active(srv), false, idx));
			context.waitTicks(36);
			answers = context.computeOnClient((MinecraftClient c) -> CaravanAmbianceClient.answers);
		}
		String answer = context.computeOnClient((MinecraftClient c) -> String.valueOf(CaravanAmbianceClient.lastAnswer));
		check.accept(answers > c0[4], "caravanes 1.44: the horse answers its driver now and then (" + answer + ")");

		// ---- clean up
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		server.runCommand("ride @p dismount");
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		server.runCommand("execute as @p run caravane robe defaut");
		server.runCommand("weather clear");
		log.accept("caravanes 1.44: done (" + HorseCoat.robeWords().size() + " coats to choose from)");
	}
}
