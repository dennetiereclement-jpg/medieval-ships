package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

import fr.medievalships.core.ShipPose;

/**
 * 1.49.2 (équipe B): the furniture of a caravan's camp, its pure rules: what stands where (in the body's frame, from its
 * layout {@link CaravanCamp.Layout}, its fire and its cot), by caravan (the themes), when each piece comes out at the
 * pitching and goes back at the folding, which are solid, where the horse eats and drinks.
 *
 * <ul>
 * <li>under the awning: a rug, the cot along the wall (its head block on the world's grid: a player sleeps at a block's
 * centre, along a cardinal direction, so the cot is turned and set there), a small table and its two stools at the front
 * end; at its rear end, against the wall, the barrels (the trunk's, the water's, the ale's) and the sacks; a lantern
 * hanging from the front pole; a line of washing (of herbs for the druid) under the rear edge;</li>
 * <li>about the fire: two more logs to sit on, the pot on its tripod (the cauldron of the mages, the spit of the
 * warriors, the corsair, the dragon hunter), the woodpile and the chopping block; shown while the fire burns;</li>
 * <li>by the stake of the lead: the hay and the trough, where the horse eats and drinks;</li>
 * <li>each caravan its pieces: the royal's embroidered rug and fine bed, the druid's bed of moss and drying herbs, the
 * mages' cauldron and lectern or brewing stand, the warrior's grindstone and rack, the corsair's rum, the dragon hunter's
 * rack and trophy, the engineers' bench, anvil and oil barrel, the ruins' worn pieces and cobweb.</li>
 * </ul>
 * Nothing of it is in the world: the client draws it, the server knows it for the clicks, the solid pieces and the horse.
 * The doors of the caravans are at the rear of their bodies: nothing stands behind the body, between the shafts, on the
 * horse's side (but its hay and trough, out of its ways) nor on the fire.
 */
public final class CaravanCampProps {
	/** What a piece does when clicked. */
	public enum Role {
		NONE, BED, SEAT, STORE, WATER, ALE, MEAL
	}

	/** The pieces: solid or not, and what a click on them does. */
	public enum Kind {
		RUG(false, Role.NONE), COT(true, Role.BED), TABLE(true, Role.NONE), STOOL(false, Role.SEAT), LOG_SEAT(false, Role.SEAT),
		BARREL_STORE(true, Role.STORE), BARREL_WATER(true, Role.WATER), BARREL_ALE(true, Role.ALE), RUM_BARRELS(true, Role.ALE),
		OIL_BARREL(true, Role.NONE), SACKS(true, Role.NONE), LANTERN(false, Role.NONE), LINE(false, Role.NONE), POT(false, Role.MEAL),
		CAULDRON(false, Role.MEAL), SPIT(false, Role.MEAL), WOODPILE(true, Role.NONE), CHOPPING(true, Role.NONE), HAY(true, Role.NONE),
		TROUGH(true, Role.NONE), GRINDSTONE(true, Role.NONE), RACK(true, Role.NONE), TROPHY(true, Role.NONE), BREWING(true, Role.NONE),
		LECTERN(true, Role.NONE), WORKBENCH(true, Role.NONE), ANVIL(true, Role.NONE), COBWEB(false, Role.NONE);

		public final boolean solid;
		public final Role role;

		Kind(boolean solid, Role role) {
			this.solid = solid;
			this.role = role;
		}
	}

	/** The variants of a piece by caravan ({@link Prop#variant}). */
	public static final int PLAIN = 0, ROYAL = 1, MOSS = 2, WORN = 3, ARCANE = 4, ARCHMAGE = 5;

	/** The cot: half its width, half its length, its head block's centre from its middle (blocks). */
	public static final double COT_HALF_WIDTH = 0.45, COT_HALF_LENGTH = 1.0, COT_HEAD = 0.62;
	/** The head block's height from the body's ground: the mattress then at this height over its floor (see {@link #bed}). */
	static final double BED_LIFT = 0.4, MATTRESS = 0.5625;
	/** A barrel's half width and its height; a stool's and a log's seat height. */
	public static final double BARREL = 0.36, BARREL_HEIGHT = 0.9, STOOL_HEIGHT = 0.47, LOG_HEIGHT = 0.42;
	/** The horse's muzzle from its origin while it eats or drinks (its head down), so far from the hay's or trough's middle. */
	public static final double EAT_REACH = 1.35;
	/** The pieces come out from this tick of the pitching, one after the other, within {@link #PITCH_SPAN} ticks, each in so many. */
	public static final int PITCH_FROM = 12, PITCH_SPAN = 42, POP_TICKS = 6;
	/** They go back within so many ticks of the folding (before the awning is rolled up). */
	public static final int FOLD_SPAN = 30;
	/** A click reaches a piece within so many blocks (the eye to the piece's box). */
	public static final double REACH = 5.0;

	private CaravanCampProps() {
	}

	/**
	 * A piece in the body's frame: its kind, its middle on its ground ({@code x, y, z}), its yaw (degrees, {@link ShipPose}'s
	 * way: its own +z towards it), its box (half sizes across and along, height), its turn at the pitching, its variant,
	 * its seat (the camp's seats counted from 0, -1 when not a seat), whether it stands about the fire (shown while it
	 * burns).
	 */
	public record Prop(Kind kind, double x, double y, double z, double yaw, double halfX, double halfZ, double height, int order, int variant,
			int seat, boolean fire) {
		public boolean solid() {
			return kind.solid;
		}

		public Role role() {
			return kind.role;
		}

		/** A point of the body's frame in the piece's own (x across, z along). */
		public double[] local(double bx, double bz) {
			double r = Math.toRadians(yaw), c = Math.cos(r), s = Math.sin(r);
			double dx = bx - x, dz = bz - z;
			// the piece's +z is (-sin, cos), its +x (cos, sin) in the body's frame
			return new double[] {dx * c + dz * s, -dx * s + dz * c};
		}

		/** A point of the piece's own frame in the body's. */
		public double[] body(double lx, double lz) {
			double r = Math.toRadians(yaw), c = Math.cos(r), s = Math.sin(r);
			return new double[] {x + lx * c - lz * s, z + lx * s + lz * c};
		}

		/** Is (x, z) of the body's frame on the piece's footprint, grown by {@code margin}? */
		public boolean covers(double bx, double bz, double margin) {
			double[] l = local(bx, bz);
			return Math.abs(l[0]) <= halfX + margin && Math.abs(l[1]) <= halfZ + margin;
		}

		/** The four corners of its footprint (body's frame), grown by {@code margin}. */
		public double[][] corners(double margin) {
			double ax = halfX + margin, az = halfZ + margin;
			return new double[][] {body(-ax, -az), body(ax, -az), body(ax, az), body(-ax, az)};
		}

		/** Do two footprints overlap (grown by {@code margin} each)? Separating axes of two rectangles. */
		public boolean overlaps(Prop o, double margin) {
			return !separated(this, o, margin) && !separated(o, this, margin);
		}

		private static boolean separated(Prop a, Prop b, double margin) {
			double[][] cb = b.corners(margin);
			// along each of a's axes, b's corners all beyond a's half size
			for (int axis = 0; axis < 2; axis++) {
				double lo = Double.MAX_VALUE, hi = -Double.MAX_VALUE;
				for (double[] p : cb) {
					double v = a.local(p[0], p[1])[axis];
					lo = Math.min(lo, v);
					hi = Math.max(hi, v);
				}
				double h = (axis == 0 ? a.halfX : a.halfZ) + margin;
				if (lo > h || hi < -h) {
					return true;
				}
			}
			return false;
		}
	}

	/**
	 * The cot: its head block (offsets from the body's block, its height from the floor of the body's height plus
	 * {@link #BED_LIFT}), its middle in the body's frame, the way its head points (body's yaw), the mattress's top over the
	 * body's ground.
	 */
	public record Bed(int dx, int dy, int dz, double x, double z, double yaw, double top) {
	}

	// ------------------------------------------------------------------ the cot

	/** The yaw a sleeper lies along (the body's yaw on the nearest cardinal direction, as the game's sleeping direction). */
	public static double cardinal(double bodyYaw) {
		return Math.floor(bodyYaw / 90.0 + 0.5) * 90.0;
	}

	/** The cot of a head block at offsets {@code dx, dz} from the body's block, the body at (bx, by, bz) turned {@code bodyYaw}. */
	public static Bed bed(double bx, double by, double bz, double bodyYaw, int dx, int dz) {
		int fy = (int) Math.floor(by + BED_LIFT);
		double hx = Math.floor(bx) + dx + 0.5, hz = Math.floor(bz) + dz + 0.5;
		double[] h = new ShipPose(bx, by, bz, bodyYaw).toLocal(hx, by, hz);
		double yaw = ShipPose.wrapDegrees(cardinal(bodyYaw) - bodyYaw);
		double r = Math.toRadians(yaw);
		double cx = h[0] + Math.sin(r) * COT_HEAD, cz = h[2] - Math.cos(r) * COT_HEAD;
		return new Bed(dx, fy - (int) Math.floor(by), dz, cx, cz, yaw, fy + MATTRESS - by);
	}

	/**
	 * The cot's zone: across from the wheels to beyond the awning's edge, along from behind its rear end to its table (the
	 * pieces about it are kept clear one by one). {uMin, uMax, zMin, zMax}.
	 */
	static double[] bedZone(CaravanSpec spec, CaravanCamp.Layout l) {
		double uIn = inner(spec, l), uF = Math.abs(l.frontX());
		return new double[] {uIn, uF + 0.45, l.z0() - 0.3, l.z0() + 3.0};
	}

	/**
	 * The head block for the cot of a camp (offsets from the body's block), the body at (bx, by, bz) turned {@code bodyYaw}:
	 * of the blocks about the best place, the one whose cot stays in its zone (out of the wheels, clear of the poles), the
	 * nearest the best place among those; null when none fits.
	 */
	public static int[] chooseBed(CaravanSpec spec, CaravanCamp.Layout l, double bx, double by, double bz, double bodyYaw) {
		return chooseBed(spec, l, "", bx, by, bz, bodyYaw);
	}

	/** The same for a caravan of type {@code typeId}: its cot on none of its pieces (its barrels, its table and stools...). */
	public static int[] chooseBed(CaravanSpec spec, CaravanCamp.Layout l, String typeId, double bx, double by, double bz, double bodyYaw) {
		double[] zone = bedZone(spec, l);
		double s = l.side();
		double idealU = zone[0] + COT_HALF_WIDTH + 0.06, idealZ = l.z0() + 1.3;
		List<Prop> around = props(spec, l, typeId, null, false, 0, 0, 0, 0);
		ShipPose pose = new ShipPose(bx, by, bz, bodyYaw);
		double yaw = ShipPose.wrapDegrees(cardinal(bodyYaw) - bodyYaw), r = Math.toRadians(yaw);
		double headX = s * idealU - Math.sin(r) * COT_HEAD, headZ = idealZ + Math.cos(r) * COT_HEAD;
		double[] w = pose.toWorld(headX, 0, headZ);
		int ox = (int) Math.floor(w[0]) - (int) Math.floor(bx), oz = (int) Math.floor(w[2]) - (int) Math.floor(bz);
		int[] best = null;
		double bestScore = Double.MAX_VALUE;
		// the cot turned across the body's way (its yaw far from a cardinal one) may stick out a little more beyond the awning
		for (int pass = 0; pass < 2 && best == null; pass++) {
			double[] z = pass == 0 ? zone : new double[] {zone[0], zone[1] + 0.6, zone[2] - 0.1, zone[3] + 0.3};
			for (int i = -2; i <= 2; i++) {
				for (int k = -2; k <= 2; k++) {
					Bed b = bed(bx, by, bz, bodyYaw, ox + i, oz + k);
					double out = outside(b, z, l) + (pass == 0 ? 0 : underRopes(cot(b, 0), l));
					if (out > 0.3 || onAPiece(cot(b, 0), around)) {
						continue;
					}
					double score = out * 20 + Math.hypot(b.x() - s * idealU, b.z() - idealZ);
					if (score < bestScore) {
						bestScore = score;
						best = new int[] {ox + i, oz + k};
					}
				}
			}
		}
		return best;
	}

	/** The awning's guy ropes low over the cot (from the poles' tops down to their pegs, see the camp's view): far out. */
	private static double underRopes(Prop cot, CaravanCamp.Layout l) {
		double s = l.side(), uF = Math.abs(l.frontX());
		for (double zp : new double[] {l.z0() + 0.12, l.z1() - 0.12}) {
			double dir = zp < l.zMid() ? -0.7 : 0.7;
			for (double t = 0.5; t <= 1.0001; t += 0.1) {
				if (cot.covers(s * (uF + 1.1 * t), zp + dir * t, 0.05)) {
					return 10;
				}
			}
		}
		return 0;
	}

	/** How far the cot's corners go out of its zone (summed, blocks); a pole within it: far out. */
	static double outside(Bed b, double[] zone, CaravanCamp.Layout l) {
		Prop p = cot(b, 0);
		double s = l.side(), out = 0;
		for (double[] c : p.corners(0)) {
			double u = c[0] * s;
			out += Math.max(0, zone[0] - u) + Math.max(0, u - zone[1]) + Math.max(0, zone[2] - c[1]) + Math.max(0, c[1] - zone[3]);
		}
		for (double z : new double[] {l.z0() + 0.12, l.z1() - 0.12}) {
			if (p.covers(l.frontX(), z, 0.14)) {
				out += 10;
			}
		}
		return out;
	}

	/** Would the cot stand on a piece of the awning's (its barrels, its table, its stools, its sacks, its lantern...)? */
	private static boolean onAPiece(Prop cot, List<Prop> around) {
		for (Prop p : around) {
			// the table, its stools and the sacks move forwards for it (see props)
			boolean moves = p.kind() == Kind.TABLE || p.kind() == Kind.STOOL || p.kind() == Kind.SACKS || p.kind() == Kind.OIL_BARREL;
			if (!moves && p.kind() != Kind.RUG && p.kind() != Kind.LINE && p.kind() != Kind.HAY && p.kind() != Kind.TROUGH && cot.overlaps(p, 0.03)) {
				return true;
			}
		}
		return false;
	}

	static Prop cot(Bed b, int variant) {
		return new Prop(Kind.COT, b.x(), 0, b.z(), b.yaw(), COT_HALF_WIDTH, COT_HALF_LENGTH, Math.max(0.2, b.top() + 0.12), 4, variant, -1, false);
	}

	// ------------------------------------------------------------------ the pieces

	/** The inner edge of the camp's pieces beside the body (out of its wheels), along its side. */
	static double inner(CaravanSpec spec, CaravanCamp.Layout l) {
		double[] b = spec.bodyBounds();
		double widest = Math.max(Math.abs(b[0]), Math.abs(b[3]));
		if (!(widest < 10)) {
			widest = l.halfWidth() + 0.4;
		}
		return Math.max(l.halfWidth() + 0.42, widest + 0.08);
	}

	/** The variant of a caravan's pieces (its theme). */
	static int theme(String typeId) {
		return switch (typeId == null ? "" : typeId) {
			case "royale" -> ROYAL;
			case "druide" -> MOSS;
			case "ruines" -> WORN;
			case "arcanique" -> ARCANE;
			case "archimage" -> ARCHMAGE;
			default -> PLAIN;
		};
	}

	/**
	 * The furniture of a camp, in the body's frame: the awning's (fixed by the layout), the cot's ({@code bed}, null: none),
	 * the fire's (about {@code fireX, fireY, fireZ}, its ground's height {@code fireY}; none without {@code fire}), the
	 * horse's (by the stake, its ground {@code stakeY}). A piece of the fire that would stand on another is left out.
	 */
	public static List<Prop> props(CaravanSpec spec, CaravanCamp.Layout l, String typeId, Bed bed, boolean fire, double fireX, double fireY,
			double fireZ, double stakeY) {
		String id = typeId == null ? "" : typeId;
		int theme = theme(id);
		double s = l.side();
		double uIn = inner(spec, l), uF = Math.abs(l.frontX()), z0 = l.z0(), z1 = l.z1();
		List<Prop> out = new ArrayList<>(24);
		// the rug under the awning
		double ru0 = Math.abs(l.wallX()) + 0.35, ru1 = uF - 0.05;
		out.add(new Prop(Kind.RUG, s * (ru0 + ru1) / 2, 0, (z0 + z1) / 2, 0, (ru1 - ru0) / 2, (z1 - z0) / 2 - 0.1, 0.02, 0, theme, -1, false));
		// the rear row against the wall, behind the cot: the trunk's barrel, the water's, the ale's lying on its cradle (the rum's)
		double zr = z0 - 0.6;
		out.add(new Prop(Kind.BARREL_STORE, s * (uIn + BARREL), 0, zr, 0, BARREL, BARREL, BARREL_HEIGHT, 1, theme, -1, false));
		out.add(new Prop(Kind.BARREL_WATER, s * (uIn + BARREL + 0.78), 0, zr, 0, BARREL, BARREL, BARREL_HEIGHT, 2, theme, -1, false));
		if ("corsaire".equals(id)) {
			// three barrels of rum, two lying side by side, one on them (their axes along the body)
			out.add(new Prop(Kind.RUM_BARRELS, s * (uIn + 2.3), 0, zr, 0, 0.75, 0.45, 1.3, 3, theme, -1, false));
		} else {
			// lying across, its tap outwards
			out.add(new Prop(Kind.BARREL_ALE, s * (uIn + 2.0), 0, zr, ShipPose.yawOf(s, 0), 0.38, 0.45, 0.85, 3, theme, -1, false));
		}
		Prop cot = bed == null ? null : cot(bed, theme);
		if (cot != null) {
			out.add(cot);
		}
		// the table at the front end, its two stools, the sacks by the wall in front of it (the oil barrel of the engineers):
		// moved forwards as far as the cot needs (it is set on the world's grid), those that still cannot clear it left out
		boolean engineers = "ingenieur".equals(id) || "industrielle".equals(id);
		List<Prop> group = null;
		for (int step = 0; step <= 16 && group == null; step++) {
			List<Prop> g = frontGroup(s, uIn, uF, z0 + step * 0.05, theme, engineers);
			if (cot == null || !onAny(cot, g)) {
				group = g;
			}
		}
		if (group == null) {
			group = new ArrayList<>(frontGroup(s, uIn, uF, z0, theme, engineers));
			group.removeIf(p -> p.overlaps(cot, 0.03));
		}
		int seat = 0;
		for (Prop p : group) {
			out.add(p.role() == Role.SEAT ? withSeat(p, seat++) : p);
		}
		// the lantern hanging from the front pole (on its arm, inwards), the line under the rear edge
		out.add(new Prop(Kind.LANTERN, s * uF, 0, z1 - 0.42, 0, 0.12, 0.12, 1.9, 9, theme, -1, false));
		double lu0 = Math.abs(l.wallX()) + 0.05, lu1 = uF - 0.05;
		out.add(new Prop(Kind.LINE, s * (lu0 + lu1) / 2, 0, z0 + 0.14, 0, (lu1 - lu0) / 2, 0.05, 2.0, 10, theme, -1, false));
		// each caravan its own, out at the awning's rear corner
		Kind corner = switch (id) {
			case "guerrier" -> Kind.GRINDSTONE;
			case "arcanique" -> Kind.BREWING;
			case "archimage" -> Kind.LECTERN;
			case "chasseur_dragons" -> Kind.RACK;
			case "ingenieur" -> Kind.WORKBENCH;
			case "industrielle" -> Kind.ANVIL;
			case "ruines" -> Kind.COBWEB;
			default -> null;
		};
		if (corner != null) {
			out.add(new Prop(corner, s * (uF + 0.3), 0, z0 - 1.58, ShipPose.yawOf(s, 0), corner == Kind.RACK ? 0.55 : 0.4, 0.3, 1.0, 11, theme, -1,
					false));
		}
		// the horse's hay and trough by the stake (its side, out of its ways)
		double[] hay = hay(l), trough = trough(l);
		out.add(new Prop(Kind.HAY, hay[0], stakeY, hay[1], 0, 0.45, 0.45, 0.55, 12, theme, -1, false));
		out.add(new Prop(Kind.TROUGH, trough[0], stakeY, trough[1], 0, 0.3, 0.7, 0.5, 13, theme, -1, false));
		// about the fire
		if (fire) {
			List<Prop> fixed = new ArrayList<>(out);
			List<Prop> about = new ArrayList<>(8);
			Kind cook = switch (id) {
				case "guerrier", "corsaire", "chasseur_dragons" -> Kind.SPIT;
				case "arcanique", "archimage" -> Kind.CAULDRON;
				default -> Kind.POT;
			};
			about.add(new Prop(cook, fireX, fireY, fireZ, cook == Kind.SPIT ? ShipPose.yawOf(0, 1) : 0, cook == Kind.SPIT ? 0.75 : 0.6, 0.25, 1.6, 0,
					theme, -1, true));
			about.add(fireSeat(fireX, fireY, fireZ, fireX + s * 1.3, fireZ - 0.45, theme));
			about.add(fireSeat(fireX, fireY, fireZ, fireX + s * 0.4, fireZ + 1.35, theme));
			about.add(new Prop(Kind.WOODPILE, fireX + s * 1.15, fireY, fireZ - 1.8, ShipPose.yawOf(s, 0), 0.35, 0.5, 0.7, 3, theme, -1, true));
			about.add(new Prop(Kind.CHOPPING, fireX + s * 2.05, fireY, fireZ - 0.85, 25, 0.28, 0.28, 0.5, 4, theme, -1, true));
			if ("chasseur_dragons".equals(id)) {
				about.add(new Prop(Kind.TROPHY, fireX + s * 1.6, fireY, fireZ + 1.45, ShipPose.yawOf(fireX - (fireX + s * 1.6), -1.45), 0.3, 0.3, 1.6, 5,
						theme, -1, true));
			} else if ("guerrier".equals(id)) {
				about.add(new Prop(Kind.RACK, fireX + s * 1.6, fireY, fireZ + 1.45, ShipPose.yawOf(-s, 0), 0.55, 0.3, 1.2, 5, theme, -1, true));
			}
			// the cocher's own log (drawn with the camp since 1.49.0) is kept clear too
			Prop cocher = new Prop(Kind.LOG_SEAT, fireX - s * 0.45, fireY, fireZ - 1.35, 0, 0.5, 0.25, LOG_HEIGHT, 0, theme, -1, true);
			for (Prop p : about) {
				boolean clear = !p.overlaps(cocher, 0.08) || p.kind() == cook;
				for (Prop f : fixed) {
					if (clear && f.kind() != Kind.RUG && p.overlaps(f, 0.1)) {
						clear = false;
					}
				}
				if (clear && p.kind() != cook && (l.inBody(p.x(), p.z(), 0.4) || l.underAwning(p.x(), p.z(), -0.2))) {
					clear = false;
				}
				if (clear) {
					if (p.role() == Role.SEAT) {
						p = withSeat(p, seat++);
					}
					out.add(p);
				}
			}
		}
		return Collections.unmodifiableList(out);
	}

	/** The table and its stools, the sacks (the oil barrel), the awning's rear end at {@code z0}. */
	private static List<Prop> frontGroup(double s, double uIn, double uF, double z0, int theme, boolean engineers) {
		double zF = z0 + 2.75, tu = uF - 0.72, tz = zF + 0.4;
		List<Prop> g = new ArrayList<>(4);
		g.add(new Prop(Kind.TABLE, s * tu, 0, tz, 0, 0.36, 0.36, 0.8, 5, theme, -1, false));
		g.add(new Prop(Kind.STOOL, s * (uIn + 0.3), 0, tz, ShipPose.yawOf(s, 0), 0.22, 0.22, STOOL_HEIGHT, 6, theme, 0, false));
		g.add(new Prop(Kind.STOOL, s * tu, 0, tz + 0.78, 180, 0.22, 0.22, STOOL_HEIGHT, 7, theme, 1, false));
		if (engineers) {
			g.add(new Prop(Kind.OIL_BARREL, s * (uIn + 0.34), 0, zF + 1.02, 0, 0.34, 0.34, BARREL_HEIGHT, 8, theme, -1, false));
		} else {
			g.add(new Prop(Kind.SACKS, s * (uIn + 0.3), 0, zF + 1.0, ShipPose.yawOf(s, 0), 0.28, 0.3, 0.55, 8, theme, -1, false));
		}
		return g;
	}

	private static boolean onAny(Prop p, List<Prop> others) {
		for (Prop o : others) {
			if (p.overlaps(o, 0.03)) {
				return true;
			}
		}
		return false;
	}

	private static Prop withSeat(Prop p, int seat) {
		return new Prop(p.kind(), p.x(), p.y(), p.z(), p.yaw(), p.halfX(), p.halfZ(), p.height(), p.order(), p.variant(), seat, p.fire());
	}

	/** A log to sit on by the fire, across the way to it (its seat facing the fire). */
	private static Prop fireSeat(double fireX, double fireY, double fireZ, double x, double z, int theme) {
		double yaw = ShipPose.yawOf(fireX - x, fireZ - z);
		return new Prop(Kind.LOG_SEAT, x, fireY, z, yaw, 0.5, 0.22, LOG_HEIGHT, 1, theme, 0, true);
	}

	/** The hay's middle by the stake (the body's frame). */
	public static double[] hay(CaravanCamp.Layout l) {
		return new double[] {l.stakeX() - l.side() * 2.2, l.stakeZ() - 1.4};
	}

	/**
	 * The trough's middle by the stake (the body's frame), its length along the body: out beyond the stake, not in front of
	 * it (the horse coming out of its shafts goes by there to its stake).
	 */
	public static double[] trough(CaravanCamp.Layout l) {
		return new double[] {l.stakeX() - l.side() * 2.6, l.stakeZ() + 2.2};
	}

	/** Where the horse eats its hay: its origin, then its yaw facing it {x, z, yaw}. */
	public static double[] eatSpot(CaravanCamp.Layout l) {
		double[] h = hay(l);
		return new double[] {h[0], h[1] + EAT_REACH, 180};
	}

	/** Where the horse drinks at its trough: its origin, then its yaw facing it {x, z, yaw}. */
	public static double[] drinkSpot(CaravanCamp.Layout l) {
		double[] t = trough(l);
		return new double[] {t[0] + l.side() * EAT_REACH, t[1], 90 * l.side()};
	}

	/** The seats of the furniture (in their order: {@link Prop#seat}). */
	public static List<Prop> seats(List<Prop> props) {
		List<Prop> out = new ArrayList<>(6);
		for (Prop p : props) {
			if (p.role() == Role.SEAT && p.seat() >= 0) {
				while (out.size() <= p.seat()) {
					out.add(null);
				}
				out.set(p.seat(), p);
			}
		}
		out.removeIf(java.util.Objects::isNull);
		return out;
	}

	/** The piece of a kind, or null. */
	public static Prop find(List<Prop> props, Kind kind) {
		for (Prop p : props) {
			if (p.kind() == kind) {
				return p;
			}
		}
		return null;
	}

	/** Where a player sits on a piece: {x, y, z, yaw} (the body's frame), facing the way of the seat (the cot: outwards). */
	public static double[] sitting(Prop p, int side) {
		if (p.kind() == Kind.COT) {
			double[] at = p.body(side * Math.cos(Math.toRadians(p.yaw())) >= 0 ? 0.1 : -0.1, -0.15);
			double yaw = ShipPose.yawOf(side, 0);
			return new double[] {at[0], p.y() + p.height() - 0.12, at[1], yaw};
		}
		return new double[] {p.x(), p.y() + p.height(), p.z(), p.yaw()};
	}

	// ------------------------------------------------------------------ the pitching and the folding

	/**
	 * How much of a piece shows (0 put away .. 1 out) at {@code elapsed} ticks into {@code phase}: one after the other
	 * from {@link #PITCH_FROM} at the pitching, all of them while the camp stands, back in the reverse order within
	 * {@link #FOLD_SPAN} at the folding. {@code count}: the pieces of the camp's awning and horse (those of the fire come
	 * and go with it).
	 */
	public static double shown(int order, int count, int phase, double elapsed) {
		int n = Math.max(1, count);
		switch (phase) {
			case CaravanCamp.PITCHING: {
				double from = PITCH_FROM + order * (PITCH_SPAN / (double) n);
				return CaravanCamp.smooth((elapsed - from) / POP_TICKS);
			}
			case CaravanCamp.UP:
				return 1;
			case CaravanCamp.FOLDING: {
				double from = (n - 1 - Math.min(order, n - 1)) * (FOLD_SPAN / (double) n);
				return 1 - CaravanCamp.smooth((elapsed - from) / (POP_TICKS - 1.0));
			}
			default:
				return 0;
		}
	}

	/** The pieces of the awning and the horse (not the fire's): the count for {@link #shown}. */
	public static int fixedCount(List<Prop> props) {
		int max = 0;
		for (Prop p : props) {
			if (!p.fire()) {
				max = Math.max(max, p.order() + 1);
			}
		}
		return max;
	}

	// ------------------------------------------------------------------ solid, in the way, clicked

	/** The solid boxes of the pieces (the body's frame, as {@link CaravanHull#boxes}): one per solid piece. */
	public static List<CaravanHull.OBox> solidBoxes(List<Prop> props, ShipPose body) {
		List<CaravanHull.OBox> out = new ArrayList<>(props.size());
		for (Prop p : props) {
			if (!p.solid()) {
				continue;
			}
			double[] w = body.toWorld(p.x(), p.y(), p.z());
			ShipPose pose = new ShipPose(w[0], w[1], w[2], body.yaw() + p.yaw());
			out.add(new CaravanHull.OBox(pose, -p.halfX(), 0, -p.halfZ(), p.halfX(), p.height(), p.halfZ(), true));
		}
		return CaravanHull.cached ? new CaravanHull.Solid(out) : out;
	}

	/**
	 * Is (x, z) of the body's frame in the way of the horse (a solid piece, grown by {@code margin})? The pieces of the
	 * awning and the fire are out of its reach anyway; its hay and trough are not.
	 */
	public static boolean inTheWay(List<Prop> props, double x, double z, double margin) {
		for (Prop p : props) {
			if (p.solid() && p.covers(x, z, margin)) {
				return true;
			}
		}
		return false;
	}

	/** Does the straight way from one point to another keep clear of the solid pieces (grown by {@code margin})? */
	public static boolean wayClear(List<Prop> props, double x0, double z0, double x1, double z1, double margin) {
		double d = Math.hypot(x1 - x0, z1 - z0);
		int n = Math.max(1, (int) Math.ceil(d / 0.3));
		for (int i = 0; i <= n; i++) {
			double t = i / (double) n;
			if (inTheWay(props, x0 + (x1 - x0) * t, z0 + (z1 - z0) * t, margin)) {
				return false;
			}
		}
		return true;
	}

	/**
	 * The piece a look from the eye (body's frame, {@code d} any length) meets first within {@code reach}, among those a
	 * click does something with: its index in the list, -1 when none; {@code hit[0]} its distance.
	 */
	public static int pick(List<Prop> props, double ex, double ey, double ez, double dx, double dy, double dz, double reach, double[] hit) {
		double len = Math.sqrt(dx * dx + dy * dy + dz * dz);
		if (!(len > 1e-9)) {
			return -1;
		}
		double ux = dx / len, uy = dy / len, uz = dz / len;
		int best = -1;
		double bestT = reach;
		for (int i = 0; i < props.size(); i++) {
			Prop p = props.get(i);
			if (p.role() == Role.NONE) {
				continue;
			}
			double t = enter(p, ex, ey, ez, ux, uy, uz);
			if (t >= 0 && t <= bestT) {
				bestT = t;
				best = i;
			}
		}
		if (hit != null && hit.length > 0) {
			hit[0] = best < 0 ? Double.NaN : bestT;
		}
		return best;
	}

	/** How far a look from the eye (body's frame, unit {@code u}) goes before it meets the body's boxes; {@code reach} when it misses them. */
	public static double hitBody(List<double[]> boxes, double ex, double ey, double ez, double ux, double uy, double uz, double reach) {
		double best = reach;
		double[] org = {ex, ey, ez}, dir = {ux, uy, uz};
		for (double[] b : boxes) {
			double t = slab(org, dir, new double[] {b[0], b[1], b[2]}, new double[] {b[3], b[4], b[5]});
			if (t >= 0 && t < best) {
				best = t;
			}
		}
		return best;
	}

	/** Where a ray enters an axis-aligned box, -1 when it misses it (0 from inside). */
	static double slab(double[] org, double[] dir, double[] lo, double[] hi) {
		double t0 = 0, t1 = Double.MAX_VALUE;
		for (int a = 0; a < 3; a++) {
			if (Math.abs(dir[a]) < 1e-9) {
				if (org[a] < lo[a] || org[a] > hi[a]) {
					return -1;
				}
				continue;
			}
			double ta = (lo[a] - org[a]) / dir[a], tb = (hi[a] - org[a]) / dir[a];
			if (ta > tb) {
				double t = ta;
				ta = tb;
				tb = t;
			}
			t0 = Math.max(t0, ta);
			t1 = Math.min(t1, tb);
			if (t0 > t1) {
				return -1;
			}
		}
		return t0;
	}

	/** Where a ray (unit, body's frame) enters a piece's box (a little widened: a stool is small), -1 when it misses it. */
	static double enter(Prop p, double ex, double ey, double ez, double ux, double uy, double uz) {
		double[] o = p.local(ex, ez);
		double r = Math.toRadians(p.yaw()), c = Math.cos(r), s = Math.sin(r);
		double lx = ux * c + uz * s, lz = -ux * s + uz * c;
		double pad = p.role() == Role.SEAT ? 0.12 : 0.04;
		double[] lo = {-p.halfX() - pad, p.y(), -p.halfZ() - pad}, hi = {p.halfX() + pad, p.y() + Math.max(p.height(), 0.3) + pad, p.halfZ() + pad};
		double[] org = {o[0], ey, o[1]}, dir = {lx, uy, lz};
		if (p.kind() == Kind.POT || p.kind() == Kind.CAULDRON || p.kind() == Kind.SPIT) {
			// the pot over the fire: its own height, not the fire's block under it
			lo[1] = p.y() + 0.55;
		}
		return slab(org, dir, lo, hi);
	}

	// ------------------------------------------------------------------ the seats as synced

	/**
	 * Who sits where at the camp, one number for the clients: for each passenger's seat of the caravan (1..4) a place, 0:
	 * his own seat inside, 1: on the cot, 2..7: the camp's seat {@code place - 2}. Three bits each.
	 */
	public static int place(int places, int seat) {
		return seat < 1 || seat > 4 ? 0 : (places >> (3 * (seat - 1))) & 7;
	}

	public static int withPlace(int places, int seat, int place) {
		if (seat < 1 || seat > 4) {
			return places;
		}
		int shift = 3 * (seat - 1);
		return (places & ~(7 << shift)) | ((place & 7) << shift);
	}

	/** The places packed at the end of the horse's number (bits 47 to 58). */
	public static long withPlaces(long horse, int places) {
		return (horse & ~(0xFFFL << 47)) | ((long) (places & 0xFFF) << 47);
	}

	public static int places(long horse) {
		return (int) ((horse >>> 47) & 0xFFF);
	}

	/** The camp's places: 1 the cot, 2.. the seats. */
	public static final int ON_COT = 1, FIRST_SEAT = 2, MAX_SEATS = 6;
}
