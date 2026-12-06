package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.List;
import java.util.SplittableRandom;
import java.util.function.ToDoubleFunction;

/**
 * Which animations the caravan's horse plays (1.42.0, client): {@code StandIdle} at rest (now and then {@code HeadShake},
 * {@code TailSwish} or {@code Sniff}), {@code Walk}, {@code Trot}, {@code Canter}, {@code Gallop} as the speed grows,
 * {@code WalkingBackwards} backing up, {@code TurnLeftCycle} / {@code TurnRightCycle} turning on the spot; cross-fades
 * between them, and a playback speed proportional to the real speed (the hooves do not slide): each gait has its natural
 * speed, the speed of the team at which its animation played at its own pace matches the ground ({@link Speeds}).
 *
 * <p>The moving gaits share one phase (the fraction of the stride done), so that a cross-fade from the walk to the trot
 * keeps the legs together. Animations the horse model lacks are skipped (their weight goes to the nearest gait it has).
 */
public final class HorseGait {
	public static final String IDLE = "StandIdle", WALK = "Walk", TROT = "Trot", CANTER = "Canter", GALLOP = "Gallop",
			BACK = "WalkingBackwards", TURN_LEFT = "TurnLeftCycle", TURN_RIGHT = "TurnRightCycle";
	/** The idle extras, played once now and then at rest. */
	public static final List<String> EXTRAS = List.of("HeadShake", "TailSwish", "Sniff");
	/** The forward gaits, slowest first. */
	static final String[] GAITS = {WALK, TROT, CANTER, GALLOP};

	/**
	 * Natural speeds (blocks per tick) at which each animation played at its own pace matches the ground, and the turn rate
	 * (degrees per tick) of the turning cycles. The defaults are the external horse's, measured on its strides (the speed at
	 * which a hoof on the ground moves back under the body); {@code chevaux.json} may give others per horse
	 * ({@code "allures": {"Walk": 0.038, ...}}). The gallop's is above the caravan's top speed: at full speed the team
	 * gallops heavily (the animation slowed down rather than the hooves sliding).
	 */
	public static final class Speeds {
		public double walk = 0.038, trot = 0.148, canter = 0.209, gallop = 0.43, back = 0.035, turn = 3.0;
		/** The cycles made the other way round (their hooves slide forward on the ground as drawn): played backwards. */
		public final java.util.Set<String> reversed = new java.util.HashSet<>();

		public double of(String gait) {
			return switch (gait) {
				case WALK -> walk;
				case TROT -> trot;
				case CANTER -> canter;
				case GALLOP -> gallop;
				case BACK -> back;
				default -> 1;
			};
		}

		/**
		 * Sets a natural speed (blocks per tick, the gait's own way: forward for the forward gaits, backward for
		 * {@code WalkingBackwards}); a negative one is a cycle made the other way round (its hooves slide on the ground as
		 * drawn): its size is kept and the cycle is played backwards.
		 */
		public void set(String gait, double v) {
			if (!(Math.abs(v) > 0.001) || Math.abs(v) > 2 || gait.startsWith("Turn") && v < 0) {
				return;
			}
			if (v < 0) {
				reversed.add(gait);
			} else {
				reversed.remove(gait);
			}
			v = Math.abs(v);
			switch (gait) {
				case WALK -> walk = v;
				case TROT -> trot = v;
				case CANTER -> canter = v;
				case GALLOP -> gallop = v;
				case BACK -> back = v;
				case "Turn", "TurnCycle" -> turn = v;
				default -> {
				}
			}
		}
	}

	/** An animation to apply this frame: name, time (seconds), weight. */
	public record Layer(String animation, float time, float weight) {
	}

	/** Speeds (blocks per tick) at which a gait has fully replaced the slower one: idle-walk, walk-trot, trot-canter, canter-gallop. */
	static final double[][] BANDS = {{0.008, 0.025}, {0.055, 0.075}, {0.145, 0.165}, {0.225, 0.245}};
	private static final double FADE_SECONDS = 0.22;
	private static final double MIN_RATE = 0.25, MAX_RATE = 2.5;

	private final Speeds speeds;
	/** Length (seconds) of each animation of the horse model, 0 when it has none of that name. */
	private final ToDoubleFunction<String> lengths;
	private final SplittableRandom random;
	/** idle, walk, trot, canter, gallop, back, turn left, turn right. */
	private static final String[] ALL = {IDLE, WALK, TROT, CANTER, GALLOP, BACK, TURN_LEFT, TURN_RIGHT};
	private final double[] weights = new double[ALL.length];
	private final double[] target = new double[ALL.length];
	private double phase, idleTime, backTime, turnTime;
	private String extra;
	private double extraTime, extraLength, nextExtra;
	private final List<Layer> layers = new ArrayList<>();

	public HorseGait(Speeds speeds, ToDoubleFunction<String> lengths, long seed) {
		this.speeds = speeds;
		this.lengths = lengths;
		this.random = new SplittableRandom(seed);
		weights[0] = 1;
		nextExtra = 4 + random.nextDouble() * 8;
		idleTime = random.nextDouble() * 4;
	}

	private boolean has(String anim) {
		return lengths.applyAsDouble(anim) > 1e-4;
	}

	private double length(String anim) {
		return Math.max(1e-3, lengths.applyAsDouble(anim));
	}

	/**
	 * Advances the animations.
	 *
	 * @param speed signed speed of the team (blocks per tick, negative backing up)
	 * @param turn  the horse's turn (degrees per tick, positive to the right)
	 * @param dt    seconds since the last update
	 */
	public void update(double speed, double turn, double dt) {
		dt = Math.max(0, Math.min(0.25, dt));
		targets(speed, turn);
		double k = 1 - Math.exp(-dt / FADE_SECONDS);
		for (int i = 0; i < weights.length; i++) {
			weights[i] += (target[i] - weights[i]) * k;
			if (weights[i] < 1e-3 && target[i] == 0) {
				weights[i] = 0;
			}
		}
		double v = Math.abs(speed);
		// the moving gaits' shared phase: cycles per second of each gait weighted by its share
		double moving = 0, cycles = 0;
		for (int g = 0; g < GAITS.length; g++) {
			double w = weights[g + 1];
			if (w > 0 && has(GAITS[g])) {
				double rate = clamp(v / speeds.of(GAITS[g]), MIN_RATE, MAX_RATE);
				cycles += w * rate / length(GAITS[g]);
				moving += w;
			}
		}
		if (moving > 1e-6) {
			phase = (phase + dt * cycles / moving) % 1.0;
		}
		backTime += dt * clamp(v / speeds.back, MIN_RATE, MAX_RATE);
		turnTime += dt * clamp(Math.abs(turn) / speeds.turn, MIN_RATE, MAX_RATE);
		idleTime += dt;
		// the extras at rest, now and then
		if (extra != null) {
			extraTime += dt;
			if (extraTime >= extraLength) {
				extra = null;
				nextExtra = 5 + random.nextDouble() * 10;
			}
		} else if (weights[0] > 0.9) {
			nextExtra -= dt;
			if (nextExtra <= 0) {
				String pick = EXTRAS.get(random.nextInt(EXTRAS.size()));
				if (has(pick)) {
					extra = pick;
					extraTime = 0;
					extraLength = length(pick);
				} else {
					nextExtra = 3 + random.nextDouble() * 6;
				}
			}
		}
	}

	/** The target weights for a speed and a turn. */
	private void targets(double speed, double turn) {
		java.util.Arrays.fill(target, 0);
		double v = Math.abs(speed);
		if (speed < -0.004) {
			double b = has(BACK) ? smooth(0.004, 0.02, v) : 0;
			target[5] = b;
			target[0] = 1 - b;
		} else {
			// forward: idle -> walk -> trot -> canter -> gallop, each band a cross-fade
			double[] g = new double[GAITS.length + 1];
			g[0] = 1;
			for (int i = 0; i < BANDS.length; i++) {
				double f = smooth(BANDS[i][0], BANDS[i][1], v);
				if (f <= 0) {
					break;
				}
				double moved = g[i] * f;
				g[i] -= moved;
				g[i + 1] += moved;
			}
			// a gait the model lacks gives its weight to the nearest slower one it has (else the nearest faster one)
			for (int i = GAITS.length; i >= 1; i--) {
				if (g[i] > 0 && !has(GAITS[i - 1])) {
					int to = -1;
					for (int j = i - 1; j >= 1; j--) {
						if (has(GAITS[j - 1])) {
							to = j;
							break;
						}
					}
					if (to < 0) {
						for (int j = i + 1; j <= GAITS.length; j++) {
							if (has(GAITS[j - 1])) {
								to = j;
								break;
							}
						}
					}
					g[to < 0 ? 0 : to] += g[i];
					g[i] = 0;
				}
			}
			System.arraycopy(g, 0, target, 0, g.length);
		}
		// turning on the spot: the turning cycle instead of the idle
		if (v < 0.03 && Math.abs(turn) > 0.25) {
			int slot = turn < 0 ? 6 : 7;
			if (has(ALL[slot])) {
				double t = target[0] * smooth(0.25, 1.0, Math.abs(turn)) * (1 - smooth(0.01, 0.03, v));
				target[0] -= t;
				target[slot] += t;
			}
		}
		if (!has(IDLE)) {
			target[0] = 0; // the rest pose of the model
		}
	}

	/** The animations to apply this frame (a list reused by the next call). */
	public List<Layer> layers() {
		layers.clear();
		for (int i = 0; i < ALL.length; i++) {
			double w = weights[i];
			if (w < 0.01 || !has(ALL[i])) {
				continue;
			}
			boolean backwards = speeds.reversed.contains(ALL[i]);
			double t = switch (i) {
				case 0 -> idleTime;
				case 1, 2, 3, 4 -> (backwards ? 1 - phase : phase) * length(ALL[i]);
				case 5 -> backwards ? length(BACK) - backTime % length(BACK) : backTime;
				default -> turnTime;
			};
			layers.add(new Layer(ALL[i], (float) t, (float) w));
		}
		if (extra != null && weights[0] > 0.05) {
			double env = Math.min(1, Math.min(extraTime / 0.25, (extraLength - extraTime) / 0.25));
			double w = weights[0] * Math.max(0, env);
			if (w > 0.01) {
				// layered on the idle: the extras move the head or the tail, the idle keeps the rest breathing
				layers.add(new Layer(extra, (float) extraTime, (float) w));
			}
		}
		return layers;
	}

	/** The weight of an animation now (tests, the gametest's log). */
	public double weight(String animation) {
		for (int i = 0; i < ALL.length; i++) {
			if (ALL[i].equals(animation)) {
				return weights[i];
			}
		}
		return 0;
	}

	/** The dominant animation now. */
	public String dominant() {
		int best = 0;
		for (int i = 1; i < ALL.length; i++) {
			if (weights[i] > weights[best]) {
				best = i;
			}
		}
		return ALL[best];
	}

	/** The shared phase of the moving gaits (0..1). */
	public double phase() {
		return phase;
	}

	private static double smooth(double a, double b, double x) {
		if (x <= a) {
			return 0;
		}
		if (x >= b) {
			return 1;
		}
		double t = (x - a) / (b - a);
		return t * t * (3 - 2 * t);
	}

	private static double clamp(double v, double lo, double hi) {
		return Math.max(lo, Math.min(hi, v));
	}
}
