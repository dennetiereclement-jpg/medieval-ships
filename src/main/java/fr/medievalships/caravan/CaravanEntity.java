package fr.medievalships.caravan;

import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.Consumer;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.block.piston.PistonBehavior;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityDimensions;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.PositionInterpolator;
import net.minecraft.entity.RideableInventory;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.data.DataTracker;
import net.minecraft.entity.data.TrackedData;
import net.minecraft.entity.data.TrackedDataHandlerRegistry;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.sound.SoundEvents;
import net.minecraft.storage.ReadView;
import net.minecraft.storage.WriteView;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Formatting;
import net.minecraft.util.Hand;
import net.minecraft.util.PlayerInput;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;
import net.minecraft.world.explosion.Explosion;

import fr.medievalships.core.ServerSettings;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.VehicleFraming;
import fr.medievalships.core.caravan.CaravanCall;
import fr.medievalships.core.caravan.CaravanCamera;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanDoor;
import fr.medievalships.core.caravan.CaravanDriverGesture;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanRoadFollow;
import fr.medievalships.core.caravan.CaravanRoads;
import fr.medievalships.core.caravan.CaravanSeating;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanSpurs;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseCoat;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.tent.Seats;
import fr.medievalships.vehicle.PilotedVehicle;
import fr.medievalships.vehicle.VehicleDimensions;

/**
 * A travelling caravan and its horse (1.42.0): ONE entity (the horse is drawn by the caravan's renderer, never a separate
 * entity: no horse is ever left behind). The server moves it ({@link CaravanMotion}: the horse leads, the body follows as a
 * trailer, the terrain, the walls, the steps); the driver on the bench (seat 0) only sends his keys (his real
 * {@link PlayerInput}); the clients interpolate the synced position, yaws and speed.
 *
 * <p>A caravan belongs to the player who summoned it ({@link CaravanManager}) and lives only while it is his active caravan
 * and he is online: never saved (a chunk unloaded or a restart takes it away, the summoning item brings it back), never
 * damaged (only {@code /kill} removes it), it drops nothing.
 *
 * <p>1.43.0: its owner's travelling trunk ({@link CaravanTrunk}: Shift + right click, the inventory key aboard, as
 * {@link RideableInventory}); its rear door ({@link CaravanDoor}: open while the trunk is, for a moment when a passenger
 * takes or leaves a seat inside, and at a standstill when its owner comes near its rear on foot), synced, swung by the
 * clients; the ground's speed ({@link CaravanRoads}: roads faster, sand and deep snow slower); its own pilot camera
 * ({@link CaravanCamera}: the caravan close, the road ahead over its roof).
 *
 * <p>1.44.0, driving: on a road, with neither left nor right held, the horse follows it by itself
 * ({@link CaravanRoadFollow}); at the gallop the driver's Sprint key gives it a touch of the spurs ({@link CaravanSpurs}: a
 * burst of speed, a few spurs coming back one by one, a refusal when none is left), synced to every client near by.
 */
public class CaravanEntity extends Entity implements PilotedVehicle, RideableInventory {
	private static final TrackedData<Float> HORSE_YAW = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Float> BODY_YAW = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Float> SPEED = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Float> TOP_SPEED = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	/** The horse's ground height minus the body's (a step under the horse). */
	private static final TrackedData<Float> HORSE_DY = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	/** "entityId:seat,..." of the passengers (the clients place them and know the driver from it). */
	private static final TrackedData<String> SEATS = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.STRING);
	private static final TrackedData<String> OWNER = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.STRING);
	private static final TrackedData<Float> IMPACT = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Long> IMPACT_TIME = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.LONG);
	private static final TrackedData<Float> ROUGH = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	/** The step (-1 backing up, 0 stop, 1 slow, 2 medium, 3 fast), the world tick of its last change and the reaction to it. */
	private static final TrackedData<Integer> GEAR = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.INTEGER);
	private static final TrackedData<Long> GEAR_TIME = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.LONG);
	private static final TrackedData<Integer> REACTION = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.INTEGER);
	/** 1.43.0: the rear door open (decided by the server) and the world tick it last changed. */
	private static final TrackedData<Boolean> DOOR = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.BOOLEAN);
	private static final TrackedData<Long> DOOR_TIME = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.LONG);
	/** 1.43.0: the trunk usable on this server (the setting {@code caravanes.trunk}: the inventory key opens it aboard). */
	private static final TrackedData<Boolean> TRUNK = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.BOOLEAN);
	/** 1.43.0: the ground's multiplier of the speeds ({@link CaravanRoads}), rounded to 0.05 (the driver's sign). */
	private static final TrackedData<Float> TERRAIN = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	// ---- 1.44.0: driving (the roads followed, the spurs)
	/** 1.44.0: the horse follows the road by itself this tick (the driver's HUD sign moves). */
	private static final TrackedData<Boolean> FOLLOWING = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.BOOLEAN);
	/** 1.44.0: the spurs ready and the spurs there are ({@link CaravanSpurs#pack}), and how far the next one has come back (0..1). */
	private static final TrackedData<Integer> SPURS = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.INTEGER);
	private static final TrackedData<Float> SPUR_CHARGE = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	/** 1.44.0: the last touch of the spurs or refusal ({@link CaravanSpurs.Event}) and its world tick. */
	private static final TrackedData<Integer> SPUR_EVENT = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.INTEGER);
	private static final TrackedData<Long> SPUR_TIME = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.LONG);
	/** 1.44.0: the coat its owner chose for its horse ({@link HorseCoat.Choice#encode}, "" for its own). */
	private static final TrackedData<String> COAT = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.STRING);
	/** 1.44.0: the driver's tune or words under way ({@link CaravanChatter.Line#encode}, 0: none) and when they started. */
	private static final TrackedData<Integer> CHATTER = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.INTEGER);
	private static final TrackedData<Long> CHATTER_TIME = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.LONG);
	// ---- 1.46.0: life aboard and the weather (team C)
	/** 1.46.0: the weather on the body ({@link fr.medievalships.core.caravan.CaravanWeather#pack}: snow on the roof, wet, mud). */
	private static final TrackedData<Integer> WEATHER = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.INTEGER);
	/** 1.46.0: the lanterns lit ({@link fr.medievalships.core.caravan.CaravanLanterns#pack}) and when the outside ones changed (-1: old news). */
	private static final TrackedData<Integer> LIGHTS = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.INTEGER);
	private static final TrackedData<Long> LIGHTS_TIME = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.LONG);
	/** 1.46.0: the horse's name the driver calls it by ({@link CaravanChatterEvents#horseName}, "" for none). */
	private static final TrackedData<String> SPOKEN_NAME = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.STRING);
	/**
	 * 1.46.0 (team A, the companion horse): the bond's level (hearts and the next one's fill) and when a heart last filled,
	 * the horse's name, what it did last (a meal, a stroke, a fright, a greeting: {@code HorseGait.CARE_* | (food + 1) << 4}),
	 * where it looks (degrees, positive to its left; NaN: straight on) and when.
	 */
	private static final TrackedData<Float> BOND = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Long> BOND_TIME = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.LONG);
	private static final TrackedData<String> HORSE_NAME = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.STRING);
	private static final TrackedData<Integer> CARE = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.INTEGER);
	private static final TrackedData<Float> CARE_LOOK = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Long> CARE_TIME = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.LONG);
	// ---- 1.46.0 (the ground): slopes, fords, arrows
	/** 1.46.0: the slope's grade under the team ({@link CaravanGround}: rise per block, positive uphill), by fiftieths. */
	private static final TrackedData<Float> SLOPE = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	/** 1.46.0: the share of the team in a ford (0..1, by twentieths) and the world tick it was last in one (the wheels drip). */
	private static final TrackedData<Float> FORD = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Long> FORD_TIME = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.LONG);
	/** 1.46.0: the arrows planted in the body ({@link fr.medievalships.core.caravan.CaravanArrows#encode}). */
	private static final TrackedData<String> STUCK = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.STRING);
	/** 1.47.0 (team A): its owner's destination (x, z; NaN: none or in another world) and the route's state (CaravanRoute). */
	private static final TrackedData<Float> ROUTE_X = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Float> ROUTE_Z = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.FLOAT);
	private static final TrackedData<Integer> ROUTE_STATE = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.INTEGER);
	/** 1.47.0 (team C): its canvas's dye ({@link fr.medievalships.core.caravan.CaravanDyes}, -1: its own colours) and its horse's finery. */
	private static final TrackedData<Integer> DYE_147C = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.INTEGER);
	private static final TrackedData<String> FINERY_147C = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.STRING);
	/** 1.47.0 (team B): the beasts tied behind, the step they allow, the creatures aboard ({@link fr.medievalships.core.caravan.CaravanCargoRules#pack}). */
	private static final TrackedData<Integer> CARGO = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.INTEGER);
	/** 1.48.0 (team C): the armour its owner chose for its horse ({@link fr.medievalships.core.caravan.HorseArmorStyle.Choice#encode}, "": its own barding). */
	private static final TrackedData<String> ARMOR_148C = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.STRING);
	/**
	 * 1.49.0 (équipe B): its camp ({@link fr.medievalships.core.caravan.CaravanCamp.State#pack}: phase, side, cocher, fire,
	 * since) and its unhitched horse ({@link fr.medievalships.core.caravan.CaravanCamp.Horse#pack}).
	 */
	private static final TrackedData<Long> CAMP_149B = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.LONG);
	private static final TrackedData<Long> CAMP_HORSE_149B = DataTracker.registerData(CaravanEntity.class, TrackedDataHandlerRegistry.LONG);
	/** A change of step older than this (ticks) when a client first sees it is not played (it joined later). */
	private static final int FRESH_REACTION = 10;
	/** A door's change older than this (ticks) when a client first sees it is shown at once, without its swing. */
	private static final int FRESH_DOOR = 20;

	/** Client: the themed particles of a caravan, set by the client's entry point (null on a dedicated server). */
	@Nullable
	public static volatile Consumer<CaravanEntity> clientTicker;

	private final CaravanType caravanType;
	private final CaravanSpec spec;

	// ---- server
	@Nullable
	private CaravanMotion motion;
	@Nullable
	private ServerSettings motionSettings;
	@Nullable
	private UUID owner;
	private String ownerName = "";
	/** Entity id on each seat, -1 when free. */
	private final int[] seatEntity = {-1, -1, -1, -1, -1};
	/** The seat a player is about to take ({@link #interact}, {@link CaravanManager}); -1 = the default one. */
	private int pendingSeat = -1;
	/** The seat each passenger last had (the spot it steps down at is beside it). */
	private final Map<Integer, Integer> lastSeat = new HashMap<>();
	private float rough;
	private double lastY;
	/** The driver's steps ({@link CaravanGears}). */
	private final CaravanGears gears = new CaravanGears();
	/** Changes of step made, with their reaction (server, tests). */
	private int gearChanges;
	/** Why it was removed by the mod (the API's DISMISSED event), null for anything else. */
	@Nullable
	String dismissReason;
	/** The API's DISMISSED event was sent for it (once). */
	boolean dismissHeard;
	/** 1.43.0: the players with its trunk open (the door stays open meanwhile). */
	private final Set<UUID> trunkViewers = new LinkedHashSet<>();
	/** 1.43.0: the world tick a passenger last took or left a seat inside (the door opens a moment), MIN_VALUE: never. */
	private long boardingTick = Long.MIN_VALUE;
	/** 1.43.0: when the closing door knocks its frame (world tick), -1: not closing. */
	private long doorCloseSoundAt = -1;
	/** 1.43.0: the ground's multiplier this tick (server). */
	private double groundFactor = 1.0;
	/** 1.46.0: the slopes, the fords and the planted arrows. */
	private final CaravanGround ground = new CaravanGround(this);
	/** 1.43.0: the trunk's openings and the door's swings (server, the gametest). */
	private int trunkOpenings, doorSwings;
	/** 1.44.0: the horse following the roads, the spurs (server), and the touches and refusals made (the gametest). */
	private final CaravanRoadFollow roadFollow = new CaravanRoadFollow();
	private final CaravanSpurs spurs = new CaravanSpurs();
	private int spursUsed, spurRefusals, followTicks;

	// ---- shared / client
	private final PositionInterpolator interpolator = new YawKeepingInterpolator(this);
	private float yawDelta;
	private final Map<Integer, Integer> clientSeats = new HashMap<>();
	private String parsedSeats = "";
	private float horseYawClient, lastHorseYawClient;
	private float horseDyClient, lastHorseDyClient;
	private double travelledClient, lastTravelledClient;
	private float turnClient;
	private double accelClient;
	private float lastSpeedClient;
	private boolean clientStarted;
	/** Client: the change of step last seen, and how many fresh ones were seen (each played once). */
	private long seenGearTime = Long.MIN_VALUE;
	private int reactionSerial;
	/** Client: the last reaction serial the client's effects played (their bookkeeping). */
	public int heardSerial;
	/** The renderer's data for this caravan (the horse's gait, the animation clock): client only. */
	@Nullable
	public Object renderData;
	/** Client: the rear door's swing, and the door's change last seen. */
	private final CaravanDoor.Swing doorSwing = new CaravanDoor.Swing();
	private long seenDoorTime = Long.MIN_VALUE;
	private boolean seenDoor;
	/** Its pilot camera's placement (from its descriptor). */
	@Nullable
	private CaravanCamera.Placement cameraPlacement;
	/** Client (1.44.0): the touch of the spurs last seen, and how many fresh ones were seen (each answered once). */
	private long seenSpurTime = Long.MIN_VALUE;
	private int spurSerial;
	/** Client: the last spur serial the client's effects played (their bookkeeping). */
	public int heardSpurSerial;

	/** The provisional descriptors, for the sound anchors a descriptor leaves out. */
	private static final java.util.Map<CaravanType, CaravanSpec> PROVISIONAL = new java.util.concurrent.ConcurrentHashMap<>();

	public CaravanEntity(EntityType<? extends CaravanEntity> type, World world, CaravanType caravanType) {
		super(type, world);
		this.caravanType = caravanType;
		this.spec = CaravanSpecs.get(caravanType);
	}

	public CaravanType caravanType() {
		return caravanType;
	}

	public CaravanSpec spec() {
		return spec;
	}

	// ------------------------------------------------------------------ data

	@Override
	protected void initDataTracker(DataTracker.Builder builder) {
		builder.add(HORSE_YAW, 0f);
		builder.add(BODY_YAW, 0f);
		builder.add(SPEED, 0f);
		builder.add(TOP_SPEED, (float) fr.medievalships.core.caravan.CaravanSettings.DEFAULT_MAX_SPEED);
		builder.add(HORSE_DY, 0f);
		builder.add(SEATS, "");
		builder.add(OWNER, "");
		builder.add(IMPACT, 0f);
		builder.add(IMPACT_TIME, -1L);
		builder.add(ROUGH, 0f);
		builder.add(GEAR, CaravanGears.STOP);
		builder.add(GEAR_TIME, -1L);
		builder.add(REACTION, CaravanGears.Reaction.NONE.ordinal());
		builder.add(DOOR, false);
		builder.add(DOOR_TIME, -1L);
		builder.add(TRUNK, true);
		builder.add(TERRAIN, 1f);
		// 1.44.0
		builder.add(FOLLOWING, false);
		builder.add(SPURS, CaravanSpurs.pack(CaravanSpurs.DEFAULT_SPURS, CaravanSpurs.DEFAULT_SPURS));
		builder.add(SPUR_CHARGE, 0f);
		builder.add(SPUR_EVENT, CaravanSpurs.Event.NONE.ordinal());
		builder.add(SPUR_TIME, -1L);
		builder.add(COAT, "");
		builder.add(CHATTER, 0);
		builder.add(CHATTER_TIME, -1L);
		// 1.46.0 (team C)
		builder.add(WEATHER, 0);
		builder.add(LIGHTS, fr.medievalships.core.caravan.CaravanLanterns.pack(true, true, fr.medievalships.core.caravan.CaravanLanterns.Cause.NONE));
		builder.add(LIGHTS_TIME, -1L);
		builder.add(SPOKEN_NAME, "");
		// 1.46.0: the companion horse (team A)
		builder.add(BOND, 0f);
		builder.add(BOND_TIME, -1L);
		builder.add(HORSE_NAME, "");
		builder.add(CARE, 0);
		builder.add(CARE_LOOK, Float.NaN);
		builder.add(CARE_TIME, -1L);
		builder.add(SLOPE, 0f); // 1.46.0
		builder.add(FORD, 0f);
		builder.add(FORD_TIME, Long.MIN_VALUE);
		builder.add(STUCK, "");
		builder.add(ROUTE_X, Float.NaN); // 1.47 A
		builder.add(ROUTE_Z, Float.NaN);
		builder.add(ROUTE_STATE, 0);
		builder.add(DYE_147C, fr.medievalships.core.caravan.CaravanDyes.NONE); // 1.47.0 (team C)
		builder.add(FINERY_147C, "");
		builder.add(CARGO, 0); // 1.47.0 B
		builder.add(ARMOR_148C, ""); // 1.48.0 (team C)
		builder.add(CAMP_149B, fr.medievalships.core.caravan.CaravanCamp.State.OFF.pack()); // 1.49.0 (équipe B)
		builder.add(CAMP_HORSE_149B, fr.medievalships.core.caravan.CaravanCamp.Horse.IN.pack());
	}

	@Override
	protected void readCustomData(ReadView view) {
	}

	@Override
	protected void writeCustomData(WriteView view) {
	}

	/** Never written to the chunk (nor into a player's data as his mount): a summoned caravan does not outlive its owner's session. */
	@Override
	public boolean shouldSave() {
		return false;
	}

	@Override
	public boolean saveSelfData(WriteView view) {
		return false;
	}

	// ------------------------------------------------------------------ owner

	@Nullable
	public UUID owner() {
		return owner;
	}

	public String ownerName() {
		return ownerName;
	}

	/** The owner's UUID as the clients know it (null when none). */
	@Nullable
	public UUID syncedOwner() {
		String s = dataTracker.get(OWNER);
		try {
			return s.isEmpty() ? null : UUID.fromString(s);
		} catch (IllegalArgumentException e) {
			return null;
		}
	}

	public boolean isOwner(Entity e) {
		UUID o = getEntityWorld().isClient() ? syncedOwner() : owner;
		return o != null && e != null && o.equals(e.getUuid());
	}

	/** Server: sets the owner and puts the team at rest at a place (before it is spawned). */
	void setup(ServerPlayerEntity ownerPlayer, double x, double y, double z, float yaw) {
		owner = ownerPlayer.getUuid();
		ownerName = ownerPlayer.getGameProfile().name();
		dataTracker.set(OWNER, owner.toString());
		dataTracker.set(COAT, CaravanData.get(ownerPlayer.getEntityWorld().getServer()).coat(owner).encode()); // 1.44.0
		dataTracker.set(ARMOR_148C, CaravanArmors.get(ownerPlayer.getEntityWorld().getServer(), owner).encode()); // 1.48.0 (team C)
		refreshBond(); // 1.46.0: the bond and the horse's name
		motion = new CaravanMotion(spec, ConfigManager.server().caravanes.motionParams());
		motionSettings = ConfigManager.server();
		motion.place(x, y, z, yaw);
		refreshPositionAndAngles(x, y, z, yaw, 0f);
		lastYaw = yaw;
		dataTracker.set(BODY_YAW, yaw);
		dataTracker.set(HORSE_YAW, yaw);
		dataTracker.set(TOP_SPEED, (float) motion.params().maxSpeed);
		lastY = y;
		setBoundingBox(calculateBoundingBox());
	}

	// ------------------------------------------------------------------ basic entity behaviour

	@Override
	public boolean damage(ServerWorld world, DamageSource source, float amount) {
		return false; // invulnerable: only /kill (and the owner's dismissal) removes it
	}

	@Override
	public boolean isAttackable() {
		return false;
	}

	@Override
	public boolean handleAttack(Entity attacker) {
		return true;
	}

	@Override
	public boolean canHit() {
		return !isRemoved();
	}

	/**
	 * 1.46.0: the projectiles never hit its whole bounding box: their own interception ({@code CaravanProjectiles}) stops
	 * them on the body's and the horse's real boxes (planted, fallen at its foot, broken), never damaging it.
	 */
	@Override
	public boolean canBeHitByProjectile() {
		return false;
	}

	@Override
	public boolean isCollidable(@Nullable Entity entity) {
		return false;
	}

	@Override
	public boolean isPushable() {
		return false;
	}

	@Override
	public boolean isImmuneToExplosion(Explosion explosion) {
		if (getEntityWorld() instanceof ServerWorld sw) {
			explosionNear(sw, explosion); // 1.46.0: the horse shies at an explosion near by
		}
		return true;
	}

	@Override
	public PistonBehavior getPistonBehavior() {
		return PistonBehavior.IGNORE;
	}

	@Override
	public boolean canUsePortals(boolean allowVehicles) {
		return false;
	}

	@Override
	public boolean shouldRender(double distance) {
		double d = ConfigManager.server().caravanes.renderDistance * Entity.getRenderDistanceMultiplier();
		return distance < d * d;
	}

	@Override
	public ItemStack getPickBlockStack() {
		return new ItemStack(Caravans.item(caravanType));
	}

	@Override
	public PositionInterpolator getInterpolator() {
		return interpolator;
	}

	/** The position interpolated over three ticks; the yaw is the precise synced one (see {@link #clientTick}). */
	private static final class YawKeepingInterpolator extends PositionInterpolator {
		private final Entity caravan;

		YawKeepingInterpolator(Entity caravan) {
			super(caravan, 3);
			this.caravan = caravan;
		}

		@Override
		public void refreshPositionAndAngles(Vec3d pos, float yaw, float pitch) {
			super.refreshPositionAndAngles(pos, caravan.getYaw(), pitch);
		}
	}

	// ------------------------------------------------------------------ removal

	@Override
	public void remove(RemovalReason reason) {
		if (!getEntityWorld().isClient() && !isRemoved()) {
			// its trunk's screens close first (the trunk stays its owner's, nothing dropped)
			closeTrunkScreens();
			// the passengers step down beside it while it is still there (updatePassengerForDismount)
			for (Entity p : List.copyOf(getPassengerList())) {
				p.stopRiding();
			}
			if (dismissReason == null) {
				dismissReason = reason == RemovalReason.KILLED ? "kill" : reason.shouldDestroy() ? "supprimee" : "dechargee";
			}
			cargo.release(dismissReason); // 1.47.0 B: the leashes back to the owner, or fallen as items
			if (reason.shouldDestroy() && getEntityWorld() instanceof ServerWorld sw) {
				ground.dropArrows(sw); // 1.46.0: the arrows planted in it fall where they were
			}
			CaravanManager.removed(this, dismissReason);
		}
		super.remove(reason);
	}

	@Override
	public void onRemove(RemovalReason reason) {
		if (getEntityWorld() instanceof ServerWorld lightWorld) {
			lanternLights1481.clear(lightWorld); // 1.48.1 (team F): its light blocks taken back, whatever removes it
		}
		if (getEntityWorld() instanceof ServerWorld campWorld) {
			bivouac149.clear(campWorld, this); // 1.49.0 (équipe B): its camp's fire taken back, whatever removes it
		}
		if (!getEntityWorld().isClient()) {
			cargo.release(dismissReason); // 1.47.0 B: removed with its chunk (remove() not called): never a lost leash
			CaravanManager.forget(this);
		}
		CaravanCollisions.untrack(this); // 1.44.0: no longer solid
		super.onRemove(reason);
	}

	// ------------------------------------------------------------------ pose

	/** The body's pose now (server: the motion's; client: the interpolated entity). */
	public ShipPose pose() {
		return new ShipPose(getX(), getY(), getZ(), getYaw());
	}

	/** The body's pose at a frame. */
	public ShipPose pose(float tickDelta) {
		Vec3d p = getLerpedPos(tickDelta);
		return new ShipPose(p.x, p.y, p.z, getLerpedYaw(tickDelta));
	}

	/** The horse's yaw (server: the motion's; client: smoothed, at a frame). */
	public float horseYaw(float tickDelta) {
		// 1.49.0 (équipe B): unhitched at the camp, the horse turns its own way
		double campYaw149 = bivouac149.horseYawLocal(this, tickDelta);
		if (!Double.isNaN(campYaw149)) {
			return (float) (getLerpedYaw(tickDelta) + campYaw149);
		}
		if (!getEntityWorld().isClient()) {
			return motion != null ? motion.horseYaw : getYaw();
		}
		return lastHorseYawClient + (float) ShipPose.wrapDegrees(horseYawClient - lastHorseYawClient) * tickDelta;
	}

	/** Horse yaw minus body yaw at a frame (positive: the horse turned to the right). */
	public float articulation(float tickDelta) {
		return (float) ShipPose.wrapDegrees(horseYaw(tickDelta) - getLerpedYaw(tickDelta));
	}

	/** The height of the horse's ground above the body's at a frame (client smoothed). */
	public float horseDy(float tickDelta) {
		double[] camp149 = bivouac149.horseLocal(this, tickDelta); // 1.49.0 (équipe B): its ground where it grazes
		if (camp149 != null) {
			return (float) camp149[1];
		}
		if (!getEntityWorld().isClient()) {
			return dataTracker.get(HORSE_DY);
		}
		return MathHelper.lerp(tickDelta, lastHorseDyClient, horseDyClient);
	}

	/** Client: the distance the body travelled (blocks, signed), at a frame: the wheels' turn. */
	public double travelled(float tickDelta) {
		return MathHelper.lerp(tickDelta, lastTravelledClient, travelledClient);
	}

	/** Client: the smoothed change of speed per tick (positive speeding up). */
	public double acceleration() {
		return accelClient;
	}

	/** The horse's origin in the body's local frame (x, y, z) at a frame. */
	public double[] horseLocal(float tickDelta) {
		double[] camp149 = bivouac149.horseLocal(this, tickDelta); // 1.49.0 (équipe B): unhitched, where the camp puts it
		if (camp149 != null) {
			return camp149;
		}
		double[] h = CaravanMotion.horseLocal(spec, articulation(tickDelta));
		return new double[] {h[0], horseDy(tickDelta), h[1]};
	}

	// ------------------------------------------------------------------ tick

	@Override
	public void tick() {
		long tickStart = System.nanoTime(); // 1.45.0: the server's cost of a caravan (CaravanCollisions.stats)
		float startYaw = getYaw();
		// 1.44.0: solid (CaravanCollisions): known to the movement hook, its pose before this tick (the roof's riders)
		CaravanCollisions.track(this);
		ShipPose solidBefore = pose();
		if (testRollTicks > 0 && motion != null && !getEntityWorld().isClient()) {
			testRollTicks--;
			motion.speed = testRollSpeed;
		}
		int side = getEntityWorld().isClient() ? 1 : 0;
		long t1 = System.nanoTime();
		super.tick();
		long t2 = System.nanoTime();
		CaravanCollisions.VANILLA_NANOS[side] += t2 - t1;
		if (getEntityWorld() instanceof ServerWorld sw) {
			serverTick(sw);
			long t3 = System.nanoTime();
			CaravanCollisions.MOTION_NANOS[side] += t3 - t2;
			if (!isRemoved()) {
				CaravanCollisions.afterServerTick(sw, this, solidBefore, pose());
			}
			CaravanCollisions.SHOVE_NANOS[side] += System.nanoTime() - t3;
		} else {
			clientTick();
		}
		yawDelta = (float) ShipPose.wrapDegrees(getYaw() - startYaw);
		CaravanCollisions.TICK_NANOS[side] += System.nanoTime() - tickStart;
		CaravanCollisions.TICKS[side]++;
	}

	private void serverTick(ServerWorld world) {
		if (!CaravanManager.isActive(this)) {
			// not its owner's caravan any more, or its owner is gone: it never stays alone
			dismissReason = "orpheline";
			discard();
			return;
		}
		ServerSettings settings = ConfigManager.server();
		if (motion == null || motionSettings != settings) {
			CaravanMotion m = new CaravanMotion(spec, settings.caravanes.motionParams());
			if (motion != null) {
				m.x = motion.x;
				m.y = motion.y;
				m.z = motion.z;
				m.yaw = motion.yaw;
				m.horseYaw = motion.horseYaw;
				m.speed = motion.speed;
			} else {
				m.place(getX(), getY(), getZ(), getYaw());
			}
			motion = m;
			motionSettings = settings;
			dataTracker.set(TOP_SPEED, (float) m.params().maxSpeed);
		}
		CaravanMotion m = motion;
		if (Math.abs(m.x - getX()) > 1e-3 || Math.abs(m.y - getY()) > 1e-3 || Math.abs(m.z - getZ()) > 1e-3) {
			// moved by someone else (/tp): the team starts again from there, at rest
			float art = (float) m.articulation();
			m.place(getX(), getY(), getZ(), getYaw());
			m.horseYaw = getYaw() + art;
		}
		CaravanMotion.Input input = CaravanMotion.Input.NONE;
		CaravanSettings cs = settings.caravanes;
		CaravanGears.Mode mode = cs.gearMode();
		CaravanTerrain terrain = new CaravanTerrain(world, this);
		terrain.tickMemo149(); // 1.49.0 (équipe O3): made for this tick only, the grounds already asked answered again
		// the ground under the wheels and the hooves: a road speeds the team up, sand and deep snow slow it down
		groundFactor = groundFactor(terrain, m, cs);
		float roadFactor = (float) groundFactor; // the driver's road sign: the ground alone
		groundFactor *= ground.before(terrain, m, cs, world.getTime()); // 1.46.0: slopes and fords
		m.terrainFactor = groundFactor;
		Entity driver = seatEntity[CaravanSpec.DRIVER] >= 0 ? world.getEntityById(seatEntity[CaravanSpec.DRIVER]) : null;
		boolean driven = driver instanceof ServerPlayerEntity player && player.getVehicle() == this;
		driven = driven && !bivouac149.cocherAtFire(this); // 1.49.0 (équipe B): the cocher by the camp's fire does not drive
		if (driven) {
			PlayerInput in = ((ServerPlayerEntity) driver).getPlayerInput();
			int steer = (in.right() ? 1 : 0) - (in.left() ? 1 : 0);
			boolean forwardPress = false, backPress = false, sprintPress = false;
			if (driver instanceof CaravanInputLatch latch) {
				forwardPress = latch.medievalships$takeForwardPress();
				backPress = latch.medievalships$takeBackPress();
				sprintPress = latch.medievalships$takeSprintPress();
			}
			if (mode == CaravanGears.Mode.PALIERS) {
				// a press goes up or down a step; the team keeps its pace without the key held
				gears.tick(in.forward(), in.backward(), forwardPress, backPress, m.speed);
				input = CaravanMotion.Input.toward(cs.stepSpeed(gears.gear()) * groundFactor, steer);
			} else {
				int throttle = (in.forward() ? 1 : 0) - (in.backward() ? 1 : 0);
				input = new CaravanMotion.Input(throttle, steer, true);
			}
			input = cargo.capDriving(world, driver, gears, mode, input, cs, groundFactor, steer, m.speed); // 1.47.0 B: beasts tied behind
			// 1.44.0: the horse following the road, the spurs
			input = followAndSpur(world, terrain, m, cs, input, steer, sprintPress);
		} else {
			idleDriving(m, cs);
		}
		input = callTick(world, m, cs, driven, input); // 1.44.0: the owner's whistle, the team comes to him
		input = route.tick(world, m, cs, driven, driver, input); // 1.47 A: the horse knows the way, "suis-moi"
		input = companionTick(world, m, cs, driven, driver, input); // 1.46.0: the companion horse (team A)
		input = bivouac149.tick(world, this, cs, driven, driver, input); // 1.49.0 (équipe B): the camp: the team does not move
		// 1.44.0: the driver whistles a tune or talks to his horse on the way (1.49.0 B: the cocher by the fire too)
		chatterTick(world, m, cs, driven || bivouac149.cocherAtFire(this), driver);
		life.tick(world, this, m, cs, driven, chatter); // 1.46.0: words in context, the weather on the body, the lanterns
		lanternLights1481.tick(world, this, cs, life.outsideLit()); // 1.48.1 (team F): the lanterns really light the ground
		journal147.tick(world, this, driven); // 1.47.0 (team C): the owner's travel journal and advancements
		m.tick(input, terrain);
		ground.after(m, cs); // 1.46.0: the grade learnt
		if (!driven) {
			gears.reset();
		} else if (mode == CaravanGears.Mode.MAINTENIR) {
			// the step shown follows the pace asked for, whatever the ground
			gears.follow(m.speed / Math.max(0.1, groundFactor), cs.slowSpeed, cs.mediumSpeed, m.params().maxSpeed);
		}
		if (bivouac149.active(this)) {
			gears.reset(); // 1.49.0 (équipe B): camping, the team keeps still: no step taken meanwhile
		}
		if (gears.changed()) {
			CaravanGears.Reaction r = driven
					? CaravanGears.reaction(gears.previous(), gears.gear(), m.speed, cs.slowSpeed, roomToRear(terrain, m))
					: CaravanGears.Reaction.NONE;
			dataTracker.set(GEAR, gears.gear());
			dataTracker.set(GEAR_TIME, world.getTime());
			dataTracker.set(REACTION, r.ordinal());
			gearChanges++;
		}
		setPosition(m.x, m.y, m.z);
		setYaw(m.yaw);
		dataTracker.set(BODY_YAW, m.yaw);
		dataTracker.set(HORSE_YAW, m.horseYaw);
		dataTracker.set(SPEED, (float) m.speed);
		dataTracker.set(HORSE_DY, Double.isNaN(m.horseGround) ? 0f : (float) MathHelper.clamp(m.horseGround - m.y, -2.0, 2.0));
		if (m.impact > 0.05f) {
			dataTracker.set(IMPACT, m.impact);
			dataTracker.set(IMPACT_TIME, world.getTime());
		}
		// the ground's roughness (paving, gravel, planks of a bridge...) and the jolts of the steps
		BlockState under = world.getBlockState(BlockPos.ofFloored(m.x, m.y - 0.2, m.z));
		BlockSoundGroup g = under.getSoundGroup();
		double base = g == BlockSoundGroup.GRAVEL ? 0.7 : g == BlockSoundGroup.STONE || g == BlockSoundGroup.DEEPSLATE || g == BlockSoundGroup.DEEPSLATE_BRICKS
				|| g == BlockSoundGroup.TUFF ? 0.55 : g == BlockSoundGroup.WOOD || g == BlockSoundGroup.NETHER_WOOD || g == BlockSoundGroup.BAMBOO_WOOD
				|| g == BlockSoundGroup.CHERRY_WOOD ? 0.45 : g == BlockSoundGroup.SAND ? 0.2 : 0.3;
		double jolt = Math.min(1.0, Math.abs(m.y - lastY) * 4.0);
		lastY = m.y;
		double moving = Math.min(1.0, Math.abs(m.speed) / Math.max(0.05, m.params().maxSpeed) * 2.0);
		rough += (float) ((Math.min(1.0, base * moving + jolt) - rough) * 0.15);
		if (Math.abs(rough - dataTracker.get(ROUGH)) > 0.04f) {
			dataTracker.set(ROUGH, rough);
		}
		dataTracker.set(TERRAIN, Math.round(roadFactor * 20) / 20f);
		syncGround(world); // 1.46.0
		dataTracker.set(TRUNK, cs.trunk);
		syncDriving();
		setBoundingBox(calculateBoundingBox());
		trunkTick(world);
		doorTick(world, m, cs);
		cargo.tick(world, m, cs, driven); // 1.47.0 B: beasts tied behind, creatures aboard, village life
	}

	/** The ground's multiplier of the speeds: the surfaces under the four wheels and under the horse ({@link CaravanRoads}). */
	private static double groundFactor(CaravanTerrain terrain, CaravanMotion m, CaravanSettings cs) {
		double[][] w = m.wheelPoints(), h = m.hoofPoints();
		CaravanRoads.Surface[] ws = new CaravanRoads.Surface[w.length], hs = new CaravanRoads.Surface[h.length];
		for (int i = 0; i < w.length; i++) {
			ws[i] = terrain.surface(w[i][0], m.y, w[i][1]);
		}
		double hy = Double.isNaN(m.horseGround) ? m.y : m.horseGround;
		for (int i = 0; i < h.length; i++) {
			hs[i] = terrain.surface(h[i][0], hy, h[i][1]);
		}
		return CaravanRoads.factor(ws, hs, cs.roadSpeed, cs.roughSpeed);
	}

	// ------------------------------------------------------------------ driving (1.44.0): the roads followed, the spurs

	/**
	 * Server, a driver aboard: the spurs at the gallop (Sprint), then the horse following the road while the driver holds
	 * neither left nor right; returns this tick's input with the road's steering and the burst's (or the refusal's, or the
	 * sharp turn's) speed.
	 */
	private CaravanMotion.Input followAndSpur(ServerWorld world, CaravanTerrain terrain, CaravanMotion m, CaravanSettings cs, CaravanMotion.Input input,
			int steer, boolean sprint) {
		spurs.configure(cs.spurs, bondSpurExtra(cs)); // 1.46.0: the bond's extra spur
		CaravanSpurs.Event e = spurs.tick(sprint, gears.gear() == CaravanGears.FAST, CaravanSpurs.ticks(cs.spurSeconds), bondRechargeTicks(cs));
		if (e != CaravanSpurs.Event.NONE) {
			dataTracker.set(SPUR_EVENT, e.ordinal());
			dataTracker.set(SPUR_TIME, world.getTime());
			hushChatter(CaravanChatter.QUIET_TICKS); // no tune nor words over a touch of the spurs
			if (e == CaravanSpurs.Event.SPUR) {
				spursUsed++;
			} else {
				spurRefusals++;
			}
		}
		double[] front = m.hoofPoints()[1];
		double hoofY = Double.isNaN(m.horseGround) ? m.y : m.horseGround;
		double turn = roadFollow.steer(cs.followRoads, steer, m.speed, m.steerRate(), terrain.roads(hoofY), front[0], front[1], m.horseYaw);
		if (roadFollow.following()) {
			followTicks++;
		}
		double factor = spurs.speedFactor(cs.spurBoost) * roadFollow.speedFactor();
		m.spurFactor = factor;
		CaravanMotion.Input out = Double.isNaN(input.target()) ? input : new CaravanMotion.Input(input.throttle(), input.steer(), true, input.target() * factor);
		return out.steering(turn);
	}

	/** Server, nobody driving: the road forgotten, no burst; the spurs keep coming back. */
	private void idleDriving(CaravanMotion m, CaravanSettings cs) {
		roadFollow.reset();
		spurs.configure(cs.spurs, bondSpurExtra(cs)); // 1.46.0: the bond's extra spur
		spurs.tick(false, false, CaravanSpurs.ticks(cs.spurSeconds), bondRechargeTicks(cs));
		m.spurFactor = 1;
	}

	/** Server: what the clients show of the driving (the HUD's road sign and spurs). */
	private void syncDriving() {
		dataTracker.set(FOLLOWING, roadFollow.following());
		dataTracker.set(SPURS, spurs.packed());
		dataTracker.set(SPUR_CHARGE, Math.round(spurs.charge() * 20) / 20f);
	}

	/** Does the horse follow the road by itself now (synced)? */
	public boolean followingRoad() {
		return dataTracker.get(FOLLOWING);
	}

	/** The spurs ready now (synced). */
	public int spursReady() {
		return CaravanSpurs.packedAvailable(dataTracker.get(SPURS));
	}

	/** The spurs there are (synced; 0: none on this server). */
	public int spursMax() {
		return CaravanSpurs.packedMax(dataTracker.get(SPURS));
	}

	/** How far the next spur has come back, 0..1 (synced, by twentieths). */
	public float spurCharge() {
		return dataTracker.get(SPUR_CHARGE);
	}

	/** The last touch of the spurs or refusal (synced). */
	public CaravanSpurs.Event spurEvent() {
		return CaravanSpurs.Event.of(dataTracker.get(SPUR_EVENT));
	}

	/** Ticks since the last touch of the spurs or refusal (with the frame's fraction); very large when none. */
	public double spurAge(float tickDelta) {
		long t = dataTracker.get(SPUR_TIME);
		return t < 0 ? 1e9 : Math.max(0, getEntityWorld().getTime() - t + tickDelta);
	}

	/** Client: how many fresh touches of the spurs (or refusals) this client has seen (each answered once). */
	public int spurSerial() {
		return spurSerial;
	}

	/**
	 * The driver's gesture at a frame (his arms and legs, and the reins drawn): the touch of the spurs while it lasts, if it
	 * is newer than the last change of step, else the change of step's ({@link CaravanDriverGesture}).
	 */
	public CaravanDriverGesture.Pose driverGesture(float tickDelta) {
		double spur = spurAge(tickDelta), step = reactionAge(tickDelta);
		double pet = petAge(tickDelta); // 1.46.0: the stroke on the neck, when it is the newest
		if (pet <= spur && pet <= step && pet / 20.0 <= CaravanDriverGesture.PET) {
			return CaravanDriverGesture.pet(pet / 20.0);
		}
		if (spur <= step && spur / 20.0 <= CaravanDriverGesture.SPUR) {
			return CaravanDriverGesture.spur(spur / 20.0);
		}
		return CaravanDriverGesture.at(reaction(), step / 20.0, gear());
	}

	/** Server: {touches of the spurs, refusals, spurs ready, ticks the horse followed a road, burst under way (1/0)} (the gametest). */
	public int[] drivingCounts() {
		return new int[] {spursUsed, spurRefusals, spurs.available(), followTicks, spurs.boosting() ? 1 : 0};
	}

	// ------------------------------------------------------------------ trunk and rear door (1.43.0)

	/** The rear of the body, at mid-height (the trunk's and the door's sounds; where the owner opens it from). */
	private double[] rear(double up) {
		double[] b = spec.bodyBounds();
		return pose().toWorld((b[0] + b[3]) / 2, up, b[2]);
	}

	private void playAtRear(ServerWorld world, SoundEvent sound, float volume, float pitch) {
		double[] r = rear(1.1);
		world.playSound(null, r[0], r[1], r[2], sound, SoundCategory.BLOCKS, volume, pitch);
	}

	/** Server: a player opened its trunk ({@link CaravanTrunk.View}). */
	void trunkOpened(ServerPlayerEntity player) {
		boolean first = trunkViewers.isEmpty();
		if (trunkViewers.add(player.getUuid())) {
			trunkOpenings++;
		}
		if (first && getEntityWorld() instanceof ServerWorld w) {
			playAtRear(w, SoundEvents.BLOCK_BARREL_OPEN, 0.7f, 0.95f + w.random.nextFloat() * 0.1f);
		}
	}

	/** Server: a player closed its trunk. */
	void trunkClosed(ServerPlayerEntity player) {
		if (trunkViewers.remove(player.getUuid()) && trunkViewers.isEmpty() && getEntityWorld() instanceof ServerWorld w) {
			playAtRear(w, SoundEvents.BLOCK_BARREL_CLOSE, 0.7f, 0.95f + w.random.nextFloat() * 0.1f);
		}
	}

	/** Server: the players who still have its trunk open (any other screen, gone: forgotten). */
	private void trunkTick(ServerWorld world) {
		if (trunkViewers.isEmpty()) {
			return;
		}
		boolean any = false;
		for (UUID id : List.copyOf(trunkViewers)) {
			ServerPlayerEntity p = world.getServer().getPlayerManager().getPlayer(id);
			if (p != null && p.currentScreenHandler instanceof CaravanTrunk.Handler h && h.caravan() == this) {
				any = true;
			} else {
				trunkViewers.remove(id);
			}
		}
		if (!any) {
			playAtRear(world, SoundEvents.BLOCK_BARREL_CLOSE, 0.7f, 1f);
		}
	}

	/** Server: closes the trunk's screens of everyone who has it open (it is going away). */
	private void closeTrunkScreens() {
		if (trunkViewers.isEmpty() || !(getEntityWorld() instanceof ServerWorld world)) {
			return;
		}
		for (UUID id : List.copyOf(trunkViewers)) {
			ServerPlayerEntity p = world.getServer().getPlayerManager().getPlayer(id);
			if (p != null && p.currentScreenHandler instanceof CaravanTrunk.Handler h && h.caravan() == this) {
				p.closeHandledScreen();
			}
		}
		trunkViewers.clear();
	}

	/** The inventory key aboard ({@link RideableInventory}, like a horse's): its owner's trunk. */
	@Override
	public void openInventory(PlayerEntity player) {
		if (player instanceof ServerPlayerEntity sp && sp.getVehicle() == this) {
			CaravanTrunk.open(this, sp);
		}
	}

	/** Server: the rear door, open or closed ({@link CaravanDoor#shouldOpen}), with the wooden door's sounds. */
	private void doorTick(ServerWorld world, CaravanMotion m, CaravanSettings cs) {
		long now = world.getTime();
		double ownerToRear = Double.NaN;
		ServerPlayerEntity op = owner == null ? null : world.getServer().getPlayerManager().getPlayer(owner);
		if (op != null && !op.hasVehicle() && op.isAlive() && !op.isSpectator() && op.getEntityWorld() == world && Math.abs(op.getY() - getY()) < 2.5) {
			double[] r = rear(0);
			ownerToRear = Math.hypot(op.getX() - r[0], op.getZ() - r[2]);
		}
		long since = boardingTick == Long.MIN_VALUE ? -1 : now - boardingTick;
		boolean open = CaravanDoor.shouldOpen(!trunkViewers.isEmpty(), since, cs.autoDoor, m.speed, ownerToRear);
		boolean leaves = !spec.doors().isEmpty();
		if (open != dataTracker.get(DOOR)) {
			dataTracker.set(DOOR, open);
			dataTracker.set(DOOR_TIME, now);
			doorSwings++;
			doorCloseSoundAt = -1;
			if (leaves) {
				if (open) {
					playAtRear(world, SoundEvents.BLOCK_WOODEN_DOOR_OPEN, 0.8f, 0.9f + world.random.nextFloat() * 0.1f);
				} else {
					doorCloseSoundAt = now + CaravanDoor.CLOSE_SOUND_TICKS;
				}
			}
		}
		if (doorCloseSoundAt >= 0 && now >= doorCloseSoundAt) {
			doorCloseSoundAt = -1;
			if (!dataTracker.get(DOOR)) {
				playAtRear(world, SoundEvents.BLOCK_WOODEN_DOOR_CLOSE, 0.8f, 0.9f + world.random.nextFloat() * 0.1f);
			}
		}
	}

	/** Is its rear door open (synced; the server's decision, before the clients' swing)? */
	public boolean doorOpen() {
		return dataTracker.get(DOOR);
	}

	/** How open its rear door is at a frame, 0..1 (client: with the swing's knock and rebound; server: 0 or 1). */
	public double doorOpenness(float tickDelta) {
		if (!getEntityWorld().isClient()) {
			return doorOpen() ? 1 : 0;
		}
		return doorSwing.openness((getEntityWorld().getTime() + tickDelta) / 20.0);
	}

	/** The trunk usable on this server (synced). */
	public boolean trunkEnabled() {
		return dataTracker.get(TRUNK);
	}

	/** The ground's multiplier of the speeds (synced, rounded to 0.05): above 1 on a road, below on slow ground. */
	public float groundSpeedFactor() {
		return dataTracker.get(TERRAIN);
	}

	// ------------------------------------------------------------------ 1.46.0: the ground (slopes, fords, arrows)

	/** 1.46.0: its slopes, fords and planted arrows ({@link CaravanGround}). */
	public CaravanGround ground() {
		return ground;
	}

	/** Server: what the clients show of the ground (the grade, the ford, the planted arrows). */
	private void syncGround(ServerWorld world) {
		float grade = Math.round(MathHelper.clamp(ground.grade(), -3, 3) * 50) / 50f;
		if (grade != dataTracker.get(SLOPE)) {
			dataTracker.set(SLOPE, grade);
		}
		float ford = Math.round(ground.fordShare() * 20) / 20f;
		if (ford != dataTracker.get(FORD)) {
			dataTracker.set(FORD, ford);
		}
		if (ground.fordShare() > 0 && (world.getTime() % 10 == 0 || dataTracker.get(FORD_TIME) < world.getTime() - 20)) {
			dataTracker.set(FORD_TIME, world.getTime());
		}
		String stuck = ground.arrowsTick(world);
		if (stuck != null) {
			dataTracker.set(STUCK, stuck);
		}
	}

	/** 1.46.0: the slope's grade under the team (synced, by fiftieths; positive uphill in its direction of travel). */
	public float slopeGrade() {
		return dataTracker.get(SLOPE);
	}

	/** 1.46.0: the share of the team in a ford (synced, 0..1). */
	public float fordShare() {
		return dataTracker.get(FORD);
	}

	/** 1.46.0: the world tick the team was last in a ford (synced, every half second in it; Long.MIN_VALUE: never). */
	public long fordTime() {
		return dataTracker.get(FORD_TIME);
	}

	/** 1.46.0: the arrows planted in its body (synced text, {@link fr.medievalships.core.caravan.CaravanArrows#decode}). */
	public String stuckArrows() {
		return dataTracker.get(STUCK);
	}

	/** Server: the players with its trunk open now. */
	public int trunkViewers() {
		return trunkViewers.size();
	}

	/** Server: how many times its trunk was opened and its door swung (the gametest). */
	public int[] trunkAndDoorCounts() {
		return new int[] {trunkOpenings, doorSwings};
	}

	/** Is there room above the horse's forehand for a short rear (a block and a half over its head)? */
	private static boolean roomToRear(CaravanTerrain terrain, CaravanMotion m) {
		double[] hw = m.horseWorld();
		double y = Double.isNaN(m.horseGround) ? m.y : m.horseGround;
		double fx = CaravanMotion.fx(m.horseYaw), fz = CaravanMotion.fz(m.horseYaw);
		double cx = hw[0] + fx * 0.6, cz = hw[1] + fz * 0.6;
		return !terrain.solid(cx - 0.6, y + CaravanMotion.HEAD_TOP - 0.2, cz - 0.6, cx + 0.6, y + CaravanMotion.HEAD_TOP + 1.3, cz + 0.6);
	}

	private void clientTick() {
		interpolator.tick();
		parseSeats();
		long gt = dataTracker.get(GEAR_TIME);
		if (gt != seenGearTime) {
			// a change of step: played once on this client, unless it is old news (the caravan just came in sight)
			boolean fresh = gt >= 0 && getEntityWorld().getTime() - gt <= FRESH_REACTION;
			seenGearTime = gt;
			if (fresh && reaction() != CaravanGears.Reaction.NONE) {
				reactionSerial++;
			}
		}
		long st = dataTracker.get(SPUR_TIME);
		if (st != seenSpurTime) {
			// 1.44.0: a touch of the spurs (or a refusal): answered once on this client, unless it is old news
			boolean fresh = st >= 0 && getEntityWorld().getTime() - st <= FRESH_REACTION;
			seenSpurTime = st;
			if (fresh && spurEvent() != CaravanSpurs.Event.NONE) {
				spurSerial++;
			}
		}
		careClientTick(); // 1.46.0
		bivouac149.clientTick(this); // 1.49.0 (équipe B): the unhitched horse, smoothed
		float target = dataTracker.get(BODY_YAW);
		float horse = dataTracker.get(HORSE_YAW);
		if (!clientStarted) {
			clientStarted = true;
			setYaw(target);
			lastYaw = target;
			horseYawClient = lastHorseYawClient = horse;
			horseDyClient = lastHorseDyClient = dataTracker.get(HORSE_DY);
		}
		float diff = (float) ShipPose.wrapDegrees(target - getYaw());
		setYaw(Math.abs(diff) > 45 ? target : getYaw() + diff * 0.5f);
		lastHorseYawClient = horseYawClient;
		float hd = (float) ShipPose.wrapDegrees(horse - horseYawClient);
		horseYawClient = Math.abs(hd) > 60 ? horse : horseYawClient + hd * 0.5f;
		lastHorseDyClient = horseDyClient;
		horseDyClient += (dataTracker.get(HORSE_DY) - horseDyClient) * 0.35f;
		float speed = dataTracker.get(SPEED);
		lastTravelledClient = travelledClient;
		travelledClient += speed;
		accelClient += ((speed - lastSpeedClient) - accelClient) * 0.2;
		lastSpeedClient = speed;
		float turn = -(float) ShipPose.wrapDegrees(getYaw() - lastYaw);
		turnClient += (turn - turnClient) * 0.25f;
		// the rear door: it swings from where it is at each change; shown as it is when the caravan just came in sight
		long dt = dataTracker.get(DOOR_TIME);
		boolean door = dataTracker.get(DOOR);
		if (dt != seenDoorTime || door != seenDoor) {
			long now = getEntityWorld().getTime();
			if (seenDoorTime == Long.MIN_VALUE || dt < 0 || now - dt > FRESH_DOOR) {
				doorSwing.snap(door);
			} else {
				doorSwing.set(door, now / 20.0);
			}
			seenDoorTime = dt;
			seenDoor = door;
		}
		setBoundingBox(calculateBoundingBox());
		Consumer<CaravanEntity> fx = clientTicker;
		if (fx != null) {
			fx.accept(this);
		}
	}

	// ------------------------------------------------------------------ steps (gears) and reactions

	/** The step now (synced): -1 backing up, 0 stop, 1 slow, 2 medium, 3 fast. */
	public int gear() {
		return dataTracker.get(GEAR);
	}

	/** The world tick of the last change of step (synced), -1 when none yet. */
	public long gearChangeTick() {
		return dataTracker.get(GEAR_TIME);
	}

	/** The reaction to the last change of step (synced). */
	public CaravanGears.Reaction reaction() {
		return CaravanGears.Reaction.of(dataTracker.get(REACTION));
	}

	/** Ticks since the last change of step (with the frame's fraction); very large when none. */
	public double reactionAge(float tickDelta) {
		long t = dataTracker.get(GEAR_TIME);
		return t < 0 ? 1e9 : Math.max(0, getEntityWorld().getTime() - t + tickDelta);
	}

	/** Client: how many fresh changes of step this client has seen (each one reacted to once). */
	public int reactionSerial() {
		return reactionSerial;
	}

	/** Server: how many changes of step were made (tests). */
	public int gearChanges() {
		return gearChanges;
	}

	// ------------------------------------------------------------------ bounding box

	/** The body's boxes and the horse, in one world box (picking, culling). */
	@Override
	protected Box calculateDefaultBoundingBox(Vec3d at) {
		if (spec == null || dataTracker == null) {
			return super.calculateDefaultBoundingBox(at); // during the entity's construction
		}
		ShipPose p = new ShipPose(at.x, at.y, at.z, getYaw());
		double minX = Double.MAX_VALUE, minY = Double.MAX_VALUE, minZ = Double.MAX_VALUE;
		double maxX = -Double.MAX_VALUE, maxY = -Double.MAX_VALUE, maxZ = -Double.MAX_VALUE;
		for (double[] b : spec.boxes()) {
			for (int i = 0; i < 4; i++) {
				double[] w = p.toWorld((i & 1) == 0 ? b[0] : b[3], 0, (i & 2) == 0 ? b[2] : b[5]);
				minX = Math.min(minX, w[0]);
				maxX = Math.max(maxX, w[0]);
				minZ = Math.min(minZ, w[2]);
				maxZ = Math.max(maxZ, w[2]);
			}
			minY = Math.min(minY, p.y() + b[1]);
			maxY = Math.max(maxY, p.y() + b[4]);
		}
		double art = ShipPose.wrapDegrees(dataTracker.get(HORSE_YAW) - getYaw());
		double[] hl = CaravanMotion.horseLocal(spec, art);
		double[] hw = p.toWorld(hl[0], 0, hl[1]);
		double r = 1.3;
		minX = Math.min(minX, hw[0] - r);
		maxX = Math.max(maxX, hw[0] + r);
		minZ = Math.min(minZ, hw[2] - r);
		maxZ = Math.max(maxZ, hw[2] + r);
		minY = Math.min(minY, p.y());
		maxY = Math.max(maxY, p.y() + CaravanMotion.HEAD_TOP);
		if (minX > maxX) {
			return super.calculateDefaultBoundingBox(at);
		}
		return new Box(minX, minY, minZ, maxX, maxY, maxZ);
	}

	// ------------------------------------------------------------------ seats and passengers

	private boolean[] occupied() {
		boolean[] o = new boolean[CaravanSpec.SEATS];
		for (int i = 0; i < o.length; i++) {
			o[i] = seatEntity[i] >= 0;
		}
		return o;
	}

	/** The seat of a passenger (-1 when it has none). */
	public int seatOf(Entity passenger) {
		if (getEntityWorld().isClient()) {
			parseSeats();
			return clientSeats.getOrDefault(passenger.getId(), -1);
		}
		for (int i = 0; i < seatEntity.length; i++) {
			if (seatEntity[i] == passenger.getId()) {
				return i;
			}
		}
		return -1;
	}

	/** Server: is this seat taken? */
	boolean seatTaken(int seat) {
		return seat >= 0 && seat < seatEntity.length && seatEntity[seat] >= 0;
	}

	/** Server: the seat a player would take now (-1: full). */
	int seatForBoarding(PlayerEntity player) {
		return CaravanSeating.seatFor(isOwner(player), occupied(), cargo.beastSeats()); // 1.47.0 B: the players first
	}

	/** The driver on the bench, or null. */
	@Nullable
	public Entity driver() {
		for (Entity p : getPassengerList()) {
			if (seatOf(p) == CaravanSpec.DRIVER) {
				return p;
			}
		}
		return null;
	}

	private void syncSeats() {
		StringBuilder sb = new StringBuilder();
		for (int i = 0; i < seatEntity.length; i++) {
			if (seatEntity[i] >= 0) {
				if (sb.length() > 0) {
					sb.append(',');
				}
				sb.append(seatEntity[i]).append(':').append(i);
			}
		}
		dataTracker.set(SEATS, sb.toString());
	}

	private void parseSeats() {
		String s = dataTracker.get(SEATS);
		if (s.equals(parsedSeats)) {
			return;
		}
		parsedSeats = s;
		clientSeats.clear();
		if (s.isEmpty()) {
			return;
		}
		for (String part : s.split(",")) {
			String[] kv = part.split(":");
			try {
				int id = Integer.parseInt(kv[0]), seat = Integer.parseInt(kv[1]);
				clientSeats.put(id, seat);
				lastSeat.put(id, seat);
			} catch (RuntimeException ignored) {
				// malformed entry: ignored
			}
		}
	}

	@Override
	protected boolean canAddPassenger(Entity passenger) {
		return getPassengerList().size() < CaravanSpec.SEATS && dismissReason == null && cargo.mayCarry(passenger); // 1.47.0 B: creatures inside
	}

	@Override
	protected void addPassenger(Entity passenger) {
		super.addPassenger(passenger);
		if (getEntityWorld().isClient()) {
			return;
		}
		if (passenger instanceof CaravanInputLatch latch) {
			// the presses made on foot before boarding do not set off the team
			latch.medievalships$takeForwardPress();
			latch.medievalships$takeBackPress();
			latch.medievalships$takeSprintPress();
		}
		int seat = pendingSeat;
		if (seat < 0 || seatEntity[seat] >= 0) {
			seat = CaravanSeating.seatFor(passenger instanceof PlayerEntity && isOwner(passenger), occupied());
		}
		if (seat < 0) {
			for (int i = CaravanSpec.SEATS - 1; i >= 0; i--) {
				if (seatEntity[i] < 0) {
					seat = i;
				}
			}
		}
		if (seat >= 0) {
			seatEntity[seat] = passenger.getId();
			lastSeat.put(passenger.getId(), seat);
			syncSeats();
			if (seat != CaravanSpec.DRIVER) {
				boardingTick = getEntityWorld().getTime(); // the rear door opens a moment for him
			}
			float yaw = getYaw() + spec.seat(seat).yaw();
			passenger.setYaw(yaw);
			passenger.setHeadYaw(yaw);
			if (passenger instanceof LivingEntity living) {
				living.setBodyYaw(yaw);
			}
			cargo.tookSeat(passenger); // 1.47.0 B: a dog, a cat sits
		}
	}

	@Override
	protected void removePassenger(Entity passenger) {
		super.removePassenger(passenger);
		if (getEntityWorld().isClient()) {
			return;
		}
		boolean changed = false;
		for (int i = 0; i < seatEntity.length; i++) {
			if (seatEntity[i] == passenger.getId()) {
				seatEntity[i] = -1;
				lastSeat.put(passenger.getId(), i);
				changed = true;
				if (i != CaravanSpec.DRIVER) {
					boardingTick = getEntityWorld().getTime();
				}
			}
		}
		if (changed) {
			syncSeats();
		}
		cargo.leftSeat(passenger); // 1.47.0 B: sitting again only if told to sit
	}

	private CaravanSpec.Seat seatFor(Entity passenger) {
		CaravanSpec.Seat camp149 = bivouac149.seatFor(this, passenger); // 1.49.0 (équipe B): the cocher's log by the fire
		if (camp149 != null) {
			return camp149;
		}
		int s = seatOf(passenger);
		if (s < 0) {
			s = lastSeat.getOrDefault(passenger.getId(), CaravanSpec.DRIVER);
		}
		return spec.seat(s);
	}

	@Override
	@Nullable
	public LivingEntity getControllingPassenger() {
		return null; // the movement is the server's; the driver only sends his keys
	}

	@Override
	protected Vec3d getPassengerAttachmentPos(Entity passenger, EntityDimensions dimensions, float scaleFactor) {
		CaravanSpec.Seat seat = seatFor(passenger);
		double[] d = pose().dirToWorld(seat.x(), seat.y() + CaravanCargo.seatLift(passenger, this), seat.z()); // 1.47.0 B: creatures sit lower or higher
		return new Vec3d(d[0], d[1], d[2]);
	}

	@Override
	protected void updatePassengerPosition(Entity passenger, PositionUpdater positionUpdater) {
		super.updatePassengerPosition(passenger, positionUpdater);
		if (yawDelta != 0) {
			passenger.setYaw(passenger.getYaw() + yawDelta);
			passenger.setHeadYaw(passenger.getHeadYaw() + yawDelta);
		}
		clampPassengerYaw(passenger);
	}

	@Override
	public void onPassengerLookAround(Entity passenger) {
		clampPassengerYaw(passenger);
	}

	/** The body faces the seat's way; the head turns at most 105 degrees from it (like in a boat). */
	private void clampPassengerYaw(Entity passenger) {
		float facing = getYaw() + seatFor(passenger).yaw();
		if (passenger instanceof LivingEntity living) {
			living.setBodyYaw(facing);
		}
		float f = (float) ShipPose.wrapDegrees(passenger.getYaw() - facing);
		float g = MathHelper.clamp(f, -105f, 105f);
		if (g != f) {
			passenger.lastYaw += g - f;
			passenger.setYaw(passenger.getYaw() + g - f);
			passenger.setHeadYaw(passenger.getYaw());
		}
	}

	@Override
	public Vec3d updatePassengerForDismount(LivingEntity passenger) {
		Vec3d camp149 = bivouac149.dismountFromFire(this, passenger); // 1.49.0 (équipe B): up from the log by the fire
		if (camp149 != null) {
			return camp149;
		}
		int seat = lastSeat.getOrDefault(passenger.getId(), Math.max(0, seatOf(passenger)));
		ShipPose p = pose();
		World world = getEntityWorld();
		for (double[] s : CaravanSeating.dismountSpots(spec, seat)) {
			double[] w = p.toWorld(s[0], 0, s[1]);
			Vec3d spot = Seats.standingSpot(world, passenger, w[0], getY() + 1.6, w[2], getYaw(), getY());
			if (spot != null && Math.abs(spot.y - getY()) < 2.5
					&& !fr.medievalships.core.caravan.CaravanHull.overlaps(solidBoxes(), spot.x, spot.y, spot.z, passenger.getWidth() / 2 + 0.05,
							passenger.getHeight())) {
				return spot; // 1.44.0: never in its body nor against its horse (they are solid)
			}
		}
		return super.updatePassengerForDismount(passenger);
	}

	/** Server: a player takes his seat (see {@link #interact}): true when seated. */
	boolean board(ServerPlayerEntity player, int seat) {
		cargo.makeRoom(seat); // 1.47.0 B: a creature on that seat steps down for him
		pendingSeat = seat;
		try {
			return player.startRiding(this);
		} finally {
			pendingSeat = -1;
		}
	}

	@Override
	public ActionResult interact(PlayerEntity player, Hand hand) {
		ActionResult wash149 = CaravanPatinaServer.interact(this, player, hand); // 1.49.0 (équipe A): le lavage (null : pas pour lui)
		if (wash149 != null) {
			return wash149;
		}
		ActionResult finery147 = CaravanFinery.interact(this, player, hand); // 1.47.0 (team C): dye, finery (null: not handled)
		if (finery147 != null) {
			return finery147;
		}
		ActionResult cargoClick = CaravanCargo.interact(this, player, hand); // 1.47.0 B: beasts tied, creatures boarding / stepping down
		if (cargoClick != null) {
			return cargoClick;
		}
		if (player.getVehicle() == this) {
			return ActionResult.PASS;
		}
		if (player.isSneaking()) {
			// Shift + right click: the trunk (with a summoning item in hand, the item dismisses the caravan as before)
			if (player.getStackInHand(hand).getItem() instanceof CaravanItem || hand != Hand.MAIN_HAND || player.hasVehicle()) {
				return ActionResult.PASS;
			}
			// 1.49.0 (équipe B): Shift + right click on the horse (empty hand), at a stop: the camp (the trunk elsewhere)
			if (!getEntityWorld().isClient() && player instanceof ServerPlayerEntity sp149 && looksAtHorse(sp149)) {
				ActionResult camp149 = bivouac149.gesture(this, sp149);
				if (camp149 != null) {
					return camp149;
				}
			}
			if (getEntityWorld().isClient()) {
				return trunkEnabled() ? ActionResult.SUCCESS : ActionResult.PASS;
			}
			if (!(player instanceof ServerPlayerEntity sp) || !CaravanTrunk.enabled()) {
				return ActionResult.PASS;
			}
			return CaravanTrunk.open(this, sp) ? ActionResult.SUCCESS : ActionResult.FAIL;
		}
		if (getEntityWorld().isClient()) {
			return ActionResult.SUCCESS;
		}
		if (!(player instanceof ServerPlayerEntity sp)) {
			return ActionResult.PASS;
		}
		if (sp.hasVehicle()) {
			sp.sendMessage(Text.literal("Descendez d'abord de votre monture ou de votre siège.").formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		ActionResult care = careInteract(sp, hand); // 1.46.0: a meal or a name for the horse
		if (care != null) {
			return care;
		}
		if (!CaravanManager.mayBoard(this, sp)) {
			sp.sendMessage(Text.literal("Vous n'êtes pas autorisé à monter dans la caravane de " + ownerName + ".").formatted(Formatting.RED), true);
			return ActionResult.FAIL;
		}
		ActionResult camp149 = bivouac149.interact(this, sp); // 1.49.0 (équipe B): at the camp, at night, lying down inside
		if (camp149 != null) {
			return camp149;
		}
		int seat = seatForBoarding(sp);
		if (seat < 0) {
			sp.sendMessage(Text.literal("La caravane est pleine.").formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		if (!board(sp, seat)) {
			return ActionResult.PASS;
		}
		CaravanManager.mounted(this, sp, seatOf(sp));
		return ActionResult.SUCCESS;
	}

	// ------------------------------------------------------------------ the whistle's call and the horse's coat (1.44.0)

	/** Server: the player it is coming to (his whistle), and the call under way; null: none. */
	@Nullable
	private UUID caller;
	@Nullable
	private CaravanCall call;
	/** Server: calls that arrived, that were blocked, and the last distance to the caller (the gametest). */
	private int callArrivals, callBlocks;
	private double callDistance = Double.NaN;
	/** The coat last parsed. */
	@Nullable
	private String parsedCoat;
	private HorseCoat.Choice coatChoice = HorseCoat.Choice.DEFAULT;

	/** The horizontal distance from its horse's chest to a player ({@link CaravanCall#distance}). */
	public double callDistance(Entity player) {
		double[] h = horseWorldXZ();
		return CaravanCall.distance(h[0], h[1], horseYaw(1f), player.getX(), player.getZ());
	}

	/** Its horse's origin in the world (x, z): the motion's on the server, from the synced articulation on a client. */
	public double[] horseWorldXZ() {
		if (bivouac149.horseOut(this)) {
			double[] hl149 = horseLocal(1f); // 1.49.0 (équipe B): unhitched, where it grazes
			double[] w149 = pose().toWorld(hl149[0], 0, hl149[2]);
			return new double[] {w149[0], w149[2]};
		}
		if (motion != null && !getEntityWorld().isClient()) {
			return motion.horseWorld();
		}
		double[] hl = horseLocal(1f);
		double[] w = pose().toWorld(hl[0], 0, hl[2]);
		return new double[] {w[0], w[2]};
	}

	/** Server: comes to this player (his whistle, {@link CaravanWhistle}); the next ticks steer it. */
	void startCall(ServerPlayerEntity player) {
		if (bivouac149.deferCall(this)) {
			return; // 1.49.0 (équipe B): camping: it comes once the camp is folded and the horse hitched
		}
		caller = player.getUuid();
		call = new CaravanCall();
	}

	/** Server: is it coming to its owner's whistle? */
	public boolean called() {
		return call != null;
	}

	/** Server: {calls arrived, calls blocked, last distance from the horse's chest to the caller} (the gametest). */
	public double[] callCounts() {
		return new double[] {callArrivals, callBlocks, callDistance};
	}

	private void endCall() {
		call = null;
		caller = null;
	}

	/**
	 * Server, each tick: the call's order for the team (a speed and a steering, like a driver's), or the driver's own input
	 * (a driver takes over: the call is dropped). Arrived: the horse neighs; blocked: its owner is told.
	 */
	private CaravanMotion.Input callTick(ServerWorld world, CaravanMotion m, CaravanSettings cs, boolean driven, CaravanMotion.Input input) {
		CaravanCall c = call;
		if (c == null) {
			return input;
		}
		if (driven) {
			endCall();
			return input;
		}
		ServerPlayerEntity p = caller == null ? null : world.getServer().getPlayerManager().getPlayer(caller);
		if (p == null || p.getEntityWorld() != world || !p.isAlive() || p.isSpectator()) {
			endCall();
			return input;
		}
		double[] h = m.horseWorld();
		CaravanCall.Order o = c.tick(h[0], h[1], m.horseYaw, p.getX(), p.getZ(), cs.mediumSpeed * groundFactor, cs.slowSpeed * groundFactor, m.blocked,
				cs.whistleRange + bondWhistleBonus()); // 1.46.0: heard farther with the bond
		callDistance = o.distance();
		switch (o.status()) {
			case GOING -> {
				return CaravanMotion.Input.toward(o.target(), o.steer());
			}
			case ARRIVED -> {
				callArrivals++;
				double hy = Double.isNaN(m.horseGround) ? m.y : m.horseGround;
				world.playSound(null, h[0] + CaravanMotion.fx(m.horseYaw) * 1.8, hy + 2.2, h[1] + CaravanMotion.fz(m.horseYaw) * 1.8,
						SoundEvents.ENTITY_HORSE_AMBIENT, SoundCategory.NEUTRAL, 1.0f, 0.95f + world.random.nextFloat() * 0.1f);
				endCall();
			}
			case BLOCKED -> {
				callBlocks++;
				CaravanWhistle.blocked(p);
				endCall();
			}
			case LOST -> {
				CaravanWhistle.tell(p, CaravanCall.Outcome.TOO_FAR);
				endCall();
			}
		}
		return input;
	}

	/** The coat its owner chose (synced; "" for its own). */
	public String coat() {
		return dataTracker.get(COAT);
	}

	/** The coat its owner chose, read (each caravan's own when none). */
	public HorseCoat.Choice coatChoice() {
		String s = dataTracker.get(COAT);
		if (!s.equals(parsedCoat)) {
			parsedCoat = s;
			coatChoice = HorseCoat.Choice.decode(s);
		}
		return coatChoice;
	}

	/** Server: shows another coat (its owner chose it, {@link CaravanCoats}). */
	void setCoat(HorseCoat.Choice choice) {
		dataTracker.set(COAT, choice == null ? "" : choice.encode());
	}

	// ------------------------------------------------------------------ the driver's tunes and words on the way (1.44.0)

	/** Server: when the driver whistles or talks ({@link CaravanChatter}), the changes of step last seen, a quiet time. */
	private final CaravanChatter chatter = new CaravanChatter();
	private int chatterGearSeen = -1;
	private int chatterQuiet;
	private int chatterLines;

	/**
	 * Server, each tick: a tune or words now and then on a trip; quiet a moment (and the line under way cut short) when
	 * he changes step, when his caravan answers a whistle, when he whistles himself.
	 */
	private void chatterTick(ServerWorld world, CaravanMotion m, CaravanSettings cs, boolean driven, @Nullable Entity driver) {
		airsTick1481(cs, driven); // 1.48.1 (team E): complete airs
		boolean busy = gearChanges != chatterGearSeen || call != null
				|| driver instanceof ServerPlayerEntity p && CaravanWhistle.whistledWithin(p, CaravanChatter.QUIET_TICKS);
		chatterGearSeen = gearChanges;
		if (busy) {
			hushChatter(CaravanChatter.QUIET_TICKS);
		}
		if (chatterQuiet > 0) {
			chatterQuiet--;
		}
		CaravanChatter.Line l = chatter.tick(driven, m.speed, chatterQuiet > 0, cs.driverWhistles, cs.driverTalks, cs.chatterMinSeconds,
				cs.chatterMaxSeconds, world.random::nextDouble);
		if (l != null) {
			sayLine(world, l);
		}
	}

	private void sayLine(ServerWorld world, CaravanChatter.Line l) {
		dataTracker.set(CHATTER, l.encode());
		dataTracker.set(CHATTER_TIME, world.getTime());
		chatterLines++;
	}

	/**
	 * Server: the driver is busy (a change of step, a spur, a whistle): no tune nor words for {@code ticks}, and the one
	 * under way stops at once for everybody.
	 */
	public void hushChatter(int ticks) {
		chatterQuiet = Math.max(chatterQuiet, ticks);
		if (chatter.hush() && getEntityWorld() instanceof ServerWorld world) {
			dataTracker.set(CHATTER, 0);
			dataTracker.set(CHATTER_TIME, world.getTime());
		}
	}

	/** Server: the driver whistles a tune or talks now ({@link CaravanChatter#TUNE} or {@link CaravanChatter#TALK}, index -1: drawn). */
	public CaravanChatter.Line forceChatter(int kind, int index) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		CaravanChatter.Line l = chatter.force(kind, index, cs.chatterMinSeconds, cs.chatterMaxSeconds, getEntityWorld().random::nextDouble);
		chatterQuiet = 0;
		if (getEntityWorld() instanceof ServerWorld world) {
			sayLine(world, l);
		}
		return l;
	}

	/** Server: tunes and words said so far (the gametest). */
	public int chatterLines() {
		return chatterLines;
	}

	/** The tune or words under way (synced; silence when none). */
	public CaravanChatter.Line chatterLine() {
		return CaravanChatter.Line.decode(dataTracker.get(CHATTER));
	}

	/** The world tick they started (synced), -1: never. */
	public long chatterStart() {
		return dataTracker.get(CHATTER_TIME);
	}

	// ------------------------------------------------------------------ 1.48.1: complete airs (team E)

	/**
	 * Server, each tick before the driver's lines: the airs' settings ({@code fullTunes}, the gap between two airs); the
	 * driver gone (he got down, nobody on the bench) or the airs turned off: the tune or the air under way stops for
	 * everybody (a short fade on the clients).
	 */
	private void airsTick1481(CaravanSettings cs, boolean driven) {
		chatter.airs(cs.fullTunes, cs.fullTuneGapSeconds);
		if ((!driven && chatter.whistling()) || (!cs.fullTunes && chatter.playingAir())) {
			hushChatter(0);
		}
	}

	/** Server: the driver whistles the complete air {@code index} now ({@link fr.medievalships.core.caravan.CaravanAirs}, -1: drawn). */
	public CaravanChatter.Line forceAir(int index) {
		return forceChatter(CaravanChatter.AIR, index);
	}

	/** Server: is an air under way (the gametest)? */
	public boolean airPlaying() {
		return chatter.playingAir();
	}

	/** The driver's line as synced ({@link CaravanChatter.Line#encode}; read without allocating by the render's gestures). */
	public int chatterCode() {
		return dataTracker.get(CHATTER);
	}

	// ------------------------------------------------------------------ life aboard and the weather (1.46.0, team C)

	/** Server: words in context, the weather on the body, the lanterns ({@link CaravanLife}). */
	private final CaravanLife life = new CaravanLife();

	/**
	 * Server: an event the driver reacts to ({@link CaravanChatter.Situation}): queued, said at the next free moment (false:
	 * its cooldown is not over, words in context are off, a more important one waits, or this is a client).
	 */
	public boolean situationEvent(CaravanChatter.Situation s) {
		return !getEntityWorld().isClient() && chatter.event(s);
	}

	/** Server: words in context now (phrase {@code n} of the situation, -1: drawn), as {@link #forceChatter}. */
	public CaravanChatter.Line forceSituation(CaravanChatter.Situation s, int n) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		CaravanChatter.Line l = chatter.forceSituation(s, n, cs.chatterMinSeconds, cs.chatterMaxSeconds, getEntityWorld().random::nextDouble);
		chatterQuiet = 0;
		if (getEntityWorld() instanceof ServerWorld world) {
			sayLine(world, l);
		}
		return l;
	}

	/** Server: the event waiting to be said (the gametest), null when none. */
	@Nullable
	public CaravanChatter.Situation pendingSituation() {
		return chatter.pending();
	}

	/** The weather on the body (synced, {@link fr.medievalships.core.caravan.CaravanWeather#pack}). */
	public int weatherPacked() {
		return dataTracker.get(WEATHER);
	}

	/** The lanterns (synced, {@link fr.medievalships.core.caravan.CaravanLanterns#pack}) and the world tick the outside ones changed (-1: old news). */
	public int lightsPacked() {
		return dataTracker.get(LIGHTS);
	}

	public long lightsTime() {
		return dataTracker.get(LIGHTS_TIME);
	}

	/** The horse's name the driver calls it by (synced, "" for none). */
	public String spokenName() {
		return dataTracker.get(SPOKEN_NAME);
	}

	/** Server: is somebody seated inside (seats 1 to 4)? */
	boolean seatedInside() {
		return CaravanLife.inside(occupied());
	}

	CaravanChatter chatterForLife() {
		return chatter;
	}

	void lifeWeather(int packed) {
		packed = patina149.pack(packed); // 1.49.0 (équipe A): la poussière dans l'octet libre, la boue de la patine
		if (dataTracker.get(WEATHER) != packed) {
			dataTracker.set(WEATHER, packed);
		}
	}

	void lifeLights(int packed, long time) {
		dataTracker.set(LIGHTS, packed);
		if (time != Long.MIN_VALUE) {
			dataTracker.set(LIGHTS_TIME, time);
		}
	}

	void lifeName(String name) {
		dataTracker.set(SPOKEN_NAME, name == null ? "" : name);
	}

	/** Server (gametest): the weather's levels (0..1), synced at once; {@code frozen}: no longer simulated until unfrozen. */
	public void testWeather(double snow, double wet, double mud, boolean frozen) {
		life.frozen = frozen;
		patina149.patina.mud = MathHelper.clamp(mud, 0, 1); // 1.49.0 (équipe A): la boue de la patine avec
		life.set(this, snow, wet, mud);
	}

	/** Server (gametest): the snow, wet and mud levels now. */
	public double[] testWeatherLevels() {
		return new double[] {life.weather.snow, life.weather.wet, life.weather.mud};
	}

	// ------------------------------------------------------------------ 1.49.0 (équipe A): la patine, la neige, la poussière

	/** Server: the mud and the dust on it, its owner's wash ({@link CaravanPatinaServer}); synced in {@code WEATHER}. */
	final CaravanPatinaServer patina149 = new CaravanPatinaServer();

	/** Server: the weather on the body (its snow, saved with the patina). */
	fr.medievalships.core.caravan.CaravanWeather weather149() {
		return life.weather;
	}

	/**
	 * Server (gametest): the lanterns looked at again now ({@code fresh}: as if the caravan had just come, no lighting played);
	 * {@code inside}: somebody counted as seated inside (null: the real seats).
	 */
	public void testLights(boolean fresh, @Nullable Boolean inside) {
		life.testInside = inside;
		if (getEntityWorld() instanceof ServerWorld world) {
			life.relight(world, this, ConfigManager.server().caravanes, fresh);
		}
	}

	// ------------------------------------------------------------------ 1.48.1 (team F): the lanterns really light the ground

	/** Server: its invisible light blocks while its outside lanterns are lit ({@link CaravanLanternLights}). */
	private final CaravanLanternLights lanternLights1481 = new CaravanLanternLights();

	/** Server (gametest): the cells of its light blocks now, empty when none. */
	public List<BlockPos> testLanternLightCells() {
		return lanternLights1481.cellsLit();
	}

	/** Server (gametest): its light blocks' level, and how many it set and took back since it came. */
	public int[] testLanternLightCounts() {
		return new int[] {lanternLights1481.level(), lanternLights1481.placed, lanternLights1481.taken};
	}

	/** Server (gametest): a light block left at {@code pos} as by a crash (saved, held by no caravan): false if the cell is not air. */
	public static boolean testOrphanLight(ServerWorld world, BlockPos pos, int level) {
		return CaravanLanternLights.testOrphan(world, pos, level);
	}

	/** Server (gametest): the light blocks saved (held or not), and those taken back by the cleanup since the start. */
	public static int[] testLightLedger(net.minecraft.server.MinecraftServer server) {
		return new int[] {CaravanLanternLights.saved(server), CaravanLanternLights.cleaned};
	}

	// ------------------------------------------------------------------ PilotedVehicle

	@Override
	public VehicleDimensions vehicleDimensions() {
		double[] d = spec.dimensions();
		return new VehicleDimensions(d[0], d[1], d[2]);
	}

	/** Its pilot camera: from a driver's angle, the caravan close and the road ahead over its roof ({@link CaravanCamera}). */
	private CaravanCamera.Placement cameraPlacement() {
		CaravanCamera.Placement p = cameraPlacement;
		if (p == null) {
			p = cameraPlacement = CaravanCamera.of(spec);
		}
		return p;
	}

	@Override
	public Vec3d cameraFocus(float tickDelta) {
		CaravanCamera.Placement p = cameraPlacement();
		return localToWorld(new Vec3d(p.focusX(), p.focusY(), p.focusZ()), tickDelta);
	}

	@Override
	@Nullable
	public VehicleFraming.Framing cameraFraming(double fovDeg, double aspect, double distanceScale, double heightScale) {
		return CaravanCamera.framing(cameraPlacement(), fovDeg, aspect, distanceScale, heightScale);
	}

	@Override
	public float headingYaw(float tickDelta) {
		return getLerpedYaw(tickDelta);
	}

	@Override
	public boolean isDriver(Entity entity) {
		return entity != null && entity.getVehicle() == this && seatOf(entity) == CaravanSpec.DRIVER
				&& !bivouac149.cocherAtFire(this); // 1.49.0 (équipe B): by the camp's fire he does not drive
	}

	@Override
	public double forwardSpeed() {
		return dataTracker.get(SPEED);
	}

	@Override
	public double topSpeed() {
		return Math.max(0.01, dataTracker.get(TOP_SPEED));
	}

	@Override
	public float turnRate() {
		return turnClient;
	}

	@Override
	@Nullable
	public String soundProfile() {
		return spec.soundProfile();
	}

	@Override
	@Nullable
	public Vec3d soundAnchor(String name) {
		if (name == null) {
			return null;
		}
		switch (name) {
			case "horse", "hooves" -> {
				// they follow the horse (its place in the shafts, its ground)
				double[] h = horseLocal(1f);
				double[] a = spec.soundAnchors().get(name);
				double y = name.equals("hooves") ? 0.1 : a != null ? a[1] : 1.6;
				return new Vec3d(h[0], h[1] + y, h[2]);
			}
			case "hull" -> {
				double[] a = spec.soundAnchors().get("hull");
				if (a == null) {
					a = anchor("body");
				}
				return a == null ? null : new Vec3d(a[0], a[1], a[2]);
			}
			default -> {
				double[] a = anchor(name);
				return a == null ? null : new Vec3d(a[0], a[1], a[2]);
			}
		}
	}

	/** A sound anchor of the descriptor, else the provisional descriptor's (wheels, body, roof, luggage...), else null. */
	@Nullable
	private double[] anchor(String name) {
		double[] a = spec.soundAnchors().get(name);
		return a != null ? a : PROVISIONAL.computeIfAbsent(caravanType, CaravanSpec::fallback).soundAnchors().get(name);
	}

	@Override
	public Vec3d localToWorld(Vec3d local, float tickDelta) {
		double[] w = pose(tickDelta).toWorld(local.x, local.y, local.z);
		return new Vec3d(w[0], w[1], w[2]);
	}

	@Override
	public float roughness() {
		return dataTracker.get(ROUGH);
	}

	@Override
	public float[] lastImpact() {
		long t = dataTracker.get(IMPACT_TIME);
		return t < 0 ? new float[] {0f, -1f} : new float[] {dataTracker.get(IMPACT), (float) t};
	}

	@Override
	public boolean onLand() {
		return true;
	}

	// ------------------------------------------------------------------ solid (1.44.0)

	/** Test hook (the gametest): ticks left during which the team rolls at {@link #testRollSpeed} without a driver. */
	private int testRollTicks;
	private double testRollSpeed;
	/** The solid boxes of the last pose asked for, and that pose (body x, y, z, yaw, articulation, horse's ground). */
	@Nullable
	private List<fr.medievalships.core.caravan.CaravanHull.OBox> solidCache;
	private final double[] solidKey = new double[6];

	/**
	 * 1.44.0: its solid boxes now ({@link fr.medievalships.core.caravan.CaravanHull}): the descriptor's boxes of its body and
	 * the horse's body and head, at their place this tick (server: the motion's; client: the interpolated entity). Made once
	 * per pose: every entity moving near it asks for them.
	 */
	public List<fr.medievalships.core.caravan.CaravanHull.OBox> solidBoxes() {
		if (bivouac149.horseOut(this)) {
			return campBoxes149(); // 1.49.0 (équipe B): unhitched, the horse is solid where it grazes
		}
		double art = articulation(1f), dy = horseDy(1f);
		double[] k = solidKey;
		List<fr.medievalships.core.caravan.CaravanHull.OBox> c = solidCache;
		boolean kind = c instanceof fr.medievalships.core.caravan.CaravanHull.Solid; // 1.45.0: the measure switches the cache
		if (c == null || kind != fr.medievalships.core.caravan.CaravanHull.cached || k[0] != getX() || k[1] != getY() || k[2] != getZ() || k[3] != getYaw()
				|| k[4] != art || k[5] != dy) {
			k[0] = getX();
			k[1] = getY();
			k[2] = getZ();
			k[3] = getYaw();
			k[4] = art;
			k[5] = dy;
			c = solidCache = fr.medievalships.core.caravan.CaravanHull.boxes(spec, pose(), art, dy, true);
		}
		return c;
	}

	/** Test hook (the gametest): the team rolls at this speed (blocks per tick) for so many ticks, without a driver. */
	public void testRoll(double speed, int ticks) {
		testRollSpeed = speed;
		testRollTicks = Math.max(0, ticks);
	}

	// ------------------------------------------------------------------ the companion horse (1.46.0, team A)

	/** Server: its fears, and the last stroke, meal, refusal of the spurs and greeting (world ticks). */
	private final fr.medievalships.core.caravan.HorseFear fear = new fr.medievalships.core.caravan.HorseFear();
	private long lastPet = Long.MIN_VALUE, lastMeal = Long.MIN_VALUE, lastRefusal = -1, lastGreet = Long.MIN_VALUE;
	/** Server: the road driven together not counted yet (blocks); its owner was near last time (the greeting). */
	private double bondRoad;
	private boolean ownerNear = true;
	/** Server: what the horse looks at (an entity id, -1: none) and for how many more ticks. */
	private int lookTarget = -1, lookTicks;
	/** Server: the monsters near it (reused each check). */
	private final int[] fearIds = new int[16];
	private final double[] fearDistances = new double[16];
	/** Server: meals, strokes, frights, shyings, greetings, calming strokes (the gametest). */
	private int careMeals, carePets, careSpooks, careShies, careGreets, careCalms;
	/** Client: the care and the heart last seen, and how many fresh ones (each played once). */
	private long seenCareTime = Long.MIN_VALUE, seenBondTime = Long.MIN_VALUE;
	private int careSerial, bondSerial;
	/** Client: the last care and heart serials the client's effects played (their bookkeeping). */
	public int heardCareSerial, heardBondSerial;
	/** The greeting: its owner comes nearer than this after being farther than that (blocks), once a minute at most. */
	private static final int GREET_NEAR = 6, GREET_FAR = 12, GREET_COOLDOWN = 1200;
	/** How long it keeps looking at a monster, at its owner (ticks). */
	private static final int LOOK_SPOOK = 36, LOOK_GREET = 48;

	/** Server: the bond's level and the horse's name from its owner's saved data, synced. */
	void refreshBond() {
		if (owner == null || !(getEntityWorld() instanceof ServerWorld sw)) {
			return;
		}
		CaravanData d = CaravanData.get(sw.getServer());
		fr.medievalships.core.caravan.HorseBond b = d.bond(owner);
		double[] t = ConfigManager.server().caravanes.bondHearts;
		// the fill kept under a whole heart: the float synced never rounds up to the next one
		double level = b.hearts() + (b.hearts() >= fr.medievalships.core.caravan.HorseBond.MAX_HEARTS ? 0 : Math.min(0.995, b.progress(t)));
		dataTracker.set(BOND, (float) level);
		dataTracker.set(HORSE_NAME, d.horseName(owner));
	}

	/** Server: a heart filled (the HUD's flash, synced). */
	void heartGained() {
		if (getEntityWorld() instanceof ServerWorld sw) {
			dataTracker.set(BOND_TIME, sw.getTime());
		}
	}

	/** The bond's hearts (0..5, synced). */
	public int bondHearts() {
		return Math.max(0, Math.min(fr.medievalships.core.caravan.HorseBond.MAX_HEARTS, (int) Math.floor(dataTracker.get(BOND) + 1e-4)));
	}

	/** The bond's hearts and the next one's fill (2.4: two hearts, the third 40 % full; synced). */
	public float bondLevel() {
		return dataTracker.get(BOND);
	}

	/** The horse's name ("" for none; synced). */
	public String horseName() {
		return dataTracker.get(HORSE_NAME);
	}

	/** Ticks since the last heart filled (with the frame's fraction); very large when none. */
	public double heartAge(float tickDelta) {
		long t = dataTracker.get(BOND_TIME);
		return t < 0 ? 1e9 : Math.max(0, getEntityWorld().getTime() - t + tickDelta);
	}

	/** What the horse did last ({@link fr.medievalships.core.caravan.HorseGait#CARE_EAT}...; synced). */
	public int careKind() {
		return dataTracker.get(CARE) & 15;
	}

	/** What it ate last (synced), null when its last care was not a meal. */
	@Nullable
	public fr.medievalships.core.caravan.HorseCare.Food careFood() {
		return fr.medievalships.core.caravan.HorseCare.Food.byOrdinal((dataTracker.get(CARE) >> 4) - 1);
	}

	/** Where it looks (degrees, positive to its left; NaN: straight on; synced). */
	public float careLook() {
		return dataTracker.get(CARE_LOOK);
	}

	/** Ticks since its last care (with the frame's fraction); very large when none. */
	public double careAge(float tickDelta) {
		long t = dataTracker.get(CARE_TIME);
		return t < 0 ? 1e9 : Math.max(0, getEntityWorld().getTime() - t + tickDelta);
	}

	/** Ticks since the driver's last stroke on the neck (his gesture); very large when none. */
	public double petAge(float tickDelta) {
		return careKind() == fr.medievalships.core.caravan.HorseGait.CARE_PET ? careAge(tickDelta) : 1e9;
	}

	/** Client: how many fresh cares (meals, strokes, frights, greetings) and hearts filled this client has seen. */
	public int careSerial() {
		return careSerial;
	}

	public int bondSerial() {
		return bondSerial;
	}

	/** The bonus spur of a golden meal (synced, 0 or 1). */
	public int spursBonus() {
		return CaravanSpurs.packedBonus(dataTracker.get(SPURS));
	}

	/** The spurs the bond adds (3 hearts). */
	private int bondSpurExtra(CaravanSettings cs) {
		return fr.medievalships.core.caravan.HorseBond.spurBonus(bondHearts(), cs.bondSpurBonus);
	}

	/** A spur's recharge (ticks), shorter with the bond (4 hearts). */
	private int bondRechargeTicks(CaravanSettings cs) {
		return CaravanSpurs.ticks(cs.spurRecharge * fr.medievalships.core.caravan.HorseBond.rechargeFactor(bondHearts(), cs.bondRechargeCut));
	}

	/** The whistle's extra range the bond gives (2 hearts), blocks. */
	public double bondWhistleBonus() {
		return fr.medievalships.core.caravan.HorseBond.whistleBonus(bondHearts(), ConfigManager.server().caravanes.bondWhistleBonus);
	}

	/** Server: {meals, strokes, frights by a monster, shyings, greetings, calming strokes} (the gametest). */
	public int[] companionCounts() {
		return new int[] {careMeals, carePets, careSpooks, careShies, careGreets, careCalms};
	}

	/** Server: the horse does something everybody sees (synced: the clients play it once). */
	private void care(ServerWorld world, int kind, double look, int food) {
		dataTracker.set(CARE, (kind & 15) | (food + 1) << 4);
		dataTracker.set(CARE_LOOK, Double.isFinite(look) ? (float) look : Float.NaN);
		dataTracker.set(CARE_TIME, world.getTime());
	}

	/** Where a point is seen from the horse (degrees, positive to its left). */
	private static double lookFrom(CaravanMotion m, double x, double z) {
		double[] h = m.horseWorld();
		return fr.medievalships.core.caravan.HorseFear.lookYaw(h[0], h[1], m.horseYaw, x, z);
	}

	/**
	 * Server, each tick: the road driven together (the owner on the bench), the monsters at night, the owner coming near
	 * (five hearts), the head turned to what it looks at, the shying's slowdown (this tick's input, slowed).
	 */
	private CaravanMotion.Input companionTick(ServerWorld world, CaravanMotion m, CaravanSettings cs, boolean driven, @Nullable Entity driver,
			CaravanMotion.Input input) {
		long now = world.getTime();
		if (spurs.last() == CaravanSpurs.Event.REFUSE) {
			lastRefusal = now;
		}
		fear.tick();
		UUID o = owner;
		if (o != null) {
			if (driven && driver != null && o.equals(driver.getUuid())) {
				bondRoad += Math.abs(m.speed);
			}
			if (bondRoad >= 1 && (now % 20 == 0 || bondRoad >= 40)) {
				double road = bondRoad;
				bondRoad = 0;
				CaravanBond.gain(world.getServer(), o, road * cs.bondPerBlock, CaravanBond.Reason.ROAD);
			} else if (now % 100 == 0) {
				refreshBond(); // the thresholds may have changed
			}
			if (now % 10 == 0) {
				monsters(world, m, cs, now);
			} else if (now % 10 == 5) {
				greeting(world, m, cs, now, o);
			}
		}
		if (lookTicks > 0) {
			lookTicks--;
			if (lookTicks % 4 == 0 && lookTarget >= 0) {
				Entity t = world.getEntityById(lookTarget);
				if (t != null) {
					dataTracker.set(CARE_LOOK, (float) lookFrom(m, t.getX(), t.getZ()));
				}
			}
		}
		if (fear.shying()) {
			// a brief slowdown, never a stop; the steering untouched
			double k = fear.speedFactor();
			m.spurFactor *= k;
			if (Double.isFinite(input.target())) {
				input = new CaravanMotion.Input(input.throttle(), input.steer(), input.driver(), input.target() * k, input.fine());
			}
		}
		return input;
	}

	/** Server, twice a second at night: a monster near the moving team scares the horse (once each). */
	private void monsters(ServerWorld world, CaravanMotion m, CaravanSettings cs, long now) {
		if (!cs.horseFear || Math.abs(m.speed) < fr.medievalships.core.caravan.HorseFear.MOVING
				|| fr.medievalships.core.GhostShips.night(world.getTimeOfDay()) <= 0.5) {
			return;
		}
		double r = cs.fearRange;
		double[] h = m.horseWorld();
		int n = 0;
		for (Entity e : world.getOtherEntities(this, getBoundingBox().expand(r, 3, r), e -> e instanceof net.minecraft.entity.mob.Monster && e.isAlive())) {
			if (n >= fearIds.length) {
				break;
			}
			fearIds[n] = e.getId();
			fearDistances[n] = Math.min(Math.hypot(e.getX() - h[0], e.getZ() - h[1]), Math.hypot(e.getX() - getX(), e.getZ() - getZ()));
			n++;
		}
		int id = fear.monster(now, true, true, m.speed, fearIds, fearDistances, n, r);
		Entity mon = id >= 0 ? world.getEntityById(id) : null;
		if (mon != null) {
			spook(world, m, CaravanBond.Fright.MONSTER, mon, mon.getX(), mon.getY(), mon.getZ());
		}
	}

	/** Server: an explosion near by (its hook {@link #isImmuneToExplosion}): the horse shies. Wind charges do not count. */
	private void explosionNear(ServerWorld world, Explosion explosion) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		CaravanMotion m = motion;
		if (!cs.horseFear || m == null || isRemoved()) {
			return;
		}
		Entity src = explosion.getEntity();
		if (src != null && net.minecraft.registry.Registries.ENTITY_TYPE.getId(src.getType()).getPath().contains("wind_charge")) {
			return;
		}
		Vec3d p = explosion.getPosition();
		double[] h = m.horseWorld();
		double d = Math.min(Math.hypot(p.x - h[0], p.z - h[1]), Math.hypot(p.x - getX(), p.z - getZ()));
		if (fear.blast(world.getTime(), true, d, cs.fearRange)) {
			spook(world, m, CaravanBond.Fright.EXPLOSION, null, p.x, p.y, p.z);
		}
	}

	private void spook(ServerWorld world, CaravanMotion m, CaravanBond.Fright fright, @Nullable Entity cause, double x, double y, double z) {
		boolean monster = fright == CaravanBond.Fright.MONSTER;
		care(world, monster ? fr.medievalships.core.caravan.HorseGait.CARE_SPOOK : fr.medievalships.core.caravan.HorseGait.CARE_SHY, lookFrom(m, x, z), -1);
		lookTarget = cause == null ? -1 : cause.getId();
		lookTicks = cause == null ? 0 : LOOK_SPOOK;
		if (monster) {
			careSpooks++;
		} else {
			careShies++;
		}
		CaravanBond.SPOOKED.invoker().onSpooked(this, fright, cause, x, y, z);
	}

	/** Server, twice a second: five hearts, its owner comes near on foot after being away: it greets him. */
	private void greeting(ServerWorld world, CaravanMotion m, CaravanSettings cs, long now, UUID o) {
		ServerPlayerEntity p = world.getServer().getPlayerManager().getPlayer(o);
		if (!fr.medievalships.core.caravan.HorseBond.greets(bondHearts(), cs.bondGreeting) || p == null || p.getEntityWorld() != world || p.isSpectator()
				|| p.getVehicle() == this) {
			ownerNear = true;
			return;
		}
		double[] h = m.horseWorld();
		double d = Math.hypot(p.getX() - h[0], p.getZ() - h[1]);
		if (d > GREET_FAR) {
			ownerNear = false;
		} else if (d <= GREET_NEAR && !ownerNear) {
			ownerNear = true;
			if (fr.medievalships.core.caravan.HorseCare.ready(now, lastGreet, GREET_COOLDOWN) && Math.abs(m.speed) < 0.05) {
				lastGreet = now;
				care(world, fr.medievalships.core.caravan.HorseGait.CARE_GREET, lookFrom(m, p.getX(), p.getZ()), -1);
				lookTarget = p.getId();
				lookTicks = LOOK_GREET;
				careGreets++;
				CaravanBond.GREETED.invoker().onGreeted(this, p);
			}
		}
	}

	/** Server: the driver strokes its neck ({@link CaravanBond#pet}); false when too soon after the last one. */
	boolean pet(ServerPlayerEntity player) {
		if (!(getEntityWorld() instanceof ServerWorld world)) {
			return false;
		}
		CaravanSettings cs = ConfigManager.server().caravanes;
		long now = world.getTime();
		if (!fr.medievalships.core.caravan.HorseCare.ready(now, lastPet, fr.medievalships.core.caravan.HorseCare.ticks(cs.petCooldownSeconds))) {
			return false;
		}
		lastPet = now;
		boolean calmed = fr.medievalships.core.caravan.HorseCare.calms(now, lastRefusal);
		if (calmed) {
			// right after a refusal: calmed, the next spur comes back twice as fast
			spurs.hasten();
			lastRefusal = -1;
			careCalms++;
		}
		care(world, fr.medievalships.core.caravan.HorseGait.CARE_PET, Double.NaN, -1);
		carePets++;
		if (owner != null && owner.equals(player.getUuid())) {
			CaravanBond.gain(world.getServer(), owner, cs.bondPerPet, CaravanBond.Reason.PET);
		}
		CaravanBond.PETTED.invoker().onPetted(this, player, calmed);
		return true;
	}

	/** Does this player look at the horse (rather than at the body), within reach? */
	private boolean looksAtHorse(ServerPlayerEntity sp) {
		Vec3d eye = sp.getEyePos(), dir = sp.getRotationVector();
		return fr.medievalships.core.caravan.HorseCare.looksAtHorse(solidBoxes(), eye.x, eye.y, eye.z, dir.x, dir.y, dir.z,
				fr.medievalships.core.caravan.HorseCare.REACH);
	}

	/**
	 * Server, a right click on foot: with one of the horse's foods (a meal) or a name tag (its name) in hand, on the horse;
	 * null for anything else (boarding as before).
	 */
	@Nullable
	private ActionResult careInteract(ServerPlayerEntity sp, Hand hand) {
		ItemStack stack = sp.getStackInHand(hand);
		fr.medievalships.core.caravan.HorseCare.Food food = CaravanBond.food(stack);
		boolean tag = stack.isOf(net.minecraft.item.Items.NAME_TAG);
		if (food == null && !tag || !looksAtHorse(sp)) {
			return null;
		}
		ServerWorld world = sp.getEntityWorld();
		return food != null ? feed(world, sp, stack, food) : nameWith(world, sp, stack);
	}

	/** The horse's name for a message ("Le cheval" when it has none). */
	private String horseLabel() {
		String n = horseName();
		return n.isEmpty() ? "Le cheval" : n;
	}

	private ActionResult feed(ServerWorld world, ServerPlayerEntity sp, ItemStack stack, fr.medievalships.core.caravan.HorseCare.Food food) {
		boolean own = owner != null && owner.equals(sp.getUuid());
		if (!own && !CaravanManager.mayBoard(this, sp)) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.cheval.pas_a_vous", "Ce cheval n'est pas le vôtre.").formatted(Formatting.RED),
					true);
			return ActionResult.FAIL;
		}
		CaravanSettings cs = ConfigManager.server().caravanes;
		long now = world.getTime();
		if (!fr.medievalships.core.caravan.HorseCare.ready(now, lastMeal, fr.medievalships.core.caravan.HorseCare.ticks(cs.mealCooldownSeconds))) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.cheval.repu", "%s n'a plus faim pour l'instant.", horseLabel())
					.formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		lastMeal = now;
		int back = fr.medievalships.core.caravan.HorseCare.feed(spurs, food);
		syncDriving();
		stack.decrementUnlessCreative(1, sp);
		care(world, fr.medievalships.core.caravan.HorseGait.CARE_EAT, Double.NaN, food.ordinal());
		careMeals++;
		CaravanBond.meals++;
		if (own) {
			CaravanBond.gain(world.getServer(), owner, cs.bondPerMeal * food.bond, CaravanBond.Reason.MEAL);
		}
		CaravanBond.FED.invoker().onFed(this, sp, food, back);
		return ActionResult.SUCCESS;
	}

	/** A name tag on the horse: its owner names it (the tag used up); null for a tag without a name (boarding as before). */
	@Nullable
	private ActionResult nameWith(ServerWorld world, ServerPlayerEntity sp, ItemStack stack) {
		Text custom = stack.get(net.minecraft.component.DataComponentTypes.CUSTOM_NAME);
		String n = custom == null ? "" : fr.medievalships.core.caravan.HorseCare.cleanName(custom.getString());
		if (n.isEmpty()) {
			return null;
		}
		if (owner == null || !owner.equals(sp.getUuid())) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.cheval.nom_proprietaire", "Seul son propriétaire peut nommer ce cheval.")
					.formatted(Formatting.RED), true);
			return ActionResult.FAIL;
		}
		if (!CaravanBond.setName(world.getServer(), owner, n)) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.cheval.nom_deja", "Votre cheval s'appelle déjà %s.", n)
					.formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		stack.decrementUnlessCreative(1, sp);
		sp.sendMessage(Text.translatableWithFallback("medievalships.caravane.cheval.nomme", "Votre cheval s'appelle désormais %s.", n)
				.formatted(Formatting.GREEN), true);
		return ActionResult.SUCCESS;
	}

	/** Client, each tick: a fresh care (a meal, a stroke, a fright, a greeting) or a heart filled, each played once. */
	private void careClientTick() {
		long now = getEntityWorld().getTime();
		long ct = dataTracker.get(CARE_TIME);
		if (ct != seenCareTime) {
			boolean fresh = ct >= 0 && now - ct <= FRESH_REACTION;
			seenCareTime = ct;
			if (fresh && careKind() != fr.medievalships.core.caravan.HorseGait.CARE_NONE) {
				careSerial++;
			}
		}
		long bt = dataTracker.get(BOND_TIME);
		if (bt != seenBondTime) {
			boolean fresh = bt >= 0 && now - bt <= FRESH_REACTION;
			seenBondTime = bt;
			if (fresh) {
				bondSerial++;
			}
		}
	}

	/** Test hook (the gametest): takes {@code n} ready spurs away at once (synced); returns how many. */
	public int testDrainSpurs(int n) {
		int k = spurs.drain(n);
		syncDriving();
		return k;
	}

	/** Test hook (the gametest): forgets the last meal and stroke (to give another at once). */
	public void testCareReady() {
		lastMeal = Long.MIN_VALUE;
		lastPet = Long.MIN_VALUE;
	}

	// ------------------------------------------------------------------ the horse knows the way (1.47.0, team A)

	/** Server: its owner's destination, the horse leading, "suis-moi" ({@link CaravanRoute}). */
	final CaravanRoute route = new CaravanRoute(this);

	/** Server: its route (the gametest, the API). */
	public CaravanRoute route() {
		return route;
	}

	/** Server: what the clients show of the route (the driver's compass strip). */
	void routeSync(float x, float z, int state) {
		dataTracker.set(ROUTE_X, x);
		dataTracker.set(ROUTE_Z, z);
		dataTracker.set(ROUTE_STATE, state);
	}

	/** Its owner's destination, x (synced; NaN: none, or in another world). */
	public float routeX() {
		return dataTracker.get(ROUTE_X);
	}

	/** Its owner's destination, z (synced; NaN: none). */
	public float routeZ() {
		return dataTracker.get(ROUTE_Z);
	}

	/** The route's state (synced): 1 a destination here, 2 the horse leads, 4 it walks near the destination, 8 it follows its owner. */
	public int routeState() {
		return dataTracker.get(ROUTE_STATE);
	}

	/** Server: the team stops (step 0: arrived, or the way barred). */
	void routeStop() {
		gears.reset();
	}

	/** Server: the whistle's call dropped ("suis-moi" takes over). */
	void routeEndCall() {
		endCall();
	}

	/** Server: the road's branch nearest the destination is taken at a fork (world yaw, NaN: as in 1.44). */
	void routePrefer(double yaw) {
		roadFollow.prefer(yaw);
	}

	/** Server: the ground's multiplier of the speeds this tick. */
	double routeGroundFactor() {
		return groundFactor;
	}

	/** Server: does the horse follow a road now? */
	boolean routeFollowingRoad() {
		return roadFollow.following();
	}

	/** Server: the driver's step. */
	int routeGear() {
		return gears.gear();
	}

	/** Server: the horse turns its head to its owner (it stopped behind him): a soft greeting. */
	void routeLookAt(ServerWorld world, ServerPlayerEntity p) {
		if (motion == null) {
			return;
		}
		care(world, fr.medievalships.core.caravan.HorseGait.CARE_GREET, lookFrom(motion, p.getX(), p.getZ()), -1);
		lookTarget = p.getId();
		lookTicks = LOOK_GREET;
	}

	// ------------------------------------------------------------------ 1.47.0 (team C): the canvas's dye, the finery, the journal

	/** Server: what its owner's journal still has to be told (distance, time, fords, biomes; {@link CaravanFinery.Tracker}). */
	private final CaravanFinery.Tracker journal147 = new CaravanFinery.Tracker();
	/** The finery last parsed (client and server). */
	@Nullable
	private String parsedFinery147;
	private fr.medievalships.core.caravan.HorseFinery finery147 = fr.medievalships.core.caravan.HorseFinery.NONE;

	/** Its canvas's dye (synced; {@link fr.medievalships.core.caravan.CaravanDyes#NONE}: its own colours). */
	public int tarpDye() {
		return dataTracker.get(DYE_147C);
	}

	/** Its horse's finery (synced, read once per change; never change it: change a copy). */
	public fr.medievalships.core.caravan.HorseFinery finery() {
		String s = dataTracker.get(FINERY_147C);
		if (!s.equals(parsedFinery147)) {
			parsedFinery147 = s;
			finery147 = fr.medievalships.core.caravan.HorseFinery.decode(s);
		}
		return finery147;
	}

	/** Server: shows a dye on its canvas and a finery on its horse ({@link CaravanFinery}). */
	void showFinery147(int dye, fr.medievalships.core.caravan.HorseFinery finery) {
		dataTracker.set(DYE_147C, fr.medievalships.core.caravan.CaravanDyes.valid(dye) ? dye : fr.medievalships.core.caravan.CaravanDyes.NONE);
		dataTracker.set(FINERY_147C, finery == null ? "" : finery.encode());
	}

	// ------------------------------------------------------------------ 1.48.0 (team C): the horse's armour

	/** The armour last parsed (client and server). */
	@Nullable
	private String parsedArmor148;
	private fr.medievalships.core.caravan.HorseArmorStyle.Choice armor148 = fr.medievalships.core.caravan.HorseArmorStyle.Choice.AUTO;

	/** The armour its owner chose for its horse (synced, read once per change): its own barding, another style, or none. */
	public fr.medievalships.core.caravan.HorseArmorStyle.Choice armorChoice() {
		String s = dataTracker.get(ARMOR_148C);
		if (!s.equals(parsedArmor148)) {
			parsedArmor148 = s;
			armor148 = fr.medievalships.core.caravan.HorseArmorStyle.Choice.decode(s);
		}
		return armor148;
	}

	/** Server: shows an armour on its horse ({@link CaravanArmors}). */
	void showArmor148(fr.medievalships.core.caravan.HorseArmorStyle.Choice choice) {
		dataTracker.set(ARMOR_148C, choice == null ? "" : choice.encode());
	}

	// ------------------------------------------------------------------ beasts, passengers and villages (1.47.0, team B)

	/** Server: the beasts tied behind, the creatures aboard, village life ({@link CaravanCargo}). */
	final CaravanCargo cargo = new CaravanCargo(this);
	/** The rear of the body (local z), where the leashes of the beasts tied behind are drawn to; NaN until first asked. */
	private double leashRearZ = Double.NaN;

	/** Server: its cargo (the API, the gametest). */
	public CaravanCargo cargo() {
		return cargo;
	}

	/** Server: the cargo's word for the clients ({@link fr.medievalships.core.caravan.CaravanCargoRules#pack}). */
	void cargoSync(int packed) {
		dataTracker.set(CARGO, packed);
	}

	/** The beasts tied behind, the step they allow and the creatures aboard (synced, {@link fr.medievalships.core.caravan.CaravanCargoRules#pack}). */
	public int cargoPacked() {
		return dataTracker.get(CARGO);
	}

	/**
	 * 1.47.0 (team B): the leashes of the beasts tied behind are drawn by the vanilla rope to the rear of the body, under its
	 * door sill, turning with its yaw (nothing allocated but the answer).
	 */
	@Override
	public Vec3d getLeashPos(float tickDelta) {
		if (Double.isNaN(leashRearZ)) {
			leashRearZ = spec.bodyBounds()[2] + 0.05;
		}
		double yaw = Math.toRadians(getLerpedYaw(tickDelta));
		Entity self = this; // its own lastY (the jolts' height) hides the entity's
		double x = MathHelper.lerp(tickDelta, self.lastX, getX()), y = MathHelper.lerp(tickDelta, self.lastY, getY()), z = MathHelper.lerp(tickDelta, self.lastZ, getZ());
		return new Vec3d(x - leashRearZ * Math.sin(yaw), y + 0.9, z + leashRearZ * Math.cos(yaw));
	}

	// ------------------------------------------------------------------ 1.49.0 (équipe O3): the server bench

	/**
	 * 1.49.0 (équipe O3): what the synced values cost, counted for the server bench ({@link fr.medievalships.core.ServerPerf}):
	 * on the server the values that changed (one packet entry each, at most one per tick), on the client the entries and
	 * their bytes (index, type, value; vanilla's encoding); nothing else changes.
	 */
	@Override
	public void onTrackedDataSet(TrackedData<?> data) {
		super.onTrackedDataSet(data);
		if (!getEntityWorld().isClient()) {
			fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.TRACKED_SET);
			return;
		}
		fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.META_ENTRIES);
		fr.medievalships.core.ServerPerf.add(fr.medievalships.core.ServerPerf.META_BYTES, 2 + syncedBytes149(dataTracker.get(data)));
	}

	/** 1.49.0 (équipe O3): a packet of synced values received (the client; the server bench). */
	@Override
	public void onDataTrackerUpdate(List<DataTracker.SerializedEntry<?>> entries) {
		super.onDataTrackerUpdate(entries);
		fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.META_PACKETS);
	}

	/** 1.49.0 (équipe O3): the bytes of a synced value as vanilla writes it (floats 4, booleans 1, var-ints, strings). */
	private static int syncedBytes149(Object v) {
		if (v instanceof Float) {
			return 4;
		}
		if (v instanceof Boolean || v instanceof Byte) {
			return 1;
		}
		if (v instanceof Integer i) {
			return varSize149(i & 0xffffffffL);
		}
		if (v instanceof Long l) {
			return varSize149(l);
		}
		if (v instanceof String str) {
			int n = str.getBytes(java.nio.charset.StandardCharsets.UTF_8).length;
			return varSize149(n) + n;
		}
		return 8;
	}

	private static int varSize149(long v) {
		int n = 1;
		while ((v & ~0x7FL) != 0) {
			v >>>= 7;
			n++;
		}
		return n;
	}

	// ------------------------------------------------------------------ 1.49.0 (équipe B): the camp (bivouac)

	/** Its camp: the unhitched horse, the awning, the fire, the night in it ({@link CaravanBivouac}), both sides. */
	final CaravanBivouac bivouac149 = new CaravanBivouac();
	private final double[] campSolidKey149 = new double[8];
	@Nullable
	private List<fr.medievalships.core.caravan.CaravanHull.OBox> campSolid149;

	/** Its camp (the renderer, the gametest). */
	public CaravanBivouac bivouac149() {
		return bivouac149;
	}

	/** The camp's state and its horse as synced. */
	long campState149() {
		return dataTracker.get(CAMP_149B);
	}

	long campHorse149() {
		return dataTracker.get(CAMP_HORSE_149B);
	}

	/** Server: the camp's state and its horse told to the clients. */
	void campSync149(long state, long horse) {
		dataTracker.set(CAMP_149B, state);
		dataTracker.set(CAMP_HORSE_149B, horse);
	}

	/** At the camp: a seat inside for a player (never the bench: taking it folds the camp), -1 when none is free. */
	int campSeat149() {
		return CaravanSeating.seatFor(false, occupied(), cargo.beastSeats());
	}

	/** 1.49.2 (équipe B): the seat a passenger just left (he gets up beside his stool, his log, the cot), -1 when none. */
	int campLastSeat1492(Entity passenger) {
		return lastSeat.getOrDefault(passenger.getId(), -1);
	}

	/** The articulation of the harness (the shafts, the front axle), whatever the unhitched horse does. */
	public float harnessArticulation149(float tickDelta) {
		if (!getEntityWorld().isClient()) {
			return (float) ShipPose.wrapDegrees((motion != null ? motion.horseYaw : getYaw()) - getYaw());
		}
		float h = lastHorseYawClient + (float) ShipPose.wrapDegrees(horseYawClient - lastHorseYawClient) * tickDelta;
		return (float) ShipPose.wrapDegrees(h - getLerpedYaw(tickDelta));
	}

	/** Its solid boxes at the camp: the body's, the horse's where it stands (made once per pose of both). */
	private List<fr.medievalships.core.caravan.CaravanHull.OBox> campBoxes149() {
		double[] h = bivouac149.horseLocal(this, 1f);
		double hy = bivouac149.horseYawLocal(this, 1f);
		if (h == null || Double.isNaN(hy)) {
			return fr.medievalships.core.caravan.CaravanHull.boxes(spec, pose(), 0, 0, false);
		}
		double[] k = campSolidKey149;
		List<fr.medievalships.core.caravan.CaravanHull.OBox> c = campSolid149;
		boolean kind = c instanceof fr.medievalships.core.caravan.CaravanHull.Solid;
		if (c == null || kind != fr.medievalships.core.caravan.CaravanHull.cached || k[0] != getX() || k[1] != getY() || k[2] != getZ()
				|| k[3] != getYaw() || k[4] != h[0] || k[5] != h[1] || k[6] != h[2] || k[7] != hy) {
			k[0] = getX();
			k[1] = getY();
			k[2] = getZ();
			k[3] = getYaw();
			k[4] = h[0];
			k[5] = h[1];
			k[6] = h[2];
			k[7] = hy;
			ShipPose body = pose();
			double[] w = body.toWorld(h[0], h[1], h[2]);
			c = campSolid149 = fr.medievalships.core.caravan.CaravanCamp.solidBoxes(spec, body, new ShipPose(w[0], w[1], w[2], getYaw() + hy));
		}
		return c;
	}
}
