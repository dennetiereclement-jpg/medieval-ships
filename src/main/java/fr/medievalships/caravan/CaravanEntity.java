package fr.medievalships.caravan;

import java.util.HashMap;
import java.util.List;
import java.util.Map;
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
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.data.DataTracker;
import net.minecraft.entity.data.TrackedData;
import net.minecraft.entity.data.TrackedDataHandlerRegistry;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.BlockSoundGroup;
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
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSeating;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;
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
 */
public class CaravanEntity extends Entity implements PilotedVehicle {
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
	/** A change of step older than this (ticks) when a client first sees it is not played (it joined later). */
	private static final int FRESH_REACTION = 10;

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
		float startYaw = getYaw();
		super.tick();
		if (getEntityWorld() instanceof ServerWorld sw) {
			serverTick(sw);
		} else {
			clientTick();
		}
		yawDelta = (float) ShipPose.wrapDegrees(getYaw() - startYaw);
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
		Entity driver = seatEntity[CaravanSpec.DRIVER] >= 0 ? world.getEntityById(seatEntity[CaravanSpec.DRIVER]) : null;
		boolean driven = driver instanceof ServerPlayerEntity player && player.getVehicle() == this;
		if (driven) {
			PlayerInput in = ((ServerPlayerEntity) driver).getPlayerInput();
			int steer = (in.right() ? 1 : 0) - (in.left() ? 1 : 0);
			boolean forwardPress = false, backPress = false;
			if (driver instanceof CaravanInputLatch latch) {
				forwardPress = latch.medievalships$takeForwardPress();
				backPress = latch.medievalships$takeBackPress();
			}
			if (mode == CaravanGears.Mode.PALIERS) {
				// a press goes up or down a step; the team keeps its pace without the key held
				gears.tick(in.forward(), in.backward(), forwardPress, backPress, m.speed);
				input = CaravanMotion.Input.toward(cs.stepSpeed(gears.gear()), steer);
			} else {
				int throttle = (in.forward() ? 1 : 0) - (in.backward() ? 1 : 0);
				input = new CaravanMotion.Input(throttle, steer, true);
			}
		}
		CaravanTerrain terrain = new CaravanTerrain(world, this);
		m.tick(input, terrain);
		if (!driven) {
			gears.reset();
		} else if (mode == CaravanGears.Mode.MAINTENIR) {
			gears.follow(m.speed, cs.slowSpeed, cs.mediumSpeed, m.params().maxSpeed);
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
		setBoundingBox(calculateBoundingBox());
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
			if (spot != null && Math.abs(spot.y - getY()) < 2.5) {
				return spot;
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
		if (player.isSneaking() || player.getVehicle() == this) {
			return ActionResult.PASS;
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

	// ------------------------------------------------------------------ PilotedVehicle

	@Override
	public VehicleDimensions vehicleDimensions() {
		double[] d = spec.dimensions();
		return new VehicleDimensions(d[0], d[1], d[2]);
	}

	@Override
	public Vec3d cameraFocus(float tickDelta) {
		double[] f = spec.cameraFocus();
		return localToWorld(new Vec3d(f[0], f[1], f[2]), tickDelta);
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
}
