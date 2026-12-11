package fr.medievalships.client.caravan;

import java.util.List;

import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.util.hit.EntityHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.caravan.CaravanBivouac;
import fr.medievalships.caravan.CaravanCollisions;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCamp;
import fr.medievalships.core.caravan.CaravanCampProps;
import fr.medievalships.network.CampUsePayload;

/**
 * 1.49.2 (équipe B): a right click on a piece of a caravan's camp (the cot, a stool or a log, a barrel, the pot or the
 * spit): the look from the eye is tested, at the click only, against the pieces of the camps about the player (each in
 * its caravan's frame, as both sides know them, {@link CaravanCampProps#pick}); the nearest within reach, nearer than
 * what the game aims at (a block, another entity; not the caravan itself) and not behind the body, is sent to the server
 * ({@link CampUsePayload}), which checks it again. Nothing is picked while riding, sneaking or in spectator mode, nor when
 * the server does not know the payload.
 */
public final class CampPicker {
	private CampPicker() {
	}

	/** A right click: true when a piece was clicked (the game's own use is then skipped). */
	public static boolean use(MinecraftClient mc, ClientPlayerEntity player) {
		if (player.hasVehicle() || player.isSneaking() || player.isSpectator() || mc.world == null || mc.getCameraEntity() != player
				|| !ClientPlayNetworking.canSend(CampUsePayload.ID)) {
			return false;
		}
		CaravanEntity[] all = CaravanCollisions.caravans(mc.world);
		if (all.length == 0) {
			return false;
		}
		Vec3d eye = player.getCameraPosVec(1f);
		Vec3d look = player.getRotationVec(1f);
		double max = CaravanCampProps.REACH;
		HitResult hit = mc.crosshairTarget;
		if (hit != null && hit.getType() != HitResult.Type.MISS && !(hit instanceof EntityHitResult e && e.getEntity() instanceof CaravanEntity)) {
			max = Math.min(max, hit.getPos().distanceTo(eye) + 0.05); // a nearer wall, block or creature hides the pieces behind it
		}
		CaravanEntity best = null;
		int bestIndex = -1;
		double bestT = max;
		double[] t = new double[1];
		for (CaravanEntity c : all) {
			if (c.isRemoved() || c.squaredDistanceTo(eye) > 18 * 18) {
				continue;
			}
			CaravanBivouac b = c.bivouac149();
			CaravanCamp.State s = b.state(c);
			if (s.phase() != CaravanCamp.UP || !s.furnished()) {
				continue;
			}
			List<CaravanCampProps.Prop> props = b.props(c);
			if (props.isEmpty()) {
				continue;
			}
			ShipPose pose = c.pose();
			double[] e = pose.toLocal(eye.x, eye.y, eye.z);
			double[] f = pose.toLocal(eye.x + look.x, eye.y + look.y, eye.z + look.z);
			double dx = f[0] - e[0], dy = f[1] - e[1], dz = f[2] - e[2];
			int i = CaravanCampProps.pick(props, e[0], e[1], e[2], dx, dy, dz, bestT, t);
			if (i < 0) {
				continue;
			}
			// the body hides the pieces behind it (its boxes, its frame)
			double len = Math.sqrt(dx * dx + dy * dy + dz * dz);
			if (CaravanCampProps.hitBody(c.spec().boxes(), e[0], e[1], e[2], dx / len, dy / len, dz / len, bestT) < t[0]) {
				continue;
			}
			best = c;
			bestIndex = i;
			bestT = t[0];
		}
		if (best == null) {
			return false;
		}
		ClientPlayNetworking.send(new CampUsePayload(best.getId(), bestIndex));
		return true;
	}
}
