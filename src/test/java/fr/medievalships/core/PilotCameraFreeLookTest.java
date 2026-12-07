package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.PilotCameraRig.Pose;

/**
 * 1.44.0: the pilot camera's free look (driving a caravan): the mouse alone orbits; the offset is relative to the heading
 * and follows the vehicle in its turns; it stays put at a standstill; once the vehicle has rolled the delay without the
 * mouse it swings back behind, progressively, the short way round; 0 never; the ships' button orbit is unchanged.
 */
class PilotCameraFreeLookTest {
	private static final VehicleFraming.Framing CARAVAN = VehicleFraming.compute(9.3, 4.3, 4.7);
	private static final double DT = 1 / 60.0;

	private static PilotCameraRig rig(double delay) {
		PilotCameraRig rig = new PilotCameraRig();
		rig.freeLook = true;
		rig.recenterDelay = delay;
		rig.update(0, 0, 64, 0, 0, CARAVAN, null);
		return rig;
	}

	private static void run(PilotCameraRig rig, double seconds, double heading) {
		for (int i = 0; i < Math.round(seconds * 60); i++) {
			if (rig.freeLook) {
				rig.orbit(0, 0); // vanilla gives the look deltas every frame, (0, 0) with the mouse still (ships: only button held)
			}
			rig.update(DT, 0, 64, 0, heading, CARAVAN, null);
		}
	}

	@Test
	void theMouseAloneOrbitsAndTheOffsetFollowsTheHeading() {
		PilotCameraRig rig = rig(4);
		rig.orbit(400, -40); // 60 degrees to the right, a little lower
		assertFalse(rig.held(), "no button held");
		Pose p = rig.update(DT, 0, 64, 0, 0, CARAVAN, null);
		assertEquals(60, rig.orbitYaw(), 1e-6);
		assertEquals(60, p.yaw(), 1e-6);
		assertTrue(p.pitch() < CARAVAN.elevationDeg(), "lower: " + p.pitch());
		// the caravan turns 30 degrees: the camera keeps its 60 degrees from its heading
		run(rig, 10, 30);
		assertEquals(60, rig.orbitYaw(), 1e-6, "at a standstill the offset stays");
		assertEquals(90, PilotCameraRig.wrap(rig.followYaw() + rig.orbitYaw()), 0.05);
		// the elevation stays in its bounds
		rig.orbit(0, 1e6);
		Pose top = rig.update(DT, 0, 64, 0, 30, CARAVAN, null);
		assertEquals(PilotCameraRig.MAX_ELEVATION, top.pitch(), 1e-6);
		rig.orbit(0, -1e7);
		Pose low = rig.update(DT, 0, 64, 0, 30, CARAVAN, null);
		assertEquals(PilotCameraRig.MIN_ELEVATION, low.pitch(), 1e-6);
	}

	@Test
	void backBehindAfterTheDelayWhileRollingOnly() {
		PilotCameraRig rig = rig(4);
		rig.orbit(900, 0); // 135 degrees
		rig.rolling = false;
		run(rig, 20, 0);
		assertEquals(135, rig.orbitYaw(), 1e-6, "stopped: it stays however long");
		rig.rolling = true;
		run(rig, 3.9, 0);
		assertEquals(135, rig.orbitYaw(), 1e-6, "rolling, within the delay: it stays");
		double last = rig.orbitYaw();
		run(rig, 0.5, 0);
		assertTrue(rig.orbitYaw() < last && rig.orbitYaw() > 90, "then back, progressively: " + rig.orbitYaw());
		last = rig.orbitYaw();
		for (int i = 0; i < 600; i++) {
			rig.update(DT, 0, 64, 0, 0, CARAVAN, null);
			assertTrue(rig.orbitYaw() <= last + 1e-9 && rig.orbitYaw() >= -1e-6, "no overshoot: " + rig.orbitYaw());
			last = rig.orbitYaw();
		}
		assertEquals(0, rig.orbitYaw(), 0.5);
		// moving the mouse again starts the delay over
		rig.orbit(-300, 0);
		run(rig, 2, 0);
		assertEquals(-45 + last, rig.orbitYaw(), 0.5);
		// past 180 the short way round
		PilotCameraRig seam = rig(1);
		seam.orbit(1500, 0); // 225 = -135
		assertEquals(-135, seam.orbitYaw(), 1e-6);
		seam.rolling = true;
		run(seam, 1.6, 0);
		assertTrue(seam.orbitYaw() > -135 && seam.orbitYaw() < 0, "towards 0 the short way: " + seam.orbitYaw());
	}

	@Test
	void zeroNeverSwingsBackAndTheShipsKeepTheirButton() {
		PilotCameraRig never = rig(0);
		never.orbit(300, 0);
		never.rolling = true;
		run(never, 30, 0);
		assertEquals(45, never.orbitYaw(), 1e-6);
		// a ship (freeLook off): unchanged, the button's orbit returns after its own delay, rolling or not
		PilotCameraRig ship = new PilotCameraRig();
		ship.returnDelay = 1.5;
		ship.update(0, 0, 64, 0, 0, CARAVAN, null);
		ship.press();
		ship.orbit(600, 0);
		ship.release();
		run(ship, 1.4, 0);
		assertEquals(90, ship.orbitYaw(), 1e-6);
		run(ship, 6, 0);
		assertEquals(0, ship.orbitYaw(), 0.1);
	}
}
