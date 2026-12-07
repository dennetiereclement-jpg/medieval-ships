package fr.medievalships.client.render;

import java.util.Arrays;

import net.fabricmc.fabric.api.client.rendering.v1.world.WorldRenderEvents;

/**
 * 1.45.0: what drawing the caravans costs, frame by frame (the in-game measure {@code CaravanPerfGameTest}): the time the
 * render thread spends on them (their render states, their commands, the vertices of the body, the horse, its armour, the
 * reins and halos), the quads they emit, the attachments they submit, how many were drawn with their level of detail,
 * without their interior or with it (those that have one). A frame is one world render ({@link WorldRenderEvents#START_MAIN}); frames without a caravan are
 * not kept. Render thread only.
 */
public final class CaravanRenderStats {
	/** Frames kept at most between two resets (the oldest go). */
	private static final int CAP = 16384;
	private static final long[] NANOS = new long[CAP];
	private static final long[] QUADS = new long[CAP];
	private static final int[] PIECES = new int[CAP];
	private static final int[] CARAVANS = new int[CAP];
	private static final int[] LOD = new int[CAP];
	private static final int[] NO_INTERIOR = new int[CAP];
	private static final int[] WITH_INTERIOR = new int[CAP];
	private static int count;
	/** This frame so far. */
	static long nanos;
	static long quads;
	static int pieces;
	static int caravans;
	static int lod;
	static int noInterior;
	static int withInterior;
	private static boolean installed;

	private CaravanRenderStats() {
	}

	public static void install() {
		if (installed) {
			return;
		}
		installed = true;
		WorldRenderEvents.START_MAIN.register(context -> roll());
	}

	/** The frame that ended: kept if a caravan was drawn. */
	private static void roll() {
		if (caravans > 0) {
			int i = count % CAP;
			NANOS[i] = nanos;
			QUADS[i] = quads;
			PIECES[i] = pieces;
			CARAVANS[i] = caravans;
			LOD[i] = lod;
			NO_INTERIOR[i] = noInterior;
			WITH_INTERIOR[i] = withInterior;
			count++;
		}
		nanos = 0;
		quads = 0;
		pieces = 0;
		caravans = 0;
		lod = 0;
		noInterior = 0;
		withInterior = 0;
	}

	public static void reset() {
		count = 0;
		nanos = 0;
		quads = 0;
		pieces = 0;
		caravans = 0;
		lod = 0;
		noInterior = 0;
		withInterior = 0;
	}

	/**
	 * Since the last reset: {frames, mean ms per frame, 95th percentile ms, mean quads per frame, mean attachments per frame,
	 * mean caravans drawn per frame, mean of them with their level of detail, mean of them without their interior, mean of
	 * them with their interior drawn}.
	 */
	public static double[] summary() {
		int n = Math.min(count, CAP);
		if (n == 0) {
			return new double[9];
		}
		long[] sorted = Arrays.copyOf(NANOS, n);
		Arrays.sort(sorted);
		double sum = 0, q = 0, p = 0, c = 0, l = 0, ni = 0, wi = 0;
		for (int i = 0; i < n; i++) {
			sum += NANOS[i];
			q += QUADS[i];
			p += PIECES[i];
			c += CARAVANS[i];
			l += LOD[i];
			ni += NO_INTERIOR[i];
			wi += WITH_INTERIOR[i];
		}
		double p95 = sorted[Math.min(n - 1, (int) Math.ceil(0.95 * n) - 1)];
		return new double[] {n, sum / n / 1e6, p95 / 1e6, q / n, p / n, c / n, l / n, ni / n, wi / n};
	}
}
