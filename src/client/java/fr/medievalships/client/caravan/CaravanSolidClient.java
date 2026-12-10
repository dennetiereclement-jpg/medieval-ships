package fr.medievalships.client.caravan;

import java.util.HashMap;
import java.util.Map;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.client.world.ClientWorld;

import fr.medievalships.caravan.CaravanCollisions;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.core.ShipPose;

/**
 * 1.44.0: the solid caravans for this client's own player ({@link CaravanCollisions}), after every entity of the world has
 * ticked (as the ships carry him on their decks, {@code ClientShipEvents}): standing (or jumping) on a caravan's roof, he is
 * carried along by its exact movement since the previous tick; caught by a team moving into him, he is shoved out of its
 * boxes, aside of its path when it comes at him. His collisions against its boxes are the movement hook's.
 */
public final class CaravanSolidClient {
	/** The pose of each caravan at the previous tick (by entity id). */
	private static final Map<Integer, ShipPose> LAST = new HashMap<>();
	/** How high over a roof a jumping player is still carried (blocks: a jump is about 1.25). */
	private static final double JUMP = 1.6;

	private CaravanSolidClient() {
	}

	public static void endWorldTick(ClientWorld world) {
		CaravanEntity[] all = CaravanCollisions.caravans(world);
		if (all.length == 0) {
			LAST.clear();
			return;
		}
		ClientPlayerEntity player = MinecraftClient.getInstance().player;
		boolean on = CaravanCollisions.enabled();
		for (CaravanEntity c : all) {
			if (c.isRemoved()) {
				continue;
			}
			ShipPose now = c.pose();
			ShipPose last = LAST.put(c.getId(), now);
			if (player != null && player.isSleeping()) {
				continue; // 1.49.0 (équipe B): lying in a camping caravan for the night, not shoved out of it
			}
			// 1.49.2 (équipe B): out of the camp's furniture (a barrel, the cot set where he stood)
			if (on && player != null && !player.hasVehicle() && !player.isSpectator() && !player.noClip && player.getEntityWorld() == world) {
				net.minecraft.util.math.Box camp1492 = c.bivouac149().broadBox(c);
				if (camp1492 != null && camp1492.intersects(player.getBoundingBox())) {
					java.util.List<fr.medievalships.core.caravan.CaravanHull.OBox> props1492 = c.bivouac149().propBoxes(c);
					if (!props1492.isEmpty()) {
						CaravanCollisions.shove(player, props1492, 0, 0);
					}
				}
			}
			if (!on || player == null || player.hasVehicle() || player.isSpectator() || player.noClip || player.getEntityWorld() != world
					|| !c.getBoundingBox().expand(2.0).intersects(player.getBoundingBox())) {
				continue;
			}
			if (last != null && !last.equals(now) && CaravanCollisions.carry(player, c, last, now, JUMP)) {
				continue;
			}
			double vx = last == null ? 0 : now.x() - last.x(), vz = last == null ? 0 : now.z() - last.z();
			CaravanCollisions.shove(player, c.solidBoxes(), vx, vz);
		}
		if (world.getTime() % 100 == 0) {
			LAST.keySet().removeIf(id -> !(world.getEntityById(id) instanceof CaravanEntity ce) || ce.isRemoved());
		}
	}

	public static void clear() {
		LAST.clear();
		CaravanCollisions.clearClientWorlds();
	}
}
