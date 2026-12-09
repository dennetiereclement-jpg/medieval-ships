package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.function.DoubleSupplier;
import java.util.regex.Matcher;
import java.util.regex.Pattern;
import java.util.stream.Stream;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The driver's complete airs (1.48.1, team E): the scores in the repository are valid (bars, the whistler's register, his
 * breath, 40 s to 2 min), their {@code .ogg} files exist, mono, streamed, as long as the table says, at a reasonable bitrate;
 * the subtitles in French in both languages; the deck never repeats an air; the server's choice on a trip (never two at
 * once, the gap between two airs); an air cut short by urgent words, a change of step, the driver getting down; the gesture
 * following the air without allocating.
 */
class CaravanAirsTest {
	private static final Pattern TOKEN = Pattern.compile("^(\\^)?([_'])?([A-G](?:#|b)?[0-9]|r)(?::([0-9]*\\.?[0-9]+))?(@)?$");
	private static final Set<String> DYNAMICS = Set.of("pp", "p", "mp", "mf", "f", "ff");
	private static final double FERMATA = 1.8;

	private static DoubleSupplier random(long seed) {
		Random r = new Random(seed);
		return r::nextDouble;
	}

	private static JsonObject resource(String path) {
		try (InputStream in = CaravanAirsTest.class.getResourceAsStream(path)) {
			return in == null ? null : JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
		} catch (IOException e) {
			return null;
		}
	}

	/** The scores' folder (the tests run from the project's folder). */
	private static Path scores() {
		Path p = Path.of("tools", "audio", "airs");
		for (int i = 0; i < 3 && !Files.isDirectory(p); i++) {
			p = Path.of("..").resolve(p);
		}
		assertTrue(Files.isDirectory(p), "tools/audio/airs not found from " + Path.of("").toAbsolutePath());
		return p;
	}

	/** A score: its header, its sections' tokens, its form. */
	private record Score(Map<String, String> meta, Map<String, List<String>> sections, List<String> form) {
	}

	private static Score parse(Path file) throws IOException {
		Map<String, String> meta = new LinkedHashMap<>();
		Map<String, List<String>> sections = new LinkedHashMap<>();
		List<String> current = null;
		for (String raw : Files.readAllLines(file, StandardCharsets.UTF_8)) {
			String line = raw.strip();
			if (line.isEmpty() || line.startsWith("#")) {
				continue;
			}
			if (line.startsWith("[") && line.endsWith("]")) {
				current = new ArrayList<>();
				sections.put(line.substring(1, line.length() - 1).strip(), current);
			} else if (current == null) {
				int eq = line.indexOf('=');
				assertTrue(eq > 0, file + ": " + line);
				meta.put(line.substring(0, eq).strip(), line.substring(eq + 1).strip());
			} else {
				current.addAll(List.of(line.split("\\s+")));
			}
		}
		return new Score(meta, sections, List.of(meta.getOrDefault("forme", "").split("\\s+")));
	}

	private static int midi(String name) {
		int semi = "C D EF G A B".indexOf(name.charAt(0));
		int i = 1, acc = 0;
		if (name.charAt(1) == '#' || name.charAt(1) == 'b') {
			acc = name.charAt(1) == '#' ? 1 : -1;
			i = 2;
		}
		return 12 * (Integer.parseInt(name.substring(i)) + 1) + semi + acc;
	}

	private static double hz(int midi) {
		return 440 * Math.pow(2, (midi - 69) / 12.0);
	}

	/** The score's defects, and its nominal length (seconds, without rubato) in {@code length[0]}. */
	private static List<String> check(Score s, double[] length) {
		List<String> errs = new ArrayList<>();
		for (String k : new String[] {"titre", "source", "mesure", "temps", "transposition", "forme"}) {
			if (s.meta().getOrDefault(k, "").isBlank()) {
				errs.add("missing " + k);
			}
		}
		if (!errs.isEmpty()) {
			return errs;
		}
		int bar = Integer.parseInt(s.meta().get("mesure"));
		double beat = Double.parseDouble(s.meta().get("temps"));
		int transpose = Integer.parseInt(s.meta().get("transposition"));
		Set<String> used = new HashSet<>();
		List<Double> segments = new ArrayList<>();
		double cur = 0, seconds = 0.55, phrase = 0;
		for (String entry : s.form()) {
			String name = entry.contains("!") ? entry.substring(0, entry.indexOf('!')) : entry;
			used.add(name);
			List<String> toks = s.sections().get(name);
			if (toks == null) {
				errs.add("unknown section " + name);
				continue;
			}
			double total = 0;
			for (String t : toks) {
				Matcher m = TOKEN.matcher(t);
				if (m.matches() && m.group(1) == null && m.group(4) != null) {
					total += Double.parseDouble(m.group(4));
				}
			}
			double done = 0;
			double ritFrom = -1;
			for (String t : toks) {
				if (t.equals("|")) {
					segments.add(cur);
					cur = 0;
					continue;
				}
				if (t.equals(",")) {
					phrase = 0;
					continue;
				}
				if (t.equals("!rit")) {
					ritFrom = done;
					continue;
				}
				if (t.startsWith("!")) {
					if (!DYNAMICS.contains(t.substring(1))) {
						errs.add("[" + name + "] unknown dynamics " + t);
					}
					continue;
				}
				Matcher m = TOKEN.matcher(t);
				if (!m.matches()) {
					errs.add("[" + name + "] unreadable " + t);
					continue;
				}
				if (m.group(1) != null) {
					if (m.group(4) != null || m.group(3).equals("r")) {
						errs.add("[" + name + "] bad grace note " + t);
					}
					continue;
				}
				if (m.group(4) == null) {
					errs.add("[" + name + "] no length " + t);
					continue;
				}
				double beats = Double.parseDouble(m.group(4));
				if (beats <= 0 || Math.abs(beats * 8 - Math.rint(beats * 8)) > 1e-9) {
					errs.add("[" + name + "] length off the grid " + t);
				}
				cur += beats;
				double factor = m.group(5) != null ? FERMATA : 1;
				if (ritFrom >= 0 && total > ritFrom) {
					double x = Math.max(0, Math.min(1, (done + 0.5 * beats - ritFrom) / (total - ritFrom)));
					factor *= 1 + 0.4 * Math.pow(x, 1.3);
				}
				double d = beats * beat * factor;
				seconds += d;
				done += beats;
				if (m.group(3).equals("r")) {
					phrase = 0;
				} else {
					double f = hz(midi(m.group(3)) + transpose);
					if (f < 580 || f > 2200) {
						errs.add("[" + name + "] " + t + " out of the whistler's register: " + Math.round(f) + " Hz");
					}
					phrase += d;
					if (phrase > 9.5) {
						errs.add("[" + name + "] a phrase longer than 9.5 s without a breath near " + t);
						phrase = 0;
					}
				}
			}
		}
		if (cur > 1e-9) {
			segments.add(cur);
		}
		for (int i = 0; i < segments.size(); i++) {
			double b = segments.get(i);
			boolean edge = i == 0 || i == segments.size() - 1;
			if (!edge && Math.abs(b - bar) > 1e-6 || edge && b > bar + 1e-6) {
				errs.add("bar " + (i + 1) + ": " + b + " beats instead of " + bar);
			}
		}
		for (String name : s.sections().keySet()) {
			if (!used.contains(name)) {
				errs.add("section never played: " + name);
			}
		}
		length[0] = seconds;
		return errs;
	}

	/** An Ogg Vorbis file: {channels, sample rate, samples (the last page's granule position)}. */
	private static long[] ogg(byte[] b) {
		long channels = -1, rate = -1, granule = -1;
		for (int i = 0; i + 16 < b.length; i++) {
			if (channels < 0 && b[i] == 1 && b[i + 1] == 'v' && b[i + 2] == 'o' && b[i + 3] == 'r' && b[i + 4] == 'b' && b[i + 5] == 'i'
					&& b[i + 6] == 's') {
				channels = b[i + 11] & 0xff;
				rate = (b[i + 12] & 0xffL) | (b[i + 13] & 0xffL) << 8 | (b[i + 14] & 0xffL) << 16 | (b[i + 15] & 0xffL) << 24;
			}
		}
		for (int i = b.length - 27; i >= 0; i--) {
			if (b[i] == 'O' && b[i + 1] == 'g' && b[i + 2] == 'g' && b[i + 3] == 'S') {
				granule = 0;
				for (int k = 7; k >= 0; k--) {
					granule = granule << 8 | (b[i + 6 + k] & 0xff);
				}
				break;
			}
		}
		return new long[] {channels, rate, granule};
	}

	private static byte[] bytes(String path) throws IOException {
		try (InputStream in = CaravanAirsTest.class.getResourceAsStream(path)) {
			assertNotNull(in, path);
			return in.readAllBytes();
		}
	}

	@Test
	void scoresAreValidPublicDomainOrOriginal() throws IOException {
		Path dir = scores();
		Set<String> files = new HashSet<>();
		try (Stream<Path> list = Files.list(dir)) {
			list.filter(p -> p.toString().endsWith(".air")).forEach(p -> files.add(p.getFileName().toString().replace(".air", "")));
		}
		assertEquals(Set.of(CaravanAirs.IDS), files, "one score per air, no other");
		assertTrue(CaravanAirs.COUNT >= 8, "at least 8 airs");
		for (int i = 0; i < CaravanAirs.COUNT; i++) {
			Score s = parse(dir.resolve(CaravanAirs.IDS[i] + ".air"));
			double[] length = new double[1];
			List<String> errs = check(s, length);
			assertTrue(errs.isEmpty(), CaravanAirs.IDS[i] + ": " + errs);
			assertEquals(CaravanAirs.TITLES[i], s.meta().get("titre"));
			String src = s.meta().get("source").toLowerCase(java.util.Locale.ROOT);
			assertTrue(src.contains("domaine public") || src.contains("composition originale"), CaravanAirs.IDS[i] + ": " + src);
			assertTrue(length[0] >= 40 && length[0] <= 120, CaravanAirs.IDS[i] + ": " + length[0] + " s");
			// the file is the score whistled: its length within 8 % of the score's nominal one (rubato, breaths, the tail)
			double seconds = CaravanAirs.seconds(i);
			assertTrue(Math.abs(seconds - length[0]) < 0.08 * length[0], CaravanAirs.IDS[i] + ": score " + length[0] + " s, file " + seconds + " s");
		}
	}

	@Test
	void filesExistStreamedMonoAndAsLongAsTheTable() throws IOException {
		JsonObject sounds = resource("/assets/medievalships/sounds.json");
		assertNotNull(sounds);
		long total = 0;
		for (int i = 0; i < CaravanAirs.COUNT; i++) {
			String event = CaravanAirs.sound(i);
			assertTrue(sounds.has(event), event);
			JsonObject e = sounds.getAsJsonObject(event);
			assertEquals(CaravanAirs.subtitleKey(i), e.get("subtitle").getAsString());
			JsonObject snd = e.getAsJsonArray("sounds").get(0).getAsJsonObject();
			assertTrue(snd.get("stream").getAsBoolean(), event + " streamed");
			String name = snd.get("name").getAsString();
			byte[] b = bytes("/assets/medievalships/sounds/" + name.substring(name.indexOf(':') + 1) + ".ogg");
			total += b.length;
			long[] info = ogg(b);
			assertEquals(1, info[0], event + " mono");
			double seconds = (double) info[2] / info[1];
			assertEquals(CaravanAirs.seconds(i), seconds, 0.02, event + " length");
			double kbps = b.length * 8 / seconds / 1000;
			assertTrue(kbps >= 40 && kbps <= 66, event + ": " + kbps + " kb/s");
			assertTrue(seconds >= 40 && seconds <= 120, event + ": " + seconds + " s");
		}
		assertTrue(total <= 4L * 1024 * 1024, "airs " + total + " bytes");
	}

	@Test
	void subtitlesInFrenchInBothLanguages() {
		for (String lang : new String[] {"fr_fr", "en_us"}) {
			JsonObject l = resource("/assets/medievalships/lang/" + lang + ".json");
			assertNotNull(l);
			for (int i = 0; i < CaravanAirs.COUNT; i++) {
				String k = CaravanAirs.subtitleKey(i);
				assertTrue(l.has(k), lang + " " + k);
				assertEquals("Le cocher sifflote : " + CaravanAirs.title(i), l.get(k).getAsString(), lang + " " + k);
			}
		}
	}

	@Test
	void airsAreFoundByIndexIdOrTitle() {
		assertEquals(0, CaravanAirs.index("greensleeves"));
		assertEquals(3, CaravanAirs.index("Au clair de la lune"));
		assertEquals(5, CaravanAirs.index("5"));
		assertEquals(-1, CaravanAirs.index("9"));
		assertEquals(-1, CaravanAirs.index("la marseillaise"));
		assertEquals("air.greensleeves", CaravanAirs.sound(CaravanAirs.COUNT));
	}

	@Test
	void theDeckNeverRepeatsAnAir() {
		CaravanAirs.Deck deck = new CaravanAirs.Deck();
		DoubleSupplier r = random(11);
		int previous = -1;
		List<Integer> order = new ArrayList<>();
		for (int i = 0; i < CaravanAirs.COUNT * 30; i++) {
			int a = deck.draw(r);
			assertTrue(a >= 0 && a < CaravanAirs.COUNT);
			assertNotEquals(previous, a, "the same air twice running at " + i);
			deck.played(a);
			previous = a;
			order.add(a);
		}
		// every round of COUNT airs holds each of them once
		for (int k = 0; k + CaravanAirs.COUNT <= order.size(); k += CaravanAirs.COUNT) {
			assertEquals(CaravanAirs.COUNT, new HashSet<>(order.subList(k, k + CaravanAirs.COUNT)).size(), "round at " + k + ": " + order);
		}
		// an air asked for counts as heard
		CaravanAirs.Deck d2 = new CaravanAirs.Deck();
		d2.played(4);
		for (int i = 0; i < CaravanAirs.COUNT - 1; i++) {
			int a = d2.draw(r);
			assertNotEquals(4, a);
			d2.played(a);
		}
	}

	@Test
	void airLinesAreSyncedAndLastTheirFile() {
		for (int i = 0; i < CaravanAirs.COUNT; i++) {
			for (int a = 0; a <= CaravanChatter.ANSWER_NEIGH; a++) {
				CaravanChatter.Line l = new CaravanChatter.Line(CaravanChatter.AIR, i, a);
				assertEquals(l, CaravanChatter.Line.decode(l.encode()));
				assertEquals(CaravanChatter.AIR, CaravanChatter.Line.kindOf(l.encode()));
				assertEquals(i, CaravanChatter.Line.indexOf(l.encode()));
			}
			CaravanChatter.Line l = new CaravanChatter.Line(CaravanChatter.AIR, i, CaravanChatter.ANSWER_EARS);
			assertEquals("air." + CaravanAirs.IDS[i], l.tuneSound());
			assertTrue(l.whistled());
			assertFalse(l.words());
			assertNull(l.phraseKey());
			assertEquals((int) Math.ceil(CaravanAirs.seconds(i) * 20), l.ticks());
			// the horse answers at the very end of the air
			assertTrue(l.answerDelay() < l.ticks() && l.answerDelay() > l.ticks() - 20);
		}
		assertEquals(CaravanChatter.NONE, CaravanChatter.Line.kindOf(0));
		assertTrue(new CaravanChatter.Line(CaravanChatter.TUNE, 0, 0).whistled());
		assertFalse(new CaravanChatter.Line(CaravanChatter.TALK, 0, 0).whistled());
	}

	@Test
	void onATripAWholeAirNowAndThenNeverTwoAtOnce() {
		CaravanChatter c = new CaravanChatter();
		c.airs(true, 60);
		DoubleSupplier r = random(21);
		int lastEnd = -1, lastAirEnd = -1, airs = 0, previousAir = -1;
		Set<Integer> heard = new HashSet<>();
		for (int i = 0; i < 20 * 60 * 120; i++) { // two hours on the road
			CaravanChatter.Line l = c.tick(true, 0.15, false, true, true, 40, 120, r);
			if (l == null) {
				continue;
			}
			assertTrue(i >= lastEnd, "two at once at " + i);
			lastEnd = i + l.ticks();
			if (l.kind() == CaravanChatter.AIR) {
				airs++;
				heard.add(l.index());
				assertNotEquals(previousAir, l.index(), "the same air twice running");
				previousAir = l.index();
				if (lastAirEnd >= 0) {
					assertTrue(i - lastAirEnd >= 60 * 20, "an air " + (i - lastAirEnd) + " ticks after the last one");
				}
				lastAirEnd = lastEnd;
				assertTrue(c.playingAir());
			}
		}
		assertTrue(airs >= 12, "airs " + airs);
		assertEquals(CaravanAirs.COUNT, heard.size(), "every air heard: " + heard);
		// off: never an air (the short tunes stay)
		CaravanChatter off = new CaravanChatter();
		off.airs(false, 60);
		for (int i = 0; i < 20 * 60 * 60; i++) {
			CaravanChatter.Line l = off.tick(true, 0.15, false, true, true, 10, 20, r);
			assertTrue(l == null || l.kind() != CaravanChatter.AIR);
		}
	}

	@Test
	void anAirStopsWhenSomethingMoreImportantComes() {
		DoubleSupplier r = random(31);
		// urgent words (a monster) cut it short; a less important event waits
		CaravanChatter c = new CaravanChatter();
		c.airs(true, 150);
		for (int i = 0; i < 30; i++) {
			c.tick(true, 0.15, false, true, true, 40, 120, r);
		}
		CaravanChatter.Line air = c.force(CaravanChatter.AIR, 2, 40, 120, r);
		assertEquals(CaravanChatter.AIR, air.kind());
		assertEquals(2, air.index());
		assertTrue(c.playingAir() && c.whistling());
		assertFalse(c.airReady(), "no other air while one plays");
		assertTrue(c.event(CaravanChatter.Situation.RAIN));
		for (int i = 0; i < 100; i++) {
			assertNull(c.tick(true, 0.15, false, true, true, 40, 120, r), "the rain waits for the air");
		}
		assertTrue(c.playingAir());
		assertTrue(c.event(CaravanChatter.Situation.MONSTERS));
		CaravanChatter.Line said = c.tick(true, 0.15, false, true, true, 40, 120, r);
		assertNotNull(said);
		assertEquals(CaravanChatter.SITUATION, said.kind());
		assertEquals(CaravanChatter.Situation.MONSTERS, said.situation());
		assertFalse(c.playingAir(), "urgent words stop the air");
		assertFalse(c.airReady(), "the gap starts again when an air is cut");

		// a change of step, a spur, a whistle: hushed
		CaravanChatter h = new CaravanChatter();
		h.airs(true, 30);
		h.force(CaravanChatter.AIR, -1, 40, 120, r);
		assertTrue(h.hush());
		assertFalse(h.playingAir());

		// the driver gets down
		CaravanChatter d = new CaravanChatter();
		d.airs(true, 30);
		CaravanChatter.Line first = d.force(CaravanChatter.AIR, -1, 40, 120, r);
		d.tick(true, 0.15, false, true, true, 40, 120, r);
		assertTrue(d.playingAir());
		d.tick(false, 0.15, false, true, true, 40, 120, r);
		assertFalse(d.playingAir(), "nobody on the bench: the air stops");
		// later, another air
		for (int i = 0; i < 31 * 20; i++) {
			d.tick(false, 0, false, true, true, 40, 120, r);
		}
		assertTrue(d.airReady());
		CaravanChatter.Line next = d.force(CaravanChatter.AIR, -1, 40, 120, r);
		assertNotEquals(first.index(), next.index(), "another air afterwards");

		// played to its end: the gap counts from its end
		CaravanChatter e = new CaravanChatter();
		e.airs(true, 30);
		CaravanChatter.Line whole = e.force(CaravanChatter.AIR, 0, 40, 120, r);
		for (int i = 0; i < whole.ticks(); i++) {
			e.tick(true, 0.15, false, true, false, 40, 120, r);
		}
		assertFalse(e.playingAir());
		assertFalse(e.airReady());
		for (int i = 0; i < 30 * 20; i++) {
			e.tick(true, 0.15, false, false, false, 40, 120, r);
		}
		assertTrue(e.airReady());
	}

	@Test
	void theGestureFollowsTheAirWithoutAllocating() {
		double len = CaravanAirs.seconds(0), nod = CaravanAirs.nodSeconds(0);
		assertSame(CaravanHandGesture.Arm.NONE, CaravanHandGesture.air(-1, len, nod));
		assertSame(CaravanHandGesture.Arm.NONE, CaravanHandGesture.air(len + 0.1, len, nod));
		// the hand at the lips at the start
		CaravanHandGesture.Arm start = CaravanHandGesture.air(0.5, len, nod);
		assertTrue(start.weight() > 0.7 && start.toMouth());
		// then only the head nods, to the air's pulse, all along
		double lo = 0, hi = -1;
		for (double t = 20; t < 20 + nod; t += 0.05) {
			CaravanHandGesture.Arm a = CaravanHandGesture.air(t, len, nod);
			assertEquals(0, a.weight(), 1e-9);
			assertTrue(a.active());
			lo = Math.min(lo, a.head());
			hi = Math.max(hi, a.head());
			// the same pose instance each time: nothing allocated
			assertSame(a, CaravanHandGesture.air(t, len, nod));
		}
		assertTrue(hi - lo > 0.05, "the head nods: " + lo + " .. " + hi);
		assertTrue(lo >= -0.12 && hi <= 0);
	}

	@Test
	void settings() {
		CaravanSettings s = new CaravanSettings();
		assertTrue(s.fullTunes);
		assertEquals(CaravanAirs.DEFAULT_VOLUME, s.fullTuneVolume);
		assertEquals(CaravanAirs.DEFAULT_GAP_SECONDS, s.fullTuneGapSeconds);
		s.fullTuneVolume = 4;
		s.fullTuneGapSeconds = 1;
		s.sanitize();
		assertEquals(1, s.fullTuneVolume);
		assertEquals(CaravanAirs.MIN_GAP_SECONDS, s.fullTuneGapSeconds);
		s.fullTuneGapSeconds = Double.NaN;
		s.sanitize();
		assertEquals(CaravanAirs.DEFAULT_GAP_SECONDS, s.fullTuneGapSeconds);
	}
}
