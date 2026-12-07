package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.VehicleFraming;

/**
 * The caravans' pilot camera (1.43.0): from behind the caravan the driver sees the horse's head and the road ahead over
 * the roof, at every zoom of the wheel, for each of the ten descriptors; the whole team stays in the picture; the ships'
 * camera does not change.
 */
class CaravanCameraTest {
	/** The camera of a placement at a share of its framed distance: local {z, y}. */
	private static double[] camera(CaravanCamera.Placement p, VehicleFraming.Framing f, double radius) {
		double e = Math.toRadians(p.elevationDeg());
		return new double[] {p.focusZ() - radius * Math.cos(e), p.focusY() + radius * Math.sin(e)};
	}

	private static List<CaravanSpec> specs() {
		List<CaravanSpec> out = new ArrayList<>();
		for (CaravanType t : CaravanType.ALL) {
			out.add(CaravanSpecs.get(t));
		}
		out.add(CaravanSpec.fallback(CaravanType.ROYALE));
		return out;
	}

	@Test
	void theHorseAndTheRoadShowOverTheRoofAtEveryZoom() {
		StringBuilder table = new StringBuilder();
		for (CaravanSpec s : specs()) {
			CaravanCamera.Placement p = CaravanCamera.of(s);
			assertTrue(p.elevationDeg() >= VehicleFraming.ELEVATION_DEG - 1e-9 && p.elevationDeg() <= CaravanCamera.MAX_ELEVATION_DEG,
					s.type() + ": elevation " + p.elevationDeg());
			for (double fov : new double[] {50, 70, 90, 110}) {
				VehicleFraming.Framing f = CaravanCamera.framing(p, fov, 16 / 9.0, 1, 1).withZoom(Double.NaN, Double.NaN);
				assertEquals(p.elevationDeg(), f.elevationDeg(), 1e-6);
				for (double r : new double[] {f.minRadius(), f.radius(), f.maxRadius(), f.maxRadius() * 3}) {
					double[] c = camera(p, f, r);
					double clear = CaravanCamera.clearance(s, c[0], c[1]);
					assertTrue(clear > -1e-6, s.type() + " fov " + fov + " radius " + r + ": hidden by " + clear);
				}
				if (fov == 70) {
					double[] c = camera(p, f, f.radius());
					table.append(String.format(java.util.Locale.ROOT, "%s: %.1f° radius %.1f camera z %.1f y %.1f focus z %.2f y %.2f clear %.2f%n",
							s.type().id() + (s.provisional() ? " (provisoire)" : ""), p.elevationDeg(), f.radius(), c[0], c[1], p.focusZ(),
							p.focusY(), CaravanCamera.clearance(s, c[0], c[1])));
				}
			}
		}
		System.out.print(table);
	}

	@Test
	void theShipsAngleWouldHideTheHorse() {
		// the reason of the caravans' own camera: from the ships' angle and focus the royal caravan's roof hides the horse
		CaravanSpec s = CaravanSpecs.get(CaravanType.ROYALE);
		double[] d = s.dimensions(), focus = s.cameraFocus();
		VehicleFraming.Framing ship = VehicleFraming.compute(d[0], d[1], d[2]);
		double clear = CaravanCamera.clearance(s, focus[2] - ship.distance(), focus[1] + ship.height());
		assertTrue(clear < 0, "hidden before 1.43.0: " + clear);
	}

	@Test
	void theWholeTeamIsFramed() {
		for (CaravanSpec s : specs()) {
			CaravanCamera.Placement p = CaravanCamera.of(s);
			assertTrue(p.maxZ() >= s.horseOffset()[2] + CaravanMotion.HEAD_FRONT - 1e-9, "the horse's head is in the box");
			assertTrue(p.minZ() <= s.bodyBounds()[2] + 1e-9, "the rear of the body is in the box");
			assertTrue(p.focusZ() > p.minZ() && p.focusZ() < p.maxZ());
			assertTrue(p.focusY() >= s.bodyBounds()[4], s.type() + ": the focus over the roof " + p.focusY());
			VehicleFraming.Framing f = CaravanCamera.framing(p, 70, 16 / 9.0, 1, 1);
			assertTrue(f.radius() > 5 && f.radius() < 30, s.type() + ": radius " + f.radius());
			// the player's settings still scale it
			VehicleFraming.Framing far = CaravanCamera.framing(p, 70, 16 / 9.0, 1.5, 1);
			assertEquals(f.distance() * 1.5, far.distance(), 1e-9);
		}
	}

	@Test
	void theBoxFitIsTheShipsOneForACentredBox() {
		// computeBox with the ships' focus share and angle gives exactly the ships' framing
		double l = 9, w = 2.6, h = 3.4;
		VehicleFraming.Framing ship = VehicleFraming.compute(l, w, h, 70, 16 / 9.0, 1, 1);
		VehicleFraming.Framing box = VehicleFraming.computeBox(-w / 2, w / 2, -VehicleFraming.FOCUS_SHARE * h, (1 - VehicleFraming.FOCUS_SHARE) * h,
				-l / 2, l / 2, VehicleFraming.ELEVATION_DEG, 70, 16 / 9.0, 1, 1);
		assertEquals(ship.radius(), box.radius(), 1e-9);
		assertEquals(ship.height(), box.height(), 1e-9);
	}
}
