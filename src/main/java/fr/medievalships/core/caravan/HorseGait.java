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
 *
 * <p>The driver's changes of step (1.42.0, {@link #react}): a reaction mixed into the gait by weight (gait x (1 - w) +
 * reaction x w, w fading in and out), on the neck, the head, the ears and the tail only ({@link #MIX_NECK}: in harness, the
 * reactions' body and legs are never taken): {@code HeadToss} or {@code SpeedUp} speeding up, {@code SlowDown} slowing
 * down or backing up (at most 0.6 at the gallop), {@code HeadShake} at a stop; a short {@code Rear} at 30 % at most when it
 * sets off at a gallop from a standstill. A model without those animations gets a head raised ({@link #RAISE}) or tossed
 * ({@link #TOSS}), drawn by {@code HorseRig} itself. A long wait at rest brings {@code Pawning} now and then, on the neck,
 * the head and the left foreleg ({@link #MIX_PAW}: the horse stands, its gait is the idle).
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

	/** The driver's reactions' animations (the external horse's names; the mod's horse has them too, else the procedural ones). */
	public static final String HEAD_TOSS = "HeadToss", SPEED_UP = "SpeedUp", SLOW_DOWN = "SlowDown", REAR = "Rear", PAWING = "Pawning",
			HEAD_SHAKE = "HeadShake";
	/** Procedural reactions drawn by {@code HorseRig} when the model lacks the animations: the head raised, the head tossed. */
	public static final String RAISE = "~raise", TOSS = "~toss";
	/**
	 * How a layer is mixed: {@link #MIX_ADD} added (the gaits, cross-faded, their weights summing to 1); {@link #MIX_NECK}
	 * replaces, by its weight, what the layers before gave to the bones of the neck, the head, the ears and the tail it moves
	 * (a reaction or an idle extra mixed into the gait); {@link #MIX_BLEND} the same for every bone it moves; {@link #MIX_PAW}
	 * the neck's bones and the left foreleg's (pawing the ground at rest).
	 */
	public static final int MIX_ADD = 0, MIX_NECK = 1, MIX_BLEND = 2, MIX_PAW = 3;
	/** The largest weight of a short rear, and of {@code SlowDown} at a full gallop (the neck's plates touch the shoulders beyond). */
	public static final double REAR_PEAK = 0.3, SLOW_DOWN_GALLOP_PEAK = 0.6;

	/** An animation to apply this frame: name, time (seconds), weight, how it is mixed. */
	public record Layer(String animation, float time, float weight, int mix) {
		public Layer(String animation, float time, float weight) {
			this(animation, time, weight, MIX_ADD);
		}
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
	// 1.49.2 (équipe C) : false, l'extra TailSwish cède la place à Sniff (voir tailSwish1492)
	private boolean tailSwish1492 = true;
	/** Seconds at rest (stopped, the idle playing): a long wait brings {@link #PAWING} now and then. */
	private double restTime;
	/** The reaction playing (null when none): its animation, how it is mixed, its time (s), its length (s), its pace, its weight. */
	private String reaction;
	private int reactionMix;
	private double reactionTime, reactionLength, reactionRate = 1, reactionPeak = 1;
	private String lastReaction = "";
	private int reactionsPlayed;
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
		restTime = weights[0] > 0.9 && v < 0.004 ? restTime + dt : 0;
		if (reaction != null) {
			reactionTime += dt;
			if (reactionTime >= reactionLength) {
				reaction = null;
			}
		}
		careTick(v, dt); // 1.46.0
		// the extras at rest, now and then (none during a reaction, nor 1.46.0 while it eats, is stroked, is scared)
		if (reaction != null || care != null) {
			extra = null;
		} else if (extra != null) {
			extraTime += dt;
			if (extraTime >= extraLength) {
				extra = null;
				nextExtra = 5 + random.nextDouble() * 10;
			}
		} else if (weights[0] > 0.9) {
			nextExtra -= dt;
			if (nextExtra <= 0) {
				String pick = EXTRAS.get(random.nextInt(EXTRAS.size()));
				if (!tailSwish1492 && pick.equals("TailSwish")) {
					pick = "Sniff"; // 1.49.2 (équipe C)
				}
				if (restTime > PAWING_AFTER && has(PAWING) && random.nextInt(3) > 0) {
					pick = PAWING; // a long wait: the horse paws the ground
				}
				if (has(pick)) {
					extra = pick;
					extraTime = 0;
					// pawing: twice its stroke
					extraLength = pick.equals(PAWING) ? 2 * length(pick) : length(pick);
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
				// mixed into the idle: the extras move the head, the tail or a leg, the idle keeps the rest breathing
				double t = extra.equals(PAWING) ? extraTime % length(PAWING) : extraTime;
				layers.add(new Layer(extra, (float) t, (float) w, extra.equals(PAWING) ? MIX_PAW : MIX_NECK));
			}
		}
		if (reaction != null) {
			double w = reactionPeak * envelope(reactionTime, reactionLength);
			if (w > 0.01) {
				layers.add(new Layer(reaction, (float) (reactionTime * reactionRate), (float) w, reactionMix));
			}
		}
		careLayers(); // 1.46.0
		campLayers149(); // 1.49.0 (équipe B)
		return layers;
	}

	// ---- 1.49.0 (équipe B): grazing at the camp, out of the shafts (never in harness: the head would go between them)
	/** The model's head-to-the-ground loop (played only unhitched), else the procedural one. */
	public static final String GRAZE = "EatingLoop", GRAZE_P = "~graze";
	/** The head goes down in so long, comes up in so long (seconds). */
	static final double GRAZE_DOWN = 0.9, GRAZE_UP = 0.6;
	private double grazeWeight149, grazeTime149;

	/** 1.49.0: grazing (or drinking) now or not; called each frame with the frame's time, before {@link #update}. */
	public void graze149(boolean on, double dt) {
		double rate = Math.max(0, dt) / (on ? GRAZE_DOWN : GRAZE_UP);
		double target = on ? 1 : 0;
		grazeWeight149 += Math.max(-rate, Math.min(rate, target - grazeWeight149));
		grazeTime149 = grazeWeight149 > 0 ? grazeTime149 + Math.max(0, dt) : 0;
	}

	/** 1.49.0: how far down its head is for grazing (0..1). */
	public double grazeWeight149() {
		return grazeWeight149;
	}

	private void campLayers149() {
		if (grazeWeight149 > 0.01) {
			double w = smooth(0, 1, grazeWeight149);
			String a = has(GRAZE) ? GRAZE : GRAZE_P;
			double t = has(GRAZE) ? grazeTime149 % Math.max(0.05, length(GRAZE)) : grazeTime149;
			layers.add(new Layer(a, (float) t, (float) w, MIX_NECK));
		}
	}

	/** A long wait at rest (seconds) after which the horse paws the ground now and then. */
	public static final double PAWING_AFTER = 8.0;
	/** The reactions' fade in and out (seconds). */
	static final double REACTION_IN = 0.15, REACTION_OUT = 0.3;

	/** The weight of a reaction {@code t} seconds into it ({@code length} long): a fade in, a fade out. */
	static double envelope(double t, double length) {
		if (t < 0 || t > length) {
			return 0;
		}
		return smooth(0, REACTION_IN, t) * smooth(0, Math.min(REACTION_OUT, length / 2), length - t);
	}

	/**
	 * The driver changed step (1.42.0): the horse reacts, mixed into its gait. Returns the animation chosen (one of the
	 * model's, or {@link #RAISE} / {@link #TOSS}), null for no reaction.
	 *
	 * @param gear the new step ({@link CaravanGears})
	 */
	public String react(CaravanGears.Reaction r, int gear) {
		String anim;
		int mix = MIX_NECK;
		double length, rate = 1, peak = 1;
		switch (r == null ? CaravanGears.Reaction.NONE : r) {
			case REAR -> {
				if (has(REAR)) {
					// a short rear: played faster, at 30 % at most, the neck and the head only (in harness)
					anim = REAR;
					rate = 1.5;
					peak = REAR_PEAK;
					length = Math.min(1.7, length(REAR) / rate);
				} else {
					return react(CaravanGears.Reaction.UP, gear);
				}
			}
			case UP -> {
				if (gear <= CaravanGears.SLOW && has(HEAD_TOSS) || !has(SPEED_UP) && has(HEAD_TOSS)) {
					anim = HEAD_TOSS; // its toss is in its first second
					length = Math.min(1.2, length(HEAD_TOSS));
				} else if (has(SPEED_UP)) {
					anim = SPEED_UP;
					length = Math.min(1.3, length(SPEED_UP));
				} else {
					anim = TOSS;
					length = 0.9;
				}
			}
			case DOWN, REVERSE -> {
				if (has(SLOW_DOWN)) {
					anim = SLOW_DOWN;
					length = Math.min(1.3, length(SLOW_DOWN));
					// at the gallop, held lower: the neck's plates would touch the shoulders
					double galloping = Math.min(1, weight(GALLOP) + weight(CANTER));
					peak = 1 - (1 - SLOW_DOWN_GALLOP_PEAK) * galloping;
				} else {
					anim = RAISE;
					length = 1.0;
				}
			}
			case STOP -> {
				if (has(HEAD_SHAKE)) {
					anim = HEAD_SHAKE; // its shake is in its first second and a half
					length = Math.min(1.6, length(HEAD_SHAKE));
				} else {
					anim = RAISE;
					length = 0.8;
				}
			}
			default -> {
				return null;
			}
		}
		reaction = anim;
		reactionMix = mix;
		reactionTime = 0;
		reactionLength = Math.max(0.3, length);
		reactionRate = rate;
		reactionPeak = peak;
		lastReaction = anim;
		reactionsPlayed++;
		extra = null;
		return anim;
	}

	/**
	 * 1.44.0: a touch of the spurs ({@link CaravanSpurs}): the horse answers harder than to a change of step, {@code SpeedUp}
	 * (else {@code HeadToss}, else the procedural toss) at full weight and played faster; refused (no spur left), it shakes
	 * its head ({@code HeadShake}, else the toss), faster still. The neck, the head, the ears and the tail only, as the other
	 * reactions. Returns the animation chosen.
	 */
	public String spurred(boolean refused) {
		String anim;
		double length, rate;
		if (refused) {
			anim = has(HEAD_SHAKE) ? HEAD_SHAKE : has(HEAD_TOSS) ? HEAD_TOSS : TOSS;
			rate = 1.4;
			length = (anim.equals(TOSS) ? 0.9 : Math.min(1.6, length(anim))) / rate;
		} else {
			anim = has(SPEED_UP) ? SPEED_UP : has(HEAD_TOSS) ? HEAD_TOSS : TOSS;
			rate = 1.35;
			length = (anim.equals(TOSS) ? 0.9 : Math.min(1.3, length(anim))) / rate;
		}
		reaction = anim;
		reactionMix = MIX_NECK;
		reactionTime = 0;
		reactionLength = Math.max(0.3, length);
		reactionRate = rate;
		reactionPeak = 1;
		lastReaction = anim;
		reactionsPlayed++;
		extra = null;
		return anim;
	}

	// ---- 1.44.0: the horse answers its driver (team Z2)
	/** 1.44.0: the ears turned back towards the driver (procedural, drawn by {@code HorseRig}). */
	public static final String EARS = "~ears";
	private int answers;

	/**
	 * 1.44.0: the horse answers its driver's words or tune ({@link CaravanChatter}): an ear turned back to him, a snort
	 * (its head shaken), a soft neigh (its head lightly tossed); mixed like a reaction, on the neck only. A change of step's
	 * reaction under way goes first. Returns the animation chosen, null for none.
	 */
	public String answer(int kind) {
		if (reaction != null && reactionTime < reactionLength) {
			return null;
		}
		String anim;
		double length, peak;
		switch (kind) {
			case CaravanChatter.ANSWER_EARS -> {
				anim = EARS;
				length = 1.5;
				peak = 1;
			}
			case CaravanChatter.ANSWER_SNORT -> {
				anim = has(HEAD_SHAKE) ? HEAD_SHAKE : TOSS;
				length = has(HEAD_SHAKE) ? Math.min(1.6, length(HEAD_SHAKE)) : 0.9;
				peak = 0.6;
			}
			case CaravanChatter.ANSWER_NEIGH -> {
				anim = has(HEAD_TOSS) ? HEAD_TOSS : RAISE;
				length = has(HEAD_TOSS) ? Math.min(1.2, length(HEAD_TOSS)) : 1.0;
				peak = 0.55;
			}
			default -> {
				return null;
			}
		}
		reaction = anim;
		reactionMix = MIX_NECK;
		reactionTime = 0;
		reactionLength = Math.max(0.3, length);
		reactionRate = 1;
		reactionPeak = peak;
		answers++;
		extra = null;
		return anim;
	}

	// ---- 1.46.0: the companion horse (team A): it eats from the hand, is stroked, takes fright, greets its owner
	/**
	 * 1.46.0: the model's animations for them (the mod's horse has the three; the external one only eats so), else the
	 * procedural ones drawn by {@code HorseRig}: {@link #EAT_P}, {@link #PET_P}, {@link #SPOOK_P}; and {@link #LOOK}, the
	 * head turned towards something (the layer's time is then the angle, degrees, positive to the horse's left).
	 */
	public static final String EATING = "EatingHalfHeight", PETTED = "Petted", SPOOK = "Spook";
	public static final String EAT_P = "~eat", PET_P = "~pet", SPOOK_P = "~spook", LOOK = "~look";
	/** 1.46.0: what it does ({@link #care}; synced by the caravan as these numbers). */
	public static final int CARE_NONE = 0, CARE_EAT = 1, CARE_PET = 2, CARE_SPOOK = 3, CARE_SHY = 4, CARE_GREET = 5;
	/** 1.46.0: a meal lasts this long (seconds); a model's eating animation is played at {@link #EAT_PEAK} (in harness). */
	public static final double EAT_SECONDS = 2.8, EAT_PEAK = 0.8;
	/** 1.46.0: how long it looks at a monster, at its owner (seconds). */
	public static final double LOOK_SPOOK = 1.8, LOOK_GREET = 2.4;
	/** 1.46.0: the care's fade in and out (seconds), slower than a reaction's (it lowers its head, it does not jerk it). */
	static final double CARE_IN = 0.35, CARE_OUT = 0.45;
	private String care;
	private int careKind;
	private double careTime, careLength, carePeak = 1, careSpeed;
	private boolean careLoop;
	private double lookYaw, lookTime, lookLength;
	private int cares;

	/**
	 * 1.46.0: the horse eats from the hand ({@link #CARE_EAT}), is stroked ({@link #CARE_PET}: ears forward, a nod), takes
	 * fright at a monster ({@link #CARE_SPOOK}: ears pinned, the head up, looking at it) or shies at an explosion
	 * ({@link #CARE_SHY}), greets its owner ({@link #CARE_GREET}: a soft neigh, the head turned to him). Mixed after the
	 * reactions, on the neck, the head, the ears and the tail only (in harness). Returns the animation chosen, null for none.
	 *
	 * @param look where to look (degrees, positive to the horse's left; NaN: straight on)
	 */
	public String care(int kind, double look) {
		String anim;
		double length, peak = 1;
		boolean loop = false;
		switch (kind) {
			case CARE_EAT -> {
				anim = has(EATING) ? EATING : EAT_P;
				length = EAT_SECONDS;
				peak = has(EATING) ? EAT_PEAK : 1;
				loop = true;
			}
			case CARE_PET -> {
				anim = has(PETTED) ? PETTED : PET_P;
				length = has(PETTED) ? Math.min(2.2, length(PETTED)) : 1.8;
			}
			case CARE_SPOOK, CARE_SHY -> {
				anim = has(SPOOK) ? SPOOK : SPOOK_P;
				length = has(SPOOK) ? Math.min(1.6, length(SPOOK)) : 1.2;
				peak = kind == CARE_SHY ? 1 : 0.85;
			}
			case CARE_GREET -> {
				anim = has(HEAD_TOSS) ? HEAD_TOSS : RAISE;
				length = has(HEAD_TOSS) ? Math.min(1.2, length(HEAD_TOSS)) : 1.0;
				peak = 0.5;
			}
			default -> {
				return null;
			}
		}
		care = anim;
		careKind = kind;
		careTime = 0;
		careLength = Math.max(0.3, length);
		carePeak = peak;
		careLoop = loop;
		cares++;
		extra = null;
		if (Double.isFinite(look) && (kind == CARE_SPOOK || kind == CARE_SHY || kind == CARE_GREET)) {
			lookYaw = Math.max(-180, Math.min(180, look));
			lookTime = 0;
			lookLength = kind == CARE_GREET ? LOOK_GREET : LOOK_SPOOK;
		}
		return anim;
	}

	/** 1.46.0: turns the head towards a point again (the monster moved, the owner walks by), without starting a care. */
	public void lookAt(double look) {
		if (Double.isFinite(look) && lookTime < lookLength) {
			lookYaw = Math.max(-180, Math.min(180, look));
		}
	}

	private void careTick(double speed, double dt) {
		careSpeed = speed;
		if (care != null) {
			careTime += dt;
			if (careTime >= careLength) {
				care = null;
				careKind = CARE_NONE;
			}
		}
		if (lookTime < lookLength) {
			lookTime += dt;
		}
	}

	private void careLayers() {
		if (care != null) {
			double w = carePeak * careEnvelope(careTime, careLength);
			if (careKind == CARE_EAT) {
				w *= 1 - 0.6 * smooth(0.04, 0.15, careSpeed); // eating on the move: the head barely lowered
			}
			if (w > 0.01) {
				double t = careLoop && has(care) ? careTime % length(care) : careTime;
				layers.add(new Layer(care, (float) t, (float) w, MIX_NECK));
			}
		}
		if (lookTime < lookLength) {
			double w = careEnvelope(lookTime, lookLength);
			if (w > 0.01) {
				layers.add(new Layer(LOOK, (float) lookYaw, (float) w, MIX_NECK));
			}
		}
	}

	/** 1.46.0: the weight of a care {@code t} seconds into it: a slow fade in, a slow fade out. */
	static double careEnvelope(double t, double length) {
		if (t < 0 || t > length) {
			return 0;
		}
		return smooth(0, CARE_IN, t) * smooth(0, Math.min(CARE_OUT, length / 2), length - t);
	}

	/** 1.46.0: the care playing now (null when none), what it is, how many were played, the angle looked at. */
	public String care() {
		return care;
	}

	public int careKind() {
		return careKind;
	}

	public int cares() {
		return cares;
	}

	public double lookYaw() {
		return lookTime < lookLength ? lookYaw : 0;
	}

	/** 1.44.0: how many answers it gave (the gametest). */
	public int answers() {
		return answers;
	}

	/** The reaction playing now (null when none). */
	public String reaction() {
		return reaction;
	}

	/** The last reaction played (empty when none yet) and how many were (tests, the gametest's log). */
	public String lastReaction() {
		return lastReaction;
	}

	public int reactionsPlayed() {
		return reactionsPlayed;
	}

	/** Seconds at rest (stopped). */
	public double restTime() {
		return restTime;
	}

	/** The idle extra playing now (null when none). */
	public String extra() {
		return extra;
	}

	// 1.49.2 (équipe C) : bardé, le cheval externe ne fouette plus de la queue à l'arrêt : son tronçon de queue (10 px,
	// presque en travers dans TailSwish) passerait à travers le panneau arrière de la barde. Les autres extras restent.
	/** Whether the idle extra {@code TailSwish} may be picked (true by default); false: {@code Sniff} instead. */
	public void tailSwish1492(boolean allowed) {
		tailSwish1492 = allowed;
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
