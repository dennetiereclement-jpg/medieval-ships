package fr.medievalships.core.caravan;

import fr.medievalships.core.ShipPose;

/**
 * How a caravan moves on land (1.42.0), server side, one tick at a time: an articulated team, the horse leading and the
 * body following as a trailer.
 *
 * <ul>
 * <li><b>Speed</b>: forward accelerates progressively (walk, trot, canter, gallop as the speed grows, up to
 * {@link Params#maxSpeed}), back brakes then reverses slowly, nothing slows down with inertia; without a driver the team
 * brakes to a stop. Never a jump, never a flight.</li>
 * <li><b>Steering</b>: left and right turn the horse ({@code horseYaw}), faster at a walk than at a gallop; the horse turns
 * about the hitch (the shafts' kingpin), so it can turn a little even at a standstill. The angle between the horse and the
 * body is bounded ({@link Params#maxArticulation}): the horse never goes through the caravan.</li>
 * <li><b>Hitch</b>: the hitch moves along the horse's heading; the rear axle is dragged after it at a fixed distance
 * (tractrix, the exact kinematics of a trailer): the body follows the horse's path progressively and cuts the corners like
 * a real wagon.</li>
 * <li><b>Terrain</b> ({@link Terrain}): the body stands on the highest of the ground points under its four wheels; it climbs
 * a step of one block (slabs, stairs, uneven ground, paths, bridges), falls with gravity, stops at the edge of a drop of
 * more than {@link Params#cliff} blocks and of deep water (two blocks or more), and its collision boxes and the horse's
 * stop against walls and buildings. It changes no block.</li>
 * </ul>
 *
 * <p>Frames: world coordinates, Minecraft yaw (0 = facing south, +Z; 90 = facing west); the body's local frame is the
 * descriptor's ({@link CaravanSpec}): +Z forward, +X to the left.
 */
public final class CaravanMotion {
	/** What the motion needs to know of the world (a server world, or a test's). */
	public interface Terrain {
		/**
		 * The top of the highest collision surface in the column through (x, z) whose top lies in [yLow, yHigh]; NaN when
		 * there is none (air, water, a hole).
		 */
		double ground(double x, double z, double yLow, double yHigh);

		/** Does this world box intersect a block's collision shape (or anything else solid)? */
		boolean solid(double minX, double minY, double minZ, double maxX, double maxY, double maxZ);

		/** Is there water at least two blocks deep over the ground {@code groundY} at (x, z)? */
		boolean deepWater(double x, double groundY, double z);
	}

	/**
	 * The driver's controls this tick: throttle -1 (back) / 0 / 1 (forward), steer -1 (left) / 0 / 1 (right); or, with the
	 * speeds by steps ({@link CaravanGears}), a {@code target} speed (blocks per tick, negative backing up; NaN: the
	 * throttle). 1.44.0: {@code fine}, a gentler steering -1..1 (the horse following a road by itself,
	 * {@link CaravanRoadFollow}), NaN: {@code steer}.
	 */
	public record Input(int throttle, int steer, boolean driver, double target, double fine) {
		public static final Input NONE = new Input(0, 0, false);

		public Input(int throttle, int steer, boolean driver) {
			this(throttle, steer, driver, Double.NaN);
		}

		public Input(int throttle, int steer, boolean driver, double target) {
			this(throttle, steer, driver, target, Double.NaN);
		}

		/** A step's speed to reach (the steps' mode), steering as given. */
		public static Input toward(double target, int steer) {
			return new Input(0, steer, true, target);
		}

		/** 1.44.0: the same input steering by {@code amount} (-1..1 of the turning rate) instead of the keys' -1 / 0 / 1. */
		public Input steering(double amount) {
			return new Input(throttle, steer, driver, target, amount);
		}

		/** The steering this tick, -1..1. */
		public double steering() {
			return Double.isNaN(fine) ? steer : Math.max(-1, Math.min(1, fine));
		}
	}

	/** Tunable values (blocks, ticks, degrees). */
	public static final class Params {
		public double maxSpeed = 0.26;
		public double reverseSpeed = 0.06;
		/** Speed gained per tick holding forward: 0 to full gallop in about three seconds. */
		public double accel = 0.0045;
		/** Speed lost per tick holding back while still moving forward (and holding forward while reversing). */
		public double brake = 0.014;
		/** Speed lost per tick with no command: the weight of the wagon carries it on a little. */
		public double drag = 0.0045;
		/** Speed lost per tick without a driver. */
		public double stopDrag = 0.010;
		/** Turn of the horse per tick at a standstill / at full speed (degrees). */
		public double steerSlow = 3.0;
		public double steerFast = 1.5;
		public double maxArticulation = 35.0;
		/** The highest step the wheels and hooves climb (a block, with a margin for slabs on blocks). */
		public double step = 1.05;
		/** How much the body may rise in one tick while climbing a step (the client smooths it further). */
		public double climbRate = 0.5;
		public double gravity = 0.08;
		public double maxFall = 1.5;
		/** A drop deeper than this stops the team at its edge. */
		public double cliff = 2.6;
	}

	/** Half sizes of the horse's collision: body (width, back, front, top) and head (front, bottom, top), from its origin. */
	static final double HORSE_HALF_WIDTH = 0.45, HORSE_BACK = 1.05, HORSE_FRONT = 1.15, HORSE_TOP = 1.95;
	public static final double HEAD_FRONT = 1.9, HEAD_BOTTOM = 1.45, HEAD_TOP = 2.7;
	/** The front hooves, ahead of the horse's origin. */
	static final double HOOVES_FRONT = 0.9;
	/** Side of the cells an oriented box is checked in once its whole bounding box touches something. */
	private static final double CELL = 0.6;

	private final CaravanSpec spec;
	private final Params params;

	/** The body's origin (ground under the body's centre) and yaw; the horse's yaw. */
	public double x, y, z;
	public float yaw, horseYaw;
	/** Signed speed of the hitch along the horse's heading (blocks per tick) and vertical speed. */
	public double speed, vy;

	// ---- what the last tick did
	/** The team could not go where it was asked (a wall, a step too high, deep water, a drop). */
	public boolean blocked;
	/** 0..1: how hard it hit (the speed it had when it was stopped), 0 when it was not stopped this tick. */
	public float impact;
	/** Signed horizontal distance the body travelled. */
	public double travelled;
	/** The horse's ground height at its origin after the tick (NaN: none found, the body's y is used). */
	public double horseGround = Double.NaN;
	/**
	 * 1.43.0: the ground's multiplier of the speeds this tick ({@link CaravanRoads}: above 1 on a road, below on sand or
	 * deep snow): the top and backing speeds are scaled by it (the steps' targets come already scaled by the caller).
	 */
	public double terrainFactor = 1.0;
	/**
	 * 1.44.0: the spurs' multiplier of the top speed this tick ({@link CaravanSpurs}: above 1 during a burst, below just
	 * after the horse refused); above 1, the team also speeds up {@link CaravanSpurs#SPUR_ACCEL} times faster.
	 */
	public double spurFactor = 1.0;

	public CaravanMotion(CaravanSpec spec, Params params) {
		this.spec = spec;
		this.params = params;
	}

	public CaravanSpec spec() {
		return spec;
	}

	public Params params() {
		return params;
	}

	/** Puts the team at rest at a place, the horse straight ahead. */
	public void place(double x, double y, double z, float yaw) {
		this.x = x;
		this.y = y;
		this.z = z;
		this.yaw = yaw;
		this.horseYaw = yaw;
		speed = 0;
		vy = 0;
	}

	// ------------------------------------------------------------------ geometry

	/** Forward direction of a Minecraft yaw: x component. */
	public static double fx(double yawDeg) {
		return -Math.sin(Math.toRadians(yawDeg));
	}

	/** Forward direction of a Minecraft yaw: z component. */
	public static double fz(double yawDeg) {
		return Math.cos(Math.toRadians(yawDeg));
	}

	public ShipPose pose() {
		return new ShipPose(x, y, z, yaw);
	}

	/** The hitch in world coordinates (x, z) for the current pose. */
	public double[] hitchWorld() {
		double[] h = spec.hitch();
		double[] w = pose().toWorld(h[0], h[1], h[2]);
		return new double[] {w[0], w[2]};
	}

	/** The horse's origin in world coordinates (x, z) for the current pose and horse yaw. */
	public double[] horseWorld() {
		double[] h = hitchWorld();
		double l = spec.horseDistance();
		return new double[] {h[0] + l * fx(horseYaw), h[1] + l * fz(horseYaw)};
	}

	/** The horse's origin in the body's local frame (x, z): where it is with the current articulation. */
	public static double[] horseLocal(CaravanSpec spec, double articulationDeg) {
		double[] h = spec.hitch();
		double l = spec.horseDistance();
		// local frame: +z forward, +x left; a horse turned right (positive articulation) is on the right (-x)
		double a = Math.toRadians(articulationDeg);
		return new double[] {h[0] - l * Math.sin(a), h[2] + l * Math.cos(a)};
	}

	/** 1.43.0: the four wheels' contact points for the current pose, world (x, z) pairs (front left, front right, rear...). */
	public double[][] wheelPoints() {
		return wheels(new Candidate(x, z, yaw, horseYaw, 0));
	}

	/** 1.43.0: the horse's hind hooves (its origin) and front hooves for the current pose, world (x, z) pairs. */
	public double[][] hoofPoints() {
		double[] h = horseWorld();
		return new double[][] {h, {h[0] + HOOVES_FRONT * fx(horseYaw), h[1] + HOOVES_FRONT * fz(horseYaw)}};
	}

	/** 1.44.0: how fast the horse turns at full steering at the current speed (degrees per tick): faster at a walk. */
	public double steerRate() {
		return params.steerSlow + (params.steerFast - params.steerSlow) * Math.min(1, Math.abs(speed) / params.maxSpeed);
	}

	/** Horse yaw minus body yaw, in (-180, 180]. */
	public double articulation() {
		return ShipPose.wrapDegrees(horseYaw - yaw);
	}

	// ------------------------------------------------------------------ tick

	/** A pose the team could take: body origin and yaw, horse yaw, the body's signed travel. */
	private record Candidate(double x, double z, float yaw, float horseYaw, double travelled) {
	}

	/** One tick. */
	public void tick(Input in, Terrain terrain) {
		// 1.49.0 (équipe O3): timed for the server bench (fr.medievalships.core.ServerPerf)
		long perf0 = System.nanoTime();
		tickTimed149(in, terrain);
		fr.medievalships.core.ServerPerf.time(fr.medievalships.core.ServerPerf.MOTION, perf0);
	}

	private void tickTimed149(Input in, Terrain terrain) {
		blocked = false;
		impact = 0f;
		travelled = 0;
		Params p = params;
		// the ground's multiplier (1.43.0): a road lets the team go faster, sand or deep snow holds it back
		double f = Double.isFinite(terrainFactor) ? clamp(terrainFactor, 0.1, 3.0) : 1.0;
		// the spurs (1.44.0): a burst lifts the top speed and the horse leaps forward; a refusal holds it back a little
		double spur = Double.isFinite(spurFactor) ? clamp(spurFactor, 0.5, 2.0) : 1.0;
		double kick = spur > 1 ? CaravanSpurs.SPUR_ACCEL : 1;
		double top = p.maxSpeed * f * spur, back = p.reverseSpeed * f;
		// speed: progressive acceleration and braking, inertia
		if (!in.driver()) {
			speed = toward(speed, 0, p.stopDrag);
		} else if (!Double.isNaN(in.target())) {
			speed = towardStep(speed, clamp(in.target(), -back, top), p, kick);
		} else if (in.throttle() > 0) {
			speed = speed < 0 ? toward(speed, 0, p.brake) : speed > top ? toward(speed, top, p.drag * 1.6) : Math.min(top, speed + p.accel * kick);
		} else if (in.throttle() < 0) {
			speed = speed > 0 ? toward(speed, 0, p.brake) : speed < -back ? toward(speed, -back, p.drag) : Math.max(-back, speed - p.accel * 0.5);
		} else {
			speed = toward(speed, 0, p.drag);
		}
		// steering: the horse turns about the hitch, faster at a walk
		float newHorse = horseYaw;
		double steering = in.steering();
		if (in.driver() && steering != 0) {
			double rate = p.steerSlow + (p.steerFast - p.steerSlow) * Math.min(1, Math.abs(speed) / p.maxSpeed);
			newHorse += (float) (steering * rate);
		} else if (speed < -1e-3) {
			// reversing without steering: the horse lines up behind the body again (pushing a trailer is unstable)
			newHorse -= (float) clamp(ShipPose.wrapDegrees(horseYaw - yaw), -1.0, 1.0);
		}
		newHorse = clampArticulation(newHorse, yaw);
		boolean moving = Math.abs(speed) > 1e-4;
		boolean turning = Math.abs(ShipPose.wrapDegrees(newHorse - horseYaw)) > 1e-4;
		double currentTop = wheelTop(new Candidate(x, z, yaw, horseYaw, 0), terrain);
		if (moving || turning) {
			Candidate c = candidate(speed, newHorse);
			if (!fits(c, terrain, currentTop)) {
				Candidate half = candidate(speed / 2, newHorse);
				if (moving && fits(half, terrain, currentTop)) {
					c = half;
					speed *= 0.5;
				} else if (!fits(new Candidate(x, z, yaw, horseYaw, 0), terrain, currentTop)) {
					// already inside something (placed so, a block put into it): let it move out instead of sticking there
				} else {
					blocked = true;
					impact = (float) Math.min(1.0, Math.abs(speed) / p.maxSpeed);
					speed = 0;
					Candidate turn = turning ? candidate(0, newHorse) : null;
					c = turn != null && fits(turn, terrain, currentTop) ? turn : null;
				}
			}
			if (c != null) {
				x = c.x();
				z = c.z();
				yaw = c.yaw();
				horseYaw = c.horseYaw();
				travelled = c.travelled();
			}
		}
		vertical(terrain);
	}

	/**
	 * Summoning: puts the team on the ground under its wheels (searched from 2.5 blocks above {@link #y} down to 4 below)
	 * and tells whether it can stand there: ground under it, no deep water, no step higher than a block under a wheel or a
	 * hoof, nothing in the body's or the horse's boxes. False leaves {@link #y} where the ground was found (or unchanged).
	 */
	public boolean settle(Terrain t) {
		Candidate here = new Candidate(x, z, yaw, horseYaw, 0);
		double top = wheelTop(here, t);
		if (top == Double.NEGATIVE_INFINITY) {
			return false;
		}
		y = top;
		vy = 0;
		speed = 0;
		if (!fits(here, t, top)) {
			return false;
		}
		double[] hw = horseWorld();
		horseGround = t.ground(hw[0], hw[1], y - 3, y + params.step + 0.6);
		return !Double.isNaN(horseGround) && horseGround <= y + params.step && horseGround >= y - params.step;
	}

	/** The pose after moving the hitch by {@code v} along the horse's new heading, the body dragged after it. */
	private Candidate candidate(double v, float newHorse) {
		double[] hl = spec.hitch();
		ShipPose pose = pose();
		double[] h = pose.toWorld(hl[0], 0, hl[2]);
		double d = spec.trailerLength();
		// the rear axle (the trailer's pivot on the ground)
		double ax = h[0] - d * fx(yaw), az = h[2] - d * fz(yaw);
		// the hitch follows the horse's heading
		double nhx = h[0] + v * fx(newHorse), nhz = h[2] + v * fz(newHorse);
		double dx = nhx - ax, dz = nhz - az;
		double len = Math.hypot(dx, dz);
		float nyaw = yaw;
		if (len > 1e-9) {
			nyaw = (float) ShipPose.yawOf(dx, dz);
			// keep the yaw continuous (no jump of 360 degrees)
			nyaw = yaw + (float) ShipPose.wrapDegrees(nyaw - yaw);
		}
		float nh = clampArticulation(newHorse, nyaw);
		double c = Math.cos(Math.toRadians(nyaw)), s = Math.sin(Math.toRadians(nyaw));
		double ox = nhx - (hl[0] * c - hl[2] * s);
		double oz = nhz - (hl[0] * s + hl[2] * c);
		double travel = Math.hypot(ox - x, oz - z) * Math.signum(v);
		return new Candidate(ox, oz, nyaw, nh, travel);
	}

	private float clampArticulation(float horse, float body) {
		double a = ShipPose.wrapDegrees(horse - body);
		double max = params.maxArticulation;
		if (a > max) {
			return body + (float) max;
		}
		if (a < -max) {
			return body - (float) max;
		}
		return body + (float) a;
	}

	/** The wheels' contact points of a pose, world (x, z) pairs. */
	private double[][] wheels(Candidate c) {
		ShipPose pose = new ShipPose(c.x(), y, c.z(), c.yaw());
		double t = spec.halfTrack(), fz = spec.frontAxleZ(), rz = spec.rearAxleZ();
		double[][] local = {{t, fz}, {-t, fz}, {t, rz}, {-t, rz}};
		double[][] out = new double[4][];
		for (int i = 0; i < 4; i++) {
			double[] w = pose.toWorld(local[i][0], 0, local[i][1]);
			out[i] = new double[] {w[0], w[2]};
		}
		return out;
	}

	/** The highest ground under the wheels of a pose, searched from 2.5 blocks above the body down to 4 below; -inf for none. */
	private double wheelTop(Candidate c, Terrain t) {
		double top = Double.NEGATIVE_INFINITY;
		for (double[] w : wheels(c)) {
			double g = t.ground(w[0], w[1], y - 4, y + 2.5);
			if (!Double.isNaN(g)) {
				top = Math.max(top, g);
			}
		}
		return top;
	}

	/** Can the team stand in this pose: the wheels' and hooves' steps, drops, deep water, the boxes of the body and the horse? */
	private boolean fits(Candidate c, Terrain t, double currentTop) {
		Params p = params;
		boolean moving = Math.abs(c.travelled()) > 1e-6;
		double top = Double.NEGATIVE_INFINITY;
		for (double[] w : wheels(c)) {
			double g = t.ground(w[0], w[1], y - 4, y + 2.5);
			if (Double.isNaN(g)) {
				continue;
			}
			if (t.deepWater(w[0], g, w[1])) {
				return false;
			}
			top = Math.max(top, g);
		}
		if (top > y + p.step) {
			return false; // a step higher than a block: a wall under a wheel
		}
		if (moving && top < y - p.cliff && currentTop >= y - p.cliff) {
			return false; // the edge of a drop: the team stops there
		}
		double ny = top > y ? Math.min(top, y + p.climbRate) : y;
		ShipPose pose = new ShipPose(c.x(), ny, c.z(), c.yaw());
		double low = p.step + 0.02;
		if (!bodyFree149(t, pose)) { // 1.49.0 (équipe O3): every box at once first, else one by one as before
			for (double[] b : spec.boxes()) {
				if (!boxFree(t, pose, b[0], Math.max(b[1], low), b[2], b[3], b[4] - 0.02, b[5])) {
					return false;
				}
			}
		}
		// the horse: its ground, its front hooves, its body and head
		double l = spec.horseDistance();
		double[] hl = spec.hitch();
		double[] h = pose.toWorld(hl[0], 0, hl[2]);
		double hx = h[0] + l * fx(c.horseYaw()), hz = h[2] + l * fz(c.horseYaw());
		double hg = t.ground(hx, hz, ny - 3, ny + p.step + 0.6);
		double hy = Double.isNaN(hg) ? ny : hg;
		double fhx = hx + HOOVES_FRONT * fx(c.horseYaw()), fhz = hz + HOOVES_FRONT * fz(c.horseYaw());
		double fg = t.ground(fhx, fhz, hy - 4, hy + 2.5);
		if (!Double.isNaN(fg)) {
			if (fg > hy + p.step) {
				return false;
			}
			if (t.deepWater(fhx, fg, fhz)) {
				return false;
			}
		}
		if (moving && c.travelled() > 0 && (Double.isNaN(fg) || fg < hy - p.cliff)) {
			double hereFront = t.ground(fhx, fhz, hy - 8, hy + 2.5);
			if (Double.isNaN(hereFront) || hereFront < hy - p.cliff) {
				return false; // the horse does not walk off a drop
			}
		}
		ShipPose horse = new ShipPose(hx, hy, hz, c.horseYaw());
		if (!boxFree(t, horse, -HORSE_HALF_WIDTH, p.step + 0.02, -HORSE_BACK, HORSE_HALF_WIDTH, HORSE_TOP, HORSE_FRONT)) {
			return false;
		}
		return boxFree(t, horse, -0.3, HEAD_BOTTOM, HORSE_FRONT, 0.3, HEAD_TOP, HEAD_FRONT);
	}

	// ------------------------------------------------------------------ 1.49.0 (équipe O3): the body's boxes at once

	/** The body's boxes as one local rectangle and height range {x1, y1, z1, x2, y2, z2} (none: empty), the step's margin included. */
	private double[] bodyUnion149;

	/**
	 * 1.49.0 (équipe O3): are all the body's boxes free at once? One query on the world bounding box of the rectangle that
	 * holds them all (a hair larger), from the lowest bottom to the highest top. Each box's own first query lies inside it
	 * and the world's answer only grows with the box, so a free union means every box free, exactly as box by box; false
	 * (something in the union) says nothing: the boxes are then tested one by one as before. In the open, one query
	 * instead of thirty to fifty.
	 */
	private boolean bodyFree149(Terrain t, ShipPose pose) {
		if (fr.medievalships.core.ServerPerf.legacy) {
			return false;
		}
		double[] u = bodyUnion149;
		if (u == null) {
			double low = params.step + 0.02;
			double x1 = Double.POSITIVE_INFINITY, y1 = Double.POSITIVE_INFINITY, z1 = Double.POSITIVE_INFINITY;
			double x2 = Double.NEGATIVE_INFINITY, y2 = Double.NEGATIVE_INFINITY, z2 = Double.NEGATIVE_INFINITY;
			for (double[] b : spec.boxes()) {
				double bottom = Math.max(b[1], low), top = b[4] - 0.02;
				if (top <= bottom) {
					continue; // boxFree: nothing to test
				}
				x1 = Math.min(x1, Math.min(b[0], b[3]));
				x2 = Math.max(x2, Math.max(b[0], b[3]));
				z1 = Math.min(z1, Math.min(b[2], b[5]));
				z2 = Math.max(z2, Math.max(b[2], b[5]));
				y1 = Math.min(y1, bottom);
				y2 = Math.max(y2, top);
			}
			double e = UNION_MARGIN_149;
			u = bodyUnion149 = x1 > x2 ? new double[0] : new double[] {x1 - e, y1 - e, z1 - e, x2 + e, y2 + e, z2 + e};
		}
		if (u.length == 0) {
			return true;
		}
		double[] bb = rotatedBounds(pose, u[0], u[2], u[3], u[5], 0);
		double m = UNION_MARGIN_149;
		return !t.solid(bb[0] - m, pose.y() + u[1], bb[1] - m, bb[2] + m, pose.y() + u[4], bb[3] + m);
	}

	/** A hair around the union (the rounding of the rotations never leaves a box outside it). */
	private static final double UNION_MARGIN_149 = 1e-6;

	/**
	 * Is an oriented box free (local box of a pose)? Its whole world bounding box first (nearly always free in the open);
	 * when it touches something, cell by cell (so a wall along a diagonal box does not stop it from afar).
	 */
	static boolean boxFree(Terrain t, ShipPose pose, double x1, double y1, double z1, double x2, double y2, double z2) {
		if (y2 <= y1) {
			return true;
		}
		double[] bb = rotatedBounds(pose, x1, z1, x2, z2, 0);
		if (!t.solid(bb[0], pose.y() + y1, bb[1], bb[2], pose.y() + y2, bb[3])) {
			return true;
		}
		int nx = Math.max(1, (int) Math.ceil((x2 - x1) / CELL)), nz = Math.max(1, (int) Math.ceil((z2 - z1) / CELL));
		double sx = (x2 - x1) / nx, sz = (z2 - z1) / nz;
		for (int i = 0; i < nx; i++) {
			for (int j = 0; j < nz; j++) {
				double[] cb = rotatedBounds(pose, x1 + i * sx, z1 + j * sz, x1 + (i + 1) * sx, z1 + (j + 1) * sz, 0.04);
				if (t.solid(cb[0], pose.y() + y1, cb[1], cb[2], pose.y() + y2, cb[3])) {
					return false;
				}
			}
		}
		return true;
	}

	/** World (minX, minZ, maxX, maxZ) of a local rectangle of a pose, shrunk by {@code shrink} on each side. */
	private static double[] rotatedBounds(ShipPose pose, double x1, double z1, double x2, double z2, double shrink) {
		double minX = Double.MAX_VALUE, minZ = Double.MAX_VALUE, maxX = -Double.MAX_VALUE, maxZ = -Double.MAX_VALUE;
		double[][] corners = {{x1 + shrink, z1 + shrink}, {x2 - shrink, z1 + shrink}, {x1 + shrink, z2 - shrink}, {x2 - shrink, z2 - shrink}};
		for (double[] c : corners) {
			double[] w = pose.toWorld(c[0], 0, c[1]);
			minX = Math.min(minX, w[0]);
			minZ = Math.min(minZ, w[2]);
			maxX = Math.max(maxX, w[0]);
			maxZ = Math.max(maxZ, w[2]);
		}
		return new double[] {minX, minZ, maxX, maxZ};
	}

	/** Gravity and steps: the body on the highest ground under its wheels, never higher than one step at a time. */
	private void vertical(Terrain t) {
		Params p = params;
		double top = wheelTop(new Candidate(x, z, yaw, horseYaw, 0), t);
		if (top > y + p.step) {
			// a block appeared under a wheel (placed by someone): stand on what is under the others instead of climbing it
			top = y;
		}
		if (top >= y - 1e-3) {
			y = Math.min(top, y + p.climbRate);
			vy = 0;
		} else {
			vy = Math.max(vy - p.gravity, -p.maxFall);
			y = Math.max(top, y + vy);
			if (y <= top + 1e-9) {
				y = top;
				vy = 0;
			}
		}
		double[] hw = horseWorld();
		horseGround = t.ground(hw[0], hw[1], y - 3, y + p.step + 0.6);
	}

	/**
	 * The speed one tick nearer to a step's (the steps' mode): speeding up as when Forward is held, going down a step a
	 * little more gently than a full brake (the weight carries the wagon on), stopping with the brake, backing up slowly.
	 */
	static double towardStep(double speed, double target, Params p) {
		return towardStep(speed, target, p, 1);
	}

	/** The same, speeding up {@code kick} times faster (1.44.0: a touch of the spurs). */
	static double towardStep(double speed, double target, Params p, double kick) {
		if (Math.abs(target - speed) < 1e-9) {
			return target;
		}
		if (target > speed) {
			if (speed < 0) {
				// backing up and asked for less (or forward): brake the reverse first
				return Math.min(Math.min(target, 0), speed + p.brake);
			}
			return Math.min(target, speed + p.accel * kick);
		}
		if (speed > 0) {
			// a lower step: the weight carries it on (a gentle braking); a stop or backing up: the brake
			double rate = target > 0 ? p.drag * 1.6 : p.brake;
			return Math.max(Math.max(target, 0), speed - rate);
		}
		return Math.max(target, speed - p.accel * 0.5);
	}

	private static double toward(double v, double target, double step) {
		return v > target ? Math.max(target, v - step) : Math.min(target, v + step);
	}

	private static double clamp(double v, double lo, double hi) {
		return Math.max(lo, Math.min(hi, v));
	}
}
