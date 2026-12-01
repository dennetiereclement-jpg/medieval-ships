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
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemGroups;
import net.minecraft.item.ItemStack;
import net.minecraft.item.ItemUsageContext;
import net.minecraft.registry.Registries;
import net.minecraft.server.MinecraftServer;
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
import net.minecraft.world.LightType;

import fr.medievalships.client.NecroEffects;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.render.NecroRenderer;
import fr.medievalships.client.render.TentModels;
import fr.medievalships.core.NecroTypes;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TentTypes;
import fr.medievalships.necro.Necro;
import fr.medievalships.necro.NecroBlock;
import fr.medievalships.necro.NecroBlockEntity;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;
import fr.medievalships.tent.Tents;

/**
 * In-game checks of the necromantic decorations (1.36.0; 1.37.0: 160), on a stone platform of the flat world at x
 * {@value #X}: the tab "Décorations nécromantiques" with its 160 items and the three buckets, the four variant tabs with their
 * forty each (1.37.0); the models loaded on the client (forty models for 160 decorations, the four variants sharing one);
 * each of the twenty decorations of 1.36.0 placed with its item by a player in front of
 * it (the variant turning from one to the next: necrotic, blood, unholy, spectral...), its block, facing (towards the
 * player), block entity, collision boxes (server and client) and light; the item refused when a block stands in the way;
 * a decoration placed by a player looking east faces west; the collisions of the big ones (giant skull, ribcage, arch: their
 * boxes answer a collision query, the air beside them does not); an adventure player cannot break one; the admin removal
 * ({@code /tent remove}, {@code /necro remove}: nothing left, no item dropped, no light) and move ({@code /necro deplacer},
 * refused when the new place is not free); the client's effects near the decorations (particles counted) and the animation
 * drawn near; screenshots (the row of the twenty in one variant, the four variants of the giant skull, by day and at night).
 * 1.37.0, the twenty new ones in their four variants (80 objects): one per variant pass placed by the right click of a
 * survival player holding the item (the real client's use key), the others by {@code /necro place}, each checked (block,
 * facing, block entity, collisions); the necrotic ones kept for the effects (particles and ambient sounds counted), the
 * animation near and still far, and the screenshots by day and at night; the four variants of the small mausoleum and of
 * the ritual circle side by side. The solo run keeps six decorations (two of 1.37.0) across a world restart
 * ({@link #beforeRestart}, {@link #afterRestart}); the dedicated server runs {@link #run} over the network. Called from
 * {@link ShipClientGameTest}.
 */
public final class NecroGameTest {
	/** Away from every other scenario (the ghost ships are at 10380 to 10430). */
	private static final int X = 11200, Z = 0;
	private static final int GROUND = -60, Y = GROUND + 1;
	/**
	 * Four rows of ten decorations (the twenty of 1.36.0, then the twenty of 1.37.0), ten blocks apart along x, the rows
	 * sixteen blocks apart.
	 */
	private static final int STEP = 10, ROW = 16, PER_ROW = 10;
	/** Where the four variants of the giant skull stand side by side. */
	private static final int VARIANTS_Z = Z + 72;
	/** Where the four variants of the small mausoleum and of the ritual circle stand side by side (1.37.0). */
	private static final int NEW_VARIANTS_Z = Z + 90;
	/** The far edge of the scenario's ground. */
	private static final int FAR_Z = NEW_VARIANTS_Z + 10;
	/** Where the decorations kept across the restart stand. */
	private static final BlockPos RESTART = new BlockPos(X + 130, Y, Z);

	private NecroGameTest() {
	}

	// ------------------------------------------------------------------ helpers

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static void tp(TestServerContext server, double x, double y, double z, float yaw, float pitch) {
		server.runCommand(String.format(Locale.ROOT, "tp @p %.3f %.3f %.3f %.1f %.1f", x, y, z, yaw, pitch));
	}

	private static void look(TestServerContext server, double ex, double ey, double ez, double tx, double ty, double tz) {
		double dx = tx - ex, dy = ty - ey, dz = tz - ez;
		float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz));
		float pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.hypot(dx, dz)));
		tp(server, ex, ey - 1.62, ez, yaw, pitch);
	}

	private static String pos(BlockPos p) {
		return p.getX() + " " + p.getY() + " " + p.getZ();
	}

	/** The anchor of decoration number {@code i} (0-39) of the rows. */
	private static BlockPos slot(int i) {
		return new BlockPos(X + (i % PER_ROW) * STEP, Y, Z + (i / PER_ROW) * ROW);
	}

	/** The decoration of name {@code i} in the variant turning with it (necrotic, blood, unholy, spectral, necrotic...). */
	private static TentType turning(int i) {
		return NecroTypes.get(NecroTypes.NAMES.get(i).key(), NecroTypes.VARIANTS.get(i % 4));
	}

	/**
	 * Places a decoration with its item as a player standing {@code dist} blocks from the anchor on the side {@code from}
	 * (the player looks towards the anchor): the result's class name.
	 */
	private static String placeWithItem(TestServerContext server, TentType type, BlockPos a, Direction from, double dist) {
		float yaw = from.getOpposite().getPositiveHorizontalDegrees();
		tp(server, a.getX() + 0.5 + from.getOffsetX() * dist, a.getY(), a.getZ() + 0.5 + from.getOffsetZ() * dist, yaw, 30);
		return server.computeOnServer(srv -> {
			ServerPlayerEntity pl = player(srv);
			ItemStack stack = new ItemStack(Tents.item(type));
			pl.setStackInHand(Hand.MAIN_HAND, stack);
			BlockPos ground = a.down();
			BlockHitResult hit = new BlockHitResult(new Vec3d(ground.getX() + 0.5, ground.getY() + 1.0, ground.getZ() + 0.5), Direction.UP, ground, false);
			ActionResult r = stack.useOnBlock(new ItemUsageContext(pl, Hand.MAIN_HAND, hit));
			pl.setStackInHand(Hand.MAIN_HAND, ItemStack.EMPTY);
			return r.getClass().getSimpleName();
		});
	}

	/** The decoration at an anchor on the server: {type ok, facing, block entity, registered, luminance, block light}. */
	private static Object[] state(TestServerContext server, TentType type, BlockPos a) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			BlockState s = w.getBlockState(a);
			boolean ok = s.getBlock() instanceof NecroBlock b && b.tentType() == type;
			return new Object[] {ok, ok ? s.get(TentBlock.FACING).asString() : s.getBlock().toString(), w.getBlockEntity(a) instanceof NecroBlockEntity,
					TentCollisions.at(w, a) != null, s.getLuminance(), w.getLightLevel(LightType.BLOCK, a)};
		});
	}

	/** How many collision shapes of the props a world box touches (the mixin's path), on the server. */
	private static int shapes(TestServerContext server, Box box) {
		return server.computeOnServer(srv -> {
			List<VoxelShape> out = new ArrayList<>();
			TentCollisions.append(out, null, box, srv.getOverworld());
			return out.size();
		});
	}

	/**
	 * No decoration block, block entity, collision registration nor dropped item at an anchor, and (with {@code dark}: no
	 * other decoration left near it) no light either.
	 */
	private static boolean nothingLeft(TestServerContext server, TentType type, BlockPos a, boolean dark) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			Box around = TentCollisions.worldExtent(type, a, 0).expand(3);
			return !(w.getBlockState(a).getBlock() instanceof TentBlock) && w.getBlockEntity(a) == null && TentCollisions.at(w, a) == null
					&& w.getEntitiesByClass(ItemEntity.class, around, x -> true).isEmpty() && (!dark || w.getLightLevel(LightType.BLOCK, a) == 0);
		});
	}

	/** A flat stone floor with air above (in strips: a fill command changes at most 32768 blocks). */
	private static void platform(ClientGameTestContext context, TestServerContext server, int x0, int z0, int x1, int z1) {
		JungleGameTest.platform(context, server, x0, z0, x1, z1);
	}

	// ------------------------------------------------------------------ the scenario

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world,
			BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot) {
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		tp(server, X + 45, Y + 12, Z + 30, 180, 30);
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X - 16, Z - 16, X + 112, FAR_Z + 6));
		context.waitTicks(30);
		platform(context, server, X - 10, Z - 10, X + (PER_ROW - 1) * STEP + 10, FAR_Z);
		server.runCommand("kill @e[type=minecraft:item]");
		context.waitTicks(10);
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		List<String> missing = NecroTypes.missing();
		log.accept("necro: descriptors missing at start-up: " + missing.size() + (missing.isEmpty() ? "" : " " + missing));
		check.accept(missing.isEmpty(), "necro: the 160 descriptors are read (none replaced by the default envelope)");

		// ---- the tab and its eighty items, the models on the client (twenty for eighty, shared by the variants)
		Object[] tab = context.computeOnClient((MinecraftClient c) -> {
			ItemGroups.updateDisplayContext(c.world.getEnabledFeatures(), true, c.world.getRegistryManager());
			ItemGroup g = Registries.ITEM_GROUP.get(Necro.GROUP);
			if (g == null) {
				return new Object[] {-1, false, ""};
			}
			int n = 0, buckets = 0;
			boolean all = true;
			for (ItemStack s : g.getDisplayStacks()) {
				Item item = s.getItem();
				if (item instanceof net.minecraft.item.BucketItem) {
					buckets++; // the three necromantic liquids' buckets (1.36.0) share the tab
					continue;
				}
				n++;
				all &= item instanceof fr.medievalships.tent.TentItem ti && ti.tentType().isNecro();
			}
			return new Object[] {n, all, g.getDisplayName().getString(), buckets};
		});
		check.accept(Integer.valueOf(160).equals(tab[0]) && Boolean.TRUE.equals(tab[1]) && Integer.valueOf(3).equals(tab[3]),
				"necro: the tab \"" + tab[2] + "\" holds the 160 necromantic items (" + tab[0] + ") and the three liquid buckets (" + tab[3] + ")");
		// 1.37.0: the four variant tabs, each with the forty decorations of its variant (other features may add their own items)
		for (NecroTypes.Variant v : NecroTypes.VARIANTS) {
			Object[] vt = context.computeOnClient((MinecraftClient c) -> {
				ItemGroup g = Registries.ITEM_GROUP.get(Necro.variantGroup(v));
				if (g == null) {
					return new Object[] {-1, -1, ""};
				}
				int mine = 0, others = 0;
				for (ItemStack st : g.getDisplayStacks()) {
					if (st.getItem() instanceof fr.medievalships.tent.TentItem ti && ti.tentType().isNecro()) {
						if (NecroTypes.variantOf(ti.tentType()) == v) {
							mine++;
						} else {
							others++;
						}
					}
				}
				return new Object[] {mine, others, g.getDisplayName().getString()};
			});
			check.accept(Integer.valueOf(40).equals(vt[0]) && Integer.valueOf(0).equals(vt[1]),
					"necro: the tab \"" + vt[2] + "\" holds the forty decorations of its variant (" + vt[0] + ", " + vt[1] + " of another)");
		}
		Object[] models = context.computeOnClient((MinecraftClient c) -> {
			int loaded = 0, shared = 0;
			List<String> absent = new ArrayList<>();
			for (NecroTypes.Name n : NecroTypes.NAMES) {
				BbModel first = null;
				boolean same = true;
				for (NecroTypes.Variant v : NecroTypes.VARIANTS) {
					BbModel m = TentModels.get(NecroTypes.get(n.key(), v));
					if (m == null) {
						absent.add(n.id(v));
						continue;
					}
					loaded++;
					if (first == null) {
						first = m;
					} else {
						same &= m == first;
					}
				}
				if (first != null && same) {
					shared++;
				}
			}
			return new Object[] {loaded, shared, absent.size() > 6 ? absent.subList(0, 6) + "..." : absent.toString(), TentModels.reads(), TentModels.paths()};
		});
		log.accept(String.format(Locale.ROOT, "necro models: %s of 160 drawn, %s of 40 shared by their four variants; prop models read: %s files for %s paths",
				models[0], models[1], models[3], models[4]));
		check.accept(Integer.valueOf(160).equals(models[0]), "necro: the 160 decorations have their model on the client (missing: " + models[2] + ")");
		check.accept(Integer.valueOf(40).equals(models[1]), "necro: the four variants of each decoration share ONE loaded model (" + models[1] + " / 40)");
		check.accept((Integer) models[3] <= (Integer) models[4], "necro: each model file read once (" + models[3] + " reads, " + models[4] + " paths)");

		// ---- refused when something stands in its way (the giant skull, number 7)
		TentType skull = turning(6);
		BlockPos skullAt = slot(6);
		BlockPos obstacle = skullAt.add(1, 1, 1);
		server.runCommand("setblock " + pos(obstacle) + " minecraft:cobblestone");
		context.waitTicks(2);
		String refused = placeWithItem(server, skull, skullAt, Direction.SOUTH, 9);
		boolean none = server.computeOnServer(srv -> !(srv.getOverworld().getBlockState(skullAt).getBlock() instanceof TentBlock));
		check.accept(none && !"Success".equals(refused), "necro: the item is refused when a block stands in the decoration's extent (" + refused + ")");
		server.runCommand("setblock " + pos(obstacle) + " air");
		context.waitTicks(2);

		// ---- the twenty of 1.36.0, each placed with its item, facing the player in front of it (the variant turning)
		for (int i = 0; i < NecroTypes.NAMES_136; i++) {
			TentType t = turning(i);
			BlockPos a = slot(i);
			TentType.Box e = t.extent(TentType.SOUTH);
			check.accept(e.width() < STEP && e.depth() < ROW - 4, String.format(Locale.ROOT, "necro: %s fits its slot (%.1f x %.1f x %.1f)", t.id(), e.width(),
					e.height(), e.depth()));
			String r = placeWithItem(server, t, a, Direction.SOUTH, Math.max(4, e.z1() + 3));
			context.waitTicks(3);
			Object[] s = state(server, t, a);
			check.accept(Boolean.TRUE.equals(s[0]), "necro: " + t.id() + " placed with its item (" + r + ", " + s[1] + ")");
			check.accept("south".equals(s[1]), "necro: " + t.id() + " faces the player who placed it (" + s[1] + ")");
			check.accept(Boolean.TRUE.equals(s[2]) && Boolean.TRUE.equals(s[3]), "necro: " + t.id() + " has its block entity and its collision boxes");
			check.accept(Integer.valueOf(t.light()).equals(s[4]),
					String.format(Locale.ROOT, "necro: %s its anchor's luminance is its descriptor's light (%d; %s)", t.id(), t.light(), s[4]));
		}
		world.waitForChunksRender();
		context.waitTicks(20);
		// the light, once the light engine has spread it (the anchor's own light at least: a neighbour may give more)
		for (int i = 0; i < NecroTypes.NAMES_136; i++) {
			TentType t = turning(i);
			Object[] s = state(server, t, slot(i));
			check.accept((Integer) s[5] >= t.light() && t.light() > 0,
					String.format(Locale.ROOT, "necro: %s lights its foot (block light %s, descriptor %d)", t.id(), s[5], t.light()));
		}
		boolean clientKnows = context.computeOnClient((MinecraftClient c) -> {
			for (int i = 0; i < 20; i++) {
				BlockPos a = slot(i);
				if (c.world == null || TentCollisions.at(c.world, a) == null || !(c.world.getBlockEntity(a) instanceof NecroBlockEntity)) {
					return false;
				}
			}
			return true;
		});
		check.accept(clientKnows, "necro: the twenty are known to the client (block entities, collisions predicted)");

		// ---- the collisions of the big ones: giant skull (7), ribcage (9), arch (20)
		for (int i : new int[] {6, 8, 19}) {
			TentType t = turning(i);
			BlockPos a = slot(i);
			List<Box> boxes = TentCollisions.worldBoxes(t, a, TentType.SOUTH);
			check.accept(!boxes.isEmpty(), "necro: " + t.id() + " has collision boxes (" + boxes.size() + ")");
			if (boxes.isEmpty()) {
				continue;
			}
			Box biggest = boxes.get(0);
			for (Box b : boxes) {
				if (b.getLengthX() * b.getLengthY() * b.getLengthZ() > biggest.getLengthX() * biggest.getLengthY() * biggest.getLengthZ()) {
					biggest = b;
				}
			}
			int hit = shapes(server, biggest.contract(0.02));
			Box outside = TentCollisions.worldExtent(t, a, TentType.SOUTH);
			int beside = shapes(server, new Box(outside.maxX + 0.6, a.getY() + 0.1, outside.minZ, outside.maxX + 1.4, a.getY() + 1.8, outside.maxZ));
			check.accept(hit >= 1 && beside == 0, String.format(Locale.ROOT, "necro: %s is solid where its boxes are (%d shape(s)), free beside it (%d)", t.id(),
					hit, beside));
		}

		// ---- an adventure player cannot break one
		server.runCommand("gamemode adventure @a");
		BlockPos crystal = slot(0);
		tp(server, crystal.getX() + 0.5, Y, crystal.getZ() + 3.5, 180, 30);
		context.waitTicks(3);
		boolean broke = server.computeOnServer(srv -> player(srv).interactionManager.tryBreakBlock(crystal));
		Object[] after = state(server, turning(0), crystal);
		check.accept(!broke && Boolean.TRUE.equals(after[0]) && Boolean.TRUE.equals(after[3]),
				"necro: an adventure player cannot break a decoration (" + broke + ", still there: " + after[0] + ")");
		server.runCommand("gamemode creative @a");

		// ---- the effects near the decorations (particles counted on this client) and the animation drawn near
		server.runCommand("gamemode spectator @a");
		long spawned0 = context.computeOnClient((MinecraftClient c) -> NecroEffects.spawned);
		long animated0 = context.computeOnClient((MinecraftClient c) -> NecroRenderer.animatedFrames);
		look(server, slot(2).getX() + 0.5, Y + 3.5, slot(2).getZ() + 9, slot(2).getX() + 0.5, Y + 1.5, slot(2).getZ() + 0.5);
		context.waitTicks(100);
		long spawned = context.computeOnClient((MinecraftClient c) -> NecroEffects.spawned) - spawned0;
		long animated = context.computeOnClient((MinecraftClient c) -> NecroRenderer.animatedFrames) - animated0;
		log.accept("necro effects: " + spawned + " particle(s) in 5 s near the floating crystals, " + animated + " animated frame(s)");
		// about ten decorations within 24 blocks of the camera, at most 3 particles a second each (margin for chance)
		check.accept(spawned > 0 && spawned < 5 * 3 * 14, "necro: discreet particles near the decorations (" + spawned
				+ " in 5 s from the ten or so within 24 blocks)");
		shot.accept("necro_1_cristaux_flottants_pres");

		// ---- screenshots: the twenty in the turning variants, then the twenty in one variant (necrotic), by day and at night
		look(server, X + 45, Y + 22, Z + 46, X + 45, Y + 1, Z + 9);
		context.waitTicks(30);
		shot.accept("necro_2_les_vingt_variantes_tournantes");
		// the admin removal of the twenty (/tent remove), nothing left, then the twenty necrotic placed by /necro place
		for (int i = 0; i < 20; i++) {
			server.runCommand("tent remove " + pos(slot(i)));
		}
		context.waitTicks(15);
		boolean clean = true;
		for (int i = 0; i < 20; i++) {
			clean &= nothingLeft(server, turning(i), slot(i), true);
		}
		check.accept(clean, "necro: /tent remove takes the twenty away, nothing left (no block, collision, block entity, item nor light)");
		for (int i = 0; i < 20; i++) {
			TentType t = NecroTypes.get(NecroTypes.NAMES.get(i).key(), NecroTypes.Variant.NECROTIQUE);
			server.runCommand(String.format(Locale.ROOT, "necro place %s %s south", t.id(), pos(slot(i))));
		}
		world.waitForChunksRender();
		context.waitTicks(30);
		int placedNecro = 0;
		for (int i = 0; i < 20; i++) {
			TentType t = NecroTypes.get(NecroTypes.NAMES.get(i).key(), NecroTypes.Variant.NECROTIQUE);
			placedNecro += Boolean.TRUE.equals(state(server, t, slot(i))[0]) ? 1 : 0;
		}
		check.accept(placedNecro == 20, "necro: /necro place puts the twenty necrotic decorations (" + placedNecro + ")");
		shot.accept("necro_3_les_vingt_necrotiques_jour");
		server.runCommand("time set 18000");
		context.waitTicks(30);
		shot.accept("necro_4_les_vingt_necrotiques_nuit");
		server.runCommand("time set 6000");

		// ---- 1.37.0: the twenty new ones in their four variants (rows 3 and 4)
		newTwenty(context, server, world, check, log, shot);

		// ---- the four variants of the giant skull side by side, by day and at night
		for (int k = 0; k < 4; k++) {
			TentType t = NecroTypes.get("crane_geant", NecroTypes.VARIANTS.get(k));
			server.runCommand(String.format(Locale.ROOT, "necro place %s %d %d %d south", t.id(), X + 20 + k * 8, Y, VARIANTS_Z));
		}
		world.waitForChunksRender();
		look(server, X + 32, Y + 6, VARIANTS_Z + 17, X + 32, Y + 2, VARIANTS_Z);
		context.waitTicks(30);
		shot.accept("necro_5_crane_geant_quatre_variantes_jour");
		server.runCommand("time set 18000");
		context.waitTicks(30);
		shot.accept("necro_6_crane_geant_quatre_variantes_nuit");
		server.runCommand("time set 6000");

		// ---- facing: placed by a player looking east, it faces west (towards him); its boxes turn with it
		server.runCommand("gamemode creative @a");
		TentType dragon = NecroTypes.get("crane_dragon", NecroTypes.Variant.SANG);
		BlockPos d = slot(7);
		server.runCommand("tent remove " + pos(d));
		context.waitTicks(3);
		String rd = placeWithItem(server, dragon, d, Direction.WEST, 5);
		context.waitTicks(3);
		Object[] sd = state(server, dragon, d);
		int quarter = server.computeOnServer(srv -> {
			TentCollisions.Placed p = TentCollisions.at(srv.getOverworld(), d);
			return p == null ? -1 : p.quarter();
		});
		check.accept(Boolean.TRUE.equals(sd[0]) && "west".equals(sd[1]) && quarter == TentType.WEST,
				"necro: placed by a player looking east, the dragon skull faces west, towards him (" + rd + ", " + sd[1] + ", quarter " + quarter + ")");

		// ---- the admin move: /necro deplacer, then refused when the new place is not free (left where it was)
		BlockPos to = d.add(0, 0, ROW / 2 - 1);
		server.runCommand(String.format(Locale.ROOT, "necro deplacer %s %s north", pos(d), pos(to)));
		context.waitTicks(3);
		Object[] moved = state(server, dragon, to);
		check.accept(Boolean.TRUE.equals(moved[0]) && "north".equals(moved[1]) && Boolean.TRUE.equals(moved[3]) && nothingLeft(server, dragon, d, false),
				"necro: /necro deplacer moves the decoration (now at " + to.toShortString() + " facing " + moved[1] + ", nothing left where it was)");
		BlockPos blocked = slot(8);
		server.runCommand(String.format(Locale.ROOT, "necro deplacer %s %s", pos(to), pos(blocked)));
		context.waitTicks(3);
		Object[] stayed = state(server, dragon, to);
		check.accept(Boolean.TRUE.equals(stayed[0]) && "north".equals(stayed[1]) && Boolean.TRUE.equals(stayed[3]),
				"necro: /necro deplacer onto another decoration is refused, it stays where it was (" + stayed[1] + ")");

		// ---- the admin removal by /necro remove, and everything taken away
		server.runCommand("necro remove " + pos(to));
		context.waitTicks(3);
		check.accept(nothingLeft(server, dragon, to, false), "necro: /necro remove x y z, nothing left");
		for (int i = 0; i < 40; i++) {
			if (i != 7) {
				server.runCommand((i >= 20 ? "necro remove " : "tent remove ") + pos(slot(i)));
			}
		}
		for (int k = 0; k < 4; k++) {
			server.runCommand(String.format(Locale.ROOT, "tent remove %d %d %d", X + 20 + k * 8, Y, VARIANTS_Z));
		}
		context.waitTicks(5);
		int left = server.computeOnServer(srv -> {
			int n = 0;
			for (TentCollisions.Placed p : TentCollisions.all(srv.getOverworld())) {
				n += p.type().isNecro() && p.pos().getX() >= X - 16 && p.pos().getX() <= X + 112 ? 1 : 0;
			}
			return n;
		});
		check.accept(left == 0, "necro: every decoration of the scenario removed (" + left + " left)");
		boolean clientClean = context.computeOnClient((MinecraftClient c) -> c.world != null && TentCollisions.at(c.world, slot(0)) == null
				&& !(c.world.getBlockEntity(slot(0)) instanceof NecroBlockEntity));
		check.accept(clientClean, "necro: removed on the client too");
		server.runCommand("gamemode spectator @a");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 16, Z - 16, X + 112, FAR_Z + 6));
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
	}

	/** The new decoration number {@code k} (0-19, the 1.37.0 sheet) in a variant. */
	private static TentType fresh(int k, NecroTypes.Variant v) {
		return NecroTypes.get(NecroTypes.NAMES.get(NecroTypes.NAMES_136 + k).key(), v);
	}

	/** Its anchor: rows 3 and 4. */
	private static BlockPos freshSlot(int k) {
		return slot(NecroTypes.NAMES_136 + k);
	}

	/** The new decoration of each variant pass placed by a survival player's right click (small ones). */
	private static final String[] BY_HAND = {"panneau_funeraire", "groupement_bougies", "table_necromantique", "sarcophage_entrouvert"};

	/**
	 * 1.37.0: the twenty new decorations in each of the four variants: per variant, one placed by the right click of a
	 * survival player with the item and the nineteen others by {@code /necro place}, each checked (block, facing towards the
	 * player or the command's, block entity, collisions both sides); the blood, unholy and spectral ones removed after their
	 * pass, the necrotic ones kept for the effects (particles and sounds counted), the animation near and still far, and the
	 * screenshots by day and at night; then the four variants of the small mausoleum and of the ritual circle side by side.
	 */
	private static void newTwenty(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot) {
		List<NecroTypes.Variant> order = List.of(NecroTypes.Variant.SANG, NecroTypes.Variant.IMPIE, NecroTypes.Variant.SPECTRAL, NecroTypes.Variant.NECROTIQUE);
		for (int pass = 0; pass < 4; pass++) {
			NecroTypes.Variant v = order.get(pass);
			String hand = BY_HAND[pass];
			int handK = -1;
			for (int k = 0; k < 20; k++) {
				if (fresh(k, v) != null && NecroTypes.nameOf(fresh(k, v)).key().equals(hand)) {
					handK = k;
				}
			}
			if (handK >= 0) {
				TentType t = fresh(handK, v);
				Object[] r = JungleGameTest.clickPlace(context, server, t, freshSlot(handK));
				check.accept(Boolean.TRUE.equals(r[0]) && "south".equals(r[1]) && Boolean.TRUE.equals(r[2]),
						"necro: " + t.id() + " placed by the right click of a survival player, facing him, the item spent (" + r[0] + ", " + r[1] + ", " + r[2] + ")");
			}
			server.runCommand("gamemode creative @a");
			for (int k = 0; k < 20; k++) {
				if (k != handK) {
					server.runCommand(String.format(Locale.ROOT, "necro place %s %s south", fresh(k, v).id(), pos(freshSlot(k))));
				}
			}
			context.waitTicks(5);
			int ok = 0;
			List<String> wrong = new ArrayList<>();
			for (int k = 0; k < 20; k++) {
				TentType t = fresh(k, v);
				Object[] st = state(server, t, freshSlot(k));
				boolean good = Boolean.TRUE.equals(st[0]) && "south".equals(st[1]) && Boolean.TRUE.equals(st[2]) && Boolean.TRUE.equals(st[3])
						&& Integer.valueOf(t.light()).equals(st[4]);
				ok += good ? 1 : 0;
				if (!good) {
					wrong.add(t.id() + " " + st[1]);
				}
				TentType.Box e = t.extent(TentType.SOUTH);
				if (pass == 0) {
					check.accept(e.width() < STEP && e.depth() < ROW - 4, String.format(Locale.ROOT, "necro: %s fits its slot (%.1f x %.1f x %.1f)",
							NecroTypes.nameOf(t).key(), e.width(), e.height(), e.depth()));
				}
			}
			check.accept(ok == 20, "necro: the twenty new " + v.suffix() + " decorations placed, facing south, block entity, collisions, light (" + ok
					+ " / 20" + (wrong.isEmpty() ? "" : ", wrong: " + wrong) + ")");
			if (v != NecroTypes.Variant.NECROTIQUE) {
				for (int k = 0; k < 20; k++) {
					server.runCommand("necro remove " + pos(freshSlot(k)));
				}
				context.waitTicks(5);
				boolean clean = true;
				for (int k = 0; k < 20; k++) {
					clean &= nothingLeft(server, fresh(k, v), freshSlot(k), false);
				}
				check.accept(clean, "necro: /necro remove takes the twenty new " + v.suffix() + " ones away, nothing left");
			}
		}
		world.waitForChunksRender();
		boolean clientKnows = context.computeOnClient((MinecraftClient c) -> {
			for (int k = 0; k < 20; k++) {
				if (c.world == null || TentCollisions.at(c.world, freshSlot(k)) == null || !(c.world.getBlockEntity(freshSlot(k)) instanceof NecroBlockEntity)) {
					return false;
				}
			}
			return true;
		});
		check.accept(clientKnows, "necro: the twenty new necrotic ones are known to the client (block entities, collisions predicted)");

		// ---- the effects near the candles, the table and the mausoleum (particles and sounds counted), the animation near
		server.runCommand("gamemode spectator @a");
		long spawned0 = context.computeOnClient((MinecraftClient c) -> NecroEffects.spawned - NecroEffects.jungleSpawned);
		long sounds0 = context.computeOnClient((MinecraftClient c) -> NecroEffects.sounds - NecroEffects.jungleSounds);
		long anim0 = context.computeOnClient((MinecraftClient c) -> NecroRenderer.animatedFrames - NecroRenderer.jungleAnimatedFrames);
		context.runOnClient((MinecraftClient c) -> NecroEffects.promptSounds = true);
		BlockPos candles = freshSlot(10);
		look(server, candles.getX() + 0.5, Y + 3.5, candles.getZ() + 9, candles.getX() + 0.5, Y + 1.0, candles.getZ() + 0.5);
		context.waitTicks(120);
		context.runOnClient((MinecraftClient c) -> NecroEffects.promptSounds = false);
		long spawned = context.computeOnClient((MinecraftClient c) -> NecroEffects.spawned - NecroEffects.jungleSpawned) - spawned0;
		long sounds = context.computeOnClient((MinecraftClient c) -> NecroEffects.sounds - NecroEffects.jungleSounds) - sounds0;
		long anim = context.computeOnClient((MinecraftClient c) -> NecroRenderer.animatedFrames - NecroRenderer.jungleAnimatedFrames) - anim0;
		String played = context.computeOnClient((MinecraftClient c) -> String.join(", ", NecroEffects.PLAYED.stream().filter(x -> x.startsWith("necro_")).toList()));
		String kinds = context.computeOnClient((MinecraftClient c) -> {
			StringBuilder b = new StringBuilder();
			for (fr.medievalships.client.render.NecroRig.Fx f : fr.medievalships.client.render.NecroRig.Fx.values()) {
				b.append(f.name().toLowerCase(Locale.ROOT)).append(' ').append(NecroEffects.BY_KIND[f.ordinal()]).append(", ");
			}
			return b.toString();
		});
		log.accept("necro effects (1.37.0): " + spawned + " particle(s) and " + sounds + " sound(s) in 6 s near the candles, " + anim
				+ " animated frame(s); particles by kind so far: " + kinds + "sounds: " + played);
		check.accept(spawned > 0 && spawned < 6 * 3 * 14, "necro: discreet particles near the new decorations (" + spawned + " in 6 s)");
		check.accept(sounds > 0, "necro: ambient sounds near the new decorations (" + sounds + ")");
		check.accept(anim > 0, "necro: the animated bones of the new decorations move near them (" + anim + " animated frames)");
		shot.accept("necro_8_bougies_table_pres");
		// far away (beyond the animation distance, within the drawing one): drawn still (counted once the camera is there)
		look(server, X + 45, Y + 25, Z + 84, X + 45, Y, Z + 40);
		context.waitTicks(10);
		long still0 = context.computeOnClient((MinecraftClient c) -> NecroRenderer.stillFrames - NecroRenderer.jungleStillFrames);
		long anim1 = context.computeOnClient((MinecraftClient c) -> NecroRenderer.animatedFrames - NecroRenderer.jungleAnimatedFrames);
		context.waitTicks(30);
		long stillFar = context.computeOnClient((MinecraftClient c) -> NecroRenderer.stillFrames - NecroRenderer.jungleStillFrames) - still0;
		long animFar = context.computeOnClient((MinecraftClient c) -> NecroRenderer.animatedFrames - NecroRenderer.jungleAnimatedFrames) - anim1;
		check.accept(stillFar > 0 && animFar == 0, "necro: beyond the animation distance the decorations are drawn still (" + stillFar + " still frames, "
				+ animFar + " animated)");

		// ---- screenshots: the twenty new necrotic ones by day and at night
		look(server, X + 45, Y + 22, Z + 32 + 46, X + 45, Y + 1, Z + 32 + 9);
		context.waitTicks(30);
		shot.accept("necro_9_les_vingt_nouvelles_necrotiques_jour");
		server.runCommand("time set 18000");
		context.waitTicks(30);
		shot.accept("necro_10_les_vingt_nouvelles_necrotiques_nuit");
		server.runCommand("time set 6000");
		look(server, X + 20, Y + 9, Z + 32 + 33, X + 20, Y + 1, Z + 32 + 8);
		context.waitTicks(20);
		shot.accept("necro_15_nouvelles_moitie_gauche_pres");
		look(server, X + 70, Y + 9, Z + 32 + 33, X + 70, Y + 1, Z + 32 + 8);
		context.waitTicks(20);
		shot.accept("necro_16_nouvelles_moitie_droite_pres");

		// ---- the four variants of the small mausoleum and of the ritual circle side by side, by day and at night
		for (int k = 0; k < 4; k++) {
			NecroTypes.Variant v = NecroTypes.VARIANTS.get(k);
			server.runCommand(String.format(Locale.ROOT, "necro place %s %d %d %d south", NecroTypes.get("petit_mausolee", v).id(), X + 10 + k * 8, Y, NEW_VARIANTS_Z));
			server.runCommand(String.format(Locale.ROOT, "necro place %s %d %d %d south", NecroTypes.get("cercle_rituel", v).id(), X + 50 + k * 10, Y, NEW_VARIANTS_Z));
		}
		context.waitTicks(5);
		int four = 0;
		for (int k = 0; k < 4; k++) {
			NecroTypes.Variant v = NecroTypes.VARIANTS.get(k);
			four += Boolean.TRUE.equals(state(server, NecroTypes.get("petit_mausolee", v), new BlockPos(X + 10 + k * 8, Y, NEW_VARIANTS_Z))[0]) ? 1 : 0;
			four += Boolean.TRUE.equals(state(server, NecroTypes.get("cercle_rituel", v), new BlockPos(X + 50 + k * 10, Y, NEW_VARIANTS_Z))[0]) ? 1 : 0;
		}
		check.accept(four == 8, "necro: the four variants of the small mausoleum and of the ritual circle placed side by side (" + four + " / 8)");
		world.waitForChunksRender();
		look(server, X + 22, Y + 7, NEW_VARIANTS_Z + 15, X + 22, Y + 2, NEW_VARIANTS_Z);
		context.waitTicks(30);
		shot.accept("necro_11_petit_mausolee_quatre_variantes_jour");
		look(server, X + 65, Y + 8, NEW_VARIANTS_Z + 14, X + 65, Y, NEW_VARIANTS_Z);
		context.waitTicks(20);
		shot.accept("necro_12_cercle_rituel_quatre_variantes_jour");
		server.runCommand("time set 18000");
		context.waitTicks(30);
		shot.accept("necro_13_cercle_rituel_quatre_variantes_nuit");
		look(server, X + 22, Y + 7, NEW_VARIANTS_Z + 15, X + 22, Y + 2, NEW_VARIANTS_Z);
		context.waitTicks(20);
		shot.accept("necro_14_petit_mausolee_quatre_variantes_nuit");
		server.runCommand("time set 6000");
		for (int k = 0; k < 4; k++) {
			server.runCommand(String.format(Locale.ROOT, "necro remove %d %d %d", X + 10 + k * 8, Y, NEW_VARIANTS_Z));
			server.runCommand(String.format(Locale.ROOT, "necro remove %d %d %d", X + 50 + k * 10, Y, NEW_VARIANTS_Z));
		}
		context.waitTicks(5);
	}

	// ------------------------------------------------------------------ across a restart (solo)

	/**
	 * The six kept across the restart: four of 1.36.0 (one per variant), then two of 1.37.0 (the monumental tomb, blood, and
	 * the gallows, spectral), each its own facing.
	 */
	private static TentType restartType(int k) {
		return NecroTypes.get(new String[] {"obelisque", "puits", "statue", "cristal_geant", "tombe_monumentale", "potence"}[k],
				NecroTypes.VARIANTS.get(new int[] {0, 1, 2, 3, 1, 3}[k]));
	}

	private static final int RESTART_COUNT = 6;

	private static BlockPos restartPos(int k) {
		return RESTART.add(k * 8, 0, 0);
	}

	private static final String[] RESTART_FACINGS = {"south", "west", "north", "east", "west", "north"};

	/** Before the restart: four decorations, one per variant, each facing its own way. */
	public static void beforeRestart(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check) {
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART.getX() - 10, RESTART.getZ() - 10, RESTART.getX() + 56,
				RESTART.getZ() + 10));
		context.waitTicks(10);
		platform(context, server, RESTART.getX() - 6, RESTART.getZ() - 6, RESTART.getX() + 48, RESTART.getZ() + 6);
		int placed = 0;
		for (int k = 0; k < RESTART_COUNT; k++) {
			server.runCommand(String.format(Locale.ROOT, "necro place %s %s %s", restartType(k).id(), pos(restartPos(k)), RESTART_FACINGS[k]));
			context.waitTicks(2);
			placed += Boolean.TRUE.equals(state(server, restartType(k), restartPos(k))[0]) ? 1 : 0;
		}
		check.accept(placed == RESTART_COUNT, "necro: six decorations (two of 1.37.0) placed before the restart (" + placed + ")");
	}

	/** After the restart: the four are there again, same type and facing, block entity and collisions; then removed. */
	public static void afterRestart(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> shot) {
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART.getX() - 10, RESTART.getZ() - 10, RESTART.getX() + 56,
				RESTART.getZ() + 10));
		server.runCommand("gamemode spectator @a");
		look(server, RESTART.getX() + 20, Y + 8, RESTART.getZ() + 18, RESTART.getX() + 20, Y + 2, RESTART.getZ());
		context.waitTicks(40);
		world.waitForChunksRender();
		int found = 0;
		for (int k = 0; k < RESTART_COUNT; k++) {
			Object[] s = state(server, restartType(k), restartPos(k));
			boolean ok = Boolean.TRUE.equals(s[0]) && RESTART_FACINGS[k].equals(s[1]) && Boolean.TRUE.equals(s[2]) && Boolean.TRUE.equals(s[3])
					&& Integer.valueOf(restartType(k).light()).equals(s[4]);
			check.accept(ok, "necro: " + restartType(k).id() + " found again after the restart, facing " + s[1] + ", block entity and collisions");
			found += ok ? 1 : 0;
		}
		boolean client = context.computeOnClient((MinecraftClient c) -> {
			for (int k = 0; k < RESTART_COUNT; k++) {
				if (c.world == null || TentCollisions.at(c.world, restartPos(k)) == null || !(c.world.getBlockEntity(restartPos(k)) instanceof NecroBlockEntity)) {
					return false;
				}
			}
			return true;
		});
		check.accept(found == RESTART_COUNT && client, "necro: the six are known to the client after the restart");
		shot.accept("necro_7_apres_redemarrage");
		for (int k = 0; k < RESTART_COUNT; k++) {
			server.runCommand("tent remove " + pos(restartPos(k)));
		}
		context.waitTicks(15);
		boolean clean = true;
		for (int k = 0; k < RESTART_COUNT; k++) {
			clean &= nothingLeft(server, restartType(k), restartPos(k), true);
		}
		check.accept(clean, "necro: removed after the restart, nothing left");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", RESTART.getX() - 10, RESTART.getZ() - 10, RESTART.getX() + 56,
				RESTART.getZ() + 10));
	}
}
