package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import fr.medievalships.core.ShipPose;

/**
 * Arrows against a caravan (1.46.0): what the projectiles hit (the body's and the horse's oriented boxes,
 * {@link CaravanHull.OBox}), and the arrows planted in the body, kept in the body's frame so that they roll with it.
 *
 * <p>The geometry only (no Minecraft class): the server's interception ({@code CaravanProjectiles}) and the renderer
 * use it. A planted arrow is a {@link Spot}: the point where it went in and the direction it flew, in the body's local
 * frame (+Z forward, +X left, y above the pose), synced as a short text ({@link #encode}).
 */
public final class CaravanArrows {
	/** The most arrows planted in one caravan; more fall at its foot. */
	public static final int MAX_STUCK = 12;
	/** How long a planted arrow stays (ticks: one minute, the vanilla arrow's life in the ground). */
	public static final int LIFE_TICKS = 1200;
	/** The boxes are widened by this for the projectiles (blocks): an arrow grazing the body still hits it. */
	public static final double PAD = 0.1;
	/** How deep an arrow goes into the wood (blocks, along its flight). */
	public static final double DEPTH = 0.25;
	/** The kinds of planted arrows (their fletching). */
	public static final int ARROW = 0, SPECTRAL = 1, TIPPED = 2;

	private CaravanArrows() {
	}

	/** An arrow planted in the body: its point in, its direction (unit), in the body's frame; its kind. */
	public record Spot(double x, double y, double z, double dx, double dy, double dz, int kind) {
		/** Its point in the world for the body's pose. */
		public double[] world(ShipPose pose) {
			return pose.toWorld(x, y, z);
		}
	}

	/**
	 * Where the segment {@code p0 -> p1} (world) enters the box, widened by {@code pad}: the fraction of the segment
	 * (0..1), 0 when it starts inside, or NaN when it misses.
	 */
	public static double enter(CaravanHull.OBox b, double[] p0, double[] p1, double pad) {
		ShipPose pose = b.pose();
		double[] a = pose.toLocal(p0[0], p0[1], p0[2]);
		double[] d = pose.dirToLocal(p1[0] - p0[0], p1[1] - p0[1], p1[2] - p0[2]);
		double[] lo = {Math.min(b.x1(), b.x2()) - pad, Math.min(b.y1(), b.y2()) - pad, Math.min(b.z1(), b.z2()) - pad};
		double[] hi = {Math.max(b.x1(), b.x2()) + pad, Math.max(b.y1(), b.y2()) + pad, Math.max(b.z1(), b.z2()) + pad};
		double tMin = 0, tMax = 1;
		for (int k = 0; k < 3; k++) {
			if (Math.abs(d[k]) < 1e-12) {
				if (a[k] < lo[k] || a[k] > hi[k]) {
					return Double.NaN;
				}
				continue;
			}
			double t1 = (lo[k] - a[k]) / d[k], t2 = (hi[k] - a[k]) / d[k];
			if (t1 > t2) {
				double t = t1;
				t1 = t2;
				t2 = t;
			}
			tMin = Math.max(tMin, t1);
			tMax = Math.min(tMax, t2);
			if (tMin > tMax) {
				return Double.NaN;
			}
		}
		return tMin;
	}

	/** The first box the segment enters: {index, fraction} or null. */
	public static double[] first(List<CaravanHull.OBox> boxes, double[] p0, double[] p1, double pad) {
		double best = Double.NaN;
		int at = -1;
		for (int i = 0; i < boxes.size(); i++) {
			double t = enter(boxes.get(i), p0, p1, pad);
			if (!Double.isNaN(t) && (at < 0 || t < best)) {
				best = t;
				at = i;
			}
		}
		return at < 0 ? null : new double[] {at, best};
	}

	/**
	 * The spot of an arrow that entered a body box at {@code hit} (world), flying along {@code dir} (world, any length):
	 * pushed {@value #DEPTH} into the wood, in the box's frame.
	 */
	public static Spot plant(CaravanHull.OBox b, double[] hit, double[] dir, int kind) {
		double len = Math.sqrt(dir[0] * dir[0] + dir[1] * dir[1] + dir[2] * dir[2]);
		double ux = len > 1e-9 ? dir[0] / len : 0, uy = len > 1e-9 ? dir[1] / len : 0, uz = len > 1e-9 ? dir[2] / len : 1;
		// the hit is on the widened box: the point goes in to the wood, plus its depth
		double in = PAD + DEPTH;
		double[] l = b.pose().toLocal(hit[0] + ux * in, hit[1] + uy * in, hit[2] + uz * in);
		double[] ld = b.pose().dirToLocal(ux, uy, uz);
		return new Spot(l[0], l[1], l[2], ld[0], ld[1], ld[2], kind);
	}

	/** The spots as synced text: {@code x,y,z,dx,dy,dz,k;...} (3 decimals). */
	public static String encode(List<Spot> spots) {
		if (spots.isEmpty()) {
			return "";
		}
		StringBuilder b = new StringBuilder(spots.size() * 40);
		for (Spot s : spots) {
			if (b.length() > 0) {
				b.append(';');
			}
			b.append(String.format(Locale.ROOT, "%.3f,%.3f,%.3f,%.3f,%.3f,%.3f,%d", s.x(), s.y(), s.z(), s.dx(), s.dy(), s.dz(), s.kind()));
		}
		return b.toString();
	}

	/** The spots of a synced text (malformed parts skipped, at most {@value #MAX_STUCK}). */
	public static List<Spot> decode(String text) {
		List<Spot> out = new ArrayList<>();
		if (text == null || text.isEmpty()) {
			return out;
		}
		for (String part : text.split(";")) {
			if (out.size() >= MAX_STUCK) {
				break;
			}
			String[] f = part.split(",");
			if (f.length != 7) {
				continue;
			}
			try {
				double[] v = new double[6];
				for (int i = 0; i < 6; i++) {
					v[i] = Double.parseDouble(f[i]);
					if (!Double.isFinite(v[i])) {
						throw new NumberFormatException(f[i]);
					}
				}
				out.add(new Spot(v[0], v[1], v[2], v[3], v[4], v[5], Integer.parseInt(f[6].trim())));
			} catch (NumberFormatException e) {
				// skipped
			}
		}
		return out;
	}
}
