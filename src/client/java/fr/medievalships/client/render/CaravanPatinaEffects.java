package fr.medievalships.client.render;

import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.Consumer;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.DustParticleEffect;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.Registries;
import net.minecraft.registry.tag.FluidTags;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvents;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.math.random.Random;
import net.minecraft.world.biome.Biome;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.core.caravan.CaravanPatina;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanWeather;
import fr.medievalships.data.ConfigManager;

/**
 * The patina's live traces (1.49.0, team A), each client tick of a caravan within {@code caravanes.effectsDistance}: a
 * cloud of the ground's dust behind the rear wheels and the hooves at a trot or a gallop on a dry, loose ground (sand, red
 * sand, a dry path, gravel: {@link CaravanPatina#dustColor}); the rain's spray at the wheels and the hooves (the splashes of a
 * ford and of a real puddle are the 1.42 and 1.46 ones); the horse's breath in the cold, and at night in a cool country
 * ({@link CaravanPatina#breath}); the roof's snow falling in clumps when the team breaks into a gallop (a burst, a sound)
 * and while it gallops. Vanilla particles, behind {@code patinaParticles} and {@code particles}, by {@code particleChance},
 * halved with the game's "Decreased" particles, none with "Minimal". The colours, the particles and the geometry are made
 * once (per block, per caravan type): nothing allocated per frame, little per tick.
 */
public final class CaravanPatinaEffects {
	/** Gametest: dust clouds, rain splashes, breaths, snow clumps raised (since the start). */
	public static long dust, spray, breaths, clumps, snowBursts;
	/** The dust's colours (by {@link CaravanPatina.Terrain}): small and large grains in the cloud. */
	private static final Map<Integer, DustParticleEffect[]> DUSTS = new java.util.HashMap<>();
	/** Block -> the colour of its dust (0: none), learnt once per block. */
	private static final Map<Block, Integer> DUST_OF = new IdentityHashMap<>();
	private static final ParticleEffect SNOW_CLUMP = new BlockStateParticleEffect(ParticleTypes.BLOCK, Blocks.SNOW_BLOCK.getDefaultState());
	private static final Map<CaravanEntity, Fx> FX = new WeakHashMap<>();
	private static final Map<CaravanSpec, double[]> GEOMETRY = new IdentityHashMap<>();
	private static final BlockPos.Mutable POS = new BlockPos.Mutable();
	private static final Random RANDOM = Random.create();

	/** A caravan's traces from tick to tick. */
	static final class Fx {
		double lastSnow = -1;
		boolean galloping;
		int breathIn;
	}

	private CaravanPatinaEffects() {
	}

	public static void init() {
		Consumer<CaravanEntity> before = CaravanEntity.clientTicker;
		CaravanEntity.clientTicker = c -> {
			if (before != null) {
				before.accept(c);
			}
			try {
				tick(c);
			} catch (RuntimeException e) {
				fr.medievalships.MedievalShips.LOGGER.debug("Caravan patina effects", e);
			}
		};
	}

	/**
	 * The geometry a caravan type's traces need (body frame): half its track, its rear axle, its rear wheels' radius, its
	 * hitch (x, z) and its horse's distance, its roof's top and its box (x0, z0, x1, z1).
	 */
	private static double[] geometry(CaravanSpec spec) {
		synchronized (GEOMETRY) {
			return GEOMETRY.computeIfAbsent(spec, sp -> {
				double[] h = sp.hitch();
				double top = 0, x0 = -0.5, z0 = -1, x1 = 0.5, z1 = 1;
				List<double[]> boxes = sp.boxes();
				for (double[] b : boxes) {
					double t = Math.max(b[1], b[4]);
					if (t > top) {
						top = t;
						x0 = Math.min(b[0], b[3]);
						x1 = Math.max(b[0], b[3]);
						z0 = Math.min(b[2], b[5]);
						z1 = Math.max(b[2], b[5]);
					}
				}
				return new double[] {sp.halfTrack(), sp.rearAxleZ(), sp.rearRadius(), h[0], h[2], sp.horseDistance(), top, x0, z0, x1, z1};
			});
		}
	}

	/** The last ground's dust (most ticks: the same ground), so that the map is not looked up for each puff. */
	private static int lastRgb = -1;
	private static DustParticleEffect[] lastDust;

	/** The dust effect of a ground's colour, small or large: a little lighter than the ground (it shows against it). */
	private static DustParticleEffect dustEffect(int rgb, boolean large) {
		if (rgb != lastRgb || lastDust == null) {
			synchronized (DUSTS) {
				lastDust = DUSTS.computeIfAbsent(rgb, c -> {
					int r = c >> 16 & 0xFF, g = c >> 8 & 0xFF, b = c & 0xFF;
					int light = (r + (255 - r) * 3 / 10) << 16 | (g + (255 - g) * 3 / 10) << 8 | b + (255 - b) * 3 / 10;
					return new DustParticleEffect[] {new DustParticleEffect(light, 1.6f), new DustParticleEffect(light, 2.4f)};
				});
			}
			lastRgb = rgb;
		}
		return lastDust[large ? 1 : 0];
	}

	/** The colour of a block's dust (0: it raises none). */
	private static int dustOf(BlockState state) {
		Block b = state.getBlock();
		Integer c = DUST_OF.get(b);
		if (c == null) {
			c = CaravanPatina.dustColor(Registries.BLOCK.getId(b).toString());
			DUST_OF.put(b, c);
		}
		return c;
	}

	/** The ground under a point (the first block not air within two below), or null. */
	private static BlockState ground(ClientWorld world, double x, double y, double z) {
		for (int k = 0; k <= 2; k++) {
			POS.set(Math.floor(x), Math.floor(y - 0.2) - k, Math.floor(z));
			BlockState s = world.getBlockState(POS);
			if (!s.isAir()) {
				return s;
			}
		}
		return null;
	}

	static void tick(CaravanEntity c) {
		CaravanSettings s = ConfigManager.server().caravanes;
		MinecraftClient mc = MinecraftClient.getInstance();
		if (!s.patina || !s.patinaParticles || !s.particles || s.particleChance <= 0 || !(c.getEntityWorld() instanceof ClientWorld world) || mc.gameRenderer == null
				|| mc.gameRenderer.getCamera() == null || mc.options == null) {
			return;
		}
		int mode = mc.options.getParticles().getValue().ordinal();
		if (mode >= 2) {
			return; // "Minimal"
		}
		Vec3d cam = mc.gameRenderer.getCamera().getCameraPos();
		double x = c.getX(), y = c.getY(), z = c.getZ();
		double dx = cam.x - x, dy = cam.y - y, dz = cam.z - z;
		if (dx * dx + dy * dy + dz * dz > s.effectsDistance * s.effectsDistance) {
			return;
		}
		double chance = s.particleChance * (mode == 1 ? 0.5 : 1);
		Fx fx;
		synchronized (FX) {
			fx = FX.computeIfAbsent(c, k -> new Fx());
		}
		double[] g = geometry(c.spec());
		double yaw = Math.toRadians(c.getYaw());
		double cos = Math.cos(yaw), sin = Math.sin(yaw);
		double v = c.forwardSpeed(), speed = Math.abs(v), dir = Math.signum(v);
		boolean trot = CaravanPatina.trotting(speed, s.slowSpeed, s.mediumSpeed);
		boolean gallop = CaravanPatina.galloping(speed, s.mediumSpeed, s.maxSpeed);
		POS.set(Math.floor(x), Math.floor(y + g[6] + 0.5), Math.floor(z));
		boolean rain = world.isRaining() && world.hasRain(POS);
		// the horse: its origin and heading
		double art = Math.toRadians(c.articulation(1f));
		double hlx = g[3] - g[5] * Math.sin(art), hlz = g[4] + g[5] * Math.cos(art);
		double hx = x + hlx * cos - hlz * sin, hz = z + hlx * sin + hlz * cos;
		double hyaw = yaw + art, hcos = Math.cos(hyaw), hsin = Math.sin(hyaw);
		double fxw = -Math.sin(hyaw), fzw = Math.cos(hyaw); // the horse's forward, world
		if (trot) {
			for (int side = -1; side <= 1; side += 2) {
				// behind each rear wheel, where its rim leaves the ground
				double lx = side * g[0], lz = g[1] - dir * g[2] * 0.5;
				double px = x + lx * cos - lz * sin, pz = z + lx * sin + lz * cos;
				wheel(world, px, y, pz, -dir * -sin, -dir * cos, gallop, rain, chance, true);
			}
			// the hooves: one cloud or splash behind the horse (its four legs in one)
			wheel(world, hx - fxw * 0.6 * dir, y, hz - fzw * 0.6 * dir, -fxw * dir, -fzw * dir, gallop, rain, chance * 0.7, false);
		}
		// the breath in the cold
		breath(world, c, fx, hx, y, hz, fxw, fzw, hcos, hsin, speed, gallop, trot, chance);
		// the roof's snow at a gallop
		double snow = CaravanWeather.snow(c.weatherPacked());
		if (fx.lastSnow >= 0 && fx.lastSnow - snow >= 0.05 && (gallop || fx.galloping)) {
			snowBurst(world, g, x, y, z, cos, sin, dir, (int) Math.round((8 + 30 * (fx.lastSnow - snow)) * chance));
		} else if (gallop && snow > 0.03 && RANDOM.nextDouble() < (0.25 + snow) * chance) {
			clump(world, g, x, y, z, cos, sin, dir);
		}
		fx.lastSnow = snow;
		fx.galloping = gallop;
	}

	/** A cloud of dust (a dry, loose ground) or the rain's spray behind a wheel or the hooves; {@code bx, bz}: backward. */
	private static void wheel(ClientWorld world, double px, double y, double pz, double bx, double bz, boolean gallop, boolean rain, double chance,
			boolean isWheel) {
		POS.set(Math.floor(px), Math.floor(y + 0.05), Math.floor(pz));
		if (world.getFluidState(POS).isIn(FluidTags.WATER)) {
			return; // a ford, a puddle: the 1.42 and 1.46 splashes
		}
		if (rain) {
			double n = chance * (gallop ? 1.6 : 0.8);
			for (int k = 0; k < count(n); k++) {
				world.addParticleClient(ParticleTypes.SPLASH, px + (RANDOM.nextDouble() - 0.5) * 0.4, y + 0.1, pz + (RANDOM.nextDouble() - 0.5) * 0.4,
						bx * 0.1 + (RANDOM.nextDouble() - 0.5) * 0.08, 0.12 + RANDOM.nextDouble() * 0.1, bz * 0.1 + (RANDOM.nextDouble() - 0.5) * 0.08);
				spray++;
			}
			return;
		}
		BlockState ground = ground(world, px, y + 0.05, pz);
		int rgb = ground == null ? 0 : dustOf(ground);
		if (rgb == 0) {
			return;
		}
		double n = chance * (gallop ? 2.2 : 0.9) * (isWheel ? 1 : 0.8);
		// 1.49.0 (team A): the cloud's body in the vanilla dust plume (one even dusty beige: the coloured dust's hue jumps from
		// puff to puff, pink and green on a pale colour), a few grains of the ground's colour in it
		int plumes = count(n * 1.6);
		for (int k = 0; k < plumes; k++) {
			// its speed kept as given: drifting back, rising a little, settling (it falls slowly)
			world.addParticleClient(ParticleTypes.DUST_PLUME, px + (RANDOM.nextDouble() - 0.5) * 0.8, y + 0.1 + RANDOM.nextDouble() * 0.5,
					pz + (RANDOM.nextDouble() - 0.5) * 0.8, bx * (0.04 + RANDOM.nextDouble() * 0.06), 0.04 + RANDOM.nextDouble() * 0.06,
					bz * (0.04 + RANDOM.nextDouble() * 0.06));
			dust++;
		}
		int grains = count(n * 0.5);
		for (int k = 0; k < grains; k++) {
			boolean large = RANDOM.nextDouble() < (gallop ? 0.5 : 0.25);
			// the dust particles keep a tenth of the speed given
			world.addParticleClient(dustEffect(rgb, large), px + (RANDOM.nextDouble() - 0.5) * 0.7, y + 0.1 + RANDOM.nextDouble() * 0.4,
					pz + (RANDOM.nextDouble() - 0.5) * 0.7, bx * (0.6 + RANDOM.nextDouble() * 0.8), 0.3 + RANDOM.nextDouble() * 0.4,
					bz * (0.6 + RANDOM.nextDouble() * 0.8));
			dust++;
		}
	}

	/** A whole number of particles from a rate (its fraction by chance). */
	private static int count(double n) {
		int whole = (int) Math.floor(n);
		return whole + (RANDOM.nextDouble() < n - whole ? 1 : 0);
	}

	/** The horse's breath: a puff from its nostrils now and then, more often at a gallop, in the cold or a cool night. */
	private static void breath(ClientWorld world, CaravanEntity c, Fx fx, double hx, double y, double hz, double fxw, double fzw, double hcos, double hsin,
			double speed, boolean gallop, boolean trot, double chance) {
		if (--fx.breathIn > 0) {
			return;
		}
		fx.breathIn = gallop ? 22 : trot ? 34 : 52 + RANDOM.nextInt(16);
		POS.set(Math.floor(hx), Math.floor(y + 1.6), Math.floor(hz));
		Biome b = world.getBiome(POS).value();
		boolean cold = b.isCold(POS, world.getSeaLevel());
		boolean snowing = world.isRaining() && b.getPrecipitation(POS, world.getSeaLevel()) == Biome.Precipitation.SNOW && world.isSkyVisible(POS);
		boolean night = CaravanAnim.night(world, c) > 0.5;
		if (!CaravanPatina.breath(cold, snowing, night, b.getTemperature()) || RANDOM.nextDouble() > Math.min(1, chance)) {
			return;
		}
		double[] m = muzzle(c);
		// the muzzle: forward of the horse's origin, at the height of its head
		double mx = hx + fxw * m[1], mz = hz + fzw * m[1], my = y + m[0];
		int n = gallop ? 7 : 6;
		for (int k = 0; k < n; k++) {
			double out = 0.04 + speed * 0.4 + RANDOM.nextDouble() * 0.02;
			world.addParticleClient(ParticleTypes.WHITE_SMOKE, mx + (RANDOM.nextDouble() - 0.5) * 0.1, my + (RANDOM.nextDouble() - 0.5) * 0.08,
					mz + (RANDOM.nextDouble() - 0.5) * 0.1, fxw * out + (RANDOM.nextDouble() - 0.5) * 0.01, -0.012 + RANDOM.nextDouble() * 0.01,
					fzw * out + (RANDOM.nextDouble() - 0.5) * 0.01);
		}
		breaths++;
	}

	/** The muzzle in the horse's frame: its height and how far forward (of the horse's rest bounds, kept per horse). */
	private static final Map<Object, double[]> MUZZLES = new IdentityHashMap<>();
	private static final double[] DEFAULT_MUZZLE = {1.55, 1.25};

	private static double[] muzzle(CaravanEntity c) {
		CaravanModels.Horse horse = CaravanModels.horse();
		if (horse == null) {
			return DEFAULT_MUZZLE;
		}
		synchronized (MUZZLES) {
			return MUZZLES.computeIfAbsent(horse.rig(), r -> {
				double[] bb = horse.rig().bounds();
				return new double[] {Math.max(1.0, bb[4] * 0.72), Math.max(0.6, bb[5] - 0.12)};
			});
		}
	}

	/** The snow falling off the roof's edges in a burst when the team breaks into a gallop, with its soft thud. */
	private static void snowBurst(ClientWorld world, double[] g, double x, double y, double z, double cos, double sin, double dir, int n) {
		for (int k = 0; k < Math.max(4, n); k++) {
			clump(world, g, x, y, z, cos, sin, dir);
		}
		world.playSoundClient(x, y + g[6], z, SoundEvents.BLOCK_SNOW_FALL, SoundCategory.NEUTRAL, 0.8f, 0.7f + RANDOM.nextFloat() * 0.15f, false);
		snowBursts++;
	}

	/** A clump of snow off an edge of the roof (its sides, its back), thrown out and back, with a few flakes. */
	private static void clump(ClientWorld world, double[] g, double x, double y, double z, double cos, double sin, double dir) {
		double lx, lz, ox = 0, oz = 0;
		double r = RANDOM.nextDouble();
		if (r < 0.8) {
			boolean left = r < 0.4;
			lx = left ? g[9] + 0.05 : g[7] - 0.05;
			lz = g[8] + RANDOM.nextDouble() * (g[10] - g[8]);
			ox = left ? 0.08 : -0.08;
		} else {
			lx = g[7] + RANDOM.nextDouble() * (g[9] - g[7]);
			lz = dir >= 0 ? g[8] - 0.05 : g[10] + 0.05;
			oz = -0.06 * (dir >= 0 ? 1 : -1);
		}
		double px = x + lx * cos - lz * sin, pz = z + lx * sin + lz * cos;
		double vx = ox * cos - oz * sin, vz = ox * sin + oz * cos;
		double py = y + g[6] + 0.05;
		for (int k = 0; k < 3; k++) {
			world.addParticleClient(SNOW_CLUMP, px + (RANDOM.nextDouble() - 0.5) * 0.3, py, pz + (RANDOM.nextDouble() - 0.5) * 0.3, vx, 0.02, vz);
		}
		world.addParticleClient(ParticleTypes.SNOWFLAKE, px, py + 0.1, pz, vx * 0.5, -0.02, vz * 0.5);
		clumps++;
	}
}
