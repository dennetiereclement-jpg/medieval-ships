package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.Random;

import org.junit.jupiter.api.Test;

/**
 * 1.49.0 (team O2): the planes of the view ({@link ViewPlanes}) that skip the quads which cannot give a pixel. Against the
 * clip space computed in double precision, for views of every kind (field of view, shape, turn, tilt, roll): the planes
 * are those of the clip volume, a quad skipped lies wholly outside it (the picture cannot change), a quad well outside is
 * skipped, and a box found inside needs no test of its quads.
 */
class ViewPlanesTest {
	private static final float MARGIN = 0.25f;

	/** A camera: its clip matrix (projection times rotation, the camera at the origin) as rows, double precision. */
	private static double[][] clip(Random r) {
		double fov = Math.toRadians(30 + r.nextDouble() * 80), aspect = 1 + r.nextDouble() * 1.5, near = 0.05, far = 512;
		double f = 1 / Math.tan(fov / 2);
		double[][] p = {{f / aspect, 0, 0, 0}, {0, f, 0, 0}, {0, 0, (far + near) / (near - far), 2 * far * near / (near - far)}, {0, 0, -1, 0}};
		double yaw = r.nextDouble() * 2 * Math.PI, pitch = (r.nextDouble() - 0.5) * Math.PI * 0.95, roll = (r.nextDouble() - 0.5) * 0.3;
		double[][] v = multiply(rotZ(roll), multiply(rotX(pitch), rotY(yaw)));
		return multiply(p, v);
	}

	private static double[][] rotX(double a) {
		double c = Math.cos(a), s = Math.sin(a);
		return new double[][] {{1, 0, 0, 0}, {0, c, -s, 0}, {0, s, c, 0}, {0, 0, 0, 1}};
	}

	private static double[][] rotY(double a) {
		double c = Math.cos(a), s = Math.sin(a);
		return new double[][] {{c, 0, s, 0}, {0, 1, 0, 0}, {-s, 0, c, 0}, {0, 0, 0, 1}};
	}

	private static double[][] rotZ(double a) {
		double c = Math.cos(a), s = Math.sin(a);
		return new double[][] {{c, -s, 0, 0}, {s, c, 0, 0}, {0, 0, 1, 0}, {0, 0, 0, 1}};
	}

	private static double[][] multiply(double[][] a, double[][] b) {
		double[][] o = new double[4][4];
		for (int i = 0; i < 4; i++) {
			for (int j = 0; j < 4; j++) {
				for (int k = 0; k < 4; k++) {
					o[i][j] += a[i][k] * b[k][j];
				}
			}
		}
		return o;
	}

	private static float[] planes(double[][] m) {
		float[] out = new float[ViewPlanes.PLANES * ViewPlanes.STRIDE];
		ViewPlanes.extract(out, (float) m[0][0], (float) m[0][1], (float) m[0][2], (float) m[0][3], (float) m[1][0], (float) m[1][1], (float) m[1][2],
				(float) m[1][3], (float) m[2][0], (float) m[2][1], (float) m[2][2], (float) m[2][3], (float) m[3][0], (float) m[3][1], (float) m[3][2],
				(float) m[3][3]);
		return out;
	}

	/** The five clip-space conditions of a point (w + x, w - x, w + y, w - y, w + z: inside when all are positive). */
	private static double[] conditions(double[][] m, double x, double y, double z) {
		double[] c = new double[4];
		for (int i = 0; i < 4; i++) {
			c[i] = m[i][0] * x + m[i][1] * y + m[i][2] * z + m[i][3];
		}
		return new double[] {c[3] + c[0], c[3] - c[0], c[3] + c[1], c[3] - c[1], c[3] + c[2]};
	}

	/** Do all four corners fail one same clip condition (the quad lies wholly outside the clip volume)? */
	private static boolean clippedWhole(double[][] m, float[] q) {
		for (int k = 0; k < 5; k++) {
			boolean all = true;
			for (int v = 0; v < 4 && all; v++) {
				all = conditions(m, q[v * 3], q[v * 3 + 1], q[v * 3 + 2])[k] < 0;
			}
			if (all) {
				return true;
			}
		}
		return false;
	}

	private static float[] quad(Random r, double range, double size) {
		double cx = (r.nextDouble() - 0.5) * 2 * range, cy = (r.nextDouble() - 0.5) * 2 * range, cz = (r.nextDouble() - 0.5) * 2 * range;
		float[] q = new float[12];
		for (int i = 0; i < 12; i++) {
			q[i] = (float) ((i % 3 == 0 ? cx : i % 3 == 1 ? cy : cz) + (r.nextDouble() - 0.5) * size);
		}
		return q;
	}

	private static boolean outside(float[] pl, float[] q) {
		return ViewPlanes.outside(pl, MARGIN, q[0], q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8], q[9], q[10], q[11]);
	}

	@Test
	void thePlanesAreThoseOfTheClipVolume() {
		Random r = new Random(149);
		for (int cam = 0; cam < 200; cam++) {
			double[][] m = clip(r);
			float[] pl = planes(m);
			double[] len = new double[5];
			for (int k = 0; k < 5; k++) {
				double[] a = conditions(m, 1, 0, 0), b = conditions(m, 0, 1, 0), c = conditions(m, 0, 0, 1), o = conditions(m, 0, 0, 0);
				len[k] = Math.sqrt(Math.pow(a[k] - o[k], 2) + Math.pow(b[k] - o[k], 2) + Math.pow(c[k] - o[k], 2));
			}
			for (int i = 0; i < 200; i++) {
				double x = (r.nextDouble() - 0.5) * 400, y = (r.nextDouble() - 0.5) * 400, z = (r.nextDouble() - 0.5) * 400;
				double[] c = conditions(m, x, y, z);
				for (int k = 0; k < 5; k++) {
					double d = pl[k * 4] * x + pl[k * 4 + 1] * y + pl[k * 4 + 2] * z + pl[k * 4 + 3];
					double expected = c[k] / len[k];
					assertEquals(expected, d, 1e-3 * (1 + Math.abs(expected)), "camera " + cam + ", plane " + k);
				}
			}
		}
	}

	@Test
	void aSkippedQuadCannotGiveAPixel() {
		Random r = new Random(1490);
		int skipped = 0, kept = 0;
		for (int cam = 0; cam < 300; cam++) {
			double[][] m = clip(r);
			float[] pl = planes(m);
			for (int i = 0; i < 2000; i++) {
				float[] q = quad(r, i % 2 == 0 ? 20 : 200, i % 3 == 0 ? 0.5 : 6);
				if (outside(pl, q)) {
					skipped++;
					assertTrue(clippedWhole(m, q), "a skipped quad lies wholly outside the clip volume (camera " + cam + ")");
				} else {
					kept++;
				}
			}
		}
		assertTrue(skipped > 50000 && kept > 50000, "both kinds seen: " + skipped + " skipped, " + kept + " kept");
	}

	@Test
	void aQuadWellOutsideIsSkipped() {
		Random r = new Random(14900);
		for (int cam = 0; cam < 300; cam++) {
			double[][] m = clip(r);
			float[] pl = planes(m);
			for (int i = 0; i < 500; i++) {
				float[] q = quad(r, 100, 4);
				// all four corners further than the margin (and a rounding) outside the same plane: skipped
				for (int k = 0; k < 5; k++) {
					boolean all = true;
					for (int v = 0; v < 4 && all; v++) {
						double d = pl[k * 4] * q[v * 3] + pl[k * 4 + 1] * q[v * 3 + 1] + pl[k * 4 + 2] * q[v * 3 + 2] + pl[k * 4 + 3];
						all = d < -MARGIN - 0.01;
					}
					if (all) {
						assertTrue(outside(pl, q), "camera " + cam + ", plane " + k);
					}
				}
			}
		}
	}

	@Test
	void aBoxInsideNeedsNoTest() {
		Random r = new Random(149000);
		int inside = 0;
		for (int cam = 0; cam < 300; cam++) {
			double[][] m = clip(r);
			float[] pl = planes(m);
			for (int i = 0; i < 300; i++) {
				float[] c = quad(r, 60, 0);
				float h = 0.5f + r.nextFloat() * 8;
				float x0 = c[0] - h, y0 = c[1] - h, z0 = c[2] - h, x1 = c[0] + h, y1 = c[1] + h, z1 = c[2] + h;
				if (!ViewPlanes.inside(pl, MARGIN, x0, y0, z0, x1, y1, z1)) {
					continue;
				}
				inside++;
				for (int j = 0; j < 20; j++) {
					float[] q = new float[12];
					for (int v = 0; v < 4; v++) {
						q[v * 3] = x0 + r.nextFloat() * (x1 - x0);
						q[v * 3 + 1] = y0 + r.nextFloat() * (y1 - y0);
						q[v * 3 + 2] = z0 + r.nextFloat() * (z1 - z0);
					}
					assertFalse(outside(pl, q), "a quad within a box inside the view is never skipped");
				}
			}
		}
		assertTrue(inside > 1000, "boxes inside seen: " + inside);
	}

	@Test
	void aBoxOutsideHoldsOnlyQuadsThatWouldBeSkipped() {
		Random r = new Random(1490000);
		int outsideBoxes = 0;
		for (int cam = 0; cam < 300; cam++) {
			double[][] m = clip(r);
			float[] pl = planes(m);
			for (int i = 0; i < 300; i++) {
				float[] c = quad(r, 60, 0);
				float h = 0.5f + r.nextFloat() * 8;
				float x0 = c[0] - h, y0 = c[1] - h, z0 = c[2] - h, x1 = c[0] + h, y1 = c[1] + h, z1 = c[2] + h;
				if (!ViewPlanes.outsideBox(pl, MARGIN, x0, y0, z0, x1, y1, z1)) {
					continue;
				}
				outsideBoxes++;
				for (int j = 0; j < 20; j++) {
					float[] q = new float[12];
					for (int v = 0; v < 4; v++) {
						q[v * 3] = x0 + r.nextFloat() * (x1 - x0);
						q[v * 3 + 1] = y0 + r.nextFloat() * (y1 - y0);
						q[v * 3 + 2] = z0 + r.nextFloat() * (z1 - z0);
					}
					assertTrue(outside(pl, q), "a quad within a box out of the view is skipped by its own test too");
					assertTrue(clippedWhole(m, q), "and clipped whole");
				}
			}
		}
		assertTrue(outsideBoxes > 1000, "boxes out of view seen: " + outsideBoxes);
	}

	@Test
	void theQuadsOfABoxNeedOnlyThePlanesThatCutIt() {
		Random r = new Random(14900000);
		int skipped = 0, partial = 0;
		for (int cam = 0; cam < 300; cam++) {
			double[][] m = clip(r);
			float[] pl = planes(m);
			for (int i = 0; i < 300; i++) {
				float[] c = quad(r, 40, 0);
				float h = 0.5f + r.nextFloat() * 8;
				float x0 = c[0] - h, y0 = c[1] - h, z0 = c[2] - h, x1 = c[0] + h, y1 = c[1] + h, z1 = c[2] + h;
				int mask = ViewPlanes.cutMask(pl, MARGIN, x0, y0, z0, x1, y1, z1);
				boolean out = ViewPlanes.outsideBox(pl, MARGIN, x0, y0, z0, x1, y1, z1);
				assertEquals(mask == 0, ViewPlanes.inside(pl, MARGIN, x0, y0, z0, x1, y1, z1));
				assertEquals(out ? -1 : mask, ViewPlanes.classify(pl, MARGIN, x0, y0, z0, x1, y1, z1), "classify: outsideBox, then cutMask");
				if (mask != 0 && mask != ViewPlanes.ALL) {
					partial++;
				}
				for (int j = 0; j < 20; j++) {
					float[] q = new float[12];
					for (int v = 0; v < 4; v++) {
						q[v * 3] = x0 + r.nextFloat() * (x1 - x0);
						q[v * 3 + 1] = y0 + r.nextFloat() * (y1 - y0);
						q[v * 3 + 2] = z0 + r.nextFloat() * (z1 - z0);
					}
					boolean all = outside(pl, q);
					boolean some = ViewPlanes.outside(pl, mask, MARGIN, q[0], q[1], q[2], q[3], q[4], q[5], q[6], q[7], q[8], q[9], q[10], q[11]);
					assertEquals(all, some, "a quad within the box: the planes that cut it give the same answer as all five (camera " + cam + ")");
					if (all) {
						skipped++;
					}
				}
			}
		}
		assertTrue(skipped > 10000 && partial > 10000, "quads skipped: " + skipped + ", boxes cut by some planes only: " + partial);
	}

	@Test
	void aDegenerateMatrixCullsNothing() {
		float[] pl = new float[ViewPlanes.PLANES * ViewPlanes.STRIDE];
		ViewPlanes.extract(pl, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0);
		Random r = new Random(1);
		for (int i = 0; i < 1000; i++) {
			assertFalse(outside(pl, quad(r, 1000, 10)));
		}
		assertTrue(ViewPlanes.inside(pl, MARGIN, -1e6f, -1e6f, -1e6f, 1e6f, 1e6f, 1e6f));
		assertFalse(ViewPlanes.outsideBox(pl, MARGIN, 1e5f, 1e5f, 1e5f, 1e6f, 1e6f, 1e6f));
	}
}
