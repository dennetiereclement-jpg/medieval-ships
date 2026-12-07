package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/** The caravans' rear door (1.43.0): the descriptor's {@code doors}, when the door opens, how its leaves swing. */
class CaravanDoorTest {
	private static JsonObject json(String s) {
		return JsonParser.parseString(s).getAsJsonObject();
	}

	@Test
	void readsTheDoorsOfADescriptor() {
		List<String> w = new ArrayList<>();
		List<CaravanSpec.Door> d = CaravanSpec.doors(json("""
				{"doors": [{"bone": "porte", "axis": "y", "angle": -100}, {"bone": "porte_d", "axis": "Z", "angle": 95.5}]}"""), w);
		assertEquals(List.of(), w);
		assertEquals(2, d.size());
		assertEquals(new CaravanSpec.Door("porte", 1, -100), d.get(0));
		assertEquals("z", d.get(1).axisName());
		assertEquals(95.5, d.get(1).angle(), 1e-9);
	}

	@Test
	void noDoorsIsNoDoorAndNoWarning() {
		List<String> w = new ArrayList<>();
		assertEquals(List.of(), CaravanSpec.doors(json("{}"), w));
		assertEquals(List.of(), CaravanSpec.doors(json("{\"doors\": null}"), w));
		assertEquals(List.of(), CaravanSpec.doors(null, w));
		assertEquals(List.of(), w);
		CaravanSpec spec = CaravanSpec.parse(CaravanType.ROYALE, json(CaravanSpecTest.FULL));
		assertEquals(List.of(), spec.doors());
		assertTrue(spec.warnings().stream().noneMatch(x -> x.contains("doors")), spec.warnings().toString());
		assertEquals(List.of(), CaravanSpec.fallback(CaravanType.ROYALE).doors());
	}

	@Test
	void wrongEntriesAreSkippedOrMendedWithAWarning() {
		List<String> w = new ArrayList<>();
		List<CaravanSpec.Door> d = CaravanSpec.doors(json("""
				{"doors": [3, {"bone": "battant", "angle": 90}, {"bone": "porte_g", "axis": "w", "angle": 400},
				           {"bone": "PORTE_G", "angle": 80}, {"bone": "porte_d"}, {"bone": "porte_av", "angle": 0.2},
				           {"bone": "porte_x", "angle": "large"}]}"""), w);
		assertEquals(4, d.size(), d.toString());
		assertEquals(new CaravanSpec.Door("porte_g", 1, 180), d.get(0), "axis y by default, angle clamped");
		assertEquals(new CaravanSpec.Door("porte_d", 1, CaravanSpec.DEFAULT_DOOR_ANGLE), d.get(1));
		assertEquals(0.2, d.get(2).angle(), 1e-9);
		assertEquals(CaravanSpec.DEFAULT_DOOR_ANGLE, d.get(3).angle(), 1e-9);
		String all = String.join(" | ", w);
		for (String bit : List.of("entrée invalide", "battant", "axis inconnu", "hors de -180..180", "deux fois", "angle absent", "angle nul",
				"angle invalide")) {
			assertTrue(all.contains(bit), bit + " in " + all);
		}
		w.clear();
		assertEquals(List.of(), CaravanSpec.doors(json("{\"doors\": {\"bone\": \"porte\"}}"), w));
		assertEquals(1, w.size());
		w.clear();
		StringBuilder many = new StringBuilder("{\"doors\": [");
		for (int i = 0; i < 6; i++) {
			many.append(i == 0 ? "" : ",").append("{\"bone\": \"porte_").append(i).append("\", \"angle\": 90}");
		}
		assertEquals(CaravanSpec.MAX_DOORS, CaravanSpec.doors(json(many + "]}"), w).size());
		assertTrue(w.get(0).contains("plus de"), w.toString());
	}

	@Test
	void theRealDescriptorsReadTheirDoorsWithoutWarnings() {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec s = CaravanSpecs.get(t);
			assertTrue(s.warnings().stream().noneMatch(x -> x.startsWith("doors")), t + ": " + s.warnings());
			for (CaravanSpec.Door d : s.doors()) {
				assertTrue(d.bone().toLowerCase().startsWith("porte"), d.toString());
				assertTrue(Math.abs(d.angle()) >= 30 && Math.abs(d.angle()) <= 180, t + " opens its door wide enough: " + d);
			}
		}
	}

	@Test
	void aSwingKnocksItsStopAndRebounds() {
		assertEquals(0, CaravanDoor.progress(0), 1e-12);
		assertEquals(0, CaravanDoor.progress(-1), 1e-12);
		assertEquals(0, CaravanDoor.progress(Double.NaN), 1e-12);
		assertEquals(1, CaravanDoor.progress(CaravanDoor.SWING_SECONDS), 1e-12);
		assertEquals(1, CaravanDoor.progress(5), 1e-12);
		assertEquals(1, CaravanDoor.progress(CaravanDoor.HIT_SECONDS), 1e-9, "at its stop when it knocks");
		double last = 0, min = 1;
		for (int i = 1; i <= 1000; i++) {
			double t = CaravanDoor.SWING_SECONDS * i / 1000.0;
			double p = CaravanDoor.progress(t);
			assertTrue(p <= 1 + 1e-12 && p >= 0, "never past its stop: " + p + " at " + t);
			if (t <= CaravanDoor.HIT_SECONDS) {
				assertTrue(p >= last - 1e-12, "it goes all the way first");
			} else {
				min = Math.min(min, p);
			}
			assertTrue(Math.abs(p - last) < 0.02, "no jump at " + t);
			last = p;
		}
		assertEquals(1 - CaravanDoor.BOUNCE, min, 0.002, "a small rebound");
		// still moving when it knocks (the knock is heard and seen)
		double speed = (CaravanDoor.progress(CaravanDoor.HIT_SECONDS) - CaravanDoor.progress(CaravanDoor.HIT_SECONDS - 0.01)) / 0.01;
		assertTrue(speed > 1, "speed at the knock " + speed);
		assertEquals(6, CaravanDoor.CLOSE_SOUND_TICKS);
	}

	@Test
	void theSwingOpensClosesAndTurnsBackHalfWay() {
		CaravanDoor.Swing s = new CaravanDoor.Swing();
		s.snap(false);
		assertEquals(0, s.openness(10), 1e-12);
		s.set(true, 10);
		assertTrue(s.open());
		assertEquals(0, s.openness(10), 1e-12);
		assertTrue(s.openness(10.15) > 0.5, "half way in 0.15 s: " + s.openness(10.15));
		assertEquals(1, s.openness(10.6), 1e-12);
		s.set(true, 11);
		assertEquals(1, s.openness(11), 1e-12, "already open: nothing");
		s.set(false, 12);
		double half = s.openness(12.1);
		assertTrue(half > 0 && half < 1);
		double max = 0;
		for (double t = 12.32; t < 12.5; t += 0.01) {
			max = Math.max(max, s.openness(t));
			assertTrue(s.openness(t) >= 0, "never through the frame");
		}
		assertTrue(max > 0.03 && max <= CaravanDoor.BOUNCE + 1e-9, "it bounces off the frame a little: " + max);
		assertEquals(0, s.openness(13), 1e-12);
		// opened again half way through closing: it starts from where it is
		s.set(true, 20);
		s.set(false, 20.1);
		double from = s.openness(20.1);
		assertTrue(from > 0.3 && from < 1, "from " + from);
		assertEquals(from, s.openness(20.1), 1e-12);
		assertEquals(0, s.openness(21), 1e-12);
		s.snap(true);
		assertEquals(1, s.openness(0), 1e-12);
	}

	@Test
	void whenTheDoorOpens() {
		assertTrue(CaravanDoor.shouldOpen(true, 999, false, 0.3, Double.NaN), "the trunk open, even under way");
		assertTrue(CaravanDoor.shouldOpen(false, 0, false, 0.2, Double.NaN), "a passenger boarding");
		assertTrue(CaravanDoor.shouldOpen(false, CaravanDoor.BOARDING_TICKS - 1, false, 0, Double.NaN));
		assertFalse(CaravanDoor.shouldOpen(false, CaravanDoor.BOARDING_TICKS, false, 0, Double.NaN), "1.5 s later it closes");
		assertFalse(CaravanDoor.shouldOpen(false, -5, false, 0, Double.NaN));
		assertTrue(CaravanDoor.shouldOpen(false, 999, true, 0, 2.0), "the owner behind it, stopped");
		assertFalse(CaravanDoor.shouldOpen(false, 999, false, 0, 2.0), "autoDoor off");
		assertFalse(CaravanDoor.shouldOpen(false, 999, true, 0.1, 2.0), "moving");
		assertFalse(CaravanDoor.shouldOpen(false, 999, true, 0, 3.5), "too far");
		assertFalse(CaravanDoor.shouldOpen(false, 999, true, 0, Double.NaN), "aboard or away");
	}
}
