package fr.medievalships.bataille;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.piston.PistonBehavior;
import net.minecraft.entity.Entity;
import net.minecraft.entity.EntityType;
import net.minecraft.entity.MovementType;
import net.minecraft.entity.damage.DamageSource;
import net.minecraft.entity.data.DataTracker;
import net.minecraft.entity.data.TrackedData;
import net.minecraft.entity.data.TrackedDataHandlerRegistry;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.storage.ReadView;
import net.minecraft.storage.WriteView;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Formatting;
import net.minecraft.util.Hand;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.World;
import net.minecraft.world.explosion.Explosion;

import fr.medievalships.api.BatailleApi;
import fr.medievalships.core.SiegeCarry;
import fr.medievalships.core.SiegeEngine;

/**
 * A siege ammunition laid on the ground (1.41.0, {@code medievalships:munition_siege}): a light entity drawn with the
 * ammunition's model, saved with its chunk, which falls to the ground and stays there until a player picks it up (right
 * click, empty arms: {@link SiegeCarry#pickUp}, the entity gone in the same step: two players never get it both) or an
 * event's reset removes it. It cannot be hurt, pushed nor blown up; it changes no block and makes no item.
 */
public class AmmoEntity extends Entity {
	private static final TrackedData<Integer> AMMO = DataTracker.registerData(AmmoEntity.class, TrackedDataHandlerRegistry.INTEGER);

	/** Where it came from (the stock it was taken from), or null. */
	@Nullable
	private SiegeCarry.Source source;

	public AmmoEntity(EntityType<?> type, World world) {
		super(type, world);
	}

	static AmmoEntity create(ServerWorld world, Vec3d at, SiegeCarry.Load load) {
		AmmoEntity e = new AmmoEntity(Siege.AMMO, world);
		e.dataTracker.set(AMMO, load.ammo().code());
		e.source = load.source();
		e.refreshPositionAndAngles(at.x, at.y, at.z, world.random.nextFloat() * 360f, 0f);
		return e;
	}

	/** The ammunition it is (null while unknown). */
	@Nullable
	public SiegeEngine.Ammo ammo() {
		return SiegeEngine.Ammo.ofCode(dataTracker.get(AMMO));
	}

	@Nullable
	public SiegeCarry.Source source() {
		return source;
	}

	/** What a player picking it up carries. */
	SiegeCarry.Load load() {
		SiegeEngine.Ammo a = ammo();
		return new SiegeCarry.Load(a == null ? SiegeEngine.Ammo.BOULET : a, source);
	}

	@Override
	protected void initDataTracker(DataTracker.Builder builder) {
		builder.add(AMMO, SiegeEngine.Ammo.BOULET.code());
	}

	@Override
	public void tick() {
		super.tick();
		// it falls, then lies still; nothing else
		Vec3d v = getVelocity();
		if (!isOnGround() || v.lengthSquared() > 1e-6) {
			v = v.add(0, isOnGround() ? 0 : -0.04, 0);
			move(MovementType.SELF, v);
			v = v.multiply(0.98);
			if (isOnGround()) {
				v = new Vec3d(v.x * 0.5, 0, v.z * 0.5);
			}
			setVelocity(v);
		}
		if (getY() < getEntityWorld().getBottomY() - 64) {
			discard();
		}
	}

	@Override
	public ActionResult interact(PlayerEntity player, Hand hand) {
		if (hand != Hand.MAIN_HAND) {
			return ActionResult.PASS;
		}
		if (!(player instanceof ServerPlayerEntity sp) || !(getEntityWorld() instanceof ServerWorld world)) {
			return ActionResult.SUCCESS;
		}
		if (SiegeCarrying.carrying(sp)) {
			sp.sendMessage(Text.literal("Vous portez déjà une munition.").formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		SiegeCarry.Result r = SiegeCarry.pickUp(SiegeCarrying.arms(sp), new SiegeCarry.Ground() {
			@Override
			public boolean gone() {
				return isRemoved();
			}

			@Override
			public SiegeCarry.Load load() {
				return AmmoEntity.this.load();
			}

			@Override
			public void remove() {
				discard();
			}
		});
		if (r == SiegeCarry.Result.OK) {
			Siege.forgetEntityLink(world, getUuid());
			SiegeEngine.Ammo a = SiegeCarrying.ammo(sp);
			if (a != null) {
				sp.sendMessage(Text.literal("Vous portez " + SiegeEngine.article(a) + ".").formatted(Formatting.GRAY), true);
				BatailleApi.MUNITION_PRISE.invoker().onTaken(world, sp, a, null);
			}
			return ActionResult.SUCCESS;
		}
		return ActionResult.FAIL;
	}

	@Override
	public boolean canHit() {
		return !isRemoved();
	}

	@Override
	public boolean isPushable() {
		return false;
	}

	@Override
	public boolean isCollidable(@Nullable Entity other) {
		return false;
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
	protected void readCustomData(ReadView view) {
		SiegeEngine.Ammo a = SiegeEngine.Ammo.of(view.getString("ammo", "boulet"));
		dataTracker.set(AMMO, (a == null ? SiegeEngine.Ammo.BOULET : a).code());
		String dim = view.getString("source_dim", "");
		source = dim.isEmpty() ? null : new SiegeCarry.Source(dim, view.getLong("source_pos", 0L));
	}

	@Override
	protected void writeCustomData(WriteView view) {
		SiegeEngine.Ammo a = ammo();
		view.putString("ammo", (a == null ? SiegeEngine.Ammo.BOULET : a).key());
		if (source != null) {
			view.putString("source_dim", source.dimension());
			view.putLong("source_pos", source.pos());
		}
	}
}
