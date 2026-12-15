package fr.medievalships.montures;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.awt.image.BufferedImage;
import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import javax.imageio.ImageIO;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.client.model.BbModel;

/**
 * 1.50.0 (équipe V2) : les véhicules 16 à 20 du lot des montures (locomobile, moto à vapeur, chariot marchand, traîneau
 * mécanique, chariot à voile). Chaque .bbmodel se charge avec {@link BbModel} et porte les os du contrat (§1.3 du lot) à
 * des pivots plausibles ; les repères seat, hitch et smoke sont des groupes vides ; chaque fiche JSON suit le schéma
 * (§1.4) et s'accorde au modèle (places, repères hitch) ; textures et icônes ont la bonne taille. Ces tests ne lisent
 * que les fichiers : ils n'ont besoin ni de Minecraft ni du socle.
 */
class MonturesV2Test {
	// 1.50.0 (équipe V2)
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final Path DATA = Path.of("src/main/resources/data/medievalships/montures");
	private static final List<String> IDS = List.of("locomobile", "moto_vapeur", "chariot_marchand", "traineau_mecanique",
			"chariot_voile");

	/** Les os que l'image et le contrat imposent, en plus de root, body et seat_0. */
	private static final Map<String, List<String>> BONES = Map.of(
			"locomobile", List.of("wheel_fl", "wheel_fr", "wheel_bl", "wheel_br", "steer_fl", "steer_fr", "smoke_0",
					"piston_0", "piston_1", "gear_x_0", "gear_x_1", "glow_0", "seat_1"),
			// 1.54 (V2l) : la moto n'a plus de smoke_0 (vapeur à hauteur de tête, revue V1j) : l'échappement bas smoke_1 reste
			"moto_vapeur", List.of("handlebar", "fork", "wheel_front", "wheel_back", "glow_0", "smoke_1",
					"piston_0", "gear_x_0"),
			"chariot_marchand", List.of("wheel_fl", "wheel_fr", "wheel_bl", "wheel_br", "steer_fl", "steer_fr", "shaft",
					"hitch_0", "lantern_0", "lantern_1", "glow_0", "cloth_0", "chain_0", "seat_1"),
			"traineau_mecanique", List.of("skid_l", "skid_r", "shaft", "hitch_0", "hitch_1", "chain_0", "chain_1",
					"lantern_0", "glow_0", "cloth_0", "gear_x_0", "seat_1"),
			"chariot_voile", List.of("mast", "boom", "sail", "wheel_fl", "wheel_fr", "wheel_bl", "wheel_br", "steer_fl",
					"steer_fr", "gear_x_0", "gear_x_1", "lantern_0", "glow_0", "seat_1"));

	private static Path modelPath(String id) {
		return ASSETS.resolve("models/entity/montures/" + id + ".bbmodel");
	}

	private static BbModel model(String id) throws IOException {
		try (Reader r = Files.newBufferedReader(modelPath(id), StandardCharsets.UTF_8)) {
			return new BbModel(r);
		}
	}

	private static JsonObject json(Path p) throws IOException {
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}

	private static JsonObject fiche(String id) throws IOException {
		return json(DATA.resolve(id + ".json"));
	}

	/** Les groupes de l'outliner, à plat : nom vers groupe JSON. */
	private static Map<String, JsonObject> groups(String id) throws IOException {
		Map<String, JsonObject> out = new java.util.HashMap<>();
		List<String> names = new ArrayList<>();
		for (JsonElement e : json(modelPath(id)).getAsJsonArray("outliner")) {
			if (e.isJsonObject()) {
				walk(e.getAsJsonObject(), out, names);
			}
		}
		assertEquals(names.size(), new HashSet<>(names).size(), id + " : noms d'os en double " + names);
		return out;
	}

	private static void walk(JsonObject g, Map<String, JsonObject> out, List<String> names) {
		String name = g.get("name").getAsString();
		names.add(name);
		out.put(name, g);
		for (JsonElement c : g.getAsJsonArray("children")) {
			if (c.isJsonObject()) {
				walk(c.getAsJsonObject(), out, names);
			}
		}
	}

	private static boolean isMarker(String name) {
		return name.startsWith("seat_") || name.startsWith("hitch_") || name.startsWith("smoke_");
	}

	private static int count(BbModel m, String prefix) {
		int n = 0;
		while (m.hasBone(prefix + n)) {
			n++;
		}
		return n;
	}

	/** 1.54 (V2l) : les repères smoke_n présents, numéros non contigus compris (la moto garde smoke_1 sans smoke_0). */
	private static List<String> smokes(BbModel m) {
		List<String> out = new ArrayList<>();
		for (int s = 0; s < 8; s++) {
			if (m.hasBone("smoke_" + s)) {
				out.add("smoke_" + s);
			}
		}
		return out;
	}

	/** Le nom de l'os ou d'un de ses parents commence-t-il par ce préfixe ? */
	private static boolean under(BbModel m, String bone, String parent) {
		for (BbModel.Bone b = m.bonesByName.get(bone); b != null; b = b.parent()) {
			if (b.name.equals(parent)) {
				return true;
			}
		}
		return false;
	}

	@Test
	void everyModelLoadsWithTheContractBones() throws IOException {
		for (String id : IDS) {
			BbModel m = model(id);
			for (String bone : List.of("root", "body", "seat_0")) {
				assertTrue(m.hasBone(bone), id + " : os " + bone);
			}
			for (String bone : BONES.get(id)) {
				assertTrue(m.hasBone(bone), id + " : os " + bone);
			}
			assertNull(m.bonesByName.get("root").parent(), id + " : root est la racine");
			for (BbModel.Bone b : m.bones) {
				assertTrue(b.name.equals("root") || under(m, b.name, "root"), id + " : " + b.name + " hors de root");
			}
			assertTrue(m.textureWidth == 256 || m.textureWidth == 512, id + " : texture " + m.textureWidth);
			assertEquals(m.textureWidth, m.textureHeight, id + " : texture carrée");
		}
	}

	@Test
	void markersAreEmptyGroupsAndTheBoneNamesAreUnique() throws IOException {
		for (String id : IDS) {
			Map<String, JsonObject> g = groups(id);
			int markers = 0;
			for (Map.Entry<String, JsonObject> e : g.entrySet()) {
				if (isMarker(e.getKey())) {
					markers++;
					assertEquals(0, e.getValue().getAsJsonArray("children").size(), id + " : repère " + e.getKey() + " non vide");
				}
			}
			assertTrue(markers >= 1, id + " : repères");
		}
	}

	@Test
	void pivotsArePlausible() throws IOException {
		for (String id : IDS) {
			BbModel m = model(id);
			JsonObject f = fiche(id);
			double halfWidth = f.getAsJsonArray("taille").get(0).getAsDouble() / 2 + 0.6;
			double height = f.getAsJsonArray("taille").get(1).getAsDouble() + 2.5;
			for (BbModel.Bone b : m.bones) {
				double[] o = b.originBlocks();
				assertTrue(o[1] >= -0.01 && o[1] <= height, id + " : " + b.name + " à y " + o[1]);
				if (b.name.startsWith("hitch_")) {
					continue; // la place de l'animal, devant le véhicule
				}
				assertTrue(Math.abs(o[0]) <= halfWidth + 1.0, id + " : " + b.name + " à x " + o[0]);
				assertTrue(Math.abs(o[2]) <= 3.5, id + " : " + b.name + " à z " + o[2]);
			}
			// les roues : moyeu au-dessus du sol, plus bas qu'un bloc et demi ; une roue directrice tourne avec son steer
			for (BbModel.Bone b : m.bones) {
				if (b.name.startsWith("wheel_")) {
					double[] o = b.originBlocks();
					assertTrue(o[1] > 0.2 && o[1] < 1.5, id + " : moyeu de " + b.name + " à y " + o[1]);
					String steer = "steer_" + b.name.substring("wheel_".length());
					if (m.hasBone(steer)) {
						assertTrue(under(m, b.name, steer), id + " : " + b.name + " dans " + steer);
						assertArrayEquals(m.origin(steer), o, 1e-6, id + " : pivot de " + steer);
					}
				}
			}
			// les places : au-dessus du plancher, sous le haut de la boîte, dans la largeur du véhicule
			for (int s = 0; s < count(m, "seat_"); s++) {
				double[] o = m.origin("seat_" + s);
				assertTrue(o[1] > 0.5 && o[1] < f.getAsJsonArray("taille").get(1).getAsDouble(), id + " : seat_" + s + " à y " + o[1]);
				assertTrue(Math.abs(o[0]) < halfWidth, id + " : seat_" + s + " à x " + o[0]);
				assertTrue(under(m, "seat_" + s, "body"), id + " : seat_" + s + " suit la suspension");
			}
			for (String s : smokes(m)) {
				assertTrue(m.origin(s)[1] > 0.2, id + " : " + s);
			}
		}
		// moto : la fourche et le guidon tournent en lacet autour du même axe, la roue avant suit la fourche
		BbModel moto = model("moto_vapeur");
		assertTrue(under(moto, "wheel_front", "fork"), "roue avant dans fork");
		assertFalse(under(moto, "wheel_back", "fork"), "roue arrière hors de fork");
		assertTrue(under(moto, "handlebar", "body") && under(moto, "fork", "body"), "guidon et fourche dans body");
		assertTrue(moto.origin("fork")[2] > moto.origin("wheel_back")[2], "la fourche est à l'avant (+z local)");
		assertEquals(moto.origin("fork")[0], moto.origin("handlebar")[0], 1e-6, "guidon et fourche sur le même axe de lacet");
		assertEquals(moto.origin("fork")[2], moto.origin("handlebar")[2], 1e-6, "guidon et fourche sur le même axe de lacet");
		assertEquals(moto.origin("fork")[2], moto.origin("wheel_front")[2], 1e-6, "l'axe de la fourche passe par le moyeu");
		// traîneau : deux patins symétriques au sol
		BbModel sled = model("traineau_mecanique");
		double[] l = sled.origin("skid_l"), r = sled.origin("skid_r");
		assertEquals(-l[0], r[0], 1e-6, "patins symétriques");
		assertTrue(l[0] > 0, "skid_l à gauche (x local > 0, -X Blockbench)");
		assertTrue(l[1] < 0.3 && r[1] < 0.3, "patins au sol");
		// char à voile : mât > vergue > voile, le mât au milieu
		BbModel voile = model("chariot_voile");
		assertTrue(under(voile, "sail", "boom") && under(voile, "boom", "mast") && under(voile, "mast", "body"), "mast > boom > sail");
		assertEquals(0.0, voile.origin("mast")[0], 1e-6, "mât dans l'axe");
		assertEquals(0.0, voile.origin("boom")[0], 1e-6, "la vergue pivote autour du mât");
		assertEquals(0.0, voile.origin("boom")[2], 1e-6, "la vergue pivote autour du mât");
		assertTrue(voile.origin("boom")[1] > 3.5, "vergue en haut du mât");
		// pas d'animal dans les modèles autonomes
		for (String id : List.of("locomobile", "moto_vapeur", "chariot_voile")) {
			assertFalse(model(id).hasBone("hitch_0"), id + " : autonome, sans attelage");
		}
	}

	private static void assertArrayEquals(double[] a, double[] b, double eps, String msg) {
		assertNotNull(a, msg);
		for (int i = 0; i < 3; i++) {
			assertEquals(a[i], b[i], eps, msg);
		}
	}

	@Test
	void fichesFollowTheSchemaAndAgreeWithTheModels() throws IOException {
		JsonObject sounds = json(ASSETS.resolve("sounds.json"));
		Set<String> keys = Set.of("id", "sorte", "modele", "taille", "echelle", "allure", "vitesse", "pas_hauteur", "places",
				"camera", "sons", "attelage", "propulsion", "voile", "terrain", "fumee");
		for (String id : IDS) {
			JsonObject f = fiche(id);
			BbModel m = model(id);
			for (String k : f.keySet()) {
				assertTrue(keys.contains(k), id + " : champ inconnu " + k);
			}
			assertEquals(id, f.get("id").getAsString());
			assertEquals("medievalships:montures/" + id, f.get("modele").getAsString());
			String sorte = f.get("sorte").getAsString();
			assertTrue(sorte.equals("attele") || sorte.equals("autonome"), id + " : sorte " + sorte);
			String allure = f.get("allure").getAsString();
			assertEquals(id.equals("traineau_mecanique") ? "patins" : "roues", allure, id + " : allure");
			JsonArray taille = f.getAsJsonArray("taille");
			assertEquals(2, taille.size());
			assertTrue(taille.get(0).getAsDouble() > 0.5 && taille.get(1).getAsDouble() > 0.5, id + " : taille");
			assertTrue(f.get("echelle").getAsDouble() > 0, id + " : echelle");
			JsonObject v = f.getAsJsonObject("vitesse");
			for (String k : List.of("pas", "course", "acceleration", "virage", "recul")) {
				assertTrue(v.has(k) && v.get(k).getAsDouble() > 0, id + " : vitesse." + k);
			}
			assertTrue(v.get("course").getAsDouble() <= 12.0, id + " : plafond de 12 b/s");
			assertTrue(v.get("pas").getAsDouble() < v.get("course").getAsDouble(), id + " : pas < course");
			assertTrue(f.get("pas_hauteur").getAsDouble() > 0, id + " : pas_hauteur");
			int places = f.get("places").getAsInt();
			assertTrue(places >= 1 && places <= 5, id + " : places");
			assertEquals(places, count(m, "seat_"), id + " : une place par repère seat_n");
			assertFalse(m.hasBone("seat_" + places), id + " : pas de repère seat en trop");
			JsonObject cam = f.getAsJsonObject("camera");
			assertTrue(cam.get("distance").getAsDouble() > 2 && cam.get("hauteur").getAsDouble() > 0.5, id + " : camera");
			JsonObject sons = f.getAsJsonObject("sons");
			for (String k : List.of("pas", "cri", "souffle", "meca")) {
				String ev = sons.get(k).getAsString();
				if (ev.startsWith("medievalships:")) {
					assertTrue(sounds.has(ev.substring("medievalships:".length())), id + " : son inexistant " + ev);
				} else {
					assertTrue(ev.startsWith("minecraft:"), id + " : son " + ev);
				}
			}
			// attelage : seulement pour la sorte attele, positions = repères hitch_n (blocs, avant vers -Z)
			if (sorte.equals("attele")) {
				JsonObject a = f.getAsJsonObject("attelage");
				assertNotNull(a, id + " : attelage");
				int n = a.get("nombre").getAsInt();
				JsonArray pos = a.getAsJsonArray("positions");
				assertEquals(n, pos.size(), id + " : une position par animal");
				assertEquals(n, count(m, "hitch_"), id + " : un repère hitch_n par animal");
				for (int i = 0; i < n; i++) {
					double[] o = m.origin("hitch_" + i);
					JsonArray p = pos.get(i).getAsJsonArray();
					// origin() est en x = -bbX/16, z = -bbZ/16 ; la fiche en Blockbench / 16, avant vers -Z
					assertEquals(-o[0], p.get(0).getAsDouble(), 1e-3, id + " : position " + i + " x");
					assertEquals(o[1], p.get(1).getAsDouble(), 1e-3, id + " : position " + i + " y");
					assertEquals(-o[2], p.get(2).getAsDouble(), 1e-3, id + " : position " + i + " z");
					assertTrue(p.get(2).getAsDouble() < -2.0, id + " : l'animal est devant le véhicule");
				}
				assertFalse(f.has("propulsion"), id + " : pas de propulsion pour un attelé");
				assertTrue(m.hasBone("shaft"), id + " : brancards ou timon");
			} else {
				assertFalse(f.has("attelage"), id + " : pas d'attelage pour un autonome");
				String p = f.get("propulsion").getAsString();
				assertTrue(p.equals("vapeur") || p.equals("moteur") || p.equals("vent"), id + " : propulsion " + p);
			}
			assertEquals(id.equals("traineau_mecanique"), f.has("terrain"), id + " : terrain seulement pour le traîneau");
			if (f.has("fumee")) {
				assertFalse(smokes(m).isEmpty(), id + " : fumée sans repère smoke_n");
			}
		}
		assertEquals("attele", fiche("chariot_marchand").get("sorte").getAsString());
		assertEquals("sanglier_mecanique", fiche("chariot_marchand").getAsJsonObject("attelage").get("animal").getAsString());
		assertEquals(1, fiche("chariot_marchand").getAsJsonObject("attelage").get("nombre").getAsInt());
		assertEquals("loup_vapeur", fiche("traineau_mecanique").getAsJsonObject("attelage").get("animal").getAsString());
		assertEquals(2, fiche("traineau_mecanique").getAsJsonObject("attelage").get("nombre").getAsInt());
		assertEquals("vapeur", fiche("locomobile").get("propulsion").getAsString());
		assertEquals("moteur", fiche("moto_vapeur").get("propulsion").getAsString());
		assertEquals("vent", fiche("chariot_voile").get("propulsion").getAsString());
		// 1.54.10 (R16) : une voile carrée (la vergue brassée de 32° au plus, pas la loi d'une bôme ; R21 : de 20° au moins)
		assertEquals("carree", fiche("chariot_voile").get("voile").getAsString());
		assertEquals(1, fiche("moto_vapeur").get("places").getAsInt());
		JsonObject t = fiche("traineau_mecanique").getAsJsonObject("terrain");
		assertEquals(1.0, t.get("neige").getAsDouble());
		assertEquals(1.0, t.get("glace").getAsDouble());
		assertTrue(t.get("ailleurs").getAsDouble() < 1.0);
	}

	@Test
	void texturesAndIconsHaveTheRightSize() throws IOException {
		for (String id : IDS) {
			BbModel m = model(id);
			BufferedImage tex = ImageIO.read(ASSETS.resolve("textures/entity/montures/" + id + ".png").toFile());
			assertNotNull(tex, id + " : texture");
			assertEquals(m.textureWidth, tex.getWidth(), id + " : largeur de la texture");
			assertEquals(m.textureHeight, tex.getHeight(), id + " : hauteur de la texture");
			BufferedImage icon = ImageIO.read(ASSETS.resolve("textures/item/montures/" + id + ".png").toFile());
			assertNotNull(icon, id + " : icône");
			assertEquals(32, icon.getWidth(), id + " : icône 32x32");
			assertEquals(32, icon.getHeight(), id + " : icône 32x32");
			int opaque = 0;
			for (int y = 0; y < 32; y++) {
				for (int x = 0; x < 32; x++) {
					if ((icon.getRGB(x, y) >>> 24) > 0) {
						opaque++;
					}
				}
			}
			assertTrue(opaque > 200 && opaque < 1024, id + " : icône détourée (" + opaque + " pixels)");
			// le .bbmodel nomme sa texture d'après l'id (le socle la cherche par convention)
			JsonArray textures = json(modelPath(id)).getAsJsonArray("textures");
			assertEquals(1, textures.size(), id + " : une texture");
			assertEquals(id + ".png", textures.get(0).getAsJsonObject().get("name").getAsString(), id + " : nom de la texture");
		}
	}
}
