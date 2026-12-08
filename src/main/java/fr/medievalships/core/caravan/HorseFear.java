package fr.medievalships.core.caravan;

import java.util.HashMap;
import java.util.Iterator;
import java.util.Map;

/**
 * The horse's fears (1.46.0, team A), pure logic (JUnit), server side, one tick at a time ({@code caravanes.horseFear}):
 *
 * <ul>
 * <li>at night, a hostile monster within {@code caravanes.fearRange} blocks (8) of the moving team: the horse lays its ears
 * back, snorts and looks at it ({@link #monster}); once per monster ({@link #FORGET_TICKS}), and not more often than every
 * {@link #COOLDOWN_TICKS};</li>
 * <li>an explosion within that range: it shies ({@link #blast}): a brief slowdown of about a second ({@link #speedFactor},
 * never below {@link #SHY_FACTOR} of the speed asked for, so never a sudden stop, and the steering untouched, so never off
 * the road) and an anxious neigh.</li>
 * </ul>
 */
public final class HorseFear {
	public static final double DEFAULT_RANGE = 8.0;
	/** Two spooks at least this far apart (ticks). */
	public static final int COOLDOWN_TICKS = 120;
	/** A monster that spooked the horse is not feared again for so long (ticks). */
	public static final int FORGET_TICKS = 1200;
	/** The shying: how long (ticks) and the lowest multiplier of the speed asked for. */
	public static final int SHY_TICKS = 22;
	public static final double SHY_FACTOR = 0.6;
	/** Slower than this (blocks per tick) the team is not moving: no monster spooks it. */
	public static final double MOVING = 0.03;
	/** At most this many monsters remembered. */
	static final int MEMORY = 64;

	private final Map<Integer, Long> seen = new HashMap<>();
	private long lastSpook = Long.MIN_VALUE;
	private int shyTicks;
	private int spooks, shies;

	/**
	 * The monsters near the team this tick: the one that spooks the horse now (the nearest one not feared lately), or -1.
	 *
	 * @param ids       the monsters' entity ids
	 * @param distances their distance to the team (blocks)
	 * @param count     how many of the arrays are filled
	 */
	public int monster(long now, boolean enabled, boolean night, double speed, int[] ids, double[] distances, int count, double range) {
		forget(now);
		if (!enabled || !night || Math.abs(speed) < MOVING || count <= 0) {
			return -1;
		}
		if (lastSpook != Long.MIN_VALUE && now - lastSpook < COOLDOWN_TICKS && now >= lastSpook) {
			return -1;
		}
		int best = -1;
		boolean found = false;
		double bestD = Double.MAX_VALUE;
		for (int i = 0; i < count && i < ids.length && i < distances.length; i++) {
			if (ids[i] >= 0 && distances[i] <= range && distances[i] < bestD && !seen.containsKey(ids[i])) {
				best = ids[i];
				bestD = distances[i];
				found = true;
			}
		}
		if (found) {
			seen.put(best, now);
			lastSpook = now;
			spooks++;
		}
		return best;
	}

	/** An explosion {@code distance} blocks from the team: true when the horse shies (and the slowdown starts). */
	public boolean blast(long now, boolean enabled, double distance, double range) {
		if (!enabled || !(distance <= range)) {
			return false;
		}
		if (shyTicks > SHY_TICKS / 2) {
			return false; // already shying: one at a time
		}
		shyTicks = SHY_TICKS;
		lastSpook = now;
		shies++;
		return true;
	}

	/** One tick of the shying. */
	public void tick() {
		if (shyTicks > 0) {
			shyTicks--;
		}
	}

	/** The multiplier of the speed asked for now: dips to {@link #SHY_FACTOR} and back to 1 during a shying, else 1. */
	public double speedFactor() {
		if (shyTicks <= 0) {
			return 1;
		}
		double u = 1 - (double) shyTicks / SHY_TICKS; // 0 at the start, 1 at the end
		double dip = Math.sin(Math.PI * Math.min(1, u * 1.15));
		return 1 - (1 - SHY_FACTOR) * Math.max(0, dip);
	}

	/** Is it shying now? */
	public boolean shying() {
		return shyTicks > 0;
	}

	/** Spooks by monsters and shyings so far (the gametest). */
	public int spooks() {
		return spooks;
	}

	public int shies() {
		return shies;
	}

	/** Forgets the monsters feared long ago. */
	private void forget(long now) {
		if (seen.isEmpty()) {
			return;
		}
		for (Iterator<Map.Entry<Integer, Long>> it = seen.entrySet().iterator(); it.hasNext();) {
			long t = it.next().getValue();
			if (now - t > FORGET_TICKS || now < t) {
				it.remove();
			}
		}
		while (seen.size() > MEMORY) {
			Integer oldest = null;
			long ot = Long.MAX_VALUE;
			for (Map.Entry<Integer, Long> e : seen.entrySet()) {
				if (e.getValue() < ot) {
					ot = e.getValue();
					oldest = e.getKey();
				}
			}
			seen.remove(oldest);
		}
	}

	/** Forgets everything (a new caravan). */
	public void reset() {
		seen.clear();
		lastSpook = Long.MIN_VALUE;
		shyTicks = 0;
	}

	/**
	 * Where a point is seen from the horse: the angle (degrees) between its nose and the point, positive to its left (the
	 * caravans' frames: +X is the left), from -180 to 180.
	 *
	 * @param yaw the horse's yaw (Minecraft's convention)
	 */
	public static double lookYaw(double hx, double hz, double yaw, double tx, double tz) {
		double r = Math.toRadians(yaw), c = Math.cos(r), s = Math.sin(r);
		double dx = tx - hx, dz = tz - hz;
		double lx = dx * c + dz * s, lz = -dx * s + dz * c;
		if (Math.abs(lx) < 1e-9 && Math.abs(lz) < 1e-9) {
			return 0;
		}
		return Math.toDegrees(Math.atan2(lx, lz));
	}
}
