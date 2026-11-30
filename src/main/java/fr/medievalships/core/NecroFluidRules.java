package fr.medievalships.core;

/**
 * The rules of contact with a necromantic liquid (1.36.0), without Minecraft: who is affected, when an effect or a hit is
 * due again, how deep a body is in the liquid, and how the liquid changes its velocity. The game side
 * ({@code fr.medievalships.fluid.NecroFluidContact}) calls these once per tick for each entity touching a liquid, from the
 * fluid's own contact hook: nothing runs for entities elsewhere, and nothing at all when nobody touches a liquid.
 */
public final class NecroFluidRules {
	/** Time stamp meaning "never". */
	public static final long NEVER = Long.MIN_VALUE;
	/** Upward speed given to a body that pushes against a wall with room above it (vanilla water gives the same). */
	public static final double CLIMB_SPEED = 0.3;
	/** A body counts as submerged for the buoyancy and the swimming from this share of its height. */
	public static final double SWIM_DEPTH = 0.2;

	private NecroFluidRules() {
	}

	/** Is something done every {@code interval} ticks due at {@code now}, last done at {@code last}? (a clock set back too) */
	public static boolean due(long last, long now, int interval) {
		return last == NEVER || now < last || now - last >= Math.max(1, interval);
	}

	/**
	 * Does the liquid's damage and effects reach this entity? Players always (never in creative or spectator mode), mobs when
	 * {@code affectMobs}; something that is not alive never.
	 */
	public static boolean affects(boolean living, boolean player, boolean creativeOrSpectator, boolean affectMobs) {
		if (!living) {
			return false;
		}
		return player ? !creativeOrSpectator : affectMobs;
	}

	/** The share (0-1) of a body of height {@code height} standing at {@code feetY} that lies under a surface at {@code surfaceY}. */
	public static double submersion(double feetY, double height, double surfaceY) {
		if (!(height > 0) || Double.isNaN(surfaceY)) {
			return 0.0;
		}
		return Math.max(0.0, Math.min(1.0, (surfaceY - feetY) / height));
	}

	/**
	 * The velocity after one tick in the liquid, from the one vanilla has just computed.
	 *
	 * @param kind the liquid
	 * @param v {vx, vy, vz}
	 * @param submersion share of the body under the surface (0-1)
	 * @param onGround standing on the bottom (walking: {@link NecroFluidKind#groundDrag}) or floating ({@link NecroFluidKind#swimDrag})
	 * @param jumping the jump key of a player, the jump of a mob: swims up
	 * @param climb pushing against a wall with room above: climbs out like in water
	 * @param living a mob or a player (true) or an item (false: floats up to the surface, less braked)
	 * @param flow the horizontal direction of the flow {fx, fz} (normalised or zero)
	 */
	public static double[] velocity(NecroFluidKind kind, double[] v, double submersion, boolean onGround, boolean jumping, boolean climb,
			boolean living, double[] flow) {
		double s = Math.max(0.0, Math.min(1.0, submersion));
		// waist-deep already brakes almost fully: the legs are in it
		double w = Math.min(1.0, s * 1.6);
		double vx = v[0], vy = v[1], vz = v[2];
		double h;
		double buoyancy;
		if (living) {
			h = 1.0 - (1.0 - (onGround ? kind.groundDrag() : kind.swimDrag())) * w;
			buoyancy = kind.buoyancy();
		} else {
			// items: lighter than the liquid, they rise to the surface and float there half sunk
			h = 1.0 - 0.2 * w;
			buoyancy = 0.05;
		}
		vx *= h;
		vz *= h;
		double k = vy < 0 ? kind.sinkDrag() : kind.riseDrag();
		vy *= 1.0 - (1.0 - k) * w;
		if (s > SWIM_DEPTH || !living) {
			vy += buoyancy * s;
		}
		if (living && jumping && s > SWIM_DEPTH) {
			vy += kind.swimUp();
		}
		if (living && climb && s > 0.05) {
			vy = Math.max(vy, CLIMB_SPEED);
		}
		if (flow != null && flow.length >= 2) {
			vx += flow[0] * kind.current() * s;
			vz += flow[1] * kind.current() * s;
		}
		return new double[] {vx, vy, vz};
	}

	/**
	 * The steady sinking (negative) or rising speed, in blocks per tick, of a living body wholly in the liquid under vanilla's
	 * gravity (0.08, air drag 0.98), with or without the jump key: the fixed point of {@link #velocity} along y. For the tests
	 * and the documentation.
	 */
	public static double steadyVerticalSpeed(NecroFluidKind kind, boolean jumping) {
		double vy = 0;
		for (int i = 0; i < 2000; i++) {
			vy = (vy - 0.08) * 0.98;
			vy = velocity(kind, new double[] {0, vy, 0}, 1.0, false, jumping, false, true, null)[1];
		}
		return vy;
	}

	/**
	 * The steady walking speed (blocks moved per tick) on the bottom of the liquid of a player whose ground acceleration is
	 * {@code accel} (0.1 for walking: 0.22 block per tick, 4.4 blocks per second, on dry ground): each tick the acceleration
	 * is added, the entity moves, vanilla's ground friction (0.546) applies, then the liquid.
	 */
	public static double steadyWalkingSpeed(NecroFluidKind kind, double accel) {
		double vx = 0, moved = 0;
		for (int i = 0; i < 2000; i++) {
			moved = vx + accel;
			vx = moved * 0.546;
			vx = kind == null ? vx : velocity(kind, new double[] {vx, 0, 0}, 1.0, true, false, false, true, null)[0];
		}
		return moved;
	}
}
