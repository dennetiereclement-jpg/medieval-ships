package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.HashMap;
import java.util.Map;
import java.util.Set;

import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Test;

import fr.medievalships.client.model.BbModel;

/**
 * 1.42.0: what the twenty-two ships give the shared pilot camera and sound engine ({@link ShipVehicleInfo}): their size from
 * the drawn models (masts and sails included), the camera table of docs/CAMERA_ET_SONS.md, their anchors and profiles.
 */
class ShipVehicleInfoTest {
	private static final Map<String, double[]> BOUNDS = new HashMap<>();

	@BeforeAll
	static void loadModels() throws IOException {
		for (ShipType t : Ships.ALL) {
			if (BOUNDS.containsKey(t.baseId())) {
				continue;
			}
			Path p = Path.of("src/main/resources/assets/medievalships/models/entity/" + t.baseId() + ".bbmodel");
			double[] b = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
			try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
				BbModel m = new BbModel(r);
				m.render(m.newPose(), (q, uv, n, glow) -> {
					for (int i = 0; i < 4; i++) {
						for (int k = 0; k < 3; k++) {
							b[k] = Math.min(b[k], q[i * 3 + k]);
							b[k + 3] = Math.max(b[k + 3], q[i * 3 + k]);
						}
					}
				});
			}
			BOUNDS.put(t.baseId(), b);
		}
	}

	@AfterEach
	void forget() {
		ShipVehicleInfo.setModelBounds(null);
	}

	private static ShipVehicleInfo.Info info(ShipType t) {
		return ShipVehicleInfo.info(t, BOUNDS.get(t.baseId()));
	}

	@Test
	void sizesComeFromTheDrawnModels() {
		// a few rows of the documented table (docs/CAMERA_ET_SONS.md), field of view 70°, 16:9
		Object[][] rows = {
				{Ships.ROWBOAT, 5.5, 6.9, 1.5, 6.7, 3.4},
				{Ships.TRADE_SLOOP, 21.3, 4.9, 14.3, 21.9, 11.0},
				{Ships.GALLEY, 25.5, 12.8, 15.0, 25.2, 12.6},
				{Ships.GALLEON, 44.8, 10.4, 27.0, 43.5, 21.7},
				{Ships.WARSHIP, 71.0, 15.7, 42.2, 67.9, 34.0},
				{Ships.NAUTILUS, 96.2, 16.7, 15.5, 76.6, 38.3},
				{Ships.HOT_AIR_BALLOON, 13.5, 13.5, 21.1, 23.8, 11.9},
		};
		for (Object[] r : rows) {
			ShipType t = (ShipType) r[0];
			ShipVehicleInfo.Info i = info(t);
			assertTrue(i.fromModel());
			assertEquals((double) r[1], i.length(), 0.06, t.id() + " length");
			assertEquals((double) r[2], i.width(), 0.06, t.id() + " width");
			assertEquals((double) r[3], i.height(), 0.06, t.id() + " height");
			VehicleFraming.Framing f = VehicleFraming.compute(i.length(), i.width(), i.height());
			assertEquals((double) r[4], f.distance(), 0.06, t.id() + " distance");
			assertEquals((double) r[5], f.height(), 0.06, t.id() + " camera height");
		}
	}

	@Test
	void everyShipIsFramedWholeAndTheFocusIsInsideIt() {
		for (ShipType t : Ships.ALL) {
			ShipVehicleInfo.Info i = info(t);
			double[] b = BOUNDS.get(t.baseId());
			assertTrue(i.length() >= 4 && i.width() >= 3 && i.height() >= 1.4, t.id() + " " + i);
			assertTrue(i.focusY() > i.baseY() && i.focusY() < b[4], t.id() + " focus height");
			assertTrue(i.centerX() > b[0] && i.centerX() < b[3] && i.centerZ() > b[2] && i.centerZ() < b[5], t.id() + " focus");
			// the masts and sails are in: the model's top, not the deck
			assertEquals(b[4] - i.baseY(), i.height(), 1e-9, t.id());
			// the geometry alone (before the client has the model) gives the same order of size
			ShipVehicleInfo.Info g = ShipVehicleInfo.info(t, null);
			assertFalse(g.fromModel());
			assertTrue(g.length() > 0.5 * i.length() && g.length() < 1.6 * i.length(), t.id() + " geometry length " + g.length());
			assertTrue(g.height() > 0.5 * i.height() && g.height() < 1.6 * i.height(), t.id() + " geometry height " + g.height());
			VehicleFraming.Framing f = ShipVehicleInfo.framing(t);
			assertTrue(f.distance() > 3 && f.distance() < 120, t.id() + " distance " + f.distance());
		}
	}

	@Test
	void anchorsLieOnTheShip() {
		Set<String> noMachine = Set.of("galley", "galleon", "warship", "medieval_galley", "elven_sailboat", "old_corsair", "dragon_junk",
				"blue_frigate", "rowboat", "trade_sloop", "royal_lion_ship", "fortress_ship", "ghost_viking", "ghost_sloop");
		for (ShipType t : Ships.ALL) {
			double[] b = BOUNDS.get(t.baseId());
			for (String name : ShipVehicleInfo.ANCHORS) {
				double[] a = ShipVehicleInfo.anchor(t, name);
				if (a == null) {
					assertTrue(name.equals("engine") || name.equals("chimney") || name.equals("mast") || name.equals("sail"),
							t.id() + " has no " + name);
					continue;
				}
				double m = 2.5; // the rudder on the water, the bow over the stem...
				assertTrue(a[0] >= b[0] - m && a[0] <= b[3] + m && a[1] >= b[1] - m && a[1] <= b[4] + m && a[2] >= b[2] - m && a[2] <= b[5] + m,
						t.id() + " " + name + " outside the model: " + a[0] + ", " + a[1] + ", " + a[2]);
			}
			assertNotNull(ShipVehicleInfo.anchor(t, "hull"));
			assertNotNull(ShipVehicleInfo.anchor(t, "waterline"));
			assertTrue(ShipVehicleInfo.anchor(t, "bow")[2] > 0 && ShipVehicleInfo.anchor(t, "stern")[2] < 0, t.id());
			assertEquals(noMachine.contains(t.id()), ShipVehicleInfo.anchor(t, "engine") == null, t.id() + " engine");
		}
		assertNull(ShipVehicleInfo.anchor(Ships.GALLEY, "wheels_front"), "a caravan's anchor: none on a ship");
		assertNull(ShipVehicleInfo.anchor(Ships.GALLEY, null));
	}

	@Test
	void soundProfilesFollowTheBriefTable() {
		Map<String, String> expected = new HashMap<>();
		expected.put("rowboat", "navire_petit");
		for (String s : new String[] {"trade_sloop", "galley", "medieval_galley", "elven_sailboat", "old_corsair"}) {
			expected.put(s, "navire_moyen");
		}
		for (String s : new String[] {"galleon", "warship", "fortress_ship", "royal_lion_ship", "blue_frigate", "dragon_junk"}) {
			expected.put(s, "navire_grand");
		}
		expected.put("steam_paddleboat", "navire_vapeur");
		expected.put("gear_steamship", "navire_vapeur");
		expected.put("ghost_viking", "navire_fantome");
		expected.put("ghost_sloop", "navire_fantome");
		expected.put("steampunk_airship", "dirigeable_vapeur");
		expected.put("rustic_skiff", "dirigeable_vapeur");
		expected.put("crystal_airship", "dirigeable_cristal");
		expected.put("hot_air_balloon", "montgolfiere");
		expected.put("sky_leviathan", "leviathan");
		expected.put("nautilus", "nautilus");
		assertEquals(22, Ships.ALL.size());
		for (ShipType t : Ships.ALL) {
			assertEquals(expected.get(t.id()), ShipVehicleInfo.soundProfile(t), t.id());
		}
	}

	@Test
	void modelBoundsSourceIsCachedOnlyOnceKnown() {
		int[] calls = {0};
		boolean[] ready = {false};
		ShipVehicleInfo.setModelBounds(t -> {
			calls[0]++;
			return ready[0] ? BOUNDS.get(t.baseId()) : null;
		});
		assertFalse(ShipVehicleInfo.info(Ships.GALLEY).fromModel(), "model not loaded yet: the geometry");
		ready[0] = true;
		assertTrue(ShipVehicleInfo.info(Ships.GALLEY).fromModel(), "asked again once the model is there");
		int n = calls[0];
		ShipVehicleInfo.info(Ships.GALLEY);
		assertEquals(n, calls[0], "then cached");
		ShipVehicleInfo.clearCache();
		ShipVehicleInfo.info(Ships.GALLEY);
		assertEquals(n + 1, calls[0], "reloaded models: computed again");
		ShipVehicleInfo.setModelBounds(t -> {
			throw new IllegalStateException("no model");
		});
		assertFalse(ShipVehicleInfo.info(Ships.GALLEY).fromModel(), "a failing source falls back to the geometry");
	}

	@Test
	void settingsAreSanitized() {
		VehicleCameraSettings c = new VehicleCameraSettings();
		c.distanceScale = 100;
		c.heightScale = Double.NaN;
		c.returnDelaySeconds = -4;
		c.orbitSensitivity = 0;
		c.zoomMin = 5;
		c.zoomMax = 0;
		c.turnLag = Double.NaN;
		c.enterSeconds = 99;
		c.sanitize();
		assertEquals(3, c.distanceScale, 1e-12);
		assertEquals(1, c.heightScale, 1e-12);
		assertEquals(0, c.returnDelaySeconds, 1e-12);
		assertEquals(0.1, c.orbitSensitivity, 1e-12);
		assertEquals(1, c.zoomMin, 1e-12);
		assertEquals(1, c.zoomMax, 1e-12);
		assertEquals(1, c.turnLag, 1e-12);
		assertEquals(3, c.enterSeconds, 1e-12);
		VehicleSoundSettings s = new VehicleSoundSettings();
		s.volume = 9;
		s.maxDistance = 1;
		s.sanitize();
		assertEquals(2, s.volume, 1e-12);
		assertEquals(8, s.maxDistance, 1e-12);
		ServerSettings server = new ServerSettings();
		server.pilotCamera = null;
		server.vehicleSounds = null;
		server.sanitize();
		assertNotNull(server.pilotCamera);
		assertNotNull(server.vehicleSounds);
		assertTrue(server.pilotCamera.enabled && server.vehicleSounds.enabled);
	}
}
