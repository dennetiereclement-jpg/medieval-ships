package fr.medievalships.caravan;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.SnowBlock;
import net.minecraft.entity.Entity;
import net.minecraft.fluid.FluidState;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.registry.tag.FluidTags;
import net.minecraft.registry.tag.TagKey;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.world.World;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.caravan.CaravanFord;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanRoadFollow;
import fr.medievalships.core.caravan.CaravanRoads;
import fr.medievalships.tent.TentCollisions;

/**
 * The world as the caravans' movement sees it (1.42.0, {@link CaravanMotion.Terrain}): the blocks' real collision shapes
 * (slabs, stairs, paths, the drawbridges' blocks, the doors' blocks), the props' collision boxes (tents, decorations), the
 * collidable entities (boats...), water two blocks deep and lava. An unloaded chunk counts as a wall: a caravan never drives
 * into the unknown.
 *
 * <p>1.43.0: what each wheel and hoof rolls on ({@link #surface}), for the roads' and rough ground's speeds
 * ({@link CaravanRoads}), by the block tags {@link #ROADS} and {@link #SLOW} (a datapack may change them).
 */
public final class CaravanTerrain implements CaravanMotion.Terrain {
	/** {@code medievalships:caravan_routes}: paths, cobbles, bricks, planks (bridges)...: faster. */
	public static final TagKey<Block> ROADS = TagKey.of(RegistryKeys.BLOCK, MedievalShips.id(CaravanRoads.ROUTES_TAG));
	/** {@code medievalships:caravan_lent}: sand, deep snow, mud, soul sand, clay...: slower. */
	public static final TagKey<Block> SLOW = TagKey.of(RegistryKeys.BLOCK, MedievalShips.id(CaravanRoads.SLOW_TAG));

	private final World world;
	@Nullable
	private final Entity self;
	private final BlockPos.Mutable mutable = new BlockPos.Mutable();

	public CaravanTerrain(World world, @Nullable Entity self) {
		this.world = world;
		this.self = self;
	}

	@Override
	public double ground(double x, double z, double yLow, double yHigh) {
		// 1.49.0 (équipe O3): within one caravan's tick the same column is asked again (the pose kept is the one tried):
		// the answer given then (the world does not change meanwhile)
		boolean memo = memo149 && !fr.medievalships.core.ServerPerf.legacy;
		if (memo) {
			for (int i = 0; i < memoCount149; i++) {
				int k = 5 * i;
				if (memoKeys149[k] == x && memoKeys149[k + 1] == z && memoKeys149[k + 2] == yLow && memoKeys149[k + 3] == yHigh) {
					fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.GROUND_MEMO);
					return memoKeys149[k + 4];
				}
			}
		}
		double g = ground0(x, z, yLow, yHigh);
		if (memo) {
			if (5 * memoCount149 + 5 > memoKeys149.length) {
				memoKeys149 = java.util.Arrays.copyOf(memoKeys149, memoKeys149.length * 2);
			}
			int k = 5 * memoCount149++;
			memoKeys149[k] = x;
			memoKeys149[k + 1] = z;
			memoKeys149[k + 2] = yLow;
			memoKeys149[k + 3] = yHigh;
			memoKeys149[k + 4] = g;
		}
		return g;
	}

	/** 1.49.0 (équipe O3): the grounds asked this tick, {x, z, yLow, yHigh, answer} each, when {@link #tickMemo149} is on. */
	private double[] memoKeys149 = new double[5 * 24];
	private int memoCount149;
	private boolean memo149;
	/** 1.49.0 (équipe O3): the lists of {@link #ground}, kept from one call to the next (emptied first). */
	private final List<Box> boxes149 = new ArrayList<>();
	private final List<VoxelShape> props149 = new ArrayList<>();

	/**
	 * 1.49.0 (équipe O3): this terrain lives for one caravan's tick only (made at its start, nothing changes the blocks or
	 * the props it reads before the end): the grounds already asked are answered again without reading the world. Never
	 * for a terrain kept from one tick to the next.
	 */
	public CaravanTerrain tickMemo149() {
		memo149 = true;
		return this;
	}

	private double ground0(double x, double z, double yLow, double yHigh) {
		fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.GROUND); // 1.49.0 (équipe O3): the server bench
		double h = 0.04;
		Box column = new Box(x - h, yLow - 0.01, z - h, x + h, yHigh + 1.5, z + h);
		if (!loaded(column)) {
			return Double.NaN;
		}
		boolean legacy = fr.medievalships.core.ServerPerf.legacy; // 1.49.0 (équipe O3): the lists kept (the bench: new ones as before)
		List<Box> boxes = legacy ? new ArrayList<>() : boxes149;
		boxes.clear();
		for (VoxelShape s : world.getBlockCollisions(self, column)) {
			collect(s, column, boxes);
		}
		List<VoxelShape> props = legacy ? new ArrayList<>() : props149;
		props.clear();
		TentCollisions.append(props, self, column, world);
		for (VoxelShape s : props) {
			collect(s, column, boxes);
		}
		double best = Double.NaN;
		for (Box b : boxes) {
			double top = b.maxY;
			if (top < yLow || top > yHigh || (!Double.isNaN(best) && top <= best)) {
				continue;
			}
			// a surface: nothing solid just above it (else it is the inside of a wall)
			boolean covered = false;
			for (Box o : boxes) {
				if (o != b && o.minY < top + 0.25 && o.maxY > top + 1e-4) {
					covered = true;
					break;
				}
			}
			if (!covered) {
				best = top;
			}
		}
		boxes.clear(); // 1.49.0 (équipe O3): nothing of the world kept between calls
		props.clear();
		return best;
	}

	private static void collect(VoxelShape s, Box column, List<Box> out) {
		if (s.isEmpty()) {
			return;
		}
		for (Box b : s.getBoundingBoxes()) {
			if (b.intersects(column)) {
				out.add(b);
			}
		}
	}

	@Override
	public boolean solid(double minX, double minY, double minZ, double maxX, double maxY, double maxZ) {
		fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.SOLID); // 1.49.0 (équipe O3): the server bench
		Box box = new Box(minX, minY, minZ, maxX, maxY, maxZ);
		if (!loaded(box)) {
			return true;
		}
		if (!world.isBlockSpaceEmpty(self, box)) {
			return true;
		}
		if (!world.getEntityCollisions(self, box).isEmpty()) {
			return true;
		}
		return TentCollisions.append(new ArrayList<>(), self, box, world);
	}

	@Override
	public boolean deepWater(double x, double groundY, double z) {
		int bx = MathHelper.floor(x), by = MathHelper.floor(groundY + 0.01), bz = MathHelper.floor(z);
		FluidState first = world.getFluidState(mutable.set(bx, by, bz));
		if (first.isIn(FluidTags.LAVA)) {
			return true; // never into lava, however shallow
		}
		if (!first.isIn(FluidTags.WATER)) {
			return false;
		}
		return world.getFluidState(mutable.set(bx, by + 1, bz)).isIn(FluidTags.WATER);
	}

	/**
	 * 1.46.0: the water at a wheel or a hoof standing on the ground at {@code groundY} ({@link CaravanFord#depth}: the same
	 * blocks as {@link #deepWater}); dry in an unloaded chunk.
	 */
	public CaravanFord.Depth water(double x, double groundY, double z) {
		if (Double.isNaN(groundY)) {
			return CaravanFord.Depth.DRY;
		}
		int bx = MathHelper.floor(x), by = MathHelper.floor(groundY + 0.01), bz = MathHelper.floor(z);
		if (!world.isChunkLoaded(bx >> 4, bz >> 4) || !world.getFluidState(mutable.set(bx, by, bz)).isIn(FluidTags.WATER)) {
			return CaravanFord.Depth.DRY;
		}
		return CaravanFord.depth(true, world.getFluidState(mutable.set(bx, by + 1, bz)).isIn(FluidTags.WATER));
	}

	/**
	 * What a wheel or a hoof standing on the ground at {@code groundY} rolls on: the powder snow or the deep snow it sinks
	 * in, else the block whose top it stands on (a thin snow cover, under {@value CaravanRoads#SNOW_LAYERS_SLOW} layers, lets
	 * the ground under it decide); normal ground when nothing is known.
	 */
	public CaravanRoads.Surface surface(double x, double groundY, double z) {
		if (Double.isNaN(groundY)) {
			return CaravanRoads.Surface.NORMAL;
		}
		int bx = MathHelper.floor(x), bz = MathHelper.floor(z);
		if (!world.isChunkLoaded(bx >> 4, bz >> 4)) {
			return CaravanRoads.Surface.NORMAL;
		}
		// what the wheel sinks in, just above the ground (powder snow, a snow cover without collision)
		BlockState in = world.getBlockState(mutable.set(bx, MathHelper.floor(groundY + 0.05), bz));
		if (in.isOf(Blocks.POWDER_SNOW) || (in.isOf(Blocks.SNOW) && in.get(SnowBlock.LAYERS) >= CaravanRoads.SNOW_LAYERS_SLOW)) {
			return CaravanRoads.Surface.LENT;
		}
		int y = MathHelper.floor(groundY - 0.05);
		for (int k = 0; k < 3; k++, y--) {
			BlockState s = world.getBlockState(mutable.set(bx, y, bz));
			if (s.isAir() || (s.isOf(Blocks.SNOW) && s.get(SnowBlock.LAYERS) < CaravanRoads.SNOW_LAYERS_SLOW)) {
				continue; // a wheel on a lower step, a thin snow cover: the block under it
			}
			if (s.isIn(ROADS)) {
				return CaravanRoads.Surface.ROUTE;
			}
			return s.isIn(SLOW) ? CaravanRoads.Surface.LENT : CaravanRoads.Surface.NORMAL;
		}
		return CaravanRoads.Surface.NORMAL;
	}

	/**
	 * 1.44.0: the roads around a horse whose hooves stand at {@code hoofGround} ({@link CaravanRoadFollow}): a column is a road
	 * when a block of the tag {@link #ROADS} lies at the height of the hooves, one block up or down, with nothing solid over
	 * it (a stone brick wall beside the road is not one); an unloaded column is none. Each column is read once per map.
	 */
	public CaravanRoadFollow.RoadMap roads(double hoofGround) {
		int hy = MathHelper.floor(hoofGround - 0.05);
		if (!fr.medievalships.core.ServerPerf.legacy) {
			return new RoadMemo149(hy); // 1.49.0 (équipe O3): the same answers, without a boxed key and value per question
		}
		Map<Long, Boolean> seen = new HashMap<>();
		BlockPos.Mutable pos = new BlockPos.Mutable();
		return (x, z) -> {
			fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.ROAD_LOOKUPS); // 1.49.0 (équipe O3): the server bench
			int bx = MathHelper.floor(x), bz = MathHelper.floor(z);
			return seen.computeIfAbsent(BlockPos.asLong(bx, 0, bz), k -> {
				fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.ROAD_READS);
				if (!world.isChunkLoaded(bx >> 4, bz >> 4)) {
					return false;
				}
				for (int y : new int[] {hy, hy + 1, hy - 1}) {
					if (world.getBlockState(pos.set(bx, y, bz)).isIn(ROADS)) {
						pos.set(bx, y + 1, bz);
						if (!world.getBlockState(pos).isSolidBlock(world, pos)) {
							return true;
						}
					}
				}
				return false;
			});
		};
	}

	/**
	 * 1.49.0 (équipe O3): the road map of {@link #roads}, its memory a table of primitive keys (the column) and answers: the
	 * horse's fan asks some two thousand points a tick, a few hundred columns; each column is read once, as before, and
	 * answered alike (a road block at the hooves' level, a block above or below, with nothing solid on it).
	 */
	private final class RoadMemo149 implements CaravanRoadFollow.RoadMap {
		private final int hy;
		private final BlockPos.Mutable pos = new BlockPos.Mutable();
		private final it.unimi.dsi.fastutil.longs.Long2ByteOpenHashMap seen = new it.unimi.dsi.fastutil.longs.Long2ByteOpenHashMap(512);

		RoadMemo149(int hy) {
			this.hy = hy;
			seen.defaultReturnValue((byte) 0);
		}

		@Override
		public boolean road(double x, double z) {
			fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.ROAD_LOOKUPS);
			int bx = MathHelper.floor(x), bz = MathHelper.floor(z);
			long key = BlockPos.asLong(bx, 0, bz);
			byte known = seen.get(key);
			if (known != 0) {
				return known == 2;
			}
			fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.ROAD_READS);
			boolean road = read(bx, bz);
			seen.put(key, road ? (byte) 2 : (byte) 1);
			return road;
		}

		private boolean read(int bx, int bz) {
			if (!world.isChunkLoaded(bx >> 4, bz >> 4)) {
				return false;
			}
			for (int k = 0; k < 3; k++) {
				int y = k == 0 ? hy : k == 1 ? hy + 1 : hy - 1; // the same order as before
				if (world.getBlockState(pos.set(bx, y, bz)).isIn(ROADS)) {
					pos.set(bx, y + 1, bz);
					if (!world.getBlockState(pos).isSolidBlock(world, pos)) {
						return true;
					}
				}
			}
			return false;
		}
	}

	private boolean loaded(Box b) {
		return world.isRegionLoaded(MathHelper.floor(b.minX), MathHelper.floor(b.minZ), MathHelper.floor(b.maxX), MathHelper.floor(b.maxZ));
	}
}
