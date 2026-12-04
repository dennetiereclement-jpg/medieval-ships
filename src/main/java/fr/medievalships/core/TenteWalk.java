package fr.medievalships.core;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.List;

/**
 * The walk simulation of a war tent (1.41.0): can a player (0.6 wide, 1.8 high) come in from outside and reach every bed,
 * seat, NPC spot and anvil, and move about inside (around the table, between the beds)? Pure geometry on the descriptor's
 * collision boxes (facing south), unit tested and run by the in-game test on every tent present.
 *
 * <p>The floor of the extent, plus a ring of {@link #RING} blocks around it, is cut in cells of {@link #CELL}; a cell is
 * free when a player standing on it touches no collision box that he could not step over (a box whose top is at most
 * {@link #STEP} is walked on, one whose bottom is above {@link #HEAD} passes over the head). The free cells reached from the
 * ring outside (4 neighbours) are the walkable area. A bed, a seat or an anvil is reached when a walkable cell lies within
 * {@link #REACH} blocks of it horizontally (its box for an anvil); a NPC spot when its own cell is walkable or one within
 * half a block.
 */
public final class TenteWalk {
	public static final double CELL = 0.1, RING = 1.5, HALF = 0.3, STEP = 0.6, HEAD = 1.8, REACH = 1.6;

	/** What the walk found. */
	public record Result(int freeInside, int reachedInside, List<String> unreached, double straightX, double straightDepth) {
		/** The share of the free cells inside the extent that are reached from outside (1 when there is no free cell). */
		public double reachedShare() {
			return freeInside == 0 ? 1.0 : (double) reachedInside / freeInside;
		}

		/** Every bed, seat, NPC spot and anvil reached, and most of the inside (at least {@code share}) walkable. */
		public boolean ok(double share) {
			return unreached.isEmpty() && reachedShare() >= share;
		}
	}

	private TenteWalk() {
	}

	/** Walks a tent facing south: its collision boxes and its functional parts. */
	public static Result walk(TentType type, TenteSpec spec) {
		List<TentType.Box> boxes = type.colliders(TentType.SOUTH);
		List<TentType.Box> obstacles = new ArrayList<>();
		for (TentType.Box b : boxes) {
			if (b.y1() > STEP && b.y0() < HEAD) {
				obstacles.add(b);
			}
		}
		TentType.Box e = type.extent(TentType.SOUTH);
		double x0 = e.x0() - RING, z0 = e.z0() - RING, x1 = e.x1() + RING, z1 = e.z1() + RING;
		int nx = (int) Math.ceil((x1 - x0) / CELL), nz = (int) Math.ceil((z1 - z0) / CELL);
		boolean[] free = new boolean[nx * nz];
		for (int iz = 0; iz < nz; iz++) {
			double cz = z0 + (iz + 0.5) * CELL;
			for (int ix = 0; ix < nx; ix++) {
				double cx = x0 + (ix + 0.5) * CELL;
				boolean f = true;
				for (TentType.Box b : obstacles) {
					if (b.x1() > cx - HALF && b.x0() < cx + HALF && b.z1() > cz - HALF && b.z0() < cz + HALF) {
						f = false;
						break;
					}
				}
				free[iz * nx + ix] = f;
			}
		}
		boolean[] reached = new boolean[nx * nz];
		ArrayDeque<Integer> queue = new ArrayDeque<>();
		for (int iz = 0; iz < nz; iz++) {
			for (int ix = 0; ix < nx; ix++) {
				double cx = x0 + (ix + 0.5) * CELL, cz = z0 + (iz + 0.5) * CELL;
				boolean outside = cx < e.x0() || cx > e.x1() || cz < e.z0() || cz > e.z1();
				int i = iz * nx + ix;
				if (outside && free[i]) {
					reached[i] = true;
					queue.add(i);
				}
			}
		}
		while (!queue.isEmpty()) {
			int i = queue.poll();
			int ix = i % nx, iz = i / nx;
			int[] nb = {ix > 0 ? i - 1 : -1, ix < nx - 1 ? i + 1 : -1, iz > 0 ? i - nx : -1, iz < nz - 1 ? i + nx : -1};
			for (int j : nb) {
				if (j >= 0 && free[j] && !reached[j]) {
					reached[j] = true;
					queue.add(j);
				}
			}
		}
		int freeInside = 0, reachedInside = 0;
		for (int iz = 0; iz < nz; iz++) {
			for (int ix = 0; ix < nx; ix++) {
				double cx = x0 + (ix + 0.5) * CELL, cz = z0 + (iz + 0.5) * CELL;
				if (cx < e.x0() || cx > e.x1() || cz < e.z0() || cz > e.z1()) {
					continue;
				}
				int i = iz * nx + ix;
				freeInside += free[i] ? 1 : 0;
				reachedInside += reached[i] ? 1 : 0;
			}
		}
		Grid g = new Grid(x0, z0, nx, nz, reached);
		List<String> unreached = new ArrayList<>();
		List<TenteSpec.Bed> beds = spec.beds();
		for (int k = 0; k < beds.size(); k++) {
			if (!g.near(beds.get(k).x(), beds.get(k).z(), REACH)) {
				unreached.add("lit " + k);
			}
		}
		List<TentType.Seat> seats = type.seats(TentType.SOUTH);
		for (int k = 0; k < seats.size(); k++) {
			if (!g.near(seats.get(k).x(), seats.get(k).z(), REACH)) {
				unreached.add("siège " + k);
			}
		}
		List<TenteSpec.Npc> npcs = spec.npcs();
		for (int k = 0; k < npcs.size(); k++) {
			if (!g.near(npcs.get(k).x(), npcs.get(k).z(), 0.5)) {
				unreached.add("PNJ " + k + (npcs.get(k).role().isEmpty() ? "" : " (" + npcs.get(k).role() + ")"));
			}
		}
		List<TentType.Box> anvils = spec.anvils();
		for (int k = 0; k < anvils.size(); k++) {
			TentType.Box b = anvils.get(k);
			if (!g.nearBox(b, REACH)) {
				unreached.add("enclume " + k);
			}
		}
		// the straight way in from the front (+z): the column whose free run from outside goes deepest
		double bestX = Double.NaN, bestDepth = 0;
		for (int ix = 0; ix < nx; ix++) {
			double cx = x0 + (ix + 0.5) * CELL;
			if (cx - HALF < e.x0() + 0.2 || cx + HALF > e.x1() - 0.2) {
				continue;
			}
			double depth = 0;
			for (int iz = nz - 1; iz >= 0; iz--) {
				if (!free[iz * nx + ix]) {
					break;
				}
				double cz = z0 + (iz + 0.5) * CELL;
				depth = Math.max(0, e.z1() - cz);
			}
			double centred = Math.abs(cx - (e.x0() + e.x1()) / 2);
			if (depth > bestDepth + 1e-6 || Math.abs(depth - bestDepth) <= 1e-6 && !Double.isNaN(bestX) && centred < Math.abs(bestX - (e.x0() + e.x1()) / 2)) {
				bestDepth = depth;
				bestX = cx;
			}
		}
		return new Result(freeInside, reachedInside, List.copyOf(unreached), bestX, bestDepth);
	}

	private record Grid(double x0, double z0, int nx, int nz, boolean[] reached) {
		boolean near(double x, double z, double r) {
			return nearBox(new TentType.Box(x, 0, z, x, 1, z), r);
		}

		boolean nearBox(TentType.Box b, double r) {
			int ix0 = Math.max(0, (int) Math.floor((b.x0() - r - x0) / CELL)), ix1 = Math.min(nx - 1, (int) Math.floor((b.x1() + r - x0) / CELL));
			int iz0 = Math.max(0, (int) Math.floor((b.z0() - r - z0) / CELL)), iz1 = Math.min(nz - 1, (int) Math.floor((b.z1() + r - z0) / CELL));
			for (int iz = iz0; iz <= iz1; iz++) {
				for (int ix = ix0; ix <= ix1; ix++) {
					if (!reached[iz * nx + ix]) {
						continue;
					}
					double cx = x0 + (ix + 0.5) * CELL, cz = z0 + (iz + 0.5) * CELL;
					double dx = Math.max(0, Math.max(b.x0() - cx, cx - b.x1())), dz = Math.max(0, Math.max(b.z0() - cz, cz - b.z1()));
					if (dx * dx + dz * dz <= r * r) {
						return true;
					}
				}
			}
			return false;
		}
	}
}
