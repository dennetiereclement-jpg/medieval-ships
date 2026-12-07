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

/** The driver's tunes and words on the way (1.44.0): when they come, never two at once, never while he is busy, synced. */
class CaravanChatterTest {
	private static DoubleSupplier random(long seed) {
		Random r = new Random(seed);
		return r::nextDouble;
	}

	private static JsonObject resource(String path) {
		try (InputStream in = CaravanChatterTest.class.getResourceAsStream(path)) {
			return in == null ? null : JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
		} catch (Exception e) {
			return null;
		}
	}

	@Test
	void linesAreSyncedAsOneNumber() {
		assertEquals(0, CaravanChatter.Line.SILENCE.encode());
		assertTrue(CaravanChatter.Line.decode(0).silent());
		assertTrue(CaravanChatter.Line.decode(-5).silent());
		for (int kind : new int[] {CaravanChatter.TUNE, CaravanChatter.TALK}) {
			int n = kind == CaravanChatter.TUNE ? CaravanChatter.TUNES : CaravanChatter.PHRASES;
			for (int i = 0; i < n; i++) {
				for (int a = 0; a <= CaravanChatter.ANSWER_NEIGH; a++) {
					CaravanChatter.Line l = new CaravanChatter.Line(kind, i, a);
					assertEquals(l, CaravanChatter.Line.decode(l.encode()));
				}
			}
		}
		assertEquals("vehicle.driver.tune_6", new CaravanChatter.Line(CaravanChatter.TUNE, 5, 0).tuneSound());
		assertNull(new CaravanChatter.Line(CaravanChatter.TUNE, 5, 0).phraseKey());
		assertEquals("medievalships.caravane.cocher.parole.18", new CaravanChatter.Line(CaravanChatter.TALK, 17, 0).phraseKey());
		assertTrue(new CaravanChatter.Line(7, 3, 2).silent());
	}

	@Test
	void tunesLastFourToTenSecondsAndExist() {
		JsonObject sounds = resource("/assets/medievalships/sounds.json");
		assertNotNull(sounds);
		for (int i = 0; i < CaravanChatter.TUNES; i++) {
			CaravanChatter.Line l = new CaravanChatter.Line(CaravanChatter.TUNE, i, 0);
			assertTrue(l.ticks() >= 80 && l.ticks() <= 200, "tune " + i + ": " + l.ticks());
			assertTrue(sounds.has(l.tuneSound()), l.tuneSound());
			String file = sounds.getAsJsonObject(l.tuneSound()).getAsJsonArray("sounds").get(0).getAsJsonObject().get("name").getAsString();
			String path = "/assets/medievalships/sounds/" + file.substring(file.indexOf(':') + 1) + ".ogg";
			assertNotNull(CaravanChatterTest.class.getResource(path), path);
		}
	}

	@Test
	void everyPhraseIsTranslated() {
		for (String lang : new String[] {"fr_fr", "en_us"}) {
			JsonObject l = resource("/assets/medievalships/lang/" + lang + ".json");
			assertNotNull(l);
			for (int i = 0; i < CaravanChatter.PHRASES; i++) {
				String k = CaravanChatter.Line.phraseKey(i);
				assertTrue(l.has(k), lang + " " + k);
				assertFalse(l.get(k).getAsString().isBlank());
			}
		}
	}

	@Test
	void nothingBeforeTwentySecondsOfTravel() {
		CaravanChatter c = new CaravanChatter();
		DoubleSupplier r = random(1);
		// 15 s moving, a stop, 15 s again: never 20 s at a stretch
		for (int i = 0; i < 300; i++) {
			assertNull(c.tick(true, 0.1, false, true, true, 10, 10, r));
		}
		assertNull(c.tick(true, 0.0, false, true, true, 10, 10, r));
		for (int i = 0; i < 300; i++) {
			assertNull(c.tick(true, 0.1, false, true, true, 10, 10, r));
		}
		// nobody driving: nothing ever
		CaravanChatter idle = new CaravanChatter();
		for (int i = 0; i < 5000; i++) {
			assertNull(idle.tick(false, 0.1, false, true, true, 10, 10, r));
		}
	}

	@Test
	void comesNowAndThenNeverTwoAtOnce() {
		CaravanChatter c = new CaravanChatter();
		DoubleSupplier r = random(2);
		int lastStart = -1, lastEnd = -1;
		Set<Integer> tunes = new HashSet<>(), phrases = new HashSet<>();
		int lines = 0, answers = 0;
		CaravanChatter.Line previous = null;
		int ticks = 20 * 60 * 60; // an hour on the road
		for (int i = 0; i < ticks; i++) {
			CaravanChatter.Line l = c.tick(true, 0.15, false, true, true, 40, 120, r);
			if (l == null) {
				continue;
			}
			lines++;
			if (lastStart < 0) {
				assertTrue(i >= CaravanChatter.TRAVEL_TICKS, "first at " + i);
			} else {
				int gap = i - lastEnd;
				assertTrue(gap >= 40 * 20 - 1 && gap <= 120 * 20 + 1, "gap " + gap);
			}
			assertTrue(i >= lastEnd, "two at once");
			lastStart = i;
			lastEnd = i + l.ticks();
			if (l.kind() == CaravanChatter.TUNE) {
				tunes.add(l.index());
			} else {
				phrases.add(l.index());
			}
			if (previous != null && previous.kind() == l.kind()) {
				assertTrue(previous.index() != l.index(), "the same one twice running");
			}
			answers += l.answer() != CaravanChatter.ANSWER_NONE ? 1 : 0;
			previous = l;
		}
		// about one a minute and a half
		assertTrue(lines >= 25 && lines <= 60, "lines " + lines);
		assertTrue(tunes.size() >= 5, "tunes " + tunes);
		assertTrue(phrases.size() >= 10, "phrases " + phrases);
		assertTrue(answers > lines / 4 && answers < lines, "answers " + answers + " / " + lines);
	}

	@Test
	void waitsWhileHeIsBusyAndHushes() {
		CaravanChatter c = new CaravanChatter();
		DoubleSupplier r = random(3);
		int first = -1;
		for (int i = 0; i < 2000 && first < 0; i++) {
			// busy (changing step...) until tick 1500
			CaravanChatter.Line l = c.tick(true, 0.15, i < 1500, true, true, 10, 10, r);
			if (l != null) {
				first = i;
			}
		}
		assertEquals(1500, first);
		assertTrue(c.playing());
		assertTrue(c.hush());
		assertFalse(c.playing());
		assertFalse(c.hush());
	}

	@Test
	void settingsChooseWhatHeDoes() {
		for (boolean whistles : new boolean[] {true, false}) {
			for (boolean talks : new boolean[] {true, false}) {
				CaravanChatter c = new CaravanChatter();
				DoubleSupplier r = random(4);
				Set<Integer> kinds = new HashSet<>();
				for (int i = 0; i < 20 * 60 * 30; i++) {
					CaravanChatter.Line l = c.tick(true, 0.15, false, whistles, talks, 10, 20, r);
					if (l != null) {
						kinds.add(l.kind());
					}
				}
				Set<Integer> expected = new HashSet<>();
				if (whistles) {
					expected.add(CaravanChatter.TUNE);
				}
				if (talks) {
					expected.add(CaravanChatter.TALK);
				}
				assertEquals(expected, kinds, whistles + " " + talks);
			}
		}
	}

	@Test
	void forcedLines() {
		CaravanChatter c = new CaravanChatter();
		DoubleSupplier r = random(5);
		CaravanChatter.Line t = c.force(CaravanChatter.TUNE, 2, 40, 120, r);
		assertEquals(CaravanChatter.TUNE, t.kind());
		assertEquals(2, t.index());
		assertTrue(c.playing());
		CaravanChatter.Line w = c.force(CaravanChatter.TALK, -1, 40, 120, r);
		assertEquals(CaravanChatter.TALK, w.kind());
		assertTrue(w.index() >= 0 && w.index() < CaravanChatter.PHRASES);
		assertEquals(2, c.lines());
		assertEquals(CaravanChatter.TALK_TICKS, w.ticks());
		assertTrue(w.answerDelay() > 0 && w.answerDelay() < w.ticks());
		assertTrue(t.answerDelay() > 0 && t.answerDelay() < t.ticks());
	}

	@Test
	void intervalStaysBetweenTheSettings() {
		DoubleSupplier r = random(6);
		for (int i = 0; i < 500; i++) {
			int v = CaravanChatter.interval(40, 120, r);
			assertTrue(v >= 800 && v <= 2400, "" + v);
		}
		assertEquals(100, CaravanChatter.interval(10, 5, () -> 0.7));
	}
}
