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
			double beatTarget = (3 * walk + 7 * trot + 9 * gallop) * Math.min(1, v * 2.5);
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
	}

	/** The angles of one pan (degrees, about X then Z) for a swing's values; {@code out} receives {rx, rz}. */
	public static void angles(Pan p, double flare, double trail, double turn, double beat, double phase, double beats, double[] out) {
		double wave = Math.sin(2 * Math.PI * phase * beats - p.along() * 0.32 + p.side() * 0.7);
		double wave2 = Math.cos(2 * Math.PI * phase * beats - p.along() * 0.32 + p.side() * 0.7);
		if (p.lateral()) {
			double f = flare - p.side() * turn + beat * (0.35 + 0.35 * wave);
			// by the shoulders: less, and never beyond what the armours were checked at (MAX_FLARE x FRONT_FLARE)
			f = p.front() ? clamp(f * FRONT_FLARE, 0, MAX_FLARE * FRONT_FLARE) : clamp(f, 0, MAX_FLARE);
			double t = clamp(trail + 0.6 * beat * wave2, MIN_TRAIL, MAX_TRAIL);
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
		for (int i = 0, n = pans.size(); i < n; i++) {
			Pan p = pans.get(i);
			angles(p, flare, trail, turn, beat, phase, beats, scratch);
			model.addRotation(pose, p.bone(), (float) scratch[0], 0f, (float) scratch[1]);
		}
		posed++;
	}

	static double clamp(double v, double lo, double hi) {
		return v < lo ? lo : v > hi ? hi : v;
	}
}
