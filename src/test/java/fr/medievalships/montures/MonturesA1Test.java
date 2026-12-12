package fr.medievalships.montures;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.awt.image.BufferedImage;
import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.Set;

import javax.imageio.ImageIO;

import org.junit.jupiter.api.Assumptions;
import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.client.model.BbModel;

/**
 * 1.50.0 (équipe A1) : les cinq premiers animaux de monte (cheval mécanique, sanglier mécanique, loup à vapeur, ours
 * mécanique, raptor mécanique ; tools/montures/A1/generer.py). Chaque .bbmodel se charge, porte les os du contrat
 * (root, body, saddle, seat_0, neck, head, pattes et genoux, queue ; hitch_0 pour les quatre bêtes d'attelage) aux bons
 * endroits, et des cubes lumineux ; chaque fiche JSON se lit et donne ses vitesses (plafond 12 blocs/s) et des sons qui
 * existent ; chaque icône fait 32 × 32. Convention : avant vers −Z Blockbench (+z en blocs), gauche de l'animal vers −X
 * Blockbench (+x en blocs), Y vers le haut, origine au sol au centre.
 */
public class MonturesA1Test {
	private static final List<String> IDS = List.of("cheval_mecanique", "sanglier_mecanique", "loup_vapeur", "ours_mecanique",
			"raptor_mecanique");
	private static final Set<String> ATTELAGE = Set.of("cheval_mecanique", "sanglier_mecanique", "loup_vapeur", "ours_mecanique");
	private static final Map<String, Double> COURSE = Map.of("cheval_mecanique", 9.0, "sanglier_mecanique", 8.0, "loup_vapeur", 10.0,
			"ours_mecanique", 6.5, "raptor_mecanique", 11.0);
	private static final Set<String> ALLURES = Set.of("quadrupede", "bipede", "lourd");

	private static InputStream open(String path) {
		InputStream in = MonturesA1Test.class.getResourceAsStream(path);
		assertNotNull(in, path);
		return in;
	}

	private static JsonObject json(String path) throws Exception {
		try (InputStream in = open(path)) {
			return JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
		}
	}

	private static String modelPath(String id) {
		return "/assets/medievalships/models/entity/montures/" + id + ".bbmodel";
	}

	private static BbModel model(String id) throws Exception {
		try (InputStream in = open(modelPath(id))) {
			return new BbModel(new InputStreamReader(in, StandardCharsets.UTF_8));
		}
	}

	private static boolean biped(String id) {
		return id.equals("raptor_mecanique");
	}

	private static List<String> legs(String id) {
		return biped(id) ? List.of("leg_l", "leg_r") : List.of("leg_fl", "leg_fr", "leg_bl", "leg_br");
	}

	private static BbModel.Bone bone(BbModel m, String id, String name) {
		BbModel.Bone b = m.bonesByName.get(name);
		assertNotNull(b, id + " : os " + name);
		return b;
	}

	private static boolean under(BbModel.Bone b, BbModel.Bone ancestor) {
		for (BbModel.Bone p = b.parent(); p != null; p = p.parent()) {
			if (p == ancestor) {
				return true;
			}
		}
		return false;
	}

	@Test
	void modelesChargesAvecLesOsDuContrat() throws Exception {
		for (String id : IDS) {
			BbModel m = model(id);
			assertEquals(512, m.textureWidth, id);
			assertEquals(512, m.textureHeight, id);
			BbModel.Bone root = bone(m, id, "root");
			BbModel.Bone body = bone(m, id, "body");
			assertSame(root, body.parent(), id + " : body dans root");
			BbModel.Bone neck = bone(m, id, "neck");
			BbModel.Bone head = bone(m, id, "head");
			assertSame(body, neck.parent(), id + " : neck dans body");
			assertSame(neck, head.parent(), id + " : head dans neck");
			BbModel.Bone saddle = bone(m, id, "saddle");
			assertTrue(under(saddle, body), id + " : saddle dans body");
			BbModel.Bone seat = bone(m, id, "seat_0");
			assertTrue(under(seat, body), id + " : seat_0 dans body");
			assertTrue(under(bone(m, id, "tail"), body), id + " : tail dans body");
			for (String leg : legs(id)) {
				BbModel.Bone l = bone(m, id, leg);
				assertSame(body, l.parent(), id + " : " + leg + " dans body");
				assertSame(l, bone(m, id, leg + "_low").parent(), id + " : genou " + leg + "_low");
			}
			if (biped(id)) {
				assertSame(body, bone(m, id, "arm_l").parent(), id);
				assertSame(body, bone(m, id, "arm_r").parent(), id);
				assertSame(head, bone(m, id, "jaw").parent(), id);
			} else {
				assertTrue(under(bone(m, id, "ear_l"), head) && under(bone(m, id, "ear_r"), head), id + " : oreilles");
			}
			if (!id.equals("ours_mecanique")) { // les yeux de l'ours ne luisent pas sur la planche
				assertTrue(under(bone(m, id, "glow_eye_l"), head) && under(bone(m, id, "glow_eye_r"), head), id + " : yeux");
			}
			if (ATTELAGE.contains(id)) {
				assertTrue(under(bone(m, id, "hitch_0"), body), id + " : hitch_0 dans body");
			}
		}
	}

	@Test
	void pivotsPlausibles() throws Exception {
		for (String id : IDS) {
			BbModel m = model(id);
			double[] body = bone(m, id, "body").originBlocks();
			double[] seat = bone(m, id, "seat_0").originBlocks();
			double[] head = bone(m, id, "head").originBlocks();
			double[] neck = bone(m, id, "neck").originBlocks();
			assertTrue(Math.abs(seat[0]) < 1e-6, id + " : selle au milieu " + seat[0]);
			assertTrue(seat[1] > body[1] + 0.2 && seat[1] > 1.2 && seat[1] < 3.0, id + " : selle au-dessus du corps " + seat[1]);
			assertTrue(Math.abs(seat[2]) < 0.6, id + " : selle vers le milieu du dos " + seat[2]);
			assertTrue(neck[2] > 0.5 && head[2] > neck[2], id + " : cou et tête à l'avant (+z) " + neck[2] + " " + head[2]);
			assertTrue(Math.abs(head[0]) < 1e-6 && Math.abs(neck[0]) < 1e-6, id + " : tête dans l'axe");
			double[] tail = bone(m, id, "tail").originBlocks();
			assertTrue(tail[2] < -0.5, id + " : queue à l'arrière " + tail[2]);
			for (String leg : legs(id)) {
				double[] l = bone(m, id, leg).originBlocks();
				double[] k = bone(m, id, leg + "_low").originBlocks();
				String other = leg.endsWith("l") ? leg.substring(0, leg.length() - 1) + "r" : leg.substring(0, leg.length() - 1) + "l";
				double[] o = bone(m, id, other).originBlocks();
				assertTrue(l[1] < seat[1] - 0.5 && l[1] > 0.4, id + " : hanche ou épaule de " + leg + " " + l[1]);
				assertTrue(k[1] < l[1] && k[1] > 0.2, id + " : genou de " + leg + " sous la hanche " + k[1]);
				assertTrue(Math.abs(l[0] + o[0]) < 1e-6 && Math.abs(l[2] - o[2]) < 1e-6, id + " : " + leg + " symétrique");
				assertTrue(leg.endsWith("l") ? l[0] > 0.1 : l[0] < -0.1, id + " : " + leg + " du bon côté " + l[0]);
			}
			if (!biped(id)) {
				assertTrue(bone(m, id, "leg_fl").originBlocks()[2] > 0.4 && bone(m, id, "leg_bl").originBlocks()[2] < -0.4,
						id + " : pattes avant devant, arrière derrière");
			}
			if (ATTELAGE.contains(id)) {
				double[] h = bone(m, id, "hitch_0").originBlocks();
				assertTrue(Math.abs(h[0]) < 1e-6 && h[2] > 0.8 && h[1] > 0.7 && h[1] < 2.0, id + " : hitch_0 au poitrail "
						+ h[1] + " " + h[2]);
			}
			for (BbModel.Bone b : m.bones) {
				if (b.name.startsWith("smoke_")) {
					assertTrue(b.originBlocks()[1] > seat[1] - 0.5, id + " : " + b.name + " en hauteur");
				}
			}
		}
	}

	@Test
	void cubesLumineuxEtPosesAuSol() throws Exception {
		for (String id : IDS) {
			JsonObject d = json(modelPath(id));
			JsonArray els = d.getAsJsonArray("elements");
			assertTrue(els.size() >= 150 && els.size() <= 600, id + " : " + els.size() + " cubes");
			int glow = 0;
			double minY = Double.MAX_VALUE, maxY = -Double.MAX_VALUE;
			for (JsonElement e : els) {
				JsonObject o = e.getAsJsonObject();
				if (o.has("name") && o.get("name").getAsString().startsWith("glow")) {
					glow++;
				}
				JsonArray f = o.getAsJsonArray("from"), t = o.getAsJsonArray("to");
				boolean rotated = false;
				if (o.has("rotation")) {
					for (JsonElement r : o.getAsJsonArray("rotation")) {
						rotated |= Math.abs(r.getAsDouble()) > 1e-6;
					}
				}
				if (!rotated) {
					minY = Math.min(minY, f.get(1).getAsDouble());
				}
				maxY = Math.max(maxY, t.get(1).getAsDouble());
			}
			assertTrue(glow >= 2, id + " : cubes lumineux " + glow);
			assertTrue(Math.abs(minY) < 0.05, id + " : posé au sol " + minY);
			assertTrue(maxY > 24 && maxY < 64, id + " : hauteur " + maxY);
		}
	}

	@Test
	void fichesLisiblesVitessesEtSons() throws Exception {
		JsonObject sounds = json("/assets/medievalships/sounds.json");
		List<String> missing = new ArrayList<>();
		for (String id : IDS) {
			JsonObject f = json("/data/medievalships/montures/" + id + ".json");
			assertEquals(id, f.get("id").getAsString());
			assertEquals("animal", f.get("sorte").getAsString());
			assertEquals("medievalships:montures/" + id, f.get("modele").getAsString());
			JsonArray taille = f.getAsJsonArray("taille");
			assertEquals(2, taille.size(), id);
			assertTrue(taille.get(0).getAsDouble() > 0.5 && taille.get(1).getAsDouble() > 1.0, id + " : taille");
			assertTrue(f.get("echelle").getAsDouble() > 0, id);
			assertTrue(ALLURES.contains(f.get("allure").getAsString()), id + " : allure");
			assertEquals(biped(id), f.get("allure").getAsString().equals("bipede"), id + " : allure bipède");
			JsonObject v = f.getAsJsonObject("vitesse");
			for (String k : List.of("pas", "course", "acceleration", "virage", "recul")) {
				double x = v.get(k).getAsDouble();
				assertTrue(x > 0 && x <= 12.0, id + " : vitesse " + k + " = " + x);
			}
			assertTrue(v.get("pas").getAsDouble() < v.get("course").getAsDouble(), id + " : pas < course");
			assertEquals(COURSE.get(id), v.get("course").getAsDouble(), 1e-9, id + " : vitesse de course");
			assertTrue(f.get("pas_hauteur").getAsDouble() > 0, id);
			assertEquals(1, f.get("places").getAsInt(), id);
			JsonObject cam = f.getAsJsonObject("camera");
			assertTrue(cam.get("distance").getAsDouble() > 2 && cam.get("hauteur").getAsDouble() > 0, id + " : caméra");
			JsonObject s = f.getAsJsonObject("sons");
			for (String k : List.of("pas", "cri", "souffle", "meca")) {
				String e = s.get(k).getAsString();
				assertTrue(e.startsWith("minecraft:") || e.startsWith("medievalships:"), id + " : son " + e);
				if (e.startsWith("medievalships:") && !sounds.has(e.substring("medievalships:".length()))) {
					missing.add(id + " " + e);
				}
			}
		}
		assertTrue(missing.isEmpty(), "sons du mod inexistants : " + missing);
		JsonObject cheval = json("/data/medievalships/montures/cheval_mecanique.json");
		JsonObject ours = json("/data/medievalships/montures/ours_mecanique.json");
		JsonObject raptor = json("/data/medievalships/montures/raptor_mecanique.json");
		assertTrue(ours.getAsJsonArray("taille").get(0).getAsDouble() > cheval.getAsJsonArray("taille").get(0).getAsDouble()
				&& ours.getAsJsonArray("taille").get(1).getAsDouble() > cheval.getAsJsonArray("taille").get(1).getAsDouble(),
				"l'ours est plus grand que le cheval");
		JsonArray r = raptor.getAsJsonArray("taille");
		assertTrue(r.get(1).getAsDouble() >= 2 * r.get(0).getAsDouble(), "le raptor est haut et mince");
	}

	private static String resource(String path, java.nio.charset.Charset cs) throws Exception {
		try (InputStream in = MonturesA1Test.class.getClassLoader().getResourceAsStream(path)) {
			return in == null ? null : new String(in.readAllBytes(), cs);
		}
	}

	/** Les sons vanilla des fiches existent dans le jeu : cherchés tels quels (constante UTF-8 exacte) dans la table des
	 * constantes de SoundEvents, ou, pour le loup (variantes de sons en données depuis la 1.21.5), dans la variante classique.
	 * Le jeu n'est sur le chemin de classes que sous Gradle (Loom) : ailleurs, le test est sauté. */
	@Test
	void sonsVanillaExistentDansLeJeu() throws Exception {
		String pool = resource("net/minecraft/sound/SoundEvents.class", StandardCharsets.ISO_8859_1);
		Assumptions.assumeTrue(pool != null, "jeu absent du chemin de classes : sons vanilla non vérifiés");
		String wolf = resource("data/minecraft/wolf_sound_variant/classic.json", StandardCharsets.UTF_8);
		List<String> missing = new ArrayList<>();
		int n = 0;
		for (String id : IDS) {
			JsonObject s = json("/data/medievalships/montures/" + id + ".json").getAsJsonObject("sons");
			for (String k : List.of("pas", "cri", "souffle", "meca")) {
				String e = s.get(k).getAsString();
				if (!e.startsWith("minecraft:")) {
					continue;
				}
				String path = e.substring("minecraft:".length());
				String constant = "\u0001" + (char) (path.length() >> 8) + (char) (path.length() & 0xff) + path;
				n++;
				if (!pool.contains(constant) && (wolf == null || !wolf.contains("\"" + e + "\""))) {
					missing.add(id + " " + e);
				}
			}
		}
		System.out.println("MonturesA1Test : " + n + " sons vanilla cherchés dans le jeu, manquants : " + missing);
		assertTrue(missing.isEmpty(), "sons vanilla absents du jeu : " + missing);
	}

	@Test
	void iconesEtTextures() throws Exception {
		for (String id : IDS) {
			BufferedImage icon;
			try (InputStream in = open("/assets/medievalships/textures/item/montures/" + id + ".png")) {
				icon = ImageIO.read(in);
			}
			assertNotNull(icon, id);
			assertEquals(32, icon.getWidth(), id + " : icône");
			assertEquals(32, icon.getHeight(), id + " : icône");
			int opaque = 0, clear = 0;
			for (int y = 0; y < 32; y++) {
				for (int x = 0; x < 32; x++) {
					int a = icon.getRGB(x, y) >>> 24;
					opaque += a == 255 ? 1 : 0;
					clear += a == 0 ? 1 : 0;
				}
			}
			assertTrue(opaque > 150 && clear > 100, id + " : icône détourée " + opaque + " / " + clear);
			BufferedImage tex;
			try (InputStream in = open("/assets/medievalships/textures/entity/montures/" + id + ".png")) {
				tex = ImageIO.read(in);
			}
			assertNotNull(tex, id);
			assertEquals(512, tex.getWidth(), id + " : texture");
			assertEquals(512, tex.getHeight(), id + " : texture");
		}
	}
}
