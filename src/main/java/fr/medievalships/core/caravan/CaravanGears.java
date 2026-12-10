package fr.medievalships.core.caravan;

import java.util.Locale;

/**
 * The caravan's speeds by steps, "like in Zelda" (1.42.0), server side, one tick at a time: <b>0</b> stop, <b>1</b> slow (a
 * walk), <b>2</b> medium (a trot), <b>3</b> fast (a gallop), and backing up.
 *
 * <ul>
 * <li>mode {@link Mode#PALIERS} (default): a press on Forward goes up a step and the horse keeps the pace without the key
 * held; a press on Back goes down a step; at a standstill, Back <b>held</b> (a press begun at step 0, kept
 * {@link #HOLD_TICKS} ticks once stopped) backs up as long as it is held. The speed then goes toward the step's
 * ({@link #target}), always progressively ({@link CaravanMotion}: inertia between the steps);</li>
 * <li>mode {@link Mode#MAINTENIR}: the former behaviour (Forward held accelerates, Back held brakes then backs up); the step
 * shown and its reactions follow the speed ({@link #follow}).</li>
 * </ul>
 *
 * <p>Each change of step gives a {@link Reaction} (the driver's gesture and words, the horse's answer, the caravan's jolt),
 * synced to every client near by.
 */
public final class CaravanGears {
	public static final int REVERSE = -1, STOP = 0, SLOW = 1, MEDIUM = 2, FAST = 3;
	/** Ticks Back must be held at a standstill (a press begun at step 0) before the team backs up. */
	public static final int HOLD_TICKS = 6;
	/** Below this speed (blocks per tick) the team counts as stopped. */
	public static final double STOPPED = 0.02;

	/** How the driver's keys set the speed ({@code caravanes.gearMode}). */
	public enum Mode {
		/** Steps: a press goes up or down a step (default). */
		PALIERS("paliers"),
		/** Hold the key: the former behaviour. */
		MAINTENIR("maintenir");

		public final String id;

		Mode(String id) {
			this.id = id;
		}

		/** The mode of a setting's value ({@code "paliers"} for anything unknown). */
		public static Mode of(String id) {
			return id != null && id.trim().toLowerCase(Locale.ROOT).equals(MAINTENIR.id) ? MAINTENIR : PALIERS;
		}
	}

	/** What a change of step shows and plays (synced by its ordinal). */
	public enum Reaction {
		NONE, UP, DOWN, STOP, REVERSE,
		/** Up to the gallop straight from a standstill: the horse rears a little (when there is room above it). */
		REAR;

		/** 1.49.0 (équipe O2): read every frame by the renderer, values() copied its array at each call. */
		private static final Reaction[] ALL = values();

		public static Reaction of(int ordinal) {
			Reaction[] all = ALL;
			return ordinal >= 0 && ordinal < all.length ? all[ordinal] : NONE;
		}

		/** Speeding up (the reins snap, the horse tosses its head)? */
		public boolean up() {
			return this == UP || this == REAR;
		}
	}

	private int gear = STOP;
	private boolean lastForward, lastBack;
	/** The press on Back being held began at step 0 (it may become backing up). */
	private boolean backFromStop;
	private int backHeld;
	/** The step before the last change, and whether this tick changed it. */
	private int previous = STOP;
	private boolean changed;

	public int gear() {
		return gear;
	}

	public int previous() {
		return previous;
	}

	/** Did the last {@link #tick} / {@link #follow} / {@link #reset} change the step? */
	public boolean changed() {
		return changed;
	}

	/**
	 * One tick of the driver's real keys (mode {@link Mode#PALIERS}).
	 *
	 * @param forward        the Forward key is down
	 * @param back           the Back key is down
	 * @param forwardPressed Forward was pressed since the last tick (a press latched between two ticks: a quick tap whose
	 *                       release came in the same tick of the server is not lost)
	 * @param backPressed    the same for Back
	 * @param speed          the team's signed speed now (blocks per tick)
	 */
	public void tick(boolean forward, boolean back, boolean forwardPressed, boolean backPressed, double speed) {
		// a press: seen held now and not before, or latched between two ticks (pressed and released in between)
		boolean forwardPress = forwardPressed || forward && !lastForward, backPress = backPressed || back && !lastBack;
		lastForward = forward;
		lastBack = back;
		int g = gear;
		if (gear == REVERSE) {
			// backing up lasts as long as Back is held; Forward stops it at once
			if (!back || forwardPress) {
				g = STOP;
				backFromStop = false;
			}
		} else {
			if (forwardPress) {
				g = Math.min(FAST, gear + 1);
				backFromStop = false;
			}
			if (backPress) {
				backHeld = 0;
				if (g > STOP) {
					g--;
					backFromStop = false;
				} else {
					backFromStop = true;
				}
			}
			if (!back) {
				backFromStop = false;
				backHeld = 0;
			} else if (backFromStop && g == STOP) {
				backHeld++;
				if (backHeld >= HOLD_TICKS && Math.abs(speed) < STOPPED) {
					g = REVERSE;
				}
			}
		}
		set(g);
	}

	/**
	 * Mode {@link Mode#MAINTENIR}: the step shown follows the speed (bands between the steps' speeds, with a margin so that it
	 * does not flicker at a boundary).
	 */
	public void follow(double speed, double slow, double medium, double fast) {
		double m = 0.008;
		int g = gear;
		double up12 = (slow + medium) / 2, up23 = (medium + fast) / 2;
		if (speed < -0.01) {
			g = REVERSE;
		} else if (speed < STOPPED - (gear == STOP ? 0 : m)) {
			g = STOP;
		} else {
			double s = speed;
			int band = s < up12 ? SLOW : s < up23 ? MEDIUM : FAST;
			// keep the current step inside the margin of its boundaries
			if (gear >= SLOW && band != gear) {
				double lo = gear == SLOW ? STOPPED : gear == MEDIUM ? up12 : up23;
				double hi = gear == SLOW ? up12 : gear == MEDIUM ? up23 : Double.MAX_VALUE;
				if (s > lo - m && s < hi + m) {
					band = gear;
				}
			}
			g = band;
		}
		set(g);
	}

	/**
	 * No driver: the team stops (step 0). A key still held when a driver takes the reins counts once released and pressed
	 * again (walking up to the caravan with Forward down does not set it off).
	 */
	public void reset() {
		lastForward = lastBack = true;
		backFromStop = false;
		backHeld = 0;
		set(STOP);
	}

	/**
	 * 1.47.0 (team B): the step held at most at {@code max} (beasts tied behind): a press that went over it this tick is
	 * undone (no change, no reaction); a step already over it (beasts tied while galloping) comes down to it like a press on
	 * Back. Backing up and the steps under it are left as they are.
	 *
	 * @return true when the step was over {@code max}
	 */
	public boolean cap(int max) {
		if (gear <= max) {
			return false;
		}
		if (changed && previous <= max) {
			gear = previous;
			changed = false;
		} else {
			set(max);
		}
		return true;
	}

	private void set(int g) {
		changed = g != gear;
		if (changed) {
			previous = gear;
			gear = g;
		}
	}

	/** The speed the step asks for (blocks per tick, negative backing up). */
	public static double target(int gear, double slow, double medium, double fast, double reverse) {
		return switch (gear) {
			case SLOW -> slow;
			case MEDIUM -> medium;
			case FAST -> fast;
			case REVERSE -> -reverse;
			default -> 0;
		};
	}

	/**
	 * The reaction to a change of step.
	 *
	 * @param speed the speed when it changed
	 * @param slow  the slow step's speed (straight to the gallop below half of it: a rear)
	 * @param room  is there room above the horse for it to rear?
	 */
	public static Reaction reaction(int from, int to, double speed, double slow, boolean room) {
		if (to == from) {
			return Reaction.NONE;
		}
		if (to == REVERSE) {
			return Reaction.REVERSE;
		}
		if (to == STOP) {
			return Reaction.STOP;
		}
		if (to > from) {
			return to == FAST && Math.abs(speed) < slow * 0.5 && room ? Reaction.REAR : Reaction.UP;
		}
		return Reaction.DOWN;
	}

	/** The group of the driver's words for a change ({@code vers1}, {@code vers2}, {@code vers3}, {@code ralentir}, {@code arret}, {@code recul}). */
	public static String phraseGroup(Reaction r, int to) {
		return switch (r) {
			case UP, REAR -> "vers" + Math.max(SLOW, Math.min(FAST, to));
			case DOWN -> "ralentir";
			case STOP -> "arret";
			case REVERSE -> "recul";
			default -> "";
		};
	}

	/** How many phrases a group has in the language files (keys {@code .1} to {@code .n}), 0 for none. */
	public static int phraseCount(String group) {
		return switch (group) {
			case "vers1", "vers3" -> 4;
			case "vers2", "ralentir", "arret" -> 3;
			case "recul" -> 2;
			default -> 0;
		};
	}

	/**
	 * The lang key of the driver's words for a change of step, picked among its group's phrases the same way on every
	 * client (from the caravan, the tick of the change and the new step), or null when he says nothing.
	 */
	public static String phrase(Reaction r, int to, int entityId, long changeTick) {
		String group = phraseGroup(r, to);
		int count = phraseCount(group);
		return count == 0 ? null : phraseKey(group, 1 + phraseIndex(entityId, changeTick, to, count));
	}

	/** The lang key of the {@code n}-th phrase (1-based) of a group. */
	public static String phraseKey(String group, int n) {
		return "medievalships.caravane.cocher." + group + "." + n;
	}

	/**
	 * Which of {@code count} phrases a change shows: the same on every client (from the caravan's id and the tick of the
	 * change), different from one change to the next.
	 */
	public static int phraseIndex(int entityId, long changeTick, int to, int count) {
		if (count <= 1) {
			return 0;
		}
		long h = changeTick * 0x9E3779B97F4A7C15L + entityId * 0xC2B2AE3D27D4EB4FL + to * 0x165667B19E3779F9L;
		h ^= h >>> 29;
		h *= 0xBF58476D1CE4E5B9L;
		h ^= h >>> 32;
		return (int) Math.floorMod(h, (long) count);
	}

	/**
	 * The caravan's jolt at a change (degrees of pitch of its body, positive: its top goes back): a damped spring, kicked
	 * back when speeding up, forward when slowing down, about 0.8 s long.
	 *
	 * @param seconds since the change
	 * @param kick    +1 speeding up, -1 slowing down, 0 nothing
	 */
	public static double jolt(double seconds, double kick) {
		if (kick == 0 || seconds < 0 || seconds > 1.2) {
			return 0;
		}
		double amplitude = 2.2, omega = 2 * Math.PI * 2.2, decay = 4.2;
		return kick * amplitude * Math.exp(-decay * seconds) * Math.sin(omega * seconds);
	}
}
