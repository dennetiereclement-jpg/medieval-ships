package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.Map;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;

/**
 * 1.54.0 (équipe R, R6) : le rayon d'une roue que lit le jeu ({@link MontureModelInfo#wheelRadius}) est la hauteur de son
 * moyeu au-dessus du bord bas de la roue que dessine le rendu ({@link BbModel}, ses cubes tournés). Jusqu'en 1.53.4, il
 * était lu sur les cubes non tournés : 0,5 à 0,8 px trop court sur les jantes faites de segments tournés (les roues
 * tournaient 7 à 12 % trop vite pour leur avance).
 */
class MontureRayonRoueTest {
	/** Un quart de pixel : l'ancienne lecture se trompait d'un demi-pixel au moins sur les roues qu'elle manquait. */
	static final double TOL_PX = 0.25;

	@Test
	void leRayonLuEstLeBordBasDeLaRoueDessinee() throws IOException {
		int wheels = 0;
		for (String id : MontureRouesTest.VEHICULES) {
			MontureFiche f = MontureFiche.parse(id, Files.readString(MontureRouesTest.FICHES.resolve(id + ".json"), StandardCharsets.UTF_8));
			JsonObject json = JsonParser.parseString(Files.readString(MontureRouesTest.MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8)).getAsJsonObject();
			MontureModelInfo info = MontureModelInfo.of(json, f.echelle());
			BbModel m = new BbModel(json, null, null);
			double k = f.echelle() > 0 ? f.echelle() : 1;
			if (f.allure() == MontureFiche.Allure.PATINS) {
				assertTrue(info.wheelRadii().isEmpty(), id + " : un traîneau n'a pas de roue");
				continue;
			}
			assertTrue(!info.wheelRadii().isEmpty(), id + " : ses roues");
			for (Map.Entry<String, Double> w : info.wheelRadii().entrySet()) {
				double low = bottom(m, w.getKey()), hub = m.origin(w.getKey())[1];
				double lu = w.getValue() / k * 16, vrai = (hub - low) * 16;
				assertEquals(vrai, lu, TOL_PX, id + " " + w.getKey() + " : rayon lu " + lu + " px, bord bas à " + vrai + " px du moyeu");
				// au repos, la roue est posée sur le sol : le cercle de MontureRoues (son moyeu à un rayon du sol) est la roue dessinée
				assertEquals(0, low * 16, TOL_PX, id + " " + w.getKey() + " : le bas de la roue sur le sol");
				wheels++;
			}
		}
		assertTrue(wheels >= 30, wheels + " roues");
	}

	/**
	 * Des roues faites à la main : une jante de douze segments tous tournés (aucun cube droit en bas), des crampons qui
	 * dépassent dessous ou qui restent sur le flanc, un {@code inflate}, une roue elle-même tournée, un groupe tourné sur les
	 * trois axes dans la roue. Le rayon lu est chaque fois le bord bas que dessine le rendu.
	 */
	@Test
	void lesCubesTournesDeLaRoueComptentCommeAuRendu() {
		double hub = 10, rim = 8;
		// la jante seule : son bas est un coin des segments à 165° et 195°
		JsonObject jante = wheel(new double[] {0, 0, 0}, (g, els) -> rim(g, els, hub, rim, 0, 0));
		double r0 = check(jante, "jante");
		double half = rim * Math.tan(Math.toRadians(15)) + 0.1;
		assertEquals(Math.hypot(rim, half) * Math.cos(Math.toRadians(15) - Math.atan2(half, rim)), r0, 1e-3, "le coin le plus bas");
		// des crampons d'un pixel tout autour : ils touchent le sol, ils comptent
		JsonObject crampons = wheel(new double[] {0, 0, 0}, (g, els) -> {
			rim(g, els, hub, rim, 0, 0);
			for (int i = 0; i < 12; i++) {
				add(g, els, cube("crampon_" + i, -1.2, hub + rim, -0.5, 1.2, hub + rim + 1, 0.5, hub, i * 30, 0, 0, 0));
			}
		});
		assertEquals(rim + 1, check(crampons, "crampons"), 1e-3, "sur ses crampons");
		// des boulons sur le flanc, plus larges que la jante en x mais pas plus bas : ils ne comptent pas
		JsonObject boulons = wheel(new double[] {0, 0, 0}, (g, els) -> {
			rim(g, els, hub, rim, 0, 0);
			for (int i = 0; i < 6; i++) {
				add(g, els, cube("boulon_" + i, -3, hub + 4, -0.5, 3, hub + 5, 0.5, hub, i * 60 + 15, 0, 0, 0));
			}
		});
		assertEquals(r0, check(boulons, "boulons"), 1e-9, "les boulons du flanc ne touchent pas le sol");
		// gonflée d'un demi-pixel : un demi-pixel de plus
		JsonObject gonflee = wheel(new double[] {0, 0, 0}, (g, els) -> rim(g, els, hub, rim, 0.5, 0));
		assertTrue(check(gonflee, "gonflée") > r0 + 0.45, "l'inflate compte");
		// la roue tournée de 7° au repos, puis un groupe tourné sur les trois axes qui porte une pièce plus bas que la jante
		check(wheel(new double[] {7, 0, 0}, (g, els) -> rim(g, els, hub, rim, 0, 0)), "roue tournée");
		check(wheel(new double[] {0, 0, 0}, (g, els) -> {
			rim(g, els, hub, rim, 0, 0);
			JsonObject sub = group("bielle", new double[] {1, hub - 2, 1}, new double[] {20, 35, -15});
			add(sub, els, cube("maneton", -1, hub - rim - 1.5, -1, 1, hub - rim + 0.5, 1, hub - 2, 10, 15, 25, 0));
			g.getAsJsonArray("children").add(sub);
		}), "groupe tourné");
	}

	/** 1.54.0 (R7) : les roues du modèle de secours (deux carrés croisés) touchent le sol sans y entrer. */
	@Test
	void lesRouesDuModeleDeSecoursNEntrentPasDansLeSol() {
		for (String json : new String[] {"{\"sorte\": \"autonome\", \"allure\": \"roues\", \"propulsion\": \"moteur\", \"places\": 1}",
				"{\"sorte\": \"autonome\", \"allure\": \"roues\", \"propulsion\": \"vapeur\", \"taille\": [2.2, 2.0], \"places\": 2}",
				"{\"sorte\": \"attele\", \"allure\": \"roues\", \"taille\": [1.8, 2.0], \"places\": 2, \"attelage\": {\"animal\": \"a\", \"nombre\": 2}}"}) {
			MontureFiche f = MontureFiche.parse("secours", json);
			JsonObject model = fr.medievalships.core.monture.MontureFallbackModel.build(f);
			MontureModelInfo info = MontureModelInfo.of(model, 1);
			BbModel m = new BbModel(model, null, null);
			assertTrue(!info.wheelRadii().isEmpty(), json);
			for (Map.Entry<String, Double> w : info.wheelRadii().entrySet()) {
				double low = bottom(m, w.getKey()) * 16, hub = m.origin(w.getKey())[1] * 16;
				assertEquals(0, low, 0.01, w.getKey() + " : le bas de la roue de secours sur le sol (" + low + " px)");
				assertEquals(hub, w.getValue() * 16, 0.01, w.getKey() + " : son rayon, la hauteur de son moyeu");
			}
		}
	}

	/** Le rayon lu (px) de la roue {@code wheel_t} de ce modèle, qui doit être son bord bas dessiné (au millième de pixel). */
	private static double check(JsonObject model, String what) {
		MontureModelInfo info = MontureModelInfo.of(model, 1);
		BbModel m = new BbModel(model, null, null);
		double lu = info.wheelRadius("wheel_t", -1) * 16, vrai = (m.origin("wheel_t")[1] - bottom(m, "wheel_t")) * 16;
		assertEquals(vrai, lu, 1e-3, what + " : rayon lu " + lu + " px, bord bas dessiné à " + vrai + " px du moyeu");
		return lu;
	}

	/** Le y le plus bas (blocs) des faces que dessine le rendu pour cet os et ses enfants, au repos. */
	static double bottom(BbModel m, String bone) {
		double[] lo = {Double.MAX_VALUE};
		m.renderPart(m.newPose(), bone, (p, uv, n, glow) -> {
			for (int c = 0; c < 4; c++) {
				lo[0] = Math.min(lo[0], p[c * 3 + 1]);
			}
		});
		return lo[0];
	}

	// ------------------------------------------------------------------ des modèles faits à la main (px Blockbench)

	interface Fill {
		void fill(JsonObject wheel, JsonArray elements);
	}

	/** Un modèle : {@code root} → {@code wheel_t} (pivot à 10 px de haut, tourné de {@code rot}), rempli par {@code fill}. */
	private static JsonObject wheel(double[] rot, Fill fill) {
		JsonArray els = new JsonArray();
		JsonObject root = group("root", new double[] {0, 0, 0}, new double[] {0, 0, 0});
		JsonObject w = group("wheel_t", new double[] {0, 10, 0}, rot);
		fill.fill(w, els);
		root.getAsJsonArray("children").add(w);
		JsonObject out = new JsonObject();
		JsonObject res = new JsonObject();
		res.addProperty("width", 16);
		res.addProperty("height", 16);
		out.add("resolution", res);
		JsonArray textures = new JsonArray();
		JsonObject t = new JsonObject();
		t.addProperty("name", "t");
		t.addProperty("uv_width", 16);
		t.addProperty("uv_height", 16);
		textures.add(t);
		out.add("textures", textures);
		out.add("elements", els);
		JsonArray outliner = new JsonArray();
		outliner.add(root);
		out.add("outliner", outliner);
		return out;
	}

	/** Une jante de douze segments, tournés de 15°, 45°... autour du moyeu (aucun droit, en haut ni en bas). */
	private static void rim(JsonObject g, JsonArray els, double hub, double rim, double inflate, double phase) {
		double half = rim * Math.tan(Math.toRadians(15)) + 0.1;
		for (int i = 0; i < 12; i++) {
			JsonObject c = cube("jante_" + i, -1, hub + rim - 1.5, -half, 1, hub + rim, half, hub, 15 + 30 * i + phase, 0, 0, inflate);
			add(g, els, c);
		}
		add(g, els, cube("moyeu", -1.5, hub - 1.5, -1.5, 1.5, hub + 1.5, 1.5, hub, 0, 0, 0, 0));
		add(g, els, cube("rayon", -0.5, hub - rim + 1, -0.5, 0.5, hub + rim - 1, 0.5, hub, 0, 0, 0, 0));
	}

	private static JsonObject group(String name, double[] origin, double[] rot) {
		JsonObject g = new JsonObject();
		g.addProperty("name", name);
		g.addProperty("uuid", "g_" + name);
		g.add("origin", arr(origin));
		g.add("rotation", arr(rot));
		g.add("children", new JsonArray());
		return g;
	}

	/** Un cube (px), tourné de {@code rx, ry, rz} autour de (0, {@code oy}, 0), gonflé de {@code inflate}. */
	private static JsonObject cube(String name, double x1, double y1, double z1, double x2, double y2, double z2, double oy, double rx, double ry,
			double rz, double inflate) {
		JsonObject e = new JsonObject();
		e.addProperty("name", name);
		e.addProperty("uuid", "e_" + name);
		e.addProperty("type", "cube");
		e.add("from", arr(new double[] {x1, y1, z1}));
		e.add("to", arr(new double[] {x2, y2, z2}));
		e.add("origin", arr(new double[] {0, oy, 0}));
		e.add("rotation", arr(new double[] {rx, ry, rz}));
		if (inflate != 0) {
			e.addProperty("inflate", inflate);
		}
		JsonObject faces = new JsonObject();
		for (String side : new String[] {"north", "south", "west", "east", "up", "down"}) {
			JsonObject face = new JsonObject();
			face.add("uv", arr(new double[] {0, 0, 16, 16}));
			face.addProperty("texture", 0);
			faces.add(side, face);
		}
		e.add("faces", faces);
		return e;
	}

	private static void add(JsonObject g, JsonArray els, JsonObject cube) {
		els.add(cube);
		g.getAsJsonArray("children").add(cube.get("uuid").getAsString());
	}

	private static JsonArray arr(double[] v) {
		JsonArray a = new JsonArray();
		for (double d : v) {
			a.add(d);
		}
		return a;
	}
}
