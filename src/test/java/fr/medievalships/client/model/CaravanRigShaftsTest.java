package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;

/** The shafts lowered to the ground at the camp (1.49.0, team B): their tips on it, in front, whatever the caravan. */
class CaravanRigShaftsTest {
	private static JsonObject json(String path) throws Exception {
		try (InputStream in = CaravanRigShaftsTest.class.getClassLoader().getResourceAsStream(path)) {
			assertNotNull(in, path);
			return JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
		}
	}

	@Test
	void theTipsRestOnTheGround() throws Exception {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanSpec.parse(t, json(t.descriptorPath()));
			JsonObject m = json("assets/medievalships/models/entity/caravane_" + t.id() + ".bbmodel");
			CaravanRig.prepare(m);
			BbModel model = new BbModel(m, null, null);
			CaravanRig rig = new CaravanRig(model, spec.frontRadius(), spec.rearRadius(), spec.doors());
			CaravanRig.State s = new CaravanRig.State();
			s.details = false;
			BbModel.Pose up = model.newPose(), down = model.newPose();
			rig.pose(up, s);
			s.shaftsDown149 = 1;
			rig.pose(down, s);
			double[] a = HorseRig.bounds(model, up, "brancards"), b = HorseRig.bounds(model, down, "brancards");
			assertNotNull(a, t.id() + " has shafts");
			System.out.printf("%s shafts: low %.3f -> %.3f, front %.3f -> %.3f%n", t.id(), a[1], b[1], Math.max(Math.abs(a[2]), Math.abs(a[5])),
					Math.max(Math.abs(b[2]), Math.abs(b[5])));
			assertTrue(b[1] < a[1] - 0.25, t.id() + ": lowered " + a[1] + " -> " + b[1]);
			assertEquals(0.08, b[1], 0.14, t.id() + ": the tips on the ground, not in it");
			s.shaftsDown149 = 0;
			BbModel.Pose again = model.newPose();
			rig.pose(again, s);
			assertEquals(a[1], HorseRig.bounds(model, again, "brancards")[1], 1e-6, t.id() + ": back in harness, as before");
		}
	}
}
