package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanRoads.Surface;

/** Roads and rough ground (1.43.0): the multipliers, the tags, the speeds the team reaches, the settings. */
class CaravanRoadsTest {
	private static final Surface R = Surface.ROUTE, N = Surface.NORMAL, L = Surface.LENT;

	@Test
	void eachSurfaceAndTheTeamsAverage() {
		assertEquals(1.2, CaravanRoads.factor(R, 1.2, 0.7), 1e-12);
		assertEquals(1.0, CaravanRoads.factor(N, 1.2, 0.7), 1e-12);
		assertEquals(0.7, CaravanRoads.factor(L, 1.2, 0.7), 1e-12);
		assertEquals(1.0, CaravanRoads.factor((Surface) null, 1.2, 0.7), 1e-12);
		Surface[] allRoad = {R, R, R, R}, twoHooves = {R, R};
		assertEquals(1.2, CaravanRoads.factor(allRoad, twoHooves, 1.2, 0.7), 1e-12, "the whole team on the road");
		assertEquals(0.7, CaravanRoads.factor(new Surface[] {L, L, L, L}, new Surface[] {L, L}, 1.2, 0.7), 1e-12, "in the sand");
		assertEquals(1.0, CaravanRoads.factor(new Surface[] {N, N, N, N}, new Surface[] {N, N}, 1.2, 0.7), 1e-12, "on grass");
		// the horse on the road, the wagon still on the grass: half the bonus
		assertEquals(1.1, CaravanRoads.factor(new Surface[] {N, N, N, N}, twoHooves, 1.2, 0.7), 1e-12);
		// two wheels in the sand
		assertEquals((0.85 + 1) / 2, CaravanRoads.factor(new Surface[] {L, L, N, N}, new Surface[] {N, N}, 1.2, 0.7), 1e-12);
		assertEquals(1.2, CaravanRoads.factor(null, twoHooves, 1.2, 0.7), 1e-12);
		assertEquals(1.0, CaravanRoads.factor(null, new Surface[0], 1.2, 0.7), 1e-12);
	}

	@Test
	void theDriversSign() {
		assertEquals(1, CaravanRoads.indicator(1.2));
		assertEquals(1, CaravanRoads.indicator(1.05));
		assertEquals(0, CaravanRoads.indicator(1.0));
		assertEquals(0, CaravanRoads.indicator(0.99));
		assertEquals(-1, CaravanRoads.indicator(0.85));
	}

	private static Set<String> tag(String name) throws Exception {
		try (InputStream in = CaravanRoadsTest.class.getResourceAsStream("/data/medievalships/tags/block/" + name + ".json")) {
			assertNotNull(in, name + " is in the mod's data");
			JsonObject o = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
			assertFalse(o.get("replace").getAsBoolean(), "a datapack adds to it, the mod never replaces another's");
			Set<String> out = new HashSet<>();
			for (JsonElement e : o.getAsJsonArray("values")) {
				String id = e.getAsString();
				assertTrue(id.matches("#?[a-z0-9_.-]+:[a-z0-9_./-]+"), id);
				assertTrue(out.add(id), "twice: " + id);
			}
			return out;
		}
	}

	@Test
	void theTagsHoldTheRoadsAndTheSlowGround() throws Exception {
		Set<String> roads = tag(CaravanRoads.ROUTES_TAG), slow = tag(CaravanRoads.SLOW_TAG);
		for (String id : List.of("minecraft:dirt_path", "minecraft:cobblestone", "minecraft:stone_bricks", "minecraft:smooth_stone",
				"minecraft:bricks", "minecraft:gravel", "minecraft:packed_mud", "minecraft:mud_bricks", "#minecraft:planks",
				"#minecraft:wooden_slabs", "minecraft:stone_brick_slab", "minecraft:cobblestone_stairs")) {
			assertTrue(roads.contains(id), "road: " + id);
		}
		for (String id : List.of("#minecraft:sand", "minecraft:snow", "minecraft:snow_block", "minecraft:powder_snow", "minecraft:mud",
				"minecraft:soul_sand", "minecraft:soul_soil", "minecraft:clay")) {
			assertTrue(slow.contains(id), "slow: " + id);
		}
		Set<String> both = new HashSet<>(roads);
		both.retainAll(slow);
		assertEquals(Set.of(), both, "a block is a road or slow ground, never both");
		assertFalse(roads.contains("minecraft:grass_block") || slow.contains("minecraft:grass_block"), "grass is normal ground");
	}

	/** The speed a team reaches on flat ground at a step, with the ground's multiplier. */
	private static double reached(double factor, double step) {
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		CaravanMotionTest.Grid g = CaravanMotionTest.flat();
		for (int t = 0; t < 160; t++) {
			m.terrainFactor = factor;
			m.tick(CaravanMotion.Input.toward(step * factor, 0), g);
		}
		return m.speed;
	}

	@Test
	void faster_on_a_road_slower_in_the_sand() {
		CaravanSettings s = new CaravanSettings().sanitize();
		double medium = s.stepSpeed(CaravanGears.MEDIUM), fast = s.stepSpeed(CaravanGears.FAST);
		double road = reached(s.roadSpeed, medium), grass = reached(1, medium), sand = reached(s.roughSpeed, medium);
		assertEquals(medium * 1.2, road, 1e-6);
		assertEquals(medium, grass, 1e-6);
		assertEquals(medium * 0.7, sand, 1e-6);
		assertTrue(road > grass && grass > sand);
		// the gallop on a road goes beyond the top speed of the plain, never beyond its own
		assertEquals(fast * 1.2, reached(1.2, fast), 1e-6);
		assertEquals(fast, reached(1.0, fast), 1e-6);
		// held keys (the setting "maintenir"): the top speed follows the ground, the wagon slows down entering the sand
		CaravanMotion m = CaravanMotionTest.team(0.5, 0, 0.5, 0);
		CaravanMotionTest.Grid g = CaravanMotionTest.flat();
		for (int t = 0; t < 120; t++) {
			m.terrainFactor = 1.2;
			m.tick(CaravanMotionTest.FORWARD, g);
		}
		assertEquals(m.params().maxSpeed * 1.2, m.speed, 1e-9);
		double before = m.speed;
		m.terrainFactor = 0.7;
		m.tick(CaravanMotionTest.FORWARD, g);
		assertTrue(m.speed < before, "slows down in the sand");
		for (int t = 0; t < 200; t++) {
			m.tick(CaravanMotionTest.FORWARD, g);
		}
		assertEquals(m.params().maxSpeed * 0.7, m.speed, 1e-9);
	}

	@Test
	void theSettingsAreBounded() {
		CaravanSettings s = new CaravanSettings();
		assertTrue(s.trunk && s.autoDoor && s.terrainHud);
		assertEquals(3, s.trunkRows);
		s.trunkRows = 9;
		s.roadSpeed = 7;
		s.roughSpeed = Double.NaN;
		s.sanitize();
		assertEquals(6, s.trunkRows);
		assertEquals(2.0, s.roadSpeed, 1e-12);
		assertEquals(CaravanRoads.DEFAULT_ROUGH, s.roughSpeed, 1e-12);
		s.trunkRows = 0;
		s.roughSpeed = 0.01;
		s.sanitize();
		assertEquals(1, s.trunkRows);
		assertEquals(0.2, s.roughSpeed, 1e-12);
	}
}
