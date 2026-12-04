package fr.medievalships.client.tentes;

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

import fr.medievalships.client.SeatPicker;
import fr.medievalships.core.Seating;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TenteSpec;
import fr.medievalships.core.TenteTypes;
import fr.medievalships.network.TenteUsePayload;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;

/**
 * Client-side picking of the war tents' beds and anvils (1.41.0), at the moment of a right click: the look ray against a box
 * around each bed (the mattress, along its yaw) and each anvil box of the tents near the player, within {@link #RANGE}; a hit
 * nearer than what vanilla aims at (the props' invisible anchor block excepted) and than a seat of the seats' picker sends
 * a {@link TenteUsePayload}; the server checks it again. Nothing while riding, in spectator mode, or when the server does not
 * know the payload.
 */
public final class TentesPicker {
	public static final double RANGE = 4.5;
	/** The last part picked (tests): its anchor, kind and index. */
	public record Target(BlockPos anchor, int kind, int index, double distance) {
	}

	private TentesPicker() {
	}

	/** The bed or anvil under the crosshair now, or null. */
	@Nullable
	public static Target pick(MinecraftClient client) {
		ClientPlayerEntity player = client.player;
		Entity camera = client.getCameraEntity();
		if (player == null || client.world == null || camera != player || player.hasVehicle() || player.isSpectator()) {
			return null;
		}
		Vec3d eye = camera.getCameraPosVec(1f);
		Vec3d look = camera.getRotationVec(1f);
		double max = RANGE;
		HitResult hit = client.crosshairTarget;
		if (hit != null && hit.getType() != HitResult.Type.MISS
				&& !(hit instanceof BlockHitResult b && client.world.getBlockState(b.getBlockPos()).getBlock() instanceof TentBlock)) {
			max = Math.min(max, hit.getPos().distanceTo(eye));
		}
		double reach = RANGE + 12; // a tent's beds may lie far from its anchor
		Target best = null;
		for (TentCollisions.Placed p : TentCollisions.nearby(client.world,
				new Box(eye.x - reach, eye.y - reach, eye.z - reach, eye.x + reach, eye.y + reach, eye.z + reach))) {
			if (!TenteTypes.contains(p.type())) {
				continue;
			}
			TenteSpec spec = TenteTypes.spec(p.type());
			BlockPos a = p.pos();
			List<TenteSpec.Bed> beds = spec.beds(p.quarter());
			for (int i = 0; i < beds.size(); i++) {
				double t = Seating.rayBox(eye.x, eye.y, eye.z, look.x, look.y, look.z, bedBox(a, beds.get(i)), max);
				if (!Double.isNaN(t) && (best == null || t < best.distance())) {
					best = new Target(a, TenteUsePayload.BED, i, t);
				}
			}
			List<TentType.Box> anvils = spec.anvils(p.quarter());
			for (int i = 0; i < anvils.size(); i++) {
				TentType.Box b = anvils.get(i);
				double[] box = {a.getX() + 0.5 + b.x0(), a.getY() + b.y0(), a.getZ() + 0.5 + b.z0(), a.getX() + 0.5 + b.x1(), a.getY() + b.y1(),
						a.getZ() + 0.5 + b.z1()};
				double t = Seating.rayBox(eye.x, eye.y, eye.z, look.x, look.y, look.z, box, max);
				if (!Double.isNaN(t) && (best == null || t < best.distance())) {
					best = new Target(a, TenteUsePayload.ANVIL, i, t);
				}
			}
		}
		return best;
	}

	/** The pick box of a turned bed (world): the mattress, 2 long along its yaw and 1 wide, from 0.6 below its top to 0.25 above. */
	public static double[] bedBox(BlockPos a, TenteSpec.Bed b) {
		double cx = a.getX() + 0.5 + b.x(), cy = a.getY() + b.y(), cz = a.getZ() + 0.5 + b.z();
		double[] f = Seating.facing(b.yaw());
		double hx = Math.abs(f[0]) * 1.0 + Math.abs(f[1]) * 0.5, hz = Math.abs(f[1]) * 1.0 + Math.abs(f[0]) * 0.5;
		return new double[] {cx - hx, cy - 0.6, cz - hz, cx + hx, cy + 0.25, cz + hz};
	}

	/** A right click: sends the use of the bed or anvil under the crosshair, if any (and nearer than a seat). */
	public static boolean use(MinecraftClient client, ClientPlayerEntity player) {
		if (player.hasVehicle() || !ClientPlayNetworking.canSend(TenteUsePayload.ID)) {
			return false;
		}
		Target t = pick(client);
		if (t == null) {
			return false;
		}
		SeatPicker.Target seat = SeatPicker.current();
		if (seat != null && seat.distance() < t.distance()) {
			return false; // the seat is nearer: the seats' picker takes the click
		}
		ClientPlayNetworking.send(new TenteUsePayload(t.anchor(), t.kind(), t.index()));
		return true;
	}
}
