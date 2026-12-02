package fr.medievalships.core;

import java.nio.charset.StandardCharsets;
import java.util.List;

/**
 * The textures of the wrecks (1.38.0), computed when they are first drawn from the ship's own textures (the jar carries no
 * second copy): a deterministic transformation of each texel and noise with a fixed seed (the ship's id, the texture's
 * index, the variant), the SAME algorithm as {@code tools/wreck/wreck_texture.py} (which paints the previews and the
 * icons; the JUnit test {@code WreckTest} checks that both give the same texels). Only additions, multiplications,
 * divisions, floors, minima and maxima of doubles: no function whose last bit could differ between Java and numpy.
 *
 * <ul>
 * <li>classic: wood greyed and bleached by the sun, water stains, grain;</li>
 * <li>sunken: blue-green, darker, patches of algae, barnacles, rust on the greyish (iron) texels;</li>
 * <li>jungle: weathered wood under patches of moss and lichen;</li>
 * <li>cursed (blood, unholy, necrotic, spectral): dark corrupted wood, cracks and veins of the variant's colour;</li>
 * <li>ghost: the ghost ship's own texture, untouched (only torn).</li>
 * </ul>
 * Then the torn sails: in each torn area of the patch ({@link WreckPatch.Tear}), the texels where a noise falls under the
 * area's amount (more along its edges) become fully transparent (alpha 0: the cut-out layers drop them); alpha stays
 * 0 or what it was, never in between.
 */
public final class WreckTexture {
	private WreckTexture() {
	}

	/** FNV-1a (32 bits) of a string's UTF-8 bytes: the seed of a ship. */
	public static int fnv1a(String s) {
		int h = 0x811c9dc5;
		for (byte b : s.getBytes(StandardCharsets.UTF_8)) {
			h ^= b & 0xff;
			h *= 0x01000193;
		}
		return h;
	}

	/** The seed of one texture of a ship's wreck in a variant. */
	public static int seed(String ship, int texture, WreckTypes.Variant v) {
		return fnv1a(ship) ^ (texture * 0x9E3779B1) ^ ((v.ordinal() + 1) * 0x2545F491);
	}

	/** An integer hash of a lattice point and a seed, in [0, 1). */
	static double hash(int x, int y, int s) {
		int h = (x * 0x27d4eb2d) ^ (y * 0x165667b1) ^ (s * 0x9E3779B9);
		h ^= h >>> 15;
		h *= 0x85ebca6b;
		h ^= h >>> 13;
		h *= 0xc2b2ae35;
		h ^= h >>> 16;
		return (h >>> 8) / 16777216.0;
	}

	/** Smooth value noise at a texel (its centre), lattice step {@code scale} texels, in [0, 1). */
	static double noise(int px, int py, double scale, int s) {
		double gx = (px + 0.5) / scale, gy = (py + 0.5) / scale;
		double fx0 = Math.floor(gx), fy0 = Math.floor(gy);
		int ix = (int) fx0, iy = (int) fy0;
		double fx = gx - fx0, fy = gy - fy0;
		double sx = fx * fx * (3.0 - 2.0 * fx), sy = fy * fy * (3.0 - 2.0 * fy);
		double a = hash(ix, iy, s), b = hash(ix + 1, iy, s), c = hash(ix, iy + 1, s), d = hash(ix + 1, iy + 1, s);
		double top = a + (b - a) * sx, bottom = c + (d - c) * sx;
		return top + (bottom - top) * sy;
	}

	/** Three octaves of {@link #noise}. */
	static double fbm(int px, int py, double scale, int s) {
		return 0.5 * noise(px, py, scale, s) + 0.3 * noise(px, py, scale / 2.0, s + 1) + 0.2 * noise(px, py, scale / 4.0, s + 2);
	}

	private static double clamp01(double v) {
		return v < 0.0 ? 0.0 : v > 1.0 ? 1.0 : v;
	}

	private static int channel(double v) {
		double f = Math.floor(v + 0.5);
		return f < 0.0 ? 0 : f > 255.0 ? 255 : (int) f;
	}

	/**
	 * The texture of a variant: {@code argb} (row by row, {@code w} x {@code h}) transformed into a new array; the ghost look
	 * keeps the texels and only tears them. {@code tears}: the torn areas of this texture (their {@code texture} index is
	 * not looked at: the caller passes this texture's own).
	 */
	public static int[] transform(int[] argb, int w, int h, WreckTypes.Variant v, int seed, List<WreckPatch.Tear> tears) {
		int[] out = new int[argb.length];
		double[] c = new double[3];
		for (int y = 0; y < h; y++) {
			for (int x = 0; x < w; x++) {
				int i = y * w + x;
				int p = argb[i];
				int a = p >>> 24;
				if (a == 0 || v == WreckTypes.Variant.FANTOME) {
					out[i] = p;
					continue;
				}
				c[0] = (p >> 16) & 0xff;
				c[1] = (p >> 8) & 0xff;
				c[2] = p & 0xff;
				texel(c, x, y, v, seed);
				out[i] = (a << 24) | (channel(c[0]) << 16) | (channel(c[1]) << 8) | channel(c[2]);
			}
		}
		if (tears != null) {
			for (WreckPatch.Tear t : tears) {
				tear(out, w, h, t, seed);
			}
		}
		return out;
	}

	/** Mixes the colour towards (r, g, b) by {@code k} (0-1). */
	private static void mix(double[] c, double r, double g, double b, double k) {
		c[0] = c[0] + (r - c[0]) * k;
		c[1] = c[1] + (g - c[1]) * k;
		c[2] = c[2] + (b - c[2]) * k;
	}

	/** One texel of a variant (its colour in {@code c}, 0-255 doubles, changed in place). */
	static void texel(double[] c, int x, int y, WreckTypes.Variant v, int s) {
		double r = c[0], g = c[1], b = c[2];
		double lum = 0.299 * r + 0.587 * g + 0.114 * b;
		double max = Math.max(r, Math.max(g, b)), min = Math.min(r, Math.min(g, b));
		double sat = max <= 0.0 ? 0.0 : (max - min) / max;
		double grain = hash(x, y, s + 9);
		switch (v) {
			case CLASSIQUE -> {
				// greyed: most of the colour gone, a cool grey-brown
				mix(c, lum, lum, lum, 0.62);
				c[0] = c[0] * 0.93 + 9.0;
				c[1] = c[1] * 0.90 + 9.0;
				c[2] = c[2] * 0.86 + 10.0;
				// water stains (darker blotches) and sun-bleached patches
				double stain = fbm(x, y, 24.0, s + 3);
				if (stain > 0.58) {
					double k = 1.0 - Math.min(0.42, (stain - 0.58) * 1.6);
					c[0] *= k;
					c[1] *= k;
					c[2] *= k * 1.02;
				}
				double bleach = fbm(x, y, 40.0, s + 5);
				if (bleach < 0.36) {
					double k = (0.36 - bleach) * 95.0;
					c[0] += k;
					c[1] += k;
					c[2] += k * 0.95;
				}
				double f = 0.9 + 0.2 * grain;
				c[0] *= f;
				c[1] *= f;
				c[2] *= f;
			}
			case SOUS_MARINE -> {
				mix(c, lum, lum, lum, 0.5);
				c[0] = c[0] * 0.38 + 20.0;
				c[1] = c[1] * 0.52 + 34.0;
				c[2] = c[2] * 0.50 + 36.0;
				// rust on the greyish texels (iron fittings, guns, chains)
				if (sat < 0.2 && lum > 40.0 && lum < 190.0) {
					double rust = fbm(x, y, 7.0, s + 17);
					if (rust > 0.45) {
						mix(c, 122.0, 66.0, 34.0, clamp01((rust - 0.45) * 3.0) * 0.8);
					}
				}
				// patches of algae
				double algae = fbm(x, y, 20.0, s + 11);
				if (algae > 0.55) {
					mix(c, 44.0, 88.0, 40.0, clamp01((algae - 0.55) * 4.0) * 0.72);
				}
				// silt in the stains
				double silt = fbm(x, y, 34.0, s + 15);
				if (silt > 0.62) {
					mix(c, 120.0, 118.0, 92.0, clamp01((silt - 0.62) * 3.0) * 0.45);
				}
				// barnacles and a few shells
				double dot = hash(x, y, s + 13);
				if (dot > 0.972) {
					mix(c, 206.0, 202.0, 186.0, 0.8);
				} else if (dot < 0.006) {
					mix(c, 214.0, 160.0, 150.0, 0.7);
				}
				double f = 0.82 + 0.16 * grain;
				c[0] *= f;
				c[1] *= f;
				c[2] *= f;
			}
			case JUNGLE -> {
				mix(c, lum, lum, lum, 0.42);
				c[0] = c[0] * 0.84 + 6.0;
				c[1] = c[1] * 0.90 + 12.0;
				c[2] = c[2] * 0.72 + 2.0;
				// damp darkening, then the moss
				double damp = fbm(x, y, 30.0, s + 23);
				if (damp > 0.55) {
					double k = 1.0 - Math.min(0.3, (damp - 0.55) * 1.2);
					c[0] *= k;
					c[1] *= k;
					c[2] *= k;
				}
				double moss = fbm(x, y, 18.0, s + 21);
				if (moss > 0.45) {
					double k = clamp01((moss - 0.45) * 3.5) * 0.85;
					double light = noise(x, y, 3.0, s + 25);
					mix(c, 58.0 + 30.0 * light, 92.0 + 34.0 * light, 30.0 + 14.0 * light, k);
				}
				double dot = hash(x, y, s + 27);
				if (dot > 0.986) {
					mix(c, 152.0, 162.0, 72.0, 0.75);
				}
				double f = 0.9 + 0.18 * grain;
				c[0] *= f;
				c[1] *= f;
				c[2] *= f;
			}
			default -> {
				// the four cursed variants: dark corrupted wood, cracks and veins of the variant's colour
				int col = v.primary();
				double pr = (col >> 16) & 0xff, pg = (col >> 8) & 0xff, pb = col & 0xff;
				mix(c, lum, lum, lum, 0.78);
				c[0] = c[0] * 0.40 + 6.0 + pr * 0.035;
				c[1] = c[1] * 0.40 + 5.0 + pg * 0.035;
				c[2] = c[2] * 0.40 + 8.0 + pb * 0.035;
				double vein = noise(x, y, 14.0, s + 31);
				double patch = fbm(x, y, 28.0, s + 35);
				double d = vein > 0.5 ? vein - 0.5 : 0.5 - vein;
				if (d < 0.022 && patch > 0.5) {
					mix(c, pr, pg, pb, 0.88);
				} else if (d < 0.055 && patch > 0.5) {
					mix(c, pr, pg, pb, 0.22);
				}
				double crack = noise(x, y, 5.0, s + 33);
				double e = crack > 0.5 ? crack - 0.5 : 0.5 - crack;
				if (e < 0.025 && patch > 0.55) {
					mix(c, pr * 0.8, pg * 0.8, pb * 0.8, 0.6);
				}
				double f = 0.88 + 0.2 * grain;
				c[0] *= f;
				c[1] *= f;
				c[2] *= f;
			}
		}
	}

	/** Tears an area: its texels under the noise threshold (higher near its edges: frayed borders) become transparent. */
	static void tear(int[] argb, int w, int h, WreckPatch.Tear t, int s) {
		int u0 = Math.max(0, t.u0()), v0 = Math.max(0, t.v0()), u1 = Math.min(w, t.u1()), v1 = Math.min(h, t.v1());
		for (int y = v0; y < v1; y++) {
			for (int x = u0; x < u1; x++) {
				double n = 0.65 * noise(x, y, 6.0, s + 41) + 0.35 * noise(x, y, 2.5, s + 43);
				int edge = Math.min(Math.min(x - u0, u1 - 1 - x), Math.min(y - v0, v1 - 1 - y));
				double boost = edge < 3 ? (3 - edge) * 0.07 : 0.0;
				if (n < t.amount() + boost) {
					argb[y * w + x] = 0;
				}
			}
		}
	}
}
