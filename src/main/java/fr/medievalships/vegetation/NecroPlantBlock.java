package fr.medievalships.vegetation;

import com.mojang.serialization.MapCodec;

import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.PlantBlock;
import net.minecraft.block.ShapeContext;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.math.random.Random;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.world.BlockView;
import net.minecraft.world.World;

import fr.medievalships.core.VegetationTypes;

/**
 * A necromantic plant on one block (1.37.0): every model but the tall grass. A vanilla {@link PlantBlock} (no block
 * state property, no block entity, no random tick): it stands on the blocks of the tag
 * {@code medievalships:sol_vegetation_necromantique} ({@link Vegetation#SOIL}) and breaks when that block goes, like vanilla
 * grass; no collision (players and mobs walk through), a small outline following the random offset of its model (crossed
 * planes) or a thin plate on the ground (the creeping roots). Its rare particles come from the client's display tick
 * ({@link VegetationParticles}); it never spreads, grows or withers, in the dark or anywhere.
 */
public class NecroPlantBlock extends PlantBlock {
	private final VegetationTypes.Plant plant;
	private final VoxelShape shape;

	public NecroPlantBlock(VegetationTypes.Plant plant, AbstractBlock.Settings settings) {
		super(settings);
		this.plant = plant;
		this.shape = Vegetation.outline(plant.model(), false);
	}

	public VegetationTypes.Plant plant() {
		return plant;
	}

	@Override
	public MapCodec<? extends NecroPlantBlock> getCodec() {
		return AbstractBlock.createCodec(settings -> new NecroPlantBlock(plant, settings));
	}

	@Override
	protected boolean canPlantOnTop(BlockState floor, BlockView world, BlockPos pos) {
		return floor.isIn(Vegetation.SOIL);
	}

	@Override
	protected VoxelShape getOutlineShape(BlockState state, BlockView world, BlockPos pos, ShapeContext context) {
		Vec3d offset = state.getModelOffset(pos);
		return shape.offset(offset.x, offset.y, offset.z);
	}

	@Override
	public void randomDisplayTick(BlockState state, World world, BlockPos pos, Random random) {
		VegetationParticles.displayTick(plant, state, world, pos, random);
	}

	/** The block of a plant of this mod, as a {@link Block} (tests, client). */
	public static boolean isPlant(Block block) {
		return block instanceof NecroPlantBlock || block instanceof NecroTallPlantBlock;
	}
}
