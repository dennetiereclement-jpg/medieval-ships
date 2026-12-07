package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.VehicleFraming;

/**
 * The caravans' pilot camera (1.43.0): from a driver's angle (≤ 32°) the road 8 blocks ahead of the horse shows over the
 * roof at the default zoom and farther, the caravan fills about a third of the screen's width, whole, the horse's head is
 * in the picture, for each of the ten descriptors; the ships' camera does not change.
 */
class CaravanCameraTest {
	/** The camera of a placement at a distance from its focus: local {z, y}. */
	private static double[] camera(CaravanCamera.Placement p, double radius) {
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
	void theRoadAheadShowsOverTheRoofFromADriversAngle() {
		for (CaravanSpec s : specs()) {
			CaravanCamera.Placement p = CaravanCamera.of(s);
			assertTrue(p.elevationDeg() >= CaravanCamera.ELEVATION_DEG - 1e-9 && p.elevationDeg() <= 32 + 1e-9, s.type() + ": elevation "
					+ p.elevationDeg());
			assertTrue(p.elevationDeg() <= CaravanCamera.MAX_ELEVATION_DEG + 1e-9);
			for (double fov : new double[] {50, 70, 90, 110}) {
				VehicleFraming.Framing f = CaravanCamera.framing(p, fov, 16 / 9.0, 1, 1).withZoom(Double.NaN, Double.NaN);
				assertEquals(p.elevationDeg(), f.elevationDeg(), 1e-6);
				for (double r : new double[] {f.radius(), f.maxRadius(), f.maxRadius() * 3}) {
					double[] c = camera(p, r);
					double clear = CaravanCamera.clearance(s, c[0], c[1]);
					assertTrue(clear > -1e-6, s.type() + " fov " + fov + " radius " + r + ": the road hidden by " + clear);
					double y = CaravanCamera.screenY(c[0], c[1], p.elevationDeg(), fov, CaravanCamera.road(s));
					assertTrue(y > -1 && y < 1, s.type() + " fov " + fov + " radius " + r + ": the road out of the picture " + y);
				}
				double[] c = camera(p, f.radius());
				assertTrue(CaravanCamera.clearance(s, c[0], c[1]) >= CaravanCamera.ROAD_CLEARANCE - 1e-6, s.type() + " fov " + fov);
			}
		}
	}

	@Test
	void theCaravanFillsAboutAThirdOfTheScreen() {
		StringBuilder table = new StringBuilder();
		for (CaravanSpec s : specs()) {
			CaravanCamera.Placement p = CaravanCamera.of(s);
			VehicleFraming.Framing f = CaravanCamera.framing(p, 70, 16 / 9.0, 1, 1);
			double share = CaravanCamera.widthShare(p, f.radius(), 70, 16 / 9.0);
			// about a third (the royal family, tall and long, the least: its roof and the road bound the distance together)
			assertTrue(share > 0.22 && share < 0.5, s.type() + ": the caravan takes " + share + " of the screen's width");
			assertTrue(f.radius() > 5 && f.radius() < 11, s.type() + ": radius " + f.radius());
			double[] c = camera(p, f.radius());
			double head = CaravanCamera.screenY(c[0], c[1], p.elevationDeg(), 70, CaravanCamera.head(s));
			double road = CaravanCamera.screenY(c[0], c[1], p.elevationDeg(), 70, CaravanCamera.road(s));
			assertTrue(head > -1 && head < 1, s.type() + ": the horse's head out of the picture " + head);
			table.append(String.format(Locale.ROOT, "%s: %.1f° radius %.2f (road from %.2f) focus z %.2f y %.2f camera z %.1f y %.1f width %.0f%% road %.2f head %.2f clear %.2f%n",
					s.type().id() + (s.provisional() ? " (provisoire)" : ""), p.elevationDeg(), f.radius(), p.roadRadius(), p.focusZ(), p.focusY(), c[0],
					c[1], 100 * share, road, head, CaravanCamera.clearance(s, c[0], c[1])));
		}
		System.out.print(table);
	}

	@Test
	void theWholeBodyIsFramedFromCloserThanTheShipsWay() {
		for (CaravanSpec s : specs()) {
			CaravanCamera.Placement p = CaravanCamera.of(s);
			double[] b = s.bodyBounds();
			assertTrue(p.minZ() <= b[2] + 1e-9 && p.maxZ() >= b[5] - 1e-9 && p.maxY() >= b[4] - 1e-9 && p.minY() <= 0, s.type() + ": the body in the box");
			assertTrue(p.focusZ() > p.minZ() && p.focusZ() < p.maxZ());
			VehicleFraming.Framing f = CaravanCamera.framing(p, 70, 16 / 9.0, 1, 1);
			// the box fits from the default distance (the fit is part of it)
			double fit = VehicleFraming.fitRadius(p.minX() - p.focusX(), p.maxX() - p.focusX(), p.minY() - p.focusY(), p.maxY() - p.focusY(),
					p.minZ() - p.focusZ(), p.maxZ() - p.focusZ(), p.elevationDeg(), 70, 16 / 9.0);
			assertTrue(f.radius() >= fit - 1e-9);
			// closer than the ships' framing of the same overall size
			double[] d = s.dimensions();
			assertTrue(f.radius() < VehicleFraming.compute(d[0], d[1], d[2]).radius(), s.type() + ": radius " + f.radius());
			// the player's settings still scale it
			VehicleFraming.Framing far = CaravanCamera.framing(p, 70, 16 / 9.0, 1.5, 1);
			assertEquals(f.distance() * 1.5, far.distance(), 1e-9);
		}
	}

	@Test
	void theShipsCameraWouldHideTheRoad() {
		// the reason of the caravans' own camera: from the ships' framing and focus the royal caravan's roof hides the road
		CaravanSpec s = CaravanSpecs.get(CaravanType.ROYALE);
		double[] d = s.dimensions(), focus = s.cameraFocus();
		VehicleFraming.Framing ship = VehicleFraming.compute(d[0], d[1], d[2]);
		double clear = CaravanCamera.clearance(s, focus[2] - ship.distance(), focus[1] + ship.height());
		assertTrue(clear < 0, "hidden before 1.43.0: " + clear);
	}

	@Test
	void screenYReadsThePicture() {
		// a point on the line of sight is in the middle; one at the edge of the field of view is on the edge
		assertEquals(0, CaravanCamera.screenY(0, 10, 45, 70, new double[] {10, 0}), 1e-9);
		double e = Math.toRadians(45 - 35);
		assertEquals(1, CaravanCamera.screenY(0, 10, 45, 70, new double[] {10 / Math.tan(e), 0}), 1e-9);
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
