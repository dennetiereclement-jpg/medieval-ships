package fr.medievalships.vehicle;

import org.jetbrains.annotations.Nullable;

import net.minecraft.entity.Entity;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.core.VehicleFraming;

/**
 * 1.42.0: what the shared systems of the mod need from a vehicle that a player drives — every ship ({@code ShipEntity})
 * and every caravan ({@code CaravanEntity}). One pilot camera ({@code client.vehicle.VehicleCamera}) and one sound engine
 * ({@code client.vehicle.VehicleSounds}) work for both from this interface alone; neither knows ships or caravans.
 *
 * <p>Vehicle-local frame (the ships' {@code ShipPose}): <b>+Z forward</b>, <b>+Y up</b>, <b>+X to the left</b> (port),
 * origin on the waterline (ship) or on the ground under the caravan's body (caravan). Yaw: Minecraft degrees, 0 = facing
 * south (+Z), 90 = facing west (-X).
 *
 * <p>Every method is called on the client (render thread) unless noted; implementations read synced state only.
 */
public interface PilotedVehicle {
	/** The entity itself. */
	default Entity asEntity() {
		return (Entity) this;
	}

	/**
	 * Overall size in blocks of the whole vehicle as the camera must frame it (hull + masts + sails for a ship; caravan +
	 * horse + shafts for a caravan). Constant per type; the camera derives distance, height and zoom limits from it.
	 */
	VehicleDimensions vehicleDimensions();

	/** World point the camera orbits (the visual centre of the vehicle, a little above the deck / roof line), interpolated. */
	Vec3d cameraFocus(float tickDelta);

	/**
	 * 1.43.0: the camera's own placement behind this vehicle for the player's view (distance, height, zoom limits around
	 * {@link #cameraFocus}), or null (the default) for the one computed from {@link #vehicleDimensions} alone
	 * ({@link VehicleFraming#compute}). The caravans give theirs: closer, the road ahead over the roof.
	 *
	 * @param fovDeg        the player's vertical field of view (degrees)
	 * @param aspect        width / height of the window
	 * @param distanceScale the player's setting: multiplies the distance behind
	 * @param heightScale   the player's setting: multiplies the height above
	 */
	@Nullable
	default VehicleFraming.Framing cameraFraming(double fovDeg, double aspect, double distanceScale, double heightScale) {
		return null;
	}

	/** Heading (yaw, degrees) of the vehicle's travel direction, interpolated; the camera returns behind it. */
	float headingYaw(float tickDelta);

	/** Is this entity the one driving (the helmsman at the helm, the driver on the caravan's bench)? Passengers: false. */
	boolean isDriver(Entity entity);

	/** Signed forward speed, blocks per tick (synced; negative = reversing). */
	double forwardSpeed();

	/** The vehicle's top speed in blocks per tick (sound and camera scale their effects on speed / topSpeed). */
	double topSpeed();

	/** Yaw rate, degrees per tick (client, smoothed; positive = turning left / to port). */
	float turnRate();

	/**
	 * Sound profile id: {@code assets/medievalships/vehicles/sounds/<id>.json} (ships: by size, material and propulsion;
	 * caravans: by theme). Null: the vehicle is silent (the engine skips it).
	 */
	@Nullable
	String soundProfile();

	/**
	 * Vehicle-local position of a named sound anchor ("hull", "mast", "engine", "waterline", "rudder", "bow", "stern",
	 * "wheels_front", "wheels_rear", "horse", "lanterns", "roof", "chimney"...), or null when this vehicle has none (the
	 * engine then falls back to "hull", then to the origin).
	 */
	@Nullable
	Vec3d soundAnchor(String name);

	/** Vehicle-local point to world coordinates at this frame (interpolated pose). */
	Vec3d localToWorld(Vec3d local, float tickDelta);

	/** Sea or ground roughness 0..1 (rain or a storm at sea, rough ground for a caravan): louder waves, deeper creaks. */
	default float roughness() {
		return 0f;
	}

	/**
	 * Strength (0..1) of the last collision the vehicle took and the world time (ticks) it happened, for the impact sound;
	 * {@code {0, -1}} when there was none.
	 */
	default float[] lastImpact() {
		return new float[] {0f, -1f};
	}

	/** True when this vehicle is drawn by animals or wheels on land (caravan) rather than floating or flying (ship). */
	default boolean onLand() {
		return false;
	}

	// 1.50.0 (équipe F)
	/**
	 * What the pilot camera keys its cached framing on: the entity type by default (every ship, every caravan as before);
	 * the mounts, which share one entity type, give one key per mount sheet.
	 */
	default Object cameraKind() {
		return asEntity().getType();
	}
}
