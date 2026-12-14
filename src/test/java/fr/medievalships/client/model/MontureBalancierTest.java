package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Random;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.monture.MontureFiche;

/**
 * 1.54.0 (équipe R, R7) : les choses pendues ({@code swing_<n>}) se balancent ({@link MontureBalancier}) : d'aplomb au
 * repos, amorties, bornées, en avant au freinage, vers l'extérieur dans un virage, secouées par les cahots, le même
 * mouvement à 5 et à 240 images par seconde.
 */
class MontureBalancierTest {
	/** Une lanterne : pendue à 1,5 bloc du sol, 0,3 bloc sous son pivot, sur la caisse. */
	static final double[] LANTERNE = {0.3, 1.5, 0.5, 0.6, 0};

	/** Ce qu'une monture vit au temps {@code t} : {avant, droite (blocs/s²), tangage de la caisse (degrés)}. */
	interface Course {
		double[] at(double t);
	}

	/** Une course jouée à {@code fps} pendant {@code seconds} : par image, {t, angle x de l'os, angle z de l'os, angle x du monde}. */
	static double[][] play(Course c, double fps, double seconds) {
		MontureBalancier.Etat e = new MontureBalancier.Etat();
		double[][] piv = new double[MontureBalancier.SLOTS + 1][];
		piv[0] = LANTERNE;
		piv[MontureBalancier.VOILE] = new double[] {0.5, 0, 0, 0, 1};
		int n = (int) Math.round(fps * seconds);
		double[][] out = new double[n][];
		double[] carrier = new double[6];
		for (int k = 0; k < n; k++) {
			double t = k / fps;
			double[] in = c.at(t);
			carrier[0] = carrier[3] = in[2];
			MontureBalancier.advance(e, t, in[0], in[1], carrier, piv);
			out[k] = new double[] {t, MontureBalancier.bone(e, 0, 0, 0), MontureBalancier.bone(e, 0, 2, 0), e.angle(0, 0), MontureBalancier.sailYaw(e)};
		}
		return out;
	}

	@Test
	void auReposIlPendDAplomb() {
		double[][] r = play(t -> new double[] {0, 0, 0}, 60, 5);
		for (double[] f : r) {
			assertEquals(0, f[1], 1e-12);
			assertEquals(0, f[2], 1e-12);
		}
		// la caisse penchée de 10° (une pente) : l'os tourne de -10°, la lanterne reste d'aplomb
		double[][] p = play(t -> new double[] {0, 0, 10}, 60, 5);
		assertEquals(-10, p[p.length - 1][1], 1e-6);
		assertEquals(0, p[p.length - 1][3], 1e-6);
	}

	@Test
	void lacheeElleSAmortit() {
		MontureBalancier.Etat e = new MontureBalancier.Etat();
		double l = 0.3, w0 = Math.sqrt(MontureBalancier.GRAVITE / l);
		e.st[0] = Math.toRadians(12);
		double dt = 1 / 60.0, prev = 12, prev2 = 12, energy0 = energy(e, l);
		java.util.List<Double> peaks = new java.util.ArrayList<>();
		for (int k = 0; k < 600; k++) {
			MontureBalancier.step(e.st, 0, l, 0, 0, 0, dt);
			double a = Math.toDegrees(e.st[0]);
			if (prev > prev2 && prev > a && prev > 0.05) {
				peaks.add(prev);
			}
			prev2 = prev;
			prev = a;
			assertTrue(energy(e, l) <= energy0 + 1e-9, "elle ne gagne jamais d'énergie");
		}
		assertTrue(peaks.size() >= 3, "elle bat plusieurs fois : " + peaks);
		for (int i = 1; i < peaks.size(); i++) {
			assertTrue(peaks.get(i) < peaks.get(i - 1), "chaque battement plus petit : " + peaks);
		}
		// le décrément logarithmique d'un oscillateur amorti à ζ, à 20 % près (le pendule n'est pas tout à fait linéaire)
		double z = MontureBalancier.AMORTI, want = 2 * Math.PI * z / Math.sqrt(1 - z * z);
		double got = Math.log(peaks.get(0) / peaks.get(1));
		assertEquals(want, got, 0.2 * want, "décrément " + got + " (ζ " + z + ", ω₀ " + w0 + ")");
		assertTrue(Math.abs(Math.toDegrees(e.st[0])) < 0.5, "au bout de 10 s, presque arrêtée : " + Math.toDegrees(e.st[0]));
	}

	private static double energy(MontureBalancier.Etat e, double l) {
		double g = MontureBalancier.GRAVITE;
		return 0.5 * l * l * e.st[1] * e.st[1] + g * l * (1 - Math.cos(e.st[0]));
	}

	@Test
	void aucunChocNeLaFaitSortirDeSesBornes() {
		Random rnd = new Random(7);
		for (double fps : new double[] {240, 60, 20, 5}) {
			double[][] r = play(t -> new double[] {(rnd.nextDouble() - 0.5) * 400, (rnd.nextDouble() - 0.5) * 400, (rnd.nextDouble() - 0.5) * 60}, fps, 20);
			for (double[] f : r) {
				assertFalse(Double.isNaN(f[1]) || Double.isNaN(f[2]) || Double.isNaN(f[3]), "rien de NaN");
				assertTrue(Math.hypot(f[1], f[2]) <= MontureBalancier.MAX + 1e-9, fps + " ips : " + f[1] + ", " + f[2] + " (un cône, pas un carré)");
				assertTrue(Math.abs(f[3]) <= MontureBalancier.ARRET + 1e-9, "jamais par-dessus la butée");
				assertTrue(Math.abs(f[4]) <= MontureBalancier.VOILE_MAX + 1e-9, "la voile bornée");
			}
		}
		// la borne douce : linéaire, puis jamais au-delà, sans saut
		assertEquals(10, MontureBalancier.soft(10), 0);
		assertTrue(MontureBalancier.soft(1000) <= MontureBalancier.MAX && MontureBalancier.soft(1000) > MontureBalancier.MAX - 0.01);
		assertTrue(MontureBalancier.soft(30) < MontureBalancier.MAX);
		for (double a = 0; a < 80; a += 0.01) {
			assertTrue(MontureBalancier.soft(a + 0.01) >= MontureBalancier.soft(a) && MontureBalancier.soft(a + 0.01) - MontureBalancier.soft(a) <= 0.0100001);
		}
	}

	@Test
	void auFreinageEllePartEnAvantEnAccelerantEnArriere() {
		// 2 s de route, puis 1,5 s de freinage à 8 blocs/s² ; une autre fois, une accélération de 4 blocs/s²
		double[][] b = play(t -> new double[] {t < 2 ? 0 : t < 3.5 ? -8 : 0, 0, 0}, 60, 9);
		double[][] a = play(t -> new double[] {t < 2 ? 0 : t < 3.5 ? 4 : 0, 0, 0}, 60, 9);
		double firstB = 0, firstA = 0, endB = 0;
		for (int k = 0; k < b.length; k++) {
			double t = b[k][0];
			if (t > 2 && t < 2.4 && firstB == 0 && Math.abs(b[k][1]) > 0.5) {
				firstB = b[k][1];
			}
			if (t > 2 && t < 2.4 && firstA == 0 && Math.abs(a[k][1]) > 0.5) {
				firstA = a[k][1];
			}
			if (t > 3.4 && t < 3.5) {
				endB = b[k][1];
			}
		}
		assertTrue(firstB > 0, "au freinage, elle part vers l'avant : " + firstB);
		assertTrue(firstA < 0, "en accélérant, vers l'arrière : " + firstA);
		// au bout du freinage, elle penche vers l'avant de l'angle où la pesanteur équilibre le freinage (amortie, à 4° près)
		double want = MontureBalancier.soft(Math.toDegrees(Math.atan2(8, MontureBalancier.GRAVITE)));
		assertEquals(want, endB, 4, "penchée en avant au freinage");
		// puis elle revient d'aplomb
		assertEquals(0, b[b.length - 1][1], 1.5);
	}

	@Test
	void dansUnVirageADroiteElleSortVersLExterieur() {
		// à 4 blocs/s, 5° par tick (1,75 rad/s) : 7 blocs/s² vers la droite (l'intérieur)
		double right = 4 * Math.toRadians(5) * 20;
		double[][] r = play(t -> new double[] {0, t < 1 ? 0 : right, 0}, 60, 4);
		double last = r[r.length - 1][2];
		assertTrue(last < -10, "elle part vers la gauche, l'extérieur : " + last);
		assertTrue(r[r.length - 1][4] > 2, "la voile reste vers l'extérieur (à gauche) : " + r[r.length - 1][4]);
		double[][] l = play(t -> new double[] {0, t < 1 ? 0 : -right, 0}, 60, 4);
		assertEquals(-last, l[l.length - 1][2], 1e-9, "à gauche, l'inverse");
	}

	@Test
	void lesCahotsLaSecouentPuisElleRevientDAplomb() {
		// la caisse se lève de 6° en 0,15 s (une roue avant monte une marche) puis reste ainsi
		double[][] r = play(t -> new double[] {0, 0, t < 1 ? 0 : t < 1.15 ? 40 * (t - 1) : 6}, 120, 6);
		double kick = 0;
		for (double[] f : r) {
			if (f[0] > 1 && f[0] < 2) {
				kick = Math.max(kick, Math.abs(f[3]));
			}
		}
		assertTrue(kick > 1, "le pendule bouge dans le monde : " + kick + "°");
		assertEquals(-6, r[r.length - 1][1], 0.5, "puis il pend d'aplomb sous la caisse penchée");
	}

	/**
	 * Le même mouvement à toutes les cadences : vue aux mêmes instants (les accélérations tenues d'une image à l'autre,
	 * l'assiette de la caisse menée en ligne droite entre deux images), une course jouée à 60, 20, 8 ou 5 images par seconde
	 * donne, à un demi-degré près, ce qu'elle donne à 240. Avec les vraies entrées, elle ne s'emballe jamais : elle bat de
	 * la même amplitude, à peu près.
	 */
	@Test
	void leMemeMouvementA5EtA240ImagesParSeconde() {
		// accélérer, freiner, tourner, puis la caisse qui se lève de 10° en 0,15 s et retombe (une marche)
		Course c = t -> new double[] {t < 1 ? 3 : t < 2 ? 0 : t < 3 ? -6 : 0, t > 3.5 && t < 5 ? 6 : 0,
				10 * Math.max(0, Math.min(1, Math.min((t - 5) / 0.15, (5.45 - t) / 0.15)))};
		double[][] raw = play(c, 240, 7);
		double rawAmp = amplitude(raw);
		for (double fps : new double[] {60, 20, 8, 5}) {
			Course seen = t -> {
				double k = Math.ceil(t * fps - 1e-9), t1 = k / fps, t0 = (k - 1) / fps, u = (t - t0) * fps;
				double[] a = c.at(t1), b = c.at(Math.max(0, t0));
				return new double[] {a[0], a[1], b[2] + (a[2] - b[2]) * u};
			};
			double[][] ref = play(seen, 240, 7), r = play(seen, fps, 7);
			double worst = 0;
			for (double[] f : r) {
				int k = (int) Math.round(f[0] * 240);
				if (k < ref.length) {
					worst = Math.max(worst, Math.max(Math.abs(f[1] - ref[k][1]), Math.abs(f[2] - ref[k][2])));
				}
			}
			assertTrue(worst < 0.5, fps + " ips : " + worst + "° d'écart avec 240 ips");
			// les vraies entrées, vues seulement aux images : la même amplitude à 30 % près
			double amp = amplitude(play(c, fps, 7));
			assertEquals(rawAmp, amp, 0.3 * rawAmp, fps + " ips : amplitude " + amp + "° (240 ips : " + rawAmp + "°)");
		}
		// un saut de la caisse (10° d'une image à l'autre) : borné à toutes les cadences
		for (double fps : new double[] {240, 60, 20, 5}) {
			for (double[] f : play(t -> new double[] {0, 0, t > 1 && t < 1.5 ? 10 : 0}, fps, 4)) {
				assertTrue(Math.abs(f[1]) <= MontureBalancier.MAX && Math.abs(f[3]) <= MontureBalancier.ARRET + 1e-9);
			}
		}
		// une image toutes les demi-secondes (un trou) : elle repart du repos sous l'accélération du moment
		double[][] slow = play(t -> new double[] {-6, 0, 0}, 2, 5);
		for (double[] f : slow) {
			assertEquals(MontureBalancier.soft(Math.toDegrees(Math.atan2(6, MontureBalancier.GRAVITE))), f[1], 1e-9);
		}
	}

	private static double amplitude(double[][] r) {
		double a = 0;
		for (double[] f : r) {
			a = Math.max(a, Math.max(Math.abs(f[1]), Math.abs(f[2])));
		}
		return a;
	}

	// ------------------------------------------------------------------ dans le rig

	/**
	 * Un véhicule fait à la main : {@code swing_0} sur la caisse, une lanterne {@code lantern_0} pendue dedans. Au freinage
	 * il part en avant, dans un virage à droite vers la gauche, toujours dans ses bornes ; la lanterne qu'il porte ne bouge
	 * plus d'elle-même.
	 */
	@Test
	void unOsSwingSurUnVehicule() {
		MontureFiche f = MontureFiche.parse("essai", "{\"sorte\": \"autonome\", \"allure\": \"roues\", \"propulsion\": \"moteur\", \"places\": 1}");
		JsonObject json = model();
		BbModel m = new BbModel(json, null, null);
		MontureRig rig = new MontureRig(m, f, null);
		BbModel.Bone sw = m.bonesByName.get("swing_0"), la = m.bonesByName.get("lantern_0");
		MontureRig.State s = new MontureRig.State();
		BbModel.Pose pose = m.newPose();
		double maxX = 0, minZ = 0;
		for (int k = 0; k < 600; k++) {
			double t = k / 60.0;
			s.time = t;
			s.speed = t < 3 ? 0.2 : 0.2;
			s.accel = t > 1 && t < 2 ? -0.02 : 0; // le freinage : 8 blocs/s²
			s.turn = t > 5 && t < 8 ? 5 : 0;
			rig.advance(s);
			pose.reset();
			rig.pose(pose, s);
			double rx = pose.rot[sw.index][0], rz = pose.rot[sw.index][2];
			assertTrue(Math.abs(rx) <= MontureRig.SWING_MAX && Math.abs(rz) <= MontureRig.SWING_MAX);
			assertEquals(0, pose.rot[la.index][0], 0, "la lanterne portée ne bouge plus d'elle-même");
			assertEquals(0, pose.rot[la.index][2], 0);
			if (t > 1 && t < 2) {
				maxX = Math.max(maxX, rx);
			}
			if (t > 5 && t < 8) {
				minZ = Math.min(minZ, rz);
			}
		}
		assertTrue(maxX > 5, "au freinage, en avant : " + maxX);
		assertTrue(minZ < -5, "à droite, vers la gauche : " + minZ);
		assertTrue(rig.movedBones() >= 3);
	}

	/** Aucun des vingt modèles n'a d'os {@code swing_*} : ils ne changent pas (seule la voile suit le virage, de 8° au plus). */
	@Test
	void lesModelesActuelsNeChangentPas() throws IOException {
		for (String id : new String[] {"chameau_vapeur", "chariot_bache", "chariot_grue", "chariot_marchand", "chariot_voile", "charrette_voyage",
				"cheval_mecanique", "coureur_vapeur", "diligence_imperiale", "fourgon_blinde", "locomobile", "loup_vapeur", "moto_vapeur", "ours_mecanique",
				"raptor_mecanique", "sanglier_mecanique", "smilodon_vapeur", "tortue_mecanique", "traineau_mecanique", "triceratops_mecanique"}) {
			JsonObject json = JsonParser.parseString(Files.readString(MontureRouesTest.MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8))
					.getAsJsonObject();
			BbModel m = new BbModel(json, null, null);
			for (BbModel.Bone b : m.bones) {
				assertFalse(b.name.toLowerCase(java.util.Locale.ROOT).startsWith("swing_"), id + " : " + b.name);
			}
		}
	}

	private static JsonObject model() {
		JsonArray els = new JsonArray();
		JsonObject root = group("root", 0, 0, 0), body = group("body", 0, 8, 0), sw = group("swing_0", 0, 24, -10), la = group("lantern_0", 0, 22, -10);
		body.getAsJsonArray("children").add(cube(els, "caisse", -8, 4, -16, 8, 20, 16));
		la.getAsJsonArray("children").add(cube(els, "lanterne", -2, 12, -12, 2, 20, -8));
		sw.getAsJsonArray("children").add(cube(els, "anneau", -0.5, 20, -10.5, 0.5, 24, -9.5));
		sw.getAsJsonArray("children").add(la);
		body.getAsJsonArray("children").add(sw);
		root.getAsJsonArray("children").add(body);
		JsonObject out = new JsonObject();
		JsonObject res = new JsonObject();
		res.addProperty("width", 16);
		res.addProperty("height", 16);
		out.add("resolution", res);
		JsonArray textures = new JsonArray();
		JsonObject tx = new JsonObject();
		tx.addProperty("name", "t");
		textures.add(tx);
		out.add("textures", textures);
		out.add("elements", els);
		JsonArray outliner = new JsonArray();
		outliner.add(root);
		out.add("outliner", outliner);
		return out;
	}

	private static JsonObject group(String name, double x, double y, double z) {
		JsonObject g = new JsonObject();
		g.addProperty("name", name);
		g.addProperty("uuid", "g_" + name);
		JsonArray o = new JsonArray();
		o.add(x);
		o.add(y);
		o.add(z);
		g.add("origin", o);
		g.add("children", new JsonArray());
		return g;
	}

	private static String cube(JsonArray els, String name, double x1, double y1, double z1, double x2, double y2, double z2) {
		JsonObject e = new JsonObject();
		e.addProperty("name", name);
		e.addProperty("uuid", "e_" + name);
		JsonArray from = new JsonArray(), to = new JsonArray();
		from.add(x1);
		from.add(y1);
		from.add(z1);
		to.add(x2);
		to.add(y2);
		to.add(z2);
		e.add("from", from);
		e.add("to", to);
		JsonObject faces = new JsonObject();
		for (String side : new String[] {"north", "south", "west", "east", "up", "down"}) {
			JsonObject face = new JsonObject();
			JsonArray uv = new JsonArray();
			uv.add(0);
			uv.add(0);
			uv.add(1);
			uv.add(1);
			face.add("uv", uv);
			face.addProperty("texture", 0);
			faces.add(side, face);
		}
		e.add("faces", faces);
		els.add(e);
		return name.isEmpty() ? null : "e_" + name;
	}
}
