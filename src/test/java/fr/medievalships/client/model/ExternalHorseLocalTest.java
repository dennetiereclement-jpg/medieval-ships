package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

import java.io.Reader;
import java.io.Writer;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.List;
import java.util.Locale;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.HorseGait;

/**
 * The real external horse (1.42.0), read LOCALLY only: this mod never contains the horse mod's files (all rights reserved),
 * the game reads them at run time from the installed mod. The test runs when the folder of the horse mod's assets is given,
 * {@code -Dmedievalships.test.swem=<.../assets/autonomous_colored_horses>}, and is skipped otherwise (CI included). With
 * {@code -Dmedievalships.test.out=<folder>} it also writes the posed quads (rest, the gaits) for a local preview.
 */
class ExternalHorseLocalTest {
	static final String GEO = "geckolib/models/entity/swem_horse.geo.json", ANIM = "geckolib/animations/entity/swem_horse.animation.json";

	private static JsonObject read(Path p) throws Exception {
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}

	@Test
	void readsTheInstalledHorse() throws Exception {
		String folder = System.getProperty("medievalships.test.swem", "");
		assumeTrue(!folder.isEmpty() && Files.isDirectory(Path.of(folder)), "no -Dmedievalships.test.swem=<folder>: skipped");
		Path root = Path.of(folder);
		BedrockGeo.Report r = new BedrockGeo.Report();
		long t0 = System.nanoTime();
		BbModel m = BedrockGeo.load(read(root.resolve(GEO)), read(root.resolve(ANIM)), r);
		long ms = (System.nanoTime() - t0) / 1_000_000;
		System.out.println("[cheval externe] " + r + " en " + ms + " ms ; " + m.quadCount() + " faces");
		for (String w : r.warnings) {
			System.out.println("[cheval externe] " + w);
		}
		assertTrue(r.bones >= 90, "bones " + r.bones);
		assertTrue(r.cubes >= 90, "cubes " + r.cubes);
		assertTrue(r.animations >= 100, "animations " + r.animations);
		assertEquals(0, r.molang);
		assertEquals(0, r.orphans);
		assertEquals(0, r.unsupported);
		assertEquals(512, r.textureWidth);
		for (String a : List.of("StandIdle", "Walk", "Trot", "Canter", "Gallop", "WalkingBackwards", "TurnLeftCycle", "TurnRightCycle",
				"HeadShake", "TailSwish", "Sniff")) {
			assertTrue(m.animations.containsKey(a), a);
		}
		HorseRig rig = new HorseRig(m, 1.0);
		double[] b = rig.bounds();
		System.out.printf(Locale.ROOT, "[cheval externe] tourné de %.0f°, %.2f de long, %.2f de haut, %.2f de large (blocs)%n", rig.facingDegrees(),
				rig.length(), b[4] - b[1], b[3] - b[0]);
		assertEquals(0, rig.facingDegrees(), 1e-9, "the Main bone's turn already faces it forward");
		assertTrue(rig.length() > 2.5 && rig.length() < 4.5, "length " + rig.length());
		assertEquals(0, b[1], 1e-6, "hooves on the ground");
		double[][] bit = rig.bit(m.newPose());
		assertTrue(bit[0][2] > 1.2 && bit[0][1] > 1.5, "the bit is in front, up at the head");
		assertTrue(bit[0][0] > bit[1][0], "left end on the left (+x)");
		// the natural speed of each gait: how fast a hoof on the ground moves back under the body
		for (String g : List.of("Walk", "Trot", "Canter", "Gallop", "WalkingBackwards")) {
			double v = naturalSpeed(m, rig, g);
			System.out.printf(Locale.ROOT, "[cheval externe] %s : %.1f s, vitesse naturelle %.4f bloc/tick%n", g, m.animations.get(g).length, v);
			assertTrue(Math.abs(v) > 0.005 && Math.abs(v) < 0.6, g + " " + v);
		}
		String out = System.getProperty("medievalships.test.out", "");
		if (!out.isEmpty()) {
			Path dir = Files.createDirectories(Path.of(out));
			dump(m, rig, dir.resolve("repos.txt"), List.of());
			for (String g : List.of("Walk", "Trot", "Canter", "Gallop", "WalkingBackwards", "TurnLeftCycle", "StandIdle")) {
				float len = m.animations.get(g).length;
				for (int i = 0; i < 4; i++) {
					float t = len * i / 4f;
					dump(m, rig, dir.resolve(String.format(Locale.ROOT, "%s_%d.txt", g, i)), List.of(new HorseGait.Layer(g, t, 1f)));
				}
			}
		}
	}

	/** Hoof bones of the external horse (one is misspelt in the file). */
	static final List<String> HOOVES = List.of("HoofFrontLeft", "HoofFrontRight", "HoofBackLeft", "HooftBackRight");

	/** Blocks per tick: the mean backward speed of the hooves while they are on the ground, over one loop. */
	static double naturalSpeed(BbModel m, HorseRig rig, String anim) {
		float len = m.animations.get(anim).length;
		int n = 240;
		double sum = 0;
		int count = 0;
		BbModel.Pose pose = m.newPose();
		for (String hoof : HOOVES) {
			BbModel.Bone bone = m.bonesByName.get(hoof);
			assertNotNull(bone, hoof);
			double[] c = HorseRig.centre(m, m.newPose(), hoof);
			double[] y = new double[n + 1], z = new double[n + 1];
			double minY = Double.MAX_VALUE;
			for (int i = 0; i <= n; i++) {
				rig.pose(pose, List.of(new HorseGait.Layer(anim, len * i / n, 1f)));
				double[] p = HorseRig.apply(rig.boneTransform(pose, bone), c);
				y[i] = p[1];
				z[i] = p[2];
				minY = Math.min(minY, p[1]);
			}
			for (int i = 0; i < n; i++) {
				if (y[i] < minY + 0.04 && y[i + 1] < minY + 0.04) {
					sum += -(z[i + 1] - z[i]) / (len / n);
					count++;
				}
			}
		}
		return count == 0 ? 0 : sum / count / 20.0;
	}

	/** Writes the posed quads: one per line, four corners (x y z u v) in the horse's frame. */
	static void dump(BbModel m, HorseRig rig, Path file, List<HorseGait.Layer> layers) throws Exception {
		BbModel.Pose pose = m.newPose();
		rig.pose(pose, layers);
		try (Writer w = Files.newBufferedWriter(file, StandardCharsets.UTF_8)) {
			HorseRig.TransformSink sink = new HorseRig.TransformSink((p, uv, n, glow) -> {
				StringBuilder sb = new StringBuilder();
				for (int k = 0; k < 4; k++) {
					sb.append(String.format(Locale.ROOT, "%.5f %.5f %.5f %.5f %.5f ", p[k * 3], p[k * 3 + 1], p[k * 3 + 2], uv[k * 2], uv[k * 2 + 1]));
				}
				try {
					w.write(sb.toString().trim());
					w.write('\n');
				} catch (java.io.IOException e) {
					throw new java.io.UncheckedIOException(e);
				}
			});
			sink.matrix = rig.placement();
			m.render(pose, sink);
		}
	}
}
