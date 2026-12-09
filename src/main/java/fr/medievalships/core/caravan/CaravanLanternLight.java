package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.LongPredicate;

/**
 * The real light of a caravan's lanterns (1.48.1, team F, pure logic): while its outside lanterns are lit
 * ({@link CaravanLanterns}), invisible light blocks ({@code minecraft:light}) are set by the server in the air at its
 * lanterns, so that the ground and the walls about it are really lit, for everybody, with or without Sodium.
 *
 * <ul>
 * <li>{@link #points}: up to {@value #MAX_POINTS} points in the caravan's frame: the front lanterns, the rear ones, and the
 * middle of the body just above the ground (so that the ground along its sides is lit too);</li>
 * <li>{@link #choose}: the cell of a point, or the first free one above or below it; a cell is free only when it is plain
 * air ({@link #placeable}): never a block, water, a snow layer, a plant, the void's air;</li>
 * <li>{@link Ledger}: the cells lit, saved with the caravans' data, and the ones no caravan holds any more (left by a crash,
 * or in a chunk unloaded before they could be taken back): cleaned once their chunk is loaded.</li>
 * </ul>
 *
 * Cheap: the points are looked at every {@value #MOVE_TICKS} ticks, and a light moves only when its cell changes (no light
 * is computed again while the caravan stands still).
 */
public final class CaravanLanternLight {
	/** The light level of the blocks: the setting {@code lanternLightLevel}'s default and bounds. */
	public static final int DEFAULT_LEVEL = 13, MIN_LEVEL = 1, MAX_LEVEL = 15;
	/** The most light blocks a caravan sets. */
	public static final int MAX_POINTS = 3;
	/** Ticks between two looks at where the lights should be. */
	public static final int MOVE_TICKS = 4;
	/** Ticks between two checks of the lights set (a player's block put there) and two passes of the cleanup. */
	public static final int CHECK_TICKS = 40;
	/** The height of a light at the lanterns above the ground under the body (blocks): the lanterns', within these. */
	public static final double LOW = 1.0, HIGH = 2.5;
	/** The height of the middle light above the ground under the body (blocks). */
	public static final double MIDDLE = 1.0;
	/** A lantern within so much of the body's middle (blocks, along its length) is neither in front nor behind. */
	public static final double SPLIT = 0.5;
	/** The cells tried for a point, from its own (blocks up): its own, the one above, the one below, two above. */
	public static final int[] TRIES = {0, 1, -1, 2};
	/** No cell. */
	public static final long NONE = Long.MIN_VALUE;

	private CaravanLanternLight() {
	}

	/** The light level of the setting (1..15; out of bounds: the nearest bound). */
	public static int level(int setting) {
		return Math.max(MIN_LEVEL, Math.min(MAX_LEVEL, setting));
	}

	/**
	 * The points the light blocks go to, in the caravan's frame (x left, y up from the ground, z forward), at most
	 * {@value #MAX_POINTS}: the middle of the front lanterns, the middle of the rear ones (each at the lanterns' height,
	 * within {@value #LOW}..{@value #HIGH}), and the middle of the body {@value #MIDDLE} above the ground.
	 *
	 * @param lanterns the outside lanterns (x, y, z each), empty when none
	 * @param boxes    the body's boxes (x1, y1, z1, x2, y2, z2 each), empty when none: then about the origin
	 */
	public static List<double[]> points(List<double[]> lanterns, List<double[]> boxes) {
		double minX = 0, maxX = 0, minZ = 0, maxZ = 0;
		boolean any = false;
		for (double[] b : boxes) {
			if (b == null || b.length < 6) {
				continue;
			}
			double x0 = Math.min(b[0], b[3]), x1 = Math.max(b[0], b[3]), z0 = Math.min(b[2], b[5]), z1 = Math.max(b[2], b[5]);
			if (!any) {
				minX = x0;
				maxX = x1;
				minZ = z0;
				maxZ = z1;
				any = true;
			} else {
				minX = Math.min(minX, x0);
				maxX = Math.max(maxX, x1);
				minZ = Math.min(minZ, z0);
				maxZ = Math.max(maxZ, z1);
			}
		}
		double cx = (minX + maxX) / 2, cz = (minZ + maxZ) / 2;
		double[] front = new double[4], rear = new double[4];
		for (double[] l : lanterns) {
			if (l == null || l.length < 3) {
				continue;
			}
			double[] g = l[2] > cz + SPLIT ? front : l[2] < cz - SPLIT ? rear : null;
			if (g != null) {
				g[0] += l[0];
				g[1] += l[1];
				g[2] += l[2];
				g[3]++;
			}
		}
		List<double[]> out = new ArrayList<>(MAX_POINTS);
		for (double[] g : new double[][] {front, rear}) {
			if (g[3] > 0) {
				out.add(new double[] {g[0] / g[3], Math.max(LOW, Math.min(HIGH, g[1] / g[3])), g[2] / g[3]});
			}
		}
		out.add(new double[] {cx, MIDDLE, cz});
		return out;
	}

	/**
	 * May a light block take a cell holding this block ({@code namespace:path}), with or without a fluid in it? Only plain
	 * air ({@code minecraft:air}, {@code minecraft:cave_air}) without a fluid: never a block, water, a snow layer, a plant,
	 * another light, nor the void's air.
	 */
	public static boolean placeable(String blockId, boolean fluid) {
		return !fluid && ("minecraft:air".equals(blockId) || "minecraft:cave_air".equals(blockId));
	}

	/** Is a cell free for a light (plain air, the player may change it, its chunk loaded...)? */
	@FunctionalInterface
	public interface Cells {
		boolean free(int x, int y, int z);
	}

	/**
	 * The cell a light at the point's cell ({@code x, y, z}) takes: the first free of {@link #TRIES} (its own, above, below,
	 * two above), {@link #NONE} when none is free.
	 */
	public static long choose(int x, int y, int z, Cells cells) {
		for (int dy : TRIES) {
			if (cells.free(x, y + dy, z)) {
				return pack(x, y + dy, z);
			}
		}
		return NONE;
	}

	/** The cell of a point of the world (blocks): its floor on each axis. */
	public static long cellOf(double x, double y, double z) {
		return pack((int) Math.floor(x), (int) Math.floor(y), (int) Math.floor(z));
	}

	// ------------------------------------------------------------------ cells as longs (the game's BlockPos.asLong layout)

	private static final int SIZE_XZ = 26, SIZE_Y = 12;
	private static final long MASK_XZ = (1L << SIZE_XZ) - 1, MASK_Y = (1L << SIZE_Y) - 1;
	private static final int SHIFT_X = SIZE_Y + SIZE_XZ, SHIFT_Z = SIZE_Y;

	/** A cell as one number, as the game packs a block position (x 26 bits, z 26 bits, y 12 bits). */
	public static long pack(int x, int y, int z) {
		return (x & MASK_XZ) << SHIFT_X | (z & MASK_XZ) << SHIFT_Z | (y & MASK_Y);
	}

	public static int x(long cell) {
		return (int) (cell << (64 - SHIFT_X - SIZE_XZ) >> (64 - SIZE_XZ));
	}

	public static int y(long cell) {
		return (int) (cell << (64 - SIZE_Y) >> (64 - SIZE_Y));
	}

	public static int z(long cell) {
		return (int) (cell << (64 - SHIFT_Z - SIZE_XZ) >> (64 - SIZE_XZ));
	}

	/** The saved key of a cell: {@code "x,y,z"}. */
	public static String key(long cell) {
		return x(cell) + "," + y(cell) + "," + z(cell);
	}

	/** A cell of its saved key, {@link #NONE} when it is not one. */
	public static long parse(String key) {
		if (key == null) {
			return NONE;
		}
		String[] p = key.split(",");
		if (p.length != 3) {
			return NONE;
		}
		try {
			return pack(Integer.parseInt(p[0].trim()), Integer.parseInt(p[1].trim()), Integer.parseInt(p[2].trim()));
		} catch (NumberFormatException e) {
			return NONE;
		}
	}

	// ------------------------------------------------------------------ the ledger: what was lit, what is left to clean

	/**
	 * The cells lit by the caravans: saved (dimension -> {@code "x,y,z"} -> level set), and held by a caravan now or not.
	 * Those saved that no caravan holds (a crash, a chunk unloaded before they could be taken back, a server started again)
	 * are the cleanup's ({@link #orphans}): each is taken back once its chunk is loaded, if it is still the light that was
	 * set there.
	 */
	public static final class Ledger {
		private final Map<String, Map<String, Integer>> saved;
		private final Map<String, Set<Long>> held = new HashMap<>();
		private final Runnable changed;

		/**
		 * @param saved   the saved cells (changed in place: the caravans' data), the ones of a former run all orphans
		 * @param changed told after each change of {@code saved} (the data to be written)
		 */
		public Ledger(Map<String, Map<String, Integer>> saved, Runnable changed) {
			this.saved = saved == null ? new LinkedHashMap<>() : saved;
			this.changed = changed == null ? () -> {
			} : changed;
		}

		/** A light set at {@code cell} of {@code dimension}, held by a caravan. */
		public void placed(String dimension, long cell, int level) {
			saved.computeIfAbsent(dimension, d -> new LinkedHashMap<>()).put(key(cell), level);
			held.computeIfAbsent(dimension, d -> new HashSet<>()).add(cell);
			changed.run();
		}

		/** The light of {@code cell} taken back (or gone: a player's block in its place): forgotten. */
		public void removed(String dimension, long cell) {
			Set<Long> h = held.get(dimension);
			if (h != null) {
				h.remove(cell);
			}
			Map<String, Integer> s = saved.get(dimension);
			if (s != null && s.remove(key(cell)) != null) {
				if (s.isEmpty()) {
					saved.remove(dimension);
				}
				changed.run();
			}
		}

		/** The light of {@code cell} could not be taken back now (its chunk not loaded): left to the cleanup. */
		public void orphaned(String dimension, long cell) {
			Set<Long> h = held.get(dimension);
			if (h != null) {
				h.remove(cell);
			}
		}

		/** Is {@code cell} held by a caravan? */
		public boolean held(String dimension, long cell) {
			Set<Long> h = held.get(dimension);
			return h != null && h.contains(cell);
		}

		/** The level saved for {@code cell}, -1 when none. */
		public int level(String dimension, long cell) {
			Map<String, Integer> s = saved.get(dimension);
			Integer l = s == null ? null : s.get(key(cell));
			return l == null ? -1 : l;
		}

		/** Are there saved cells no caravan holds? */
		public boolean hasOrphans() {
			for (Map.Entry<String, Map<String, Integer>> e : saved.entrySet()) {
				Set<Long> h = held.get(e.getKey());
				if (e.getValue().size() > (h == null ? 0 : h.size())) {
					return true;
				}
			}
			return false;
		}

		/**
		 * At most {@code max} saved cells of {@code dimension} no caravan holds whose chunk is loaded ({@code loaded} of the
		 * cell): {cell, level} each, to clean; the keys that are not cells are dropped.
		 */
		public List<long[]> orphans(String dimension, LongPredicate loaded, int max) {
			List<long[]> out = new ArrayList<>();
			Map<String, Integer> s = saved.get(dimension);
			if (s == null) {
				return out;
			}
			Set<Long> h = held.get(dimension);
			boolean dropped = false;
			for (Iterator<Map.Entry<String, Integer>> it = s.entrySet().iterator(); it.hasNext() && out.size() < max;) {
				Map.Entry<String, Integer> e = it.next();
				long cell = parse(e.getKey());
				if (cell == NONE || e.getValue() == null) {
					it.remove();
					dropped = true;
					continue;
				}
				if ((h == null || !h.contains(cell)) && loaded.test(cell)) {
					out.add(new long[] {cell, e.getValue()});
				}
			}
			if (dropped) {
				if (s.isEmpty()) {
					saved.remove(dimension);
				}
				changed.run();
			}
			return out;
		}

		/** The dimensions with saved cells. */
		public Set<String> dimensions() {
			return saved.keySet();
		}

		/** The cells saved in all (held or not). */
		public int size() {
			int n = 0;
			for (Map<String, Integer> s : saved.values()) {
				n += s.size();
			}
			return n;
		}
	}
}
