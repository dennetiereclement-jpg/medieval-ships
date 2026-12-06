package fr.medievalships.core;

import java.util.HashMap;
import java.util.Map;

/**
 * 1.42.0: what the shared pilot camera and sound engine need to know about each ship ({@code ShipEntity} implements
 * {@code fr.medievalships.vehicle.PilotedVehicle} from this): its overall size (hull, masts, sails, oars, bowsprit and flags
 * included), the visual centre the camera orbits, its sound anchors and its sound profile. Pure data, no game classes.
 *
 * <p>The size comes from the ship's drawn model when the client has loaded it ({@link #setModelBounds}: the box of every
 * face of the model at rest, ship-local blocks), else from its geometry (hull, masts, solids, rooms) — what a server or a
 * test without the models has.
 */
public final class ShipVehicleInfo {
	/** The sound anchors a ship has (see {@link #anchor}). */
	public static final String[] ANCHORS = {"hull", "mast", "sail", "engine", "waterline", "rudder", "bow", "stern", "chimney"};

	/** The box of a ship type's drawn model, ship-local blocks {minX, minY, minZ, maxX, maxY, maxZ}, or null if unknown. */
	@FunctionalInterface
	public interface BoundsSource {
		double[] bounds(ShipType type);
	}

	/**
	 * Size and framing of a ship, ship-local blocks (+X port, +Y up, +Z forward).
	 *
	 * @param length  bow to stern (bowsprit, rudder and stern lanterns included)
	 * @param width   widest point (yards, oars, paddle wheels included)
	 * @param height  from the waterline (a flying vessel: from its lowest point) to the top of the highest mast or flag
	 * @param baseY   local y the height is measured from
	 * @param centerX local x of the middle of the width
	 * @param centerZ local z of the middle of the length
	 * @param focusY  local y of the point the camera orbits ({@link VehicleFraming#FOCUS_SHARE} of the height)
	 * @param fromModel the drawn model gave the size (else the geometry)
	 */
	public record Info(double length, double width, double height, double baseY, double centerX, double centerZ, double focusY,
			boolean fromModel) {
	}

	private static volatile BoundsSource modelBounds;
	private static final Map<String, Info> CACHE = new HashMap<>();

	private ShipVehicleInfo() {
	}

	/** Client: where the drawn models' boxes come from (null: geometry only). Forgets what was computed before. */
	public static void setModelBounds(BoundsSource source) {
		modelBounds = source;
		clearCache();
	}

	/** Forgets the computed sizes (the models were reloaded with the resource packs). */
	public static void clearCache() {
		synchronized (CACHE) {
			CACHE.clear();
		}
	}

	/** Size and framing of a ship type: from its model when the client has it, else from its geometry (cached). */
	public static Info info(ShipType type) {
		synchronized (CACHE) {
			Info cached = CACHE.get(type.id());
			if (cached != null) {
				return cached;
			}
		}
		BoundsSource source = modelBounds;
		double[] b = null;
		if (source != null) {
			try {
				b = source.bounds(type);
			} catch (RuntimeException e) {
				b = null;
			}
		}
		Info info = info(type, b);
		if (b != null || source == null) {
			// a model not loaded yet is asked again next time
			synchronized (CACHE) {
				CACHE.put(type.id(), info);
			}
		}
		return info;
	}

	/** Size and framing from a model's box ({minX, minY, minZ, maxX, maxY, maxZ}, ship-local blocks), or the geometry (null). */
	public static Info info(ShipType type, double[] bounds) {
		ShipGeometry g = type.geometry();
		HullShape h = g.hull();
		boolean flying = g.flying();
		double minX, minY, minZ, maxX, maxY, maxZ;
		boolean model = bounds != null && bounds.length == 6 && bounds[3] > bounds[0] && bounds[4] > bounds[1] && bounds[5] > bounds[2];
		if (model) {
			minX = bounds[0];
			minY = bounds[1];
			minZ = bounds[2];
			maxX = bounds[3];
			maxY = bounds[4];
			maxZ = bounds[5];
		} else {
			// geometry: the hull, the masts (their yards reach about a third of their height to each side), the solids
			double half = h.maxHalfWidth;
			double top = g.topY();
			for (ShipGeometry.Mast m : g.masts()) {
				half = Math.max(half, Math.abs(m.x()) + 0.3 * (m.top() - m.bottom()));
			}
			for (ShipGeometry.LocalBox s : g.solids()) {
				half = Math.max(half, Math.max(Math.abs(s.minX()), Math.abs(s.maxX())));
			}
			minX = -half;
			maxX = half;
			minY = g.lowestY();
			maxY = top;
			minZ = -(g.aiBack() + 0.3);
			maxZ = g.aiReach() + 0.3;
		}
		double base = flying ? minY : Math.max(minY, h.waterlineY);
		double height = Math.max(0.5, maxY - base);
		double focus = base + VehicleFraming.FOCUS_SHARE * height;
		return new Info(Math.max(0.5, maxZ - minZ), Math.max(0.5, maxX - minX), height, base, (minX + maxX) / 2, (minZ + maxZ) / 2,
				focus, model);
	}

	/** The camera's framing of a ship type with the default view (the documented table). */
	public static VehicleFraming.Framing framing(ShipType type) {
		Info i = info(type);
		return VehicleFraming.compute(i.length(), i.width(), i.height());
	}

	/**
	 * Ship-local position of a named sound anchor, or null when the ship has none (the sound engine then uses
	 * {@code "hull"}): {@code hull} amidships between the waterline and the deck, {@code mast} and {@code sail} on the
	 * tallest mast (halfway up, two thirds up), {@code engine} and {@code chimney} where the ship has machinery (steam
	 * engines, propellers, the balloon's burner, the leviathan's boiler, the Nautilus' engine room), {@code waterline} at the
	 * water (a flying vessel: under its keel), {@code rudder} at the stern post on the water, {@code bow} and {@code stern}
	 * at deck height on the ends of the hull.
	 */
	public static double[] anchor(ShipType type, String name) {
		if (name == null) {
			return null;
		}
		ShipGeometry g = type.geometry();
		HullShape h = g.hull();
		double water = g.flying() ? g.lowestY() : h.waterlineY;
		double deck = h.mainDeckY;
		double end = Math.max(1.0, h.tip - 0.5);
		switch (name) {
			case "hull":
				return new double[] {0, g.flying() ? deck - 0.5 : (water + deck) / 2, 0};
			case "mast":
			case "sail": {
				ShipGeometry.Mast best = null;
				for (ShipGeometry.Mast m : g.masts()) {
					if (best == null || m.top() - m.bottom() > best.top() - best.bottom()) {
						best = m;
					}
				}
				if (best == null) {
					return null;
				}
				double share = name.equals("mast") ? 0.5 : 0.66;
				return new double[] {best.x(), best.bottom() + share * (best.top() - best.bottom()), best.z()};
			}
			case "waterline":
				return new double[] {0, water, 0};
			case "rudder":
				return new double[] {0, water + 0.3, -h.halfLength};
			case "bow":
				return new double[] {0, deck + 0.5, end};
			case "stern":
				return new double[] {0, deck + 0.5, -end};
			case "engine":
				return engine(type, false);
			case "chimney":
				return engine(type, true);
			default:
				return null;
		}
	}

	/** The machinery (or its chimney) of the ships that have some, else null. */
	private static double[] engine(ShipType type, boolean chimney) {
		switch (type.baseId()) {
			case "steam_paddleboat":
				return chimney ? new double[] {0, Ships.PaddleboatLayout.FUNNEL_TOP + 0.3, Ships.PaddleboatLayout.FUNNEL_Z[0]}
						: new double[] {0, Ships.PaddleboatLayout.WHEEL_Y, Ships.PaddleboatLayout.WHEEL_Z};
			case "gear_steamship":
				return chimney ? new double[] {0, GearSteamLayout.FUNNEL_TOP + 0.2, GearSteamLayout.FUNNEL_Z}
						: new double[] {0, GearSteamLayout.MAIN_DECK_Y + 1.0, -2.0};
			case "steampunk_airship":
				return chimney ? new double[] {0, 4.85, Ships.AirshipLayout.ENGINE_Z0 - 1.0}
						: new double[] {0, Ships.AirshipLayout.BALLOON_Y, Ships.AirshipLayout.PROP_Z};
			case "rustic_skiff":
				return (chimney ? SkiffLayout.TUBE_EXHAUST : SkiffLayout.TUBE_HUB).clone();
			case "hot_air_balloon":
				return (chimney ? BalloonLayout.STACK : BalloonLayout.BURNER).clone();
			case "sky_leviathan":
				return new double[] {LeviathanLayout.BOILER_X, chimney ? 0.0 : -3.0, LeviathanLayout.BOILER_Z};
			case "crystal_airship":
				return chimney ? null : new double[] {0, CrystalLayout.NACELLE[1], CrystalLayout.NACELLE[2]};
			case "nautilus":
				return chimney ? null : new double[] {0, Ships.NautilusLayout.ENGINE_Y, Ships.NautilusLayout.ENGINE_Z};
			default:
				return null;
		}
	}

	/**
	 * The sound profile of a ship type ({@code assets/medievalships/vehicles/sounds/<id>.json}): by size, material and
	 * propulsion (table of docs/CAMERA_ET_SONS.md). Never null for the ships of the mod.
	 */
	public static String soundProfile(ShipType type) {
		switch (type.id()) {
			case "rowboat":
				return "navire_petit";
			case "trade_sloop", "galley", "medieval_galley", "elven_sailboat", "old_corsair":
				return "navire_moyen";
			case "galleon", "warship", "fortress_ship", "royal_lion_ship", "blue_frigate", "dragon_junk":
				return "navire_grand";
			case "steam_paddleboat", "gear_steamship":
				return "navire_vapeur";
			case "ghost_viking", "ghost_sloop":
				return "navire_fantome";
			case "steampunk_airship", "rustic_skiff":
				return "dirigeable_vapeur";
			case "crystal_airship":
				return "dirigeable_cristal";
			case "hot_air_balloon":
				return "montgolfiere";
			case "sky_leviathan":
				return "leviathan";
			case "nautilus":
				return "nautilus";
			default:
				// a ship added later: by its look
				return type.geometry().flying() ? "dirigeable_vapeur" : type.hull().halfLength < 4 ? "navire_petit"
						: type.hull().halfLength < 14 ? "navire_moyen" : "navire_grand";
		}
	}
}
