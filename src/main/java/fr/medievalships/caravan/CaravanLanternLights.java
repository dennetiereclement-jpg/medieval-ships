package fr.medievalships.caravan;

import java.util.ArrayList;
import java.util.List;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.LightBlock;
import net.minecraft.fluid.FluidState;
import net.minecraft.fluid.Fluids;
import net.minecraft.registry.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.state.property.Properties;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanLanternLight;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;

/**
 * The real light of a caravan's lanterns, server side (1.48.1, team F; the rules: {@link CaravanLanternLight}): while its
 * outside lanterns are lit, up to three invisible {@code minecraft:light} blocks of level {@code lanternLightLevel} stand in
 * the air at its lanterns and in its middle; they follow it (looked at every few ticks, moved only when their cell
 * changes) and are all taken back when the lanterns go out, when it is dismissed, removed, unloaded, when its owner leaves
 * and when the server stops.
 *
 * <ul>
 * <li>only in plain air (never in place of a block, water, a snow layer, a plant), where its owner may change the world
 * ({@code World#canEntityModifyAt}: spawn protection, world border, and the protection mods that answer it), in loaded
 * chunks;</li>
 * <li>set and taken back without telling the neighbours ({@link #FLAGS}: no redstone, no observer, no comparator); a cell
 * whose fluid may flow again once the light is gone has that fluid's tick scheduled (fluids only);</li>
 * <li>a light is taken back only while it is still the very light set there (a player's block put in its place is never
 * touched);</li>
 * <li>each cell lit is saved with the caravans' data ({@link CaravanData}) until it is taken back: after a crash, or a chunk
 * unloaded before it could be, the cells no caravan holds are taken back once their chunk is loaded
 * ({@link #cleanup}, every two seconds).</li>
 * </ul>
 */
final class CaravanLanternLights {
	/** Set and taken back telling the clients only: no neighbour update, no shape update (no redstone, no observer). */
	static final int FLAGS = Block.NOTIFY_LISTENERS | Block.FORCE_STATE;
	/** The cleanup's pass: at most so many cells. */
	static final int CLEANUP_BATCH = 64;
	private static final Direction[] AROUND = Direction.values();

	/** The cells lit by every caravan, saved (the server's), null before the server starts. */
	@Nullable
	private static CaravanLanternLight.Ledger ledger;
	@Nullable
	private static MinecraftServer ledgerServer;
	/** Gametest: cells taken back by the cleanup since the start. */
	static int cleaned;

	// ---- this caravan's
	private final long[] cells = new long[CaravanLanternLight.MAX_POINTS], bases = new long[CaravanLanternLight.MAX_POINTS];
	@Nullable
	private List<double[]> points;
	private boolean on;
	private int level = -1, ticks;
	private String dimension = "";
	/** Gametest: lights set and taken back by this caravan. */
	int placed, taken;

	CaravanLanternLights() {
		java.util.Arrays.fill(cells, CaravanLanternLight.NONE);
		java.util.Arrays.fill(bases, CaravanLanternLight.NONE);
	}

	/** Registers the cleanup (the server started: the cells of a former run; every two seconds: those of loaded chunks). */
	static void register() {
		ServerLifecycleEvents.SERVER_STARTED.register(CaravanLanternLights::ledger);
		ServerLifecycleEvents.SERVER_STOPPED.register(server -> {
			if (ledgerServer == server) {
				ledger = null;
				ledgerServer = null;
			}
		});
		ServerTickEvents.END_SERVER_TICK.register(server -> {
			if (server.getTicks() % CaravanLanternLight.CHECK_TICKS == 0) {
				cleanup(server);
			}
		});
	}

	/** The server's ledger (read from its caravans' data the first time: every cell saved then is an orphan). */
	static CaravanLanternLight.Ledger ledger(MinecraftServer server) {
		if (ledger == null || ledgerServer != server) {
			CaravanData data = CaravanData.get(server);
			ledger = new CaravanLanternLight.Ledger(data.lanternLights(), data::markDirty);
			ledgerServer = server;
			int n = ledger.size();
			if (n > 0) {
				MedievalShips.LOGGER.info("Caravans: {} light block(s) of the lanterns left by the last run, taken back as their chunks load", n);
			}
		}
		return ledger;
	}

	/** Takes back the cells no caravan holds whose chunk is loaded (still the light set there). */
	static void cleanup(MinecraftServer server) {
		CaravanLanternLight.Ledger l = ledger;
		if (l == null || ledgerServer != server || !l.hasOrphans()) {
			return;
		}
		for (ServerWorld world : server.getWorlds()) {
			String dim = world.getRegistryKey().getValue().toString();
			if (!l.dimensions().contains(dim)) {
				continue;
			}
			for (long[] o : l.orphans(dim, cell -> world.isChunkLoaded(CaravanLanternLight.x(cell) >> 4, CaravanLanternLight.z(cell) >> 4),
					CLEANUP_BATCH)) {
				if (unlight(world, pos(o[0]), (int) o[1])) {
					cleaned++;
				}
				l.removed(dim, o[0]);
			}
		}
	}

	private static BlockPos pos(long cell) {
		return new BlockPos(CaravanLanternLight.x(cell), CaravanLanternLight.y(cell), CaravanLanternLight.z(cell));
	}

	/** The light block of a level. */
	static BlockState light(int level) {
		return Blocks.LIGHT.getDefaultState().with(LightBlock.LEVEL_15, level).with(Properties.WATERLOGGED, false);
	}

	/** Is the light set at {@code pos} still there (a light of that level)? */
	static boolean ours(ServerWorld world, BlockPos pos, int level) {
		BlockState s = world.getBlockState(pos);
		return s.isOf(Blocks.LIGHT) && s.get(LightBlock.LEVEL_15) == level;
	}

	/**
	 * Takes back the light of {@code pos} if it is still the one set (a light of that level): plain air again (its water,
	 * if a bucket was emptied into it), the fluids about it flowing again; nothing else is told.
	 */
	static boolean unlight(ServerWorld world, BlockPos pos, int level) {
		if (!world.isChunkLoaded(pos.getX() >> 4, pos.getZ() >> 4) || !ours(world, pos, level)) {
			return false;
		}
		boolean wet = world.getBlockState(pos).get(Properties.WATERLOGGED);
		world.setBlockState(pos, wet ? Blocks.WATER.getDefaultState() : Blocks.AIR.getDefaultState(), FLAGS);
		fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.LIGHT_SETS); // 1.49.0 (équipe O3): the server bench
		if (wet) {
			world.scheduleFluidTick(pos, Fluids.WATER, Fluids.WATER.getTickRate(world));
		}
		for (Direction d : AROUND) {
			BlockPos n = pos.offset(d);
			FluidState f = world.getFluidState(n);
			if (!f.isEmpty()) {
				world.scheduleFluidTick(n, f.getFluid(), f.getFluid().getTickRate(world));
			}
		}
		return true;
	}

	/** The points of a caravan (its frame): its outside lanterns (lit pieces outside the body, else its lights), its middle. */
	static List<double[]> points(CaravanSpec spec) {
		List<double[]> lanterns = new ArrayList<>();
		for (CaravanSpec.Attachment a : spec.attachments()) {
			if (a.lit() && !a.interior()) {
				lanterns.add(a.local());
			}
		}
		if (lanterns.isEmpty()) {
			lanterns.addAll(spec.lights());
		}
		return CaravanLanternLight.points(lanterns, spec.boxes());
	}

	// ------------------------------------------------------------------ a caravan's lights

	/**
	 * Server, each tick of the caravan: its lights set while its outside lanterns are lit ({@code lit}) and the setting
	 * {@code lanternLight} is on, moved when their cells change, all taken back otherwise.
	 */
	void tick(ServerWorld world, CaravanEntity c, CaravanSettings cs, boolean lit) {
		// 1.49.0 (équipe O3): timed for the server bench (fr.medievalships.core.ServerPerf)
		long perf0 = System.nanoTime();
		tickTimed149(world, c, cs, lit);
		fr.medievalships.core.ServerPerf.time(fr.medievalships.core.ServerPerf.LANTERNS, perf0);
	}

	private void tickTimed149(ServerWorld world, CaravanEntity c, CaravanSettings cs, boolean lit) {
		if (!lit || !cs.lanternLight) {
			if (on) {
				clear(world);
			}
			return;
		}
		int lvl = CaravanLanternLight.level(cs.lanternLightLevel);
		String dim = world.getRegistryKey().getValue().toString();
		boolean fresh = !on || lvl != level || !dim.equals(dimension);
		if (fresh) {
			clear(world);
			on = true;
			level = lvl;
			dimension = dim;
			ticks = 0;
		} else if (++ticks % CaravanLanternLight.MOVE_TICKS != 0) {
			return;
		}
		boolean check = fresh || ticks % CaravanLanternLight.CHECK_TICKS == 0;
		if (points == null) {
			points = points(c.spec());
		}
		CaravanLanternLight.Ledger l = ledger(world.getServer());
		ShipPose pose = c.pose();
		ServerPlayerEntity owner = c.owner() == null ? null : world.getServer().getPlayerManager().getPlayer(c.owner());
		for (int i = 0; i < points.size() && i < cells.length; i++) {
			double[] p = points.get(i);
			double[] w = pose.toWorld(p[0], p[1], p[2]);
			long base = CaravanLanternLight.cellOf(w[0], w[1], w[2]);
			if (base == bases[i]) {
				if (cells[i] != CaravanLanternLight.NONE) {
					if (!check || ours(world, pos(cells[i]), level)) {
						continue; // the same cell: nothing to do (no light computed again)
					}
					l.removed(dimension, cells[i]); // a player's block in its place: forgotten, never touched
					cells[i] = CaravanLanternLight.NONE;
				} else if (!check) {
					continue; // no free cell there: tried again at the next check
				}
			}
			take(world, i, l);
			bases[i] = base;
			cells[i] = place(world, base, owner, l);
		}
	}

	/** Every light of this caravan taken back (its lanterns out, it dismissed, removed, unloaded, the server stopping). */
	void clear(ServerWorld world) {
		on = false;
		java.util.Arrays.fill(bases, CaravanLanternLight.NONE);
		if (cellsSet() == 0) {
			return;
		}
		CaravanLanternLight.Ledger l = ledger(world.getServer());
		for (int i = 0; i < cells.length; i++) {
			take(world, i, l);
		}
	}

	private void take(ServerWorld world, int i, CaravanLanternLight.Ledger l) {
		long cell = cells[i];
		if (cell == CaravanLanternLight.NONE) {
			return;
		}
		cells[i] = CaravanLanternLight.NONE;
		BlockPos pos = pos(cell);
		if (world.isChunkLoaded(pos.getX() >> 4, pos.getZ() >> 4)) {
			if (unlight(world, pos, level)) {
				taken++;
			}
			l.removed(dimension, cell);
		} else {
			l.orphaned(dimension, cell); // its chunk gone first: the cleanup takes it back once it is loaded again
		}
	}

	private long place(ServerWorld world, long base, @Nullable ServerPlayerEntity owner, CaravanLanternLight.Ledger l) {
		BlockPos.Mutable at = new BlockPos.Mutable();
		long cell = CaravanLanternLight.choose(CaravanLanternLight.x(base), CaravanLanternLight.y(base), CaravanLanternLight.z(base),
				(x, y, z) -> free(world, at.set(x, y, z), owner));
		if (cell == CaravanLanternLight.NONE) {
			return CaravanLanternLight.NONE;
		}
		if (!world.setBlockState(pos(cell), light(level), FLAGS)) {
			return CaravanLanternLight.NONE;
		}
		fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.LIGHT_SETS); // 1.49.0 (équipe O3): the server bench
		l.placed(dimension, cell, level);
		placed++;
		return cell;
	}

	/** Plain air its owner may change, in a loaded chunk within the world's height. */
	private static boolean free(ServerWorld world, BlockPos pos, @Nullable ServerPlayerEntity owner) {
		if (!world.isInBuildLimit(pos) || !world.isChunkLoaded(pos.getX() >> 4, pos.getZ() >> 4)) {
			return false;
		}
		if (owner != null && !world.canEntityModifyAt(owner, pos)) {
			return false;
		}
		BlockState s = world.getBlockState(pos);
		return CaravanLanternLight.placeable(Registries.BLOCK.getId(s.getBlock()).toString(), !s.getFluidState().isEmpty());
	}

	/** How many lights stand now. */
	int cellsSet() {
		int n = 0;
		for (long c : cells) {
			if (c != CaravanLanternLight.NONE) {
				n++;
			}
		}
		return n;
	}

	/** The cells lit now (the gametest). */
	List<BlockPos> cellsLit() {
		List<BlockPos> out = new ArrayList<>();
		for (long c : cells) {
			if (c != CaravanLanternLight.NONE) {
				out.add(pos(c));
			}
		}
		return out;
	}

	int level() {
		return level;
	}

	/** Gametest: a light left as by a crash at {@code pos} (set, saved, held by nobody): the cleanup's to take back. */
	static boolean testOrphan(ServerWorld world, BlockPos pos, int level) {
		if (!world.getBlockState(pos).isAir()) {
			return false;
		}
		world.setBlockState(pos, light(level), FLAGS);
		String dim = world.getRegistryKey().getValue().toString();
		long cell = CaravanLanternLight.pack(pos.getX(), pos.getY(), pos.getZ());
		CaravanLanternLight.Ledger l = ledger(world.getServer());
		l.placed(dim, cell, level);
		l.orphaned(dim, cell);
		return true;
	}

	/** Gametest: the cells saved in all (held or not). */
	static int saved(MinecraftServer server) {
		return ledger(server).size();
	}
}
