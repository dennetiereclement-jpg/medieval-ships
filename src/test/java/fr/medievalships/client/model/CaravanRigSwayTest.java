package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * 1.44.0: the body sways more at each gait ({@code caravanes.swayScale}, default 1.8): the gait's roll, pitch and bounce
 * times the scale, a roll at the trot and a little yaw beyond 1; 1 is exactly 1.43.0's (no yaw).
 */
class CaravanRigSwayTest {
	private static BbModel model() {
		JsonObject json = JsonParser.parseString("""
				{"resolution": {"width": 16, "height": 16},
				 "elements": [
				   {"uuid": "e1", "name": "planche", "from": [-8, 12, -8], "to": [8, 40, 8], "faces": {"north": {"uv": [0, 0, 1, 1], "texture": 0}, "south": {"uv": [0, 0, 1, 1], "texture": 0}, "east": {"uv": [0, 0, 1, 1], "texture": 0}, "west": {"uv": [0, 0, 1, 1], "texture": 0}, "up": {"uv": [0, 0, 1, 1], "texture": 0}, "down": {"uv": [0, 0, 1, 1], "texture": 0}}}],
				 "outliner": [{"name": "caisse", "origin": [0, 10, 0], "children": ["e1"]}]}""").getAsJsonObject();
		CaravanRig.prepare(json);
		return new BbModel(json, null, null);
	}

	/** Largest |pitch|, |yaw|, |roll| and |height| of the body over two strides at a gait. */
	private static double[] amplitude(double sway, double walk, double trot, double gallop, double speed) {
		BbModel m = model();
		CaravanRig rig = new CaravanRig(m, 0.5, 0.6, List.of());
		int b = m.bonesByName.get("caisse").index;
		double[] max = new double[4];
		for (int i = 0; i < 200; i++) {
			CaravanRig.State s = new CaravanRig.State();
			s.speed = speed;
			s.walk = walk;
			s.trot = trot;
			s.gallop = gallop;
			s.stride = i / 100.0;
			s.time = 0; // the sway outside the gait at its zero: only the gait's part
			s.seed = 0;
			s.sway = sway;
			BbModel.Pose pose = m.newPose();
			rig.pose(pose, s);
			max[0] = Math.max(max[0], Math.abs(pose.rot[b][0]));
			max[1] = Math.max(max[1], Math.abs(pose.rot[b][1]));
			max[2] = Math.max(max[2], Math.abs(pose.rot[b][2]));
			max[3] = Math.max(max[3], Math.abs(pose.pos[b][1]));
		}
		return max;
	}

	@Test
	void theGaitSwaysAboutOnePointEightTimesMore() {
		double[] g1 = amplitude(1, 0, 0, 1, 0.26), g18 = amplitude(1.8, 0, 0, 1, 0.26);
		assertEquals(0, g1[1], 1e-9, "1 = 1.43.0: no yaw");
		assertTrue(g18[0] / g1[0] > 1.6 && g18[0] / g1[0] < 2.0, "gallop pitch " + g1[0] + " -> " + g18[0]);
		assertTrue(g18[2] / g1[2] > 1.6, "gallop roll " + g1[2] + " -> " + g18[2]);
		assertTrue(g18[1] > 0.2 && g18[1] < 1.0, "a little yaw at the gallop " + g18[1]);
		assertTrue(g18[0] > 2.0 && g18[0] < 4.0, "a frank pitch at the gallop (degrees) " + g18[0]);
		double[] t1 = amplitude(1, 0, 1, 0, 0.17), t18 = amplitude(1.8, 0, 1, 0, 0.17);
		assertTrue(t18[3] / t1[3] > 1.6, "trot bounce " + t1[3] + " -> " + t18[3]);
		assertTrue(t18[2] > 0.5 && t1[2] < 0.05, "a roll at the trot " + t1[2] + " -> " + t18[2]);
		double[] w18 = amplitude(1.8, 1, 0, 0, 0.09);
		assertTrue(w18[2] > 0.3 && w18[2] < 1.0, "a light sway at the walk " + w18[2]);
		double[] still = amplitude(1.8, 0, 0, 0, 0);
		assertEquals(0, still[0] + still[1] + still[2], 1e-9, "at a standstill nothing moves");
	}
}
