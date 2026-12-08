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
			CaravanManager.removed(this, dismissReason);
		}
		super.remove(reason);
	}

	@Override
	public void onRemove(RemovalReason reason) {
		if (!getEntityWorld().isClient()) {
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
		// the ground under the wheels and the hooves: a road speeds the team up, sand and deep snow slow it down
		groundFactor = groundFactor(terrain, m, cs);
		m.terrainFactor = groundFactor;
		Entity driver = seatEntity[CaravanSpec.DRIVER] >= 0 ? world.getEntityById(seatEntity[CaravanSpec.DRIVER]) : null;
		boolean driven = driver instanceof ServerPlayerEntity player && player.getVehicle() == this;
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
			// 1.44.0: the horse following the road, the spurs
			input = followAndSpur(world, terrain, m, cs, input, steer, sprintPress);
		} else {
			idleDriving(m, cs);
		}
		input = callTick(world, m, cs, driven, input); // 1.44.0: the owner's whistle, the team comes to him
		chatterTick(world, m, cs, driven, driver); // 1.44.0: the driver whistles a tune or talks to his horse on the way
		life.tick(world, this, m, cs, driven, chatter); // 1.46.0: words in context, the weather on the body, the lanterns
		m.tick(input, terrain);
		if (!driven) {
			gears.reset();
		} else if (mode == CaravanGears.Mode.MAINTENIR) {
			// the step shown follows the pace asked for, whatever the ground
			gears.follow(m.speed / Math.max(0.1, groundFactor), cs.slowSpeed, cs.mediumSpeed, m.params().maxSpeed);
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
		dataTracker.set(TERRAIN, Math.round(groundFactor * 20) / 20f);
		dataTracker.set(TRUNK, cs.trunk);
		syncDriving();
		setBoundingBox(calculateBoundingBox());
		trunkTick(world);
		doorTick(world, m, cs);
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
		spurs.configure(cs.spurs);
		CaravanSpurs.Event e = spurs.tick(sprint, gears.gear() == CaravanGears.FAST, CaravanSpurs.ticks(cs.spurSeconds), CaravanSpurs.ticks(cs.spurRecharge));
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
		spurs.configure(cs.spurs);
		spurs.tick(false, false, CaravanSpurs.ticks(cs.spurSeconds), CaravanSpurs.ticks(cs.spurRecharge));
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
		return CaravanSeating.seatFor(isOwner(player), occupied());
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
		return getPassengerList().size() < CaravanSpec.SEATS && dismissReason == null;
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
	}

	private CaravanSpec.Seat seatFor(Entity passenger) {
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
		double[] d = pose().dirToWorld(seat.x(), seat.y(), seat.z());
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
		pendingSeat = seat;
		try {
			return player.startRiding(this);
		} finally {
			pendingSeat = -1;
		}
	}

	@Override
	public ActionResult interact(PlayerEntity player, Hand hand) {
		if (player.getVehicle() == this) {
			return ActionResult.PASS;
		}
		if (player.isSneaking()) {
			// Shift + right click: the trunk (with a summoning item in hand, the item dismisses the caravan as before)
			if (player.getStackInHand(hand).getItem() instanceof CaravanItem || hand != Hand.MAIN_HAND || player.hasVehicle()) {
				return ActionResult.PASS;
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
		if (!CaravanManager.mayBoard(this, sp)) {
			sp.sendMessage(Text.literal("Vous n'êtes pas autorisé à monter dans la caravane de " + ownerName + ".").formatted(Formatting.RED), true);
			return ActionResult.FAIL;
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
		if (motion != null && !getEntityWorld().isClient()) {
			return motion.horseWorld();
		}
		double[] hl = horseLocal(1f);
		double[] w = pose().toWorld(hl[0], 0, hl[2]);
		return new double[] {w[0], w[2]};
	}

	/** Server: comes to this player (his whistle, {@link CaravanWhistle}); the next ticks steer it. */
	void startCall(ServerPlayerEntity player) {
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
				cs.whistleRange);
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
		life.set(this, snow, wet, mud);
	}

	/** Server (gametest): the snow, wet and mud levels now. */
	public double[] testWeatherLevels() {
		return new double[] {life.weather.snow, life.weather.wet, life.weather.mud};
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
		return entity != null && entity.getVehicle() == this && seatOf(entity) == CaravanSpec.DRIVER;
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
}
