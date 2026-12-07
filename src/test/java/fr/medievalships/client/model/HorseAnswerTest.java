package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertArrayEquals;
import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.List;

import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.HorseGait;

/** The horse answers its driver (1.44.0): its ears turn back, it snorts or neighs softly, the neck only. */
class HorseAnswerTest {
	private static BbModel modsHorse() {
		try (InputStream in = HorseAnswerTest.class.getResourceAsStream("/assets/medievalships/models/entity/caravane_cheval.bbmodel")) {
			Assumptions.assumeTrue(in != null, "the horses' team's file is not there");
			JsonObject o = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
			return new BbModel(o, null, null);
		} catch (java.io.IOException e) {
			throw new RuntimeException(e);
		}
	}

	@Test
	void theEarsTurnBackAndOnlyThem() {
		BbModel h = modsHorse();
		HorseRig rig = new HorseRig(h, 1.0, false);
		assertTrue(rig.hasEars());
		BbModel.Pose rest = h.newPose(), ears = h.newPose();
		rig.pose(rest, List.of());
		rig.pose(ears, List.of(new HorseGait.Layer(HorseGait.EARS, 0.4f, 1f, HorseGait.MIX_NECK)));
		BbModel.Bone ear = h.bonesByName.get("Ears");
		BbModel.Bone neck = h.bonesByName.get("Neck");
		assertNotNull(ear);
		float[] a = h.boneDelta(rest, ear), b = h.boneDelta(ears, ear);
		double moved = 0;
		for (int i = 0; i < a.length; i++) {
			moved += Math.abs(a[i] - b[i]);
		}
		assertTrue(moved > 0.05, "the ears did not move: " + moved);
		assertArrayEquals(h.boneDelta(rest, neck), h.boneDelta(ears, neck), 1e-6f);
	}

	@Test
	void answersLikeAReactionAfterTheStepsOnes() {
		BbModel h = modsHorse();
		HorseGait gait = new HorseGait(new HorseGait.Speeds(), n -> h.animations.containsKey(n) ? h.animations.get(n).length : 0, 3L);
		assertEquals(HorseGait.EARS, gait.answer(CaravanChatter.ANSWER_EARS));
		assertEquals(1, gait.answers());
		boolean layered = gait.layers().stream().anyMatch(l -> l.animation().equals(HorseGait.EARS) && l.mix() == HorseGait.MIX_NECK);
		gait.update(0.1, 0, 0.3);
		layered |= gait.layers().stream().anyMatch(l -> l.animation().equals(HorseGait.EARS));
		assertTrue(layered);
		for (int i = 0; i < 20; i++) {
			gait.update(0.1, 0, 0.1);
		}
		assertNull(gait.reaction());
		assertEquals("HeadShake", gait.answer(CaravanChatter.ANSWER_SNORT));
		for (int i = 0; i < 30; i++) {
			gait.update(0.1, 0, 0.1);
		}
		assertEquals("HeadToss", gait.answer(CaravanChatter.ANSWER_NEIGH));
		assertNull(gait.answer(CaravanChatter.ANSWER_NONE));
		// a change of step's reaction under way goes first
		for (int i = 0; i < 30; i++) {
			gait.update(0.1, 0, 0.1);
		}
		gait.react(CaravanGears.Reaction.UP, CaravanGears.MEDIUM);
		assertNull(gait.answer(CaravanChatter.ANSWER_EARS));
	}
}
