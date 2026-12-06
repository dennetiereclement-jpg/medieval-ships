package fr.medievalships.caravan;

import java.util.ArrayList;
import java.util.List;

import org.jetbrains.annotations.Nullable;

import net.minecraft.entity.Entity;
import net.minecraft.fluid.FluidState;
import net.minecraft.registry.tag.FluidTags;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.world.World;

import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.tent.TentCollisions;

/**
 * The world as the caravans' movement sees it (1.42.0, {@link CaravanMotion.Terrain}): the blocks' real collision shapes
 * (slabs, stairs, paths, the drawbridges' blocks, the doors' blocks), the props' collision boxes (tents, decorations), the
 * collidable entities (boats...), water two blocks deep and lava. An unloaded chunk counts as a wall: a caravan never drives
 * into the unknown.
 */
public final class CaravanTerrain implements CaravanMotion.Terrain {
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

	private boolean loaded(Box b) {
		return world.isRegionLoaded(MathHelper.floor(b.minX), MathHelper.floor(b.minZ), MathHelper.floor(b.maxX), MathHelper.floor(b.maxZ));
	}
}
