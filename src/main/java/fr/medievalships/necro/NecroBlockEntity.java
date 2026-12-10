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
import fr.medievalships.core.SiegeEngine;
import fr.medievalships.core.SiegeStock;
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
 *
 * <p>1.41.0, the interactive siege: a siege engine's state machine ({@link SiegeEngine.Machine}: its state, the tick it
 * entered it, the firing or reload under way, its yaw offset), its pilot (synced, never relied on after a restart), a stock's
 * counters (one per zone, {@link SiegeStock.Counter}) and the operational type a decorative state came from
 * ({@link #original}): saved with the block as one JSON string ({@value #KEY_SIEGE}) and sent to the clients with the block
 * entity update packet. Only the engines and stocks have them (and a server ticker, {@code NecroBlock}); every other
 * decoration saves and sends nothing more than before.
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

	// ---- 1.41.0: the interactive siege (saved and synced as one JSON string; null: none)
	/** The saved key of the siege data. */
	public static final String KEY_SIEGE = "siege";
	private static final com.google.gson.Gson GSON = new com.google.gson.Gson();

	/** What is saved and synced of an engine or a stock. */
	static final class SiegeSaved {
		SiegeEngine.Machine engine;
		java.util.List<SiegeStock.Counter> stocks;
		String pilot;
		String original;
	}

	@Nullable
	private SiegeEngine.Machine engine;
	@Nullable
	private java.util.List<SiegeStock.Counter> stocks;
	@Nullable
	private String pilot;
	@Nullable
	private String original;
	/** Client side: the yaw drawn before the last update and the game tick of that update (the turn drawn smoothly). */
	private float lastYaw;
	private long yawTick = Long.MIN_VALUE;
	/** Server side, never saved: the player whose shot is on its way (its impact's damage is his), or null. */
	@Nullable
	public java.util.UUID shooter;
	/** Client side: the yaw at the last turning sound (NaN: none yet). */
	public float soundYaw = Float.NaN;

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

	/**
	 * Sets the animation without sending it (1.41.0: a siege engine's pose, sent with its state by {@link #siegeChanged}):
	 * {@code name} null for rest, {@code start} the game tick it started at (in the past for a pose held at once).
	 */
	public void setAnimationQuietly(@Nullable String name, long start) {
		animation = name;
		animationStart = name == null ? 0 : start;
		animationLoop = false;
		everAnimated = true;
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

	// ------------------------------------------------------------------ 1.41.0: the interactive siege

	/** The engine's state machine, or null (not an engine, or not initialised yet). */
	@Nullable
	public SiegeEngine.Machine engine() {
		return engine;
	}

	/** Sets the engine's state machine (server side; {@link #siegeChanged} sends and saves it). */
	public void setEngine(@Nullable SiegeEngine.Machine m) {
		engine = m;
	}

	/** The yaw offset drawn (degrees; 0 for anything that is not an engine). */
	public float engineYaw() {
		return engine == null ? 0f : engine.yaw;
	}

	/** Client side: the yaw drawn at a smoothed game time (ticks), the last update's turn spread over one tick. */
	public float renderYaw(double nowTicks) {
		float target = engineYaw();
		if (yawTick == Long.MIN_VALUE) {
			return target;
		}
		double f = Math.max(0, Math.min(1, nowTicks - yawTick));
		return (float) (lastYaw + (target - lastYaw) * f);
	}

	/** A stock's counters (one per zone), or null. */
	@Nullable
	public java.util.List<SiegeStock.Counter> stocks() {
		return stocks;
	}

	public void setStocks(@Nullable java.util.List<SiegeStock.Counter> counters) {
		stocks = counters;
	}

	/** The UUID of the player turning the engine (synced), or null. */
	@Nullable
	public String pilot() {
		return pilot;
	}

	public void setPilot(@Nullable String uuid) {
		pilot = uuid;
	}

	/** The operational type a decorative state came from (its id), or null. */
	@Nullable
	public String original() {
		return original;
	}

	public void setOriginal(@Nullable String id) {
		original = id;
	}

	/** Does it have siege data (an engine or a stock initialised)? */
	public boolean hasSiege() {
		return engine != null || stocks != null || original != null;
	}

	/** Saved, and sent to the clients that see it (1.41.0: a siege change). */
	public void siegeChanged(ServerWorld world) {
		changed(world);
	}

	private void readSiege(String json) {
		SiegeEngine.Machine before = engine;
		float drawn = before == null ? 0f : renderYaw(world == null ? 0 : world.getTime());
		engine = null;
		stocks = null;
		pilot = null;
		original = null;
		if (json == null || json.isEmpty()) {
			return;
		}
		try {
			SiegeSaved s = GSON.fromJson(json, SiegeSaved.class);
			if (s != null) {
				engine = s.engine;
				if (engine != null && engine.state == null) {
					engine.state = SiegeEngine.State.CHARGE;
				}
				stocks = s.stocks;
				pilot = s.pilot;
				original = s.original;
			}
		} catch (RuntimeException e) {
			// unreadable siege data: the engine starts again from its initial state
		}
		if (world != null && world.isClient() && engine != null) {
			lastYaw = before == null ? engine.yaw : drawn;
			yawTick = world.getTime();
		}
	}

	private String writeSiege() {
		SiegeSaved s = new SiegeSaved();
		s.engine = engine;
		s.stocks = stocks;
		s.pilot = pilot;
		s.original = original;
		return GSON.toJson(s);
	}

	/** Saved, and sent to the clients that see the decoration (the block entity update packet). */
	private void changed(ServerWorld world) {
		fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.BE_DIRTY); // 1.49.0 (équipe O3): the server bench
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
		// 1.41.0: an engine's or a stock's state
		readSiege(view.getString(KEY_SIEGE, ""));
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
		if (hasSiege()) {
			view.putString(KEY_SIEGE, writeSiege());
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
