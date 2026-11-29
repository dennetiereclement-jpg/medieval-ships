package fr.medievalships.core;

import java.util.List;
import java.util.Map;

/**
 * The look of the ghost ships (1.35.0), the pure part shared by the client and the tests: which bones of the model are
 * drawn in the translucent pass (the sails, the only parts of the spectral textures with partial alpha), how bright
 * the emissive mask shines (a slow pulse, stronger at night), and how often the client effects spawn (only near a
 * player, more at night, following the client's particle setting). Nothing here runs on the server.
 */
public final class GhostShips {
	/** The client effects only run within this distance of the hull (blocks, measured from its footprint). */
	public static final double EFFECT_RANGE = 32.0;
	/** Period of the slow pulse of the glow (seconds). */
	public static final double PULSE_SECONDS = 5.5;
	/** The ghost texture's sail bones, drawn translucent (tools/ghost: partial alpha on these UVs only). */
	private static final Map<String, List<String>> TRANSLUCENT = Map.of(
			"ghost_viking", List.of("sail"),
			"ghost_sloop", List.of("sail_main", "sail_jib"));

	private GhostShips() {
	}

	/** The bones drawn in the translucent pass of a ghost ship (none for any other type). */
	public static List<String> translucentBones(ShipType type) {
		return type == null ? List.of() : TRANSLUCENT.getOrDefault(type.id(), List.of());
	}

	/** The texture of a ghost ship ({@code textures/entity/<id>.png}) and its emissive mask ({@code <id>_glow.png}). */
	public static String texture(ShipType type) {
		return type.id();
	}

	public static String glowTexture(ShipType type) {
		return type.id() + "_glow";
	}

	/**
	 * How much it is night, from the time of day (ticks, any day): 0 in daylight, 1 from 13 800 to 22 200, a smooth
	 * ramp at dusk (12 000 to 13 800) and at dawn (22 200 to 24 000). {@code /time set midnight} (18 000) gives 1.
	 */
	public static double night(long timeOfDay) {
		long t = Math.floorMod(timeOfDay, 24000L);
		double x;
		if (t < 12000) {
			return 0.0;
		} else if (t < 13800) {
			x = (t - 12000) / 1800.0;
		} else if (t <= 22200) {
			return 1.0;
		} else {
			x = (24000 - t) / 1800.0;
		}
		return x * x * (3 - 2 * x); // smoothstep
	}

	/**
	 * Opacity of the emissive mask (0..1, multiplied by the mask's own alpha): discreet by day (about 0.5), full at
	 * night, with a slow pulse of a few percent.
	 */
	/** Block light a ghost ship gives itself at the dead of night (1.35.1): its hull never sinks below it. */
	public static final int NIGHT_SELF_LIGHT = 9;

	public static float glowAlpha(double night, double seconds) {
		double base = 0.5 + 0.5 * clamp01(night);
		double pulse = 0.9 + 0.1 * Math.sin(seconds * 2 * Math.PI / PULSE_SECONDS);
		return (float) clamp01(base * pulse);
	}

	/**
	 * Distance (blocks) from a ship-local point to the hull: 0 over the hull's footprint (its length and widest beam)
	 * between the keel and its tallest part, else the distance to that box.
	 */
	public static double distanceToHull(ShipGeometry g, double lx, double ly, double lz) {
		HullShape h = g.hull();
		double dx = Math.max(0, Math.abs(lx) - h.maxHalfWidth);
		double dz = Math.max(0, Math.abs(lz) - h.tip);
		double dy = Math.max(0, Math.max(h.keelY(0) - ly, ly - g.topY()));
		return Math.sqrt(dx * dx + dy * dy + dz * dz);
	}

	/**
	 * Chance per tick of one kind of effect: {@code base} by day, up to {@code base * nightFactor} at night, halved with
	 * the "decreased" particle setting and 0 with "minimal" ({@code particles}: the ordinal of the client's setting,
	 * 0 all, 1 decreased, 2 minimal).
	 */
	public static double chance(double base, double nightFactor, double night, int particles) {
		if (particles >= 2) {
			return 0.0;
		}
		double c = base * (1.0 + (nightFactor - 1.0) * clamp01(night));
		return particles == 1 ? c * 0.5 : c;
	}

	private static double clamp01(double v) {
		return v < 0 ? 0 : v > 1 ? 1 : v;
	}
}
