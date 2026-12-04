package fr.medievalships.necro;

import com.mojang.serialization.MapCodec;
import org.jetbrains.annotations.Nullable;

import net.minecraft.block.AbstractBlock;
import net.minecraft.block.BlockState;
import net.minecraft.block.BlockWithEntity;
import net.minecraft.block.entity.BlockEntity;
import net.minecraft.block.entity.BlockEntityTicker;
import net.minecraft.block.entity.BlockEntityType;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;

import fr.medievalships.core.TentType;
import fr.medievalships.tent.TentBlock;

/**
 * The anchor block of a necromantic decoration (1.36.0): a {@link TentBlock} — invisible, its model drawn by its block
 * entity's renderer, placed by its item facing the player, its collision boxes from its descriptor, its light from the
 * descriptor's {@code "light"}, kept across restarts by its block state, dropped as its item when broken in survival or
 * creative (never in adventure, like every block) — with its own block entity ({@link NecroBlockEntity}) and a ticker on the
 * client only (the effects near the player). Nothing ticks on the server. 1.37.0: the jungle decorations' anchor blocks
 * are NecroBlocks too (same block entity type, renderer and effects).
 */
public class NecroBlock extends TentBlock {
	public NecroBlock(TentType type, AbstractBlock.Settings settings) {
		super(type, settings);
	}

	@Override
	protected MapCodec<? extends BlockWithEntity> getCodec() {
		TentType type = tentType();
		return AbstractBlock.createCodec(settings -> new NecroBlock(type, settings));
	}

	@Override
	@Nullable
	public BlockEntity createBlockEntity(BlockPos pos, BlockState state) {
		return new NecroBlockEntity(pos, state);
	}

	/**
	 * The client's effects only (particles, ambient sounds near the player); no ticker at all on the server, but for the
	 * battlefield's siege engines and ammunition stocks (1.41.0: their state machine, their pilot, their resupply).
	 */
	@Override
	@Nullable
	public <T extends BlockEntity> BlockEntityTicker<T> getTicker(World world, BlockState state, BlockEntityType<T> blockEntityType) {
		if (!world.isClient()) {
			TentType t = tentType();
			if (fr.medievalships.core.BatailleTypes.engine(t) == null && fr.medievalships.core.BatailleTypes.stocks(t).isEmpty()) {
				return null;
			}
			return validateTicker(blockEntityType, Necro.BLOCK_ENTITY, fr.medievalships.bataille.SiegeEngines::serverTick);
		}
		return validateTicker(blockEntityType, Necro.BLOCK_ENTITY, NecroBlockEntity::clientTick);
	}
}
