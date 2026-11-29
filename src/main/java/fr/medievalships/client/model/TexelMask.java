package fr.medievalships.client.model;

/**
 * The texels of a texture that are "on" (1.35.0: those of a ghost ship's glow mask with some alpha), with a summed-area
 * table, so that whether a face's uv rectangle covers any of them is answered in constant time. As a
 * {@link BbModel.FaceFilter} it keeps the faces of one texture that show at least one texel that is on: the emissive pass
 * then draws only what can shine. Pure Java (the client reads the image, the tests too).
 */
public final class TexelMask implements BbModel.FaceFilter {
	private final int width;
	private final int height;
	private final int texture;
	/** (width + 1) x (height + 1): sum[y][x] = texels on in [0, x) x [0, y). */
	private final int[] sum;

	/**
	 * @param on      row major, {@code width * height}: is texel (x, y) on
	 * @param texture the model's texture index the mask is for (faces of other textures are not kept)
	 */
	public TexelMask(int width, int height, boolean[] on, int texture) {
		if (width <= 0 || height <= 0 || on.length != width * height) {
			throw new IllegalArgumentException("mask " + width + " x " + height + " with " + on.length + " texels");
		}
		this.width = width;
		this.height = height;
		this.texture = texture;
		sum = new int[(width + 1) * (height + 1)];
		for (int y = 0; y < height; y++) {
			int row = 0;
			for (int x = 0; x < width; x++) {
				row += on[y * width + x] ? 1 : 0;
				sum[(y + 1) * (width + 1) + x + 1] = sum[y * (width + 1) + x + 1] + row;
			}
		}
	}

	/** The texels of {@code argb} (row major, ARGB as Minecraft's images give them) whose alpha is above {@code minAlpha}. */
	public static TexelMask fromAlpha(int width, int height, int[] argb, int minAlpha, int texture) {
		boolean[] on = new boolean[width * height];
		for (int i = 0; i < on.length; i++) {
			on[i] = (argb[i] >>> 24) > minAlpha;
		}
		return new TexelMask(width, height, on, texture);
	}

	public int width() {
		return width;
	}

	public int height() {
		return height;
	}

	/** Number of texels on. */
	public int count() {
		return sum[sum.length - 1];
	}

	/** Texels on in [x0, x1) x [y0, y1) (clamped to the image). */
	public int count(int x0, int y0, int x1, int y1) {
		x0 = Math.max(0, Math.min(width, x0));
		x1 = Math.max(0, Math.min(width, x1));
		y0 = Math.max(0, Math.min(height, y0));
		y1 = Math.max(0, Math.min(height, y1));
		if (x1 <= x0 || y1 <= y0) {
			return 0;
		}
		int w = width + 1;
		return sum[y1 * w + x1] - sum[y0 * w + x1] - sum[y1 * w + x0] + sum[y0 * w + x0];
	}

	/**
	 * Does the uv rectangle (normalised, smallest corner first) cover a texel that is on? A rectangle of no width or no
	 * height (a face mapped on a line of texels) tests the texels it lies on.
	 */
	public boolean any(float u0, float v0, float u1, float v1) {
		int x0 = (int) Math.floor(u0 * width + 1e-3f), x1 = (int) Math.ceil(u1 * width - 1e-3f);
		int y0 = (int) Math.floor(v0 * height + 1e-3f), y1 = (int) Math.ceil(v1 * height - 1e-3f);
		if (x1 <= x0) {
			x1 = x0 + 1;
		}
		if (y1 <= y0) {
			y1 = y0 + 1;
		}
		return count(x0, y0, x1, y1) > 0;
	}

	@Override
	public boolean keep(int texture, float u0, float v0, float u1, float v1) {
		return texture == this.texture && any(u0, v0, u1, v1);
	}
}
