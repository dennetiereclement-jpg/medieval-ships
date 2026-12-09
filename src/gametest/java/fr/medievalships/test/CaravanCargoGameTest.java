package fr.medievalships.test;

import java.util.Locale;
import java.util.UUID;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.function.Function;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.GameOptions;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.option.Perspective;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.ItemEntity;
import net.minecraft.entity.SpawnReason;
import net.minecraft.entity.mob.MobEntity;
import net.minecraft.entity.passive.IronGolemEntity;
import net.minecraft.entity.passive.TameableEntity;
import net.minecraft.entity.passive.VillagerEntity;
import net.minecraft.entity.player.PlayerInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanBond;
import fr.medievalships.caravan.CaravanCargo;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.caravan.CaravanGearHud;
import fr.medievalships.client.vehicle.VehicleCamera;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.data.ConfigManager;

/**
 * In-game checks of the beasts, passengers and villages (1.47.0, team B; part of the scenario {@code caravanes}, on a strip
 * of its own beside the platform), in survival with real clicks: a tamed dog held on a leash boards by Shift + right click
 * on the body (its lead given back, sitting on a seat inside, server and client, a capture), a villager too; the owner's
 * Shift + right click on the rear door sets them down at the door; a cow on a leash tied behind by the right click on the
 * body (the lead kept), taken back by a click on it, tied again; the owner drives: the third press of the forward key is
 * refused (the trot), the cow walks behind the rear at its place, the HUD shows it with its padlock (a capture); dismissed
 * with the owner near: the leash back in his hand; dismissed with the owner far: one lead item at the cow's feet (the leads
 * counted at each step: never one lost nor doubled); a villager aboard set down when its owner goes far; a village rolled
 * through (heads turned, children running beside, the golem's flower at five hearts, no child hurt). The events
 * {@code ANIMAL_TIED} and {@code MOB_BOARDED} are listened to. Called from {@link CaravanGameTest}.
 */
final class CaravanCargoGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;
	private static final String TAG = "caravane_147";
	/** What the events told: beasts tied, creatures boarded. */
	private static final int[] EVENTS = new int[2];
	private static int lastSeat = -9;
	@Nullable
	private static UUID lastOwner;
	private static boolean listening;

	private CaravanCargoGameTest() {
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

	private static void listen() {
		if (listening) {
			return;
		}
		listening = true;
		CaravanCargo.ANIMAL_TIED.register((caravan, owner, player, animal) -> {
			EVENTS[0]++;
			lastOwner = owner;
		});
		CaravanCargo.MOB_BOARDED.register((caravan, owner, player, mob, seat) -> {
			EVENTS[1]++;
			lastSeat = seat;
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

	/** The real right click on what the player looks at (sneaking: Maj held around it). */
	private static void use(ClientGameTestContext context, boolean sneak) {
		if (sneak) {
			context.getInput().holdKey(o -> o.sneakKey);
			context.waitTicks(5);
		}
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(8);
		if (sneak) {
			context.getInput().releaseKey(o -> o.sneakKey);
			context.waitTicks(5);
		}
		// a Shift + right click not taken by the beasts opens the trunk, as before: closed again for the next steps
		boolean screen = context.computeOnClient((MinecraftClient c) -> {
			boolean open = c.currentScreen != null;
			if (open && c.player != null) {
				c.player.closeHandledScreen();
			}
			return open;
		});
		if (screen) {
			trunkOpened++;
			context.waitTicks(5);
		}
	}

	/** Shift + right clicks that opened the trunk instead (none expected). */
	private static int trunkOpened;

	/**
	 * The player on foot beside the body's right flank, looking at its middle, right-clicks (sneaking: the look aimed higher,
	 * the eye going down).
	 */
	private static void clickBody(ClientGameTestContext context, TestServerContext server, boolean sneak) {
		double[] e = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] b = c.spec().bodyBounds();
			double mid = (b[2] + b[5]) / 2;
			ShipPose p = c.pose();
			double[] eye = p.toWorld(b[3] + 2.0, 0, mid), t = p.toWorld(b[3] - 0.2, 0, mid);
			return new double[] {eye[0], c.getY() + 1.62, eye[2], t[0], c.getY() + (sneak ? 1.3 : 0.95), t[2]};
		});
		JungleGameTest.look(server, e[0], e[1], e[2], e[3], e[4], e[5]);
		context.waitTicks(12);
		use(context, sneak);
	}

	/** The owner behind the body, looking at its rear door, Shift + right click (the look aimed for the eye gone down). */
	private static void clickDoor(ClientGameTestContext context, TestServerContext server) {
		double[] e = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] b = c.spec().bodyBounds();
			ShipPose p = c.pose();
			double[] eye = p.toWorld(0, 0, b[2] - 2.2), t = p.toWorld(0, 0, b[2]);
			return new double[] {eye[0], c.getY() + 1.62, eye[2], t[0], c.getY() + 1.62, t[2]};
		});
		JungleGameTest.look(server, e[0], e[1], e[2], e[3], e[4], e[5]);
		context.waitTicks(12);
		use(context, true);
	}

	/** The player looks at a mob from 2.5 blocks on the east and right-clicks it at once. */
	private static void clickMob(ClientGameTestContext context, TestServerContext server, UUID id) {
		double[] e = server.computeOnServer(srv -> {
			Entity m = srv.getOverworld().getEntity(id);
			return m == null ? null : new double[] {m.getX() + 2.5, m.getY() + 1.62, m.getZ(), m.getX(), m.getY() + m.getHeight() * 0.6, m.getZ()};
		});
		if (e == null) {
			return;
		}
		JungleGameTest.look(server, e[0], e[1], e[2], e[3], e[4], e[5]);
		context.waitTicks(4);
		use(context, false);
	}

	/** A mob of the test (tagged, kept), summoned on the server; its UUID. */
	private static UUID spawn(TestServerContext server, EntityType<? extends MobEntity> type, double x, double z, boolean ai, boolean baby) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			MobEntity m = type.create(w, SpawnReason.COMMAND);
			if (m == null) {
				return null;
			}
			m.addCommandTag(TAG);
			m.setPersistent();
			m.setAiDisabled(!ai);
			if (baby && m instanceof VillagerEntity v) {
				v.setBreedingAge(-24000);
			}
			m.refreshPositionAndAngles(x, Y, z, 0, 0);
			w.spawnEntity(m);
			return m.getUuid();
		});
	}

	@Nullable
	private static MobEntity mob(MinecraftServer srv, @Nullable UUID id) {
		return id != null && srv.getOverworld().getEntity(id) instanceof MobEntity m ? m : null;
	}

	/** The leads there are: {in the player's inventory, beasts leashed in the strip, lead items lying in the strip}. */
	private static int[] leads(TestServerContext server, Box strip) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			PlayerInventory inv = player(srv).getInventory();
			int held = 0;
			for (int i = 0; i < inv.size(); i++) {
				ItemStack s = inv.getStack(i);
				if (s.isOf(Items.LEAD)) {
					held += s.getCount();
				}
			}
			int leashed = w.getEntitiesByClass(MobEntity.class, strip, m -> m.isAlive() && m.isLeashed()).size();
			int lying = 0;
			for (ItemEntity it : w.getEntitiesByClass(ItemEntity.class, strip, i -> i.getStack().isOf(Items.LEAD))) {
				lying += it.getStack().getCount();
			}
			return new int[] {held, leashed, lying};
		});
	}

	private static int total(int[] l) {
		return l[0] + l[1] + l[2];
	}

	private static String str(int[] l) {
		return l[0] + " held, " + l[1] + " leashed, " + l[2] + " lying";
	}

	private static int[] counts(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? new int[13] : c.cargo().counts();
		});
	}

	/**
	 * A mob in the caravan's frame: {local x, local z, holder is the caravan (1/0), holder is the player (1/0), riding it
	 * (1/0), its seat, sitting pose (1/0), the body's rear z, the body's front z, its distance to its place behind (-1: none)}.
	 */
	private static double[] where(TestServerContext server, UUID id) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			MobEntity m = mob(srv, id);
			if (m == null) {
				return null;
			}
			double lx = 0, lz = 0, rear = 0, front = 0, place = -1;
			int seat = -1;
			if (c != null) {
				double[] l = c.pose().toLocal(m.getX(), m.getY(), m.getZ());
				lx = l[0];
				lz = l[2];
				double[] b = c.spec().bodyBounds();
				rear = b[2];
				front = b[5];
				seat = m.getVehicle() == c ? c.seatOf(m) : -1;
				double[] slot = c.cargo().placeOf(m);
				if (slot != null) {
					place = Math.hypot(slot[0] - lx, slot[1] - lz);
				}
			}
			return new double[] {lx, lz, c != null && m.getLeashHolder() == c ? 1 : 0, m.getLeashHolder() == player(srv) ? 1 : 0,
					c != null && m.getVehicle() == c ? 1 : 0, seat, m instanceof TameableEntity t && t.isInSittingPose() ? 1 : 0, rear, front, place};
		});
	}

	/** A capture from the side: the pilot camera turned round the caravan by the free look, then turned back. */
	private static void sideShot(ClientGameTestContext context, Consumer<String> shot, String name, int steps) {
		context.runOnClient((MinecraftClient c) -> {
			for (int i = 0; i < steps; i++) {
				VehicleCamera.look(c.player, 60, 0);
			}
			c.options.hudHidden = true;
		});
		context.waitTicks(6);
		shot.accept(name);
		context.runOnClient((MinecraftClient c) -> {
			for (int i = 0; i < steps; i++) {
				VehicleCamera.look(c.player, -60, 0);
			}
			c.options.hudHidden = false;
		});
	}

	private static boolean summon(TestServerContext server, double x, double z) {
		return server.computeOnServer(srv -> CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(x, Y, z), 0f) != null);
	}

	private static void dismiss(TestServerContext server) {
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			return null;
		});
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final int sx0 = x0 + 156, sx1 = x0 + 196, sz0 = z0 - 20, sz1 = z0 + 100;
		final Box strip = new Box(sx0, GROUND - 2, sz0, sx1 + 1, GROUND + 14, sz1 + 1);
		final double cx = sx0 + 20.5, cz = sz0 + 20.5;
		listen();
		trunkOpened = 0;
		server.runCommand("ride @p dismount");
		dismiss(server);
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("weather clear");
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", sx0, sz0, sx1, sz1));
		JungleGameTest.tp(server, cx + 6, Y + 10, cz, 90, 30);
		context.waitTicks(20);
		JungleGameTest.platform(context, server, sx0, sz0, sx1, sz1);
		server.runCommand("kill @e[type=!minecraft:player,tag=" + TAG + "]");
		CaravanSettings cs = ConfigManager.server().caravanes;
		check.accept(cs.leashBeasts && cs.mobPassengers && cs.villageLife && cs.maxLeashed == 4 && cs.leashedMaxTier == CaravanGears.MEDIUM,
				"caravanes 1.47: the settings' defaults (beasts tied, passengers, villages, 4 beasts, the trot)");
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));

		passengers(context, server, check, log, shot, strip, cx, cz);
		leashes(context, server, check, log, shot, strip, cx, cz);
		guard(context, server, check, log, cx, cz);
		village(context, server, check, log, shot, cx, cz + 10);

		// ---- clean up
		server.runCommand("ride @p dismount");
		dismiss(server);
		server.computeOnServer(srv -> {
			CaravanCargo.testVillage = null;
			CaravanBond.testForget(srv, player(srv).getUuid());
			return null;
		});
		server.runCommand("kill @e[type=!minecraft:player,tag=" + TAG + "]");
		server.runCommand("kill @e[type=minecraft:item]");
		server.runCommand("clear @a");
		server.runCommand("effect clear @a");
		server.runCommand("gamemode creative @a");
		JungleGameTest.platform(context, server, sx0, sz0, sx1, sz1);
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", sx0, sz0, sx1, sz1));
		context.runOnClient((MinecraftClient c) -> {
			c.options.hudHidden = false;
			c.options.setPerspective(Perspective.FIRST_PERSON);
		});
		context.waitTicks(5);
		check.accept(trunkOpened == 0, "caravanes 1.47: every Shift + right click of the test was taken by the beasts, none opened the trunk (" + trunkOpened + ")");
		log.accept("caravanes 1.47: done (vanilla leash walks replaced " + server.computeOnServer(srv -> CaravanCargo.leashWalksReplaced) + " times)");
	}

	// ------------------------------------------------------------------ passengers

	private static void passengers(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, Box strip, double cx, double cz) {
		boolean summoned = summon(server, cx, cz);
		context.waitTicks(10);
		server.runCommand("clear @a");
		server.runCommand("gamemode survival @a");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");
		server.runCommand("effect give @a minecraft:saturation infinite 4 true");
		server.runCommand("item replace entity @p hotbar.0 with minecraft:lead");
		tap(context, o -> o.hotbarKeys[0], 1, 3);
		double[] side = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] b = c.spec().bodyBounds();
			double mid = (b[2] + b[5]) / 2;
			double[] w = c.pose().toWorld(b[3] + 3.0, 0, mid + 2.5), u = c.pose().toWorld(b[3] + 3.0, 0, mid + 4.0),
					v = c.pose().toWorld(b[3] + 3.5, 0, mid - 2.0);
			return new double[] {w[0], w[2], u[0], u[2], v[0], v[2]};
		});
		// a tamed dog, held on a leash (held still beside the flank, off the line of the click)
		UUID dog = spawn(server, EntityType.WOLF, side[0], side[1], false, false);
		server.computeOnServer(srv -> {
			MobEntity m = mob(srv, dog);
			if (m instanceof TameableEntity t) {
				t.setTamedBy(player(srv));
			}
			if (m != null) {
				m.attachLeash(player(srv), true);
			}
			return null;
		});
		context.waitTicks(5);
		int[] l0 = leads(server, strip);
		int[] k0 = counts(server);
		int[] ev0 = EVENTS.clone();
		clickBody(context, server, true);
		context.waitTicks(10);
		double[] d = where(server, dog);
		int[] l1 = leads(server, strip);
		int[] k1 = counts(server);
		log.accept("caravanes 1.47: a dog held on a leash, Shift + right click on the body: riding " + (d == null ? "?" : (int) d[4] + ", seat " + (int) d[5]
				+ ", sitting " + (int) d[6]) + "; leads " + str(l0) + " -> " + str(l1) + "; event seat " + lastSeat);
		check.accept(summoned && d != null && d[4] == 1 && d[5] >= 1 && d[5] < CaravanSpec.SEATS, "caravanes 1.47: the dog held on a leash boards by Shift + "
				+ "right click on the body, on a seat inside (" + (d == null ? "?" : (int) d[5]) + ")");
		check.accept(d != null && d[6] == 1, "caravanes 1.47: the dog sits on its seat (server)");
		check.accept(l1[0] == l0[0] + 1 && total(l1) == total(l0), "caravanes 1.47: its lead given back, none lost nor doubled (" + str(l0) + " -> " + str(l1) + ")");
		check.accept(EVENTS[1] == ev0[1] + 1 && lastSeat == (d == null ? -2 : (int) d[5]) && k1[4] == k0[4] + 1,
				"caravanes 1.47: CaravanCargo.MOB_BOARDED told with its seat (" + (EVENTS[1] - ev0[1]) + ", seat " + lastSeat + ")");
		int dogId = server.computeOnServer(srv -> {
			MobEntity m = mob(srv, dog);
			return m == null ? -1 : m.getId();
		});
		context.waitTicks(5);
		Object[] cl = context.computeOnClient((MinecraftClient c) -> {
			Entity e = c.world == null ? null : c.world.getEntityById(dogId);
			return new Object[] {e instanceof TameableEntity t && t.isInSittingPose(), e != null && e.getVehicle() instanceof CaravanEntity,
					e == null ? 0.0 : e.getY() - (e.getVehicle() == null ? e.getY() : e.getVehicle().getY())};
		});
		check.accept(Boolean.TRUE.equals(cl[0]) && Boolean.TRUE.equals(cl[1]), "caravanes 1.47: the client sees the dog sitting in the caravan (" + cl[0] + ", "
				+ cl[1] + ", " + f((Double) cl[2]) + " above the floor's origin)");
		// a capture: the dog seen through the rear door
		double[] eyeDoor = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] b = c.spec().bodyBounds();
			double[] eye = c.pose().toWorld(0.6, 0, b[2] - 2.6), t = c.pose().toWorld(0, 0, (b[2] + b[5]) / 2);
			return new double[] {eye[0], c.getY() + 2.1, eye[2], t[0], c.getY() + 1.1, t[2]};
		});
		JungleGameTest.look(server, eyeDoor[0], eyeDoor[1], eyeDoor[2], eyeDoor[3], eyeDoor[4], eyeDoor[5]);
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		context.waitTicks(15);
		shot.accept("caravanes_147_chien_assis");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);

		// a cow held on a leash does not board (too big): told to tie it behind
		UUID calf = spawn(server, EntityType.COW, side[2], side[3], false, false);
		server.computeOnServer(srv -> {
			MobEntity m = mob(srv, calf);
			if (m != null) {
				m.attachLeash(player(srv), true);
			}
			return null;
		});
		context.waitTicks(3);
		clickBody(context, server, true);
		double[] cw = where(server, calf);
		check.accept(cw != null && cw[4] == 0 && cw[3] == 1, "caravanes 1.47: a cow does not board (too big), still held by the player");
		server.computeOnServer(srv -> {
			MobEntity m = mob(srv, calf);
			if (m != null) {
				m.detachLeashWithoutDrop();
				m.discard();
			}
			return null;
		});

		// a villager near the player: Shift + right click with the lead and nobody held
		UUID vil = spawn(server, EntityType.VILLAGER, side[4], side[5], false, false);
		context.waitTicks(3);
		clickBody(context, server, true);
		context.waitTicks(5);
		double[] v = where(server, vil);
		int riders = server.computeOnServer(srv -> active(srv).cargo().riders());
		check.accept(v != null && v[4] == 1 && v[5] >= 1 && riders == 2, "caravanes 1.47: a villager boards too (seat " + (v == null ? "?" : (int) v[5]) + ", "
				+ riders + " creatures aboard)");
		int packed = server.computeOnServer(srv -> active(srv).cargoPacked());
		check.accept((packed >> 6 & 7) == 2, "caravanes 1.47: the creatures aboard synced (" + packed + ")");

		// the owner's Shift + right click on the rear door, empty hand: they step down at the door
		tap(context, o -> o.hotbarKeys[1], 1, 3);
		int[] k2 = counts(server);
		clickDoor(context, server);
		context.waitTicks(10);
		double[] d2 = where(server, dog), v2 = where(server, vil);
		int[] k3 = counts(server);
		int riders2 = server.computeOnServer(srv -> active(srv).cargo().riders());
		boolean clear = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			for (UUID u : new UUID[] {dog, vil}) {
				MobEntity m = mob(srv, u);
				if (m == null || CaravanHull.overlaps(c.solidBoxes(), m.getX(), m.getY(), m.getZ(), m.getWidth() / 2, m.getHeight())) {
					return false;
				}
			}
			return true;
		});
		log.accept("caravanes 1.47: Shift + right click on the rear door: " + riders2 + " aboard; dog at local z " + (d2 == null ? "?" : f(d2[1])) + ", villager "
				+ (v2 == null ? "?" : f(v2[1])) + " (rear " + (d2 == null ? "?" : f(d2[7])) + ")");
		check.accept(riders2 == 0 && k3[5] == k2[5] + 2 && d2 != null && v2 != null && d2[4] == 0 && v2[4] == 0 && d2[1] < d2[7] && v2[1] < v2[7] && clear,
				"caravanes 1.47: the owner's Shift + right click on the rear door sets the creatures down at the door, behind the body, clear of it");
		check.accept(d2 != null && d2[6] == 0, "caravanes 1.47: the dog stands up again (it was not told to sit)");
		check.accept(k3[6] == k0[6], "caravanes 1.47: nobody set down by the guard while the owner is near (" + (k3[6] - k0[6]) + ")");
		tap(context, o -> o.hotbarKeys[0], 1, 3);
		server.computeOnServer(srv -> {
			for (UUID u : new UUID[] {dog, vil}) {
				MobEntity m = mob(srv, u);
				if (m != null) {
					m.discard();
				}
			}
			return null;
		});
		dismiss(server);
		context.waitTicks(5);
	}

	// ------------------------------------------------------------------ beasts tied behind

	private static void leashes(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, Box strip, double cx, double cz) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		boolean summoned = summon(server, cx, cz);
		context.waitTicks(10);
		double[] side = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] b = c.spec().bodyBounds();
			double[] w = c.pose().toWorld(b[3] + 2.0, 0, b[2] + 1.0);
			return new double[] {w[0], w[2], b[2]};
		});
		final double rearZ = side[2];
		// a cow held on a leash near the rear corner (held still for the click, off its line)
		UUID cow = spawn(server, EntityType.COW, side[0], side[1], false, false);
		server.computeOnServer(srv -> {
			MobEntity m = mob(srv, cow);
			if (m != null) {
				m.attachLeash(player(srv), true);
			}
			return null;
		});
		context.waitTicks(5);
		int[] l0 = leads(server, strip);
		int[] k0 = counts(server);
		int[] ev0 = EVENTS.clone();
		clickBody(context, server, false);
		context.waitTicks(5);
		double[] w1 = where(server, cow);
		int[] l1 = leads(server, strip);
		int[] k1 = counts(server);
		boolean ownerTold = server.computeOnServer(srv -> {
			MobEntity m = mob(srv, cow);
			if (m != null) {
				m.setAiDisabled(false); // it walks from now on
			}
			return player(srv).getUuid().equals(lastOwner);
		});
		log.accept("caravanes 1.47: a cow held on a leash, right click on the body: tied " + (w1 == null ? "?" : (int) w1[2]) + "; leads " + str(l0) + " -> " + str(l1));
		check.accept(summoned && w1 != null && w1[2] == 1 && k1[0] == k0[0] + 1, "caravanes 1.47: the right click on the body, lead in hand, ties the cow held "
				+ "behind the caravan");
		check.accept(l1[0] == l0[0] && total(l1) == total(l0), "caravanes 1.47: the lead stays in hand, none lost nor doubled (" + str(l1) + ")");
		check.accept(EVENTS[0] == ev0[0] + 1 && ownerTold, "caravanes 1.47: CaravanCargo.ANIMAL_TIED told, with the owner (" + (EVENTS[0] - ev0[0]) + ")");
		// standing: it walks to its place behind the rear
		context.waitTicks(80);
		double[] w2 = where(server, cow);
		check.accept(w2 != null && w2[2] == 1 && w2[1] < w2[7] && Math.abs(w2[0]) < 2.5 && w2[9] >= 0 && w2[9] < 2.0,
				"caravanes 1.47: standing, the cow walks to its place behind the rear (local " + (w2 == null ? "?" : f(w2[0]) + ", " + f(w2[1]) + ", rear "
						+ f(w2[7]) + ", " + f(w2[9]) + " from its place") + ")");
		// a click on it: its leash back in the player's hand, as from a fence
		clickMob(context, server, cow);
		context.waitTicks(5);
		double[] w3 = where(server, cow);
		int[] l3 = leads(server, strip);
		int[] k3 = counts(server);
		check.accept(w3 != null && w3[3] == 1 && w3[2] == 0 && k3[1] == k1[1] + 1 && total(l3) == total(l0) && l3[2] == 0,
				"caravanes 1.47: a click on the cow takes its leash back in hand (" + str(l3) + ")");
		// tied again (the click's entry point, the player beside it; the real click was checked above)
		ActionResult again = server.computeOnServer(srv -> CaravanCargo.interact(active(srv), player(srv), Hand.MAIN_HAND));
		context.waitTicks(5);
		double[] w4 = where(server, cow);
		check.accept(again != null && again.isAccepted() && w4 != null && w4[2] == 1, "caravanes 1.47: tied again (" + again + ")");

		// the owner drives: the trot at most
		server.computeOnServer(srv -> CaravanApi.board(active(srv), player(srv)));
		context.waitTicks(10);
		int frames0 = context.computeOnClient((MinecraftClient c) -> CaravanGearHud.cargoFrames);
		tap(context, o -> o.forwardKey, 3, 4);
		context.waitTicks(5);
		int gear = server.computeOnServer(srv -> active(srv).gear());
		int[] k5 = counts(server);
		check.accept(gear == CaravanGears.MEDIUM && k5[7] > k3[7], "caravanes 1.47: with a beast tied, the third press is refused: the trot (step " + gear + ", "
				+ (k5[7] - k3[7]) + " refusals)");
		double worst = 0, behind = 1, speed = 0;
		for (int t = 0; t < 12; t++) {
			context.waitTicks(10);
			double[] w = where(server, cow);
			double s = server.computeOnServer(srv -> active(srv).forwardSpeed());
			speed = Math.max(speed, s);
			if (t >= 6 && w != null) {
				worst = Math.max(worst, w[9]);
				behind = Math.min(behind, w[1] < w[7] && w[2] == 1 ? 1 : 0);
			}
		}
		double[] w5 = where(server, cow);
		log.accept("caravanes 1.47: driving at the trot (" + f(speed) + " b/t, the trot " + f(cs.stepSpeed(CaravanGears.MEDIUM)) + "): the cow at local "
				+ (w5 == null ? "?" : f(w5[0]) + ", " + f(w5[1])) + ", at worst " + f(worst) + " from its place; brought back " + counts(server)[11] + " times");
		check.accept(speed > 0.6 * cs.stepSpeed(CaravanGears.MEDIUM) && speed < cs.stepSpeed(CaravanGears.FAST) - 0.01,
				"caravanes 1.47: the caravan rolls at the trot (" + f(speed) + " b/t)");
		check.accept(behind == 1 && worst < 4.0 && w5 != null && w5[2] == 1, "caravanes 1.47: the cow follows behind the rear, at its place, still tied (at worst "
				+ f(worst) + ")");
		int[] hud = context.computeOnClient((MinecraftClient c) -> new int[] {CaravanGearHud.cargoFrames, CaravanGearHud.lastCargoShown,
				CaravanGearHud.lastLocksShown});
		check.accept(hud[0] > frames0 && hud[1] == 1 && hud[2] == 1, "caravanes 1.47: the HUD shows the beast tied and a padlock on the gallop (" + hud[1] + ", "
				+ hud[2] + " padlock)");
		sideShot(context, shot, "caravanes_147_vache_attachee", 3);
		// stop
		tap(context, o -> o.backKey, 2, 4);
		context.waitTicks(60);
		server.runCommand("ride @p dismount");
		context.waitTicks(5);

		// dismissed, the owner near: the leash back in his hand
		double[] near = server.computeOnServer(srv -> {
			MobEntity m = mob(srv, cow);
			return m == null ? null : new double[] {m.getX() + 2.5, m.getZ()};
		});
		if (near != null) {
			JungleGameTest.tp(server, near[0], Y, near[1], 90, 10);
		}
		context.waitTicks(5);
		int[] l6 = leads(server, strip);
		int[] k6 = counts(server);
		dismiss(server);
		context.waitTicks(5);
		double[] w7 = where(server, cow);
		int[] l7 = leads(server, strip);
		log.accept("caravanes 1.47: dismissed, the owner near: leads " + str(l6) + " -> " + str(l7) + ", back to the owner " + (k6[2] + 1));
		check.accept(w7 != null && w7[3] == 1 && total(l7) == total(l6) && l7[2] == 0, "caravanes 1.47: dismissed with its owner near, the leash goes back to his "
				+ "hand, nothing lying, nothing doubled (" + str(l7) + ")");

		// dismissed, the owner far: one lead at the cow's feet (a new caravan summoned with the cow just behind its rear)
		double[] at = server.computeOnServer(srv -> {
			MobEntity m = mob(srv, cow);
			return m == null ? new double[] {cx, cz} : new double[] {m.getX(), m.getZ() - rearZ + 1.5};
		});
		summon(server, at[0], at[1]);
		context.waitTicks(5);
		ActionResult tied = server.computeOnServer(srv -> CaravanCargo.interact(active(srv), player(srv), Hand.MAIN_HAND));
		context.waitTicks(3);
		JungleGameTest.tp(server, at[0] + 3, Y, at[1] + 30, 0, 10);
		context.waitTicks(5);
		int[] l8 = leads(server, strip);
		int[] k8 = counts(server);
		dismiss(server);
		context.waitTicks(5);
		double[] w9 = where(server, cow);
		int[] l9 = leads(server, strip);
		boolean free = server.computeOnServer(srv -> {
			MobEntity m = mob(srv, cow);
			return m != null && !m.isLeashed();
		});
		log.accept("caravanes 1.47: dismissed, the owner far: tied " + tied + ", leads " + str(l8) + " -> " + str(l9) + " (" + k8[0] + " tied so far)");
		check.accept(tied != null && tied.isAccepted() && l8[1] == 1 && free && l9[2] == 1 && total(l9) == total(l8),
				"caravanes 1.47: dismissed with its owner far, the cow's lead falls at its feet: one lead, never lost nor doubled (" + str(l9) + ")");
		check.accept(w9 != null, "caravanes 1.47: the cow is still there, unhurt");
		server.runCommand("kill @e[type=minecraft:item]");
		server.computeOnServer(srv -> {
			MobEntity m = mob(srv, cow);
			if (m != null) {
				m.discard();
			}
			return null;
		});
	}

	// ------------------------------------------------------------------ the creatures aboard when the owner goes far

	private static void guard(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log, double cx,
			double cz) {
		JungleGameTest.tp(server, cx + 4, Y, cz, 90, 10);
		summon(server, cx, cz);
		context.waitTicks(5);
		UUID vil = spawn(server, EntityType.VILLAGER, cx + 4.5, cz - 1.5, false, false);
		context.waitTicks(3);
		ActionResult boarded = server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			p.setSneaking(true);
			ActionResult r = CaravanCargo.interact(active(srv), p, Hand.MAIN_HAND);
			p.setSneaking(false);
			return r;
		});
		context.waitTicks(3);
		double[] v0 = where(server, vil);
		int[] k0 = counts(server);
		// dismissed with it aboard: it steps down beside, unhurt
		dismiss(server);
		context.waitTicks(5);
		Object[] after = server.computeOnServer(srv -> {
			MobEntity m = mob(srv, vil);
			return new Object[] {m != null && m.isAlive() && !m.hasVehicle(), m == null ? 0.0 : m.getY()};
		});
		check.accept(boarded != null && boarded.isAccepted() && v0 != null && v0[4] == 1 && Boolean.TRUE.equals(after[0]) && (Double) after[1] > Y - 0.2,
				"caravanes 1.47: a villager aboard, the caravan dismissed: it steps down beside, unhurt (" + boarded + ", y " + f((Double) after[1]) + ")");
		// aboard again (after the vanilla riding cooldown of 3 s), the owner goes far: set down
		context.waitTicks(70);
		summon(server, cx, cz);
		context.waitTicks(5);
		ActionResult again = server.computeOnServer(srv -> {
			MobEntity m = mob(srv, vil);
			if (m != null) {
				m.refreshPositionAndAngles(cx + 4.5, Y, cz - 1.5, 0, 0);
			}
			ServerPlayerEntity p = player(srv);
			p.setSneaking(true);
			ActionResult r = CaravanCargo.interact(active(srv), p, Hand.MAIN_HAND);
			p.setSneaking(false);
			return r;
		});
		context.waitTicks(3);
		double[] v1 = where(server, vil);
		JungleGameTest.tp(server, cx + 3, Y, cz + 70, 0, 10);
		context.waitTicks(50);
		double[] v2 = where(server, vil);
		int[] k2 = counts(server);
		log.accept("caravanes 1.47: the owner " + f(70) + " blocks away (stay range " + f(ConfigManager.server().caravanes.passengersStayRange) + "): riding "
				+ (v1 == null ? "?" : (int) v1[4]) + " -> " + (v2 == null ? "?" : (int) v2[4]) + ", set down " + k2[6] + " (boarded again: " + again + ")");
		check.accept(v1 != null && v1[4] == 1 && v2 != null && v2[4] == 0 && k2[6] >= 1,
				"caravanes 1.47: its owner gone far, the caravan sets its creatures down");
		JungleGameTest.tp(server, cx + 4, Y, cz, 90, 10);
		context.waitTicks(5);
		server.computeOnServer(srv -> {
			MobEntity m = mob(srv, vil);
			if (m != null) {
				m.discard();
			}
			return null;
		});
		dismiss(server);
		context.waitTicks(3);
	}

	// ------------------------------------------------------------------ villages

	private static void village(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, double cx, double cz) {
		server.runCommand("gamemode creative @a");
		server.computeOnServer(srv -> {
			CaravanCargo.testVillage = true;
			CaravanBond.addPoints(srv, player(srv).getUuid(), 520 - CaravanBond.points(srv, player(srv).getUuid()));
			return null;
		});
		JungleGameTest.tp(server, cx + 9, Y, cz + 4, 90, 10);
		boolean summoned = summon(server, cx, cz);
		context.waitTicks(5);
		UUID[] adults = {spawn(server, EntityType.VILLAGER, cx + 6, cz + 6, true, false), spawn(server, EntityType.VILLAGER, cx - 6, cz + 12, true, false)};
		UUID[] kids = {spawn(server, EntityType.VILLAGER, cx + 4.5, cz + 4, true, true), spawn(server, EntityType.VILLAGER, cx - 4.5, cz + 8, true, true)};
		UUID golem = spawn(server, EntityType.IRON_GOLEM, cx - 7, cz + 10, true, false);
		context.waitTicks(5);
		int hearts = server.computeOnServer(srv -> active(srv).bondHearts());
		int[] k0 = counts(server);
		server.computeOnServer(srv -> {
			active(srv).testRoll(0.08, 200);
			return null;
		});
		int maxRunning = 0, golemLooking = 0, againstBody = 0;
		boolean unhurt = true;
		for (int t = 0; t < 20; t++) {
			context.waitTicks(10);
			Object[] s = server.computeOnServer(srv -> {
				CaravanEntity c = active(srv);
				int against = 0;
				boolean ok = true;
				for (UUID u : kids) {
					MobEntity m = mob(srv, u);
					if (m == null || !m.isAlive()) {
						ok = false;
						continue;
					}
					ok &= m.getHealth() >= m.getMaxHealth() - 0.01f;
					if (CaravanHull.overlaps(c.solidBoxes(), m.getX(), m.getY(), m.getZ(), m.getWidth() / 2, m.getHeight())) {
						against++;
					}
				}
				int looking = mob(srv, golem) instanceof IronGolemEntity g ? g.getLookingAtVillagerTicks() : 0;
				return new Object[] {c.cargo().counts()[12], looking, against, ok};
			});
			maxRunning = Math.max(maxRunning, (Integer) s[0]);
			golemLooking = Math.max(golemLooking, (Integer) s[1]);
			againstBody += (Integer) s[2];
			unhurt &= Boolean.TRUE.equals(s[3]);
			if (t == 8) {
				context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
				context.waitTicks(2);
				shot.accept("caravanes_147_village");
				context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
			}
		}
		int[] k1 = counts(server);
		log.accept("caravanes 1.47: through a village (" + hearts + " hearts): heads turned " + (k1[8] - k0[8]) + ", children's runs " + (k1[9] - k0[9])
				+ " (at most " + maxRunning + " at once), golem's flowers " + (k1[10] - k0[10]) + " (looking " + golemLooking + " ticks), children against the "
				+ "body " + againstBody);
		check.accept(summoned && k1[8] > k0[8], "caravanes 1.47: rolling through a village, the villagers turn their heads (" + (k1[8] - k0[8]) + ")");
		check.accept(k1[9] > k0[9] && maxRunning <= 2, "caravanes 1.47: a few children run beside the caravan (" + (k1[9] - k0[9]) + " runs, " + maxRunning
				+ " at once)");
		check.accept(unhurt, "caravanes 1.47: no child hurt by the caravan");
		check.accept(hearts >= 5 && k1[10] == k0[10] + 1 && golemLooking > 0, "caravanes 1.47: at five hearts, the golem holds its flower out to the horse ("
				+ (k1[10] - k0[10]) + ", " + golemLooking + " ticks)");
		// out of the village: nobody runs any more
		server.computeOnServer(srv -> {
			CaravanCargo.testVillage = false;
			return null;
		});
		context.waitTicks(25);
		int running = counts(server)[12];
		check.accept(running == 0, "caravanes 1.47: out of the village, the children stop running (" + running + ")");
		server.computeOnServer(srv -> {
			CaravanCargo.testVillage = null;
			for (UUID u : new UUID[] {adults[0], adults[1], kids[0], kids[1], golem}) {
				MobEntity m = mob(srv, u);
				if (m != null) {
					m.discard();
				}
			}
			return null;
		});
		dismiss(server);
		context.waitTicks(3);
	}
}
