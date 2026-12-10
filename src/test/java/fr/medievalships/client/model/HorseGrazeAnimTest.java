package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.List;

import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.HorseGait;

/** The unhitched horse grazing at the camp (1.49.0, team B): the head down to the grass, the neck and the head only. */
class HorseGrazeAnimTest {
	private static BbModel modsHorse() {
		try (InputStream in = HorseGrazeAnimTest.class.getResourceAsStream("/assets/medievalships/models/entity/caravane_cheval.bbmodel")) {
			Assumptions.assumeTrue(in != null, "the horses' team's file is not there");
			JsonObject o = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
			return new BbModel(o, null, null);
		} catch (java.io.IOException e) {
			throw new RuntimeException(e);
		}
	}

	@Test
	void grazingLowersTheMuzzleToTheGrass() {
		BbModel h = modsHorse();
		HorseRig rig = new HorseRig(h, 1.0, false);
		boolean[] neck = rig.neckMask();
		BbModel.Pose rest = h.newPose(), graze = h.newPose(), eat = h.newPose();
		rig.pose(rest, List.of());
		rig.pose(graze, List.of(new HorseGait.Layer(HorseGait.GRAZE_P, 0f, 1f, HorseGait.MIX_NECK)));
		rig.pose(eat, List.of(new HorseGait.Layer(HorseGait.EAT_P, 0.6f, 1f, HorseGait.MIX_NECK)));
		double r = rig.bit(rest)[0][1], g = rig.bit(graze)[0][1], e = rig.bit(eat)[0][1];
		System.out.println("bit height: rest " + r + ", eating from the hand " + e + ", grazing " + g);
		assertTrue(g < e - 0.2, "lower than eating from the hand: " + e + " -> " + g);
		assertTrue(g < 0.75 && g > 0.2, "near the grass, not in the ground: " + g);
		for (BbModel.Bone b : h.bones) {
			if (!neck[b.index]) {
				assertArrayEquals(h.boneDelta(rest, b), h.boneDelta(graze, b), 1e-6f, "moved " + b.name);
			}
		}
	}

	@Test
	void theGaitLowersItSlowlyAndOnlyOnRequest() {
		HorseGait g = new HorseGait(new HorseGait.Speeds(), n -> 0, 5L);
		g.update(0, 0, 0.05);
		assertTrue(g.layers().stream().noneMatch(l -> l.animation().equals(HorseGait.GRAZE_P)));
		for (int i = 0; i < 4; i++) {
			g.graze149(true, 0.05);
		}
		assertTrue(g.grazeWeight149() > 0 && g.grazeWeight149() < 0.5, "slowly");
		for (int i = 0; i < 40; i++) {
			g.graze149(true, 0.05);
		}
		assertEquals(1, g.grazeWeight149(), 1e-9);
		g.update(0, 0, 0.05);
		assertTrue(g.layers().stream().anyMatch(l -> l.animation().equals(HorseGait.GRAZE_P) && l.mix() == HorseGait.MIX_NECK));
		for (int i = 0; i < 40; i++) {
			g.graze149(false, 0.05);
		}
		assertEquals(0, g.grazeWeight149(), 1e-9);
		g.update(0, 0, 0.05);
		assertTrue(g.layers().stream().noneMatch(l -> l.animation().equals(HorseGait.GRAZE_P)));
		// a model with its eating loop plays it instead
		HorseGait m = new HorseGait(new HorseGait.Speeds(), n -> n.equals(HorseGait.GRAZE) ? 2.0 : 0, 5L);
		for (int i = 0; i < 40; i++) {
			m.graze149(true, 0.05);
		}
		m.update(0, 0, 0.05);
		assertTrue(m.layers().stream().anyMatch(l -> l.animation().equals(HorseGait.GRAZE)));
	}
}
