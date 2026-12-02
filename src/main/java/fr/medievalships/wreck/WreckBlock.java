package fr.medievalships.wreck;

import com.mojang.serialization.MapCodec;
import org.jetbrains.annotations.Nullable;

import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.BlockWithEntity;
import net.minecraft.block.Waterloggable;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.block.entity.BlockEntityTicker;
import net.minecraft.block.entity.BlockEntityType;
import net.minecraft.fluid.FluidState;
import net.minecraft.fluid.Fluids;
import net.minecraft.item.ItemPlacementContext;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.state.StateManager;
import net.minecraft.state.property.BooleanProperty;
import net.minecraft.state.property.Properties;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.random.Random;
import net.minecraft.world.World;
import net.minecraft.world.WorldView;
import net.minecraft.world.tick.ScheduledTickView;

import fr.medievalships.core.TentType;
import fr.medievalships.tent.TentBlock;

/**
 * The anchor block of a ship wreck (1.38.0): a {@link TentBlock} (invisible, the whole wreck drawn by its block entity's
 * renderer, placed facing the player, its collision boxes from its descriptor, kept across restarts by its block state)
 * that keeps the water it is placed in ({@link #WATERLOGGED}: a wreck laid at the bottom of the sea leaves no bubble of air
 * round its anchor), with its own block entity ({@link WreckBlockEntity}) and a ticker on the client only (its effects near
 * the player). Nothing ticks on the server; no physics, no gravity, no loot, no mob.
 */
public class WreckBlock extends TentBlock implements Waterloggable {
	public static final BooleanProperty WATERLOGGED = Properties.WATERLOGGED;

	public WreckBlock(TentType type, AbstractBlock.Settings settings) {
		super(type, settings);
		setDefaultState(getDefaultState().with(WATERLOGGED, false));
	}

	@Override
	protected MapCodec<? extends BlockWithEntity> getCodec() {
		TentType type = tentType();
		return AbstractBlock.createCodec(settings -> new WreckBlock(type, settings));
	}

	@Override
	protected void appendProperties(StateManager.Builder<Block, BlockState> builder) {
		super.appendProperties(builder);
		builder.add(WATERLOGGED);
	}

	@Override
	@Nullable
	public BlockState getPlacementState(ItemPlacementContext ctx) {
		BlockState s = super.getPlacementState(ctx);
		return s == null ? null : s.with(WATERLOGGED, ctx.getWorld().getFluidState(ctx.getBlockPos()).getFluid() == Fluids.WATER);
	}

	@Override
	public BlockState placedState(World world, BlockPos pos, Direction facing) {
		return super.placedState(world, pos, facing).with(WATERLOGGED, world.getFluidState(pos).getFluid() == Fluids.WATER);
	}

	@Override
	protected FluidState getFluidState(BlockState state) {
		return state.get(WATERLOGGED) ? Fluids.WATER.getStill(false) : super.getFluidState(state);
	}

	@Override
	protected BlockState getStateForNeighborUpdate(BlockState state, WorldView world, ScheduledTickView tickView, BlockPos pos, Direction direction,
			BlockPos neighborPos, BlockState neighborState, Random random) {
		if (state.get(WATERLOGGED)) {
			tickView.scheduleFluidTick(pos, Fluids.WATER, Fluids.WATER.getTickRate(world));
		}
		return super.getStateForNeighborUpdate(state, world, tickView, pos, direction, neighborPos, neighborState, random);
	}

	/** Only its water changed (a bucket filled or emptied in it): the wreck stays, its collisions with it. */
	@Override
	protected void onStateReplaced(BlockState state, ServerWorld world, BlockPos pos, boolean moved) {
		if (world.getBlockState(pos).isOf(this)) {
			return;
		}
		super.onStateReplaced(state, world, pos, moved);
	}

	@Override
	@Nullable
	public BlockEntity createBlockEntity(BlockPos pos, BlockState state) {
		return new WreckBlockEntity(pos, state);
	}

	/** The client's effects only (particles, rare sounds near the player); no ticker at all on the server. */
	@Override
	@Nullable
	public <T extends BlockEntity> BlockEntityTicker<T> getTicker(World world, BlockState state, BlockEntityType<T> blockEntityType) {
		if (!world.isClient()) {
			return null;
		}
		return validateTicker(blockEntityType, Wrecks.BLOCK_ENTITY, WreckBlockEntity::clientTick);
	}
}
