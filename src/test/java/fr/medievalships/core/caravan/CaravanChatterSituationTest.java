package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Random;
import java.util.Set;
import java.util.function.DoubleSupplier;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanChatter.Situation;

/** The driver's words in context (1.46.0): which phrase for which event, the cooldowns, the gaps, the priorities, the name. */
class CaravanChatterSituationTest {
	private static DoubleSupplier random(long seed) {
		Random r = new Random(seed);
		return r::nextDouble;
	}

	private static JsonObject resource(String path) {
		try (InputStream in = CaravanChatterSituationTest.class.getResourceAsStream(path)) {
			return in == null ? null : JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
		} catch (Exception e) {
			return null;
		}
	}

	/** Ticks a driver on a trip (no lines of the trip: neither tunes nor words) until a line comes, at most {@code max} ticks. */
	private static CaravanChatter.Line until(CaravanChatter c, int max, DoubleSupplier r, boolean driven) {
		for (int i = 0; i < max; i++) {
			CaravanChatter.Line l = c.tick(driven, 0.15, false, false, false, 40, 120, r);
			if (l != null) {
				return l;
			}
		}
		return null;
	}

	@Test
	void fortyFivePhrasesAtLeastAllInFrenchInBothLanguages() {
		assertTrue(CaravanChatter.SITUATION_PHRASES >= 45, "" + CaravanChatter.SITUATION_PHRASES);
		Set<String> keys = new HashSet<>();
		for (int i = 0; i < CaravanChatter.SITUATION_PHRASES; i++) {
			keys.add(CaravanChatter.situationKey(i));
		}
		assertEquals(CaravanChatter.SITUATION_PHRASES, keys.size());
		JsonObject fr = resource("/assets/medievalships/lang/fr_fr.json"), en = resource("/assets/medievalships/lang/en_us.json");
		assertNotNull(fr);
		assertNotNull(en);
		for (String k : keys) {
			assertTrue(fr.has(k), "fr_fr " + k);
			assertTrue(en.has(k), "en_us " + k);
			assertFalse(fr.get(k).getAsString().isBlank(), k);
			// the dialogues are in French whatever the game's language
			assertEquals(fr.get(k).getAsString(), en.get(k).getAsString(), k);
		}
		// the dusk's first words, as asked
		assertEquals("La nuit tombe… allumons les lanternes.", fr.get("medievalships.caravane.cocher.situation.crepuscule.1").getAsString());
		// the name's phrases take it
		for (int n = 0; n < Situation.NAME.phrases; n++) {
			assertTrue(fr.get(CaravanChatter.situationKey(Situation.NAME.phrase(n))).getAsString().contains("%s"));
		}
	}

	@Test
	void linesInContextAreSyncedAsOneNumber() {
		for (int i = 0; i < CaravanChatter.SITUATION_PHRASES; i++) {
			for (int a = 0; a <= CaravanChatter.ANSWER_NEIGH; a++) {
				CaravanChatter.Line l = new CaravanChatter.Line(CaravanChatter.SITUATION, i, a);
				assertEquals(l, CaravanChatter.Line.decode(l.encode()));
				assertTrue(l.words());
				assertEquals(CaravanChatter.TALK_TICKS, l.ticks());
				assertNotNull(l.situation());
				assertTrue(l.phraseKey().startsWith("medievalships.caravane.cocher.situation." + l.situation().key + "."));
			}
		}
		assertEquals("medievalships.caravane.cocher.situation.pluie.1", CaravanChatter.situationKey(0));
		assertEquals(Situation.RAIN, Situation.ofPhrase(0));
		assertEquals(Situation.NAME, Situation.ofPhrase(CaravanChatter.SITUATION_PHRASES - 1));
		assertEquals(Situation.THUNDER, Situation.of("orage"));
		assertEquals(Situation.HEART, Situation.of("heart"));
		assertNull(Situation.of("licorne"));
	}

	@Test
	void anEventIsSaidAtTheNextFreeMoment() {
		CaravanChatter c = new CaravanChatter();
		DoubleSupplier r = random(1);
		assertTrue(c.event(Situation.RAIN));
		CaravanChatter.Line l = c.tick(true, 0.15, false, false, false, 40, 120, r);
		assertNotNull(l);
		assertEquals(Situation.RAIN, l.situation());
		assertTrue(c.playing());
		// never two at once: another event waits for the end of the words, then for the gap between two
		assertTrue(c.event(Situation.VILLAGE));
		int waited = 0;
		CaravanChatter.Line next = null;
		for (; waited < 2000 && next == null; waited++) {
			next = c.tick(true, 0.15, false, false, false, 40, 120, r);
		}
		assertNull(next, "the village waited longer than an event may: dropped");
		assertNull(c.pending());
	}

	@Test
	void theGapAndTheCooldowns() {
		CaravanChatter c = new CaravanChatter();
		DoubleSupplier r = random(2);
		c.event(Situation.FOREST);
		assertEquals(Situation.FOREST, until(c, 5, r, true).situation());
		// 10 s later: within the gap of 20 s, a new country waits; said at 20 s
		for (int i = 0; i < 199; i++) {
			assertNull(c.tick(true, 0.15, false, false, false, 40, 120, r));
		}
		assertTrue(c.event(Situation.DESERT));
		int t = 0;
		CaravanChatter.Line l = null;
		for (; t < 400 && l == null; t++) {
			l = c.tick(true, 0.15, false, false, false, 40, 120, r);
		}
		assertNotNull(l);
		assertEquals(Situation.DESERT, l.situation());
		assertTrue(t >= 195 && t <= 205, "said after " + t);
		// the forest again soon: refused (4 minutes)
		assertFalse(c.event(Situation.FOREST));
		for (int i = 0; i < Situation.FOREST.cooldownSeconds * 20; i++) {
			c.tick(true, 0.15, false, false, false, 40, 120, r);
		}
		assertTrue(c.event(Situation.FOREST));
		// the kilometre has no cooldown
		CaravanChatter k = new CaravanChatter();
		assertTrue(k.event(Situation.KILOMETRE));
		until(k, 5, r, true);
		assertTrue(k.event(Situation.KILOMETRE));
	}

	@Test
	void priorities() {
		CaravanChatter c = new CaravanChatter();
		DoubleSupplier r = random(3);
		// busy (a change of step): the event waits; a more important one replaces it, a less important one does not
		assertTrue(c.event(Situation.KILOMETRE));
		assertNull(c.tick(true, 0.15, true, false, false, 40, 120, r));
		assertTrue(c.event(Situation.MONSTERS));
		assertFalse(c.event(Situation.VILLAGE));
		assertEquals(Situation.MONSTERS, c.pending());
		assertNull(c.tick(true, 0.15, true, false, false, 40, 120, r));
		CaravanChatter.Line l = c.tick(true, 0.15, false, false, false, 40, 120, r);
		assertEquals(Situation.MONSTERS, l.situation());
		// urgent: only 4 s after other words in context
		c.event(Situation.MEAL);
		int t = 0;
		CaravanChatter.Line m = null;
		for (; t < 400 && m == null; t++) {
			m = c.tick(false, 0, false, false, false, 40, 120, r);
		}
		assertNotNull(m);
		assertEquals(Situation.MEAL, m.situation());
		assertTrue(t >= CaravanChatter.TALK_TICKS - 1 && t <= CaravanChatter.URGENT_GAP_TICKS + 2, "after " + t);
	}

	@Test
	void theDriverIsNeededExceptForTheHorsesEvents() {
		DoubleSupplier r = random(4);
		CaravanChatter c = new CaravanChatter();
		c.event(Situation.RAIN);
		assertNull(until(c, 100, r, false), "nobody on the bench: the rain is not announced");
		c = new CaravanChatter();
		c.event(Situation.HEART);
		CaravanChatter.Line l = until(c, 5, r, false);
		assertNotNull(l, "a heart of the horse's bond: said even with the owner on foot");
		assertEquals(Situation.HEART, l.situation());
		// a line in context under way is not cut by the lack of a driver
		assertTrue(c.playing());
		c.tick(false, 0, false, false, false, 40, 120, r);
		assertTrue(c.playing());
		// and the setting turns them off
		CaravanChatter off = new CaravanChatter();
		off.situations(false);
		assertFalse(off.event(Situation.RAIN));
	}

	@Test
	void hushedLikeTheOtherLines() {
		CaravanChatter c = new CaravanChatter();
		DoubleSupplier r = random(5);
		c.event(Situation.THUNDER);
		until(c, 5, r, true);
		assertTrue(c.hush());
		assertFalse(c.playing());
	}

	@Test
	void aNamedHorseIsCalledByItsNameNowAndThen() {
		DoubleSupplier r = random(6);
		CaravanChatter c = new CaravanChatter();
		c.named(true);
		int named = 0, talks = 0;
		for (int i = 0; i < 20 * 60 * 60; i++) {
			CaravanChatter.Line l = c.tick(true, 0.15, false, false, true, 10, 20, r);
			if (l == null) {
				continue;
			}
			talks++;
			if (l.situation() == Situation.NAME) {
				named++;
			}
		}
		assertTrue(talks > 100, "" + talks);
		assertTrue(named > talks / 5 && named < talks / 2, named + " / " + talks);
		// unnamed: never
		CaravanChatter u = new CaravanChatter();
		for (int i = 0; i < 20 * 60 * 30; i++) {
			CaravanChatter.Line l = u.tick(true, 0.15, false, false, true, 10, 20, r);
			assertTrue(l == null || l.kind() == CaravanChatter.TALK);
		}
	}

	@Test
	void forcedWordsInContext() {
		CaravanChatter c = new CaravanChatter();
		DoubleSupplier r = random(7);
		CaravanChatter.Line l = c.forceSituation(Situation.DUSK, 0, 40, 120, r);
		assertEquals("medievalships.caravane.cocher.situation.crepuscule.1", l.phraseKey());
		assertTrue(c.playing());
		assertEquals(1, c.lines());
		CaravanChatter.Line d = c.forceSituation(Situation.SEA, -1, 40, 120, r);
		assertEquals(Situation.SEA, d.situation());
	}

	@Test
	void biomesToCountries() {
		assertEquals(Situation.DESERT, CaravanChatter.region("minecraft:desert"));
		assertEquals(Situation.DESERT, CaravanChatter.region("minecraft:wooded_badlands"));
		assertEquals(Situation.FOREST, CaravanChatter.region("minecraft:dark_forest"));
		assertEquals(Situation.FOREST, CaravanChatter.region("minecraft:old_growth_spruce_taiga"));
		assertEquals(Situation.FOREST, CaravanChatter.region("minecraft:cherry_grove"));
		assertEquals(Situation.SNOWY, CaravanChatter.region("minecraft:snowy_plains"));
		assertEquals(Situation.SNOWY, CaravanChatter.region("minecraft:ice_spikes"));
		assertEquals(Situation.SNOWY, CaravanChatter.region("minecraft:snowy_taiga"));
		assertEquals(Situation.SWAMP, CaravanChatter.region("minecraft:swamp"));
		assertEquals(Situation.SWAMP, CaravanChatter.region("minecraft:mangrove_swamp"));
		assertEquals(Situation.JUNGLE, CaravanChatter.region("minecraft:bamboo_jungle"));
		assertEquals(Situation.MOUNTAINS, CaravanChatter.region("minecraft:stony_peaks"));
		assertEquals(Situation.MOUNTAINS, CaravanChatter.region("minecraft:windswept_hills"));
		assertEquals(Situation.SEA, CaravanChatter.region("minecraft:beach"));
		assertEquals(Situation.SEA, CaravanChatter.region("minecraft:snowy_beach"));
		assertEquals(Situation.SEA, CaravanChatter.region("minecraft:stony_shore"));
		assertEquals(Situation.SEA, CaravanChatter.region("minecraft:warm_ocean"));
		assertNull(CaravanChatter.region("minecraft:plains"));
		assertNull(CaravanChatter.region("minecraft:river"));
		assertNull(CaravanChatter.region("minecraft:meadow"));
		assertNull(CaravanChatter.region("minecraft:crimson_forest"));
		assertNull(CaravanChatter.region("minecraft:end_highlands"));
		assertNull(CaravanChatter.region(null));
		for (Situation s : Situation.values()) {
			assertEquals(s == Situation.DESERT || s == Situation.FOREST || s == Situation.SNOWY || s == Situation.SWAMP || s == Situation.JUNGLE
					|| s == Situation.MOUNTAINS || s == Situation.SEA, s.region(), s.name());
		}
	}
}
