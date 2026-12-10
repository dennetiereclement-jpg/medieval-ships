package fr.medievalships.test;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumSet;
import java.util.List;
import java.util.Locale;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.function.Function;

import com.google.gson.JsonParser;
import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.fabricmc.loader.api.FabricLoader;

import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.GameOptions;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.option.Perspective;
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
import fr.medievalships.caravan.CaravanData;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.caravan.Caravans;
import fr.medievalships.client.caravan.CaravanGearHud;
import fr.medievalships.client.caravan.CaravanSoundsOnce;
import fr.medievalships.client.render.CaravanAnim;
import fr.medievalships.client.render.CaravanAttachments;
import fr.medievalships.client.render.CaravanModels;
import fr.medievalships.client.render.CaravanRenderer;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the travelling caravans (1.42.0), scenario {@code caravanes}, solo and dedicated server, on a stone
 * platform at x {@value #X}: the client's models (whatever the other teams' files present: provisional ones otherwise);
 * {@code /caravane test} (the ten in a row, settled, drawn by the client) and {@code /caravane renvoyer}; the summoning item
 * by the real right click (not spent); boarding by the real right click (the driver's bench), a passenger inside; Shift
 * to step down; driving with the real keys on flat ground by steps (taps up to the medium step, the driver's words in their
 * bubble, the horse's reaction, the sounds of the change, the horseshoes on the HUD, the hooves' steps, a turn to the left,
 * taps down to a stop, Back held to back up, the setting {@code maintenir}) and up a hill path (three taps: straight to the
 * gallop); stopped by a wall (nothing broken, the horse outside it); dismissal with passengers aboard (put beside, nothing
 * left, nothing dropped); a new summoning replacing the old; Shift + right click with the item; invulnerability and
 * {@code /kill}; the owner's disconnection (simulated through the server's hook); the API's list; the attachments drawn from
 * the registries (the gametest's descriptor: a vanilla lantern, a missing mod's piece and its fallback, a piece with neither)
 * and a lantern at night. Called from {@link ShipClientGameTest}.
 */
public final class CaravanGameTest {
	/** Away from every other scenario (the war tents are at 19000 to 19200). */
	private static final int X = 21000, Z = 0;
	private static final int GROUND = -60, Y = GROUND + 1;
	/** The wall's face (south of the wall lane's start) and the hill lane. */
	private static final int WALL_X = X - 20, WALL_Z = Z + 6, HILL_X = X + 64;
	private static final List<String> REASONS = Collections.synchronizedList(new ArrayList<>());
	private static boolean listening;

	private CaravanGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static CaravanEntity active(MinecraftServer srv) {
		List<ServerPlayerEntity> players = srv.getPlayerManager().getPlayerList();
		return players.isEmpty() ? null : CaravanApi.active(players.get(0).getUuid());
	}

	private static Box area() {
		return new Box(X - 120, GROUND - 10, Z - 120, X + 160, GROUND + 40, Z + 160);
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
	 * The player's caravan: {exists, x, y, z, yaw, horse yaw, speed, passengers, the player's seat (-1 not aboard), the
	 * horse's head front z, the box's max z, the villager's seat}; exists 0 when he has none.
	 */
	private static double[] state(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null || c.isRemoved()) {
				return new double[] {0, 0, 0, 0, 0, 0, 0, 0, -1, 0, 0, -1};
			}
			ServerPlayerEntity p = player(srv);
			float hy = c.horseYaw(1f);
			double[] hl = c.horseLocal(1f);
			double[] hw = c.pose().toWorld(hl[0], 0, hl[2]);
			double headZ = hw[2] + Math.cos(Math.toRadians(hy)) * CaravanMotion.HEAD_FRONT;
			int villagerSeat = -1;
			for (Entity e : c.getPassengerList()) {
				if (e instanceof VillagerEntity) {
					villagerSeat = c.seatOf(e);
				}
			}
			return new double[] {1, c.getX(), c.getY(), c.getZ(), c.getYaw(), hy, c.forwardSpeed(), c.getPassengerList().size(),
					p.getVehicle() == c ? c.seatOf(p) : -1, headZ, c.getBoundingBox().maxZ, villagerSeat};
		});
	}

	/** Caravans in the server's world around the platform, and item entities. */
	private static int[] leftovers(TestServerContext server) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			return new int[] {w.getEntitiesByClass(CaravanEntity.class, area(), e -> true).size(), w.getEntitiesByClass(ItemEntity.class, area(), e -> true).size()};
		});
	}

	/** Caravans the client still has, and those its renderer drew (render data set). */
	private static int[] clientCaravans(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> {
			int n = 0, drawn = 0;
			if (c.world != null) {
				for (Entity e : c.world.getEntities()) {
					if (e instanceof CaravanEntity ce && !ce.isRemoved()) {
						n++;
						if (ce.renderData != null) {
							drawn++;
						}
					}
				}
			}
			return new int[] {n, drawn};
		});
	}

	/** {riding a caravan, as its driver (as the client sees it), caravan x, caravan z}. */
	private static Object[] clientRide(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> {
			if (c.player != null && c.player.getVehicle() instanceof CaravanEntity ce) {
				return new Object[] {true, ce.isDriver(c.player), ce.getX(), ce.getZ()};
			}
			return new Object[] {false, false, 0.0, 0.0};
		});
	}

	/** The player stands on the left of his caravan's body, looking at its side; then the real right click. */
	private static void clickCaravan(ClientGameTestContext context, TestServerContext server) {
		double[] e = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			if (c == null) {
				return null;
			}
			double[] b = c.spec().bodyBounds();
			double cz = (b[2] + b[5]) / 2;
			ShipPose p = c.pose();
			double[] eye = p.toWorld(b[3] + 2.0, 0, cz);
			double[] target = p.toWorld(b[3] - 0.2, 0, cz);
			return new double[] {eye[0], c.getY() + 1.62, eye[2], target[0], c.getY() + 0.9, target[2]};
		});
		if (e == null) {
			return;
		}
		JungleGameTest.look(server, e[0], e[1], e[2], e[3], e[4], e[5]);
		context.waitTicks(15);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(15);
	}

	/** Is the player (or the villager) standing free, out of every block, not riding? */
	private static boolean[] standing(TestServerContext server) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			ServerPlayerEntity p = player(srv);
			boolean villagerFree = true;
			for (VillagerEntity v : w.getEntitiesByClass(VillagerEntity.class, area(), e -> e.getCommandTags().contains("caravane_test"))) {
				villagerFree &= !v.hasVehicle() && v.isAlive() && w.isSpaceEmpty(v);
			}
			return new boolean[] {!p.hasVehicle() && w.isSpaceEmpty(p), villagerFree};
		});
	}

	private static String f(double v) {
		return String.format(Locale.ROOT, "%.2f", v);
	}

	/** The player's caravan's step on the server ({@link CaravanGears}), -9 when he has none. */
	private static int gear(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? -9 : c.gear();
		});
	}

	/** The reaction to the last change of step of the player's caravan, on the server. */
	private static String reaction(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? "-" : c.reaction().name();
		});
	}

	/** {step, reactions seen, the horse's last reaction ("-" none)} of the caravan the player rides, as the client sees it. */
	private static Object[] clientGear(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> {
			if (c.player != null && c.player.getVehicle() instanceof CaravanEntity ce) {
				String last = ce.renderData instanceof CaravanAnim a && a.lastReaction != null ? a.lastReaction : "-";
				return new Object[] {ce.gear(), ce.reactionSerial(), last};
			}
			return new Object[] {-9, 0, "-"};
		});
	}

	/** Taps on Forward (the real key, pressed one tick then released), {@code gap} ticks apart. */
	private static void tapForward(ClientGameTestContext context, int taps, int gap) {
		tap(context, o -> o.forwardKey, taps, gap);
	}

	private static void tapBack(ClientGameTestContext context, int taps, int gap) {
		tap(context, o -> o.backKey, taps, gap);
	}

	/**
	 * A player's quick tap: the key held two ticks, then released for {@code gap} ticks. (The test input's
	 * {@code pressKey} presses and releases within the same tick: the movement keys, read once per tick like vanilla's,
	 * never see it down, so no input packet would carry it.)
	 */
	private static void tap(ClientGameTestContext context, Function<GameOptions, KeyBinding> key, int taps, int gap) {
		for (int i = 0; i < taps; i++) {
			context.getInput().holdKey(key);
			context.waitTicks(2);
			context.getInput().releaseKey(key);
			context.waitTicks(gap);
		}
	}

	/** The gametest's own attachments (its resources' descriptor), and what reading them said. */
	private static List<CaravanSpec.Attachment> testPieces(List<String> warnings) {
		try (InputStream in = CaravanGameTest.class.getResourceAsStream("/medievalships_test/caravane_pieces_test.json")) {
			if (in == null) {
				warnings.add("descripteur absent");
				return List.of();
			}
			return CaravanSpec.attachments(JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject(), warnings);
		} catch (IOException | RuntimeException e) {
			warnings.add(String.valueOf(e));
			return List.of();
		}
	}

	// ------------------------------------------------------------------ the scenario

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot) {
		if (!listening) {
			listening = true;
			CaravanApi.DISMISSED.register((caravan, owner, reason) -> REASONS.add(reason));
		}
		// 1.49.0 (équipe A): the patina off for the tests before it (their captures as in 1.48.1), back on in its own test
		CaravanPatinaGameTest.off();
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("effect clear @a");
		server.runCommand("clear @a");
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X - 32, Z - 32, X + 92, Z + 72));
		JungleGameTest.tp(server, X, Y + 10, Z - 24, 0, 20);
		context.waitTicks(20);
		JungleGameTest.platform(context, server, X - 30, Z - 30, X + 90, Z + 70);
		server.runCommand("kill @e[type=minecraft:item]");
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(player(srv).getUuid(), "renvoi");
			return null;
		});
		REASONS.clear();

		// ---- the client's models: whatever is present, never missing (provisional otherwise)
		Object[] models = context.computeOnClient((MinecraftClient c) -> {
			int bodies = 0, provisional = 0;
			for (CaravanType t : CaravanType.ALL) {
				CaravanModels.Body b = CaravanModels.body(t);
				if (b != null) {
					bodies++;
					provisional += b.provisional() ? 1 : 0;
				}
			}
			CaravanModels.Horse h = CaravanModels.horse();
			return new Object[] {bodies, provisional, h != null, h == null ? "-" : h.source(), String.join(" | ", CaravanModels.summary()),
					CaravanEntity.clientTicker != null};
		});
		log.accept("caravanes: client models: " + models[4]);
		check.accept(Integer.valueOf(10).equals(models[0]), "caravanes: a body model (or its provisional one) for each of the 10 (" + models[0] + ", "
				+ models[1] + " provisional)");
		check.accept(Boolean.TRUE.equals(models[2]), "caravanes: a horse is ready to draw (" + models[3] + ")");
		check.accept(Boolean.TRUE.equals(models[5]), "caravanes: the client's effects are hooked (client entrypoint ran)");

		// ---- /caravane test: the ten in a row, settled on the ground, drawn by the client; /caravane liste; /caravane renvoyer
		JungleGameTest.tp(server, X, Y, Z - 24, 0, 10);
		context.waitTicks(10);
		Object[] r = command(server, "execute as @p run caravane test");
		context.waitTicks(30);
		Object[] row = server.computeOnServer(srv -> {
			List<CaravanEntity> all = CaravanManager.all();
			EnumSet<CaravanType> types = EnumSet.noneOf(CaravanType.class);
			double worst = 0;
			boolean owned = true, unsaved = true;
			for (CaravanEntity c : all) {
				types.add(c.caravanType());
				worst = Math.max(worst, Math.abs(c.getY() - Y));
				owned &= player(srv).getUuid().equals(c.owner());
				unsaved &= !c.shouldSave();
			}
			return new Object[] {all.size(), types.size(), worst, owned, unsaved};
		});
		// through /execute the dispatcher answers 1 per executor, not the command's own count: the ten are counted below
		check.accept(r[0] instanceof Integer n && n >= 1, "caravanes: /caravane test succeeds (" + r[0] + " " + r[1] + ")");
		check.accept(Integer.valueOf(10).equals(row[0]) && Integer.valueOf(10).equals(row[1]), "caravanes: 10 caravans of 10 types exist (" + row[0] + ", "
				+ row[1] + " types)");
		check.accept((Double) row[2] < 0.01, "caravanes: every one stands on the ground (worst " + f((Double) row[2]) + ")");
		check.accept(Boolean.TRUE.equals(row[3]) && Boolean.TRUE.equals(row[4]), "caravanes: they belong to the player and are never saved");
		Object[] list = command(server, "caravane liste");
		check.accept(Integer.valueOf(10).equals(list[0]), "caravanes: /caravane liste counts them (" + list[0] + ")");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		JungleGameTest.tp(server, X, Y + 9, Z - 34, 0, 18);
		context.waitTicks(30);
		int[] seen = clientCaravans(context);
		check.accept(seen[0] == 10, "caravanes: the client has the 10 (" + seen[0] + ")");
		check.accept(seen[1] >= 5, "caravanes: the renderer draws them (" + seen[1] + " drawn)");
		shot.accept("caravanes_1_les_dix");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		JungleGameTest.tp(server, X, Y, Z - 24, 0, 0);
		context.waitTicks(5);
		r = command(server, "execute as @p run caravane renvoyer");
		context.waitTicks(15);
		int[] left = leftovers(server);
		int[] seenAfter = clientCaravans(context);
		check.accept(left[0] == 0 && seenAfter[0] == 0, "caravanes: /caravane renvoyer removes the 10 (server " + left[0] + ", client " + seenAfter[0] + ")");
		check.accept(left[1] == 0, "caravanes: nothing dropped (" + left[1] + " items)");

		// ---- the summoning item, by the real right click, in survival: summoned in front, not spent
		server.runCommand("gamemode survival @a");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");
		server.runCommand("effect give @a minecraft:saturation infinite 4 true");
		server.runCommand("item replace entity @p weapon.mainhand with medievalships:caravane_royale");
		r = command(server, "caravane donner @p royale");
		context.waitTicks(5);
		JungleGameTest.tp(server, X, Y, Z - 24, 0, 0);
		context.waitTicks(25);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(15);
		Object[] item = server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			CaravanEntity c = active(srv);
			ItemStack hand = p.getMainHandStack();
			boolean inv = false;
			for (int i = 0; i < p.getInventory().size(); i++) {
				ItemStack s = p.getInventory().getStack(i);
				inv |= s.isOf(Caravans.item(CaravanType.ROYALE)) && s != hand;
			}
			return new Object[] {c != null && c.caravanType() == CaravanType.ROYALE, c == null ? 99.0 : c.squaredDistanceTo(p),
					hand.isOf(Caravans.item(CaravanType.ROYALE)) && hand.getCount() == 1, inv};
		});
		check.accept(Boolean.TRUE.equals(item[3]), "caravanes: /caravane donner gives the summoning item (" + r[0] + " " + r[1] + ")");
		check.accept(Boolean.TRUE.equals(item[0]) && (Double) item[1] < 100, "caravanes: a right click with the item summons the royal caravan in front ("
				+ item[0] + ", distance " + f(Math.sqrt((Double) item[1])) + ")");
		check.accept(Boolean.TRUE.equals(item[2]), "caravanes: the summoning item is not spent");

		// ---- boarding by the real right click: the owner takes the driver's bench; a passenger inside
		clickCaravan(context, server);
		double[] s = state(server);
		Object[] cr = clientRide(context);
		check.accept(s[8] == CaravanSpec.DRIVER, "caravanes: a right click on the caravan seats its owner on the driver's bench (seat " + (int) s[8] + ")");
		check.accept(Boolean.TRUE.equals(cr[0]) && Boolean.TRUE.equals(cr[1]), "caravanes: the client sees him driving (" + cr[0] + ", " + cr[1] + ")");
		Object[] pass = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ServerWorld w = srv.getOverworld();
			VillagerEntity v = EntityType.VILLAGER.create(w, SpawnReason.COMMAND);
			if (c == null || v == null) {
				return new Object[] {false, -1, 99.0};
			}
			v.setAiDisabled(true);
			v.addCommandTag("caravane_test");
			v.refreshPositionAndAngles(c.getX() + 3, c.getY(), c.getZ(), 0, 0);
			w.spawnEntity(v);
			boolean rode = v.startRiding(c);
			c.updatePassengerPosition(v);
			int seat = c.seatOf(v);
			double[] l = c.pose().toLocal(v.getX(), v.getY(), v.getZ());
			CaravanSpec.Seat want = seat < 0 ? null : c.spec().seat(seat);
			double off = want == null ? 99 : Math.hypot(l[0] - want.x(), l[2] - want.z());
			return new Object[] {rode, seat, off};
		});
		check.accept(Boolean.TRUE.equals(pass[0]) && (Integer) pass[1] >= 1 && (Integer) pass[1] <= 4,
				"caravanes: a passenger takes a seat inside (" + pass[0] + ", seat " + pass[1] + ")");
		check.accept((Double) pass[2] < 0.3, "caravanes: the passenger sits where the descriptor puts the seat (off by " + f((Double) pass[2]) + ")");

		// ---- Shift steps down beside it; clicked again
		context.getInput().holdKey(o -> o.sneakKey);
		context.waitTicks(6);
		context.getInput().releaseKey(o -> o.sneakKey);
		context.waitTicks(6);
		boolean[] st = standing(server);
		s = state(server);
		check.accept(st[0] && s[8] < 0, "caravanes: Shift steps the driver down, standing free beside it (" + st[0] + ")");
		check.accept(s[11] >= 1, "caravanes: the passenger stays aboard (seat " + (int) s[11] + ")");
		clickCaravan(context, server);
		s = state(server);
		check.accept(s[8] == CaravanSpec.DRIVER, "caravanes: clicked again, back on the bench (seat " + (int) s[8] + ")");

		// ---- driving on flat ground with the real keys, by steps: a tap goes up a step, the team keeps its pace alone
		double[] s0 = state(server);
		int g0 = gear(server);
		Object[] cg0 = clientGear(context);
		int[] before = context.computeOnClient((MinecraftClient c) -> new int[] {CaravanAnim.stepsPlayed, CaravanRenderer.bubblesDrawn,
				CaravanGearHud.framesDrawn, CaravanAnim.reactionSounds});
		check.accept(g0 == CaravanGears.STOP, "caravanes: at a standstill when boarded (step " + g0 + ")");
		tapForward(context, 1, 6);
		int g1 = gear(server);
		Object[] cg1 = clientGear(context);
		check.accept(g1 == CaravanGears.SLOW, "caravanes: a tap on Forward goes up to the slow step (step " + g1 + ", " + reaction(server) + ")");
		check.accept(Integer.valueOf(CaravanGears.SLOW).equals(cg1[0]) && (Integer) cg1[1] > (Integer) cg0[1],
				"caravanes: the client sees the change of step (step " + cg1[0] + ", changes seen " + cg0[1] + " -> " + cg1[1] + ")");
		tapForward(context, 1, 2);
		int g2 = gear(server);
		check.accept(g2 == CaravanGears.MEDIUM, "caravanes: a second tap goes up to the medium step (step " + g2 + ")");
		// the driver's words over his head, the horse's answer, the sounds of the change
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		context.waitTicks(4);
		shot.accept("caravanes_6_bulle");
		Object[] talk = context.computeOnClient((MinecraftClient c) -> new Object[] {CaravanRenderer.bubblesDrawn, String.valueOf(CaravanRenderer.lastBubble),
				String.join(" ", CaravanSoundsOnce.RECENT), CaravanSoundsOnce.missing, CaravanAnim.reactionSounds});
		Object[] cg2 = clientGear(context);
		log.accept("caravanes: sounds heard: " + talk[2] + " (missing events " + talk[3] + ")");
		check.accept((Integer) talk[0] > before[1] && ((String) talk[1]).startsWith("medievalships.caravane.cocher.vers2"),
				"caravanes: the driver's words in a bubble over his head (" + talk[1] + ")");
		check.accept(!"-".equals(cg2[2]), "caravanes: the horse reacts to the change of step (" + cg2[2] + ")");
		check.accept((Integer) talk[4] >= before[3] + 2 && ((String) talk[2]).contains("vehicle.driver."),
				"caravanes: the driver's click and reins heard at each change (" + talk[4] + " changes heard)");
		// the steps' horseshoes on the driver's HUD
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		context.waitTicks(4);
		shot.accept("caravanes_7_hud");
		int[] hud = context.computeOnClient((MinecraftClient c) -> new int[] {CaravanGearHud.framesDrawn, CaravanGearHud.lastShown});
		check.accept(hud[0] > before[2] && hud[1] == CaravanGears.MEDIUM, "caravanes: the step's horseshoes on the driver's HUD (" + hud[1] + ")");
		context.waitTicks(66);
		double[] s1 = state(server);
		double fx = -Math.sin(Math.toRadians(s0[4])), fz = Math.cos(Math.toRadians(s0[4]));
		double along = (s1[1] - s0[1]) * fx + (s1[3] - s0[3]) * fz, across = Math.abs((s1[1] - s0[1]) * fz - (s1[3] - s0[3]) * fx);
		check.accept(along > 6 && across < 1.5, "caravanes: forward at the driver's taps (" + f(along) + " blocks ahead, " + f(across) + " aside)");
		check.accept(Math.abs(s1[2] - Y) < 0.01, "caravanes: it stays on the flat ground (y " + f(s1[2]) + ")");
		check.accept(s1[6] > 0.12 && s1[6] <= 0.2, "caravanes: keeps the medium step without the key held (" + f(s1[6]) + " b/t)");
		check.accept(s1[11] >= 1 && s1[8] == CaravanSpec.DRIVER, "caravanes: driver and passenger aboard under way");
		int steps = context.computeOnClient((MinecraftClient c) -> CaravanAnim.stepsPlayed);
		check.accept(steps > before[0] + 8, "caravanes: each hoof's landing plays its step (" + (steps - before[0]) + " steps)");
		cr = clientRide(context);
		double lag = Math.hypot((Double) cr[2] - s1[1], (Double) cr[3] - s1[3]);
		check.accept(lag < 1.5, "caravanes: the client follows the server's caravan (" + f(lag) + " blocks apart)");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
		context.waitTicks(4);
		shot.accept("caravanes_2_en_route");
		context.getInput().holdKey(o -> o.leftKey);
		double maxArt = 0;
		for (int t = 0; t < 50; t++) {
			context.waitTick();
			double[] q = state(server);
			maxArt = Math.max(maxArt, Math.abs(ShipPose.wrapDegrees(q[5] - q[4])));
		}
		double[] s2 = state(server);
		shot.accept("caravanes_3_virage");
		context.getInput().releaseKey(o -> o.leftKey);
		double turned = ShipPose.wrapDegrees(s2[4] - s1[4]);
		check.accept(turned < -20, "caravanes: the left key turns it left (" + f(turned) + " degrees)");
		check.accept(maxArt <= 35.5, "caravanes: the hitch's angle stays within 35 degrees (" + f(maxArt) + ")");
		// two taps on Back: down a step, then stopped
		tapBack(context, 1, 4);
		int gDown = gear(server);
		String rDown = reaction(server);
		tapBack(context, 1, 50);
		double[] s3 = state(server);
		int gStop = gear(server);
		check.accept(gDown == CaravanGears.SLOW && "DOWN".equals(rDown), "caravanes: a tap on Back goes down a step (step " + gDown + ", " + rDown + ")");
		check.accept(gStop == CaravanGears.STOP && Math.abs(s3[6]) < 0.08, "caravanes: a second tap stops it (step " + gStop + ", " + f(s3[6]) + " b/t)");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		// Back held at a standstill backs up as long as it is held
		context.getInput().holdKey(o -> o.backKey);
		context.waitTicks(30);
		int gBack = gear(server);
		double backing = state(server)[6];
		context.getInput().releaseKey(o -> o.backKey);
		context.waitTicks(8);
		int gReleased = gear(server);
		check.accept(gBack == CaravanGears.REVERSE && backing < -0.005, "caravanes: Back held at a standstill backs it up (step " + gBack + ", "
				+ f(backing) + " b/t)");
		check.accept(gReleased == CaravanGears.STOP, "caravanes: Back released, it stops backing up (step " + gReleased + ")");
		// the setting "maintenir": the former driving, the key held (the step shown follows the speed)
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.gearMode = CaravanGears.Mode.MAINTENIR.id;
			return null;
		});
		context.getInput().holdKey(o -> o.forwardKey);
		context.waitTicks(40);
		double held = state(server)[6];
		int gHeld = gear(server);
		context.getInput().releaseKey(o -> o.forwardKey);
		context.getInput().holdKey(o -> o.backKey);
		context.waitTicks(30);
		context.getInput().releaseKey(o -> o.backKey);
		context.waitTicks(10);
		double after = state(server)[6];
		server.computeOnServer(srv -> {
			ConfigManager.server().caravanes.gearMode = CaravanGears.Mode.PALIERS.id;
			return null;
		});
		check.accept(held > 0.05 && gHeld >= CaravanGears.SLOW && Math.abs(after) < 0.06, "caravanes: mode \"maintenir\": Forward held drives, Back held brakes ("
				+ f(held) + " b/t at step " + gHeld + ", then " + f(after) + ")");
		context.waitTicks(20);

		// ---- dismissed with its driver and passenger aboard: both put beside, nothing left, nothing dropped
		REASONS.clear();
		r = command(server, "execute as @p run caravane renvoyer");
		context.waitTicks(15);
		st = standing(server);
		left = leftovers(server);
		seenAfter = clientCaravans(context);
		check.accept(Integer.valueOf(1).equals(r[0]), "caravanes: /caravane renvoyer for oneself (" + r[0] + " " + r[1] + ")");
		check.accept(st[0] && st[1], "caravanes: dismissed, the driver and the passenger stand free beside it (" + st[0] + ", " + st[1] + ")");
		check.accept(left[0] == 0 && seenAfter[0] == 0 && left[1] == 0, "caravanes: horse and caravan gone together, nothing dropped (server " + left[0]
				+ ", client " + seenAfter[0] + ", items " + left[1] + ")");
		check.accept(REASONS.contains("renvoi"), "caravanes: CaravanApi.DISMISSED heard it (" + REASONS + ")");
		server.runCommand("kill @e[type=minecraft:villager,tag=caravane_test]");

		// ---- up a hill path (one block every three) with the real keys
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d stone", HILL_X - 4, Y, Z, HILL_X + 4, Y, Z + 60));
		for (int k = 1; k < 4; k++) {
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d stone", HILL_X - 4, Y + k, Z + 3 * k, HILL_X + 4, Y + k, Z + 60));
		}
		Object[] hill = server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.GUERRIER, srv.getOverworld(), new Vec3d(HILL_X + 0.5, Y, Z - 14.5), 0f);
			return new Object[] {c != null, c != null && CaravanApi.board(c, player(srv))};
		});
		check.accept(Boolean.TRUE.equals(hill[0]) && Boolean.TRUE.equals(hill[1]), "caravanes: CaravanApi.summon at a place and CaravanApi.board ("
				+ hill[0] + ", " + hill[1] + ")");
		context.waitTicks(5);
		double climb = new CaravanMotion.Params().climbRate;
		double last = state(server)[2], maxStep = 0;
		// three quick taps: straight to the gallop from a standstill, the horse rears a little (there is room above it)
		String[] fast = context.computeOnClient((MinecraftClient c) -> new String[] {String.valueOf(CaravanAnim.reactionsSeen)});
		tapForward(context, 3, 2);
		String rear = reaction(server);
		int gFast = gear(server);
		Object[] cgFast = clientGear(context);
		log.accept("caravanes: straight to the gallop: reaction " + rear + ", the horse played " + cgFast[2] + " (reactions seen before: " + fast[0] + ")");
		check.accept(gFast == CaravanGears.FAST && ("REAR".equals(rear) || "UP".equals(rear)), "caravanes: three taps up to the fast step (step "
				+ gFast + ", " + rear + ")");
		for (int t = 0; t < 200; t++) {
			context.waitTick();
			double y = state(server)[2];
			maxStep = Math.max(maxStep, y - last);
			last = y;
			if (t == 120) {
				context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.THIRD_PERSON_BACK));
			}
			if (t == 125) {
				shot.accept("caravanes_4_cote");
			}
		}
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		double[] h1 = state(server);
		check.accept(h1[2] >= Y + 4 - 0.01 && h1[3] > Z + 11, "caravanes: up the hill path onto the top (y " + f(h1[2]) + ", z " + f(h1[3]) + ")");
		check.accept(maxStep <= climb + 0.02, "caravanes: climbing without a jump (largest rise " + f(maxStep) + " per tick)");
		tapBack(context, 3, 3);
		context.waitTicks(40);

		// ---- stopped by a wall: a new summoning replaces the old one, the horse stays out of the wall, nothing broken
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d stone", WALL_X - 7, Y, WALL_Z, WALL_X + 7, Y + 3, WALL_Z));
		REASONS.clear();
		Object[] wall = server.computeOnServer(srv -> {
			CaravanEntity old = active(srv);
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.DRUIDE, srv.getOverworld(), new Vec3d(WALL_X + 0.5, Y, Z - 14.5), 0f);
			boolean boarded = c != null && CaravanApi.board(c, player(srv));
			return new Object[] {c != null, boarded, old != null && old.isRemoved(), CaravanManager.all().size()};
		});
		check.accept(Boolean.TRUE.equals(wall[0]) && Boolean.TRUE.equals(wall[1]), "caravanes: summoned in front of the wall and boarded");
		check.accept(Boolean.TRUE.equals(wall[2]) && Integer.valueOf(1).equals(wall[3]) && REASONS.contains("remplacee"),
				"caravanes: a new summoning dismisses the previous one (" + wall[2] + ", " + wall[3] + " active, " + REASONS + ")");
		context.waitTicks(5);
		tapForward(context, 3, 2);
		context.waitTicks(144);
		double[] w0 = state(server);
		context.waitTicks(10);
		double[] w1 = state(server);
		tapBack(context, 3, 2);
		boolean intact = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			for (int x = WALL_X - 7; x <= WALL_X + 7; x++) {
				for (int y = Y; y <= Y + 3; y++) {
					if (!w.getBlockState(new BlockPos(x, y, WALL_Z)).isOf(Blocks.STONE)) {
						return false;
					}
				}
			}
			return true;
		});
		check.accept(Math.abs(w1[3] - w0[3]) < 0.02 && w1[3] > Z - 10, "caravanes: driven into the wall it stops against it (z " + f(w0[3]) + " -> "
				+ f(w1[3]) + ")");
		check.accept(w1[9] <= WALL_Z + 0.05 && w1[9] > WALL_Z - 3, "caravanes: the horse's head stays out of the wall (front at z " + f(w1[9])
				+ ", wall at " + WALL_Z + ")");
		check.accept(intact, "caravanes: the wall is intact (no block broken)");
		shot.accept("caravanes_5_mur");

		// ---- Shift steps down, then Shift + right click with the item dismisses it
		context.getInput().holdKey(o -> o.sneakKey);
		context.waitTicks(8);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(8);
		context.getInput().releaseKey(o -> o.sneakKey);
		context.waitTicks(10);
		s = state(server);
		left = leftovers(server);
		check.accept(s[0] == 0 && left[0] == 0, "caravanes: Shift + right click with the item dismisses it (" + left[0] + " left)");

		// ---- invulnerable, /kill removes it, nothing dropped
		REASONS.clear();
		Object[] hurt = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			ServerPlayerEntity p = player(srv);
			CaravanEntity c = CaravanApi.summon(p, CaravanType.CHASSEUR_DRAGONS, w, new Vec3d(X + 30.5, Y, Z + 30.5), 90f);
			if (c == null) {
				return new Object[] {false, false};
			}
			boolean damaged = c.damage(w, w.getDamageSources().playerAttack(p), 1000f);
			damaged |= c.damage(w, w.getDamageSources().generic(), 1000f);
			return new Object[] {true, !damaged && c.isAlive()};
		});
		check.accept(Boolean.TRUE.equals(hurt[0]) && Boolean.TRUE.equals(hurt[1]), "caravanes: invulnerable to blows (" + hurt[0] + ", " + hurt[1] + ")");
		server.runCommand("kill @e[type=medievalships:caravane_chasseur_dragons]");
		context.waitTicks(10);
		left = leftovers(server);
		check.accept(left[0] == 0 && left[1] == 0 && REASONS.contains("kill"), "caravanes: /kill removes it, nothing dropped (" + left[0] + ", "
				+ left[1] + " items, " + REASONS + ")");

		// ---- the owner's disconnection (the server's hook, as the real disconnection calls it): dismissed, passenger beside
		REASONS.clear();
		Object[] gone = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			ServerPlayerEntity p = player(srv);
			CaravanEntity c = CaravanApi.summon(p, CaravanType.INDUSTRIELLE, w, new Vec3d(X + 0.5, Y, Z + 30.5), 180f);
			VillagerEntity v = EntityType.VILLAGER.create(w, SpawnReason.COMMAND);
			if (c == null || v == null) {
				return new Object[] {false, false, false};
			}
			v.setAiDisabled(true);
			v.addCommandTag("caravane_test");
			v.refreshPositionAndAngles(c.getX() + 3, c.getY(), c.getZ(), 0, 0);
			w.spawnEntity(v);
			v.startRiding(c);
			boolean aboard = v.getVehicle() == c;
			CaravanManager.onDisconnect(p);
			return new Object[] {aboard, c.isRemoved() && CaravanApi.active(p) == null, !v.hasVehicle() && v.isAlive()};
		});
		context.waitTicks(10);
		left = leftovers(server);
		check.accept(Boolean.TRUE.equals(gone[0]) && Boolean.TRUE.equals(gone[1]) && REASONS.contains("deconnexion"),
				"caravanes: the owner's disconnection dismisses his caravan (" + gone[0] + ", " + gone[1] + ", " + REASONS + ")");
		check.accept(Boolean.TRUE.equals(gone[2]) && left[0] == 0, "caravanes: its passenger is put down, nothing left (" + gone[2] + ", " + left[0] + ")");
		server.runCommand("kill @e[type=minecraft:villager,tag=caravane_test]");

		// ---- the API's list (/caravane autoriser for a player who is not there)
		Object[] auth = server.computeOnServer(srv -> {
			UUID owner = player(srv).getUuid(), other = UUID.nameUUIDFromBytes("caravane-testeur".getBytes(java.nio.charset.StandardCharsets.UTF_8));
			boolean a = CaravanApi.authorize(srv, owner, other, "Testeur");
			boolean listed = CaravanData.get(srv).isAuthorized(owner, other);
			boolean r1 = CaravanApi.revoke(srv, owner, other);
			boolean r2 = CaravanApi.revoke(srv, owner, other);
			return new Object[] {a, listed, r1, !r2 && !CaravanData.get(srv).isAuthorized(owner, other)};
		});
		check.accept(Boolean.TRUE.equals(auth[0]) && Boolean.TRUE.equals(auth[1]) && Boolean.TRUE.equals(auth[2]) && Boolean.TRUE.equals(auth[3]),
				"caravanes: CaravanApi.authorize / revoke keep the owner's list (" + auth[0] + ", " + auth[1] + ", " + auth[2] + ", " + auth[3] + ")");

		// ---- the attachments, drawn from the game's registries (the gametest's descriptor), and a lantern at night
		Object[] ids = context.computeOnClient((MinecraftClient c) -> {
			List<String> missing = new ArrayList<>();
			for (String id : CaravanAttachments.VANILLA_IDS) {
				if (!CaravanAttachments.exists(id)) {
					missing.add(id);
				}
			}
			net.minecraft.util.Identifier chain = net.minecraft.util.Identifier.of("minecraft", "chain");
			return new Object[] {missing, net.minecraft.registry.Registries.BLOCK.containsId(chain), CaravanAttachments.exists("minecraft:chain")};
		});
		log.accept("caravanes: minecraft:chain in this game's registry: " + ids[1] + " (followed to minecraft:iron_chain: " + ids[2] + ")");
		check.accept(((List<?>) ids[0]).isEmpty(), "caravanes: every vanilla piece of the documentation exists by its 1.21.11 id (missing " + ids[0] + ")");
		check.accept(Boolean.TRUE.equals(ids[2]), "caravanes: the former id minecraft:chain still finds the chain");
		List<String> warnings = new ArrayList<>();
		List<CaravanSpec.Attachment> pieces = testPieces(warnings);
		check.accept(pieces.size() == 5 && warnings.isEmpty(), "caravanes: the gametest's attachments are read (" + pieces.size() + ", " + warnings + ")");
		boolean farmers = FabricLoader.getInstance().isModLoaded("farmersdelight");
		int[] drawnBefore = context.computeOnClient((MinecraftClient c) -> {
			CaravanAttachments.testOverride = pieces;
			CaravanAttachments.clear();
			c.options.hudHidden = true;
			return new int[] {CaravanAttachments.drawn, CaravanAttachments.halos};
		});
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 18000");
		double[] eye = server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(X + 0.5, Y, Z + 40.5), 0f);
			if (c == null) {
				return null;
			}
			ShipPose p = c.pose();
			double[] e = p.toWorld(4.5, 0, 6.5), t = p.toWorld(1.3, 2.4, 2.9);
			return new double[] {e[0], c.getY() + 1.62, e[2], t[0], c.getY() + 2.4, t[2]};
		});
		check.accept(eye != null, "caravanes: a royal caravan for the attachments");
		if (eye != null) {
			JungleGameTest.look(server, eye[0], eye[1], eye[2], eye[3], eye[4], eye[5]);
		}
		context.waitTicks(40);
		shot.accept("caravanes_8_lanterne_nuit");
		Object[] att = context.computeOnClient((MinecraftClient c) -> new Object[] {CaravanAttachments.resolvedCount, CaravanAttachments.fallbackCount,
				CaravanAttachments.noneCount, CaravanAttachments.drawn, CaravanAttachments.halos});
		int wantMod = 2 + (farmers ? 1 : 0), wantFallback = farmers ? 1 : 2;
		check.accept(Integer.valueOf(wantMod).equals(att[0]) && Integer.valueOf(wantFallback).equals(att[1]) && Integer.valueOf(1).equals(att[2]),
				"caravanes: attachments as this game has them: " + att[0] + " themselves, " + att[1] + " by their fallback, " + att[2]
						+ " not at all (Farmer's Delight " + (farmers ? "present" : "absent") + ")");
		check.accept((Integer) att[3] > drawnBefore[0] && (Integer) att[4] > drawnBefore[1], "caravanes: the attachments and their lights' halos are drawn ("
				+ ((Integer) att[3] - drawnBefore[0]) + " pieces, " + ((Integer) att[4] - drawnBefore[1]) + " halos)");
		context.runOnClient((MinecraftClient c) -> {
			CaravanAttachments.testOverride = null;
			CaravanAttachments.clear();
			c.options.hudHidden = false;
		});
		server.runCommand("time set 6000");

		// ---- 1.43.0: the trunk, the rear door, the camera, the roads
		CaravanTrunkGameTest.run(context, server, check, log, shot, X, Z);

		// ---- 1.44.0: the spurs, the roads followed
		CaravanDriveGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.44.0: solid (flank, roof, stepping down, shoved aside), the camera turned by the mouse, the sway
		CaravanSolidGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.44.0: the whistle, the coat, the rain, the driver's tunes and words (team Z2)
		CaravanAmbianceGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.46.0: life aboard and the weather: words in context, lanterns at dusk, snow, wet, mud, the whistle's hand (team C)
		CaravanLifeGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.48.1 (team F): the lanterns lit by themselves in every case, and their light blocks really lighting the ground
		CaravanLanternLightGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.46.0: the companion horse: its meals, the stroke, its name, the bond's hearts and bonuses, its fears (team A)
		CaravanBondGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.47.0 (team C): the dyed canvas, the horse's finery, the travel journal and the advancements
		CaravanFineryGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.48.0 (team C): the horse's bardings: chosen by /caravane armure, their cloth at full speed, with the finery, the ten in a row
		CaravanArmorGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.48.1 (team E): the driver's complete airs: started on a trip, attached to him, stopped at a step, getting down, dismissed, urgent words
		CaravanAirsGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.48.1 (team D): the roof's borders driven at the walk, the gallop and in a turn; the driver's gaze
		CaravanToileGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.45.0: what the caravans cost, drawn as 1.44.0 and as 1.45.0 (team P)
		CaravanPerfGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.46.0: slopes, fords, ruts, arrows (team B, the ground; a strip of its own beside the platform)
		CaravanTerrainGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.47.0: the horse knows the way: destination, assisted driving, fork, "suis-moi", compass (team A; a strip west of the platform)
		CaravanRouteGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.47.0: beasts tied behind, creatures aboard, village life (team B; a strip of its own beside the platform)
		CaravanCargoGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.48.0 (team A): the looks of caravans 1 to 5, four captures each under the same angles
		CaravanLooksAGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.48.0 (team B): the looks of the caravans 6 to 10, five views of each (a strip of its own south of the terrain's)
		CaravanLooksBGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.49.0 (équipe B): the camp (bivouac): the horse on its lead, the awning, the fire and its cooking, the night, all folded
		CaravanBivouacGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.49.2 (équipe B): the furnished camp: its pieces, solid, clicked, the horse's hay and trough, the lantern, the cot, the themes
		CaravanCampFurnitureGameTest.run(context, server, check, log, shot, X, Z);
		// ---- 1.49.0 (équipe A): the patina: mud, dust, snow, the traces, the wash, the breath (a strip of its own south of the platform)
		CaravanPatinaGameTest.run(context, server, check, log, shot, X, Z);

		// ---- clean up for the next scenarios
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(player(srv).getUuid(), "renvoi");
			return null;
		});
		server.runCommand("ride @p dismount");
		server.runCommand("clear @a");
		server.runCommand("effect clear @a");
		server.runCommand("gamemode creative @a");
		server.runCommand("kill @e[type=minecraft:item]");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 32, Z - 32, X + 92, Z + 72));
		log.accept("caravanes: done");
	}
}
