package fr.medievalships.caravan;

import java.util.List;

import net.minecraft.block.BlockState;
import net.minecraft.entity.mob.HostileEntity;
import net.minecraft.entity.passive.VillagerEntity;
import net.minecraft.registry.Registries;
import net.minecraft.registry.entry.RegistryEntry;
import net.minecraft.registry.tag.FluidTags;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;
import net.minecraft.world.LightType;
import net.minecraft.world.biome.Biome;

import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanChatter.Situation;
import fr.medievalships.core.caravan.CaravanLanterns;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanWeather;

/**
 * Life aboard a caravan and the weather on it, server side (1.46.0, team C): what the driver reacts to (the rain setting in,
 * the thunder, the snow, a new country, a village in sight, monsters at night, a kilometre behind: {@link Situation}), the
 * weather on the body ({@link CaravanWeather}: the snow on its roof, wet, muddy), and its lanterns lit at dusk
 * ({@link CaravanLanterns}). Synced to the clients by the caravan ({@code WEATHER}, {@code LIGHTS}, {@code LIGHTS_TIME},
 * {@code SPOKEN_NAME}). Cheap: the weather every half second, the lanterns and the weather's words every second, the
 * country every two seconds, the villages and the name every five.
 */
final class CaravanLife {
	/** Ticks between two steps of the weather, of the lanterns and the weather's words, of the country, of the villages. */
	static final int WEATHER_TICKS = 10, LIGHT_TICKS = 20, REGION_TICKS = 40, VILLAGE_TICKS = 100;
	/** A country is announced once the team has been in it for so many checks in a row (no words at its edge). */
	static final int REGION_CHECKS = 3;
	/** Villagers in sight (blocks) and how many make a village; monsters near by at night (blocks). */
	static final double VILLAGE_RADIUS = 48, MONSTER_RADIUS = 14;
	static final int VILLAGERS = 2;
	/** A kilometre (blocks). */
	static final double KILOMETRE = 1000;

	final CaravanWeather weather = new CaravanWeather();
	private int ticks;
	// the lanterns
	private boolean lightsKnown, outsideLit, insideLit;
	private CaravanLanterns.Cause cause = CaravanLanterns.Cause.NONE;
	/** Gametest: somebody counted as seated inside (null: the real seats). */
	Boolean testInside;
	// the weather's words
	private boolean weatherKnown, wasRaining, wasThundering, wasSnowing;
	// the country, the villages, the monsters, the kilometres
	private boolean regionKnown, villageKnown, nearVillage, monstersNear;
	private Situation region, candidate;
	private int candidateChecks;
	private double kilometre;
	private String name = "";
	/** Gametest: the weather is not simulated (its levels stay as the test set them). */
	boolean frozen;

	/** Server, each tick, after the driver's lines. */
	void tick(ServerWorld world, CaravanEntity c, CaravanMotion m, CaravanSettings cs, boolean driven, CaravanChatter chatter) {
		// 1.49.0 (équipe O3): timed for the server bench (fr.medievalships.core.ServerPerf)
		long perf0 = System.nanoTime();
		tickTimed149(world, c, m, cs, driven, chatter);
		fr.medievalships.core.ServerPerf.time(fr.medievalships.core.ServerPerf.LIFE, perf0);
	}

	private void tickTimed149(ServerWorld world, CaravanEntity c, CaravanMotion m, CaravanSettings cs, boolean driven, CaravanChatter chatter) {
		ticks++;
		boolean moving = Math.abs(m.speed) > CaravanChatter.MOVING;
		chatter.situations(cs.situationTalk);
		if (driven && moving) {
			kilometre += Math.abs(m.speed);
			if (kilometre >= KILOMETRE) {
				kilometre -= KILOMETRE;
				chatter.event(Situation.KILOMETRE);
			}
		}
		if (ticks % WEATHER_TICKS == 0 && !frozen) {
			weatherStep(world, c, m);
		}
		if (ticks % LIGHT_TICKS == 0) {
			lights(world, c, cs, driven, chatter);
			weatherWords(world, c, driven, chatter);
		} else if (!lightsKnown) {
			lights(world, c, cs, driven, chatter); // 1.48.1 (team F): as they are at once when it comes, not a second later
		}
		if (ticks % REGION_TICKS == 0) {
			region(world, c, driven && moving, chatter);
			monsters(world, c, driven, chatter);
		}
		if (ticks % VILLAGE_TICKS == 0) {
			village(world, c, driven && moving, chatter);
			String n = CaravanChatterEvents.nameOf(c);
			if (!n.equals(name)) {
				name = n;
				c.lifeName(n);
			}
			chatter.named(!name.isEmpty());
		}
	}

	/** Where the sky is looked at: over the roof, the middle of the body. */
	private static BlockPos roof(CaravanEntity c) {
		double top = 0;
		for (double[] b : c.spec().boxes()) {
			top = Math.max(top, Math.max(b[1], b[4]));
		}
		return BlockPos.ofFloored(c.getX(), c.getY() + top + 0.3, c.getZ());
	}

	/** The weather at the caravan this half second: falling snow or rain on it, the cold, the heat, the ground under its wheels. */
	private void weatherStep(ServerWorld world, CaravanEntity c, CaravanMotion m) {
		BlockPos roof = roof(c);
		RegistryEntry<Biome> biome = world.getBiome(roof);
		Biome b = biome.value();
		int sea = world.getSeaLevel();
		boolean open = world.isSkyVisible(roof);
		Biome.Precipitation p = b.getPrecipitation(roof, sea);
		boolean raining = world.isRaining() && open && p == Biome.Precipitation.RAIN;
		boolean snowing = world.isRaining() && open && p == Biome.Precipitation.SNOW;
		boolean cold = b.isCold(roof, sea);
		boolean hot = b.getTemperature() >= 1.5f;
		// the ground: under the first wheel, the bed of a ford
		double[][] w = m.wheelPoints();
		double wx = w.length > 0 ? w[0][0] : m.x, wz = w.length > 0 ? w[0][1] : m.z;
		BlockPos at = BlockPos.ofFloored(wx, m.y + 0.1, wz);
		boolean inWater = world.getFluidState(at).isIn(FluidTags.WATER);
		BlockPos under = BlockPos.ofFloored(wx, m.y - 0.2, wz);
		BlockState bed = world.getBlockState(under);
		for (int i = 0; i < 3 && bed.getFluidState().isIn(FluidTags.WATER); i++) {
			under = under.down();
			bed = world.getBlockState(under);
		}
		String id = Registries.BLOCK.getId(bed.getBlock()).toString();
		CaravanWeather.Ground g = CaravanWeather.ground(id, inWater, raining);
		double travelled = Math.abs(m.speed) * WEATHER_TICKS;
		weather.step(WEATHER_TICKS / 20.0, new CaravanWeather.Conditions(snowing, raining, cold, hot, !open, g, travelled));
		CaravanPatinaServer.step(c, m, weather, biome, id, inWater, raining, travelled, WEATHER_TICKS / 20.0); // 1.49.0 (équipe A): la patine
		c.lifeWeather(weather.pack());
	}

	/** The lanterns: lit when the sky's light falls, put out when it comes back; the inside one while somebody sits inside at night. */
	private void lights(ServerWorld world, CaravanEntity c, CaravanSettings cs, boolean driven, CaravanChatter chatter) {
		BlockPos roof = roof(c);
		long timeOfDay = world.getTimeOfDay();
		// 1.48.1 (team F): always dark in the Nether and the End, whatever their clock says
		int sky = CaravanLanterns.skyLight(world.getRegistryKey().getValue().toString(), world.getLightLevel(LightType.SKY, roof),
				world.getAmbientDarkness(), timeOfDay);
		boolean out = CaravanLanterns.outside(cs.lanternsAuto, lightsKnown && outsideLit, sky);
		boolean seated = testInside != null ? testInside : c.seatedInside();
		boolean in = CaravanLanterns.inside(cs.lanternsAuto, out, seated);
		if (!lightsKnown) {
			// as they are, at once: nothing to light when the caravan comes (no gesture, no sound)
			lightsKnown = true;
			outsideLit = out;
			insideLit = in;
			cause = CaravanLanterns.Cause.NONE;
			c.lifeLights(CaravanLanterns.pack(out, in, cause), -1);
			return;
		}
		if (out == outsideLit && in == insideLit) {
			return;
		}
		boolean changed = out != outsideLit;
		if (changed) {
			cause = cs.lanternsAuto ? CaravanLanterns.cause(out, timeOfDay) : CaravanLanterns.Cause.NONE;
			if (driven && cause == (out ? CaravanLanterns.Cause.DUSK : CaravanLanterns.Cause.DAWN)) {
				chatter.event(out ? Situation.DUSK : Situation.DAWN);
			}
		}
		outsideLit = out;
		insideLit = in;
		c.lifeLights(CaravanLanterns.pack(out, in, cause), changed ? world.getTime() : Long.MIN_VALUE);
	}

	/** The rain setting in, the thunder, the snow: words when they start (not when the driver finds them already there). */
	private void weatherWords(ServerWorld world, CaravanEntity c, boolean driven, CaravanChatter chatter) {
		BlockPos roof = roof(c);
		Biome.Precipitation p = world.getBiome(roof).value().getPrecipitation(roof, world.getSeaLevel());
		boolean wet = world.isRaining() && world.isSkyVisible(roof);
		boolean raining = wet && p == Biome.Precipitation.RAIN;
		boolean snowing = wet && p == Biome.Precipitation.SNOW;
		boolean thunder = world.isThundering() && world.isRaining() && p != Biome.Precipitation.NONE;
		if (weatherKnown && driven) {
			if (thunder && !wasThundering) {
				chatter.event(Situation.THUNDER);
			} else if (raining && !wasRaining) {
				chatter.event(Situation.RAIN);
			} else if (snowing && !wasSnowing) {
				chatter.event(Situation.SNOW);
			}
		}
		weatherKnown = true;
		wasRaining = raining;
		wasSnowing = snowing;
		wasThundering = thunder;
	}

	/** The country under the team: announced once it has been in it a moment (and the first one is only noted). */
	private void region(ServerWorld world, CaravanEntity c, boolean travelling, CaravanChatter chatter) {
		if (!travelling) {
			candidateChecks = 0;
			return;
		}
		RegistryEntry<Biome> biome = world.getBiome(BlockPos.ofFloored(c.getX(), c.getY() + 1, c.getZ()));
		Situation r = CaravanChatter.region(biome.getIdAsString());
		if (r != candidate) {
			candidate = r;
			candidateChecks = 1;
		} else {
			candidateChecks++;
		}
		if (candidateChecks < REGION_CHECKS || r == region && regionKnown) {
			return;
		}
		if (regionKnown && r != null) {
			chatter.event(r);
		}
		regionKnown = true;
		region = r;
	}

	/** Villagers in sight: a village (words when it comes in sight, not when the trip starts in one). */
	private void village(ServerWorld world, CaravanEntity c, boolean travelling, CaravanChatter chatter) {
		if (!travelling) {
			return;
		}
		Box box = c.getBoundingBox().expand(VILLAGE_RADIUS, 16, VILLAGE_RADIUS);
		List<VillagerEntity> v = world.getEntitiesByClass(VillagerEntity.class, box, e -> e.isAlive());
		boolean near = v.size() >= VILLAGERS;
		if (near && !nearVillage && villageKnown) {
			chatter.event(Situation.VILLAGE);
		}
		villageKnown = true;
		nearVillage = near;
	}

	/** Monsters close by in the dark: the driver calms his horse (also the bond's fright, {@link CaravanChatterEvents#fright}). */
	private void monsters(ServerWorld world, CaravanEntity c, boolean driven, CaravanChatter chatter) {
		if (!driven || !outsideLit) {
			monstersNear = false;
			return;
		}
		Box box = c.getBoundingBox().expand(MONSTER_RADIUS, 6, MONSTER_RADIUS);
		boolean near = !world.getEntitiesByClass(HostileEntity.class, box, e -> e.isAlive()).isEmpty();
		if (near && !monstersNear) {
			chatter.event(Situation.MONSTERS);
		}
		monstersNear = near;
	}

	/** The seats inside (1 to 4) taken? */
	static boolean inside(boolean[] occupied) {
		for (int i = CaravanSpec.DRIVER + 1; i < occupied.length; i++) {
			if (occupied[i]) {
				return true;
			}
		}
		return false;
	}

	/** Gametest: the weather's levels set, synced at once. */
	void set(CaravanEntity c, double snow, double wet, double mud) {
		weather.snow = MathHelper.clamp(snow, 0, 1);
		weather.wet = MathHelper.clamp(wet, 0, 1);
		weather.mud = MathHelper.clamp(mud, 0, 1);
		c.lifeWeather(weather.pack());
	}

	/** Gametest: the lanterns looked at again now (their state forgotten when {@code fresh}: no lighting played). */
	void relight(ServerWorld world, CaravanEntity c, CaravanSettings cs, boolean fresh) {
		if (fresh) {
			lightsKnown = false;
		}
		lights(world, c, cs, c.driver() != null, c.chatterForLife());
	}

	boolean outsideLit() {
		return outsideLit;
	}

	boolean insideLit() {
		return insideLit;
	}
}
