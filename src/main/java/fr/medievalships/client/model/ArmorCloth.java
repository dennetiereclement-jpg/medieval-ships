package fr.medievalships.client.model;

import java.util.ArrayList;
import java.util.List;

import fr.medievalships.core.caravan.CaravanPendulum;

/**
 * The cloth of a horse's barding that floats with the gait (1.48.0, team C, pure): the caparison's skirts and fringes of an
 * armour are elements named {@code pan_*} ({@link BbModel#PAN_PREFIX}, the armours' contract in
 * {@code docs/CARAVANES_CHEVAUX.md}), each read as a bone of its own pivoting about its element's {@code origin} (the
 * middle of its top edge). Here: which way each pan hangs ({@link #pans}), a caravan's swing ({@link Swing}: two damped
 * springs driven by the speed, the acceleration and the turns, and the beat of the steps) and the angles it gives each pan
 * ({@link #pose}), with nothing allocated per frame.
 *
 * <p>Angles in degrees, in the armour's raw frame (the horse looks towards -X, its left in -Z), as Blockbench turns a bone
 * (R = Rz . Ry . Rx). A pan on a flank (thin along z) flares OUTWARDS only (about X: never into the horse), and leans back
 * or forth in its own plane (about Z: it stays at its distance from the body); a pan in front or behind (thin along x)
 * flares outwards about Z only.
 */
public final class ArmorCloth {
	private ArmorCloth() {
	}

	/** The most a pan flares outwards (degrees). */
	public static final double MAX_FLARE = 32;
	/** The most a pan leans back (bottom backwards, degrees) and forth (negative). */
	public static final double MAX_TRAIL = 26, MIN_TRAIL = -14;
	/** Pans whose pivot is ahead of this (raw x, pixels: by the shoulders) flare less. */
	public static final double FRONT_X = -5.0;
	/** How much the pans by the shoulders flare (of the others' flare). */
	public static final double FRONT_FLARE = 0.55;

	// ---- 1.49.4 (équipe C): the pans by the legs open for them, the cloth flutters at the gallop
	/** How much a pan by a leg opens (degrees of flare) per degree the leg swings forward, and leans with it. */
	public static final double LEG_OPEN = 0.5, LEG_LEAN = 0.35;
	/** The pans by the shoulders follow the forelegs from {@link #FRONT_X} to this (raw x: full ahead of it). */
	public static final double LEG_FRONT_FULL = -13.0;
	/** The pans by the croup follow the hind legs from this (raw x) to {@link #LEG_BACK_FULL}. */
	public static final double LEG_BACK_FROM = 6.0, LEG_BACK_FULL = 13.0;
	/** The legs read: forelegs left and right, hind legs left and right (the order of {@code legs}). */
	public static final int LEGS = 4;
	/** The flutter's pace (swings a second) and its most (degrees), at a full gallop. */
	public static final double FLUTTER_HZ = 0.85, MAX_FLUTTER = 3.5;
	/** How late the steps' beat runs behind the body (of a cycle). */
	public static final double BEAT_LAG = 0.08;

	/** How much a pan follows its side's leg (0..1) and which leg (index in {@code legs}, -1 none). */
	static double legWeight(Pan p) {
		if (!p.lateral()) {
			return 0;
		}
		double x = p.along();
		if (x < FRONT_X) {
			return smooth((FRONT_X - x) / (FRONT_X - LEG_FRONT_FULL));
		}
		if (x > LEG_BACK_FROM) {
			return smooth((x - LEG_BACK_FROM) / (LEG_BACK_FULL - LEG_BACK_FROM));
		}
		return 0;
	}

	static int legOf(Pan p) {
		if (!p.lateral()) {
			return -1;
		}
		boolean left = p.side() < 0;
		if (p.along() < FRONT_X) {
			return left ? 0 : 1;
		}
		return p.along() > LEG_BACK_FROM ? (left ? 2 : 3) : -1;
	}

	static double smooth(double t) {
		t = clamp(t, 0, 1);
		return t * t * (3 - 2 * t);
	}

	/** A pan: its bone, its side (-1 left, +1 right; 0 in front or behind), where it hangs along the horse, which way it faces. */
	public record Pan(BbModel.Bone bone, int side, double along, boolean lateral, boolean front) {
	}

	/** The pans of an armour read with its pans ({@link BbModel#BbModel(com.google.gson.JsonObject, BbModel.Split, BbModel.FaceFilter, boolean)}). */
	public static List<Pan> pans(BbModel armor) {
		List<Pan> out = new ArrayList<>();
		for (BbModel.Bone b : armor.bones) {
			if (!b.name.startsWith(BbModel.PAN_PREFIX) || b.parent == null || b.quads.isEmpty()) {
				continue;
			}
			float[] lo = {Float.MAX_VALUE, Float.MAX_VALUE, Float.MAX_VALUE}, hi = {-Float.MAX_VALUE, -Float.MAX_VALUE, -Float.MAX_VALUE};
			for (BbModel.Quad q : b.quads) {
				for (int k = 0; k < 4; k++) {
					for (int a = 0; a < 3; a++) {
						lo[a] = Math.min(lo[a], q.pos[k * 3 + a]);
						hi[a] = Math.max(hi[a], q.pos[k * 3 + a]);
					}
				}
			}
			double dx = hi[0] - lo[0], dz = hi[2] - lo[2];
			boolean lateral = dz <= dx;
			// 1.49.4 (équipe C): a pan drawn flared (the bell of the caparison, its element turned outwards about X) is no
			// longer thinner along z than along x: which way it faces is read from the normal of its broadest face
			BbModel.Quad broad = null;
			double most = -1;
			for (BbModel.Quad q : b.quads) {
				double ax = q.pos[3] - q.pos[0], ay = q.pos[4] - q.pos[1], az = q.pos[5] - q.pos[2];
				double bx = q.pos[9] - q.pos[0], by = q.pos[10] - q.pos[1], bz = q.pos[11] - q.pos[2];
				double cx2 = ay * bz - az * by, cy2 = az * bx - ax * bz, cz2 = ax * by - ay * bx;
				double area = cx2 * cx2 + cy2 * cy2 + cz2 * cz2;
				if (area > most) {
					most = area;
					broad = q;
				}
			}
			if (broad != null && broad.normal != null) {
				lateral = Math.abs(broad.normal[2]) >= Math.abs(broad.normal[0]);
			}
			double cz = (lo[2] + hi[2]) / 2, cx = (lo[0] + hi[0]) / 2;
			int side = lateral ? (cz < 0 ? -1 : 1) : 0;
			out.add(new Pan(b, side, b.origin[0], lateral, lateral ? b.origin[0] < FRONT_X : cx < 0));
		}
		return out;
	}

	/** What the cloth of one caravan's horse does (client, one per caravan): advanced each frame it is animated. */
	public static final class Swing {
		/** Spring of the swing: about 1.1 swings a second, well damped. */
		static final double OMEGA = 2 * Math.PI * 1.1, ZETA = 0.42;
		private static final double STEP = 1 / 120.0;
		/** Flare and lean (degrees) and their rates, the turn's flare (left side more, degrees), the steps' beat (degrees). */
		double flare, flareV, trail, trailV, turn, turnV, beat;
		/** The gait's shared phase (0..1) and how many beats per cycle (two at the trot). */
		double phase, beats = 1;
		private double carry;
		/** 1.49.4 (équipe C): its own clock (seconds) and the flutter of the cloth at speed (degrees). */
		double clock, flutter;

		/**
		 * Advances it.
		 *
		 * @param dt     seconds since the last update (capped at 0.25)
		 * @param speed  the caravan's speed forward (blocks per tick, negative backing up)
		 * @param accel  its acceleration forward (blocks per tick squared)
		 * @param turn   its turn (degrees per tick, positive to the right)
		 * @param walk   how much of the gait is a walk (0..1), a trot, a gallop (the canter counted in)
		 * @param phase  the gait's shared phase (0..1)
		 */
		public void update(double dt, double speed, double accel, double turn, double walk, double trot, double gallop, double phase) {
			if (!(dt > 0) || Double.isNaN(speed)) {
				return;
			}
			double v = Math.min(1.2, Math.abs(speed) / 0.26);
			double forward = speed >= 0 ? v : -0.3 * v;
			double flareTarget = 20 * Math.pow(Math.max(0, forward), 1.6);
			double trailTarget = 12 * forward + 1.6 * clamp(CaravanPendulum.perSecond2(accel), -6, 6);
			// a turn to the right throws the cloth to the left (outwards): the left side flares more, the right less
			double turnTarget = clamp(2.2 * CaravanPendulum.sideways(speed, turn), -10, 10);
			// 1.49.4 (équipe C): the cloth ripples more at the walk (4.5 instead of 3), flutters at the gallop
			double beatTarget = (4.5 * walk + 7 * trot + 9 * gallop) * Math.min(1, v * 2.5);
			double flutterTarget = MAX_FLUTTER * clamp(gallop + 0.4 * trot, 0, 1) * Math.min(1, v);
			clock = (clock + Math.min(0.25, dt)) % 1000.0;
			this.phase = phase - Math.floor(phase);
			this.beats = trot > Math.max(walk, gallop) ? 2 : 1;
			dt = Math.min(0.25, dt) + carry;
			while (dt >= STEP) {
				double fa = OMEGA * OMEGA * (flareTarget - flare) - 2 * ZETA * OMEGA * flareV;
				double ta = OMEGA * OMEGA * (trailTarget - trail) - 2 * ZETA * OMEGA * trailV;
				double ra = OMEGA * OMEGA * (turnTarget - this.turn) - 2 * ZETA * OMEGA * turnV;
				flareV += fa * STEP;
				trailV += ta * STEP;
				turnV += ra * STEP;
				flare += flareV * STEP;
				trail += trailV * STEP;
				this.turn += turnV * STEP;
				beat += (beatTarget - beat) * Math.min(1, 4 * STEP);
				flutter += (flutterTarget - flutter) * Math.min(1, 2 * STEP); // 1.49.4 (équipe C)
				dt -= STEP;
			}
			carry = dt;
			flare = clamp(flare, 0, MAX_FLARE);
			trail = clamp(trail, MIN_TRAIL, MAX_TRAIL);
			this.turn = clamp(this.turn, -12, 12);
		}

		/** Back at rest (hanging still), at once. */
		public void rest() {
			flare = flareV = trail = trailV = turn = turnV = beat = 0;
			carry = 0;
			flutter = 0; // 1.49.4 (équipe C)
		}

		public double flare() {
			return flare;
		}

		public double trail() {
			return trail;
		}

		public double turnFlare() {
			return turn;
		}

		public double beat() {
			return beat;
		}

		public double phase() {
			return phase;
		}

		public double beats() {
			return beats;
		}

		/** 1.49.4 (équipe C): the flutter at speed (degrees) and the swing's clock (seconds). */
		public double flutter() {
			return flutter;
		}

		public double clock() {
			return clock;
		}
	}

	/** The angles of one pan (degrees, about X then Z) for a swing's values; {@code out} receives {rx, rz}. */
	public static void angles(Pan p, double flare, double trail, double turn, double beat, double phase, double beats, double[] out) {
		angles(p, flare, trail, turn, beat, phase, beats, 0, 0, null, out);
	}

	/**
	 * 1.49.4 (équipe C): the same with the flutter at speed ({@code flutter} degrees, {@code clock} seconds) and the legs
	 * ({@code legs}: how far each leg swings forward, degrees, {@link #LEGS} of them; null: still): the pans by a leg open
	 * and lean forward as it comes forward, and all stay within the bounds the armours were checked at.
	 */
	public static void angles(Pan p, double flare, double trail, double turn, double beat, double phase, double beats, double flutter,
			double clock, double[] legs, double[] out) {
		double arg = 2 * Math.PI * (phase - BEAT_LAG) * beats - p.along() * 0.32 + p.side() * 0.7;
		double wave = Math.sin(arg);
		double wave2 = Math.cos(arg);
		double open = 0, lean = 0;
		int leg = legs == null ? -1 : legOf(p);
		if (leg >= 0 && leg < legs.length) {
			double fwd = Math.max(0, legs[leg]) * legWeight(p);
			open = LEG_OPEN * fwd;
			lean = (leg < 2 ? -LEG_LEAN : 0.5 * LEG_LEAN) * fwd;
		}
		double flut = flutter == 0 ? 0 : flutter * Math.sin(2 * Math.PI * FLUTTER_HZ * clock - p.along() * 0.21 + p.side() * 1.3);
		if (p.lateral()) {
			double f = flare - p.side() * turn + beat * (0.35 + 0.35 * wave) + open + flut;
			// by the shoulders: less, and never beyond what the armours were checked at (MAX_FLARE x FRONT_FLARE)
			f = p.front() ? clamp(f * FRONT_FLARE, 0, MAX_FLARE * FRONT_FLARE) : clamp(f, 0, MAX_FLARE);
			double t = clamp(trail + 0.6 * beat * wave2 + lean + 0.4 * flut, MIN_TRAIL, MAX_TRAIL);
			out[0] = -p.side() * f;
			out[1] = t;
		} else {
			// in front of the chest or behind the croup: outwards about Z only (never into the horse)
			double f = clamp(0.5 * flare + Math.max(0, p.front() ? -trail : trail) * 0.5 + beat * (0.3 + 0.3 * wave), 0, MAX_FLARE);
			out[0] = 0;
			out[1] = p.front() ? -f : f;
		}
	}

	/** How many times an armour's pans were posed (render thread; the in-game test). */
	public static long posed;

	/** Turns the pans of an armour's pose (its scratch pose, reset this frame) by a swing's values; nothing when there is none. */
	public static void pose(BbModel model, BbModel.Pose pose, List<Pan> pans, double flare, double trail, double turn, double beat, double phase,
			double beats, double[] scratch) {
		pose(model, pose, pans, flare, trail, turn, beat, phase, beats, 0, 0, null, scratch);
	}

	/** 1.49.4 (équipe C): the same with the flutter and the legs ({@link #angles(Pan, double, double, double, double, double, double, double, double, double[], double[])}). */
	public static void pose(BbModel model, BbModel.Pose pose, List<Pan> pans, double flare, double trail, double turn, double beat, double phase,
			double beats, double flutter, double clock, double[] legs, double[] scratch) {
		for (int i = 0, n = pans.size(); i < n; i++) {
			Pan p = pans.get(i);
			angles(p, flare, trail, turn, beat, phase, beats, flutter, clock, legs, scratch);
			model.addRotation(pose, p.bone(), (float) scratch[0], 0f, (float) scratch[1]);
		}
		posed++;
	}

	static double clamp(double v, double lo, double hi) {
		return v < lo ? lo : v > hi ? hi : v;
	}
}
