package fr.medievalships.bataille;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.block.piston.PistonBehavior;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityDimensions;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.data.DataTracker;
import net.minecraft.entity.data.TrackedData;
import net.minecraft.entity.data.TrackedDataHandlerRegistry;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.storage.ReadView;
import net.minecraft.storage.WriteView;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;
import net.minecraft.world.explosion.Explosion;

import fr.medievalships.core.Seating;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TenteSpec;
import fr.medievalships.core.TenteTypes;
import fr.medievalships.tent.Seats;
import fr.medievalships.tent.TentBlock;

/**
 * The invisible thing a player lying in a war tent's bed rides ({@code medievalships:tente_lit}, 1.41.0), like the seats'
 * {@code SeatEntity}: spawned on demand ({@link TentBeds#lie}) at the head end of the bed, gone as soon as nobody lies on it.
 * Never saved (a player who logs out is got up first), no gravity, no collision, cannot be hurt, pushed or blown up; its
 * server tick only checks that its rider is alive and its tent still there with the same facing, else it removes itself.
 * The rider is drawn and carried lying ({@code TentesPlayerPoseMixin}: the sleeping pose while riding it; the client draws
 * him along the bed's yaw). Getting up is vanilla's (sneak): beside the bed.
 */
public class TentBedEntity extends Entity {
	/** The bed's yaw (from the feet to the head), exact: the client lays its rider along it. */
	private static final TrackedData<Float> BED_YAW = DataTracker.registerData(TentBedEntity.class, TrackedDataHandlerRegistry.FLOAT);
	/** How far from the bed's centre towards the head the rider's anchor point is (his head on the pillow). */
	public static final double HEAD_OFFSET = 0.8;
	/** How far above the mattress' top the lying player's body is (vanilla: 0.125 above a bed's top). */
	public static final double ABOVE_MATTRESS = 0.125;

	@Nullable
	private BlockPos anchor;
	@Nullable
	private TentType type;
	private int quarter;
	private int index = -1;
	/** The bed's centre (world), for getting up beside it. */
	private double cx, cy, cz;

	public TentBedEntity(EntityType<?> entityType, World world) {
		super(entityType, world);
		setNoGravity(true);
		setInvulnerable(true);
	}

	/** A bed of a placed tent (server side; not spawned yet). */
	static TentBedEntity create(World world, BlockPos anchor, TentType type, int quarter, int index) {
		TentBedEntity e = new TentBedEntity(TentesInit.BED, world);
		TenteSpec.Bed b = TenteTypes.spec(type).beds(quarter).get(index);
		double[] f = Seating.facing(b.yaw());
		e.anchor = anchor.toImmutable();
		e.type = type;
		e.quarter = quarter & 3;
		e.index = index;
		e.cx = anchor.getX() + 0.5 + b.x();
		e.cy = anchor.getY() + b.y();
		e.cz = anchor.getZ() + 0.5 + b.z();
		e.refreshPositionAndAngles(e.cx + f[0] * HEAD_OFFSET, e.cy + ABOVE_MATTRESS, e.cz + f[1] * HEAD_OFFSET, b.yaw(), 0f);
		e.dataTracker.set(BED_YAW, b.yaw());
		return e;
	}

	/** The bed's yaw (Minecraft degrees, from the feet to the head). */
	public float bedYaw() {
		return dataTracker.get(BED_YAW);
	}

	@Nullable
	public BlockPos anchor() {
		return anchor;
	}

	public int bedIndex() {
		return index;
	}

	@Nullable
	public TentType tentType() {
		return type;
	}

	boolean isBed(BlockPos pos, int bed) {
		return !isRemoved() && bed == index && pos.equals(anchor);
	}

	@Override
	protected void initDataTracker(DataTracker.Builder builder) {
		builder.add(BED_YAW, 0f);
	}

	@Override
	public void tick() {
		if (getEntityWorld() instanceof ServerWorld world && !inUse(world)) {
			discard();
		}
	}

	private boolean inUse(ServerWorld world) {
		if (anchor == null || type == null || !hasPassengers()) {
			return false;
		}
		for (Entity p : getPassengerList()) {
			if (!p.isAlive() || p.isRemoved() || p.isSpectator()) {
				return false;
			}
		}
		if (!world.isPosLoaded(anchor)) {
			return false;
		}
		BlockState state = world.getBlockState(anchor);
		return state.getBlock() instanceof TentBlock block && block.tentType() == type && TentBlock.quarter(state) == quarter
				&& index < TenteTypes.spec(type).beds().size();
	}

	@Override
	public void remove(RemovalReason reason) {
		if (!getEntityWorld().isClient() && hasPassengers()) {
			removeAllPassengers();
		}
		super.remove(reason);
	}

	@Override
	protected boolean canAddPassenger(Entity passenger) {
		return getPassengerList().isEmpty();
	}

	@Override
	protected void addPassenger(Entity passenger) {
		super.addPassenger(passenger);
		float yaw = bedYaw();
		passenger.setBodyYaw(yaw);
	}

	@Override
	protected Vec3d getPassengerAttachmentPos(Entity passenger, EntityDimensions dimensions, float scaleFactor) {
		return Vec3d.ZERO; // the bed entity stands where the lying player's body goes
	}

	@Override
	protected void updatePassengerPosition(Entity passenger, PositionUpdater positionUpdater) {
		super.updatePassengerPosition(passenger, positionUpdater);
		if (passenger instanceof LivingEntity living) {
			living.setBodyYaw(bedYaw());
		}
	}

	@Override
	public Vec3d updatePassengerForDismount(LivingEntity passenger) {
		double ground = anchor != null ? anchor.getY() : Math.floor(getY() - 0.5);
		if (anchor == null) {
			return super.updatePassengerForDismount(passenger);
		}
		// beside the bed (its side first, then the foot, then the other side...)
		Vec3d spot = Seats.standingSpot(getEntityWorld(), passenger, cx, cy, cz, bedYaw() + 90f, ground);
		return spot != null ? spot : super.updatePassengerForDismount(passenger);
	}

	@Override
	public boolean damage(ServerWorld world, DamageSource source, float amount) {
		return false;
	}

	@Override
	public boolean isAttackable() {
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
	public boolean shouldSave() {
		return false;
	}

	@Override
	public boolean saveSelfData(WriteView view) {
		return false;
	}

	@Override
	protected void readCustomData(ReadView view) {
	}

	@Override
	protected void writeCustomData(WriteView view) {
	}
}
