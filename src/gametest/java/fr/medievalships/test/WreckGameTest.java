package fr.medievalships.test;

import static fr.medievalships.test.JungleGameTest.clientPos;
import static fr.medievalships.test.JungleGameTest.look;
import static fr.medievalships.test.JungleGameTest.player;
import static fr.medievalships.test.JungleGameTest.pos;
import static fr.medievalships.test.JungleGameTest.tp;

import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.block.BlockState;
import net.minecraft.block.piston.PistonBehavior;
import net.minecraft.client.MinecraftClient;
import net.minecraft.entity.ItemEntity;
import net.minecraft.fluid.Fluids;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemGroups;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.Registries;
import net.minecraft.registry.tag.BlockTags;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;

import fr.medievalships.client.WreckEffects;
import fr.medievalships.client.render.WreckModels;
import fr.medievalships.client.render.WreckRenderer;
import fr.medievalships.core.TentType;
import fr.medievalships.core.WreckTypes;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;
import fr.medievalships.tent.TentItem;
import fr.medievalships.wreck.WreckBlock;
import fr.medievalships.wreck.WreckBlockEntity;
import fr.medievalships.wreck.Wrecks;

/**
 * In-game checks of the ship wrecks (1.38.0), on a stone platform of the flat world at x {@value #X}: the descriptors of the
 * two pilots (great galleon, steampunk airship) read and the 72 + 2 others listed as missing (their items exist, placing
 * one is refused with a message and places nothing); the tab "Épaves de navires" with its 82 items; the classic galleon's
 * wreck placed by a survival player's right click (item spent, bow towards him), the others by {@code /epave place}; each
 * with its block, facing, block entity, collision boxes (thousands, spatial index) known to the server and the client; the
 * wreck models and textures made on the client and drawn; a survival player walks on the listing deck (he stays on it) and
 * enters the hold through the hole of the hull from the ground (he ends under the deck); orientation (a wreck facing east:
 * its deck's spot is on a collision box turned with it); a wreck laid in shallow water and one at the bottom of a deep pool
 * (anchor waterlogged, no bubble of air) with its bubbles; neither survival nor adventure breaks one, explosions and
 * pistons cannot (resistance, tags dragon_immune / wither_immune); the effects (particles, rare sounds); screenshots of the
 * four variants of both pilots by day and at night, close; {@code /epave list}, {@code nearest}, {@code types},
 * {@code deplacer}, {@code remove} and {@code /tent remove} (nothing left). The solo run keeps two wrecks across a world
 * restart ({@link #beforeRestart}, {@link #afterRestart}); the dedicated server runs {@link #run} over the network.
 */
public final class WreckGameTest {
	/** Away from every other scenario (the liquids at 12200, the vegetation at 15600). */
	private static final int X = 13300, Z = 0;
	private static final int GROUND = -60, Y = GROUND + 1;
	/** The four galleons in a row along x, 36 blocks apart (each 21 wide, 49 long towards -z), then the airships 30 apart. */
	private static final int GALLEON_STEP = 36, AIRSHIP_STEP = 30, AIRSHIP_Z = Z + 40;
	/** The variants of a pilot (four), and the middle of the row of galleons. */
	private static final int N = WreckTypes.VARIANTS.size(), MID = X + (N - 1) * GALLEON_STEP / 2;
	/** The water: a deep glass pool (the sunken galleon) and a shallow basin (the classic airship half in the water). */
	private static final int POOL_X = X + 290, BASIN_X = X + 330;
	private static final BlockPos RESTART = new BlockPos(X + 420, Y, Z);

	private WreckGameTest() {
	}

	private static BlockPos galleonSlot(int i) {
		return new BlockPos(X + i * GALLEON_STEP, Y, Z);
	}

	private static BlockPos airshipSlot(int i) {
		return new BlockPos(X + i * AIRSHIP_STEP, Y, AIRSHIP_Z);
	}

	/** A wreck at an anchor on the server: {type ok, facing, block entity, registered, waterlogged, boxes}. */
	static Object[] state(TestServerContext server, TentType type, BlockPos a) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			BlockState s = w.getBlockState(a);
			boolean ok = s.getBlock() instanceof WreckBlock b && b.tentType() == type;
			TentCollisions.Placed p = TentCollisions.at(w, a);
			return new Object[] {ok, ok ? s.get(TentBlock.FACING).asString() : s.getBlock().toString(), w.getBlockEntity(a) instanceof WreckBlockEntity,
					p != null, ok && s.get(WreckBlock.WATERLOGGED), p == null ? 0 : p.boxes().size()};
		});
	}

	static boolean nothingLeft(TestServerContext server, TentType type, BlockPos a) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			Box around = TentCollisions.worldExtent(type, a, 0).expand(3);
			return !(w.getBlockState(a).getBlock() instanceof TentBlock) && w.getBlockEntity(a) == null && TentCollisions.at(w, a) == null
					&& w.getEntitiesByClass(ItemEntity.class, around, x -> true).isEmpty();
		});
	}

	/** A spot of a wreck's descriptor turned to a facing, in world coordinates from its anchor. */
	static double[] spot(TentType t, String name, BlockPos a, int quarter) {
		double[] s = WreckTypes.spots(t).get(name);
		if (s == null) {
			return null;
		}
		double[] r = TentType.rotate(s[0], s[2], quarter);
		return new double[] {a.getX() + 0.5 + r[0], a.getY() + s[1], a.getZ() + 0.5 + r[1]};
	}

	/** Is there a collision box of the wreck at the anchor whose top is within 0.35 of y under (x, z)? */
	static boolean boxTopAt(TestServerContext server, BlockPos a, double x, double y, double z) {
		return server.computeOnServer(srv -> {
			TentCollisions.Placed p = TentCollisions.at(srv.getOverworld(), a);
			if (p == null) {
				return false;
			}
			for (Box b : p.boxes()) {
				if (b.minX <= x && x <= b.maxX && b.minZ <= z && z <= b.maxZ && Math.abs(b.maxY - y) < 0.35) {
					return true;
				}
			}
			return false;
		});
	}

	/** Is there a collision box of the wreck over the point, between 1.8 and 5 blocks above it (the deck over the hold)? */
	static boolean roofOver(TestServerContext server, BlockPos a, double x, double y, double z) {
		return server.computeOnServer(srv -> {
			TentCollisions.Placed p = TentCollisions.at(srv.getOverworld(), a);
			if (p == null) {
				return false;
			}
			for (Box b : p.boxes()) {
				if (b.minX <= x + 0.3 && x - 0.3 <= b.maxX && b.minZ <= z + 0.3 && z - 0.3 <= b.maxZ && b.minY >= y + 1.7 && b.minY <= y + 5.0) {
					return true;
				}
			}
			return false;
		});
	}

	/** A flat stone floor with air above, in strips small enough for one fill command each. */
	static void platform(ClientGameTestContext context, TestServerContext server, int x0, int z0, int x1, int z1, int height) {
		int depth = z1 - z0 + 1;
		int strip = Math.max(1, Math.min(30, 32768 / (depth * (height + 1))));
		for (int x = x0; x <= x1; x += strip) {
			int xe = Math.min(x1, x + strip - 1);
			server.runCommand(String.format(Locale.ROOT, "fill %d -63 %d %d %d %d stone", x, z0, xe, GROUND, z1));
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d air", x, GROUND + 1, z0, xe, GROUND + height, z1));
		}
		context.waitTicks(2);
	}

	/** Waits until the client has made the wreck models of both pilots and drawn wrecks (at most ~30 s). */
	static boolean waitModels(ClientGameTestContext context) {
		for (int k = 0; k < 60; k++) {
			boolean ready = context.computeOnClient((MinecraftClient c) -> WreckModels.ready("galleon") && WreckModels.ready("steampunk_airship"));
			if (ready) {
				return true;
			}
			context.waitTicks(10);
		}
		return false;
	}

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world,
			BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot) {
		run(context, server, world, check, log, shot, true);
	}

	/**
	 * The scenario; {@code allShots} false (the dedicated server of the whole run, to keep it within its time) leaves out the
	 * 28 close screenshots of the variants by day and at night, every check stays.
	 */
	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world,
			BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot, boolean allShots) {
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("effect clear @a");
		tp(server, X + 80, Y + 30, Z + 30, 180, 40);
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X - 24, Z - 56, X + 250, AIRSHIP_Z + 8));
		context.waitTicks(40);
		platform(context, server, X - 24, Z - 52, X + 6 * GALLEON_STEP + 14, AIRSHIP_Z + 6, 24);
		server.runCommand("kill @e[type=minecraft:item]");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);

		// ---- the descriptors: the two pilots read, the others listed (their items exist, cannot be placed yet)
		List<String> missing = WreckTypes.missing();
		log.accept("epaves: " + missing.size() + " wrecks without their geometry yet: " + (missing.size() > 8 ? missing.subList(0, 8) + "..." : missing));
		boolean pilotsRead = WreckTypes.ofShip("galleon").stream().allMatch(WreckTypes::available)
				&& WreckTypes.ofShip("steampunk_airship").stream().allMatch(WreckTypes::available);
		check.accept(pilotsRead, "epaves: the " + 2 * N + " wrecks of the two pilots (galleon, steampunk airship) are read and available");
		check.accept(missing.stream().noneMatch(m -> m.startsWith("epave_galleon_") || m.startsWith("epave_steampunk_airship_")),
				"epaves: no pilot among the missing wrecks (" + missing.size() + " missing, the ships not generated yet)");

		// ---- the tab and its 82 items
		Object[] tab = context.computeOnClient((MinecraftClient c) -> {
			ItemGroups.updateDisplayContext(c.world.getEnabledFeatures(), true, c.world.getRegistryManager());
			ItemGroup g = Registries.ITEM_GROUP.get(Wrecks.GROUP);
			if (g == null) {
				return new Object[] {-1, false, ""};
			}
			int n = 0;
			boolean all = true;
			for (ItemStack s : g.getDisplayStacks()) {
				n++;
				all &= s.getItem() instanceof TentItem ti && ti.tentType().isWreck();
			}
			return new Object[] {n, all, g.getDisplayName().getString()};
		});
		check.accept(Integer.valueOf(WreckTypes.COUNT).equals(tab[0]) && Boolean.TRUE.equals(tab[1]),
				"epaves: the tab \"" + tab[2] + "\" holds the " + WreckTypes.COUNT + " wreck items (" + tab[0] + ")");

		// ---- the classic galleon placed by a survival player's right click, the three others and the four airships by command
		List<TentType> galleons = WreckTypes.ofShip("galleon");
		List<TentType> airships = WreckTypes.ofShip("steampunk_airship");
		{
			Object[] r = JungleGameTest.clickPlace(context, server, galleons.get(0), galleonSlot(0));
			check.accept(Boolean.TRUE.equals(r[0]) && "south".equals(r[1]),
					"epaves: the classic galleon's wreck placed by the right click of a survival player, its bow towards him (" + r[1] + ")");
			check.accept(Boolean.TRUE.equals(r[2]), "epaves: the survival player's wreck item is spent");
		}
		// a wreck whose ship is not generated yet: the item is refused, nothing placed, the item kept
		{
			TentType warship = WreckTypes.get("warship", WreckTypes.Variant.CLASSIQUE);
			BlockPos a = galleonSlot(0).add(0, 0, 12);
			if (!WreckTypes.available(warship)) {
				// the survival player two blocks from the anchor, the item in hand, the use key pressed
				server.runCommand("gamemode survival @a");
				server.runCommand("item replace entity @p weapon.mainhand with medievalships:" + warship.id());
				look(server, a.getX() + 0.5, a.getY() + 1.62, a.getZ() + 2.5, a.getX() + 0.5, a.getY() + 0.001, a.getZ() + 0.5);
				context.waitTicks(12);
				context.getInput().pressKey(o -> o.useKey);
				context.waitTicks(8);
				Object[] r = server.computeOnServer(srv -> new Object[] {srv.getOverworld().getBlockState(a).getBlock() instanceof TentBlock,
						"", player(srv).getMainHandStack().isEmpty()});
				server.runCommand("gamemode creative @a");
				server.runCommand("epave place " + warship.id() + " " + pos(a.add(4, 0, 0)) + " south");
				context.waitTicks(3);
				boolean none = server.computeOnServer(srv -> !(srv.getOverworld().getBlockState(a).getBlock() instanceof TentBlock)
						&& !(srv.getOverworld().getBlockState(a.add(4, 0, 0)).getBlock() instanceof TentBlock));
				check.accept(!Boolean.TRUE.equals(r[0]) && !Boolean.TRUE.equals(r[2]) && none,
						"epaves: a wreck not generated yet (" + warship.id() + ") is refused by the right click and by /epave place, nothing placed");
			} else {
				log.accept("epaves: the warship's wreck is generated, the refusal is not checked here");
			}
		}
		server.runCommand("gamemode creative @a");
		for (int i = 1; i < N; i++) {
			server.runCommand(String.format(Locale.ROOT, "epave place %s %s south", galleons.get(i).id(), pos(galleonSlot(i))));
		}
		for (int i = 0; i < N; i++) {
			server.runCommand(String.format(Locale.ROOT, "epave place %s %s south", airships.get(i).id(), pos(airshipSlot(i))));
		}
		context.waitTicks(5);
		int placed = 0;
		for (int i = 0; i < 2 * N; i++) {
			TentType t = i < N ? galleons.get(i) : airships.get(i - N);
			BlockPos a = i < N ? galleonSlot(i) : airshipSlot(i - N);
			Object[] s = state(server, t, a);
			boolean ok = Boolean.TRUE.equals(s[0]) && "south".equals(s[1]) && Boolean.TRUE.equals(s[2]) && Boolean.TRUE.equals(s[3]) && (int) s[5] > 100;
			check.accept(ok, String.format(Locale.ROOT, "epaves: %s placed (facing %s), block entity, %d collision boxes, not waterlogged on land (%s)", t.id(), s[1],
					s[5], s[4]));
			placed += ok ? 1 : 0;
		}
		check.accept(placed == 2 * N, "epaves: the " + N + " wrecks of each pilot are placed (" + placed + ")");
		// the test client loads only a few chunks round the player: each pair of wrecks is checked from near it
		StringBuilder unknownSb = new StringBuilder();
		for (int i = 0; i < N; i++) {
			BlockPos g = galleonSlot(i), a = airshipSlot(i);
			server.runCommand("gamemode spectator @a");
			tp(server, (g.getX() + a.getX()) / 2.0, Y + 20, Z + 20, 180, 60);
			context.waitTicks(25);
			unknownSb.append(context.computeOnClient((MinecraftClient c) -> {
				StringBuilder sb = new StringBuilder();
				for (BlockPos b : new BlockPos[] {g, a}) {
					boolean be = c.world != null && c.world.getBlockEntity(b) instanceof WreckBlockEntity;
					boolean col = c.world != null && TentCollisions.at(c.world, b) != null;
					if (!be || !col) {
						sb.append(b.toShortString()).append(be ? "" : " (no block entity)").append(col ? "" : " (no collisions)").append("; ");
					}
				}
				return sb.toString();
			}));
		}
		server.runCommand("gamemode creative @a");
		String unknown = unknownSb.toString();
		check.accept(unknown.isEmpty(), "epaves: the " + 2 * N + " are known to the client (block entities, collisions predicted)" + (unknown.isEmpty() ? ""
				: ": missing " + unknown));

		// ---- the models and textures made on the client, the wrecks drawn
		look(server, MID, Y + 28, Z + 40, MID, Y + 2, Z - 18);
		boolean models = waitModels(context);
		context.waitTicks(40);
		long drawn0 = context.computeOnClient((MinecraftClient c) -> WreckRenderer.drawnFrames);
		context.waitTicks(20);
		Object[] made = context.computeOnClient((MinecraftClient c) -> new Object[] {WreckModels.built, WreckModels.texturesMade, WreckRenderer.drawnFrames,
				WreckRenderer.waitingFrames});
		long drawn = (long) made[2] - drawn0;
		log.accept("epaves: models built " + made[0] + ", textures made " + made[1] + ", frames drawn " + drawn + ", waiting " + made[3]);
		check.accept(models && (int) made[0] >= 2, "epaves: the wreck models of the two pilots are made on the client (" + made[0] + ")");
		check.accept((int) made[1] >= 2 * N, "epaves: the variant textures are computed on the client (" + made[1] + " dynamic textures)");
		check.accept(drawn > 0, "epaves: the wrecks are drawn (" + drawn + " wreck frames in 1 s)");

		// ---- the placement preview: holding a wreck's item and aiming at free ground, a fitting ghost; a missing one, refused
		{
			server.runCommand("gamemode creative @a");
			BlockPos free = new BlockPos(X + 3 * GALLEON_STEP, Y, Z + 9);
			server.runCommand("item replace entity @p weapon.mainhand with medievalships:" + airships.get(2).id());
			look(server, free.getX() + 0.5, Y + 1.62, free.getZ() + 3.5, free.getX() + 0.5, Y - 0.001, free.getZ() + 0.5);
			context.waitTicks(15);
			Object[] pv = context.computeOnClient((MinecraftClient c) -> {
				fr.medievalships.client.WreckPreview.State st = fr.medievalships.client.WreckPreview.current();
				return new Object[] {st != null, st != null && st.problem() == null, st == null ? "" : st.pos().toShortString()};
			});
			TentType warship = WreckTypes.get("warship", WreckTypes.Variant.CLASSIQUE);
			server.runCommand("item replace entity @p weapon.mainhand with medievalships:" + warship.id());
			context.waitTicks(15);
			Object[] pm = context.computeOnClient((MinecraftClient c) -> {
				fr.medievalships.client.WreckPreview.State st = fr.medievalships.client.WreckPreview.current();
				return new Object[] {st != null, st != null && st.problem() != null};
			});
			server.runCommand("item replace entity @p weapon.mainhand with minecraft:air");
			check.accept(Boolean.TRUE.equals(pv[0]) && Boolean.TRUE.equals(pv[1]),
					"epaves: holding a wreck's item, the placement preview shows where it fits (" + pv[2] + ")");
			check.accept(WreckTypes.available(warship) || Boolean.TRUE.equals(pm[0]) && Boolean.TRUE.equals(pm[1]),
					"epaves: the preview of a wreck not generated yet says it cannot be placed");
		}

		// ---- walking on the listing deck of the classic galleon (survival player)
		TentType gal = galleons.get(0);
		BlockPos g0 = galleonSlot(0);
		server.runCommand("gamemode survival @a");
		{
			double[] a = spot(gal, "pont_a", g0, TentType.SOUTH), b = spot(gal, "pont_b", g0, TentType.SOUTH);
			if (a == null || b == null) {
				check.accept(false, "epaves: the galleon's descriptor has its deck spots (pont_a, pont_b)");
			} else {
				float yaw = (float) Math.toDegrees(Math.atan2(-(b[0] - a[0]), b[2] - a[2]));
				tp(server, a[0], a[1] + 0.3, a[2], yaw, 10);
				context.waitTicks(20);
				double[] p0 = clientPos(context);
				double dist = Math.hypot(b[0] - a[0], b[2] - a[2]);
				int ticks = (int) Math.max(10, Math.min(60, dist / 0.216));
				double lowest = p0[1];
				context.getInput().holdKey(o -> o.forwardKey);
				for (int k = 0; k < ticks; k += 2) {
					context.waitTicks(2);
					lowest = Math.min(lowest, clientPos(context)[1]);
				}
				context.getInput().releaseKey(o -> o.forwardKey);
				context.waitTicks(8);
				double[] p1 = clientPos(context);
				double moved = Math.hypot(p1[0] - p0[0], p1[2] - p0[2]);
				log.accept(String.format(Locale.ROOT, "epaves walk on the galleon's deck: from (%.2f %.2f %.2f) towards (%.2f %.2f %.2f): y %.2f -> %.2f (lowest %.2f), moved %.2f of %.2f",
						a[0], a[1], a[2], b[0], b[1], b[2], p0[1], p1[1], lowest, moved, dist));
				check.accept(p0[3] > 0 && Math.abs(p0[1] - a[1]) < 0.8, String.format(Locale.ROOT,
						"epaves: the player stands on the galleon's listing deck (y %.2f, deck %.2f)", p0[1], a[1]));
				check.accept(lowest > Y + 1.0 && moved > 1.2, String.format(Locale.ROOT,
						"epaves: walking along the listing deck the player stays on it (lowest y %.2f, ground %d, moved %.2f)", lowest, Y, moved));
				shot.accept("epaves_6_sur_le_pont_du_galion");
			}
		}
		// ---- standing on the tilted deck of the airship's crushed gondola
		{
			TentType air = airships.get(0);
			double[] a = spot(air, "pont_a", airshipSlot(0), TentType.SOUTH);
			if (a == null) {
				check.accept(false, "epaves: the airship's descriptor has its deck spot (pont_a)");
			} else {
				tp(server, a[0], a[1] + 0.4, a[2], 0, 10);
				context.waitTicks(25);
				double[] p = clientPos(context);
				check.accept(p[3] > 0 && Math.abs(p[1] - a[1]) < 0.6 && p[1] > Y + 0.4, String.format(Locale.ROOT,
						"epaves: the player stands on the deck of the airship's gondola (y %.2f, deck %.2f, ground %d)", p[1], a[1], Y));
			}
		}
		// ---- into the hold through the hole of the hull, from the ground
		{
			double[] out = spot(gal, "trou_dehors", g0, TentType.SOUTH), in = spot(gal, "cale", g0, TentType.SOUTH);
			if (out == null || in == null) {
				check.accept(false, "epaves: the galleon's descriptor has its hold spots (trou_dehors, cale)");
			} else {
				float yaw = (float) Math.toDegrees(Math.atan2(-(in[0] - out[0]), in[2] - out[2]));
				tp(server, out[0], Y + 0.05, out[2], yaw, 5);
				context.waitTicks(20);
				double[] p0 = clientPos(context);
				double dist = Math.hypot(in[0] - out[0], in[2] - out[2]);
				int ticks = (int) Math.ceil(dist / 0.216) + 4;
				context.getInput().holdKeyFor(o -> o.forwardKey, ticks);
				context.waitTicks(8);
				double[] p1 = clientPos(context);
				double left = Math.hypot(in[0] - p1[0], in[2] - p1[2]);
				boolean roof = roofOver(server, g0, p1[0], p1[1], p1[2]);
				log.accept(String.format(Locale.ROOT, "epaves into the hold: from (%.2f %.2f) towards (%.2f %.2f): at (%.2f %.2f %.2f), %.2f left, deck above: %s",
						out[0], out[2], in[0], in[2], p1[0], p1[1], p1[2], left, roof));
				check.accept(left < dist * 0.45 && p1[1] < Y + 1.5 && roof, String.format(Locale.ROOT,
						"epaves: the player walks from the ground into the galleon's hold through the hole of its hull (%.2f of %.2f left, y %.2f, deck over him %s)",
						left, dist, p1[1], roof));
				look(server, p1[0], p1[1] + 1.62, p1[2], out[0], Y + 1.2, out[2]);
				context.waitTicks(10);
				shot.accept("epaves_7_dans_la_cale");
			}
		}

		// ---- neither survival nor adventure breaks a wreck; explosions, pistons, the dragon and the Wither cannot
		{
			tp(server, g0.getX() + 0.5, Y, g0.getZ() + 3.5, 180, 30);
			context.waitTicks(3);
			// survival: a wreck's hardness (-1) gives no breaking progress at all, whatever the tool (tryBreakBlock would skip the
			// mining itself); adventure: the break is refused
			boolean brokeSurvival = server.computeOnServer(srv -> {
				ServerWorld w = srv.getOverworld();
				return w.getBlockState(g0).calcBlockBreakingDelta(player(srv), w, g0) > 0f;
			});
			server.runCommand("gamemode adventure @a");
			context.waitTicks(2);
			boolean brokeAdventure = server.computeOnServer(srv -> player(srv).interactionManager.tryBreakBlock(g0));
			Object[] after = state(server, gal, g0);
			check.accept(!brokeSurvival && !brokeAdventure && Boolean.TRUE.equals(after[0]) && Boolean.TRUE.equals(after[3]),
					"epaves: neither a survival nor an adventure player breaks a wreck (" + brokeSurvival + ", " + brokeAdventure + ")");
			Object[] tough = server.computeOnServer(srv -> {
				BlockState s = srv.getOverworld().getBlockState(g0);
				return new Object[] {s.getBlock().getBlastResistance(), s.getPistonBehavior() == PistonBehavior.BLOCK, s.isIn(BlockTags.DRAGON_IMMUNE),
						s.isIn(BlockTags.WITHER_IMMUNE)};
			});
			check.accept((float) tough[0] >= 3_000_000f && Boolean.TRUE.equals(tough[1]) && Boolean.TRUE.equals(tough[2]) && Boolean.TRUE.equals(tough[3]),
					"epaves: a wreck resists explosions (" + tough[0] + "), pistons, the dragon and the Wither (" + tough[1] + ", " + tough[2] + ", " + tough[3] + ")");
			server.runCommand("gamemode creative @a");
		}

		// ---- orientation: a classic galleon's wreck facing east: its deck spot turned with it lies on a collision box
		{
			BlockPos east = new BlockPos(X + 80, Y, Z - 110);
			server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", east.getX() - 54, east.getZ() - 16, east.getX() + 8, east.getZ() + 16));
			context.waitTicks(20);
			platform(context, server, east.getX() - 52, east.getZ() - 14, east.getX() + 6, east.getZ() + 14, 22);
			server.runCommand(String.format(Locale.ROOT, "epave place %s %s east", gal.id(), pos(east)));
			context.waitTicks(4);
			Object[] s = state(server, gal, east);
			double[] d = spot(gal, "pont_a", east, TentType.EAST);
			boolean onBox = d != null && boxTopAt(server, east, d[0], d[1], d[2]);
			double[] dSouth = spot(gal, "pont_a", east, TentType.SOUTH);
			boolean notSouth = dSouth == null || !boxTopAt(server, east, dSouth[0], dSouth[1], dSouth[2]) || onBox;
			check.accept(Boolean.TRUE.equals(s[0]) && "east".equals(s[1]) && onBox && notSouth,
					"epaves: a wreck placed facing east turns with its facing (facing " + s[1] + ", its deck spot on a turned collision box: " + onBox + ")");
			server.runCommand("epave remove " + pos(east));
			context.waitTicks(3);
			server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", east.getX() - 54, east.getZ() - 16, east.getX() + 8,
					east.getZ() + 16));
		}

		// ---- in shallow water and at the bottom of a deep pool: the anchor keeps the water (no bubble of air), bubbles rise
		{
			// shallow basin dug in the stone (three blocks of water): the classic airship half in the water
			BlockPos basin = new BlockPos(BASIN_X, GROUND - 2, Z);
			server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", BASIN_X - 14, Z - 30, BASIN_X + 14, Z + 6));
			platform(context, server, BASIN_X - 14, Z - 30, BASIN_X + 14, Z + 6, 16);
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d water", BASIN_X - 12, GROUND - 2, Z - 28, BASIN_X + 12, GROUND, Z + 4));
			context.waitTicks(10);
			server.runCommand(String.format(Locale.ROOT, "epave place %s %s south", airships.get(0).id(), pos(basin)));
			context.waitTicks(4);
			Object[] s = state(server, airships.get(0), basin);
			boolean water = server.computeOnServer(srv -> srv.getOverworld().getFluidState(basin).getFluid() == Fluids.WATER);
			check.accept(Boolean.TRUE.equals(s[0]) && Boolean.TRUE.equals(s[4]) && water,
					"epaves: a wreck laid in shallow water keeps the water at its anchor (waterlogged " + s[4] + ", water " + water + ")");
			look(server, BASIN_X - 16, Y + 8, Z + 12, BASIN_X, Y + 1, Z - 10);
			context.waitTicks(30);
			shot.accept("epaves_8_dirigeable_dans_l_eau");
			server.runCommand("epave remove " + pos(basin));
			context.waitTicks(3);
			boolean still = server.computeOnServer(srv -> srv.getOverworld().getFluidState(basin).getFluid() == Fluids.WATER);
			check.accept(nothingLeft(server, airships.get(0), basin) && still, "epaves: removed from the water, the water stays (" + still + ")");

			// deep glass pool, the sunken galleon at its bottom, under twenty-one blocks of water
			int px0 = POOL_X - 12, px1 = POOL_X + 12, pz0 = Z - 50, pz1 = Z + 4;
			server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", px0 - 2, pz0 - 2, px1 + 2, pz1 + 2));
			platform(context, server, px0 - 1, pz0 - 1, px1 + 1, pz1 + 1, 24);
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d glass hollow", px0 - 1, GROUND + 1, pz0 - 1, px1 + 1, GROUND + 22, pz1 + 1));
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d air", px0 - 1, GROUND + 22, pz0 - 1, px1 + 1, GROUND + 22, pz1 + 1));
			for (int y = GROUND + 1; y <= GROUND + 21; y += 7) {
				server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d water", px0, y, pz0, px1, Math.min(GROUND + 21, y + 6), pz1));
			}
			context.waitTicks(10);
			BlockPos deep = new BlockPos(POOL_X, Y, Z);
			TentType sunken = galleons.get(1);
			server.runCommand(String.format(Locale.ROOT, "epave place %s %s south", sunken.id(), pos(deep)));
			context.waitTicks(4);
			Object[] d = state(server, sunken, deep);
			boolean dwater = server.computeOnServer(srv -> srv.getOverworld().getFluidState(deep).getFluid() == Fluids.WATER);
			check.accept(Boolean.TRUE.equals(d[0]) && Boolean.TRUE.equals(d[4]) && dwater,
					"epaves: the sunken galleon laid at the bottom of a deep pool keeps the water at its anchor (waterlogged " + d[4] + ")");
			server.runCommand("gamemode spectator @a");
			long b0 = context.computeOnClient((MinecraftClient c) -> WreckEffects.bubbles);
			look(server, POOL_X + 9, Y + 9, Z - 4, POOL_X, Y + 3, Z - 20);
			context.waitTicks(120);
			long bubbles = context.computeOnClient((MinecraftClient c) -> WreckEffects.bubbles) - b0;
			check.accept(bubbles > 0, "epaves: bubbles rise from the sunken wreck (" + bubbles + " in 6 s)");
			shot.accept("epaves_9_galion_sous_l_eau");
			server.runCommand("epave remove " + pos(deep));
			context.waitTicks(3);
			check.accept(nothingLeft(server, sunken, deep), "epaves: the sunken wreck removed, nothing left");
			server.runCommand("gamemode creative @a");
		}

		// ---- the effects near the cursed galleon: particles, rare sounds (made prompt for the test)
		{
			server.runCommand("gamemode spectator @a");
			BlockPos cursed = galleonSlot(3);
			long sp0 = context.computeOnClient((MinecraftClient c) -> WreckEffects.spawned);
			long so0 = context.computeOnClient((MinecraftClient c) -> WreckEffects.sounds);
			context.runOnClient((MinecraftClient c) -> WreckEffects.promptSounds = true);
			look(server, cursed.getX() + 14, Y + 8, cursed.getZ() - 14, cursed.getX(), Y + 3, cursed.getZ() - 20);
			context.waitTicks(140);
			context.runOnClient((MinecraftClient c) -> WreckEffects.promptSounds = false);
			long spawned = context.computeOnClient((MinecraftClient c) -> WreckEffects.spawned) - sp0;
			long sounds = context.computeOnClient((MinecraftClient c) -> WreckEffects.sounds) - so0;
			String played = context.computeOnClient((MinecraftClient c) -> String.join(", ", WreckEffects.PLAYED));
			log.accept("epaves effects: " + spawned + " particle(s), " + sounds + " sound(s) in 7 s; sounds: " + played);
			check.accept(spawned > 0, "epaves: discreet particles near the wrecks (" + spawned + " in 7 s)");
			check.accept(sounds > 0, "epaves: rare sounds near the wrecks, creaks and whispers (" + sounds + ")");
		}

		// ---- screenshots: the four variants of each pilot, close, by day and at night; then the rows whole
		server.runCommand("gamemode spectator @a");
		String[] names = WreckTypes.VARIANTS.stream().map(WreckTypes.Variant::key).toArray(String[]::new);
		for (int night = 0; night < (allShots ? 2 : 0); night++) {
			server.runCommand(night == 0 ? "time set 6000" : "time set 18000");
			for (int i = 0; i < N; i++) {
				BlockPos a = galleonSlot(i);
				look(server, a.getX() - 21, Y + 11, a.getZ() - 4, a.getX() + 1, Y + 3, a.getZ() - 23);
				context.waitTicks(i == 0 ? 30 : 16);
				shot.accept(String.format(Locale.ROOT, "epaves_galion_%d_%s_%s", i + 1, names[i], night == 0 ? "jour" : "nuit"));
			}
			for (int i = 0; i < N; i++) {
				BlockPos a = airshipSlot(i);
				look(server, a.getX() - 17, Y + 8, a.getZ() + 1, a.getX(), Y + 3, a.getZ() - 11);
				context.waitTicks(16);
				shot.accept(String.format(Locale.ROOT, "epaves_dirigeable_%d_%s_%s", i + 1, names[i], night == 0 ? "jour" : "nuit"));
			}
		}
		server.runCommand("time set 6000");
		look(server, MID, Y + 34, Z + 34, MID, Y, Z - 16);
		context.waitTicks(30);
		shot.accept("epaves_1_les_huit_jour");

		// ---- commands: /epave list, nearest, types, give, deplacer, remove, /tent remove
		server.runCommand("gamemode creative @a");
		int listed = server.computeOnServer(srv -> {
			int n = 0;
			for (TentCollisions.Placed p : TentCollisions.all(srv.getOverworld())) {
				n += p.type().isWreck() ? 1 : 0;
			}
			return n;
		});
		check.accept(listed >= 2 * N, "epaves: the " + 2 * N + " are known to the collision registry (" + listed + ")");
		tp(server, X + 10, Y + 2, Z + 20, 0, 0);
		server.runCommand("epave list");
		server.runCommand("epave nearest");
		server.runCommand("epave types");
		server.runCommand("epave give " + airships.get(2).id() + " @p");
		context.waitTicks(2);
		boolean given = server.computeOnServer(srv -> player(srv).getInventory().count(fr.medievalships.tent.Tents.item(airships.get(2))) > 0);
		check.accept(given, "epaves: /epave give gives the wreck's item");
		BlockPos from = airshipSlot(N - 1), to = airshipSlot(N - 1).add(0, 0, 30);
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", to.getX() - 14, to.getZ() - 28, to.getX() + 14, to.getZ() + 6));
		tp(server, to.getX() + 0.5, Y + 6, to.getZ() + 10, 180, 20);
		context.waitTicks(20);
		platform(context, server, to.getX() - 12, to.getZ() - 26, to.getX() + 12, to.getZ() + 4, 16);
		server.runCommand(String.format(Locale.ROOT, "epave deplacer %s %s west", pos(from), pos(to)));
		context.waitTicks(4);
		Object[] moved = state(server, airships.get(N - 1), to);
		check.accept(Boolean.TRUE.equals(moved[0]) && "west".equals(moved[1]) && nothingLeft(server, airships.get(N - 1), from),
				"epaves: /epave deplacer moves a wreck (facing " + moved[1] + ", nothing left where it was)");
		server.runCommand("epave remove " + pos(to));
		for (int i = 0; i < N; i++) {
			server.runCommand((i % 2 == 0 ? "epave remove " : "tent remove ") + pos(galleonSlot(i)));
			if (i < N - 1) {
				server.runCommand((i % 2 == 1 ? "epave remove " : "tent remove ") + pos(airshipSlot(i)));
			}
		}
		context.waitTicks(10);
		boolean clean = nothingLeft(server, airships.get(N - 1), to);
		for (int i = 0; i < N; i++) {
			clean &= nothingLeft(server, galleons.get(i), galleonSlot(i));
			if (i < N - 1) {
				clean &= nothingLeft(server, airships.get(i), airshipSlot(i));
			}
		}
		check.accept(clean, "epaves: /epave remove and /tent remove take them away, nothing left (block, collisions, block entity, item)");
		// seen from near the first wreck (the test client keeps only the chunks round the player up to date)
		server.runCommand("gamemode spectator @a");
		tp(server, galleonSlot(0).getX() + 0.5, Y + 12, Z + 12, 180, 50);
		context.waitTicks(30);
		String clientLeft = context.computeOnClient((MinecraftClient c) -> {
			if (c.world == null) {
				return "no client world";
			}
			StringBuilder sb = new StringBuilder();
			for (int i = 0; i < N; i++) {
				for (BlockPos b : new BlockPos[] {galleonSlot(i), airshipSlot(i)}) {
					boolean col = TentCollisions.at(c.world, b) != null, be = c.world.getBlockEntity(b) instanceof WreckBlockEntity;
					if (col || be) {
						sb.append(b.toShortString()).append(col ? " (collisions)" : "").append(be ? " (block entity)" : "").append("; ");
					}
				}
			}
			return sb.toString();
		});
		check.accept(clientLeft.isEmpty(), "epaves: removed on the client too" + (clientLeft.isEmpty() ? "" : ": left " + clientLeft));
		server.runCommand("gamemode spectator @a");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 24, Z - 56, X + 250, AIRSHIP_Z + 8));

		// ---- every ship whose wreck is generated (the pilots now, the eighteen others as their generators are run)
		everyGeneratedShip(context, server, world, check, log, shot, allShots);
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
	}

	/** Where the wrecks of every generated ship are laid in turn: the classic one, and another variant beside it. */
	private static final int GEN_X = X + 620, GEN_STEP = 52;

	/**
	 * Every ship whose wreck is generated (its patch and descriptors read), one after the other on a platform of its own: its
	 * classic wreck and one other variant (a different one for each ship, in turn) placed by command, each with its block,
	 * facing, block entity, collision boxes; one screenshot of the two (when {@code allShots}); a survival player stands on
	 * the classic wreck's deck spot {@code pont_a} and walks towards {@code pont_b} (he stays on the deck); both removed,
	 * nothing left. A ship generated later is covered without touching this test.
	 */
	static void everyGeneratedShip(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world,
			BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot, boolean allShots) {
		List<WreckTypes.Ship> ships = new java.util.ArrayList<>();
		for (WreckTypes.Ship s : WreckTypes.SHIPS) {
			if (WreckTypes.available(WreckTypes.get(s.id(), WreckTypes.Variant.CLASSIQUE))) {
				ships.add(s);
			}
		}
		log.accept("epaves: " + ships.size() + " generated ship(s): " + ships.stream().map(WreckTypes.Ship::id).toList());
		check.accept(ships.size() >= 2, "epaves: at least the two pilots are generated (" + ships.size() + " ships)");
		BlockPos a = new BlockPos(GEN_X, Y, Z), b = new BlockPos(GEN_X + GEN_STEP, Y, Z);
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", GEN_X - 34, Z - 104, GEN_X + GEN_STEP + 34, Z + 14));
		tp(server, GEN_X + GEN_STEP / 2.0, Y + 20, Z + 24, 180, 40);
		context.waitTicks(30);
		platform(context, server, GEN_X - 32, Z - 102, GEN_X + GEN_STEP + 32, Z + 12, 40);
		int index = 0, placedShips = 0, walked = 0, holds = 0, entered = 0;
		for (WreckTypes.Ship s : ships) {
			TentType classic = WreckTypes.get(s.id(), WreckTypes.Variant.CLASSIQUE);
			// another variant for each ship, in turn: sunken, jungle, cursed
			TentType other = WreckTypes.get(s.id(), WreckTypes.VARIANTS.get(1 + index % (WreckTypes.VARIANTS.size() - 1)));
			index++;
			server.runCommand("gamemode creative @a");
			server.runCommand(String.format(Locale.ROOT, "epave place %s %s south", classic.id(), pos(a)));
			server.runCommand(String.format(Locale.ROOT, "epave place %s %s south", other.id(), pos(b)));
			context.waitTicks(4);
			Object[] sa = state(server, classic, a), sb = state(server, other, b);
			boolean ok = Boolean.TRUE.equals(sa[0]) && "south".equals(sa[1]) && Boolean.TRUE.equals(sa[2]) && Boolean.TRUE.equals(sa[3]) && (int) sa[5] > 0
					&& Boolean.TRUE.equals(sb[0]) && Boolean.TRUE.equals(sb[2]) && Boolean.TRUE.equals(sb[3]);
			check.accept(ok, String.format(Locale.ROOT, "epaves [%s]: %s and %s placed, block entities, %d collision boxes", s.id(), classic.id(), other.id(),
					sa[5]));
			placedShips += ok ? 1 : 0;
			if (allShots) {
				server.runCommand("gamemode spectator @a");
				TentType.Box e = classic.extent(TentType.SOUTH);
				double back = Math.min(40, e.depth() * 0.45), size = Math.max(e.depth(), e.width());
				if (size < 24) {
					// a small ship (rowboat, balloon, galleys): the classic one alone, close, from the south-east
					double cz = Z + (e.z0() + e.z1()) / 2;
					look(server, GEN_X + size * 0.6, Y + Math.max(4, size * 0.45), cz + size * 0.9, GEN_X, Y + 1, cz);
				} else {
					look(server, GEN_X + GEN_STEP / 2.0, Y + Math.max(10, e.height() * 0.8), Z + 16 + back * 0.3, GEN_X + GEN_STEP / 2.0, Y + 3,
							Z - back);
				}
				for (int k = 0; k < 60 && !context.computeOnClient((MinecraftClient c) -> WreckModels.ready(s.id())); k++) {
					context.waitTicks(10);
				}
				context.waitTicks(30);
				shot.accept("epaves_navire_" + s.id());
				// at ground level from the side (west: the other wreck stands east), the eye one block above the ground: the hull
				// rests on it, not in the air
				double midZ = Z + (e.z0() + e.z1()) / 2, side = GEN_X + e.x0() - Math.max(10, Math.min(30, e.depth() * 0.45));
				look(server, side, Y + 1.0, midZ, GEN_X, Y + 1.5, midZ);
				context.waitTicks(30);
				shot.accept("epaves_navire_" + s.id() + "_ras_du_sol");
			}
			// the deck: a survival player stands on pont_a and walks towards pont_b
			double[] pa = spot(classic, "pont_a", a, TentType.SOUTH), pb = spot(classic, "pont_b", a, TentType.SOUTH);
			if (pa == null || pb == null) {
				check.accept(false, "epaves [" + s.id() + "]: its descriptor has the deck spots pont_a and pont_b");
			} else {
				server.runCommand("gamemode survival @a");
				float yaw = (float) Math.toDegrees(Math.atan2(-(pb[0] - pa[0]), pb[2] - pa[2]));
				// dropped from just above a step (0.65): he lands on the highest box under his feet, never half inside one (a box of the
				// deck a little higher than the spot, under a corner of his feet, would hold him in place)
				tp(server, pa[0], pa[1] + 0.65, pa[2], yaw, 10);
				context.waitTicks(20);
				double[] p0 = clientPos(context);
				double dist = Math.hypot(pb[0] - pa[0], pb[2] - pa[2]);
				int ticks = (int) Math.max(6, Math.min(50, dist / 0.216));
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
				double floor = Math.min(pa[1], pb[1]);
				boolean stands = p0[3] > 0 && Math.abs(p0[1] - pa[1]) < 0.8;
				boolean stays = lowest >= floor - 0.9 && moved >= Math.min(1.0, dist * 0.4);
				log.accept(String.format(Locale.ROOT, "epaves [%s] deck walk: y %.2f (spot %.2f) -> %.2f, lowest %.2f, moved %.2f of %.2f", s.id(), p0[1], pa[1],
						p1[1], lowest, moved, dist));
				check.accept(stands && stays, String.format(Locale.ROOT,
						"epaves [%s]: a survival player stands on the deck (y %.2f, spot %.2f) and walks along it (lowest %.2f, moved %.2f of %.2f)", s.id(), p0[1],
						pa[1], lowest, moved, dist));
				walked += stands && stays ? 1 : 0;
			}
			// the hold (1.38.1): a survival player walks from acces_dep (reached from the ground) along the opened breach and
			// its ramp of planks to acces_arr, inside the hold that was closed, without jumping
			double[] ha = spot(classic, "acces_dep", a, TentType.SOUTH), hb = spot(classic, "acces_arr", a, TentType.SOUTH);
			if (ha != null && hb != null) {
				holds++;
				if (allShots) {
					// the breach and its ramp as a player coming to it sees them: from behind acces_dep, a little aside and above
					server.runCommand("gamemode spectator @a");
					double bx = hb[0] - ha[0], bz = hb[2] - ha[2], bl = Math.max(1e-6, Math.hypot(bx, bz));
					look(server, ha[0] - bx / bl * 3.5 + bz / bl * 2.0, ha[1] + 2.2, ha[2] - bz / bl * 3.5 - bx / bl * 2.0, (ha[0] + hb[0]) / 2,
							(ha[1] + hb[1]) / 2 + 0.9, (ha[2] + hb[2]) / 2);
					context.waitTicks(15);
					shot.accept("epaves_navire_" + s.id() + "_breche");
				}
				server.runCommand("gamemode survival @a");
				float yaw = (float) Math.toDegrees(Math.atan2(-(hb[0] - ha[0]), hb[2] - ha[2]));
				tp(server, ha[0], ha[1] + 0.65, ha[2], yaw, 10);
				context.waitTicks(20);
				double dist = Math.hypot(hb[0] - ha[0], hb[2] - ha[2]);
				double ux = (hb[0] - ha[0]) / dist, uz = (hb[2] - ha[2]) / dist;
				// he walks until he reaches acces_arr (beyond it the hold may go on lower: he is stopped there, his height read there)
				int ticks = (int) Math.ceil(dist / 0.216) + 12;
				double[] p1 = clientPos(context);
				double along = 0;
				context.getInput().holdKey(o -> o.forwardKey);
				for (int k = 0; k < ticks; k++) {
					context.waitTicks(1);
					p1 = clientPos(context);
					along = (p1[0] - ha[0]) * ux + (p1[2] - ha[2]) * uz;
					if (along >= dist - 0.1) {
						break;
					}
				}
				context.getInput().releaseKey(o -> o.forwardKey);
				boolean in = along >= dist * 0.8 && Math.abs(p1[1] - hb[1]) < 0.8;
				log.accept(String.format(Locale.ROOT, "epaves [%s] hold walk: from (%.2f %.2f %.2f) towards (%.2f %.2f %.2f): at (%.2f %.2f %.2f), %.2f of %.2f along",
						s.id(), ha[0], ha[1], ha[2], hb[0], hb[1], hb[2], p1[0], p1[1], p1[2], along, dist));
				check.accept(in, String.format(Locale.ROOT, "epaves [%s]: a survival player walks into the opened hold without jumping (%.2f of %.2f, y %.2f, hold floor %.2f)",
						s.id(), along, dist, p1[1], hb[1]));
				entered += in ? 1 : 0;
			}
			server.runCommand("gamemode creative @a");
			server.runCommand("epave remove " + pos(a));
			server.runCommand("tent remove " + pos(b));
			context.waitTicks(5);
			check.accept(nothingLeft(server, classic, a) && nothingLeft(server, other, b), "epaves [" + s.id() + "]: removed, nothing left");
		}
		log.accept("epaves: every generated ship: " + placedShips + " placed, " + walked + " walked on, of " + ships.size() + "; " + entered
				+ " entered by the opened hold, of " + holds);
		server.runCommand("gamemode spectator @a");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", GEN_X - 34, Z - 104, GEN_X + GEN_STEP + 34, Z + 14));
	}

	// ------------------------------------------------------------------ across a restart (solo)

	/** Before the restart: the classic galleon's wreck facing west on land, the cursed airship's facing north. */
	public static void beforeRestart(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check) {
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART.getX() - 56, RESTART.getZ() - 30, RESTART.getX() + 70,
				RESTART.getZ() + 30));
		context.waitTicks(10);
		platform(context, server, RESTART.getX() - 54, RESTART.getZ() - 28, RESTART.getX() + 68, RESTART.getZ() + 28, 22);
		TentType gal = WreckTypes.get("galleon", WreckTypes.Variant.CLASSIQUE), air = WreckTypes.get("steampunk_airship", WreckTypes.Variant.MAUDITE);
		server.runCommand(String.format(Locale.ROOT, "epave place %s %s west", gal.id(), pos(RESTART)));
		server.runCommand(String.format(Locale.ROOT, "epave place %s %s north", air.id(), pos(RESTART.add(40, 0, 0))));
		context.waitTicks(4);
		boolean ok = Boolean.TRUE.equals(state(server, gal, RESTART)[0]) && Boolean.TRUE.equals(state(server, air, RESTART.add(40, 0, 0))[0]);
		check.accept(ok, "epaves: two wrecks placed before the restart (galleon facing west, airship facing north)");
	}

	/** After the restart: both there again, same type and facing, block entity, collisions, drawn; then removed. */
	public static void afterRestart(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> shot) {
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART.getX() - 56, RESTART.getZ() - 30, RESTART.getX() + 70,
				RESTART.getZ() + 30));
		server.runCommand("gamemode spectator @a");
		server.runCommand("time set 6000");
		look(server, RESTART.getX() + 20, Y + 26, RESTART.getZ() + 40, RESTART.getX() + 20, Y + 2, RESTART.getZ());
		context.waitTicks(40);
		world.waitForChunksRender();
		TentType gal = WreckTypes.get("galleon", WreckTypes.Variant.CLASSIQUE), air = WreckTypes.get("steampunk_airship", WreckTypes.Variant.MAUDITE);
		Object[] g = state(server, gal, RESTART), a = state(server, air, RESTART.add(40, 0, 0));
		check.accept(Boolean.TRUE.equals(g[0]) && "west".equals(g[1]) && Boolean.TRUE.equals(g[2]) && Boolean.TRUE.equals(g[3]),
				"epaves: the galleon's wreck found again after the restart, facing " + g[1] + ", block entity and collisions");
		check.accept(Boolean.TRUE.equals(a[0]) && "north".equals(a[1]) && Boolean.TRUE.equals(a[2]) && Boolean.TRUE.equals(a[3]),
				"epaves: the airship's wreck found again after the restart, facing " + a[1] + ", block entity and collisions");
		boolean client = context.computeOnClient((MinecraftClient c) -> c.world != null && TentCollisions.at(c.world, RESTART) != null
				&& c.world.getBlockEntity(RESTART.add(40, 0, 0)) instanceof WreckBlockEntity);
		boolean models = waitModels(context);
		context.waitTicks(30);
		check.accept(client && models, "epaves: the two are known to the client and drawn after the restart");
		shot.accept("epaves_5_apres_redemarrage");
		server.runCommand("epave remove " + pos(RESTART));
		server.runCommand("tent remove " + pos(RESTART.add(40, 0, 0)));
		context.waitTicks(10);
		check.accept(nothingLeft(server, gal, RESTART) && nothingLeft(server, air, RESTART.add(40, 0, 0)), "epaves: removed after the restart, nothing left");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", RESTART.getX() - 56, RESTART.getZ() - 30, RESTART.getX() + 70,
				RESTART.getZ() + 30));
	}

	/** Unused import guard (the spots map type). */
	@SuppressWarnings("unused")
	private static Map<String, double[]> spotsOf(TentType t) {
		return WreckTypes.spots(t);
	}
}
