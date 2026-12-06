package fr.medievalships.client.caravan;

import net.minecraft.client.MinecraftClient;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.math.random.Random;
import net.minecraft.world.World;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.data.ConfigManager;

/**
 * The caravans' themed particles (1.42.0, client): their descriptor's emitters ({@code "particles"}: chimney smoke, steam,
 * magic sparks, turquoise glow, embers, fireflies), discreet, only within the settings' effects distance, scaled by
 * {@code particleChance}. Called by each caravan's client tick ({@link CaravanEntity#clientTicker}).
 */
public final class CaravanEffects {
	private CaravanEffects() {
	}

	public static void tick(CaravanEntity c) {
		CaravanSettings s = ConfigManager.server().caravanes;
		CaravanSpec spec = c.spec();
		if (!s.particles || s.particleChance <= 0 || spec.particles().isEmpty()) {
			return;
		}
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc.gameRenderer == null || mc.gameRenderer.getCamera() == null) {
			return;
		}
		Vec3d cam = mc.gameRenderer.getCamera().getCameraPos();
		double far = s.effectsDistance;
		if (cam.squaredDistanceTo(c.getX(), c.getY(), c.getZ()) > far * far) {
			return;
		}
		World world = c.getEntityWorld();
		Random r = world.getRandom();
		ShipPose pose = c.pose();
		double speed = c.forwardSpeed();
		double fx = -Math.sin(Math.toRadians(c.getYaw())), fz = Math.cos(Math.toRadians(c.getYaw()));
		for (CaravanSpec.Particle p : spec.particles()) {
			double chance = Math.min(1.0, p.rate() / 20.0 * s.particleChance);
			if (r.nextDouble() >= chance) {
				continue;
			}
			double[] w = pose.toWorld(p.x(), p.y(), p.z());
			// the wind of the movement: what leaves the caravan drifts back
			double drift = -speed * 0.6;
			double vx = fx * drift, vz = fz * drift;
			ParticleEffect effect;
			double vy;
			double spread = 0.08;
			switch (p.kind()) {
				case "vapeur" -> {
					effect = r.nextInt(3) == 0 ? ParticleTypes.CLOUD : ParticleTypes.WHITE_SMOKE;
					vy = 0.06 + r.nextDouble() * 0.03;
				}
				case "magie" -> {
					effect = r.nextInt(4) == 0 ? ParticleTypes.WITCH : ParticleTypes.ENCHANT;
					vy = 0.01;
					spread = 0.3;
				}
				case "turquoise" -> {
					effect = ParticleTypes.GLOW;
					vy = 0.01;
					spread = 0.25;
				}
				case "braises" -> {
					effect = r.nextInt(5) == 0 ? ParticleTypes.LAVA : ParticleTypes.SMALL_FLAME;
					vy = 0.02 + r.nextDouble() * 0.02;
					spread = 0.15;
				}
				case "lucioles" -> {
					effect = ParticleTypes.END_ROD;
					vy = 0.005;
					spread = 0.6;
					vx += (r.nextDouble() - 0.5) * 0.02;
					vz += (r.nextDouble() - 0.5) * 0.02;
				}
				default -> {
					effect = r.nextInt(4) == 0 ? ParticleTypes.LARGE_SMOKE : ParticleTypes.SMOKE;
					vy = 0.04 + r.nextDouble() * 0.02;
				}
			}
			world.addParticleClient(effect, w[0] + (r.nextDouble() - 0.5) * spread, w[1] + (r.nextDouble() - 0.5) * spread * 0.5,
					w[2] + (r.nextDouble() - 0.5) * spread, vx, vy, vz);
		}
	}
}
