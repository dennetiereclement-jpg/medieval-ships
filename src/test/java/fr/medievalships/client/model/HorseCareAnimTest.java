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

import fr.medievalships.core.caravan.CaravanDriverGesture;
import fr.medievalships.core.caravan.HorseGait;

/**
 * The companion horse's animations (1.46.0, team A): it eats from the hand, is stroked, takes fright, turns its head; the
 * model's animations when it has them, the procedural ones otherwise; the neck, the head, the ears and the tail only; and
 * the driver's stroke on the neck.
 */
class HorseCareAnimTest {
	private static BbModel modsHorse() {
		try (InputStream in = HorseCareAnimTest.class.getResourceAsStream("/assets/medievalships/models/entity/caravane_cheval.bbmodel")) {
			Assumptions.assumeTrue(in != null, "the horses' team's file is not there");
			JsonObject o = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
			return new BbModel(o, null, null);
		} catch (java.io.IOException e) {
			throw new RuntimeException(e);
		}
	}

	private static HorseGait gait(BbModel h, boolean withCareAnims) {
		return new HorseGait(new HorseGait.Speeds(), n -> {
			if (!withCareAnims && (n.equals(HorseGait.EATING) || n.equals(HorseGait.PETTED) || n.equals(HorseGait.SPOOK))) {
				return 0;
			}
			return h.animations.containsKey(n) ? h.animations.get(n).length : 0;
		}, 5L);
	}

	@Test
	void theModsHorseHasItsOwnAnimations() {
		BbModel h = modsHorse();
		for (String a : List.of(HorseGait.EATING, HorseGait.PETTED, HorseGait.SPOOK)) {
			assertTrue(h.animations.containsKey(a), a);
		}
		HorseGait g = gait(h, true);
		assertEquals(HorseGait.EATING, g.care(HorseGait.CARE_EAT, Double.NaN));
		assertEquals(HorseGait.PETTED, g.care(HorseGait.CARE_PET, Double.NaN));
		assertEquals(HorseGait.SPOOK, g.care(HorseGait.CARE_SPOOK, 30));
		assertEquals(3, g.cares());
	}

	@Test
	void withoutThemTheProceduralOnes() {
		BbModel h = modsHorse();
		HorseGait g = gait(h, false);
		assertEquals(HorseGait.EAT_P, g.care(HorseGait.CARE_EAT, Double.NaN));
		assertEquals(HorseGait.PET_P, g.care(HorseGait.CARE_PET, Double.NaN));
		assertEquals(HorseGait.SPOOK_P, g.care(HorseGait.CARE_SHY, Double.NaN));
		assertNull(g.care(HorseGait.CARE_NONE, 0));
	}

	@Test
	void aCareFadesInAndOutOnTheNeckOnly() {
		BbModel h = modsHorse();
		HorseGait g = gait(h, true);
		g.update(0, 0, 0.05);
		g.care(HorseGait.CARE_EAT, Double.NaN);
		double peak = 0;
		boolean seen = false;
		for (int i = 0; i < 80; i++) {
			g.update(0, 0, 0.05);
			for (HorseGait.Layer l : g.layers()) {
				if (l.animation().equals(HorseGait.EATING)) {
					seen = true;
					assertEquals(HorseGait.MIX_NECK, l.mix());
					peak = Math.max(peak, l.weight());
				}
			}
		}
		assertTrue(seen);
		assertEquals(HorseGait.EAT_PEAK, peak, 0.02);
		assertNull(g.care(), "over after " + HorseGait.EAT_SECONDS + " s");
		assertTrue(g.layers().stream().noneMatch(l -> l.animation().equals(HorseGait.EATING)));
		assertNull(g.extra(), "no idle extra during it");
	}

	@Test
	void eatingLowersTheHeadAndMovesNothingElse() {
		BbModel h = modsHorse();
		HorseRig rig = new HorseRig(h, 1.0, false);
		boolean[] neck = rig.neckMask();
		for (boolean model : new boolean[] {true, false}) {
			String anim = model ? HorseGait.EATING : HorseGait.EAT_P;
			BbModel.Pose rest = h.newPose(), eat = h.newPose();
			rig.pose(rest, List.of());
			rig.pose(eat, List.of(new HorseGait.Layer(anim, 0.6f, model ? (float) HorseGait.EAT_PEAK : 1f, HorseGait.MIX_NECK)));
			double[] r = rig.bit(rest)[0], e = rig.bit(eat)[0];
			assertTrue(e[1] < r[1] - 0.2, anim + ": the muzzle goes down " + r[1] + " -> " + e[1]);
			for (BbModel.Bone b : h.bones) {
				if (!neck[b.index]) {
					assertArrayEquals(h.boneDelta(rest, b), h.boneDelta(eat, b), 1e-6f, anim + " moved " + b.name);
				}
			}
		}
	}

	@Test
	void theEarsGoForwardWhenStrokedBackWhenScared() {
		BbModel h = modsHorse();
		HorseRig rig = new HorseRig(h, 1.0, false);
		BbModel.Bone ear = h.bonesByName.get("Ears");
		assertNotNull(ear);
		for (boolean model : new boolean[] {true, false}) {
			BbModel.Pose rest = h.newPose(), pet = h.newPose(), spook = h.newPose();
			rig.pose(rest, List.of());
			rig.pose(pet, List.of(new HorseGait.Layer(model ? HorseGait.PETTED : HorseGait.PET_P, 0.9f, 1f, HorseGait.MIX_NECK)));
			rig.pose(spook, List.of(new HorseGait.Layer(model ? HorseGait.SPOOK : HorseGait.SPOOK_P, 0.5f, 1f, HorseGait.MIX_NECK)));
			// the ear's tip relative to the head: forward is towards the nose (the bit)
			double fwdPet = earForward(h, rig, pet, ear), fwdRest = earForward(h, rig, rest, ear), fwdSpook = earForward(h, rig, spook, ear);
			assertTrue(fwdPet > fwdRest + 0.01, (model ? "Petted" : "~pet") + ": ears forward " + fwdRest + " -> " + fwdPet);
			assertTrue(fwdSpook < fwdRest - 0.01, (model ? "Spook" : "~spook") + ": ears back " + fwdRest + " -> " + fwdSpook);
			// scared: the head up
			assertTrue(rig.bit(spook)[0][1] > rig.bit(rest)[0][1], "the head up when scared");
		}
	}

	/** How far the top of the ears is towards the nose, in the horse's frame (+Z forward). */
	private static double earForward(BbModel h, HorseRig rig, BbModel.Pose pose, BbModel.Bone ear) {
		float[] m = rig.boneTransform(pose, ear);
		// the ears at rest (model local blocks): from the bottom of their extent to its top
		double[] b = HorseRig.bounds(h, h.newPose(), ear.name);
		double cx = (b[0] + b[3]) / 2, cz = (b[2] + b[5]) / 2;
		double[] tip = HorseRig.apply(m, new double[] {cx, b[4], cz});
		double[] base = HorseRig.apply(m, new double[] {cx, b[1], cz});
		return tip[2] - base[2];
	}

	@Test
	void itLooksLeftAndRight() {
		BbModel h = modsHorse();
		HorseRig rig = new HorseRig(h, 1.0, false);
		BbModel.Pose rest = h.newPose(), left = h.newPose(), right = h.newPose();
		rig.pose(rest, List.of());
		rig.pose(left, List.of(new HorseGait.Layer(HorseGait.LOOK, 60f, 1f, HorseGait.MIX_NECK)));
		rig.pose(right, List.of(new HorseGait.Layer(HorseGait.LOOK, -60f, 1f, HorseGait.MIX_NECK)));
		double r = mid(rig.bit(rest)), l = mid(rig.bit(left)), rr = mid(rig.bit(right));
		// the horse's frame: +X is its left
		assertTrue(l > r + 0.1, "looking left moves the muzzle left: " + r + " -> " + l);
		assertTrue(rr < r - 0.1, "looking right moves the muzzle right: " + r + " -> " + rr);
		// and the gait: a scare turns it towards the monster for a while
		HorseGait g = gait(h, true);
		g.care(HorseGait.CARE_SPOOK, 40);
		g.update(0.1, 0, 0.3);
		assertEquals(40, g.lookYaw(), 1e-9);
		assertTrue(g.layers().stream().anyMatch(x -> x.animation().equals(HorseGait.LOOK) && Math.abs(x.time() - 40) < 1e-3));
		g.lookAt(-20);
		assertEquals(-20, g.lookYaw(), 1e-9);
		for (int i = 0; i < 40; i++) {
			g.update(0.1, 0, 0.1);
		}
		assertEquals(0, g.lookYaw(), 1e-9, "it looks ahead again");
	}

	private static double mid(double[][] bit) {
		return (bit[0][0] + bit[1][0]) / 2;
	}

	@Test
	void theDriverPatsTheNeck() {
		assertTrue(CaravanDriverGesture.pet(-1).rest());
		assertTrue(CaravanDriverGesture.pet(CaravanDriverGesture.PET + 0.01).rest());
		double minPat = 0, maxLean = 0;
		int taps = 0;
		double prev = 0, prevD = 0;
		for (int i = 0; i <= 160; i++) {
			CaravanDriverGesture.Pose p = CaravanDriverGesture.pet(CaravanDriverGesture.PET * i / 160);
			assertEquals(CaravanDriverGesture.REST_ARMS, p.arms(), 1e-9, "the left hand keeps the reins");
			assertEquals(0, p.handUp(), 1e-9);
			assertEquals(0, p.handBack(), 1e-9);
			assertEquals(0, p.legs(), 1e-9);
			minPat = Math.min(minPat, p.pat());
			maxLean = Math.max(maxLean, p.lean());
			double d = p.pat() - prev;
			if (i > 1 && prevD < 0 && d > 0) {
				taps++;
			}
			prevD = d;
			prev = p.pat();
		}
		assertTrue(minPat < -0.3, "the right arm stretched forward " + minPat);
		assertTrue(maxLean > 0.15, "leaning forward " + maxLean);
		assertTrue(taps >= 3, "taps " + taps);
		assertTrue(new CaravanDriverGesture.Pose(CaravanDriverGesture.REST_ARMS, 0, 0, 0, 0, 0, 0, 0).rest());
		assertEquals(CaravanDriverGesture.Pose.REST, new CaravanDriverGesture.Pose(CaravanDriverGesture.REST_ARMS, 0, 0, 0, 0, 0, 0));
	}
}
