package fr.medievalships.client;

import java.util.List;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.entity.Entity;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.bataille.SiegeCarrying;
import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.SiegeStock;
import fr.medievalships.core.TentType;
import fr.medievalships.necro.NecroBlockEntity;
import fr.medievalships.network.SiegeInteractPayload;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;

/**
 * The client side of the interactive siege (1.41.0): every frame, after vanilla computed the crosshair target, the look ray
 * is tested against the collision boxes of the siege engines and stocks near the player, their stock zones and (for an
 * engine) its whole extent ({@link #update}); a right click on one ({@link #use}, empty main hand) is sent to the server as
 * a {@link SiegeInteractPayload} — fire, reload with the ammunition carried, Shift + right click to take or let go of the
 * engine, take an ammunition from a stock — and the vanilla use is skipped. While carrying an ammunition: every right click
 * is the siege's (Shift + right click on the ground lays it down), nothing else is used and nothing attacked. While turning
 * an engine: a right click fires it wherever the player looks, Shift + right click or Esc (the game menu) lets go of it.
 */
public final class SiegeClient {
	/** What the crosshair is on: an engine (zone -1) or a stock zone, the point hit, its distance. */
	public record Target(BlockPos anchor, int zone, Vec3d hit, double distance) {
	}

	@Nullable
	private static Target current;
	/** Tests: siege clicks sent since start. */
	public static long sent;

	private SiegeClient() {
	}

	@Nullable
	public static Target current() {
		return current;
	}

	private static boolean enabled(MinecraftClient client) {
		return client.player != null && client.world != null && ClientPlayNetworking.canSend(SiegeInteractPayload.ID);
	}

	/** Called after vanilla computed the crosshair target, every frame. */
	public static void update(MinecraftClient client, float tickDelta) {
		current = null;
		ClientPlayerEntity player = client.player;
		Entity camera = client.getCameraEntity();
		if (player == null || client.world == null || camera != player || player.isSpectator() || player.hasVehicle() || !TentCollisions.any(client.world)) {
			return;
		}
		Vec3d eye = camera.getCameraPosVec(tickDelta);
		Vec3d look = camera.getRotationVec(tickDelta);
		double range = Math.max(player.getBlockInteractionRange(), player.getEntityInteractionRange());
		double max = range;
		HitResult hit = client.crosshairTarget;
		if (hit != null && hit.getType() != HitResult.Type.MISS && !(hit instanceof BlockHitResult b
				&& client.world.getBlockState(b.getBlockPos()).getBlock() instanceof TentBlock)) {
			// a wall, a mob... nearer hides what is behind it
			max = Math.min(max, hit.getPos().distanceTo(eye));
		}
		Vec3d end = eye.add(look.multiply(range + 0.5));
		double reach = range + 8.0;
		Target best = null;
		for (TentCollisions.Placed p : TentCollisions.nearby(client.world, new Box(eye.x - reach, eye.y - reach, eye.z - reach, eye.x + reach,
				eye.y + reach, eye.z + reach))) {
			TentType type = p.type();
			boolean engine = BatailleTypes.engine(type) != null;
			List<SiegeStock.Zone> zones = BatailleTypes.stocks(type);
			if (!engine && zones.isEmpty()) {
				continue;
			}
			// the stock zones first (they say what is taken), then the solid parts, then (an engine) its whole extent
			for (int z = 0; z < zones.size(); z++) {
				TentType.Box b = TentType.rotate(zones.get(z).box(), p.quarter());
				Box world = new Box(p.pos().getX() + 0.5 + b.x0(), p.pos().getY() + b.y0(), p.pos().getZ() + 0.5 + b.z0(), p.pos().getX() + 0.5 + b.x1(),
						p.pos().getY() + b.y1(), p.pos().getZ() + 0.5 + b.z1());
				best = closer(best, p.pos(), z, world, eye, end, max);
			}
			if (engine) {
				Target body = null;
				for (Box b : p.boxes()) {
					body = closer(body, p.pos(), -1, b.expand(0.05), eye, end, max);
				}
				if (body == null) {
					body = closer(null, p.pos(), -1, p.extent(), eye, end, max);
				}
				if (body != null && (best == null || body.distance() < best.distance() - 0.01)) {
					best = body;
				}
			}
		}
		current = best;
	}

	@Nullable
	private static Target closer(@Nullable Target best, BlockPos anchor, int zone, Box box, Vec3d eye, Vec3d end, double max) {
		Vec3d at = box.contains(eye) ? eye : box.raycast(eye, end).orElse(null);
		if (at == null) {
			return best;
		}
		double d = at.distanceTo(eye);
		if (d > max || (best != null && best.distance() <= d)) {
			return best;
		}
		return new Target(anchor, zone, at, d);
	}

	/** The engine this player turns (its anchor), or null: the one whose synced pilot he is, near him. */
	@Nullable
	public static BlockPos controlled(MinecraftClient client) {
		ClientPlayerEntity player = client.player;
		if (player == null || client.world == null) {
			return null;
		}
		String me = player.getUuidAsString();
		double r = 16;
		for (TentCollisions.Placed p : TentCollisions.nearby(client.world, player.getBoundingBox().expand(r))) {
			if (BatailleTypes.engine(p.type()) != null && client.world.getBlockEntity(p.pos()) instanceof NecroBlockEntity be && me.equals(be.pilot())) {
				return p.pos();
			}
		}
		return null;
	}

	private static void send(BlockPos anchor, int action, int zone, Vec3d at) {
		ClientPlayNetworking.send(new SiegeInteractPayload(anchor, action, zone, (float) at.x, (float) at.y, (float) at.z));
		sent++;
	}

	/**
	 * A right click (from {@code MinecraftClient#doItemUse}): true when the siege took it (the vanilla use skipped). While
	 * carrying an ammunition the siege takes every right click.
	 */
	public static boolean use(MinecraftClient client) {
		ClientPlayerEntity player = client.player;
		if (!enabled(client) || player.isSpectator()) {
			return false;
		}
		boolean sneak = player.isSneaking();
		boolean carrying = SiegeCarrying.carrying(player);
		BlockPos pilot = controlled(client);
		if (pilot != null && !carrying) {
			send(pilot, sneak ? SiegeInteractPayload.SNEAK_USE : SiegeInteractPayload.USE, -1, Vec3d.ofCenter(pilot));
			return true;
		}
		Target t = current;
		if (t != null && (carrying || player.getMainHandStack().isEmpty())) {
			send(t.anchor(), sneak ? SiegeInteractPayload.SNEAK_USE : SiegeInteractPayload.USE, t.zone(), t.hit());
			current = null;
			return true;
		}
		if (carrying) {
			if (sneak && client.crosshairTarget instanceof BlockHitResult b && b.getType() == HitResult.Type.BLOCK) {
				send(b.getBlockPos(), SiegeInteractPayload.DROP, -1, b.getPos());
			}
			return true; // nothing else is used with the arms full
		}
		return false;
	}

	/** A left click (from {@code MinecraftClient#doAttack}): refused while carrying an ammunition (true: skipped). */
	public static boolean attack(MinecraftClient client) {
		return client.player != null && SiegeCarrying.carrying(client.player);
	}

	/**
	 * Every client tick: a screen opened while turning an engine lets go of it — Esc (the game menu), but also the inventory
	 * or the chat: the pilot has left his engine.
	 */
	public static void tick(MinecraftClient client) {
		if (client.currentScreen != null && enabled(client)) {
			BlockPos pilot = controlled(client);
			if (pilot != null && !released.equals(pilot)) {
				send(pilot, SiegeInteractPayload.RELEASE, -1, Vec3d.ofCenter(pilot));
				released = pilot;
			}
		} else if (client.currentScreen == null) {
			released = BlockPos.ORIGIN.down(10000);
		}
	}

	/** The engine a release was sent for during the open menu (one release per opening). */
	private static BlockPos released = BlockPos.ORIGIN.down(10000);
}
