package fr.medievalships.client.model;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import fr.medievalships.core.caravan.CaravanPendulum;

/**
 * The cloth that hangs from a caravan's roof and walls (1.48.1, team D, pure): the {@code tissu_*} bones (valances,
 * side cloths, vines, fringes) and the {@code rideau_*} ones (the curtains of the front door and windows). Until 1.48.0
 * every one of them turned about X by a symmetric sine, whatever its side: a side cloth (its plane along the caravan)
 * then turned in its own plane like a seesaw, or swung into the wall half of the time.
 *
 * <p>Here, once when the model is read ({@link #pans}): which way each pan hangs, read on its geometry (its thin axis: a
 * plane along the caravan is a side pan, a plane across it a front or back pan; its top edge is its hinge), on which side
 * it is, read on its pivot against the middle of its parent (left / right, front / back), and how far it may turn outwards
 * and inwards before it meets the rest of the model ({@link Pan#roomOut}, {@link Pan#roomIn}). Each frame
 * ({@link #pose}): every pan turns about its top edge, <b>outwards</b> only (a side pan never into the body or the roof), by
 * a swing ({@link Swing}: damped springs driven by the speed, the acceleration, the turns, the jolts and the road) and a
 * wave that runs from the front to the back; the front ones are pushed back by the wind (within the room behind them), the
 * back ones lifted backwards, the side ones flare and ripple, the outer side opens in a turn; at a standstill they hang,
 * swaying a little. The left and right pans are mirror images (the same angle, the other way). Nothing allocated per frame.
 *
 * <p>Angles in degrees in Blockbench's frame (the caravan looks towards -Z, its left in -X), as {@link BbModel} turns a
 * bone (R = Rz . Ry . Rx): a positive Z turn moves a hanging pan's bottom towards +X, a positive X turn towards -Z.
 */
public final class CaravanCloth {
	private CaravanCloth() {
	}

	/** How a pan hangs: along the caravan (on a side), across it in front, across it behind. */
	public enum Kind {
		SIDE, FRONT, BACK
	}

	/** The most a pan opens outwards (degrees). */
	public static final double MAX_OPEN = 34;
	/** The most a front pan is pushed back, a back pan held forward (degrees), within its room. */
	public static final double MAX_IN = 26;
	/** The most a narrow side pan leans back in its own plane, a front or back one sideways (degrees). */
	public static final double MAX_LEAN = 14, MAX_LEAN_ACROSS = 5;
	/** A curtain ({@code rideau_*}) moves this much of a cloth's movement, never beyond {@link #MAX_CURTAIN} degrees. */
	public static final double CURTAIN_GAIN = 0.35, MAX_CURTAIN = 8;
	/** The top band of a pan (pixels) whose neighbours do not count: it barely moves. */
	static final double TOP_BAND = 1.5;
	/** How far a pan may touch what it meets (pixels) and the overlap along its edge that makes a neighbour count. */
	static final double TOUCH = 0.35, MIN_OVERLAP = 2.0, OVERLAP_SHARE = 0.2;
	/** A pivot farther than this from its pan's top edge (pixels) is reported ({@link Pan#pivotOff}). */
	public static final double PIVOT_TOLERANCE = 1.0;

	/**
	 * A pan of cloth.
	 *
	 * @param bone     its bone
	 * @param kind     how it hangs
	 * @param sign     which way is outwards along its thin axis (Blockbench): a side pan -1 on the left (-X), +1 on the
	 *                 right; a front pan -1 (-Z), a back pan +1
	 * @param hx       its hinge: the middle of its top edge (Blockbench pixels)
	 * @param height   from its hinge to its lowest point (pixels)
	 * @param width    along its hinge (pixels)
	 * @param along    where it hangs along the caravan (a side pan: its middle's z) or across it (front, back: x), pixels
	 * @param lean     0..1, how much it may lean in its own plane (1: a narrow pan, a vine or a curtain; 0: a long strip)
	 * @param roomOut  how far it may turn outwards before it meets the model (degrees, at most {@link #MAX_OPEN})
	 * @param roomIn   how far inwards (degrees, at most {@link #MAX_IN}; a side pan never goes inwards)
	 * @param curtain  a {@code rideau_*} (a door's or window's curtain: it moves less)
	 * @param pivotOff the distance from its pivot to its hinge line (pixels): beyond {@link #PIVOT_TOLERANCE} the model's
	 *                 pivot is not on the top edge (the hinge is the top edge all the same)
	 */
	public record Pan(BbModel.Bone bone, Kind kind, int sign, double hx, double hy, double hz, double height, double width, double along,
			double lean, double roomOut, double roomIn, boolean curtain, double pivotOff) {
		/** Is it on the caravan's left (-X), right? */
		public boolean left() {
			return kind == Kind.SIDE && sign < 0;
		}

		public boolean right() {
			return kind == Kind.SIDE && sign > 0;
		}
	}

	/** Is this bone's name a cloth's (a {@code tissu_*} or a {@code rideau_*})? */
	public static boolean isCloth(String name) {
		String n = name.toLowerCase(Locale.ROOT);
		return n.startsWith("tissu_") || n.startsWith("rideau_");
	}

	/**
	 * The pans of a model, one per bone given (a bone without any face is left out), read once: kind, side, hinge, size and
	 * room. The room is measured against every face of the model at rest but the cloth's own and the light beams'.
	 */
	public static List<Pan> pans(BbModel model, List<BbModel.Bone> bones) {
		List<Pan> out = new ArrayList<>();
		if (bones.isEmpty()) {
			return out;
		}
		boolean[] cloth = new boolean[model.bones.size()];
		for (BbModel.Bone b : model.bones) {
			for (BbModel.Bone a = b; a != null; a = a.parent) {
				if (isCloth(a.name)) {
					cloth[b.index] = true;
					break;
				}
			}
		}
		// the faces the pans may meet: their boxes at rest (model frame, Blockbench pixels)
		List<float[]> obstacles = new ArrayList<>();
		for (BbModel.Bone b : model.bones) {
			if (cloth[b.index] || b.fx || b.quads.isEmpty()) {
				continue;
			}
			float[] m = model.restTransform(b);
			for (BbModel.Quad q : b.quads) {
				float[] bx = box(m, q.pos);
				float[] ob = java.util.Arrays.copyOf(bx, 9);
				// and its normal (pointing out of its cube): a pan entering the cube crosses it against its normal
				for (int i = 0; i < 3; i++) {
					ob[6 + i] = m[i * 4] * q.normal[0] + m[i * 4 + 1] * q.normal[1] + m[i * 4 + 2] * q.normal[2];
				}
				obstacles.add(ob);
			}
		}
		java.util.Map<BbModel.Bone, double[]> middles = new java.util.HashMap<>();
		for (BbModel.Bone b : bones) {
			BbModel.Bone parent = b.parent == null ? b : b.parent;
			double[] mid = middles.computeIfAbsent(parent, x -> middle(model, x));
			Pan p = pan(model, b, obstacles, mid);
			if (p != null) {
				out.add(p);
			}
		}
		return out;
	}

	/** The box (min x, y, z, max x, y, z) of a quad's corners moved by a 3x4 transform. */
	private static float[] box(float[] m, float[] pos) {
		float[] r = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
		for (int k = 0; k < 4; k++) {
			float x = pos[k * 3], y = pos[k * 3 + 1], z = pos[k * 3 + 2];
			for (int i = 0; i < 3; i++) {
				float v = m[i * 4] * x + m[i * 4 + 1] * y + m[i * 4 + 2] * z + m[i * 4 + 3];
				r[i] = Math.min(r[i], v);
				r[i + 3] = Math.max(r[i + 3], v);
			}
		}
		return r;
	}

	private static Pan pan(BbModel model, BbModel.Bone bone, List<float[]> obstacles, double[] mid) {
		// its faces and its children's, at rest (model frame)
		double[] lo = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE}, hi = {-Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
		java.util.ArrayDeque<BbModel.Bone> todo = new java.util.ArrayDeque<>();
		todo.push(bone);
		boolean any = false;
		while (!todo.isEmpty()) {
			BbModel.Bone b = todo.pop();
			if (!b.quads.isEmpty()) {
				float[] m = model.restTransform(b);
				for (BbModel.Quad q : b.quads) {
					float[] bx = box(m, q.pos);
					for (int i = 0; i < 3; i++) {
						lo[i] = Math.min(lo[i], bx[i]);
						hi[i] = Math.max(hi[i], bx[i + 3]);
					}
					any = true;
				}
			}
			for (BbModel.Bone c : b.children) {
				todo.push(c);
			}
		}
		if (!any) {
			return null;
		}
		// which side it is on: its pivot against the middle of its parent (the body it hangs from)
		float[] o = bone.origin;
		double dx = hi[0] - lo[0], dz = hi[2] - lo[2];
		Kind kind;
		int sign;
		int n, u; // its thin axis, its hinge's axis
		if (dx <= dz) {
			kind = Kind.SIDE;
			n = 0;
			u = 2;
			double off = Math.abs(o[0] - mid[0]) >= 0.5 ? o[0] - mid[0] : (lo[0] + hi[0]) / 2 - mid[0];
			sign = off < 0 ? -1 : 1;
		} else {
			n = 2;
			u = 0;
			double off = Math.abs(o[2] - mid[2]) >= 0.5 ? o[2] - mid[2] : (lo[2] + hi[2]) / 2 - mid[2];
			sign = off < 0 ? -1 : 1;
			kind = sign < 0 ? Kind.FRONT : Kind.BACK;
		}
		// the hinge: its top edge (or its pivot when above it: the same hinge as its full model's, a level of detail that
		// dropped the top band), on its plane (the pivot's when it lies on the pan's thickness, else its middle)
		double top = hi[1];
		double hy = Math.max(top, o[1]);
		double centre = (lo[n] + hi[n]) / 2;
		double thick = hi[n] - lo[n];
		double plane = Math.abs(o[n] - centre) <= thick / 2 + 1.0 ? o[n] : centre;
		double[] hinge = new double[3];
		hinge[n] = plane;
		hinge[u] = (lo[u] + hi[u]) / 2;
		hinge[1] = hy;
		double height = Math.max(0.01, hy - lo[1]);
		double width = Math.max(0.01, hi[u] - lo[u]);
		boolean curtain = bone.name.toLowerCase(Locale.ROOT).startsWith("rideau_");
		// a narrow pan may lean in its own plane; a curtain does not (it hangs between the jambs of its door or window)
		double lean = curtain ? 0 : clamp((height / width - 0.4) / 0.6, 0, 1);
		double offPlane = o[n] < lo[n] ? lo[n] - o[n] : o[n] > hi[n] ? o[n] - hi[n] : 0;
		double pivotOff = Math.hypot(o[1] - top, offPlane);
		double roomOut = room(obstacles, lo, hi, n, u, plane, hy, height, sign, MAX_OPEN);
		double roomIn = kind == Kind.SIDE ? 0 : room(obstacles, lo, hi, n, u, plane, hy, height, -sign, MAX_IN);
		return new Pan(bone, kind, sign, hinge[0], hinge[1], hinge[2], height, width, kind == Kind.SIDE ? hinge[2] : hinge[0], lean, roomOut, roomIn,
				curtain, pivotOff);
	}

	/**
	 * How far a pan may turn towards {@code dir} along its thin axis {@code n} (degrees, at most {@code max}). A face beyond
	 * its plane overlapping it well along its hinge and below its top band: a point at depth y moves y tan(angle) towards
	 * it (what it already touches at rest stops it at once). A small one at its edge (a lantern, the corner of the roof at
	 * the end of a long strip): its points facing it are swept degree by degree, stopped where one would enter it.
	 */
	private static double room(List<float[]> obstacles, double[] lo, double[] hi, int n, int u, double plane, double hy, double height, int dir,
			double max) {
		double width = hi[u] - lo[u];
		double need = Math.min(width, Math.max(MIN_OVERLAP, OVERLAP_SHARE * width)) - 1e-3;
		double best = max;
		for (int i = 0, k = obstacles.size(); i < k; i++) {
			float[] b = obstacles.get(i);
			double overlapU = Math.min(hi[u], b[u + 3]) - Math.max(lo[u], b[u]);
			if (overlapU <= 0) {
				continue;
			}
			if (overlapU < need) {
				best = Math.min(best, sweep(b, Math.max(lo[u], b[u]), Math.min(hi[u], b[u + 3]), n, plane, hy, hi[1], height, dir, best));
				continue;
			}
			double overlapV = Math.min(Math.min(hy - TOP_BAND, hi[1]), b[4]) - Math.max(lo[1], b[1]);
			if (overlapV <= 0.05) {
				continue;
			}
			double d;
			if (dir > 0) {
				if (b[n + 3] <= plane + 1e-3) {
					continue;
				}
				d = Math.max(0, b[n] - plane);
			} else {
				if (b[n] >= plane - 1e-3) {
					continue;
				}
				d = Math.max(0, plane - b[n + 3]);
			}
			double depth = Math.max(0.5, Math.min(height, hy - Math.max(lo[1], b[1])));
			double a = Math.toDegrees(Math.atan((d + TOUCH) / depth));
			best = Math.min(best, a);
		}
		return best;
	}

	/**
	 * The angle (degrees, below {@code best}) at which a pan's points facing a small face (its box {@code b}, its normal)
	 * would first cross it entering its cube, turning towards {@code dir}; {@code best} when none does. The points: depths
	 * from its top band to its bottom; they rise as they turn (n = plane + dir y sin a, v = hy - y cos a).
	 */
	private static double sweep(float[] b, double u0, double u1, int n, double plane, double hy, double top, double height, int dir,
			double best) {
		// beyond the swept region: nothing to meet
		double reach = height + 0.5;
		if (dir > 0 ? b[n + 3] < plane - 0.05 || b[n] > plane + reach : b[n] > plane + 0.05 || b[n + 3] < plane - reach) {
			return best;
		}
		if (b[4] < hy - reach || b[1] > hy) {
			return best;
		}
		double nn = b[6 + n], nv = b[7], nu = Math.abs(b[6 + (n == 0 ? 2 : 0)]);
		if (nu >= Math.max(Math.abs(nn), Math.abs(nv))) {
			return best; // a face across the hinge: the pan's points never cross it (they keep their place along the hinge)
		}
		// the face TOUCH inside its cube, TOUCH narrower: grazing it does not count
		double n0 = b[n], n1 = b[n + 3], v0 = b[1], v1 = b[4];
		if (Math.abs(nn) >= Math.abs(nv)) {
			double f = nn > 0 ? n1 - TOUCH : n0 + TOUCH;
			n0 = n1 = f;
			v0 += TOUCH;
			v1 -= TOUCH;
		} else {
			double f = nv > 0 ? v1 - TOUCH : v0 + TOUCH;
			v0 = v1 = f;
			n0 += TOUCH;
			n1 -= TOUCH;
		}
		if (n0 > n1 || v0 > v1) {
			return best;
		}
		int steps = (int) Math.ceil(best);
		double first = Math.max(TOP_BAND, hy - top) + 0.5; // its cloth only (a hinge above it: the band in between is empty)
		for (int j = 0; j <= 6; j++) {
			double y = first + (height - first) * j / 6.0;
			if (y <= 0) {
				continue;
			}
			double pn = plane, pv = hy - y;
			for (int s = 1; s <= steps; s++) {
				double a = Math.toRadians(s);
				double qn = plane + dir * y * Math.sin(a), qv = hy - y * Math.cos(a);
				// entering its cube: moving against its normal, through its face
				if ((qn - pn) * nn + (qv - pv) * nv < 0 && segmentHits(pn, pv, qn, qv, n0, v0, n1, v1)) {
					return Math.min(best, s - 1);
				}
				pn = qn;
				pv = qv;
			}
		}
		return best;
	}

	/** Does the segment (an, av)-(bn, bv) meet the rectangle [n0, n1] x [v0, v1] (slabs; a flat face is a segment)? */
	private static boolean segmentHits(double an, double av, double bn, double bv, double n0, double v0, double n1, double v1) {
		double t0 = 0, t1 = 1;
		double[] p = {an, av}, d = {bn - an, bv - av}, lo = {n0 - 1e-4, v0 - 1e-4}, hi = {n1 + 1e-4, v1 + 1e-4};
		for (int i = 0; i < 2; i++) {
			if (Math.abs(d[i]) < 1e-12) {
				if (p[i] < lo[i] || p[i] > hi[i]) {
					return false;
				}
			} else {
				double ta = (lo[i] - p[i]) / d[i], tb = (hi[i] - p[i]) / d[i];
				t0 = Math.max(t0, Math.min(ta, tb));
				t1 = Math.min(t1, Math.max(ta, tb));
				if (t0 > t1) {
					return false;
				}
			}
		}
		return true;
	}

	/** The middle of a bone's faces and its children's, at rest (model frame, Blockbench pixels). */
	private static double[] middle(BbModel model, BbModel.Bone root) {
		double[] lo = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE}, hi = {-Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
		java.util.ArrayDeque<BbModel.Bone> todo = new java.util.ArrayDeque<>();
		todo.push(root);
		boolean any = false;
		while (!todo.isEmpty()) {
			BbModel.Bone b = todo.pop();
			if (!b.quads.isEmpty() && !b.fx) {
				float[] m = model.restTransform(b);
				for (BbModel.Quad q : b.quads) {
					float[] bx = box(m, q.pos);
					for (int i = 0; i < 3; i++) {
						lo[i] = Math.min(lo[i], bx[i]);
						hi[i] = Math.max(hi[i], bx[i + 3]);
					}
					any = true;
				}
			}
			for (BbModel.Bone c : b.children) {
				todo.push(c);
			}
		}
		if (!any) {
			return new double[] {root.origin[0], root.origin[1], root.origin[2]};
		}
		return new double[] {(lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2};
	}

	// ------------------------------------------------------------------ the swing (one per caravan, client)

	/** What a caravan's roof cloth does (client, one per caravan): advanced each frame it is animated. */
	public static final class Swing {
		/** The springs of the flare, the trail and the turn: about 1.2 swings a second, well damped; the road's bumps quicker. */
		static final double OMEGA = 2 * Math.PI * 1.2, ZETA = 0.42, OMEGA_BUMP = 2 * Math.PI * 2.6, ZETA_BUMP = 0.3;
		private static final double STEP = 1 / 120.0;
		double flare, flareV, trail, trailV, turn, turnV, bump, bumpV;
		/** The wave's phase (radians, it runs faster with the speed), its amplitude (degrees), the gait's beat (degrees). */
		double wave, waveAmp = REST_WAVE, beat;
		private double carry;
		/** The wave's amplitude at a standstill: the cloth sways a little. */
		static final double REST_WAVE = 0.9;

		/**
		 * Advances it.
		 *
		 * @param dt     seconds since the last update (capped at 0.25)
		 * @param speed  the caravan's speed forward (blocks per tick, negative backing up)
		 * @param accel  its acceleration forward (blocks per tick squared)
		 * @param turn   its turn (degrees per tick, positive to the right)
		 * @param rough  0..1, how rough the ground is
		 * @param kick   a change of step this frame: negative speeding up (the cloth thrown back), positive slowing down; 0 none
		 * @param noise  a random number (a normal deviate): the road's shocks
		 * @param walk   how much of the gait is a walk (0..1), a trot, a gallop
		 */
		public void update(double dt, double speed, double accel, double turn, double rough, double kick, double noise, double walk, double trot,
				double gallop) {
			if (!(dt > 0) || Double.isNaN(speed)) {
				return;
			}
			double v = Math.min(1.2, Math.abs(speed) / 0.26);
			double forward = speed >= 0 ? v : -0.4 * v;
			double flareTarget = flareFor(v);
			double trailTarget = trailFor(forward, accel);
			double turnTarget = turnFor(speed, turn);
			double beatTarget = (1.2 * walk + 4.5 * trot + 6 * gallop) * Math.min(1, v * 2.5);
			double ampTarget = REST_WAVE + 7 * Math.min(1, v);
			double r = Double.isFinite(rough) ? clamp(rough, 0, 1) : 0;
			// a jolt: speeding up throws the cloth back and open, slowing down forward
			if (Double.isFinite(kick) && kick != 0) {
				trailV += -kick * 60;
				flareV += Math.abs(kick) * 40;
			}
			// the road's shocks: rougher ground, faster gaits (a random kick of the bumps' spring, as deep whatever the frame rate)
			double shake = (0.6 * r + 0.18 * v * (trot + gallop)) * (Double.isFinite(noise) ? clamp(noise, -3, 3) : 0);
			bumpV += shake * 600 * Math.sqrt(Math.min(0.25, dt));
			double hz = 0.55 + 2.2 * Math.min(1, v);
			dt = Math.min(0.25, dt) + carry;
			while (dt >= STEP) {
				double fa = OMEGA * OMEGA * (flareTarget - flare) - 2 * ZETA * OMEGA * flareV;
				double ta = OMEGA * OMEGA * (trailTarget - trail) - 2 * ZETA * OMEGA * trailV;
				double ra = OMEGA * OMEGA * (turnTarget - this.turn) - 2 * ZETA * OMEGA * turnV;
				double ba = -OMEGA_BUMP * OMEGA_BUMP * bump - 2 * ZETA_BUMP * OMEGA_BUMP * bumpV;
				flareV += fa * STEP;
				trailV += ta * STEP;
				turnV += ra * STEP;
				bumpV += ba * STEP;
				flare += flareV * STEP;
				trail += trailV * STEP;
				this.turn += turnV * STEP;
				bump += bumpV * STEP;
				waveAmp += (ampTarget - waveAmp) * Math.min(1, 2.5 * STEP);
				beat += (beatTarget - beat) * Math.min(1, 4 * STEP);
				wave += 2 * Math.PI * hz * STEP;
				dt -= STEP;
			}
			carry = dt;
			if (wave > 2 * Math.PI * 64) {
				wave -= 2 * Math.PI * 64;
			}
			flare = clamp(flare, 0, MAX_OPEN + 6);
			trail = clamp(trail, -20, 30);
			this.turn = clamp(this.turn, -14, 14);
			bump = clamp(bump, -12, 12);
		}

		/** Back at rest (hanging still), at once. */
		public void rest() {
			flare = flareV = trail = trailV = turn = turnV = bump = bumpV = beat = 0;
			waveAmp = REST_WAVE;
			carry = 0;
		}

		/** Degrees: how open the side pans are (with the speed), the trail (positive: their bottoms back), the turn's part (positive: a turn to the right, the left side opens more), the bumps. */
		public double flare() {
			return flare;
		}

		public double trail() {
			return trail;
		}

		public double turn() {
			return turn;
		}

		public double bump() {
			return bump;
		}

		/** The wave's phase (radians) and amplitude (degrees), the gait's beat (degrees). */
		public double wave() {
			return wave;
		}

		public double waveAmp() {
			return waveAmp;
		}

		public double beat() {
			return beat;
		}
	}

	/** How open the side pans are at a speed (v: 0..1.2 of the gallop, degrees). */
	public static double flareFor(double v) {
		return 18 * Math.pow(Math.max(0, v), 1.35);
	}

	/** The trail at a speed (forward: -0.4..1.2, negative backing up) and an acceleration (blocks per tick squared), degrees. */
	public static double trailFor(double forward, double accel) {
		double a = Double.isFinite(accel) ? clamp(CaravanPendulum.perSecond2(accel), -6, 6) : 0;
		return 14 * forward + 1.8 * a;
	}

	/** The turn's part (degrees, positive: a turn to the right throws the cloth to the left) at a speed and turn. */
	public static double turnFor(double speed, double turn) {
		return Double.isFinite(turn) ? clamp(2.4 * CaravanPendulum.sideways(speed, turn), -12, 12) : 0;
	}

	// ------------------------------------------------------------------ the angles

	/**
	 * The angles of one pan (degrees) for a swing's values; {@code out} receives {rx, rz} (Blockbench, about its hinge) and
	 * {@code out[2]} how open it is (positive: outwards; a front pan pushed back is negative).
	 *
	 * @param flare   the side pans' opening (degrees)
	 * @param trail   positive: bottoms back (degrees)
	 * @param turn    positive: a turn to the right (the left side opens more)
	 * @param bump    the road's bumps (degrees)
	 * @param wave    the wave's phase (radians)
	 * @param waveAmp its amplitude (degrees)
	 * @param beat    the gait's beat (degrees) and {@code stride} its phase (0..1)
	 */
	public static void angles(Pan p, double flare, double trail, double turn, double bump, double wave, double waveAmp, double beat, double stride,
			double[] out) {
		// the wave runs from the front (-Z) to the back: the same at the same place on both sides (a mirror image)
		double w = Math.sin(wave - p.along() * 0.11);
		double w2 = Math.cos(0.83 * wave - p.along() * 0.07);
		double step = Math.sin(2 * Math.PI * stride * 2 + p.along() * 0.05);
		double hop = beat * step * step;
		double gain = p.curtain() ? CURTAIN_GAIN : 1;
		double rx, rz, open;
		if (p.kind() == Kind.SIDE) {
			// flared by the speed, rippled by the wave, the outer side open in a turn, shaken by the road and the steps;
			// never inwards (a side pan only opens away from the wall)
			open = gain * (flare - p.sign() * turn + 0.7 * bump + waveAmp * (0.55 + 0.6 * w) + 0.6 * hop);
			double max = Math.min(MAX_OPEN, p.roomOut());
			if (p.curtain()) {
				max = Math.min(max, MAX_CURTAIN);
			}
			open = clamp(open, 0, max);
			// a narrow pan (a vine) leans back in its own plane with the trail
			double lean = p.lean() * clamp(gain * (0.75 * trail + 0.25 * bump + 0.5 * waveAmp * w2), -MAX_LEAN * 0.5, MAX_LEAN);
			rz = p.sign() * open;
			rx = -lean;
		} else {
			// a front pan: pushed back by the wind (within the room behind it), thrown forward braking; a back pan: lifted
			// backwards; both rippled, shaken; a narrow one swings sideways in a turn (the bottom outwards of the turn)
			double wind = p.kind() == Kind.FRONT ? -0.9 * trail : 0.8 * trail + 0.4 * flare;
			open = gain * (wind + 0.5 * bump + waveAmp * 0.6 * w + 0.3 * hop);
			double maxOut = Math.min(MAX_OPEN, p.roomOut()), maxIn = Math.min(MAX_IN, p.roomIn());
			if (p.curtain()) {
				maxOut = Math.min(maxOut, MAX_CURTAIN);
				maxIn = Math.min(maxIn, MAX_CURTAIN);
			}
			open = clamp(open, -maxIn, maxOut);
			double sideways = p.lean() * clamp(gain * (-0.8 * turn + 0.6 * waveAmp * w2), -MAX_LEAN_ACROSS, MAX_LEAN_ACROSS);
			rx = -p.sign() * open;
			rz = sideways;
		}
		out[0] = rx;
		out[1] = rz;
		out[2] = open;
	}

	// ------------------------------------------------------------------ the pose

	/**
	 * A caravan to watch (the in-game test): its seed ({@code CaravanRig.State#seed}); NaN, the last one posed. Its last
	 * pose's mean Z turn of its left and right side pans, mean X turn of its front ones, and how many frames.
	 */
	public static double watchSeed = Double.NaN;
	public static double lastLeftRz, lastRightRz, lastFrontRx, lastLeftOpen, lastRightOpen;
	public static long posed;

	/**
	 * Turns the pans of a pose (reset this frame) by a swing's values, each about its top edge: its rotation, and the
	 * translation that keeps its hinge in place when its pivot is not on it. {@code scratch}: 3 doubles.
	 */
	public static void pose(BbModel.Pose pose, List<Pan> pans, double flare, double trail, double turn, double bump, double wave, double waveAmp,
			double beat, double stride, double seed, double[] scratch) {
		double left = 0, right = 0, front = 0, leftOpen = 0, rightOpen = 0;
		int nl = 0, nr = 0, nf = 0;
		for (int i = 0, n = pans.size(); i < n; i++) {
			Pan p = pans.get(i);
			angles(p, flare, trail, turn, bump, wave, waveAmp, beat, stride, scratch);
			double rx = scratch[0], rz = scratch[1];
			BbModel.Bone b = p.bone();
			if (b.index >= pose.rot.length) {
				continue;
			}
			pose.rot[b.index][0] = (float) rx;
			pose.rot[b.index][1] = 0f;
			pose.rot[b.index][2] = (float) rz;
			// R (v - o) + o + t = R (v - h) + h: t = R (o - h) - (o - h), R = Rz . Rx
			double dx = b.origin[0] - p.hx(), dy = b.origin[1] - p.hy(), dz = b.origin[2] - p.hz();
			double a = Math.toRadians(rx), c = Math.toRadians(rz);
			double ca = Math.cos(a), sa = Math.sin(a), cc = Math.cos(c), sc = Math.sin(c);
			double y1 = dy * ca - dz * sa, z1 = dy * sa + dz * ca;
			double x2 = dx * cc - y1 * sc, y2 = dx * sc + y1 * cc;
			pose.pos[b.index][0] = (float) (x2 - dx);
			pose.pos[b.index][1] = (float) (y2 - dy);
			pose.pos[b.index][2] = (float) (z1 - dz);
			if (p.left()) {
				left += rz;
				leftOpen += scratch[2];
				nl++;
			} else if (p.right()) {
				right += rz;
				rightOpen += scratch[2];
				nr++;
			} else if (p.kind() == Kind.FRONT && !p.curtain()) {
				front += rx;
				nf++;
			}
		}
		if (Double.isNaN(watchSeed) || Math.abs(watchSeed - seed) < 1e-6) {
			lastLeftRz = nl == 0 ? 0 : left / nl;
			lastRightRz = nr == 0 ? 0 : right / nr;
			lastFrontRx = nf == 0 ? 0 : front / nf;
			lastLeftOpen = nl == 0 ? 0 : leftOpen / nl;
			lastRightOpen = nr == 0 ? 0 : rightOpen / nr;
			posed++;
		}
	}

	static double clamp(double v, double lo, double hi) {
		return v < lo ? lo : v > hi ? hi : v;
	}
}
