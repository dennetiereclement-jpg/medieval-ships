package fr.medievalships.core;

import java.util.Locale;

/**
 * The three necromantic liquids (1.36.0): blood, unholy corruption and necrotic essence. Pure data shared by the server,
 * the client and the tests: the ids (fluid {@code medievalships:<id>}, flowing fluid {@code medievalships:<id>_ecoulement},
 * block {@code medievalships:<id>}, bucket {@code medievalships:seau_<id>}), the colours of the fog, the veil and the
 * particles, how fast the liquid spreads by default and how an entity moves in it (see {@link NecroFluidRules#velocity}).
 *
 * <p>The physics numbers are multipliers applied once per tick to the velocity vanilla has just computed (the entity moves
 * as in the air, then the liquid brakes it): {@code groundDrag} on the bottom (walking), {@code swimDrag} when floating,
 * {@code sinkDrag} on a downward speed, {@code riseDrag} on an upward one; {@code buoyancy} is added upward (scaled by the
 * share of the body under the surface), {@code swimUp} too while the entity jumps (the space bar of a player, the jump of a
 * mob), {@code current} pushes along the flow. With vanilla's gravity (0.08 per tick, air drag 0.98) a body sinks slowly
 * (blood 0.2 block/s, corruption and essence 0.4) and rises about 1.4 block per second while jumping; a player walks on
 * the bottom at about half his speed, as in water (blood 2.2 block/s, corruption 2.4, essence 2.6; dry ground 4.4) and
 * floats along at about one block per second (half of water). The walking speed cannot go much lower without cancelling the
 * velocity each tick (as cobwebs do): the liquid only brakes, it never zeroes the motion, so knockback and momentum keep working.
 */
public enum NecroFluidKind {
	/** Dark red, thick, rather opaque: the slowest (flows every 10 ticks, water every 5). */
	SANG("sang", "Sang", "Blood",
			0x3A0306, 0x5A070C, 0x60, 0x8A1218, 0x5E070C,
			10, 0, 0.15, 0.60, 0.45, 0.75, 0.030, 0.045, 0.0045, 2.5f),
	/** Toxic green, murky, bubbling. */
	CORRUPTION_IMPIE("corruption_impie", "Corruption impie", "Unholy corruption",
			0x24460C, 0x4C8A1A, 0x58, 0x7FD62A, 0x3E7A12,
			8, 0, 0.30, 0.68, 0.50, 0.80, 0.030, 0.045, 0.0060, 4.0f),
	/** Deep violet with magenta and black, a faint light of its own. */
	ESSENCE_NECROTIQUE("essence_necrotique", "Essence nécrotique", "Necrotic essence",
			0x1C0630, 0x5A1A7A, 0x58, 0xC040F0, 0x6A1A9A,
			7, 5, 0.40, 0.72, 0.52, 0.82, 0.032, 0.045, 0.0070, 5.0f);

	private final String id;
	private final String nameFr;
	private final String nameEn;
	private final int fogColor;
	private final int veilColor;
	private final int veilAlpha;
	private final int particleColor;
	private final int deepColor;
	private final int defaultFlowTicks;
	private final int luminance;
	private final double groundDrag;
	private final double swimDrag;
	private final double sinkDrag;
	private final double riseDrag;
	private final double buoyancy;
	private final double swimUp;
	private final double current;
	private final float fogEnd;

	NecroFluidKind(String id, String nameFr, String nameEn, int fogColor, int veilColor, int veilAlpha, int particleColor, int deepColor,
			int defaultFlowTicks, int luminance, double groundDrag, double swimDrag, double sinkDrag, double riseDrag, double buoyancy,
			double swimUp, double current, float fogEnd) {
		this.id = id;
		this.nameFr = nameFr;
		this.nameEn = nameEn;
		this.fogColor = fogColor;
		this.veilColor = veilColor;
		this.veilAlpha = veilAlpha;
		this.particleColor = particleColor;
		this.deepColor = deepColor;
		this.defaultFlowTicks = defaultFlowTicks;
		this.luminance = luminance;
		this.groundDrag = groundDrag;
		this.swimDrag = swimDrag;
		this.sinkDrag = sinkDrag;
		this.riseDrag = riseDrag;
		this.buoyancy = buoyancy;
		this.swimUp = swimUp;
		this.current = current;
		this.fogEnd = fogEnd;
	}

	/** {@code sang}, {@code corruption_impie}, {@code essence_necrotique}: the fluid's and the block's id, the config key. */
	public String id() {
		return id;
	}

	/** The flowing fluid's id ({@code sang_ecoulement}). */
	public String flowingId() {
		return id + "_ecoulement";
	}

	/** The filled bucket's id ({@code seau_sang}). */
	public String bucketId() {
		return "seau_" + id;
	}

	public String nameFr() {
		return nameFr;
	}

	public String nameEn() {
		return nameEn;
	}

	/** RGB of the fog seen from inside the liquid. */
	public int fogColor() {
		return fogColor;
	}

	/** ARGB of the veil drawn over the screen while the camera is in the liquid. */
	public int veilArgb() {
		return (veilAlpha & 0xFF) << 24 | (veilColor & 0xFFFFFF);
	}

	/** RGB of the main particles (bubbles, specks). */
	public int particleColor() {
		return particleColor;
	}

	/** RGB of the darker particles (clots, smoke). */
	public int deepColor() {
		return deepColor;
	}

	/** Ticks between two steps of the flow when the config does not say otherwise (water: 5, lava: 30). */
	public int defaultFlowTicks() {
		return defaultFlowTicks;
	}

	/** Light given by the liquid's blocks (0-15). */
	public int luminance() {
		return luminance;
	}

	public double groundDrag() {
		return groundDrag;
	}

	public double swimDrag() {
		return swimDrag;
	}

	public double sinkDrag() {
		return sinkDrag;
	}

	public double riseDrag() {
		return riseDrag;
	}

	public double buoyancy() {
		return buoyancy;
	}

	public double swimUp() {
		return swimUp;
	}

	public double current() {
		return current;
	}

	/** Distance (blocks) at which the fog hides everything for a player in the liquid (a spectator sees farther). */
	public float fogEnd() {
		return fogEnd;
	}

	/** The kind of an id ({@code sang}, {@code medievalships:seau_sang}, {@code SANG}...), or null. */
	public static NecroFluidKind byId(String s) {
		if (s == null) {
			return null;
		}
		String k = s.trim().toLowerCase(Locale.ROOT);
		if (k.startsWith("medievalships:")) {
			k = k.substring("medievalships:".length());
		}
		if (k.startsWith("seau_")) {
			k = k.substring("seau_".length());
		}
		if (k.endsWith("_ecoulement")) {
			k = k.substring(0, k.length() - "_ecoulement".length());
		}
		for (NecroFluidKind kind : values()) {
			if (kind.id.equals(k) || kind.name().toLowerCase(Locale.ROOT).equals(k)) {
				return kind;
			}
		}
		return null;
	}
}
