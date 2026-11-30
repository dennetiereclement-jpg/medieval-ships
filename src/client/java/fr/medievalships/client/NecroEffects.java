package fr.medievalships.client;

import java.util.List;
import java.util.Map;

import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.DustColorTransitionParticleEffect;
import net.minecraft.particle.DustParticleEffect;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.sound.SoundEvents;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.random.Random;
import net.minecraft.world.World;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.render.NecroRig;
import fr.medievalships.client.render.TentModels;
import fr.medievalships.core.NecroAnimation;
import fr.medievalships.core.NecroSettings;
import fr.medievalships.core.NecroTypes;
import fr.medievalships.core.TentType;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.necro.NecroBlockEntity;

/**
 * The necromantic decorations' effects on the client (1.36.0), from their block entity's client ticker, discreet and
 * cheap: only for a decoration within {@code necro.effectsDistance} blocks of the player (24 by default), nothing on the
 * server. Particles at the {@code fx_*} points of the model, in the variant's colours (necrotic violet and black, blood red
 * with its drops, unholy green with its green smoke, spectral turquoise with its souls): {@code fx_rise} motes that rise,
 * {@code fx_smoke} smoke or energy, {@code fx_drip} drops that fall, {@code fx_spore} spores, {@code fx_soul} soul fragments;
 * at most {@link NecroAnimation#MAX_PARTICLES_PER_SECOND} a second per decoration, 40 % of that with the particles set to
 * "decreased", none set to "minimal" or with {@code necro.particles} off. Ambient sounds far apart (25 to 75 s) and quiet
 * (the "ambient" volume): whispers, a low hum, bones cracking, a heartbeat-like pulse, a spectral chime (vanilla sounds),
 * off with {@code necro.sounds}. Without the model's points (a model not there yet) one point of the decoration's usual
 * kind at two thirds of its height.
 */
public final class NecroEffects {
	/** Particles and sounds played so far by these effects on this client (the in-game test reads them). */
	public static long spawned, sounds;

	/** The usual kind of a decoration's points, used when its model has none. */
	private static final Map<String, NecroRig.Fx> USUAL = Map.ofEntries(Map.entry("cristaux_flottants", NecroRig.Fx.RISE),
			Map.entry("obelisque", NecroRig.Fx.RISE), Map.entry("puits", NecroRig.Fx.RISE), Map.entry("fissure", NecroRig.Fx.SMOKE),
			Map.entry("sarcophage", NecroRig.Fx.SMOKE), Map.entry("crane_dragon", NecroRig.Fx.SMOKE), Map.entry("racines", NecroRig.Fx.DRIP),
			Map.entry("arbre_mort", NecroRig.Fx.DRIP), Map.entry("statue", NecroRig.Fx.DRIP), Map.entry("champignons", NecroRig.Fx.SPORE));

	private NecroEffects() {
	}

	/** Hands the decorations' client ticker to these effects. */
	public static void install() {
		NecroBlockEntity.clientEffects = NecroEffects::tick;
	}

	private static void tick(NecroBlockEntity be) {
		MinecraftClient mc = MinecraftClient.getInstance();
		World world = be.getWorld();
		if (world == null || mc.player == null || mc.world != world) {
			return;
		}
		NecroSettings s = ConfigManager.server().necro;
		if (!s.particles && !s.sounds) {
			return;
		}
		TentType type = be.tentType();
		NecroTypes.Variant v = NecroTypes.variantOf(type);
		NecroTypes.Name n = NecroTypes.nameOf(type);
		if (v == null || n == null) {
			return;
		}
		BlockPos pos = be.getPos();
		double cx = pos.getX() + 0.5, cy = pos.getY(), cz = pos.getZ() + 0.5;
		double far = s.effectsDistance;
		if (mc.player.squaredDistanceTo(cx, cy + 1.0, cz) > far * far) {
			return;
		}
		int q = be.quarter();
		Random r = world.random;
		if (s.particles) {
			BbModel model = TentModels.get(type);
			List<NecroRig.Point> points = model == null ? List.of() : NecroRig.of(model).points;
			// the points of the other variants' bones (only_<variant>_*) stay silent
			NecroTypes.Variant look = NecroTypes.look(type);
			int count = 0;
			for (NecroRig.Point p : points) {
				count += p.emitsFor(look) ? 1 : 0;
			}
			int mode = mc.options.getParticles().getValue().ordinal();
			if (count == 0) {
				// no point of its own (a model without any, or not there yet): one of its usual kind, two thirds up
				if (r.nextDouble() < NecroAnimation.chancePerTick(1, mode, 1.0)) {
					emit(world, USUAL.getOrDefault(n.key(), NecroRig.Fx.SOUL), v, cx, cy + Math.max(0.2, type.extent().height() * 0.66), cz, r);
				}
			} else {
				double chance = NecroAnimation.chancePerTick(count, mode, 1.0);
				for (NecroRig.Point p : points) {
					if (chance > 0 && p.emitsFor(look) && r.nextDouble() < chance) {
						double[] w = TentType.rotate(p.x(), p.z(), q);
						emit(world, p.kind(), v, cx + w[0], cy + p.y(), cz + w[1], r);
					}
				}
			}
		}
		if (s.sounds) {
			long now = world.getTime();
			if (be.nextSound == 0 || now < be.nextSound - 4 * NecroAnimation.SOUND_MAX_TICKS) {
				// the first one comes at a random moment, so that the decorations of a place never sound together
				be.nextSound = now + (long) (r.nextDouble() * NecroAnimation.SOUND_MAX_TICKS);
			} else if (now >= be.nextSound) {
				ambient(world, n, v, cx, cy + type.extent().height() * 0.5, cz, r);
				be.nextSound = now + NecroAnimation.soundInterval(r.nextDouble());
			}
		}
	}

	/** A particle of a kind in a variant's colours, around a world point. */
	private static void emit(World world, NecroRig.Fx kind, NecroTypes.Variant v, double x, double y, double z, Random r) {
		x += (r.nextDouble() - 0.5) * 0.2;
		z += (r.nextDouble() - 0.5) * 0.2;
		ParticleEffect main = new DustParticleEffect(v.primary(), 0.9f);
		ParticleEffect fading = new DustColorTransitionParticleEffect(v.primary(), v.secondary(), 1.3f);
		switch (kind) {
			case RISE -> {
				// motes that rise: the variant's colour, now and then its own (a reverse portal mote, a soul flame)
				ParticleEffect own = switch (v) {
					case NECROTIQUE -> ParticleTypes.REVERSE_PORTAL;
					case SPECTRAL -> ParticleTypes.SOUL_FIRE_FLAME;
					default -> main;
				};
				boolean special = r.nextInt(3) == 0;
				add(world, special ? own : main, x, y, z, 0, special ? 0.03 : 0.8, 0);
			}
			case SMOKE -> {
				// smoke or energy: a puff fading from the variant's colour to its dark one (violet to black, green to dark green)
				ParticleEffect smoke = new DustColorTransitionParticleEffect(v.primary(), v.secondary(), v == NecroTypes.Variant.IMPIE ? 2.2f : 1.7f);
				add(world, smoke, x, y, z, (r.nextDouble() - 0.5) * 0.2, 0.25, (r.nextDouble() - 0.5) * 0.2);
				if (v == NecroTypes.Variant.SPECTRAL && r.nextInt(3) == 0) {
					add(world, ParticleTypes.SOUL_FIRE_FLAME, x, y, z, 0, 0.015, 0);
				} else if (v == NecroTypes.Variant.NECROTIQUE && r.nextInt(4) == 0) {
					add(world, ParticleTypes.SMOKE, x, y, z, 0, 0.02, 0);
				}
			}
			case DRIP -> {
				// drops that fall: an obsidian tear (violet), blood, poison, spectral water
				ParticleEffect drop = switch (v) {
					case NECROTIQUE -> ParticleTypes.FALLING_OBSIDIAN_TEAR;
					case SANG -> new BlockStateParticleEffect(ParticleTypes.FALLING_DUST, Blocks.REDSTONE_BLOCK.getDefaultState());
					case IMPIE -> ParticleTypes.FALLING_SPORE_BLOSSOM;
					case SPECTRAL -> new BlockStateParticleEffect(ParticleTypes.FALLING_DUST, Blocks.WARPED_WART_BLOCK.getDefaultState());
				};
				add(world, drop, x, y, z, 0, 0, 0);
			}
			case SPORE -> {
				// spores drifting about
				ParticleEffect spore = switch (v) {
					case SANG -> ParticleTypes.CRIMSON_SPORE;
					case SPECTRAL -> ParticleTypes.WARPED_SPORE;
					case IMPIE -> ParticleTypes.SPORE_BLOSSOM_AIR;
					case NECROTIQUE -> new DustParticleEffect(v.primary(), 0.6f);
				};
				add(world, spore, x + (r.nextDouble() - 0.5) * 0.6, y + r.nextDouble() * 0.3, z + (r.nextDouble() - 0.5) * 0.6, (r.nextDouble() - 0.5) * 0.02,
						0.01, (r.nextDouble() - 0.5) * 0.02);
			}
			case SOUL -> {
				// soul fragments: a spectral soul, or a fading mote of the variant's colour rising slowly
				if (v == NecroTypes.Variant.SPECTRAL && r.nextInt(2) == 0) {
					add(world, r.nextInt(3) == 0 ? ParticleTypes.SCULK_SOUL : ParticleTypes.SOUL, x, y, z, 0, 0.02, 0);
				} else if (v == NecroTypes.Variant.NECROTIQUE && r.nextInt(3) == 0) {
					add(world, ParticleTypes.REVERSE_PORTAL, x, y, z, 0, 0.02, 0);
				} else {
					add(world, fading, x, y, z, 0, 0.4, 0);
				}
			}
		}
	}

	private static void add(World world, ParticleEffect effect, double x, double y, double z, double vx, double vy, double vz) {
		world.addParticleClient(effect, x, y, z, vx, vy, vz);
		spawned++;
	}

	/**
	 * One quiet ambient sound of a decoration: bones cracking (the bones), a low hum (crystals, rift, sarcophagus, well), a
	 * heartbeat-like pulse (eggs, plant, mushrooms), whispers (roots, tree, statue, arch); a spectral chime now and then for
	 * the spectral variant, the blood variant's pulse a little deeper.
	 */
	private static void ambient(World world, NecroTypes.Name n, NecroTypes.Variant v, double x, double y, double z, Random r) {
		SoundEvent sound;
		float volume, pitch;
		if (v == NecroTypes.Variant.SPECTRAL && r.nextInt(3) == 0) {
			sound = SoundEvents.BLOCK_AMETHYST_BLOCK_CHIME;
			volume = 0.3f;
			pitch = 0.5f + r.nextFloat() * 0.15f;
		} else {
			switch (n.key()) {
				case "oeufs", "plante", "champignons" -> {
					sound = SoundEvents.ENTITY_WARDEN_HEARTBEAT;
					volume = 0.35f;
					pitch = v == NecroTypes.Variant.SANG ? 0.7f : 0.85f + r.nextFloat() * 0.1f;
				}
				case "racines", "arbre_mort", "statue", "arche" -> {
					sound = SoundEvents.ENTITY_VEX_AMBIENT;
					volume = 0.12f;
					pitch = 0.45f + r.nextFloat() * 0.1f;
				}
				case "cristal_geant", "amas_cristaux", "cristaux_flottants", "obelisque", "fissure", "sarcophage", "puits" -> {
					sound = SoundEvents.BLOCK_BEACON_AMBIENT;
					volume = 0.25f;
					pitch = 0.5f + r.nextFloat() * 0.1f;
				}
				default -> {
					sound = SoundEvents.BLOCK_BONE_BLOCK_BREAK;
					volume = 0.3f;
					pitch = 0.55f + r.nextFloat() * 0.2f;
				}
			}
		}
		world.playSoundClient(x, y, z, sound, SoundCategory.AMBIENT, volume, pitch, false);
		sounds++;
	}
}
