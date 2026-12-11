package fr.medievalships.test;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import org.jetbrains.annotations.Nullable;

import com.mojang.brigadier.exceptions.CommandSyntaxException;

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
import fr.medievalships.client.model.ArmorCloth;
import fr.medievalships.client.render.CaravanAnim;
import fr.medievalships.client.render.CaravanModels;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanDyes;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseArmorStyle;
import fr.medievalships.core.caravan.HorseFinery;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the horse's bardings (1.48.0, team C; part of the scenario {@code caravanes}): the ten bardings read
 * with their sixteen pans of cloth on the horse drawn; {@code /caravane armure} without a word (the choice and the list), a
 * word unknown (refused), {@code guerrier} on the royal caravan (saved for the owner, read by the client, the warrior's
 * barding drawn on the royal horse: a capture), {@code aucune}, {@code auto}, the setting {@code caravanes.armorChoice} off
 * (refused, each its own); the royal caravan at full speed (its cloth flaring on the client, the pans posed each frame: a
 * capture in profile); the 1.47 finery worn with a barding (two captures); the ten caravans in a row, each horse in its own
 * barding seen from the front, in profile and from behind (thirty captures) and the row from the front. Called from
 * {@link CaravanGameTest}.
 */
final class CaravanArmorGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;

	private CaravanArmorGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static UUID me(MinecraftServer srv) {
		return player(srv).getUuid();
	}

	@Nullable
	private static CaravanEntity active(MinecraftServer srv) {
		return CaravanApi.active(player(srv).getUuid());
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.2f", v);
	}

	@Nullable
	private static CaravanEntity clientCaravan(MinecraftClient c, int id) {
		Entity e = c.world == null ? null : c.world.getEntityById(id);
		return e instanceof CaravanEntity ce ? ce : null;
	}

	private static Object[] command(TestServerContext server, String command) {
		return server.computeOnServer(srv -> {
			try {
				return new Object[] {srv.getCommandManager().getDispatcher().execute(command, srv.getCommandSource()), ""};
			} catch (CommandSyntaxException e) {
				return new Object[] {-1, e.getRawMessage().getString()};
			} catch (Exception e) {
				return new Object[] {-1, String.valueOf(e)};
			}
		});
	}

	/** A command typed by the player himself (not forked by {@code execute}: its error comes back), {result or -1, message}. */
	private static Object[] typed(TestServerContext server, String command) {
		return server.computeOnServer(srv -> {
			try {
				return new Object[] {srv.getCommandManager().getDispatcher().execute(command, srv.getCommandSource().withEntity(player(srv))), ""};
			} catch (CommandSyntaxException e) {
				return new Object[] {-1, e.getRawMessage().getString()};
			} catch (Exception e) {
				return new Object[] {-1, String.valueOf(e)};
			}
		});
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

	/**
	 * An eye and its target around a horse: {ex, ey, ez, tx, ty, tz}; {@code fwd}/{@code left} from its middle, heights
	 * above the ground (blocks). The eye stays at least 1.66 above the ground: lower, the player's feet would be in the
	 * ground and he would crawl, his eye 0.4 above it.
	 */
	private static double[] around(CaravanEntity c, double fwd, double left, double eyeH, double tFwd, double tH) {
		double[] mid = horseMiddle(c);
		double yaw = Math.toRadians(c.horseYaw(1f));
		double fx = -Math.sin(yaw), fz = Math.cos(yaw), lx = fz, lz = -fx;
		double ground = c.getY();
		return new double[] {mid[0] + fx * fwd + lx * left, ground + Math.max(1.66, eyeH), mid[2] + fz * fwd + lz * left, mid[0] + fx * tFwd,
				ground + tH, mid[2] + fz * tFwd};
	}

	private static void view(ClientGameTestContext context, TestServerContext server, double[] e, int wait) {
		JungleGameTest.look(server, e[0], e[1], e[2], e[3], e[4], e[5]);
		context.waitTicks(wait);
	}

	/** Client: {the caravan's armour choice, the barding its horse is drawn with (null: none)}. */
	private static Object[] clientArmor(ClientGameTestContext context, int id) {
		return context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			if (e == null) {
				return new Object[] {"?", "?"};
			}
			HorseArmorStyle.Choice choice = e.armorChoice();
			CaravanType worn = choice.armorFor(e.caravanType());
			return new Object[] {choice.encode(), worn == null ? "-" : worn.id()};
		});
	}

	private static int summonRoyal(TestServerContext server, double x, double z) {
		server.computeOnServer(srv -> CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(x, Y, z), 0f));
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? -1 : c.getId();
		});
	}

	// 1.49.2 (équipe C) : la barde au bivouac. La caravane royale campe (/caravane camp) ; le cheval, dételé, va au bout de sa
	// longe et broute : deux captures du cheval libre (la tête basse quand il broute). Rien n'est vérifié ici (le bivouac a
	// son propre test) : seulement journalisé, pour ne pas faire échouer le scénario sur un terrain qu'il n'aime pas.
	private static void camp(ClientGameTestContext context, TestServerContext server, Consumer<String> log, Consumer<String> shot, double cx, double cz) {
		int id = summonRoyal(server, cx, cz);
		context.waitTicks(10);
		if (id < 0) {
			log.accept("caravanes 1.49.2: camp: no caravan");
			return;
		}
		server.runCommand("execute as @p run caravane camp");
		double[] horse = null;
		for (int t = 0; t < 400 && horse == null; t += 10) {
			context.waitTicks(10);
			horse = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				if (c == null || c.bivouac149().testStage() != fr.medievalships.caravan.CaravanBivouac.FREE) {
					return null;
				}
				double[] h = c.bivouac149().testHorse();
				return h == null ? null : c.pose().toWorld(h[0], 0, h[2]);
			});
		}
		log.accept("caravanes 1.49.2: camp: the horse free on its lead " + (horse != null));
		if (horse != null) {
			server.runCommand("gamemode spectator @a");
			for (int k = 0; k < 2; k++) {
				context.waitTicks(k == 0 ? 40 : 100);
				double[] e = server.computeOnServer(srv -> {
					CaravanEntity c = active(srv);
					double[] h = c == null ? null : c.bivouac149().testHorse();
					if (h == null) {
						return null;
					}
					double[] w = c.pose().toWorld(h[0], 0, h[2]);
					// the horse's yaw in the caravan's frame, turned to the world: an eye on its left, a little in front
					double yaw = Math.toRadians(c.getYaw() + h[3]);
					double fx = -Math.sin(yaw), fz = Math.cos(yaw), lx = fz, lz = -fx;
					return new double[] {w[0] + fx * 1.6 + lx * 2.6, c.getY() + 2.1, w[2] + fz * 1.6 + lz * 2.6, w[0], c.getY() + 1.0, w[2], h[4]};
				});
				if (e == null) {
					break;
				}
				JungleGameTest.look(server, e[0], e[1], e[2], e[3], e[4], e[5]);
				context.waitTicks(12);
				shot.accept("caravanes_1492_bivouac" + (k == 0 ? "" : "_2"));
				log.accept("caravanes 1.49.2: camp: capture " + k + ", the horse's activity " + (int) e[6]);
			}
			// 1.49.4 (équipe C) : le cheval bardé qui broute (au foin) ; la tête et l'encolure suivent, de près à sa gauche
			double[] graze = null;
			for (int t = 0; t < 900 && graze == null; t += 10) {
				context.waitTicks(10);
				graze = server.computeOnServer(srv -> {
					CaravanEntity c = active(srv);
					double[] h = c == null ? null : c.bivouac149().testHorse();
					if (h == null || (int) h[4] != fr.medievalships.core.caravan.CaravanCamp.GRAZE) {
						return null;
					}
					double[] w = c.pose().toWorld(h[0], 0, h[2]);
					double yaw = Math.toRadians(c.getYaw() + h[3]);
					double fx = -Math.sin(yaw), fz = Math.cos(yaw), lx = fz, lz = -fx;
					return new double[] {w[0] + fx * 1.4 + lx * 2.0, c.getY() + 1.5, w[2] + fz * 1.4 + lz * 2.0, w[0] + fx * 0.6, c.getY() + 0.6,
							w[2] + fz * 0.6};
				});
			}
			if (graze != null) {
				context.waitTicks(20);
				JungleGameTest.look(server, graze[0], graze[1], graze[2], graze[3], graze[4], graze[5]);
				context.waitTicks(10);
				shot.accept("caravanes_1494_broute");
			}
			log.accept("caravanes 1.49.4: camp: the barded horse grazing " + (graze != null));
			server.runCommand("gamemode creative @a");
		}
		command(server, "execute as @p run caravane renvoyer");
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(me(srv), "renvoi");
			return null;
		});
		context.waitTicks(10);
	}

	// 1.49.4 (équipe C) : la quatrième passe en jeu. Les 10 bardes lues avec leur niveau de détail allégé et leur cimier ; la
	// caravane royale attelée à l'arrêt (trois quarts avant, de haut par l'arrière : le motif de croupe, la croupière, le
	// cimier) ; la vraie vue de pilotage (le conducteur sur son banc, la caméra telle qu'elle est, sans rien régler), tournée
	// par le regard libre puis remise ; au galop vue du banc (le tissu flotte : son flottement lu côté client) ; la barde
	// archimage de nuit (ses pièces luisent) ; boue et poussière, puis neige posées sur la caravane (la patine de la 1.49.1,
	// coupée pour les tests d'avant elle, remise le temps des captures) : la couche de la barde dessinée.
	private static void pass1494(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, double cx, double cz) {
		String lods = context.computeOnClient((MinecraftClient c) -> {
			CaravanModels.Horse horse = CaravanModels.horse();
			if (horse == null) {
				return "no horse";
			}
			int both = 0;
			for (CaravanType t : CaravanType.ALL) {
				CaravanModels.Armor a = CaravanModels.armor(t, horse);
				if (a != null && a.lod() != null && a.lod().pans.isEmpty() && a.crest()) {
					both++;
				}
			}
			return (horse.external() ? "external " : "fallback ") + both;
		});
		check.accept(lods.endsWith(" 10"), "caravanes 1.49.4: the ten bardings with a lighter level of detail (pans hanging) and a crest (" + lods + ")");
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(me(srv), "renvoi");
			return null;
		});
		context.waitTicks(5);
		int id = summonRoyal(server, cx, cz);
		context.waitTicks(12);
		if (id < 0) {
			check.accept(false, "caravanes 1.49.4: the royal caravan summoned");
			return;
		}
		view(context, server, server.computeOnServer(srv -> around(active(srv), 2.5, 2.2, 1.9, 0.3, 1.05)), 12);
		shot.accept("caravanes_1494_arret");
		// from above, in front and to the left, looking back at the crest, the neck, the saddle and the croup
		server.runCommand("gamemode spectator @a");
		view(context, server, server.computeOnServer(srv -> around(active(srv), 1.3, 1.7, 4.1, -0.5, 1.2)), 10);
		shot.accept("caravanes_1494_dessus");
		server.runCommand("gamemode creative @a");
		context.waitTicks(4);

		// ---- the pilot's view: on the driver's bench, the pilot camera as it is (it takes the third person itself)
		boolean boarded = server.computeOnServer(srv -> CaravanApi.board(active(srv), player(srv), fr.medievalships.core.caravan.CaravanSpec.DRIVER));
		context.waitTicks(40);
		shot.accept("caravanes_1494_pilote");
		context.runOnClient((MinecraftClient c) -> {
			for (int i = 0; i < 6; i++) {
				fr.medievalships.client.vehicle.VehicleCamera.look(c.player, 60, 0);
			}
		});
		context.waitTicks(4);
		shot.accept("caravanes_1494_pilote_cote");
		context.runOnClient((MinecraftClient c) -> {
			for (int i = 0; i < 6; i++) {
				fr.medievalships.client.vehicle.VehicleCamera.look(c.player, -60, 0);
			}
		});
		context.waitTicks(4);
		server.computeOnServer(srv -> {
			active(srv).testRoll(0.26, 50);
			return null;
		});
		double flutter = 0;
		for (int t = 0; t < 50; t++) {
			context.waitTick();
			double fl = context.computeOnClient((MinecraftClient c) -> {
				CaravanEntity e = clientCaravan(c, id);
				return e != null && e.renderData instanceof CaravanAnim a ? a.cloth148.flutter() : 0.0;
			});
			flutter = Math.max(flutter, fl);
			if (t == 34) {
				shot.accept("caravanes_1494_pilote_galop");
			}
		}
		log.accept("caravanes 1.49.4: on the driver's bench " + boarded + "; at full speed the cloth floats up to " + f(flutter) + " deg");
		check.accept(boarded && flutter > 0.5 && flutter <= ArmorCloth.MAX_FLUTTER + 1e-6,
				"caravanes 1.49.4: driven at full speed, the cloth floats behind the strides (" + boarded + ", " + f(flutter) + " deg)");
		// in a turn to the left (the driver's key), the horse swings out beside the caravan: seen from the bench
		server.computeOnServer(srv -> {
			active(srv).testRoll(0.16, 45);
			return null;
		});
		context.getInput().holdKey(o -> o.leftKey);
		context.waitTicks(24);
		shot.accept("caravanes_1494_pilote_virage");
		context.getInput().releaseKey(o -> o.leftKey);
		context.waitTicks(25);
		server.runCommand("ride @p dismount");
		context.waitTicks(10);
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON)); // the camera gives it back first
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(me(srv), "renvoi");
			return null;
		});
		context.waitTicks(10);

		// ---- at night, the archimage's barding: its gems and its star glow
		JungleGameTest.tp(server, cx + 6, Y, cz, 90, 0);
		typed(server, "caravane armure archimage");
		int night = summonRoyal(server, cx, cz);
		server.runCommand("time set 18000");
		context.waitTicks(15);
		if (night >= 0) {
			view(context, server, server.computeOnServer(srv -> around(active(srv), 2.5, 2.2, 1.9, 0.3, 1.05)), 12);
			shot.accept("caravanes_1494_nuit");
		}
		server.runCommand("time set 6000");
		typed(server, "caravane armure auto");
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(me(srv), "renvoi");
			return null;
		});
		context.waitTicks(8);

		// ---- the patina on the barding: mud and dust on the bottom of the skirts, then snow on the croup and the saddle
		fr.medievalships.core.caravan.CaravanSettings cs = ConfigManager.server().caravanes;
		final boolean patinaBefore = cs.patina;
		cs.patina = true;
		int dirty = summonRoyal(server, cx, cz);
		context.waitTicks(10);
		long armors0 = context.computeOnClient((MinecraftClient c) -> fr.medievalships.client.render.CaravanPatinaView.armors);
		if (dirty >= 0) {
			server.computeOnServer(srv -> {
				fr.medievalships.caravan.CaravanPatinaServer.test(active(srv), 0.9, 0.6, 0, true);
				return null;
			});
			context.waitTicks(20);
			view(context, server, server.computeOnServer(srv -> around(active(srv), 1.4, 2.3, 1.7, 0.1, 0.55)), 10);
			shot.accept("caravanes_1494_boue");
			server.computeOnServer(srv -> {
				fr.medievalships.caravan.CaravanPatinaServer.test(active(srv), 0, 0, 0.95, true);
				return null;
			});
			context.waitTicks(20);
			server.runCommand("gamemode spectator @a");
			view(context, server, server.computeOnServer(srv -> around(active(srv), 1.3, 1.7, 4.1, -0.5, 1.2)), 10);
			shot.accept("caravanes_1494_neige");
			server.runCommand("gamemode creative @a");
		}
		long armors1 = context.computeOnClient((MinecraftClient c) -> fr.medievalships.client.render.CaravanPatinaView.armors);
		log.accept("caravanes 1.49.4: the barding's patina drawn " + (armors1 - armors0) + " times");
		check.accept(dirty >= 0 && armors1 > armors0, "caravanes 1.49.4: the barding takes the caravan's mud, dust and snow (" + (armors1 - armors0) + " frames)");
		server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c != null) {
				fr.medievalships.caravan.CaravanPatinaServer.test(c, 0, 0, 0, false);
			}
			CaravanManager.dismiss(me(srv), "renvoi");
			fr.medievalships.caravan.CaravanPatinaServer.forget(srv.getOverworld(), me(srv));
			return null;
		});
		cs.patina = patinaBefore;
		context.waitTicks(8);
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final double cx = x0 + 0.5, cz = z0 - 30.0;
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("weather clear");
		final boolean choiceSetting = ConfigManager.server().caravanes.armorChoice;
		ConfigManager.server().caravanes.armorChoice = true;
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			CaravanData.get(srv).setArmor(me(srv), HorseArmorStyle.Choice.AUTO);
			CaravanData.get(srv).forget147C(me(srv));
			return null;
		});
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));

		// ---- the ten bardings read, each with its sixteen pans of cloth, on the horse drawn now
		String models = context.computeOnClient((MinecraftClient c) -> {
			CaravanModels.Horse horse = CaravanModels.horse();
			if (horse == null) {
				return "no horse";
			}
			StringBuilder sb = new StringBuilder(horse.external() ? "external" : "fallback");
			for (CaravanType t : CaravanType.ALL) {
				CaravanModels.Armor a = CaravanModels.armor(t, horse);
				sb.append(' ').append(t.id()).append('=').append(a == null ? "-" : String.valueOf(a.fit().pans.size()));
			}
			return sb.toString();
		});
		log.accept("caravanes 1.48: bardings read: " + models);
		boolean allPans = true;
		for (CaravanType t : CaravanType.ALL) {
			allPans &= models.contains(" " + t.id() + "=40"); // 1.49.2 (équipe C) : vingt pans par flanc
		}
		check.accept(allPans, "caravanes 1.49.2: the ten bardings read, forty pans of cloth each (" + models + ")");

		// ---- /caravane armure: the choice and the list; a word unknown refused
		Object[] shown = typed(server, "caravane armure");
		check.accept(Integer.valueOf(1).equals(shown[0]), "caravanes 1.48: /caravane armure tells the choice and the styles (" + shown[0] + ")");
		Object[] unknown = typed(server, "caravane armure licorne");
		check.accept(Integer.valueOf(-1).equals(unknown[0]) && String.valueOf(unknown[1]).contains("licorne"),
				"caravanes 1.48: an unknown barding is refused (" + unknown[1] + ")");

		// ---- the royal caravan summoned with the warrior's barding chosen beforehand: saved, synced, drawn
		Object[] chosen = typed(server, "caravane armure guerrier");
		String saved = server.computeOnServer(srv -> CaravanData.get(srv).armor(me(srv)).encode());
		check.accept(Integer.valueOf(1).equals(chosen[0]) && "guerrier".equals(saved),
				"caravanes 1.48: /caravane armure guerrier saved for the owner (" + chosen[0] + ", " + saved + ")");
		JungleGameTest.tp(server, cx + 6, Y, cz, 90, 0);
		context.waitTicks(5);
		int id = summonRoyal(server, cx, cz);
		check.accept(id >= 0, "caravanes 1.48: the royal caravan summoned");
		context.waitTicks(10);
		Object[] seen = clientArmor(context, id);
		log.accept("caravanes 1.48: royal caravan, armour on the client: " + seen[0] + " -> " + seen[1]);
		check.accept("guerrier".equals(seen[0]) && "guerrier".equals(seen[1]),
				"caravanes 1.48: the client reads the warrior's barding on the royal horse (" + seen[0] + ", " + seen[1] + ")");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		view(context, server, server.computeOnServer(srv -> around(active(srv), 2.5, 2.2, 1.9, 0.3, 1.05)), 15);
		shot.accept("caravanes_148_choix_guerrier");
		// none: the horse bare; then each its own again
		typed(server, "caravane armure aucune");
		context.waitTicks(6);
		Object[] bare = clientArmor(context, id);
		check.accept("aucune".equals(bare[0]) && "-".equals(bare[1]), "caravanes 1.48: /caravane armure aucune: the horse bare on the client (" + bare[0] + ")");
		shot.accept("caravanes_148_choix_aucune");
		typed(server, "caravane armure auto");
		context.waitTicks(6);
		Object[] own = clientArmor(context, id);
		String savedAuto = server.computeOnServer(srv -> CaravanData.get(srv).armor(me(srv)).encode());
		check.accept("".equals(own[0]) && "royale".equals(own[1]) && "".equals(savedAuto),
				"caravanes 1.48: /caravane armure auto: its own barding again, nothing saved (" + own[1] + ")");
		// the setting off: the choice refused, every horse in its own barding (the choice kept)
		typed(server, "caravane armure corsaire");
		ConfigManager.server().caravanes.armorChoice = false;
		Object[] refused = typed(server, "caravane armure archimage");
		String keptOff = server.computeOnServer(srv -> CaravanData.get(srv).armor(me(srv)).encode());
		check.accept(Integer.valueOf(-1).equals(refused[0]) && "corsaire".equals(keptOff),
				"caravanes 1.48: the setting off refuses the choice, the saved one kept (" + refused[0] + ", " + keptOff + ")");
		ConfigManager.server().caravanes.armorChoice = true;
		typed(server, "caravane armure auto");
		context.waitTicks(4);
		// 1.49.2 (équipe C) : la barde royale de la troisième passe, attelée à l'arrêt (trois quarts avant et arrière)
		view(context, server, server.computeOnServer(srv -> around(active(srv), 2.5, 2.2, 1.9, 0.3, 1.05)), 12);
		shot.accept("caravanes_1492_arret");
		view(context, server, server.computeOnServer(srv -> around(active(srv), -1.6, 2.4, 2.3, -0.6, 1.1)), 8);
		shot.accept("caravanes_1492_arret_arriere");

		// ---- at full speed: the cloth flares on the client, the pans posed each frame (a capture in profile)
		long posed0 = context.computeOnClient((MinecraftClient c) -> ArmorCloth.posed);
		double[] eye = {cx + 5.0, Y + 1.8, cz + 9.0, cx, Y + 1.0, cz + 9.0};
		JungleGameTest.look(server, eye[0], eye[1], eye[2], eye[3], eye[4], eye[5]);
		context.waitTicks(4);
		server.computeOnServer(srv -> {
			active(srv).testRoll(0.26, 55);
			return null;
		});
		double maxFlare = 0, maxTrail = 0;
		boolean shotTaken = false, backTaken = false;
		for (int i = 0; i < 60; i++) {
			context.waitTicks(1);
			double[] cloth = context.computeOnClient((MinecraftClient c) -> {
				CaravanEntity e = clientCaravan(c, id);
				return e != null && e.renderData instanceof CaravanAnim a ? new double[] {a.cloth148.flare(), a.cloth148.trail()} : new double[] {0, 0};
			});
			maxFlare = Math.max(maxFlare, cloth[0]);
			maxTrail = Math.max(maxTrail, cloth[1]);
			double hz = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				return c == null ? 0 : horseMiddle(c)[2];
			});
			if (!shotTaken && hz >= cz + 9.0) {
				shot.accept("caravanes_148_galop");
				shotTaken = true;
			}
			if (shotTaken && !backTaken && hz >= cz + 12.0) {
				shot.accept("caravanes_1492_galop_arriere"); // 1.49.2 (équipe C) : la croupe au galop, de trois quarts arrière
				backTaken = true;
			}
		}
		long posed1 = context.computeOnClient((MinecraftClient c) -> ArmorCloth.posed);
		log.accept("caravanes 1.48: full speed: cloth flare up to " + f(maxFlare) + " deg, lean " + f(maxTrail) + " deg, pans posed " + (posed1 - posed0)
				+ " times");
		check.accept(maxFlare > 8 && maxFlare <= ArmorCloth.MAX_FLARE, "caravanes 1.48: at full speed the cloth flares (" + f(maxFlare) + " deg)");
		check.accept(maxTrail > 4 && maxTrail <= ArmorCloth.MAX_TRAIL, "caravanes 1.48: at full speed the cloth trails behind (" + f(maxTrail) + " deg)");
		check.accept(posed1 - posed0 > 20, "caravanes 1.48: the pans posed frame by frame (" + (posed1 - posed0) + ")");
		check.accept(shotTaken, "caravanes 1.48: the horse at full speed photographed in profile");
		context.waitTicks(10);
		pass1494(context, server, check, log, shot, cx, cz); // 1.49.4 (équipe C)

		// ---- the 1.47 finery worn with a barding: the royal's own, then the dragon hunters' (horns and crest)
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(me(srv), "renvoi");
			HorseFinery full = new HorseFinery();
			full.addPlume();
			full.dyePlume(CaravanDyes.byId("red"));
			full.addFlower("minecraft:poppy");
			full.addFlower("minecraft:cornflower");
			full.addFlower("minecraft:oxeye_daisy");
			full.addBells();
			CaravanData.get(srv).setFinery(me(srv), full);
			return null;
		});
		context.waitTicks(5);
		int id2 = summonRoyal(server, cx, cz);
		context.waitTicks(15);
		view(context, server, server.computeOnServer(srv -> around(active(srv), 2.4, 1.8, 2.0, 0.6, 1.35)), 15);
		shot.accept("caravanes_148_parure_royale");
		typed(server, "caravane armure chasseur_dragons");
		context.waitTicks(8);
		Object[] dragon = clientArmor(context, id2);
		String finery = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id2);
			return e == null ? "?" : e.finery().encode();
		});
		check.accept("chasseur_dragons".equals(dragon[1]) && HorseFinery.decode(finery).complete(),
				"caravanes 1.48: the finery worn with the dragon hunters' barding (" + dragon[1] + ", " + finery + ")");
		view(context, server, server.computeOnServer(srv -> around(active(srv), 2.4, 1.8, 2.0, 0.6, 1.35)), 10);
		shot.accept("caravanes_148_parure_armure");
		typed(server, "caravane armure auto");
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(me(srv), "renvoi");
			CaravanData.get(srv).forget147C(me(srv));
			return null;
		});
		context.waitTicks(5);

		// ---- the ten caravans in a row, each horse in its own barding: front, profile, from behind; then the row
		JungleGameTest.tp(server, x0, Y, z0 - 24, 0, 10);
		context.waitTicks(10);
		command(server, "execute as @p run caravane test");
		context.waitTicks(30);
		List<Object[]> row = server.computeOnServer(srv -> {
			List<Object[]> out = new ArrayList<>();
			for (CaravanEntity c : CaravanManager.all()) {
				if (me(srv).equals(c.owner())) {
					out.add(new Object[] {c.caravanType().id(), c.getId(), around(c, 2.5, 2.2, 1.9, 0.3, 1.05), around(c, 0.1, 3.0, 1.7, 0.1, 0.95),
							around(c, -1.3, 2.6, 2.4, -0.5, 1.1)});
				}
			}
			return out;
		});
		int worn = 0;
		for (Object[] r : row) {
			Object[] a = clientArmor(context, (Integer) r[1]);
			if (r[0].equals(a[1])) {
				worn++;
			}
		}
		check.accept(row.size() == 10 && worn == 10, "caravanes 1.48: the ten horses each in its own barding on the client (" + worn + "/" + row.size() + ")");
		for (Object[] r : row) {
			view(context, server, (double[]) r[2], 10);
			shot.accept("caravanes_148_" + r[0] + "_face");
			view(context, server, (double[]) r[3], 8);
			shot.accept("caravanes_148_" + r[0] + "_profil");
			view(context, server, (double[]) r[4], 8);
			shot.accept("caravanes_148_" + r[0] + "_arriere");
		}
		// the row from the front (they face +z), a little to the side and above
		JungleGameTest.look(server, x0 + 4.0, Y + 5.0, z0 - 24 + 15.0, x0, Y + 1.2, z0 - 24 + 3.0);
		context.waitTicks(10);
		shot.accept("caravanes_148_rang");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		JungleGameTest.tp(server, x0, Y, z0 - 24, 0, 0);
		context.waitTicks(5);
		command(server, "execute as @p run caravane renvoyer");
		context.waitTicks(10);
		camp(context, server, log, shot, cx, cz);

		// ---- clean up: nothing of this test left for the next ones
		ConfigManager.server().caravanes.armorChoice = choiceSetting;
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(me(srv), "renvoi");
			CaravanData.get(srv).setArmor(me(srv), HorseArmorStyle.Choice.AUTO);
			return null;
		});
		log.accept("caravanes 1.48: bardings done");
	}
}
