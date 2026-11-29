package fr.medievalships.core;

import java.util.function.Supplier;

/**
 * A kind of ship: its id (used for entities, items, models and config sections), its geometry and
 * its default navigation settings.
 *
 * <p>A <b>variant</b> (1.35.0: the ghost ships) is a ship type of its own (its own id, entity, item, name and config
 * section) that is built on another one, its {@link #base}: the very same geometry (hull, decks, solids, seats,
 * probes...), the same default settings, and everything the mod keeps per base ship (model, gangplank, side ladders,
 * ship's boat, drawbridge profile) looked up by {@link #baseId()}. Only its look differs.
 *
 * @param base the type this one is a variant of, or null for an original ship
 */
public record ShipType(String id, String frenchName, ShipGeometry geometry, Supplier<ShipConfig> defaults, ShipType base) {
	/** An original ship (no base). */
	public ShipType(String id, String frenchName, ShipGeometry geometry, Supplier<ShipConfig> defaults) {
		this(id, frenchName, geometry, defaults, null);
	}

	public HullShape hull() {
		return geometry.hull();
	}

	/** A variant of this type: its own id and name, this type's geometry (the same instance) and default settings. */
	public ShipType variant(String id, String frenchName) {
		return new ShipType(id, frenchName, geometry, defaults, this);
	}

	/** Is this a variant of another type? */
	public boolean isVariant() {
		return base != null;
	}

	/** The original ship this type is built on: itself for an original ship, its base's root for a variant. */
	public ShipType root() {
		return base == null ? this : base.root();
	}

	/**
	 * The id everything kept per ship is looked up with (model, gangplank, side ladders, ship's boat): {@link #id} for an
	 * original ship, its root's id for a variant.
	 */
	public String baseId() {
		return root().id;
	}

	/** Are the two types the same ship, or variants of the same ship? */
	public boolean sameShipAs(ShipType other) {
		return other != null && root() == other.root();
	}
}
