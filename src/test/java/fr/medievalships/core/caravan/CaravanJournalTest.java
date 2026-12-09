package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.Gson;

/**
 * 1.47.0 (équipe C) : le carnet de route. La distance s'accumule pas à pas (un téléport ne compte pas), les biomes une
 * fois chacun dans l'ordre, les gués, les arrivées et les bêtes ; le record de cœurs ; les lignes en français ; relu
 * depuis le JSON enregistré (champs absents ou faux), tout reste utilisable.
 */
class CaravanJournalTest {
	@Test
	void theDistanceAddsUpStepByStep() {
		CaravanJournal j = new CaravanJournal();
		for (int i = 0; i < 1000; i++) {
			assertTrue(j.travel(0.25));
		}
		assertEquals(250.0, j.distance, 1e-9);
		assertFalse(j.travel(40), "a teleport");
		assertFalse(j.travel(-1));
		assertFalse(j.travel(Double.NaN));
		assertEquals(250.0, j.distance, 1e-9);
		j.drive(1200 * 65);
		j.drive(-5);
		assertEquals(1200 * 65, j.driveTicks);
		assertEquals("1 h 05 min", CaravanJournal.formatDuration(j.driveTicks));
	}

	@Test
	void biomesFordsArrivalsAndBeasts() {
		CaravanJournal j = new CaravanJournal();
		assertTrue(j.biome("minecraft:plains"));
		assertTrue(j.biome("minecraft:forest"));
		assertFalse(j.biome("minecraft:plains"), "once each");
		assertFalse(j.biome(""));
		assertEquals(List.of("minecraft:plains", "minecraft:forest"), j.biomes);
		for (int i = 0; i < CaravanJournal.MAX_BIOMES + 10; i++) {
			j.biome("mod:b" + i);
		}
		assertEquals(CaravanJournal.MAX_BIOMES, j.biomes.size());
		j.ford();
		j.ford();
		assertEquals(2, j.fords);
		j.arrived(1200);
		j.arrived(-3);
		assertEquals(2, j.arrivals);
		assertEquals(1200, j.arrivalDistance, 1e-9);
		j.animalTied("minecraft:cow");
		j.mobBoarded("minecraft:villager");
		j.mobBoarded("minecraft:cow");
		assertEquals(3, j.beasts());
		assertEquals(List.of("minecraft:cow", "minecraft:villager"), j.beastKinds);
		assertTrue(j.hearts(3));
		assertFalse(j.hearts(2));
		assertTrue(j.hearts(5));
		assertEquals(5, j.bestHearts);
	}

	@Test
	void itsLinesAreInFrench() {
		assertEquals("0 m", CaravanJournal.formatDistance(0));
		assertEquals("350 m", CaravanJournal.formatDistance(350.4));
		assertEquals("1,2 km", CaravanJournal.formatDistance(1290));
		assertEquals("3 km", CaravanJournal.formatDistance(3000));
		assertEquals("12 km", CaravanJournal.formatDistance(12_700));
		assertEquals("45 min", CaravanJournal.formatDuration(45 * 1200));
		CaravanJournal j = new CaravanJournal();
		j.distance = 1500;
		j.biome("minecraft:plains");
		j.animalTied("minecraft:cow");
		List<String> lines = j.lines(2, CaravanMilestones.total());
		assertEquals("Distance parcourue : 1,5 km", lines.get(0));
		assertTrue(lines.contains("Biomes traversés : 1"));
		assertTrue(lines.contains("Bêtes transportées : 1 (1 attachées, 0 à bord)"));
		assertEquals("Progrès : 2 / " + CaravanMilestones.total(), lines.get(lines.size() - 1));
	}

	@Test
	void readBackFromItsJsonEverythingIsUsable() {
		Gson gson = new Gson();
		CaravanJournal j = new CaravanJournal();
		j.distance = 1234.5;
		j.biome("minecraft:desert");
		j.dyed = true;
		CaravanJournal back = gson.fromJson(gson.toJson(j), CaravanJournal.class).sanitize();
		assertEquals(1234.5, back.distance, 1e-9);
		assertEquals(List.of("minecraft:desert"), back.biomes);
		assertTrue(back.dyed);
		CaravanJournal odd = gson.fromJson("{\"distance\":-5,\"fords\":-2,\"biomes\":null}", CaravanJournal.class).sanitize();
		assertEquals(0, odd.distance);
		assertEquals(0, odd.fords);
		assertEquals(new ArrayList<>(), odd.biomes);
		assertEquals(new ArrayList<>(), odd.beastKinds);
	}
}
