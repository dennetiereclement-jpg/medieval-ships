package fr.medievalships.core.caravan;

import java.util.Locale;

/**
 * The sixteen dyes of the canvas and of the plume (1.47.0, team C, pure): their ids (the vanilla dyes' order and names,
 * {@code <id>_dye}), their French names, their colours (the vanilla dyes' colour on wool and leather), and the recolouring
 * of a texture that keeps its detail: each texel keeps its brightness (relative to the mean of the recoloured texels), the
 * dye gives the colour. The client applies it to the texels of the canvas, the curtains and the hangings of a caravan's
 * texture ({@code "dyeable"} of its descriptor), the same texture on the model and on its level of detail.
 */
public final class CaravanDyes {
	/** No dye: the caravan's own colours. */
	public static final int NONE = -1;
	public static final int COUNT = 16;
	private static final String[] IDS = {"white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "light_gray", "cyan", "purple",
			"blue", "brown", "green", "red", "black"};
	private static final String[] FRENCH = {"blanc", "orange", "magenta", "bleu clair", "jaune", "vert clair", "rose", "gris", "gris clair", "cyan",
			"violet", "bleu", "marron", "vert", "rouge", "noir"};
	/** The vanilla dyes' colours (RGB), as on a sheep's wool or a leather armour. */
	private static final int[] RGB = {0xF9FFFE, 0xF9801D, 0xC74EBD, 0x3AB3DA, 0xFED83D, 0x80C71F, 0xF38BAA, 0x474F52, 0x9D9D97, 0x169C9C, 0x8932B8,
			0x3C44AA, 0x835432, 0x5E7C16, 0xB02E26, 0x1D1D21};
	/** The mean brightness of the recoloured texels lands here (0..1): the dye's own colour, a little darker for the folds' shade. */
	public static final double TARGET = 0.86;

	private CaravanDyes() {
	}

	/** A dye's index by its id ({@code "red"}, {@code "light_blue"}; also {@code "red_dye"}), {@link #NONE} when unknown. */
	public static int byId(String id) {
		if (id == null) {
			return NONE;
		}
		String s = id.trim().toLowerCase(Locale.ROOT);
		int colon = s.indexOf(':');
		if (colon >= 0) {
			s = s.substring(colon + 1);
		}
		if (s.endsWith("_dye")) {
			s = s.substring(0, s.length() - 4);
		}
		for (int i = 0; i < COUNT; i++) {
			if (IDS[i].equals(s) || FRENCH[i].equals(s)) {
				return i;
			}
		}
		return NONE;
	}

	public static boolean valid(int dye) {
		return dye >= 0 && dye < COUNT;
	}

	/** Its id ("" for none). */
	public static String id(int dye) {
		return valid(dye) ? IDS[dye] : "";
	}

	/** Its French name ("" for none). */
	public static String french(int dye) {
		return valid(dye) ? FRENCH[dye] : "";
	}

	/** Its colour (RGB), white for none. */
	public static int rgb(int dye) {
		return valid(dye) ? RGB[dye] : 0xFFFFFF;
	}

	/** Its colour as an opaque ARGB vertex colour (white for none: the texture as it is). */
	public static int argb(int dye) {
		return 0xFF000000 | rgb(dye);
	}

	/** The brightness of an ARGB texel (0..1, the eye's weights). */
	public static double luminance(int argb) {
		return (0.299 * ((argb >> 16) & 0xFF) + 0.587 * ((argb >> 8) & 0xFF) + 0.114 * (argb & 0xFF)) / 255.0;
	}

	/** The mean brightness of the texels of a mask that are not transparent (0 when there are none). */
	public static double meanLuminance(int[] argb, boolean[] mask) {
		double sum = 0;
		long n = 0;
		for (int i = 0; i < argb.length && i < mask.length; i++) {
			if (mask[i] && (argb[i] >>> 24) != 0) {
				sum += luminance(argb[i]);
				n++;
			}
		}
		return n == 0 ? 0 : sum / n;
	}

	/**
	 * A texel recoloured: its brightness relative to {@code mean} times the dye's colour (the folds, the seams and the motifs
	 * stay, lighter or darker), its alpha kept; a texel brighter than the mean goes up towards white, never past it.
	 */
	public static int recolor(int argb, int rgb, double mean) {
		int a = argb >>> 24;
		if (a == 0) {
			return argb;
		}
		double k = mean > 1e-6 ? luminance(argb) / mean * TARGET : TARGET;
		int out = a << 24;
		for (int sh = 16; sh >= 0; sh -= 8) {
			double c = ((rgb >> sh) & 0xFF) / 255.0;
			double v = k <= 1 ? c * k : Math.max(Math.min(1, c * k), c + (1 - c) * Math.min(1, (k - 1) * 0.35));
			out |= (int) Math.round(Math.max(0, Math.min(1, v)) * 255) << sh;
		}
		return out;
	}

	/** Recolours the texels of a mask in place with a dye ({@link #recolor}); returns how many changed. */
	public static int recolor(int[] argb, boolean[] mask, int dye) {
		if (!valid(dye)) {
			return 0;
		}
		double mean = meanLuminance(argb, mask);
		int rgb = rgb(dye), n = 0;
		for (int i = 0; i < argb.length && i < mask.length; i++) {
			if (mask[i] && (argb[i] >>> 24) != 0) {
				argb[i] = recolor(argb[i], rgb, mean);
				n++;
			}
		}
		return n;
	}
}
