package fr.medievalships.test;

import java.awt.image.BufferedImage;
import java.io.IOException;
import java.nio.file.Path;
import java.util.Locale;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.function.IntPredicate;

import javax.imageio.ImageIO;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.render.fluid.v1.FluidRenderHandler;
import net.fabricmc.fabric.api.client.render.fluid.v1.FluidRenderHandlerRegistry;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.texture.Sprite;
import net.minecraft.entity.effect.StatusEffects;
import net.minecraft.fluid.FlowableFluid;
import net.minecraft.fluid.FluidState;
import net.minecraft.fluid.Fluids;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemGroups;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Hand;
import net.minecraft.util.math.BlockPos;

import fr.medievalships.client.fluid.NecroFluidsClient;
import fr.medievalships.core.NecroFluidKind;
import fr.medievalships.core.NecroFluidSettings;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.fluid.NecroFluid;
import fr.medievalships.fluid.NecroFluidContact;
import fr.medievalships.fluid.NecroFluids;

/**
 * In-game checks of the three necromantic liquids (1.36.0), on the flat world at x {@value #X} (one strip of 40 blocks
 * per liquid): the client's render handler with two sprites of its own (not the missing texture) and the fog modifier installed; each
 * liquid poured from its bucket by a survival player (the bucket left empty), spreading over a glass basin's floor
 * (neighbouring cells filled, flowing), a cascade down a pillar (falling states, the pit below filled), picked up again with
 * the empty bucket (the bucket filled, the source gone, the flow receding to nothing: no infinite source); the contacts with
 * lava (side by side in a trench, lava falling on it, it falling on lava) and with water (falling on it): no stone,
 * cobblestone, obsidian or basalt anywhere in the glass area, lava still lava, water still water; two sources one block
 * apart making no third one unless {@code infiniteSources}; then in each display basin (3 deep, a cascade falling into it):
 * the effects of the defaults (corruption: poison and slowness; essence: weakness; blood: nothing), switched off by the
 * config, the blood's damage switched on, a burning player put out, a slow sinking and swimming up with the jump key; the
 * camera under the surface seen in the liquid by the client (fog and veil); screenshots by day of each basin, each cascade
 * and from under the surface, with their colours counted. The solo run keeps a source and its flow across a world restart
 * ({@link #beforeRestart}, {@link #afterRestart}). Called from {@link ShipClientGameTest}.
 */
public final class FluidGameTest {
	/** Away from every other scenario (the ghost ships end at 10430). */
	private static final int X = 12200, Z = 0;
	private static final int GROUND = -60, G = GROUND;
	/** Where the sources kept across the restart lie. */
	private static final int RESTART_X = X + 140;

	private FluidGameTest() {
	}

	// ------------------------------------------------------------------ helpers

	private static int bx(NecroFluidKind k) {
		return X + k.ordinal() * 40;
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	private static String pos(BlockPos p) {
		return p.getX() + " " + p.getY() + " " + p.getZ();
	}

	private static String id(NecroFluidKind k) {
		return "medievalships:" + k.id();
	}

	private static void tp(TestServerContext server, double x, double y, double z, float yaw, float pitch) {
		server.runCommand(String.format(Locale.ROOT, "tp @p %.3f %.3f %.3f %.1f %.1f", x, y, z, yaw, pitch));
	}

	/** Puts the player's eyes at (ex, ey, ez) looking at (tx, ty, tz). */
	private static void look(TestServerContext server, double ex, double ey, double ez, double tx, double ty, double tz) {
		double dx = tx - ex, dy = ty - ey, dz = tz - ez;
		float yaw = (float) Math.toDegrees(Math.atan2(-dx, dz));
		float pitch = (float) -Math.toDegrees(Math.atan2(dy, Math.hypot(dx, dz)));
		tp(server, ex, ey - 1.62, ez, yaw, pitch);
	}

	private static void fill(TestServerContext server, int x0, int y0, int z0, int x1, int y1, int z1, String block) {
		server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d %s", x0, y0, z0, x1, y1, z1, block));
	}

	private static void setblock(TestServerContext server, BlockPos p, String block) {
		server.runCommand("setblock " + pos(p) + " " + block);
	}

	/** 0 = no liquid of this kind, 1 = its source, 2 = flowing, 3 = flowing and falling; -1 = another fluid. */
	private static int state(FluidState f, NecroFluidKind k) {
		if (f.isEmpty()) {
			return 0;
		}
		if (f.getFluid() == NecroFluids.still(k)) {
			return 1;
		}
		if (f.getFluid() == NecroFluids.flowing(k)) {
			return f.get(FlowableFluid.FALLING) ? 3 : 2;
		}
		return -1;
	}

	private static int serverState(TestServerContext server, BlockPos p, NecroFluidKind k) {
		return server.computeOnServer(srv -> state(srv.getOverworld().getFluidState(p), k));
	}

	/** {sources, flowing} of this liquid in a box, on the server. */
	private static int[] count(TestServerContext server, NecroFluidKind k, int x0, int y0, int z0, int x1, int y1, int z1) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			int[] n = new int[2];
			for (BlockPos p : BlockPos.iterate(x0, y0, z0, x1, y1, z1)) {
				int s = state(w.getFluidState(p), k);
				if (s == 1) {
					n[0]++;
				} else if (s >= 2) {
					n[1]++;
				}
			}
			return n;
		});
	}

	/** Blocks a mixing of liquids would make (stone, cobblestone, obsidian, basalt) in a box, on the server. */
	private static int madeBlocks(TestServerContext server, int x0, int y0, int z0, int x1, int y1, int z1) {
		return server.computeOnServer(srv -> {
			ServerWorld w = srv.getOverworld();
			int n = 0;
			for (BlockPos p : BlockPos.iterate(x0, y0, z0, x1, y1, z1)) {
				Block b = w.getBlockState(p).getBlock();
				if (b == Blocks.STONE || b == Blocks.COBBLESTONE || b == Blocks.OBSIDIAN || b == Blocks.BASALT || b == Blocks.SMOOTH_BASALT) {
					n++;
				}
			}
			return n;
		});
	}

	/** Uses the item in the main hand as the player (the bucket's own ray from the eyes); the hand's item id afterwards. */
	private static String useHand(TestServerContext server, ItemStack stack) {
		return server.computeOnServer(srv -> {
			ServerPlayerEntity pl = player(srv);
			pl.setStackInHand(Hand.MAIN_HAND, stack);
			pl.interactionManager.interactItem(pl, srv.getOverworld(), pl.getStackInHand(Hand.MAIN_HAND), Hand.MAIN_HAND);
			String held = Registries.ITEM.getId(pl.getStackInHand(Hand.MAIN_HAND).getItem()).toString();
			pl.setStackInHand(Hand.MAIN_HAND, ItemStack.EMPTY);
			return held;
		});
	}

	private static double[] playerPos(ClientGameTestContext context) {
		return context.computeOnClient((MinecraftClient c) -> new double[] {c.player.getX(), c.player.getY(), c.player.getZ(), c.player.isOnGround() ? 1 : 0});
	}

	/** The share (%) of the pixels of the last screenshot that pass a colour test; -1 when it cannot be read. */
	static double share(IntPredicate rgbTest) {
		Path png = DryWaterGameTest.lastScreenshot;
		if (png == null) {
			return -1;
		}
		try {
			BufferedImage im = ImageIO.read(png.toFile());
			if (im == null) {
				return -1;
			}
			long hit = 0, total = 0;
			for (int y = 0; y < im.getHeight(); y += 2) {
				for (int x = 0; x < im.getWidth(); x += 2) {
					total++;
					if (rgbTest.test(im.getRGB(x, y))) {
						hit++;
					}
				}
			}
			return total == 0 ? -1 : 100.0 * hit / total;
		} catch (IOException | RuntimeException e) {
			return -1;
		}
	}

	/** Is this pixel of the liquid's colour? ({@code strict}: the lit surface; else the dim fog seen from inside) */
	static boolean liquidColour(NecroFluidKind k, int rgb, boolean strict) {
		int r = (rgb >> 16) & 0xFF, g = (rgb >> 8) & 0xFF, b = rgb & 0xFF;
		int m = strict ? 2 : 1;
		return switch (k) {
			case SANG -> r > g + 15 * m && r > b + 10 * m && r > 18;
			case CORRUPTION_IMPIE -> g > r + 10 * m && g > b + 10 * m;
			case ESSENCE_NECROTIQUE -> b > g + 10 * m && r > g + 5 * m && !(r > 230 && b > 230 && g < 30); // not the missing texture's magenta
		};
	}

	// ------------------------------------------------------------------ the scenario

	public static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world,
			BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot) {
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode creative @a");
		server.runCommand("time set 6000");
		server.runCommand("effect clear @a");
		NecroFluidSettings saved = server.computeOnServer(srv -> NecroFluidSettings.fromJson(new com.google.gson.Gson(),
				ConfigManager.liquids().toJson(new com.google.gson.Gson())));
		tp(server, X + 40, G + 20, Z + 20, 180, 40);
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X - 20, Z - 20, X + 110, Z + 50));
		context.waitTicks(30);
		server.runCommand("kill @e[type=minecraft:item]");

		// ---- the client: render handlers with sprites of their own, the fog modifier in place
		for (NecroFluidKind k : NecroFluidKind.values()) {
			String r = context.computeOnClient((MinecraftClient c) -> {
				FluidRenderHandler h = FluidRenderHandlerRegistry.INSTANCE.get(NecroFluids.still(k));
				FluidRenderHandler hf = FluidRenderHandlerRegistry.INSTANCE.get(NecroFluids.flowing(k));
				if (h == null || h != hf) {
					return "no handler";
				}
				Sprite[] s = h.getFluidSprites(c.world, BlockPos.ORIGIN, NecroFluids.still(k).getDefaultState());
				if (s == null || s.length < 2 || s[0] == null || s[1] == null) {
					return "no sprites";
				}
				// a missing texture would give the atlas' one missing sprite for both: two distinct sprites were found
				return s[0] != s[1] ? "" : "the same sprite for still and flowing (missing texture)";
			});
			check.accept(r.isEmpty(), "liquid " + k.id() + ": drawn by its own render handler with its own textures" + (r.isEmpty() ? "" : " (" + r + ")"));
		}
		check.accept(context.computeOnClient((MinecraftClient c) -> NecroFluidsClient.fogInstalled()), "liquids: their fog is in the game's fog modifiers");
		// ---- the creative tabs: "Tools & Utilities" always, "Décorations nécromantiques" when that tab exists
		int[] tabs = context.computeOnClient((MinecraftClient c) -> {
			ItemGroups.updateDisplayContext(c.world.getEnabledFeatures(), true, c.world.getRegistryManager());
			int[] n = {0, -1};
			ItemGroup tools = Registries.ITEM_GROUP.get(ItemGroups.TOOLS);
			ItemGroup necro = Registries.ITEM_GROUP.get(NecroFluids.NECRO_GROUP);
			for (NecroFluidKind k : NecroFluidKind.values()) {
				if (tools != null && tools.getDisplayStacks().stream().anyMatch(s -> s.isOf(NecroFluids.bucket(k)))) {
					n[0]++;
				}
				if (necro != null) {
					n[1] = Math.max(n[1], 0);
					if (necro.getDisplayStacks().stream().anyMatch(s -> s.isOf(NecroFluids.bucket(k)))) {
						n[1]++;
					}
				}
			}
			return n;
		});
		check.accept(tabs[0] == 3, "liquids: the three buckets are in the tab \"Tools & Utilities\" (" + tabs[0] + ")");
		if (tabs[1] < 0) {
			log.accept("liquids: no tab medievalships:necro in this build (the necromantic decorations are not merged): buckets in Tools only");
		} else {
			check.accept(tabs[1] == 3, "liquids: the three buckets are in the tab \"Décorations nécromantiques\" (" + tabs[1] + ")");
		}

		// ---- the areas: a display basin with its cascade (stone), a glass mechanics area, an infinite-source channel
		for (NecroFluidKind k : NecroFluidKind.values()) {
			int b = bx(k);
			fill(server, b - 10, -63, Z - 8, b + 12, G, Z + 38, "stone");
			fill(server, b - 10, G + 1, Z - 8, b + 12, G + 12, Z + 38, "air");
			// display basin 7 x 7, 3 deep, filled with sources; the cascade from an alcove behind it
			fill(server, b - 3, G - 2, Z - 3, b + 3, G, Z + 3, id(k));
			fill(server, b - 2, G + 1, Z - 5, b + 2, G + 6, Z - 5, "stone");
			fill(server, b - 1, G + 1, Z - 4, b - 1, G + 5, Z - 4, "stone");
			fill(server, b + 1, G + 1, Z - 4, b + 1, G + 5, Z - 4, "stone");
			fill(server, b, G + 1, Z - 4, b, G + 4, Z - 4, "stone");
			setblock(server, new BlockPos(b, G + 5, Z - 4), id(k));
			// mechanics area, all glass: whatever stone or obsidian appears there was made by a liquid
			fill(server, b - 7, G - 3, Z + 9, b + 9, G, Z + 30, "glass");
			// the bucket basin 5 x 5, 2 deep
			fill(server, b - 2, G - 1, Z + 12, b + 2, G, Z + 16, "air");
			// the cascade: a pillar in a 3 x 3 pit
			fill(server, b + 5, G, Z + 21, b + 7, G, Z + 23, "air");
			fill(server, b + 6, G, Z + 22, b + 6, G + 3, Z + 22, "glass");
			setblock(server, new BlockPos(b + 6, G + 4, Z + 22), id(k));
			// the trench: the liquid at one end, lava at the other
			fill(server, b - 5, G, Z + 26, b + 1, G, Z + 26, "air");
			setblock(server, new BlockPos(b - 5, G, Z + 26), id(k));
			setblock(server, new BlockPos(b + 1, G, Z + 26), "minecraft:lava");
			// three shafts: the liquid falling on lava, lava falling on the liquid, the liquid falling on water
			String[][] shafts = {{"minecraft:lava", id(k)}, {id(k), "minecraft:lava"}, {"minecraft:water", id(k)}};
			for (int i = 0; i < 3; i++) {
				int sx = b - 5 + 3 * i, sz = Z + 19;
				fill(server, sx - 1, G + 1, sz - 1, sx + 1, G + 4, sz + 1, "glass");
				fill(server, sx, G, sz, sx, G + 3, sz, "air");
				setblock(server, new BlockPos(sx, G, sz), shafts[i][0]);
				setblock(server, new BlockPos(sx, G + 3, sz), shafts[i][1]);
			}
		}
		// two sources one block apart in a glass channel (blood only: the rule is the same for the three)
		int cx = bx(NecroFluidKind.SANG);
		fill(server, cx - 2, G - 1, Z + 33, cx + 2, G, Z + 35, "glass");
		fill(server, cx - 1, G, Z + 34, cx + 1, G, Z + 34, "air");
		setblock(server, new BlockPos(cx - 1, G, Z + 34), id(NecroFluidKind.SANG));
		setblock(server, new BlockPos(cx + 1, G, Z + 34), id(NecroFluidKind.SANG));

		// ---- each liquid poured from its bucket by a survival player standing on the basin's rim
		server.runCommand("gamemode survival @a");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");
		for (NecroFluidKind k : NecroFluidKind.values()) {
			int b = bx(k);
			BlockPos target = new BlockPos(b - 1, G - 1, Z + 14);
			look(server, b - 2.5, G + 1 + 1.62, Z + 14.5, b - 0.5, G - 1.0, Z + 14.5);
			context.waitTicks(4);
			String held = useHand(server, new ItemStack(NecroFluids.bucket(k)));
			int s = serverState(server, target, k);
			check.accept(s == 1, "liquid " + k.id() + ": poured from its bucket, a source where the player looked (" + s + ")");
			check.accept("minecraft:bucket".equals(held), "liquid " + k.id() + ": the bucket is empty after pouring (" + held + ")");
		}
		context.waitTicks(240);
		world.waitForChunksRender();

		for (NecroFluidKind k : NecroFluidKind.values()) {
			int b = bx(k);
			// the basin's floor: the cells around the source filled by the flow
			int[] floor = count(server, k, b - 2, G - 1, Z + 12, b + 2, G - 1, Z + 16);
			log.accept(String.format(Locale.ROOT, "liquid %s basin floor: %d source(s), %d flowing", k.id(), floor[0], floor[1]));
			check.accept(floor[0] == 1 && floor[1] >= 20, String.format(Locale.ROOT,
					"liquid %s: spreads over the basin's floor (%d source, %d flowing cells of 24)", k.id(), floor[0], floor[1]));
			int above = count(server, k, b - 2, G, Z + 12, b + 2, G, Z + 16)[1];
			check.accept(above == 0, "liquid " + k.id() + ": does not climb (" + above + " cells above the floor)");
			// the cascade down the pillar into its pit
			int fall = serverState(server, new BlockPos(b + 7, G + 2, Z + 22), k);
			int pit = serverState(server, new BlockPos(b + 7, G, Z + 22), k);
			int pitCorner = serverState(server, new BlockPos(b + 5, G, Z + 21), k);
			check.accept(fall == 3, "liquid " + k.id() + ": falls down the pillar (state " + fall + ", 3 = falling)");
			check.accept(pit >= 2 && pitCorner >= 2, "liquid " + k.id() + ": the cascade fills the pit below (" + pit + ", corner " + pitCorner + ")");
			// the display cascade into the basin
			int display = serverState(server, new BlockPos(b, G + 2, Z - 3), k);
			check.accept(display == 3, "liquid " + k.id() + ": the display cascade falls into its basin (" + display + ")");
			// lava and water: nothing made, nothing replaced
			int made = madeBlocks(server, b - 7, G - 3, Z + 9, b + 9, G + 5, Z + 30);
			check.accept(made == 0, "liquid " + k.id() + ": no stone, cobblestone, obsidian or basalt made with lava or water (" + made + ")");
			Object[] contacts = server.computeOnServer(srv -> {
				ServerWorld w = srv.getOverworld();
				FluidState lavaUnder = w.getFluidState(new BlockPos(b - 5, G, Z + 19));
				FluidState liquidUnder = w.getFluidState(new BlockPos(b - 2, G, Z + 19));
				FluidState waterUnder = w.getFluidState(new BlockPos(b + 1, G, Z + 19));
				FluidState lavaEnd = w.getFluidState(new BlockPos(b + 1, G, Z + 26));
				FluidState liquidEnd = w.getFluidState(new BlockPos(b - 5, G, Z + 26));
				return new Object[] {lavaUnder.getFluid() == Fluids.LAVA, state(liquidUnder, k) == 1, waterUnder.getFluid() == Fluids.WATER,
						lavaEnd.getFluid() == Fluids.LAVA, state(liquidEnd, k) == 1};
			});
			check.accept(Boolean.TRUE.equals(contacts[0]), "liquid " + k.id() + ": falling on lava leaves it lava");
			check.accept(Boolean.TRUE.equals(contacts[1]), "liquid " + k.id() + ": lava falling on it leaves it in place");
			check.accept(Boolean.TRUE.equals(contacts[2]), "liquid " + k.id() + ": falling on water leaves it water (not replaced)");
			check.accept(Boolean.TRUE.equals(contacts[3]) && Boolean.TRUE.equals(contacts[4]), "liquid " + k.id() + ": side by side with lava in a trench, both stay");
			// the client sees the liquid (synchronised through its block)
			boolean seen = context.computeOnClient((MinecraftClient c) -> c.world.getFluidState(new BlockPos(b - 1, G - 1, Z + 14)).getFluid() instanceof NecroFluid);
			check.accept(seen, "liquid " + k.id() + ": the client has it");
		}

		// ---- no infinite source by default; with infiniteSources two sources make a third
		BlockPos middle = new BlockPos(cx, G, Z + 34);
		int mid = serverState(server, middle, NecroFluidKind.SANG);
		check.accept(mid == 2, "liquid sang: two sources make no third one by default (middle " + mid + ")");
		server.runOnServer(srv -> ConfigManager.liquids().get(NecroFluidKind.SANG).infiniteSources = true);
		setblock(server, middle, "air");
		context.waitTicks(60);
		mid = serverState(server, middle, NecroFluidKind.SANG);
		check.accept(mid == 1, "liquid sang: with infiniteSources, two sources make a third (middle " + mid + ")");
		server.runOnServer(srv -> ConfigManager.liquids().get(NecroFluidKind.SANG).infiniteSources = false);

		// ---- picked up with an empty bucket: the bucket filled, the source gone, the flow receding to nothing
		for (NecroFluidKind k : NecroFluidKind.values()) {
			int b = bx(k);
			look(server, b - 2.5, G + 1 + 1.62, Z + 14.5, b - 0.5, G - 0.3, Z + 14.5);
			context.waitTicks(4);
			String held = useHand(server, new ItemStack(Items.BUCKET));
			check.accept(("medievalships:" + k.bucketId()).equals(held), "liquid " + k.id() + ": an empty bucket picks the source up (" + held + ")");
			int s = serverState(server, new BlockPos(b - 1, G - 1, Z + 14), k);
			check.accept(s != 1, "liquid " + k.id() + ": the source is gone (" + s + ")");
		}
		context.waitTicks(260);
		for (NecroFluidKind k : NecroFluidKind.values()) {
			int b = bx(k);
			int[] left = count(server, k, b - 2, G - 1, Z + 12, b + 2, G, Z + 16);
			check.accept(left[0] == 0 && left[1] == 0, String.format(Locale.ROOT,
					"liquid %s: without its source the flow recedes to nothing (%d source, %d flowing left)", k.id(), left[0], left[1]));
		}

		// ---- effects in the display basins (a survival player standing on the bottom)
		server.runCommand("effect clear @a");
		for (NecroFluidKind k : NecroFluidKind.values()) {
			int b = bx(k);
			server.runOnServer(srv -> NecroFluidContact.resetTimers());
			tp(server, b + 0.5, G - 2, Z + 0.5, 0, 0);
			context.waitTicks(30);
			boolean[] fx = server.computeOnServer(srv -> {
				ServerPlayerEntity pl = player(srv);
				return new boolean[] {pl.hasStatusEffect(StatusEffects.POISON), pl.hasStatusEffect(StatusEffects.SLOWNESS),
						pl.hasStatusEffect(StatusEffects.WEAKNESS), pl.hasStatusEffect(StatusEffects.HUNGER)};
			});
			switch (k) {
				case SANG -> check.accept(!fx[0] && !fx[1] && !fx[2] && !fx[3], "liquid sang: no effect by default");
				case CORRUPTION_IMPIE -> check.accept(fx[0] && fx[1] && !fx[2], "liquid corruption_impie: poison and slowness on contact");
				case ESSENCE_NECROTIQUE -> check.accept(fx[2] && !fx[0], "liquid essence_necrotique: weakness on contact");
			}
			server.runCommand("effect clear @a");
		}
		// switched off by the config
		NecroFluidKind corr = NecroFluidKind.CORRUPTION_IMPIE;
		server.runOnServer(srv -> {
			ConfigManager.liquids().get(corr).effects = false;
			NecroFluidContact.resetTimers();
		});
		tp(server, bx(corr) + 0.5, G - 2, Z + 0.5, 0, 0);
		context.waitTicks(30);
		boolean poisoned = server.computeOnServer(srv -> player(srv).hasStatusEffect(StatusEffects.POISON));
		check.accept(!poisoned, "liquid corruption_impie: no effect once \"effects\" is switched off");
		server.runOnServer(srv -> ConfigManager.liquids().get(corr).effects = true);
		// the blood's damage switched on (no resistance now)
		NecroFluidKind sang = NecroFluidKind.SANG;
		tp(server, bx(sang) + 0.5, G - 2, Z + 0.5, 0, 0);
		server.runOnServer(srv -> {
			NecroFluidSettings.Liquid l = ConfigManager.liquids().get(sang);
			l.damage = true;
			l.damageAmount = 2.0;
			l.damageIntervalTicks = 10;
			NecroFluidContact.resetTimers();
			player(srv).setHealth(20.0f);
		});
		context.waitTicks(25);
		float health = server.computeOnServer(srv -> player(srv).getHealth());
		check.accept(health < 20.0f, "liquid sang: hurts once \"damage\" is switched on (health " + health + ")");
		server.runOnServer(srv -> {
			ConfigManager.liquids().get(sang).damage = false;
			player(srv).setHealth(20.0f);
		});
		// a burning player is put out
		NecroFluidKind ess = NecroFluidKind.ESSENCE_NECROTIQUE;
		tp(server, bx(ess) + 0.5, G + 3, Z + 6.5, 180, 30);
		context.waitTicks(5);
		server.runOnServer(srv -> player(srv).setOnFireFor(10.0f));
		tp(server, bx(ess) + 0.5, G - 2, Z + 0.5, 0, 0);
		context.waitTicks(10);
		boolean burning = server.computeOnServer(srv -> player(srv).isOnFire());
		check.accept(!burning, "liquid essence_necrotique: puts a burning player out");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");

		// ---- the physics: a slow sinking, swimming up with the jump key (on this client, which moves the player)
		tp(server, bx(corr) + 0.5, G - 0.2, Z + 1.5, 0, 0);
		for (int t = 0; t < 20; t++) {
			context.waitTick();
			String trace = context.computeOnClient((MinecraftClient c) -> String.format(Locale.ROOT,
					"y %.3f vy %.4f ground %b age %d time %d touches %d | %s", c.player.getY(), c.player.getVelocity().y, c.player.isOnGround(),
					c.player.age, c.world.getTime(), NecroFluidContact.clientTouches, NecroFluidContact.lastOwnMove));
			log.accept("liquid corruption_impie: tick " + t + ": " + trace);
		}
		double[] p = playerPos(context);
		log.accept(String.format(Locale.ROOT, "liquid corruption_impie: 20 ticks after entering at y %.2f the player is at y %.2f", G - 0.2, p[1]));
		check.accept(p[1] > G - 1.7, String.format(Locale.ROOT, "liquid corruption_impie: a player sinks slowly (%.2f blocks in 1 s; a fall: to the bottom)",
				G - 0.2 - p[1]));
		context.getInput().holdKeyFor(o -> o.jumpKey, 30);
		double[] q = playerPos(context);
		check.accept(q[1] > p[1] + 0.3, String.format(Locale.ROOT, "liquid corruption_impie: swims up with the jump key (%.2f -> %.2f)", p[1], q[1]));

		// ---- the camera under the surface, the screenshots
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		for (NecroFluidKind k : NecroFluidKind.values()) {
			int b = bx(k);
			tp(server, b + 0.5, G - 2, Z + 1.5, 180, 5);
			context.waitTicks(25);
			NecroFluidKind cam = context.computeOnClient((MinecraftClient c) -> NecroFluidsClient.cameraKind());
			check.accept(cam == k, "liquid " + k.id() + ": the client knows the camera is in it (fog and veil): " + cam);
			shot.accept("liquide_" + k.id() + "_immerge");
			double sh = share(rgb -> liquidColour(k, rgb, false));
			log.accept(String.format(Locale.ROOT, "liquid %s from inside: %.1f %% of the frame in its colour", k.id(), sh));
			check.accept(sh >= 30, String.format(Locale.ROOT, "liquid %s: the view from inside is tinted by it (%.1f %%)", k.id(), sh));
		}
		server.runCommand("gamemode spectator @a");
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);
		for (NecroFluidKind k : NecroFluidKind.values()) {
			int b = bx(k);
			look(server, b + 7.5, G + 6, Z + 8.5, b + 0.5, G, Z - 0.5);
			context.waitTicks(30);
			world.waitForChunksRender();
			shot.accept("liquide_" + k.id() + "_bassin");
			double sh = share(rgb -> liquidColour(k, rgb, true));
			log.accept(String.format(Locale.ROOT, "liquid %s basin by day: %.1f %% of the frame in its colour", k.id(), sh));
			check.accept(sh >= 3, String.format(Locale.ROOT, "liquid %s: its basin is drawn in its own colour (%.1f %%)", k.id(), sh));
			look(server, b + 3.5, G + 3.5, Z + 2.5, b + 0.5, G + 2.5, Z - 2.5);
			context.waitTicks(20);
			shot.accept("liquide_" + k.id() + "_cascade");
			look(server, b + 8.5, G + 5, Z + 27.5, b + 6.5, G + 2, Z + 22.5);
			context.waitTicks(15);
			shot.accept("liquide_" + k.id() + "_mecanique");
		}
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);

		// restore what the scenario changed
		server.runOnServer(srv -> {
			NecroFluidSettings now = ConfigManager.liquids();
			for (NecroFluidKind k : NecroFluidKind.values()) {
				NecroFluidSettings.Liquid from = saved.get(k), to = now.get(k);
				to.damage = from.damage;
				to.damageAmount = from.damageAmount;
				to.damageIntervalTicks = from.damageIntervalTicks;
				to.effects = from.effects;
				to.infiniteSources = from.infiniteSources;
			}
			NecroFluidContact.resetTimers();
		});
		server.runCommand("gamemode creative @a");
		server.runCommand("effect give @a minecraft:resistance infinite 4 true");
		server.runCommand("effect give @a minecraft:saturation infinite 4 true");
		server.runCommand("effect give @a minecraft:water_breathing infinite 0 true");
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 20, Z - 20, X + 110, Z + 50));
	}

	// ------------------------------------------------------------------ across a restart (solo)

	private static BlockPos restartSource(NecroFluidKind k) {
		return new BlockPos(RESTART_X, G + 1, Z + k.ordinal() * 16);
	}

	public static void beforeRestart(ClientGameTestContext context, TestServerContext server, BiConsumer<Boolean, String> check) {
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART_X - 12, Z - 12, RESTART_X + 12, Z + 44));
		context.waitTicks(10);
		fill(server, RESTART_X - 10, -63, Z - 10, RESTART_X + 10, G, Z + 42, "stone");
		fill(server, RESTART_X - 10, G + 1, Z - 10, RESTART_X + 10, G + 6, Z + 42, "air");
		for (NecroFluidKind k : NecroFluidKind.values()) {
			setblock(server, restartSource(k), id(k));
		}
		context.waitTicks(160);
		for (NecroFluidKind k : NecroFluidKind.values()) {
			BlockPos s = restartSource(k);
			int[] n = count(server, k, s.getX() - 8, s.getY(), s.getZ() - 7, s.getX() + 8, s.getY(), s.getZ() + 7);
			check.accept(n[0] == 1 && n[1] >= 40, "liquid " + k.id() + ": a source and its flow before the restart (" + n[0] + " / " + n[1] + ")");
		}
	}

	public static void afterRestart(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> shot) {
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", RESTART_X - 12, Z - 12, RESTART_X + 12, Z + 44));
		server.runCommand("gamemode spectator @a");
		look(server, RESTART_X + 9.5, G + 8, Z + 40.5, RESTART_X + 0.5, G + 1, Z + 16.5);
		context.waitTicks(40);
		world.waitForChunksRender();
		for (NecroFluidKind k : NecroFluidKind.values()) {
			BlockPos s = restartSource(k);
			int[] n = count(server, k, s.getX() - 8, s.getY(), s.getZ() - 7, s.getX() + 8, s.getY(), s.getZ() + 7);
			check.accept(serverState(server, s, k) == 1, "liquid " + k.id() + ": its source is still there after the restart");
			check.accept(n[1] >= 40, "liquid " + k.id() + ": its flow is still there after the restart (" + n[1] + " flowing cells)");
			boolean seen = context.computeOnClient((MinecraftClient c) -> c.world.getFluidState(s).getFluid() instanceof NecroFluid);
			check.accept(seen, "liquid " + k.id() + ": the client has it after the restart");
		}
		shot.accept("liquides_apres_redemarrage");
		BlockState air = Blocks.AIR.getDefaultState();
		server.runOnServer(srv -> {
			for (NecroFluidKind k : NecroFluidKind.values()) {
				srv.getOverworld().setBlockState(restartSource(k), air);
			}
		});
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", RESTART_X - 12, Z - 12, RESTART_X + 12, Z + 44));
	}
}
