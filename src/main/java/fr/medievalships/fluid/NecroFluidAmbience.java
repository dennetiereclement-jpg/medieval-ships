package fr.medievalships.fluid;

import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.fluid.FlowableFluid;
import net.minecraft.fluid.FluidState;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.DustParticleEffect;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.particle.TintedParticleEffect;
import net.minecraft.sound.SoundCategory;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.random.Random;
import net.minecraft.world.World;

import fr.medievalships.core.NecroFluidKind;

/**
 * The ambience of the necromantic liquids (1.36.0): particles and sounds from the fluid's display tick, which the client
 * world calls only for random blocks around the player (as for lava's bubbles and water's murmur): nothing is computed for
 * the blocks far away, nothing on the server, and the chances below are small, so a lake or a long river costs no more
 * than a few particles per second. Each liquid's {@code particles} / {@code sounds} switches (this client's config and the
 * server's) are honoured.
 *
 * <ul>
 * <li>blood: a few dark red bubbles and clots on the surface, red drips under the cascades, a heavy, slow flowing sound and
 * now and then a thick bubble;</li>
 * <li>unholy corruption: green bubbles rising through it and bursting on the surface, a thin toxic smoke, green drips,
 * light bubbling and occasional bubble sounds;</li>
 * <li>necrotic essence: small violet and magenta sparks drifting up above it, purple drips under the cascades, a low
 * mystic hum.</li>
 * </ul>
 */
public final class NecroFluidAmbience {
	private NecroFluidAmbience() {
	}

	public static void displayTick(NecroFluidKind kind, World world, BlockPos pos, FluidState state, Random random) {
		boolean particles = NecroFluids.particlesShown(kind);
		boolean sounds = NecroFluids.soundsPlayed(kind);
		if (!particles && !sounds) {
			return;
		}
		BlockPos up = pos.up();
		BlockState above = world.getBlockState(up);
		boolean surface = above.getFluidState().isEmpty() && !above.isOpaqueFullCube();
		boolean falling = !state.isStill() && state.get(FlowableFluid.FALLING);
		double top = pos.getY() + state.getHeight(world, pos);
		double x = pos.getX() + random.nextDouble(), z = pos.getZ() + random.nextDouble();

		if (particles) {
			switch (kind) {
				case SANG -> blood(world, pos, random, surface, falling, top, x, z);
				case CORRUPTION_IMPIE -> corruption(world, pos, random, surface, falling, top, x, z);
				case ESSENCE_NECROTIQUE -> essence(world, pos, random, surface, falling, top, x, z);
			}
			if (falling && random.nextInt(6) == 0 && world.getBlockState(pos.down()).isAir()) {
				// drips falling from the underside of a cascade's foot
				world.addParticleClient(drip(kind), x, pos.getY() - 0.05, z, 0, 0, 0);
			}
		}
		if (sounds && (surface || falling)) {
			double cx = pos.getX() + 0.5, cy = pos.getY() + 0.5, cz = pos.getZ() + 0.5;
			boolean flowing = !state.isStill();
			if (flowing && random.nextInt(falling ? 40 : 90) == 0) {
				float pitch = (kind == NecroFluidKind.SANG ? 0.85f : 1.0f) + random.nextFloat() * 0.15f;
				world.playSoundClient(cx, cy, cz, NecroFluids.sound(kind, NecroFluids.SOUND_FLOW), SoundCategory.BLOCKS,
						0.35f + random.nextFloat() * 0.2f, pitch, false);
			} else if (surface && random.nextInt(kind == NecroFluidKind.ESSENCE_NECROTIQUE ? 520 : kind == NecroFluidKind.CORRUPTION_IMPIE ? 220 : 360) == 0) {
				world.playSoundClient(cx, top, cz, NecroFluids.sound(kind, NecroFluids.SOUND_AMBIENT), SoundCategory.BLOCKS,
						0.25f + random.nextFloat() * 0.2f, 0.9f + random.nextFloat() * 0.2f, false);
			}
		}
	}

	private static void blood(World world, BlockPos pos, Random random, boolean surface, boolean falling, double top, double x, double z) {
		if (surface && random.nextInt(28) == 0) {
			// a thick bubble swelling on the surface, then a darker clot
			world.addParticleClient(new DustParticleEffect(NecroFluidKind.SANG.particleColor(), 0.9f), x, top + 0.02, z, 0, 0.004, 0);
			if (random.nextInt(3) == 0) {
				world.addParticleClient(new DustParticleEffect(NecroFluidKind.SANG.deepColor(), 1.3f), x, top + 0.01, z, 0, 0, 0);
			}
		}
		if (surface && random.nextInt(140) == 0) {
			world.addParticleClient(ParticleTypes.CRIMSON_SPORE, x, top + 0.1, z, 0, 0.01, 0);
		}
		if (falling && random.nextInt(10) == 0) {
			// splashes of red along the cascade
			double[] p = side(pos, random);
			world.addParticleClient(new DustParticleEffect(NecroFluidKind.SANG.particleColor(), 0.7f), p[0], pos.getY() + random.nextDouble(), p[1], 0, -0.05, 0);
		}
	}

	private static void corruption(World world, BlockPos pos, Random random, boolean surface, boolean falling, double top, double x, double z) {
		NecroFluidKind k = NecroFluidKind.CORRUPTION_IMPIE;
		if (random.nextInt(14) == 0) {
			// a green bubble rising through the liquid (and above the surface for a moment)
			double y = surface ? top - 0.1 : pos.getY() + random.nextDouble();
			world.addParticleClient(TintedParticleEffect.create(ParticleTypes.ENTITY_EFFECT, 0xFF000000 | k.particleColor()), x, y, z, 0, 0.35, 0);
		}
		if (surface && random.nextInt(10) == 0) {
			// light bubbling: small bursts on the surface
			world.addParticleClient(new DustParticleEffect(k.particleColor(), 0.55f), x, top + 0.02, z, 0, 0, 0);
		}
		if (surface && random.nextInt(45) == 0) {
			// a thin toxic smoke, translucent
			world.addParticleClient(TintedParticleEffect.create(ParticleTypes.ENTITY_EFFECT, 0x80000000 | k.deepColor()), x, top + 0.2, z, 0, 0.6, 0);
		}
		if (falling && random.nextInt(10) == 0) {
			double[] p = side(pos, random);
			world.addParticleClient(new DustParticleEffect(k.particleColor(), 0.7f), p[0], pos.getY() + random.nextDouble(), p[1], 0, -0.05, 0);
		}
	}

	private static void essence(World world, BlockPos pos, Random random, boolean surface, boolean falling, double top, double x, double z) {
		NecroFluidKind k = NecroFluidKind.ESSENCE_NECROTIQUE;
		if (surface && random.nextInt(12) == 0) {
			// small violet sparks drifting up above the essence
			world.addParticleClient(ParticleTypes.REVERSE_PORTAL, x, top + 0.05, z, 0, 0.02, 0);
		}
		if (surface && random.nextInt(30) == 0) {
			world.addParticleClient(new DustParticleEffect(random.nextBoolean() ? 0xE070FF : k.particleColor(), 0.6f), x, top + 0.1 + random.nextDouble() * 0.3, z,
					0, 0.01, 0);
		}
		if (surface && random.nextInt(90) == 0) {
			world.addParticleClient(ParticleTypes.WITCH, x, top + 0.15, z, 0, 0.05, 0);
		}
		if (falling && random.nextInt(9) == 0) {
			double[] p = side(pos, random);
			world.addParticleClient(ParticleTypes.REVERSE_PORTAL, p[0], pos.getY() + random.nextDouble(), p[1], 0, 0, 0);
		}
	}

	/** {x, z} of a point just outside one of the four sides of the block (the faces of a cascade). */
	private static double[] side(BlockPos pos, Random random) {
		double along = random.nextDouble();
		double off = random.nextBoolean() ? -0.05 : 1.05;
		return random.nextBoolean() ? new double[] {pos.getX() + off, pos.getZ() + along} : new double[] {pos.getX() + along, pos.getZ() + off};
	}

	/** The particle that drips from under a cascade: falling dust of a block of the liquid's colour, purple tears for the essence. */
	private static ParticleEffect drip(NecroFluidKind kind) {
		return switch (kind) {
			case SANG -> new BlockStateParticleEffect(ParticleTypes.FALLING_DUST, Blocks.NETHER_WART_BLOCK.getDefaultState());
			case CORRUPTION_IMPIE -> new BlockStateParticleEffect(ParticleTypes.FALLING_DUST, Blocks.LIME_CONCRETE.getDefaultState());
			case ESSENCE_NECROTIQUE -> ParticleTypes.FALLING_OBSIDIAN_TEAR;
		};
	}
}
