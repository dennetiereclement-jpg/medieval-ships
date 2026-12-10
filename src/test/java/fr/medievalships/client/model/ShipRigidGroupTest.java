package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;

import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.ShipBoats;
import fr.medievalships.core.SiegeAnimation;
import fr.medievalships.core.TentType;

/**
 * 1.49.0 (team O2): the rigid groups of 1.45.0 ({@link BbModel#rigidGroups}) for the vessels and the siege engines: every
 * vessel's model posed as its renderer poses it (oars, paddles, sails in the wind and furled, helm, flags, lanterns,
 * ropes, propellers, doors, shutters, the airlock's water, the far bones hidden, the effects pass) and every battlefield
 * model with animations sampled along each, drawn quad by quad and through its rigid groups: the same quads, in the same
 * order, the same corners (to a rounding), the same uvs, normals, light classes and faces.
 */
class ShipRigidGroupTest {
	/** The vessels' models (ShipModels). */
	private static final String[] SHIPS = {"blue_frigate", "crystal_airship", "dragon_junk", "elven_sailboat", "fortress_ship", "galleon", "galley",
			"gear_steamship", "hot_air_balloon", "medieval_galley", "nautilus", "old_corsair", "rowboat", "royal_lion_ship", "rustic_skiff", "sky_leviathan",
			"steam_paddleboat", "steampunk_airship", "trade_sloop", "warship"};

	private static void assertSame(List<float[]> want, List<float[]> got, String what) {
		assertEquals(want.size(), got.size(), what + ": the same number of quads");
		for (int i = 0; i < want.size(); i++) {
			float[] w = want.get(i), g = got.get(i);
			for (int j = 0; j < 25; j++) {
				double tol = j < 12 ? 2e-4 : j < 20 ? 0 : j < 23 ? 2e-3 : 0;
				assertTrue(Math.abs(w[j] - g[j]) <= tol, what + ": quad " + i + " value " + j + ": " + w[j] + " / " + g[j]);
			}
		}
	}

	/** Both ways: {quad by quad, rigid groups}. */
	private static List<List<float[]>> both(BbModel m, BbModel.Pose pose, int texture) {
		List<List<float[]>> out = new ArrayList<>();
		for (int k = 0; k < 2; k++) {
			m.rigidGroups = k == 1;
			CaravanRigidGroupTest.Recorder r = new CaravanRigidGroupTest.Recorder(true);
			m.render(pose, texture, r);
			out.add(r.quads);
		}
		m.rigidGroups = false;
		return out;
	}

	/** A vessel's pose as ShipRenderer builds it (its scratch pose), for one state of its animations. */
	private static BbModel.Pose pose(BbModel m, float age, float sail, float oarWeight, float helm, float door, boolean far, boolean fx) {
		BbModel.Pose pose = m.newPose();
		pose.fxPass = fx;
		m.apply(pose, "row", age * 0.8f, oarWeight);
		m.apply(pose, "paddle", age * 1.3f, 1f);
		m.apply(pose, "sail_wind", age, sail);
		m.apply(pose, "sail_furl", 1f - sail, 1f);
		m.apply(pose, "steer", helm + 1f, 1f);
		m.apply(pose, "flag_wave", age, 1f);
		m.apply(pose, "streamer_wave", age, 1f);
		m.apply(pose, "lantern_sway", age, 1f);
		m.apply(pose, "rope_sway", age, 1f);
		m.apply(pose, "propeller", age * 1.3f, 1f);
		m.apply(pose, "engine", age * 1.3f, 1f);
		m.apply(pose, "elevator", helm + 1f, 1f);
		for (int k = 0; k < 8; k++) {
			m.apply(pose, "door_" + k, door, 1f);
		}
		m.apply(pose, "shutters", door, 1f);
		m.apply(pose, "airlock_water", door, 1f);
		if (far) {
			for (String b : new String[] {"rooms", "furniture", "fittings", "detail", "ropes", "guns"}) {
				m.hide(pose, b);
			}
		}
		return pose;
	}

	@Test
	void theRigidGroupsDrawTheSameQuadsForEveryVessel() {
		int models = 0, rigid = 0;
		float[][] states = {{0f, 1f, 1f, 0f, 0f, 0f}, {3.3f, 1f, 0f, 0.6f, 1f, 0f}, {7.9f, 0.4f, 0.5f, -1f, 0.3f, 1f}, {12.25f, 0f, 1f, 0.2f, 0.7f, 0f}};
		for (String name : SHIPS) {
			JsonObject json = CaravanRigidGroupTest.resource("/assets/medievalships/models/entity/" + name + ".bbmodel");
			if (json == null) {
				continue;
			}
			models++;
			ShipBoats.Spec boat = ShipBoats.of(name);
			BbModel.Split split = boat == null || boat.splitParent() == null ? null
					: new BbModel.Split(boat.splitParent(), boat.bone(), ShipBoats.SPLIT_PREFIX, ShipBoats.SPLIT_KEEP);
			BbModel m = new BbModel(json, split, null);
			for (int s = 0; s < states.length; s++) {
				float[] st = states[s];
				for (int fx = 0; fx < (m.hasEffects() ? 2 : 1); fx++) {
					BbModel.Pose pose = pose(m, st[0], st[1], st[2], st[3], st[4], st[5] > 0, fx == 1);
					for (int tex = -1; tex < Math.min(2, m.textureCount()); tex++) {
						List<List<float[]>> b = both(m, pose, tex);
						assertSame(b.get(0), b.get(1), name + " state " + s + " fx " + fx + " texture " + tex);
					}
				}
			}
			rigid += m.rigidQuadCount() > 0 ? 1 : 0;
		}
		assertTrue(models >= 18, "the vessels' models read: " + models);
		assertTrue(rigid >= 12, "most vessels have rigid groups: " + rigid);
	}

	@Test
	void theRigidGroupsDrawTheSameQuadsForEverySiegeEngine() {
		int models = 0;
		java.util.Set<String> seen = new java.util.HashSet<>();
		for (TentType t : BatailleTypes.ALL) {
			List<SiegeAnimation.Clip> clips = BatailleTypes.clips(t);
			if (clips.isEmpty() || !seen.add(t.model())) {
				continue;
			}
			JsonObject json = CaravanRigidGroupTest.resource("/assets/medievalships/" + t.model());
			if (json == null) {
				continue;
			}
			models++;
			BbModel m = new BbModel(json, null, null);
			for (SiegeAnimation.Clip clip : clips) {
				for (int k = 0; k <= 4; k++) {
					float time = (float) (clip.length() * k / 4.0);
					BbModel.Pose pose = m.newPose();
					m.apply(pose, clip.name(), time, 1f);
					List<List<float[]>> b = both(m, pose, -1);
					assertSame(b.get(0), b.get(1), t.model() + " " + clip.name() + " at " + time);
					// the parts as NecroRenderer draws them (each animated bone alone, the animated bones it carries hidden)
					for (BbModel.Bone bone : m.bones) {
						if (!bone.track) {
							continue;
						}
						for (int hide = 0; hide < 2; hide++) {
							BbModel.Pose part = m.newPose();
							m.apply(part, clip.name(), time, 1f);
							if (hide == 1) {
								for (BbModel.Bone c : bone.children) {
									if (c.track) {
										m.hide(part, c);
									}
								}
							}
							List<List<float[]>> q = new ArrayList<>();
							for (int way = 0; way < 2; way++) {
								m.rigidGroups = way == 1;
								CaravanRigidGroupTest.Recorder r = new CaravanRigidGroupTest.Recorder(true);
								m.renderPart(part, bone, r);
								q.add(r.quads);
							}
							m.rigidGroups = false;
							assertSame(q.get(0), q.get(1), t.model() + " part " + bone.name + " " + clip.name() + " at " + time + " hidden " + hide);
						}
					}
				}
			}
		}
		assertTrue(models >= 3, "siege engines with animations read: " + models);
	}

	/** Every other model of the mod with animations (the decorations NecroRenderer draws with them): each one sampled along. */
	@Test
	void theRigidGroupsDrawTheSameQuadsForEveryAnimatedModel() throws java.io.IOException {
		java.nio.file.Path dir = java.nio.file.Path.of("src/main/resources/assets/medievalships/models/entity");
		org.junit.jupiter.api.Assumptions.assumeTrue(java.nio.file.Files.isDirectory(dir), "the sources' models (run from the project)");
		java.util.Set<String> ships = java.util.Set.of(SHIPS);
		List<java.nio.file.Path> files;
		try (java.util.stream.Stream<java.nio.file.Path> s = java.nio.file.Files.list(dir)) {
			files = s.filter(f -> f.toString().endsWith(".bbmodel")).sorted().toList();
		}
		int animated = 0;
		for (java.nio.file.Path f : files) {
			String name = f.getFileName().toString().replace(".bbmodel", "");
			if (ships.contains(name) || name.startsWith("bataille_") || java.nio.file.Files.size(f) > 8_000_000) {
				continue; // drawn and tested above (or a vessel's)
			}
			BbModel m;
			try (java.io.Reader r = java.nio.file.Files.newBufferedReader(f)) {
				m = new BbModel(r);
			}
			if (m.animations.isEmpty()) {
				continue;
			}
			animated++;
			for (BbModel.Animation anim : m.animations.values()) {
				for (int k = 0; k <= 3; k++) {
					float time = Math.max(anim.length, 1f) * k / 3f;
					BbModel.Pose pose = m.newPose();
					m.apply(pose, anim.name, time, 1f);
					List<List<float[]>> b = both(m, pose, -1);
					assertSame(b.get(0), b.get(1), name + " " + anim.name + " at " + time);
				}
			}
		}
		assertTrue(animated >= 1, "models with animations read: " + animated);
	}
}
