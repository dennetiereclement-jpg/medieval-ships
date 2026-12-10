package fr.medievalships.core;

import java.util.Arrays;

/**
 * 1.49.0 (équipe O3): the server bench's counters. Additions on the server thread (and, for what the client receives, on
 * its own), nothing else: they change nothing in the game; the bench ({@code ServerBenchGameTest}) reads them before and
 * after a window of ticks. Times are summed nanoseconds, the others numbers of calls or bytes.
 *
 * <p>{@link #legacy}: the bench puts back the paths of before 1.49.0 (same result, more work) for one measure, to compare
 * both in the same run (the CI is slow and noisy: only the differences within one run count).
 */
public final class ServerPerf {
	/** A caravan's motion ({@code CaravanMotion.tick}). */
	public static final int MOTION = 0;
	/** The horse following the road ({@code CaravanRoadFollow.steer}). */
	public static final int ROAD_FOLLOW = 1;
	/** The caravan's life: words, weather, lanterns ({@code CaravanLife.tick}). */
	public static final int LIFE = 2;
	/** The lanterns lighting the ground ({@code CaravanLanternLights.tick}). */
	public static final int LANTERNS = 3;
	/** Beasts tied behind, creatures aboard, village ({@code CaravanCargo.tick}). */
	public static final int CARGO = 4;
	/** The horse that knows the way ({@code CaravanRoute.tick}). */
	public static final int ROUTE = 5;
	/** The travel journal ({@code CaravanFinery.Tracker.tick}). */
	public static final int JOURNAL = 6;
	/** The siege engines ({@code SiegeEngines.serverTick}, each block). */
	public static final int SIEGE = 7;
	/** The mod's loop over the players ({@code MedievalShips.serverTick}). */
	public static final int PLAYERS = 8;
	/** Calls: the ground under a point ({@code CaravanTerrain.ground}) that read the world. */
	public static final int GROUND = 9;
	/** Calls: the ground under a point answered from the tick's memory. */
	public static final int GROUND_MEMO = 10;
	/** Calls: is a box free ({@code CaravanTerrain.solid}). */
	public static final int SOLID = 11;
	/** Calls: the road map asked. */
	public static final int ROAD_LOOKUPS = 12;
	/** Calls: the road map's columns really read in the world. */
	public static final int ROAD_READS = 13;
	/** Server: a caravan's synced values that changed (one packet entry each, at most one per tick). */
	public static final int TRACKED_SET = 14;
	/** Client: metadata packets received for the caravans. */
	public static final int META_PACKETS = 15;
	/** Client: metadata entries received for the caravans. */
	public static final int META_ENTRIES = 16;
	/** Client: those entries' bytes (index, type, value; without the packet's header). */
	public static final int META_BYTES = 17;
	/** Calls: the caravans' data marked to save ({@code CaravanData.markDirty}). */
	public static final int DATA_DIRTY = 18;
	/** Calls: a siege engine or necro block marked to save and sent to the clients ({@code NecroBlockEntity.changed}). */
	public static final int BE_DIRTY = 19;
	/** Calls: light blocks set or taken back by the lanterns. */
	public static final int LIGHT_SETS = 20;
	public static final int COUNT = 21;
	public static final String[] NAMES = {"motion", "road following", "life", "lantern light", "cargo", "route", "journal", "siege engines", "players",
			"ground read", "ground remembered", "boxes tested", "road lookups", "road columns read", "values changed (server)", "metadata packets (client)",
			"metadata entries (client)", "metadata bytes (client)", "data marked dirty", "blocks marked dirty", "light blocks set"};

	public static final long[] NANOS = new long[COUNT];
	public static final long[] CALLS = new long[COUNT];

	/** The bench: the paths of before 1.49.0 (same result), for one measure. */
	public static volatile boolean legacy;

	private ServerPerf() {
	}

	/** A counter's time since {@code t0} ({@link System#nanoTime()}). */
	public static void time(int slot, long t0) {
		NANOS[slot] += System.nanoTime() - t0;
		CALLS[slot]++;
	}

	public static void count(int slot) {
		CALLS[slot]++;
	}

	public static void add(int slot, long n) {
		CALLS[slot] += n;
	}

	/** {nanos..., calls...}: a copy of every counter. */
	public static long[] snapshot() {
		long[] s = Arrays.copyOf(NANOS, 2 * COUNT);
		System.arraycopy(CALLS, 0, s, COUNT, COUNT);
		return s;
	}
}
