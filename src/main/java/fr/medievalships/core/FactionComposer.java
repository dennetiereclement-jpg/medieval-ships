package fr.medievalships.core;

import java.util.ArrayList;
import java.util.List;

/**
 * Makes the texture of a faction tent (1.41.0) from the group's grey atlas ({@code bataille_<g>_faction.png}), its mask
 * ({@code bataille_<g>_masque.png}, same size) and a faction ({@link FactionPalette.Faction}, its 32 x 32 coat of arms):
 * pure pixel arithmetic on ARGB arrays (no Minecraft class), run by the client at each resource reload, unit tested.
 *
 * <ul>
 * <li>mask pure red: the main colour; pure green: the secondary colour; pure blue: the trim (braid, gold); the grey of the
 * atlas gives the shading: each cloth pixel is the colour times its grey divided by the MEAN grey of all the cloth pixels
 * (so the average fabric comes out exactly in the palette's colour, folds darker, highlights lighter, whatever grey the
 * painter chose);</li>
 * <li>mask pure yellow: a coat of arms slot: each connected yellow area (or each rectangle the descriptor gives,
 * {@code "faction": {"emblems": [[u0, v0, u1, v1]]}}) receives the blason, scaled to fit it (aspect kept, centred), over the
 * main colour (its transparent pixels show the main colour);</li>
 * <li>any other mask colour (black, transparent...): the atlas pixel as it is (wood, metal, rope).</li>
 * </ul>
 * The alpha of the atlas is kept. A mask of another size is read scaled (nearest pixel).
 */
public final class FactionComposer {
	/** What a mask pixel asks for. */
	public static final int KEEP = 0, MAIN = 1, SECONDARY = 2, TRIM = 3, EMBLEM = 4;
	/** A mask channel counts as "full" from this value, as "empty" up to {@link #LOW} (anti-aliased or compressed masks). */
	static final int HIGH = 200, LOW = 70;

	private FactionComposer() {
	}

	/** What a mask pixel (ARGB) asks for: pure red, green, blue, yellow; KEEP for anything else or a transparent pixel. */
	public static int classify(int argb) {
		int a = argb >>> 24, r = (argb >> 16) & 0xFF, g = (argb >> 8) & 0xFF, b = argb & 0xFF;
		if (a < 128) {
			return KEEP;
		}
		boolean R = r >= HIGH, G = g >= HIGH, B = b >= HIGH, r0 = r <= LOW, g0 = g <= LOW, b0 = b <= LOW;
		if (R && g0 && b0) {
			return MAIN;
		}
		if (G && r0 && b0) {
			return SECONDARY;
		}
		if (B && r0 && g0) {
			return TRIM;
		}
		if (R && G && b0) {
			return EMBLEM;
		}
		return KEEP;
	}

	/** The grey value of a pixel (luma, 0-255). */
	static int luma(int argb) {
		int r = (argb >> 16) & 0xFF, g = (argb >> 8) & 0xFF, b = argb & 0xFF;
		return (r * 299 + g * 587 + b * 114) / 1000;
	}

	/**
	 * The faction texture.
	 *
	 * @param gray     the grey atlas, ARGB, {@code w * h}
	 * @param mask     the mask, ARGB, {@code mw * mh} (read scaled when it is not {@code w * h})
	 * @param faction  the faction's colours
	 * @param emblem   its coat of arms, ARGB, {@code ew * eh} (null: the slots get the trim colour)
	 * @param rects    the coat of arms rectangles {u0, v0, u1, v1} in atlas pixels, or empty: the yellow areas found in the mask
	 * @return the faction texture, ARGB, {@code w * h}
	 */
	public static int[] compose(int[] gray, int w, int h, int[] mask, int mw, int mh, FactionPalette.Faction faction, int[] emblem, int ew, int eh,
			List<int[]> rects) {
		int n = w * h;
		int[] kind = new int[n];
		long sum = 0;
		int count = 0;
		for (int y = 0; y < h; y++) {
			int my = mh == h ? y : Math.min(mh - 1, y * mh / h);
			for (int x = 0; x < w; x++) {
				int mx = mw == w ? x : Math.min(mw - 1, x * mw / w);
				int k = classify(mask[my * mw + mx]);
				int i = y * w + x;
				kind[i] = k;
				if (k != KEEP && (gray[i] >>> 24) > 0) {
					sum += luma(gray[i]);
					count++;
				}
			}
		}
		double mean = count == 0 ? 200.0 : Math.max(16.0, (double) sum / count);
		int[] out = new int[n];
		for (int i = 0; i < n; i++) {
			int k = kind[i];
			if (k == KEEP) {
				out[i] = gray[i];
				continue;
			}
			int color = k == SECONDARY ? faction.secondary() : k == TRIM ? faction.trim() : faction.main();
			out[i] = shade(gray[i], color, luma(gray[i]) / mean);
		}
		// the coats of arms
		List<int[]> areas = rects == null || rects.isEmpty() ? areas(kind, w, h) : clip(rects, w, h);
		for (int[] r : areas) {
			int bw = r[2] - r[0], bh = r[3] - r[1];
			if (bw <= 0 || bh <= 0) {
				continue;
			}
			boolean anyYellow = false;
			for (int y = r[1]; y < r[3] && !anyYellow; y++) {
				for (int x = r[0]; x < r[2] && !anyYellow; x++) {
					anyYellow = kind[y * w + x] == EMBLEM;
				}
			}
			// fitted square (aspect of the blason kept), centred in the area
			double ar = emblem == null ? 1.0 : (double) ew / eh;
			double fw = Math.min(bw, bh * ar), fh = fw / ar;
			double ox = r[0] + (bw - fw) / 2.0, oy = r[1] + (bh - fh) / 2.0;
			for (int y = r[1]; y < r[3]; y++) {
				for (int x = r[0]; x < r[2]; x++) {
					int i = y * w + x;
					if (anyYellow && kind[i] != EMBLEM) {
						continue;
					}
					double f = luma(gray[i]) / mean;
					int base = shade(gray[i], faction.main(), f);
					double u = (x + 0.5 - ox) / fw, v = (y + 0.5 - oy) / fh;
					if (u < 0 || u >= 1 || v < 0 || v >= 1) {
						out[i] = base;
						continue;
					}
					int e;
					if (emblem == null) {
						e = 0xFF000000 | faction.trim();
					} else {
						e = emblem[Math.min(eh - 1, (int) (v * eh)) * ew + Math.min(ew - 1, (int) (u * ew))];
					}
					int ea = e >>> 24;
					if (ea == 0) {
						out[i] = base;
						continue;
					}
					int shaded = shade(gray[i], e & 0xFFFFFF, Math.max(0.75, Math.min(1.15, f)));
					out[i] = blend(base, shaded, ea / 255.0);
				}
			}
		}
		return out;
	}

	/** A colour shaded by a factor, with the alpha of the atlas pixel. */
	static int shade(int src, int rgb, double f) {
		int r = clamp((int) Math.round(((rgb >> 16) & 0xFF) * f));
		int g = clamp((int) Math.round(((rgb >> 8) & 0xFF) * f));
		int b = clamp((int) Math.round((rgb & 0xFF) * f));
		return (src & 0xFF000000) | (r << 16) | (g << 8) | b;
	}

	private static int blend(int base, int top, double t) {
		int r = (int) Math.round(((base >> 16) & 0xFF) * (1 - t) + ((top >> 16) & 0xFF) * t);
		int g = (int) Math.round(((base >> 8) & 0xFF) * (1 - t) + ((top >> 8) & 0xFF) * t);
		int b = (int) Math.round((base & 0xFF) * (1 - t) + (top & 0xFF) * t);
		return (base & 0xFF000000) | (clamp(r) << 16) | (clamp(g) << 8) | clamp(b);
	}

	private static int clamp(int v) {
		return v < 0 ? 0 : v > 255 ? 255 : v;
	}

	private static List<int[]> clip(List<int[]> rects, int w, int h) {
		List<int[]> out = new ArrayList<>();
		for (int[] r : rects) {
			int[] c = {Math.max(0, r[0]), Math.max(0, r[1]), Math.min(w, r[2]), Math.min(h, r[3])};
			if (c[2] > c[0] && c[3] > c[1]) {
				out.add(c);
			}
		}
		return out;
	}

	/** The bounding rectangles {x0, y0, x1, y1} (exclusive ends) of the connected yellow areas (4-neighbours), in scan order. */
	public static List<int[]> areas(int[] kind, int w, int h) {
		List<int[]> out = new ArrayList<>();
		boolean[] seen = new boolean[w * h];
		int[] stack = new int[w * h];
		for (int start = 0; start < w * h; start++) {
			if (seen[start] || kind[start] != EMBLEM) {
				continue;
			}
			int sp = 0;
			stack[sp++] = start;
			seen[start] = true;
			int x0 = w, y0 = h, x1 = -1, y1 = -1;
			while (sp > 0) {
				int i = stack[--sp];
				int x = i % w, y = i / w;
				x0 = Math.min(x0, x);
				y0 = Math.min(y0, y);
				x1 = Math.max(x1, x);
				y1 = Math.max(y1, y);
				int[] nb = {x > 0 ? i - 1 : -1, x < w - 1 ? i + 1 : -1, y > 0 ? i - w : -1, y < h - 1 ? i + w : -1};
				for (int j : nb) {
					if (j >= 0 && !seen[j] && kind[j] == EMBLEM) {
						seen[j] = true;
						stack[sp++] = j;
					}
				}
			}
			out.add(new int[] {x0, y0, x1 + 1, y1 + 1});
		}
		return out;
	}

	/** The mask's kinds of a whole mask (tests, statistics). */
	public static int[] classifyAll(int[] mask) {
		int[] k = new int[mask.length];
		for (int i = 0; i < mask.length; i++) {
			k[i] = classify(mask[i]);
		}
		return k;
	}
}
