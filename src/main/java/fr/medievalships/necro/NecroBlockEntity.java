package fr.medievalships.necro;

import java.util.function.Consumer;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;

import fr.medievalships.core.NecroAnimation;
import fr.medievalships.tent.TentBlockEntity;

/**
 * The block entity of a necromantic decoration's anchor block (1.36.0, type {@code medievalships:necro}): a
 * {@link TentBlockEntity} (the collisions and the drawing follow it like any prop; nothing of its own is saved: the
 * decoration is its block and facing) whose client ticker hands it to the client's effects ({@link #clientEffects}). It
 * keeps, on the client only and never saved, the decoration's phase (from its position) and the time of its next ambient
 * sound.
 */
public class NecroBlockEntity extends TentBlockEntity {
	/** The client's effects (particles, sounds), set by the client initializer; null on a dedicated server. */
	@Nullable
	public static volatile Consumer<NecroBlockEntity> clientEffects;

	// ---- client side only, never saved
	/** Game time of the next ambient sound (0: not chosen yet). */
	public long nextSound;
	private double phase = Double.NaN;

	public NecroBlockEntity(BlockPos pos, BlockState state) {
		super(Necro.BLOCK_ENTITY, pos, state);
	}

	/** The decoration's phase (radians): its animation and effects out of step with its neighbours'. */
	public double phase() {
		if (Double.isNaN(phase)) {
			phase = NecroAnimation.phase(pos.getX(), pos.getY(), pos.getZ());
		}
		return phase;
	}

	static void clientTick(World world, BlockPos pos, BlockState state, NecroBlockEntity be) {
		Consumer<NecroBlockEntity> fx = clientEffects;
		if (fx != null) {
			fx.accept(be);
		}
	}
}
