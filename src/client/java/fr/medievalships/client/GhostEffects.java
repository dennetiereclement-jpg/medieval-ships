package fr.medievalships.client;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.util.math.random.Random;

import fr.medievalships.core.GhostShips;
import fr.medievalships.core.HullShape;
import fr.medievalships.core.ShipGeometry;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.Ships;
import fr.medievalships.entity.ShipEntity;

/**
 * Client effects of the ghost ships (1.35.0), vanilla particles only, a few per tick: souls and blue-green glints along
 * the waterline and round the sails, a low pale mist drifting slowly about the hull, all a little stronger at night,
 * and now and then a faint spectral chime. Nothing on the server, nothing beyond {@link GhostShips#EFFECT_RANGE} blocks
 * of the hull, nothing with the "minimal" particle setting and half as much with "decreased".
 */
public final class GhostEffects {
	/** Particles spawned so far by these effects on this client (the in-game test reads it). */
	public static long spawned;

	private GhostEffects() {
	}

	public static void tick(ClientWorld world, ShipEntity ship, ClientPlayerEntity player) {
		if (player == null || !Ships.isGhost(ship.shipType())) {
			return;
		}
		ShipPose pose = ship.pose();
		ShipGeometry g = ship.geometry();
		double[] eye = pose.toLocal(player.getX(), player.getEyeY(), player.getZ());
		if (GhostShips.distanceToHull(g, eye[0], eye[1], eye[2]) > GhostShips.EFFECT_RANGE) {
			return;
		}
		int particles = MinecraftClient.getInstance().options.getParticles().getValue().ordinal();
		double night = GhostShips.night(world.getTimeOfDay());
		Random r = world.random;
		HullShape hull = g.hull();
		double water = hull.waterlineY;
		// souls and glints along the waterline, on both sides of the hull
		if (r.nextDouble() < GhostShips.chance(0.35, 2.0, night, particles)) {
			double z = (r.nextDouble() * 2 - 1) * hull.halfLength * 0.92;
			double side = r.nextBoolean() ? 1 : -1;
			double[] w = pose.toWorld(side * (hull.halfWidth(z) + 0.15 + r.nextDouble() * 0.3), water + 0.1 + r.nextDouble() * 0.5, z);
			if (r.nextInt(4) == 0) {
				world.addParticleClient(r.nextBoolean() ? ParticleTypes.SOUL : ParticleTypes.SCULK_SOUL, w[0], w[1], w[2], 0, 0.02, 0);
				spawned++;
			} else {
				double[] out = pose.dirToWorld(side * 0.01, 0.01, 0);
				world.addParticleClient(ParticleTypes.GLOW, w[0], w[1], w[2], out[0], out[1], out[2]);
				spawned++;
			}
		}
		// glints round the sails
		if (!g.masts().isEmpty() && r.nextDouble() < GhostShips.chance(0.2, 2.0, night, particles)) {
			ShipGeometry.Mast mast = g.masts().get(r.nextInt(g.masts().size()));
			double y = mast.bottom() + 2.0 + r.nextDouble() * Math.max(0.5, mast.top() - mast.bottom() - 3.0);
			double[] w = pose.toWorld(mast.x() + (r.nextDouble() * 2 - 1) * 2.0, y, mast.z() + (r.nextDouble() * 2 - 1) * 2.5);
			world.addParticleClient(r.nextInt(5) == 0 ? ParticleTypes.SOUL : ParticleTypes.GLOW, w[0], w[1], w[2], 0, -0.01, 0);
			spawned++;
		}
		// a low pale mist about the hull: long-lived puffs that hardly rise, few of them
		if (r.nextDouble() < GhostShips.chance(0.05, 2.2, night, particles)) {
			double z = (r.nextDouble() * 2 - 1) * (hull.halfLength + 1.5);
			double side = r.nextBoolean() ? 1 : -1;
			double x = side * (hull.halfWidth(Math.max(-hull.halfLength, Math.min(hull.halfLength, z))) + 0.6 + r.nextDouble() * 2.5);
			double[] w = pose.toWorld(x, water + 0.25, z);
			double[] drift = pose.dirToWorld(side * 0.004, 0.0, (r.nextDouble() - 0.5) * 0.006);
			world.addParticleClient(ParticleTypes.CAMPFIRE_COSY_SMOKE, w[0], w[1], w[2], drift[0], 0.003, drift[2]);
			spawned++;
		}
		// a faint spectral chime now and then (about every 20 s, half as often by day)
		if (r.nextInt(night > 0.5 ? 400 : 800) == 0) {
			double[] w = pose.toWorld(0, hull.mainDeckY + 2.0, 0);
			world.playSoundClient(w[0], w[1], w[2], SoundEvents.BLOCK_AMETHYST_BLOCK_CHIME, SoundCategory.NEUTRAL, 0.35f, 0.5f + r.nextFloat() * 0.1f,
					false);
		}
	}
}
