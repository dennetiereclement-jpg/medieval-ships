package fr.medievalships.test;

import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.function.Function;

import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.GameOptions;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.component.DataComponentTypes;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.Hand;
import net.minecraft.util.Identifier;

import fr.medievalships.client.caravan.CaravanAmbianceClient;
import fr.medievalships.client.caravan.CaravanBondClient;
import fr.medievalships.client.monture.MontureHud;
import fr.medievalships.client.monture.MontureVieClient;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.HorseBond;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureLiens;
import fr.medievalships.core.monture.MontureMotion;
import fr.medievalships.core.monture.MontureNourriture;
import fr.medievalships.core.monture.MontureSettings;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.monture.MontureData;
import fr.medievalships.monture.MontureEntity;
import fr.medievalships.monture.MontureFiches;
import fr.medievalships.monture.MontureManager;
import fr.medievalships.monture.MontureVie;
import fr.medievalships.monture.MontureVies;

/**
 * 1.51.0 (équipe Z) : le principe « Zelda » des montures en jeu, appelé par {@link MontureGameTest} juste après le changement
 * de dimension, sur trois montures témoins (un animal, une attelée, une autonome), avec les vraies touches :
 *
 * <ul>
 * <li>le sifflet (H) : renvoyée par le changement de dimension, elle reparaît ; elle accourt par le sol et arrive près de
 * son maître ; deux coups : « suis-moi », elle le suit ; un coup : elle s'arrête ; trop loin : elle reparaît près de lui ;</li>
 * <li>la peur (un monstre, le feu des âmes) pour l'animal et l'attelée, jamais pour l'autonome ;</li>
 * <li>1.54.8 (R13) : la fuite : un coup (simulé : {@code damage} avec un coup de joueur, sans dégât) et l'animal sans cavalier
 * détale à l'opposé, se calme, puis revient près de son maître ; un second coup, et le sifflet le calme aussitôt ; l'attelée
 * se cabre sur place, l'autonome ne bouge pas ;</li>
 * <li>un repas (le cœur gagné, le journal des liens reçu par le client), une étiquette nommée, {@code /monture nom}, une
 * caresse à pied (Maj + clic droit) ;</li>
 * <li>en la conduisant : l'élan (Sprint au palier rapide) sous la vitesse plafond, puis le refus sans cran, la caresse (G)
 * qui la calme ; la destination ({@code /monture destination}) menée jusqu'à l'arrivée, la boussole du HUD ;</li>
 * <li>la route suivie seule dans un virage (avant tenu, sans tourner), le panneau de route du HUD ;</li>
 * <li>et chaque fois, la réaction reçue par le client (sa voix, ses particules), l'adieu au renvoi.</li>
 * </ul>
 *
 * Sur le serveur dédié ({@code full} faux) : l'animal entier sauf la route et la peur (mais avec la fuite), l'attelée et
 * l'autonome au sifflet seulement (le temps du job).
 */
public final class MontureVieGameTest {
	private static final int X = 23000, Z = 0;
	private static final int GROUND = -60, Y = GROUND + 1;
	/** Les lieux : l'appel (la monture, son maître plus au sud), la ligne droite de la conduite, la route en L. */
	private static final double CALL_X = X + 86.5, CALL_Z = Z + 46.5, MASTER_Z = Z + 62.5, FOLLOW_Z = Z + 78.5;
	private static final double DRIVE_X = X + 96.5, DRIVE_Z = Z - 40.5;
	private static final int ROAD_X = X + 76, ROAD_Z0 = Z + 2, ROAD_BEND = Z + 34, ROAD_X1 = X + 92;
	/** 1.54.8 (R13) : le lieu de la fuite (la monture regarde vers +z ; son maître à quatre blocs à l'ouest, elle fuit vers l'est). */
	private static final double FLEE_X = X + 64.5, FLEE_Z = Z + 36.5;

	private MontureVieGameTest() {
	}

	// ------------------------------------------------------------------ outils

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static MontureEntity active(MinecraftServer srv) {
		List<ServerPlayerEntity> players = srv.getPlayerManager().getPlayerList();
		return players.isEmpty() ? null : MontureManager.active(players.get(0).getUuid());
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.2f", v);
	}

	private static double d(Object o) {
		return o instanceof Number n ? n.doubleValue() : Double.NaN;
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

	/**
	 * Les compteurs du serveur : {sifflets, appels, réapparitions, suivis, élans, refus, caresses, calmes, repas, noms, frayeurs,
	 * arrivées, arrivées d'appel, cœurs, fuites, retours après une fuite}.
	 */
	private static int[] counts(TestServerContext server) {
		return server.computeOnServer(srv -> new int[] {MontureVies.whistles, MontureVies.calls, MontureVies.rejoins, MontureVies.follows, MontureVies.spurs,
				MontureVies.refusals, MontureVies.pets, MontureVies.calms, MontureVies.meals, MontureVies.names, MontureVies.frights, MontureVies.arrivals,
				MontureVies.callArrivals, MontureVies.hearts, MontureVies.flights, MontureVies.returns});
	}

	private static final int WHISTLES = 0, CALLS = 1, REJOINS = 2, FOLLOWS = 3, SPURS = 4, REFUSALS = 5, PETS = 6, CALMS = 7, MEALS = 8, NAMES = 9,
			FRIGHTS = 10, ARRIVALS = 11, CALL_ARRIVALS = 12, HEARTS = 13, FLIGHTS = 14, RETURNS = 15;

	/** Ce que le client a vu : {réactions jouées, noms des réactions, adieux, journaux des liens, images du HUD avec la route, avec la boussole, cœurs montrés}. */
	private static Object[] client(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> new Object[] {MontureVieClient.cuesPlayed, new HashSet<>(MontureVieClient.CUES),
				MontureVieClient.adieux, MontureVieClient.liensReceived, MontureHud.followFrames, MontureHud.compassFrames, MontureHud.lastHeartsShown,
				MontureVieClient.petsSent});
	}

	@SuppressWarnings("unchecked")
	private static Set<String> cues(ClientGameTestContext context) {
		return (Set<String>) client(context)[1];
	}

	private static void clearCues(ClientGameTestContext context) {
		context.runOnClient((MinecraftClient c) -> MontureVieClient.CUES.clear());
	}

	private static Object[] summonAt(ClientGameTestContext context, TestServerContext server, String id, double x, double z, float yaw) {
		server.computeOnServer(srv -> {
			MontureManager.dismiss(player(srv).getUuid(), "renvoi");
			return null;
		});
		JungleGameTest.tp(server, x + 6, Y, z - 6, 0, 0);
		context.waitTicks(10);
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
		context.waitTicks(4);
	}

	private static void tap(ClientGameTestContext context, Function<GameOptions, KeyBinding> key, int taps, int gap) {
		for (int i = 0; i < taps; i++) {
			context.getInput().holdKey(key);
			context.waitTicks(2);
			context.getInput().releaseKey(key);
			context.waitTicks(gap);
		}
	}

	/** La vraie touche « Appeler ma caravane » (H), un coup. */
	private static void whistle(ClientGameTestContext context) {
		context.getInput().holdKey(CaravanAmbianceClient.whistleKey);
		context.waitTicks(2);
		context.getInput().releaseKey(CaravanAmbianceClient.whistleKey);
	}

	/** Le sifflet de nouveau permis tout de suite (sans attendre ses trois secondes). */
	private static void freshWhistle(TestServerContext server) {
		server.computeOnServer(srv -> {
			MontureVies.forgetWhistle(player(srv).getUuid());
			return null;
		});
	}

	/** L'avant de la monture active (le nez de sa bête de tête) : {x, z, cap, z local de l'avant}. */
	private static double[] nose(TestServerContext server) {
		return server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			if (m == null) {
				return null;
			}
			MontureMotion.Params s = m.shape();
			double z = 0.5;
			if (s != null) {
				for (double[] b : s.boxes) {
					z = Math.max(z, b[5]);
				}
			}
			double[] w = m.pose().toWorld(0, 0, z);
			return new double[] {w[0], w[2], m.getYaw(), z};
		});
	}

	/** Le joueur debout à côté de la monture, regardant son flanc ; puis le vrai clic droit (Maj tenue si demandé). */
	private static void clickFlank(ClientGameTestContext context, TestServerContext server, boolean sneak) {
		double[] e = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			MontureMotion.Params s = m == null ? null : m.shape();
			double[] b = s == null || s.boxes.isEmpty() ? new double[] {-0.6, 0, -1, 0.6, 1.6, 1} : s.boxes.get(0);
			if (m == null) {
				return null;
			}
			double cz = (b[2] + b[5]) / 2, h = Math.max(0.6, Math.min(1.4, b[4] * 0.5));
			ShipPose p = m.pose();
			double[] eye = p.toWorld(b[3] + 1.8, 1.62, cz);
			double[] t = p.toWorld(b[3] - 0.15, h, cz);
			return new double[] {eye[0], eye[1], eye[2], t[0], t[1], t[2]};
		});
		if (e == null) {
			return;
		}
		JungleGameTest.look(server, e[0], e[1], e[2], e[3], e[4], e[5]);
		context.waitTicks(10);
		if (sneak) {
			context.getInput().holdKey(o -> o.sneakKey);
			context.waitTicks(4);
		}
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(6);
		if (sneak) {
			context.getInput().releaseKey(o -> o.sneakKey);
		}
		context.waitTicks(4);
	}

	private static void hand(TestServerContext server, ItemStack stack) {
		server.computeOnServer(srv -> {
			player(srv).setStackInHand(Hand.MAIN_HAND, stack.copy());
			return null;
		});
	}

	// ------------------------------------------------------------------ le scénario

	public static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log, boolean full) {
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("clear @a");
		// les délais entre deux caresses et deux repas levés le temps du test (rendus à la fin)
		double[] saved = server.computeOnServer(srv -> {
			MontureSettings ms = ConfigManager.server().montures;
			double[] s = {ms.caresseSecondes, ms.repasSecondes};
			ms.caresseSecondes = 0;
			ms.repasSecondes = 0;
			return s;
		});
		try {
			// ---- renvoyée par le changement de dimension : un coup de sifflet la fait reparaître
			reappear(context, server, check, log);

			List<String> ids = server.computeOnServer(srv -> MontureFiches.ids());
			String animal = ids.contains("cheval_mecanique") ? "cheval_mecanique" : "_essai_animal";
			String attele = ids.contains("charrette_voyage") ? "charrette_voyage" : "_essai_attele";
			String autonome = ids.contains("locomobile") ? "locomobile" : "_essai_autonome";
			if (full) {
				road(context, server);
			}
			for (String id : new String[] {animal, attele, autonome}) {
				MontureFiche fi = server.computeOnServer(srv -> MontureFiches.fiche(id));
				if (fi == null) {
					check.accept(false, "montures zelda " + id + ": fiche introuvable");
					continue;
				}
				boolean isAnimal = id.equals(animal);
				boolean bonds = MontureNourriture.seLie(fi);
				boolean deep = full || isAnimal;
				String t = "montures zelda " + id + " (" + fi.sorte().name().toLowerCase(Locale.ROOT) + "): ";
				Object[] c0 = client(context);
				clearCues(context);

				whistle(context, server, id, fi, t, check, log, deep);
				if (full && isAnimal) {
					tooFar(context, server, t, check, log);
				}
				if (full) {
					fear(context, server, t, bonds, check, log);
				}
				if (isAnimal || full) {
					flee(context, server, id, fi, t, check, log);
				}
				if (deep) {
					care(context, server, id, fi, t, bonds, isAnimal, check, log);
					drive(context, server, id, fi, t, bonds, check, log);
				}
				if (full) {
					followRoad(context, server, id, fi, t, check, log);
				}
				Object[] c1 = client(context);
				dismiss(context, server);
				context.waitTicks(4);
				Object[] c2 = client(context);
				check.accept((Integer) c1[0] > (Integer) c0[0], t + "le client a joué ses réactions (" + ((Integer) c1[0] - (Integer) c0[0]) + " : " + c1[1] + ")");
				check.accept((Integer) c2[2] > (Integer) c1[2], t + "renvoyée, le client entend son adieu (" + c1[2] + " -> " + c2[2] + ")");
			}
		} finally {
			server.computeOnServer(srv -> {
				MontureSettings ms = ConfigManager.server().montures;
				ms.caresseSecondes = saved[0];
				ms.repasSecondes = saved[1];
				MontureManager.dismiss(player(srv).getUuid(), "renvoi");
				MontureData.get(srv).clearDestination(player(srv).getUuid());
				MontureVies.forgetWhistle(player(srv).getUuid());
				return null;
			});
			server.runCommand("kill @e[type=minecraft:husk,tag=monture_peur]");
			if (full) {
				server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:stone", ROAD_X - 1, GROUND, ROAD_Z0, ROAD_X + 1, GROUND, ROAD_BEND + 1));
				server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:stone", ROAD_X - 1, GROUND, ROAD_BEND - 1, ROAD_X1, GROUND, ROAD_BEND + 1));
			}
			server.runCommand("clear @a");
			server.runCommand("ride @p dismount");
			context.waitTicks(4);
		}
		Object[] c = client(context);
		int[] n = counts(server);
		log.accept("montures zelda: sifflets " + n[WHISTLES] + ", appels " + n[CALLS] + ", réapparitions " + n[REJOINS] + ", suivis " + n[FOLLOWS] + ", élans "
				+ n[SPURS] + ", refus " + n[REFUSALS] + ", caresses " + n[PETS] + " (calmes " + n[CALMS] + "), repas " + n[MEALS] + ", noms " + n[NAMES]
				+ ", frayeurs " + n[FRIGHTS] + ", arrivées " + n[ARRIVALS] + " (appels " + n[CALL_ARRIVALS] + "), cœurs " + n[HEARTS] + ", fuites " + n[FLIGHTS]
				+ " (retours " + n[RETURNS] + ") ; client : réactions " + c[0] + ", adieux " + c[2] + ", journaux des liens " + c[3]);
	}

	/** La route en L (pavés, trois de large) : vers le sud, puis à gauche (vers l'est). */
	private static void road(ClientGameTestContext context, TestServerContext server) {
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:cobblestone", ROAD_X - 1, GROUND, ROAD_Z0, ROAD_X + 1, GROUND, ROAD_BEND + 1));
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:cobblestone", ROAD_X - 1, GROUND, ROAD_BEND - 1, ROAD_X1, GROUND, ROAD_BEND + 1));
		context.waitTicks(2);
	}

	// ------------------------------------------------------------------ le sifflet

	/** Renvoyée par le changement de dimension (le test d'avant) : un coup de sifflet, elle reparaît devant son maître. */
	private static void reappear(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log) {
		String away = server.computeOnServer(srv -> MontureVies.away(player(srv).getUuid()));
		check.accept(away != null, "montures zelda: la monture renvoyée par le changement de dimension est retenue (" + away + ")");
		if (away == null) {
			return;
		}
		JungleGameTest.tp(server, X + 30.5, Y, Z - 10.5, 0, 0);
		context.waitTicks(10);
		freshWhistle(server);
		int[] n0 = counts(server);
		whistle(context);
		context.waitTicks(12);
		int[] n1 = counts(server);
		Object[] r = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			ServerPlayerEntity p = player(srv);
			return new Object[] {m != null && away.equals(m.ficheId()), MontureVies.lastWhistle, m == null ? 99.0 : Math.sqrt(m.squaredDistanceTo(p)),
					MontureVies.away(p.getUuid()) == null};
		});
		check.accept(Boolean.TRUE.equals(r[0]) && "reparait".equals(r[1]) && d(r[2]) < 12 && n1[REJOINS] > n0[REJOINS] && Boolean.TRUE.equals(r[3]),
				"montures zelda: après le changement de dimension, le sifflet la fait reparaître près du joueur (" + r[1] + ", " + f(d(r[2])) + " blocs)");
		log.accept("montures zelda: réapparition " + r[0] + " " + r[1] + " " + f(d(r[2])));
		dismiss(context, server);
	}

	/** Le sifflet : elle accourt et arrive ; deux coups, elle suit ; un coup, elle s'arrête. */
	private static void whistle(ClientGameTestContext context, TestServerContext server, String id, MontureFiche fi, String t, BiConsumer<Boolean, String> check,
			Consumer<String> log, boolean follow) {
		Object[] r = summonAt(context, server, id, CALL_X, CALL_Z, 0f);
		check.accept((Integer) r[0] >= 0, t + "invoquée pour le sifflet (" + r[1] + ")");
		if ((Integer) r[0] < 0) {
			return;
		}
		JungleGameTest.tp(server, CALL_X, Y, MASTER_Z, 180, 0);
		context.waitTicks(10);
		freshWhistle(server);
		int[] n0 = counts(server);
		whistle(context);
		context.waitTicks(4);
		Object[] w = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			return new Object[] {MontureVies.lastWhistle, m != null && m.vie().appelee()};
		});
		check.accept("vient".equals(w[0]) && Boolean.TRUE.equals(w[1]) && counts(server)[CALLS] > n0[CALLS], t + "un coup de sifflet (H) : elle accourt (" + w[0]
				+ ")");
		int limit = fi.sorte() == MontureFiche.Sorte.AUTONOME ? 420 : 280;
		int waited = 0;
		boolean called = true;
		while (called && waited < limit) {
			context.waitTicks(5);
			waited += 5;
			called = server.computeOnServer(srv -> {
				MontureEntity m = active(srv);
				return m != null && m.vie().appelee();
			});
		}
		Object[] a = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			ServerPlayerEntity p = player(srv);
			MontureVie v = m == null ? null : m.vie();
			return new Object[] {v == null ? -1 : v.callTicks, v == null ? Double.NaN : v.lastDistance, m == null ? 0.0 : m.getZ() - CALL_Z,
					m == null ? 99.0 : Math.hypot(m.getX() - p.getX(), m.getZ() - p.getZ())};
		});
		int[] n1 = counts(server);
		log.accept(t + "appel : " + waited + " ticks, " + a[0] + " ticks en route, avancée de " + f(d(a[2])) + " blocs, à " + f(d(a[1])) + " blocs (avant) de son maître");
		check.accept(!called && n1[CALL_ARRIVALS] > n0[CALL_ARRIVALS] && d(a[1]) < 8 && d(a[2]) > 4, t + "elle arrive par le sol près de son maître ("
				+ waited + " ticks, " + f(d(a[2])) + " blocs faits, à " + f(d(a[1])) + " blocs)");
		context.waitTicks(4);
		Set<String> cs = cues(context);
		check.accept(cs.contains("APPEL") && cs.contains("ARRIVEE"), t + "le client a reçu l'appel et l'arrivée (" + cs + ")");
		if (!follow) {
			return;
		}

		// deux coups : « suis-moi »
		freshWhistle(server);
		whistle(context);
		context.waitTicks(5);
		whistle(context);
		context.waitTicks(4);
		Object[] s = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			return new Object[] {MontureVies.lastWhistle, m != null && m.vie().suit(), m == null ? 0 : m.vie().followTicks};
		});
		int[] n2 = counts(server);
		check.accept("suit".equals(s[0]) && Boolean.TRUE.equals(s[1]) && n2[FOLLOWS] > n1[FOLLOWS], t + "deux coups de sifflet : « suis-moi » (" + s[0] + ")");
		JungleGameTest.tp(server, CALL_X, Y, FOLLOW_Z, 180, 0);
		double before = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			return m == null ? 0.0 : Math.hypot(m.getX() - CALL_X, m.getZ() - FOLLOW_Z);
		});
		context.waitTicks(fi.sorte() == MontureFiche.Sorte.AUTONOME ? 90 : 60);
		Object[] g = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			return new Object[] {m == null ? 0 : m.vie().followTicks, m == null ? 99.0 : Math.hypot(m.getX() - CALL_X, m.getZ() - FOLLOW_Z),
					m != null && m.vie().suit()};
		});
		log.accept(t + "suis-moi : " + ((Integer) g[0] - (Integer) s[2]) + " ticks en route, " + f(before) + " -> " + f(d(g[1])) + " blocs de son maître");
		check.accept((Integer) g[0] > (Integer) s[2] && d(g[1]) < before - 2 && Boolean.TRUE.equals(g[2]), t + "son maître s'éloigne : elle le suit ("
				+ f(before) + " -> " + f(d(g[1])) + " blocs)");
		// un coup : elle s'arrête
		freshWhistle(server);
		whistle(context);
		context.waitTicks(4);
		Object[] st = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			return new Object[] {MontureVies.lastWhistle, m != null && !m.vie().suit()};
		});
		check.accept("arret".equals(st[0]) && Boolean.TRUE.equals(st[1]), t + "un coup de sifflet pendant le suivi : elle s'arrête (" + st[0] + ")");
		context.waitTicks(4);
		cs = cues(context);
		check.accept(cs.contains("SUIS_MOI") && cs.contains("ARRET"), t + "le client a reçu le « suis-moi » et l'arrêt (" + cs + ")");
	}

	/** Trop loin pour l'entendre : elle reparaît près de son maître, comme invoquée. */
	private static void tooFar(ClientGameTestContext context, TestServerContext server, String t, BiConsumer<Boolean, String> check, Consumer<String> log) {
		JungleGameTest.tp(server, CALL_X, Y, Z - 38.5, 0, 0);
		context.waitTicks(10);
		freshWhistle(server);
		int[] n0 = counts(server);
		double far = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			ServerPlayerEntity p = player(srv);
			return m == null ? 0.0 : Math.hypot(m.getX() - p.getX(), m.getZ() - p.getZ());
		});
		whistle(context);
		context.waitTicks(10);
		Object[] r = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			ServerPlayerEntity p = player(srv);
			return new Object[] {MontureVies.lastWhistle, m == null ? 99.0 : Math.hypot(m.getX() - p.getX(), m.getZ() - p.getZ())};
		});
		int[] n1 = counts(server);
		log.accept(t + "trop loin : " + f(far) + " blocs, " + r[0] + ", puis à " + f(d(r[1])) + " blocs");
		check.accept(far > ConfigManager.server().montures.siffletPortee && n1[REJOINS] > n0[REJOINS] && d(r[1]) < 12,
				t + "trop loin pour l'entendre (" + f(far) + " blocs) : elle reparaît près de son maître (à " + f(d(r[1])) + " blocs)");
	}

	// ------------------------------------------------------------------ la peur

	/** La peur sur place : la fuite (1.54.8) coupée le temps de ce test, qui pose le monstre et le feu près d'elle ; elle a le sien ({@link #flee}). */
	private static void fear(ClientGameTestContext context, TestServerContext server, String t, boolean afraid, BiConsumer<Boolean, String> check,
			Consumer<String> log) {
		boolean fuite = server.computeOnServer(srv -> {
			MontureSettings ms = ConfigManager.server().montures;
			boolean was = ms.fuite;
			ms.fuite = false;
			return was;
		});
		try {
			fearInPlace(context, server, t, afraid, check, log);
		} finally {
			server.computeOnServer(srv -> {
				ConfigManager.server().montures.fuite = fuite;
				return null;
			});
		}
	}

	private static void fearInPlace(ClientGameTestContext context, TestServerContext server, String t, boolean afraid, BiConsumer<Boolean, String> check,
			Consumer<String> log) {
		// un monstre à quatre blocs de son flanc
		double[] husk = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			if (m == null) {
				return null;
			}
			double[] w = m.pose().toWorld(4.0, 0, 0.5);
			return new double[] {w[0], w[2], m.vie().c.frayeurs};
		});
		if (husk == null) {
			return;
		}
		int f0 = counts(server)[FRIGHTS];
		server.runCommand(String.format(Locale.ROOT, "summon minecraft:husk %.2f %d %.2f {NoAI:1b,PersistenceRequired:1b,Silent:1b,Tags:[\"monture_peur\"]}",
				husk[0], Y, husk[1]));
		int waited = 0;
		int frayeurs = (int) husk[2];
		while (waited < 30 && frayeurs <= (int) husk[2]) {
			context.waitTicks(5);
			waited += 5;
			frayeurs = server.computeOnServer(srv -> active(srv) == null ? 0 : active(srv).vie().c.frayeurs);
		}
		server.runCommand("kill @e[type=minecraft:husk,tag=monture_peur]");
		int f1 = counts(server)[FRIGHTS];
		if (!afraid) {
			check.accept(frayeurs == (int) husk[2] && f1 == f0, t + "une machine n'a pas peur d'un monstre (" + frayeurs + " frayeur)");
			return;
		}
		check.accept(frayeurs > (int) husk[2] && f1 > f0, t + "un monstre près d'elle : elle se cabre (" + waited + " ticks)");
		// le feu des âmes à trois blocs de son avant (passée la frayeur du monstre)
		context.waitTicks(26);
		double[] fire = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			if (m == null) {
				return null;
			}
			MontureMotion.Params s = m.shape();
			double z = 0.5;
			if (s != null) {
				for (double[] b : s.boxes) {
					z = Math.max(z, b[5]);
				}
			}
			double[] w = m.pose().toWorld(3.0, 0, z);
			return new double[] {Math.floor(w[0]), Math.floor(w[2]), m.vie().c.sursauts};
		});
		if (fire == null) {
			return;
		}
		int fx = (int) fire[0], fz = (int) fire[1];
		server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:soul_sand", fx, GROUND, fz));
		server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:soul_fire", fx, Y, fz));
		int sursauts = (int) fire[2];
		waited = 0;
		while (waited < 50 && sursauts <= (int) fire[2]) {
			context.waitTicks(5);
			waited += 5;
			sursauts = server.computeOnServer(srv -> active(srv) == null ? 0 : active(srv).vie().c.sursauts);
		}
		server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:air", fx, Y, fz));
		server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d minecraft:stone", fx, GROUND, fz));
		check.accept(sursauts > (int) fire[2], t + "le feu près d'elle : elle fait un écart (" + waited + " ticks)");
		context.waitTicks(3);
		Set<String> cs = cues(context);
		check.accept(cs.contains("PEUR") && cs.contains("ECART"), t + "le client a reçu la frayeur et l'écart (" + cs + ")");
		log.accept(t + "peur : frayeurs " + frayeurs + ", écarts " + sursauts);
	}

	// ------------------------------------------------------------------ la fuite (1.54.8, R13)

	/**
	 * Un coup, simulé comme le jeu l'appelle ({@code damage} avec un coup de son maître, sans dégât : elle reste invulnérable),
	 * sans orage ni explosion : l'animal sans cavalier détale à l'opposé, au plus à la distance des réglages, se calme, puis
	 * revient près de son maître ; le client a vu la fuite (la tête haute). Un second coup, puis le sifflet : la fuite cesse
	 * aussitôt. L'attelée se cabre sur place (le véhicule ne part pas) ; l'autonome n'a pas peur.
	 */
	private static void flee(ClientGameTestContext context, TestServerContext server, String id, MontureFiche fi, String t, BiConsumer<Boolean, String> check,
			Consumer<String> log) {
		boolean animal = fi.sorte() == MontureFiche.Sorte.ANIMAL, afraid = fi.sorte() != MontureFiche.Sorte.AUTONOME;
		Object[] r = summonAt(context, server, id, FLEE_X, FLEE_Z, 0f);
		if ((Integer) r[0] < 0) {
			check.accept(false, t + "invoquée pour la fuite (" + r[1] + ")");
			return;
		}
		JungleGameTest.tp(server, FLEE_X - 4, Y, FLEE_Z, -90, 0);
		context.waitTicks(10);
		clearCues(context);
		int[] n0 = counts(server);
		int seen0 = context.computeOnClient((MinecraftClient c) -> MontureVieClient.fleeTicks);
		Object[] hit = hit(server);
		if (hit == null) {
			check.accept(false, t + "fuite : plus de monture");
			return;
		}
		double sx = d(hit[3]), sz = d(hit[4]), px = d(hit[5]), pz = d(hit[6]);
		double d0 = Math.hypot(sx - px, sz - pz);
		check.accept(Boolean.FALSE.equals(hit[0]), t + "un coup ne la blesse pas (invulnérable)");
		check.accept(afraid == ((Integer) hit[2] > 0), t + (afraid ? "un coup la fait se cabrer" : "une machine n'a pas peur d'un coup") + " (" + hit[2] + ")");
		check.accept(animal == Boolean.TRUE.equals(hit[1]), t + (animal ? "un coup, sans cavalier : elle s'enfuit" : "un coup : elle ne part pas"));
		if (!animal) {
			context.waitTicks(60);
			double moved = server.computeOnServer(srv -> active(srv) == null ? 99.0 : Math.hypot(active(srv).getX() - sx, active(srv).getZ() - sz));
			int[] n1 = counts(server);
			check.accept(moved < 0.5 && n1[FLIGHTS] == n0[FLIGHTS], t + (afraid ? "les bêtes se cabrent, le véhicule reste là" : "elle reste là") + " ("
					+ f(moved) + " bloc)");
			if (afraid) {
				context.waitTicks(3);
				Set<String> cs = cues(context);
				check.accept(cs.contains("PEUR"), t + "le client a vu ses bêtes se cabrer (" + cs + ")");
			}
			log.accept(t + "coup : " + hit[2] + " sursaut, " + f(moved) + " bloc");
			return;
		}
		// elle détale, se calme, revient
		double far = d0, gone = 0;
		int waited = 0;
		boolean busy = true;
		while (busy && waited < 400) {
			context.waitTicks(5);
			waited += 5;
			double[] st = server.computeOnServer(srv -> {
				MontureEntity m = active(srv);
				return m == null ? null : new double[] {m.getX(), m.getZ(), m.vie().fuit() || m.vie().appelee() ? 1 : 0};
			});
			if (st == null) {
				break;
			}
			far = Math.max(far, Math.hypot(st[0] - px, st[1] - pz));
			gone = Math.max(gone, Math.hypot(st[0] - sx, st[1] - sz));
			busy = st[2] > 0;
		}
		Object[] end = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			ServerPlayerEntity p = player(srv);
			return new Object[] {m == null ? 99.0 : Math.hypot(m.getX() - p.getX(), m.getZ() - p.getZ()), m == null ? 0 : m.vie().fleeTicks,
					ConfigManager.server().montures.fuiteDistance};
		});
		int[] n1 = counts(server);
		int seen1 = context.computeOnClient((MinecraftClient c) -> MontureVieClient.fleeTicks);
		double back = d(end[0]), bound = d(end[2]);
		log.accept(t + "fuite : à " + f(d0) + " blocs de son maître, au plus loin " + f(far) + " (" + f(gone) + " blocs de son départ, borne " + f(bound)
				+ "), revenue à " + f(back) + " en " + waited + " ticks (" + end[1] + " ticks de fuite) ; le client l'a vue fuir " + (seen1 - seen0) + " ticks");
		check.accept(far >= d0 + 5 && n1[FLIGHTS] > n0[FLIGHTS], t + "elle détale loin de celui qui l'a frappée (" + f(d0) + " -> " + f(far) + " blocs)");
		check.accept(gone <= bound + 3, t + "pas plus loin que la borne (" + f(gone) + " blocs, borne " + f(bound) + ")");
		check.accept(!busy && back < 8 && back < far - 3 && n1[RETURNS] > n0[RETURNS], t + "calmée, elle revient près de son maître (" + f(far) + " -> "
				+ f(back) + " blocs, " + waited + " ticks)");
		check.accept(seen1 > seen0, t + "le client l'a vue fuir, tête haute (" + (seen1 - seen0) + " ticks)");
		Set<String> cs = cues(context);
		check.accept(cs.contains("PEUR") && cs.contains("ARRIVEE"), t + "le client a vu la frayeur et le retour (" + cs + ")");

		// un second coup, puis le sifflet pendant qu'elle détale : elle se calme et vient aussitôt
		Object[] again = hit(server);
		context.waitTicks(8);
		freshWhistle(server);
		whistle(context);
		context.waitTicks(4);
		Object[] w = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			return new Object[] {MontureVies.lastWhistle, m != null && m.vie().fuit(), m == null ? 0 : m.vie().c.apaisees};
		});
		check.accept(again != null && Boolean.TRUE.equals(again[1]) && Boolean.FALSE.equals(w[1]) && (Integer) w[2] > 0,
				t + "le sifflet la calme aussitôt (" + w[0] + ", calmée " + w[2] + " fois)");
		int left = 0;
		boolean called = true;
		while (called && left < 200) {
			context.waitTicks(5);
			left += 5;
			called = server.computeOnServer(srv -> active(srv) != null && active(srv).vie().appelee());
		}
		log.accept(t + "second coup : " + w[0] + ", revenue en " + left + " ticks");
	}

	/** Le coup de son maître, comme le jeu l'appelle : {blessée, fuit, sursauts dus aux coups, x, z de la monture, x, z du maître}. */
	private static Object[] hit(TestServerContext server) {
		return server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			ServerPlayerEntity p = player(srv);
			if (m == null) {
				return null;
			}
			int before = m.vie().c.coups;
			boolean hurt = m.damage(srv.getOverworld(), srv.getOverworld().getDamageSources().playerAttack(p), 1f);
			return new Object[] {hurt, m.vie().fuit(), m.vie().c.coups - before, m.getX(), m.getZ(), p.getX(), p.getZ()};
		});
	}

	// ------------------------------------------------------------------ les soins

	private static void care(ClientGameTestContext context, TestServerContext server, String id, MontureFiche fi, String t, boolean bonds, boolean name,
			BiConsumer<Boolean, String> check, Consumer<String> log) {
		// le repas : le premier aliment de son régime ; juste assez de lien d'avance pour qu'il donne un cœur
		Object[] food = server.computeOnServer(srv -> {
			MontureFiches.Entry ae = MontureFiches.animal(fi);
			MontureFiche beast = ae == null ? null : ae.fiche();
			List<String> list = MontureNourriture.aliments(MontureNourriture.regime(fi, beast));
			if (list.isEmpty()) {
				return null;
			}
			String item = list.get(0);
			MontureNourriture.Repas repas = MontureNourriture.repas(fi, beast, item);
			MontureSettings ms = ConfigManager.server().montures;
			int hearts = 0;
			if (bonds && repas != null) {
				ServerPlayerEntity p = player(srv);
				MontureData data = MontureData.get(srv);
				MontureLiens.Lien l = data.lien(p.getUuid(), id);
				hearts = l == null ? 0 : l.coeurs();
				if (hearts < HorseBond.MAX_HEARTS) {
					double meal = ms.lienParRepas * repas.lien();
					double add = HorseBond.threshold(hearts + 1, ms.lienCoeurs) - (l == null ? 0 : l.points()) - meal * 0.5;
					if (add > 0) {
						data.addBond(p.getUuid(), id, add, ms.lienCoeurs);
					}
				}
			}
			return new Object[] {item, hearts};
		});
		if (food == null) {
			String regime = server.computeOnServer(srv -> MontureVies.regime(fi));
			check.accept("aucun".equals(regime), t + "sans aliment, elle ne se ravitaille pas (régime " + regime + ")");
			return;
		}
		context.waitTicks(3);
		int[] n0 = counts(server);
		Object[] c0 = client(context);
		hand(server, new ItemStack(Registries.ITEM.get(Identifier.of((String) food[0]))));
		context.waitTicks(3);
		clickFlank(context, server, false);
		context.waitTicks(16); // le cœur se montre après le geste du repas
		int[] n1 = counts(server);
		Object[] c1 = client(context);
		check.accept(n1[MEALS] > n0[MEALS], t + "elle mange sa nourriture (" + food[0] + ", régime " + server.computeOnServer(srv -> MontureVies.regime(fi)) + ")");
		Set<String> cs = cues(context);
		check.accept(cs.contains("MANGE"), t + "le client a reçu le repas (" + cs + ")");
		if (bonds) {
			int hearts = server.computeOnServer(srv -> active(srv) == null ? -1 : active(srv).vie().coeurs());
			check.accept(n1[HEARTS] > n0[HEARTS] && hearts > (Integer) food[1], t + "le repas lui donne un cœur de plus (" + food[1] + " -> " + hearts + ")");
			check.accept(cs.contains("COEUR") && (Integer) c1[3] > (Integer) c0[3], t + "le client a reçu le cœur et le journal des liens (" + c0[3] + " -> " + c1[3]
					+ ")");
			float level = context.computeOnClient((MinecraftClient c) -> MontureVieClient.level(id));
			check.accept(level >= hearts - 0.01f && level > 0, t + "le journal du client connaît son lien (" + f(level) + " cœurs)");
			// une caresse à pied : Maj + clic droit, la main vide
			hand(server, ItemStack.EMPTY);
			context.waitTicks(3);
			clickFlank(context, server, true);
			int[] n2 = counts(server);
			check.accept(n2[PETS] > n1[PETS], t + "Maj + clic droit, la main vide : il la flatte (" + n1[PETS] + " -> " + n2[PETS] + ")");
		} else {
			int hearts = server.computeOnServer(srv -> active(srv) == null ? -1 : active(srv).vie().coeurs());
			check.accept(hearts == 0 && n1[HEARTS] == n0[HEARTS], t + "une machine se ravitaille sans lien (" + hearts + " cœur)");
			hand(server, ItemStack.EMPTY);
			context.waitTicks(3);
			clickFlank(context, server, true);
			int[] n2 = counts(server);
			check.accept(n2[PETS] == n1[PETS], t + "une machine ne se flatte pas");
		}
		hand(server, ItemStack.EMPTY);
		if (!name) {
			return;
		}
		// une étiquette nommée, puis /monture nom
		ItemStack tag = new ItemStack(Items.NAME_TAG);
		tag.set(DataComponentTypes.CUSTOM_NAME, Text.literal("Brindille"));
		int names0 = counts(server)[NAMES];
		hand(server, tag);
		context.waitTicks(3);
		clickFlank(context, server, false);
		context.waitTicks(3);
		String nom = server.computeOnServer(srv -> active(srv) == null ? "?" : active(srv).vie().nom());
		String label = server.computeOnServer(srv -> active(srv) == null ? "?" : MontureVies.label(active(srv)));
		String seen = context.computeOnClient((MinecraftClient c) -> MontureVieClient.name(id));
		check.accept("Brindille".equals(nom) && "Brindille".equals(label) && counts(server)[NAMES] > names0, t + "une étiquette nommée lui donne son nom (" + nom
				+ ", « " + label + " »)");
		check.accept("Brindille".equals(seen) && cues(context).contains("NOMME"), t + "le client connaît son nom (" + seen + ")");
		hand(server, ItemStack.EMPTY);
		Object[] cmd = command(server, "execute as @p run monture nom Étoile du soir");
		context.waitTicks(3);
		nom = server.computeOnServer(srv -> active(srv) == null ? "?" : active(srv).vie().nom());
		check.accept("Étoile du soir".equals(nom), t + "/monture nom la renomme (" + nom + ", " + cmd[0] + " " + cmd[1] + ")");
		command(server, "execute as @p run monture nom effacer");
		context.waitTicks(3);
		nom = server.computeOnServer(srv -> active(srv) == null ? "?" : active(srv).vie().nom());
		check.accept(nom.isEmpty(), t + "/monture nom effacer lui retire son nom (« " + nom + " »)");
		log.accept(t + "soins : " + food[0] + ", nom " + seen);
	}

	// ------------------------------------------------------------------ la conduite

	private static void drive(ClientGameTestContext context, TestServerContext server, String id, MontureFiche fi, String t, boolean bonds,
			BiConsumer<Boolean, String> check, Consumer<String> log) {
		Object[] r = summonAt(context, server, id, DRIVE_X, DRIVE_Z, 0f);
		if ((Integer) r[0] < 0) {
			check.accept(false, t + "invoquée pour la conduite (" + r[1] + ")");
			return;
		}
		boolean boarded = server.computeOnServer(srv -> MontureManager.board(active(srv), player(srv)));
		context.waitTicks(10);
		check.accept(boarded, t + "son propriétaire à la place du conducteur");
		// l'allure rapide (trois pressions), puis Sprint : l'élan
		tap(context, o -> o.forwardKey, 3, 3);
		context.waitTicks(fi.propulsion() == MontureFiche.Propulsion.VAPEUR ? 40 : 25);
		int[] n0 = counts(server);
		Object[] c0 = client(context);
		double before = server.computeOnServer(srv -> active(srv) == null ? 0.0 : active(srv).serverSpeed());
		double ceiling = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			MontureMotion mo = m == null ? null : m.motion();
			return mo == null ? 0.0 : mo.params().ceiling;
		});
		tap(context, o -> o.sprintKey, 1, 0);
		double peak = before;
		boolean boosting = false;
		for (int i = 0; i < 20; i++) {
			context.waitTick();
			Object[] s = server.computeOnServer(srv -> {
				MontureEntity m = active(srv);
				return new Object[] {m == null ? 0.0 : m.serverSpeed(), m != null && m.vie().c.spurs.boosting()};
			});
			peak = Math.max(peak, d(s[0]));
			boosting |= Boolean.TRUE.equals(s[1]);
		}
		int[] n1 = counts(server);
		log.accept(t + "élan : " + f(before * 20) + " -> " + f(peak * 20) + " b/s (plafond " + f(ceiling * 20) + ")");
		check.accept(n1[SPURS] > n0[SPURS] && boosting, t + "Sprint au palier rapide : l'élan (" + f(before * 20) + " -> " + f(peak * 20) + " b/s)");
		check.accept(peak <= ceiling + 1e-6, t + "l'élan reste sous la vitesse plafond (" + f(peak * 20) + " <= " + f(ceiling * 20) + " b/s)");
		// plus de cran : le refus
		server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			if (m != null) {
				m.vie().c.spurs.drain(99);
			}
			return null;
		});
		tap(context, o -> o.sprintKey, 1, 2);
		context.waitTicks(2);
		int[] n2 = counts(server);
		check.accept(n2[REFUSALS] > n1[REFUSALS], t + "plus de cran : elle refuse (" + n2[REFUSALS] + ")");
		// la caresse (G) : elle se calme (une machine ne se flatte pas)
		context.getInput().holdKey(CaravanBondClient.petKey);
		context.waitTicks(2);
		context.getInput().releaseKey(CaravanBondClient.petKey);
		context.waitTicks(4);
		int[] n3 = counts(server);
		if (bonds) {
			check.accept(n3[PETS] > n2[PETS] && n3[CALMS] > n2[CALMS], t + "la touche « Flatter » après le refus : elle se calme (" + n3[CALMS] + ")");
		} else {
			check.accept(n3[PETS] == n2[PETS], t + "la touche « Flatter » ne fait rien à une machine");
		}
		context.waitTicks(3);
		Set<String> cs = cues(context);
		check.accept(cs.contains("EPERON") && cs.contains("REFUS") && (!bonds || cs.contains("CALME")), t + "le client a reçu l'élan, le refus"
				+ (bonds ? ", le calme" : "") + " (" + cs + ")");
		Object[] c1 = client(context);
		if (bonds) {
			check.accept(d(c1[6]) >= 1, t + "le HUD montre ses cœurs (" + c1[6] + ")");
		}

		// la destination, à vingt-quatre blocs devant : elle y mène, et s'arrête
		double[] n = nose(server);
		if (n == null) {
			return;
		}
		double fx = -Math.sin(Math.toRadians(n[2])), fz = Math.cos(Math.toRadians(n[2]));
		double dx = n[0] + 24 * fx, dz = n[1] + 24 * fz;
		Object[] cmd = command(server, String.format(Locale.ROOT, "execute as @p run monture destination %.1f %.1f", dx, dz));
		int waited = 0;
		int arrivals = n3[ARRIVALS];
		while (waited < 360 && arrivals <= n3[ARRIVALS]) {
			context.waitTicks(5);
			waited += 5;
			arrivals = counts(server)[ARRIVALS];
		}
		Object[] a = server.computeOnServer(srv -> {
			MontureEntity m = active(srv);
			return new Object[] {m == null ? 0 : m.vie().leadTicks, MontureData.get(srv).destination(player(srv).getUuid()) == null,
					m == null ? 99.0 : Math.hypot(m.getX() - dx, m.getZ() - dz)};
		});
		context.waitTicks(4);
		Object[] c2 = client(context);
		cs = cues(context);
		log.accept(t + "destination : " + cmd[0] + " " + cmd[1] + ", " + waited + " ticks, menée " + a[0] + " ticks, arrivée à " + f(d(a[2])) + " blocs du centre");
		check.accept(arrivals > n3[ARRIVALS] && (Integer) a[0] > 0 && Boolean.TRUE.equals(a[1]), t + "/monture destination : elle y mène, arrive, la destination "
				+ "est effacée (" + waited + " ticks)");
		check.accept((Integer) c2[5] > (Integer) c0[5] && cs.contains("DESTINATION"), t + "le HUD montre la boussole, le client a reçu l'arrivée ("
				+ ((Integer) c2[5] - (Integer) c0[5]) + " images)");
		tap(context, o -> o.backKey, 3, 3);
		server.runCommand("ride @p dismount");
		context.waitTicks(4);
	}

	/** La route en L, avant tenu au pas sans tourner : elle prend le virage seule. */
	private static void followRoad(ClientGameTestContext context, TestServerContext server, String id, MontureFiche fi, String t,
			BiConsumer<Boolean, String> check, Consumer<String> log) {
		Object[] r = summonAt(context, server, id, ROAD_X + 0.5, ROAD_Z0 + 2.5, 0f);
		if ((Integer) r[0] < 0) {
			check.accept(false, t + "invoquée sur la route (" + r[1] + ")");
			return;
		}
		boolean boarded = server.computeOnServer(srv -> MontureManager.board(active(srv), player(srv)));
		context.waitTicks(10);
		Object[] c0 = client(context);
		int route0 = server.computeOnServer(srv -> active(srv) == null ? 0 : active(srv).vie().c.routeTicks);
		tap(context, o -> o.forwardKey, 1, 3);
		int waited = 0;
		double[] s = {0, 0, 0};
		while (waited < 600) {
			context.waitTicks(5);
			waited += 5;
			s = server.computeOnServer(srv -> {
				MontureEntity m = active(srv);
				return m == null ? new double[] {0, 0, 0} : new double[] {m.getX(), m.getZ(), ShipPose.wrapDegrees(m.getYaw())};
			});
			if (s[0] > ROAD_X + 9) {
				break;
			}
		}
		int route1 = server.computeOnServer(srv -> active(srv) == null ? 0 : active(srv).vie().c.routeTicks);
		Object[] c1 = client(context);
		log.accept(t + "route : " + waited + " ticks, suivie " + (route1 - route0) + " ticks, à x " + f(s[0] - ROAD_X) + " z " + f(s[1] - ROAD_BEND) + " (cap " + f(s[2])
				+ ")");
		check.accept(boarded && route1 - route0 > 20 && s[0] > ROAD_X + 8 && Math.abs(s[1] - (ROAD_BEND + 0.5)) < 3 && Math.abs(s[2] + 90) < 30,
				t + "avant tenu sans tourner, elle suit la route et prend le virage seule (" + (route1 - route0) + " ticks, cap " + f(s[2]) + ")");
		check.accept((Integer) c1[4] > (Integer) c0[4], t + "le HUD montre le panneau de route pendant le suivi (" + ((Integer) c1[4] - (Integer) c0[4]) + " images)");
		tap(context, o -> o.backKey, 2, 3);
		server.runCommand("ride @p dismount");
		context.waitTicks(4);
	}
}
