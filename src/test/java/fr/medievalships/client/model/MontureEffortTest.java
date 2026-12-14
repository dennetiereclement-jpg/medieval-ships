package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.LinkedHashMap;
import java.util.Map;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonParser;

import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;
import fr.medievalships.core.monture.MontureSignal;

/**
 * 1.54.0 (équipe R) : l'effort d'un animal attelé ({@link MontureEffort}) : il tire au démarrage, en montée et derrière un
 * véhicule lourd, puis se redresse à vitesse établie ; il retient au freinage et en descente ; rien en reculant ; sa foulée
 * raccourcie est celle dont la phase avance (les pieds ne glissent pas) ; le poids des véhicules lu sur leurs fiches et leurs
 * modèles ; la pose penchée, accroupie, tête basse (ou cabrée, tête haute), dans les bornes du contrat et sous la butée.
 */
public class MontureEffortTest {
	/** L'accélération de la charrette (3,2 blocs/s²), en blocs/tick². */
	static final double A_MAX = 3.2 / 400;
	static final String[] ATTELES = {"charrette_voyage", "diligence_imperiale", "chariot_marchand", "chariot_bache", "chariot_grue", "fourgon_blinde",
			"traineau_mecanique"};

	@Test
	void lesCibles() {
		double[] o = new double[2];
		for (double c : new double[] {0, 0.5, 1}) {
			// à vitesse établie, à plat : un peu d'effort derrière un lourd, pas de retenue
			MontureEffort.target(0.2, 0.6, 0, A_MAX, 0, c, o);
			assertEquals(MontureEffort.CRUISE * c, o[0], 1e-9);
			assertEquals(0, o[1], 1e-12);
			// le démarrage : l'accélération de la fiche, depuis l'arrêt
			MontureEffort.target(0.0, 0.0, A_MAX, A_MAX, 0, c, o);
			assertTrue(o[0] >= 0.45 - 1e-9, "il tire au démarrage (" + c + ") : " + o[0]);
			assertEquals(0, o[1], 1e-12);
			// la montée
			MontureEffort.target(0.2, 0.6, 0, A_MAX, 0.4, c, o);
			assertTrue(o[0] >= 0.45 + 0.55 * c - 1e-9, "il tire en montée : " + o[0]);
			MontureEffort.target(0.2, 0.6, 0, A_MAX, MontureEffort.GRADE_FROM - 0.01, c, o);
			assertEquals(MontureEffort.CRUISE * c, o[0], 1e-9, "une pente douce : rien de plus");
			// le freinage, la descente
			MontureEffort.target(0.2, 0.6, -A_MAX, A_MAX, 0, c, o);
			assertTrue(o[1] >= 0.5 - 1e-9, "il se cabre au freinage : " + o[1]);
			MontureEffort.target(0.2, 0.6, 0, A_MAX, -0.4, c, o);
			assertTrue(o[1] >= 0.4 - 1e-9, "il retient en descente : " + o[1]);
			// en reculant, à l'arrêt sur une pente : rien
			MontureEffort.target(-0.1, 0.4, A_MAX, A_MAX, 0.4, c, o);
			assertEquals(0, o[0] + o[1], 1e-12, "en reculant : rien");
			MontureEffort.target(0, 0, 0, A_MAX, 0.4, c, o);
			assertEquals(0, o[0] + o[1], 1e-12, "à l'arrêt sur une pente : rien");
		}
		// plus fort derrière un lourd, plus fort sur une pente plus raide ; toujours dans 0..1
		double last = -1;
		for (double c = 0; c <= 1; c += 0.1) {
			MontureEffort.target(0.0, 0.0, A_MAX, A_MAX, 0, c, o);
			assertTrue(o[0] >= last - 1e-12 && o[0] <= 1);
			last = o[0];
		}
		last = -1;
		for (double g = 0; g <= 2; g += 0.05) {
			MontureEffort.target(0.2, 0.6, 0, A_MAX, g, 0.5, o);
			assertTrue(o[0] >= last - 1e-12 && o[0] <= 1);
			last = o[0];
		}
		MontureEffort.target(Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN, Double.NaN, o);
		assertEquals(0, o[0] + o[1], 1e-12);
	}

	/** Un véhicule qui part de l'arrêt, accélère jusqu'à sa vitesse puis la garde, comme l'entité le voit à chaque tick. */
	static double[] demarre(double charge) {
		MontureEffort e = new MontureEffort();
		double speed = 0, accel = 0, top = 0.2, peak = 0, peakAt = -1;
		double[] out = new double[3];
		for (int t = 0; t < 200; t++) {
			double want = t >= 20 ? Math.min(top, speed + A_MAX) : 0;
			accel += ((want - speed) - accel) * 0.2;
			speed = want;
			e.tick(0.05, speed, speed / 0.225, accel, A_MAX, 0, charge);
			if (e.pull() > peak) {
				peak = e.pull();
				peakAt = t;
			}
		}
		out[0] = peak;
		out[1] = peakAt;
		out[2] = e.pull();
		return out;
	}

	@Test
	void ilSePencheAuDemarragePuisSeRedresse() {
		for (double c : new double[] {0.3, 0.75}) {
			double[] d = demarre(c);
			assertTrue(d[0] > 0.4, "il tire au démarrage (" + c + ") : " + d[0]);
			assertTrue(d[1] >= 20 && d[1] < 60, "au démarrage, pas après : tick " + d[1]);
			assertTrue(d[2] <= MontureEffort.CRUISE * c + 0.02, "à vitesse établie il se redresse (" + c + ") : " + d[2]);
		}
		assertTrue(demarre(0.75)[0] > demarre(0.3)[0], "plus derrière un lourd");
		// il se redresse lentement (pas d'à-coup) : d'un tick à l'autre, l'effort ne bouge que d'une petite part
		MontureEffort e = new MontureEffort();
		double prev = 0;
		for (int t = 0; t < 100; t++) {
			e.tick(0.05, t < 30 ? 0 : 0.15, t < 30 ? 0 : 0.6, t >= 30 && t < 40 ? A_MAX : 0, A_MAX, 0, 0.5);
			assertTrue(Math.abs(e.pull() - prev) <= 0.25, "un à-coup au tick " + t);
			assertEquals(e.pull(), e.pull(1), 1e-12);
			assertEquals(prev, e.pull(0), 1e-12);
			prev = e.pull();
		}
	}

	@Test
	void enMonteeIlTireEnDescenteIlRetientAuFreinageIlSeCabre() {
		MontureEffort up = new MontureEffort(), down = new MontureEffort(), brake = new MontureEffort();
		double speed = 0.2;
		for (int t = 0; t < 60; t++) {
			up.tick(0.05, 0.15, 0.6, 0, A_MAX, 0.35, 0.5);
			down.tick(0.05, 0.15, 0.6, 0, A_MAX, -0.35, 0.5);
			speed = Math.max(0.01, speed - A_MAX);
			brake.tick(0.05, speed, speed / 0.225, -A_MAX, A_MAX, 0, 0.5);
			if (t == 9) {
				assertTrue(brake.hold() > 0.4, "il se cabre dès le freinage : " + brake.hold());
			}
		}
		assertTrue(up.pull() > 0.55 && up.hold() == 0, "en montée il tire : " + up.pull());
		assertTrue(down.hold() > 0.35 && down.pull() < 0.1, "en descente il retient : " + down.hold() + " / " + down.pull());
		up.reset();
		assertEquals(0, up.pull() + up.hold() + up.pull(0.5), 1e-12);
	}

	@Test
	void laFouleeRaccourcieEstCelleDontLaPhaseAvance() {
		assertEquals(1, MontureEffort.strideScale(0, 0), 1e-12);
		assertEquals(1 - MontureEffort.STRIDE_PULL, MontureEffort.strideScale(1, 0), 1e-12);
		assertTrue(MontureEffort.strideScale(1, 1) >= MontureEffort.STRIDE_MIN - 1e-12);
		assertTrue(MontureEffort.strideScale(Double.NaN, 5) >= MontureEffort.STRIDE_MIN);
		double last = 2;
		for (double p = 0; p <= 1; p += 0.1) {
			double k = MontureEffort.strideScale(p, 0);
			assertTrue(k <= last + 1e-12);
			last = k;
		}
		// l'entité avance la phase de tickStep / k, le rendu donne la foulée × k : la même cadence (les pieds posés ne glissent pas)
		for (double stride : new double[] {0.6, 1.2, 2.4}) {
			double k = MontureEffort.strideScale(0.8, 0.3);
			assertEquals(MontureAllure.phaseStep(0.15, 1.5, stride, 0.7) / k, MontureAllure.phaseStep(0.15, 1.5, stride * k, 0.7), 1e-12);
		}
	}

	@Test
	void lePoidsDesVehicules() throws IOException {
		Map<String, Double> c = new LinkedHashMap<>();
		for (String id : ATTELES) {
			MontureFiche f = fiche(id);
			MontureFiche a = fiche(f.attelage().animal());
			double k = MontureEffort.charge(f, info(f), a, info(a));
			assertTrue(k >= 0 && k <= 1, id + " : " + k);
			c.put(id, k);
		}
		double light = c.get("charrette_voyage");
		for (Map.Entry<String, Double> e : c.entrySet()) {
			if (!e.getKey().equals("charrette_voyage")) {
				assertTrue(e.getValue() > light, "la charrette est la plus légère : " + c);
			}
		}
		for (String heavy : new String[] {"fourgon_blinde", "chariot_bache", "chariot_grue"}) {
			assertTrue(c.get(heavy) > 0.6 && c.get(heavy) > c.get("traineau_mecanique"), heavy + " est lourd : " + c);
		}
		assertEquals(0.5, MontureEffort.charge(null, null, null, null), 1e-12);
	}

	static MontureFiche fiche(String id) throws IOException {
		return MontureFiche.parse(id, Files.readString(MontureAllureTest.FICHES.resolve(id + ".json"), StandardCharsets.UTF_8));
	}

	static MontureModelInfo info(MontureFiche f) throws IOException {
		return MontureModelInfo.of(JsonParser.parseString(Files.readString(MontureAllureTest.MODELS.resolve(f.id() + ".bbmodel"), StandardCharsets.UTF_8))
				.getAsJsonObject(), f.echelle());
	}

	/**
	 * La pose : chaque bête d'attelage qui tire se penche en avant, s'accroupit et baisse le cou ; qui retient se cabre un peu
	 * et relève le cou ; tout dans les bornes du contrat ; et la tête, même basse en mangeant, reste au-dessus du sol (la butée).
	 */
	@Test
	void laPoseDeLEffort() throws IOException {
		for (String id : new String[] {"cheval_mecanique", "chameau_vapeur", "ours_mecanique", "sanglier_mecanique", "triceratops_mecanique", "loup_vapeur"}) {
			MontureAllureTest.Bete b = MontureAllureTest.bete(id);
			BbModel m = b.model();
			BbModel.Bone body = m.bonesByName.get("body"), neck = m.bonesByName.get("neck");
			assertNotNull(body, id);
			assertNotNull(neck, id);
			// tirer : sur toute la foulée, le moins penché, le moins accroupi, le cou le moins baissé
			double worstLean = -Double.MAX_VALUE, worstCrouch = -Double.MAX_VALUE, worstNeckDown = -Double.MAX_VALUE;
			for (double phase = 0; phase < 1; phase += 0.125) {
				float[] base = pose(b, phase, 0, 0), pull = pose(b, phase, 1, 0);
				worstLean = Math.max(worstLean, pull[0] - base[0]);
				worstCrouch = Math.max(worstCrouch, pull[1] - base[1]);
				worstNeckDown = Math.max(worstNeckDown, pull[2] - base[2]);
			}
			assertTrue(worstLean < -2.5, id + " : qui tire se penche en avant (" + worstLean + "°)");
			assertTrue(worstCrouch < -0.3, id + " : qui tire s'accroupit (" + worstCrouch + " px)");
			assertTrue(worstNeckDown < -6, id + " : qui tire baisse le cou (" + worstNeckDown + "°)");
			// retenir : cabré (le corps relevé devant) et le cou haut
			double rear = Double.MAX_VALUE, up = Double.MAX_VALUE;
			for (double phase = 0; phase < 1; phase += 0.125) {
				float[] base = pose(b, phase, 0, 0), hold = pose(b, phase, 0, 1);
				rear = Math.min(rear, hold[0] - base[0]);
				up = Math.min(up, hold[2] - base[2]);
			}
			assertTrue(rear > 1.5, id + " : qui retient se cabre (" + rear + "°)");
			assertTrue(up > 3, id + " : qui retient relève le cou (" + up + "°)");
			// en mangeant en plein effort, la tête reste au-dessus du sol
			BbModel.Bone top = neck;
			assertNotNull(body);
			for (double u = 0.1; u < 1; u += 0.1) {
				BbModel.Pose p = m.newPose();
				MontureRig.State s = state(b, 0.3, 1, 0);
				s.cue = MontureSignal.MANGE.ordinal();
				s.cueTicks = 60;
				s.cueAge = u * 60;
				b.rig().pose(p, s);
				double low = MontureRouesTest.lowest(m, top, p);
				assertTrue(low >= 0.05, id + " : la tête à " + low + " px sous le sol en tirant");
			}
		}
	}

	static MontureRig.State state(MontureAllureTest.Bete b, double phase, double pull, double hold) {
		MontureRig.State s = new MontureRig.State();
		s.walkRatio = b.walk();
		s.ratio = 0.3;
		s.speed = 0.3 * b.fiche().vitesse().course() / 20;
		s.stride = b.stride(0.3) * MontureEffort.strideScale(pull, hold);
		s.phase = phase;
		s.time = 3 + phase;
		s.seed = 1.7;
		s.pull = pull;
		s.hold = hold;
		return s;
	}

	/** {tangage du corps, hauteur du corps, cou} de cette pose ; chaque os dans les bornes du contrat. */
	static float[] pose(MontureAllureTest.Bete b, double phase, double pull, double hold) {
		BbModel m = b.model();
		BbModel.Pose p = m.newPose();
		b.rig().pose(p, state(b, phase, pull, hold));
		BbModel.Bone body = m.bonesByName.get("body"), neck = m.bonesByName.get("neck");
		for (BbModel.Bone x : m.bones) {
			String nm = x.name.toLowerCase(java.util.Locale.ROOT);
			double lim = nm.equals("body") ? MontureRig.BODY_MAX : nm.equals("neck") || nm.equals("head") ? MontureRig.HEAD_MAX
					: nm.startsWith("leg_") && !nm.endsWith("_low") ? MontureRig.LEG_MAX : 180;
			for (int a = 0; a < 3; a++) {
				assertTrue(Math.abs(p.rot[x.index][a]) <= lim + 1e-3, b.fiche().id() + " " + x.name + " " + p.rot[x.index][a]);
				assertTrue(Math.abs(p.pos[x.index][a]) <= 2.5 + 1e-3, b.fiche().id() + " " + x.name + " déplacé de " + p.pos[x.index][a]);
			}
		}
		return new float[] {p.rot[body.index][0], p.pos[body.index][1], p.rot[neck.index][0]};
	}
}
