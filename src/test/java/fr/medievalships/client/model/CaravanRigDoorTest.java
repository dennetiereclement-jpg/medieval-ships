package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanSpec;

/**
 * The door leaves of a caravan's model (1.43.0, contract of docs/CARAVANES.md): the groups {@code porte*} the descriptor
 * declares turn about their hinges by their angle times the door's opening, following the body's suspension; a lantern
 * hung on the leaf follows it; a declared leaf the model lacks is skipped; a model without doors draws none.
 */
class CaravanRigDoorTest {
	/** A body with a door leaf on its rear (hinges on the left post), a lantern on the leaf, and a second leaf. */
	private static BbModel model() {
		JsonObject json = JsonParser.parseString("""
				{"resolution": {"width": 16, "height": 16},
				 "elements": [
				   {"uuid": "e1", "name": "battant", "from": [-8, 12, 40], "to": [8, 40, 41], "faces": {"north": {"uv": [0, 0, 1, 1], "texture": 0}, "south": {"uv": [0, 0, 1, 1], "texture": 0}, "east": {"uv": [0, 0, 1, 1], "texture": 0}, "west": {"uv": [0, 0, 1, 1], "texture": 0}, "up": {"uv": [0, 0, 1, 1], "texture": 0}, "down": {"uv": [0, 0, 1, 1], "texture": 0}}},
				   {"uuid": "e2", "name": "lanterne", "from": [-2, 30, 41], "to": [2, 34, 45], "faces": {"north": {"uv": [0, 0, 1, 1], "texture": 0}, "south": {"uv": [0, 0, 1, 1], "texture": 0}, "east": {"uv": [0, 0, 1, 1], "texture": 0}, "west": {"uv": [0, 0, 1, 1], "texture": 0}, "up": {"uv": [0, 0, 1, 1], "texture": 0}, "down": {"uv": [0, 0, 1, 1], "texture": 0}}}],
				 "outliner": [{"name": "caisse", "origin": [0, 10, 0], "children": [
				   {"name": "porte_g", "origin": [8, 12, 40], "children": ["e1",
				     {"name": "lanterne_porte", "origin": [0, 36, 43], "children": ["e2"]}]},
				   {"name": "porte_d", "origin": [-8, 12, 40], "children": []}]}]}""").getAsJsonObject();
		CaravanRig.prepare(json);
		return new BbModel(json, null, null);
	}

	@Test
	void theLeavesTurnByTheirAngleTimesTheOpening() {
		BbModel m = model();
		assertTrue(m.bonesByName.get("porte_g").isAnimated(), "a door leaf moves every frame");
		assertTrue(m.bonesByName.get("porte_d").isAnimated());
		List<CaravanSpec.Door> doors = List.of(new CaravanSpec.Door("porte_g", 1, -100), new CaravanSpec.Door("porte_d", 2, 80),
				new CaravanSpec.Door("porte_av", 1, 90));
		CaravanRig rig = new CaravanRig(m, 0.5, 0.6, doors);
		assertEquals(2, rig.doorCount());
		assertEquals(List.of("porte_av"), rig.missingDoors(), "the leaf the model lacks is skipped");
		CaravanRig.State s = new CaravanRig.State();
		BbModel.Pose pose = m.newPose();
		s.door = 0;
		rig.pose(pose, s);
		assertEquals(0, rig.doorAngle(pose, 0), 1e-6, "closed at rest");
		pose = m.newPose();
		s.door = 1;
		rig.pose(pose, s);
		int g = m.bonesByName.get("porte_g").index, d = m.bonesByName.get("porte_d").index;
		assertEquals(-100, pose.rot[g][1], 1e-5);
		assertEquals(0, pose.rot[g][0], 1e-6);
		assertEquals(80, pose.rot[d][2], 1e-5);
		assertEquals(-100, rig.doorOpenAngle(0), 1e-9);
		pose = m.newPose();
		s.door = 0.5;
		s.details = false; // far away: an open door still shows
		rig.pose(pose, s);
		assertEquals(-50, rig.doorAngle(pose, 0), 1e-5);
		s.door = 7; // never past open
		pose = m.newPose();
		rig.pose(pose, s);
		assertEquals(-100, rig.doorAngle(pose, 0), 1e-5);
	}

	@Test
	void theLeafSwingsAboutItsHingesWithItsLantern() {
		BbModel m = model();
		CaravanRig rig = new CaravanRig(m, 0.5, 0.6, List.of(new CaravanSpec.Door("porte_g", 1, -90)));
		CaravanRig.State s = new CaravanRig.State();
		s.door = 1;
		s.details = false;
		BbModel.Pose closed = m.newPose(), open = m.newPose();
		rig.pose(open, s);
		List<float[]> a = new ArrayList<>(), b = new ArrayList<>();
		m.render(closed, (p, uv, n, gl) -> a.add(p.clone()));
		m.render(open, (p, uv, n, gl) -> b.add(p.clone()));
		assertEquals(a.size(), b.size());
		assertTrue(a.size() >= 12, "the leaf and its lantern are drawn: " + a.size());
		// the hinge's corner of the leaf stays put, the free edge swings out by the leaf's width
		double moved = 0, still = Double.MAX_VALUE;
		for (int q = 0; q < a.size(); q++) {
			for (int v = 0; v < 4; v++) {
				double dx = a.get(q)[v * 3] - b.get(q)[v * 3], dz = a.get(q)[v * 3 + 2] - b.get(q)[v * 3 + 2];
				double dist = Math.hypot(dx, dz);
				moved = Math.max(moved, dist);
				still = Math.min(still, dist);
			}
		}
		assertTrue(moved > 0.8, "the free edge swings out: " + moved);
		assertTrue(still < 0.05, "the hinges stay put: " + still);
	}

	@Test
	void aModelWithoutDoorsDrawsNone() {
		CaravanRig rig = new CaravanRig(CaravanModelTest.wagon(), 0.5, 0.6, List.of(new CaravanSpec.Door("porte", 1, -100)));
		assertEquals(0, rig.doorCount());
		assertEquals(List.of("porte"), rig.missingDoors());
		CaravanRig none = new CaravanRig(CaravanModelTest.wagon(), 0.5, 0.6);
		assertEquals(0, none.doorCount());
		assertEquals(List.of(), none.missingDoors());
		CaravanRig.State s = new CaravanRig.State();
		s.door = 1;
		none.pose(CaravanModelTest.wagon().newPose(), s); // nothing to turn, no error
	}
}
