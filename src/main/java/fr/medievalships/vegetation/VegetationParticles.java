package fr.medievalships.vegetation;

import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.DustParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.particle.TintedParticleEffect;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.math.random.Random;
import net.minecraft.world.World;

import fr.medievalships.core.VegetationTypes;

/**
 * The rare particles of the necromantic plants (1.37.0), from the block's display tick: the client world calls it only for a
 * few random blocks around the player each tick (as for vanilla's spore blossoms or campfires), never on the server, and only
 * the flowers, the dense tufts and the thorny plants take part ({@link VegetationTypes.Model#particles}); each such call gives
 * one particle with the chance {@code particleChance} of the config ({@code "server": {"vegetation": ...}}, 0.01 by default),
 * none at all with {@code "particles": false}. Never a permanent emission.
 *
 * <ul>
 * <li>blood: a red mote, or a drop of blood falling;</li>
 * <li>unholy: a toxic green spore drifting up;</li>
 * <li>necrotic: a violet spark of energy;</li>
 * <li>spectral: a soul rising, or a pale turquoise mote.</li>
 * </ul>
 */
public final class VegetationParticles {
	private static final int BLOOD = 0xA3121C, SPORE = 0x7FDC2E, VIOLET = 0xB45CFF, SOUL = 0x8FFFF2;

	private VegetationParticles() {
	}

	public static void displayTick(VegetationTypes.Plant plant, BlockState state, World world, BlockPos pos, Random random) {
		if (!plant.model().particles() || !Vegetation.settings().emits(random.nextDouble())) {
			return;
		}
		Vec3d offset = state.getModelOffset(pos);
		double top = plant.model().outlineHeight() / 16.0;
		double x = pos.getX() + 0.5 + offset.x + (random.nextDouble() - 0.5) * 0.5;
		double y = pos.getY() + top * (0.45 + random.nextDouble() * 0.55);
		double z = pos.getZ() + 0.5 + offset.z + (random.nextDouble() - 0.5) * 0.5;
		switch (plant.variant()) {
			case SANG -> {
				if (random.nextInt(3) == 0) {
					// a drop of blood falling from a petal or a thorn
					world.addParticleClient(new BlockStateParticleEffect(ParticleTypes.FALLING_DUST, Blocks.NETHER_WART_BLOCK.getDefaultState()), x, y, z, 0, 0, 0);
				} else {
					world.addParticleClient(new DustParticleEffect(BLOOD, 0.6f), x, y, z, 0, 0.004, 0);
				}
			}
			case IMPIE -> world.addParticleClient(TintedParticleEffect.create(ParticleTypes.ENTITY_EFFECT, 0xFF000000 | SPORE), x, y, z, 0, 0.25, 0);
			case NECROTIQUE -> {
				if (random.nextBoolean()) {
					world.addParticleClient(ParticleTypes.REVERSE_PORTAL, x, y, z, 0, 0.015, 0);
				} else {
					world.addParticleClient(new DustParticleEffect(VIOLET, 0.55f), x, y + 0.1, z, 0, 0.01, 0);
				}
			}
			case SPECTRAL -> {
				if (random.nextInt(3) == 0) {
					world.addParticleClient(ParticleTypes.SOUL, x, y, z, 0, 0.025, 0);
				} else {
					world.addParticleClient(new DustParticleEffect(SOUL, 0.5f), x, y + 0.1, z, 0, 0.01, 0);
				}
			}
		}
	}
}
