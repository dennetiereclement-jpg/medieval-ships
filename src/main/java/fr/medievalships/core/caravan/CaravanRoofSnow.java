package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.List;

/**
 * Where the snow lies on a caravan (1.46.0, team C, pure logic): on the tops of the descriptor's boxes that the sky sees
 * (the roof, the luggage on it), never on the model itself. The boxes above the chassis ({@value #MIN_ROOF} blocks and up)
 * are laid on a grid of {@value #CELL} block cells; each cell takes the highest box top over its centre, cut to that box's
 * edges (the snow never hangs past an edge). Its thickness grows with the snow's level ({@link CaravanWeather#snow}), up to
 * {@value #MAX_PX} pixels, unevenly: a little noise per cell, some cells bare at first, thinner at the edges.
 */
public final class CaravanRoofSnow {
	/** The grid's cell (blocks), the lowest box top that holds snow (blocks), the thickest snow (pixels). */
	public static final double CELL = 0.25, MIN_ROOF = 1.5, MAX_PX = 2.0;
	/** The thinnest snow drawn (pixels): a cell either has none or at least this. */
	public static final double MIN_PX = 0.3;

	/** The cells of a body: their rectangles (local x, z), the box top under them, their noise, and their neighbours. */
	public static final class Layout {
		public final int cells;
		public final float[] x0, z0, x1, z1, top;
		/** Per cell: how thick it gets (0..1) and the snow level at which it starts. */
		final float[] depth, start;
		/** Per cell: the neighbouring cell towards -x, +x, -z, +z (-1: none). */
		public final int[] west, east, north, south;
		/** Per cell: on an edge (a side with no neighbour, or a lower one): thinner. */
		final boolean[] edge;

		Layout(int n) {
			cells = n;
			x0 = new float[n];
			z0 = new float[n];
			x1 = new float[n];
			z1 = new float[n];
			top = new float[n];
			depth = new float[n];
			start = new float[n];
			west = new int[n];
			east = new int[n];
			north = new int[n];
			south = new int[n];
			edge = new boolean[n];
		}

		/** The snow's thickness on each cell (blocks) at a level (0..1), into {@code out} (at least {@link #cells} long). */
		public void thickness(double level, float[] out) {
			for (int i = 0; i < cells; i++) {
				out[i] = (float) CaravanRoofSnow.thickness(level, depth[i], start[i], edge[i]);
			}
		}
	}

	private CaravanRoofSnow() {
	}

	/** The cells of collision boxes {@code {x1, y1, z1, x2, y2, z2}} (local); none when no box is high enough. */
	public static Layout layout(List<double[]> boxes) {
		List<double[]> high = new ArrayList<>();
		double minX = Double.MAX_VALUE, minZ = Double.MAX_VALUE, maxX = -Double.MAX_VALUE, maxZ = -Double.MAX_VALUE;
		for (double[] b : boxes == null ? List.<double[]>of() : boxes) {
			if (b == null || b.length < 6) {
				continue;
			}
			double[] n = {Math.min(b[0], b[3]), Math.min(b[1], b[4]), Math.min(b[2], b[5]), Math.max(b[0], b[3]), Math.max(b[1], b[4]),
					Math.max(b[2], b[5])};
			high.add(n);
			if (n[4] >= MIN_ROOF) {
				minX = Math.min(minX, n[0]);
				maxX = Math.max(maxX, n[3]);
				minZ = Math.min(minZ, n[2]);
				maxZ = Math.max(maxZ, n[5]);
			}
		}
		if (minX > maxX) {
			return new Layout(0);
		}
		int nx = Math.max(1, (int) Math.ceil((maxX - minX) / CELL - 1e-6)), nz = Math.max(1, (int) Math.ceil((maxZ - minZ) / CELL - 1e-6));
		int[] at = new int[nx * nz];
		double[][] found = new double[nx * nz][];
		int count = 0;
		for (int i = 0; i < nx; i++) {
			for (int j = 0; j < nz; j++) {
				double cx = minX + (i + 0.5) * CELL, cz = minZ + (j + 0.5) * CELL;
				double[] best = null;
				for (double[] b : high) {
					if (cx >= b[0] && cx <= b[3] && cz >= b[2] && cz <= b[5] && (best == null || b[4] > best[4])) {
						best = b;
					}
				}
				if (best != null && best[4] >= MIN_ROOF) {
					found[i * nz + j] = best;
					at[i * nz + j] = count++;
				} else {
					at[i * nz + j] = -1;
				}
			}
		}
		Layout l = new Layout(count);
		for (int i = 0; i < nx; i++) {
			for (int j = 0; j < nz; j++) {
				int c = at[i * nz + j];
				if (c < 0) {
					continue;
				}
				double[] b = found[i * nz + j];
				l.x0[c] = (float) Math.max(minX + i * CELL, b[0]);
				l.x1[c] = (float) Math.min(minX + (i + 1) * CELL, b[3]);
				l.z0[c] = (float) Math.max(minZ + j * CELL, b[2]);
				l.z1[c] = (float) Math.min(minZ + (j + 1) * CELL, b[5]);
				l.top[c] = (float) b[4];
				double n1 = noise(i, j, 1), n2 = noise(i, j, 2);
				l.depth[c] = (float) (0.55 + 0.45 * n1);
				l.start[c] = (float) (0.45 * n2);
				l.west[c] = i > 0 ? at[(i - 1) * nz + j] : -1;
				l.east[c] = i < nx - 1 ? at[(i + 1) * nz + j] : -1;
				l.north[c] = j > 0 ? at[i * nz + j - 1] : -1;
				l.south[c] = j < nz - 1 ? at[i * nz + j + 1] : -1;
			}
		}
		for (int c = 0; c < count; c++) {
			l.edge[c] = lowerOrNone(l, c, l.west[c]) || lowerOrNone(l, c, l.east[c]) || lowerOrNone(l, c, l.north[c]) || lowerOrNone(l, c, l.south[c]);
		}
		return l;
	}

	private static boolean lowerOrNone(Layout l, int c, int n) {
		return n < 0 || l.top[n] < l.top[c] - 0.05f;
	}

	/**
	 * A cell's snow (blocks) at a level (0..1): none until its start, then up to {@value #MAX_PX} px times its depth (thinner
	 * on an edge), never thinner than {@value #MIN_PX} px once there.
	 */
	static double thickness(double level, double depth, double start, boolean edge) {
		if (!(level > start) || level <= 0) {
			return 0;
		}
		double k = Math.min(1, (level - start) / Math.max(1e-6, 1 - start));
		double px = MAX_PX * k * depth * (edge ? 0.7 : 1);
		return Math.max(MIN_PX, Math.min(MAX_PX, px)) / 16.0;
	}

	/** A number in [0, 1) for a cell (the same for everybody). */
	static double noise(int i, int j, int salt) {
		long h = i * 73856093L ^ j * 19349663L ^ salt * 83492791L;
		h ^= h >>> 13;
		h *= 0x5DEECE66DL;
		h ^= h >>> 17;
		return (h & 0xFFFF) / 65536.0;
	}
}
