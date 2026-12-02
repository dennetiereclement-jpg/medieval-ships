package fr.medievalships.necro;

import java.util.function.Consumer;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.network.listener.ClientPlayPacketListener;
import net.minecraft.network.packet.Packet;
import net.minecraft.network.packet.s2c.play.BlockEntityUpdateS2CPacket;
import net.minecraft.registry.RegistryWrapper;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.storage.ReadView;
import net.minecraft.storage.WriteView;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;

import fr.medievalships.core.NecroAnimation;
import fr.medievalships.core.SiegeAnimation;
import fr.medievalships.tent.TentBlockEntity;

/**
 * The block entity of a necromantic decoration's anchor block (1.36.0, type {@code medievalships:necro}): a
 * {@link TentBlockEntity} (the collisions and the drawing follow it like any prop) whose client ticker hands it to the
 * client's effects ({@link #clientEffects}). It keeps, on the client only and never saved, the decoration's phase (from its
 * position) and the time of its next ambient sound.
 *
 * <p>1.40.0: a battlefield siege engine's triggered animation ({@link SiegeAnimation}, {@code /bataille anim}): its name,
 * the game tick it started at and whether the command asked for it to loop, saved with the block (an animation under way
 * or held goes on after a restart, its start being game time) and sent to the clients that see it (the block entity update
 * packet), which sample it and play its events. A decoration without animation saves and sends nothing more than before.
 * The server never ticks it: an animation that is over (a "once" one) simply draws the rest pose until the next command.
 */
public class NecroBlockEntity extends TentBlockEntity {
	/** The client's effects (particles, sounds), set by the client initializer; null on a dedicated server. */
	@Nullable
	public static volatile Consumer<NecroBlockEntity> clientEffects;

	// ---- 1.40.0: the triggered animation (saved, synced); null: at rest
	@Nullable
	private String animation;
	private long animationStart;
	private boolean animationLoop;
	/**
	 * Server side, never saved: has an animation been started here since the chunk loaded? Then a stop is sent as an
	 * explicit empty animation (the clients skip an empty update).
	 */
	private boolean everAnimated;

	// ---- client side only, never saved
	/** Game time of the next ambient sound (0: not chosen yet). */
	public long nextSound;
	private double phase = Double.NaN;
	/**
	 * 1.40.0, the client's events of the triggered animation: the animation and start they were counted for, and the seconds
	 * since its start already played (events at or before it are behind).
	 */
	@Nullable
	public String eventAnimation;
	public long eventStart = Long.MIN_VALUE;
	public double eventCursor;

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

	// ------------------------------------------------------------------ 1.40.0: the triggered animation

	/** The animation being played or held, or null at rest. */
	@Nullable
	public String animation() {
		return animation;
	}

	/** The game tick the animation started at (meaningless at rest). */
	public long animationStart() {
		return animationStart;
	}

	/** Did the command ask for the animation to loop ({@code boucle})? */
	public boolean animationLoop() {
		return animationLoop;
	}

	/**
	 * Starts an animation now (server side: {@code /bataille anim}), from its beginning even when it is the one already
	 * playing; saved and sent to the clients. The caller has checked that the model has it.
	 */
	public void startAnimation(ServerWorld world, String name, boolean loop) {
		animation = name;
		animationStart = world.getTime();
		animationLoop = loop;
		everAnimated = true;
		changed(world);
	}

	/** Back to rest (server side: {@code /bataille anim <pos> stop}); false when it was at rest already. */
	public boolean stopAnimation(ServerWorld world) {
		if (animation == null) {
			return false;
		}
		animation = null;
		animationStart = 0;
		animationLoop = false;
		// sent as an explicit empty animation, also for one restored after a restart
		everAnimated = true;
		changed(world);
		return true;
	}

	/** Saved, and sent to the clients that see the decoration (the block entity update packet). */
	private void changed(ServerWorld world) {
		markDirty();
		BlockState s = getCachedState();
		world.updateListeners(pos, s, s, Block.NOTIFY_LISTENERS);
	}

	// ------------------------------------------------------------------ saving and syncing

	@Override
	protected void readData(ReadView view) {
		super.readData(view);
		String a = view.getString(SiegeAnimation.KEY_ANIM, "");
		animation = a.isEmpty() ? null : a;
		animationStart = view.getLong(SiegeAnimation.KEY_START, 0L);
		animationLoop = view.getBoolean(SiegeAnimation.KEY_LOOP, false);
	}

	@Override
	protected void writeData(WriteView view) {
		super.writeData(view);
		// only for an animation under way or held: a decoration at rest adds nothing to its chunk's data
		if (animation != null) {
			view.putString(SiegeAnimation.KEY_ANIM, animation);
			view.putLong(SiegeAnimation.KEY_START, animationStart);
			if (animationLoop) {
				view.putBoolean(SiegeAnimation.KEY_LOOP, true);
			}
		}
	}

	@Override
	public Packet<ClientPlayPacketListener> toUpdatePacket() {
		return BlockEntityUpdateS2CPacket.create(this);
	}

	/**
	 * What the clients get (chunk data, update packet): the animation, if any; nothing at all for a decoration at rest, but
	 * an empty animation once one was stopped (a client skips an empty update, and would go on playing the old one).
	 */
	@Override
	public NbtCompound toInitialChunkDataNbt(RegistryWrapper.WrapperLookup registries) {
		NbtCompound nbt = createNbt(registries);
		if (animation == null && everAnimated) {
			nbt.putString(SiegeAnimation.KEY_ANIM, "");
		}
		return nbt;
	}
}
