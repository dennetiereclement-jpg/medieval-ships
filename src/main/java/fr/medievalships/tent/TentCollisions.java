package fr.medievalships.tent;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.jetbrains.annotations.Nullable;

import net.minecraft.entity.Entity;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.util.shape.VoxelShapes;
import net.minecraft.world.World;

import fr.medievalships.core.TentType;
import fr.medievalships.entity.ShipEntity;

/**
 * The solid parts of the placed tents (posts, platforms, railings, furniture): static world boxes, kept per world
 * and per chunk, filled when a tent block is placed or its chunk loads (block entity load events) and emptied when
 * it is broken or its chunk unloads. {@link #append} adds the boxes near a moving entity to its collisions, from the
 * same mixin as the ship hulls ({@code EntityCollisionMixin} through {@code ShipCollisions}). No scan, no tick.
 *
 * <p>1.37.0: the ladders of the props ({@link TentType#ladders(int)}, the jungle's lookout platform): kept with the boxes,
 * {@link #onLadder} tells the {@code LivingEntity#isClimbing} mixin whether an entity is inside one (the same zone on the
 * client that predicts the climb and on the server), each ladder's back rest ({@link TentType#ladderBacks(int)}) is one of
 * the prop's solid boxes (what the climber pushes against), and {@link #supports} tells the server's anti-flight check that a
 * player stands on a prop's box or holds a ladder high above the ground.
 */
public final class TentCollisions {
	/**
	 * A placed tent: its anchor, its type, its facing, its boxes in world coordinates (collision boxes and the back rests of
	 * its ladders), its extent and (1.37.0) its ladder boxes in world coordinates (empty for most props).
	 */
	public record Placed(BlockPos pos, TentType type, int quarter, List<Box> boxes, Box extent, List<Box> ladders, BoxGrid grid) {
		/**
		 * Calls {@code visit} with the index of each of its boxes that may touch {@code query}: all of them for a prop with a
		 * few boxes, only those of the grid cells under the query for a big one (1.38.0, a wreck's thousands of boxes);
		 * stops (and returns true) when {@code visit} returns true.
		 */
		boolean anyNear(Box query, java.util.function.IntPredicate visit) {
			if (grid == null) {
				for (int k = 0; k < boxes.size(); k++) {
					if (visit.test(k)) {
						return true;
					}
				}
				return false;
			}
			return grid.anyNear(query, visit);
		}
	}

	/** Props with more boxes than this get a spatial index ({@link BoxGrid}): a wreck has thousands (1.38.0). */
	public static final int GRID_THRESHOLD = 64;

	/**
	 * A spatial index of a placed prop's boxes (1.38.0): a grid of {@link #CELL}-block columns over its extent (x, z), each cell
	 * the indices of the boxes that touch it, so that a moving entity tests only the few boxes round it.
	 */
	public static final class BoxGrid {
		/** Side of a cell (blocks). */
		public static final double CELL = 4.0;
		private final double x0, z0;
		private final int nx, nz;
		private final int[][] cells;
		/** Visit stamps (a box spanning several cells is visited once per query), per thread. */
		private final ThreadLocal<int[]> stamps;
		private final ThreadLocal<int[]> counter = ThreadLocal.withInitial(() -> new int[1]);

		BoxGrid(List<Box> boxes, Box extent) {
			x0 = extent.minX;
			z0 = extent.minZ;
			nx = Math.max(1, (int) Math.ceil((extent.maxX - x0) / CELL));
			nz = Math.max(1, (int) Math.ceil((extent.maxZ - z0) / CELL));
			List<List<Integer>> tmp = new ArrayList<>(nx * nz);
			for (int i = 0; i < nx * nz; i++) {
				tmp.add(new ArrayList<>());
			}
			for (int k = 0; k < boxes.size(); k++) {
				Box b = boxes.get(k);
				int ax = cx(b.minX), bx = cx(b.maxX), az = cz(b.minZ), bz = cz(b.maxZ);
				for (int i = ax; i <= bx; i++) {
					for (int j = az; j <= bz; j++) {
						tmp.get(i * nz + j).add(k);
					}
				}
			}
			cells = new int[nx * nz][];
			for (int i = 0; i < cells.length; i++) {
				cells[i] = tmp.get(i).stream().mapToInt(Integer::intValue).toArray();
			}
			int n = boxes.size();
			stamps = ThreadLocal.withInitial(() -> new int[n]);
		}

		private int cx(double x) {
			return Math.max(0, Math.min(nx - 1, (int) Math.floor((x - x0) / CELL)));
		}

		private int cz(double z) {
			return Math.max(0, Math.min(nz - 1, (int) Math.floor((z - z0) / CELL)));
		}

		boolean anyNear(Box q, java.util.function.IntPredicate visit) {
			int[] seen = stamps.get();
			int[] c = counter.get();
			int stamp = ++c[0];
			if (stamp == Integer.MAX_VALUE) {
				java.util.Arrays.fill(seen, 0);
				c[0] = stamp = 1;
			}
			int ax = cx(q.minX), bx = cx(q.maxX), az = cz(q.minZ), bz = cz(q.maxZ);
			for (int i = ax; i <= bx; i++) {
				for (int j = az; j <= bz; j++) {
					for (int k : cells[i * nz + j]) {
						if (seen[k] != stamp) {
							seen[k] = stamp;
							if (visit.test(k)) {
								return true;
							}
						}
					}
				}
			}
			return false;
		}

		/** The number of cells (tests). */
		public int cellCount() {
			return cells.length;
		}
	}

	/** Per world (server worlds and client worlds alike): chunk -> tents whose extent touches that chunk. */
	private static final Map<World, Map<Long, List<Placed>>> BY_WORLD = new HashMap<>();
	private static final Map<World, Map<BlockPos, Placed>> BY_POS = new HashMap<>();
	/** Placed props with ladders, every world together (1.37.0): none, and the ladder question costs one read. */
	private static volatile int ladderProps;

	private TentCollisions() {
	}

	/** World boxes of a tent at an anchor with a facing: its collision boxes, then the back rests of its ladders (1.37.0). */
	public static List<Box> worldBoxes(TentType type, BlockPos pos, int quarter) {
		List<Box> out = new ArrayList<>();
		double cx = pos.getX() + 0.5, cy = pos.getY(), cz = pos.getZ() + 0.5;
		for (TentType.Box b : type.colliders(quarter)) {
			out.add(new Box(cx + b.x0(), cy + b.y0(), cz + b.z0(), cx + b.x1(), cy + b.y1(), cz + b.z1()));
		}
		for (TentType.Box b : type.ladderBacks(quarter)) {
			out.add(new Box(cx + b.x0(), cy + b.y0(), cz + b.z0(), cx + b.x1(), cy + b.y1(), cz + b.z1()));
		}
		return out;
	}

	/** World boxes of a prop's ladders at an anchor with a facing (1.37.0; empty for most props). */
	public static List<Box> worldLadders(TentType type, BlockPos pos, int quarter) {
		List<Box> out = new ArrayList<>();
		double cx = pos.getX() + 0.5, cy = pos.getY(), cz = pos.getZ() + 0.5;
		for (TentType.Box b : type.ladders(quarter)) {
			out.add(new Box(cx + b.x0(), cy + b.y0(), cz + b.z0(), cx + b.x1(), cy + b.y1(), cz + b.z1()));
		}
		return out;
	}

	/** The world box of a tent's extent at an anchor with a facing. */
	public static Box worldExtent(TentType type, BlockPos pos, int quarter) {
		TentType.Box e = type.extent(quarter);
		double cx = pos.getX() + 0.5, cy = pos.getY(), cz = pos.getZ() + 0.5;
		return new Box(cx + e.x0(), cy + e.y0(), cz + e.z0(), cx + e.x1(), cy + e.y1(), cz + e.z1());
	}

	public static synchronized void add(World world, BlockPos pos, TentType type, int quarter) {
		pos = pos.toImmutable();
		Map<BlockPos, Placed> byPos = BY_POS.computeIfAbsent(world, w -> new HashMap<>());
		Placed old = byPos.get(pos);
		if (old != null && old.type() == type && old.quarter() == quarter) {
			return; // already known (placed, then its chunk's load event)
		}
		if (old != null) {
			remove(world, pos);
		}
		// the registry's extent covers the ladders too (a ladder's foot may lean a little out of the drawn extent)
		List<Box> ladders = List.copyOf(worldLadders(type, pos, quarter));
		Box extent = worldExtent(type, pos, quarter);
		for (Box l : ladders) {
			extent = extent.union(l);
		}
		List<Box> boxes = List.copyOf(worldBoxes(type, pos, quarter));
		Placed placed = new Placed(pos, type, quarter, boxes, extent, ladders, boxes.size() > GRID_THRESHOLD ? new BoxGrid(boxes, extent) : null);
		byPos.put(pos, placed);
		if (!placed.ladders().isEmpty()) {
			ladderProps++;
		}
		Map<Long, List<Placed>> chunks = BY_WORLD.computeIfAbsent(world, w -> new HashMap<>());
		for (long key : chunksOf(placed.extent())) {
			chunks.computeIfAbsent(key, k -> new ArrayList<>()).add(placed);
		}
	}

	public static synchronized void remove(World world, BlockPos pos) {
		Map<BlockPos, Placed> byPos = BY_POS.get(world);
		if (byPos == null) {
			return;
		}
		Placed placed = byPos.remove(pos);
		if (placed == null) {
			return;
		}
		if (!placed.ladders().isEmpty()) {
			ladderProps = Math.max(0, ladderProps - 1);
		}
		Map<Long, List<Placed>> chunks = BY_WORLD.get(world);
		if (chunks != null) {
			for (long key : chunksOf(placed.extent())) {
				List<Placed> list = chunks.get(key);
				if (list != null) {
					list.remove(placed);
					if (list.isEmpty()) {
						chunks.remove(key);
					}
				}
			}
		}
	}

	public static synchronized void clear(World world) {
		BY_WORLD.remove(world);
		BY_POS.remove(world);
		recountLadders();
	}

	/** Counts the placed props with ladders again (after a world's registry is dropped). */
	private static void recountLadders() {
		int n = 0;
		for (Map<BlockPos, Placed> m : BY_POS.values()) {
			for (Placed p : m.values()) {
				n += p.ladders().isEmpty() ? 0 : 1;
			}
		}
		ladderProps = n;
	}

	/**
	 * Forgets the props anchored in a chunk that {@code keep} does not keep (null: all of them). The client calls it when one
	 * of its chunks unloads (every prop anchored there) and when a chunk loads (the props whose block entity is not in it any
	 * more): a prop removed while its chunk was out of the player's reach never leaves invisible boxes behind (1.38.0).
	 */
	public static synchronized void removeAnchoredIn(World world, ChunkPos chunk, @Nullable java.util.function.Predicate<BlockPos> keep) {
		Map<BlockPos, Placed> byPos = BY_POS.get(world);
		if (byPos == null || byPos.isEmpty()) {
			return;
		}
		List<BlockPos> gone = new ArrayList<>();
		for (BlockPos p : byPos.keySet()) {
			if ((p.getX() >> 4) == chunk.x && (p.getZ() >> 4) == chunk.z && (keep == null || !keep.test(p))) {
				gone.add(p);
			}
		}
		for (BlockPos p : gone) {
			remove(world, p);
		}
	}

	/** Client worlds, on disconnect. */
	public static synchronized void clearClientWorlds() {
		BY_WORLD.keySet().removeIf(World::isClient);
		BY_POS.keySet().removeIf(World::isClient);
		recountLadders();
	}

	@Nullable
	public static synchronized Placed at(World world, BlockPos pos) {
		Map<BlockPos, Placed> byPos = BY_POS.get(world);
		return byPos == null ? null : byPos.get(pos);
	}

	/** The tents known in a world (loaded chunks). */
	public static synchronized List<Placed> all(World world) {
		Map<BlockPos, Placed> byPos = BY_POS.get(world);
		return byPos == null ? List.of() : new ArrayList<>(byPos.values());
	}

	/**
	 * The tents whose extent touches the chunks of a box (the seat picker's reach around the eye, each frame): a walk of
	 * a few chunk entries instead of a copy of every tent of the world; an empty list when none.
	 */
	public static synchronized List<Placed> nearby(World world, Box box) {
		Map<Long, List<Placed>> chunks = BY_WORLD.get(world);
		if (chunks == null || chunks.isEmpty()) {
			return List.of();
		}
		List<Placed> near = null;
		int cx0 = ((int) Math.floor(box.minX)) >> 4, cx1 = ((int) Math.floor(box.maxX)) >> 4;
		int cz0 = ((int) Math.floor(box.minZ)) >> 4, cz1 = ((int) Math.floor(box.maxZ)) >> 4;
		for (int cx = cx0; cx <= cx1; cx++) {
			for (int cz = cz0; cz <= cz1; cz++) {
				List<Placed> list = chunks.get(ChunkPos.toLong(cx, cz));
				if (list == null) {
					continue;
				}
				if (near == null) {
					near = new ArrayList<>();
				}
				for (Placed p : list) {
					if (!near.contains(p)) {
						near.add(p);
					}
				}
			}
		}
		return near == null ? List.of() : near;
	}

	/** Any tent known in this world? (cheap: the common case of a world without tents skips everything) */
	public static synchronized boolean any(World world) {
		Map<Long, List<Placed>> chunks = BY_WORLD.get(world);
		return chunks != null && !chunks.isEmpty();
	}

	public static synchronized int count(World world) {
		Map<BlockPos, Placed> byPos = BY_POS.get(world);
		return byPos == null ? 0 : byPos.size();
	}

	/**
	 * Adds the tent boxes intersecting {@code query} to a mutable list of collision shapes.
	 *
	 * @return true if something was added
	 */
	public static boolean append(List<VoxelShape> out, @Nullable Entity entity, Box query, World world) {
		if (entity instanceof ShipEntity) {
			return false;
		}
		List<Placed> near;
		synchronized (TentCollisions.class) {
			Map<Long, List<Placed>> chunks = BY_WORLD.get(world);
			if (chunks == null || chunks.isEmpty()) {
				return false;
			}
			near = null;
			int cx0 = ((int) Math.floor(query.minX)) >> 4, cx1 = ((int) Math.floor(query.maxX)) >> 4;
			int cz0 = ((int) Math.floor(query.minZ)) >> 4, cz1 = ((int) Math.floor(query.maxZ)) >> 4;
			for (int cx = cx0; cx <= cx1; cx++) {
				for (int cz = cz0; cz <= cz1; cz++) {
					List<Placed> list = chunks.get(ChunkPos.toLong(cx, cz));
					if (list != null) {
						if (near == null) {
							near = new ArrayList<>();
						}
						for (Placed p : list) {
							if (!near.contains(p)) {
								near.add(p);
							}
						}
					}
				}
			}
		}
		if (near == null) {
			return false;
		}
		int before = out.size();
		for (Placed p : near) {
			if (!p.extent().intersects(query)) {
				continue;
			}
			List<Box> boxes = p.boxes();
			p.anyNear(query, k -> {
				Box b = boxes.get(k);
				if (b.intersects(query)) {
					out.add(VoxelShapes.cuboid(b));
				}
				return false;
			});
		}
		return out.size() > before;
	}

	/**
	 * Is this entity inside a ladder box of a placed prop (1.37.0)? Its bounding box touching the ladder's, a hair's breadth
	 * around (pressed against the back rest counts). The {@code LivingEntity#isClimbing} mixin's question: the same answer on
	 * the client (which predicts the climb) and on the server. A walk of the chunk entries under the entity, nothing when no
	 * prop of the world has a ladder.
	 */
	public static boolean onLadder(Entity e) {
		if (ladderProps == 0 || e instanceof ShipEntity || e.hasVehicle()) {
			return false;
		}
		Box box = e.getBoundingBox().expand(0.02);
		return touches(e.getEntityWorld(), box, true, false);
	}

	/**
	 * Does something of a placed prop hold this player up (1.37.0)? A collision box (a bridge's or a platform's floor) or a
	 * ladder just under or round its feet, the zone vanilla's anti-flight check looks at for blocks: the server must not take
	 * a player standing on a lookout platform, or holding its ladder, for a flying one.
	 */
	public static boolean supports(Entity e) {
		Box box = e.getBoundingBox().expand(0.0625).stretch(0, -0.55, 0);
		return touches(e.getEntityWorld(), box, true, true);
	}

	/** Does the box touch a ladder box ({@code ladders}) or a solid box ({@code solids}) of a placed prop? No allocation. */
	private static synchronized boolean touches(World world, Box box, boolean ladders, boolean solids) {
		Map<Long, List<Placed>> chunks = BY_WORLD.get(world);
		if (chunks == null || chunks.isEmpty()) {
			return false;
		}
		int cx0 = ((int) Math.floor(box.minX)) >> 4, cx1 = ((int) Math.floor(box.maxX)) >> 4;
		int cz0 = ((int) Math.floor(box.minZ)) >> 4, cz1 = ((int) Math.floor(box.maxZ)) >> 4;
		for (int cx = cx0; cx <= cx1; cx++) {
			for (int cz = cz0; cz <= cz1; cz++) {
				List<Placed> list = chunks.get(ChunkPos.toLong(cx, cz));
				if (list == null) {
					continue;
				}
				for (int i = 0; i < list.size(); i++) {
					Placed p = list.get(i);
					if (!p.extent().intersects(box)) {
						continue;
					}
					if (ladders) {
						for (int k = 0; k < p.ladders().size(); k++) {
							if (p.ladders().get(k).intersects(box)) {
								return true;
							}
						}
					}
					if (solids) {
						List<Box> boxes = p.boxes();
						if (p.anyNear(box, k -> boxes.get(k).intersects(box))) {
							return true;
						}
					}
				}
			}
		}
		return false;
	}

	private static List<Long> chunksOf(Box extent) {
		List<Long> keys = new ArrayList<>();
		int cx0 = ((int) Math.floor(extent.minX)) >> 4, cx1 = ((int) Math.floor(extent.maxX)) >> 4;
		int cz0 = ((int) Math.floor(extent.minZ)) >> 4, cz1 = ((int) Math.floor(extent.maxZ)) >> 4;
		for (int cx = cx0; cx <= cx1; cx++) {
			for (int cz = cz0; cz <= cz1; cz++) {
				keys.add(ChunkPos.toLong(cx, cz));
			}
		}
		return keys;
	}
}
