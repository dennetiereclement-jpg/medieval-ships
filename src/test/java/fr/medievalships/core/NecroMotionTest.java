package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.HashSet;
import java.util.Set;

import org.junit.jupiter.api.Test;

/**
 * The bones of 1.37.0 (the jungle decorations and the new necromantic ones, {@link NecroAnimation}): the names of the
 * contract give their motion ({@code sway_}, {@code wave_}, {@code wavez_}, {@code flicker_}, {@code bob_}, and the older
 * {@code float_}, {@code spin_}, {@code pulse_}), the frames {@code flip_<name>_f<k>} their group and number, the points
 * {@code fx_<kind>} their kind; every motion stays small (a few degrees, half a pixel, a flame's stretch), at its period,
 * out of step between two decorations; a frame-by-frame group shows one frame at a time, about five a second, frame 0
 * when still.
 */
public class NecroMotionTest {
	@Test
	void motionsOfTheBoneNames() {
		assertEquals(NecroAnimation.Motion.SWAY, NecroAnimation.motionOf("sway_1"));
		assertEquals(NecroAnimation.Motion.SWAY, NecroAnimation.motionOf("sway_lanterne_2"));
		assertEquals(NecroAnimation.Motion.WAVE, NecroAnimation.motionOf("wave_3"));
		assertEquals(NecroAnimation.Motion.WAVEZ, NecroAnimation.motionOf("wavez_1"), "wavez_ is not wave_");
		assertEquals(NecroAnimation.Motion.FLICKER, NecroAnimation.motionOf("flicker_2"));
		assertEquals(NecroAnimation.Motion.BOB, NecroAnimation.motionOf("bob_1"));
		assertEquals(NecroAnimation.Motion.FLOAT, NecroAnimation.motionOf("float_1"));
		assertEquals(NecroAnimation.Motion.SPIN, NecroAnimation.motionOf("spin_1"));
		assertEquals(NecroAnimation.Motion.PULSE, NecroAnimation.motionOf("pulse_1"));
		for (String still : new String[] {"base", "glow_runes", "detail_1", "fx_flame_1", "flip_eau_f0", "only_sang_x", "swaying", "bobine", "waves", null}) {
			assertNull(NecroAnimation.motionOf(still), still + " does not move");
		}
		assertTrue(NecroAnimation.Motion.PULSE.glows() && NecroAnimation.Motion.FLICKER.glows());
		assertFalse(NecroAnimation.Motion.SWAY.glows() || NecroAnimation.Motion.BOB.glows() || NecroAnimation.Motion.FLOAT.glows());
	}

	@Test
	void fxKinds() {
		for (String k : new String[] {"rise", "smoke", "drip", "spore", "soul", "mist", "bubble", "flame", "leaf", "insect", "glint"}) {
			assertEquals(k, NecroAnimation.fxKind("fx_" + k + "_1"));
			assertEquals(k, NecroAnimation.fxKind("fx_" + k));
		}
		assertNull(NecroAnimation.fxKind("fx_flames_1"));
		assertNull(NecroAnimation.fxKind("fx_unknown_1"));
		assertNull(NecroAnimation.fxKind("flame_1"));
		assertEquals(11, NecroAnimation.FX_KINDS.size());
	}

	@Test
	void flipFrameNames() {
		assertEquals("eau", NecroAnimation.flipGroup("flip_eau_f0"));
		assertEquals(0, NecroAnimation.flipIndex("flip_eau_f0"));
		assertEquals(3, NecroAnimation.flipIndex("flip_eau_f3"));
		assertEquals("runes_cercle", NecroAnimation.flipGroup("flip_runes_cercle_f12"));
		assertEquals(12, NecroAnimation.flipIndex("flip_runes_cercle_f12"));
		assertEquals("feu", NecroAnimation.flipGroup("flip_feu_f1"), "a name starting with f");
		for (String no : new String[] {"flip_f0", "flip_eau", "flip_eau_f", "flip_eau_fx", "flip_eau_f1234", "flip__f1", "eau_f0", "flipeau_f0", null}) {
			assertEquals(-1, NecroAnimation.flipIndex(no), no);
			assertNull(NecroAnimation.flipGroup(no), no);
		}
	}

	@Test
	void smallMotionsAtTheirPace() {
		double phase = NecroAnimation.phase(-40, 70, 12);
		double zMin = 9, zMax = -9, xMin = 9, xMax = -9, wMin = 9, wMax = -9, sMin = 9, sMax = -9, bMin = 9, bMax = -9, bob = 0;
		for (double t = 0; t < 30; t += 0.01) {
			double z = NecroAnimation.swayZ(t, phase), x = NecroAnimation.swayX(t, phase), w = NecroAnimation.wave(t, phase);
			double s = NecroAnimation.flickerStretch(t, phase), b = NecroAnimation.flickerBrightness(t, phase), o = NecroAnimation.bobOffset(t, phase);
			zMin = Math.min(zMin, z);
			zMax = Math.max(zMax, z);
			xMin = Math.min(xMin, x);
			xMax = Math.max(xMax, x);
			wMin = Math.min(wMin, w);
			wMax = Math.max(wMax, w);
			sMin = Math.min(sMin, s);
			sMax = Math.max(sMax, s);
			bMin = Math.min(bMin, b);
			bMax = Math.max(bMax, b);
			bob = Math.max(bob, Math.abs(o));
		}
		// a pendulum: about 5 degrees about Z, 2 about X
		assertTrue(zMax <= 5 + 1e-9 && zMin >= -5 - 1e-9 && zMax > 4.9 && zMin < -4.9, "sway z " + zMin + ".." + zMax);
		assertTrue(xMax <= 2 + 1e-9 && xMin >= -2 - 1e-9 && xMax > 1.9, "sway x " + xMin + ".." + xMax);
		// cloth: within 5 degrees, visibly
		assertTrue(wMax <= 5 + 1e-9 && wMin >= -5 - 1e-9 && wMax - wMin > 6, "wave " + wMin + ".." + wMax);
		// a flame: stretched a little, its glow flickering but never off
		assertTrue(sMin >= 1 - NecroAnimation.FLICKER_STRETCH - 1e-9 && sMax <= 1 + NecroAnimation.FLICKER_STRETCH + 1e-9 && sMax - sMin > 0.1,
				"flame stretch " + sMin + ".." + sMax);
		assertTrue(bMin >= NecroAnimation.FLICKER_MIN - 1e-9 && bMax <= 1 + 1e-9 && bMax - bMin > 0.2, "flame glow " + bMin + ".." + bMax);
		assertTrue(NecroAnimation.FLICKER_MIN > 0.4, "never dark");
		// bobbing: half a pixel
		assertTrue(bob <= 0.5 / 16 + 1e-12 && bob > 0.4 / 16, "bob " + bob);
		// the periods: a swing in 3 s, a wave in 2.2 s, a bob in 3 s
		assertEquals(NecroAnimation.swayZ(1.0, phase), NecroAnimation.swayZ(1.0 + NecroAnimation.SWAY_PERIOD, phase), 1e-9);
		assertEquals(NecroAnimation.wave(0.4, phase), NecroAnimation.wave(0.4 + NecroAnimation.WAVE_PERIOD, phase), 1e-9);
		assertEquals(NecroAnimation.bobOffset(2.0, phase), NecroAnimation.bobOffset(2.0 + NecroAnimation.BOB_PERIOD, phase), 1e-12);
		assertEquals(3.0, NecroAnimation.SWAY_PERIOD, 0.5);
		assertEquals(2.2, NecroAnimation.WAVE_PERIOD, 0.3);
		// a flame flickers faster than a second: its glow changes within a few ticks
		int changes = 0;
		double prev = NecroAnimation.flickerBrightness(0, phase);
		for (double t = 0.05; t < 1.0; t += 0.05) {
			double b = NecroAnimation.flickerBrightness(t, phase);
			changes += Math.abs(b - prev) > 0.02 ? 1 : 0;
			prev = b;
		}
		assertTrue(changes >= 8, "flickers fast (" + changes + " changes in a second)");
		// two neighbours out of step
		double other = NecroAnimation.phase(-39, 70, 12);
		assertNotEquals(NecroAnimation.swayZ(5.0, phase), NecroAnimation.swayZ(5.0, other));
		assertNotEquals(NecroAnimation.wave(5.0, phase), NecroAnimation.wave(5.0, other));
		assertTrue(NecroAnimation.MOTION_MARGIN > 0.2 && NecroAnimation.MOTION_MARGIN < 1.0);
	}

	@Test
	void oneFrameAtATime() {
		double phase = NecroAnimation.phase(3, 64, 9);
		for (int frames = 1; frames <= 8; frames++) {
			Set<Integer> shown = new HashSet<>();
			int switches = 0, last = NecroAnimation.flipFrame(0, phase, frames, true);
			for (double t = 0; t < 10; t += 0.01) {
				int f = NecroAnimation.flipFrame(t, phase, frames, true);
				assertTrue(f >= 0 && f < frames, frames + " frames: " + f);
				assertEquals(0, NecroAnimation.flipFrame(t, phase, frames, false), "still: frame 0");
				shown.add(f);
				switches += f != last ? 1 : 0;
				last = f;
			}
			assertEquals(frames, shown.size(), "every frame shown in turn (" + frames + ")");
			if (frames > 1) {
				// about five a second over ten seconds
				assertTrue(switches >= 45 && switches <= 51, frames + " frames: " + switches + " switches in 10 s");
			}
		}
		assertEquals(0, NecroAnimation.flipFrame(3.3, phase, 0, true), "an empty group");
		assertEquals(5.0, NecroAnimation.FLIP_FPS, 1.0);
		// two decorations side by side do not flip in step (most of the time)
		int same = 0;
		double other = NecroAnimation.phase(4, 64, 9);
		for (double t = 0; t < 10; t += 0.1) {
			same += NecroAnimation.flipFrame(t, phase, 4, true) == NecroAnimation.flipFrame(t, other, 4, true) ? 1 : 0;
		}
		assertTrue(same < 100, "out of step: " + same + " / 100 the same");
	}
}
