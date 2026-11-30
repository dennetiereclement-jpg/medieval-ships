package fr.medievalships.fluid;

import java.util.Optional;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.FluidBlock;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityCollisionHandler;
import net.minecraft.fluid.FlowableFluid;
import net.minecraft.fluid.Fluid;
import net.minecraft.fluid.FluidState;
import net.minecraft.item.Item;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundEvent;
import net.minecraft.state.StateManager;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.random.Random;
import net.minecraft.world.BlockView;
import net.minecraft.world.World;
import net.minecraft.world.WorldAccess;
import net.minecraft.world.WorldView;

import fr.medievalships.core.NecroFluidKind;

/**
 * A necromantic liquid (1.36.0), a real flowing fluid of the game ({@link FlowableFluid}, like water and lava): a source and
 * its flowing states (levels 1 to 7, falling), spreading horizontally up to 7 blocks and down any height, saved with the
 * chunk like water, synchronised to the clients through its block ({@link NecroFluidBlock}).
 *
 * <p>Differences with water, all deliberate:
 * <ul>
 * <li>slower: one step every {@code flowTicks} ticks (config; blood 10, corruption 8, essence 7; water 5);</li>
 * <li>no infinite source unless {@code infiniteSources} is switched on (like lava in the Overworld);</li>
 * <li>it never mixes with another liquid: it cannot be replaced by one ({@link #canBeReplacedWith} is always false: water
 * and lava stop at its edge), and it never flows into a block that holds another liquid ({@link #flow}: a stream falling on
 * water or lava stops at its surface, the water stays water). So nothing is ever turned into stone, cobblestone, obsidian
 * or basalt, and lava, which only reacts to the water tag, does not react to it either;</li>
 * <li>it does not waterlog slabs or stairs (they only take water) and, like water, washes away the small blocks that do not
 * block it (torches, flowers, grass), which drop as items ({@link #beforeBreakingBlock}).</li>
 * </ul>
 */
public abstract class NecroFluid extends FlowableFluid {
	private final NecroFluidKind kind;

	protected NecroFluid(NecroFluidKind kind) {
		this.kind = kind;
	}

	public NecroFluidKind kind() {
		return kind;
	}

	@Override
	public Fluid getFlowing() {
		return NecroFluids.flowing(kind);
	}

	@Override
	public Fluid getStill() {
		return NecroFluids.still(kind);
	}

	@Override
	public Item getBucketItem() {
		return NecroFluids.bucket(kind);
	}

	@Override
	public boolean matchesType(Fluid fluid) {
		return fluid == NecroFluids.still(kind) || fluid == NecroFluids.flowing(kind);
	}

	@Override
	public boolean isInfinite(ServerWorld world) {
		return NecroFluids.settings(kind).infiniteSources;
	}

	@Override
	public void beforeBreakingBlock(WorldAccess world, BlockPos pos, BlockState state) {
		// like water: the washed-away block drops its items (lava burns them)
		BlockEntity blockEntity = state.hasBlockEntity() ? world.getBlockEntity(pos) : null;
		Block.dropStacks(state, world, pos, blockEntity);
	}

	@Override
	public void flow(WorldAccess world, BlockPos pos, BlockState state, Direction direction, FluidState fluidState) {
		FluidState there = state.getFluidState();
		if (!there.isEmpty() && !matchesType(there.getFluid())) {
			// never into another liquid (water lets any other liquid fall into it: not this one)
			return;
		}
		super.flow(world, pos, state, direction, fluidState);
	}

	@Override
	public int getMaxFlowDistance(WorldView world) {
		return 4; // as water: looks 4 blocks around for a hole to flow into
	}

	@Override
	public int getLevelDecreasePerBlock(WorldView world) {
		return 1; // as water: spreads 7 blocks on flat ground (rivers, basins)
	}

	@Override
	public int getTickRate(WorldView world) {
		return NecroFluids.settings(kind).flowTicks;
	}

	@Override
	public boolean canBeReplacedWith(FluidState state, BlockView world, BlockPos pos, Fluid fluid, Direction direction) {
		return false;
	}

	@Override
	public float getBlastResistance() {
		return 100.0f;
	}

	@Override
	public BlockState toBlockState(FluidState state) {
		return NecroFluids.block(kind).getDefaultState().with(FluidBlock.LEVEL, getBlockStateLevel(state));
	}

	@Override
	public Optional<SoundEvent> getBucketFillSound() {
		return Optional.of(NecroFluids.sound(kind, NecroFluids.SOUND_BUCKET));
	}

	@Override
	public void randomDisplayTick(World world, BlockPos pos, FluidState state, Random random) {
		NecroFluidAmbience.displayTick(kind, world, pos, state, random);
	}

	@Override
	public void onEntityCollision(World world, BlockPos pos, Entity entity, EntityCollisionHandler handler) {
		NecroFluidContact.touch(kind, world, pos, entity);
	}

	/** The flowing states (levels 1-7, falling). */
	public static class Flowing extends NecroFluid {
		public Flowing(NecroFluidKind kind) {
			super(kind);
		}

		@Override
		public void appendProperties(StateManager.Builder<Fluid, FluidState> builder) {
			super.appendProperties(builder);
			builder.add(LEVEL);
		}

		@Override
		public int getLevel(FluidState state) {
			return state.get(LEVEL);
		}

		@Override
		public boolean isStill(FluidState state) {
			return false;
		}
	}

	/** The source. */
	public static class Still extends NecroFluid {
		public Still(NecroFluidKind kind) {
			super(kind);
		}

		@Override
		public int getLevel(FluidState state) {
			return 8;
		}

		@Override
		public boolean isStill(FluidState state) {
			return true;
		}
	}
}
