package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/**
 * 1.47.0 (équipe C) : les 16 teintures et le mélange qui teint la toile en gardant le détail de sa texture (trame, plis,
 * coutures plus clairs ou plus sombres), son alpha, et sans jamais déborder du masque.
 */
class CaravanDyesTest {
	private static int r(int c) {
		return (c >> 16) & 0xFF;
	}

	private static int g(int c) {
		return (c >> 8) & 0xFF;
	}

	private static int b(int c) {
		return c & 0xFF;
	}

	@Test
	void theSixteenDyesAreFoundByTheirNames() {
		assertEquals(16, CaravanDyes.COUNT);
		assertEquals(14, CaravanDyes.byId("red"));
		assertEquals(14, CaravanDyes.byId("minecraft:red_dye"));
		assertEquals(14, CaravanDyes.byId("rouge"));
		assertEquals(3, CaravanDyes.byId("LIGHT_BLUE_DYE"));
		assertEquals(CaravanDyes.NONE, CaravanDyes.byId("licorne"));
		assertEquals(CaravanDyes.NONE, CaravanDyes.byId(null));
		assertEquals("rouge", CaravanDyes.french(14));
		assertEquals("", CaravanDyes.french(CaravanDyes.NONE));
		for (int d = 0; d < CaravanDyes.COUNT; d++) {
			assertEquals(d, CaravanDyes.byId(CaravanDyes.id(d)), CaravanDyes.id(d));
			assertEquals(0xFF000000, CaravanDyes.argb(d) & 0xFF000000);
		}
		assertEquals(0xFFFFFFFF, CaravanDyes.argb(CaravanDyes.NONE));
	}

	@Test
	void theMixKeepsTheDetailAndTakesTheColour() {
		// a beige canvas: a mid texel, a darker fold, a lighter thread
		int mid = 0xFFC8B48C, fold = 0xFF8C7C60, thread = 0xFFE8DCC0;
		int[] px = {mid, fold, thread, 0x00000000, 0xFF102030};
		boolean[] mask = {true, true, true, true, false};
		int red = CaravanDyes.byId("red");
		assertEquals(3, CaravanDyes.recolor(px, mask, red), "the transparent texel and the one out of the mask are left");
		assertEquals(0x00000000, px[3]);
		assertEquals(0xFF102030, px[4]);
		// red now: red the strongest channel everywhere
		for (int i = 0; i < 3; i++) {
			assertTrue(r(px[i]) > g(px[i]) && r(px[i]) > b(px[i]), Integer.toHexString(px[i]));
			assertEquals(0xFF, px[i] >>> 24);
		}
		// the detail stays: the fold darker than the mid texel, the thread lighter
		assertTrue(CaravanDyes.luminance(px[1]) < CaravanDyes.luminance(px[0]));
		assertTrue(CaravanDyes.luminance(px[2]) > CaravanDyes.luminance(px[0]));
		// a texel at the mean takes about the dye's own colour (a little darker: TARGET)
		int c = CaravanDyes.recolor(0xFF808080, 0x3C44AA, CaravanDyes.luminance(0xFF808080));
		assertEquals(Math.round(0x3C * CaravanDyes.TARGET), r(c), 1);
		assertEquals(Math.round(0xAA * CaravanDyes.TARGET), b(c), 1);
		// half alpha kept
		assertEquals(0x80, CaravanDyes.recolor(0x80C8B48C, 0xB02E26, 0.6) >>> 24);
		// nothing to dye with an unknown dye
		assertEquals(0, CaravanDyes.recolor(new int[] {mid}, new boolean[] {true}, CaravanDyes.NONE));
	}

	@Test
	void aBrightTexelGoesTowardsWhiteNeverPastIt() {
		int black = CaravanDyes.byId("black"), white = CaravanDyes.byId("white");
		int bright = CaravanDyes.recolor(0xFFFFFFFF, CaravanDyes.rgb(black), 0.3);
		assertTrue(CaravanDyes.luminance(bright) > CaravanDyes.luminance(0xFF000000 | CaravanDyes.rgb(black)));
		int w = CaravanDyes.recolor(0xFFFFFFFF, CaravanDyes.rgb(white), 0.2);
		assertTrue(r(w) <= 255 && g(w) <= 255 && b(w) <= 255);
		// every dye on a real-ish canvas: the mean of the dyed texels near TARGET x the dye's brightness
		int[] canvas = new int[64];
		boolean[] mask = new boolean[64];
		for (int i = 0; i < 64; i++) {
			int v = 150 + (i * 37 % 60);
			canvas[i] = 0xFF000000 | v << 16 | (v - 20) << 8 | (v - 50);
			mask[i] = true;
		}
		for (int d = 0; d < CaravanDyes.COUNT; d++) {
			int[] px = canvas.clone();
			CaravanDyes.recolor(px, mask, d);
			double mean = CaravanDyes.meanLuminance(px, mask);
			double want = CaravanDyes.luminance(CaravanDyes.argb(d)) * CaravanDyes.TARGET;
			assertEquals(want, mean, 0.08, CaravanDyes.id(d));
		}
	}
}
