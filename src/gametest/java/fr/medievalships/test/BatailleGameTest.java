package fr.medievalships.test;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.block.BlockState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemGroups;
import net.minecraft.item.ItemStack;
import net.minecraft.item.ItemUsageContext;
import net.minecraft.registry.Registries;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Hand;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.shape.VoxelShape;

import fr.medievalships.bataille.Bataille;
import fr.medievalships.client.NecroEffects;
import fr.medievalships.client.render.NecroRenderer;
import fr.medievalships.client.render.NecroRig;
import fr.medievalships.client.render.TentModels;
import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.SiegeAnimation;
import fr.medievalships.core.TentType;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.necro.NecroBlockEntity;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;
import fr.medievalships.tent.TentItem;
import fr.medievalships.tent.Tents;

/**
 * In-game checks of the ninety battlefield decorations (1.39.0), on a stone platform of the flat world at x {@value #X}. It
 * covers every object whose descriptor is present and passes with any subset of them (none included: the models come from
 * other branches; checked with none and with thirty of the ninety): the tab « Décorations — Champ de bataille » with its ninety items in the order of the list; each object
 * whose descriptor is missing refused by {@code /bataille place} with the red French message and by its item (nothing
 * placed, the item kept); the models of the present ones loaded on the client; the thirty objects of the sheet laid out as a
 * board of five rows of six (their first look; one of them placed by a survival player's right click, one facing west), the sixty other colours
 * beside it, each checked (block, facing, block entity, collision boxes turned with the facing and answering a collision
 * query, light); known to the client; an adventure player cannot break one; the effects near a fire (particles, the soft
 * crackle), the burnt carts' smoke only with {@code cartSmoke}, the animation near; screenshots of the board by day and at
 * night and of the colours; {@code /bataille list|types|nearest|deplacer|remove} and {@code /tent remove} (nothing left).
 * The solo run keeps up to four of them across a world restart ({@link #beforeRestart}, {@link #afterRestart}); the
 * dedicated server runs {@link #run} over the network. Called from {@link ShipClientGameTest}.
 *
 * <p>1.40.0, series 2 (the siege, 105 more ids: 195): its thirty first looks on a board of their own (wider: the trebuchets
 * and towers are 7 blocks high), its 75 other colours beside it, each placed and checked like series 1's; every animation
 * of every animated model ({@link #animations}) started by {@code /bataille anim}: the block entity's state on the server,
 * the same on the client (synced), the keyframes sampled near, the descriptor's events played and counted, {@code boucle},
 * {@code /bataille anims}, the red message for an animation the model has not, {@code stop}; drawn still with
 * {@code siegeAnimations} off and beyond the animation distance; no entity made; screenshots of series 2's board by day and
 * at night and of the trebuchet mid-shot; a held animation kept across the restart. Like series 1, any subset of the models
 * (none included) passes.
 */
public final class BatailleGameTest {
	/** Away from every other scenario (the wrecks are at 13300 to 13800, the vegetation at 15600). */
	private static final int X = 17200, Z = 0;
	private static final int GROUND = -60, Y = GROUND + 1;
	/**
	 * The board: five rows of six, nine blocks apart along x, the rows ten blocks apart (compact: the whole board within the
	 * decorations' drawing distance of one camera).
	 */
	private static final int STEP = 9, ROW = 10, PER_ROW = 6, ROWS = 5;
	/** The board's middle. */
	private static final int MID_X = X + (PER_ROW - 1) * STEP / 2, MID_Z = Z + (ROWS - 1) * ROW / 2;
	/** The other colours: six rows of ten, seven blocks apart, east of the board, out of its screenshot. */
	private static final int COLORS_X = X + 90, COLOR_STEP = 7, COLORS_PER_ROW = 10;
	/**
	 * 1.40.0, series 2: its board of thirty south of series 1's (five rows of six, twelve blocks apart, the rows thirteen
	 * apart: the trebuchets, towers and great camp are big), its other colours east of it (ten a row, eleven apart).
	 */
	private static final int Z2 = Z + 70, STEP2 = 12, ROW2 = 13, COLOR2_STEP = 11, COLOR2_ROW = 12;
	private static final int MID2_X = X + (PER_ROW - 1) * STEP2 / 2, MID2_Z = Z2 + (ROWS - 1) * ROW2 / 2;
	/** The far corner of the scenario's ground (series 2's colours: eight rows). */
	private static final int FAR_X = COLORS_X + (COLORS_PER_ROW - 1) * COLOR2_STEP + 10, FAR_Z = Z2 + 7 * COLOR2_ROW + 10;
	/** The decorations' drawing distance during the screenshots of the board (the camera sees it whole from farther). */
	private static final double SHOT_RENDER_DISTANCE = 128;
	/** Where the objects kept across the restart stand. */
	private static final BlockPos RESTART = new BlockPos(X, Y, Z - 40);

	private BatailleGameTest() {
	}

	// ------------------------------------------------------------------ helpers

	private static void tp(TestServerContext server, double x, double y, double z, float yaw, float pitch) {
		JungleGameTest.tp(server, x, y, z, yaw, pitch);
	}

	private static void look(TestServerContext server, double ex, double ey, double ez, double tx, double ty, double tz) {
		JungleGameTest.look(server, ex, ey, ez, tx, ty, tz);
	}

	private static String pos(BlockPos p) {
		return JungleGameTest.pos(p);
	}

	/** The series of an object (1 or 2). */
	private static int series(TentType t) {
		return BatailleTypes.nameOf(t).series();
	}

	/**
	 * The anchor of an object: the thirty first looks of a series on its board (sheet order), its other colours east of it
	 * (series 1 at z {@value #Z}, series 2 at z {@value #Z2}).
	 */
	private static BlockPos slot(TentType t) {
		int s = series(t);
		List<TentType> first = BatailleTypes.firstLooks(s);
		int i = first.indexOf(t);
		if (i >= 0) {
			return s == 1 ? new BlockPos(X + (i % PER_ROW) * STEP, Y, Z + (i / PER_ROW) * ROW)
					: new BlockPos(X + (i % PER_ROW) * STEP2, Y, Z2 + (i / PER_ROW) * ROW2);
		}
		int j = 0;
		for (TentType o : BatailleTypes.ofSeries(s)) {
			if (o == t) {
				break;
			}
			j += first.contains(o) ? 0 : 1;
		}
		return s == 1 ? new BlockPos(COLORS_X + (j % COLORS_PER_ROW) * COLOR_STEP, Y, Z + (j / COLORS_PER_ROW) * ROW)
				: new BlockPos(COLORS_X + (j % COLORS_PER_ROW) * COLOR2_STEP, Y, Z2 + (j / COLORS_PER_ROW) * COLOR2_ROW);
	}

	/** The object at an anchor on the server: {type ok, facing, block entity, registered, luminance, quarter, boxes as expected}. */
	private static Object[] state(TestServerContext server, TentType type, BlockPos a) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			BlockState s = w.getBlockState(a);
			boolean ok = s.getBlock() instanceof TentBlock b && b.tentType() == type;
			TentCollisions.Placed p = TentCollisions.at(w, a);
			int q = ok ? TentBlock.quarter(s) : -1;
			boolean boxes = p != null && p.quarter() == q && p.boxes().equals(TentCollisions.worldBoxes(type, a, q));
			return new Object[] {ok, ok ? s.get(TentBlock.FACING).asString() : s.getBlock().toString(), w.getBlockEntity(a) instanceof NecroBlockEntity,
					p != null, s.getLuminance(), q, boxes};
		});
	}

	/** Does the first collision box of an object answer a collision query (the mixin's path)? True when it has none. */
	private static boolean collides(TestServerContext server, TentType type, BlockPos a, int quarter) {
		List<Box> boxes = TentCollisions.worldBoxes(type, a, quarter);
		if (boxes.isEmpty()) {
			return true;
		}
		Box b = boxes.get(0);
		Box probe = b.contract(Math.min(0.02, b.getLengthX() / 4), Math.min(0.02, b.getLengthY() / 4), Math.min(0.02, b.getLengthZ() / 4));
		return server.computeOnServer(srv -> {
			List<VoxelShape> out = new ArrayList<>();
			TentCollisions.append(out, null, probe, srv.getOverworld());
			return !out.isEmpty();
		});
	}

	/** The result of a command run by the server: {count (-1 when refused), its error message or ""}. */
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
	 * An object's item used on the ground block under an anchor by the player (server side, the player standing south of it):
	 * {accepted (the vanilla result says the use succeeded), something placed there, the item kept in hand}.
	 */
	private static Object[] useItem(TestServerContext server, TentType type, BlockPos a) {
		tp(server, a.getX() + 0.5, a.getY(), a.getZ() + 0.5 + Math.max(4, type.extent(TentType.SOUTH).z1() + 3), 180, 30);
		return server.computeOnServer(srv -> {
			ServerPlayerEntity pl = JungleGameTest.player(srv);
			ItemStack stack = new ItemStack(Tents.item(type));
			pl.setStackInHand(Hand.MAIN_HAND, stack);
			BlockPos ground = a.down();
			BlockHitResult hit = new BlockHitResult(new Vec3d(ground.getX() + 0.5, ground.getY() + 1.0, ground.getZ() + 0.5), Direction.UP, ground, false);
			ActionResult r = stack.useOnBlock(new ItemUsageContext(pl, Hand.MAIN_HAND, hit));
			boolean placed = srv.getOverworld().getBlockState(a).getBlock() instanceof TentBlock;
			boolean kept = !pl.getMainHandStack().isEmpty() && pl.getMainHandStack().getItem() == Tents.item(type);
			pl.setStackInHand(Hand.MAIN_HAND, ItemStack.EMPTY);
			return new Object[] {r.isAccepted(), placed, kept};
		});
	}

	/** The objects whose descriptor was read (they can be placed), in the order of the tab. */
	private static List<TentType> available() {
		List<TentType> out = new ArrayList<>();
		for (TentType t : BatailleTypes.ALL) {
			if (BatailleTypes.available(t)) {
				out.add(t);
			}
		}
		return out;
	}

	/** The rig of an object's model on the client, or null (no model). */
	private static NecroRig rig(TentType t) {
		var m = TentModels.get(t);
		return m == null ? null : NecroRig.of(m);
	}

	private static boolean hasPoint(NecroRig rig, NecroRig.Fx kind) {
		if (rig == null) {
			return false;
		}
		for (NecroRig.Point p : rig.points) {
			if (p.kind() == kind) {
				return true;
			}
		}
		return false;
	}

	/** The objects of a list on the board (their first look) or, {@code board} false, among the other colours. */
	private static List<TentType> onBoard(List<TentType> types, boolean board) {
		List<TentType> first = BatailleTypes.firstLooks(), out = new ArrayList<>();
		for (TentType t : types) {
			if (first.contains(t) == board) {
				out.add(t);
			}
		}
		return out;
	}

	/** The same, of one series only (1.40.0: each group seen from near its own middle). */
	private static List<TentType> onBoard(List<TentType> types, boolean board, int series) {
		List<TentType> out = new ArrayList<>();
		for (TentType t : onBoard(types, board)) {
			if (series(t) == series) {
				out.add(t);
			}
		}
		return out;
	}

	/**
	 * The client seen from near a group of anchors (the player, a spectator, above and in front of the group's middle, the
	 * chunks drawn): the ids of the group that are not as expected — {@code present}: not known to the client (block entity
	 * and collisions); else still known.
	 */
	private static List<String> clientSees(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, List<TentType> group,
			boolean present) {
		if (group.isEmpty()) {
			return List.of();
		}
		double cx = 0, cz = 0;
		for (TentType t : group) {
			cx += slot(t).getX() + 0.5;
			cz += slot(t).getZ() + 0.5;
		}
		cx /= group.size();
		cz /= group.size();
		server.runCommand("gamemode spectator @a");
		look(server, cx, Y + 24, cz + 24, cx, Y, cz);
		context.waitTicks(20);
		world.waitForChunksRender();
		context.waitTicks(10);
		return context.computeOnClient((MinecraftClient c) -> {
			List<String> wrong = new ArrayList<>();
			for (TentType t : group) {
				BlockPos a = slot(t);
				boolean known = c.world != null && TentCollisions.at(c.world, a) != null && c.world.getBlockEntity(a) instanceof NecroBlockEntity;
				boolean gone = c.world != null && TentCollisions.at(c.world, a) == null && !(c.world.getBlockEntity(a) instanceof NecroBlockEntity);
				if (present ? !known : !gone) {
					wrong.add(t.id());
				}
			}
			return wrong;
		});
	}

	// ------------------------------------------------------------------ the scenario

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world,
			BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot) {
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("effect clear @a");
		tp(server, MID_X, Y + 14, Z + 60, 180, 30);
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X - 16, Z - 16, FAR_X + 8, FAR_Z + 8));
		context.waitTicks(30);
		JungleGameTest.platform(context, server, X - 8, Z - 8, FAR_X, FAR_Z);
		server.runCommand("kill @e[type=minecraft:item]");
		context.waitTicks(10);
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		List<TentType> ready = available();
		// the 195's (1.41.0: the siege additions' missing descriptors are counted apart, SiegeGameTest)
		List<String> missing = new ArrayList<>(BatailleTypes.missing());
		missing.removeIf(m -> BatailleTypes.SIEGE.stream().anyMatch(t -> m.startsWith(t.id() + " ")));
		log.accept("bataille: " + ready.size() + " of " + BatailleTypes.COUNT + " objects with their descriptor (series 2: "
				+ ready.stream().filter(t -> series(t) == 2).count() + " of " + BatailleTypes.COUNT_140 + "), " + missing.size() + " without"
				+ (missing.isEmpty() ? "" : " (" + (missing.size() > 8 ? missing.subList(0, 8) + "..." : missing) + ")"));
		check.accept(ready.size() + missing.size() == BatailleTypes.COUNT, "bataille: every one of the 195 is either read or listed as missing ("
				+ ready.size() + " + " + missing.size() + ")");

		// ---- the tab and its 195 items, in the order of the list (series 1, then series 2)
		Object[] tab = context.computeOnClient((MinecraftClient c) -> {
			ItemGroups.updateDisplayContext(c.world.getEnabledFeatures(), true, c.world.getRegistryManager());
			ItemGroup g = Registries.ITEM_GROUP.get(Bataille.GROUP);
			if (g == null) {
				return new Object[] {-1, false, "", 0};
			}
			int n = 0;
			boolean ordered = true;
			// 1.41.0: the 195, then the ballista's two states (the carried ammunitions are not in the tab)
			List<TentType> expected = fr.medievalships.core.TentTypes.BATAILLE.stream().filter(t -> !BatailleTypes.isAmmo(t)).toList();
			for (ItemStack s : g.getDisplayStacks()) {
				ordered &= n < expected.size() && s.getItem() instanceof TentItem ti && ti.tentType() == expected.get(n);
				n++;
			}
			return new Object[] {n, ordered, g.getDisplayName().getString(), expected.size()};
		});
		check.accept(tab[3] != null && tab[3].equals(tab[0]) && Boolean.TRUE.equals(tab[1]),
				"bataille: the tab \"" + tab[2] + "\" holds the 195 items in the order of the list, series 1 then series 2, then the ballista's two states, then the war tents ("
						+ tab[0] + ")");

		// ---- the ones without their descriptor: refused by the command (the red message) and by their item, nothing placed
		int refused = 0;
		List<String> wrong = new ArrayList<>();
		for (TentType t : BatailleTypes.ALL) {
			if (BatailleTypes.available(t)) {
				continue;
			}
			Object[] r = command(server, String.format(Locale.ROOT, "bataille place %s %s south", t.id(), pos(slot(t))));
			boolean none = server.computeOnServer(srv -> !(srv.getOverworld().getBlockState(slot(t)).getBlock() instanceof TentBlock));
			if (Integer.valueOf(-1).equals(r[0]) && BatailleTypes.unavailableMessage(t).equals(r[1]) && none) {
				refused++;
			} else if (wrong.size() < 5) {
				wrong.add(t.id() + " (" + r[0] + ", \"" + r[1] + "\", nothing placed: " + none + ")");
			}
		}
		check.accept(refused == missing.size(), "bataille: the " + missing.size() + " object(s) without descriptor are refused by /bataille place with"
				+ " the French message, nothing placed (" + refused + ")" + (wrong.isEmpty() ? "" : " " + wrong));
		if (!missing.isEmpty()) {
			TentType t = null;
			for (TentType o : BatailleTypes.ALL) {
				if (!BatailleTypes.available(o)) {
					t = o;
					break;
				}
			}
			Object[] r = useItem(server, t, slot(t));
			check.accept(Boolean.FALSE.equals(r[0]) && Boolean.FALSE.equals(r[1]) && Boolean.TRUE.equals(r[2]),
					"bataille: the item of " + t.id() + " (no descriptor) is refused: accepted " + r[0] + ", placed " + r[1] + ", item kept " + r[2]);
			log.accept("bataille: refusal message: " + BatailleTypes.unavailableMessage(t));
		} else {
			log.accept("bataille: every descriptor is there: the refusal of a missing one is not exercised in game (JUnit covers it)");
		}
		if (ready.isEmpty()) {
			log.accept("bataille: no battlefield model in this build yet: placement, collisions, effects and screenshots not exercised");
			shot.accept("bataille_0_aucun_modele");
			server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 16, Z - 16, FAR_X + 8, FAR_Z + 8));
			context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
			return;
		}

		// ---- the models of the present ones on the client
		Object[] models = context.computeOnClient((MinecraftClient c) -> {
			int loaded = 0;
			List<String> absent = new ArrayList<>();
			for (TentType t : ready) {
				if (TentModels.get(t) != null) {
					loaded++;
				} else {
					absent.add(t.id());
				}
			}
			return new Object[] {loaded, absent.size() > 6 ? absent.subList(0, 6) + "..." : absent.toString()};
		});
		check.accept(Integer.valueOf(ready.size()).equals(models[0]), "bataille: the objects with a descriptor have their model on the client ("
				+ models[0] + " of " + ready.size() + "; missing: " + models[1] + ")");

		// ---- one placed by a survival player's right click (the smallest present), one facing west, the others by command
		TentType byHand = null, turned = null;
		for (TentType t : ready) {
			TentType.Box e = t.extent();
			if (byHand == null || e.width() * e.depth() < byHand.extent().width() * byHand.extent().depth()) {
				byHand = t;
			}
		}
		for (TentType t : ready) {
			if (t != byHand && BatailleTypes.firstLooks().contains(t) && (turned == null || t.colliders().size() > turned.colliders().size())) {
				turned = t;
			}
		}
		{
			Object[] r = JungleGameTest.clickPlace(context, server, byHand, slot(byHand));
			check.accept(Boolean.TRUE.equals(r[0]) && "south".equals(r[1]),
					"bataille: " + byHand.id() + " placed by the right click of a survival player, facing him (" + r[1] + ")");
			check.accept(Boolean.TRUE.equals(r[2]), "bataille: " + byHand.id() + " the survival player's item is spent");
		}
		server.runCommand("gamemode creative @a");
		for (TentType t : ready) {
			if (t != byHand) {
				Object[] r = command(server, String.format(Locale.ROOT, "bataille place %s %s %s", t.id(), pos(slot(t)), t == turned ? "west" : "south"));
				if (!Integer.valueOf(1).equals(r[0])) {
					log.accept("bataille: /bataille place " + t.id() + " refused: " + r[1]);
				}
			}
		}
		context.waitTicks(5);
		int placed = 0;
		for (TentType t : ready) {
			String facing = t == turned ? "west" : "south";
			int quarter = t == turned ? TentType.WEST : TentType.SOUTH;
			TentType.Box e = t.extent(quarter);
			Object[] s = state(server, t, slot(t));
			boolean collide = Boolean.TRUE.equals(s[0]) && collides(server, t, slot(t), quarter);
			boolean ok = Boolean.TRUE.equals(s[0]) && facing.equals(s[1]) && Boolean.TRUE.equals(s[2]) && Boolean.TRUE.equals(s[3])
					&& Integer.valueOf(t.light()).equals(s[4]) && Integer.valueOf(quarter).equals(s[5]) && Boolean.TRUE.equals(s[6]) && collide;
			check.accept(ok, String.format(Locale.ROOT, "bataille: %s placed (%s, facing %s), block entity %s, collisions %s (%d box(es) %s, answering %s),"
					+ " light %s (%.1f x %.1f x %.1f)", t.id(), s[0], s[1], s[2], s[3], t.colliders().size(), s[6], collide, s[4], e.width(), e.height(),
					e.depth()));
			placed += ok ? 1 : 0;
		}
		check.accept(placed == ready.size(), "bataille: the " + ready.size() + " objects with a descriptor are placed (" + placed + ")");
		if (turned != null) {
			Object[] s = state(server, turned, slot(turned));
			check.accept("west".equals(s[1]) && Integer.valueOf(TentType.WEST).equals(s[5]) && Boolean.TRUE.equals(s[6]),
					"bataille: " + turned.id() + " placed facing west, its collision boxes turned a quarter (" + s[1] + ", " + turned.colliders().size() + " box(es))");
		}
		world.waitForChunksRender();
		// seen from near each group (the board, the colours): the client knows the chunks round the player only
		List<String> unknown = new ArrayList<>();
		for (int s = 1; s <= BatailleTypes.SERIES; s++) {
			unknown.addAll(clientSees(context, server, world, onBoard(ready, true, s), true));
			unknown.addAll(clientSees(context, server, world, onBoard(ready, false, s), true));
		}
		check.accept(unknown.isEmpty(), "bataille: the placed objects are known to the client (block entities, collisions predicted)"
				+ (unknown.isEmpty() ? "" : "; not known: " + (unknown.size() > 6 ? unknown.subList(0, 6) + "..." : unknown)));

		// ---- an adventure player cannot break one
		TentType first = ready.get(0);
		BlockPos firstAt = slot(first);
		server.runCommand("gamemode adventure @a");
		tp(server, firstAt.getX() + 0.5, Y, firstAt.getZ() + 0.5 + first.extent().z1() + 1.5, 180, 30);
		context.waitTicks(3);
		boolean broke = server.computeOnServer(srv -> JungleGameTest.player(srv).interactionManager.tryBreakBlock(firstAt));
		Object[] after = state(server, first, firstAt);
		check.accept(!broke && Boolean.TRUE.equals(after[0]) && Boolean.TRUE.equals(after[3]),
				"bataille: an adventure player cannot break a decoration (" + broke + ", still there: " + after[0] + ")");

		// ---- the effects: near a fire (particles, the soft crackle), the burnt carts' smoke only with cartSmoke, the animation
		server.runCommand("gamemode spectator @a");
		TentType fire = null;
		for (String key : new String[] {"epave_feu", "feu_camp", "camp_abandonne"}) {
			TentType t = BatailleTypes.get(key);
			if (fire == null && t != null && BatailleTypes.available(t)) {
				fire = t;
			}
		}
		if (fire != null) {
			TentType fireType = fire;
			// particles expected from its own points, or (the campfire, the wreckage) from its usual smoke when it has none
			boolean hasPoints = context.computeOnClient((MinecraftClient c) -> rig(fireType) != null && !rig(fireType).points.isEmpty());
			boolean emits = hasPoints || !"camp_abandonne".equals(BatailleTypes.nameOf(fire).key());
			BlockPos f = slot(fire);
			long spawned0 = context.computeOnClient((MinecraftClient c) -> NecroEffects.batailleSpawned);
			long crackle0 = context.computeOnClient((MinecraftClient c) -> NecroEffects.batailleCrackles);
			long anim0 = context.computeOnClient((MinecraftClient c) -> NecroRenderer.batailleAnimatedFrames);
			context.runOnClient((MinecraftClient c) -> NecroEffects.promptSounds = true);
			look(server, f.getX() + 0.5, Y + 3.5, f.getZ() + 8, f.getX() + 0.5, Y + 1.0, f.getZ() + 0.5);
			context.waitTicks(120);
			context.runOnClient((MinecraftClient c) -> NecroEffects.promptSounds = false);
			long spawned = context.computeOnClient((MinecraftClient c) -> NecroEffects.batailleSpawned) - spawned0;
			long crackles = context.computeOnClient((MinecraftClient c) -> NecroEffects.batailleCrackles) - crackle0;
			long anim = context.computeOnClient((MinecraftClient c) -> NecroRenderer.batailleAnimatedFrames) - anim0;
			String kinds = context.computeOnClient((MinecraftClient c) -> {
				StringBuilder b = new StringBuilder();
				for (NecroRig.Fx k : NecroRig.Fx.values()) {
					b.append(k.name().toLowerCase(Locale.ROOT)).append(' ').append(NecroEffects.BY_KIND[k.ordinal()]).append(", ");
				}
				NecroRig r = rig(fireType);
				return b + "model points " + (r == null ? "none" : r.points.size()) + ", animated " + (r != null && r.animated());
			});
			log.accept("bataille effects near " + fire.id() + ": " + spawned + " particle(s), " + crackles + " crackle(s), " + anim
					+ " animated frame(s) in 6 s; particles by kind so far: " + kinds);
			if (emits) {
				check.accept(spawned > 0 && spawned < 6 * 3 * 30, "bataille: discreet particles near " + fire.id() + " (" + spawned + " in 6 s)");
			} else {
				check.accept(spawned < 6 * 3 * 30, "bataille: discreet particles near " + fire.id() + " (" + spawned + " in 6 s; its model has no point)");
			}
			check.accept(crackles > 0, "bataille: the soft crackle of the fire near " + fire.id() + " (" + crackles + ")");
			shot.accept("bataille_3_feu_pres");
		} else {
			log.accept("bataille: no fire among the present models (campfire, burning wreckage, camp): particles and crackle not exercised");
		}
		// an animated one (cloth, flames, lanterns) moves near, and is drawn still with the setting "animation" off
		TentType animated = null;
		for (TentType t : ready) {
			boolean moves = context.computeOnClient((MinecraftClient c) -> rig(t) != null && rig(t).animated());
			if (animated == null && moves) {
				animated = t;
			}
		}
		if (animated != null) {
			BlockPos ap = slot(animated);
			look(server, ap.getX() + 0.5, Y + 4, ap.getZ() + 9, ap.getX() + 0.5, Y + 1, ap.getZ() + 0.5);
			context.waitTicks(10);
			long anim0 = context.computeOnClient((MinecraftClient c) -> NecroRenderer.batailleAnimatedFrames);
			context.waitTicks(40);
			long anim = context.computeOnClient((MinecraftClient c) -> NecroRenderer.batailleAnimatedFrames) - anim0;
			check.accept(anim > 0, "bataille: the animated bones of " + animated.id() + " move near (" + anim + " animated frames)");
			context.runOnClient((MinecraftClient c) -> ConfigManager.server().bataille.animation = false);
			context.waitTicks(5);
			long still0 = context.computeOnClient((MinecraftClient c) -> NecroRenderer.batailleAnimatedFrames);
			context.waitTicks(20);
			long stillAnim = context.computeOnClient((MinecraftClient c) -> NecroRenderer.batailleAnimatedFrames) - still0;
			context.runOnClient((MinecraftClient c) -> ConfigManager.server().bataille.animation = true);
			check.accept(stillAnim == 0, "bataille: with the setting animation off they are drawn still (" + stillAnim + " animated frames)");
		} else {
			log.accept("bataille: no animated bone in the present models: the animation not exercised");
		}
		// the burnt carts' smoke: none by default, some with cartSmoke on
		TentType cart = null;
		for (TentType t : ready) {
			boolean smokes = context.computeOnClient((MinecraftClient c) -> hasPoint(rig(t), NecroRig.Fx.CARTSMOKE));
			if (cart == null && smokes) {
				cart = t;
			}
		}
		if (cart != null) {
			BlockPos cp = slot(cart);
			int k = NecroRig.Fx.CARTSMOKE.ordinal();
			look(server, cp.getX() + 0.5, Y + 3, cp.getZ() + 7, cp.getX() + 0.5, Y + 1, cp.getZ() + 0.5);
			// three times the particles for this check (a single smoke point among many would rarely emit in a few seconds)
			context.runOnClient((MinecraftClient c) -> {
				ConfigManager.server().bataille.cartSmoke = false;
				ConfigManager.server().bataille.particleChance = 3.0;
			});
			context.waitTicks(10);
			long off0 = context.computeOnClient((MinecraftClient c) -> NecroEffects.BY_KIND[k]);
			context.waitTicks(100);
			long off = context.computeOnClient((MinecraftClient c) -> NecroEffects.BY_KIND[k]) - off0;
			context.runOnClient((MinecraftClient c) -> ConfigManager.server().bataille.cartSmoke = true);
			long on0 = context.computeOnClient((MinecraftClient c) -> NecroEffects.BY_KIND[k]);
			context.waitTicks(300);
			long on = context.computeOnClient((MinecraftClient c) -> NecroEffects.BY_KIND[k]) - on0;
			context.runOnClient((MinecraftClient c) -> {
				ConfigManager.server().bataille.cartSmoke = false;
				ConfigManager.server().bataille.particleChance = 1.0;
			});
			log.accept("bataille cart smoke near " + cart.id() + ": " + off + " puff(s) in 5 s with cartSmoke off, " + on + " in 15 s with it on");
			check.accept(off == 0, "bataille: no smoke from the burnt cart " + cart.id() + " with cartSmoke off (the default) (" + off + ")");
			check.accept(on > 0, "bataille: the burnt cart " + cart.id() + " smokes with cartSmoke on (" + on + ")");
		} else {
			log.accept("bataille: no present model with fx_cartsmoke points: the cartSmoke setting not exercised");
		}

		// ---- 1.40.0: the siege engines' triggered animations
		animations(context, server, world, check, log, shot, ready);

		// ---- screenshots: the board of the thirty by day and at night (drawn from farther than usual for them), the colours
		double render = context.computeOnClient((MinecraftClient c) -> ConfigManager.server().bataille.renderDistance);
		context.runOnClient((MinecraftClient c) -> ConfigManager.server().bataille.renderDistance = SHOT_RENDER_DISTANCE);
		look(server, MID_X, Y + 30, Z + (ROWS - 1) * ROW + 8, MID_X, Y, MID_Z);
		context.waitTicks(40);
		world.waitForChunksRender();
		shot.accept("bataille_1_planche_jour");
		server.runCommand("time set 18000");
		context.waitTicks(30);
		shot.accept("bataille_2_planche_nuit");
		server.runCommand("time set 6000");
		look(server, X + STEP, Y + 12, Z + (ROWS - 1) * ROW + 14, X + STEP, Y + 1, MID_Z + ROW / 2);
		context.waitTicks(20);
		shot.accept("bataille_4_planche_gauche_pres");
		look(server, X + 4 * STEP, Y + 12, Z + (ROWS - 1) * ROW + 14, X + 4 * STEP, Y + 1, MID_Z + ROW / 2);
		context.waitTicks(20);
		shot.accept("bataille_5_planche_droite_pres");
		int colorsMid = COLORS_X + (COLORS_PER_ROW - 1) * COLOR_STEP / 2;
		look(server, colorsMid, Y + 18, Z + 2 * ROW + 20, colorsMid, Y + 1, Z + ROW);
		context.waitTicks(30);
		world.waitForChunksRender();
		shot.accept("bataille_6_couleurs_a");
		look(server, colorsMid, Y + 18, Z + 5 * ROW + 20, colorsMid, Y + 1, Z + 4 * ROW);
		context.waitTicks(30);
		world.waitForChunksRender();
		shot.accept("bataille_6_couleurs_b");
		// 1.40.0: series 2's board of thirty by day and at night
		if (ready.stream().anyMatch(t -> series(t) == 2)) {
			look(server, MID2_X, Y + 34, Z2 + (ROWS - 1) * ROW2 + 12, MID2_X, Y, MID2_Z);
			context.waitTicks(40);
			world.waitForChunksRender();
			shot.accept("bataille_8_siege_planche_jour");
			server.runCommand("time set 18000");
			context.waitTicks(30);
			shot.accept("bataille_8_siege_planche_nuit");
			server.runCommand("time set 6000");
			look(server, MID2_X, Y + 16, Z2 + ROW2 + 16, MID2_X, Y + 2, Z2 + ROW2 / 2);
			context.waitTicks(30);
			world.waitForChunksRender();
			shot.accept("bataille_8_siege_planche_pres");
			int colors2 = COLORS_X + (COLORS_PER_ROW - 1) * COLOR2_STEP / 2;
			look(server, colors2, Y + 22, Z2 + 3 * COLOR2_ROW + 22, colors2, Y + 1, Z2 + 2 * COLOR2_ROW);
			context.waitTicks(30);
			world.waitForChunksRender();
			shot.accept("bataille_8_siege_couleurs");
		} else {
			log.accept("bataille: no series 2 model in this build yet: its board not photographed");
		}
		context.runOnClient((MinecraftClient c) -> ConfigManager.server().bataille.renderDistance = render);

		// ---- the commands: /tent list and /bataille list see them, types, nearest, deplacer, remove, /tent remove
		server.runCommand("gamemode creative @a");
		int listed = server.computeOnServer(srv -> {
			int n = 0;
			for (TentCollisions.Placed p : TentCollisions.all(srv.getOverworld())) {
				n += p.type().isBataille() ? 1 : 0;
			}
			return n;
		});
		check.accept(listed >= placed, "bataille: the placed ones are known to the collision registry (" + listed + ")");
		Object[] list = command(server, "bataille list");
		Object[] types = command(server, "bataille types");
		Object[] nearest = command(server, "bataille nearest");
		server.runCommand("tent list");
		check.accept(Integer.valueOf(listed).equals(list[0]) && Integer.valueOf(fr.medievalships.core.TentTypes.BATAILLE.size()).equals(types[0])
				&& Integer.valueOf(1).equals(nearest[0]),
				"bataille: /bataille list (" + list[0] + "), /bataille types (" + types[0] + "), /bataille nearest (" + nearest[0] + ")");
		TentType moving = byHand;
		BlockPos from = slot(moving), to = new BlockPos(MID_X, Y, Z + ROWS * ROW + 2);
		Object[] mv = command(server, String.format(Locale.ROOT, "bataille deplacer %s %s north", pos(from), pos(to)));
		context.waitTicks(3);
		Object[] moved = state(server, moving, to);
		check.accept(Boolean.TRUE.equals(moved[0]) && "north".equals(moved[1]) && Boolean.TRUE.equals(moved[6])
				&& JungleGameTest.nothingLeft(server, moving, from), "bataille: /bataille deplacer moves " + moving.id() + " (now at " + to.toShortString()
						+ " facing " + moved[1] + ", nothing left where it was; " + mv[1] + ")");
		server.runCommand("bataille remove " + pos(to));
		context.waitTicks(3);
		check.accept(JungleGameTest.nothingLeft(server, moving, to), "bataille: /bataille remove x y z, nothing left");
		// /bataille remove refuses what is not a battlefield decoration: a street lantern is left alone (then /tent remove takes it)
		BlockPos street = to.add(STEP, 0, 0);
		server.runCommand(String.format(Locale.ROOT, "tent place deco_lanterne %s south", pos(street)));
		context.waitTicks(3);
		Object[] notMine = command(server, "bataille remove " + pos(street));
		boolean kept = server.computeOnServer(srv -> TentCollisions.at(srv.getOverworld(), street) != null);
		server.runCommand("tent remove " + pos(street));
		context.waitTicks(3);
		boolean gone = server.computeOnServer(srv -> TentCollisions.at(srv.getOverworld(), street) == null);
		check.accept(kept && gone && Integer.valueOf(-1).equals(notMine[0]),
				"bataille: /bataille remove leaves a street decoration alone (" + kept + ", \"" + notMine[1] + "\"), /tent remove takes it (" + gone + ")");
		int k = 0;
		for (TentType t : ready) {
			if (t != moving) {
				server.runCommand((k++ % 2 == 0 ? "bataille remove " : "tent remove ") + pos(slot(t)));
			}
		}
		context.waitTicks(10);
		boolean clean = true;
		for (TentType t : ready) {
			clean &= JungleGameTest.nothingLeft(server, t, slot(t));
		}
		check.accept(clean, "bataille: /bataille remove and /tent remove take them all away, nothing left (block, collision, block entity, item)");
		List<String> left = new ArrayList<>();
		for (int s = 1; s <= BatailleTypes.SERIES; s++) {
			left.addAll(clientSees(context, server, world, onBoard(ready, true, s), false));
			left.addAll(clientSees(context, server, world, onBoard(ready, false, s), false));
		}
		check.accept(left.isEmpty(), "bataille: removed on the client too" + (left.isEmpty() ? "" : "; still there: "
				+ (left.size() > 6 ? left.subList(0, 6) + "..." : left)));
		server.runCommand("gamemode spectator @a");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 16, Z - 16, FAR_X + 8, FAR_Z + 8));
		// 1.41.0: the interactive siege engines, ammunition and battle events, on their own platform
		SiegeGameTest.run(context, server, world, check, log, shot);
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
	}

	// ------------------------------------------------------------------ 1.40.0: the triggered animations

	/** The server's state of the block entity at an anchor: {animation or "", start tick, loop, world time}. */
	private static Object[] animState(TestServerContext server, BlockPos a) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			return w.getBlockEntity(a) instanceof NecroBlockEntity be
					? new Object[] {be.animation() == null ? "" : be.animation(), be.animationStart(), be.animationLoop(), w.getTime()}
					: new Object[] {"(pas d'entité)", -1L, false, w.getTime()};
		});
	}

	/** The client's state of the block entity at an anchor: {animation or "", start tick, loop}. */
	private static Object[] clientAnimState(ClientGameTestContext context, BlockPos a) {
		return context.computeOnClient((MinecraftClient c) -> c.world != null && c.world.getBlockEntity(a) instanceof NecroBlockEntity be
				? new Object[] {be.animation() == null ? "" : be.animation(), be.animationStart(), be.animationLoop()}
				: new Object[] {"(pas d'entité)", -1L, false});
	}

	private static long clientLong(ClientGameTestContext context, java.util.function.Supplier<Long> read) {
		return context.computeOnClient((MinecraftClient c) -> read.get());
	}

	/**
	 * Every animation of every animated model among the present ones (one placed look per model, its first): started by
	 * {@code /bataille anim}, its state on the server and on the client, sampled near, its events played; then
	 * {@code boucle}, {@code siegeAnimations} off and far away drawn still, {@code stop}; the red messages; no entity made.
	 */
	static void animations(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot, List<TentType> ready) {
		List<TentType> engines = new ArrayList<>();
		Set<String> models = new HashSet<>();
		TentType still = null;
		for (TentType t : ready) {
			if (BatailleTypes.clips(t).isEmpty()) {
				still = still == null ? t : still;
			} else if (models.add(t.model())) {
				engines.add(t);
			}
		}
		// a model without animation, a position without decoration: refused in red
		if (still != null) {
			Object[] r = command(server, "bataille anim " + pos(slot(still)) + " tir");
			check.accept(Integer.valueOf(-1).equals(r[0]) && BatailleTypes.animationProblem(still, "tir").equals(r[1]),
					"bataille anim: refused for " + still.id() + ", a model without animation (\"" + r[1] + "\")");
		}
		BlockPos empty = new BlockPos(X - 4, Y, Z - 4);
		Object[] none = command(server, "bataille anim " + pos(empty) + " tir");
		check.accept(Integer.valueOf(-1).equals(none[0]) && String.valueOf(none[1]).startsWith("Pas de décoration de champ de bataille en "),
				"bataille anim: refused where there is no decoration (\"" + none[1] + "\")");
		if (engines.isEmpty()) {
			log.accept("bataille anim: no animated model in this build yet: the triggered animations not exercised in game (JUnit covers their timing)");
			return;
		}
		log.accept("bataille anim: " + engines.size() + " animated model(s): " + engines.stream().map(t -> t.id() + " "
				+ SiegeAnimation.names(BatailleTypes.clips(t))).toList());
		server.runCommand("gamemode spectator @a");
		boolean firstEngine = true;
		for (TentType t : engines) {
			BlockPos a = slot(t);
			List<SiegeAnimation.Clip> clips = BatailleTypes.clips(t);
			Set<String> names = new HashSet<>();
			clips.forEach(c -> names.add(c.name()));
			boolean same = context.computeOnClient((MinecraftClient c) -> TentModels.get(t) != null && TentModels.get(t).animations.keySet().equals(names));
			check.accept(same, "bataille anim: " + t.id() + " the client's model has the server's animations (" + names + ")");
			// the camera south of it, within the animation and effects distances
			look(server, a.getX() + 0.5, Y + 5, a.getZ() + 12.5, a.getX() + 0.5, Y + 2, a.getZ() + 0.5);
			context.waitTicks(15);
			Object[] list = command(server, "bataille anims " + pos(a));
			check.accept(Integer.valueOf(clips.size()).equals(list[0]), "bataille anims: " + t.id() + " lists its " + clips.size() + " animation(s) ("
					+ list[0] + ")");
			Object[] bad = command(server, "bataille anim " + pos(a) + " inexistante");
			check.accept(Integer.valueOf(-1).equals(bad[0]) && BatailleTypes.animationProblem(t, "inexistante").equals(bad[1]),
					"bataille anim: " + t.id() + " an animation its model has not is refused in red (\"" + bad[1] + "\")");
			for (SiegeAnimation.Clip clip : clips) {
				SiegeAnimation.Spec spec = BatailleTypes.anims(t).get(clip.name());
				int expected = spec == null ? 0 : spec.events().size();
				long ev0 = clientLong(context, () -> NecroEffects.siegeEvents);
				long sounds0 = clientLong(context, () -> NecroEffects.siegeEventSounds);
				long frames0 = clientLong(context, () -> NecroRenderer.siegeAnimatedFrames);
				Object[] r = command(server, "bataille anim " + pos(a) + " " + clip.name());
				Object[] st = animState(server, a);
				boolean started = Integer.valueOf(1).equals(r[0]) && clip.name().equals(st[0]) && Boolean.FALSE.equals(st[2])
						&& Math.abs((Long) st[3] - (Long) st[1]) <= 2;
				check.accept(started, "bataille anim: " + t.id() + " " + clip.name() + " started, the block entity keeps it (" + st[0] + ", tick " + st[1]
						+ ", loop " + st[2] + ")" + (r[1].toString().isEmpty() ? "" : " " + r[1]));
				context.waitTicks(5);
				Object[] cs = clientAnimState(context, a);
				check.accept(clip.name().equals(cs[0]) && st[1].equals(cs[1]), "bataille anim: " + t.id() + " " + clip.name()
						+ " synced to the client (" + cs[0] + ", tick " + cs[1] + ")");
				boolean cycles = SiegeAnimation.cycles(clip.loop(), false);
				double play = cycles ? Math.min(Math.max(clip.length(), 1.0) * 1.5, 6.0) : clip.length();
				int ticks = (int) Math.ceil(play * 20) + 12;
				if ("trebuchet".equals(BatailleTypes.nameOf(t).key()) && "tir".equals(clip.name())) {
					// the trebuchet mid-shot, seen from the side: the arm swung, the stone on its way
					look(server, a.getX() + 22.5, Y + 9, a.getZ() + 8.5, a.getX() + 0.5, Y + 4, a.getZ() + 6.5);
					int half = Math.max(1, (int) Math.round(clip.length() * 20 * 0.45) - 5);
					context.waitTicks(half);
					shot.accept("bataille_9_trebuchet_tir");
					ticks -= half + 5;
					look(server, a.getX() + 0.5, Y + 5, a.getZ() + 12.5, a.getX() + 0.5, Y + 2, a.getZ() + 0.5);
				}
				context.waitTicks(Math.max(1, ticks));
				long ev = clientLong(context, () -> NecroEffects.siegeEvents) - ev0;
				long snd = clientLong(context, () -> NecroEffects.siegeEventSounds) - sounds0;
				long frames = clientLong(context, () -> NecroRenderer.siegeAnimatedFrames) - frames0;
				check.accept(frames > 0, "bataille anim: " + t.id() + " " + clip.name() + " sampled by the renderer near (" + frames + " frames)");
				boolean events = cycles ? ev >= expected : ev == expected;
				check.accept(events, "bataille anim: " + t.id() + " " + clip.name() + " (" + clip.loop().french()
						+ ", " + clip.length() + " s): " + ev + " event(s) played of " + expected + " declared, " + snd + " sound(s)");
				if ("trebuchet".equals(BatailleTypes.nameOf(t).key()) && "tir".equals(clip.name())) {
					shot.accept("bataille_9_trebuchet_apres_tir");
				}
			}
			log.accept("bataille anim: events by type so far: " + NecroEffects.SIEGE_EVENTS + ", dust particles " + NecroEffects.siegeEventDust);
			// boucle: the first one again, looping
			SiegeAnimation.Clip first = clips.get(0);
			Object[] r = command(server, "bataille anim " + pos(a) + " " + first.name() + " boucle");
			context.waitTicks(5);
			Object[] st = animState(server, a), cs = clientAnimState(context, a);
			check.accept(Integer.valueOf(1).equals(r[0]) && first.name().equals(st[0]) && Boolean.TRUE.equals(st[2]) && Boolean.TRUE.equals(cs[2]),
					"bataille anim: " + t.id() + " " + first.name() + " boucle: looping on the server (" + st[2] + ") and the client (" + cs[2] + ")");
			if (firstEngine) {
				// with siegeAnimations off, then beyond the animation distance: drawn still, nothing sampled
				context.runOnClient((MinecraftClient c) -> ConfigManager.server().bataille.siegeAnimations = false);
				context.waitTicks(3);
				long f0 = clientLong(context, () -> NecroRenderer.siegeAnimatedFrames), s0 = clientLong(context, () -> NecroRenderer.siegeStillFrames);
				context.waitTicks(20);
				long f1 = clientLong(context, () -> NecroRenderer.siegeAnimatedFrames) - f0, s1 = clientLong(context, () -> NecroRenderer.siegeStillFrames) - s0;
				context.runOnClient((MinecraftClient c) -> ConfigManager.server().bataille.siegeAnimations = true);
				check.accept(f1 == 0 && s1 > 0, "bataille anim: with siegeAnimations off " + t.id() + " is drawn still (" + f1 + " sampled, " + s1
						+ " still frames)");
				double far = context.computeOnClient((MinecraftClient c) -> ConfigManager.server().bataille.animationDistance) + 12;
				look(server, a.getX() + 0.5, Y + 6, a.getZ() + 0.5 + far, a.getX() + 0.5, Y + 2, a.getZ() + 0.5);
				context.waitTicks(10);
				long g0 = clientLong(context, () -> NecroRenderer.siegeAnimatedFrames), h0 = clientLong(context, () -> NecroRenderer.siegeStillFrames);
				long e0 = clientLong(context, () -> NecroEffects.siegeEvents);
				context.waitTicks(30);
				long g1 = clientLong(context, () -> NecroRenderer.siegeAnimatedFrames) - g0, h1 = clientLong(context, () -> NecroRenderer.siegeStillFrames) - h0;
				long e1 = clientLong(context, () -> NecroEffects.siegeEvents) - e0;
				check.accept(g1 == 0 && h1 > 0 && e1 == 0, String.format(Locale.ROOT, "bataille anim: %s beyond the animation distance (%.0f blocks) drawn still"
						+ " (%d sampled, %d still frames, %d events)", t.id(), far, g1, h1, e1));
				look(server, a.getX() + 0.5, Y + 5, a.getZ() + 12.5, a.getX() + 0.5, Y + 2, a.getZ() + 0.5);
				// execute positioned ... nearest: the engine itself
				// (it was looping: started again without boucle, it no longer loops)
				server.runCommand(String.format(Locale.ROOT, "execute positioned %d %d %d run bataille anim nearest %s", a.getX(), a.getY(), a.getZ(),
						first.name()));
				context.waitTicks(2);
				Object[] near = animState(server, a);
				check.accept(first.name().equals(near[0]) && Boolean.FALSE.equals(near[2]),
						"bataille anim nearest: from a command block's position, " + t.id() + " started again (" + near[0] + ", loop " + near[2] + ")");
				firstEngine = false;
			}
			// stop: back to rest, on the server and the client; a second stop changes nothing
			Object[] stop = command(server, "bataille anim " + pos(a) + " stop");
			context.waitTicks(5);
			Object[] rest = animState(server, a), crest = clientAnimState(context, a);
			Object[] again = command(server, "bataille anim " + pos(a) + " stop");
			check.accept(Integer.valueOf(1).equals(stop[0]) && "".equals(rest[0]) && "".equals(crest[0]) && Integer.valueOf(0).equals(again[0]),
					"bataille anim: " + t.id() + " stop: at rest on the server (\"" + rest[0] + "\") and the client (\"" + crest[0] + "\"), a second stop "
							+ again[0]);
		}
		// nothing but the drawing changed: no entity made round the boards (projectile, item, falling block...), the engines still there
		int entities = server.computeOnServer(srv -> srv.getOverworld().getOtherEntities(null, new Box(X - 10, GROUND - 2, Z - 10, FAR_X + 30, GROUND + 40,
				FAR_Z + 30), e -> !(e instanceof net.minecraft.entity.LivingEntity)).size());
		boolean there = true;
		for (TentType t : engines) {
			there &= Boolean.TRUE.equals(state(server, t, slot(t))[0]);
		}
		check.accept(entities == 0 && there, "bataille anim: no entity made (" + entities + "), the engines unchanged (" + there + ")");
	}

	// ------------------------------------------------------------------ across a restart (solo)

	/** The ones kept across the restart, preferred in this order when present. */
	private static final String[][] RESTART_PREFERRED = {{"feu_camp", null}, {"tente_dechiree", "bleu"}, {"banniere_bataille", "noir"}, {"tour_guet", null},
			{"epave_feu", null}, {"charrette_detruite", "vert"}, {"bouclier", "blanc"}, {"mur_effondre", null}};
	private static final String[] RESTART_FACINGS = {"south", "west", "north", "east"};
	/** The objects placed before the restart (same JVM: kept for {@link #afterRestart}). */
	private static final List<TentType> KEPT = new ArrayList<>();
	/** 1.40.0: an engine kept across the restart in a held animation (its last pose), and that animation; null: none. */
	private static TentType keptEngine;
	private static String keptAnimation;

	private static BlockPos restartPos(int k) {
		return RESTART.add(k * 12, 0, 0);
	}

	private static List<TentType> restartChoice() {
		List<TentType> out = new ArrayList<>();
		for (String[] p : RESTART_PREFERRED) {
			TentType t = p[1] == null ? BatailleTypes.get(p[0]) : BatailleTypes.get(p[0], BatailleTypes.Color.bySuffix(p[1]));
			if (out.size() < 4 && t != null && BatailleTypes.available(t)) {
				out.add(t);
			}
		}
		for (TentType t : available()) {
			if (out.size() < 4 && !out.contains(t)) {
				out.add(t);
			}
		}
		return out;
	}

	/** Before the restart: up to four battlefield objects (among the present ones), each facing its own way. */
	public static void beforeRestart(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check) {
		// 1.41.0: an engine's state and yaw, a stock's count, an event, across the restart
		SiegeGameTest.beforeRestart(context, server, check);
		KEPT.clear();
		KEPT.addAll(restartChoice());
		if (KEPT.isEmpty()) {
			System.out.println("[medievalships-test] bataille: no battlefield model in this build: nothing kept across the restart");
			return;
		}
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART.getX() - 10, RESTART.getZ() - 10, RESTART.getX() + 66,
				RESTART.getZ() + 10));
		context.waitTicks(10);
		JungleGameTest.platform(context, server, RESTART.getX() - 8, RESTART.getZ() - 8, RESTART.getX() + 60, RESTART.getZ() + 8);
		int placed = 0;
		for (int k = 0; k < KEPT.size(); k++) {
			TentType t = KEPT.get(k);
			server.runCommand(String.format(Locale.ROOT, "bataille place %s %s %s", t.id(), pos(restartPos(k)), RESTART_FACINGS[k]));
			context.waitTicks(2);
			placed += Boolean.TRUE.equals(state(server, t, restartPos(k))[0]) ? 1 : 0;
		}
		check.accept(placed == KEPT.size(), "bataille: " + KEPT.size() + " decoration(s) placed before the restart (" + placed + ")");
		// 1.40.0: an engine in a held animation (the first present with a "hold" one)
		keptEngine = null;
		keptAnimation = null;
		for (TentType t : available()) {
			for (SiegeAnimation.Clip c : BatailleTypes.clips(t)) {
				if (keptEngine == null && c.loop() == SiegeAnimation.Loop.HOLD) {
					keptEngine = t;
					keptAnimation = c.name();
				}
			}
		}
		if (keptEngine != null) {
			BlockPos e = restartPos(KEPT.size());
			server.runCommand(String.format(Locale.ROOT, "bataille place %s %s south", keptEngine.id(), pos(e)));
			context.waitTicks(2);
			server.runCommand("bataille anim " + pos(e) + " " + keptAnimation);
			context.waitTicks(2);
			Object[] st = animState(server, e);
			check.accept(keptAnimation.equals(st[0]), "bataille: " + keptEngine.id() + " held in " + keptAnimation + " before the restart (" + st[0] + ")");
		}
	}

	/** After the restart: they are there again, same type and facing, block entity and collisions; then removed. */
	public static void afterRestart(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> shot) {
		SiegeGameTest.afterRestart(context, server, check);
		if (KEPT.isEmpty()) {
			System.out.println("[medievalships-test] bataille: nothing was kept across the restart (no battlefield model in this build)");
			return;
		}
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART.getX() - 10, RESTART.getZ() - 10, RESTART.getX() + 66,
				RESTART.getZ() + 10));
		server.runCommand("gamemode spectator @a");
		look(server, RESTART.getX() + 18, Y + 8, RESTART.getZ() + 16, RESTART.getX() + 18, Y + 2, RESTART.getZ());
		context.waitTicks(40);
		world.waitForChunksRender();
		int found = 0;
		for (int k = 0; k < KEPT.size(); k++) {
			TentType t = KEPT.get(k);
			Object[] s = state(server, t, restartPos(k));
			boolean ok = Boolean.TRUE.equals(s[0]) && RESTART_FACINGS[k].equals(s[1]) && Boolean.TRUE.equals(s[2]) && Boolean.TRUE.equals(s[3])
					&& Boolean.TRUE.equals(s[6]) && Integer.valueOf(t.light()).equals(s[4]);
			check.accept(ok, "bataille: " + t.id() + " found again after the restart, facing " + s[1] + ", block entity and collisions");
			found += ok ? 1 : 0;
		}
		int n = KEPT.size();
		boolean client = context.computeOnClient((MinecraftClient c) -> {
			for (int k = 0; k < n; k++) {
				if (c.world == null || TentCollisions.at(c.world, restartPos(k)) == null || !(c.world.getBlockEntity(restartPos(k)) instanceof NecroBlockEntity)) {
					return false;
				}
			}
			return true;
		});
		check.accept(found == n && client, "bataille: the " + n + " are known to the client after the restart");
		if (keptEngine != null) {
			BlockPos e = restartPos(n);
			Object[] st = animState(server, e), cs = clientAnimState(context, e);
			check.accept(keptAnimation.equals(st[0]) && keptAnimation.equals(cs[0]), "bataille: " + keptEngine.id() + " still held in " + keptAnimation
					+ " after the restart, saved and sent to the client (server " + st[0] + ", client " + cs[0] + ")");
		}
		shot.accept("bataille_7_apres_redemarrage");
		for (int k = 0; k < n; k++) {
			server.runCommand("bataille remove " + pos(restartPos(k)));
		}
		if (keptEngine != null) {
			server.runCommand("bataille remove " + pos(restartPos(n)));
		}
		context.waitTicks(10);
		boolean clean = true;
		for (int k = 0; k < n; k++) {
			clean &= JungleGameTest.nothingLeft(server, KEPT.get(k), restartPos(k));
		}
		check.accept(clean, "bataille: removed after the restart, nothing left");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", RESTART.getX() - 10, RESTART.getZ() - 10, RESTART.getX() + 66,
				RESTART.getZ() + 10));
	}
}
