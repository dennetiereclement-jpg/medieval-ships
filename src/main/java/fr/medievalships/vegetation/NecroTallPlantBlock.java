package fr.medievalships.vegetation;

import com.mojang.serialization.MapCodec;

import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.ShapeContext;
import net.minecraft.block.TallPlantBlock;
import net.minecraft.block.enums.DoubleBlockHalf;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.world.BlockView;
import net.minecraft.world.World;

import fr.medievalships.core.VegetationTypes;

/**
 * The necromantic tall grass (1.37.0): a vanilla {@link TallPlantBlock} (the block state {@code half=lower|upper}, both halves
 * drawn with the same random model, the item placing both, breaking either half breaking the other, the lower half standing on
 * the blocks of {@link Vegetation#SOIL}). One addition for the building tools: a lower half put alone (a {@code /setblock}, a
 * WorldEdit or Axiom pattern that only places {@code half=lower}) grows its upper half at once when the block above is air, so
 * a pattern of tall grass gives whole plants (a tool that skips the block callbacks places only what it is given).
 */
public class NecroTallPlantBlock extends TallPlantBlock {
	private final VegetationTypes.Plant plant;
	private final VoxelShape lowerShape, upperShape;

	public NecroTallPlantBlock(VegetationTypes.Plant plant, AbstractBlock.Settings settings) {
		super(settings);
		this.plant = plant;
		this.lowerShape = Vegetation.outline(plant.model(), false);
		this.upperShape = Vegetation.outline(plant.model(), true);
	}

	public VegetationTypes.Plant plant() {
		return plant;
	}

	@Override
	public MapCodec<? extends TallPlantBlock> getCodec() {
		return AbstractBlock.createCodec(settings -> new NecroTallPlantBlock(plant, settings));
	}

	@Override
	protected boolean canPlantOnTop(BlockState floor, BlockView world, BlockPos pos) {
		return floor.isIn(Vegetation.SOIL);
	}

	@Override
	protected VoxelShape getOutlineShape(BlockState state, BlockView world, BlockPos pos, ShapeContext context) {
		Vec3d offset = state.getModelOffset(pos);
		VoxelShape shape = state.get(HALF) == DoubleBlockHalf.UPPER ? upperShape : lowerShape;
		return shape.offset(offset.x, offset.y, offset.z);
	}

	@Override
	protected void onBlockAdded(BlockState state, World world, BlockPos pos, BlockState oldState, boolean notify) {
		super.onBlockAdded(state, world, pos, oldState, notify);
		if (world.isClient() || state.get(HALF) != DoubleBlockHalf.LOWER || oldState.isOf(this)) {
			return;
		}
		BlockPos up = pos.up();
		if (world.isInBuildLimit(up) && world.getBlockState(up).isAir()) {
			world.setBlockState(up, getDefaultState().with(HALF, DoubleBlockHalf.UPPER), Block.NOTIFY_ALL);
		}
	}
}
