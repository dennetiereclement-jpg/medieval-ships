package fr.medievalships.test;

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
import net.minecraft.entity.EntityType;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.util.Hand;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.CaravanApi;
import fr.medievalships.caravan.CaravanData;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanFinery;
import fr.medievalships.caravan.CaravanJournalEvents;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.client.caravan.CaravanFineryClient;
import fr.medievalships.client.render.CaravanDyeTextures;
import fr.medievalships.client.render.CaravanFineryView;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanDyes;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.core.caravan.CaravanJournal;
import fr.medievalships.core.caravan.CaravanMilestones.Milestone;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseCare;
import fr.medievalships.core.caravan.HorseFinery;

/**
 * In-game checks of the finery, the dye and the travel journal (1.47.0, team C; part of the scenario {@code caravanes}, on
 * its platform), by the real right click in survival: a red dye on the body (the canvas red on the server and on the
 * client, its dyed texture made, the dye used up), the same again (refused), a water bucket (washed, the bucket kept); on
 * the horse a feather (the plume), a blue dye (the plume blue), three flowers (the garland), a bell (the bells), the whole
 * finery read on the client and drawn (a capture), the bells ringing as it rolls, the journal's distance and biome, the
 * shears (the bells given back); a name, the integration's hooks ({@link CaravanJournalEvents}) and the advancements of
 * the "Caravanes" tab granted; {@code /caravane carnet}; the ten caravans each dyed its own colour (a capture). Called from
 * {@link CaravanGameTest}.
 */
final class CaravanFineryGameTest {
	private static final int GROUND = -60, Y = GROUND + 1;

	private CaravanFineryGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	@Nullable
	private static CaravanEntity active(MinecraftServer srv) {
		return CaravanApi.active(player(srv).getUuid());
	}

	private static UUID me(MinecraftServer srv) {
		return player(srv).getUuid();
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

	/** An eye on the horse's left within reach whose look lands on the horse (the server's own test), null when none. */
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

	/** The real right click on the horse; false when no place was found. */
	private static boolean clickHorse(ClientGameTestContext context, TestServerContext server) {
		double[] e = horseAim(server);
		if (e == null) {
			return false;
		}
		JungleGameTest.look(server, e[0], e[1], e[2], e[3], e[4], e[5]);
		context.waitTicks(10);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(6);
		return true;
	}

	/** The real right click on the body's left side. */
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
		context.waitTicks(10);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(8);
	}

	private static void hold(TestServerContext server, ItemStack stack) {
		server.computeOnServer(srv -> {
			player(srv).setStackInHand(Hand.MAIN_HAND, stack.copy());
			return null;
		});
	}

	/** Server: {canvas dye (its entity), the owner's saved dye for the royal, finery (encoded), item in hand, its count}. */
	private static Object[] state(TestServerContext server) {
		return server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			ServerPlayerEntity p = player(srv);
			ItemStack hand = p.getMainHandStack();
			return new Object[] {c == null ? -9 : c.tarpDye(), CaravanData.get(srv).dye(p.getUuid(), CaravanType.ROYALE),
					c == null ? "?" : c.finery().encode(), hand.isEmpty() ? "-" : hand.getItem().toString(), hand.getCount()};
		});
	}

	private static boolean has(TestServerContext server, Milestone m) {
		return server.computeOnServer(srv -> CaravanFinery.has(player(srv), m));
	}

	private static int count(TestServerContext server, Item item) {
		return server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			int n = 0;
			for (int i = 0; i < p.getInventory().size(); i++) {
				ItemStack s = p.getInventory().getStack(i);
				if (s.isOf(item)) {
					n += s.getCount();
				}
			}
			return n;
		});
	}

	static void run(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot, int x0, int z0) {
		final double cx = x0 + 8.5, cz = z0 + 18.5;
		final int red = CaravanDyes.byId("red"), blue = CaravanDyes.byId("blue");
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("weather clear");
		server.runCommand("clear @a");
		server.runCommand("advancement revoke @a from medievalships:caravanes/racine");
		server.computeOnServer(srv -> {
			CaravanApi.dismiss(player(srv));
			CaravanData.get(srv).forget147C(me(srv));
			return null;
		});
		context.runOnClient((MinecraftClient c) -> c.options.setPerspective(Perspective.FIRST_PERSON));
		boolean loaded = context.computeOnClient((MinecraftClient c) -> CaravanFineryView.loaded());
		check.accept(loaded, "caravanes 1.47: the finery's model is loaded");
		check.accept(!has(server, Milestone.PREMIERE), "caravanes 1.47: the tab's advancements revoked before the test");

		// ---- summoned: the first advancements
		server.computeOnServer(srv -> CaravanApi.summon(player(srv), CaravanType.ROYALE, srv.getOverworld(), new Vec3d(cx, Y, cz), 0f));
		context.waitTicks(10);
		int id = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			return c == null ? -1 : c.getId();
		});
		check.accept(id >= 0, "caravanes 1.47: the royal caravan summoned");
		check.accept(has(server, Milestone.RACINE) && has(server, Milestone.PREMIERE),
				"caravanes 1.47: summoned, the tab \"Caravanes\" opens (root and \"En route !\" granted)");

		// ---- a red dye on the body, in survival: the canvas red on both sides, the dye used up
		server.runCommand("gamemode survival @a");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");
		server.runCommand("effect give @a minecraft:saturation infinite 4 true");
		int dyed0 = CaravanFinery.dyed;
		hold(server, new ItemStack(Items.RED_DYE, 2));
		context.waitTicks(3);
		clickBody(context, server);
		Object[] s1 = state(server);
		log.accept("caravanes 1.47: red dye on the body: canvas " + s1[0] + ", saved " + s1[1] + ", hand " + s1[3] + " x" + s1[4]);
		check.accept(Integer.valueOf(red).equals(s1[0]) && Integer.valueOf(red).equals(s1[1]) && CaravanFinery.dyed == dyed0 + 1,
				"caravanes 1.47: a dye on the body dyes the canvas red, saved for the owner (" + s1[0] + ", " + s1[1] + ")");
		check.accept(Integer.valueOf(1).equals(s1[4]), "caravanes 1.47: the dye used up in survival (" + s1[4] + " left)");
		int clientDye = -9;
		boolean ready = false;
		for (int i = 0; i < 40 && !ready; i++) {
			context.waitTicks(3);
			Object[] cv = context.computeOnClient((MinecraftClient c) -> {
				CaravanEntity e = clientCaravan(c, id);
				return new Object[] {e == null ? -9 : e.tarpDye(), CaravanDyeTextures.ready(CaravanType.ROYALE, 0, red)};
			});
			clientDye = (Integer) cv[0];
			ready = Boolean.TRUE.equals(cv[1]);
		}
		check.accept(clientDye == red, "caravanes 1.47: the client reads the canvas red (" + clientDye + ")");
		check.accept(ready, "caravanes 1.47: the red canvas's texture is made and drawn (" + CaravanDyeTextures.made + " made)");
		check.accept(has(server, Milestone.BACHE), "caravanes 1.47: \"Couleurs de voyage\" granted");
		// the same again: refused, nothing used
		int refused0 = CaravanFinery.refused;
		clickBody(context, server);
		Object[] s2 = state(server);
		check.accept(Integer.valueOf(1).equals(s2[4]) && CaravanFinery.refused == refused0 + 1,
				"caravanes 1.47: the same colour again is refused, the dye kept (" + s2[4] + ")");
		// a water bucket: washed, the bucket kept
		hold(server, new ItemStack(Items.WATER_BUCKET));
		context.waitTicks(3);
		clickBody(context, server);
		Object[] s3 = state(server);
		check.accept(Integer.valueOf(CaravanDyes.NONE).equals(s3[0]) && Integer.valueOf(CaravanDyes.NONE).equals(s3[1]),
				"caravanes 1.47: the water bucket washes the canvas (" + s3[0] + ")");
		check.accept(String.valueOf(Items.WATER_BUCKET).equals(s3[3]), "caravanes 1.47: the bucket kept (" + s3[3] + ")");

		// ---- the horse's finery, by the real right click on the horse
		hold(server, new ItemStack(Items.FEATHER));
		context.waitTicks(3);
		boolean aimed = clickHorse(context, server);
		Object[] h1 = state(server);
		check.accept(aimed && String.valueOf(h1[2]).startsWith("p:") && "-".equals(h1[3]),
				"caravanes 1.47: a feather on the horse gives it a plume, the feather used (" + h1[2] + ", hand " + h1[3] + ")");
		hold(server, new ItemStack(Items.BLUE_DYE));
		clickHorse(context, server);
		Object[] h2 = state(server);
		check.accept(String.valueOf(h2[2]).startsWith("p:blue"), "caravanes 1.47: a blue dye colours the plume (" + h2[2] + ")");
		for (Item flower : new Item[] {Items.POPPY, Items.DANDELION, Items.CORNFLOWER}) {
			hold(server, new ItemStack(flower));
			clickHorse(context, server);
		}
		hold(server, new ItemStack(Items.ALLIUM));
		clickHorse(context, server);
		Object[] h3 = state(server);
		check.accept(HorseFinery.decode(String.valueOf(h3[2])).flowers() == 3 && Integer.valueOf(1).equals(h3[4]),
				"caravanes 1.47: three flowers make the garland, a fourth is refused (" + h3[2] + ", hand x" + h3[4] + ")");
		hold(server, new ItemStack(Items.BELL));
		clickHorse(context, server);
		Object[] h4 = state(server);
		HorseFinery worn = HorseFinery.decode(String.valueOf(h4[2]));
		check.accept(worn.hasBells() && worn.complete(), "caravanes 1.47: a bell gives the collar its bells: the whole finery (" + h4[2] + ")");
		check.accept(has(server, Milestone.PARURE), "caravanes 1.47: \"Paré pour la fête\" granted");
		String clientFinery = context.computeOnClient((MinecraftClient c) -> {
			CaravanEntity e = clientCaravan(c, id);
			return e == null ? "?" : e.finery().encode();
		});
		check.accept(String.valueOf(h4[2]).equals(clientFinery), "caravanes 1.47: the client reads the finery (" + clientFinery + ")");
		// drawn: the plume, the three flowers and the bells on the horse (a capture of its head and collar)
		double[] look = server.computeOnServer(srv -> {
			CaravanEntity c = active(srv);
			double[] mid = horseMiddle(c);
			double yaw = Math.toRadians(c.horseYaw(1f));
			double fx = -Math.sin(yaw), fz = Math.cos(yaw), lx = fz, lz = -fx;
			return new double[] {mid[0] + fx * 2.6 + lx * 1.9, mid[1] + 0.9, mid[2] + fz * 2.6 + lz * 1.9, mid[0] + fx * 0.6, mid[1] + 0.5,
					mid[2] + fz * 0.6};
		});
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		JungleGameTest.look(server, look[0], look[1], look[2], look[3], look[4], look[5]);
		context.waitTicks(15);
		int drawn0 = context.computeOnClient((MinecraftClient c) -> CaravanFineryView.piecesDrawn);
		context.waitTicks(10);
		int drawn1 = context.computeOnClient((MinecraftClient c) -> CaravanFineryView.piecesDrawn);
		check.accept(drawn1 - drawn0 >= 5, "caravanes 1.47: the plume, the garland and the bells are drawn (" + (drawn1 - drawn0) + " pieces in 10 ticks)");
		shot.accept("caravanes_147_parure");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);

		// ---- rolling: the bells ring with its steps, the journal counts the road and the biome
		double d0 = server.computeOnServer(srv -> CaravanData.get(srv).journal(me(srv)).distance);
		int rung0 = context.computeOnClient((MinecraftClient c) -> CaravanFineryClient.bellsRung);
		server.computeOnServer(srv -> {
			active(srv).testRoll(0.12, 60);
			return null;
		});
		context.waitTicks(85);
		Object[] road = server.computeOnServer(srv -> {
			CaravanJournal j = CaravanData.get(srv).journal(me(srv));
			return new Object[] {j.distance, j.biomes.size(), String.join(",", j.biomes)};
		});
		int rung1 = context.computeOnClient((MinecraftClient c) -> CaravanFineryClient.bellsRung);
		double travelled = (Double) road[0] - d0;
		log.accept("caravanes 1.47: rolled " + f(travelled) + " blocks, biomes " + road[2] + ", bells rung " + (rung1 - rung0));
		check.accept(travelled > 3 && travelled < 12, "caravanes 1.47: the journal counts the road rolled (" + f(travelled) + " blocks, 7.2 rolled)");
		check.accept((Integer) road[1] >= 1, "caravanes 1.47: the journal notes the biome crossed (" + road[2] + ")");
		check.accept(rung1 > rung0, "caravanes 1.47: the bells ring with the horse's steps (" + (rung1 - rung0) + ")");
		check.accept(!has(server, Milestone.UN_KM), "caravanes 1.47: \"Premier relais\" not yet (a few blocks)");

		// ---- the shears: the last piece put on (the bells) comes off and is given back
		hold(server, new ItemStack(Items.SHEARS));
		int bells0 = count(server, Items.BELL);
		clickHorse(context, server);
		Object[] h5 = state(server);
		int bells1 = count(server, Items.BELL);
		HorseFinery after = HorseFinery.decode(String.valueOf(h5[2]));
		check.accept(!after.hasBells() && after.hasPlume() && after.flowers() == 3 && bells1 == bells0 + 1,
				"caravanes 1.47: the shears take the bells off and give them back (" + h5[2] + ", bells " + bells0 + " -> " + bells1 + ")");

		// ---- a name, the integration's hooks, /caravane carnet
		server.runCommand("gamemode creative @a");
		command(server, "execute as @p run caravane nom Brindille");
		check.accept(has(server, Milestone.NOMME), "caravanes 1.47: \"Un nom pour la route\" granted");
		server.computeOnServer(srv -> {
			ServerPlayerEntity p = player(srv);
			CaravanJournalEvents.arrived(p, 640.0);
			CaravanJournalEvents.animalTied(p, EntityType.COW);
			CaravanJournalEvents.mobBoarded(srv, p.getUuid(), "minecraft:villager");
			return null;
		});
		check.accept(has(server, Milestone.ARRIVEE) && has(server, Milestone.BETE) && has(server, Milestone.PASSAGER),
				"caravanes 1.47: the hooks of the integration (an arrival, a beast tied, a villager aboard) grant their advancements");
		int done = server.computeOnServer(srv -> CaravanFinery.done(player(srv)));
		Object[] carnet = command(server, "execute as @p run caravane carnet");
		check.accept(Integer.valueOf(1).equals(carnet[0]), "caravanes 1.47: /caravane carnet answers (" + carnet[0] + " " + carnet[1] + ")");
		log.accept("caravanes 1.47: advancements of the tab: " + done + " (the root aside), counters: dyed " + CaravanFinery.dyed + ", washed "
				+ CaravanFinery.washed + ", adorned " + CaravanFinery.adorned + ", sheared " + CaravanFinery.sheared + ", granted " + CaravanFinery.granted);
		check.accept(done >= 7, "caravanes 1.47: advancements granted (" + done + ")");

		// ---- the ten caravans, each its own colour, the finery shared by their horses (a capture)
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(me(srv), "renvoi");
			CaravanData d = CaravanData.get(srv);
			for (int i = 0; i < CaravanType.ALL.size(); i++) {
				d.setDye(me(srv), CaravanType.ALL.get(i), new int[] {14, 11, 5, 10, 1, 9, 6, 15, 4, 0}[i]);
			}
			HorseFinery full = new HorseFinery();
			full.addPlume();
			full.dyePlume(CaravanDyes.byId("yellow"));
			full.addFlower("minecraft:poppy");
			full.addFlower("minecraft:cornflower");
			full.addFlower("minecraft:oxeye_daisy");
			full.addBells();
			d.setFinery(me(srv), full);
			return null;
		});
		JungleGameTest.tp(server, x0, Y, z0 - 24, 0, 10);
		context.waitTicks(10);
		command(server, "execute as @p run caravane test");
		context.waitTicks(30);
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		// in front of the row (they face +z), a little to the side: the canvases and the horses' finery
		JungleGameTest.look(server, x0 + 5.0, Y + 6.5, z0 - 24 + 19.0, x0, Y + 1.2, z0 - 24 + 2.0);
		int dyedSeen = 0, texturesReady = 0;
		for (int i = 0; i < 40 && texturesReady < 10; i++) {
			context.waitTicks(4);
			int[] v = context.computeOnClient((MinecraftClient c) -> {
				int n = 0, r = 0;
				if (c.world != null) {
					for (Entity e : c.world.getEntities()) {
						if (e instanceof CaravanEntity ce && CaravanDyes.valid(ce.tarpDye())) {
							n++;
							if (CaravanDyeTextures.ready(ce.caravanType(), 0, ce.tarpDye())) {
								r++;
							}
						}
					}
				}
				return new int[] {n, r};
			});
			dyedSeen = v[0];
			texturesReady = v[1];
		}
		check.accept(dyedSeen == 10, "caravanes 1.47: the ten caravans each dyed on the client (" + dyedSeen + ")");
		check.accept(texturesReady == 10, "caravanes 1.47: the ten dyed textures made (" + texturesReady + ", " + CaravanDyeTextures.count() + " kept)");
		context.waitTicks(5);
		shot.accept("caravanes_147_teintes");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		JungleGameTest.tp(server, x0, Y, z0 - 24, 0, 0);
		context.waitTicks(5);
		command(server, "execute as @p run caravane renvoyer");
		context.waitTicks(10);

		// ---- clean up: nothing of this test left for the next ones
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(me(srv), "renvoi");
			CaravanData.get(srv).forget147C(me(srv));
			return null;
		});
		server.runCommand("clear @a");
		server.runCommand("effect clear @a");
		server.runCommand("gamemode creative @a");
		log.accept("caravanes 1.47: finery, dye and journal done");
	}
}
