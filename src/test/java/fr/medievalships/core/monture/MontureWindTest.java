package fr.medievalships.core.monture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/** 1.50.0 (équipe F) : le vent global du chariot à voile ({@link MontureWind}). */
public class MontureWindTest {
	@Test
	void leVentEstLeMemePourTousEtTourneLentement() {
		MontureWind.Wind a = MontureWind.at(123456, 0, 0, 20, 1);
		MontureWind.Wind b = MontureWind.at(123456, 0, 0, 20, 1);
		assertEquals(a.yaw(), b.yaw(), 1e-12);
		assertEquals(a.strength(), b.strength(), 1e-12);
		// d'une seconde à l'autre, la direction bouge à peine
		double max = 0;
		for (int t = 0; t < 48000; t += 20) {
			MontureWind.Wind w0 = MontureWind.at(t, 0, 0, 20, 1), w1 = MontureWind.at(t + 20, 0, 0, 20, 1);
			max = Math.max(max, Math.abs(MontureWind.relative(w0.yaw(), w1.yaw())));
		}
		assertTrue(max < 3, "au plus quelques degrés par seconde : " + max);
		// sur un grand tour, toutes les directions passent
		boolean north = false, south = false;
		for (int t = 0; t < 24000; t += 100) {
			double y = MontureWind.at(t, 0, 0, 20, 1).yaw();
			north |= Math.abs(MontureWind.relative(y, 180)) < 30;
			south |= Math.abs(MontureWind.relative(y, 0)) < 30;
		}
		assertTrue(north && south);
	}

	@Test
	void ilForcitAvecLaPluieEtLOrage() {
		for (int t = 0; t < 100000; t += 1777) {
			double calm = MontureWind.at(t, 0, 0, 20, 1).strength();
			double rain = MontureWind.at(t, 1, 0, 20, 1).strength();
			double storm = MontureWind.at(t, 1, 1, 20, 1).strength();
			assertTrue(rain >= calm && storm >= rain, t + " : " + calm + " " + rain + " " + storm);
			assertTrue(calm >= 0 && storm <= 1);
		}
		assertEquals(0, MontureWind.at(5000, 1, 1, 20, 0).strength(), 1e-12, "force 0 : pas de vent");
	}

	@Test
	void lEfficaciteDeLaVoile() {
		assertEquals(1.0, MontureWind.efficiency(30, 30), 1e-9, "vent arrière");
		assertEquals(0.0, MontureWind.efficiency(30, 210), 1e-9, "vent debout");
		assertEquals(0.85, MontureWind.efficiency(0, 90), 1e-9, "vent de travers");
		assertEquals(MontureWind.efficiency(0, 90), MontureWind.efficiency(0, -90), 1e-9);
	}

	@Test
	void laVitesseAuVentEtLAppoint() {
		assertEquals(9.0, MontureWind.topSpeed(2, 2, 9, 1, 1), 1e-9);
		assertEquals(2.0, MontureWind.topSpeed(2, 2, 9, 0, 1), 1e-9);
		assertEquals(2.0, MontureWind.topSpeed(2, 1, 9, 1, 0), 1e-9, "vent debout : l'appoint, jamais bloqué");
		assertEquals(5.5, MontureWind.topSpeed(2, 2, 9, 0.5, 1), 1e-9);
		for (double s = 0; s <= 1; s += 0.1) {
			for (double e = 0; e <= 1; e += 0.1) {
				double v = MontureWind.topSpeed(2, 2, 9, s, e);
				assertTrue(v >= 2 - 1e-9 && v <= 9 + 1e-9);
			}
		}
	}

	@Test
	void leVentVuDuVehicule() {
		assertEquals(0, MontureWind.relative(45, 45), 1e-9);
		assertEquals(90, MontureWind.relative(0, 90), 1e-9);
		assertEquals(-90, MontureWind.relative(0, 270), 1e-9);
	}
}
