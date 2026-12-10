package fr.medievalships.client.model;

/**
 * 1.49.0 (team O1): the float arrays already seen while a model is read, by value, bit for bit
 * ({@link Float#floatToRawIntBits}): an array with the same values as one already seen gets that one, so that the faces
 * with the same uv or the same normal share one array ({@link BbModel}). An open-addressing table of the arrays
 * themselves: nothing is allocated per lookup, only when the table grows. Not thread-safe (one per model read).
 */
final class FloatArrayPool {
	private float[][] table = new float[1 << 12][];
	private int size;

	/** The array already seen with these very values, or this one (kept for the next ones). */
	float[] intern(float[] a) {
		int mask = table.length - 1;
		int i = hash(a) & mask;
		for (float[] e; (e = table[i]) != null; i = (i + 1) & mask) {
			if (same(e, a)) {
				return e;
			}
		}
		table[i] = a;
		if (++size * 2 > table.length) {
			grow();
		}
		return a;
	}

	int size() {
		return size;
	}

	private static int hash(float[] a) {
		int h = a.length;
		for (float f : a) {
			h = h * 0x9E3779B1 + Float.floatToRawIntBits(f);
		}
		return h ^ (h >>> 15);
	}

	private static boolean same(float[] x, float[] y) {
		if (x.length != y.length) {
			return false;
		}
		for (int i = 0; i < x.length; i++) {
			if (Float.floatToRawIntBits(x[i]) != Float.floatToRawIntBits(y[i])) {
				return false;
			}
		}
		return true;
	}

	private void grow() {
		float[][] old = table;
		table = new float[old.length * 2][];
		int mask = table.length - 1;
		for (float[] e : old) {
			if (e != null) {
				int i = hash(e) & mask;
				while (table[i] != null) {
					i = (i + 1) & mask;
				}
				table[i] = e;
			}
		}
	}
}
