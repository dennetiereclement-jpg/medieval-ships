package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonParser;

import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureSignal;

/**
 * 1.51.0 (équipe Z) : les réactions des montures ({@link MontureRig#poseCues}) : avec l'état par défaut rien ne change (la
 * pose de l'allure, au bit près) ; chaque réaction, la frayeur, l'élan, la pente, le gué et la vie au repos bougent les os
 * qu'il faut, dans les bornes du contrat, pour les vingt montures et les modèles d'essai.
 */
public class MontureRigCuesTest {
	static final Path FICHES = Path.of("src/main/resources/data/medievalships/montures");
	static final Path MODELS = Path.of("src/main/resources/assets/medievalships/models/entity/montures");

	static List<MontureRigTest.Loaded> real() throws IOException {
		List<MontureRigTest.Loaded> out = new ArrayList<>();
		try (var files = Files.list(FICHES)) {
			for (Path p : files.sorted().toList()) {
				String id = p.getFileName().toString().replace(".json", "");
				MontureFiche f = MontureFiche.parse(id, Files.readString(p, StandardCharsets.UTF_8));
				out.add(MontureRigTest.load(f, JsonParser.parseString(Files.readString(MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8)).getAsJsonObject()));
			}
		}
		out.addAll(MontureRigTest.all());
		return out;
	}

	static void base(MontureRig.State s, double ratio, double t) {
		s.ratio = ratio;
		s.speed = 0.4 * ratio;
		s.phase = t * 0.9;
		s.distance = t * 0.4 * ratio * 20;
		s.time = t;
		s.seed = 5.7;
		s.engine = 0.4;
		s.gearPhase = t * 100;
	}

	@Test
	void parDefautRienNeChange() throws IOException {
		for (MontureRigTest.Loaded l : real()) {
			BbModel.Pose a = l.model().newPose(), b = l.model().newPose();
			for (double t = 0; t < 30; t += 1.3) {
				MontureRig.State s = new MontureRig.State();
				base(s, (t % 5) / 5, t);
				a.reset();
				l.rig().pose(a, s);
				// la même pose sans les réactions : les champs (Z) à leurs valeurs par défaut ne font rien
				b.reset();
				MontureRig.State s2 = new MontureRig.State();
				s2.copyFrom(s);
				l.rig().pose(b, s2);
				for (BbModel.Bone bone : l.model().bones) {
					for (int k = 0; k < 3; k++) {
						assertEquals(a.rot[bone.index][k], b.rot[bone.index][k], 0f, l.fiche().id() + " " + bone.name);
						assertEquals(a.pos[bone.index][k], b.pos[bone.index][k], 0f);
					}
				}
				// et poseCues seul, état par défaut : aucun os touché
				BbModel.Pose c = l.model().newPose();
				c.reset();
				MontureRig.State d = new MontureRig.State();
				d.time = t;
				l.rig().poseCues(c, d);
				for (BbModel.Bone bone : l.model().bones) {
					for (int k = 0; k < 3; k++) {
						assertEquals(0f, c.rot[bone.index][k], 0f, l.fiche().id() + " " + bone.name);
					}
				}
			}
		}
	}

	@Test
	void chaqueReactionResteDansLesBornes() throws IOException {
		int poses = 0;
		for (MontureRigTest.Loaded l : real()) {
			BbModel.Pose pose = l.model().newPose();
			MontureRig.State s = new MontureRig.State();
			for (MontureSignal sig : MontureSignal.values()) {
				for (double ratio : new double[] {0, 0.5, 1}) {
					for (double age = 0; age < 50; age += 3.7) {
						base(s, ratio, age * 0.05 + 3);
						s.cue = sig.ordinal();
						s.cueAge = age;
						s.cueTicks = sig.seconds * 20;
						s.cueLook = age < 20 ? -60 : Double.NaN;
						s.fear = age > 30 ? 1 : 0;
						s.fuite = ratio > 0.4 ? 1 : 0; // 1.54.8 (R13)
						s.elan = ratio;
						s.slope = ratio > 0.4 ? 0.6 : -0.6;
						s.ford = 1 - ratio;
						s.idle = true;
						s.rest = ratio == 0 ? age * 2 : 0;
						s.air = age > 40 ? 1 : 0;
						s.turn = 15;
						pose.reset();
						l.rig().pose(pose, s);
						poses++;
						check(l, pose);
					}
				}
			}
		}
		assertTrue(poses > 5000);
	}

	static void check(MontureRigTest.Loaded l, BbModel.Pose pose) {
		for (BbModel.Bone b : l.model().bones) {
			double lim = MontureRigTest.limit(b.name);
			for (int a = 0; a < 3; a++) {
				float r = pose.rot[b.index][a], p = pose.pos[b.index][a];
				assertFalse(Float.isNaN(r) || Float.isNaN(p), l.fiche().id() + " " + b.name);
				if (!Double.isNaN(lim)) {
					assertTrue(Math.abs(r) <= lim + 1e-3, l.fiche().id() + " : " + b.name + " axe " + a + " à " + r + "° (borne " + lim + ")");
				}
				assertTrue(Math.abs(p) <= 2.5, l.fiche().id() + " : " + b.name + " déplacé de " + p + " px");
			}
		}
	}

	private static float rot(MontureRigTest.Loaded l, BbModel.Pose p, String bone, int axis) {
		BbModel.Bone b = l.model().bonesByName.get(bone);
		return b == null ? Float.NaN : p.rot[b.index][axis];
	}

	@Test
	void seCabrerSecouerLaTeteMangerSomnoler() throws IOException {
		MontureRigTest.Loaded l = MontureRigTest.essai("_essai_animal");
		BbModel.Pose rest = l.model().newPose(), cue = l.model().newPose();
		MontureRig.State s = new MontureRig.State();
		base(s, 0, 4);
		rest.reset();
		l.rig().pose(rest, s);
		// la peur : elle se cabre (le corps se lève, les antérieurs se replient, les oreilles se couchent)
		s.cue = MontureSignal.PEUR.ordinal();
		s.cueTicks = MontureSignal.PEUR.seconds * 20;
		s.cueAge = s.cueTicks * 0.3;
		cue.reset();
		l.rig().pose(cue, s);
		assertTrue(rot(l, cue, "body", 0) > rot(l, rest, "body", 0) + 3, "le corps se lève");
		assertTrue(rot(l, cue, "leg_fl", 0) > 15, "l'antérieur se replie");
		assertEquals(0, rot(l, rest, "leg_fl", 0), 1e-6, "à l'arrêt, sans réaction, les pattes ne bougent pas");
		assertTrue(rot(l, cue, "ear_l", 0) < rot(l, rest, "ear_l", 0) - 10, "les oreilles se couchent");
		// le refus : la tête se secoue (son lacet change d'un instant à l'autre)
		s.cue = MontureSignal.REFUS.ordinal();
		s.cueTicks = MontureSignal.REFUS.seconds * 20;
		double min = 99, max = -99;
		for (double age = 1; age < s.cueTicks; age += 1) {
			s.cueAge = age;
			cue.reset();
			l.rig().pose(cue, s);
			min = Math.min(min, rot(l, cue, "head", 1));
			max = Math.max(max, rot(l, cue, "head", 1));
		}
		assertTrue(max - min > 15, "secoue la tête : " + min + ".." + max);
		// le repas : la tête basse
		s.cue = MontureSignal.MANGE.ordinal();
		s.cueTicks = MontureSignal.MANGE.seconds * 20;
		s.cueAge = s.cueTicks * 0.4;
		s.cueLook = Double.NaN;
		cue.reset();
		l.rig().pose(cue, s);
		assertTrue(rot(l, cue, "neck", 0) < rot(l, rest, "neck", 0) - 10, "tête basse pour manger");
		// longtemps au repos : elle somnole, tête basse
		s.cue = 0;
		s.idle = true;
		s.rest = 120;
		cue.reset();
		l.rig().pose(cue, s);
		assertTrue(rot(l, cue, "neck", 0) < rot(l, rest, "neck", 0) - 5, "somnole");
		// au repos : des gestes variés au fil des secondes
		int moved = 0;
		for (double r = 3; r < 60; r += 0.5) {
			s.rest = r;
			cue.reset();
			l.rig().pose(cue, s);
			if (Math.abs(rot(l, cue, "neck", 0) - rot(l, rest, "neck", 0)) > 3 || Math.abs(rot(l, cue, "neck", 1) - rot(l, rest, "neck", 1)) > 3
					|| Math.abs(rot(l, cue, "leg_fl", 0)) > 3) {
				moved++;
			}
		}
		assertTrue(moved > 10, "la vie au repos : " + moved);
	}

	/** 1.54.8 (R13) : la fuite, au galop : la tête haute, les oreilles couchées, la queue levée ; rien pour un véhicule. */
	@Test
	void enFuiteLaTeteHaute() throws IOException {
		MontureRigTest.Loaded l = MontureRigTest.essai("_essai_animal");
		BbModel.Pose calm = l.model().newPose(), flee = l.model().newPose();
		MontureRig.State s = new MontureRig.State();
		base(s, 1, 4);
		calm.reset();
		l.rig().pose(calm, s);
		s.fuite = 1;
		flee.reset();
		l.rig().pose(flee, s);
		assertTrue(rot(l, flee, "neck", 0) > rot(l, calm, "neck", 0) + 8, "la tête haute : " + rot(l, calm, "neck", 0) + " -> " + rot(l, flee, "neck", 0));
		assertTrue(rot(l, flee, "ear_l", 0) < rot(l, calm, "ear_l", 0) - 5, "les oreilles couchées : " + rot(l, calm, "ear_l", 0) + " -> " + rot(l, flee, "ear_l", 0));
		check(l, flee);
		MontureRig.State c = new MontureRig.State();
		c.copyFrom(s);
		assertEquals(1, c.fuite, 0, "copiée (les bêtes d'attelage copient l'état)");
		for (MontureRigTest.Loaded v : real()) {
			if (!v.fiche().sorte().vehicule()) {
				continue;
			}
			BbModel.Pose a = v.model().newPose(), b = v.model().newPose();
			MontureRig.State t = new MontureRig.State();
			base(t, 0.6, 3);
			a.reset();
			v.rig().pose(a, t);
			t.fuite = 1;
			b.reset();
			v.rig().pose(b, t);
			for (BbModel.Bone bone : v.model().bones) {
				for (int k = 0; k < 3; k++) {
					assertEquals(a.rot[bone.index][k], b.rot[bone.index][k], 0f, v.fiche().id() + " " + bone.name + " : un véhicule ne fuit pas");
				}
			}
		}
	}

	@Test
	void lesBetesDAttelageReagissentAussi() {
		MontureRig.State a = new MontureRig.State(), b = new MontureRig.State();
		a.cue = MontureSignal.EPERON.ordinal();
		a.cueAge = 3;
		a.fear = 0.5;
		a.idle = true;
		a.rest = 12;
		b.copyFrom(a);
		assertEquals(a.cue, b.cue);
		assertEquals(a.cueAge, b.cueAge, 0);
		assertEquals(a.fear, b.fear, 0);
		assertTrue(b.idle);
		assertEquals(12, b.rest, 0);
	}
}
