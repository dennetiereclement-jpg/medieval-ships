package fr.medievalships.test;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.function.Function;

import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.GameOptions;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.option.Perspective;
import net.minecraft.client.render.entity.state.EntityRenderState;
import net.minecraft.client.render.entity.state.LivingEntityRenderState;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.ItemEntity;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.passive.VillagerEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.api.MontureApi;
import fr.medievalships.client.monture.MontureClientFx;
import fr.medievalships.client.monture.MontureJournalScreen;
import fr.medievalships.client.monture.MontureVieClient;
import fr.medievalships.client.monture.MonturesClientInit;
import fr.medievalships.client.render.MontureCavalier;
import fr.medievalships.client.render.MontureModels;
import fr.medievalships.client.render.MontureRenderer;
import fr.medievalships.client.vehicle.VehicleCamera;
import fr.medievalships.client.vehicle.VehicleSounds;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureMotion;
import fr.medievalships.core.monture.MontureSettings;
import fr.medievalships.core.monture.MontureWind;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.monture.MontureEntity;
import fr.medievalships.monture.MontureFiches;
import fr.medievalships.monture.MontureManager;
import fr.medievalships.monture.Montures;
import fr.medievalships.vehicle.PilotedVehicle;

/**
 * 1.50.0 (équipe F) : le test en jeu des montures ({@code -PgametestOnly=montures}). Il parcourt <b>toutes les fiches
 * présentes</b> (les montures d'essai du socle, et les 20 du contrat une fois livrées) :
 *
 * <ul>
 * <li>les fiches lues, leurs modèles complets (os obligatoires), dessinés par le client (pas de modèle de secours) ;</li>
 * <li>pour chaque monture : invoquée au sol, captures de profil, de trois-quarts et de nuit, montée par le vrai clic droit,
 * caméra de pilotage derrière, avancer, tourner, reculer avec les vraies touches (capture en mouvement et en vue de
 * pilotage), passager à sa place, descendre (Maj) libre à côté, renvoyée ; un mur jamais traversé ni cassé ;</li>
 * <li>le traîneau plus rapide sur la neige que sur la pierre, le chariot à voile plus rapide vent arrière que vent debout,
 * jamais bloqué ;</li>
 * <li>une seule monture active, caravanes comprises ; une monture en double disparaît ; l'objet d'invocation (acquis au
 * premier usage) ; le journal ; les commandes ; le changement de dimension.</li>
 * </ul>
 */
public final class MontureGameTest {
	private static final int X = 23000, Z = 0;
	private static final int GROUND = -60, Y = GROUND + 1;
	private static final int WALL_X = X + 60, WALL_Z = Z + 16, SNOW_X = X - 30, STONE_X = X - 14, WIND_X = X + 28, WIND_Z = Z + 50;
	/**
	 * 1.53.0 (R) : le petit relief des captures, à côté de l'aire (vers +Z, sept blocs de large) : une dalle (z0, z0+1), une
	 * marche d'un bloc (z0+4 à z0+7), trois marches d'escalier (z0+10 à z0+12) jusqu'à un palier de trois blocs ; effacé
	 * après les montures (rien ne le croise ensuite).
	 */
	private static final int RELIEF_X = X + 40, RELIEF_Z = Z - 28;
	/**
	 * 1.54.5 (R12) : la marche de la vue {@code _10_marche}, à l'écart du relief : un palier d'un bloc de haut, trois blocs de
	 * large (x de MARCHE_X − 1 à MARCHE_X + 1), sept de long, dont le bord est en z = MARCHE_Z (l'animal dessus regarde vers
	 * +Z, le vide devant lui) ; bâti et effacé avec le relief.
	 */
	private static final int MARCHE_X = X + 80, MARCHE_Z = Z - 20;
	/**
	 * 1.54.10 (R15) : l'escalier de la vue {@code _11_escalier}, à côté de la marche (douze blocs plus loin vers +X, derrière
	 * l'œil de la vue 10, qui ne le voit pas) : trois marches d'escalier (de z = ESCALIER_Z à ESCALIER_Z + 2, un demi-bloc par
	 * demi-bloc, comme celles du relief) jusqu'à un palier de trois blocs, cinq blocs de large (x de ESCALIER_X − 2 à
	 * ESCALIER_X + 2) ; bâti et effacé avec le relief. 1.54.11 (R17) : trois blocs de large (x de ESCALIER_X − 1 à
	 * ESCALIER_X + 1), de vrais blocs d'escalier en chêne posés sur un socle de briques de pierre (le profil de
	 * {@code MontureMarcheTest#marches} : deux demi-marches de 8 px par bloc) ; vu de côté sur un socle de planches, il se
	 * lisait comme un tas de blocs pleins, et sa largeur cachait l'animal derrière son flanc.
	 */
	private static final int ESCALIER_X = MARCHE_X + 12, ESCALIER_Z = MARCHE_Z - 6;
	private static final List<String> REASONS = Collections.synchronizedList(new ArrayList<>());
	private static boolean listening;

	private MontureGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static MontureEntity active(MinecraftServer srv) {
		List<ServerPlayerEntity> players = srv.getPlayerManager().getPlayerList();
		return players.isEmpty() ? null : MontureManager.active(players.get(0).getUuid());
	}

	private static Box area() {
		return new Box(X - 60, GROUND - 10, Z - 60, X + 120, GROUND + 40, Z + 120);
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.2f", v);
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

	/** La monture active du joueur : {existe, x, y, z, lacet, vitesse, passagers, place du joueur (-1), fiche}. */
	private static Object[] state(TestServerContext server) {
		return server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			if (m == null || m.isRemoved()) {
				return new Object[] {false, 0.0, 0.0, 0.0, 0.0, 0.0, 0, -1, ""};
			}
			ServerPlayerEntity p = player(srv);
			return new Object[] {true, m.getX(), m.getY(), m.getZ(), (double) m.getYaw(), m.serverSpeed(), m.getPassengerList().size(),
					p.getVehicle() == m ? m.seatOf(p) : -1, m.ficheId()};
		});
	}

	private static double d(Object o) {
		return o instanceof Number n ? n.doubleValue() : Double.NaN;
	}

	/** Invoque une monture à une place, le joueur un peu à l'écart ; rend son id d'entité (-1 : échec) et le message. */
	private static Object[] summonAt(ClientGameTestContext context, TestServerContext server, String id, double x, double z, float yaw) {
		JungleGameTest.tp(server, x + 6, Y, z - 6, 0, 0);
		context.waitTicks(12);
		Object[] r = server.computeOnServer(srv -> {
			MontureManager.Result res = MontureManager.summonAt(player(srv), id, srv.getOverworld(), x, Y, z, yaw);
			return new Object[] {res.mount() == null ? -1 : res.mount().getId(), res.message()};
		});
		context.waitTicks(4);
		return r;
	}

	private static void dismiss(ClientGameTestContext context, TestServerContext server) {
		server.computeOnServer(srv -> {
			MontureManager.dismiss(player(srv).getUuid(), "renvoi");
			return null;
		});
		context.waitTicks(3);
	}

	/** R20 : la place de l'entité {@code id} telle que le client la dessine ({x, y, z}), ou null s'il ne l'a pas. */
	private static double[] clientPos(ClientGameTestContext context, int id) {
		return context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			return e == null || e.isRemoved() ? null : new double[] {e.getX(), e.getY(), e.getZ()};
		});
	}

	/** Les montures que le client a, et celles que son rendu a dessinées. */
	private static int[] clientMounts(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> {
			int n = 0, drawn = 0;
			if (c.world != null) {
				for (Entity e : c.world.getEntities()) {
					if (e instanceof MontureEntity m && !m.isRemoved()) {
						n++;
						if (m.renderData != null) {
							drawn++;
						}
					}
				}
			}
			return new int[] {n, drawn};
		});
	}

	/**
	 * L'œil du joueur à un point du repère de la monture, regardant un autre point de ce repère ; R22 : rend l'œil dans le monde
	 * (null sans monture).
	 */
	private static double[] lookFrom(ClientGameTestContext context, TestServerContext server, double[] eyeLocal, double[] targetLocal) {
		double[] e = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			if (m == null) {
				return null;
			}
			ShipPose p = m.pose();
			double[] eye = p.toWorld(eyeLocal[0], eyeLocal[1], eyeLocal[2]);
			double[] t = p.toWorld(targetLocal[0], targetLocal[1], targetLocal[2]);
			return new double[] {eye[0], eye[1], eye[2], t[0], t[1], t[2]};
		});
		if (e == null) {
			return null;
		}
		JungleGameTest.look(server, e[0], e[1], e[2], e[3], e[4], e[5]);
		return new double[] {e[0], e[1], e[2]};
	}

	/** La boîte principale de la monture active (repère local) : {x1, y1, z1, x2, y2, z2}. */
	private static double[] mainBox(TestServerContext server) {
		return server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			MontureMotion.Params s = m == null ? null : m.shape();
			return s == null || s.boxes.isEmpty() ? new double[] {-0.6, 0, -1, 0.6, 1.6, 1} : s.boxes.get(0).clone();
		});
	}

	/** Le joueur debout à gauche de la monture, regardant son flanc ; puis le vrai clic droit. */
	private static void clickMount(ClientGameTestContext context, TestServerContext server) {
		double[] b = mainBox(server);
		double cz = (b[2] + b[5]) / 2, h = Math.max(0.6, Math.min(1.4, b[4] * 0.5));
		lookFrom(context, server, new double[] {b[3] + 1.8, 1.62, cz}, new double[] {b[3] - 0.15, h, cz});
		context.waitTicks(12);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(12);
	}

	private static void tap(ClientGameTestContext context, Function<GameOptions, KeyBinding> key, int taps, int gap) {
		for (int i = 0; i < taps; i++) {
			context.getInput().holdKey(key);
			context.waitTicks(2);
			context.getInput().releaseKey(key);
			context.waitTicks(gap);
		}
	}

	/** Caméra, point visé et cap vus du client : {camX, camY, camZ, focusX, focusY, focusZ, cap, perspective}. */
	private static double[] view(ClientGameTestContext context, int id) {
		return context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			if (!(e instanceof PilotedVehicle v)) {
				return null;
			}
			Vec3d cp = c.gameRenderer.getCamera().getCameraPos();
			Vec3d fc = v.cameraFocus(1f);
			return new double[] {cp.x, cp.y, cp.z, fc.x, fc.y, fc.z, v.headingYaw(1f), c.options.getPerspective().ordinal()};
		});
	}

	/**
	 * R22 : le joueur passe en spectateur pour une vue fixe (profil, trois-quarts, gros plan, nuit, tête, gueule, relief, marche,
	 * escalier), puis revient en créatif. Avant, le vol du créatif, allumé alors que le joueur était au sol, était éteint par le
	 * client dès l'image suivante (un joueur qui vole et touche le sol se pose) : l'œil posé en l'air retombait jusqu'à
	 * hauteur d'homme, et un œil posé à moins de 1,62 bloc au-dessus du sol mettait les pieds du joueur dans le sol (la vue de
	 * profil des animaux, à 1,6 : prise de 0,45 bloc de haut d'après le calcul, un joueur couché sans doute). En spectateur, il
	 * ne tombe pas et ne touche rien (R20 pour la vue 11).
	 */
	private static void vueFixe(ClientGameTestContext context, TestServerContext server, boolean on) {
		// 1.54.15 : sans la commande /gamemode, dont le message restait dans le chat des captures de pilotage suivantes
		server.computeOnServer(srv -> {
			for (ServerPlayerEntity p : srv.getPlayerManager().getPlayerList()) {
				p.changeGameMode(on ? net.minecraft.world.GameMode.SPECTATOR : net.minecraft.world.GameMode.CREATIVE);
			}
			return Boolean.TRUE;
		});
		context.runOnClient((MinecraftClient c) -> c.inGameHud.getChatHud().clear(false));
		context.waitTicks(2);
	}

	/** R20, R22 : l'œil de la capture (la caméra du client) est-il à moins de 0,3 bloc de là où on l'a posé ({@code eye}, monde) ? */
	private static void oeilPose(ClientGameTestContext context, BiConsumer<Boolean, String> check, String t, String vue, double[] eye) {
		if (eye == null) {
			return;
		}
		double[] seen = context.computeOnClient((MinecraftClient c) -> {
			Vec3d p = c.gameRenderer.getCamera().getCameraPos();
			return new double[] {p.x, p.y, p.z};
		});
		double off = Math.sqrt((seen[0] - eye[0]) * (seen[0] - eye[0]) + (seen[1] - eye[1]) * (seen[1] - eye[1]) + (seen[2] - eye[2]) * (seen[2] - eye[2]));
		check.accept(off < 0.3, t + vue + " : l'œil de la capture est là où on l'a posé (écart " + f(off) + " bloc, à " + f(seen[1] - Y)
				+ " au-dessus de l'aire)");
	}

	/**
	 * R22 : la boîte du modèle d'un animal et celle de sa tête (repère de la monture, blocs, à l'échelle de sa fiche :
	 * {@code MontureModelInfo.bounds} et {@code headBounds}, la seconde null sans os {@code head}) ; null pour un véhicule. Les
	 * modèles dépassent leur fiche : le cheval monte à 3,27 blocs pour 2,3.
	 */
	private static double[][] boites(TestServerContext server, String id) {
		return server.computeOnServer(srv -> {
			MontureFiches.Entry en = MontureFiches.get(id);
			if (en == null || en.fiche().sorte().vehicule()) {
				return null;
			}
			return new double[][] {en.info().bounds().clone(), en.info().headBounds()};
		});
	}

	/** R22 : le champ de l'image en hauteur (degrés, celui du créatif ; 16/9 en largeur) et la marge gardée de chaque côté. */
	static final double CADRE_CHAMP = 70, CADRE_MARGE = 0.12;

	/**
	 * R22 : l'œil et le point visé (repère de la monture) pour qu'une boîte {minX, minY, minZ, maxX, maxY, maxZ} tienne entière
	 * dans l'image, avec une marge de {@link #CADRE_MARGE} de chaque côté. Le regard garde le cap de {@code eye} vers
	 * {@code aim} ; il s'incline pour mettre la boîte au milieu de l'image en hauteur ; l'œil recule le long de ce cap, à la
	 * même hauteur, tant que la boîte n'y tient pas (six blocs au plus). Le champ est celui du créatif (70° en hauteur, 16/9) :
	 * en spectateur, le vol l'élargit d'un dixième, et la marge aussi.
	 */
	static double[][] cadre(double[] eye, double[] aim, double[] box) {
		double fx = aim[0] - eye[0], fz = aim[2] - eye[2], n = Math.hypot(fx, fz);
		fx /= n;
		fz /= n;
		double ty = Math.tan(Math.toRadians(CADRE_CHAMP / 2)) * (1 - CADRE_MARGE), tx = ty * 16 / 9;
		double[] e = eye.clone(), f = {fx, 0, fz};
		for (int k = 0; k <= 60; k++) {
			e = new double[] {eye[0] - fx * 0.1 * k, eye[1], eye[2] - fz * 0.1 * k};
			// l'inclinaison qui met la boîte au milieu de l'image en hauteur
			double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
			boolean devant = true;
			for (int c = 0; c < 8; c++) {
				double vx = ((c & 1) == 0 ? box[0] : box[3]) - e[0], vy = ((c & 2) == 0 ? box[1] : box[4]) - e[1], vz = ((c & 4) == 0 ? box[2] : box[5]) - e[2];
				double a = vx * fx + vz * fz;
				devant &= a > 0.05;
				double el = Math.atan2(vy, a);
				lo = Math.min(lo, el);
				hi = Math.max(hi, el);
			}
			if (!devant) {
				continue;
			}
			double p = (lo + hi) / 2;
			f = new double[] {fx * Math.cos(p), Math.sin(p), fz * Math.cos(p)};
			// la droite et le haut de l'image
			double[] r = {-f[2], 0, f[0]};
			double rn = Math.hypot(r[0], r[2]);
			r = new double[] {r[0] / rn, 0, r[2] / rn};
			double[] u = {r[1] * f[2] - r[2] * f[1], r[2] * f[0] - r[0] * f[2], r[0] * f[1] - r[1] * f[0]};
			boolean tient = true;
			for (int c = 0; c < 8 && tient; c++) {
				double vx = ((c & 1) == 0 ? box[0] : box[3]) - e[0], vy = ((c & 2) == 0 ? box[1] : box[4]) - e[1], vz = ((c & 4) == 0 ? box[2] : box[5]) - e[2];
				double d = vx * f[0] + vy * f[1] + vz * f[2];
				tient = d > 0.05 && Math.abs((vx * r[0] + vy * r[1] + vz * r[2]) / d) <= tx && Math.abs((vx * u[0] + vy * u[1] + vz * u[2]) / d) <= ty;
			}
			if (tient) {
				break;
			}
		}
		return new double[][] {e, {e[0] + f[0], e[1] + f[1], e[2] + f[2]}};
	}


	/**
	 * Le joueur est-il debout, libre de tout bloc et des vraies boîtes de la monture (tournées avec elle, pas la boîte du
	 * monde qui les englobe), à pied ? {libre, détail}.
	 */
	private static Object[] standingFree(TestServerContext server) {
		return server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			ServerWorld w = srv.getOverworld();
			boolean outOfMount = true;
			String where = "";
			MontureEntity m = active(srv);
			MontureMotion.Params s = m == null ? null : m.shape();
			if (s != null) {
				double[] l = m.pose().toLocal(p.getX(), p.getY(), p.getZ());
				where = String.format(Locale.ROOT, ", à x %.2f y %.2f z %.2f du centre", l[0], l[1], l[2]);
				double r = p.getWidth() / 2 - 0.1;
				for (double[] b : s.boxes) {
					boolean inside = l[0] > b[0] - r && l[0] < b[3] + r && l[2] > b[2] - r && l[2] < b[5] + r && l[1] < b[4] - 0.1
							&& l[1] + p.getHeight() > b[1] + 0.1;
					outOfMount &= !inside;
				}
			}
			boolean free = w.isSpaceEmpty(p);
			return new Object[] {!p.hasVehicle() && free && outOfMount,
					"à pied " + !p.hasVehicle() + ", hors des blocs " + free + ", hors de la monture " + outOfMount + where};
		});
	}

	// ------------------------------------------------------------------ le scénario

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot) {
		run(context, server, world, check, log, shot, true);
	}

	/**
	 * @param full toutes les vérifications et les captures pour chaque monture ; sinon (le serveur dédié de la passe
	 *             complète, pour tenir dans le temps du job) : invoquer, monter, avancer, renvoyer pour chacune, et les
	 *             vérifications d'ensemble
	 */
	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot, boolean full) {
		if (!listening) {
			listening = true;
			MontureApi.DISMISSED.register((mount, owner, reason) -> REASONS.add(reason));
		}
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("weather clear");
		server.runCommand("effect clear @a");
		server.runCommand("clear @a");
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X - 48, Z - 48, X + 104, Z + 88));
		JungleGameTest.tp(server, X, Y + 10, Z - 24, 0, 20);
		context.waitTicks(20);
		JungleGameTest.platform(context, server, X - 44, Z - 44, X + 100, Z + 84);
		// la piste de neige du traîneau, le mur
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:snow_block", SNOW_X - 6, GROUND, Z - 12, SNOW_X + 6, GROUND, Z + 70));
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:cobblestone", WALL_X - 10, Y, WALL_Z, WALL_X + 10, Y + 4, WALL_Z));
		relief(server, true);
		server.runCommand("kill @e[type=minecraft:item]");
		server.computeOnServer(srv -> {
			MontureManager.dismiss(player(srv).getUuid(), "renvoi");
			CaravanApi.dismiss(player(srv));
			return null;
		});
		REASONS.clear();

		// ---- les fiches et les modèles
		Object[] fiches = server.computeOnServer(srv -> new Object[] {MontureFiches.ids(), MontureFiches.problems(), Montures.itemIds()});
		@SuppressWarnings("unchecked")
		List<String> ids = new ArrayList<>((List<String>) fiches[0]);
		@SuppressWarnings("unchecked")
		List<String> problems = (List<String>) fiches[1];
		@SuppressWarnings("unchecked")
		List<String> items = (List<String>) fiches[2];
		log.accept("montures: fiches lues : " + String.join(", ", ids));
		for (String p : problems) {
			log.accept("montures: remarque : " + p);
		}
		check.accept(ids.contains("_essai_animal") && ids.contains("_essai_attele") && ids.contains("_essai_autonome"),
				"montures: les trois montures d'essai sont lues (" + ids.size() + " fiches)");
		check.accept(items.containsAll(Montures.CONTRAT.keySet()) && items.contains("_essai_animal"),
				"montures: un objet d'invocation pour chacun des 20 ids du contrat et pour les essais (" + items.size() + ")");
		for (String id : ids) {
			Object[] e = server.computeOnServer(srv -> {
				MontureFiches.Entry en = MontureFiches.get(id);
				return new Object[] {en != null && en.modelFound(), en == null ? "?" : String.join(", ", en.missingBones())};
			});
			check.accept(Boolean.TRUE.equals(e[0]) && "".equals(e[1]), "montures " + id + ": modèle trouvé, os obligatoires présents (" + e[1] + ")");
		}
		Object[] client = context.computeOnClient((MinecraftClient c) -> {
			int ready = 0, fallback = 0;
			for (String id : ids) {
				MontureFiche fi = MontureFiches.fiche(id);
				MontureModels.Model m = fi == null ? null : MontureModels.of(fi);
				if (m != null) {
					ready++;
					fallback += m.fallback() ? 1 : 0;
				}
			}
			return new Object[] {ready, fallback, MontureEntity.clientTicker != null, MonturesClientInit.journalKey != null && MonturesClientInit.journalKey.isUnbound(),
					MontureFiches.ids().size()};
		});
		check.accept(Integer.valueOf(ids.size()).equals(client[0]) && Integer.valueOf(0).equals(client[1]),
				"montures: le client a un modèle pour chaque fiche, aucun de secours (" + client[0] + ", " + client[1] + " de secours)");
		check.accept(Boolean.TRUE.equals(client[2]), "montures: les effets du client sont branchés (point d'entrée client)");
		check.accept(Boolean.TRUE.equals(client[3]), "montures: la touche du journal existe, non attribuée par défaut");
		check.accept(Integer.valueOf(ids.size()).equals(client[4]), "montures: le client connaît les mêmes fiches que le serveur (" + client[4] + ")");

		// ---- chaque monture
		for (String id : ids) {
			mount(context, server, id, check, log, shot, full);
		}
		relief(server, false);

		// ---- le traîneau sur la neige, le chariot à voile au vent
		for (String id : ids) {
			MontureFiche fi = server.computeOnServer(srv -> MontureFiches.fiche(id));
			if (fi != null && fi.terrain() != null) {
				sled(context, server, id, check, log);
			}
			if (fi != null && fi.propulsion() == MontureFiche.Propulsion.VENT) {
				wind(context, server, id, check, log);
			}
		}

		// ---- une seule monture active, caravanes comprises ; une monture en double disparaît
		oneActive(context, server, check, log);
		// ---- l'objet d'invocation, le journal, les commandes
		item(context, server, check, log);
		journal(context, server, check, log, shot);
		commands(context, server, check);
		// ---- le changement de dimension renvoie la monture
		dimension(context, server, check);
		// ---- 1.51.0 (équipe Z) : le principe « Zelda » (sifflet, suis-moi, peur, soins, élan, destination, route), d'abord la
		// monture renvoyée par ce changement de dimension, qu'un coup de sifflet fait reparaître
		MontureVieGameTest.run(context, server, check, log, full);

		server.computeOnServer(srv -> {
			MontureManager.dismiss(player(srv).getUuid(), "renvoi");
			return null;
		});
		server.runCommand("kill @e[type=minecraft:villager,tag=monture_test]");
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:air", WALL_X - 10, Y, WALL_Z, WALL_X + 10, Y + 4, WALL_Z));
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 48, Z - 48, X + 104, Z + 88));
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = false;
			c.options.setPerspective(Perspective.FIRST_PERSON);
		});
		int left = server.computeOnServer(srv -> srv.getOverworld().getEntitiesByClass(MontureEntity.class, area(), e -> true).size());
		check.accept(left == 0, "montures: aucune monture ne reste à la fin (" + left + ")");
		Object[] stats = context.computeOnClient((MinecraftClient c) -> new Object[] {MontureRenderer.drawn, MontureRenderer.animalsDrawn,
				MontureClientFx.soundsPlayed, MontureClientFx.particles, MontureModels.loaded});
		log.accept("montures: dessinées " + stats[0] + " fois, animaux attelés " + stats[1] + ", sons de fiche " + stats[2] + ", particules " + stats[3]
				+ ", modèles lus " + stats[4]);
	}

	// ------------------------------------------------------------------ une monture

	/**
	 * 1.54.5 (R11) : les captures de la tête d'un animal. {@code _8_tete} : de profil (côté +x, comme la vue 1), cadrée sur
	 * l'encombrement de l'os {@code head} au repos (avec la mâchoire et les cornes), l'œil du joueur jamais plus bas que debout
	 * sur l'aire ni dans le corps. {@code _9_gueule} (les animaux à mâchoire) : le même cadre au plein d'un bâillement, que le
	 * client de la capture avance ({@link MontureVieClient#baillerPourCapture}) : on voit l'intérieur de la gueule. Rien pour
	 * un véhicule.
	 */
	private static void headShots(ClientGameTestContext context, TestServerContext server, String id, int eid, String t, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot) {
		Object[] head = server.computeOnServer(srv -> {
			MontureFiches.Entry en = MontureFiches.get(id);
			if (en == null || en.fiche().sorte().vehicule()) {
				return null;
			}
			double[] hb = en.info().headBounds();
			return hb == null ? null : new Object[] {hb, en.info().has("jaw")};
		});
		if (head == null) {
			log.accept(t + "pas de tête à cadrer (véhicule ou modèle sans os head)");
			return;
		}
		double[] hb = (double[]) head[0];
		double[] body = mainBox(server);
		double hx = (hb[0] + hb[3]) / 2, hy = (hb[1] + hb[4]) / 2, hz = (hb[2] + hb[5]) / 2;
		double size = Math.max(0.3, Math.max(hb[5] - hb[2], hb[4] - hb[1]));
		double eyeY = Math.max(1.62, hy);
		double dist = Math.max(1.6 * size + 0.3, (eyeY - hy) / Math.tan(Math.toRadians(30)));
		dist = Math.max(dist, Math.max(body[3] + 0.5, hb[3] + 0.6) - hx);
		double[] eye = {hx + dist, eyeY, hz}, aim = {hx, hy, hz};
		double[] oeil = lookFrom(context, server, eye, aim);
		context.waitTicks(6);
		shot.accept("montures_" + id + "_8_tete");
		oeilPose(context, check, t, "tête", oeil);
		if (!Boolean.TRUE.equals(head[1])) {
			return;
		}
		int wait = context.computeOnClient((MinecraftClient c) -> c.world != null && c.world.getEntityById(eid) instanceof MontureEntity m
				? MontureVieClient.baillerPourCapture(m) : -1);
		if (wait < 0) {
			log.accept(t + "pas de bâillement à capturer (vue 9_gueule)");
			return;
		}
		oeil = lookFrom(context, server, eye, aim);
		context.waitTicks(wait);
		shot.accept("montures_" + id + "_9_gueule");
		oeilPose(context, check, t, "gueule", oeil);
	}

	private static void mount(ClientGameTestContext context, TestServerContext server, String id, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, boolean full) {
		String t = "montures " + id + ": ";
		dismiss(context, server);
		server.runCommand("gamemode creative @a");
		Object[] r = summonAt(context, server, id, X + 0.5, Z + 0.5, 0f);
		int eid = (Integer) r[0];
		check.accept(eid >= 0, t + "invoquée (" + r[1] + ")");
		if (eid < 0) {
			return;
		}
		context.waitTicks(10);
		Object[] s = state(server);
		Object[] info = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			return new Object[] {m != null && !m.shouldSave(), m != null && player(srv).getUuid().equals(m.owner()), m == null ? 0 : m.places(),
					m == null ? 0.0 : (double) m.fiche().hauteur(), m == null ? 0.0 : m.getBoundingBox().getLengthZ()};
		});
		int places = (Integer) info[2];
		double height = (Double) info[3], length = Math.max(2.0, (Double) info[4]);
		check.accept(Boolean.TRUE.equals(s[0]) && id.equals(s[8]), t + "c'est la monture active du joueur");
		check.accept(Math.abs(d(s[2]) - Y) < 0.01, t + "posée au sol (y " + f(d(s[2])) + ")");
		check.accept(Boolean.TRUE.equals(info[0]) && Boolean.TRUE.equals(info[1]), t + "elle appartient au joueur et n'est jamais sauvegardée");

		// les captures : de profil, de trois-quarts, de nuit ; R22 : le joueur en spectateur, l'œil reste là où on le pose
		if (full) {
			vueFixe(context, server, true);
			context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
			double side = Math.max(4.5, length * 1.1 + 1.5);
			double[] oeil = lookFrom(context, server, new double[] {side, Math.max(1.6, height * 0.6), 0}, new double[] {0, height * 0.45, 0});
			context.waitTicks(25);
			int[] seen = clientMounts(context);
			check.accept(seen[0] == 1 && seen[1] == 1, t + "le client l'a et la dessine (" + seen[0] + ", " + seen[1] + " dessinée)");
			shot.accept("montures_" + id + "_1_profil");
			oeilPose(context, check, t, "profil", oeil);
			oeil = lookFrom(context, server, new double[] {side * 0.75, height * 0.9 + 1.0, side * 0.75}, new double[] {0, height * 0.4, 0});
			context.waitTicks(6);
			shot.accept("montures_" + id + "_2_trois_quarts");
			oeilPose(context, check, t, "trois-quarts", oeil);
			// 1.53.0 (R) : un gros plan de trois-quarts, à la moitié de la distance ; R22 : un animal, l'avant de son modèle (du
			// milieu au museau, la tête comprise) entier dans l'image : il visait les 4/10 de la hauteur de sa fiche, et la tête
			// du chameau, du cheval, du coureur et du raptor sortait du cadre, l'œil eût-il tenu (rien pour un véhicule)
			double[] gpEye = {side * 0.375, height * 0.65 + 0.5, side * 0.375}, gpAim = {0, height * 0.4, 0};
			double[][] bt = boites(server, id);
			if (bt != null) {
				double[] b = bt[0], hb = bt[1] != null ? bt[1] : bt[0];
				double cz = (b[2] + b[5]) / 2;
				double[] avant = {Math.min(b[0], hb[0]), 0, Math.min(cz, hb[2]), Math.max(b[3], hb[3]), Math.max(b[4], hb[4]), Math.max(b[5], hb[5])};
				double[][] c = cadre(gpEye, new double[] {(avant[0] + avant[3]) / 2, (avant[1] + avant[4]) / 2, (avant[2] + avant[5]) / 2}, avant);
				gpEye = c[0];
				gpAim = c[1];
			}
			oeil = lookFrom(context, server, gpEye, gpAim);
			context.waitTicks(6);
			shot.accept("montures_" + id + "_6_gros_plan");
			oeilPose(context, check, t, "gros plan", oeil);
			server.runCommand("time set 18000");
			context.waitTicks(6);
			shot.accept("montures_" + id + "_5_nuit");
			oeilPose(context, check, t, "nuit", oeil);
			server.runCommand("time set 6000");
			// 1.54.5 (R11) : la tête de profil en gros plan (8), puis la gueule ouverte au plein d'un bâillement (9) ; les vues
			// 1 à 7 restent ce qu'elles étaient (les planches les numérotent)
			headShots(context, server, id, eid, t, check, log, shot);
			context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
			vueFixe(context, server, false);
		}

		// monter par le vrai clic droit : la place du conducteur
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		clickMount(context, server);
		s = state(server);
		check.accept(d(s[7]) == 0, t + "un clic droit assoit son propriétaire à la place du conducteur (place " + s[7] + ")");
		if (d(s[7]) != 0) {
			server.computeOnServer(srv -> MontureManager.board(active(srv), player(srv)));
			context.waitTicks(5);
		}
		// la caméra de pilotage derrière et au-dessus
		context.waitTicks(50);
		VehicleCamera.Snapshot cam = context.computeOnClient((MinecraftClient c) -> VehicleCamera.snapshot());
		double[] v = view(context, eid);
		check.accept(cam.phase() == VehicleCamera.Phase.ACTIVE && cam.vehicleId() == eid, t + "la caméra de pilotage est active (" + cam.phase() + ")");
		if (v != null) {
			double dx = v[0] - v[3], dy = v[1] - v[4], dz = v[2] - v[5];
			double horizontal = Math.hypot(dx, dz);
			double fx = -Math.sin(Math.toRadians(v[6])), fz = Math.cos(Math.toRadians(v[6]));
			double behind = -(dx * fx + dz * fz) / Math.max(1e-6, horizontal);
			log.accept(t + "caméra à " + f(Math.sqrt(dx * dx + dy * dy + dz * dz)) + " blocs (horizontale " + f(horizontal) + ", hauteur " + f(dy) + ")");
			check.accept(behind > 0.9 && dy > 0.3, t + "la caméra est derrière et au-dessus (cos " + f(behind) + ", hauteur " + f(dy) + ")");
			check.accept((int) v[7] == Perspective.THIRD_PERSON_BACK.ordinal(), t + "en troisième personne pendant la conduite");
		}
		if (full) {
			shot.accept("montures_" + id + "_4_pilotage");
		}

		// avancer avec les vraies touches (trois pressions : l'allure rapide ; la touche tenue : les deux modes de conduite)
		Object[] s0 = state(server);
		long sounds0 = context.computeOnClient((MinecraftClient c) -> MontureClientFx.soundsPlayed);
		MontureFiche fi = server.computeOnServer(srv -> MontureFiches.fiche(id));
		int ride = fi != null && fi.propulsion() == MontureFiche.Propulsion.VAPEUR ? 110 : 60;
		tap(context, o -> o.forwardKey, 3, 3);
		context.getInput().holdKey(o -> o.forwardKey);
		context.waitTicks(ride);
		if (full) {
			shot.accept("montures_" + id + "_3_mouvement");
		}
		context.getInput().releaseKey(o -> o.forwardKey);
		Object[] s1 = state(server);
		double yaw0 = d(s0[4]);
		double fx = -Math.sin(Math.toRadians(yaw0)), fz = Math.cos(Math.toRadians(yaw0));
		double along = (d(s1[1]) - d(s0[1])) * fx + (d(s1[3]) - d(s0[3])) * fz;
		double across = Math.abs((d(s1[1]) - d(s0[1])) * fz - (d(s1[3]) - d(s0[3])) * fx);
		check.accept(along > 3 && across < 2, t + "elle avance aux touches (" + f(along) + " blocs devant, " + f(across) + " de côté, " + f(d(s1[5]) * 20)
				+ " b/s)");
		check.accept(Math.abs(d(s1[2]) - Y) < 0.01, t + "elle reste sur le sol plat (y " + f(d(s1[2])) + ")");
		Object[] cr = context.computeOnClient((MinecraftClient c) -> c.player != null && c.player.getVehicle() instanceof MontureEntity m
				? new Object[] {m.getX(), m.getZ(), m.isDriver(c.player)} : new Object[] {0.0, 0.0, false});
		double lag = Math.hypot(d(cr[0]) - d(s1[1]), d(cr[1]) - d(s1[3]));
		// 1.50.0 (intégration) : le serveur et le client sont lus à quelques ticks d'écart (4 mesurés sur les 23 fiches, en solo
		// comme sur le serveur dédié) ; l'écart toléré suit donc la vitesse : 2 blocs, ou 5 ticks de route pour les plus rapides
		double lagMax = Math.max(2.0, Math.abs(d(s1[5])) * 5);
		check.accept(lag < lagMax && Boolean.TRUE.equals(cr[2]), t + "le client la suit et voit le joueur conduire (" + f(lag) + " blocs d'écart, "
				+ f(lagMax) + " tolérés)");
		if (fi != null && fi.sorte() != MontureFiche.Sorte.AUTONOME) {
			long sounds1 = context.computeOnClient((MinecraftClient c) -> MontureClientFx.soundsPlayed);
			check.accept(sounds1 > sounds0, t + "les pas de la fiche se font entendre (" + (sounds1 - sounds0) + " sons)");
		}
		VehicleSounds.Snapshot snd = context.computeOnClient((MinecraftClient c) -> VehicleSounds.snapshot(eid));
		log.accept(t + "sons de véhicule : " + snd.controllers() + " contrôleur(s), " + snd.liveLoops() + " boucle(s), " + snd.oneShots() + " sons ponctuels");

		if (full) {
			// tourner à gauche
			// 1.50.0 (intégration) : le virage est cumulé par tranches de 5 ticks ; les plus vives (la moto) dépassent le
			// demi-tour en 30 ticks, et un seul écart ramené à ±180° se lisait alors à l'envers
			double turned = 0;
			double yawPrev = d(state(server)[4]);
			context.getInput().holdKey(o -> o.leftKey);
			context.getInput().holdKey(o -> o.forwardKey);
			for (int i = 0; i < 6; i++) {
				context.waitTicks(5);
				double yawNow = d(state(server)[4]);
				turned += ShipPose.wrapDegrees(yawNow - yawPrev);
				yawPrev = yawNow;
			}
			context.getInput().releaseKey(o -> o.leftKey);
			context.getInput().releaseKey(o -> o.forwardKey);
			check.accept(turned < -10, t + "la touche gauche la fait tourner à gauche (" + f(turned) + " degrés)");
			// 1.54.19 (R25) : le cavalier suit sa monture en virage (vues 12 et 13)
			cavalier(context, id, check, log, shot);
			// s'arrêter puis reculer
			tap(context, o -> o.backKey, 4, 8);
			for (int i = 0; i < 80 && Math.abs(d(state(server)[5])) > 0.01; i += 5) {
				context.waitTicks(5);
			}
			// 1.54.19 (R25) : à l'arrêt sur le plat, le dessin du cavalier ne change pas
			cavalierArrete(context, id, check, log);
			context.getInput().holdKey(o -> o.backKey);
			context.waitTicks(40);
			double back = d(state(server)[5]);
			context.getInput().releaseKey(o -> o.backKey);
			double recul = fi == null ? 0 : fi.vitesse().recul();
			check.accept(recul <= 0 || back < -0.005, t + "la touche arrière la fait reculer (" + f(back * 20) + " b/s)");
			tap(context, o -> o.forwardKey, 1, 30);
			// le joueur et la monture hors des blocs
			boolean free = server.computeOnServer(srv -> {
				MontureEntity m = active(srv);
				return m != null && srv.getOverworld().isSpaceEmpty(null, m.getBoundingBox().contract(0.1, 0.0, 0.1).offset(0, 0.05, 0));
			});
			check.accept(free, t + "elle n'est dans aucun bloc");

			// un passager à sa place (un villageois, comme les caravanes), ou aucune place s'il n'y en a qu'une
			Object[] pass = server.computeOnServer(srv -> {
				MontureEntity m = active(srv);
				ServerWorld w = srv.getOverworld();
				VillagerEntity vi = EntityType.VILLAGER.create(w, SpawnReason.COMMAND);
				if (m == null || vi == null) {
					return new Object[] {false, -1, 99.0};
				}
				vi.setAiDisabled(true);
				vi.addCommandTag("monture_test");
				vi.refreshPositionAndAngles(m.getX() + 3, m.getY(), m.getZ(), 0, 0);
				w.spawnEntity(vi);
				boolean rode = vi.startRiding(m);
				int seat = m.seatOf(vi);
				double off = 99;
				if (seat >= 0) {
					m.updatePassengerPosition(vi);
					double[] want = m.seatLocal(seat);
					double[] l = m.pose().toLocal(vi.getX(), vi.getY(), vi.getZ());
					off = Math.hypot(l[0] - want[0], l[2] - want[2]);
				}
				return new Object[] {rode, seat, off};
			});
			if (places >= 2) {
				check.accept(Boolean.TRUE.equals(pass[0]) && (Integer) pass[1] >= 1, t + "un passager prend une place passager (place " + pass[1] + ")");
				check.accept(d(pass[2]) < 0.3, t + "le passager est assis à son repère (écart " + f(d(pass[2])) + ")");
			} else {
				check.accept(!Boolean.TRUE.equals(pass[0]), t + "une seule place : pas de passager");
			}
		}

		// descendre avec Maj : debout, libre, à côté
		context.getInput().holdKey(o -> o.sneakKey);
		context.waitTicks(6);
		context.getInput().releaseKey(o -> o.sneakKey);
		context.waitTicks(8);
		Object[] down = standingFree(server);
		check.accept(Boolean.TRUE.equals(down[0]), t + "Maj fait descendre le conducteur, debout et libre à côté (" + down[1] + ")");
		context.waitTicks(25);
		VehicleCamera.Snapshot after = context.computeOnClient((MinecraftClient c) -> VehicleCamera.snapshot());
		check.accept(after.phase() != VehicleCamera.Phase.ACTIVE, t + "la caméra normale revient en descendant (" + after.phase() + ")");
		if (full && places >= 2) {
			Object[] st = state(server);
			check.accept(d(st[6]) >= 1, t + "le passager reste à bord (" + st[6] + ")");
		}

		// renvoyée : elle, ses animaux et ses passagers descendus
		Object[] rr = command(server, "execute as @p run monture renvoyer");
		context.waitTicks(12);
		Object[] gone = state(server);
		int[] cm = clientMounts(context);
		check.accept(!Boolean.TRUE.equals(gone[0]) && cm[0] == 0, t + "/monture renvoyer la fait disparaître (serveur " + gone[0] + ", client " + cm[0] + ", "
				+ rr[1] + ")");
		boolean villagerOk = server.computeOnServer(srv -> {
			boolean ok = true;
			for (VillagerEntity vi : srv.getOverworld().getEntitiesByClass(VillagerEntity.class, area(), e -> e.getCommandTags().contains("monture_test"))) {
				ok &= !vi.hasVehicle() && vi.isAlive();
				vi.discard();
			}
			return ok;
		});
		check.accept(villagerOk, t + "les passagers descendent quand elle part");

		// le mur : poussée droit dessus, elle s'arrête sans le traverser ni le casser
		// 1.50.0 (intégration) : un chariot à voile vent debout n'avance qu'au moteur d'appoint (2 b/s) et n'atteignait pas le
		// mur en 7 s (12,4 blocs sur 14,6 dans la passe du serveur dédié, selon l'heure du vent) : 16 s pour les voiles
		MontureFiche wf = server.computeOnServer(srv -> MontureFiches.fiche(id));
		int wallTicks = wf != null && wf.propulsion() == MontureFiche.Propulsion.VENT ? 320 : 140;
		r = summonAt(context, server, id, WALL_X + 0.5, Z + 0.5, 0f);
		if ((Integer) r[0] >= 0) {
			server.computeOnServer(srv -> {
				MontureEntity m = active(srv);
				if (m != null) {
					m.testDrive(1.0, 0, wallTicks);
				}
				return null;
			});
			context.waitTicks(wallTicks + 10);
			Object[] wall = server.computeOnServer(srv -> {
				MontureEntity m = active(srv);
				ServerWorld w = srv.getOverworld();
				int blocks = 0;
				for (int x = WALL_X - 10; x <= WALL_X + 10; x++) {
					for (int y = Y; y <= Y + 4; y++) {
						blocks += w.getBlockState(new BlockPos(x, y, WALL_Z)).isOf(Blocks.COBBLESTONE) ? 1 : 0;
					}
				}
				return new Object[] {m == null ? 99.0 : m.getBoundingBox().maxZ, blocks, m == null ? 0 : m.blockedTicks(), m == null ? 0.0 : m.travelledTotal()};
			});
			check.accept(d(wall[0]) <= WALL_Z + 0.06 && d(wall[3]) > 2, t + "poussée sur un mur, elle s'arrête devant (avant à z " + f(d(wall[0])) + ", mur à "
					+ WALL_Z + ", " + f(d(wall[3])) + " blocs parcourus)");
			check.accept(Integer.valueOf(21 * 5).equals(wall[1]), t + "aucun bloc du mur cassé (" + wall[1] + "/105)");
			check.accept((Integer) wall[2] > 0, t + "le mur l'a bien bloquée (" + wall[2] + " ticks)");
			dismiss(context, server);
		}

		// 1.53.0 (R) : en marche sur le petit relief, de côté : les pieds ou les roues posés sur la dalle, la marche, l'escalier
		if (full) {
			reliefShot(context, server, id, check, log, shot, height, length);
			// 1.54.5 (R12) : à l'arrêt, une patte au ras d'une marche (vue 10 ; les vues 1 à 9 ne changent pas)
			marcheShot(context, server, id, check, log, shot, height);
			// 1.54.10 (R15) : en pleine montée d'un escalier, au pas (vue 11, les animaux)
			escalierShot(context, server, id, check, log, shot, height, length);
		}
	}

	/** 1.54.19 (R25) : les montures du test du cavalier : la moto (elle penche dans les virages) et un animal (son corps roule). */
	private static final List<String> CAVALIERS = List.of("moto_vapeur", "cheval_mecanique");

	/**
	 * 1.54.19 (R25) : la correction du dessin du joueur monté, lue sur son état de dessin ({@link MontureCavalier#lire}) :
	 * {a-t-il une correction (1 ou 0), son angle (degrés), le déplacement de son point d'attache (blocs), le penché dessiné de
	 * la moto (degrés), la vitesse de la monture vue du client (blocs par tick) ; 1.54.20 : le cap et l'inclinaison de la tête
	 * dessinée par rapport au corps (degrés), le cap où le joueur regarde vraiment par rapport à la monture (degrés)}.
	 */
	private static double[] lireCavalier(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> {
			if (c.player == null || !(c.player.getVehicle() instanceof MontureEntity m)) {
				return new double[] {-1, 0, 0, 0, 0, 0, 0, 0};
			}
			EntityRenderState rs = c.getEntityRenderDispatcher().getAndUpdateRenderState(c.player, 1f);
			LivingEntityRenderState l = rs instanceof LivingEntityRenderState ls ? ls : null;
			double[] r = l != null ? MontureCavalier.lire(l) : null;
			return new double[] {r == null ? 0 : 1, r == null ? 0 : r[0], r == null ? 0 : r[1], MontureRenderer.lean(m), m.forwardSpeed(),
					l == null ? 999 : l.relativeHeadYaw, l == null ? 999 : l.pitch, ShipPose.wrapDegrees(c.player.getHeadYaw() - m.getYaw())};
		});
	}

	/** 1.54.19 (R25) : la caméra de pilotage tournée à la souris jusqu'à ce cap autour de la monture (0 : derrière, 180 : devant). */
	private static double orbite(ClientGameTestContext context, double target) {
		double reached = context.computeOnClient((MinecraftClient c) -> {
			for (int i = 0; i < 400; i++) {
				double err = ShipPose.wrapDegrees(target - VehicleCamera.snapshot().orbitYaw());
				if (Math.abs(err) < 2) {
					break;
				}
				double px = Math.max(-60, Math.min(60, err / 0.15));
				if (Math.abs(px) < 8) {
					px = Math.signum(err) * 8;
				}
				VehicleCamera.look(c.player, px, 0);
			}
			return VehicleCamera.snapshot().orbitYaw();
		});
		context.waitTicks(3);
		return reached;
	}

	/**
	 * 1.54.19 (R25) : le cavalier suit sa monture. En virage à gauche, le joueur conduit : son dessin penche avec la selle (la
	 * moto, de son penché ; l'animal, du roulis de son corps), vu par la caméra de pilotage de derrière (vue 12), puis de face,
	 * la caméra tournée à la souris (vue 13), puis ramenée derrière. La caméra ne fait que ce qu'elle faisait : seul le modèle
	 * du joueur penche.
	 */
	private static void cavalier(ClientGameTestContext context, String id, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot) {
		if (!CAVALIERS.contains(id)) {
			return;
		}
		String t = "montures " + id + ": R25 : ";
		context.getInput().holdKey(o -> o.leftKey);
		context.getInput().holdKey(o -> o.forwardKey);
		context.waitTicks(25);
		// 1.54.20 : le joueur regarde à droite et vers le bas (sa vraie direction) : sa tête dessinée reste droit devant
		float[] regard = context.computeOnClient((MinecraftClient mc) -> {
			float[] avant = {mc.player.getYaw(), mc.player.getPitch()};
			mc.player.setYaw(mc.player.getVehicle().getYaw() + 60f);
			mc.player.setHeadYaw(mc.player.getYaw());
			mc.player.setPitch(25f);
			return avant;
		});
		context.waitTicks(2);
		double[] c = lireCavalier(context);
		context.runOnClient((MinecraftClient mc) -> {
			mc.player.setYaw(regard[0]);
			mc.player.setHeadYaw(regard[0]);
			mc.player.setPitch(regard[1]);
		});
		log.accept(t + "tête dessinée : cap " + f(c[5]) + " degrés, inclinaison " + f(c[6]) + " degrés ; le joueur regarde à " + f(c[7])
				+ " degrés de la monture");
		check.accept(Math.abs(c[5]) < 0.01 && Math.abs(c[6]) < 0.01 && Math.abs(c[7]) > 20, t + "la tête du joueur regarde droit devant même quand il regarde à "
				+ f(c[7]) + " degrés (tête dessinée : " + f(c[5]) + " / " + f(c[6]) + " degrés)");
		log.accept(t + "en virage : correction " + (c[0] > 0 ? "oui" : "non") + ", " + f(c[1]) + " degrés, point d'attache déplacé de " + f(c[2])
				+ " bloc ; penché dessiné " + f(c[3]) + " degrés, vitesse " + f(c[4] * 20) + " b/s");
		if (id.equals("moto_vapeur")) {
			check.accept(c[0] > 0 && Math.abs(c[3]) > 3 && c[1] > 3 && Math.abs(c[1] - Math.abs(c[3])) < 5, t + "en virage, le joueur penche avec la moto ("
					+ f(c[1]) + " degrés pour un penché de " + f(c[3]) + ")");
		} else {
			check.accept(c[0] > 0 && c[1] > 0.3 && c[1] < 30 && c[2] < 0.5, t + "en virage, le joueur suit la selle (" + f(c[1]) + " degrés, " + f(c[2])
					+ " bloc)");
		}
		context.runOnClient((MinecraftClient mc) -> mc.options.hudHidden = true);
		shot.accept("montures_" + id + "_12_cavalier_virage_dos");
		double face = orbite(context, 180);
		shot.accept("montures_" + id + "_13_cavalier_virage_face");
		double back = orbite(context, 0);
		log.accept(t + "caméra de pilotage tournée à " + f(face) + " degrés pour la vue de face, ramenée à " + f(back));
		context.runOnClient((MinecraftClient mc) -> mc.options.hudHidden = false);
		context.getInput().releaseKey(o -> o.leftKey);
		context.getInput().releaseKey(o -> o.forwardKey);
	}

	/** 1.54.19 (R25) : la monture arrêtée sur le plat, le penché retombé : aucune correction du dessin du cavalier. */
	private static void cavalierArrete(ClientGameTestContext context, String id, BiConsumer<Boolean, String> check, Consumer<String> log) {
		if (!CAVALIERS.contains(id)) {
			return;
		}
		double[] c = lireCavalier(context);
		int waited = 0;
		for (; waited < 80 && (c[0] != 0 || c[4] != 0); waited += 5) {
			context.waitTicks(5);
			c = lireCavalier(context);
		}
		log.accept("montures " + id + ": R25 : à l'arrêt après " + waited + " ticks : correction " + (c[0] > 0 ? "oui" : c[0] < 0 ? "pas monté" : "non") + ", "
				+ f(c[1]) + " degrés, " + f(c[2]) + " bloc ; penché " + f(c[3]) + ", vitesse " + f(c[4] * 20) + " b/s");
		check.accept(c[0] == 0 && c[4] == 0, "montures " + id + ": R25 : à l'arrêt sur le plat, le dessin du cavalier ne change pas (aucune correction)");
	}

	/** 1.53.0 (R) : bâtit (ou efface) le petit relief des captures. */
	private static void relief(TestServerContext server, boolean build) {
		int x0 = RELIEF_X - 3, x1 = RELIEF_X + 3, z0 = RELIEF_Z;
		fill(server, x0, Y, z0 - 1, x1, Y + 3, z0 + 16, "air");
		// 1.54.5 (R12) : la marche de la vue 10
		fill(server, MARCHE_X - 1, Y, MARCHE_Z - 7, MARCHE_X + 1, Y, MARCHE_Z - 1, build ? "oak_planks" : "air");
		// 1.54.10 (R15) : l'escalier de la vue 11
		fill(server, ESCALIER_X - 2, Y, ESCALIER_Z, ESCALIER_X + 2, Y + 2, ESCALIER_Z + 5, "air");
		if (!build) {
			return;
		}
		fill(server, x0, Y, z0, x1, Y, z0 + 1, "oak_slab[type=bottom]");
		fill(server, x0, Y, z0 + 4, x1, Y, z0 + 7, "oak_planks");
		stairs(server, x0, x1, z0 + 10, "oak_planks");
		stairs(server, ESCALIER_X - 1, ESCALIER_X + 1, ESCALIER_Z, "stone_bricks");
	}

	/**
	 * Trois marches d'escalier en chêne ({@code oak_stairs}) montant vers +Z (de z à z + 2, de x0 à x1) jusqu'à un palier de
	 * trois blocs (z + 3 à z + 5, le dessus en planches à Y + 3) ; dessous, le socle ({@code socle} : des planches pour le
	 * relief, comme avant ; 1.54.11 (R17) : des briques de pierre pour la vue 11).
	 */
	private static void stairs(TestServerContext server, int x0, int x1, int z, String socle) {
		for (int k = 0; k < 3; k++) {
			if (k > 0) {
				fill(server, x0, Y, z + k, x1, Y + k - 1, z + k, socle);
			}
			fill(server, x0, Y + k, z + k, x1, Y + k, z + k, "oak_stairs[facing=south]");
		}
		fill(server, x0, Y, z + 3, x1, Y + 1, z + 5, socle);
		fill(server, x0, Y + 2, z + 3, x1, Y + 2, z + 5, "oak_planks");
	}

	private static void fill(TestServerContext server, int x0, int y0, int z0, int x1, int y1, int z1, String block) {
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:%s", x0, y0, z0, x1, y1, z1, block));
	}

	/**
	 * 1.53.0 (R) : la monture invoquée juste avant le relief (1.53.1 : l'avant de sa propre boîte, sans ses animaux, à un
	 * demi-bloc de la dalle), lancée
	 * au pas (4,4 b/s visés, moins si elle ne va pas si vite), saisie de côté au bout d'une seconde ; au plus deux secondes de
	 * plus par monture avec le gros plan.
	 */
	private static void reliefShot(ClientGameTestContext context, TestServerContext server, String id, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot, double height, double length) {
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		Object[] r = server.computeOnServer(srv -> {
			MontureManager.Result res = MontureManager.summonAt(player(srv), id, srv.getOverworld(), RELIEF_X + 0.5, Y, RELIEF_Z - 8.0, 0f);
			MontureEntity m = res.mount();
			if (m == null) {
				return new Object[] {false, res.message(), 0.0};
			}
			MontureMotion.Params ps = m.shape();
			// 1.53.1 : l'avant de sa propre boîte (un véhicule : ses roues avant, pas ses animaux, qui montent alors sur le
			// plateau et l'escalier) à un demi-bloc de la dalle : ses roues prennent la dalle au moment de la capture
			double front = ps != null && !ps.boxes.isEmpty() ? Math.max(0.5, ps.boxes.get(0)[5]) : 1;
			m.refreshPositionAndAngles(RELIEF_X + 0.5, Y, RELIEF_Z - front - 0.5, 0f, 0f);
			m.testDrive(0.22, 0, 40); // 4,4 b/s visés : l'avant sur la dalle et la marche au moment de la capture
			return new Object[] {true, "", m.getZ()};
		});
		if (Boolean.TRUE.equals(r[0])) {
			// R22 : en spectateur, l'œil reste là où on le pose (invoquée en créatif)
			vueFixe(context, server, true);
			context.waitTicks(16);
			double side = Math.max(4.5, length * 0.9 + 1.5);
			double[] oeil = lookFrom(context, server, new double[] {side, Math.max(1.4, height * 0.5), 0.5}, new double[] {0, height * 0.3, 0.5});
			context.waitTicks(4);
			shot.accept("montures_" + id + "_7_relief");
			oeilPose(context, check, "montures " + id + ": ", "relief", oeil);
			Object[] s = state(server);
			log.accept("montures " + id + ": sur le relief, " + f(d(s[3]) - d(r[2])) + " blocs parcourus, y " + f(d(s[2]) - Y) + " au-dessus de l'aire");
		} else {
			log.accept("montures " + id + ": relief : pas invoquée (" + r[1] + ")");
		}
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		vueFixe(context, server, false);
		dismiss(context, server);
	}

	/**
	 * 1.54.5 (R12) : la vue {@code _10_marche} (les animaux) : à l'arrêt sur le palier de la marche, regardant le vide, la pince
	 * de son pied de devant le plus avancé au-dessus de l'arête (le milieu de sa pince sur le bord) : le pied reste posé sur le
	 * bord, sans flotter ni entrer dans le bloc. Le pied au repos et sa pince viennent du moteur des pattes du client
	 * ({@link fr.medievalships.client.model.MontureAllure.Moteur#footRest}, {@code footSize}) ; de côté, à hauteur des pieds.
	 */
	private static void marcheShot(ClientGameTestContext context, TestServerContext server, String id, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot, double height) {
		String t = "montures " + id + ": ";
		boolean vehicle = server.computeOnServer(srv -> {
			MontureFiches.Entry en = MontureFiches.get(id);
			return en == null || en.fiche().sorte().vehicule();
		});
		if (vehicle) {
			log.accept(t + "pas de vue 10_marche (véhicule)");
			return;
		}
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		Object[] r = server.computeOnServer(srv -> {
			MontureManager.Result res = MontureManager.summonAt(player(srv), id, srv.getOverworld(), MARCHE_X + 0.5, Y + 1, MARCHE_Z - 3.5, 0f);
			return new Object[] {res.mount() == null ? -1 : res.mount().getId(), res.message()};
		});
		int eid = (Integer) r[0];
		if (eid < 0) {
			log.accept(t + "marche : pas invoquée (" + r[1] + ")");
		} else {
			// R22 : en spectateur, l'œil reste là où on le pose (invoquée en créatif)
			vueFixe(context, server, true);
			double side = Math.max(3.0, height * 1.2 + 1.5);
			lookFrom(context, server, new double[] {side, Math.max(0.9, height * 0.35), 0}, new double[] {0, height * 0.2, 0});
			// le pied de devant le plus avancé (repère de la monture, blocs) et sa pince, lus du moteur que le rendu a pris (dès
			// qu'il l'a dessinée : au plus deux secondes)
			double[] foot = null;
			for (int k = 0; k < 8 && foot == null; k++) {
				context.waitTicks(5);
				foot = context.computeOnClient((MinecraftClient c) -> {
					if (c.world == null || !(c.world.getEntityById(eid) instanceof MontureEntity m) || m.gaitEngine == null) {
						return null;
					}
					double[] rest = new double[2], size = new double[2], best = null;
					for (int i = 0; i < 4; i++) {
						if (m.gaitEngine.footRest(i, rest) && m.gaitEngine.footSize(i, size) && (best == null || rest[1] > best[1])) {
							best = new double[] {rest[0], rest[1], size[0]};
						}
					}
					return best;
				});
			}
			if (foot == null) {
				log.accept(t + "marche : pas de pattes lues du rendu");
			} else {
				// le milieu de la pince sur l'arête (z = MARCHE_Z) : la pince dépasse au-dessus du vide
				double z = MARCHE_Z - foot[1] - foot[2] * 0.5;
				server.computeOnServer(srv -> {
					MontureEntity m = active(srv);
					if (m != null) {
						m.refreshPositionAndAngles(MARCHE_X + 0.5, Y + 1, z, 0f, 0f);
					}
					return null;
				});
				context.waitTicks(50);
				// R22 : de côté et à hauteur des pieds, comme avant, mais le regard levé pour avoir l'animal entier, sa tête
				// comprise (il visait le pied : la tête du chameau, du cheval et du raptor sortait du cadre, l'œil eût-il tenu) ;
				// l'œil recule s'il le faut
				double[] mEye = {side, Math.max(0.9, height * 0.35), foot[1]}, mAim = {0, 0.1, foot[1]};
				double[][] bt = boites(server, id);
				if (bt != null) {
					double[][] c = cadre(mEye, mAim, bt[0]);
					mEye = c[0];
					mAim = c[1];
				}
				double[] oeil = lookFrom(context, server, mEye, mAim);
				context.waitTicks(6);
				shot.accept("montures_" + id + "_10_marche");
				oeilPose(context, check, t, "marche", oeil);
				Object[] s = state(server);
				log.accept(t + "marche : pied de devant à z " + f(foot[1]) + " (pince " + f(foot[2]) + "), y " + f(d(s[2]) - Y)
						+ " au-dessus de l'aire (1 : sur le palier)");
			}
		}
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		vueFixe(context, server, false);
		dismiss(context, server);
	}

	/**
	 * 1.54.10 (R15) : la vue {@code _11_escalier} (les animaux) : l'avant de sa boîte à un demi-bloc de la première marche de
	 * l'escalier, lancée au pas (six dixièmes du pas de sa fiche : le pas franc, pas le trot) et saisie de côté sans l'arrêter,
	 * en pleine montée, quand son milieu passe le milieu des trois marches. L'œil est posé avant le départ, au-dessus du
	 * milieu de l'escalier ; une seule image, au plus six secondes de montée (deux à quatre en pratique). 1.54.11 (R17) : l'œil
	 * vise le milieu de son corps en pleine montée (ses pieds vers 1,75 bloc au milieu de l'escalier, le corps au-dessus), de
	 * côté, plongeant de 15°, assez loin pour l'avoir entier avec deux marches sous lui : sa hauteur et 1,5 bloc dans 70 % de
	 * la hauteur de l'image (70° de champ), sa longueur et 2 blocs dans 80 % de sa largeur (16/9), 5 blocs au moins. Avant,
	 * l'œil à 2 blocs du flanc de l'escalier, plus bas que le palier, ne voyait que l'escalier et les pattes de l'animal.
	 * R20 : l'œil ne restait pas là où on le posait. Le vol du joueur créatif (fly, avant R22) était allumé quand il était au
	 * sol, et le client l'éteint dès l'image suivante (un joueur qui vole et touche le sol se pose) : pendant la montée, l'œil retombait à
	 * hauteur d'homme (1,62 bloc au-dessus de l'aire, à 3,5 blocs du flanc) et ne voyait que le socle, les marches et les
	 * pattes, le corps coupé par le haut de l'image. Le joueur passe donc en spectateur pour cette vue ({@link #vueFixe}) : il ne
	 * tombe pas et ne touche rien. L'arrêt sur image suit l'animal tel que le client le dessine (il a quelques ticks de retard sur le serveur),
	 * et l'œil est reposé sur lui juste avant la capture, deux ticks en avant. Il vise 0,6 de sa hauteur et se tient à
	 * 5,5 blocs au moins : les modèles dépassent la hauteur de leur fiche (le cheval : 3,3 blocs pour 2,3).
	 */
	private static void escalierShot(ClientGameTestContext context, TestServerContext server, String id, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot, double height, double length) {
		String t = "montures " + id + ": ";
		double pas = server.computeOnServer(srv -> {
			MontureFiches.Entry en = MontureFiches.get(id);
			return en == null || en.fiche().sorte().vehicule() ? Double.NaN : en.fiche().vitesse().pas();
		});
		if (Double.isNaN(pas)) {
			log.accept(t + "pas de vue 11_escalier (véhicule)");
			return;
		}
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		Object[] r = server.computeOnServer(srv -> {
			MontureManager.Result res = MontureManager.summonAt(player(srv), id, srv.getOverworld(), ESCALIER_X + 0.5, Y, ESCALIER_Z - 6.0, 0f);
			MontureEntity m = res.mount();
			if (m == null) {
				return new Object[] {false, res.message(), 0.0};
			}
			MontureMotion.Params ps = m.shape();
			double front = ps != null && !ps.boxes.isEmpty() ? Math.max(0.5, ps.boxes.get(0)[5]) : 1;
			m.refreshPositionAndAngles(ESCALIER_X + 0.5, Y, ESCALIER_Z - front - 0.5, 0f, 0f);
			return new Object[] {true, "", m.getZ(), m.getId()};
		});
		if (Boolean.TRUE.equals(r[0])) {
			int eid = (Integer) r[3];
			double mid = ESCALIER_Z + 1.5, cy = Y + 1.75 + height * 0.6;
			double dist = Math.max(5.5, Math.max((height + 1.5) * 1.02, (length + 2.0) * 0.51));
			// R20 : en spectateur, l'œil reste là où on le pose (en créatif, il retombait au sol pendant la montée)
			vueFixe(context, server, true);
			double[] eye = {ESCALIER_X + 0.5 + dist, cy + dist * 0.27, mid};
			JungleGameTest.look(server, eye[0], eye[1], eye[2], ESCALIER_X + 0.5, cy, mid);
			context.waitTicks(10);
			double speed = 0.6 * pas / 20;
			server.computeOnServer(srv -> {
				MontureEntity m = active(srv);
				if (m != null) {
					m.testDrive(speed, 0, 160);
				}
				return null;
			});
			// R20 : l'animal tel que le client le dessine (le serveur a quelques ticks d'avance), jusqu'au milieu de l'escalier
			int ticks = 0;
			double[] at = clientPos(context, eid), prev = at;
			while (ticks < 120 && at != null && at[2] < mid) {
				context.waitTicks(1);
				ticks++;
				prev = at;
				at = clientPos(context, eid);
			}
			if (at != null) {
				// l'œil reposé sur l'animal là où il sera dans deux ticks (le temps que le client prenne la nouvelle place de l'œil)
				double tx = at[0], ty = at[1] + height * 0.6, tz = at[2] + 2 * (at[2] - prev[2]);
				eye = new double[] {tx + dist, ty + dist * 0.27, tz};
				JungleGameTest.look(server, eye[0], eye[1], eye[2], tx, ty, tz);
				context.waitTicks(2);
			}
			shot.accept("montures_" + id + "_11_escalier");
			oeilPose(context, check, t, "escalier", eye);
			double[] drawn = clientPos(context, eid);
			vueFixe(context, server, false);
			// 1.54.11 (R17) : les marches sont bien des blocs d'escalier
			boolean vraies = server.computeOnServer(srv -> srv.getOverworld().getBlockState(new BlockPos(ESCALIER_X, Y + 1, ESCALIER_Z + 1)).isOf(Blocks.OAK_STAIRS));
			log.accept(t + "escalier : au pas (" + f(speed * 20) + " b/s visés), " + ticks + " ticks, l'animal dessiné à z "
					+ (drawn == null ? "?" : f(drawn[2] - ESCALIER_Z) + " de la première marche (milieu : 1,5), y " + f(drawn[1] - Y) + " au-dessus de l'aire")
					+ (at == null || at[2] < mid ? " (pas encore au milieu de l'escalier)" : "") + ", œil à " + f(dist) + " blocs, marches en oak_stairs : "
					+ (vraies ? "oui" : "non"));
		} else {
			log.accept(t + "escalier : pas invoquée (" + r[1] + ")");
		}
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		dismiss(context, server);
	}

	// ------------------------------------------------------------------ terrain et vent

	/** Distance parcourue en {@code ticks} ticks lancée seule à sa pleine vitesse depuis une place et un cap. */
	private static double[] drive(ClientGameTestContext context, TestServerContext server, String id, double x, double z, float yaw, int ticks) {
		Object[] r = summonAt(context, server, id, x, z, yaw);
		if ((Integer) r[0] < 0) {
			return new double[] {-1, 0, 0};
		}
		double[] start = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			m.testDrive(1.0, 0, ticks);
			return new double[] {m.getX(), m.getZ()};
		});
		context.waitTicks(ticks + 2);
		double[] out = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			return m == null ? new double[] {-1, 0, 0} : new double[] {Math.hypot(m.getX() - start[0], m.getZ() - start[1]), m.terrainFactor(), m.engine()};
		});
		return out;
	}

	private static void sled(ClientGameTestContext context, TestServerContext server, String id, BiConsumer<Boolean, String> check, Consumer<String> log) {
		String t = "montures " + id + ": ";
		double[] snow = drive(context, server, id, SNOW_X + 0.5, Z + 0.5, 0f, 80);
		dismiss(context, server);
		double[] stone = drive(context, server, id, STONE_X + 0.5, Z + 0.5, 0f, 80);
		dismiss(context, server);
		log.accept(t + "sur la neige " + f(snow[0]) + " blocs (facteur " + f(snow[1]) + "), sur la pierre " + f(stone[0]) + " (facteur " + f(stone[1]) + ")");
		check.accept(snow[1] > 0.95 && stone[1] < 0.75, t + "le terrain sous les patins : pleine vitesse sur la neige, réduite ailleurs (" + f(snow[1]) + " / "
				+ f(stone[1]) + ")");
		check.accept(snow[0] > stone[0] * 1.4, t + "le traîneau va plus vite sur la neige (" + f(snow[0]) + " contre " + f(stone[0]) + " blocs)");
	}

	private static void wind(ClientGameTestContext context, TestServerContext server, String id, BiConsumer<Boolean, String> check, Consumer<String> log) {
		String t = "montures " + id + ": ";
		// la pluie : un vent assez fort pour que la voile se distingue nettement du moteur d'appoint
		server.runCommand("weather rain");
		context.waitTicks(110);
		double[] w = server.computeOnServer(srv -> {
			ServerWorld world = srv.getOverworld();
			MontureSettings ms = ConfigManager.server().montures;
			MontureWind.Wind wind = MontureWind.at(world.getTime(), world.getRainGradient(1f), world.getThunderGradient(1f), ms.ventRotationMinutes, ms.ventForce);
			MontureFiche.Vitesse v = ms.vitesse(MontureFiches.fiche(id));
			double down = MontureWind.topSpeed(ms.moteurAppoint, v.pas(), v.course(), wind.strength(), 1);
			double up = MontureWind.topSpeed(ms.moteurAppoint, v.pas(), v.course(), wind.strength(), 0);
			return new double[] {wind.yaw(), wind.strength(), down, up};
		});
		double[] down = drive(context, server, id, WIND_X + 0.5, WIND_Z + 0.5, (float) w[0], 80);
		double boom = context.computeOnClient((MinecraftClient c) -> {
			for (Entity e : c.world.getEntities()) {
				if (e instanceof MontureEntity m && !m.isRemoved()) {
					return m.boom(1f);
				}
			}
			return 0.0;
		});
		dismiss(context, server);
		context.waitTicks(10);
		double[] up = drive(context, server, id, WIND_X + 0.5, WIND_Z + 0.5, (float) (w[0] + 180), 80);
		dismiss(context, server);
		context.waitTicks(10);
		// 1.54.12 : la voile au vent de travers (vent arrière, la vergue d'une voile carrée est brassée de 20° : R21)
		drive(context, server, id, WIND_X + 0.5, WIND_Z + 0.5, (float) (w[0] + 90), 60);
		double beam = context.computeOnClient((MinecraftClient c) -> {
			for (Entity e : c.world.getEntities()) {
				if (e instanceof MontureEntity m && !m.isRemoved()) {
					return m.boom(1f);
				}
			}
			return 0.0;
		});
		dismiss(context, server);
		boolean carree = server.computeOnServer(srv -> MontureFiches.fiche(id).voile() == MontureFiche.Voile.CARREE);
		server.runCommand("weather clear");
		log.accept(t + "vent vers " + f(w[0]) + "°, force " + f(w[1]) + " (pointe attendue " + f(w[2]) + " b/s vent arrière, " + f(w[3]) + " vent debout) : "
				+ f(down[0]) + " blocs vent arrière, " + f(up[0]) + " vent debout en 4 s, " + (carree ? "vergue " : "bôme ") + f(boom)
				+ "° vent arrière, " + f(beam) + "° vent de travers");
		if (w[2] - w[3] > 1.0) {
			check.accept(down[0] > up[0] + 1.0, t + "le chariot à voile va plus vite vent arrière que vent debout (" + f(down[0]) + " contre " + f(up[0]) + ")");
		}
		check.accept(up[0] > 0.4 * w[3] * 4, t + "vent debout, il avance quand même (moteur d'appoint) (" + f(up[0]) + " blocs en 4 s)");
		check.accept(Math.abs(beam) > 10 || w[1] < 0.05, t + "la voile s'oriente au vent de travers (" + f(beam) + "°)");
		if (carree) {
			// R21 : brassée de 20° (MontureRig.VERGUE_MIN) : en travers (à 0°), elle se présentait de chant de profil
			check.accept(Math.abs(boom) >= 15 && Math.abs(boom) <= 25, t + "vent arrière, la vergue de la voile carrée est brassée de 15 à 25° (" + f(boom) + "°)");
		} else {
			check.accept(Math.abs(boom) > 10 || w[1] < 0.05, t + "vent arrière, la bôme est ouverte d'un bord (" + f(boom) + "°)");
		}
	}

	// ------------------------------------------------------------------ règles

	private static void oneActive(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log) {
		dismiss(context, server);
		REASONS.clear();
		summonAt(context, server, "_essai_animal", X + 0.5, Z + 0.5, 0f);
		Object[] c = server.computeOnServer(srv -> {
			var car = CaravanApi.summon(player(srv), CaravanType.ROYALE);
			return new Object[] {car != null, active(srv) == null};
		});
		context.waitTicks(5);
		check.accept(Boolean.TRUE.equals(c[0]) && Boolean.TRUE.equals(c[1]) && REASONS.contains("caravane"),
				"montures: invoquer une caravane renvoie la monture (" + c[0] + ", raisons " + REASONS + ")");
		summonAt(context, server, "_essai_animal", X + 0.5, Z + 20.5, 0f);
		Object[] c2 = server.computeOnServer(srv -> new Object[] {CaravanApi.active(player(srv)) == null, active(srv) != null});
		check.accept(Boolean.TRUE.equals(c2[0]) && Boolean.TRUE.equals(c2[1]), "montures: invoquer une monture renvoie la caravane");
		// deux invocations de suite : une seule monture dans le monde
		summonAt(context, server, "_essai_autonome", X + 10.5, Z + 0.5, 0f);
		context.waitTicks(5);
		int n = server.computeOnServer(srv -> srv.getOverworld().getEntitiesByClass(MontureEntity.class, area(), e -> !e.isRemoved()).size());
		check.accept(n == 1, "montures: une seule monture active par joueur (" + n + " dans le monde)");
		// une monture sans entrée au registre (un double, une sauvegarde) disparaît d'elle-même
		int stray = server.computeOnServer(srv -> {
			MontureEntity m = Montures.ENTITY.create(srv.getOverworld(), SpawnReason.COMMAND);
			if (m == null) {
				return -1;
			}
			m.refreshPositionAndAngles(X + 20.5, Y, Z + 0.5, 0, 0);
			srv.getOverworld().spawnEntity(m);
			return m.getId();
		});
		context.waitTicks(5);
		boolean strayGone = server.computeOnServer(srv -> {
			Entity e = srv.getOverworld().getEntityById(stray);
			return e == null || e.isRemoved();
		});
		check.accept(stray >= 0 && strayGone, "montures: une monture en double disparaît d'elle-même");
		dismiss(context, server);
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		log.accept("montures: raisons des renvois vues : " + REASONS);
	}

	private static void item(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log) {
		dismiss(context, server);
		command(server, "monture retirer @p _essai_autonome");
		server.runCommand("gamemode survival @a");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");
		server.runCommand("item replace entity @p weapon.mainhand with medievalships:monture__essai_autonome");
		JungleGameTest.tp(server, X + 30.5, Y, Z - 10.5, 0, 0);
		context.waitTicks(25);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(15);
		Object[] r = server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			MontureEntity m = active(srv);
			ItemStack hand = p.getMainHandStack();
			return new Object[] {m != null && "_essai_autonome".equals(m.ficheId()), MontureApi.owns(srv, p.getUuid(), "_essai_autonome"),
					hand.isOf(Montures.item("_essai_autonome")) && hand.getCount() == 1, m == null ? 99.0 : Math.sqrt(m.squaredDistanceTo(p))};
		});
		check.accept(Boolean.TRUE.equals(r[1]), "montures: le premier usage de l'objet ajoute la monture au journal");
		check.accept(Boolean.TRUE.equals(r[0]) && d(r[3]) < 10, "montures: un clic droit avec l'objet l'invoque devant le joueur (" + f(d(r[3])) + " blocs)");
		check.accept(Boolean.TRUE.equals(r[2]), "montures: l'objet n'est pas dépensé");
		context.waitTicks(12);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(10);
		boolean gone = server.computeOnServer(srv -> active(srv) == null);
		check.accept(gone, "montures: un second clic droit avec l'objet la renvoie");
		server.runCommand("gamemode creative @a");
		server.runCommand("effect clear @a");
		server.runCommand("clear @a");
		int items = server.computeOnServer(srv -> srv.getOverworld().getEntitiesByClass(ItemEntity.class, area(), e -> true).size());
		check.accept(items == 0, "montures: rien n'est tombé au sol (" + items + ")");
		log.accept("montures: objet " + r[0] + " " + r[1] + " " + r[2]);
	}

	private static void journal(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot) {
		Object[] g = command(server, "monture donner @p _essai_animal");
		context.waitTicks(5);
		int opened0 = context.computeOnClient((MinecraftClient c) -> MontureJournalScreen.opened);
		Object[] r = command(server, "execute as @p run monture");
		context.waitTicks(15);
		Object[] screen = context.computeOnClient((MinecraftClient c) -> new Object[] {c.currentScreen instanceof MontureJournalScreen, MontureJournalScreen.opened,
				new ArrayList<>(MontureJournalScreen.owned())});
		check.accept(Boolean.TRUE.equals(screen[0]) && (Integer) screen[1] > opened0, "montures: /monture ouvre le journal des montures (" + r[0] + " " + r[1] + ")");
		check.accept(screen[2] instanceof List<?> l && l.contains("_essai_animal"), "montures: le journal liste les montures acquises (" + screen[2] + ", "
				+ g[1] + ")");
		shot.accept("montures_journal");
		context.runOnClient((MinecraftClient c) -> c.setScreen(null));
		context.waitTicks(3);
		log.accept("montures: journal " + screen[2]);
	}

	private static void commands(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check) {
		dismiss(context, server);
		JungleGameTest.tp(server, X + 30.5, Y, Z - 10.5, 0, 0);
		context.waitTicks(15);
		Object[] liste = command(server, "execute as @p run monture liste");
		check.accept(d(liste[0]) >= 1, "montures: /monture liste répond (" + liste[0] + " " + liste[1] + ")");
		Object[] inv = command(server, "execute as @p run monture invoquer _essai_animal");
		context.waitTicks(5);
		boolean summoned = server.computeOnServer(srv -> active(srv) != null && "_essai_animal".equals(active(srv).ficheId()));
		check.accept(summoned, "montures: /monture invoquer invoque une monture acquise (" + inv[0] + " " + inv[1] + ")");
		command(server, "execute as @p run monture renvoyer");
		context.waitTicks(12);
		command(server, "monture retirer @p _essai_animal");
		context.waitTicks(12);
		command(server, "execute as @p run monture invoquer _essai_animal");
		context.waitTicks(5);
		Object[] after = server.computeOnServer(srv -> new Object[] {active(srv) == null, MontureApi.owns(srv, player(srv).getUuid(), "_essai_animal")});
		check.accept(Boolean.TRUE.equals(after[0]) && Boolean.FALSE.equals(after[1]), "montures: /monture retirer la retire du journal : plus d'invocation");
		Object[] essai = command(server, "execute as @p run monture essai _essai_attele");
		context.waitTicks(5);
		boolean e = server.computeOnServer(srv -> active(srv) != null && "_essai_attele".equals(active(srv).ficheId()));
		check.accept(e, "montures: /monture essai invoque sans posséder (administrateur) (" + essai[0] + " " + essai[1] + ")");
		dismiss(context, server);
	}

	private static void dimension(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check) {
		dismiss(context, server);
		REASONS.clear();
		summonAt(context, server, "_essai_animal", X + 0.5, Z + 0.5, 0f);
		server.runCommand(String.format(Locale.ROOT, "execute in minecraft:the_nether run tp @p %d 128 %d", X / 8, Z / 8));
		context.waitTicks(40);
		boolean gone = server.computeOnServer(srv -> active(srv) == null);
		check.accept(gone && REASONS.contains("dimension"), "montures: changer de dimension renvoie la monture (raisons " + REASONS + ")");
		server.runCommand(String.format(Locale.ROOT, "execute in minecraft:overworld run tp @p %d %d %d", X, Y, Z - 10));
		context.waitTicks(60);
	}
}
