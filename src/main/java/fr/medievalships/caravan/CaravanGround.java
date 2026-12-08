package fr.medievalships.caravan;

import java.util.ArrayList;
import java.util.List;

import net.minecraft.entity.ItemEntity;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.entity.projectile.PersistentProjectileEntity;
import net.minecraft.item.ItemStack;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;

import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanArrows;
import fr.medievalships.core.caravan.CaravanFord;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSlope;

/**
 * 1.46.0, the ground under a caravan, one per caravan entity ({@link CaravanEntity#ground()}):
 *
 * <ul>
 * <li>server: the slope's grade ({@link CaravanSlope}) and the share of the team in a ford ({@link CaravanFord}), their
 * factor on the speeds (the movement itself, {@link CaravanMotion}, is not changed: only its speed is scaled, as the roads
 * do), and the arrows planted in its body ({@link CaravanArrows}: picked up as usual, gone after the vanilla delay, dropped
 * when the caravan goes);</li>
 * <li>client: the synced values smoothed for the frames (the driver's brake, the horse's pull, the body's tilt).</li>
 * </ul>
 */
public final class CaravanGround {
	/** Nanoseconds spent in the server's part of the movement added by 1.46.0 (slopes and fords), and its ticks (the gametest). */
	public static final long[] NANOS = new long[1];
	public static final long[] TICKS = new long[1];
	/** Projectiles stopped by a caravan: planted, fallen at its foot, broken (snowballs, eggs); passed (its own passengers'). */
	public static final long[] PLANTED = new long[1], DROPPED = new long[1], BROKEN = new long[1], OWN = new long[1];
	/** Planted arrows picked up and expired (the gametest). */
	public static final long[] PICKED = new long[1], EXPIRED = new long[1];

	private final CaravanEntity caravan;
	// ---- server
	private final CaravanSlope slope = new CaravanSlope();
	private double fordShare;
	private long lastWet = Long.MIN_VALUE;
	private final List<Planted> planted = new ArrayList<>();
	private boolean plantedDirty;
	// ---- client
	private double slopeClient, lastSlopeClient, brakeClient, lastBrakeClient, pullClient, lastPullClient;
	private String stuckText = "";
	private List<CaravanArrows.Spot> stuck = List.of();

	/** An arrow planted in the body: where, the item it gives back, who may pick it up, until when. */
	private record Planted(CaravanArrows.Spot spot, ItemStack stack, PersistentProjectileEntity.PickupPermission pickup, long expires) {
	}

	CaravanGround(CaravanEntity caravan) {
		this.caravan = caravan;
	}

	// ------------------------------------------------------------------ server: slopes and fords

	/**
	 * Server, before the movement's tick: the factor of the slope (the grade learnt so far) and of the ford (the water under
	 * the wheels and the hooves now) on the speeds.
	 */
	double before(CaravanTerrain terrain, CaravanMotion m, CaravanSettings cs, long now) {
		long t0 = System.nanoTime();
		double f = 1;
		if (cs.slopes) {
			f *= slope.speedFactor(cs.slopeSlowdown);
		}
		fordShare = 0;
		if (cs.fords) {
			int wet = 0, hooves = 0;
			double[][] w = m.wheelPoints(), h = m.hoofPoints();
			for (double[] p : w) {
				wet += terrain.water(p[0], m.y, p[1]) == CaravanFord.Depth.SHALLOW ? 1 : 0;
			}
			double hy = Double.isNaN(m.horseGround) ? m.y : m.horseGround;
			for (double[] p : h) {
				hooves += terrain.water(p[0], hy, p[1]) == CaravanFord.Depth.SHALLOW ? 1 : 0;
			}
			fordShare = CaravanFord.share(wet, w.length, hooves, h.length);
			if (fordShare > 0) {
				lastWet = now;
				f *= CaravanFord.speedFactor(fordShare, cs.fordSpeed);
			}
		}
		NANOS[0] += System.nanoTime() - t0;
		return f;
	}

	/** Server, after the movement's tick: the grade learnt from the height reached and the distance travelled. */
	void after(CaravanMotion m, CaravanSettings cs) {
		long t0 = System.nanoTime();
		if (cs.slopes) {
			double hg = Double.isNaN(m.horseGround) ? m.y : m.horseGround;
			slope.update((m.y + hg) / 2, m.travelled);
		} else {
			slope.reset();
		}
		NANOS[0] += System.nanoTime() - t0;
		TICKS[0]++;
	}

	/** Server: the grade (0 with the slopes off). */
	double grade() {
		return slope.grade();
	}

	/** Server: the share of the team in a ford this tick. */
	double fordShare() {
		return fordShare;
	}

	/** Server: the world tick the team was last in a ford (Long.MIN_VALUE: never). */
	long lastWet() {
		return lastWet;
	}

	// ------------------------------------------------------------------ server: planted arrows

	/** Server: room for one more arrow? */
	boolean canPlant() {
		return planted.size() < CaravanArrows.MAX_STUCK;
	}

	/** Server: plants an arrow (its item, who may pick it up). */
	void plant(CaravanArrows.Spot spot, ItemStack stack, PersistentProjectileEntity.PickupPermission pickup, long now) {
		planted.add(new Planted(spot, stack, pickup, now + CaravanArrows.LIFE_TICKS));
		plantedDirty = true;
		PLANTED[0]++;
	}

	/** Server: the arrows planted now. */
	int plantedCount() {
		return planted.size();
	}

	/**
	 * Server, each tick with arrows planted: the players near one pick it up as an arrow in the ground (its pickup rule:
	 * anyone for a survival player's arrow, creative players only for a creative one's, nobody for a skeleton's); the old
	 * ones go. Returns the synced text when it changed, else null.
	 */
	String arrowsTick(ServerWorld world) {
		if (planted.isEmpty()) {
			if (plantedDirty) {
				plantedDirty = false;
				return "";
			}
			return null;
		}
		long now = world.getTime();
		ShipPose pose = caravan.pose();
		List<ServerPlayerEntity> near = null;
		for (int i = planted.size() - 1; i >= 0; i--) {
			Planted a = planted.get(i);
			if (now >= a.expires()) {
				planted.remove(i);
				plantedDirty = true;
				EXPIRED[0]++;
				continue;
			}
			if (a.pickup() == PersistentProjectileEntity.PickupPermission.DISALLOWED) {
				continue;
			}
			if (near == null) {
				near = new ArrayList<>();
				for (ServerPlayerEntity p : world.getPlayers()) {
					if (p.isAlive() && !p.isSpectator() && p.squaredDistanceTo(caravan) < 24 * 24) {
						near.add(p);
					}
				}
			}
			double[] w = a.spot().world(pose);
			for (ServerPlayerEntity p : near) {
				Box reach = p.getBoundingBox().expand(1.0, 0.5, 1.0);
				if (!reach.contains(w[0], w[1], w[2]) || !pickUp(p, a)) {
					continue;
				}
				world.playSound(null, p.getX(), p.getY(), p.getZ(), SoundEvents.ENTITY_ITEM_PICKUP, SoundCategory.PLAYERS, 0.2f,
						((world.getRandom().nextFloat() - world.getRandom().nextFloat()) * 0.7f + 1.0f) * 2.0f);
				planted.remove(i);
				plantedDirty = true;
				PICKED[0]++;
				break;
			}
		}
		if (plantedDirty) {
			plantedDirty = false;
			return encodePlanted();
		}
		return null;
	}

	private static boolean pickUp(PlayerEntity p, Planted a) {
		return switch (a.pickup()) {
			case ALLOWED -> p.getInventory().insertStack(a.stack().copy());
			case CREATIVE_ONLY -> p.isCreative();
			default -> false;
		};
	}

	/** Server: the caravan goes for good (dismissed, killed): the arrows anyone may pick up fall as items where they were. */
	void dropArrows(ServerWorld world) {
		ShipPose pose = caravan.pose();
		for (Planted a : planted) {
			if (a.pickup() == PersistentProjectileEntity.PickupPermission.ALLOWED && !a.stack().isEmpty()) {
				double[] w = a.spot().world(pose);
				ItemEntity item = new ItemEntity(world, w[0], w[1], w[2], a.stack().copy());
				item.setToDefaultPickupDelay();
				world.spawnEntity(item);
			}
		}
		planted.clear();
	}

	private String encodePlanted() {
		List<CaravanArrows.Spot> spots = new ArrayList<>(planted.size());
		for (Planted a : planted) {
			spots.add(a.spot());
		}
		return CaravanArrows.encode(spots);
	}

	// ------------------------------------------------------------------ client: smoothed for the frames

	/** Client, each tick: the synced grade and speed smoothed (the brake, the pull, the tilt follow them gently). */
	public void clientTick(double syncedGrade, double speed) {
		lastSlopeClient = slopeClient;
		lastBrakeClient = brakeClient;
		lastPullClient = pullClient;
		slopeClient += (syncedGrade - slopeClient) * 0.15;
		boolean moving = Math.abs(speed) > CaravanSlope.MOVING;
		double st = CaravanSlope.steepness(syncedGrade);
		double brake = moving && syncedGrade < 0 ? st : 0, pull = moving && syncedGrade > 0 ? st : 0;
		brakeClient += (brake - brakeClient) * 0.2;
		pullClient += (pull - pullClient) * 0.12;
	}

	/** Client: the grade at a frame (smoothed). */
	public double slope(float tickDelta) {
		return MathHelper.lerp(tickDelta, lastSlopeClient, slopeClient);
	}

	/** Client: how hard the driver brakes at a frame (0..1). */
	public double brake(float tickDelta) {
		return MathHelper.lerp(tickDelta, lastBrakeClient, brakeClient);
	}

	/** Client: the arrows planted in the body, from the synced text (parsed again only when it changes). */
	public List<CaravanArrows.Spot> stuck(String text) {
		if (!stuckText.equals(text)) {
			stuckText = text == null ? "" : text;
			stuck = CaravanArrows.decode(stuckText);
		}
		return stuck;
	}

	/** Client: how hard the horse pulls at a frame (0..1). */
	public double pull(float tickDelta) {
		return MathHelper.lerp(tickDelta, lastPullClient, pullClient);
	}
}
