package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.PilotCameraRig.Pose;

/** 1.42.0: the pilot camera's motion ({@link PilotCameraRig}): springs, orbit, return, zoom, collisions. */
class PilotCameraRigTest {
	private static final VehicleFraming.Framing GALLEY = VehicleFraming.compute(25.5, 12.8, 15.0);

	@Test
	void criticallyDampedSpringNeverOvershoots() {
		for (double dt : new double[] {1 / 240.0, 1 / 60.0, 1 / 20.0, 0.1}) {
			for (double omega : new double[] {1.8, 2.6, 4, 8, 14}) {
				PilotCameraRig.Spring s = new PilotCameraRig.Spring();
				s.reset(0);
				double last = 0;
				for (int i = 0; i < 2000; i++) {
					s.step(10, omega, dt);
					assertTrue(s.x <= 10 + 1e-9, "overshoot at dt " + dt + " omega " + omega);
					assertTrue(s.x >= last - 1e-12, "monotonic towards the target");
					last = s.x;
				}
				assertEquals(10, s.x, 0.01);
			}
		}
	}

	@Test
	void springIsFrameRateIndependent() {
		PilotCameraRig.Spring fast = new PilotCameraRig.Spring(), slow = new PilotCameraRig.Spring();
		fast.reset(0);
		slow.reset(0);
		for (int i = 0; i < 144; i++) {
			fast.step(5, 4, 1 / 144.0);
		}
		for (int i = 0; i < 30; i++) {
			slow.step(5, 4, 1 / 30.0);
		}
		assertEquals(slow.x, fast.x, 1e-9, "the exact solution: one second is one second at any frame rate");
	}

	@Test
	void startsBehindTheVehicleAtTheFramedDistance() {
		PilotCameraRig rig = new PilotCameraRig();
		Pose p = rig.update(0, 100, 70, 200, 0, GALLEY, null);
		// heading 0 = facing south (+Z): the camera is north of the focus (-Z), above it, looking at it
		assertEquals(100, p.x(), 1e-6);
		assertEquals(200 - GALLEY.distance(), p.z(), 1e-6);
		assertEquals(70 + GALLEY.height(), p.y(), 1e-6);
		assertEquals(0, p.yaw(), 1e-6);
		assertEquals(GALLEY.elevationDeg(), p.pitch(), 1e-6);
		// heading 90 (facing west, -X): the camera is east of it
		PilotCameraRig rig2 = new PilotCameraRig();
		Pose q = rig2.update(0, 0, 0, 0, 90, GALLEY, null);
		assertEquals(GALLEY.distance(), q.x(), 1e-6);
		assertEquals(0, q.z(), 1e-6);
	}

	@Test
	void yawFollowsTheHeadingWithALagButOnlyTheYaw() {
		PilotCameraRig rig = new PilotCameraRig();
		rig.update(0, 0, 64, 0, 0, GALLEY, null);
		Pose p = null;
		for (int i = 0; i < 6; i++) {
			p = rig.update(1 / 60.0, 0, 64, 0, 30, GALLEY, null);
		}
		assertTrue(p.yaw() > 0 && p.yaw() < 30, "a little late in the turn: " + p.yaw());
		for (int i = 0; i < 600; i++) {
			p = rig.update(1 / 60.0, 0, 64, 0, 30, GALLEY, null);
		}
		assertEquals(30, p.yaw(), 0.01);
		// the focus bobbing (swell) is filtered
		double minY = Double.MAX_VALUE, maxY = -Double.MAX_VALUE;
		for (int i = 0; i < 600; i++) {
			double bob = Math.sin(i / 60.0 * 2 * Math.PI * 1.5) * 0.5;
			p = rig.update(1 / 60.0, 0, 64 + bob, 0, 30, GALLEY, null);
			if (i > 120) {
				minY = Math.min(minY, rig.focusY());
				maxY = Math.max(maxY, rig.focusY());
			}
		}
		assertTrue(maxY - minY < 0.5, "a 1 block swell moves the camera by much less: " + (maxY - minY));
		// across the -180/180 seam the short way round
		PilotCameraRig seam = new PilotCameraRig();
		seam.update(0, 0, 0, 0, 175, GALLEY, null);
		for (int i = 0; i < 600; i++) {
			p = seam.update(1 / 60.0, 0, 0, 0, -175, GALLEY, null);
			assertTrue(Math.abs(PilotCameraRig.wrap(p.yaw() - 180)) <= 5.01, "never the long way: " + p.yaw());
		}
	}

	@Test
	void orbitLeavesTheHeadingAndReturnsAfterTheDelay() {
		PilotCameraRig rig = new PilotCameraRig();
		rig.returnDelay = 1.5;
		rig.update(0, 0, 64, 0, 0, GALLEY, null);
		rig.press();
		rig.orbit(600, 0); // 90 degrees
		Pose p = rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, null);
		assertEquals(90, rig.orbitYaw(), 1e-6);
		assertEquals(0, rig.followYaw(), 1e-6, "the heading the camera follows is untouched");
		assertEquals(90, p.yaw(), 1e-6);
		// held: no return however long
		for (int i = 0; i < 300; i++) {
			rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, null);
		}
		assertEquals(90, rig.orbitYaw(), 1e-6);
		rig.release();
		// released: still there during the delay
		for (int i = 0; i < 80; i++) {
			rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, null);
		}
		assertEquals(90, rig.orbitYaw(), 1e-6);
		// then back, progressively and without overshoot
		double last = 90;
		for (int i = 0; i < 600; i++) {
			rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, null);
			assertTrue(rig.orbitYaw() <= last + 1e-9 && rig.orbitYaw() >= -1e-6, "progressive return: " + rig.orbitYaw());
			last = rig.orbitYaw();
		}
		assertEquals(0, rig.orbitYaw(), 0.05);
		// a full turn and more comes back the short way
		rig.press();
		rig.orbit(2700, 0); // 405 degrees
		rig.release();
		assertEquals(45, rig.orbitYaw(), 1e-6);
	}

	@Test
	void orbitElevationIsBounded() {
		PilotCameraRig rig = new PilotCameraRig();
		rig.update(0, 0, 64, 0, 0, GALLEY, null);
		rig.press();
		rig.orbit(0, 100000);
		Pose top = rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, null);
		assertEquals(PilotCameraRig.MAX_ELEVATION, top.pitch(), 1e-6);
		rig.orbit(0, -200000);
		Pose low = rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, null);
		assertEquals(PilotCameraRig.MIN_ELEVATION, low.pitch(), 1e-6);
	}

	@Test
	void wheelZoomsWithinTheBounds() {
		PilotCameraRig rig = new PilotCameraRig();
		rig.update(0, 0, 64, 0, 0, GALLEY, null);
		for (int i = 0; i < 100; i++) {
			rig.zoomBy(1);
		}
		for (int i = 0; i < 600; i++) {
			rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, null);
		}
		assertEquals(GALLEY.minRadius(), rig.distance(), 0.01, "closest zoom");
		for (int i = 0; i < 200; i++) {
			rig.zoomBy(-1);
		}
		for (int i = 0; i < 60; i++) {
			rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, null);
		}
		assertEquals(GALLEY.maxRadius(), rig.distance(), GALLEY.maxRadius() * 0.01, "zooming out is as quick as zooming in (1 s)");
		for (int i = 0; i < 600; i++) {
			rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, null);
		}
		assertEquals(GALLEY.maxRadius(), rig.distance(), 0.05, "farthest zoom");
		rig.zoomBy(Double.NaN);
		assertEquals(GALLEY.maxRadius() / GALLEY.radius(), rig.zoomTarget(), 1e-9);
	}

	@Test
	void collisionsNeverPassTheWallAndRecoverSoftly() {
		PilotCameraRig rig = new PilotCameraRig();
		double[] wall = {Double.MAX_VALUE};
		PilotCameraRig.Collider world = (fx, fy, fz, dx, dy, dz, max) -> new double[] {Math.min(max, wall[0]), Math.min(max, wall[0] - 0.5)};
		rig.update(0, 0, 64, 0, 0, GALLEY, world);
		assertEquals(GALLEY.radius(), rig.distance(), 1e-6);
		wall[0] = 8; // a cliff behind
		for (int i = 0; i < 120; i++) {
			rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, world);
			assertTrue(rig.distance() <= 8 + 1e-9, "never through the wall: " + rig.distance());
		}
		assertEquals(7.5, rig.distance(), 0.05, "settles in front of it");
		wall[0] = Double.MAX_VALUE; // gone: back out, slowly
		rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, world);
		assertTrue(rig.distance() < 8, "no jump back");
		for (int i = 0; i < 600; i++) {
			rig.update(1 / 60.0, 0, 64, 0, 0, GALLEY, world);
		}
		assertEquals(GALLEY.radius(), rig.distance(), 0.05);
		// collisions off: the wall is ignored
		PilotCameraRig through = new PilotCameraRig();
		through.collisions = false;
		wall[0] = 3;
		through.update(0, 0, 64, 0, 0, GALLEY, world);
		assertEquals(GALLEY.radius(), through.distance(), 1e-6);
		// a wall right at the focus: the closest distance, never zero or negative
		PilotCameraRig close = new PilotCameraRig();
		wall[0] = 0;
		Pose p = close.update(0, 0, 64, 0, 0, GALLEY, world);
		assertEquals(PilotCameraRig.MIN_DISTANCE, close.distance(), 1e-9);
		assertFalse(Double.isNaN(p.x()));
	}

	@Test
	void pausesAndHitchesNeverMakeItLeap() {
		PilotCameraRig rig = new PilotCameraRig();
		rig.update(0, 0, 64, 0, 0, GALLEY, null);
		Pose p = rig.update(30, 0, 64, 0, 90, GALLEY, null); // 30 s frame (a pause)
		assertTrue(p.yaw() < 30, "a long frame counts as 0.1 s at most: " + p.yaw());
		Pose n = rig.update(Double.NaN, 0, 64, 0, 90, GALLEY, null);
		assertFalse(Double.isNaN(n.x()) || Double.isNaN(n.yaw()));
	}

	@Test
	void blendEasesBetweenTwoPoses() {
		Pose a = new Pose(0, 0, 0, 170, 0);
		Pose b = new Pose(10, 20, 30, -170, 40);
		Pose start = PilotCameraRig.blend(a, b, 0), end = PilotCameraRig.blend(a, b, 1), mid = PilotCameraRig.blend(a, b, 0.5);
		assertEquals(0, start.distanceTo(a), 1e-9);
		assertEquals(0, end.distanceTo(b), 1e-9);
		assertEquals(-170, end.yaw(), 1e-9);
		assertEquals(5, mid.x(), 1e-9);
		assertEquals(180, Math.abs(mid.yaw()), 1e-9, "the short way round the seam");
		// eased: slow at both ends
		assertTrue(PilotCameraRig.blend(a, b, 0.1).x() < 1.0);
		assertTrue(PilotCameraRig.blend(a, b, 0.9).x() > 9.0);
	}

	@Test
	void resetForgetsEverything() {
		PilotCameraRig rig = new PilotCameraRig();
		rig.update(0, 0, 64, 0, 0, GALLEY, null);
		rig.press();
		rig.orbit(300, 100);
		rig.zoomBy(3);
		rig.reset();
		assertFalse(rig.held());
		assertEquals(0, rig.orbitYaw(), 1e-9);
		assertEquals(0, rig.orbitPitch(), 1e-9);
		assertEquals(1, rig.zoomTarget(), 1e-9);
		Pose p = rig.update(0, 0, 64, 0, 45, GALLEY, null);
		assertEquals(45, p.yaw(), 1e-9, "behind the vehicle at once");
	}
}
