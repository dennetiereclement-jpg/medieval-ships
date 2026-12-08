package fr.medievalships.caravan;

import java.util.List;

import net.minecraft.entity.Entity;
import net.minecraft.entity.projectile.ArrowEntity;
import net.minecraft.entity.projectile.PersistentProjectileEntity;
import net.minecraft.entity.projectile.ProjectileEntity;
import net.minecraft.entity.projectile.ProjectileUtil;
import net.minecraft.entity.projectile.SpectralArrowEntity;
import net.minecraft.entity.projectile.TridentEntity;
import net.minecraft.entity.projectile.thrown.EggEntity;
import net.minecraft.entity.projectile.thrown.SnowballEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.RaycastContext;

import fr.medievalships.core.caravan.CaravanArrows;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.mixin.caravan.terrain.EntityVelocityAccessor;
import fr.medievalships.mixin.caravan.terrain.PersistentProjectileAccessor;
import fr.medievalships.mixin.caravan.terrain.ProjectileEntityInvoker;

/**
 * 1.46.0: arrows, crossbow bolts, tridents, snowballs and eggs no longer fly through a caravan: at the start of their tick
 * (server, {@code CaravanProjectileMixin}) the segment they are about to fly is tested against the body's and the horse's
 * oriented boxes ({@link CaravanEntity#solidBoxes()}, {@link CaravanArrows#first}); a block or another entity in front is
 * left to the game. On a hit, with the sound of wood:
 *
 * <ul>
 * <li>an arrow or a bolt in the body sticks in it ({@code caravanes.arrowsStick}, at most
 * {@value CaravanArrows#MAX_STUCK} per caravan): it rolls with the body, is picked up as an arrow in the ground, and goes
 * after the vanilla minute ({@link CaravanGround});</li>
 * <li>otherwise (the horse, a trident, a full caravan): it falls at its foot, backed out beside the box it hit;</li>
 * <li>a snowball or an egg breaks (the game's particles), no chick.</li>
 * </ul>
 *
 * Never any damage to the caravan; the driver's and the passengers' own projectiles pass through their caravan. The other
 * projectiles (ender pearls, potions, fireballs, wind charges, rockets...) are not stopped.
 */
public final class CaravanProjectiles {
	private CaravanProjectiles() {
	}

	/** Server, at the start of a projectile's tick: true when it hit a caravan and is gone (its tick cancelled). */
	public static boolean intercept(ProjectileEntity p) {
		if (!(p.getEntityWorld() instanceof ServerWorld world) || p.isRemoved()) {
			return false;
		}
		boolean persistent = p instanceof PersistentProjectileEntity;
		if (!persistent && !(p instanceof SnowballEntity) && !(p instanceof EggEntity)) {
			return false;
		}
		if (persistent && (((PersistentProjectileAccessor) p).medievalships$isInGround() || ((PersistentProjectileEntity) p).isNoClip())) {
			return false;
		}
		CaravanEntity[] all = CaravanCollisions.caravans(world);
		if (all.length == 0) {
			return false;
		}
		Vec3d v = p.getVelocity();
		if (v.lengthSquared() < 1e-6) {
			return false;
		}
		Vec3d from = p.getEntityPos(), to = from.add(v);
		Box segment = new Box(from, to).expand(CaravanArrows.PAD + 0.05);
		Entity owner = p.getOwner();
		Entity ownerRoot = owner != null ? owner.getRootVehicle() : null;
		double[] a = {from.x, from.y, from.z}, b = {to.x, to.y, to.z};
		CaravanEntity best = null;
		CaravanHull.OBox bestBox = null;
		double bestT = Double.MAX_VALUE;
		for (CaravanEntity c : all) {
			if (c.isRemoved() || c.getEntityWorld() != world || !c.getBoundingBox().expand(0.5).intersects(segment)) {
				continue;
			}
			List<CaravanHull.OBox> boxes = c.solidBoxes();
			double[] hit = CaravanArrows.first(boxes, a, b, CaravanArrows.PAD);
			if (hit == null) {
				continue;
			}
			if (ownerRoot == c) {
				CaravanGround.OWN[0]++; // the driver's or a passenger's own: through his caravan
				continue;
			}
			if (hit[1] < bestT) {
				bestT = hit[1];
				best = c;
				bestBox = boxes.get((int) hit[0]);
			}
		}
		if (best == null) {
			return false;
		}
		Vec3d at = from.add(v.multiply(bestT));
		if (bestT > 1e-6) {
			// a wall in front: the game's own hit
			if (world.raycast(new RaycastContext(from, at, RaycastContext.ShapeType.COLLIDER, RaycastContext.FluidHandling.NONE, p)).getType() != HitResult.Type.MISS) {
				return false;
			}
			// somebody in front: the game hits him first
			final CaravanEntity target = best;
			ProjectileEntityInvoker canHit = (ProjectileEntityInvoker) p;
			Box path = p.getBoundingBox().stretch(v.multiply(bestT)).expand(1.0);
			if (ProjectileUtil.getEntityCollision(world, p, from, at, path, e -> e != target && canHit.medievalships$canHit(e), 0.3f) != null) {
				return false;
			}
		}
		return hit(world, p, best, bestBox, at, v);
	}

	private static boolean hit(ServerWorld world, ProjectileEntity p, CaravanEntity c, CaravanHull.OBox box, Vec3d at, Vec3d v) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		float pitch = 0.9f + world.getRandom().nextFloat() * 0.2f;
		world.playSound(null, at.x, at.y, at.z, box.body() ? SoundEvents.BLOCK_WOOD_HIT : SoundEvents.BLOCK_WOOL_HIT, SoundCategory.NEUTRAL, 0.9f, pitch);
		if (p instanceof SnowballEntity || p instanceof EggEntity) {
			world.sendEntityStatus(p, (byte) 3); // the game's particles of a snowball or an egg breaking
			p.discard();
			CaravanGround.BROKEN[0]++;
			return true;
		}
		PersistentProjectileEntity pp = (PersistentProjectileEntity) p;
		boolean arrow = p instanceof ArrowEntity || p instanceof SpectralArrowEntity;
		if (arrow && box.body() && cs.arrowsStick && c.ground().canPlant()) {
			ItemStack stack = ((PersistentProjectileAccessor) pp).medievalships$asItemStack();
			int kind = stack.isOf(Items.SPECTRAL_ARROW) || p instanceof SpectralArrowEntity ? CaravanArrows.SPECTRAL
					: stack.isOf(Items.TIPPED_ARROW) ? CaravanArrows.TIPPED : CaravanArrows.ARROW;
			CaravanArrows.Spot spot = CaravanArrows.plant(box, new double[] {at.x, at.y, at.z}, new double[] {v.x, v.y, v.z}, kind);
			c.ground().plant(spot, stack, pp.pickupType, world.getTime());
			world.playSound(null, at.x, at.y, at.z, SoundEvents.ENTITY_ARROW_HIT, SoundCategory.NEUTRAL, 1.0f, 1.2f / pitch);
			p.discard();
			return true;
		}
		// it falls at its foot: out beside the face it hit, nearly still, the game's gravity does the rest
		double[] foot = foot(box, at);
		p.setPosition(foot[0], foot[1], foot[2]);
		p.setVelocity(p instanceof TridentEntity ? new Vec3d(0, -0.05, 0) : new Vec3d(-v.x * 0.02, -0.05, -v.z * 0.02));
		((EntityVelocityAccessor) p).medievalships$setVelocityDirty(true); // the clients see it there at once
		if (p instanceof ArrowEntity || p instanceof SpectralArrowEntity) {
			world.playSound(null, at.x, at.y, at.z, SoundEvents.ENTITY_ARROW_HIT, SoundCategory.NEUTRAL, 0.7f, 1.2f / pitch);
		}
		CaravanGround.DROPPED[0]++;
		return false; // its tick goes on from there
	}

	/** A point just outside the box beside where it was hit (across its nearest side face), no higher than the hit. */
	static double[] foot(CaravanHull.OBox box, Vec3d at) {
		double[] l = box.pose().toLocal(at.x, at.y, at.z);
		double x1 = Math.min(box.x1(), box.x2()), x2 = Math.max(box.x1(), box.x2());
		double z1 = Math.min(box.z1(), box.z2()), z2 = Math.max(box.z1(), box.z2());
		double y1 = Math.min(box.y1(), box.y2()), y2 = Math.max(box.y1(), box.y2());
		double lx = Math.max(x1, Math.min(x2, l[0])), lz = Math.max(z1, Math.min(z2, l[2]));
		double toX = Math.min(lx - x1, x2 - lx), toZ = Math.min(lz - z1, z2 - lz);
		double out = 0.45;
		if (toX <= toZ) {
			lx = lx - x1 < x2 - lx ? x1 - out : x2 + out;
		} else {
			lz = lz - z1 < z2 - lz ? z1 - out : z2 + out;
		}
		double ly = Math.max(0.1, Math.min(Math.min(y2, l[1]), y1 + 1.0));
		return box.pose().toWorld(lx, ly, lz);
	}
}
