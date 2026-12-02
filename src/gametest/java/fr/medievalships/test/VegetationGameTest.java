package fr.medievalships.test;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.function.IntPredicate;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.TallPlantBlock;
import net.minecraft.block.enums.DoubleBlockHalf;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.model.BlockModelPart;
import net.minecraft.client.render.model.BlockStateModel;
import net.minecraft.entity.ItemEntity;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemGroups;
import net.minecraft.item.ItemStack;
import net.minecraft.item.ItemUsageContext;
import net.minecraft.item.Items;
import net.minecraft.registry.Registries;
import net.minecraft.registry.tag.BlockTags;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Hand;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.LightType;

import fr.medievalships.core.VegetationSettings;
import fr.medievalships.core.VegetationTypes;
import fr.medievalships.core.VegetationTypes.Model;
import fr.medievalships.core.VegetationTypes.Plant;
import fr.medievalships.core.VegetationTypes.Variant;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.vegetation.Vegetation;

/**
 * In-game checks of the necromantic vegetation (1.37.0), on the flat world at x {@value #X}: the forty-four blocks with their
 * own models on the client, in the tab "Natural Blocks" (and in their variant's tab when the necromantic decorations register
 * it); each of the forty plants placed with its item by a survival player on dirt, podzol, stone, coarse dirt and its
 * variant's soil (the item used up, the tall grass on two blocks), refused on glass and over air; no collision (a survival
 * player walks through a dense field without climbing), no random tick; the tall grass broken by either half (the other half
 * going too), dropped with shears and not by hand, a lower half put alone growing its upper half; the four soils placed with
 * their items, mined with a shovel; a closed, completely dark room with all forty plants and the random tick speed raised to
 * 1000 for ten seconds (a vanilla grass block under stone turned to dirt meanwhile, the plants all still there, none more);
 * then screenshots of a large mixed field of each variant by day and at night (the glowing tips counted) and of the four
 * soils. The solo run keeps the forty-four blocks across a world restart ({@link #beforeRestart}, {@link #afterRestart}).
 * Called from {@link ShipClientGameTest} (the whole run, or {@code -PgametestOnly=vegetation}).
 */
public final class VegetationGameTest {
	/** Away from every other scenario (the liquids end near 12400). */
	private static final int X = 15600, Z = 0;
	private static final int G = -60;
	/** The fields of the screenshots, one per variant. */
	private static final int FIELD_X = X + 110, FIELD = 20, FIELD_STEP = 30;
	private static final int RESTART_X = X + 260;

	private VegetationGameTest() {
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

	/** {@code /fill}, cut into slabs along x so that each stays under the game's limit of 32768 blocks per command. */
	private static void fill(TestServerContext server, int x0, int y0, int z0, int x1, int y1, int z1, String block) {
		int perX = (Math.abs(y1 - y0) + 1) * (Math.abs(z1 - z0) + 1);
		int step = Math.max(1, 30000 / perX);
		for (int x = Math.min(x0, x1); x <= Math.max(x0, x1); x += step) {
			int xe = Math.min(Math.max(x0, x1), x + step - 1);
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d %s", x, y0, z0, xe, y1, z1, block));
		}
	}

	private static List<Block> allBlocks() {
		List<Block> out = new ArrayList<>(Vegetation.plantBlocks());
		out.addAll(Vegetation.soilBlocks());
		return out;
	}

	private static String id(Block b) {
		return Registries.BLOCK.getId(b).getPath();
	}

	/**
	 * A right click of the survival player with a stack of one item on the top face of {@code ground}, through the item's own
	 * placement ({@code useOnBlock}); returns {block id above the ground, count left in the hand}.
	 */
	private static Object[] useOn(MinecraftServer srv, Item item, BlockPos ground) {
		ServerPlayerEntity pl = player(srv);
		ItemStack stack = new ItemStack(item);
		pl.setStackInHand(Hand.MAIN_HAND, stack);
		BlockHitResult hit = new BlockHitResult(new Vec3d(ground.getX() + 0.5, ground.getY() + 1.0, ground.getZ() + 0.5), Direction.UP, ground, false);
		stack.useOnBlock(new ItemUsageContext(pl, Hand.MAIN_HAND, hit));
		int left = pl.getStackInHand(Hand.MAIN_HAND).getCount();
		pl.setStackInHand(Hand.MAIN_HAND, ItemStack.EMPTY);
		return new Object[] {Registries.BLOCK.getId(srv.getOverworld().getBlockState(ground.up()).getBlock()).getPath(), left};
	}

	private static int drops(ServerWorld w, BlockPos p, Item item) {
		int n = 0;
		for (ItemEntity e : w.getEntitiesByClass(ItemEntity.class, new Box(p).expand(2.5), e -> e.getStack().isOf(item))) {
			n += e.getStack().getCount();
		}
		return n;
	}

	/** Puts a plant as a block (both halves for the tall grass), without updates (as a building tool would). */
	private static void put(ServerWorld w, BlockPos p, Block b) {
		if (b instanceof TallPlantBlock) {
			w.setBlockState(p, b.getDefaultState().with(TallPlantBlock.HALF, DoubleBlockHalf.LOWER), Block.NOTIFY_LISTENERS | Block.FORCE_STATE);
			w.setBlockState(p.up(), b.getDefaultState().with(TallPlantBlock.HALF, DoubleBlockHalf.UPPER), Block.NOTIFY_LISTENERS | Block.FORCE_STATE);
		} else {
			w.setBlockState(p, b.getDefaultState(), Block.NOTIFY_LISTENERS | Block.FORCE_STATE);
		}
	}

	private static int plantsIn(ServerWorld w, int x0, int y0, int z0, int x1, int y1, int z1) {
		int n = 0;
		for (BlockPos p : BlockPos.iterate(x0, y0, z0, x1, y1, z1)) {
			Block b = w.getBlockState(p).getBlock();
			if (Vegetation.plantBlocks().contains(b)) {
				n++;
			}
		}
		return n;
	}

	// ------------------------------------------------------------------ the scenario

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world,
			BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot) {
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		// the game rules' ids of 1.21.11 (the older names are tried too, harmless when unknown)
		server.runCommand("gamerule spawn_mobs false");
		server.runCommand("gamerule doMobSpawning false");
		tp(server, X + 20, G + 12, Z + 10, 0, 60);
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X - 16, Z - 16, X + 240, Z + 48));
		context.waitTicks(30);
		fill(server, X - 10, -63, Z - 10, X + 236, G, Z + 44, "stone");
		fill(server, X - 10, G + 1, Z - 10, X + 236, G + 14, Z + 44, "air");
		server.runCommand("kill @e[type=minecraft:item]");
		context.waitTicks(10);

		// ---- the registry, the config, the client's models
		List<Block> all = allBlocks();
		check.accept(all.size() == 44, "vegetation: 44 blocks registered (" + all.size() + ")");
		String noTicks = server.computeOnServer(srv -> {
			StringBuilder sb = new StringBuilder();
			for (Block b : Vegetation.plantBlocks()) {
				for (BlockState st : b.getStateManager().getStates()) {
					if (st.hasRandomTicks()) {
						sb.append(id(b)).append(' ');
					}
				}
			}
			return sb.toString();
		});
		check.accept(noTicks.isEmpty(), "vegetation: no plant has random ticks (no growth, spreading or withering) " + noTicks);
		VegetationSettings cfg = server.computeOnServer(srv -> ConfigManager.server().vegetation);
		check.accept(cfg != null && cfg.particles && cfg.particleChance > 0 && cfg.particleChance <= 0.05,
				"vegetation: the config section \"vegetation\" with rare particles by default (" + (cfg == null ? "none" : cfg.particleChance) + ")");
		String models = context.computeOnClient((MinecraftClient c) -> {
			StringBuilder bad = new StringBuilder();
			for (Block b : allBlocks()) {
				for (BlockState st : b.getStateManager().getStates()) {
					BlockStateModel m = c.getBlockRenderManager().getModel(st);
					String ns = m.particleSprite().getContents().getId().getNamespace();
					if (!"medievalships".equals(ns)) {
						bad.append(id(b)).append(' ');
						break;
					}
				}
			}
			return bad.toString();
		});
		check.accept(models.isEmpty(), "vegetation: the 44 blocks have their own models and textures on the client (missing: " + models + ")");
		int[] quads = context.computeOnClient((MinecraftClient c) -> {
			int[] n = new int[2];
			for (int k = 0; k < 2; k++) {
				Block b = Vegetation.block(new Plant(Model.FLEURS_NECROMANTIQUES, k == 0 ? Variant.NECROTIQUE : Variant.SANG));
				Block plain = Vegetation.block(new Plant(Model.HERBE_COURTE, Variant.SANG));
				BlockStateModel m = c.getBlockRenderManager().getModel((k == 0 ? b : plain).getDefaultState());
				for (BlockModelPart part : m.getParts(net.minecraft.util.math.random.Random.create(7))) {
					n[k] += part.getQuads(null).size();
				}
			}
			return n;
		});
		check.accept(quads[0] == 8 && quads[1] == 4, String.format(Locale.ROOT,
				"vegetation: crossed planes, plus the same planes glowing for the glowing tips (necrotic flowers %d quads, blood short grass %d)", quads[0], quads[1]));

		// ---- the creative tabs
		int[] tabs = context.computeOnClient((MinecraftClient c) -> {
			ItemGroups.updateDisplayContext(c.world.getEnabledFeatures(), true, c.world.getRegistryManager());
			int[] n = {0, 0, 0};
			ItemGroup natural = Registries.ITEM_GROUP.get(ItemGroups.NATURAL);
			for (Block b : allBlocks()) {
				if (natural != null && natural.getDisplayStacks().stream().anyMatch(s -> s.isOf(b.asItem()))) {
					n[0]++;
				}
			}
			for (Variant v : Variant.values()) {
				ItemGroup g = Registries.ITEM_GROUP.get(Vegetation.tab(v));
				if (g == null) {
					continue;
				}
				n[1]++;
				for (Plant p : VegetationTypes.plants(v)) {
					if (g.getDisplayStacks().stream().anyMatch(s -> s.isOf(Vegetation.item(p)))) {
						n[2]++;
					}
				}
				if (g.getDisplayStacks().stream().anyMatch(s -> s.isOf(Vegetation.soilItem(v)))) {
					n[2]++;
				}
			}
			return n;
		});
		check.accept(tabs[0] == 44, "vegetation: the 44 items are in the tab \"Natural Blocks\" (" + tabs[0] + ")");
		if (tabs[1] == 0) {
			log.accept("vegetation: no tab medievalships:necro_<variant> in this build (the 1.37 decorations are not merged): Natural Blocks only");
		} else {
			check.accept(tabs[2] == tabs[1] * 11, "vegetation: each variant's tab holds its ten plants and its soil (" + tabs[2] + " for " + tabs[1] + " tabs)");
		}

		// ---- placing with the item, survival, on five grounds; refused on glass and over air
		String[] grounds = {"minecraft:dirt", "minecraft:podzol", "minecraft:stone", "minecraft:coarse_dirt", null, "minecraft:glass"};
		for (int r = 0; r < grounds.length; r++) {
			int z = Z + r * 3;
			for (int c = 0; c < 40; c++) {
				Plant p = VegetationTypes.PLANTS.get(c);
				String ground = grounds[r] != null ? grounds[r] : "medievalships:" + p.variant().soilId();
				server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d %s", X + c * 2, G, z, ground));
			}
		}
		server.runCommand("gamemode survival @a");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");
		tp(server, X + 40, G + 1, Z - 4, 0, 30);
		context.waitTicks(5);
		for (int r = 0; r < grounds.length; r++) {
			int zz = Z + r * 3;
			boolean glass = r == grounds.length - 1;
			String[] res = server.computeOnServer(srv -> {
				StringBuilder bad = new StringBuilder();
				int ok = 0;
				for (int c = 0; c < 40; c++) {
					Plant p = VegetationTypes.PLANTS.get(c);
					BlockPos ground = new BlockPos(X + c * 2, G, zz);
					Object[] u = useOn(srv, Vegetation.item(p), ground);
					boolean placed = p.id().equals(u[0]) && (Integer) u[1] == 0;
					if (placed && p.model().form() == VegetationTypes.Form.DOUBLE) {
						BlockState up = srv.getOverworld().getBlockState(ground.up(2));
						placed = up.isOf(Vegetation.block(p)) && up.get(TallPlantBlock.HALF) == DoubleBlockHalf.UPPER;
					}
					boolean refused = "air".equals(u[0]) && (Integer) u[1] == 1;
					if (glass ? refused : placed) {
						ok++;
					} else {
						bad.append(p.id()).append('=').append(u[0]).append('/').append(u[1]).append(' ');
					}
				}
				return new String[] {String.valueOf(ok), bad.toString()};
			});
			String what = glass ? "refused on glass (the item kept)" : "placed with the item by a survival player on " + (grounds[r] == null ? "its variant's soil" : grounds[r]) + " (the item used up)";
			check.accept("40".equals(res[0]), "vegetation: the 40 plants " + what + ": " + res[0] + "/40 " + res[1]);
		}
		String overAir = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			StringBuilder bad = new StringBuilder();
			BlockPos floating = new BlockPos(X, G + 8, Z + 40);
			for (Block b : Vegetation.plantBlocks()) {
				if (b.getDefaultState().canPlaceAt(w, floating)) {
					bad.append(id(b)).append(' ');
				}
			}
			return bad.toString();
		});
		check.accept(overAir.isEmpty(), "vegetation: no plant can stand over air " + overAir);
		// the soils, with their items, on dirt; mined with a shovel, not carried by endermen
		String soils = server.computeOnServer(srv -> {
			StringBuilder bad = new StringBuilder();
			for (Variant v : Variant.values()) {
				BlockPos ground = new BlockPos(X + 90 + v.ordinal() * 2, G, Z);
				srv.getOverworld().setBlockState(ground, Blocks.DIRT.getDefaultState());
				Object[] u = useOn(srv, Vegetation.soilItem(v), ground);
				BlockState st = Vegetation.soil(v).getDefaultState();
				if (!v.soilId().equals(u[0]) || (Integer) u[1] != 0 || !st.isIn(BlockTags.SHOVEL_MINEABLE) || st.isIn(BlockTags.ENDERMAN_HOLDABLE)
						|| !st.isIn(Vegetation.SOIL)) {
					bad.append(v.soilId()).append(' ');
				}
			}
			return bad.toString();
		});
		check.accept(soils.isEmpty(), "vegetation: the 4 soils placed with their items, shovel-mined, never carried by endermen, plants grow on them " + soils);

		// ---- no collision: every plant state has an empty collision shape; a survival player walks through a dense field
		String solid = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			StringBuilder bad = new StringBuilder();
			for (int c = 0; c < 40; c++) {
				BlockPos p = new BlockPos(X + c * 2, G + 1, Z);
				if (!w.getBlockState(p).getCollisionShape(w, p).isEmpty()) {
					bad.append(id(w.getBlockState(p).getBlock())).append(' ');
				}
			}
			return bad.toString();
		});
		check.accept(solid.isEmpty(), "vegetation: no collision for any plant " + solid);
		server.runOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			java.util.Random rnd = new java.util.Random(3);
			for (int x = X; x <= X + 16; x++) {
				for (int z = Z + 22; z <= Z + 26; z++) {
					w.setBlockState(new BlockPos(x, G, z), Blocks.DIRT.getDefaultState());
					put(w, new BlockPos(x, G + 1, z), Vegetation.plantBlocks().get(rnd.nextInt(40)));
				}
			}
		});
		tp(server, X - 2 + 0.5, G + 1, Z + 24.5, -90, 0);
		context.waitTicks(10);
		double[] before = context.computeOnClient((MinecraftClient c) -> new double[] {c.player.getX(), c.player.getY()});
		context.getInput().holdKeyFor(o -> o.forwardKey, 50);
		double[] after = context.computeOnClient((MinecraftClient c) -> new double[] {c.player.getX(), c.player.getY()});
		log.accept(String.format(Locale.ROOT, "vegetation: walking through the field from x %.2f y %.2f to x %.2f y %.2f", before[0], before[1], after[0], after[1]));
		check.accept(after[0] - before[0] > 6.0 && Math.abs(after[1] - (G + 1)) < 0.1, String.format(Locale.ROOT,
				"vegetation: a survival player walks through a dense field without being stopped nor climbing (%.1f blocks, y %.2f)",
				after[0] - before[0], after[1]));

		// ---- the tall grass: either half breaks the other; shears drop it, the hand does not; a lower half alone grows its top
		Plant tall = new Plant(Model.HERBE_HAUTE, Variant.NECROTIQUE);
		Block tallBlock = Vegetation.block(tall);
		BlockPos ta = new BlockPos(X + 22, G + 1, Z + 24), tb = new BlockPos(X + 25, G + 1, Z + 24), tc = new BlockPos(X + 28, G + 1, Z + 24);
		server.runOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			for (BlockPos p : List.of(ta, tb, tc)) {
				w.setBlockState(p.down(), Blocks.DIRT.getDefaultState());
				put(w, p, tallBlock);
			}
		});
		tp(server, X + 25.5, G + 1, Z + 21.5, 0, 20);
		context.waitTicks(5);
		server.runCommand("kill @e[type=minecraft:item]");
		// one break at a time, its drops counted (and cleared) before the next: the two plants' items never mixed up
		int[] broke = new int[4], dropped = new int[2];
		int[] first = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			ServerPlayerEntity pl = player(srv);
			pl.setStackInHand(Hand.MAIN_HAND, ItemStack.EMPTY);
			pl.interactionManager.tryBreakBlock(ta.up());
			return new int[] {w.getBlockState(ta).isAir() ? 1 : 0, w.getBlockState(ta.up()).isAir() ? 1 : 0};
		});
		context.waitTicks(5);
		dropped[0] = server.computeOnServer(srv -> drops(srv.getOverworld(), ta, tallBlock.asItem()));
		server.runCommand("kill @e[type=minecraft:item]");
		int[] second = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			ServerPlayerEntity pl = player(srv);
			pl.setStackInHand(Hand.MAIN_HAND, new ItemStack(Items.SHEARS));
			pl.interactionManager.tryBreakBlock(tb);
			pl.setStackInHand(Hand.MAIN_HAND, ItemStack.EMPTY);
			return new int[] {w.getBlockState(tb).isAir() ? 1 : 0, w.getBlockState(tb.up()).isAir() ? 1 : 0};
		});
		context.waitTicks(5);
		dropped[1] = server.computeOnServer(srv -> drops(srv.getOverworld(), tb, tallBlock.asItem()));
		broke[0] = first[0];
		broke[1] = first[1];
		broke[2] = second[0];
		broke[3] = second[1];
		check.accept(broke[0] == 1 && broke[1] == 1, "vegetation: breaking the upper half of the tall grass breaks the lower one");
		check.accept(broke[2] == 1 && broke[3] == 1, "vegetation: breaking the lower half of the tall grass breaks the upper one");
		check.accept(dropped[0] == 0 && dropped[1] == 1, "vegetation: the tall grass drops itself once with shears, nothing by hand (" + dropped[0] + " / " + dropped[1] + ")");
		server.runCommand("kill @e[type=minecraft:item]");
		Plant flower = new Plant(Model.FLEURS_NECROMANTIQUES, Variant.SANG);
		server.runOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			w.setBlockState(tc.up(), Blocks.AIR.getDefaultState(), Block.NOTIFY_LISTENERS | Block.FORCE_STATE);
			put(w, tc, Vegetation.block(flower));
			player(srv).interactionManager.tryBreakBlock(tc);
		});
		context.waitTicks(5);
		int flowerDrop = server.computeOnServer(srv -> drops(srv.getOverworld(), tc, Vegetation.item(flower)));
		check.accept(flowerDrop == 1, "vegetation: a flower broken by hand drops itself (" + flowerDrop + ")");
		server.runCommand("kill @e[type=minecraft:item]");
		server.runCommand(String.format(Locale.ROOT, "setblock %d %d %d medievalships:%s[half=lower]", ta.getX(), ta.getY(), ta.getZ(), tall.id()));
		context.waitTicks(2);
		boolean grown = server.computeOnServer(srv -> {
			BlockState up = srv.getOverworld().getBlockState(ta.up());
			return up.isOf(tallBlock) && up.get(TallPlantBlock.HALF) == DoubleBlockHalf.UPPER;
		});
		check.accept(grown, "vegetation: a lower half of tall grass put alone (/setblock, a pattern) grows its upper half");

		// ---- complete darkness and fast random ticks: nothing spreads, nothing disappears
		int bx = X + 40, bz = Z + 22;
		fill(server, bx - 1, G - 1, bz - 1, bx + 11, G + 4, bz + 11, "stone");
		fill(server, bx, G, bz, bx + 9, G, bz + 9, "dirt");
		fill(server, bx, G + 1, bz, bx + 9, G + 3, bz + 9, "air");
		server.runOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			for (int i = 0; i < 40; i++) {
				put(w, new BlockPos(bx + (i % 10), G + 1, bz + (i / 10) * 2), Vegetation.plantBlocks().get(i));
			}
			// the control: a vanilla grass block under stone dies to dirt on a random tick
			w.setBlockState(new BlockPos(bx + 9, G, bz + 9), Blocks.GRASS_BLOCK.getDefaultState());
			w.setBlockState(new BlockPos(bx + 9, G + 1, bz + 9), Blocks.STONE.getDefaultState());
		});
		context.waitTicks(20);
		int[] dark = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			BlockPos p = new BlockPos(bx + 4, G + 1, bz + 4);
			return new int[] {w.getLightLevel(LightType.SKY, p), w.getLightLevel(LightType.BLOCK, p),
					plantsIn(w, bx - 1, G, bz - 1, bx + 11, G + 4, bz + 11)};
		});
		check.accept(dark[0] == 0 && dark[1] == 0, "vegetation: the closed room is completely dark (sky " + dark[0] + ", block " + dark[1] + ")");
		server.runCommand("gamerule random_tick_speed 1000");
		server.runCommand("gamerule randomTickSpeed 1000");
		context.waitTicks(200);
		server.runCommand("gamerule random_tick_speed 3");
		server.runCommand("gamerule randomTickSpeed 3");
		int[] afterDark = server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			int missing = 0;
			for (int i = 0; i < 40; i++) {
				if (!w.getBlockState(new BlockPos(bx + (i % 10), G + 1, bz + (i / 10) * 2)).isOf(Vegetation.plantBlocks().get(i))) {
					missing++;
				}
			}
			return new int[] {missing, plantsIn(w, bx - 1, G, bz - 1, bx + 11, G + 4, bz + 11),
					w.getBlockState(new BlockPos(bx + 9, G, bz + 9)).isOf(Blocks.DIRT) ? 1 : 0};
		});
		check.accept(afterDark[2] == 1, "vegetation: random ticks ran fast in the dark room (the control grass block under stone turned to dirt)");
		check.accept(afterDark[0] == 0, "vegetation: after 10 s of fast random ticks in complete darkness, all 40 plants are still there (" + afterDark[0] + " missing)");
		check.accept(afterDark[1] == dark[2], "vegetation: and none spread (" + dark[2] + " plant blocks before, " + afterDark[1] + " after)");

		// ---- the screenshots: a large mixed field of each variant, by day and at night; the four soils
		server.runCommand("gamemode spectator @a");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		for (Variant v : Variant.values()) {
			buildField(server, v, FIELD_X + v.ordinal() * FIELD_STEP, Z);
		}
		int sx = FIELD_X, sz = Z + 28;
		server.runOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			for (Variant v : Variant.values()) {
				for (int x = 0; x < 6; x++) {
					for (int z = 0; z < 6; z++) {
						w.setBlockState(new BlockPos(sx + v.ordinal() * 7 + x, G, sz + z), Vegetation.soil(v).getDefaultState());
					}
				}
			}
		});
		server.runCommand(String.format(Locale.ROOT, "kill @e[type=!minecraft:player,x=%d,y=%d,z=%d,distance=..90]", FIELD_X + 60, G, Z + 10));
		for (String time : new String[] {"jour", "nuit"}) {
			for (Variant v : Variant.values()) {
				int fx = FIELD_X + v.ordinal() * FIELD_STEP;
				server.runCommand(time.equals("jour") ? "time set 6000" : "time set 18000");
				look(server, fx - 3.5, G + 7.5, Z - 3.5, fx + FIELD / 2.0, G + 0.5, Z + FIELD / 2.0);
				context.waitTicks(30);
				world.waitForChunksRender();
				shot.accept("vegetation_" + v.suffix() + "_" + time);
				double share = FluidGameTest.share(glow(v, time.equals("nuit")));
				log.accept(String.format(Locale.ROOT, "vegetation %s %s: %.2f %% of the frame in its %s colour", v.suffix(), time, share,
						time.equals("nuit") ? "glowing" : "own"));
				if (time.equals("jour")) {
					check.accept(share >= 3.0, String.format(Locale.ROOT, "vegetation %s: the field is drawn in the variant's colours by day (%.1f %%)", v.suffix(), share));
				} else if (v != Variant.SANG) {
					check.accept(share >= 0.03, String.format(Locale.ROOT, "vegetation %s: glowing tips seen at night (%.2f %% of the frame)", v.suffix(), share));
				}
				if (time.equals("jour")) {
					look(server, fx + 6.5, G + 2.2, Z + 3.5, fx + 9.5, G + 1.0, Z + 8.5);
					context.waitTicks(15);
					shot.accept("vegetation_" + v.suffix() + "_gros_plan");
				}
			}
			server.runCommand(time.equals("jour") ? "time set 6000" : "time set 18000");
			look(server, sx + 13.5, G + 9, sz - 5.5, sx + 13.5, G, sz + 3);
			context.waitTicks(25);
			world.waitForChunksRender();
			shot.accept("vegetation_terres_" + time);
		}
		server.runCommand("time set 6000");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		server.runCommand("gamemode creative @a");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");
		server.runCommand("effect give @a minecraft:saturation infinite 4 true");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 16, Z - 16, X + 240, Z + 48));
	}

	/** Is this pixel of the variant's colour (by day: its plants; at night: its glowing tips, bright)? */
	private static IntPredicate glow(Variant v, boolean night) {
		return rgb -> {
			int r = (rgb >> 16) & 0xFF, g = (rgb >> 8) & 0xFF, b = rgb & 0xFF;
			if (night) {
				return switch (v) {
					case SANG -> r > 170 && g < 90 && b < 90;
					case IMPIE -> g > 150 && g > r + 30 && g > b + 60;
					case NECROTIQUE -> b > 170 && r > 110 && b > g + 60;
					case SPECTRAL -> g > 170 && b > 160 && Math.min(g, b) > r + 40;
				};
			}
			return switch (v) {
				case SANG -> r > g + 25 && r > b + 15;
				case IMPIE -> g > r + 6 && g > b + 10;
				case NECROTIQUE -> b > g + 8 && r > g + 2 && !(r > 230 && b > 230 && g < 30);
				case SPECTRAL -> g > r + 25 && b > r + 25;
			};
		};
	}

	/**
	 * A field of {@value #FIELD} x {@value #FIELD} blocks: the variant's soil with patches of coarse dirt, podzol and dirt, and
	 * its ten plants drawn at random with the weights of a natural cover (many short grasses, some tufts and flowers, a few
	 * bushes and brambles), the tall grass on two blocks, a few cells bare.
	 */
	private static void buildField(TestServerContext server, Variant v, int fx, int fz) {
		server.runOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			java.util.Random rnd = new java.util.Random(17 + v.ordinal());
			Model[] models = Model.values();
			int[] weights = {28, 18, 7, 10, 6, 5, 3, 8, 7, 4};
			int total = 0;
			for (int wt : weights) {
				total += wt;
			}
			Block[] grounds = {Vegetation.soil(v), Vegetation.soil(v), Vegetation.soil(v), Blocks.COARSE_DIRT, Blocks.PODZOL, Blocks.DIRT};
			for (int x = 0; x < FIELD; x++) {
				for (int z = 0; z < FIELD; z++) {
					BlockPos ground = new BlockPos(fx + x, G, fz + z);
					double d = Math.hypot(x - FIELD / 2.0, z - FIELD / 2.0) + rnd.nextGaussian() * 2.0;
					w.setBlockState(ground, (d < 7 ? Vegetation.soil(v) : grounds[rnd.nextInt(grounds.length)]).getDefaultState());
					if (rnd.nextInt(100) < 12) {
						continue;
					}
					int k = rnd.nextInt(total), m = 0;
					while (k >= weights[m]) {
						k -= weights[m++];
					}
					put(w, ground.up(), Vegetation.block(new Plant(models[m], v)));
				}
			}
		});
	}

	// ------------------------------------------------------------------ across a restart (solo)

	public static void beforeRestart(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check) {
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART_X - 4, Z - 4, RESTART_X + 92, Z + 8));
		context.waitTicks(10);
		fill(server, RESTART_X - 2, -63, Z - 2, RESTART_X + 90, G, Z + 6, "stone");
		fill(server, RESTART_X - 2, G + 1, Z - 2, RESTART_X + 90, G + 4, Z + 6, "air");
		server.runOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			List<Block> all = allBlocks();
			for (int i = 0; i < all.size(); i++) {
				BlockPos p = new BlockPos(RESTART_X + i * 2, G + 1, Z);
				w.setBlockState(p.down(), Blocks.DIRT.getDefaultState());
				put(w, p, all.get(i));
			}
		});
		context.waitTicks(20);
		int n = server.computeOnServer(srv -> present(srv.getOverworld()));
		check.accept(n == 44, "vegetation: the 44 blocks in place before the restart (" + n + ")");
	}

	private static int present(ServerWorld w) {
		List<Block> all = allBlocks();
		int n = 0;
		for (int i = 0; i < all.size(); i++) {
			BlockPos p = new BlockPos(RESTART_X + i * 2, G + 1, Z);
			BlockState st = w.getBlockState(p);
			boolean ok = st.isOf(all.get(i));
			if (ok && all.get(i) instanceof TallPlantBlock) {
				ok = w.getBlockState(p.up()).isOf(all.get(i));
			}
			n += ok ? 1 : 0;
		}
		return n;
	}

	public static void afterRestart(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> shot) {
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART_X - 4, Z - 4, RESTART_X + 92, Z + 8));
		server.runCommand("gamemode spectator @a");
		look(server, RESTART_X + 20.5, G + 5, Z - 6.5, RESTART_X + 30.5, G + 1, Z + 0.5);
		context.waitTicks(40);
		world.waitForChunksRender();
		int n = server.computeOnServer(srv -> present(srv.getOverworld()));
		check.accept(n == 44, "vegetation: the 44 blocks still in place after the restart (" + n + ")");
		int seen = context.computeOnClient((MinecraftClient c) -> {
			List<Block> all = allBlocks();
			int k = 0;
			for (int i = 0; i < all.size(); i++) {
				if (c.world.getBlockState(new BlockPos(RESTART_X + i * 2, G + 1, Z)).isOf(all.get(i))) {
					k++;
				}
			}
			return k;
		});
		check.accept(seen == 44, "vegetation: the client has the 44 after the restart (" + seen + ")");
		shot.accept("vegetation_apres_redemarrage");
		fill(server, RESTART_X - 2, G + 1, Z - 2, RESTART_X + 90, G + 4, Z + 6, "air");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", RESTART_X - 4, Z - 4, RESTART_X + 92, Z + 8));
	}
}
