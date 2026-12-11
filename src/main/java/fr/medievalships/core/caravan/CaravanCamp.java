package fr.medievalships.core.caravan;

import java.util.List;
import java.util.random.RandomGenerator;

import fr.medievalships.core.ShipPose;

/**
 * The caravan's camp, the bivouac (1.49.0, team B), its pure rules: the phases, what the clients are told (two numbers),
 * the layout drawn from the body's boxes (the awning's side, its poles, the fire, the stake of the horse's lead), the
 * awning's canvas at each moment of its unfolding, the unhitched horse's steps on its lead.
 *
 * <ul>
 * <li>{@link #PITCHING}: the horse steps out of the shafts (they go down to the ground), the awning unrolls from the
 * eave; {@link #UP}: the camp stands, the fire burns, the horse grazes on its lead; {@link #FOLDING}: the awning rolls
 * up, the horse comes back and backs into the shafts; then {@link #NONE} again;</li>
 * <li>the frame is the body's (+z forward, +x to its left), heights from its ground; the horse's yaw is given from the
 * body's, positive to its right (as the articulation).</li>
 * </ul>
 */
public final class CaravanCamp {
	public static final int NONE = 0, PITCHING = 1, UP = 2, FOLDING = 3;
	/** What the unhitched horse does ({@link Horse#activity}). */
	public static final int IDLE = 0, WALK = 1, GRAZE = 2, DRINK = 3, BACK = 4;
	/** The pitching: the horse steps out first, the awning unrolls from this tick for {@link #AWNING_TICKS}. */
	public static final int AWNING_FROM = 15, AWNING_TICKS = 45, PITCH_TICKS = AWNING_FROM + AWNING_TICKS;
	/** The folding: the awning rolls up in so many ticks; the camp ends when the horse is back in the shafts too. */
	public static final int FOLD_AWNING_TICKS = 40;
	/** Whatever stopped the horse on its way back, it is in the shafts again by then (ticks). */
	public static final int FOLD_MAX_TICKS = 400;
	/** The lead (blocks): the horse never goes farther from its stake. */
	public static final double LEAD = 4.5;
	/** Its owner farther than this (blocks, on the ground) and the camp folds. */
	public static final double FOLD_DISTANCE = 48;
	/** The awning: its depth out from the wall, the height of its eave and of its poles, its longest length (blocks). */
	public static final double AWNING_DEPTH = 2.6, EAVE_HEIGHT = 2.75, POLE_HEIGHT = 2.1, AWNING_MAX_LENGTH = 3.6;
	/** The fire stands so far in front of the awning's edge (blocks). */
	public static final double FIRE_BEYOND = 1.8;
	/** The horse's walk and its steps backwards into the shafts (blocks per tick), its turning (degrees per tick). */
	public static final double WALK_SPEED = 0.07, BACK_SPEED = 0.035, TURN_RATE = 9;
	/** Close enough to a point to be there (blocks). */
	public static final double ARRIVED = 0.12;
	/** The horse clear of the shafts' tips by so much before it turns away (blocks, its origin from the tips). */
	public static final double CLEAR = 1.7;
	/** The stake of the lead: so far out from the body's side, so far back from where the horse leaves the shafts. */
	static final double STAKE_OUT = 1.4, STAKE_BACK = 2.6;
	/** The waypoint beside the stake, outward (blocks). */
	static final double STAKE_VIA = 0.8;
	/** 1.49.2 (équipe B): the horse stops no nearer a solid piece of the furniture (its middle, blocks: its half length). */
	static final double PROP_ROOM = 1.25;
	/**
	 * 1.49.2 (équipe B): the free horse's places keep so far from the line of its shafts (the hitch to their tips: its body,
	 * a little longer than a block from its origin either way, clear of them); its ways so far from where it is hitched, or
	 * at least no nearer than where they start (leaving its shafts, it goes away from them) (blocks).
	 */
	public static final double SHAFTS_ROOM = 2.4, HITCH_WAY = 2.3;
	/**
	 * 1.49.2 (équipe B): the horse walks out so far beyond the shafts' tips (its origin) before it turns away, and comes back
	 * there before it backs in ({@link #CLEAR} in 1.49.0, which still places the stake): from there its ways keep
	 * {@link #HITCH_WAY} from where it is hitched.
	 */
	public static final double EXIT = 2.0;

	private CaravanCamp() {
	}

	// ------------------------------------------------------------------ what the clients are told

	/**
	 * The camp's state, one number for the clients: its phase, its side ({@code side} +1: the body's left, -1: its right),
	 * the cocher sitting by the fire, the fire's block (an offset from the body's block, {@code fire} false: none), the
	 * height of the stake's ground (eighths of a block from the body's) and the world tick its phase began; 1.49.2 (équipe
	 * B): whether it is furnished ({@link CaravanCampProps}) and has its cot, the cot's head block (an offset from the
	 * body's block).
	 */
	public record State(int phase, int side, boolean cocherAtFire, boolean fire, int fireDx, int fireDy, int fireDz, int stakeDy8, long since,
			boolean furnished, boolean bed, int bedDx, int bedDz) {
		public static final State OFF = new State(NONE, 1, false, false, 0, 0, 0, 0, 0);
		/** 1.49.2 (équipe B): 22 bits of the tick (the phases that count it last seconds), the rest for the furniture. */
		static final long SINCE_MASK = (1L << 22) - 1;

		/** A camp without its furniture (1.49.0). */
		public State(int phase, int side, boolean cocherAtFire, boolean fire, int fireDx, int fireDy, int fireDz, int stakeDy8, long since) {
			this(phase, side, cocherAtFire, fire, fireDx, fireDy, fireDz, stakeDy8, since, false, false, 0, 0);
		}

		public boolean active() {
			return phase != NONE;
		}

		public long pack() {
			long v = phase & 3;
			v |= (side < 0 ? 1L : 0L) << 2;
			v |= (cocherAtFire ? 1L : 0L) << 3;
			v |= (fire ? 1L : 0L) << 4;
			v |= (long) (clampInt(fireDx, -63, 63) + 64) << 5;
			v |= (long) (clampInt(fireDy, -31, 31) + 32) << 12;
			v |= (long) (clampInt(fireDz, -63, 63) + 64) << 18;
			v |= (long) (clampInt(stakeDy8, -63, 63) + 64) << 25;
			v |= (since & SINCE_MASK) << 32;
			v |= (furnished ? 1L : 0L) << 54;
			v |= (bed ? 1L : 0L) << 55;
			v |= (long) (clampInt(bedDx, -8, 7) + 8) << 56;
			v |= (long) (clampInt(bedDz, -8, 7) + 8) << 60;
			return v;
		}

		public static State unpack(long v) {
			int phase = (int) (v & 3);
			int side = ((v >> 2) & 1) == 1 ? -1 : 1;
			boolean cocher = ((v >> 3) & 1) == 1, fire = ((v >> 4) & 1) == 1;
			int dx = (int) ((v >> 5) & 127) - 64, dy = (int) ((v >> 12) & 63) - 32, dz = (int) ((v >> 18) & 127) - 64;
			int stake = (int) ((v >> 25) & 127) - 64;
			long since = (v >>> 32) & SINCE_MASK;
			boolean furnished = ((v >>> 54) & 1) == 1, bed = ((v >>> 55) & 1) == 1;
			int bx = (int) ((v >>> 56) & 15) - 8, bz = (int) ((v >>> 60) & 15) - 8;
			return new State(phase, side, cocher, fire, dx, dy, dz, stake, since, furnished, bed, bx, bz);
		}

		/** The ticks since its phase began, at world tick {@code now}. */
		public int elapsed(long now) {
			return (int) Math.min(Integer.MAX_VALUE, ((now & SINCE_MASK) - since) & SINCE_MASK);
		}

		public State withPhase(int p, long now) {
			return new State(p, side, cocherAtFire, fire, fireDx, fireDy, fireDz, stakeDy8, now & SINCE_MASK, furnished, bed, bedDx, bedDz);
		}

		public State withFire(boolean f, int dx, int dy, int dz) {
			return new State(phase, side, cocherAtFire, f, dx, dy, dz, stakeDy8, since, furnished, bed, bedDx, bedDz);
		}

		public State withCocher(boolean c) {
			return new State(phase, side, c, fire, fireDx, fireDy, fireDz, stakeDy8, since, furnished, bed, bedDx, bedDz);
		}

		/** 1.49.2 (équipe B): furnished or not, with its cot (its head block's offsets) or not. */
		public State withFurniture(boolean f, boolean b, int dx, int dz) {
			return new State(phase, side, cocherAtFire, fire, fireDx, fireDy, fireDz, stakeDy8, since, f, f && b, f && b ? dx : 0, f && b ? dz : 0);
		}
	}

	/**
	 * The unhitched horse, one number for the clients: its origin in the body's frame (x, its ground's height, z), its yaw
	 * from the body's (degrees, positive to the right), what it does, and whether it is out of the shafts at all.
	 */
	public record Horse(double x, double y, double z, float yaw, int activity, boolean out) {
		public static final Horse IN = new Horse(0, 0, 0, 0, IDLE, false);
		private static final double XZ = 32, Y = 32;

		public long pack() {
			long v = (long) (clampInt((int) Math.round(x * XZ), -2047, 2047) + 2048);
			v |= (long) (clampInt((int) Math.round(z * XZ), -2047, 2047) + 2048) << 12;
			v |= (long) (clampInt((int) Math.round(y * Y), -511, 511) + 512) << 24;
			v |= (long) (Math.floorMod((int) Math.round(ShipPose.wrapDegrees(yaw) * 512 / 360.0), 512)) << 34;
			v |= (long) (activity & 7) << 43;
			v |= (out ? 1L : 0L) << 46;
			return v;
		}

		public static Horse unpack(long v) {
			double x = ((int) (v & 4095) - 2048) / XZ, z = ((int) ((v >> 12) & 4095) - 2048) / XZ;
			double y = ((int) ((v >> 24) & 1023) - 512) / Y;
			int yawStep = (int) ((v >> 34) & 511);
			float yaw = (float) ShipPose.wrapDegrees(yawStep * 360.0 / 512);
			int act = (int) ((v >> 43) & 7);
			boolean out = ((v >> 46) & 1) == 1;
			return new Horse(x, y, z, yaw, act, out);
		}
	}

	// ------------------------------------------------------------------ the layout

	/**
	 * Where everything stands, in the body's frame: the awning along the wall of side {@code side} (its eave at
	 * {@code wallX}, {@code eaveY}, from {@code z0} to {@code z1}; its front edge at {@code frontX}, on poles {@code poleY}
	 * high), the fire's place, the stake of the lead (opposite the awning, by the front), the point the horse reaches clear
	 * of the shafts, the body's half width and its length's middle.
	 */
	public record Layout(int side, double wallX, double eaveY, double z0, double z1, double frontX, double poleY, double fireX, double fireZ,
			double stakeX, double stakeZ, double halfWidth, double zMin, double zMax, double floorY, double hitchX, double hitchZ, double tipsZ) {
		/** The middle of the awning's length. */
		public double zMid() {
			return (z0 + z1) / 2;
		}

		/** Is (x, z) under the awning (its full extent, open)? */
		public boolean underAwning(double x, double z, double margin) {
			double a = Math.min(wallX, frontX) - margin, b = Math.max(wallX, frontX) + margin;
			return x >= a && x <= b && z >= z0 - margin && z <= z1 + margin;
		}

		/** Is (x, z) in the body's footprint, grown by {@code margin}? */
		public boolean inBody(double x, double z, double margin) {
			return Math.abs(x) <= halfWidth + margin && z >= zMin - margin && z <= zMax + margin;
		}

		/** Is (x, z) between the shafts (from the hitch to their tips), grown by {@code margin}? */
		public boolean inShafts(double x, double z, double margin) {
			return Math.abs(x - hitchX) <= 0.75 + margin && z >= hitchZ - margin && z <= tipsZ + margin;
		}
	}

	/**
	 * The layout of a caravan's camp on side {@code side} (+1 its left, -1 its right) from its body's boxes ({minX, minY,
	 * minZ, maxX, maxY, maxZ} each), its hitch and its shafts' length. The walls are the boxes the height of a man crosses
	 * (y = 2) at least 1.5 long; the doors of the caravans are at their ends, never on a side, so either side may carry it.
	 */
	public static Layout layout(List<double[]> boxes, double[] hitch, double shaftLength, int side) {
		int s = side < 0 ? -1 : 1;
		double half = 0, zMin = Double.MAX_VALUE, zMax = -Double.MAX_VALUE, top = 0;
		double allMinZ = Double.MAX_VALUE, allMaxZ = -Double.MAX_VALUE, allHalf = 0;
		for (double[] b : boxes) {
			allMinZ = Math.min(allMinZ, b[2]);
			allMaxZ = Math.max(allMaxZ, b[5]);
			allHalf = Math.max(allHalf, Math.max(Math.abs(b[0]), Math.abs(b[3])));
			if (b[1] <= 2.0 && b[4] >= 2.0 && b[5] - b[2] >= 1.5) {
				half = Math.max(half, Math.max(Math.abs(b[0]), Math.abs(b[3])));
				zMin = Math.min(zMin, b[2]);
				zMax = Math.max(zMax, b[5]);
				top = Math.max(top, b[4]);
			}
		}
		if (half <= 0) {
			half = allHalf > 0 ? Math.min(allHalf, 1.4) : 1.2;
			zMin = allMinZ == Double.MAX_VALUE ? -2.5 : allMinZ;
			zMax = allMaxZ == -Double.MAX_VALUE ? 2.0 : allMaxZ;
			top = 3.2;
		}
		if (allMinZ == Double.MAX_VALUE) {
			allMinZ = zMin;
			allMaxZ = zMax;
		}
		double eave = clamp(Math.min(EAVE_HEIGHT, top - 0.2), 2.2, 3.0);
		double length = clamp(zMax - zMin - 0.4, 1.6, AWNING_MAX_LENGTH);
		double mid = (zMin + zMax) / 2;
		double wallX = s * (half + 0.03), frontX = s * (half + AWNING_DEPTH);
		double pole = Math.min(POLE_HEIGHT, eave - 0.45);
		double fireX = s * (half + AWNING_DEPTH + FIRE_BEYOND);
		double hx = hitch.length > 0 ? hitch[0] : 0, hz = hitch.length > 2 ? hitch[2] : allMaxZ;
		// the stake beside the shafts, so far back from where the horse leaves them that its lead reaches it there
		double tips = hz + Math.max(0.5, shaftLength);
		double stakeX = -s * (half + STAKE_OUT), stakeZ = Math.max(allMaxZ + 0.6, tips + CLEAR - STAKE_BACK);
		return new Layout(s, wallX, eave, mid - length / 2, mid + length / 2, frontX, pole, fireX, mid, stakeX, stakeZ, half, allMinZ, allMaxZ,
				floorY(boxes, mid), hx, hz, hz + Math.max(0.5, shaftLength));
	}

	/** The floor's height inside the body at its length's middle: the top of the lowest box under its middle (else 1.2). */
	static double floorY(List<double[]> boxes, double z) {
		double best = Double.NaN;
		for (double[] b : boxes) {
			if (b[0] <= 0 && b[3] >= 0 && b[2] <= z && b[5] >= z && b[4] < 2.0 && b[4] > 0.4) {
				best = Double.isNaN(best) ? b[4] : Math.max(best, b[4]);
			}
		}
		return Double.isNaN(best) ? 1.2 : best;
	}

	/** The point the horse reaches clear of the shafts (its origin), along its harness's line (articulation {@code art}). */
	public static double[] clearPoint(Layout l, double[] harness, double art) {
		double a = Math.toRadians(art);
		double beyond = Math.max(0.5, l.tipsZ() + EXIT - harness[1]);
		return new double[] {harness[0] - Math.sin(a) * beyond, harness[1] + Math.cos(a) * beyond};
	}

	// ------------------------------------------------------------------ the awning

	/** How far the awning is open (0 rolled up against the eave, 1 open) at {@code elapsed} ticks into {@code phase}. */
	public static double opening(int phase, int elapsed) {
		return switch (phase) {
			case PITCHING -> smooth((elapsed - AWNING_FROM) / (double) AWNING_TICKS);
			case UP -> 1;
			case FOLDING -> 1 - smooth(elapsed / (double) FOLD_AWNING_TICKS);
			default -> 0;
		};
	}

	/**
	 * The awning's front edge at an openness: {x, y} (the canvas goes out along the slope from the eave to the poles' tops,
	 * the poles walked out under it, standing).
	 */
	public static double[] frontEdge(Layout l, double open) {
		double e = clamp(open, 0, 1);
		return new double[] {l.wallX() + (l.frontX() - l.wallX()) * e, l.eaveY() + (l.poleY() - l.eaveY()) * e};
	}

	/**
	 * The canvas at an openness: (cols + 1) x (rows + 1) points {x, y, z} in the body's frame, row 0 along the eave, row
	 * {@code rows} the front edge, column 0 at {@code z0}. It sags a little between the eave and the edge, and between the
	 * poles along the edge.
	 */
	public static double[][] canvas(Layout l, double open, int cols, int rows) {
		int c = Math.max(1, cols), r = Math.max(1, rows);
		double[] edge = frontEdge(l, open);
		double e = clamp(open, 0, 1);
		double[][] out = new double[(c + 1) * (r + 1)][];
		for (int j = 0; j <= r; j++) {
			double u = j / (double) r;
			for (int i = 0; i <= c; i++) {
				double v = i / (double) c;
				double x = l.wallX() + (edge[0] - l.wallX()) * u;
				double y = l.eaveY() + (edge[1] - l.eaveY()) * u - 0.14 * e * Math.sin(Math.PI * u) - 0.07 * e * u * Math.sin(Math.PI * v);
				double z = l.z0() + (l.z1() - l.z0()) * v;
				out[j * (c + 1) + i] = new double[] {x, y, z};
			}
		}
		return out;
	}

	/** The default colour of an awning (0xRRGGBB): its caravan's canvas (the mean of its cloth's texture, a little brighter). */
	public static int cloth(String typeId) {
		return switch (typeId == null ? "" : typeId) {
			case "guerrier" -> 0xB8553A;
			case "druide" -> 0x86934A;
			case "arcanique" -> 0xA88E6A;
			case "archimage" -> 0xB47A62;
			case "corsaire" -> 0xA8472A;
			case "chasseur_dragons" -> 0x8A5246;
			case "ingenieur" -> 0x9C6230;
			case "industrielle" -> 0x75603F;
			case "ruines" -> 0x667037;
			default -> 0xA89462; // royale
		};
	}

	/** The awning's colour: its canvas's dye when it has one ({@link CaravanDyes}), else its own. */
	public static int cloth(String typeId, int dye) {
		return CaravanDyes.valid(dye) ? CaravanDyes.rgb(dye) : cloth(typeId);
	}

	// ------------------------------------------------------------------ the horse on its lead

	/** The world about the camp, in the body's frame (the server's blocks; a test's map). */
	public interface Ground {
		/** The height of the ground a horse could stand on at (x, z), from the body's; NaN where it cannot (water, a wall, a hole). */
		double height(double x, double z);

		/** Grass to graze at (x, z)? */
		boolean grass(double x, double z);

		/** Water to drink from beside (x, z)? NaN when none, else the yaw (from the body's) to face it. */
		double water(double x, double z);
	}

	/** Where the horse goes next and what it does there ({@code faceYaw} NaN: as it arrives). */
	public record Target(double x, double z, int activity, double faceYaw) {
	}

	/**
	 * A new place for the horse within its lead (never in the body, under the awning, between the shafts, by the fire, nor
	 * where the way there crosses the body): grass to graze by preference, now and then water to drink. Null when none is
	 * found (it stays where it is).
	 */
	public static Target pick(Layout l, Ground g, RandomGenerator r, double fromX, double fromZ, double fireX, double fireZ) {
		return pick(l, g, r, fromX, fromZ, fireX, fireZ, List.of());
	}

	/**
	 * 1.49.2 (équipe B): the same about the camp's furniture: never on a solid piece (its hay, its trough) nor through one
	 * ({@link CaravanCampProps#inTheWay}).
	 */
	public static Target pick(Layout l, Ground g, RandomGenerator r, double fromX, double fromZ, double fireX, double fireZ,
			List<CaravanCampProps.Prop> props) {
		return pick(l, g, r, fromX, fromZ, fireX, fireZ, props, null);
	}

	/**
	 * 1.49.2 (équipe B): the same, its harness where it is ({@code harness}: where it is hitched, {x, z} in the body's frame,
	 * {@link CaravanMotion#horseLocal}; null: straight, not looked at): the place clear of the shafts ({@link #SHAFTS_ROOM}),
	 * the way there away from where it is hitched ({@link #HITCH_WAY}).
	 */
	public static Target pick(Layout l, Ground g, RandomGenerator r, double fromX, double fromZ, double fireX, double fireZ,
			List<CaravanCampProps.Prop> props, double[] harness) {
		Target best = null;
		double bestScore = -1;
		for (int i = 0; i < 24; i++) { // 1.49.2 (équipe B): 24 tries (14 before), the shafts kept farther
			double a = r.nextDouble() * Math.PI * 2, d = Math.sqrt(r.nextDouble()) * (LEAD - 0.5);
			double x = l.stakeX() + Math.cos(a) * d, z = l.stakeZ() + Math.sin(a) * d;
			if (!clear(l, x, z, fireX, fireZ, harness) || !wayClear(l, fromX, fromZ, x, z) || !hitchWayClear(harness, fromX, fromZ, x, z)) {
				continue;
			}
			if (!props.isEmpty() && (CaravanCampProps.inTheWay(props, x, z, PROP_ROOM) || !CaravanCampProps.wayClear(props, fromX, fromZ, x, z, 0.55))) {
				continue;
			}
			double h = g.height(x, z);
			if (Double.isNaN(h) || Math.abs(h) > 2.5) {
				continue;
			}
			double water = g.water(x, z);
			boolean grass = g.grass(x, z);
			double score = (grass ? 2 : 0) + (Double.isNaN(water) ? 0 : 1.5) + r.nextDouble();
			if (score > bestScore) {
				bestScore = score;
				int act = !Double.isNaN(water) && r.nextDouble() < 0.45 ? DRINK : grass ? GRAZE : IDLE;
				best = new Target(x, z, act, act == DRINK ? water : Double.NaN);
			}
		}
		return best;
	}

	/** May the horse stand at (x, z)? Not in the body nor under the awning nor between the shafts, away from the fire. */
	public static boolean clear(Layout l, double x, double z, double fireX, double fireZ) {
		return clear(l, x, z, fireX, fireZ, null);
	}

	/** 1.49.2 (équipe B): the same, its harness where it is ({@code harness}, null: straight): its body clear of the shafts ({@link #SHAFTS_ROOM}). */
	public static boolean clear(Layout l, double x, double z, double fireX, double fireZ, double[] harness) {
		return !l.inBody(x, z, 1.2) && !l.underAwning(x, z, 1.0) && !l.inShafts(x, z, 0.6) && Math.hypot(x - fireX, z - fireZ) > 2.6
				&& Math.hypot(x - l.stakeX(), z - l.stakeZ()) <= LEAD && fromShafts(l, harness, x, z) >= SHAFTS_ROOM;
	}

	/**
	 * 1.49.2 (équipe B): how far (x, z) is from the line of the shafts: from the hitch to their tips, turned towards where the
	 * horse is hitched ({@code harness}, null: straight ahead).
	 */
	public static double fromShafts(Layout l, double[] harness, double x, double z) {
		double dx = 0, dz = 1;
		if (harness != null) {
			double hx = harness[0] - l.hitchX(), hz = harness[1] - l.hitchZ(), n = Math.hypot(hx, hz);
			if (n > 1e-6) {
				dx = hx / n;
				dz = hz / n;
			}
		}
		double px = x - l.hitchX(), pz = z - l.hitchZ();
		double t = clamp(px * dx + pz * dz, 0, Math.max(0, l.tipsZ() - l.hitchZ()));
		return Math.hypot(px - dx * t, pz - dz * t);
	}

	/**
	 * 1.49.2 (équipe B): does the straight way from one point to another keep {@link #HITCH_WAY} from where the horse is
	 * hitched ({@code harness}; null: yes), or at least come no nearer to it than where it starts?
	 */
	public static boolean hitchWayClear(double[] harness, double x0, double z0, double x1, double z1) {
		if (harness == null) {
			return true;
		}
		double from = Math.hypot(x0 - harness[0], z0 - harness[1]);
		double d = Math.hypot(x1 - x0, z1 - z0);
		int n = Math.max(1, (int) Math.ceil(d / 0.3));
		for (int i = 1; i <= n; i++) {
			double t = i / (double) n;
			double s = Math.hypot(x0 + (x1 - x0) * t - harness[0], z0 + (z1 - z0) * t - harness[1]);
			if (s < HITCH_WAY && s < from - 0.02) {
				return false;
			}
		}
		return true;
	}

	/**
	 * The point the horse goes by when the straight way back to the shafts would cross the body: beside its stake, on the
	 * outer side (from there the way to the shafts' end passes in front of the body).
	 */
	public static double[] waypoint(Layout l) {
		return new double[] {l.stakeX() + l.side() * -STAKE_VIA, l.stakeZ()};
	}

	/** Does the straight way from one point to another keep out of the body (and of the awning)? */
	public static boolean wayClear(Layout l, double x0, double z0, double x1, double z1) {
		double d = Math.hypot(x1 - x0, z1 - z0);
		int n = Math.max(1, (int) Math.ceil(d / 0.4));
		for (int i = 0; i <= n; i++) {
			double t = i / (double) n, x = x0 + (x1 - x0) * t, z = z0 + (z1 - z0) * t;
			if (l.inBody(x, z, 0.7) || l.underAwning(x, z, 0.4)) {
				return false;
			}
		}
		return true;
	}

	/**
	 * One tick of the horse walking to (tx, tz): its yaw turned at most {@link #TURN_RATE} towards it, a step forward only
	 * when it nearly faces it. Returns {x, z, yaw, speed}; at the point when within a step (and {@link #ARRIVED}).
	 */
	public static double[] walk(double x, double z, double yaw, double tx, double tz, double speed) {
		double dx = tx - x, dz = tz - z, d = Math.hypot(dx, dz);
		if (d <= Math.min(ARRIVED, speed)) {
			return new double[] {tx, tz, yaw, 0};
		}
		double want = ShipPose.yawOf(dx, dz);
		double err = ShipPose.wrapDegrees(want - yaw);
		double turn = clamp(err, -TURN_RATE, TURN_RATE);
		double ny = ShipPose.wrapDegrees(yaw + turn);
		double left = Math.abs(err - turn);
		double v = left > 50 ? 0 : Math.min(d, speed * Math.max(0.3, Math.cos(Math.toRadians(left))));
		double rad = Math.toRadians(ny);
		return new double[] {x - Math.sin(rad) * v, z + Math.cos(rad) * v, ny, v};
	}

	/** One tick of the horse turning on the spot towards {@code want} (degrees): its new yaw. */
	public static double turn(double yaw, double want) {
		double err = ShipPose.wrapDegrees(want - yaw);
		return ShipPose.wrapDegrees(yaw + clamp(err, -TURN_RATE, TURN_RATE));
	}

	/** Does the horse face {@code want} (within two degrees)? */
	public static boolean facing(double yaw, double want) {
		return Math.abs(ShipPose.wrapDegrees(want - yaw)) < 2;
	}

	/** One tick of the horse stepping back (its yaw kept) towards (tx, tz): {x, z, speed (negative)}. */
	public static double[] back(double x, double z, double tx, double tz) {
		double dx = tx - x, dz = tz - z, d = Math.hypot(dx, dz);
		if (d <= ARRIVED * 0.5) {
			return new double[] {tx, tz, 0};
		}
		double v = Math.min(d, BACK_SPEED);
		return new double[] {x + dx / d * v, z + dz / d * v, -v};
	}

	/**
	 * The solid boxes of a camping caravan (as {@link CaravanHull#boxes}): its body's, then its horse's at its own pose,
	 * unhitched, wherever it grazes.
	 */
	public static List<CaravanHull.OBox> solidBoxes(CaravanSpec spec, ShipPose body, ShipPose horse) {
		List<CaravanHull.OBox> out = new java.util.ArrayList<>(spec.boxes().size() + 2);
		for (double[] b : spec.boxes()) {
			out.add(new CaravanHull.OBox(body, b[0], b[1], b[2], b[3], b[4], b[5], true));
		}
		for (double[] b : CaravanHull.horseBoxes()) {
			out.add(new CaravanHull.OBox(horse, b[0], b[1], b[2], b[3], b[4], b[5], false));
		}
		return CaravanHull.cached ? new CaravanHull.Solid(out) : out;
	}

	// ------------------------------------------------------------------ the rest

	/** Is its owner too far from the camp (blocks, on the ground) for it to stay? */
	public static boolean tooFar(double dx, double dz) {
		return dx * dx + dz * dz > FOLD_DISTANCE * FOLD_DISTANCE;
	}

	/**
	 * Where a ray from the eye (body's frame) first meets the body's boxes within {@code reach}: its z, NaN when it misses
	 * (the front of the body, near the bench, takes the bench; the rest is the inside).
	 */
	public static double hitZ(List<double[]> boxes, double ex, double ey, double ez, double dx, double dy, double dz, double reach) {
		double best = Double.MAX_VALUE;
		for (double[] b : boxes) {
			double t = slab(ex, ey, ez, dx, dy, dz, b);
			if (t >= 0 && t < best && t <= reach) {
				best = t;
			}
		}
		return best == Double.MAX_VALUE ? Double.NaN : ez + dz * best;
	}

	/** Does a click at z (the body's frame) take the bench (its front, within a block and a half of the bench)? */
	public static boolean benchClick(double hitZ, double benchZ) {
		return !Double.isNaN(hitZ) && hitZ >= benchZ - 1.5;
	}

	private static double slab(double ex, double ey, double ez, double dx, double dy, double dz, double[] b) {
		double t0 = 0, t1 = Double.MAX_VALUE;
		double[] o = {ex, ey, ez}, d = {dx, dy, dz};
		for (int a = 0; a < 3; a++) {
			double lo = b[a], hi = b[a + 3];
			if (Math.abs(d[a]) < 1e-9) {
				if (o[a] < lo || o[a] > hi) {
					return -1;
				}
				continue;
			}
			double ta = (lo - o[a]) / d[a], tb = (hi - o[a]) / d[a];
			if (ta > tb) {
				double s = ta;
				ta = tb;
				tb = s;
			}
			t0 = Math.max(t0, ta);
			t1 = Math.min(t1, tb);
			if (t0 > t1) {
				return -1;
			}
		}
		return t0;
	}

	/** 0 below 0, 1 above 1, smooth between. */
	public static double smooth(double t) {
		double x = clamp(t, 0, 1);
		return x * x * (3 - 2 * x);
	}

	static double clamp(double v, double lo, double hi) {
		return v < lo ? lo : v > hi ? hi : v;
	}

	static int clampInt(int v, int lo, int hi) {
		return v < lo ? lo : v > hi ? hi : v;
	}
}
