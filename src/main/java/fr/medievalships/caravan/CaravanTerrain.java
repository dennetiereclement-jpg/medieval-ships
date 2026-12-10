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
		fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.GROUND); // 1.49.0 (équipe O3): the server bench
		double h = 0.04;
		Box column = new Box(x - h, yLow - 0.01, z - h, x + h, yHigh + 1.5, z + h);
		if (!loaded(column)) {
			return Double.NaN;
		}
		List<Box> boxes = new ArrayList<>();
		for (VoxelShape s : world.getBlockCollisions(self, column)) {
			collect(s, column, boxes);
		}
		List<VoxelShape> props = new ArrayList<>();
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

	private boolean loaded(Box b) {
		return world.isRegionLoaded(MathHelper.floor(b.minX), MathHelper.floor(b.minZ), MathHelper.floor(b.maxX), MathHelper.floor(b.maxZ));
	}
}
