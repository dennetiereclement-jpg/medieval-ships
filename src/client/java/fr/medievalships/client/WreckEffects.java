package fr.medievalships.client;

import java.util.List;
import java.util.Set;
import java.util.TreeSet;

import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.DustColorTransitionParticleEffect;
import net.minecraft.particle.DustParticleEffect;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.tag.FluidTags;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.sound.SoundEvents;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.random.Random;
import net.minecraft.world.World;

import fr.medievalships.client.render.NecroRig;
import fr.medievalships.client.render.WreckModels;
import fr.medievalships.client.render.WreckRenderer;
import fr.medievalships.client.render.WreckRig;
import fr.medievalships.core.NecroAnimation;
import fr.medievalships.core.TentType;
import fr.medievalships.core.WreckPatch;
import fr.medievalships.core.WreckSettings;
import fr.medievalships.core.WreckTypes;
import fr.medievalships.wreck.WreckBlockEntity;

/**
 * The wrecks' effects on the client (1.38.0), from their block entity's client ticker, discreet and cheap: only for a wreck
 * within {@code effectsDistance} blocks of the player (32 by default, the {@code wrecks} settings), nothing on the server.
 * Particles at the {@code fx_*} points of the wreck's model (posed like the model): bubbles rising (the sunken variant, and
 * any wreck whose point is under water), leaves falling and insects (jungle), mist creeping (classic and cursed), spectral
 * flames and sparks of the cursed variant's colour (blood red, unholy green, necrotic violet, spectral turquoise), drops,
 * souls; at most a few a second per wreck ({@code particleChance} times the decorations' budget, 40 % of it with the
 * particles "decreased", none "minimal" or with {@code particles} off). Rare quiet sounds: old wood creaking now and then
 * (every wreck, 30 to 90 s apart), whispers for the cursed ones (60 to 150 s apart); off with {@code sounds}.
 */
public final class WreckEffects {
	/** Particles and sounds played so far by these effects on this client (the in-game test reads them). */
	public static long spawned, sounds, bubbles;
	/** The sounds played so far, as "ship variant: sound id" (the in-game test logs them). */
	public static final Set<String> PLAYED = new TreeSet<>();
	/** Tests only: the next sounds come within a few seconds instead of a minute or more. */
	public static volatile boolean promptSounds;

	private WreckEffects() {
	}

	/** Hands the wrecks' client ticker to these effects. */
	public static void install() {
		WreckBlockEntity.clientEffects = WreckEffects::tick;
	}

	private static void tick(WreckBlockEntity be) {
		MinecraftClient mc = MinecraftClient.getInstance();
		World world = be.getWorld();
		if (world == null || mc.player == null || mc.world != world) {
			return;
		}
		TentType type = be.tentType();
		WreckTypes.Ship ship = WreckTypes.shipOf(type);
		WreckTypes.Variant v = WreckTypes.variantOf(type);
		if (ship == null || v == null || !WreckTypes.available(type)) {
			return;
		}
		WreckSettings s = WreckRenderer.settings();
		if (!s.particles && !s.sounds) {
			return;
		}
		BlockPos pos = be.getPos();
		int q = be.quarter();
		TentType.Box e = type.extent(q);
		double ax = pos.getX() + 0.5, ay = pos.getY(), az = pos.getZ() + 0.5;
		double cx = ax + (e.x0() + e.x1()) / 2, cz = az + (e.z0() + e.z1()) / 2;
		double far = s.effectsDistance + Math.max(e.width(), e.depth()) / 2;
		if (mc.player.squaredDistanceTo(cx, ay + 2.0, cz) > far * far) {
			return;
		}
		Random r = world.random;
		if (s.particles && s.particleChance > 0) {
			WreckModels.Entry entry = WreckModels.ready(ship.id()) ? WreckModels.get(ship.id()) : null;
			List<WreckRig.Point> points = entry == null ? List.of() : entry.rig().points;
			WreckPatch.Pose pose = entry == null ? WreckPatch.Pose.NONE : entry.pose();
			int count = 0;
			for (WreckRig.Point p : points) {
				count += p.emitsFor(v) ? 1 : 0;
			}
			int mode = mc.options.getParticles().getValue().ordinal();
			double chance = NecroAnimation.chancePerTick(Math.max(1, count), mode, 1.0) * s.particleChance;
			for (WreckRig.Point p : points) {
				if (chance > 0 && p.emitsFor(v) && r.nextDouble() < chance) {
					double[] l = pose.apply(p.x(), p.y(), p.z());
					double[] w = TentType.rotate(l[0], l[2], q);
					emit(world, p.kind(), v, ax + w[0], ay + l[1], az + w[1], r);
				}
			}
			// a wreck under water: bubbles escaping from its hull now and then, whatever its variant
			if (be.underWater() && chance > 0 && r.nextDouble() < chance * 2) {
				double x = ax + e.x0() + r.nextDouble() * e.width(), z = az + e.z0() + r.nextDouble() * e.depth();
				double y = ay + r.nextDouble() * Math.min(4.0, e.y1());
				emit(world, NecroRig.Fx.BUBBLE, v, x, y, z, r);
			}
		}
		if (s.sounds) {
			long now = world.getTime();
			if (be.nextSound == 0 || now < be.nextSound - 4 * 1800) {
				be.nextSound = now + (long) (r.nextDouble() * 1800);
			} else if (now >= be.nextSound) {
				// old wood creaking, deeper under water
				SoundEvent creak = r.nextBoolean() ? SoundEvents.BLOCK_WOODEN_TRAPDOOR_OPEN : SoundEvents.BLOCK_WOODEN_DOOR_CLOSE;
				play(world, ship.id() + " " + v.key(), creak, cx, ay + 2.0, cz, 0.22f, (be.underWater() ? 0.35f : 0.5f) + r.nextFloat() * 0.12f);
				be.nextSound = now + 600 + r.nextInt(1200);
			}
			if (v.cursed()) {
				if (be.nextWhisper == 0) {
					be.nextWhisper = now + 400 + r.nextInt(2400);
				} else if (now >= be.nextWhisper) {
					SoundEvent whisper = r.nextInt(3) == 0 ? SoundEvents.BLOCK_SCULK_SENSOR_CLICKING : SoundEvents.ENTITY_VEX_AMBIENT;
					play(world, ship.id() + " " + v.key(), whisper, cx, ay + 3.0, cz, 0.16f, 0.4f + r.nextFloat() * 0.12f);
					be.nextWhisper = now + 1200 + r.nextInt(1800);
				}
			}
			if (promptSounds) {
				be.nextSound = Math.min(be.nextSound, now + 20 + r.nextInt(40));
				if (v.cursed()) {
					be.nextWhisper = Math.min(be.nextWhisper, now + 30 + r.nextInt(40));
				}
			}
		}
	}

	/** Is this point in water (a bubble rises there, a flame does not burn)? */
	private static boolean wet(World world, double x, double y, double z) {
		return world.getFluidState(BlockPos.ofFloored(x, y, z)).isIn(FluidTags.WATER);
	}

	private static void emit(World world, NecroRig.Fx kind, WreckTypes.Variant v, double x, double y, double z, Random r) {
		x += (r.nextDouble() - 0.5) * 0.3;
		z += (r.nextDouble() - 0.5) * 0.3;
		boolean wet = wet(world, x, y, z);
		int col = v.cursed() ? v.primary() : 0xB8C8C0;
		switch (kind) {
			case BUBBLE -> {
				if (wet) {
					add(world, r.nextInt(3) == 0 ? ParticleTypes.BUBBLE_COLUMN_UP : ParticleTypes.BUBBLE, x, y, z, 0, 0.08, 0);
					bubbles++;
				} else {
					add(world, ParticleTypes.DRIPPING_WATER, x, y, z, 0, 0, 0);
				}
			}
			case LEAF -> add(world, new BlockStateParticleEffect(ParticleTypes.FALLING_DUST, Blocks.JUNGLE_LEAVES.getDefaultState()), x, y, z, 0, 0, 0);
			case INSECT -> add(world, r.nextInt(3) == 0 ? new DustParticleEffect(0xE8F27A, 0.5f) : new DustParticleEffect(0x221C12, 0.4f),
					x + (r.nextDouble() - 0.5) * 0.8, y + r.nextDouble() * 0.4, z + (r.nextDouble() - 0.5) * 0.8, (r.nextDouble() - 0.5) * 0.8,
					(r.nextDouble() - 0.5) * 0.4, (r.nextDouble() - 0.5) * 0.8);
			case MIST -> {
				if (wet) {
					add(world, ParticleTypes.BUBBLE, x, y, z, 0, 0.05, 0);
					bubbles++;
				} else {
					double a = r.nextDouble() * Math.PI * 2;
					int from = v.cursed() ? col : 0xD8DEDA, to = v.cursed() ? 0x101010 : 0x8C9690;
					add(world, new DustColorTransitionParticleEffect(from, to, 2.6f + r.nextFloat() * 0.8f), x, y, z, Math.cos(a) * 0.3, -0.04,
							Math.sin(a) * 0.3);
				}
			}
			case FLAME -> {
				if (wet) {
					add(world, ParticleTypes.BUBBLE, x, y, z, 0, 0.05, 0);
					bubbles++;
				} else {
					// a spectral flame of the variant's colour (soul fire for the spectral one)
					ParticleEffect flame = v == WreckTypes.Variant.MAUDITE_SPECTRAL ? ParticleTypes.SOUL_FIRE_FLAME
							: v.cursed() ? new DustColorTransitionParticleEffect(col | 0x202020, col, 0.8f) : ParticleTypes.SMALL_FLAME;
					add(world, flame, x, y, z, 0, flame == ParticleTypes.SOUL_FIRE_FLAME || flame == ParticleTypes.SMALL_FLAME ? 0.01 : 0.12, 0);
				}
			}
			case GLINT -> add(world, v == WreckTypes.Variant.MAUDITE_SPECTRAL && r.nextBoolean() ? ParticleTypes.GLOW : new DustParticleEffect(col, 0.6f), x,
					y, z, 0, 0, 0);
			case SOUL, RISE -> add(world, v == WreckTypes.Variant.MAUDITE_SPECTRAL ? ParticleTypes.SOUL : new DustColorTransitionParticleEffect(col, 0x0A0A0A, 1.0f),
					x, y, z, 0, 0.03, 0);
			case DRIP -> add(world, wet ? ParticleTypes.BUBBLE : ParticleTypes.DRIPPING_WATER, x, y, z, 0, 0, 0);
			case SMOKE -> add(world, ParticleTypes.SMOKE, x, y, z, 0, 0.02, 0);
			case SPORE -> add(world, ParticleTypes.SPORE_BLOSSOM_AIR, x, y, z, 0, 0.005, 0);
		}
	}

	private static void add(World world, ParticleEffect effect, double x, double y, double z, double vx, double vy, double vz) {
		world.addParticleClient(effect, x, y, z, vx, vy, vz);
		spawned++;
	}

	private static void play(World world, String key, SoundEvent sound, double x, double y, double z, float volume, float pitch) {
		world.playSoundClient(x, y, z, sound, SoundCategory.AMBIENT, volume, pitch, false);
		sounds++;
		if (PLAYED.size() < 200) {
			PLAYED.add(key + ": " + sound.id());
		}
	}
}
