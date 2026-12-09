package fr.medievalships.test;

import java.util.List;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanData;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.client.render.CaravanModels;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanDyes;
import fr.medievalships.core.caravan.CaravanType;

/**
 * The looks of caravans 1 to 5 (1.48.0, team A; part of the scenario {@code caravanes}, on its platform): each of the royal,
 * warrior's, druid's, arcane and engineer's caravans summoned alone, its own colours (no dye, a bare horse), its model and
 * its far model loaded (not provisional) and drawn; four captures each, under the same angles from one version to the next
 * (front three-quarter, profile of the +x flank, low rear three-quarter, night with the lanterns lit):
 * {@code caravanes_148a_<id>_1_avant}, {@code _2_profil}, {@code _3_arriere_basse}, {@code _4_nuit}. The player watches as
 * a spectator (the low eye may stand in the platform). Called from {@link CaravanGameTest}.
 */
final class CaravanLooksAGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;
	private static final List<CaravanType> MINE = List.of(CaravanType.ROYALE, CaravanType.GUERRIER, CaravanType.DRUIDE, CaravanType.ARCANIQUE,
			CaravanType.INGENIEUR);
	/** The camera's eye and target in the caravan's frame (blocks: +x its left flank, +z its front), one row per angle. */
	private static final double[][] VIEWS = {
			{6.2, 3.1, 7.0, 0.0, 1.8, 0.4},
			{9.2, 2.3, 0.4, 0.0, 2.0, 0.4},
			{5.2, 0.7, -7.2, 0.0, 1.8, -0.6},
			{6.2, 3.1, 7.0, 0.0, 1.8, 0.4}};
	private static final String[] NAMES = {"1_avant", "2_profil", "3_arriere_basse", "4_nuit"};

	private CaravanLooksAGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static UUID me(MinecraftServer srv) {
		return player(srv).getUuid();
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		server.runCommand("ride @p dismount");
		server.runCommand("weather clear");
		server.runCommand("time set 6000");
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(me(srv), "renvoi");
			CaravanData d = CaravanData.get(srv);
			for (CaravanType t : MINE) {
				d.setDye(me(srv), t, CaravanDyes.NONE);
			}
			d.setFinery(me(srv), null);
			return null;
		});
		context.waitTicks(5);
		server.runCommand("gamemode spectator @a");
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = true;
			c.options.setPerspective(Perspective.FIRST_PERSON);
		});
		double cx = x0 + 30.5, cz = z0 + 40.5;
		for (CaravanType t : MINE) {
			Object[] model = context.computeOnClient((MinecraftClient c) -> {
				CaravanModels.Body b = CaravanModels.body(t);
				return new Object[] {b != null, b != null && !b.provisional(), b != null && b.lod() != null};
			});
			check.accept(Boolean.TRUE.equals(model[1]) && Boolean.TRUE.equals(model[2]), "caravanes 1.48 (A): " + t.id()
					+ ": its model and its far model are loaded (" + model[0] + ", " + model[1] + ", " + model[2] + ")");
			server.runCommand("time set 6000");
			double[] frame = server.computeOnServer(srv -> {
				CaravanEntity c = CaravanApi.summon(player(srv), t, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
				if (c == null) {
					return null;
				}
				ShipPose p = c.pose();
				return new double[] {p.x(), c.getY(), p.z(), p.yaw()};
			});
			check.accept(frame != null, "caravanes 1.48 (A): " + t.id() + " summoned");
			if (frame == null) {
				continue;
			}
			for (int v = 0; v < VIEWS.length; v++) {
				if (v == 3) {
					server.runCommand("time set 18000");
					server.computeOnServer(srv -> {
						CaravanEntity c = CaravanApi.active(me(srv));
						if (c != null) {
							c.testLights(true, true);
						}
						return null;
					});
				}
				double[] e = place(frame, VIEWS[v][0], VIEWS[v][1], VIEWS[v][2]);
				double[] g = place(frame, VIEWS[v][3], VIEWS[v][4], VIEWS[v][5]);
				JungleGameTest.look(server, e[0], e[1], e[2], g[0], g[1], g[2]);
				context.waitTicks(v == 0 ? 40 : 20);
				if (v == 0) {
					boolean drawn = context.computeOnClient((MinecraftClient c) -> {
						if (c.world != null) {
							for (Entity en : c.world.getEntities()) {
								if (en instanceof CaravanEntity ce && !ce.isRemoved() && ce.caravanType() == t && ce.renderData != null) {
									return true;
								}
							}
						}
						return false;
					});
					check.accept(drawn, "caravanes 1.48 (A): " + t.id() + " is drawn by the client");
				}
				shot.accept("caravanes_148a_" + t.id() + "_" + NAMES[v]);
			}
			server.computeOnServer(srv -> {
				CaravanEntity c = CaravanApi.active(me(srv));
				if (c != null) {
					c.testLights(false, null);
				}
				CaravanManager.dismiss(me(srv), "renvoi");
				return null;
			});
			context.waitTicks(5);
		}
		log.accept("caravanes 1.48 (A): the five caravans captured under four angles");
		server.runCommand("time set 6000");
		server.runCommand("gamemode creative @a");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		context.waitTicks(5);
	}

	/** A point of the caravan's frame (x its left, y up, z its front) in the world, the caravan at {x, y, z, yaw}. */
	private static double[] place(double[] frame, double lx, double ly, double lz) {
		ShipPose p = new ShipPose(frame[0], frame[1], frame[2], frame[3]);
		return p.toWorld(lx, ly, lz);
	}
}
