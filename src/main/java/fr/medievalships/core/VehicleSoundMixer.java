package fr.medievalships.core;

import java.util.LinkedHashMap;
import java.util.Map;
import java.util.Random;

import fr.medievalships.core.VehicleSoundProfile.Inputs;
import fr.medievalships.core.VehicleSoundProfile.Kind;
import fr.medievalships.core.VehicleSoundProfile.Layer;

/**
 * 1.42.0: the sound controller of one vehicle, pure logic (JUnit) — the client's {@code VehicleSounds} keeps one per vehicle
 * near the player and plays what it asks through an {@link Output}.
 *
 * <ul>
 * <li>a {@code loop} layer has at most <b>one</b> live instance at any time: started when its conditions hold (fading in over
 * {@code fade_ticks}), its volume and pitch updated every tick, faded out and stopped when they no longer hold; an instance
 * the sound system dropped (a dimension change stops every sound) is replaced only once it is known dead, never doubled;</li>
 * <li>a {@code random} layer plays isolated sounds: a progress grows by its {@code rate} each tick and a sound plays when
 * it reaches a target drawn in {@code interval} (so a faster vehicle creaks more often), with jittered volume and pitch and a
 * random offset around the anchor ({@code spread}): never the same creak every 5 seconds;</li>
 * <li>an impact plays once per collision, louder for a harder one.</li>
 * </ul>
 */
public final class VehicleSoundMixer {
	/** A turn rate of this many degrees per tick is a full turn (input {@code turn} = 1). */
	public static final double FULL_TURN = 4.0;
	/** Acceleration input: gaining this share of the top speed per tick is 1. */
	public static final double FULL_ACCEL = 0.01;
	/** Above this {@code accel} the vehicle is accelerating (below its opposite: slowing down). */
	public static final double ACCELERATING = VehicleSoundProfile.ACCEL_THRESHOLD;
	/** Ticks an instance may report itself dead before it is replaced (the sound system needs a tick to start one). */
	public static final int DEAD_TICKS = 3;
	/** Ticks before trying again a loop the output could not start (unknown sound...). */
	public static final int RETRY_TICKS = 100;

	/** Where the sounds go (the client's sound manager; a recorder in the tests). */
	public interface Output {
		/**
		 * Starts the repeating instance of a loop layer at its anchor.
		 *
		 * @return a handle, or null if it cannot play (unknown sound)
		 */
		Object startLoop(Layer layer, float volume, float pitch);

		/** Is this instance still playing (or still about to)? */
		boolean alive(Object handle);

		/** New volume and pitch for this tick (the output also moves it with the vehicle). */
		void updateLoop(Object handle, float volume, float pitch);

		/** Stops it now. */
		void stopLoop(Object handle);

		/** One sound at the anchor plus a local offset (a random layer, the impact). */
		void playOnce(String sound, String anchor, double ox, double oy, double oz, float volume, float pitch);
	}

	private static final class LoopState {
		Object handle;
		double gain;
		float volumeJitter = 1f, pitchJitter = 1f;
		int deadTicks;
		int retryIn;
	}

	private static final class RandomState {
		double progress;
		double target;
	}

	private final VehicleSoundProfile profile;
	private final Random random;
	private final Map<String, LoopState> loops = new LinkedHashMap<>();
	private final Map<String, RandomState> randoms = new LinkedHashMap<>();
	private double lastAbsSpeed = Double.NaN;
	private double accel;
	private double lastImpactTime = Double.NaN;
	private boolean closed;
	private Inputs lastInputs = new Inputs(0, 0, 0, 0, false, false);
	/** Sounds started since creation (loops and isolated sounds): tests and the debug read-out. */
	private int loopsStarted, oneShots;

	public VehicleSoundMixer(VehicleSoundProfile profile, Random random) {
		this.profile = profile;
		this.random = random;
		for (Layer l : profile.layers()) {
			if (l.kind() == Kind.LOOP) {
				loops.put(l.id(), new LoopState());
			} else {
				RandomState r = new RandomState();
				r.target = drawInterval(l);
				r.progress = random.nextDouble() * r.target; // vehicles side by side never creak together
				randoms.put(l.id(), r);
			}
		}
	}

	public VehicleSoundProfile profile() {
		return profile;
	}

	/**
	 * The normalised inputs ({@link Inputs}) from the vehicle's state.
	 *
	 * @param forwardSpeed blocks per tick (signed)
	 * @param topSpeed     blocks per tick
	 * @param turnRate     degrees per tick (signed)
	 * @param accelSmoothed smoothed speed change per tick (blocks per tick per tick)
	 */
	public static Inputs inputs(double forwardSpeed, double topSpeed, double turnRate, double accelSmoothed, double rough) {
		double top = Math.max(1e-3, topSpeed);
		double speed = clamp(Math.abs(forwardSpeed) / top, 0, 1);
		double turn = clamp(Math.abs(turnRate) / FULL_TURN, 0, 1);
		double a = clamp(accelSmoothed / (FULL_ACCEL * top), -1, 1);
		return new Inputs(speed, turn, a, clamp(rough, 0, 1), speed > 0.02, a > ACCELERATING);
	}

	/**
	 * One client tick of the vehicle.
	 *
	 * @param impact {@code PilotedVehicle#lastImpact}: strength 0..1 and world time, {@code {0, -1}} when none
	 * @param master the player's volume setting (multiplies every volume)
	 */
	public void tick(double forwardSpeed, double topSpeed, double turnRate, double rough, float[] impact, double master, Output out) {
		if (closed) {
			return;
		}
		double abs = Math.abs(forwardSpeed);
		double delta = Double.isNaN(lastAbsSpeed) ? 0 : abs - lastAbsSpeed;
		lastAbsSpeed = abs;
		accel += (delta - accel) * 0.25;
		Inputs in = inputs(forwardSpeed, topSpeed, turnRate, accel, rough);
		lastInputs = in;
		double m = clamp(master, 0, 4);
		for (Layer l : profile.layers()) {
			if (l.kind() == Kind.LOOP) {
				tickLoop(l, loops.get(l.id()), in, m, out);
			} else {
				tickRandom(l, randoms.get(l.id()), in, m, out);
			}
		}
		if (impact != null && impact.length >= 2) {
			double time = impact[1];
			if (Double.isNaN(lastImpactTime)) {
				lastImpactTime = time; // a collision from before this controller existed is not played
			} else if (time >= 0 && time != lastImpactTime) {
				lastImpactTime = time;
				VehicleSoundProfile.Impact i = profile.impact();
				double strength = clamp(impact[0], 0, 1);
				if (i != null && strength >= i.min() && m > 0) {
					double v = i.volume().value(in) * (0.35 + 0.65 * strength) * jitter(i.volume().jitter()) * m;
					double p = i.pitch().value(in) * (1.1 - 0.2 * strength) * jitter(i.pitch().jitter());
					out.playOnce(i.sound(), i.anchor(), 0, 0, 0, (float) clamp(v, 0, 4), (float) clamp(p, 0.5, 2));
					oneShots++;
				}
			}
		}
	}

	private void tickLoop(Layer l, LoopState s, Inputs in, double master, Output out) {
		boolean on = l.when().test(in) && master > 0;
		double step = l.fadeTicks() <= 0 ? 1 : 1.0 / l.fadeTicks();
		s.gain = clamp(s.gain + (on ? step : -step), 0, 1);
		if (s.handle != null && !out.alive(s.handle)) {
			if (++s.deadTicks >= DEAD_TICKS) {
				out.stopLoop(s.handle); // dropped by the sound system: make sure, then forget it (replaced below)
				s.handle = null;
				s.deadTicks = 0;
			}
		} else {
			s.deadTicks = 0;
		}
		if (s.retryIn > 0) {
			s.retryIn--;
		}
		float volume = (float) clamp(s.gain * l.volume().value(in) * s.volumeJitter * master, 0, 4);
		float pitch = (float) clamp(l.pitch().value(in) * s.pitchJitter, 0.5, 2);
		if (s.handle == null) {
			if (on && s.gain > 0 && s.retryIn == 0) {
				s.volumeJitter = (float) jitter(l.volume().jitter());
				s.pitchJitter = (float) jitter(l.pitch().jitter());
				volume = (float) clamp(s.gain * l.volume().value(in) * s.volumeJitter * master, 0, 4);
				pitch = (float) clamp(l.pitch().value(in) * s.pitchJitter, 0.5, 2);
				s.handle = out.startLoop(l, Math.max(0.001f, volume), pitch);
				if (s.handle == null) {
					s.retryIn = RETRY_TICKS;
				} else {
					loopsStarted++;
				}
			}
			return;
		}
		if (!on && s.gain <= 0) {
			out.stopLoop(s.handle);
			s.handle = null;
			return;
		}
		out.updateLoop(s.handle, volume, pitch);
	}

	private void tickRandom(Layer l, RandomState s, Inputs in, double master, Output out) {
		if (!l.when().test(in) || master <= 0) {
			return;
		}
		s.progress += Math.max(0, l.rate().value(in));
		if (s.progress < s.target) {
			return;
		}
		s.progress = 0;
		s.target = drawInterval(l);
		double v = l.volume().value(in) * jitter(l.volume().jitter()) * master;
		double p = l.pitch().value(in) * jitter(l.pitch().jitter());
		if (v <= 0) {
			return;
		}
		double[] sp = l.spread();
		out.playOnce(l.sound(), l.anchor(), (random.nextDouble() * 2 - 1) * sp[0], (random.nextDouble() * 2 - 1) * sp[1],
				(random.nextDouble() * 2 - 1) * sp[2], (float) clamp(v, 0, 4), (float) clamp(p, 0.5, 2));
		oneShots++;
	}

	private double drawInterval(Layer l) {
		return l.intervalMin() + random.nextDouble() * (l.intervalMax() - l.intervalMin());
	}

	private double jitter(double j) {
		return j <= 0 ? 1 : 1 + (random.nextDouble() * 2 - 1) * j;
	}

	/** Stops every loop now (the vehicle is gone, out of range, the world changed). Further ticks do nothing. */
	public void close(Output out) {
		if (closed) {
			return;
		}
		closed = true;
		for (LoopState s : loops.values()) {
			if (s.handle != null) {
				out.stopLoop(s.handle);
				s.handle = null;
			}
		}
	}

	public boolean closed() {
		return closed;
	}

	/** Loop instances currently held (at most one per loop layer). */
	public int liveLoops() {
		int n = 0;
		for (LoopState s : loops.values()) {
			if (s.handle != null) {
				n++;
			}
		}
		return n;
	}

	/** The instance held for a loop layer, or null. */
	public Object loopHandle(String layerId) {
		LoopState s = loops.get(layerId);
		return s == null ? null : s.handle;
	}

	/** Loop instances started since creation. */
	public int loopsStarted() {
		return loopsStarted;
	}

	/** Isolated sounds played since creation. */
	public int oneShots() {
		return oneShots;
	}

	public Inputs lastInputs() {
		return lastInputs;
	}

	private static double clamp(double v, double lo, double hi) {
		return Double.isNaN(v) ? lo : Math.max(lo, Math.min(hi, v));
	}
}
