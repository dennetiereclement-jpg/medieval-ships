package fr.medievalships.test;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.block.BlockState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.ItemEntity;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemGroups;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.world.LightType;

import fr.medievalships.client.NecroEffects;
import fr.medievalships.client.render.NecroRenderer;
import fr.medievalships.client.render.TentModels;
import fr.medievalships.core.JungleTypes;
import fr.medievalships.core.TentType;
import fr.medievalships.jungle.Jungle;
import fr.medievalships.necro.NecroBlock;
import fr.medievalships.necro.NecroBlockEntity;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;
import fr.medievalships.tent.TentItem;

/**
 * In-game checks of the twenty jungle decorations (1.37.0), on a stone platform of the flat world at x {@value #X}: the
 * descriptors read; the tab "Décorations de jungle" with its twenty items; the models loaded on the client; three of them
 * placed by the right click of a survival player holding the item (the real client's use key: the item spent, the
 * decoration facing him), the seventeen others by {@code /jungle place}, each with its block, facing, block entity,
 * collision boxes (server and client) and light; the collisions walked by a survival player: on the collapsed rope bridge
 * and on the lookout platform he stays at the height of the floor (and, five seconds on the platform, is not taken for a
 * flying player by a dedicated server), he walks under the ruined arch and the natural arch, he climbs the platform's ladder
 * holding the forward key (his height rises up to the floor); an adventure player cannot break one; the animation drawn near
 * and still far; the particles and the ambient sounds counted near the baskets, the lanterns and the basin; screenshots of
 * the twenty by day and at night and closer views; {@code /tent list}, {@code /jungle list}, {@code /jungle deplacer},
 * {@code /jungle remove} (nothing left) and {@code /tent remove}. The solo run keeps four of them across a world restart
 * ({@link #beforeRestart}, {@link #afterRestart}); the dedicated server runs {@link #run} over the network. Called from
 * {@link ShipClientGameTest}.
 */
public final class JungleGameTest {
	/** Away from every other scenario (the necromantic decorations are at 11200 to 11370, the liquids at 12200). */
	private static final int X = 11700, Z = 0;
	private static final int GROUND = -60, Y = GROUND + 1;
	/** Two rows of ten decorations, ten blocks apart along x, the rows fourteen blocks apart. */
	private static final int STEP = 10, ROW = 14, PER_ROW = 10;
	/** Where the decorations kept across the restart stand. */
	private static final BlockPos RESTART = new BlockPos(X + 130, Y, Z);
	/** The three placed by a survival player's right click (small ones, reached from outside their extent). */
	private static final List<String> BY_HAND = List.of("totem_casse", "caisses_exploration", "paniers_tresses");

	private JungleGameTest() {
	}

	// ------------------------------------------------------------------ helpers (also used by NecroGameTest)

	static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	static void tp(TestServerContext server, double x, double y, double z, float yaw, float pitch) {
		server.runCommand(String.format(Locale.ROOT, "tp @p %.3f %.3f %.3f %.1f %.1f", x, y, z, yaw, pitch));
	}

	/** Puts the player's eye at (ex, ey, ez), looking at (tx, ty, tz). */
	static void look(TestServerContext server, double ex, double ey, double ez, double tx, double ty, double tz) {
		double dx = tx - ex, dy = ty - ey, dz = tz - ez;
		float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz));
		float pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.hypot(dx, dz)));
		tp(server, ex, ey - 1.62, ez, yaw, pitch);
	}

	static String pos(BlockPos p) {
		return p.getX() + " " + p.getY() + " " + p.getZ();
	}

	/**
	 * A decoration placed by the real client's right click: the player, in survival, stands south of the anchor just outside
	 * the decoration's extent, holding its item, and looks at the top of the ground block under the anchor; the use key is
	 * pressed. Returns {placed with that type, facing, item spent (main hand empty)}. The player is left in survival.
	 */
	static Object[] clickPlace(ClientGameTestContext context, TestServerContext server, TentType type, BlockPos a) {
		server.runCommand("gamemode survival @a");
		server.runCommand("item replace entity @p weapon.mainhand with medievalships:" + type.id());
		double d = Math.max(1.6, type.extent(TentType.SOUTH).z1() + 0.7);
		look(server, a.getX() + 0.5, a.getY() + 1.62, a.getZ() + 0.5 + d, a.getX() + 0.5, a.getY() + 0.001, a.getZ() + 0.5);
		context.waitTicks(12);
		context.getInput().pressKey(o -> o.useKey);
		context.waitTicks(8);
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			BlockState s = w.getBlockState(a);
			boolean ok = s.getBlock() instanceof TentBlock b && b.tentType() == type;
			return new Object[] {ok, ok ? s.get(TentBlock.FACING).asString() : s.getBlock().toString(), player(srv).getMainHandStack().isEmpty()};
		});
	}

	/** The decoration at an anchor on the server: {type ok, facing, block entity, registered, luminance, block light}. */
	static Object[] state(TestServerContext server, TentType type, BlockPos a) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			BlockState s = w.getBlockState(a);
			boolean ok = s.getBlock() instanceof NecroBlock b && b.tentType() == type;
			return new Object[] {ok, ok ? s.get(TentBlock.FACING).asString() : s.getBlock().toString(), w.getBlockEntity(a) instanceof NecroBlockEntity,
					TentCollisions.at(w, a) != null, s.getLuminance(), w.getLightLevel(LightType.BLOCK, a)};
		});
	}

	/** No decoration block, block entity, collision registration nor dropped item at an anchor. */
	static boolean nothingLeft(TestServerContext server, TentType type, BlockPos a) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			Box around = TentCollisions.worldExtent(type, a, 0).expand(3);
			return !(w.getBlockState(a).getBlock() instanceof TentBlock) && w.getBlockEntity(a) == null && TentCollisions.at(w, a) == null
					&& w.getEntitiesByClass(ItemEntity.class, around, x -> true).isEmpty();
		});
	}

	/** A flat stone floor with air above, in strips small enough for one fill command each (at most 32768 blocks). */
	static void platform(ClientGameTestContext context, TestServerContext server, int x0, int z0, int x1, int z1) {
		int depth = z1 - z0 + 1;
		int strip = Math.max(1, Math.min(30, 32768 / (depth * 11)));
		for (int x = x0; x <= x1; x += strip) {
			int xe = Math.min(x1, x + strip - 1);
			server.runCommand(String.format(Locale.ROOT, "fill %d -63 %d %d %d %d stone", x, z0, xe, GROUND, z1));
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d air", x, GROUND + 1, z0, xe, GROUND + 11, z1));
		}
		context.waitTicks(2);
	}

	/** The player's position {x, y, z, on ground (1/0)} as the client has it (what it predicts and sends). */
	static double[] clientPos(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> c.player == null ? new double[] {0, -999, 0, 0}
				: new double[] {c.player.getX(), c.player.getY(), c.player.getZ(), c.player.isOnGround() ? 1 : 0});
	}

	/**
	 * The floor of a decoration (facing south): its widest raised collision box no thicker than 0.75 (a bridge's or a
	 * platform's planks), or null when its descriptor has none.
	 */
	static TentType.Box floorOf(TentType t) {
		TentType.Box best = null;
		for (TentType.Box b : t.colliders(TentType.SOUTH)) {
			if (b.height() <= 0.75 && b.y1() >= 0.3 && (best == null || b.width() * b.depth() > best.width() * best.depth())) {
				best = b;
			}
		}
		return best;
	}

	/**
	 * The walkway of a decoration (facing south): its collision boxes lifted off the ground (not the feet of the posts), no
	 * thicker than 0.75, at least 0.6 wide both ways (planks, a floor), the ones a player walks on; empty when its descriptor
	 * has none.
	 */
	static List<TentType.Box> walkway(TentType t) {
		List<TentType.Box> out = new ArrayList<>();
		for (TentType.Box b : t.colliders(TentType.SOUTH)) {
			if (b.height() <= 0.75 && b.y0() >= 0.25 && b.width() >= 0.6 && b.depth() >= 0.6) {
				out.add(b);
			}
		}
		return out;
	}

	/**
	 * The local x (facing south) nearest the middle where a player (0.64 wide, 1.85 high) passes under a decoration from its
	 * front to its back through no collision box nor ladder rest, or NaN when there is none.
	 */
	static double passageX(TentType t) {
		TentType.Box e = t.extent(TentType.SOUTH);
		List<TentType.Box> solid = new ArrayList<>(t.colliders(TentType.SOUTH));
		solid.addAll(t.ladderBacks(TentType.SOUTH));
		for (double off = 0; off <= e.width() / 2; off += 0.05) {
			for (double x : new double[] {(e.x0() + e.x1()) / 2 + off, (e.x0() + e.x1()) / 2 - off}) {
				if (x - 0.32 < e.x0() + 0.05 || x + 0.32 > e.x1() - 0.05) {
					continue;
				}
				boolean free = true;
				for (TentType.Box b : solid) {
					free &= !(b.x1() > x - 0.32 && b.x0() < x + 0.32 && b.y1() > 0.05 && b.y0() < 1.85 && b.z1() > e.z0() - 0.01 && b.z0() < e.z1() + 0.01);
				}
				if (free) {
					return x;
				}
			}
		}
		return Double.NaN;
	}

	// ------------------------------------------------------------------ the scenario

	/** The anchor of decoration number {@code i} (0-19) of the rows. */
	private static BlockPos slot(int i) {
		return new BlockPos(X + (i % PER_ROW) * STEP, Y, Z + (i / PER_ROW) * ROW);
	}

	private static int index(String key) {
		for (int i = 0; i < JungleTypes.NAMES.size(); i++) {
			if (JungleTypes.NAMES.get(i).key().equals(key)) {
				return i;
			}
		}
		return -1;
	}

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world,
			BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot) {
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("effect clear @a");
		tp(server, X + 45, Y + 12, Z + 30, 180, 30);
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X - 16, Z - 16, X + 112, Z + 40));
		context.waitTicks(30);
		platform(context, server, X - 10, Z - 10, X + (PER_ROW - 1) * STEP + 10, Z + ROW + 14);
		server.runCommand("kill @e[type=minecraft:item]");
		context.waitTicks(10);
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		List<String> missing = JungleTypes.missing();
		log.accept("jungle: descriptors missing at start-up: " + missing.size() + (missing.isEmpty() ? "" : " " + missing));
		check.accept(missing.isEmpty(), "jungle: the twenty descriptors are read (none replaced by the default envelope)");

		// ---- the tab and its twenty items, the models on the client
		Object[] tab = context.computeOnClient((MinecraftClient c) -> {
			ItemGroups.updateDisplayContext(c.world.getEnabledFeatures(), true, c.world.getRegistryManager());
			ItemGroup g = Registries.ITEM_GROUP.get(Jungle.GROUP);
			if (g == null) {
				return new Object[] {-1, false, ""};
			}
			int n = 0;
			boolean all = true;
			for (ItemStack s : g.getDisplayStacks()) {
				n++;
				all &= s.getItem() instanceof TentItem ti && ti.tentType().isJungle();
			}
			return new Object[] {n, all, g.getDisplayName().getString()};
		});
		check.accept(Integer.valueOf(20).equals(tab[0]) && Boolean.TRUE.equals(tab[1]),
				"jungle: the tab \"" + tab[2] + "\" holds the twenty jungle items (" + tab[0] + ")");
		Object[] models = context.computeOnClient((MinecraftClient c) -> {
			int loaded = 0;
			List<String> absent = new ArrayList<>();
			for (TentType t : JungleTypes.ALL) {
				if (TentModels.get(t) != null) {
					loaded++;
				} else {
					absent.add(t.id());
				}
			}
			return new Object[] {loaded, absent.size() > 6 ? absent.subList(0, 6) + "..." : absent.toString()};
		});
		check.accept(Integer.valueOf(20).equals(models[0]), "jungle: the twenty decorations have their model on the client (" + models[0] + "; missing: "
				+ models[1] + ")");

		// ---- three placed by a survival player's right click with the item, the others by /jungle place
		for (String key : BY_HAND) {
			TentType t = JungleTypes.get(key);
			BlockPos a = slot(index(key));
			Object[] r = clickPlace(context, server, t, a);
			check.accept(Boolean.TRUE.equals(r[0]) && "south".equals(r[1]),
					"jungle: " + t.id() + " placed by the right click of a survival player, facing him (" + r[1] + ")");
			check.accept(Boolean.TRUE.equals(r[2]), "jungle: " + t.id() + " the survival player's item is spent");
		}
		server.runCommand("gamemode creative @a");
		for (int i = 0; i < 20; i++) {
			TentType t = JungleTypes.ALL.get(i);
			if (!BY_HAND.contains(JungleTypes.nameOf(t).key())) {
				server.runCommand(String.format(Locale.ROOT, "jungle place %s %s south", t.id(), pos(slot(i))));
			}
		}
		context.waitTicks(5);
		int placed = 0;
		for (int i = 0; i < 20; i++) {
			TentType t = JungleTypes.ALL.get(i);
			TentType.Box e = t.extent(TentType.SOUTH);
			Object[] s = state(server, t, slot(i));
			boolean ok = Boolean.TRUE.equals(s[0]) && "south".equals(s[1]) && Boolean.TRUE.equals(s[2]) && Boolean.TRUE.equals(s[3])
					&& Integer.valueOf(t.light()).equals(s[4]);
			check.accept(ok, String.format(Locale.ROOT, "jungle: %s placed (%s, facing %s), block entity, collisions, light %s (%.1f x %.1f x %.1f)", t.id(),
					s[0], s[1], s[4], e.width(), e.height(), e.depth()));
			placed += ok ? 1 : 0;
		}
		check.accept(placed == 20, "jungle: the twenty jungle decorations are placed (" + placed + ")");
		world.waitForChunksRender();
		boolean clientKnows = context.computeOnClient((MinecraftClient c) -> {
			for (int i = 0; i < 20; i++) {
				BlockPos a = slot(i);
				if (c.world == null || TentCollisions.at(c.world, a) == null || !(c.world.getBlockEntity(a) instanceof NecroBlockEntity)) {
					return false;
				}
			}
			return true;
		});
		check.accept(clientKnows, "jungle: the twenty are known to the client (block entities, collisions predicted)");

		// ---- collisions walked by a survival player (all facing south: local = world offsets)
		server.runCommand("gamemode survival @a");
		for (String key : new String[] {"pont_corde", "plateforme_observation"}) {
			TentType t = JungleTypes.get(key);
			BlockPos a = slot(index(key));
			List<TentType.Box> walk = walkway(t);
			if (walk.isEmpty()) {
				check.accept(false, "jungle: " + t.id() + " has a floor in its descriptor to walk on (none)");
				continue;
			}
			// along the decoration's long axis, from the walkway box nearest one end to the one nearest the other
			TentType.Box e = t.extent(TentType.SOUTH);
			boolean alongX = e.width() >= e.depth();
			TentType.Box first = walk.get(0), last = walk.get(0);
			double low = 99;
			for (TentType.Box b : walk) {
				double c = alongX ? (b.x0() + b.x1()) / 2 : (b.z0() + b.z1()) / 2;
				if (c < (alongX ? (first.x0() + first.x1()) / 2 : (first.z0() + first.z1()) / 2)) {
					first = b;
				}
				if (c > (alongX ? (last.x0() + last.x1()) / 2 : (last.z0() + last.z1()) / 2)) {
					last = b;
				}
				low = Math.min(low, b.y1());
			}
			double sx = (first.x0() + first.x1()) / 2, sz = (first.z0() + first.z1()) / 2;
			double dist = Math.max(1.2, alongX ? (last.x0() + last.x1()) / 2 - sx : (last.z0() + last.z1()) / 2 - sz);
			float yaw = alongX ? 270f : 0f;
			double top = Y + first.y1();
			tp(server, a.getX() + 0.5 + sx, top + 0.05, a.getZ() + 0.5 + sz, yaw, 10);
			context.waitTicks(15);
			double[] p0 = clientPos(context);
			check.accept(Math.abs(p0[1] - top) < 0.15 && p0[3] > 0, String.format(Locale.ROOT, "jungle: %s the player stands on its floor (y %.2f, floor %.2f)",
					t.id(), p0[1], top));
			// forward held along the walkway, the height sampled on the way: never down on the ground
			int ticks = (int) Math.max(6, Math.min(40, dist / 0.216 + 1)); // about the walk from the first box to the last, not beyond
			double lowest = p0[1];
			context.getInput().holdKey(o -> o.forwardKey);
			for (int k = 0; k < ticks; k += 2) {
				context.waitTicks(2);
				lowest = Math.min(lowest, clientPos(context)[1]);
			}
			context.getInput().releaseKey(o -> o.forwardKey);
			context.waitTicks(6);
			double[] p1 = clientPos(context);
			double moved = Math.hypot(p1[0] - p0[0], p1[2] - p0[2]);
			log.accept(String.format(Locale.ROOT, "jungle walk on %s: %d walkway box(es), floor %.2f (lowest plank %.2f), %d ticks, y %.2f -> %.2f (lowest %.2f),"
					+ " moved %.2f of %.2f", t.id(), walk.size(), top, Y + low, ticks, p0[1], p1[1], lowest, moved, dist));
			check.accept(lowest >= Y + low - 0.15 && p1[1] >= Y + low - 0.15 && moved >= Math.min(1.0, dist * 0.5), String.format(Locale.ROOT,
					"jungle: walking on %s the player stays at the height of its floor (lowest y %.2f, lowest plank %.2f, moved %.2f)", t.id(), lowest, Y + low,
					moved));
			if (key.equals("plateforme_observation")) {
				// five seconds up there: a dedicated server must not take him for a flying player (nor kick him)
				TentType.Box floor = floorOf(t);
				double ftop = Y + floor.y1();
				tp(server, a.getX() + 0.5 + (floor.x0() + floor.x1()) / 2, ftop + 0.05, a.getZ() + 0.5 + (floor.z0() + floor.z1()) / 2, 0, 10);
				context.waitTicks(100);
				double[] p2 = clientPos(context);
				boolean still = server.computeOnServer(srv -> !srv.getPlayerManager().getPlayerList().isEmpty());
				check.accept(still && Math.abs(p2[1] - ftop) < 0.2, String.format(Locale.ROOT,
						"jungle: five seconds on the lookout platform, the player is still there and connected (y %.2f, floor %.2f)", p2[1], ftop));
				shot.accept("jungle_5_sur_la_plateforme");
			}
		}
		// under the two arches: from the front to the back at ground level, nothing invisible in the way
		for (String key : new String[] {"arche_ruinee", "arche_naturelle"}) {
			TentType t = JungleTypes.get(key);
			BlockPos a = slot(index(key));
			TentType.Box e = t.extent(TentType.SOUTH);
			double px = passageX(t);
			if (Double.isNaN(px)) {
				check.accept(false, "jungle: " + t.id() + " leaves a passage under it (none found in its collision boxes)");
				continue;
			}
			tp(server, a.getX() + 0.5 + px, Y, a.getZ() + 0.5 + e.z1() + 1.0, 180, 5);
			context.waitTicks(10);
			double[] p0 = clientPos(context);
			int ticks = (int) Math.ceil((e.depth() + 2.2) / 0.2);
			context.getInput().holdKeyFor(o -> o.forwardKey, ticks);
			context.waitTicks(5);
			double[] p1 = clientPos(context);
			log.accept(String.format(Locale.ROOT, "jungle walk under %s at local x %.2f: z %.2f -> %.2f (back at %.2f), y %.2f", t.id(), px, p0[2], p1[2],
					a.getZ() + 0.5 + e.z0(), p1[1]));
			check.accept(p1[2] < a.getZ() + 0.5 + e.z0() - 0.2 && Math.abs(p1[1] - Y) < 0.6, String.format(Locale.ROOT,
					"jungle: the player walks under %s from its front to its back (z %.2f, back %.2f, y %.2f)", t.id(), p1[2], a.getZ() + 0.5 + e.z0(), p1[1]));
		}
		// the lookout platform's ladder: forward held at its foot, the height rises up to the floor
		{
			TentType t = JungleTypes.get("plateforme_observation");
			BlockPos a = slot(index("plateforme_observation"));
			List<TentType.Box> ladders = t.ladders(TentType.SOUTH);
			if (ladders.isEmpty()) {
				check.accept(false, "jungle: the lookout platform has a ladder in its descriptor (none)");
			} else {
				TentType.Box l = ladders.get(0), back = t.ladderBacks(TentType.SOUTH).get(0);
				TentType.Box floor = floorOf(t);
				double floorTop = Y + (floor != null ? floor.y1() : l.y1() - 0.2);
				// from the climber's side (opposite the back rest), towards the rest
				double lx = (l.x0() + l.x1()) / 2, lz = (l.z0() + l.z1()) / 2;
				double bx = (back.x0() + back.x1()) / 2 - lx, bz = (back.z0() + back.z1()) / 2 - lz;
				boolean alongX = Math.abs(bx) > Math.abs(bz);
				double dir = alongX ? Math.signum(bx) : Math.signum(bz == 0 ? -1 : bz);
				double half = alongX ? l.width() / 2 : l.depth() / 2;
				double sx = alongX ? lx - dir * (half + 0.4) : lx, sz = alongX ? lz : lz - dir * (half + 0.4);
				float yaw = alongX ? (dir > 0 ? 270f : 90f) : (dir > 0 ? 0f : 180f);
				tp(server, a.getX() + 0.5 + sx, Y, a.getZ() + 0.5 + sz, yaw, -10);
				context.waitTicks(12);
				double[] p0 = clientPos(context);
				double best = p0[1];
				context.getInput().holdKey(o -> o.forwardKey);
				for (int k = 0; k < 18; k++) {
					context.waitTicks(5);
					best = Math.max(best, clientPos(context)[1]);
				}
				context.getInput().releaseKey(o -> o.forwardKey);
				context.waitTicks(5);
				double[] p1 = clientPos(context);
				log.accept(String.format(Locale.ROOT, "jungle ladder: from y %.2f, highest %.2f, at the end %.2f (floor %.2f), ladder box %s", p0[1], best, p1[1],
						floorTop, l));
				check.accept(best >= floorTop - 0.35, String.format(Locale.ROOT,
						"jungle: holding forward at the foot of the lookout platform's ladder, the player climbs up to its floor (highest y %.2f, floor %.2f)",
						best, floorTop));
				shot.accept("jungle_6_echelle_plateforme");
			}
		}
		server.runCommand("gamemode creative @a");

		// ---- an adventure player cannot break one
		server.runCommand("gamemode adventure @a");
		BlockPos cart = slot(0);
		tp(server, cart.getX() + 0.5, Y, cart.getZ() + 3.5, 180, 30);
		context.waitTicks(3);
		boolean broke = server.computeOnServer(srv -> player(srv).interactionManager.tryBreakBlock(cart));
		Object[] after = state(server, JungleTypes.ALL.get(0), cart);
		check.accept(!broke && Boolean.TRUE.equals(after[0]) && Boolean.TRUE.equals(after[3]),
				"jungle: an adventure player cannot break a decoration (" + broke + ", still there: " + after[0] + ")");

		// ---- the effects near the baskets, the lanterns and the basin (particles and sounds counted), the animation near
		server.runCommand("gamemode spectator @a");
		long spawned0 = context.computeOnClient((MinecraftClient c) -> NecroEffects.jungleSpawned);
		long sounds0 = context.computeOnClient((MinecraftClient c) -> NecroEffects.jungleSounds);
		long anim0 = context.computeOnClient((MinecraftClient c) -> NecroRenderer.jungleAnimatedFrames);
		context.runOnClient((MinecraftClient c) -> NecroEffects.promptSounds = true);
		BlockPos baskets = slot(index("paniers_tresses"));
		look(server, baskets.getX() + 0.5, Y + 3.5, baskets.getZ() + 8, baskets.getX() + 0.5, Y + 1.0, baskets.getZ() + 0.5);
		context.waitTicks(120);
		context.runOnClient((MinecraftClient c) -> NecroEffects.promptSounds = false);
		long spawned = context.computeOnClient((MinecraftClient c) -> NecroEffects.jungleSpawned) - spawned0;
		long sounds = context.computeOnClient((MinecraftClient c) -> NecroEffects.jungleSounds) - sounds0;
		long anim = context.computeOnClient((MinecraftClient c) -> NecroRenderer.jungleAnimatedFrames) - anim0;
		String played = context.computeOnClient((MinecraftClient c) -> String.join(", ", NecroEffects.PLAYED.stream().filter(p -> p.startsWith("jungle_")).toList()));
		log.accept("jungle effects: " + spawned + " particle(s) and " + sounds + " sound(s) in 6 s near the baskets, " + anim + " animated frame(s); sounds: "
				+ played);
		check.accept(spawned > 0 && spawned < 6 * 3 * 14, "jungle: discreet particles near the decorations (" + spawned + " in 6 s)");
		check.accept(sounds > 0, "jungle: ambient sounds near the baskets, lanterns, cage and basin (" + sounds + ")");
		check.accept(anim > 0, "jungle: the animated bones move near the decorations (" + anim + " animated frames)");
		shot.accept("jungle_3_paniers_lanternes_pres");
		// far away (beyond the animation distance, within the drawing one): drawn still (counted once the camera is there)
		look(server, X + 45, Y + 20, Z + 60, X + 45, Y, Z + 7);
		context.waitTicks(10);
		long still0 = context.computeOnClient((MinecraftClient c) -> NecroRenderer.jungleStillFrames);
		long anim1 = context.computeOnClient((MinecraftClient c) -> NecroRenderer.jungleAnimatedFrames);
		context.waitTicks(30);
		long stillFar = context.computeOnClient((MinecraftClient c) -> NecroRenderer.jungleStillFrames) - still0;
		long animFar = context.computeOnClient((MinecraftClient c) -> NecroRenderer.jungleAnimatedFrames) - anim1;
		check.accept(stillFar > 0 && animFar == 0, "jungle: beyond the animation distance the decorations are drawn still (" + stillFar + " still frames, "
				+ animFar + " animated)");

		// ---- screenshots: the twenty by day and at night (the two rows whole), then closer views of each half
		look(server, X + 45, Y + 24, Z + 58, X + 45, Y + 1, Z + 7);
		context.waitTicks(30);
		shot.accept("jungle_1_les_vingt_jour");
		server.runCommand("time set 18000");
		context.waitTicks(30);
		shot.accept("jungle_2_les_vingt_nuit");
		server.runCommand("time set 6000");
		look(server, X + 20, Y + 9, Z + 31, X + 20, Y + 1, Z + 7);
		context.waitTicks(20);
		shot.accept("jungle_8_moitie_gauche_pres");
		look(server, X + 70, Y + 9, Z + 31, X + 70, Y + 1, Z + 7);
		context.waitTicks(20);
		shot.accept("jungle_9_moitie_droite_pres");
		BlockPos bridge = slot(index("pont_corde"));
		look(server, bridge.getX() - 4, Y + 6, bridge.getZ() + 11, bridge.getX() + 3, Y + 1.5, bridge.getZ());
		context.waitTicks(20);
		shot.accept("jungle_4_pont_cage_arche_pres");

		// ---- the commands: /tent list and /jungle list see them, /jungle deplacer, /jungle remove, /tent remove
		server.runCommand("gamemode creative @a");
		int listed = server.computeOnServer(srv -> {
			int n = 0;
			for (TentCollisions.Placed p : TentCollisions.all(srv.getOverworld())) {
				n += p.type().isJungle() ? 1 : 0;
			}
			return n;
		});
		check.accept(listed >= 20, "jungle: the twenty are known to the collision registry (" + listed + ")");
		tp(server, X + 45, Y + 2, Z + 7, 0, 0);
		server.runCommand("tent list");
		server.runCommand("jungle list");
		TentType crates = JungleTypes.get("caisses_exploration");
		BlockPos from = slot(index("caisses_exploration")), to = from.add(0, 0, ROW / 2);
		server.runCommand(String.format(Locale.ROOT, "jungle deplacer %s %s north", pos(from), pos(to)));
		context.waitTicks(3);
		Object[] moved = state(server, crates, to);
		check.accept(Boolean.TRUE.equals(moved[0]) && "north".equals(moved[1]) && nothingLeft(server, crates, from),
				"jungle: /jungle deplacer moves the decoration (now at " + to.toShortString() + " facing " + moved[1] + ", nothing left where it was)");
		server.runCommand("jungle remove " + pos(to));
		context.waitTicks(3);
		check.accept(nothingLeft(server, crates, to), "jungle: /jungle remove x y z, nothing left");
		// /jungle remove refuses what is not a jungle decoration: a street lantern is left alone (then /tent remove takes it)
		BlockPos street = from.add(0, 0, ROW / 2);
		server.runCommand(String.format(Locale.ROOT, "tent place deco_lanterne %s south", pos(street)));
		context.waitTicks(3);
		server.runCommand("jungle remove " + pos(street));
		context.waitTicks(3);
		boolean kept = server.computeOnServer(srv -> TentCollisions.at(srv.getOverworld(), street) != null);
		server.runCommand("tent remove " + pos(street));
		context.waitTicks(3);
		boolean gone = server.computeOnServer(srv -> TentCollisions.at(srv.getOverworld(), street) == null);
		check.accept(kept && gone, "jungle: /jungle remove leaves a street decoration alone (" + kept + "), /tent remove takes it (" + gone + ")");
		for (int i = 0; i < 20; i++) {
			if (!JungleTypes.ALL.get(i).equals(crates)) {
				server.runCommand((i % 2 == 0 ? "jungle remove " : "tent remove ") + pos(slot(i)));
			}
		}
		context.waitTicks(10);
		boolean clean = true;
		for (int i = 0; i < 20; i++) {
			clean &= nothingLeft(server, JungleTypes.ALL.get(i), slot(i));
		}
		check.accept(clean, "jungle: /jungle remove and /tent remove take the twenty away, nothing left (block, collision, block entity, item)");
		boolean clientClean = context.computeOnClient((MinecraftClient c) -> c.world != null && TentCollisions.at(c.world, slot(0)) == null
				&& !(c.world.getBlockEntity(slot(0)) instanceof NecroBlockEntity));
		check.accept(clientClean, "jungle: removed on the client too");
		server.runCommand("gamemode spectator @a");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 16, Z - 16, X + 112, Z + 40));
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
	}

	// ------------------------------------------------------------------ across a restart (solo)

	private static final String[] RESTART_KEYS = {"pont_corde", "plateforme_observation", "lanternes_suspendues", "bassin_ancien"};
	private static final String[] RESTART_FACINGS = {"south", "west", "north", "east"};

	private static BlockPos restartPos(int k) {
		return RESTART.add(k * 12, 0, 0);
	}

	/** Before the restart: four jungle decorations, each facing its own way. */
	public static void beforeRestart(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check) {
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART.getX() - 10, RESTART.getZ() - 10, RESTART.getX() + 50,
				RESTART.getZ() + 10));
		context.waitTicks(10);
		platform(context, server, RESTART.getX() - 8, RESTART.getZ() - 8, RESTART.getX() + 44, RESTART.getZ() + 8);
		int placed = 0;
		for (int k = 0; k < 4; k++) {
			TentType t = JungleTypes.get(RESTART_KEYS[k]);
			server.runCommand(String.format(Locale.ROOT, "jungle place %s %s %s", t.id(), pos(restartPos(k)), RESTART_FACINGS[k]));
			context.waitTicks(2);
			placed += Boolean.TRUE.equals(state(server, t, restartPos(k))[0]) ? 1 : 0;
		}
		check.accept(placed == 4, "jungle: four decorations placed before the restart (" + placed + ")");
	}

	/** After the restart: the four are there again, same type and facing, block entity and collisions; then removed. */
	public static void afterRestart(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> shot) {
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART.getX() - 10, RESTART.getZ() - 10, RESTART.getX() + 50,
				RESTART.getZ() + 10));
		server.runCommand("gamemode spectator @a");
		look(server, RESTART.getX() + 18, Y + 8, RESTART.getZ() + 16, RESTART.getX() + 18, Y + 2, RESTART.getZ());
		context.waitTicks(40);
		world.waitForChunksRender();
		int found = 0;
		for (int k = 0; k < 4; k++) {
			TentType t = JungleTypes.get(RESTART_KEYS[k]);
			Object[] s = state(server, t, restartPos(k));
			boolean ok = Boolean.TRUE.equals(s[0]) && RESTART_FACINGS[k].equals(s[1]) && Boolean.TRUE.equals(s[2]) && Boolean.TRUE.equals(s[3])
					&& Integer.valueOf(t.light()).equals(s[4]);
			check.accept(ok, "jungle: " + t.id() + " found again after the restart, facing " + s[1] + ", block entity and collisions");
			found += ok ? 1 : 0;
		}
		boolean client = context.computeOnClient((MinecraftClient c) -> {
			for (int k = 0; k < 4; k++) {
				if (c.world == null || TentCollisions.at(c.world, restartPos(k)) == null || !(c.world.getBlockEntity(restartPos(k)) instanceof NecroBlockEntity)) {
					return false;
				}
			}
			return true;
		});
		check.accept(found == 4 && client, "jungle: the four are known to the client after the restart");
		shot.accept("jungle_7_apres_redemarrage");
		for (int k = 0; k < 4; k++) {
			server.runCommand("jungle remove " + pos(restartPos(k)));
		}
		context.waitTicks(10);
		boolean clean = true;
		for (int k = 0; k < 4; k++) {
			clean &= nothingLeft(server, JungleTypes.get(RESTART_KEYS[k]), restartPos(k));
		}
		check.accept(clean, "jungle: removed after the restart, nothing left");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", RESTART.getX() - 10, RESTART.getZ() - 10, RESTART.getX() + 50,
				RESTART.getZ() + 10));
	}
}
