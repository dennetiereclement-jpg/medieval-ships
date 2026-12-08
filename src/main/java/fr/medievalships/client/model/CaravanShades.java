package fr.medievalships.client.model;

import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Locale;

/**
 * The shades of a caravan's bones (1.46.0, team C, pure): which bones go out with the lanterns, which bones take the mud,
 * and the shade codes ({@link BbModel#shade}) the renderer's sink reads (its {@code MeshEmitter}).
 *
 * <ul>
 * <li>the outside lanterns: the {@code lanterne*} bones that are not inside the {@code interieur} group, front first then
 * from left to right (the order the driver lights them in): out, their {@code glow*} glass and {@code lit*} faces are lit by
 * the world, dimmed, without their shine;</li>
 * <li>the lantern inside: the {@code lanterne*} bones under {@code interieur}, out the same way; and the {@code lit*} faces
 * of the inside (its lining, its benches) then lit by the world too (its other {@code glow*} faces, a window, a gem, a dial,
 * keep glowing);</li>
 * <li>the wheels ({@code roue_*}): the mud, one tint for the whole wheel (it turns).</li>
 * </ul>
 *
 * The same names in the model and in its level of detail: one instance per model, the same shades on both.
 */
public final class CaravanShades {
	/** A shade's bits: the {@code glow*} faces out, the {@code lit*} faces out (the level in bits 0-3), the mud (its level in bits 12-15). */
	public static final int GLOW_OFF = 0x100, LAMPS_OFF = 0x200, GRIME = 0x10000;
	/** The levels of a light (0 out .. 15 lit) and of the mud (0 .. 15). */
	public static final int LEVELS = 15;

	private final List<BbModel.Bone> outside = new ArrayList<>(), inside = new ArrayList<>(), interiors = new ArrayList<>(),
			wheels = new ArrayList<>();
	private final BbModel model;

	public CaravanShades(BbModel model) {
		this.model = model;
		if (model == null) {
			return;
		}
		for (BbModel.Bone b : model.bones) {
			String n = b.name.toLowerCase(Locale.ROOT);
			if (n.equals("interieur") || n.startsWith("interieur_")) {
				interiors.add(b);
			} else if (n.startsWith("lanterne")) {
				(inInterior(b) ? inside : outside).add(b);
			} else if (n.startsWith("roue_")) {
				wheels.add(b);
			}
		}
		// front first (+z is forward), then from left (+x) to right
		Comparator<BbModel.Bone> order = Comparator.comparingDouble((BbModel.Bone b) -> -Math.round(b.originBlocks()[2] * 4) / 4.0)
				.thenComparingDouble(b -> -b.originBlocks()[0]);
		Collections.sort(outside, order);
	}

	private static boolean inInterior(BbModel.Bone b) {
		for (BbModel.Bone a = b.parent(); a != null; a = a.parent()) {
			if (a.name.equalsIgnoreCase("interieur") || a.name.toLowerCase(Locale.ROOT).startsWith("interieur_")) {
				return true;
			}
		}
		return false;
	}

	/** The outside lanterns of the model (front first), the lanterns inside, the wheels. */
	public List<BbModel.Bone> outside() {
		return outside;
	}

	public List<BbModel.Bone> inside() {
		return inside;
	}

	public List<BbModel.Bone> wheels() {
		return wheels;
	}

	/**
	 * Shades a pose: outside lantern {@code i} glows {@code outsideGlow[i]} (0 out .. 1 lit; missing: lit), the inside
	 * lantern {@code insideGlow}, the wheels' mud {@code mud} (0..1). Lit lanterns and clean wheels take no shade (nothing
	 * changes for the sink).
	 */
	public void apply(BbModel.Pose pose, float[] outsideGlow, float insideGlow, float mud) {
		if (model == null) {
			return;
		}
		for (int i = 0; i < outside.size(); i++) {
			model.shade(pose, outside.get(i), lantern(outsideGlow == null || i >= outsideGlow.length ? 1 : outsideGlow[i]));
		}
		int in = lantern(insideGlow);
		for (BbModel.Bone b : inside) {
			model.shade(pose, b, in);
		}
		int lamps = lamps(insideGlow);
		for (BbModel.Bone b : interiors) {
			model.shade(pose, b, lamps);
		}
		int g = grime(mud);
		for (BbModel.Bone b : wheels) {
			model.shade(pose, b, g);
		}
	}

	/** A light's level (0..15) of its glow (0..1). */
	public static int level(double glow) {
		return Double.isNaN(glow) ? LEVELS : (int) Math.round(Math.max(0, Math.min(1, glow)) * LEVELS);
	}

	/** The shade of a lantern glowing so much (0 out .. 1 lit): its glass and lamp faces dimmed; 0 when fully lit. */
	public static int lantern(double glow) {
		int l = level(glow);
		return l >= LEVELS ? 0 : GLOW_OFF | LAMPS_OFF | l;
	}

	/** The shade of the inside when its lantern glows so much: its lamp-lit faces only; 0 when fully lit. */
	public static int lamps(double glow) {
		int l = level(glow);
		return l >= LEVELS ? 0 : LAMPS_OFF | l;
	}

	/** The shade of a wheel so muddy (0..1); 0 when (almost) clean. */
	public static int grime(double mud) {
		int l = Double.isNaN(mud) ? 0 : (int) Math.round(Math.max(0, Math.min(1, mud)) * LEVELS);
		return l <= 0 ? 0 : GRIME | l << 12;
	}

	/** A shade's light level (0 out .. 15 lit), its {@code glow*} faces out, its {@code lit*} faces out. */
	public static int lightLevel(int shade) {
		return (shade & (GLOW_OFF | LAMPS_OFF)) == 0 ? LEVELS : shade & 15;
	}

	public static boolean glowOff(int shade) {
		return (shade & GLOW_OFF) != 0;
	}

	public static boolean lampsOff(int shade) {
		return (shade & LAMPS_OFF) != 0;
	}

	/** A shade's mud (0..1). */
	public static double grimeOf(int shade) {
		return (shade & GRIME) == 0 ? 0 : ((shade >> 12) & 15) / (double) LEVELS;
	}
}
