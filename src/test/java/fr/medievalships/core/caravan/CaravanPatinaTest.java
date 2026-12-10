package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.caravan.CaravanPatina.Terrain;

/** The patina of a caravan (1.49.0, team A): the mud and the dust gathering on the way, washed, the snow shed at a gallop. */
class CaravanPatinaTest {
	/** The server's step: half a second at a gallop (0.26 block per tick, 2.6 blocks). */
	private static final double STEP = 0.5, GALLOP_BLOCKS = 2.6;

	/** Blocks on this ground at a gallop until the level crosses a value. */
	private static double blocksUntil(CaravanPatina p, Terrain t, boolean rain, java.util.function.DoubleSupplier level, double value) {
		for (int i = 1; i < 100000; i++) {
			p.step(STEP, t, GALLOP_BLOCKS, rain, 1);
			if (level.getAsDouble() >= value) {
				return i * GALLOP_BLOCKS;
			}
		}
		return Double.POSITIVE_INFINITY;
	}

	/** Seconds standing on this ground until the level falls to a value. */
	private static double secondsUntilDown(CaravanPatina p, Terrain t, boolean rain, java.util.function.DoubleSupplier level, double value) {
		for (int i = 1; i < 100000; i++) {
			p.step(STEP, t, 0, rain, 1);
			if (level.getAsDouble() <= value) {
				return i * STEP;
			}
		}
		return Double.POSITIVE_INFINITY;
	}

	@Test
	void mudGathersProgressivelyAndIsCapped() {
		CaravanPatina p = new CaravanPatina();
		// a few blocks only dirty a little, the first ones the most
		p.step(STEP, Terrain.MUD, 10, false, 1);
		double first = p.mud;
		assertTrue(first > 0.1 && first < 0.2, "10 blocks " + first);
		p.step(STEP, Terrain.MUD, 10, false, 1);
		assertTrue(p.mud - first < first, "slower and slower " + (p.mud - first));
		// well dirty after about sixty blocks, nearly full after three times as many, never more than full
		CaravanPatina q = new CaravanPatina();
		double half = blocksUntil(q, Terrain.MUD, false, () -> q.mud, 0.6);
		assertTrue(half >= 45 && half <= 70, "0.6 after " + half);
		double nearly = blocksUntil(q, Terrain.MUD, false, () -> q.mud, 0.95);
		assertTrue(nearly + half >= 150 && nearly + half <= 220, "0.95 after " + (nearly + half));
		for (int i = 0; i < 1000; i++) {
			q.step(STEP, Terrain.MUD, 50, false, 1);
		}
		assertEquals(1, q.mud, 1e-9);
		// standing still on mud gathers nothing
		CaravanPatina still = new CaravanPatina();
		still.step(60, Terrain.MUD, 0, false, 1);
		assertEquals(0, still.mud, 1e-9);
	}

	@Test
	void wetEarthAndGrassDirtySlowerAndGrassIsCapped() {
		CaravanPatina mud = new CaravanPatina(), earth = new CaravanPatina(), grass = new CaravanPatina();
		for (int i = 0; i < 10; i++) {
			mud.step(STEP, Terrain.MUD, GALLOP_BLOCKS, false, 1);
			earth.step(STEP, Terrain.WET_EARTH, GALLOP_BLOCKS, false, 1);
			grass.step(STEP, Terrain.WET_GRASS, GALLOP_BLOCKS, false, 1);
		}
		assertTrue(mud.mud > earth.mud && earth.mud > grass.mud && grass.mud > 0, mud.mud + " " + earth.mud + " " + grass.mud);
		for (int i = 0; i < 5000; i++) {
			grass.step(STEP, Terrain.WET_GRASS, GALLOP_BLOCKS, false, 1);
		}
		assertTrue(grass.mud <= CaravanPatina.WET_GRASS_CAP + 1e-9 && grass.mud > CaravanPatina.WET_GRASS_CAP - 0.02, "grass " + grass.mud);
	}

	@Test
	void dustGathersOnDrySandAndIsCappedOnPathsAndGravel() {
		CaravanPatina sand = new CaravanPatina();
		double d = blocksUntil(sand, Terrain.SAND, false, () -> sand.dust, 0.6);
		assertTrue(d >= 100 && d <= 160, "0.6 after " + d);
		assertEquals(0, sand.red, 1e-9);
		CaravanPatina path = new CaravanPatina(), gravel = new CaravanPatina();
		for (int i = 0; i < 5000; i++) {
			path.step(STEP, Terrain.DRY_EARTH, GALLOP_BLOCKS, false, 1);
			gravel.step(STEP, Terrain.GRAVEL, GALLOP_BLOCKS, false, 1);
		}
		assertEquals(CaravanPatina.EARTH_DUST_CAP, path.dust, 0.01);
		assertEquals(CaravanPatina.GRAVEL_DUST_CAP, gravel.dust, 0.01);
		// red sand turns the dust red, and back to beige on white sand
		CaravanPatina red = new CaravanPatina();
		for (int i = 0; i < 40; i++) {
			red.step(STEP, Terrain.RED_SAND, GALLOP_BLOCKS, false, 1);
		}
		assertTrue(red.red > 0.9, "red " + red.red);
		for (int i = 0; i < 200; i++) {
			red.step(STEP, Terrain.SAND, GALLOP_BLOCKS, false, 1);
		}
		assertTrue(red.red < 0.5, "back to beige " + red.red);
	}

	@Test
	void theSpeedSettingMultipliesTheGathering() {
		CaravanPatina slow = new CaravanPatina(), fast = new CaravanPatina(), none = new CaravanPatina();
		slow.step(STEP, Terrain.MUD, 10, false, 1);
		fast.step(STEP, Terrain.MUD, 10, false, 3);
		none.step(STEP, Terrain.MUD, 10, false, 0);
		assertTrue(fast.mud > slow.mud * 2.5, fast.mud + " " + slow.mud);
		assertEquals(0, none.mud, 1e-9);
	}

	@Test
	void mudCoversDustAndDriesOffOnTheRoad() {
		CaravanPatina p = new CaravanPatina().set(0, 0.8, 0);
		p.step(STEP, Terrain.MUD, 30, false, 1);
		assertTrue(p.dust < 0.8 - p.mud * 0.4, "dust " + p.dust + " mud " + p.mud);
		// a dry road shakes the dry mud off: all of it in about nine hundred blocks
		CaravanPatina q = new CaravanPatina().set(1, 0, 0);
		double blocks = 0;
		while (q.mud > 0 && blocks < 5000) {
			q.step(STEP, Terrain.NONE, GALLOP_BLOCKS, false, 1);
			blocks += GALLOP_BLOCKS;
		}
		assertEquals(CaravanPatina.FLAKE_BLOCKS, blocks, 10);
	}

	@Test
	void nothingGoesAwayStandingUnderAClearSky() {
		CaravanPatina p = new CaravanPatina().set(0.7, 0.5, 0.3);
		for (int i = 0; i < 10000; i++) {
			p.step(STEP, Terrain.NONE, 0, false, 1);
		}
		assertEquals(0.7, p.mud, 1e-9);
		assertEquals(0.5, p.dust, 1e-9);
	}

	@Test
	void theRainWashesSlowlyAndAFordFast() {
		CaravanPatina rain = new CaravanPatina().set(1, 1, 0);
		double mud = secondsUntilDown(rain, Terrain.NONE, true, () -> rain.mud, 0);
		assertTrue(mud >= 290 && mud <= 310, "rain washes the mud in " + mud);
		CaravanPatina rainDust = new CaravanPatina().set(0, 1, 0);
		double dust = secondsUntilDown(rainDust, Terrain.NONE, true, () -> rainDust.dust, 0);
		assertTrue(dust >= 85 && dust <= 95, "rain washes the dust in " + dust);
		CaravanPatina ford = new CaravanPatina().set(1, 1, 0);
		double f = secondsUntilDown(ford, Terrain.CLEAR_WATER, false, () -> Math.max(ford.mud, ford.dust), 0);
		assertTrue(f >= 5 && f <= 7, "a clear ford washes in " + f);
		// a muddy ford dirties instead, but takes the dust off
		CaravanPatina brown = new CaravanPatina().set(0, 1, 0);
		for (int i = 0; i < 20; i++) {
			brown.step(STEP, Terrain.MUDDY_WATER, 1, false, 1);
		}
		assertTrue(brown.mud > 0.2 && brown.dust == 0, brown.mud + " " + brown.dust);
	}

	@Test
	void aBucketWashesAtOnce() {
		CaravanPatina p = new CaravanPatina().set(0.9, 0.6, 0);
		assertTrue(p.dirty());
		p.wash(0.2);
		assertEquals(0.7, p.mud, 1e-9);
		assertEquals(0.3, p.dust, 1e-9);
		for (int i = 0; i < 10; i++) {
			p.wash(0.2);
		}
		assertFalse(p.dirty());
		assertEquals(0, p.mud, 1e-9);
	}

	@Test
	void theSnowFallsInClumpsAtAGallop() {
		// unchanged below the gallop
		assertEquals(0.8, CaravanPatina.shed(0.8, 10, false, true), 1e-9);
		// a burst when the team breaks into a gallop, then a steady fall
		double s = CaravanPatina.shed(0.8, 0.5, true, true);
		assertEquals(0.8 - CaravanPatina.SNOW_BURST - 0.5 / CaravanPatina.SNOW_SHED_SECONDS, s, 1e-9);
		double seconds = 0.5;
		while (s > 0 && seconds < 1000) {
			s = CaravanPatina.shed(s, 0.5, true, false);
			seconds += 0.5;
		}
		assertTrue(seconds < CaravanPatina.SNOW_SHED_SECONDS, "all down in " + seconds);
		assertEquals(0, CaravanPatina.shed(0.05, 0.5, true, true), 1e-9);
	}

	@Test
	void gaitsAndBreath() {
		assertTrue(CaravanPatina.galloping(0.26, 0.17, 0.26));
		assertFalse(CaravanPatina.galloping(0.17, 0.17, 0.26));
		assertTrue(CaravanPatina.galloping(-0.25, 0.17, 0.26));
		assertTrue(CaravanPatina.trotting(0.17, 0.09, 0.17));
		assertFalse(CaravanPatina.trotting(0.09, 0.09, 0.17));
		// the breath: a cold place or falling snow at any hour, a cool biome at night only, never in the plains
		assertTrue(CaravanPatina.breath(true, false, false, 0.8f));
		assertTrue(CaravanPatina.breath(false, true, false, 0.8f));
		assertTrue(CaravanPatina.breath(false, false, true, 0.25f));
		assertFalse(CaravanPatina.breath(false, false, false, 0.25f));
		assertFalse(CaravanPatina.breath(false, false, true, 0.8f));
	}

	@Test
	void theDustRidesInTheWeathersFreeByte() {
		int weather = CaravanWeather.pack(0.4, 0.7, 0.2);
		int packed = CaravanPatina.withDust(weather, 0.63, 0.9);
		assertEquals(0.63, CaravanPatina.dust(packed), 1e-9);
		assertTrue(CaravanPatina.redDust(packed));
		// the weather's own levels are untouched
		assertEquals(0.4, CaravanWeather.snow(packed), 1e-9);
		assertEquals(0.7, CaravanWeather.wet(packed), 1e-9);
		assertEquals(0.2, CaravanWeather.mud(packed), 1e-9);
		int beige = CaravanPatina.withDust(packed, 1, 0.1);
		assertEquals(1, CaravanPatina.dust(beige), 1e-9);
		assertFalse(CaravanPatina.redDust(beige));
		assertEquals(0, CaravanPatina.dust(weather), 1e-9);
		// the patina's mud in place of the weather's
		int mud = CaravanPatina.withMud(beige, 0.85);
		assertEquals(0.85, CaravanWeather.mud(mud), 1e-9);
		assertEquals(1, CaravanPatina.dust(mud), 1e-9);
		assertEquals(0.7, CaravanWeather.wet(mud), 1e-9);
	}

	@Test
	void groundsByTheirIds() {
		assertEquals(Terrain.MUD, CaravanPatina.terrain("minecraft:mud", false, false));
		assertEquals(Terrain.MUD, CaravanPatina.terrain("minecraft:muddy_mangrove_roots", false, false));
		assertEquals(Terrain.MUD, CaravanPatina.terrain("minecraft:soul_soil", false, false));
		assertEquals(Terrain.NONE, CaravanPatina.terrain("minecraft:mud_bricks", false, false));
		assertEquals(Terrain.NONE, CaravanPatina.terrain("minecraft:packed_mud", false, false));
		assertEquals(Terrain.DRY_EARTH, CaravanPatina.terrain("minecraft:dirt_path", false, false));
		assertEquals(Terrain.WET_EARTH, CaravanPatina.terrain("minecraft:dirt_path", false, true));
		assertEquals(Terrain.WET_EARTH, CaravanPatina.terrain("minecraft:coarse_dirt", false, true));
		assertEquals(Terrain.DRY_EARTH, CaravanPatina.terrain("farmersdelight:rich_soil", false, false));
		assertEquals(Terrain.NONE, CaravanPatina.terrain("minecraft:grass_block", false, false));
		assertEquals(Terrain.WET_GRASS, CaravanPatina.terrain("minecraft:grass_block", false, true));
		assertEquals(Terrain.SAND, CaravanPatina.terrain("minecraft:sand", false, false));
		assertEquals(Terrain.RED_SAND, CaravanPatina.terrain("minecraft:red_sand", false, false));
		assertEquals(Terrain.NONE, CaravanPatina.terrain("minecraft:sand", false, true));
		assertEquals(Terrain.NONE, CaravanPatina.terrain("minecraft:sandstone", false, false));
		assertEquals(Terrain.NONE, CaravanPatina.terrain("minecraft:soul_sand", false, false));
		assertEquals(Terrain.GRAVEL, CaravanPatina.terrain("minecraft:gravel", false, false));
		assertEquals(Terrain.NONE, CaravanPatina.terrain("minecraft:stone_bricks", false, false));
		assertEquals(Terrain.NONE, CaravanPatina.terrain("minecraft:snow_block", false, false));
		assertEquals(Terrain.NONE, CaravanPatina.terrain(null, false, false));
		// fords: brown over mud, earth, clay or grass, clear over sand, gravel, stone
		assertEquals(Terrain.MUDDY_WATER, CaravanPatina.terrain("minecraft:clay", true, false));
		assertEquals(Terrain.MUDDY_WATER, CaravanPatina.terrain("minecraft:dirt", true, false));
		assertEquals(Terrain.CLEAR_WATER, CaravanPatina.terrain("minecraft:sand", true, false));
		assertEquals(Terrain.CLEAR_WATER, CaravanPatina.terrain("minecraft:gravel", true, true));
		// the clouds' colours
		assertTrue(CaravanPatina.dustColor("minecraft:sand") != 0);
		assertTrue(CaravanPatina.dustColor("minecraft:red_sand") != CaravanPatina.dustColor("minecraft:sand"));
		assertEquals(0, CaravanPatina.dustColor("minecraft:stone"));
		assertEquals(0, CaravanPatina.dustColor("minecraft:mud"));
		assertTrue(Terrain.SAND.dusty() && !Terrain.MUD.dusty() && Terrain.CLEAR_WATER.water());
	}

	@Test
	void savedAndLoaded() {
		String s = CaravanPatina.save(0.5, 0.25, 1, 0.123);
		assertEquals("500,250,1000,123", s);
		double[] v = CaravanPatina.load(s);
		assertEquals(0.5, v[0], 1e-9);
		assertEquals(0.25, v[1], 1e-9);
		assertEquals(1, v[2], 1e-9);
		assertEquals(0.123, v[3], 1e-9);
		double[] broken = CaravanPatina.load("abc,2000");
		assertEquals(0, broken[0], 1e-9);
		assertEquals(1, broken[1], 1e-9);
		assertEquals(0, broken[3], 1e-9);
		assertEquals(4, CaravanPatina.load(null).length);
		CaravanPatina p = new CaravanPatina().set(Double.NaN, 2, -1);
		assertEquals(0, p.mud, 1e-9);
		assertEquals(1, p.dust, 1e-9);
		assertEquals(0, p.red, 1e-9);
	}

	@Test
	void settingsOnByDefaultAndClamped() {
		CaravanSettings s = new CaravanSettings();
		assertTrue(s.patina && s.patinaWash && s.patinaParticles);
		assertEquals(1.0, s.patinaSpeed, 1e-9);
		s.patinaSpeed = 9;
		assertEquals(5, s.sanitize().patinaSpeed, 1e-9);
		s.patinaSpeed = -1;
		assertEquals(0, s.sanitize().patinaSpeed, 1e-9);
		s.patinaSpeed = Double.NaN;
		assertEquals(1.0, s.sanitize().patinaSpeed, 1e-9);
	}
}
