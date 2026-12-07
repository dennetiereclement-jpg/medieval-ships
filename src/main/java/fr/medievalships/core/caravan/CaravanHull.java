package fr.medievalships.core.caravan;

import java.util.AbstractList;
import java.util.ArrayList;
import java.util.List;
import java.util.RandomAccess;

import fr.medievalships.core.ShipGeometry;
import fr.medievalships.core.ShipPose;

/**
 * 1.44.0: a caravan as a solid for the players and the mobs, pure arithmetic (JUnit). Its body is the descriptor's
 * {@code boxes} (the body's local frame, +Z forward, +X left), its horse two boxes in the horse's own frame (its body and its
 * head, as in {@link CaravanMotion}), at its place in the shafts (the articulation) and on its ground ({@code horseDy}).
 *
 * <ul>
 * <li>{@link #collect}: like a ship's hull ({@code ShipCollisions}), each oriented box is covered by small world-aligned
 * boxes ({@link ShipGeometry#emitLocal}) given to the movement code of the entities: one walks against the flanks, stands
 * on the roof. The collisions stay level (the suspension's tilt is drawn only, as the ships' pitch and roll).</li>
 * <li>{@link #push}: a team that moves into somebody (the vanilla collision code lets a body out of a box it already
 * overlaps, never into it) shoves him out by the shortest way; in front of the moving team, aside as well, out of its
 * path, never crushed.</li>
 * <li>{@link #standsOn}: somebody standing on the top of one of the body's boxes is carried along with it (as on a deck).</li>
 * </ul>
 */
public final class CaravanHull {
	/** The horse's body and head (local boxes of the horse's frame, from its origin on its ground): what one bumps into. */
	public static final double HORSE_SOLID_TOP = 1.75;
	/** Lateral shove per tick of somebody in front of a moving team (blocks): out of its path in a few ticks. */
	public static final double ASIDE = 0.14;
	/** A team slower than this (blocks per tick) shoves nobody aside, only out of its boxes. */
	public static final double MOVING = 0.01;
	/** At most this much of a shove per tick and axis (blocks): a teleport into a box is left in several steps. */
	public static final double MAX_PUSH = 0.6;
	/** Somebody whose feet are this close under a box's top is lifted onto it rather than shoved aside (blocks). */
	public static final double STEP_UP = 0.55;

	/** An oriented box: a local box {x1, y1, z1, x2, y2, z2} of a pose; {@code body}: one of the body's (one stands on it). */
	public record OBox(ShipPose pose, double x1, double y1, double z1, double x2, double y2, double z2, boolean body) {
		/** World (minX, minZ, maxX, maxZ) of its footprint, widened by {@code pad}. */
		public double[] footprint(double pad) {
			double minX = Double.MAX_VALUE, minZ = Double.MAX_VALUE, maxX = -Double.MAX_VALUE, maxZ = -Double.MAX_VALUE;
			for (int i = 0; i < 4; i++) {
				double[] w = pose.toWorld((i & 1) == 0 ? x1 : x2, 0, (i & 2) == 0 ? z1 : z2);
				minX = Math.min(minX, w[0]);
				maxX = Math.max(maxX, w[0]);
				minZ = Math.min(minZ, w[2]);
				maxZ = Math.max(maxZ, w[2]);
			}
			return new double[] {minX - pad, minZ - pad, maxX + pad, maxZ + pad};
		}
	}

	/** Pad of a box's footprint in {@link #collect} (blocks). */
	private static final double COLLECT_PAD = 0.15;
	/** 1.45.0: {@link #boxes} gives a {@link Solid} (its queries cached); false: a plain list, as 1.44.0 (the in-game measure). */
	public static volatile boolean cached = true;

	/**
	 * 1.45.0: the solid boxes of one pose ({@link #boxes}), with what every query of the movement code asked again and again
	 * computed once, when first needed: each box's world footprint and its cover of small world boxes ({@link #collect}),
	 * the same numbers in the same order. A moving entity's box far from a box's footprint skips it in {@link #push} and
	 * {@link #depth} (it cannot overlap it). Not shared between threads (one per caravan entity and pose).
	 */
	public static final class Solid extends AbstractList<OBox> implements RandomAccess {
		private final OBox[] boxes;
		/** Per box: world min x, min z, max x, max z of its footprint (no pad), or null before the first query. */
		private double[] footprints;
		/** Per box: its cover (6 doubles a small box), or null before a query reached it. */
		private final double[][] cells;

		Solid(List<OBox> boxes) {
			this.boxes = boxes.toArray(new OBox[0]);
			this.cells = new double[this.boxes.length][];
		}

		@Override
		public OBox get(int i) {
			return boxes[i];
		}

		@Override
		public int size() {
			return boxes.length;
		}

		private double[] footprints() {
			double[] f = footprints;
			if (f == null) {
				f = new double[boxes.length * 4];
				for (int i = 0; i < boxes.length; i++) {
					double[] fp = boxes[i].footprint(0);
					f[i * 4] = fp[0];
					f[i * 4 + 1] = fp[1];
					f[i * 4 + 2] = fp[2];
					f[i * 4 + 3] = fp[3];
				}
				footprints = f;
			}
			return f;
		}

		private double[] cells(int i) {
			double[] c = cells[i];
			if (c == null) {
				List<double[]> out = new ArrayList<>();
				OBox o = boxes[i];
				ShipGeometry.emitLocal(o.pose(), o.x1(), o.y1(), o.z1(), o.x2(), o.y2(), o.z2(), (a, b, cc, d, e, g) -> out.add(new double[] {a, b, cc, d, e, g}));
				c = new double[out.size() * 6];
				for (int k = 0; k < out.size(); k++) {
					System.arraycopy(out.get(k), 0, c, k * 6, 6);
				}
				cells[i] = c;
			}
			return c;
		}

		/** May a body centred on {@code (cx, cz)} (world), footprint half width {@code hw}, overlap box {@code i} ({@link #way})? */
		boolean near(int i, double cx, double cz, double hw) {
			double[] f = footprints();
			// the body's square turned into the box's frame stays within its half diagonal of its centre
			double r = hw * 1.4143 + 1e-3;
			return cx > f[i * 4] - r && cx < f[i * 4 + 2] + r && cz > f[i * 4 + 1] - r && cz < f[i * 4 + 3] + r;
		}

		int collect(double qMinX, double qMinY, double qMinZ, double qMaxX, double qMaxY, double qMaxZ, ShipGeometry.BoxSink sink) {
			double[] f = footprints();
			int n = 0;
			for (int i = 0; i < boxes.length; i++) {
				OBox o = boxes[i];
				double y1 = o.pose().y() + o.y1(), y2 = o.pose().y() + o.y2();
				if (y2 <= qMinY || y1 >= qMaxY) {
					continue;
				}
				int k = i * 4;
				if (f[k + 2] + COLLECT_PAD <= qMinX || f[k] - COLLECT_PAD >= qMaxX || f[k + 3] + COLLECT_PAD <= qMinZ || f[k + 1] - COLLECT_PAD >= qMaxZ) {
					continue;
				}
				double[] c = cells(i);
				for (int j = 0; j < c.length; j += 6) {
					double a = c[j], b = c[j + 1], cc = c[j + 2], d = c[j + 3], e = c[j + 4], g = c[j + 5];
					if (d > qMinX && a < qMaxX && e > qMinY && b < qMaxY && g > qMinZ && cc < qMaxZ) {
						n++;
						sink.accept(a, b, cc, d, e, g);
					}
				}
			}
			return n;
		}
	}

	private CaravanHull() {
	}

	/** The horse's boxes in its own frame (from its origin, on its ground). */
	public static List<double[]> horseBoxes() {
		return List.of(new double[] {-CaravanMotion.HORSE_HALF_WIDTH, 0, -CaravanMotion.HORSE_BACK, CaravanMotion.HORSE_HALF_WIDTH, HORSE_SOLID_TOP,
				CaravanMotion.HORSE_FRONT}, new double[] {-0.3, CaravanMotion.HEAD_BOTTOM, CaravanMotion.HORSE_FRONT, 0.3, CaravanMotion.HEAD_TOP,
				CaravanMotion.HEAD_FRONT});
	}

	/** The horse's frame: its origin (at its place in the shafts, on its ground) and its yaw. */
	public static ShipPose horsePose(CaravanSpec spec, ShipPose body, double articulation, double horseDy) {
		double[] hl = CaravanMotion.horseLocal(spec, articulation);
		double[] w = body.toWorld(hl[0], horseDy, hl[1]);
		return new ShipPose(w[0], w[1], w[2], body.yaw() + articulation);
	}

	/** Every solid box of a caravan: its body's, then (if asked) its horse's (1.45.0: a {@link Solid}, its queries cached). */
	public static List<OBox> boxes(CaravanSpec spec, ShipPose body, double articulation, double horseDy, boolean horse) {
		List<OBox> out = new ArrayList<>(spec.boxes().size() + 2);
		for (double[] b : spec.boxes()) {
			out.add(new OBox(body, b[0], b[1], b[2], b[3], b[4], b[5], true));
		}
		if (horse) {
			ShipPose hp = horsePose(spec, body, articulation, horseDy);
			for (double[] b : horseBoxes()) {
				out.add(new OBox(hp, b[0], b[1], b[2], b[3], b[4], b[5], false));
			}
		}
		return cached ? new Solid(out) : out;
	}

	/**
	 * Covers the boxes that may touch the query (world) with small world-aligned boxes, as a ship's hull is given to the
	 * collision code; only the cells that touch the query reach the sink.
	 *
	 * @return the number of boxes given
	 */
	public static int collect(List<OBox> boxes, double qMinX, double qMinY, double qMinZ, double qMaxX, double qMaxY, double qMaxZ,
			ShipGeometry.BoxSink sink) {
		if (boxes instanceof Solid solid) {
			return solid.collect(qMinX, qMinY, qMinZ, qMaxX, qMaxY, qMaxZ, sink); // 1.45.0: the same, computed once per pose
		}
		int[] n = {0};
		ShipGeometry.BoxSink filter = (a, b, c, d, e, f) -> {
			if (d > qMinX && a < qMaxX && e > qMinY && b < qMaxY && f > qMinZ && c < qMaxZ) {
				n[0]++;
				sink.accept(a, b, c, d, e, f);
			}
		};
		for (OBox o : boxes) {
			double y1 = o.pose().y() + o.y1(), y2 = o.pose().y() + o.y2();
			if (y2 <= qMinY || y1 >= qMaxY) {
				continue;
			}
			double[] fp = o.footprint(COLLECT_PAD);
			if (fp[2] <= qMinX || fp[0] >= qMaxX || fp[3] <= qMinZ || fp[1] >= qMaxZ) {
				continue;
			}
			ShipGeometry.emitLocal(o.pose(), o.x1(), o.y1(), o.z1(), o.x2(), o.y2(), o.z2(), filter);
		}
		return n[0];
	}

	/**
	 * The shove that takes a body (an entity's box, world) out of the boxes it overlaps, or null when it overlaps none.
	 * For each box: in its frame, the body's footprint (a square of its half width) against the box; out by the smallest
	 * way (up onto the box when its feet are near its top, else through the nearest side); a team moving towards it
	 * ({@code vx, vz}: the body's velocity, world, blocks per tick) shoves it aside too, out of its path. Overlapping several
	 * boxes (a corner, the horse's chest and head), the way out of one that leaves it in the fewest others is taken; the
	 * rest the next tick.
	 *
	 * @return {dx, dy, dz} (world), each bounded by {@link #MAX_PUSH}
	 */
	public static double[] push(List<OBox> boxes, double minX, double minY, double minZ, double maxX, double maxY, double maxZ, double vx, double vz) {
		double[] best = null;
		double bestCost = Double.MAX_VALUE;
		Solid solid = boxes instanceof Solid s ? s : null;
		double cx = (minX + maxX) / 2, cz = (minZ + maxZ) / 2, hw = Math.max(maxX - minX, maxZ - minZ) / 2;
		for (int i = 0; i < boxes.size(); i++) {
			if (solid != null && !solid.near(i, cx, cz, hw)) {
				continue; // too far to overlap it (1.45.0)
			}
			OBox o = boxes.get(i);
			double[] c = way(o, minX, minY, minZ, maxX, maxY, maxZ, vx, vz);
			if (c == null) {
				continue;
			}
			double cost = 10 * depth(boxes, minX + c[0], minY + c[1], minZ + c[2], maxX + c[0], maxY + c[1], maxZ + c[2])
					+ Math.sqrt(c[0] * c[0] + c[1] * c[1] + c[2] * c[2]);
			if (cost < bestCost) {
				bestCost = cost;
				best = c;
			}
		}
		if (best == null) {
			return null;
		}
		return new double[] {clamp(best[0]), Math.min(best[1], MAX_PUSH), clamp(best[2])};
	}

	/** The way out of one box (see {@link #push}), or null when the body does not overlap it. */
	private static double[] way(OBox o, double minX, double minY, double minZ, double maxX, double maxY, double maxZ, double vx, double vz) {
		double y1 = o.pose().y() + o.y1(), y2 = o.pose().y() + o.y2();
		if (maxY <= y1 + 1e-3 || minY >= y2 - 1e-3) {
			return null;
		}
		double cx = (minX + maxX) / 2, cz = (minZ + maxZ) / 2, hw = Math.max(maxX - minX, maxZ - minZ) / 2;
		double[] l = o.pose().toLocal(cx, 0, cz);
		double ox = l[0] - (o.x1() + o.x2()) / 2, oz = l[2] - (o.z1() + o.z2()) / 2;
		double px = (o.x2() - o.x1()) / 2 + hw - Math.abs(ox), pz = (o.z2() - o.z1()) / 2 + hw - Math.abs(oz);
		if (px <= 1e-4 || pz <= 1e-4) {
			return null;
		}
		double up = y2 - minY;
		if (up <= STEP_UP && up < Math.min(px, pz)) {
			return new double[] {0, up, 0}; // its feet just under the top: onto the box
		}
		double lx = 0, lz = 0;
		if (px < pz) {
			lx = Math.copySign(px + 1e-3, ox == 0 ? 1 : ox);
		} else {
			lz = Math.copySign(pz + 1e-3, oz == 0 ? 1 : oz);
		}
		double[] w = o.pose().dirToWorld(lx, 0, lz);
		double speed = Math.hypot(vx, vz);
		if (speed > MOVING) {
			// in front of the moving team (its face towards the movement): aside as well, to the nearer side of its path
			double nl = Math.hypot(w[0], w[2]);
			if (nl > 1e-9 && (w[0] * vx + w[2] * vz) / (nl * speed) > 0.5) {
				double sx = -vz / speed, sz = vx / speed; // across the movement
				double s = (cx - o.pose().x()) * sx + (cz - o.pose().z()) * sz >= 0 ? 1 : -1;
				w[0] += sx * s * ASIDE;
				w[2] += sz * s * ASIDE;
			}
		}
		return new double[] {w[0], 0, w[2]};
	}

	/** How deep a body is in the boxes: the sum of the smallest way out of each one it overlaps (0: free). */
	public static double depth(List<OBox> boxes, double minX, double minY, double minZ, double maxX, double maxY, double maxZ) {
		double sum = 0;
		Solid solid = boxes instanceof Solid s ? s : null;
		double cx = (minX + maxX) / 2, cz = (minZ + maxZ) / 2, hw = Math.max(maxX - minX, maxZ - minZ) / 2;
		for (int i = 0; i < boxes.size(); i++) {
			if (solid != null && !solid.near(i, cx, cz, hw)) {
				continue;
			}
			OBox o = boxes.get(i);
			double[] c = way(o, minX, minY, minZ, maxX, maxY, maxZ, 0, 0);
			if (c != null) {
				sum += Math.sqrt(c[0] * c[0] + c[1] * c[1] + c[2] * c[2]);
			}
		}
		return sum;
	}

	/**
	 * The top (world y) of the body's box somebody stands on, or NaN: feet (world {@code x, y, z}) at most {@code below}
	 * under and {@code above} over its top, the centre over it (the footprint widened by {@code margin}), and no other body
	 * box higher up through the feet (inside the body is not standing on it).
	 */
	public static double standsOn(List<OBox> boxes, double x, double y, double z, double margin, double below, double above) {
		double best = Double.NaN;
		for (OBox o : boxes) {
			if (!o.body()) {
				continue;
			}
			double top = o.pose().y() + o.y2();
			if (y < top - below || y > top + above) {
				continue;
			}
			double[] l = o.pose().toLocal(x, y, z);
			if (l[0] < o.x1() - margin || l[0] > o.x2() + margin || l[2] < o.z1() - margin || l[2] > o.z2() + margin) {
				continue;
			}
			if (Double.isNaN(best) || top > best) {
				best = top;
			}
		}
		return best;
	}

	/**
	 * Does a body (a standing player: footprint half width {@code half}, height {@code height}, feet at local {@code (x, y, z)}
	 * of the body's frame) overlap one of the boxes? The dismount spots are checked with it (JUnit).
	 */
	public static boolean overlaps(List<OBox> boxes, double wx, double wy, double wz, double half, double height) {
		return push(boxes, wx - half, wy + 1e-3, wz - half, wx + half, wy + height, wz + half, 0, 0) != null;
	}

	private static double clamp(double v) {
		return Math.max(-MAX_PUSH, Math.min(MAX_PUSH, v));
	}
}
