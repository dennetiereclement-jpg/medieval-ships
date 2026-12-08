package fr.medievalships.test;

import java.util.List;
import java.util.Locale;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.function.Function;

import org.jetbrains.annotations.Nullable;

import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.GameOptions;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.option.Perspective;
import net.minecraft.component.DataComponentTypes;
import net.minecraft.entity.Entity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.Hand;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanBond;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.caravan.CaravanBondClient;
import fr.medievalships.client.caravan.CaravanGearHud;
import fr.medievalships.client.render.CaravanCareView;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseCare;
import fr.medievalships.core.caravan.HorseGait;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the companion horse (1.46.0, team A; part of the scenario {@code caravanes}, on its platform): a carrot
 * given by the real right click on the horse (survival: the carrot eaten, one spur back, the bond up, the horse eating on
 * the client, a capture), too soon after (nothing eaten), a carrot on the body (boarding as before), a hay bale (all the
 * spurs), a golden carrot (the bonus spur, its golden rowel on the HUD); a renamed name tag on the horse (its name read on
 * the client), {@code /caravane nom}, {@code /caravane cheval}; the key "Flatter le cheval" (the bond up, the stroke seen,
 * the driver's pat), too soon (nothing); three hearts (one spur more, server and HUD; the whistle's range; the hearts on the
 * HUD with the new one's flash, a capture); the fear at night (a husk near the moving team: it looks at it; none by day),
 * an explosion (it shies: slower, never stopped); five hearts: it greets its owner coming near. The events team C uses are
 * listened to. Called from {@link CaravanGameTest}.
 */
final class CaravanBondGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;
	/** What the events told (heart gained, meal, stroke, fright by a monster, shying, greeting, name). */
	private static final int[] EVENTS = new int[7];
	private static boolean listening;
	/** The hearts the last {@code HEART_GAINED} told. */
	private static int lastHearts;

	private CaravanBondGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static CaravanEntity active(MinecraftServer srv) {
		return CaravanApi.active(player(srv).getUuid());
	}

	private static UUID me(MinecraftServer srv) {
		return player(srv).getUuid();
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.2f", v);
	}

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

	/** A quick tap of a key (held two ticks), then {@code gap} ticks. */
	private static void tap(ClientGameTestContext context, Function<GameOptions, KeyBinding> key, int taps, int gap) {
		for (int i = 0; i < taps; i++) {
			context.getInput().holdKey(key);
			context.waitTicks(2);
			context.getInput().releaseKey(key);
			context.waitTicks(gap);
		}
	}

	/** The key "Flatter le cheval" tapped (held two ticks). */
	private static void petKey(ClientGameTestContext context) {
		context.getInput().holdKey(CaravanBondClient.petKey);
		context.waitTicks(2);
		context.getInput().releaseKey(CaravanBondClient.petKey);
	}

	/**
	 * Server: {spurs ready, spurs there are, bonus spur, bond points, meals, strokes, frights, shyings, greetings, items in
	 * the main hand, hearts, riding it (1/0)}.
	 */
	private static double[] state(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ServerPlayerEntity p = player(srv);
			if (c == null) {
				return new double[12];
			}
			int[] k = c.companionCounts();
			return new double[] {c.spursReady(), c.spursMax(), c.spursBonus(), CaravanBond.points(srv, p.getUuid()), k[0], k[1], k[2], k[3], k[4],
					p.getMainHandStack().getCount(), CaravanBond.hearts(srv, p.getUuid()), p.getVehicle() == c ? 1 : 0};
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
	 * An eye standing on the horse's left within a survival player's reach, whose look lands on the horse rather than on the
	 * body (the server's own test): {eye x, y, z, target x, y, z}, null when none.
	 */
	@Nullable
	private static double[] horseAim(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			List<CaravanHull.OBox> boxes = c.solidBoxes();
			double[] mid = horseMiddle(c);
			double yaw = Math.toRadians(c.horseYaw(1f));
			double fx = -Math.sin(yaw), fz = Math.cos(yaw), lx = fz, lz = -fx;
			double ey = c.getY() + 1.62;
			for (double back : new double[] {0.0, 0.4, -0.4, 0.8}) {
				for (double d : new double[] {1.7, 1.9, 2.1, 2.4}) {
					double ex = mid[0] + lx * d - fx * back, ez = mid[2] + lz * d - fz * back;
					double dx = mid[0] - ex, dy = mid[1] - ey, dz = mid[2] - ez;
					if (Math.sqrt(dx * dx + dy * dy + dz * dz) < 2.7 && HorseCare.looksAtHorse(boxes, ex, ey, ez, dx, dy, dz, HorseCare.REACH)) {
						return new double[] {ex, ey, ez, mid[0], mid[1], mid[2]};
					}
				}
			}
			return null;
		});
	}

	/** The real right click on the horse (the eye from {@link #horseAim}); false when no place was found. */
	private static boolean clickHorse(ClientGameTestContext context, TestServerContext server) {
		double[] e = horseAim(server);
		if (e == null) {
			return false;
		}
		JungleGameTest.look(server, e[0], e[1], e[2], e[3], e[4], e[5]);
		context.waitTicks(12);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(6);
		return true;
	}

	/** The real right click on the body's left side (as {@code CaravanGameTest.clickCaravan}). */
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
		context.waitTicks(12);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(10);
	}

	/** Gives the player a stack in his main hand (server). */
	private static void hold(TestServerContext server, ItemStack stack) {
		server.computeOnServer(srv -> {
			player(srv).setStackInHand(Hand.MAIN_HAND, stack.copy());
			return null;
		});
	}

	/** The client's view of a caravan: {care kind, food, look, care playing, look yaw, name, hearts, level, spurs ready, max, bonus, care serial, bond serial}. */
	private static Object[] clientView(ClientGameTestContext context, int id) {
		return context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			if (e == null) {
				return new Object[] {-1, "-", Float.NaN, "-", 0.0, "-", -1, -1f, -1, -1, -1, -1, -1};
			}
			HorseCare.Food food = e.careFood();
			return new Object[] {e.careKind(), food == null ? "-" : food.name(), e.careLook(), String.valueOf(CaravanCareView.playing(e)),
					CaravanCareView.lookYaw(e), e.horseName(), e.bondHearts(), e.bondLevel(), e.spursReady(), e.spursMax(), e.spursBonus(), e.careSerial(),
					e.bondSerial()};
		});
	}

	private static void listen() {
		if (listening) {
			return;
		}
		listening = true;
		CaravanBond.listen(new CaravanBond.Listener() {
			@Override
			public void heartGained(MinecraftServer server, UUID owner, @Nullable CaravanEntity caravan, int hearts, CaravanBond.Reason reason) {
				EVENTS[0]++;
				lastHearts = hearts;
			}

			@Override
			public void fed(CaravanEntity caravan, ServerPlayerEntity player, HorseCare.Food food, int spursBack) {
				EVENTS[1]++;
			}

			@Override
			public void petted(CaravanEntity caravan, ServerPlayerEntity driver, boolean calmed) {
				EVENTS[2]++;
			}

			@Override
			public void spooked(CaravanEntity caravan, CaravanBond.Fright fright, @Nullable Entity cause) {
				EVENTS[fright == CaravanBond.Fright.MONSTER ? 3 : 4]++;
			}

			@Override
			public void greeted(CaravanEntity caravan, ServerPlayerEntity owner) {
				EVENTS[5]++;
			}
		});
		CaravanBond.NAMED.register((server, owner, name) -> EVENTS[6]++);
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final double cx = x0 + 8.5, cz = z0 + 18.5;
		CaravanSettings cs = ConfigManager.server().caravanes;
		final double recharge = cs.spurRecharge;
		listen();
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("weather clear");
		server.runCommand("clear @a");
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			CaravanBond.testForget(srv, me(srv));
			// the spurs do not come back by themselves during the test: only the meals bring them back
			ConfigManager.server().caravanes.spurRecharge = 600;
			return null;
		});
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		String bound = context.computeOnClient((MinecraftClient c) -> CaravanBondClient.petKey == null ? "absent"
				: CaravanBondClient.petKey.getBoundKeyLocalizedText().getString());
		check.accept(CaravanBondClient.petKey != null, "caravanes 1.46: the key \"Flatter le cheval\" is registered (" + bound + ")");

		// ---- meals, by the real right click on the horse, in survival
		boolean summoned = server.computeOnServer(srv -> CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f) != null);
		context.waitTicks(10);
		int id = caravanId(server);
		int drained = server.computeOnServer(srv -> active(srv).testDrainSpurs(3));
		server.runCommand("gamemode survival @a");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");
		server.runCommand("effect give @a minecraft:saturation infinite 4 true");
		hold(server, new ItemStack(Items.CARROT, 3));
		context.waitTicks(3);
		double[] s0 = state(server);
		int played0 = context.computeOnClient((MinecraftClient c) -> CaravanBondClient.caresPlayed);
		int[] ev0 = EVENTS.clone();
		boolean aimed = clickHorse(context, server);
		double[] s1 = state(server);
		context.waitTicks(2);
		Object[] v1 = clientView(context, id);
		int played1 = context.computeOnClient((MinecraftClient c) -> CaravanBondClient.caresPlayed);
		log.accept("caravanes 1.46: a carrot by the right click: spurs " + (int) s0[0] + " -> " + (int) s1[0] + " / " + (int) s1[1] + ", bond " + f(s0[3]) + " -> "
				+ f(s1[3]) + ", carrots " + (int) s0[9] + " -> " + (int) s1[9] + ", client: care " + v1[0] + " (" + v1[1] + ", " + v1[3] + ")");
		check.accept(summoned && aimed && drained == 3, "caravanes 1.46: a caravan, three spurs spent, a place beside the horse within reach (" + aimed + ")");
		check.accept(s1[4] == s0[4] + 1 && s1[0] == s0[0] + 1 && s1[9] == s0[9] - 1 && s1[11] == 0,
				"caravanes 1.46: a carrot given on foot by the real right click: eaten, one spur back, not boarded (" + (int) s1[0] + " ready, "
						+ (int) s1[9] + " carrots left)");
		check.accept(s1[3] > s0[3] + 0.5 * cs.bondPerMeal, "caravanes 1.46: the meal raises the bond (" + f(s0[3]) + " -> " + f(s1[3]) + " points)");
		check.accept(Integer.valueOf(HorseGait.CARE_EAT).equals(v1[0]) && "CARROT".equals(v1[1]) && played1 > played0
				&& ("EatingHalfHeight".equals(v1[3]) || HorseGait.EAT_P.equals(v1[3])), "caravanes 1.46: the horse eats on the client (" + v1[3] + ", " + v1[1]
						+ ", played " + (played1 - played0) + ")");
		check.accept((Integer) v1[8] == (int) s1[0] && (Float) v1[7] > 0f, "caravanes 1.46: the spurs and the bond synced (" + v1[8] + " ready, level "
				+ f((Float) v1[7]) + ")");
		check.accept(EVENTS[1] == ev0[1] + 1, "caravanes 1.46: CaravanBond.FED told (" + (EVENTS[1] - ev0[1]) + ")");
		// the capture: the horse eating, seen from its front left
		double[] view = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] mid = horseMiddle(c);
			double yaw = Math.toRadians(c.horseYaw(1f));
			double fx = -Math.sin(yaw), fz = Math.cos(yaw), lx = fz, lz = -fx;
			return new double[] {mid[0] + lx * 3.4 + fx * 2.4, c.getY() + 2.1, mid[2] + lz * 3.4 + fz * 2.4, mid[0] + fx * 0.9, c.getY() + 0.8, mid[2] + fz * 0.9};
		});
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		JungleGameTest.look(server, view[0], view[1], view[2], view[3], view[4], view[5]);
		context.waitTicks(6);
		shot.accept("caravanes_146_cheval_mange");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);

		// too soon: nothing eaten, the carrot kept
		clickHorse(context, server);
		double[] s2 = state(server);
		check.accept(s2[4] == s1[4] && s2[9] == s1[9] && s2[0] == s1[0], "caravanes 1.46: again at once: not hungry, the carrot kept (" + (int) s2[9] + ")");
		// a carrot on the body: boarding as before
		clickBody(context, server);
		double[] s3 = state(server);
		check.accept(s3[11] == 1 && s3[4] == s1[4] && s3[9] == s1[9], "caravanes 1.46: a carrot in hand, a click on the body still boards it (riding "
				+ (s3[11] == 1) + ")");
		server.runCommand("ride @p dismount");
		context.waitTicks(5);
		// a hay bale: all of them
		server.computeOnServer(srv -> {
			active(srv).testCareReady();
			return null;
		});
		hold(server, new ItemStack(Items.HAY_BLOCK, 2));
		clickHorse(context, server);
		double[] s4 = state(server);
		check.accept(s4[4] == s1[4] + 1 && s4[0] == s4[1] && s4[1] > 0 && s4[9] == 1, "caravanes 1.46: a hay bale brings all the spurs back (" + (int) s4[0]
				+ " / " + (int) s4[1] + ")");
		// a golden carrot: all of them and the golden one
		server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			c.testCareReady();
			c.testDrainSpurs(2);
			return null;
		});
		hold(server, new ItemStack(Items.GOLDEN_CARROT, 1));
		clickHorse(context, server);
		double[] s5 = state(server);
		context.waitTicks(2);
		Object[] v5 = clientView(context, id);
		check.accept(s5[0] == s5[1] && s5[2] == 1 && Integer.valueOf(1).equals(v5[10]) && s5[9] == 0,
				"caravanes 1.46: a golden carrot: all the spurs back and the golden one (" + (int) s5[0] + " / " + (int) s5[1] + " + " + (int) s5[2]
						+ ", client " + v5[10] + ")");

		// ---- its name: a renamed name tag on the horse, /caravane nom, /caravane cheval
		ItemStack tag = new ItemStack(Items.NAME_TAG);
		tag.set(DataComponentTypes.CUSTOM_NAME, Text.literal("Pommeau"));
		hold(server, tag);
		int named0 = EVENTS[6];
		clickHorse(context, server);
		context.waitTicks(4);
		String serverName = server.computeOnServer(srv -> CaravanApi.horseName(srv, me(srv)));
		Object[] v6 = clientView(context, id);
		double[] s6 = state(server);
		check.accept("Pommeau".equals(serverName) && "Pommeau".equals(v6[5]) && s6[9] == 0 && EVENTS[6] == named0 + 1,
				"caravanes 1.46: a renamed name tag on the horse names it, read on the client (" + serverName + " / " + v6[5] + ", tag used " + (s6[9] == 0)
						+ ")");
		Object[] nom = command(server, "execute as @p run caravane nom Brindille");
		context.waitTicks(4);
		Object[] v7 = clientView(context, id);
		Object[] sheet = command(server, "execute as @p run caravane cheval");
		Object[] show = command(server, "execute as @p run caravane nom");
		check.accept(Integer.valueOf(1).equals(nom[0]) && "Brindille".equals(v7[5]), "caravanes 1.46: /caravane nom Brindille, read on the client (" + nom[0]
				+ nom[1] + ", " + v7[5] + ")");
		check.accept(Integer.valueOf(1).equals(sheet[0]) && Integer.valueOf(1).equals(show[0]), "caravanes 1.46: /caravane cheval and /caravane nom answer ("
				+ sheet[0] + sheet[1] + ", " + show[0] + show[1] + ")");
		boolean apiName = server.computeOnServer(srv -> !CaravanApi.setHorseName(srv, me(srv), "Brindille")
				&& CaravanApi.setHorseName(srv, me(srv), "   ") && CaravanApi.horseName(srv, me(srv)).isEmpty());
		check.accept(apiName, "caravanes 1.46: CaravanApi.setHorseName: the same name changes nothing, a blank one clears it");
		server.computeOnServer(srv -> CaravanApi.setHorseName(srv, me(srv), "Brindille"));

		// ---- the stroke: the key "Flatter le cheval", on the bench
		server.runCommand("gamemode creative @a");
		server.runCommand("clear @a");
		boolean boarded = server.computeOnServer(srv -> CaravanApi.board(active(srv), player(srv)));
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		context.waitTicks(10);
		double[] p0 = state(server);
		int sent0 = context.computeOnClient((MinecraftClient c) -> CaravanBondClient.petsSent);
		int[] ev1 = EVENTS.clone();
		petKey(context);
		context.waitTicks(5);
		double[] p1 = state(server);
		Object[] pv = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			return new Object[] {CaravanBondClient.petsSent, e == null ? -1 : e.careKind(), e == null ? "-" : String.valueOf(CaravanCareView.playing(e)),
					e == null ? 0.0 : (double) e.driverGesture(0f).pat(), CaravanGearHud.bonusSpurFrames};
		});
		check.accept(boarded && (Integer) pv[0] > sent0 && p1[5] == p0[5] + 1 && EVENTS[2] == ev1[2] + 1,
				"caravanes 1.46: the key G on the bench strokes the horse (" + ((Integer) pv[0] - sent0) + " sent, " + (int) (p1[5] - p0[5]) + " stroke)");
		check.accept(p1[3] > p0[3] + 0.5 * cs.bondPerPet, "caravanes 1.46: the stroke raises the bond (" + f(p0[3]) + " -> " + f(p1[3]) + ")");
		check.accept(Integer.valueOf(HorseGait.CARE_PET).equals(pv[1]) && ("Petted".equals(pv[2]) || HorseGait.PET_P.equals(pv[2]))
				&& Math.abs((Double) pv[3]) > 0.05, "caravanes 1.46: the horse answers and the driver pats its neck on the client (" + pv[2] + ", pat "
						+ f((Double) pv[3]) + ")");
		context.waitTicks(12);
		petKey(context);
		context.waitTicks(5);
		double[] p2 = state(server);
		check.accept(p2[5] == p1[5], "caravanes 1.46: again at once: nothing (" + (int) (p2[5] - p1[5]) + " stroke)");
		int bonusFrames = context.computeOnClient((MinecraftClient c) -> CaravanGearHud.bonusSpurFrames);
		check.accept(bonusFrames > (Integer) pv[4], "caravanes 1.46: the golden rowel on the HUD (" + (bonusFrames - (Integer) pv[4]) + " frames)");

		// ---- three hearts: one spur more; the hearts on the HUD, the new one flashing
		int max0 = (int) p2[1];
		int[] hud0 = context.computeOnClient((MinecraftClient c) -> new int[] {CaravanGearHud.heartFlashFrames, CaravanBondClient.heartsPlayed});
		int gained = server.computeOnServer(srv -> CaravanBond.addPoints(srv, me(srv), 235 - CaravanBond.points(srv, me(srv))));
		context.waitTicks(6);
		shot.accept("caravanes_146_coeurs_hud");
		double[] h3 = state(server);
		Object[] hv = clientView(context, id);
		int[] hud1 = context.computeOnClient((MinecraftClient c) -> new int[] {CaravanGearHud.heartFlashFrames, CaravanBondClient.heartsPlayed,
				CaravanGearHud.lastHeartsShown, CaravanGearHud.heartFrames});
		double whistle = server.computeOnServer(srv -> active(srv).bondWhistleBonus());
		log.accept("caravanes 1.46: three hearts: " + gained + " gained, spurs " + max0 + " -> " + (int) h3[1] + " (client " + hv[9] + "), level "
				+ f((Float) hv[7]) + ", HUD " + hud1[2] + " hearts, flash frames " + (hud1[0] - hud0[0]) + ", whistle +" + f(whistle));
		check.accept(gained == 3 && h3[10] == 3 && Integer.valueOf(3).equals(hv[6]), "caravanes 1.46: three hearts, synced (" + (int) h3[10] + " / " + hv[6] + ")");
		check.accept((int) h3[1] == max0 + cs.bondSpurBonus && Integer.valueOf((int) h3[1]).equals(hv[9]),
				"caravanes 1.46: three hearts: one spur more, on the server and the client (" + max0 + " -> " + (int) h3[1] + ")");
		check.accept(hud1[2] == 3 && hud1[0] > hud0[0] && hud1[1] > hud0[1], "caravanes 1.46: the hearts on the HUD, the new one flashing, the hearts played ("
				+ hud1[2] + ", " + (hud1[0] - hud0[0]) + " flash frames)");
		check.accept(Math.abs(whistle - cs.bondWhistleBonus) < 1e-6, "caravanes 1.46: two hearts and more: the whistle heard " + f(whistle) + " blocks farther");
		check.accept(EVENTS[0] == ev1[0] + 1 && lastHearts == 3, "caravanes 1.46: three hearts at once: HEART_GAINED told once, with 3 hearts ("
				+ (EVENTS[0] - ev1[0]) + " times, " + lastHearts + ")");

		// ---- the fear: a husk near the moving team, by day (nothing) then at night (it looks at it); an explosion (it shies)
		server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, z0 - 30.5), 0f);
			return c != null && CaravanApi.board(c, player(srv));
		});
		context.waitTicks(8);
		int fid = caravanId(server);
		double[] huskAt = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] mid = horseMiddle(c);
			return new double[] {mid[0] + 4, mid[2] + 5};
		});
		server.runCommand(String.format(Locale.ROOT, "summon minecraft:husk %.2f %d %.2f {NoAI:1b,PersistenceRequired:1b,Silent:1b}", huskAt[0], Y, huskAt[1]));
		tap(context, o -> o.forwardKey, 1, 2);
		context.waitTicks(40);
		double[] f0 = state(server);
		server.runCommand("time set 18000");
		int spookedAt = -1;
		for (int t = 0; t < 40 && spookedAt < 0; t++) {
			context.waitTick();
			if (state(server)[6] > f0[6]) {
				spookedAt = t;
			}
		}
		context.waitTicks(3);
		Object[] fv = clientView(context, fid);
		double moving = server.computeOnServer(srv -> active(srv).forwardSpeed());
		log.accept("caravanes 1.46: a husk near the moving team (" + f(moving) + " b/t): by day " + (int) f0[6] + " fright, at night after " + spookedAt
				+ " ticks: care " + fv[0] + " (" + fv[3] + "), looks " + f((Float) fv[2]) + " deg, head " + f((Double) fv[4]));
		check.accept(f0[6] == 0, "caravanes 1.46: by day, a monster near does not scare it (" + (int) f0[6] + ")");
		check.accept(spookedAt >= 0 && EVENTS[3] >= ev1[3] + 1, "caravanes 1.46: at night, a monster near the moving team scares it (after " + spookedAt
				+ " ticks)");
		check.accept(Integer.valueOf(HorseGait.CARE_SPOOK).equals(fv[0]) && (Float) fv[2] > 10f, "caravanes 1.46: ears pinned, it looks at the monster on its left ("
				+ fv[3] + ", " + f((Float) fv[2]) + " deg)");
		server.runCommand("kill @e[type=minecraft:husk]");
		context.waitTicks(10);
		double before = 0;
		for (int t = 0; t < 5; t++) {
			context.waitTick();
			before += server.computeOnServer(srv -> active(srv).forwardSpeed()) / 5;
		}
		double[] sh0 = state(server);
		server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] mid = horseMiddle(c);
			srv.getOverworld().createExplosion(null, mid[0] - 4, c.getY() + 0.5, mid[2], 3f, World.ExplosionSourceType.NONE);
			return null;
		});
		double lowest = before;
		Object[] sv = null;
		for (int t = 0; t < 30; t++) {
			context.waitTick();
			double v = server.computeOnServer(srv -> active(srv).forwardSpeed());
			lowest = Math.min(lowest, v);
			if (t == 3) {
				sv = clientView(context, fid);
			}
		}
		double[] sh1 = state(server);
		context.waitTicks(30);
		double after = server.computeOnServer(srv -> active(srv).forwardSpeed());
		log.accept("caravanes 1.46: an explosion 4 blocks away: shyings " + (int) (sh1[7] - sh0[7]) + ", speed " + f(before) + " -> " + f(lowest) + " -> "
				+ f(after) + " b/t, client care " + (sv == null ? "-" : sv[0] + " (" + sv[3] + ")"));
		check.accept(sh1[7] == sh0[7] + 1 && EVENTS[4] >= ev1[4] + 1 && sv != null && Integer.valueOf(HorseGait.CARE_SHY).equals(sv[0]),
				"caravanes 1.46: an explosion near: the horse shies, seen on the client (" + (int) (sh1[7] - sh0[7]) + ")");
		check.accept(lowest < before * 0.95 && lowest > before * 0.3 && after > before * 0.9, "caravanes 1.46: a brief slowdown, never a stop (" + f(before)
				+ " -> " + f(lowest) + " -> " + f(after) + " b/t)");
		server.runCommand("time set 6000");
		tap(context, o -> o.backKey, 1, 3);
		for (int t = 0; t < 80; t++) {
			context.waitTick();
			if (t % 10 == 9) {
				double v = server.computeOnServer(srv -> active(srv).forwardSpeed());
				if (Math.abs(v) < 0.005) {
					break;
				}
			}
		}

		// ---- five hearts: it greets its owner coming near
		server.runCommand("ride @p dismount");
		context.waitTicks(5);
		server.computeOnServer(srv -> CaravanBond.addPoints(srv, me(srv), 520 - CaravanBond.points(srv, me(srv))));
		double[] hw = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] h = c.horseWorldXZ();
			double yaw = Math.toRadians(c.horseYaw(1f));
			return new double[] {h[0], h[1], -Math.sin(yaw), Math.cos(yaw)};
		});
		JungleGameTest.tp(server, hw[0] - hw[2] * 22, Y, hw[1] - hw[3] * 22, 0, 0);
		context.waitTicks(25);
		double[] g0 = state(server);
		// near again, on its left
		JungleGameTest.tp(server, hw[0] + hw[3] * 3.5, Y, hw[1] - hw[2] * 3.5, 90, 0);
		int greetedAt = -1;
		for (int t = 0; t < 30 && greetedAt < 0; t++) {
			context.waitTick();
			if (state(server)[8] > g0[8]) {
				greetedAt = t;
			}
		}
		context.waitTicks(3);
		Object[] gv = clientView(context, fid);
		check.accept(g0[10] == 5 && greetedAt >= 0 && EVENTS[5] >= ev1[5] + 1 && Integer.valueOf(HorseGait.CARE_GREET).equals(gv[0]),
				"caravanes 1.46: five hearts: the horse greets its owner coming near (" + (int) g0[10] + " hearts, after " + greetedAt + " ticks, " + gv[3]
						+ ", looks " + f((Float) gv[2]) + " deg)");

		// ---- clean up: the bond forgotten (it never goes down otherwise), the spurs as they were
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.spurRecharge = recharge;
			CaravanApi.dismiss(player(srv));
			CaravanBond.testForget(srv, me(srv));
			return null;
		});
		server.runCommand("kill @e[type=minecraft:husk]");
		server.runCommand("gamemode creative @a");
		server.runCommand("clear @a");
		server.runCommand("time set 6000");
		log.accept("caravanes 1.46: done (events: " + EVENTS[0] + " hearts, " + EVENTS[1] + " meals, " + EVENTS[2] + " strokes, " + EVENTS[3] + " frights, "
				+ EVENTS[4] + " shyings, " + EVENTS[5] + " greetings, " + EVENTS[6] + " names)");
	}
}
