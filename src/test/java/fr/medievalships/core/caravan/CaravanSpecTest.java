package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.HashSet;
import java.util.List;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.ServerSettings;

/** The caravans' types, descriptors, seats and settings (1.42.0). */
class CaravanSpecTest {
	@Test
	void tenCaravans() {
		assertEquals(10, CaravanType.ALL.size());
		Set<String> ids = new HashSet<>();
		for (CaravanType t : CaravanType.ALL) {
			assertTrue(ids.add(t.id()));
			assertTrue(t.id().matches("[a-z_]+"), t.id());
			assertEquals("caravane_" + t.id(), t.entityId());
			assertSame(t, CaravanType.byId(t.id()));
			assertSame(t, CaravanType.byId("medievalships:caravane_" + t.id()));
			assertSame(t, CaravanType.byId(t.entityId().toUpperCase()));
			assertTrue(t.defaultSoundProfile().startsWith("caravane_"));
			assertEquals("assets/medievalships/caravanes/caravane_" + t.id() + ".json", t.descriptorPath());
		}
		assertEquals(List.of("royale", "guerrier", "druide", "arcanique", "ingenieur", "industrielle", "ruines", "corsaire", "archimage",
				"chasseur_dragons"), CaravanType.ALL.stream().map(CaravanType::id).toList());
		assertEquals("Caravane industrielle", CaravanType.INDUSTRIELLE.nameFr());
		assertNull(CaravanType.byId("galion"));
		assertNull(CaravanType.byId(null));
	}

	static final String FULL = """
			{"seats": [{"pos": [0, 1.4, 2.0], "yaw": 0}, {"pos": [0.6, 1.2, 0.8], "yaw": 90}, {"pos": [0.6, 1.2, -0.8], "yaw": 90},
			           {"pos": [-0.6, 1.2, 0.8], "yaw": -90}, {"pos": [-0.6, 1.2, -0.8], "yaw": -90}],
			 "hitch": [0, 0.6, 2.2], "shaft_length": 3.1, "horse_offset": [0, 0, 4.6], "reins": [0, 1.9, 2.4],
			 "wheels": {"front_radius": 0.55, "rear_radius": 0.7}, "boxes": [[-1.2, 0.3, -2.2, 1.2, 3.2, 2.2], [-0.5, 3.2, -1, 0.5, 3.8, 0]],
			 "dimensions": [8.8, 2.5, 3.8], "camera_focus": [0, 2, 1.5],
			 "sound_anchors": {"wheels_front": [0, 0.5, 1.8], "wheels_rear": [0, 0.7, -1.4], "horse": [0, 1.6, 4.6], "chimney": [0.5, 3.6, -0.5]},
			 "lights": [[1, 2.2, 2.2], [-1, 2.2, 2.2]], "particles": [{"pos": [0.5, 3.8, -0.5], "kind": "fumee", "rate": 6},
			   {"pos": [0, 3, 0], "kind": "confettis", "rate": 3}],
			 "sound_profile": "caravane_vapeur", "theme": "vapeur"}""";

	@Test
	void readsADescriptor() {
		CaravanSpec s = CaravanSpec.parse(CaravanType.INGENIEUR, JsonParser.parseString(FULL).getAsJsonObject());
		assertFalse(s.provisional());
		assertEquals(5, s.seats().size());
		assertEquals(1.4, s.seat(0).y(), 1e-9);
		assertEquals(-90, s.seat(4).yaw(), 1e-9);
		assertEquals(2.2, s.hitch()[2], 1e-9);
		assertEquals(3.1, s.shaftLength(), 1e-9);
		assertEquals(2.4, s.horseDistance(), 1e-9);
		assertEquals(2, s.boxes().size());
		assertEquals(3.8, s.bodyBounds()[4], 1e-9);
		assertEquals("caravane_vapeur", s.soundProfile());
		assertEquals(4, s.soundAnchors().size());
		assertEquals(1, s.particles().size(), "the unknown kind is left out");
		assertEquals(1, s.warnings().size(), s.warnings().toString());
		assertTrue(s.warnings().get(0).contains("confettis"));
		// the wheels' axles are under the body, the rear one behind the hitch
		assertTrue(s.rearAxleZ() < s.frontAxleZ() && s.frontAxleZ() < s.hitch()[2]);
		assertTrue(s.trailerLength() > 1.5);
	}

	@Test
	void aBrokenOrMissingDescriptorKeepsTheProvisionalValues() {
		CaravanSpec none = CaravanSpec.parse(CaravanType.ROYALE, null);
		assertTrue(none.provisional());
		assertEquals(CaravanType.ROYALE.defaultSoundProfile(), none.soundProfile());
		JsonObject bad = JsonParser.parseString("""
				{"seats": [{"pos": [0, 1, 2]}, {"pos": "x"}], "hitch": [0, 1], "horse_offset": [0, 0, 1.0],
				 "wheels": 3, "boxes": [[1, 1, 1, 0, 0, 0]], "dimensions": [8, 0, 3], "particles": [{"pos": [0, 0, 0], "kind": "magie", "rate": 99}]}""")
				.getAsJsonObject();
		CaravanSpec s = CaravanSpec.parse(CaravanType.DRUIDE, bad);
		CaravanSpec d = CaravanSpec.fallback(CaravanType.DRUIDE);
		assertEquals(5, s.seats().size(), "padded to five");
		assertEquals(2.0, s.seat(0).z(), 1e-9);
		assertEquals(d.seat(1).x(), s.seat(1).x(), 1e-9);
		assertEquals(d.hitch()[2], s.hitch()[2], 1e-9);
		assertTrue(s.horseOffset()[2] - s.hitch()[2] >= 0.5, "the horse ahead of the hitch");
		assertEquals(d.boxes().size(), s.boxes().size());
		assertEquals(d.dimensions()[1], s.dimensions()[1], 1e-9);
		assertEquals(40, s.particles().get(0).rate(), 1e-9, "rate clamped");
		assertTrue(s.warnings().size() >= 6, s.warnings().toString());
	}

	@Test
	void seats() {
		boolean[] empty = new boolean[5];
		assertEquals(0, CaravanSeating.seatFor(true, empty), "the owner on the bench");
		assertEquals(1, CaravanSeating.seatFor(false, empty), "a companion inside, never on the bench");
		assertEquals(1, CaravanSeating.seatFor(true, new boolean[] {true, false, false, false, false}));
		assertEquals(3, CaravanSeating.seatFor(false, new boolean[] {false, true, true, false, false}));
		assertEquals(-1, CaravanSeating.seatFor(false, new boolean[] {false, true, true, true, true}));
		assertEquals(-1, CaravanSeating.seatFor(true, new boolean[] {true, true, true, true, true}));
	}

	@Test
	void whoBoards() {
		CaravanSeating.Mode a = CaravanSeating.Mode.AUTORISES, all = CaravanSeating.Mode.TOUS;
		assertTrue(CaravanSeating.mayBoard(a, true, false, false, Boolean.FALSE), "the owner always");
		assertFalse(CaravanSeating.mayBoard(a, false, false, false, null));
		assertTrue(CaravanSeating.mayBoard(a, false, true, false, null), "same team");
		assertTrue(CaravanSeating.mayBoard(a, false, false, true, null), "on the list");
		assertTrue(CaravanSeating.mayBoard(a, false, false, false, Boolean.TRUE), "let in by the API (a party)");
		assertTrue(CaravanSeating.mayBoard(all, false, false, false, null));
		assertFalse(CaravanSeating.mayBoard(all, false, true, true, Boolean.FALSE), "the API may keep anyone but the owner out");
		assertEquals(all, CaravanSeating.Mode.parse("Tous"));
		assertEquals(a, CaravanSeating.Mode.parse("n'importe quoi"));
		assertEquals(a, CaravanSeating.Mode.parse(null));
		List<double[]> spots = CaravanSeating.dismountSpots(CaravanSpec.fallback(CaravanType.ROYALE), 4);
		assertTrue(spots.size() >= 6);
		assertTrue(spots.get(0)[0] < -1.2, "seat 4 is on the right: steps down on the right first");
	}

	@Test
	void settings() {
		ServerSettings s = new ServerSettings();
		s.caravanPassengers = "TOUS";
		s.caravanes.maxSpeed = 5;
		s.caravanes.renderDistance = Double.NaN;
		s.caravanes.reverseSpeed = 0.5;
		s.sanitize();
		assertEquals("tous", s.caravanPassengers);
		assertEquals(0.6, s.caravanes.maxSpeed, 1e-9);
		assertEquals(128, s.caravanes.renderDistance, 1e-9);
		CaravanMotion.Params p = s.caravanes.motionParams();
		assertEquals(0.6, p.maxSpeed, 1e-9);
		assertEquals(0.2, p.reverseSpeed, 1e-9);
		ServerSettings n = new ServerSettings();
		n.caravanes = null;
		n.caravanPassengers = null;
		n.sanitize();
		assertEquals("autorises", n.caravanPassengers);
		assertEquals(CaravanSettings.DEFAULT_MAX_SPEED, n.caravanes.maxSpeed, 1e-9);
	}

	@Test
	void horseGaits() {
		java.util.Map<String, Double> lengths = java.util.Map.of("StandIdle", 4.0, "Walk", 1.6, "Trot", 1.0, "Canter", 0.8, "Gallop", 0.6,
				"WalkingBackwards", 1.8, "TurnLeftCycle", 1.0, "TurnRightCycle", 1.0, "HeadShake", 1.0);
		HorseGait g = new HorseGait(new HorseGait.Speeds(), a -> lengths.getOrDefault(a, 0.0), 42);
		run(g, 0, 0, 2);
		assertEquals("StandIdle", g.dominant());
		run(g, 0.04, 0, 2);
		assertEquals("Walk", g.dominant());
		run(g, 0.12, 0, 2);
		assertEquals("Trot", g.dominant());
		run(g, 0.2, 0, 2);
		assertEquals("Canter", g.dominant());
		run(g, 0.26, 0, 2);
		assertEquals("Gallop", g.dominant());
		run(g, -0.05, 0, 2);
		assertEquals("WalkingBackwards", g.dominant());
		run(g, 0, -3, 2);
		assertEquals("TurnLeftCycle", g.dominant());
		run(g, 0, 3, 2);
		assertEquals("TurnRightCycle", g.dominant());
		// cross-fades: never a jump from one gait to the next in one frame
		HorseGait f = new HorseGait(new HorseGait.Speeds(), a -> lengths.getOrDefault(a, 0.0), 1);
		run(f, 0.04, 0, 2);
		f.update(0.2, 0, 0.05);
		assertTrue(f.weight("Walk") > 0.6 && f.weight("Canter") < 0.4, "fading, not switching");
		// no sliding: at a gait's natural speed its animation plays at its own pace
		HorseGait w = new HorseGait(new HorseGait.Speeds(), a -> lengths.getOrDefault(a, 0.0), 2);
		run(w, 0.04, 0, 3);
		double p0 = w.phase();
		double v = 0.04, nat = new HorseGait.Speeds().walk;
		w.update(v, 0, 0.1);
		double advanced = (w.phase() - p0 + 1) % 1;
		assertEquals(0.1 * (v / nat) / 1.6, advanced, 1e-6);
		// a horse without canter: its weight goes to the trot
		java.util.Map<String, Double> noCanter = new java.util.HashMap<>(lengths);
		noCanter.remove("Canter");
		HorseGait n = new HorseGait(new HorseGait.Speeds(), a -> noCanter.getOrDefault(a, 0.0), 3);
		run(n, 0.2, 0, 2);
		assertEquals("Trot", n.dominant());
		// an idle extra now and then
		HorseGait e = new HorseGait(new HorseGait.Speeds(), a -> lengths.getOrDefault(a, 0.0), 4);
		boolean extra = false;
		for (int i = 0; i < 20 * 120; i++) {
			e.update(0, 0, 0.05);
			for (HorseGait.Layer l : e.layers()) {
				extra |= l.animation().equals("HeadShake");
			}
		}
		assertTrue(extra);
	}

	@Test
	void descriptorsOfTheModFiles() {
		// whichever descriptors the models' teams have delivered: never a failure, the provisional values for the missing ones
		CaravanSpecs.clear();
		List<String> problems = CaravanSpecs.loadAll();
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec s = CaravanSpecs.get(t);
			assertSame(s, CaravanSpecs.get(t), "read once");
			assertEquals(CaravanSpec.SEATS, s.seats().size());
			assertFalse(s.boxes().isEmpty());
			assertTrue(s.horseDistance() >= 0.5);
			if (s.provisional()) {
				assertTrue(problems.stream().anyMatch(p -> p.startsWith(t.entityId() + " ")), "the missing one is told: " + t.id());
			}
		}
		assertTrue(CaravanSpecs.parse(CaravanType.ROYALE, null).provisional());
		assertEquals(2.5, CaravanSpecs.parse(CaravanType.ROYALE, "{\"shaft_length\": 2.5}").shaftLength(), 1e-9);
	}

	private static void run(HorseGait g, double speed, double turn, double seconds) {
		for (int i = 0; i < seconds * 20; i++) {
			g.update(speed, turn, 0.05);
		}
	}
}
