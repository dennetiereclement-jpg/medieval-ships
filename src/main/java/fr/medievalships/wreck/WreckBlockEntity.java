package fr.medievalships.wreck;

import java.util.function.Consumer;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;

import fr.medievalships.core.NecroAnimation;
import fr.medievalships.tent.TentBlockEntity;

/**
 * The block entity of a wreck's anchor block (1.38.0, type {@code medievalships:wreck}): a {@link TentBlockEntity} (the
 * collisions and the drawing follow it like any prop; nothing of its own is saved: the wreck is its block, facing and
 * water) whose client ticker hands it to the client's effects ({@link #clientEffects}). It keeps, on the client only and
 * never saved, the wreck's phase (from its position, so that two wrecks never sway together) and the time of its next
 * ambient sound.
 */
public class WreckBlockEntity extends TentBlockEntity {
	/** The client's effects (particles, sounds), set by the client initializer; null on a dedicated server. */
	@Nullable
	public static volatile Consumer<WreckBlockEntity> clientEffects;

	// ---- client side only, never saved
	/** Game time of the next creak and of the next whisper (0: not chosen yet). */
	public long nextSound, nextWhisper;
	private double phase = Double.NaN;

	public WreckBlockEntity(BlockPos pos, BlockState state) {
		super(Wrecks.BLOCK_ENTITY, pos, state);
	}

	/** The wreck's phase (radians): its animation and effects out of step with its neighbours'. */
	public double phase() {
		if (Double.isNaN(phase)) {
			phase = NecroAnimation.phase(pos.getX(), pos.getY(), pos.getZ());
		}
		return phase;
	}

	/** Is the anchor block in water (a wreck laid under the sea or in a river)? */
	public boolean underWater() {
		BlockState s = getCachedState();
		return s.contains(WreckBlock.WATERLOGGED) && s.get(WreckBlock.WATERLOGGED);
	}

	static void clientTick(World world, BlockPos pos, BlockState state, WreckBlockEntity be) {
		Consumer<WreckBlockEntity> fx = clientEffects;
		if (fx != null) {
			fx.accept(be);
		}
	}
}
