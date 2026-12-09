package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.EnumSet;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanMilestones.Milestone;

/**
 * 1.47.0 (équipe C) : les progrès de l'onglet « Caravanes » : leurs conditions lues dans le carnet, et leurs fichiers
 * livrés (un par progrès, parent juste, critère {@code minecraft:impossible} « code », titre et description en
 * français dans les deux langues, icône = un objet caravane).
 */
class CaravanMilestonesTest {
	@Test
	void theConditionsAreReadInTheJournal() {
		CaravanJournal j = new CaravanJournal();
		assertEquals(EnumSet.noneOf(Milestone.class), CaravanMilestones.earned(j));
		j.summons = 1;
		assertEquals(EnumSet.of(Milestone.RACINE, Milestone.PREMIERE), CaravanMilestones.earned(j));
		j.distance = 999;
		assertFalse(CaravanMilestones.earned(Milestone.UN_KM, j));
		j.distance = 10_000;
		assertTrue(CaravanMilestones.earned(Milestone.UN_KM, j));
		assertTrue(CaravanMilestones.earned(Milestone.DIX_KM, j));
		assertFalse(CaravanMilestones.earned(Milestone.CENT_KM, j));
		for (int i = 0; i < 9; i++) {
			j.biome("minecraft:b" + i);
		}
		assertFalse(CaravanMilestones.earned(Milestone.DIX_BIOMES, j));
		j.biome("minecraft:b9");
		assertTrue(CaravanMilestones.earned(Milestone.DIX_BIOMES, j));
		j.ford();
		j.named = true;
		j.hearts(4);
		assertTrue(CaravanMilestones.earned(Milestone.GUE, j));
		assertTrue(CaravanMilestones.earned(Milestone.NOMME, j));
		assertFalse(CaravanMilestones.earned(Milestone.CINQ_COEURS, j));
		j.hearts(5);
		assertTrue(CaravanMilestones.earned(Milestone.CINQ_COEURS, j));
		j.dyed = true;
		j.adorned = true;
		j.arrived(300);
		j.animalTied("minecraft:cow");
		assertFalse(CaravanMilestones.earned(Milestone.PASSAGER, j));
		j.mobBoarded("minecraft:villager");
		j.distance = 100_000;
		assertEquals(EnumSet.allOf(Milestone.class), CaravanMilestones.earned(j));
		assertEquals(Milestone.values().length - 1, CaravanMilestones.total());
	}

	@Test
	void theTreeHoldsTogether() {
		Set<String> ids = new java.util.HashSet<>();
		for (Milestone m : Milestone.values()) {
			assertTrue(ids.add(m.id), "unique id " + m.id);
			assertEquals("caravanes/" + m.id, m.path());
			if (m == Milestone.RACINE) {
				assertNull(m.parent);
			} else {
				assertNotNull(m.parent, m.id);
				assertTrue(m.parent.ordinal() < m.ordinal(), m.id + ": its parent before it (granted first)");
			}
		}
		assertTrue(Milestone.values().length >= 12);
	}

	private static JsonObject resource(String path) throws Exception {
		try (InputStream in = CaravanMilestonesTest.class.getResourceAsStream(path)) {
			return in == null ? null : JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
		}
	}

	@Test
	void everyAdvancementFileIsShippedAndTranslatedInFrench() throws Exception {
		JsonObject fr = resource("/assets/medievalships/lang/fr_fr.json");
		JsonObject en = resource("/assets/medievalships/lang/en_us.json");
		for (Milestone m : Milestone.values()) {
			JsonObject a = resource("/data/medievalships/advancement/" + m.path() + ".json");
			assertNotNull(a, m.path());
			if (m.parent == null) {
				assertFalse(a.has("parent"));
				assertTrue(a.getAsJsonObject("display").has("background"), "the root sets the tab's background");
			} else {
				assertEquals("medievalships:" + m.parent.path(), a.get("parent").getAsString(), m.id);
			}
			JsonObject crit = a.getAsJsonObject("criteria").getAsJsonObject(CaravanMilestones.CRITERION);
			assertEquals("minecraft:impossible", crit.get("trigger").getAsString(), m.id);
			JsonObject display = a.getAsJsonObject("display");
			assertTrue(display.getAsJsonObject("icon").get("id").getAsString().startsWith("medievalships:caravane_"), m.id);
			for (String part : new String[] {"title", "description"}) {
				String key = display.getAsJsonObject(part).get("translate").getAsString();
				assertNotNull(fr.get(key), key);
				assertEquals(fr.get(key).getAsString(), en.get(key).getAsString(), key + ": French in en_us too");
				assertEquals(fr.get(key).getAsString(), display.getAsJsonObject(part).get("fallback").getAsString(), key);
			}
		}
	}
}
