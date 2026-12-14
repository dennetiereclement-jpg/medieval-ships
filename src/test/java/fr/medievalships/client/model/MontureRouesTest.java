package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.function.DoubleBinaryOperator;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;
import fr.medievalships.core.monture.MontureSignal;

/**
 * 1.53.0 (équipe R) : les véhicules sur le vrai sol ({@link MontureRoues}) : chacun lit ses appuis sur son modèle (roues,
 * patins, l'attelage d'une charrette) ; sans mesure, et sur un sol plat mesuré, la pose d'avant ; dans une pente le châssis
 * prend la pente ; sur une marche, une dalle, un escalier, aucune roue n'entre dans le sol ni ne flotte longtemps, au même
 * mouvement à 30 et à 120 images par seconde ; de côté, le châssis roule du bon côté ; les roues tournent du chemin de leur
 * point de contact (l'extérieure d'un virage plus que l'intérieure) et les roues avant braquent selon le vrai virage ; les
 * brancards vont chercher le poitrail des animaux. Aussi : la butée des réactions qui baissent la tête (aucune pièce de la
 * tête ni du cou sous le sol).
 */
public class MontureRouesTest {
	static final Path FICHES = Path.of("src/main/resources/data/medievalships/montures");
	static final Path MODELS = Path.of("src/main/resources/assets/medievalships/models/entity/montures");
	static final String[] VEHICULES = {"chariot_marchand", "diligence_imperiale", "fourgon_blinde", "charrette_voyage", "chariot_voile", "chariot_bache",
			"moto_vapeur", "traineau_mecanique", "locomobile", "chariot_grue"};

	static final DoubleBinaryOperator PLAT = (x, z) -> 0;
	static final DoubleBinaryOperator PENTE = (x, z) -> Math.max(0, (z - 4) * 0.3);
	static final DoubleBinaryOperator MARCHE = (x, z) -> z > 4 ? 1.0 : 0;
	static final DoubleBinaryOperator DALLE = (x, z) -> z > 4 && z < 7 ? 0.5 : 0;
	/** Une dalle sous la gauche du véhicule (x > 0). */
	static final DoubleBinaryOperator COTE = (x, z) -> x > 0 && z > 4 ? 0.5 : 0;
	static final DoubleBinaryOperator ESCALIER = (x, z) -> z < 4 ? 0 : Math.min(3.0, 0.5 * (1 + Math.floor((z - 4) / 0.5)));

	record V(MontureFiche fiche, MontureModelInfo info, BbModel model, MontureRig rig) {
		MontureRoues roues() {
			return rig.roues();
		}
	}

	static V vehicule(String id) throws IOException {
		MontureFiche f = MontureFiche.parse(id, Files.readString(FICHES.resolve(id + ".json"), StandardCharsets.UTF_8));
		JsonObject json = JsonParser.parseString(Files.readString(MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8)).getAsJsonObject();
		MontureModelInfo info = MontureModelInfo.of(json, f.echelle());
		MontureRig.prepare(json);
		BbModel m = new BbModel(json, null, null);
		return new V(f, info, m, new MontureRig(m, f, b -> info.wheelRadius(b, 0.4)));
	}

	/** Ce qu'une course a donné : roues dans le sol, roues en l'air (toutes à la fois), tangage, roulis, caisse, la série. */
	record Bilan(double pen, double flo, double maxPitch, double minRoll, double maxRoll, double maxBodyPitch, double maxBodyY, List<double[]> serie) {
	}

	/**
	 * Un véhicule roule tout droit à {@code speed} (blocs par tick) sur {@code sol}, {@code fps} images par seconde : sa
	 * hauteur suit le plus haut sol sous sa boîte (montée d'un demi-bloc par tick, chute avec la gravité, comme l'entité), le
	 * sol est mesuré sous ses appuis comme le rendu le mesure, chaque pose reste dans le contrat des os.
	 */
	static Bilan run(V v, DoubleBinaryOperator sol, double fps, double speed, double lift, double seconds) {
		MontureRoues ro = v.roues();
		MontureRig.State s = new MontureRig.State();
		s.seed = 2.1;
		BbModel.Pose pose = v.model().newPose();
		double dt = 1 / fps, t = 0, dist = -3, y = 0, vy = 0, prev = 0, ticks = 0;
		double[] tp = new double[5], sh = new double[3];
		double maxPen = 0, maxFloat = 0, maxPitch = 0, minRoll = 0, maxRoll = 0, maxBody = 0, maxBodyY = 0;
		double back = v.info().bounds()[2], front = v.info().bounds()[5];
		List<double[]> serie = new ArrayList<>();
		for (int k = 0; k < (int) Math.round(seconds * fps); k++) {
			t = (k + 1) * dt;
			dist += speed * dt * 20;
			ticks += dt * 20;
			while (ticks >= 1 - 1e-9) {
				ticks -= 1;
				double top = -99;
				for (double px = -0.5; px <= 0.5; px += 0.5) {
					for (double pz = back + 0.15; pz <= front - 0.15 + 1e-9; pz += (front - back - 0.3) / 2) {
						top = Math.max(top, sol.applyAsDouble(px, dist + pz));
					}
				}
				prev = y;
				if (top >= y - 1e-3 && vy <= 0) {
					y = Math.min(top, y + 0.5);
					vy = 0;
				} else {
					vy = Math.max(vy - 0.08, -1.5);
					y = Math.max(top, y + vy);
					if (y <= top) {
						vy = 0;
					}
				}
			}
			double baseY = prev + (y - prev) * Math.max(0, ticks), d0 = dist;
			s.terrain = true;
			s.baseY = baseY;
			s.time = t;
			s.distance = dist;
			s.speed = speed;
			s.ratio = 0.4;
			s.yaw = 0;
			s.hitchLift = lift;
			ro.measure(s.caisse, s, (gx, gz) -> {
				double g = sol.applyAsDouble(gx, d0 + gz);
				return g >= baseY - MontureRoues.GROUND_DOWN && g <= baseY + MontureRoues.GROUND_UP ? g : Double.NaN;
			});
			v.rig().advance(s);
			pose.reset();
			v.rig().pose(pose, s);
			check(v, pose);
			if (!ro.terrainPose(s.caisse, baseY, tp)) {
				java.util.Arrays.fill(tp, 0);
			}
			// chaque roue : son cercle contre le sol ; chaque bout de patin : son point
			double pen = -1e9, flo = 1e9;
			for (int i = 0; i < ro.n; i++) {
				if (ro.isHitch(i)) {
					continue;
				}
				double ri = ro.r[i];
				MontureAllure.terrainShift(tp, ro.x[i], ri, ro.z[i], sh);
				double wy = baseY + ri + sh[1] - s.caisse.drop[i], wz = dist + ro.z[i] + sh[2];
				if (ri <= 0) {
					double g = sol.applyAsDouble(ro.x[i], wz);
					pen = Math.max(pen, (g - wy) * 16);
					flo = Math.min(flo, (wy - g) * 16);
					continue;
				}
				for (int q = -20; q <= 20; q++) {
					double u = q / 20.0 * ri;
					double bottom = wy - Math.sqrt(ri * ri - u * u);
					double g = sol.applyAsDouble(ro.x[i], wz + u);
					pen = Math.max(pen, (g - bottom) * 16);
					flo = Math.min(flo, (bottom - g) * 16);
				}
			}
			if (t > 0.5) {
				maxPen = Math.max(maxPen, pen);
				maxFloat = Math.max(maxFloat, flo);
			}
			maxPitch = Math.max(maxPitch, Math.abs(tp[0]));
			minRoll = Math.min(minRoll, tp[1]);
			maxRoll = Math.max(maxRoll, tp[1]);
			maxBody = Math.max(maxBody, Math.abs(s.caisse.bodyPitch()));
			maxBodyY = Math.max(maxBodyY, Math.abs(s.caisse.bodyY()));
			serie.add(new double[] {t, tp[0], tp[1], s.caisse.bodyPitch(), tp[4]});
		}
		return new Bilan(maxPen, maxFloat, maxPitch, minRoll, maxRoll, maxBody, maxBodyY, serie);
	}

	/** Le contrat des os (comme {@link MontureRigTest}) : bornes de rotation, déplacement de 2,5 px au plus, rien de NaN. */
	static void check(V v, BbModel.Pose pose) {
		for (BbModel.Bone b : v.model().bones) {
			double lim = MontureRigTest.limit(b.name);
			for (int a = 0; a < 3; a++) {
				float r = pose.rot[b.index][a], p = pose.pos[b.index][a];
				assertFalse(Float.isNaN(r) || Float.isNaN(p), v.fiche().id() + " " + b.name);
				if (!Double.isNaN(lim)) {
					assertTrue(Math.abs(r) <= lim + 1e-3, v.fiche().id() + " : " + b.name + " axe " + a + " à " + r + "° (borne " + lim + ")");
				}
				assertTrue(Math.abs(p) <= 2.5, v.fiche().id() + " : " + b.name + " déplacé de " + p + " px");
			}
		}
	}

	@Test
	void chaqueVehiculeLitSesAppuisSurSonModele() throws IOException {
		for (String id : VEHICULES) {
			V v = vehicule(id);
			MontureRoues ro = v.roues();
			assertNotNull(ro, id + " : des appuis");
			assertTrue(ro.supports() >= 2, id + " : " + ro.supports() + " appuis");
		}
		MontureRoues charrette = vehicule("charrette_voyage").roues();
		assertTrue(charrette.hitch >= 0, "la charrette (un essieu) : son attelage porte l'avant");
		assertTrue(charrette.pitchFree);
		assertTrue(vehicule("moto_vapeur").roues().inline, "la moto : roues en ligne");
		assertFalse(vehicule("moto_vapeur").roues().bodySpring, "la moto : sa roue arrière est portée par la caisse");
		MontureRoues traineau = vehicule("traineau_mecanique").roues();
		assertEquals(4, traineau.supports(), "le traîneau : les deux bouts de ses deux patins");
		for (int i = 0; i < traineau.supports(); i++) {
			assertTrue(traineau.skidOf[i] >= 0);
		}
		MontureRoues chariot = vehicule("chariot_marchand").roues();
		assertEquals(4, chariot.supports());
		assertEquals(-1, chariot.hitch, "deux essieux : l'attelage ne porte rien");
	}

	/** Sans mesure, la pose d'avant ; sur un sol plat mesuré, tout droit, la même pose (les roues au même angle). */
	@Test
	void sansMesureEtAPlatRienNeChange() throws IOException {
		for (String id : VEHICULES) {
			V v = vehicule(id);
			V ref = vehicule(id);
			MontureRig.State s = new MontureRig.State(), r = new MontureRig.State();
			BbModel.Pose pose = v.model().newPose(), old = ref.model().newPose();
			double dist = 0;
			for (int k = 0; k < 240; k++) {
				double t = k / 60.0;
				dist += 0.2 / 3;
				for (MontureRig.State st : new MontureRig.State[] {s, r}) {
					st.time = t;
					st.distance = dist;
					st.speed = 0.2;
					st.ratio = 0.5;
					st.seed = 1.3;
					st.yaw = 0;
					st.baseY = 64;
					st.hitchLift = 0;
				}
				s.terrain = k < 120 || k > 180; // la mesure s'éteint un moment : la pose d'avant aussi
				if (s.terrain) {
					v.roues().measure(s.caisse, s, (x, z) -> 64);
				}
				v.rig().advance(s);
				ref.rig().advance(r);
				pose.reset();
				old.reset();
				v.rig().pose(pose, s);
				ref.rig().pose(old, r);
				assertFalse(v.roues().terrainPose(s.caisse, 64, new double[5]), id + " : à plat, rien à poser");
				for (BbModel.Bone b : v.model().bones) {
					for (int a = 0; a < 3; a++) {
						double d = pose.rot[b.index][a] - old.rot[b.index][a];
						if (b.name.startsWith("wheel_")) {
							d = MontureAllure.wrap(Math.toRadians(d));
							d = Math.toDegrees(d);
						}
						assertEquals(0, d, 0.05, id + " " + b.name + " rot " + a + " image " + k);
						assertEquals(old.pos[b.index][a], pose.pos[b.index][a], 1e-4, id + " " + b.name + " pos " + a + " image " + k);
					}
				}
			}
		}
	}

	@Test
	void dansUnePenteLeChassisPrendLaPente() throws IOException {
		double want = Math.toDegrees(Math.atan(0.3));
		for (String id : VEHICULES) {
			V v = vehicule(id);
			Bilan b = run(v, PENTE, 60, 0.15, Double.NaN, 9);
			double[] last = b.serie().get(b.serie().size() - 1);
			assertEquals(want, last[1], 1.2, id + " : tangage dans une pente de 30 %");
			assertTrue(b.pen() < 0.6, id + " : roue dans la pente de " + b.pen() + " px");
			assertTrue(b.flo() < 1.0, id + " : toutes les roues en l'air de " + b.flo() + " px");
		}
	}

	/** Une marche d'un bloc, une dalle, trois marches d'escalier : aucune roue n'entre dans le sol (moins d'un quart de bloc). */
	@Test
	void surLeReliefAucuneRoueNEntreDansLeSol() throws IOException {
		for (String id : VEHICULES) {
			V v = vehicule(id);
			for (DoubleBinaryOperator sol : new DoubleBinaryOperator[] {MARCHE, DALLE, ESCALIER}) {
				String nom = sol == MARCHE ? "marche" : sol == DALLE ? "dalle" : "escalier";
				for (double fps : new double[] {30, 144}) {
					Bilan b = run(v, sol, fps, 0.15, Double.NaN, 12);
					assertTrue(b.pen() < 3.5, id + " " + nom + " " + fps + " ips : roue dans le sol de " + b.pen() + " px");
					// toutes les roues à la fois en l'air : seulement le petit saut d'approche d'une roue qui monte sur la marche
					boolean unEssieu = v.roues().hitch >= 0;
					if (!unEssieu && v.roues().skidOf[0] < 0) {
						assertTrue(b.flo() < 2.5, id + " " + nom + " " + fps + " ips : toutes les roues en l'air de " + b.flo() + " px");
					}
					assertTrue(b.maxBodyPitch() <= MontureRoues.BODY_PITCH + 1e-9);
				}
			}
			Bilan plat = run(v, PLAT, 60, 0.15, Double.NaN, 4);
			assertTrue(plat.pen() < 0.05 && plat.flo() < 0.05, id + " : à plat, les roues sur le sol (" + plat.pen() + ", " + plat.flo() + ")");
			assertEquals(0, plat.maxPitch(), 1e-6);
		}
	}

	/**
	 * Le même mouvement à 30 et à 120 images par seconde : sur une marche, le tangage du châssis et celui de la caisse à 30
	 * images par seconde sont, à chaque instant, ceux de la course à 120 à une image près (1/30 s : le sol n'est vu qu'aux
	 * images), et la caisse revient au même repos.
	 */
	@Test
	void leMemeMouvementA30EtA120ImagesParSeconde() throws IOException {
		for (String id : new String[] {"chariot_marchand", "charrette_voyage", "moto_vapeur", "traineau_mecanique", "locomobile"}) {
			V a = vehicule(id), c = vehicule(id);
			Bilan lent = run(a, MARCHE, 30, 0.15, Double.NaN, 8), vite = run(c, MARCHE, 120, 0.15, Double.NaN, 8);
			double worstP = 0, worstB = 0, peak = 0;
			for (int i = 1; i + 1 < lent.serie().size(); i++) {
				double[] p = lent.serie().get(i);
				assertEquals(p[0], vite.serie().get(i * 4 + 3)[0], 1e-9);
				double loP = 1e9, hiP = -1e9, loB = 1e9, hiB = -1e9;
				for (int j = (i - 1) * 4 + 3; j <= (i + 1) * 4 + 3; j++) {
					double[] q = vite.serie().get(j);
					loP = Math.min(loP, q[1]);
					hiP = Math.max(hiP, q[1]);
					loB = Math.min(loB, q[3]);
					hiB = Math.max(hiB, q[3]);
				}
				worstP = Math.max(worstP, Math.max(loP - p[1], p[1] - hiP));
				worstB = Math.max(worstB, Math.max(loB - p[3], p[3] - hiB));
				peak = Math.max(peak, Math.abs(p[1]));
			}
			assertTrue(peak > 2, id + " : la marche fait tanguer (" + peak + "°)");
			assertTrue(worstP < 1.0, id + " : tangage à 30 et 120 ips, hors d'une image de " + worstP + "°");
			assertTrue(worstB < 0.5, id + " : caisse à 30 et 120 ips, hors d'une image de " + worstB + "°");
			double[] endL = lent.serie().get(lent.serie().size() - 1), endV = vite.serie().get(vite.serie().size() - 1);
			assertEquals(endV[3], endL[3], 0.05, id + " : la caisse au repos");
		}
	}

	/** Une dalle sous la gauche : le châssis roule (le côté gauche monte : roulis négatif) ; la moto, en ligne, ne roule pas. */
	@Test
	void deCoteLeChassisRouleDuBonCote() throws IOException {
		for (String id : VEHICULES) {
			V v = vehicule(id);
			Bilan b = run(v, COTE, 60, 0.15, Double.NaN, 10);
			assertTrue(b.maxRoll() < 0.5, id + " : roulis du mauvais côté " + b.maxRoll());
			if (v.roues().inline) {
				assertEquals(0, b.minRoll(), 1e-9, id);
			} else {
				assertTrue(b.minRoll() < -4, id + " : roulis " + b.minRoll());
				assertTrue(b.pen() < 1.6, id + " : roue dans la dalle de " + b.pen() + " px");
			}
		}
	}

	/** La charrette (un essieu) prend le poitrail de son animal : il monte, l'avant monte ; les brancards suivent. */
	@Test
	void laCharretteEtLesBrancardsSuiventLePoitrail() throws IOException {
		V v = vehicule("charrette_voyage");
		MontureRoues ro = v.roues();
		double arm = ro.z[ro.hitch] - ro.z[0];
		for (double lift : new double[] {0.4, -0.3}) {
			Bilan b = run(v, PLAT, 60, 0.1, lift, 3);
			double[] last = b.serie().get(b.serie().size() - 1);
			double want = Math.toDegrees(Math.atan(lift / arm));
			assertEquals(want, last[1], 0.6, "charrette : tangage pour un poitrail monté de " + lift);
		}
		// un chariot à deux essieux reste à plat ; son timon va chercher le poitrail
		for (double lift : new double[] {0.35, -0.35}) {
			V w = vehicule("chariot_marchand");
			run(w, PLAT, 60, 0.1, lift, 2);
			MontureRig.State s = new MontureRig.State();
			BbModel.Pose pose = w.model().newPose();
			for (int k = 0; k < 60; k++) {
				s.terrain = true;
				s.baseY = 64;
				s.time = k / 60.0;
				s.distance = k * 0.02;
				s.speed = 0.1;
				s.hitchLift = lift;
				s.yaw = 0;
				w.roues().measure(s.caisse, s, (x, z) -> 64);
				w.rig().advance(s);
			}
			pose.reset();
			w.rig().pose(pose, s);
			BbModel.Bone shaft = w.model().bonesByName.get("shaft");
			assertNotNull(shaft);
			double rot = pose.rot[shaft.index][0];
			assertTrue(Math.signum(rot) == Math.signum(lift) && Math.abs(rot) > 3, "chariot : timon à " + rot + "° pour un poitrail monté de " + lift);
			assertTrue(Math.abs(rot) <= 19.5 + 1e-3);
		}
	}

	/**
	 * Les roues tournent du chemin de leur point de contact : tout droit, l'angle est la distance sur le rayon ; dans un
	 * virage à droite (le cap augmente), les roues gauches (extérieures) tournent plus que les droites, chaque roue arrière
	 * exactement de son arc ; les roues avant braquent à droite (rot y négative), l'intérieure plus que l'extérieure.
	 */
	@Test
	void lesRouesTournentDuCheminEtBraquentSelonLeVirage() throws IOException {
		V v = vehicule("chariot_marchand");
		MontureRoues ro = v.roues();
		MontureRig.State s = new MontureRig.State();
		BbModel.Pose pose = v.model().newPose();
		int nw = ro.wheelRadius.length;
		double[] total = new double[nw], last = new double[nw];
		double speed = 0.15, turnDeg = 3.0; // degrés par tick, à droite
		double dist = 0, yaw = 0;
		int frames = 600;
		for (int k = 0; k <= frames; k++) {
			s.terrain = true;
			s.baseY = 64;
			s.time = k / 60.0;
			s.distance = dist;
			s.speed = speed;
			s.turn = turnDeg;
			s.steer = 1;
			s.yaw = yaw;
			ro.measure(s.caisse, s, (x, z) -> 64);
			v.rig().advance(s);
			for (int w = 0; w < nw; w++) {
				double a = s.caisse.spin(w);
				if (k > 0) {
					total[w] += Math.toDegrees(MontureAllure.wrap(Math.toRadians(a - last[w])));
				}
				last[w] = a;
			}
			dist += speed / 3;
			yaw += turnDeg / 3;
		}
		double psi = Math.toRadians(turnDeg / 3 * frames), radius = speed / Math.toRadians(turnDeg); // le cercle du centre
		pose.reset();
		v.rig().pose(pose, s);
		List<String> names = new ArrayList<>();
		for (BbModel.Bone b : v.model().bones) {
			if (b.name.startsWith("wheel_")) {
				names.add(b.name);
			}
		}
		assertEquals(nw, names.size());
		for (int w = 0; w < nw; w++) {
			int si = ro.wheelSupport[w];
			double arc = (radius + ro.x[si]) * psi;
			String n = names.get(w);
			if (ro.wheelSteer[w] < 0) {
				assertEquals(-arc / ro.wheelRadius[w], Math.toRadians(total[w]), 0.01 * Math.abs(arc / ro.wheelRadius[w]), n + " : l'arc de sa roue");
			}
		}
		assertTrue(-total[names.indexOf("wheel_bl")] > -total[names.indexOf("wheel_br")] * 1.05, "à droite : la roue gauche (extérieure) tourne plus");
		double fl = pose.rot[v.model().bonesByName.get("steer_fl").index][1], fr = pose.rot[v.model().bonesByName.get("steer_fr").index][1];
		assertTrue(fl < -3 && fr < -3, "à droite : les roues avant braquent à droite (" + fl + ", " + fr + ")");
		assertTrue(fr < fl, "la roue intérieure (droite) braque plus (" + fl + ", " + fr + ")");
		// tout droit : l'angle de chaque roue est la distance sur son rayon
		MontureRig.State d = new MontureRig.State();
		for (int k = 0; k <= 300; k++) {
			d.terrain = true;
			d.baseY = 64;
			d.time = k / 60.0;
			d.distance = k * 0.05;
			d.speed = 0.15;
			d.yaw = 0;
			ro.measure(d.caisse, d, (x, z) -> 64);
			v.rig().advance(d);
		}
		for (int w = 0; w < nw; w++) {
			double want = -Math.toDegrees(300 * 0.05 / ro.wheelRadius[w]);
			assertEquals(0, Math.toDegrees(MontureAllure.wrap(Math.toRadians(d.caisse.spin(w) - want))), 0.05, names.get(w) + " tout droit");
		}
	}

	/** Une roue qui descend d'une marche : la caisse rebondit un peu, puis revient (le ressort amorti). */
	@Test
	void laCaisseRebonditUnPeuSurUneMarche() throws IOException {
		V v = vehicule("chariot_marchand");
		Bilan b = run(v, DALLE, 60, 0.15, Double.NaN, 12);
		assertTrue(b.maxBodyPitch() > 0.3, "la caisse bouge sur la dalle (" + b.maxBodyPitch() + "°)");
		double[] end = b.serie().get(b.serie().size() - 1);
		assertEquals(0, end[3], 0.05, "puis revient");
		assertTrue(b.maxBodyY() <= MontureRoues.BODY_Y + 1e-9);
	}

	// ------------------------------------------------------------------ la butée de la tête

	/**
	 * Les réactions qui baissent la tête (manger, flairer, somnoler, et chacune des réactions de Z) : aucun sommet de la tête ni
	 * du cou ne passe sous le sol (y = 0, où sont les pieds) ; avant 1.53, le smilodon y mettait ses sabres.
	 */
	@Test
	void aucunePieceDeLaTeteSousLeSol() throws IOException {
		for (String id : MontureAllureTest.ANIMAUX) {
			MontureAllureTest.Bete b = MontureAllureTest.bete(id);
			BbModel m = b.model();
			BbModel.Bone top = m.bonesByName.get("neck") != null ? m.bonesByName.get("neck") : m.bonesByName.get("head");
			assertNotNull(top, id);
			BbModel.Pose pose = m.newPose();
			MontureRig.State s = new MontureRig.State();
			s.walkRatio = b.walk();
			double worst = Double.MAX_VALUE;
			String where = "";
			for (int kind = 0; kind < 2 + MontureSignal.values().length; kind++) {
				for (double u = 0; u < 1; u += 0.02) {
					int cue = kind >= 2 ? kind - 2 : 0;
					s.cue = cue;
					s.cueTicks = 60;
					s.cueAge = kind >= 2 ? u * 60 : 1e9;
					s.cueLook = Double.NaN;
					s.idle = kind < 2;
					s.rest = kind == 0 ? 2 + 9 * Math.floor(u * 7) + 1.5 : 60;
					s.time = u * 30;
					for (double seed : new double[] {0.3, 2.9, 6.1, 9.0}) {
						s.seed = seed;
						pose.reset();
						b.rig().pose(pose, s);
						double low = lowest(m, top, pose);
						if (low < worst) {
							worst = low;
							where = (kind == 0 ? "repos" : kind == 1 ? "somnole" : MontureSignal.values()[cue].name()) + " " + u;
						}
						for (BbModel.Bone h : new BbModel.Bone[] {m.bonesByName.get("neck"), m.bonesByName.get("head")}) {
							if (h != null) {
								assertTrue(Math.abs(pose.rot[h.index][0]) <= MontureRig.HEAD_MAX + 1e-3, id + " " + h.name + " " + pose.rot[h.index][0]);
							}
						}
					}
				}
			}
			assertTrue(worst >= 0.05, id + " : la tête ou le cou à " + worst + " px sous le sol (" + where + ")");
		}
	}

	/** Le plus bas de tous les sommets d'un os et de ses enfants, posés (px, y du modèle). */
	static double lowest(BbModel m, BbModel.Bone b, BbModel.Pose pose) {
		double low = Double.MAX_VALUE;
		float[] d = m.boneDelta(pose, b);
		float[] rest = d == null ? null : m.restTransform(b);
		for (BbModel.Quad q : b.quads) {
			for (int c = 0; c < 4; c++) {
				float x = q.pos[c * 3], y = q.pos[c * 3 + 1], z = q.pos[c * 3 + 2];
				double wy = y;
				if (d != null) {
					double rx = rest[0] * x + rest[1] * y + rest[2] * z + rest[3];
					double ry = rest[4] * x + rest[5] * y + rest[6] * z + rest[7];
					double rz = rest[8] * x + rest[9] * y + rest[10] * z + rest[11];
					wy = d[4] * rx + d[5] * ry + d[6] * rz + d[7];
				}
				low = Math.min(low, wy);
			}
		}
		for (BbModel.Bone c : b.children) {
			low = Math.min(low, lowest(m, c, pose));
		}
		return low;
	}
}
