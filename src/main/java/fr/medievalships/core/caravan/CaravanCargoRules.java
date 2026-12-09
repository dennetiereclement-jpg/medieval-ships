package fr.medievalships.core.caravan;

import java.util.List;

import fr.medievalships.core.ShipPose;

/**
 * Beasts, passengers and villages (1.47.0, team B): the pure rules behind {@code fr.medievalships.caravan.CaravanCargo}
 * (no Minecraft class here, JUnit-tested).
 *
 * <ul>
 * <li><b>Beasts tied behind</b>: where each one walks (a row at the rear of the body, two rows when they do not fit side
 * by side, {@link #slots}), how fast it is told to walk to keep its place ({@link #navSpeed}), the step the driver may
 * reach with beasts tied ({@link #capTier}).</li>
 * <li><b>Passengers</b>: which creatures may sit inside ({@link #mayRide}), how high they sit ({@link #feetDrop}), a click
 * on the rear door ({@link #doorClick}), where they step down at the door ({@link #doorSpots}).</li>
 * <li><b>Villages</b>: the children who run beside the caravan ({@link #pickChildren}) and where they run
 * ({@link #childTarget}), never under the wheels.</li>
 * </ul>
 */
public final class CaravanCargoRules {
	/** Default and bounds of {@code maxLeashed} (beasts tied at once). */
	public static final int DEFAULT_MAX_LEASHED = 4, MAX_LEASHED = 8;
	/** Default of {@code leashedMaxTier}: the trot ({@link CaravanGears#MEDIUM}). */
	public static final int DEFAULT_TIER = CaravanGears.MEDIUM;
	/** Default and bounds of {@code passengersStayRange} (blocks): farther from its owner, a caravan sets its creatures down. */
	public static final double DEFAULT_STAY_RANGE = 48, MIN_STAY_RANGE = 16, MAX_STAY_RANGE = 128;
	/** The gap between the body's rear and the first row of beasts, between two beasts side by side, between two rows. */
	public static final double REAR_GAP = 0.45, SIDE_GAP = 0.15, ROW_GAP = 0.25;
	/** How far a tied beast may lag behind its place before it is brought back to it (blocks): under the leash's snapping. */
	public static final double FETCH_DISTANCE = 9.0;
	/** The steady speed of a land mob for a navigation speed: (speed x attribute)^2 / (1 - 0.546) blocks per tick. */
	static final double GROUND_KEEP = 0.454;
	/** Village life: the radius a villager turns his head (blocks), the children running at once, their run (ticks). */
	public static final double VILLAGE_RADIUS = 16;
	public static final int MAX_CHILDREN = 2, CHILD_RUN_TICKS = 120;
	/** A child runs this far beside the body's flank (blocks), and never nearer to it than {@link #CHILD_CLEARANCE}. */
	public static final double CHILD_SIDE = 2.5, CHILD_CLEARANCE = 1.4;
	/** A click on the body this near its rear (blocks) is a click on the rear door. */
	public static final double DOOR_DEPTH = 0.8;

	private CaravanCargoRules() {
	}

	// ------------------------------------------------------------------ beasts tied behind

	/**
	 * Where the beasts tied behind walk, in the body's local frame ({x, z}, +x left, +z forward): side by side in a row
	 * centred behind the rear ({@code rearZ}), each as wide as it is (plus {@link #SIDE_GAP}); when the row would be wider
	 * than the body and a beast and a half, two rows, half of them in each (the second {@link #ROW_GAP} behind the
	 * widest of the first).
	 *
	 * @param widths    each beast's width (blocks), in the order they were tied
	 * @param bodyWidth the body's width (blocks)
	 */
	public static double[][] slots(double rearZ, double[] widths, double bodyWidth) {
		int n = widths.length;
		double[][] out = new double[n][2];
		if (n == 0) {
			return out;
		}
		double total = 0, widest = 0;
		for (double w : widths) {
			total += Math.max(0.3, w) + SIDE_GAP;
			widest = Math.max(widest, w);
		}
		boolean twoRows = n > 1 && total - SIDE_GAP > bodyWidth + 1.5 * widest;
		int firstRow = twoRows ? (n + 1) / 2 : n;
		row(out, widths, 0, firstRow, rearZ);
		if (twoRows) {
			double deepest = 0;
			for (int i = 0; i < firstRow; i++) {
				deepest = Math.max(deepest, Math.max(0.3, widths[i]));
			}
			row(out, widths, firstRow, n, rearZ - deepest - ROW_GAP);
		}
		return out;
	}

	/** One row: the beasts {@code from} (included) to {@code to} side by side, centred, their front {@link #REAR_GAP} behind {@code z}. */
	private static void row(double[][] out, double[] widths, int from, int to, double z) {
		double total = 0;
		for (int i = from; i < to; i++) {
			total += Math.max(0.3, widths[i]) + SIDE_GAP;
		}
		total -= SIDE_GAP;
		double x = total / 2; // from the left (+x) to the right
		for (int i = from; i < to; i++) {
			double w = Math.max(0.3, widths[i]);
			out[i][0] = x - w / 2;
			out[i][1] = z - REAR_GAP - w / 2;
			x -= w + SIDE_GAP;
		}
	}

	/**
	 * The navigation speed a tied beast is given (a multiplier of its own walking speed): enough to keep up with the team
	 * ({@code teamSpeed}, blocks per tick) and to catch up the {@code distance} it lags behind its place, never below a calm
	 * walk nor above a run.
	 *
	 * @param attribute the beast's movement speed attribute (0.2 a cow, 0.25 a pig, 0.5 a villager...)
	 */
	public static double navSpeed(double teamSpeed, double distance, double attribute) {
		return walkSpeed(teamSpeed, distance, attribute, 0.8, 2.6);
	}

	/**
	 * As {@link #navSpeed}, bounded by {@code min} and {@code max} (a running child: 0.45 to 0.9 of a villager's speed).
	 * The steady speed of a land mob is (multiplier x attribute)^2 / 0.454 blocks per tick.
	 */
	public static double walkSpeed(double teamSpeed, double distance, double attribute, double min, double max) {
		double want = Math.min(0.36, Math.abs(teamSpeed) * 1.05 + 0.06 * Math.max(0, distance - 0.6));
		double a = attribute > 0.01 ? attribute : 0.25;
		double m = Math.sqrt(Math.max(0, want) * GROUND_KEEP) / a;
		return Math.max(min, Math.min(max, m));
	}

	/**
	 * The fastest step the driver may reach with beasts tied behind ({@code leashedMaxTier}: 1 the walk, 2 the trot, 3 the
	 * gallop: no limit), bounded.
	 */
	public static int capTier(int setting) {
		return Math.max(CaravanGears.SLOW, Math.min(CaravanGears.FAST, setting));
	}

	/** The synced word of the cargo (the HUD): the beasts tied, the step they allow, the creatures inside. */
	public static int pack(int tied, int tier, int riders) {
		return Math.max(0, Math.min(15, tied)) | Math.max(0, Math.min(3, tier)) << 4 | Math.max(0, Math.min(7, riders)) << 6;
	}

	public static int tied(int packed) {
		return packed & 15;
	}

	public static int tier(int packed) {
		return packed >> 4 & 3;
	}

	public static int riders(int packed) {
		return packed >> 6 & 7;
	}

	/**
	 * Are the leashes given back to the owner when the caravan goes (else they fall as items at the beasts' feet)? He must
	 * be online, in its world, not a spectator, near the beast (within {@code range}, under the leash's snapping), and not
	 * leaving the game himself.
	 */
	public static boolean backToOwner(boolean online, boolean sameWorld, boolean spectator, boolean leaving, double distance, double range) {
		return online && sameWorld && !spectator && !leaving && distance <= range;
	}

	// ------------------------------------------------------------------ passengers

	/**
	 * May a creature sit inside? Never a hostile monster; a villager or a wandering trader; a small animal (a dog, a cat, a
	 * fox, a parrot, a chicken, a rabbit, a frog, a young one...): at most 0.8 wide and 1.0 high, not a water creature.
	 */
	public static boolean mayRide(boolean hostile, boolean villager, boolean animal, boolean aquatic, double width, double height) {
		if (hostile || aquatic) {
			return false;
		}
		return villager || animal && width <= 0.8 + 1e-6 && height <= 1.0 + 1e-6;
	}

	/**
	 * How far below a seat's height a creature's feet are: a villager sits like a player (legs forward, 0.6 below), a small
	 * animal sits on the bench itself (a hair above).
	 */
	public static double feetDrop(boolean biped) {
		return biped ? -0.6 : 0.05;
	}

	/**
	 * Is a look from the eye (unit or any direction) a click on the rear door: the first box it enters within {@code reach}
	 * is one of the body's, entered within {@link #DOOR_DEPTH} of the body's rear ({@code rearZ}, local)?
	 */
	public static boolean doorClick(List<CaravanHull.OBox> boxes, double rearZ, double ex, double ey, double ez, double dx, double dy, double dz,
			double reach) {
		double len = Math.sqrt(dx * dx + dy * dy + dz * dz);
		if (!(len > 1e-9) || boxes == null) {
			return false;
		}
		double ux = dx / len, uy = dy / len, uz = dz / len;
		double best = Double.MAX_VALUE;
		CaravanHull.OBox hit = null;
		for (CaravanHull.OBox b : boxes) {
			double t = HorseCare.enter(b, ex, ey, ez, ux, uy, uz, b.body() ? 0 : HorseCare.HORSE_PAD);
			if (t >= 0 && t <= reach && t < best) {
				best = t;
				hit = b;
			}
		}
		if (hit == null || !hit.body()) {
			return false;
		}
		ShipPose p = hit.pose();
		double[] l = p.toLocal(ex + ux * best, ey + uy * best, ez + uz * best);
		return l[2] <= rearZ + DOOR_DEPTH;
	}

	/** Where the creatures step down at the rear door (local {x, z}, the first ones first): behind it, then a little farther. */
	public static double[][] doorSpots(double rearZ) {
		double z = rearZ - 0.9;
		return new double[][] {{0, z}, {0.8, z}, {-0.8, z}, {0, z - 0.9}, {0.8, z - 0.9}, {-0.8, z - 0.9}, {1.6, z}, {-1.6, z}};
	}

	// ------------------------------------------------------------------ villages

	/**
	 * The children who run beside the caravan: among the candidates (their distance to it, a child or not, in the village
	 * or not, running already or not), the nearest children in the village not running yet, within {@link #VILLAGE_RADIUS}
	 * and not nearer than {@link #CHILD_CLEARANCE} to the body (never one under the wheels), {@code room} at most; their
	 * indices, nearest first.
	 */
	public static int[] pickChildren(double[] distance, boolean[] child, boolean[] inVillage, boolean[] running, double nearest, int room) {
		int n = distance.length;
		int[] order = new int[Math.max(0, Math.min(room, n))];
		int k = 0;
		boolean[] taken = new boolean[n];
		while (k < order.length) {
			int best = -1;
			for (int i = 0; i < n; i++) {
				if (taken[i] || !child[i] || !inVillage[i] || running[i] || distance[i] > VILLAGE_RADIUS || distance[i] < nearest) {
					continue;
				}
				if (best < 0 || distance[i] < distance[best]) {
					best = i;
				}
			}
			if (best < 0) {
				break;
			}
			taken[best] = true;
			order[k++] = best;
		}
		if (k == order.length) {
			return order;
		}
		int[] out = new int[k];
		System.arraycopy(order, 0, out, 0, k);
		return out;
	}

	/**
	 * Where a running child heads for (local {x, z}): beside the body's flank on its side ({@code left}), {@link #CHILD_SIDE}
	 * out of it, a little ahead of the middle when the team rolls (it keeps up), never nearer to the body than
	 * {@link #CHILD_CLEARANCE}.
	 *
	 * @param body      the body's bounds {minX, minY, minZ, maxX, maxY, maxZ}
	 * @param teamSpeed blocks per tick (signed)
	 */
	public static double[] childTarget(double[] body, boolean left, double teamSpeed) {
		double side = Math.max(CHILD_SIDE, CHILD_CLEARANCE);
		double x = left ? body[3] + side : body[0] - side;
		double mid = (body[2] + body[5]) / 2;
		double ahead = Math.max(-1.5, Math.min(2.5, teamSpeed * 12));
		return new double[] {x, mid + ahead};
	}
}
