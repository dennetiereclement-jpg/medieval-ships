package fr.medievalships.client.model;

/**
 * 1.49.0 (team O2): the planes of a view, for the quads that cannot give a pixel. Pure arithmetic (no game class, tested
 * by {@code ViewPlanesTest}): the left, right, bottom, top and near planes of a clip matrix (projection times view), each
 * {a, b, c, d} with (a, b, c) the unit normal pointing inwards, so that {@code a x + b y + c z + d} is the distance of a
 * point inside the plane (blocks, in the space the matrix takes). No far plane: fewer planes never cull more. A quad
 * whose four corners all lie further than a margin outside one of these planes lies wholly outside the view (a convex
 * volume): the graphics card would clip it whole, so it is not written at all and the picture stays the same.
 */
public final class ViewPlanes {
	/** Floats per plane, planes. */
	public static final int STRIDE = 4, PLANES = 5;
	/** Every plane (bit i: plane i), as {@link #cutMask} gives them for a box that each of them cuts. */
	public static final int ALL = (1 << PLANES) - 1;

	private ViewPlanes() {
	}

	/**
	 * Fills {@code out} (20 floats) from a clip matrix given by its rows: row r is (rX, rY, rZ, rW) such that clip.r =
	 * rX x + rY y + rZ z + rW. The planes of Gribb and Hartmann: w + x, w - x, w + y, w - y, w + z (OpenGL's depth of -w
	 * to w; with a depth of 0 to w the near plane taken is looser, never tighter). A degenerate plane culls nothing.
	 */
	public static void extract(float[] out, float x0, float y0, float z0, float w0, float x1, float y1, float z1, float w1, float x2, float y2, float z2,
			float w2, float x3, float y3, float z3, float w3) {
		set(out, 0, x3 + x0, y3 + y0, z3 + z0, w3 + w0);
		set(out, 1, x3 - x0, y3 - y0, z3 - z0, w3 - w0);
		set(out, 2, x3 + x1, y3 + y1, z3 + z1, w3 + w1);
		set(out, 3, x3 - x1, y3 - y1, z3 - z1, w3 - w1);
		set(out, 4, x3 + x2, y3 + y2, z3 + z2, w3 + w2);
	}

	private static void set(float[] out, int i, float a, float b, float c, float d) {
		float len = (float) Math.sqrt(a * a + b * b + c * c);
		int o = i * STRIDE;
		if (!(len > 1e-12f)) {
			out[o] = out[o + 1] = out[o + 2] = 0f;
			out[o + 3] = Float.MAX_VALUE;
			return;
		}
		out[o] = a / len;
		out[o + 1] = b / len;
		out[o + 2] = c / len;
		out[o + 3] = d / len;
	}

	/** Are the four corners all further than {@code margin} outside one of the planes? Then the quad cannot give a pixel. */
	public static boolean outside(float[] pl, float margin, float x0, float y0, float z0, float x1, float y1, float z1, float x2, float y2, float z2,
			float x3, float y3, float z3) {
		return outside(pl, ALL, margin, x0, y0, z0, x1, y1, z1, x2, y2, z2, x3, y3, z3);
	}

	/**
	 * {@link #outside} against the planes of {@code planes} only (bit i: plane i): those that cut the box of the quad's
	 * cell ({@link #cutMask}). The box lies inside the others by more than {@code -margin}, its quads too, so no other plane
	 * could skip them: the same answer for the quads of that box (the same expressions per plane), fewer products.
	 */
	public static boolean outside(float[] pl, int planes, float margin, float x0, float y0, float z0, float x1, float y1, float z1, float x2, float y2,
			float z2, float x3, float y3, float z3) {
		for (int bits = planes; bits != 0; bits &= bits - 1) {
			int i = Integer.numberOfTrailingZeros(bits) * STRIDE;
			float a = pl[i], b = pl[i + 1], c = pl[i + 2], e = pl[i + 3] + margin;
			if (a * x0 + b * y0 + c * z0 + e < 0f && a * x1 + b * y1 + c * z1 + e < 0f && a * x2 + b * y2 + c * z2 + e < 0f
					&& a * x3 + b * y3 + c * z3 + e < 0f) {
				return true;
			}
		}
		return false;
	}

	/**
	 * The planes of {@code planes} that one corner of a quad lies further than {@code margin} outside (the same expression
	 * as {@link #outside} for its first corner): only these can skip the quad, which needs no other test when there are
	 * none (most quads: one corner in place of four).
	 */
	public static int outsidePlanes(float[] pl, int planes, float margin, float x, float y, float z) {
		int out = 0;
		for (int bits = planes; bits != 0; bits &= bits - 1) {
			int k = Integer.numberOfTrailingZeros(bits), i = k * STRIDE;
			float a = pl[i], b = pl[i + 1], c = pl[i + 2], e = pl[i + 3] + margin;
			if (a * x + b * y + c * z + e < 0f) {
				out |= 1 << k;
			}
		}
		return out;
	}

	/**
	 * Is an axis-aligned box (in the planes' space) further than {@code margin} outside one of the planes at all its
	 * corners? Then every quad within it would be skipped by {@link #outside}: none needs a test.
	 */
	public static boolean outsideBox(float[] pl, float margin, float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
		for (int i = 0; i < PLANES * STRIDE; i += STRIDE) {
			float a = pl[i], b = pl[i + 1], c = pl[i + 2];
			// the corner of the box furthest towards the inside of this plane
			if (a * (a < 0 ? minX : maxX) + b * (b < 0 ? minY : maxY) + c * (c < 0 ? minZ : maxZ) + pl[i + 3] + margin < 0f) {
				return true;
			}
		}
		return false;
	}

	/**
	 * Is an axis-aligned box (in the planes' space) inside every plane by more than {@code -margin} at all its corners? Then
	 * none of the quads within it can be skipped by {@link #outside}: they need no test.
	 */
	public static boolean inside(float[] pl, float margin, float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
		return cutMask(pl, margin, minX, minY, minZ, maxX, maxY, maxZ) == 0;
	}

	/**
	 * The planes that an axis-aligned box (in the planes' space) is not inside by more than {@code -margin} at all its
	 * corners (bit i: plane i): those its quads are tested against ({@link #outside(float[], int, float, float, float,
	 * float, float, float, float, float, float, float, float, float, float)}); 0 when it is {@link #inside}.
	 */
	public static int cutMask(float[] pl, float margin, float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
		int mask = 0;
		for (int k = 0; k < PLANES; k++) {
			int i = k * STRIDE;
			float a = pl[i], b = pl[i + 1], c = pl[i + 2];
			// the corner of the box furthest towards the outside of this plane
			if (a * (a < 0 ? maxX : minX) + b * (b < 0 ? maxY : minY) + c * (c < 0 ? maxZ : minZ) + pl[i + 3] + margin < 0f) {
				mask |= 1 << k;
			}
		}
		return mask;
	}

	/**
	 * A box seen at once by {@link #outsideBox} and {@link #cutMask} (the same expressions): -1 when it lies out of the
	 * view (none of its quads can give a pixel), else the planes its quads are tested against (0: none).
	 */
	public static int classify(float[] pl, float margin, float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
		int mask = 0;
		for (int k = 0; k < PLANES; k++) {
			int i = k * STRIDE;
			float a = pl[i], b = pl[i + 1], c = pl[i + 2];
			if (a * (a < 0 ? minX : maxX) + b * (b < 0 ? minY : maxY) + c * (c < 0 ? minZ : maxZ) + pl[i + 3] + margin < 0f) {
				return -1;
			}
			if (a * (a < 0 ? maxX : minX) + b * (b < 0 ? maxY : minY) + c * (c < 0 ? maxZ : minZ) + pl[i + 3] + margin < 0f) {
				mask |= 1 << k;
			}
		}
		return mask;
	}
}
