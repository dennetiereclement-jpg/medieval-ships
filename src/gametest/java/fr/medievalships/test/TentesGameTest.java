package fr.medievalships.test;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.block.BlockState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.EntityPose;
import net.minecraft.item.ItemStack;
import net.minecraft.item.ItemUsageContext;
import net.minecraft.item.Items;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.util.Identifier;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.TentesApi;
import fr.medievalships.bataille.TentAnvil;
import fr.medievalships.bataille.TentBedEntity;
import fr.medievalships.bataille.TentBeds;
import fr.medievalships.bataille.TentesInit;
import fr.medievalships.client.render.TentModels;
import fr.medievalships.client.tentes.ArsenalRenderer;
import fr.medievalships.client.tentes.FactionTextures;
import fr.medievalships.client.tentes.TentesPicker;
import fr.medievalships.core.FactionPalette;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TenteSpec;
import fr.medievalships.core.TenteTypes;
import fr.medievalships.core.TenteWalk;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.necro.NecroBlockEntity;
import fr.medievalships.network.TenteUsePayload;
import fr.medievalships.tent.SeatEntity;
import fr.medievalships.tent.Seats;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;
import fr.medievalships.tent.Tents;

/**
 * In-game checks of the functional war tents (1.41.0, {@link TenteTypes}), scenario {@code bataille}, solo and dedicated
 * server, on a stone platform at x {@value #X}. It passes with ANY subset of the 312 tents present (their models come from
 * four other branches; none included): the faction textures' chain on the real client (the shipped palette read, the seven
 * generic blasons read, composed and registered; the real faction textures when a faction tent's atlas and mask are there);
 * a missing tent refused by {@code /bataille place} (the French message) and by its item; the arsenal's item lists sent by
 * the server; then, for the present ones (one per type, plus a faction one): placed, block entity and collisions; the walk
 * simulation (every bed, seat, NPC spot and anvil reached from outside, the inside walkable) and a survival player walking in
 * for real; sitting; lying down by the real click (picker, payload), the sleeping pose, the healing out of combat, the
 * healing switched off by command, getting up when hurt; the arsenal's real items drawn; the anvil's callback and configured
 * command; {@code /bataille tentes pnj}; removal. One tent kept across the restart ({@link #beforeRestart},
 * {@link #afterRestart}). Called from {@link ShipClientGameTest}.
 */
public final class TentesGameTest {
	/** Away from every other scenario (the battlefield decorations are at 17200 to 17400). */
	private static final int X = 19000, Z = 0;
	private static final int GROUND = -60, Y = GROUND + 1;
	private static final int STEP = 18;
	private static final BlockPos RESTART = new BlockPos(X, Y, Z - 40);
	private static final String[] FACINGS = {"south", "west", "north", "east"};
	private static int anvilCalls;
	private static boolean listening;

	private TentesGameTest() {
	}

	private static String pos(BlockPos p) {
		return JungleGameTest.pos(p);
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

	/** The present tents, one per type (its first present look), then one faction tent if one is present and not already in. */
	static List<TentType> choice() {
		List<TentType> out = new ArrayList<>();
		for (TenteTypes.Kind k : TenteTypes.KINDS) {
			for (TentType t : TenteTypes.ofKind(k)) {
				if (TenteTypes.available(t)) {
					out.add(t);
					break;
				}
			}
		}
		if (out.stream().noneMatch(t -> TenteTypes.factionSlot(t) > 0)) {
			for (TentType t : TenteTypes.ALL) {
				if (TenteTypes.available(t) && TenteTypes.factionSlot(t) > 0) {
					out.add(t);
					break;
				}
			}
		}
		return out;
	}

	private static BlockPos slot(int i) {
		return new BlockPos(X + i * STEP, Y, Z);
	}

	/**
	 * The first of the candidate spots (tent-local x, z, facing south) where a standing player (0.6 wide, 1.8 high) touches
	 * none of the tent's collision boxes he could not step over; the first candidate when none is clear.
	 */
	static double[] standSpot(TentType t, double[][] candidates) {
		for (double[] c : candidates) {
			boolean free = true;
			for (TentType.Box b : t.colliders(TentType.SOUTH)) {
				free &= !(b.y1() > 0.6 && b.y0() < 1.8 && b.x1() > c[0] - 0.3 && b.x0() < c[0] + 0.3 && b.z1() > c[1] - 0.3 && b.z0() < c[1] + 0.3);
			}
			if (free) {
				return c;
			}
		}
		return candidates[0];
	}

	private static Object[] state(TestServerContext server, TentType type, BlockPos a) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			BlockState s = w.getBlockState(a);
			boolean ok = s.getBlock() instanceof TentBlock b && b.tentType() == type;
			TentCollisions.Placed p = TentCollisions.at(w, a);
			int q = ok ? TentBlock.quarter(s) : -1;
			return new Object[] {ok, ok ? s.get(TentBlock.FACING).asString() : s.getBlock().toString(), w.getBlockEntity(a) instanceof NecroBlockEntity,
					p != null && p.quarter() == q && p.boxes().equals(TentCollisions.worldBoxes(type, a, q))};
		});
	}

	// ------------------------------------------------------------------ the scenario

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot) {
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("effect clear @a");
		int farX = X + 10 * STEP;
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X - 16, Z - 16, farX, Z + 16));
		JungleGameTest.tp(server, X, Y + 10, Z + 20, 180, 30);
		context.waitTicks(20);
		JungleGameTest.platform(context, server, X - 12, Z - 14, farX, Z + 14);
		server.runCommand("kill @e[type=minecraft:item]");
		List<TentType> present = new ArrayList<>();
		for (TentType t : TenteTypes.ALL) {
			if (TenteTypes.available(t)) {
				present.add(t);
			}
		}
		List<String> missing = TenteTypes.missing();
		log.accept("tentes: " + present.size() + " of " + TenteTypes.COUNT + " war tents with their descriptor, " + missing.size() + " without");
		check.accept(present.size() + missing.size() == TenteTypes.COUNT, "tentes: every one of the 312 is either read or listed as missing");

		// ---- the faction textures' chain on the real client: palette, blasons, composition, registration
		Object[] fx = context.computeOnClient((MinecraftClient c) -> {
			int[][] r = FactionTextures.selfTest(c.getResourceManager());
			int blasons = 0, registered = 0;
			boolean colours = true;
			for (int n = 0; n < r.length; n++) {
				blasons += r[n][1];
				registered += r[n][2];
				colours &= (r[n][0] & 0xFFFFFF) == FactionTextures.palette().get(n).main();
			}
			return new Object[] {FactionTextures.paletteRead(), FactionTextures.palette().equals(FactionPalette.DEFAULTS), blasons, registered, colours,
					FactionTextures.made()};
		});
		check.accept(Boolean.TRUE.equals(fx[0]) && Boolean.TRUE.equals(fx[1]), "tentes: the shipped factions.json is read, the generic palette (" + fx[0]
				+ ", " + fx[1] + ")");
		check.accept(Integer.valueOf(7).equals(fx[2]) && Integer.valueOf(7).equals(fx[3]) && Boolean.TRUE.equals(fx[4]),
				"tentes: the 7 generic blasons read, 7 faction textures composed and registered on the client (" + fx[2] + ", " + fx[3] + ", colours "
						+ fx[4] + ")");
		List<TentType> factionPresent = present.stream().filter(t -> TenteTypes.factionSlot(t) > 0).toList();
		if (!factionPresent.isEmpty()) {
			TentType ft = factionPresent.get(0);
			Object[] real = context.computeOnClient((MinecraftClient c) -> {
				Identifier tex = TentModels.texture(ft);
				boolean atlas = c.getResourceManager().getResource(fr.medievalships.MedievalShips.id(ft.texture())).isPresent();
				String m = TenteTypes.spec(ft).mask() != null ? TenteTypes.spec(ft).mask() : TenteTypes.maskOf(ft.texture());
				boolean mask = m != null && c.getResourceManager().getResource(fr.medievalships.MedievalShips.id(m)).isPresent();
				return new Object[] {tex.toString(), atlas, mask, FactionTextures.made()};
			});
			boolean expected = Boolean.TRUE.equals(real[1]) && Boolean.TRUE.equals(real[2]);
			check.accept(!expected || String.valueOf(real[0]).contains("dynamic/tentes/") && ((Integer) real[3]) >= 7,
					"tentes: " + ft.id() + " drawn with its generated faction texture " + real[0] + " (atlas " + real[1] + ", mask " + real[2] + ", "
							+ real[3] + " made)");
		} else {
			log.accept("tentes: no faction tent model yet: the real faction textures are not exercised (the chain is, with a synthetic atlas)");
		}

		// ---- the arsenal's item lists, sent by the server to the client
		List<String> savedSwords = server.computeOnServer(srv -> ConfigManager.server().tentes.arsenalItems.get("epee"));
		server.runOnServer(srv -> {
			ConfigManager.server().tentes.arsenalItems.put("epee", List.of("minecraft:golden_sword", "inconnu:epee"));
			TentesInit.sendConfig(srv);
		});
		context.waitTicks(5);
		boolean synced = context.computeOnClient((MinecraftClient c) -> ArsenalRenderer.items("epee").get(0) == Items.GOLDEN_SWORD
				&& ArsenalRenderer.items("epee").size() == 1 && ArsenalRenderer.items("lance").size() >= 1);
		check.accept(synced, "tentes: the server's arsenal items reach the client (golden sword; an unknown id skipped)");
		server.runOnServer(srv -> {
			if (savedSwords == null) {
				ConfigManager.server().tentes.arsenalItems.remove("epee");
			} else {
				ConfigManager.server().tentes.arsenalItems.put("epee", savedSwords);
			}
			TentesInit.sendConfig(srv);
		});

		// ---- the healing switch: command and API
		Object[] off = command(server, "bataille tentes soins desactiver");
		boolean offNow = server.computeOnServer(srv -> !TentesApi.bedHealingActive());
		Object[] back = command(server, "bataille tentes soins config");
		boolean backNow = server.computeOnServer(srv -> TentesApi.bedHealingActive() == ConfigManager.server().tentes.bedHealing);
		check.accept(Integer.valueOf(0).equals(off[0]) && offNow && backNow && !Integer.valueOf(-1).equals(back[0]),
				"tentes: /bataille tentes soins desactiver / config (" + off[0] + ", " + back[0] + ")");
		Object[] factions = command(server, "bataille tentes factions");
		check.accept(Integer.valueOf(7).equals(factions[0]), "tentes: /bataille tentes factions lists the 7 slots (" + factions[0] + ")");

		// ---- a missing one: refused by the command and by its item
		if (!missing.isEmpty()) {
			TentType t = null;
			for (TentType o : TenteTypes.ALL) {
				if (!TenteTypes.available(o)) {
					t = o;
					break;
				}
			}
			TentType miss = t;
			BlockPos a = slot(9);
			Object[] r = command(server, String.format(Locale.ROOT, "bataille place %s %s south", miss.id(), pos(a)));
			boolean none = server.computeOnServer(srv -> !(srv.getOverworld().getBlockState(a).getBlock() instanceof TentBlock));
			check.accept(Integer.valueOf(-1).equals(r[0]) && TenteTypes.unavailableMessage(miss).equals(r[1]) && none,
					"tentes: " + miss.id() + " (no descriptor) refused by /bataille place with the French message (\"" + r[1] + "\")");
			JungleGameTest.tp(server, a.getX() + 0.5, a.getY(), a.getZ() + 8.5, 180, 30);
			Object[] u = server.computeOnServer(srv -> {
				ServerPlayerEntity pl = JungleGameTest.player(srv);
				ItemStack stack = new ItemStack(Tents.item(miss));
				pl.setStackInHand(Hand.MAIN_HAND, stack);
				BlockPos ground = a.down();
				BlockHitResult hit = new BlockHitResult(new Vec3d(ground.getX() + 0.5, ground.getY() + 1.0, ground.getZ() + 0.5), Direction.UP, ground, false);
				ActionResult res = stack.useOnBlock(new ItemUsageContext(pl, Hand.MAIN_HAND, hit));
				boolean placed = srv.getOverworld().getBlockState(a).getBlock() instanceof TentBlock;
				pl.setStackInHand(Hand.MAIN_HAND, ItemStack.EMPTY);
				return new Object[] {res.isAccepted(), placed};
			});
			check.accept(Boolean.FALSE.equals(u[0]) && Boolean.FALSE.equals(u[1]), "tentes: the item of " + miss.id() + " is refused (nothing placed)");
		}
		List<TentType> chosen = choice();
		if (chosen.isEmpty()) {
			log.accept("tentes: no war tent model in this build yet: placing, walking, seats, beds, arsenal and anvil not exercised in game");
			Object[] npc = command(server, "bataille tentes pnj 32");
			check.accept(Integer.valueOf(-1).equals(npc[0]), "tentes: /bataille tentes pnj with no tent says so (\"" + npc[1] + "\")");
			server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 16, Z - 16, farX, Z + 16));
			return;
		}

		// ---- placed, facing south (local = world offsets)
		int placed = 0;
		for (int i = 0; i < chosen.size(); i++) {
			TentType t = chosen.get(i);
			Object[] r = command(server, String.format(Locale.ROOT, "bataille place %s %s south", t.id(), pos(slot(i))));
			context.waitTicks(2);
			Object[] s = state(server, t, slot(i));
			boolean ok = Boolean.TRUE.equals(s[0]) && "south".equals(s[1]) && Boolean.TRUE.equals(s[2]) && Boolean.TRUE.equals(s[3]);
			check.accept(ok, "tentes: " + t.id() + " placed, block entity and collisions (" + r[1] + ")");
			placed += ok ? 1 : 0;
		}
		log.accept("tentes: " + placed + " war tent(s) placed: " + chosen.stream().map(TentType::id).toList());

		// ---- the walk simulation on each, and a survival player walking in for real (the first one with a way in)
		boolean walkedIn = false;
		for (int i = 0; i < chosen.size(); i++) {
			TentType t = chosen.get(i);
			TenteWalk.Result w = TenteWalk.walk(t, TenteTypes.spec(t));
			log.accept(String.format(Locale.ROOT, "tentes walk %s: %.0f%% of the inside reached, unreached %s, straight way in x %.2f depth %.2f", t.id(),
					100 * w.reachedShare(), w.unreached(), w.straightX(), w.straightDepth()));
			check.accept(w.ok(0.8), "tentes: in " + t.id() + " every bed, seat, NPC spot and anvil is reached on foot from outside, the inside walkable ("
					+ String.format(Locale.ROOT, "%.0f%%", 100 * w.reachedShare()) + ", unreached " + w.unreached() + ")");
			if (!walkedIn && w.straightDepth() >= 1.5) {
				walkedIn = true;
				BlockPos a = slot(i);
				TentType.Box e = t.extent(TentType.SOUTH);
				double sx = a.getX() + 0.5 + w.straightX(), sz = a.getZ() + 0.5 + e.z1() + 1.2;
				server.runCommand("gamemode survival @a");
				JungleGameTest.tp(server, sx, Y, sz, 180, 0);
				context.waitTicks(15);
				double target = Math.min(w.straightDepth(), 4.0);
				int ticks = (int) Math.ceil((target + 1.2 - 0.4) / 0.216);
				double[] p0 = JungleGameTest.clientPos(context);
				context.getInput().holdKeyFor(o -> o.forwardKey, ticks);
				context.waitTicks(5);
				double[] p1 = JungleGameTest.clientPos(context);
				double depth = a.getZ() + 0.5 + e.z1() - p1[2];
				log.accept(String.format(Locale.ROOT, "tentes: walked into %s along x %.2f: z %.2f -> %.2f, %.2f inside (way in %.2f)", t.id(), sx, p0[2], p1[2],
						depth, w.straightDepth()));
				check.accept(depth >= target - 1.0, "tentes: a survival player walks into " + t.id() + " (" + String.format(Locale.ROOT, "%.2f", depth)
						+ " blocks inside, way in " + String.format(Locale.ROOT, "%.2f", w.straightDepth()) + ")");
				server.runCommand("gamemode creative @a");
			}
		}
		if (!walkedIn) {
			check.accept(false, "tentes: none of the tents present has a straight way in from its front (entrance blocked?)");
		}
		JungleGameTest.tp(server, X, Y + 8, Z + 20, 180, 30);
		context.waitTicks(20);
		world.waitForChunksRender();
		shot.accept("tentes_1_planche");

		// ---- a seat
		for (int i = 0; i < chosen.size(); i++) {
			TentType t = chosen.get(i);
			if (t.seats().isEmpty()) {
				continue;
			}
			BlockPos a = slot(i);
			TentType.Seat s = t.seats(TentType.SOUTH).get(0);
			JungleGameTest.tp(server, a.getX() + 0.5 + s.x(), Y, a.getZ() + 0.5 + s.z() + 1.2, 180, 30);
			context.waitTicks(5);
			Object r = server.computeOnServer(srv -> Seats.sit(JungleGameTest.player(srv), a, 0));
			context.waitTicks(5);
			boolean client = context.computeOnClient((MinecraftClient c) -> c.player != null && c.player.getVehicle() instanceof SeatEntity);
			check.accept(Seats.Result.SEATED.equals(r) && client, "tentes: a player sits on a seat of " + t.id() + " (" + r + ", client " + client + ")");
			server.runCommand("ride @p dismount");
			context.waitTicks(5);
			break;
		}

		// ---- a bed: the real click, the pose, the healing, the switch, getting up when hurt
		boolean bedDone = false;
		for (int i = 0; i < chosen.size() && !bedDone; i++) {
			TentType t = chosen.get(i);
			List<TenteSpec.Bed> beds = TenteTypes.spec(t).beds(TentType.SOUTH);
			if (beds.isEmpty()) {
				continue;
			}
			bedDone = true;
			BlockPos a = slot(i);
			TenteSpec.Bed b = beds.get(0);
			double bx = a.getX() + 0.5 + b.x(), by = Y + b.y(), bz = a.getZ() + 0.5 + b.z();
			double[] h = fr.medievalships.core.Seating.facing(b.yaw()), sd = fr.medievalships.core.Seating.facing(b.yaw() + 90);
			// where to stand to click it: at its foot, its sides or its head, the first spot clear of the tent's boxes
			double[] spot = standSpot(t, new double[][] {{b.x() - h[0] * 2.2, b.z() - h[1] * 2.2}, {b.x() + sd[0] * 1.4, b.z() + sd[1] * 1.4},
					{b.x() - sd[0] * 1.4, b.z() - sd[1] * 1.4}, {b.x() + h[0] * 2.2, b.z() + h[1] * 2.2}});
			server.runCommand("gamemode survival @a");
			Vec3d eye = new Vec3d(a.getX() + 0.5 + spot[0], Y + 1.62, a.getZ() + 0.5 + spot[1]);
			JungleGameTest.look(server, eye.x, eye.y, eye.z, bx, by - 0.1, bz);
			context.waitTicks(15);
			TentesPicker.Target target = context.computeOnClient((MinecraftClient c) -> TentesPicker.pick(c));
			check.accept(target != null && target.kind() == TenteUsePayload.BED && target.anchor().equals(a),
					"tentes: the crosshair picks a bed of " + t.id() + " (" + target + ")");
			context.getInput().pressKey(o -> o.useKey);
			context.waitTicks(10);
			boolean lying = server.computeOnServer(srv -> TentBeds.isLying(JungleGameTest.player(srv)));
			check.accept(lying, "tentes: a right click on the bed lays the player down");
			if (!lying) {
				Object r = server.computeOnServer(srv -> TentBeds.lie(JungleGameTest.player(srv), a, 0));
				log.accept("tentes: lying by the server call: " + r);
				context.waitTicks(5);
			}
			Object[] pose = server.computeOnServer(srv -> new Object[] {JungleGameTest.player(srv).getPose(),
					JungleGameTest.player(srv).getVehicle() instanceof TentBedEntity});
			Object[] cpose = context.computeOnClient((MinecraftClient c) -> new Object[] {c.player.getPose(), c.player.getVehicle() instanceof TentBedEntity});
			check.accept(EntityPose.SLEEPING.equals(pose[0]) && Boolean.TRUE.equals(pose[1]) && EntityPose.SLEEPING.equals(cpose[0]) && Boolean.TRUE.equals(cpose[1]),
					"tentes: lying in the bed, sleeping pose on the server and the client (" + pose[0] + ", " + cpose[0] + ")");
			// healing out of combat (no wait for the combat cooldown here)
			int savedCooldown = server.computeOnServer(srv -> ConfigManager.server().tentes.bedCombatCooldownSeconds);
			// hungry enough that vanilla's natural regeneration does not heal (it needs 18 food points): only the bed heals
			server.runOnServer(srv -> {
				ConfigManager.server().tentes.bedCombatCooldownSeconds = 0;
				ServerPlayerEntity pl = JungleGameTest.player(srv);
				pl.getHungerManager().setFoodLevel(10);
				pl.getHungerManager().setSaturationLevel(0f);
				pl.setHealth(8f);
			});
			context.waitTicks(70);
			float healed = server.computeOnServer(srv -> JungleGameTest.player(srv).getHealth());
			check.accept(healed > 9f, "tentes: lying out of combat heals (8 -> " + healed + ")");
			command(server, "bataille tentes soins desactiver");
			server.runOnServer(srv -> JungleGameTest.player(srv).setHealth(8f));
			context.waitTicks(50);
			float off2 = server.computeOnServer(srv -> JungleGameTest.player(srv).getHealth());
			check.accept(off2 <= 8.01f, "tentes: no healing while switched off by /bataille tentes soins (" + off2 + ")");
			command(server, "bataille tentes soins config");
			// hurt while lying: up, beside the bed
			server.runCommand("damage @p 1 minecraft:generic");
			context.waitTicks(5);
			boolean up = server.computeOnServer(srv -> !TentBeds.isLying(JungleGameTest.player(srv)));
			check.accept(up, "tentes: hurt while lying, the player gets up");
			server.runOnServer(srv -> {
				ConfigManager.server().tentes.bedCombatCooldownSeconds = savedCooldown;
				ServerPlayerEntity pl = JungleGameTest.player(srv);
				pl.getHungerManager().setFoodLevel(20);
				pl.setHealth(pl.getMaxHealth());
			});
			int left = server.computeOnServer(srv -> srv.getOverworld().getEntitiesByClass(TentBedEntity.class,
					TentCollisions.worldExtent(t, a, 0).expand(3), e -> true).size());
			check.accept(left == 0, "tentes: no bed entity left once nobody lies (" + left + ")");
			server.runCommand("ride @p dismount");
			server.runCommand("gamemode creative @a");
		}
		if (!bedDone) {
			log.accept("tentes: no tent with beds among the present ones: lying and healing not exercised in game");
		}

		// ---- the arsenal's real items
		for (int i = 0; i < chosen.size(); i++) {
			TentType t = chosen.get(i);
			if (TenteTypes.spec(t).items().isEmpty()) {
				continue;
			}
			BlockPos a = slot(i);
			server.runCommand("gamemode spectator @a");
			JungleGameTest.look(server, a.getX() + 0.5, Y + 3, a.getZ() + 0.5 + t.extent(TentType.SOUTH).z1() + 3, a.getX() + 0.5, Y + 1, a.getZ() + 0.5);
			long before = context.computeOnClient((MinecraftClient c) -> ArsenalRenderer.itemsDrawn);
			context.waitTicks(20);
			world.waitForChunksRender();
			Object[] drawn = context.computeOnClient((MinecraftClient c) -> new Object[] {ArsenalRenderer.itemsDrawn, ArsenalRenderer.lastFrame});
			check.accept((Long) drawn[0] > before && (Integer) drawn[1] >= TenteTypes.spec(t).items().size(),
					"tentes: the " + TenteTypes.spec(t).items().size() + " item slots of " + t.id() + " drawn with real items (" + drawn[1] + " last frame)");
			shot.accept("tentes_2_arsenal");
			server.runCommand("gamemode creative @a");
			break;
		}

		// ---- the anvil: the API callback and the configured command
		for (int i = 0; i < chosen.size(); i++) {
			TentType t = chosen.get(i);
			List<TentType.Box> anvils = TenteTypes.spec(t).anvils(TentType.SOUTH);
			if (anvils.isEmpty()) {
				continue;
			}
			if (!listening) {
				listening = true;
				TentesApi.ANVIL_USED.register((player, w, anchor, type) -> {
					anvilCalls++;
					return ActionResult.PASS;
				});
			}
			BlockPos a = slot(i);
			TentType.Box b = anvils.get(0);
			double cx = a.getX() + 0.5 + (b.x0() + b.x1()) / 2, cz = a.getZ() + 0.5 + (b.z0() + b.z1()) / 2;
			server.runCommand("gamemode survival @a");
			double lx = (b.x0() + b.x1()) / 2, lz = (b.z0() + b.z1()) / 2, hx = (b.x1() - b.x0()) / 2 + 1.2, hz = (b.z1() - b.z0()) / 2 + 1.2;
			double[] spot = standSpot(t, new double[][] {{lx, lz + hz}, {lx + hx, lz}, {lx - hx, lz}, {lx, lz - hz}});
			JungleGameTest.look(server, a.getX() + 0.5 + spot[0], Y + 1.62, a.getZ() + 0.5 + spot[1], cx, Y + (b.y0() + b.y1()) / 2, cz);
			context.waitTicks(10);
			TentesPicker.Target target = context.computeOnClient((MinecraftClient c) -> TentesPicker.pick(c));
			String saved = server.computeOnServer(srv -> ConfigManager.server().tentes.anvilCommand);
			server.runOnServer(srv -> ConfigManager.server().tentes.anvilCommand = "tag @s add tentes_enclume");
			int calls = anvilCalls;
			context.getInput().pressKey(o -> o.useKey);
			context.waitTicks(10);
			boolean viaClick = anvilCalls > calls;
			if (!viaClick) {
				server.runOnServer(srv -> TentAnvil.use(JungleGameTest.player(srv), a, 0));
				context.waitTicks(2);
			}
			boolean tagged = server.computeOnServer(srv -> JungleGameTest.player(srv).getCommandTags().contains("tentes_enclume"));
			check.accept(target != null && target.kind() == TenteUsePayload.ANVIL && viaClick,
					"tentes: a right click on the anvil of " + t.id() + " fires the API callback (" + target + ")");
			check.accept(tagged && anvilCalls > calls, "tentes: the anvil runs the configured command as the player (tag " + tagged + ")");
			server.runCommand("tag @a remove tentes_enclume");
			server.runOnServer(srv -> ConfigManager.server().tentes.anvilCommand = saved);
			server.runCommand("gamemode creative @a");
			break;
		}

		// ---- NPC spots
		int spots = 0;
		for (TentType t : chosen) {
			spots += TenteTypes.spec(t).npcs().size();
		}
		JungleGameTest.tp(server, X + (chosen.size() - 1) * STEP / 2.0, Y, Z + 2, 180, 30);
		context.waitTicks(5);
		// the command runs from the server's source: placed at the middle of the tents (not at the world's spawn)
		final double npcX = X + (chosen.size() - 1) * STEP / 2.0;
		Object[] npc = server.computeOnServer(srv -> {
			try {
				return new Object[] {srv.getCommandManager().getDispatcher().execute("bataille tentes pnj 256",
						srv.getCommandSource().withPosition(new Vec3d(npcX, Y, Z))), ""};
			} catch (CommandSyntaxException e) {
				return new Object[] {-1, e.getRawMessage().getString()};
			}
		});
		check.accept(spots == 0 ? Integer.valueOf(-1).equals(npc[0]) : Integer.valueOf(spots).equals(npc[0]),
				"tentes: /bataille tentes pnj lists the " + spots + " NPC spot(s) of the tents (" + npc[0] + ")");
		int api = server.computeOnServer(srv -> TentesApi.npcSpots(srv.getOverworld(), new Vec3d(X + (chosen.size() - 1) * STEP / 2.0, Y, Z), 256).size());
		check.accept(api == spots, "tentes: TentesApi.npcSpots finds them too (" + api + ")");

		// ---- removal
		for (int i = 0; i < chosen.size(); i++) {
			server.runCommand("bataille remove " + pos(slot(i)));
		}
		context.waitTicks(5);
		boolean clean = true;
		for (int i = 0; i < chosen.size(); i++) {
			clean &= JungleGameTest.nothingLeft(server, chosen.get(i), slot(i));
		}
		check.accept(clean, "tentes: removed by /bataille remove, nothing left");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 16, Z - 16, farX, Z + 16));
	}

	// ------------------------------------------------------------------ restart

	private static TentType kept;

	/** Before the restart: one present tent (with beds if one has), facing west. */
	public static void beforeRestart(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check) {
		kept = null;
		for (TentType t : choice()) {
			if (kept == null || TenteTypes.spec(kept).beds().isEmpty() && !TenteTypes.spec(t).beds().isEmpty()) {
				kept = t;
			}
		}
		if (kept == null) {
			System.out.println("[medievalships-test] tentes: no war tent model in this build: nothing kept across the restart");
			return;
		}
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART.getX() - 16, RESTART.getZ() - 16, RESTART.getX() + 16,
				RESTART.getZ() + 16));
		context.waitTicks(10);
		JungleGameTest.platform(context, server, RESTART.getX() - 12, RESTART.getZ() - 12, RESTART.getX() + 12, RESTART.getZ() + 12);
		server.runCommand(String.format(Locale.ROOT, "bataille place %s %s west", kept.id(), pos(RESTART)));
		context.waitTicks(3);
		Object[] s = state(server, kept, RESTART);
		check.accept(Boolean.TRUE.equals(s[0]) && "west".equals(s[1]), "tentes: " + kept.id() + " placed before the restart, facing " + s[1]);
	}

	/** After the restart: found again (block, facing, block entity, collisions), its bed usable; then removed. */
	public static void afterRestart(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> shot) {
		if (kept == null) {
			System.out.println("[medievalships-test] tentes: nothing was kept across the restart (no war tent model in this build)");
			return;
		}
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART.getX() - 16, RESTART.getZ() - 16, RESTART.getX() + 16,
				RESTART.getZ() + 16));
		server.runCommand("gamemode creative @a");
		JungleGameTest.tp(server, RESTART.getX() + 14, Y + 4, RESTART.getZ() + 0.5, 90, 20);
		context.waitTicks(30);
		world.waitForChunksRender();
		Object[] s = state(server, kept, RESTART);
		boolean client = context.computeOnClient((MinecraftClient c) -> c.world != null && TentCollisions.at(c.world, RESTART) != null);
		check.accept(Boolean.TRUE.equals(s[0]) && "west".equals(s[1]) && Boolean.TRUE.equals(s[2]) && Boolean.TRUE.equals(s[3]) && client,
				"tentes: " + kept.id() + " found again after the restart, facing " + s[1] + ", block entity, collisions, known to the client");
		List<TenteSpec.Bed> beds = TenteTypes.spec(kept).beds(TentType.WEST);
		if (!beds.isEmpty()) {
			TenteSpec.Bed b = beds.get(0);
			JungleGameTest.tp(server, RESTART.getX() + 0.5 + b.x(), Y + 0.1, RESTART.getZ() + 0.5 + b.z(), 0, 0);
			context.waitTicks(5);
			Object r = server.computeOnServer(srv -> TentBeds.lie(JungleGameTest.player(srv), RESTART, 0));
			check.accept(TentBeds.Result.LYING.equals(r), "tentes: its bed still works after the restart (" + r + ")");
			server.runCommand("ride @p dismount");
			context.waitTicks(3);
		}
		shot.accept("tentes_3_apres_redemarrage");
		server.runCommand("bataille remove " + pos(RESTART));
		context.waitTicks(5);
		check.accept(JungleGameTest.nothingLeft(server, kept, RESTART), "tentes: removed after the restart, nothing left");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", RESTART.getX() - 16, RESTART.getZ() - 16, RESTART.getX() + 16,
				RESTART.getZ() + 16));
	}
}
