package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.caravan.CaravanWeather.Conditions;
import fr.medievalships.core.caravan.CaravanWeather.Ground;

/** The weather on a caravan (1.46.0): the snow piling up and melting, the wet body drying, the mud and its washing. */
class CaravanWeatherTest {
	private static final Conditions SNOWING = new Conditions(true, false, true, false, false, Ground.DRY, 0);
	private static final Conditions RAIN = new Conditions(false, true, false, false, false, Ground.DRY, 0);
	private static final Conditions SUN = Conditions.CLEAR;

	/** Seconds of these conditions, by half seconds (as the server does), until the level crosses a value. */
	private static double secondsUntil(CaravanWeather w, Conditions c, java.util.function.DoubleSupplier level, boolean up, double value) {
		for (int i = 1; i < 100000; i++) {
			w.step(0.5, c);
			if (up ? level.getAsDouble() >= value : level.getAsDouble() <= value) {
				return i * 0.5;
			}
		}
		return Double.POSITIVE_INFINITY;
	}

	@Test
	void snowPilesUpInTwoMinutesAndMeltsInThree() {
		CaravanWeather w = new CaravanWeather();
		double up = secondsUntil(w, SNOWING, () -> w.snow, true, 1);
		assertTrue(up >= 115 && up <= 125, "up in " + up);
		// in a cold country without falling snow, it gathers as well (and never melts there)
		CaravanWeather cold = new CaravanWeather();
		double c = secondsUntil(cold, new Conditions(false, false, true, false, false, Ground.DRY, 0), () -> cold.snow, true, 1);
		assertTrue(c <= 125, "cold " + c);
		double melt = secondsUntil(w, SUN, () -> w.snow, false, 0);
		assertTrue(melt >= 175 && melt <= 185, "melts in " + melt);
		// under the rain as well, and three times faster in the Nether
		w.snow = 1;
		double rain = secondsUntil(w, RAIN, () -> w.snow, false, 0);
		assertTrue(rain >= 175 && rain <= 185, "rain " + rain);
		w.snow = 1;
		double hot = secondsUntil(w, new Conditions(false, false, false, true, false, Ground.DRY, 0), () -> w.snow, false, 0);
		assertTrue(hot >= 55 && hot <= 65, "hot " + hot);
		// under a roof: no new snow; in the cold under a roof, it stays
		CaravanWeather roof = new CaravanWeather();
		roof.step(60, new Conditions(true, false, true, false, true, Ground.DRY, 0));
		assertEquals(0, roof.snow, 1e-9);
		roof.snow = 0.5;
		roof.step(60, new Conditions(false, false, true, false, true, Ground.DRY, 0));
		assertEquals(0.5, roof.snow, 1e-9);
	}

	@Test
	void wetUnderTheRainDryInAMinute() {
		CaravanWeather w = new CaravanWeather();
		double up = secondsUntil(w, RAIN, () -> w.wet, true, 1);
		assertTrue(up >= 10 && up <= 14, "wet in " + up);
		double dry = secondsUntil(w, SUN, () -> w.wet, false, 0);
		assertTrue(dry >= 58 && dry <= 62, "dry in " + dry);
		// the snow does not wet it; a ford does
		CaravanWeather s = new CaravanWeather();
		s.step(60, SNOWING);
		assertEquals(0, s.wet, 1e-9);
		s.step(20, new Conditions(false, false, false, false, false, Ground.CLEAR_WATER, 0));
		assertEquals(1, s.wet, 1e-9);
	}

	@Test
	void mudByTheBlocksWashedByWaterAndRain() {
		CaravanWeather w = new CaravanWeather();
		// 48 blocks on mud at a trot (0.17 block per tick: 1.7 blocks per half second)
		double t = secondsUntil(w, new Conditions(false, false, false, false, false, Ground.MUD, 1.7), () -> w.mud, true, 1);
		assertTrue(t * 3.4 >= 47 && t * 3.4 <= 50, "full after " + t * 3.4 + " blocks");
		// standing on mud: nothing more, nothing less
		w.mud = 0.5;
		w.step(30, new Conditions(false, false, false, false, false, Ground.MUD, 0));
		assertEquals(0.5, w.mud, 1e-9);
		// wet earth: half as fast
		CaravanWeather e = new CaravanWeather();
		e.step(0.5, new Conditions(false, true, false, false, false, Ground.WET_EARTH, 24));
		assertTrue(e.mud > 0.2 && e.mud < 0.26, "" + e.mud);
		// a clear ford washes it in 8 s; the rain in 3 minutes; by itself in 15
		w.mud = 1;
		double ford = secondsUntil(w, new Conditions(false, false, false, false, false, Ground.CLEAR_WATER, 0.5), () -> w.mud, false, 0);
		assertTrue(ford <= 8.5, "ford " + ford);
		w.mud = 1;
		double rain = secondsUntil(w, RAIN, () -> w.mud, false, 0);
		assertTrue(rain >= 145 && rain <= 185, "rain " + rain);
		w.mud = 1;
		double flake = secondsUntil(w, SUN, () -> w.mud, false, 0);
		assertTrue(flake >= 850 && flake <= 950, "flake " + flake);
		// a muddy ford dirties
		CaravanWeather m = new CaravanWeather();
		m.step(0.5, new Conditions(false, false, false, false, false, Ground.MUDDY_WATER, 12));
		assertTrue(m.mud > 0.2, "" + m.mud);
	}

	@Test
	void groundsOfTheBlocks() {
		assertEquals(Ground.MUD, CaravanWeather.ground("minecraft:mud", false, false));
		assertEquals(Ground.MUD, CaravanWeather.ground("minecraft:muddy_mangrove_roots", false, false));
		assertEquals(Ground.DRY, CaravanWeather.ground("minecraft:packed_mud", false, true));
		assertEquals(Ground.DRY, CaravanWeather.ground("minecraft:mud_bricks", false, false));
		assertEquals(Ground.DRY, CaravanWeather.ground("minecraft:dirt", false, false));
		assertEquals(Ground.WET_EARTH, CaravanWeather.ground("minecraft:dirt", false, true));
		assertEquals(Ground.WET_EARTH, CaravanWeather.ground("minecraft:dirt_path", false, true));
		assertEquals(Ground.DRY, CaravanWeather.ground("minecraft:grass_block", false, true));
		assertEquals(Ground.MUDDY_WATER, CaravanWeather.ground("minecraft:clay", true, false));
		assertEquals(Ground.MUDDY_WATER, CaravanWeather.ground("minecraft:mud", true, false));
		assertEquals(Ground.CLEAR_WATER, CaravanWeather.ground("minecraft:sand", true, false));
		assertEquals(Ground.CLEAR_WATER, CaravanWeather.ground("minecraft:gravel", true, true));
		assertEquals(Ground.DRY, CaravanWeather.ground(null, false, false));
	}

	@Test
	void syncedAsOneNumber() {
		int p = CaravanWeather.pack(0.37, 1, 0.004);
		assertEquals(0.37, CaravanWeather.snow(p), 1e-9);
		assertEquals(1, CaravanWeather.wet(p), 1e-9);
		assertEquals(0, CaravanWeather.mud(p), 1e-9);
		assertEquals(0, CaravanWeather.pack(0, 0, 0));
		assertEquals(CaravanWeather.pack(1, 1, 1), CaravanWeather.pack(7, 2, Double.POSITIVE_INFINITY));
		assertEquals(0, CaravanWeather.pack(Double.NaN, -1, 0));
	}
}
