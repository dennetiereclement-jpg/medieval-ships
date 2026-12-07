package fr.medievalships.test;

import java.nio.charset.StandardCharsets;
import java.util.Locale;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import com.mojang.authlib.GameProfile;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.entity.FakePlayer;

import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.gui.screen.ingame.GenericContainerScreen;
import net.minecraft.client.option.Perspective;
import net.minecraft.component.DataComponentTypes;
import net.minecraft.entity.Entity;
import net.minecraft.entity.ItemEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.Registries;
import net.minecraft.screen.GenericContainerScreenHandler;
import net.minecraft.screen.slot.SlotActionType;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanData;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanTerrain;
import fr.medievalships.caravan.CaravanTrunk;
import fr.medievalships.client.caravan.CaravanGearHud;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.CaravanRig;
import fr.medievalships.client.render.CaravanModels;
import fr.medievalships.client.vehicle.VehicleCamera;
import fr.medievalships.core.PilotCameraRig;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCamera;
import fr.medievalships.core.caravan.CaravanType;

/**
 * In-game checks of the caravans' 1.43.0 (part of the scenario {@code caravanes}, solo and dedicated server, on its
 * platform): the pilot camera looks from a driver's angle with the road ahead over the roof; the inventory key aboard opens the owner's trunk; Shift + right
 * click on foot opens it (the vanilla chest screen, its title); an item put in through the screen and another by the API are
 * seen at once; the rear door is open while it is; a player who may not board cannot open it (nor use it once far or
 * struck off the list); the screen closes when the caravan is dismissed, the stack on the cursor going back to the player,
 * nothing dropped; the items survive the dismissal and a new summoning (another caravan of the same owner) and the save;
 * the door opens for the owner behind a stopped caravan and for a passenger taking a seat inside; the view from a seat
 * inside; the speed on a path, on grass and in sand, the ground's sign on the HUD. Called from {@link CaravanGameTest}.
 */
final class CaravanTrunkGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;

	private CaravanTrunkGameTest() {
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

	private static String describe(ItemStack s) {
		return s.isEmpty() ? "vide" : Registries.ITEM.getId(s.getItem()).getPath() + "x" + s.getCount();
	}

	/** The client's screen: {the trunk's chest screen open, its title (or the screen's class), slot 0, slot 5, rows}. */
	private static Object[] clientScreen(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> {
			if (c.currentScreen instanceof GenericContainerScreen g) {
				GenericContainerScreenHandler h = g.getScreenHandler();
				return new Object[] {true, g.getTitle().getString(), describe(h.getSlot(0).getStack()), describe(h.getSlot(5).getStack()), h.getRows()};
			}
			return new Object[] {false, c.currentScreen == null ? "aucun" : c.currentScreen.getClass().getSimpleName(), "-", "-", 0};
		});
	}

	/** On the server: {the player has this caravan's trunk open, its viewers, its door open, the trunk's slot 0}. */
	private static Object[] serverTrunk(TestServerContext server) {
		return server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			CaravanEntity c = active(srv);
			boolean open = c != null && p.currentScreenHandler instanceof CaravanTrunk.Handler h && h.caravan() == c;
			return new Object[] {open, c == null ? -1 : c.trunkViewers(), c != null && c.doorOpen(), describe(CaravanApi.trunk(srv, p.getUuid()).getStack(0))};
		});
	}

	private static void closeScreen(ClientGameTestContext context) {
		context.runOnClient((MinecraftClient c) -> {
			if (c.player != null && c.currentScreen != null) {
				c.player.closeHandledScreen();
			}
		});
	}

	/** The player's caravan's network id (the same on the client), -1 when none. */
	private static int caravanId(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? -1 : c.getId();
		});
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final double cx = x0 + 10.5, cz = z0 - 18.5;
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("clear @a");
		server.runCommand("kill @e[type=minecraft:item]");
		boolean[] tags = server.computeOnServer(srv -> new boolean[] {Blocks.DIRT_PATH.getDefaultState().isIn(CaravanTerrain.ROADS),
				Blocks.OAK_PLANKS.getDefaultState().isIn(CaravanTerrain.ROADS), Blocks.SAND.getDefaultState().isIn(CaravanTerrain.SLOW),
				Blocks.GRASS_BLOCK.getDefaultState().isIn(CaravanTerrain.ROADS) || Blocks.GRASS_BLOCK.getDefaultState().isIn(CaravanTerrain.SLOW)});
		check.accept(tags[0] && tags[1] && tags[2] && !tags[3], "caravanes 1.43: the block tags caravan_routes / caravan_lent are loaded (path "
				+ tags[0] + ", planks " + tags[1] + ", sand " + tags[2] + ", grass in one " + tags[3] + ")");

		// ---- the pilot camera: from a driver's angle, the royal caravan (the tallest) close, the road ahead over its roof
		boolean boarded = server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
			return c != null && CaravanApi.board(c, player(srv));
		});
		check.accept(boarded, "caravanes 1.43: a royal caravan summoned and boarded by its owner");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		context.waitTicks(50);
		int id = caravanId(server);
		Object[] cam = context.computeOnClient((MinecraftClient c) -> {
			VehicleCamera.Snapshot sn = VehicleCamera.snapshot();
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			PilotCameraRig.Pose p = sn.pose();
			if (!(e instanceof CaravanEntity ce) || p == null) {
				return new Object[] {String.valueOf(sn.phase()), 0.0, 0.0, -99.0, 99.0, 0.0, 9.0, 0.0};
			}
			double[] l = ce.pose(1f).toLocal(p.x(), p.y(), p.z());
			Vec3d focus = ce.cameraFocus(1f);
			double radius = focus.distanceTo(new Vec3d(p.x(), p.y(), p.z()));
			double fov = c.options.getFov().getValue();
			double aspect = c.getWindow().getFramebufferHeight() > 0 ? (double) c.getWindow().getFramebufferWidth() / c.getWindow().getFramebufferHeight()
					: 16 / 9.0;
			double roadY = CaravanCamera.screenY(l[2], l[1], p.pitch(), fov, CaravanCamera.road(ce.spec()));
			double share = CaravanCamera.widthShare(ce.spec(), CaravanCamera.of(ce.spec()), radius, fov, aspect);
			return new Object[] {String.valueOf(sn.phase()), l[2], l[1], CaravanCamera.clearance(ce.spec(), l[2], l[1]), p.pitch(), radius, roadY,
					share};
		});
		shot.accept("caravanes_9_camera_cheval");
		double pitch = (Double) cam[4], roadY = (Double) cam[6];
		log.accept("caravanes 1.43: pilot camera " + cam[0] + " at local z " + f((Double) cam[1]) + " y " + f((Double) cam[2]) + ", " + f(pitch)
				+ "° above the horizon, " + f((Double) cam[5]) + " blocks from its focus, the caravan " + Math.round(100 * (Double) cam[7])
				+ "% of the screen's width, the road 8 blocks ahead of the horse at screen height " + f(roadY) + ", " + f((Double) cam[3]) + " over the roof");
		check.accept("ACTIVE".equals(cam[0]) && (Double) cam[1] < -2 && pitch > 20 && pitch <= CaravanCamera.MAX_ELEVATION_DEG + 0.5,
				"caravanes 1.43: the pilot camera looks from a driver's angle (" + cam[0] + ", " + f(pitch) + "° ≤ 32°)");
		check.accept((Double) cam[3] > -0.05 && roadY > -1 && roadY < 1, "caravanes 1.43: the road 8 blocks ahead of the horse shows over the roof (clear by "
				+ f((Double) cam[3]) + ", screen height " + f(roadY) + ")");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);

		// ---- aboard, the inventory key opens the trunk
		context.getInput().pressKey(o -> o.inventoryKey);
		context.waitTicks(10);
		Object[] scr = clientScreen(context);
		Object[] st = serverTrunk(server);
		check.accept(Boolean.TRUE.equals(scr[0]) && Boolean.TRUE.equals(st[0]), "caravanes 1.43: E aboard opens the trunk (client " + scr[0] + " « " + scr[1]
				+ " », server " + st[0] + ")");
		check.accept(Integer.valueOf(CaravanApi.trunkSize() / 9).equals(scr[4]), "caravanes 1.43: the trunk has caravanes.trunkRows rows (" + scr[4] + ")");
		closeScreen(context);
		context.waitTicks(5);
		st = serverTrunk(server);
		check.accept(Boolean.FALSE.equals(st[0]) && Integer.valueOf(0).equals(st[1]), "caravanes 1.43: closed, nobody has it open (" + st[1] + ")");

		// ---- on foot, Shift + right click on the caravan opens it: the chest screen, its title, the door open
		context.getInput().holdKey(o -> o.sneakKey);
		context.waitTicks(6);
		context.getInput().releaseKey(o -> o.sneakKey);
		context.waitTicks(6);
		double[] side = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] b = c.spec().bodyBounds();
			ShipPose p = c.pose();
			double mz = (b[2] + b[5]) / 2;
			double[] eye = p.toWorld(b[3] + 2.0, 0, mz), target = p.toWorld(b[3] - 0.2, 0, mz);
			return new double[] {eye[0], c.getY() + 1.62, eye[2], target[0], c.getY() + 1.0, target[2]};
		});
		context.getInput().holdKey(o -> o.sneakKey);
		JungleGameTest.look(server, side[0], side[1], side[2], side[3], side[4], side[5]);
		context.waitTicks(15);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(15);
		context.getInput().releaseKey(o -> o.sneakKey);
		context.waitTicks(5);
		scr = clientScreen(context);
		st = serverTrunk(server);
		String title = String.valueOf(scr[1]);
		check.accept(Boolean.TRUE.equals(scr[0]) && Boolean.TRUE.equals(st[0]), "caravanes 1.43: Shift + right click on the caravan opens its trunk (client "
				+ scr[0] + ", server " + st[0] + ")");
		check.accept((title.startsWith("Malle — ") || title.startsWith("Trunk — ")) && title.length() > 9, "caravanes 1.43: the screen is titled with the caravan's name (« "
				+ title + " »)");
		check.accept(Boolean.TRUE.equals(st[2]), "caravanes 1.43: the rear door is open while the trunk is (server " + st[2] + ")");
		context.waitTicks(15);
		Object[] door = context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(id);
			double open = e instanceof CaravanEntity ce ? ce.doorOpenness(1f) : -1;
			CaravanModels.Body b = CaravanModels.body(CaravanType.ROYALE);
			if (b == null || b.rig().doorCount() == 0) {
				return new Object[] {open, 0, 0.0, 0.0, b == null ? "-" : String.valueOf(b.rig().missingDoors())};
			}
			BbModel.Pose pose = b.model().newPose();
			CaravanRig.State s = new CaravanRig.State();
			s.door = open;
			b.rig().pose(pose, s);
			return new Object[] {open, b.rig().doorCount(), (double) b.rig().doorAngle(pose, 0), b.rig().doorOpenAngle(0), ""};
		});
		check.accept((Double) door[0] > 0.95, "caravanes 1.43: the client swings the door open (" + f((Double) door[0]) + ")");
		if ((Integer) door[1] > 0) {
			check.accept(Math.abs((Double) door[2] - (Double) door[3]) < 1.5, "caravanes 1.43: the door's bone turned to its open angle ("
					+ f((Double) door[2]) + " of " + f((Double) door[3]) + " degrees)");
		} else {
			log.accept("caravanes 1.43: the royal caravan's model has no door bone yet (" + door[4] + "): nothing swings, as it should");
		}

		// ---- an item put in through the screen (the server's handler, shift-click), another by the API: seen at once
		server.runCommand("item replace entity @p hotbar.0 with minecraft:diamond 5");
		context.waitTicks(3);
		ItemStack sword = new ItemStack(Items.DIAMOND_SWORD);
		sword.set(DataComponentTypes.CUSTOM_NAME, Text.literal("Épée de la malle"));
		sword.setDamage(17);
		Object[] put = server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			if (!(p.currentScreenHandler instanceof CaravanTrunk.Handler h)) {
				return new Object[] {false, "-"};
			}
			h.onSlotClick(h.getRows() * 9 + 27, 0, SlotActionType.QUICK_MOVE, p);
			h.sendContentUpdates();
			CaravanApi.trunk(srv, p.getUuid()).setStack(5, new ItemStack(Items.EMERALD, 7));
			CaravanApi.trunk(srv, p.getUuid()).setStack(8, sword.copy());
			return new Object[] {true, describe(CaravanApi.trunk(srv, p.getUuid()).getStack(0)), p.getInventory().count(Items.DIAMOND)};
		});
		context.waitTicks(6);
		scr = clientScreen(context);
		check.accept(Boolean.TRUE.equals(put[0]) && "diamondx5".equals(put[1]) && Integer.valueOf(0).equals(put[2]),
				"caravanes 1.43: five diamonds moved into the trunk through its screen (" + put[1] + ", " + put[2] + " left in the inventory)");
		check.accept("diamondx5".equals(scr[2]) && "emeraldx7".equals(scr[3]), "caravanes 1.43: the screen shows them at once, and what the API put ("
				+ scr[2] + ", " + scr[3] + ")");
		shot.accept("caravanes_12_malle");
		closeScreen(context);
		context.waitTicks(10);
		st = serverTrunk(server);
		check.accept(Boolean.FALSE.equals(st[0]) && Boolean.FALSE.equals(st[2]), "caravanes 1.43: closed, the door closes again (open " + st[0] + ", door "
				+ st[2] + ")");

		// ---- a player who may not board may not open it; nor use it far away, nor once struck off the list
		Object[] intruder = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			CaravanEntity c = active(srv);
			UUID owner = player(srv).getUuid();
			FakePlayer fake = FakePlayer.get(w, new GameProfile(UUID.nameUUIDFromBytes("caravane-intrus".getBytes(StandardCharsets.UTF_8)), "Intrus"));
			double[] b = c.spec().bodyBounds();
			double[] near = c.pose().toWorld(0, 0, b[2] - 1.5);
			fake.refreshPositionAndAngles(near[0], c.getY(), near[2], 0, 0);
			fake.setSneaking(true);
			fake.setStackInHand(Hand.MAIN_HAND, ItemStack.EMPTY);
			ActionResult res = c.interact(fake, Hand.MAIN_HAND);
			boolean refused = !res.isAccepted() && !(fake.currentScreenHandler instanceof CaravanTrunk.Handler);
			boolean before = CaravanApi.mayUseTrunk(c, fake);
			CaravanApi.authorize(srv, owner, fake.getUuid(), "Intrus");
			boolean listed = CaravanApi.mayUseTrunk(c, fake);
			fake.refreshPositionAndAngles(near[0], c.getY(), near[2] - 12, 0, 0);
			boolean far = CaravanApi.mayUseTrunk(c, fake);
			fake.refreshPositionAndAngles(near[0], c.getY(), near[2], 0, 0);
			CaravanApi.revoke(srv, owner, fake.getUuid());
			boolean revoked = CaravanApi.mayUseTrunk(c, fake);
			return new Object[] {String.valueOf(res), refused, before, listed, far, revoked};
		});
		check.accept(Boolean.TRUE.equals(intruder[1]) && Boolean.FALSE.equals(intruder[2]), "caravanes 1.43: a player not allowed aboard cannot open the trunk ("
				+ intruder[0] + ")");
		check.accept(Boolean.TRUE.equals(intruder[3]) && Boolean.FALSE.equals(intruder[4]) && Boolean.FALSE.equals(intruder[5]),
				"caravanes 1.43: listed by the owner he may, not from 13 blocks away, nor once struck off (" + intruder[3] + ", " + intruder[4] + ", "
						+ intruder[5] + ")");

		// ---- the screen closes when the caravan is dismissed; the stack on the cursor goes back to the player, nothing dropped
		Object[] reopened = server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			boolean ok = CaravanApi.openTrunk(active(srv), p);
			if (p.currentScreenHandler instanceof CaravanTrunk.Handler h) {
				h.setCursorStack(new ItemStack(Items.APPLE, 3));
			}
			return new Object[] {ok};
		});
		context.waitTicks(5);
		scr = clientScreen(context);
		check.accept(Boolean.TRUE.equals(reopened[0]) && Boolean.TRUE.equals(scr[0]), "caravanes 1.43: CaravanApi.openTrunk opens it (" + scr[0] + ")");
		server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
		context.waitTicks(10);
		Object[] after = server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			ServerWorld w = srv.getOverworld();
			int items = w.getEntitiesByClass(ItemEntity.class, new Box(cx - 30, GROUND - 5, cz - 30, cx + 30, GROUND + 20, cz + 30), e -> true).size();
			return new Object[] {p.currentScreenHandler == p.playerScreenHandler, p.getInventory().count(Items.APPLE), items,
					describe(CaravanApi.trunk(srv, p.getUuid()).getStack(0))};
		});
		scr = clientScreen(context);
		check.accept(Boolean.TRUE.equals(after[0]) && Boolean.FALSE.equals(scr[0]), "caravanes 1.43: dismissed, its trunk's screen closes (server "
				+ after[0] + ", client " + scr[1] + ")");
		check.accept(Integer.valueOf(3).equals(after[1]) && Integer.valueOf(0).equals(after[2]), "caravanes 1.43: the stack held on the cursor goes back into the inventory, nothing dropped ("
				+ after[1] + " apples, " + after[2] + " items on the ground)");

		// ---- the items survive the dismissal and a new summoning (another caravan of his), and the save
		Object[] kept = server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			UUID o = p.getUuid();
			CaravanEntity g = CaravanApi.summon(p, CaravanType.GUERRIER, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
			CaravanData back = CaravanData.copyOf(srv, CaravanData.get(srv));
			ItemStack s0 = back.trunk(o).getStack(0), s5 = back.trunk(o).getStack(5), s8 = back.trunk(o).getStack(8);
			return new Object[] {g != null, describe(CaravanApi.trunk(srv, o).getStack(0)), describe(s0) + " " + describe(s5),
					ItemStack.areEqual(s8, sword), s8.getName().getString(), back.unreadable(o).size()};
		});
		check.accept(Boolean.TRUE.equals(kept[0]) && "diamondx5".equals(kept[1]), "caravanes 1.43: the trunk is the owner's: the diamonds are in it after "
				+ "dismissing and summoning another caravan (" + kept[1] + ")");
		check.accept("diamondx5 emeraldx7".equals(kept[2]) && Boolean.TRUE.equals(kept[3]) && Integer.valueOf(0).equals(kept[5]),
				"caravanes 1.43: saved and read back with the world's data, components included (" + kept[2] + ", « " + kept[4] + " » " + kept[3] + ")");
		context.waitTicks(5);
		server.computeOnServer(srv -> CaravanApi.openTrunk(active(srv), player(srv)));
		context.waitTicks(5);
		scr = clientScreen(context);
		check.accept(Boolean.TRUE.equals(scr[0]) && "diamondx5".equals(scr[2]), "caravanes 1.43: opened at the new caravan, the screen shows them (" + scr[2]
				+ ")");
		closeScreen(context);
		context.waitTicks(5);

		// ---- the door opens for the owner behind his stopped caravan, closes when he walks away
		double[] behind = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] b = c.spec().bodyBounds();
			ShipPose p = c.pose();
			double[] eye = p.toWorld(0.6, 0, b[2] - 2.2), target = p.toWorld(0, 0, b[2]);
			return new double[] {eye[0], c.getY() + 1.62, eye[2], target[0], c.getY() + 1.6, target[2]};
		});
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		JungleGameTest.look(server, behind[0], behind[1], behind[2], behind[3], behind[4], behind[5]);
		context.waitTicks(25);
		st = serverTrunk(server);
		shot.accept("caravanes_10_porte_arriere");
		check.accept(Boolean.TRUE.equals(st[2]), "caravanes 1.43: the owner behind his stopped caravan: its door opens (caravanes.autoDoor)");
		JungleGameTest.look(server, behind[0], behind[1], behind[2] - 8, behind[3], behind[4], behind[5]);
		context.waitTicks(12);
		st = serverTrunk(server);
		check.accept(Boolean.FALSE.equals(st[2]), "caravanes 1.43: he walks away: it closes");

		// ---- a seat inside: the door opens a moment for him; the view forward then backward (first person, by day)
		Object[] inside = server.computeOnServer(srv -> {
			CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f);
			boolean seated = c != null && CaravanApi.board(c, player(srv), 1);
			return new Object[] {seated, c == null ? -1 : c.seatOf(player(srv)), c == null ? 0f : c.getYaw()};
		});
		context.waitTicks(3);
		st = serverTrunk(server);
		check.accept(Boolean.TRUE.equals(inside[0]) && Integer.valueOf(1).equals(inside[1]), "caravanes 1.43: CaravanApi.board on a seat inside (seat " + inside[1]
				+ ")");
		check.accept(Boolean.TRUE.equals(st[2]), "caravanes 1.43: the door opens as a passenger takes a seat inside");
		float yaw = (Float) inside[2];
		context.runOnClient((MinecraftClient c) -> {
			c.options.setPerspective(Perspective.FIRST_PERSON);
			c.player.setYaw(yaw);
			c.player.setHeadYaw(yaw);
			c.player.setPitch(8);
		});
		context.waitTicks(40);
		st = serverTrunk(server);
		check.accept(Boolean.FALSE.equals(st[2]), "caravanes 1.43: and closes behind him (1.5 s)");
		shot.accept("caravanes_11_interieur_avant");
		context.runOnClient((MinecraftClient c) -> {
			c.player.setYaw(yaw + 180);
			c.player.setHeadYaw(yaw + 180);
			c.player.setPitch(8);
		});
		context.waitTicks(10);
		shot.accept("caravanes_11_interieur_arriere");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		server.runCommand("ride @p dismount");
		context.waitTicks(5);

		// ---- roads and rough ground: the medium step on a path, on grass, in sand; the ground's sign on the HUD
		String[] blocks = {"dirt_path", "grass_block", "sand"};
		double[] speeds = new double[3];
		int[] signs = new int[3];
		for (int i = 0; i < 3; i++) {
			int lx = x0 + 24 + 12 * i;
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:%s", lx - 4, GROUND, z0 - 30, lx + 4, GROUND, z0 + 40, blocks[i]));
			context.waitTicks(2);
			boolean ok = server.computeOnServer(srv -> {
				CaravanEntity c = CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(lx + 0.5, Y, z0 - 25.5), 0f);
				return c != null && CaravanApi.board(c, player(srv));
			});
			context.waitTicks(10);
			context.getInput().holdKey(o -> o.forwardKey);
			context.waitTicks(2);
			context.getInput().releaseKey(o -> o.forwardKey);
			context.waitTicks(3);
			context.getInput().holdKey(o -> o.forwardKey);
			context.waitTicks(2);
			context.getInput().releaseKey(o -> o.forwardKey);
			context.waitTicks(90);
			double sum = 0;
			for (int t = 0; t < 20; t++) {
				context.waitTick();
				sum += server.computeOnServer(srv -> {
					CaravanEntity c = active(srv);
					return c == null ? 0.0 : c.forwardSpeed();
				});
			}
			speeds[i] = sum / 20;
			signs[i] = context.computeOnClient((MinecraftClient c) -> CaravanGearHud.lastTerrain);
			if (i == 0) {
				shot.accept("caravanes_13_route_hud");
			}
			log.accept("caravanes 1.43: on " + blocks[i] + " (" + ok + "): " + f(speeds[i]) + " b/t, sign " + signs[i]);
			server.computeOnServer(srv -> CaravanApi.dismiss(player(srv)));
			context.waitTicks(5);
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d minecraft:stone", lx - 4, GROUND, z0 - 30, lx + 4, GROUND, z0 + 40));
		}
		check.accept(speeds[0] > speeds[1] * 1.1 && speeds[1] > speeds[2] * 1.2, "caravanes 1.43: faster on a path than on grass, slower in sand ("
				+ f(speeds[0]) + " > " + f(speeds[1]) + " > " + f(speeds[2]) + " b/t)");
		check.accept(Math.abs(speeds[0] / Math.max(1e-6, speeds[1]) - 1.2) < 0.08 && Math.abs(speeds[2] / Math.max(1e-6, speeds[1]) - 0.7) < 0.08,
				"caravanes 1.43: by roadSpeed 1.2 and roughSpeed 0.7 (" + f(speeds[0] / Math.max(1e-6, speeds[1])) + ", "
						+ f(speeds[2] / Math.max(1e-6, speeds[1])) + ")");
		check.accept(signs[0] == 1 && signs[1] == 0 && signs[2] == -1, "caravanes 1.43: the ground's sign on the driver's HUD (path " + signs[0] + ", grass "
				+ signs[1] + ", sand " + signs[2] + ")");
		server.runCommand("clear @a");
		log.accept("caravanes 1.43: done");
	}

	/** After the solo world's restart: the trunk kept what was left in it (the diamonds, the emeralds, the named sword). */
	static void afterRestart(TestServerContext server, BiConsumer<Boolean, String> check) {
		String[] got = server.computeOnServer(srv -> {
			if (srv.getPlayerManager().getPlayerList().isEmpty()) {
				return new String[] {"pas de joueur", ""};
			}
			UUID o = player(srv).getUuid();
			ItemStack sword = CaravanApi.trunk(srv, o).getStack(8);
			return new String[] {describe(CaravanApi.trunk(srv, o).getStack(0)) + " " + describe(CaravanApi.trunk(srv, o).getStack(5)),
					sword.getName().getString() + " " + sword.getDamage()};
		});
		check.accept("diamondx5 emeraldx7".equals(got[0]) && "Épée de la malle 17".equals(got[1]), "caravanes 1.43: the trunk is found again after the world's restart ("
				+ got[0] + ", « " + got[1] + " »)");
	}
}
