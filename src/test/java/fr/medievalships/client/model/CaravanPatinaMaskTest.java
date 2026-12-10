package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;

/** Where the patina lies on the caravans' models (1.49.0, team A): the wheels, the bands, the snow in the open, the legs. */
class CaravanPatinaMaskTest {
	@Test
	void theWheelsTheirTopTheScaleAndTheOpenSkyOfTheCaravans() {
		int models = 0;
		for (CaravanType t : CaravanType.ALL) {
			for (String path : new String[] {t.modelPath(), t.lodModelPath()}) {
				JsonObject json = CaravanRigidGroupTest.resource("/assets/medievalships/" + path);
				if (json == null) {
					continue;
				}
				models++;
				CaravanRig.prepare(json);
				BbModel m = new BbModel(json, null, null);
				CaravanPatinaMask mask = CaravanPatinaMask.body(m);
				CaravanSpec spec = CaravanSpecs.get(t);
				assertEquals(4, mask.wheelCount(), path + ": wheels");
				// the wheels' top: about the rear wheels' diameter
				double rear = spec.rearRadius() * 2;
				assertTrue(mask.wheelTop > rear * 0.7 && mask.wheelTop < rear * 1.4, path + ": wheels' top " + mask.wheelTop + " (rear " + rear + ")");
				// one patina texel per model pixel: some 16 to 80 texels per block (a 1024 or 2048 texture)
				assertTrue(mask.texelsPerBlock > 8 && mask.texelsPerBlock < 160, path + ": texels per block " + mask.texelsPerBlock);
				assertEquals(m.textureWidth * 16f / (mask.texelsPerBlock * CaravanPatinaMask.NOISE_SIZE), mask.uvScaleU, 1e-4);
				// over the roof the sky; under it (the floor in the middle of the body) not
				double[] b = spec.bodyBounds();
				float cx = (float) ((b[0] + b[3]) / 2), cz = (float) ((b[2] + b[5]) / 2);
				float roof = (float) Math.max(b[1], b[4]);
				assertTrue(mask.exposed(cx, roof + 0.05f, cz), path + ": the roof's top in the open");
				assertFalse(mask.exposed(cx, (float) (b[1] + 0.6), cz), path + ": the floor under the roof");
				// beyond the model, always in the open
				assertTrue(mask.exposed(cx + 50, 0, cz));
			}
		}
		assertTrue(models >= 2);
	}

	@Test
	void theHorsesLegsFromTheHoovesUp() throws Exception {
		try (InputStream in = CaravanPatinaMaskTest.class.getResourceAsStream("/assets/medievalships/models/entity/caravane_cheval.bbmodel")) {
			if (in == null) {
				return;
			}
			JsonObject o = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
			BbModel h = new BbModel(o, null, null);
			CaravanPatinaMask mask = CaravanPatinaMask.horse(h);
			// four legs of four bones (some shared bones higher up are not counted twice)
			assertTrue(mask.legBones() >= 12, "leg bones " + mask.legBones());
			BbModel.Pose pose = h.newPose();
			mask.shadeLegs(h, pose);
			assertEquals(1f, CaravanPatinaMask.leg(BbModel.shadeOf(pose, h.bonesByName.get("HoofFrontLeft"))), 1e-6);
			BbModel.Bone body = h.bonesByName.get("Body");
			if (body != null) {
				assertEquals(0f, CaravanPatinaMask.leg(BbModel.shadeOf(pose, body)), 1e-6, "the body stays clean");
			}
			assertTrue(mask.texelsPerBlock > 4 && mask.texelsPerBlock < 64, "texels per block " + mask.texelsPerBlock);
		}
	}

	@Test
	void theBandsRiseWithTheLevel() {
		float wheels = 1.6f;
		assertTrue(CaravanPatinaMask.mudTop(0.1f, wheels) < CaravanPatinaMask.mudTop(1, wheels));
		assertEquals(wheels, CaravanPatinaMask.mudTop(1, wheels), 1e-5);
		assertTrue(CaravanPatinaMask.dustTop(1, wheels) > CaravanPatinaMask.mudTop(1, wheels));
		float full = CaravanPatinaMask.FULL * wheels;
		assertEquals(1, CaravanPatinaMask.band(0.1f, full, 1.2f), 1e-6);
		assertEquals(0, CaravanPatinaMask.band(1.3f, full, 1.2f), 1e-6);
		assertEquals(0.5f, CaravanPatinaMask.band((full + 1.2f) / 2, full, 1.2f), 1e-5);
		// the wheels: the rims muddy, the hubs a little
		assertEquals(1, CaravanPatinaMask.wheel(0.95f, 1), 1e-6);
		assertEquals(CaravanPatinaMask.HUB, CaravanPatinaMask.wheel(0.1f, 1), 1e-6);
		assertTrue(CaravanPatinaMask.wheel(0.7f, 1) < 0.6f, "the spokes' inner half lighter");
		// the snow on the flat tops, a little on the slopes, never on the walls
		assertEquals(1, CaravanPatinaMask.snowUp(1), 1e-6);
		assertEquals(0, CaravanPatinaMask.snowUp(0.2f), 1e-6);
		assertTrue(CaravanPatinaMask.snowUp(0.6f) > 0 && CaravanPatinaMask.snowUp(0.6f) < 1);
		// the alphas: nothing at 0, more as the level grows
		assertEquals(0, CaravanPatinaMask.mudAlpha(0), 1e-6);
		assertTrue(CaravanPatinaMask.mudAlpha(0.2f) < CaravanPatinaMask.mudAlpha(0.8f));
		assertTrue(CaravanPatinaMask.dustAlpha(1) < CaravanPatinaMask.mudAlpha(1));
		assertEquals(0, CaravanPatinaMask.snowAlpha(0.005f), 1e-6);
		assertEquals(1, CaravanPatinaMask.snowAlpha(0.9f), 1e-6);
		// the textures by the share covered: none for nothing, more of them as the level grows, never past the last
		assertEquals(0, CaravanPatinaMask.cover(0));
		assertEquals(1, CaravanPatinaMask.cover(0.03f));
		assertEquals(6, CaravanPatinaMask.cover(CaravanPatinaMask.mudAlpha(1)));
		assertTrue(CaravanPatinaMask.cover(CaravanPatinaMask.mudAlpha(0.2f)) < CaravanPatinaMask.cover(CaravanPatinaMask.mudAlpha(0.8f)));
		assertTrue(CaravanPatinaMask.cover(CaravanPatinaMask.dustAlpha(1)) <= 4, "the dust covers less than half");
		assertEquals(CaravanPatinaMask.COVERS, CaravanPatinaMask.cover(5));
		assertEquals(0, CaravanPatinaMask.cover(CaravanPatinaMask.snowCover(0)));
		assertTrue(CaravanPatinaMask.cover(CaravanPatinaMask.snowCover(0.8f)) >= 7, "deep snow covers most of a flat top");
		// at full weight opaque, fainter under the first texture's share
		assertEquals(1, 0.6f * CaravanPatinaMask.opacityScale(0.6f), 1e-6);
		assertEquals(0.5f, 0.06f * CaravanPatinaMask.opacityScale(0.06f), 1e-5);
		assertEquals(0.75f, CaravanPatinaMask.dirtCover(0.5f, 0.5f), 1e-6);
	}

	@Test
	void theColours() {
		assertEquals(0, CaravanPatinaMask.dirt(0, 0, CaravanPatinaMask.DUST));
		int mud = CaravanPatinaMask.dirt(1, 0, CaravanPatinaMask.DUST);
		assertEquals(0xFF000000 | CaravanPatinaMask.MUD, mud);
		int dust = CaravanPatinaMask.dirt(0, 0.5f, CaravanPatinaMask.DUST);
		assertEquals(CaravanPatinaMask.DUST, dust & 0xFFFFFF);
		assertEquals(128, dust >>> 24, 1);
		// together: more opaque than either, between their colours
		int both = CaravanPatinaMask.dirt(0.5f, 0.5f, CaravanPatinaMask.DUST);
		assertEquals(191, both >>> 24, 1);
		int r = (both >> 16) & 0xFF;
		assertTrue(r > ((CaravanPatinaMask.MUD >> 16) & 0xFF) && r < ((CaravanPatinaMask.DUST >> 16) & 0xFF));
		assertEquals(0, CaravanPatinaMask.snow(0));
		assertEquals(0xFF000000 | CaravanPatinaMask.SNOW, CaravanPatinaMask.snow(1));
		assertEquals(3, CaravanPatinaMask.wheelOf(CaravanPatinaMask.WHEEL | 3));
		assertEquals(-1, CaravanPatinaMask.wheelOf(CaravanPatinaMask.LEG | 0xF0));
		assertEquals(12 / 15f, CaravanPatinaMask.leg(CaravanPatinaMask.LEG | 12 << 4), 1e-6);
	}

	@Test
	void aFaceOnTheHeightMap() {
		// a flat face 1 x 1 at y = 2 over a grid of 16 x 16 cells from (0, 0): its cells at 2, the others untouched
		float[] q = {0, 2, 0, 0, 2, 1, 1, 2, 1, 1, 2, 0, 0, 1, 0};
		float[] tops = new float[16 * 16];
		java.util.Arrays.fill(tops, Float.NEGATIVE_INFINITY);
		CaravanPatinaMask.raster(q, 0, 0, 0, 16, 16, tops);
		assertEquals(2, tops[0], 1e-6);
		assertEquals(2, tops[7 * 16 + 7], 1e-6);
		assertEquals(Float.NEGATIVE_INFINITY, tops[8 * 16 + 8], 0);
		// a slope: its height at each cell's centre
		float[] s = {0, 0, 0, 0, 0, 1, 1, 1, 1, 1, 1, 0, -0.7071f, 0.7071f, 0};
		java.util.Arrays.fill(tops, Float.NEGATIVE_INFINITY);
		CaravanPatinaMask.raster(s, 0, 0, 0, 16, 16, tops);
		assertEquals(0.0625f, tops[0], 1e-4);
		assertEquals(0.9375f, tops[7 * 16], 1e-4);
		assertTrue(CaravanPatinaMask.inside(q, 0, 0.5f, 0.5f));
		assertFalse(CaravanPatinaMask.inside(q, 0, 1.5f, 0.5f));
	}
}
