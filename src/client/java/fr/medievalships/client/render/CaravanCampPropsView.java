package fr.medievalships.client.render;

import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

import org.jetbrains.annotations.Nullable;
import org.joml.Quaternionf;

import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.entity.CampfireBlockEntity;
import net.minecraft.block.enums.BlockFace;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.WorldRenderer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.item.ItemRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.item.Item;
import net.minecraft.item.ItemDisplayContext;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.state.property.Properties;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.MathHelper;
import net.minecraft.world.World;

import fr.medievalships.caravan.CaravanBivouac;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCamp;
import fr.medievalships.core.caravan.CaravanCampProps;
import fr.medievalships.core.caravan.CaravanCampProps.Kind;
import fr.medievalships.core.caravan.CaravanCampProps.Prop;
import fr.medievalships.core.caravan.CaravanLanterns;

/**
 * 1.49.2 (équipe B): the camp's furniture as the client draws it ({@link CaravanCampProps}: what stands where, the same on
 * the server for the clicks and the solid pieces), with the game's own blocks and items turned and scaled (nothing of
 * them in the world): the rug and the cot in the caravan's colours, the barrels, the table and its stools, the logs, the
 * pot on its tripod or the spit (turning while the fire cooks), the hay and the trough, the lantern (lit at night), the
 * washing line, each caravan's own pieces.
 *
 * <ul>
 * <li>made once per furniture (its pieces, their matrices' numbers, the items' states), kept per caravan; each frame only
 * how much each piece shows (they come out one by one at the pitching, go back at the folding) and the spit's turn;</li>
 * <li>the light of each piece sampled every ten ticks where it stands (not the body's: the fire's logs are six blocks
 * away);</li>
 * <li>beyond the caravans' details distance only the big pieces (one block each, no item); each piece culled by its box.</li>
 * </ul>
 */
public final class CaravanCampPropsView {
	/** The 16 dyes' colours (the game's order), to find the carpet and the wool of the caravan's colour. */
	private static final int[] DYES = {0xF9FFFE, 0xF9801D, 0xC74EBD, 0x3AB3DA, 0xFED83D, 0x80C71F, 0xF38BAA, 0x474F52, 0x9D9D97, 0x169C9C, 0x8932B8,
			0x3C44AA, 0x835432, 0x5E7C16, 0xB02E26, 0x1D1D21};
	private static final int WHITE = 0, YELLOW = 4, LIGHT_GRAY = 8, PURPLE = 10, BLUE = 11, BROWN = 12, GREEN = 13, RED = 14, BLACK = 15;
	/** The height of the spit's rod over the fire's ground. */
	private static final float SPIT_Y = 1.2f; // over the campfire's flames
	/** Pieces and parts drawn, frames, their nanoseconds (the gametest's measure of their cost). */
	public static int drawnPieces, drawnParts, frames, lastParts;
	/** Frames the spit turned (food on the fire), the gametest. */
	public static int cookingFrames;
	public static long nanos;

	private static final Map<CaravanEntity, Live> LIVE = new WeakHashMap<>();
	private static final BlockPos.Mutable AT = new BlockPos.Mutable();
	/** Long before any world time (the lights, the items made at the next frame). */
	private static final long NEVER = -1_000_000L;

	private CaravanCampPropsView() {
	}

	/**
	 * One part of a piece: a block (its base's centre at {@code t}, scaled from its corner) or an item (about its centre),
	 * turned by {@code q} (null: not), scaled {@code s}; {@code big}: drawn beyond the details distance too.
	 */
	private record Part(@Nullable BlockState block, @Nullable ItemStack stack, @Nullable ItemRenderState item, float tx, float ty, float tz,
			@Nullable Quaternionf q, float sx, float sy, float sz, boolean big, boolean lantern, boolean spin) {
	}

	/** A piece as drawn: where it stands in the body's frame, turned, its parts, its light, how much it shows this frame. */
	private static final class Piece {
		final Prop prop;
		final float x, y, z;
		final Quaternionf q;
		final Part[] parts;
		int light = LightmapTextureManager.MAX_LIGHT_COORDINATE;
		float shown;

		Piece(Prop prop, Part[] parts) {
			this.prop = prop;
			this.x = (float) prop.x();
			this.y = (float) prop.y();
			this.z = (float) prop.z();
			this.q = new Quaternionf().rotationY((float) Math.toRadians(-prop.yaw()));
			this.parts = parts;
		}
	}

	/** A caravan's furniture as drawn, kept while it camps (its pieces made again when its furniture changes). */
	static final class Live {
		List<Prop> props = List.of();
		Piece[] pieces = new Piece[0];
		int color = -1, fixedCount = 1, fireCount = 1;
		long fireSince = NEVER, lightsAt = NEVER, itemsAt = NEVER, sparkAt = NEVER;
		boolean cooking, lanternLit, details, any;
		final Quaternionf spin = new Quaternionf();
	}

	// ------------------------------------------------------------------ each frame

	/** The furniture of this frame (after the camp's state is known), null when it has none. */
	@Nullable
	static Live update(CaravanEntity entity, CaravanRenderer.State state, CaravanCamp.State s, float tickProgress) {
		if (!s.active() || !s.furnished() || state.spec == null) {
			if (!LIVE.isEmpty()) {
				LIVE.remove(entity);
			}
			return null;
		}
		CaravanBivouac b = entity.bivouac149();
		Live live = LIVE.computeIfAbsent(entity, e -> new Live());
		List<Prop> list = b.props(entity);
		if (s.phase() == CaravanCamp.FOLDING && hasFire(live.props) && !hasFire(list)) {
			list = live.props; // the fire's pieces go back with the rest, though the fire is out
		}
		World world = entity.getEntityWorld();
		long now = world.getTime();
		int color = textile(state.type == null ? "" : state.type.id(), state.dye147);
		if (list != live.props || color != live.color) {
			boolean fresh = live.props.isEmpty(), hadFire = hasFire(live.props);
			build(live, entity, list, color);
			if (hasFire(list) && !hadFire) {
				live.fireSince = fresh && s.phase() == CaravanCamp.UP ? now - 1000 : now;
			}
			live.lightsAt = NEVER;
		}
		live.details = state.details;
		double elapsed = s.elapsed(now) + tickProgress;
		boolean any = false;
		for (Piece pc : live.pieces) {
			Prop p = pc.prop;
			double k;
			if (!p.fire() || s.phase() == CaravanCamp.FOLDING) {
				k = CaravanCampProps.shown(p.order(), p.fire() ? live.fireCount : live.fixedCount, s.phase(), elapsed);
			} else {
				k = CaravanCamp.smooth((now - live.fireSince + tickProgress - 5.0 * p.order()) / CaravanCampProps.POP_TICKS);
			}
			pc.shown = (float) Math.max(0, Math.min(1, k));
			any |= pc.shown > 0.01f;
		}
		live.any = any;
		if (!any) {
			return live;
		}
		ShipPose pose = entity.pose(tickProgress);
		if (now - live.lightsAt >= 10 || now < live.lightsAt) {
			live.lightsAt = now;
			for (Piece pc : live.pieces) {
				double[] w = pose.toWorld(pc.x, pc.y + 0.5, pc.z);
				pc.light = WorldRenderer.getLightmapCoordinates(world, AT.set(w[0], w[1], w[2]));
			}
			live.cooking = cooking(world, entity, s);
		}
		if (now - live.itemsAt >= 200 || now < live.itemsAt) {
			live.itemsAt = now;
			refreshItems(live, entity); // the items' models again now and then (a resource pack changed)
		}
		live.lanternLit = CaravanLanterns.outsideLit(entity.lightsPacked());
		float turn = live.cooking ? (float) Math.toRadians(((now % 90) + tickProgress) * 4.0) : 0f;
		if (live.cooking) {
			cookingFrames++;
		}
		live.spin.rotationX(turn);
		if (live.details && now != live.sparkAt && now % 5 == 0) {
			live.sparkAt = now;
			sparks(world, live, pose);
		}
		return live;
	}

	/** Draws the furniture (the body's frame). */
	static void draw(@Nullable Live live, MatrixStack matrices, OrderedRenderCommandQueue queue) {
		if (live == null || !live.any) {
			return;
		}
		long t0 = System.nanoTime();
		boolean cull = !CaravanPerf.legacy && RenderCulling.active();
		boolean details = live.details;
		int parts = 0;
		for (Piece pc : live.pieces) {
			float k = pc.shown;
			if (k <= 0.01f) {
				continue;
			}
			Prop p = pc.prop;
			matrices.push();
			matrices.translate(pc.x, pc.y, pc.z);
			matrices.multiply(pc.q);
			float hx = (float) p.halfX() + 0.3f, hz = (float) p.halfZ() + 0.3f, top = (float) Math.max(p.height(), 0.5) + (p.fire() ? 0.4f : 0.3f);
			if (cull && !RenderCulling.visible(matrices.peek().getPositionMatrix(), -hx, -0.1f, -hz, hx, top, hz)) {
				matrices.pop();
				continue;
			}
			if (k < 0.999f) {
				float pop = k < 0.7f ? k / 0.7f * 1.08f : 1.08f - (k - 0.7f) / 0.3f * 0.08f; // a little bounce
				matrices.scale(pop, pop, pop);
			}
			for (Part part : pc.parts) {
				if (!details && !part.big()) {
					continue;
				}
				if (part.block() == null && (part.item() == null || part.item().isEmpty())) {
					continue;
				}
				matrices.push();
				if (part.spin()) {
					matrices.translate(0, SPIT_Y, 0);
					matrices.multiply(live.spin);
					matrices.translate(0, -SPIT_Y, 0);
				}
				matrices.translate(part.tx(), part.ty(), part.tz());
				if (part.q() != null) {
					matrices.multiply(part.q());
				}
				matrices.scale(part.sx(), part.sy(), part.sz());
				int light = !part.lantern() ? pc.light : live.lanternLit ? LightmapTextureManager.MAX_LIGHT_COORDINATE : CaravanLifeView.dim(pc.light, 1f);
				if (part.block() != null) {
					matrices.translate(-0.5f, 0, -0.5f);
					queue.submitBlock(matrices, part.block(), light, OverlayTexture.DEFAULT_UV, 0);
				} else {
					part.item().render(matrices, queue, light, OverlayTexture.DEFAULT_UV, 0);
				}
				matrices.pop();
				parts++;
			}
			matrices.pop();
			drawnPieces++;
		}
		drawnParts += parts;
		lastParts = parts;
		frames++;
		long dt = System.nanoTime() - t0;
		nanos += dt;
		CaravanRenderStats.nanos += dt;
	}

	private static boolean hasFire(List<Prop> props) {
		for (Prop p : props) {
			if (p.fire()) {
				return true;
			}
		}
		return false;
	}

	/** Is food on the camp's fire (the spit turns)? Read from the campfire's block entity, as the game draws its food. */
	private static boolean cooking(World world, CaravanEntity c, CaravanCamp.State s) {
		if (!s.fire()) {
			return false;
		}
		AT.set(MathHelper.floor(c.getX()) + s.fireDx(), MathHelper.floor(c.getY()) + s.fireDy(), MathHelper.floor(c.getZ()) + s.fireDz());
		if (world.getBlockEntity(AT) instanceof CampfireBlockEntity be) {
			for (ItemStack st : be.getItemsBeingCooked()) {
				if (!st.isEmpty()) {
					return true;
				}
			}
		}
		return false;
	}

	/** The mages' cauldron sparkles and bubbles. */
	private static void sparks(World world, Live live, ShipPose pose) {
		for (Piece pc : live.pieces) {
			if (pc.prop.kind() != Kind.CAULDRON || pc.shown < 0.99f) {
				continue;
			}
			double r = world.random.nextDouble() * 0.18, a = world.random.nextDouble() * Math.PI * 2;
			double[] w = pose.toWorld(pc.x + Math.cos(a) * r, pc.y + 1.12, pc.z + Math.sin(a) * r);
			world.addParticleClient(world.random.nextInt(3) == 0 ? ParticleTypes.BUBBLE_POP : ParticleTypes.WITCH, w[0], w[1], w[2], 0, 0.03, 0);
		}
	}

	/**
	 * The dye of the camp's cloth (the cot, the rug, the cushions): the caravan's dye when it has one, else its own colours
	 * where its canvas is pale (the royal blue, the warrior's red, the druid's green, the archmage's purple), else its canvas's.
	 */
	private static int textile(String typeId, int dye147) {
		if (fr.medievalships.core.caravan.CaravanDyes.valid(dye147)) {
			return nearestDye(fr.medievalships.core.caravan.CaravanDyes.rgb(dye147));
		}
		return switch (typeId) {
			case "royale" -> BLUE;
			case "guerrier" -> RED;
			case "druide" -> GREEN;
			case "archimage" -> PURPLE;
			default -> nearestDye(CaravanCamp.cloth(typeId));
		};
	}

	private static int nearestDye(int rgb) {
		int r = (rgb >> 16) & 255, g = (rgb >> 8) & 255, bl = rgb & 255;
		int best = 0;
		long bestD = Long.MAX_VALUE;
		for (int i = 0; i < DYES.length; i++) {
			int dr = r - ((DYES[i] >> 16) & 255), dg = g - ((DYES[i] >> 8) & 255), db = bl - (DYES[i] & 255);
			long d = 3L * dr * dr + 4L * dg * dg + 2L * db * db;
			if (d < bestD) {
				bestD = d;
				best = i;
			}
		}
		return best;
	}

	private static void refreshItems(Live live, CaravanEntity entity) {
		MinecraftClient mc = MinecraftClient.getInstance();
		for (Piece pc : live.pieces) {
			for (Part part : pc.parts) {
				if (part.item() != null && part.stack() != null) {
					mc.getItemModelManager().updateForNonLivingEntity(part.item(), part.stack(), ItemDisplayContext.NONE, entity);
				}
			}
		}
	}

	// ------------------------------------------------------------------ the pieces, made once per furniture

	private static void build(Live live, CaravanEntity entity, List<Prop> list, int color) {
		live.props = list;
		live.color = color;
		live.fixedCount = CaravanCampProps.fixedCount(list);
		int fire = 0;
		for (Prop p : list) {
			if (p.fire()) {
				fire = Math.max(fire, p.order() + 1);
			}
		}
		live.fireCount = Math.max(1, fire);
		String type = entity.caravanType().id();
		Piece[] out = new Piece[list.size()];
		for (int i = 0; i < list.size(); i++) {
			Builder b = new Builder();
			parts(b, list.get(i), color, type);
			out[i] = new Piece(list.get(i), b.parts.toArray(new Part[0]));
		}
		live.pieces = out;
		live.itemsAt = NEVER; // the items' states made at the next frame
	}

	/** The parts of a piece in its own frame (+z its way, +x across, y up from its ground). */
	private static void parts(Builder b, Prop p, int color, String type) {
		int v = p.variant();
		float hx = (float) p.halfX(), hz = (float) p.halfZ(), h = (float) p.height();
		switch (p.kind()) {
			case RUG -> {
				int c = v == CaravanCampProps.MOSS ? -1 : v == CaravanCampProps.WORN ? BROWN : color;
				BlockState rug = c < 0 ? Blocks.MOSS_CARPET.getDefaultState() : carpet(c);
				if (v == CaravanCampProps.WORN) {
					b.big().block(rug, 0, 0, 0, 2 * hx - 0.2f, 0.32f, 2 * hz - 0.4f, yaw(4));
					b.block(carpet(LIGHT_GRAY), hx * 0.3f, 0.004f, -hz * 0.25f, 0.55f, 0.32f, 0.45f, yaw(-9));
				} else {
					b.big().block(rug, 0, 0, 0, 2 * hx, 0.32f, 2 * hz, null);
				}
				if (v == CaravanCampProps.ROYAL) {
					// embroidered: a golden band within the border, the colour again within it
					b.block(carpet(color == YELLOW ? RED : YELLOW), 0, 0.004f, 0, 2 * hx - 0.3f, 0.32f, 2 * hz - 0.3f, null);
					b.block(carpet(color), 0, 0.008f, 0, 2 * hx - 0.5f, 0.32f, 2 * hz - 0.5f, null);
				} else if (v == CaravanCampProps.ARCANE || v == CaravanCampProps.ARCHMAGE) {
					int inner = v == CaravanCampProps.ARCANE ? PURPLE : BLUE;
					b.block(carpet(inner == color ? BLACK : inner), 0, 0.004f, 0, 2 * hx - 0.6f, 0.32f, 2 * hz - 0.8f, null);
				}
			}
			case COT -> cot(b, v, color, hx, hz, h - 0.12f);
			case TABLE -> {
				b.big().block(Blocks.SPRUCE_PLANKS.getDefaultState(), 0, h - 0.06f, 0, 2 * hx, 0.06f, 2 * hz, null);
				b.block(log(Blocks.SPRUCE_LOG, Direction.Axis.Y), 0, 0, 0, 0.14f, h - 0.06f, 0.14f, null);
				b.block(Blocks.SPRUCE_PLANKS.getDefaultState(), 0, 0, 0, 0.42f, 0.05f, 0.42f, null);
				float y = h + 0.012f;
				if (v == CaravanCampProps.ROYAL) {
					b.block(Blocks.CAKE.getDefaultState(), -0.1f, h, 0.06f, 0.4f, 0.4f, 0.4f, null);
				} else if (v == CaravanCampProps.ARCANE || v == CaravanCampProps.ARCHMAGE) {
					b.item(Items.BOOK, -0.1f, y, 0.06f, flat(25), 0.34f);
				} else {
					b.item(Items.BREAD, -0.12f, y, 0.08f, flat(30), 0.34f);
				}
				b.block(Blocks.FLOWER_POT.getDefaultState(), 0.16f, h, -0.12f, 0.46f, 0.46f, 0.46f, null); // a mug
				if (v != CaravanCampProps.WORN) {
					b.block(Blocks.FLOWER_POT.getDefaultState(), 0.18f, h, 0.15f, 0.42f, 0.4f, 0.42f, null);
					b.item(Items.APPLE, 0.0f, y, -0.2f, flat(-20), 0.2f);
				}
			}
			case STOOL -> {
				Direction.Axis y = Direction.Axis.Y;
				BlockState stump = v == CaravanCampProps.MOSS ? log(Blocks.OAK_LOG, y) : v == CaravanCampProps.WORN ? log(Blocks.STRIPPED_SPRUCE_LOG, y)
						: log(Blocks.SPRUCE_LOG, y);
				b.big().block(stump, 0, 0, 0, 2 * hx - 0.04f, h, 2 * hz - 0.04f, null);
				int cushion = switch (v) {
					case CaravanCampProps.ROYAL -> RED;
					case CaravanCampProps.ARCANE -> PURPLE;
					case CaravanCampProps.ARCHMAGE -> BLUE;
					default -> -1;
				};
				if (v == CaravanCampProps.MOSS) {
					b.block(Blocks.MOSS_CARPET.getDefaultState(), 0, h, 0, 2 * hx - 0.06f, 0.4f, 2 * hz - 0.06f, null);
				} else if (cushion >= 0) {
					b.block(carpet(cushion), 0, h, 0, 2 * hx - 0.08f, 0.5f, 2 * hz - 0.08f, null);
				}
			}
			case LOG_SEAT -> {
				b.big().block(log(Blocks.OAK_LOG, Direction.Axis.X), 0, 0, 0, 2 * hx, h, 2 * hz - 0.02f, null);
				if (v == CaravanCampProps.MOSS) {
					b.block(Blocks.MOSS_CARPET.getDefaultState(), 0.1f, h, 0, 0.6f, 0.4f, 2 * hz - 0.1f, null);
				}
			}
			case BARREL_STORE -> b.big().block(barrel(Direction.UP, false), 0, 0, 0, 2 * hx, h, 2 * hz, null);
			case BARREL_WATER -> {
				b.big().block(barrel(Direction.UP, true), 0, 0, 0, 2 * hx, h, 2 * hz, null);
				b.block(Blocks.LIGHT_BLUE_STAINED_GLASS.getDefaultState(), 0, h + 0.002f, 0, 2 * hx - 0.22f, 0.012f, 2 * hz - 0.22f, null); // the water
				b.item(Items.BUCKET, 2 * hx * 0.32f, h + 0.13f, 0, new Quaternionf().rotationY((float) Math.PI / 2).rotateZ(0.2f), 0.3f);
			}
			case BARREL_ALE -> {
				for (float z : new float[] {-0.28f, 0.28f}) {
					b.block(log(Blocks.SPRUCE_LOG, Direction.Axis.X), 0, 0, z, 2 * hx, 0.15f, 0.15f, null); // its cradle
				}
				b.big().block(barrel(Direction.SOUTH, false), 0, 0.12f, 0, 0.72f, 0.72f, 0.88f, null);
				b.block(Blocks.DARK_OAK_PLANKS.getDefaultState(), 0, 0.28f, 0.48f, 0.07f, 0.07f, 0.1f, null); // the tap
				b.block(Blocks.DARK_OAK_PLANKS.getDefaultState(), 0, 0.2f, 0.52f, 0.05f, 0.09f, 0.05f, null);
			}
			case RUM_BARRELS -> {
				b.big().block(barrel(Direction.SOUTH, false), -0.37f, 0, 0, 0.72f, 0.72f, 0.88f, null);
				b.block(barrel(Direction.SOUTH, false), 0.37f, 0, 0, 0.72f, 0.72f, 0.88f, null);
				b.block(barrel(Direction.NORTH, false), 0, 0.58f, 0, 0.72f, 0.72f, 0.88f, null);
			}
			case OIL_BARREL -> {
				b.big().block(barrel(Direction.UP, false), 0, 0, 0, 2 * hx, h, 2 * hz, null);
				b.block(carpet(BLACK), 0, h, 0, 2 * hx - 0.2f, 0.4f, 2 * hz - 0.2f, null); // the oil's lid, stained
				b.block(Blocks.BLACK_CONCRETE.getDefaultState(), 0, 0.3f, 0, 2 * hx + 0.02f, 0.06f, 2 * hz + 0.02f, null);
			}
			case SACKS -> {
				b.big().block(wool(WHITE), -0.04f, 0, -0.07f, 0.42f, 0.5f, 0.42f, yaw(8));
				b.block(wool(BROWN), -0.04f, 0.5f, -0.07f, 0.18f, 0.06f, 0.18f, yaw(8)); // its tie
				b.block(wool(BROWN), 0.06f, 0, 0.13f, 0.36f, 0.36f, 0.34f, yaw(-14));
			}
			case LANTERN -> {
				// hanging from its arm on the front pole (+z, 0.3 away)
				b.block(Blocks.DARK_OAK_PLANKS.getDefaultState(), 0, 1.8f, 0.16f, 0.06f, 0.06f, 0.34f, null);
				b.big().lantern().block(Blocks.LANTERN.getDefaultState().with(Properties.HANGING, true), 0, 1.8f - 0.62f, 0, 0.62f, 0.62f, 0.62f, null);
			}
			case LINE -> line(b, v, color, hx);
			case POT, CAULDRON -> {
				boolean big = p.kind() == Kind.CAULDRON;
				float apex = big ? 1.55f : 1.45f, pot = big ? 0.56f : 0.42f, y0 = big ? 0.55f : 0.62f;
				tripod(b, apex);
				b.big().block(Blocks.CAULDRON.getDefaultState(), 0, y0, 0, pot, pot, pot, null);
				b.block(Blocks.IRON_BARS.getDefaultState(), 0, y0 + pot, 0, 0.9f, apex - y0 - pot, 0.9f, null); // its hook
				if (big) {
					BlockState brew = (v == CaravanCampProps.ARCHMAGE ? Blocks.PURPLE_STAINED_GLASS : Blocks.LIME_STAINED_GLASS).getDefaultState();
					b.block(brew, 0, y0 + pot * 0.92f, 0, pot * 0.74f, 0.012f, pot * 0.74f, null);
				}
			}
			case SPIT -> {
				for (float x : new float[] {-0.68f, 0.68f}) {
					b.big().block(Blocks.SPRUCE_FENCE.getDefaultState(), x, 0, 0, 0.5f, SPIT_Y + 0.06f, 0.5f, null);
				}
				b.spin().block(log(Blocks.STRIPPED_OAK_LOG, Direction.Axis.X), 0, SPIT_Y - 0.025f, 0, 1.56f, 0.05f, 0.05f, null);
				b.spin().block(Blocks.DARK_OAK_PLANKS.getDefaultState(), 0.8f, SPIT_Y - 0.16f, 0, 0.05f, 0.18f, 0.05f, null); // the crank
				Item meat = switch (type) {
					case "guerrier" -> Items.COOKED_BEEF;
					case "corsaire" -> Items.COOKED_CHICKEN;
					default -> Items.COOKED_MUTTON;
				};
				b.spin().item(meat, -0.14f, SPIT_Y, 0, null, 0.6f);
				b.spin().item(Items.COOKED_PORKCHOP, 0.18f, SPIT_Y, 0, new Quaternionf().rotationZ(0.5f), 0.55f);
			}
			case WOODPILE -> {
				BlockState wood = log(Blocks.OAK_LOG, Direction.Axis.Z);
				float d = 0.24f, len = 2 * hz - 0.05f;
				b.big().block(wood, -d, 0, 0, d, d, len, null);
				b.block(wood, 0, 0, 0.02f, d, d, len, null);
				b.block(wood, d, 0, -0.02f, d, d, len, null);
				b.block(wood, -d / 2, d - 0.02f, 0.03f, d, d, len, null);
				b.block(wood, d / 2, d - 0.02f, -0.02f, d, d, len, null);
				b.block(wood, 0, 2 * d - 0.04f, 0, d, d, len, null);
			}
			case CHOPPING -> {
				b.big().block(log(Blocks.OAK_LOG, Direction.Axis.Y), 0, 0, 0, 2 * hx, 0.45f, 2 * hz, null);
				b.item(Items.IRON_AXE, -0.1f, 0.45f + 0.22f, 0, new Quaternionf().rotationZ((float) Math.PI + 0.15f), 0.5f); // stuck in it
			}
			case HAY -> {
				b.big().block(Blocks.HAY_BLOCK.getDefaultState().with(Properties.AXIS, Direction.Axis.X), 0, 0, 0, 2 * hx, h, 2 * hz, null);
				b.block(Blocks.HAY_BLOCK.getDefaultState(), 0.05f, h, -0.05f, 0.5f, 0.1f, 0.5f, yaw(25));
			}
			case TROUGH -> {
				BlockState plank = Blocks.SPRUCE_PLANKS.getDefaultState();
				float wall = 0.06f, hi = h - wall;
				b.big().block(plank, -hx + wall / 2, wall, 0, wall, hi, 2 * hz, null);
				b.block(plank, hx - wall / 2, wall, 0, wall, hi, 2 * hz, null);
				b.block(plank, 0, 0, 0, 2 * hx, wall, 2 * hz, null);
				b.block(plank, 0, wall, -hz + wall / 2, 2 * hx - 2 * wall, hi, wall, null);
				b.block(plank, 0, wall, hz - wall / 2, 2 * hx - 2 * wall, hi, wall, null);
				b.block(Blocks.LIGHT_BLUE_STAINED_GLASS.getDefaultState(), 0, h - 0.1f, 0, 2 * hx - 2 * wall, 0.012f, 2 * hz - 2 * wall, null);
			}
			case GRINDSTONE -> b.big().block(Blocks.GRINDSTONE.getDefaultState().with(Properties.BLOCK_FACE, BlockFace.FLOOR)
					.with(Properties.HORIZONTAL_FACING, Direction.EAST), 0, 0, 0, 0.8f, 0.8f, 0.8f, null);
			case RACK -> {
				for (float x : new float[] {-hx + 0.07f, hx - 0.07f}) {
					b.big().block(Blocks.SPRUCE_FENCE.getDefaultState(), x, 0, 0, 0.5f, h, 0.5f, null);
				}
				b.block(Blocks.SPRUCE_PLANKS.getDefaultState(), 0, h - 0.15f, 0, 2 * hx, 0.06f, 0.06f, null);
				b.block(Blocks.SPRUCE_PLANKS.getDefaultState(), 0, 0.2f, 0, 2 * hx, 0.06f, 0.06f, null);
				boolean hunter = "chasseur_dragons".equals(type);
				float wy = Math.min(0.55f, h * 0.48f);
				b.item(Items.IRON_SWORD, -0.25f, wy, 0.07f, new Quaternionf().rotationZ((float) Math.PI / 4), 0.8f);
				b.item(Items.IRON_AXE, 0.0f, wy, 0.07f, new Quaternionf().rotationZ((float) -Math.PI / 4), 0.75f);
				b.item(hunter ? Items.CROSSBOW : Items.BOW, 0.25f, wy, 0.07f, new Quaternionf().rotationZ((float) Math.PI / 4), 0.75f);
			}
			case TROPHY -> {
				b.big().block(Blocks.SPRUCE_FENCE.getDefaultState(), 0, 0, 0, 0.6f, 1.15f, 0.6f, null);
				b.item(Items.DRAGON_HEAD, 0, 1.15f + 0.25f, 0, null, 0.55f);
			}
			case BREWING -> b.big().block(Blocks.BREWING_STAND.getDefaultState().with(Properties.HAS_BOTTLE_0, true).with(Properties.HAS_BOTTLE_1, true)
					.with(Properties.HAS_BOTTLE_2, true), 0, 0, 0, 0.9f, 0.9f, 0.9f, null);
			case LECTERN -> {
				b.big().block(Blocks.LECTERN.getDefaultState().with(Properties.HORIZONTAL_FACING, Direction.NORTH), 0, 0, 0, 0.85f, 0.85f, 0.85f, null);
				b.item(Items.BOOK, 0, 0.82f, 0, new Quaternionf().rotationX((float) (-Math.PI / 2 + 0.39)), 0.36f);
			}
			case WORKBENCH -> {
				b.big().block(Blocks.CRAFTING_TABLE.getDefaultState(), 0, 0, 0, 0.8f, 0.8f, 0.8f, null);
				b.item(Items.IRON_PICKAXE, 0.05f, 0.812f, 0, flat(40), 0.4f);
			}
			case ANVIL -> {
				b.big().block(Blocks.ANVIL.getDefaultState().with(Properties.HORIZONTAL_FACING, Direction.EAST), 0, 0, 0, 0.8f, 0.8f, 0.8f, null);
				b.item(Items.IRON_INGOT, 0.05f, 0.812f, 0, flat(15), 0.28f);
			}
			case COBWEB -> b.big().block(Blocks.COBWEB.getDefaultState(), 0, 0, 0, 0.9f, 0.9f, 0.9f, null);
			default -> {
			}
		}
	}

	/** The cot: its frame on four legs (the druid's of moss on the ground), its mattress in the caravan's colour, pillow, blanket. */
	private static void cot(Builder b, int v, int color, float hx, float hz, float top) {
		float w = 2 * hx, l = 2 * hz;
		if (v == CaravanCampProps.MOSS) {
			float mt = Math.max(0.08f, top - 0.05f);
			b.big().block(Blocks.MOSS_BLOCK.getDefaultState(), 0, 0, 0, w, mt, l - 0.02f, null);
			b.block(Blocks.FLOWERING_AZALEA_LEAVES.getDefaultState(), 0, mt - 0.01f, hz - 0.26f, w - 0.3f, 0.14f, 0.32f, null);
			b.block(wool(GREEN), 0, mt, -hz + 0.42f, w - 0.04f, 0.05f, 0.7f, null);
			return;
		}
		boolean royal = v == CaravanCampProps.ROYAL, worn = v == CaravanCampProps.WORN;
		BlockState wood = (royal ? Blocks.DARK_OAK_PLANKS : Blocks.SPRUCE_PLANKS).getDefaultState();
		BlockState leg = (royal ? Blocks.DARK_OAK_FENCE : Blocks.SPRUCE_FENCE).getDefaultState();
		float frame = top - 0.18f;
		if (frame >= 0.12f) {
			b.block(wood, 0, frame, 0, w, 0.06f, l, null);
			for (int i = 0; i < 4; i++) {
				float x = (i & 1) == 0 ? -hx + 0.06f : hx - 0.06f, z = (i & 2) == 0 ? -hz + 0.08f : hz - 0.08f;
				b.block(leg, x, 0, z, 0.35f, frame, 0.35f, null);
			}
			b.big().block(wool(worn ? BROWN : color), 0, top - 0.12f, 0, w - 0.06f, 0.12f, l - 0.06f, null);
		} else {
			// the ground too high under it for a frame (a slab's height): the mattress laid on it
			frame = 0;
			top = Math.max(top, 0.08f);
			b.big().block(wool(worn ? BROWN : color), 0, 0, 0, w - 0.06f, top, l - 0.06f, null);
		}
		if (!worn) {
			b.block(wool(WHITE), 0, top, hz - 0.26f, w - 0.28f, 0.1f, 0.32f, null); // the pillow at its head (+z)
		}
		int blanket = royal ? (color == YELLOW ? RED : YELLOW) : worn ? LIGHT_GRAY : color == WHITE ? LIGHT_GRAY : WHITE;
		b.block(wool(blanket), 0, top, -hz + (royal ? 0.48f : 0.34f), w - 0.02f, 0.05f, royal ? 0.92f : 0.6f, null);
		if (royal) {
			b.block(wood, 0, frame, hz - 0.035f, w, 0.58f, 0.07f, null); // the headboard
			b.block(wood, 0, frame, -hz + 0.035f, w, 0.26f, 0.07f, null);
		}
	}

	/** The washing line under the awning's rear edge (the druid's drying herbs). */
	private static void line(Builder b, int v, int color, float hx) {
		float y = 1.72f;
		b.block(wool(BROWN), 0, y - 0.015f, 0, 2 * hx, 0.03f, 0.03f, null);
		if (v == CaravanCampProps.MOSS) {
			for (int i = 0; i < 5; i++) {
				float x = -hx * 0.8f + i * hx * 0.4f;
				b.block(Blocks.FERN.getDefaultState(), x, y - 0.01f, 0, 0.34f, 0.34f + (i % 2) * 0.06f, 0.34f, new Quaternionf().rotationZ((float) Math.PI));
			}
			return;
		}
		int[] cloths = v == CaravanCampProps.WORN ? new int[] {LIGHT_GRAY, BROWN} : v == CaravanCampProps.ROYAL ? new int[] {YELLOW, color, WHITE}
				: new int[] {WHITE, color, WHITE};
		Quaternionf hang = new Quaternionf().rotationX((float) -Math.PI / 2);
		for (int i = 0; i < cloths.length; i++) {
			float x = (i - (cloths.length - 1) / 2f) * Math.min(0.62f, 2 * hx / cloths.length);
			float tall = 0.42f + (i % 2) * 0.12f;
			b.block(carpet(cloths[i]), x, y - 0.02f - tall / 2, 0.02f, 0.42f, 0.5f, tall, hang);
		}
	}

	/** Three legs from about the fire to its apex. */
	private static void tripod(Builder b, float apex) {
		float r = 0.62f;
		for (int i = 0; i < 3; i++) {
			double a = Math.toRadians(90 + 120 * i);
			float fx = (float) (Math.cos(a) * r), fz = (float) (Math.sin(a) * r);
			float len = (float) Math.sqrt(r * r + apex * apex);
			Quaternionf q = new Quaternionf().rotationTo(0, 1, 0, -fx / len, apex / len, -fz / len);
			b.block(log(Blocks.SPRUCE_LOG, Direction.Axis.Y), fx, 0, fz, 0.07f, len, 0.07f, q);
		}
	}

	private static BlockState carpet(int dye) {
		return (switch (dye) {
			case 1 -> Blocks.ORANGE_CARPET;
			case 2 -> Blocks.MAGENTA_CARPET;
			case 3 -> Blocks.LIGHT_BLUE_CARPET;
			case 4 -> Blocks.YELLOW_CARPET;
			case 5 -> Blocks.LIME_CARPET;
			case 6 -> Blocks.PINK_CARPET;
			case 7 -> Blocks.GRAY_CARPET;
			case 8 -> Blocks.LIGHT_GRAY_CARPET;
			case 9 -> Blocks.CYAN_CARPET;
			case 10 -> Blocks.PURPLE_CARPET;
			case 11 -> Blocks.BLUE_CARPET;
			case 12 -> Blocks.BROWN_CARPET;
			case 13 -> Blocks.GREEN_CARPET;
			case 14 -> Blocks.RED_CARPET;
			case 15 -> Blocks.BLACK_CARPET;
			default -> Blocks.WHITE_CARPET;
		}).getDefaultState();
	}

	private static BlockState wool(int dye) {
		return (switch (dye) {
			case 1 -> Blocks.ORANGE_WOOL;
			case 2 -> Blocks.MAGENTA_WOOL;
			case 3 -> Blocks.LIGHT_BLUE_WOOL;
			case 4 -> Blocks.YELLOW_WOOL;
			case 5 -> Blocks.LIME_WOOL;
			case 6 -> Blocks.PINK_WOOL;
			case 7 -> Blocks.GRAY_WOOL;
			case 8 -> Blocks.LIGHT_GRAY_WOOL;
			case 9 -> Blocks.CYAN_WOOL;
			case 10 -> Blocks.PURPLE_WOOL;
			case 11 -> Blocks.BLUE_WOOL;
			case 12 -> Blocks.BROWN_WOOL;
			case 13 -> Blocks.GREEN_WOOL;
			case 14 -> Blocks.RED_WOOL;
			case 15 -> Blocks.BLACK_WOOL;
			default -> Blocks.WHITE_WOOL;
		}).getDefaultState();
	}

	private static BlockState log(net.minecraft.block.Block block, Direction.Axis axis) {
		return block.getDefaultState().with(Properties.AXIS, axis);
	}

	private static BlockState barrel(Direction facing, boolean open) {
		return Blocks.BARREL.getDefaultState().with(Properties.FACING, facing).with(Properties.OPEN, open);
	}

	/** A turn about the vertical (degrees). */
	private static Quaternionf yaw(double degrees) {
		return new Quaternionf().rotationY((float) Math.toRadians(degrees));
	}

	/** An item lying flat, turned {@code degrees} about the vertical. */
	private static Quaternionf flat(double degrees) {
		return new Quaternionf().rotationY((float) Math.toRadians(degrees)).rotateX((float) (-Math.PI / 2));
	}

	/** Collects a piece's parts; {@link #big}, {@link #lantern}, {@link #spin} mark the next one. */
	private static final class Builder {
		final List<Part> parts = new ArrayList<>(8);
		private boolean big, lantern, spin;

		Builder big() {
			big = true;
			return this;
		}

		Builder lantern() {
			lantern = true;
			return this;
		}

		Builder spin() {
			spin = true;
			return this;
		}

		void block(BlockState state, float x, float y, float z, float sx, float sy, float sz, @Nullable Quaternionf q) {
			parts.add(new Part(state, null, null, x, y, z, q, sx, sy, sz, big, lantern, spin));
			big = lantern = spin = false;
		}

		void item(Item item, float x, float y, float z, @Nullable Quaternionf q, float scale) {
			parts.add(new Part(null, new ItemStack(item), new ItemRenderState(), x, y, z, q, scale, scale, scale, big, lantern, spin));
			big = lantern = spin = false;
		}
	}
}
