package fr.medievalships.caravan;

import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.event.lifecycle.v1.ServerTickEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerWorldEvents;

import net.minecraft.entity.Entity;
import net.minecraft.entity.ExperienceOrbEntity;
import net.minecraft.entity.ItemEntity;
import net.minecraft.entity.LivingEntity;
import net.minecraft.entity.MovementType;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.shape.VoxelShape;
import net.minecraft.util.shape.VoxelShapes;
import net.minecraft.world.World;

import fr.medievalships.core.HullContact;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanHull;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.entity.ShipEntity;
import fr.medievalships.mixin.ServerPlayNetworkHandlerAccessor;

/**
 * 1.44.0: the caravans are solid (their body's boxes and their horse, {@link CaravanHull}), through the ships' own hook: the
 * movement of every entity gathers its colliders in {@code EntityCollisionMixin} (and, with Lithium, its compatibility
 * mixin), where {@code ShipCollisions} adds the hulls, the tents and the bridges, and now the caravans near it ({@link #append}).
 *
 * <ul>
 * <li>Broad phase: the loaded caravans of the world in a small array ({@link #caravans}); a caravan whose bounding box (its
 * body and its horse) does not touch the moving box is not looked at.</li>
 * <li>As for the hulls, a player is collided by his own client (the server's copy of a caravan is a tick or two ahead of
 * what he sees: the server never corrects him for it); the mobs, the items... by the server.</li>
 * <li>Never its own driver nor its passengers (they ride it), never a ship nor another caravan.</li>
 * <li>A team that moves into somebody shoves him out ({@link #shove}; the server for the mobs and the items, the client for its
 * player); somebody standing on its roof is carried along ({@link #carry}), like on a deck; the server's anti-flight check
 * leaves a player standing on a caravan alone ({@link #supports}).</li>
 * </ul>
 * The setting {@code caravanes.solid} (default true) turns all of it off.
 */
public final class CaravanCollisions {
	private static final CaravanEntity[] NONE = new CaravanEntity[0];
	private static final Map<World, CaravanEntity[]> BY_WORLD = new WeakHashMap<>();
	/** Benchmark counters, [0] server worlds, [1] client worlds: caravans asked for boxes, boxes added. */
	public static final long[] QUERIES = new long[2];
	public static final long[] BOXES = new long[2];
	/** Shoves given (server: mobs and items; client: its player) and entities carried, for the gametest. */
	public static final long[] SHOVES = new long[2];
	public static final long[] CARRIED = new long[2];
	/**
	 * 1.45.0: nanoseconds spent giving the caravans' boxes to the movement code (after the cheap checks), and in the
	 * caravans' own ticks ({@code CaravanEntity.tick}: motion, roads, whistle, shoving and carrying), and those ticks.
	 */
	public static final long[] NANOS = new long[2];
	public static final long[] TICK_NANOS = new long[2];
	public static final long[] TICKS = new long[2];
	/** 1.45.0: the parts of those ticks: the entity's vanilla tick, the motion (ground, roads, whistle...), shoving and carrying. */
	public static final long[] VANILLA_NANOS = new long[2];
	public static final long[] MOTION_NANOS = new long[2];
	public static final long[] SHOVE_NANOS = new long[2];

	private CaravanCollisions() {
	}

	/** Server: the world's caravans forgotten with the world; the anti-flight check of the players standing on a caravan. */
	public static void init() {
		ServerWorldEvents.UNLOAD.register((server, world) -> clear(world));
		ServerTickEvents.END_SERVER_TICK.register(CaravanCollisions::serverTick);
	}

	private static void serverTick(MinecraftServer server) {
		for (ServerPlayerEntity player : server.getPlayerManager().getPlayerList()) {
			if (!player.hasVehicle() && !player.isSpectator() && !player.getAbilities().flying && supports(player)) {
				((ServerPlayNetworkHandlerAccessor) player.networkHandler).medievalships$setFloatingTicks(0);
			}
		}
	}

	// ------------------------------------------------------------------ tracking

	public static synchronized void track(CaravanEntity caravan) {
		World world = caravan.getEntityWorld();
		CaravanEntity[] current = BY_WORLD.getOrDefault(world, NONE);
		for (CaravanEntity c : current) {
			if (c == caravan) {
				return;
			}
		}
		if (world.isClient()) {
			// the client has one world at a time: the previous ones go (dimension change)
			BY_WORLD.keySet().removeIf(w -> w.isClient() && w != world);
		}
		CaravanEntity[] next = Arrays.stream(current).filter(c -> !c.isRemoved()).toArray(CaravanEntity[]::new);
		next = Arrays.copyOf(next, next.length + 1);
		next[next.length - 1] = caravan;
		BY_WORLD.put(world, next);
	}

	public static synchronized void untrack(CaravanEntity caravan) {
		World world = caravan.getEntityWorld();
		CaravanEntity[] current = BY_WORLD.get(world);
		if (current != null) {
			BY_WORLD.put(world, Arrays.stream(current).filter(c -> c != caravan && !c.isRemoved()).toArray(CaravanEntity[]::new));
		}
	}

	public static synchronized void clear(World world) {
		BY_WORLD.remove(world);
	}

	public static synchronized void clearClientWorlds() {
		BY_WORLD.keySet().removeIf(World::isClient);
	}

	/** The loaded caravans of a world (entries may be removed ones: check {@link Entity#isRemoved()}). */
	public static synchronized CaravanEntity[] caravans(World world) {
		return BY_WORLD.getOrDefault(world, NONE);
	}

	/** Are there caravans in this world, solid ones? (The hook's early way out: one read for a world without any.) */
	public static boolean any(World world) {
		return caravans(world).length > 0 && enabled();
	}

	public static boolean enabled() {
		return ConfigManager.server().caravanes.solid;
	}

	// ------------------------------------------------------------------ the movement hook

	/** Does this moving entity collide with the caravans at all (see the class comment)? */
	private static boolean wants(@Nullable Entity entity) {
		return !(entity instanceof ServerPlayerEntity) && !(entity instanceof ShipEntity) && !(entity instanceof CaravanEntity)
				&& (entity == null || !entity.noClip);
	}

	/**
	 * Adds the boxes of the caravans near a moving entity to its colliders (from {@code ShipCollisions}, the ships' hook).
	 *
	 * @return true if something was added
	 */
	public static boolean append(List<VoxelShape> out, @Nullable Entity entity, Box query, World world) {
		if (!wants(entity)) {
			return false;
		}
		CaravanEntity[] all = caravans(world);
		if (all.length == 0 || !enabled()) {
			return false;
		}
		int side = world.isClient() ? 1 : 0;
		Entity root = entity == null ? null : entity.getRootVehicle();
		double[] body = null;
		boolean added = false;
		for (CaravanEntity c : all) {
			Box camp1492 = c.isRemoved() ? null : c.bivouac149().broadBox(c); // 1.49.2 (équipe B): at the camp, its furniture and its horse far out
			if (c.isRemoved() || c == root || !(camp1492 != null ? camp1492 : c.getBoundingBox().expand(0.2)).intersects(query)) {
				continue; // the broad phase: its body and horse in one box
			}
			QUERIES[side]++;
			long t0 = System.nanoTime();
			if (body == null && entity != null) {
				// a collider the entity already overlaps by a hair still stops it (as for the hulls, see HullContact)
				Box own = entity.getBoundingBox();
				body = new double[] {own.minX, own.minY, own.minZ, own.maxX, own.maxY, own.maxZ};
			}
			double[] b = body;
			int before = out.size();
			CaravanHull.collect(c.solidBoxes(), query.minX, query.minY, query.minZ, query.maxX, query.maxY, query.maxZ, (x1, y1, z1, x2, y2, z2) -> {
				double[] k = HullContact.clip(b, new double[] {x1, y1, z1, x2, y2, z2});
				if (k != null) {
					out.add(VoxelShapes.cuboid(k[0], k[1], k[2], k[3], k[4], k[5]));
				}
			});
			// 1.49.2 (équipe B): the camp's solid furniture (the cot, the barrels, the table, the stools...)
			List<CaravanHull.OBox> props1492 = c.bivouac149().propBoxes(c);
			if (!props1492.isEmpty()) {
				CaravanHull.collect(props1492, query.minX, query.minY, query.minZ, query.maxX, query.maxY, query.maxZ, (x1, y1, z1, x2, y2, z2) -> {
					double[] k = HullContact.clip(b, new double[] {x1, y1, z1, x2, y2, z2});
					if (k != null) {
						out.add(VoxelShapes.cuboid(k[0], k[1], k[2], k[3], k[4], k[5]));
					}
				});
			}
			BOXES[side] += out.size() - before;
			added |= out.size() > before;
			NANOS[side] += System.nanoTime() - t0;
		}
		return added;
	}

	// ------------------------------------------------------------------ shoving and carrying

	/** May this entity be shoved and carried by a caravan (not riding, not a ship, not a still decoration)? */
	public static boolean movable(Entity e, CaravanEntity caravan) {
		if (e.isRemoved() || e.hasVehicle() || e.noClip || e.isSpectator() || e.getRootVehicle() == caravan) {
			return false;
		}
		return e instanceof LivingEntity || e instanceof ItemEntity || e instanceof ExperienceOrbEntity;
	}

	/**
	 * Shoves an entity out of a caravan's boxes ({@link CaravanHull#push}): true when it was moved. The shove is a move
	 * against the blocks (never into a wall), so somebody caught between a team and a wall stays where he is, unhurt.
	 */
	public static boolean shove(Entity e, List<CaravanHull.OBox> boxes, double vx, double vz) {
		Box b = e.getBoundingBox();
		double[] d = CaravanHull.push(boxes, b.minX, b.minY, b.minZ, b.maxX, b.maxY, b.maxZ, vx, vz);
		if (d == null) {
			return false;
		}
		if (d[1] > 0) {
			// onto the box it sank into: straight up (the collision code would refuse a move out of nothing)
			e.setPosition(e.getX(), e.getY() + d[1], e.getZ());
			if (e.getVelocity().y < 0) {
				e.setVelocity(e.getVelocity().x, 0, e.getVelocity().z);
			}
			e.setOnGround(true);
			e.fallDistance = 0;
		}
		if (d[0] != 0 || d[2] != 0) {
			e.move(MovementType.SHULKER_BOX, new Vec3d(d[0], 0, d[2]));
			Vec3d v = e.getVelocity();
			// a little of the team's way given to it, so it is not caught again at once
			e.setVelocity(v.x * 0.5 + d[0] * 0.3, v.y, v.z * 0.5 + d[2] * 0.3);
		}
		SHOVES[e.getEntityWorld().isClient() ? 1 : 0]++;
		return true;
	}

	/**
	 * Carries an entity standing on the top of the body (feet from a few hundredths under a box's top to {@code above} over
	 * it: a jump on the roof is carried too, over it) from the body's pose {@code before} to {@code after}: same spot of the
	 * roof, turned with it. True when carried.
	 */
	public static boolean carry(Entity e, CaravanEntity caravan, ShipPose before, ShipPose after, double above) {
		return carry(e, CaravanHull.boxes(caravan.spec(), before, 0, 0, false), before, after, above);
	}

	/** The same with the body's boxes at {@code before} (1.45.0: made once for every entity about a caravan). */
	public static boolean carry(Entity e, List<CaravanHull.OBox> was, ShipPose before, ShipPose after, double above) {
		double top = CaravanHull.standsOn(was, e.getX(), e.getY(), e.getZ(), e.getWidth() / 2, 0.08, above);
		if (Double.isNaN(top)) {
			return false;
		}
		double[] l = before.toLocal(e.getX(), e.getY(), e.getZ());
		double[] w = after.toWorld(l[0], l[1], l[2]);
		e.setPosition(w[0], w[1], w[2]);
		float dyaw = (float) ShipPose.wrapDegrees(after.yaw() - before.yaw());
		if (dyaw != 0) {
			e.setYaw(e.getYaw() + dyaw);
			if (e instanceof LivingEntity living) {
				living.setHeadYaw(living.getHeadYaw() + dyaw);
				living.setBodyYaw(living.bodyYaw + dyaw);
			}
		}
		CARRIED[e.getEntityWorld().isClient() ? 1 : 0]++;
		return true;
	}

	/** Server: after a caravan's tick, the mobs and items on its roof carried, those it moved into shoved out. */
	static void afterServerTick(ServerWorld world, CaravanEntity caravan, ShipPose before, ShipPose after) {
		if (!enabled()) {
			return;
		}
		boolean moved = !before.equals(after);
		Box area = caravan.getBoundingBox().expand(0.6, 1.0, 0.6);
		List<Entity> list = world.getOtherEntities(caravan, area, e -> !(e instanceof PlayerEntity) && movable(e, caravan));
		if (list.isEmpty()) {
			return;
		}
		List<CaravanHull.OBox> boxes = caravan.solidBoxes();
		List<CaravanHull.OBox> was = moved ? CaravanHull.boxes(caravan.spec(), before, 0, 0, false) : null;
		double vx = after.x() - before.x(), vz = after.z() - before.z();
		for (Entity e : list) {
			if (moved && carry(e, was, before, after, 0.6)) {
				continue;
			}
			shove(e, boxes, vx, vz);
		}
	}

	/** Does a caravan hold this player up (he stands on its body's boxes)? The server must not take him for a flying one. */
	public static boolean supports(Entity e) {
		if (!any(e.getEntityWorld())) {
			return false;
		}
		for (CaravanEntity c : caravans(e.getEntityWorld())) {
			// 1.49.2 (équipe B): standing on the camp's barrels, its table, its cot
			Box camp1492 = c.isRemoved() ? null : c.bivouac149().broadBox(c);
			if (camp1492 != null && camp1492.intersects(e.getBoundingBox())
					&& !Double.isNaN(CaravanHull.standsOn(c.bivouac149().propBoxes(c), e.getX(), e.getY(), e.getZ(), e.getWidth() / 2 + 0.06, 0.3, 0.6))) {
				return true;
			}
			if (c.isRemoved() || !c.getBoundingBox().expand(1.0).intersects(e.getBoundingBox())) {
				continue;
			}
			if (!Double.isNaN(CaravanHull.standsOn(c.solidBoxes(), e.getX(), e.getY(), e.getZ(), e.getWidth() / 2 + 0.06, 0.3, 0.6))) {
				return true;
			}
		}
		return false;
	}

	/**
	 * {queries, boxes, shoves, carried, collision nanoseconds, caravan tick nanoseconds, caravan ticks, their vanilla part,
	 * motion part, shoving and carrying part} of a side ({@code client}: the client's world).
	 */
	public static long[] stats(boolean client) {
		int i = client ? 1 : 0;
		return new long[] {QUERIES[i], BOXES[i], SHOVES[i], CARRIED[i], NANOS[i], TICK_NANOS[i], TICKS[i], VANILLA_NANOS[i], MOTION_NANOS[i], SHOVE_NANOS[i]};
	}
}
