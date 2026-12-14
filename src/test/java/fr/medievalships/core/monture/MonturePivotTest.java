package fr.medievalships.core.monture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * 1.54.0 (équipe R) : le pivot des véhicules et la boîte de leur corps ne dépendent pas des brancards ni du timon. Le pivot
 * est sur l'essieu arrière réel (l'essieu unique d'une charrette, la roue arrière d'une moto), à une place fixe sur les
 * patins d'un traîneau ; la boîte du corps s'arrête à la caisse, les bêtes gardent les leurs.
 */
class MonturePivotTest {
	static final Path FICHES = Path.of("src/main/resources/data/medievalships/montures");
	static final Path MODELS = Path.of("src/main/resources/assets/medievalships/models/entity/montures");
	static final String[] VEHICULES = {"chariot_bache", "chariot_grue", "chariot_marchand", "chariot_voile", "charrette_voyage", "diligence_imperiale",
			"fourgon_blinde", "locomobile", "moto_vapeur", "traineau_mecanique"};

	static MontureFiche fiche(String id) throws IOException {
		return MontureFiche.parse(id, Files.readString(FICHES.resolve(id + ".json"), StandardCharsets.UTF_8));
	}

	static JsonObject json(String id) throws IOException {
		return JsonParser.parseString(Files.readString(MODELS.resolve(id + ".bbmodel"), StandardCharsets.UTF_8)).getAsJsonObject();
	}

	/** Les valeurs de la monture, avec ses bêtes. */
	static MontureMotion.Params params(MontureFiche f, MontureModelInfo info) throws IOException {
		MontureFiche af = null;
		MontureModelInfo ai = null;
		if (f.animaux() > 0) {
			af = fiche(f.attelage().animal());
			ai = MontureModelInfo.of(json(af.id()), af.echelle());
		}
		return MontureMotion.Params.of(f, f.vitesse(), info, af, ai, null);
	}

	/** Le modèle aux brancards et au timon allongés de {@code px} pixels vers l'avant (les cubes de shaft, shaft_* et de ce qu'ils portent). */
	static JsonObject allonge(JsonObject root, double px) {
		JsonObject copy = root.deepCopy();
		Set<String> cubes = new HashSet<>();
		for (JsonElement e : copy.getAsJsonArray("outliner")) {
			if (e.isJsonObject()) {
				collect(e.getAsJsonObject(), false, cubes);
			}
		}
		for (JsonElement e : copy.getAsJsonArray("elements")) {
			JsonObject el = e.getAsJsonObject();
			if (el.has("uuid") && cubes.contains(el.get("uuid").getAsString())) {
				JsonArray from = el.getAsJsonArray("from"), to = el.getAsJsonArray("to");
				// l'avant est vers -Z dans Blockbench : la face avant du cube avance
				if (from.get(2).getAsDouble() <= to.get(2).getAsDouble()) {
					from.set(2, new com.google.gson.JsonPrimitive(from.get(2).getAsDouble() - px));
				} else {
					to.set(2, new com.google.gson.JsonPrimitive(to.get(2).getAsDouble() - px));
				}
			}
		}
		return copy;
	}

	private static void collect(JsonObject g, boolean shaft, Set<String> out) {
		String name = g.has("name") ? g.get("name").getAsString().toLowerCase(Locale.ROOT) : "";
		boolean in = shaft || name.equals("shaft") || name.startsWith("shaft_");
		if (!g.has("children")) {
			return;
		}
		for (JsonElement c : g.getAsJsonArray("children")) {
			if (c.isJsonObject()) {
				collect(c.getAsJsonObject(), in, out);
			} else if (in) {
				out.add(c.getAsString());
			}
		}
	}

	/** Les pivots {x, y, z} des groupes wheel_* les plus extérieurs, lus à part dans le JSON (repère du jeu, blocs). */
	static List<double[]> roues(JsonObject root, double k) {
		List<double[]> out = new ArrayList<>();
		for (JsonElement e : root.getAsJsonArray("outliner")) {
			if (e.isJsonObject()) {
				roues(e.getAsJsonObject(), k, out);
			}
		}
		return out;
	}

	private static void roues(JsonObject g, double k, List<double[]> out) {
		String name = g.has("name") ? g.get("name").getAsString().toLowerCase(Locale.ROOT) : "";
		if (name.startsWith("wheel_")) {
			JsonArray o = g.getAsJsonArray("origin");
			out.add(new double[] {-o.get(0).getAsDouble() / 16 * k, o.get(1).getAsDouble() / 16 * k, -o.get(2).getAsDouble() / 16 * k});
			return;
		}
		if (g.has("children")) {
			for (JsonElement c : g.getAsJsonArray("children")) {
				if (c.isJsonObject()) {
					roues(c.getAsJsonObject(), k, out);
				}
			}
		}
	}

	@Test
	void lePivotEtLaBoiteNeBougentPasQuandOnAllongeLesBrancards() throws IOException {
		int avecTimon = 0;
		for (String id : VEHICULES) {
			MontureFiche f = fiche(id);
			JsonObject root = json(id);
			MontureModelInfo court = MontureModelInfo.of(root, f.echelle());
			if (!court.has("shaft")) {
				continue;
			}
			avecTimon++;
			MontureModelInfo longs = MontureModelInfo.of(allonge(root, 24), f.echelle());
			assertTrue(longs.length() > court.length() + 1.4, id + " : les brancards allongés d'un bloc et demi (" + court.length() + " → " + longs.length() + ")");
			MontureMotion.Params a = params(f, court), b = params(f, longs);
			assertEquals(a.pivotZ, b.pivotZ, 1e-9, id + " : le pivot ne bouge pas");
			assertEquals(a.boxes.size(), b.boxes.size());
			for (int i = 0; i < a.boxes.size(); i++) {
				for (int c = 0; c < 6; c++) {
					assertEquals(a.boxes.get(i)[c], b.boxes.get(i)[c], 1e-9, id + " : la boîte " + i + " ne bouge pas");
				}
			}
			assertEquals(court.bodyLength(), longs.bodyLength(), 1e-9, id + " : le corps garde sa longueur");
		}
		assertEquals(7, avecTimon, "les sept véhicules attelés ont des brancards ou un timon");
	}

	@Test
	void lePivotEstSurLEssieuArriere() throws IOException {
		for (String id : VEHICULES) {
			MontureFiche f = fiche(id);
			if (f.allure() != MontureFiche.Allure.ROUES) {
				continue;
			}
			JsonObject root = json(id);
			MontureModelInfo info = MontureModelInfo.of(root, f.echelle());
			List<double[]> roues = roues(root, f.echelle());
			assertTrue(roues.size() >= 2, id + " : des roues");
			double arriere = Double.MAX_VALUE;
			for (double[] r : roues) {
				arriere = Math.min(arriere, r[2]);
			}
			int surLEssieu = 0;
			for (double[] r : roues) {
				if (r[2] < arriere + 0.15) {
					surLEssieu++;
				}
			}
			double pivot = params(f, info).pivotZ;
			assertEquals(arriere, pivot, 0.02, id + " : le pivot sur l'essieu arrière");
			assertEquals(pivot, MontureMotion.pivotZ(f, info), 1e-12);
			if (id.equals("moto_vapeur")) {
				assertEquals(1, surLEssieu, "la moto : sa roue arrière");
			} else {
				assertEquals(2, surLEssieu, id + " : les deux roues de l'essieu arrière");
			}
		}
		// la charrette n'a qu'un essieu : c'est lui
		MontureFiche c = fiche("charrette_voyage");
		MontureModelInfo ci = MontureModelInfo.of(json(c.id()), c.echelle());
		assertEquals(2, ci.wheelCenters().size());
		for (double[] w : ci.wheelCenters().values()) {
			assertEquals(w[2], MontureMotion.pivotZ(c, ci), 1e-9, "la charrette : son essieu unique");
		}
	}

	@Test
	void lePivotDuTraineauResteSurSesPatins() throws IOException {
		MontureFiche f = fiche("traineau_mecanique");
		MontureModelInfo info = MontureModelInfo.of(json(f.id()), f.echelle());
		double[] skid = info.skidSpan();
		assertNotNull(skid);
		assertTrue(info.wheelCenters().isEmpty());
		double pivot = MontureMotion.pivotZ(f, info);
		assertEquals((skid[0] + skid[1]) / 2 - MontureMotion.PIVOT_BACK * (skid[1] - skid[0]), pivot, 1e-9, "l'ancienne règle, sur les patins seuls");
		assertTrue(pivot > skid[0] && pivot < skid[1], "sur les patins : " + pivot);
		// des patins décalés : le pivot les suit, d'autant
		JsonObject root = json(f.id());
		for (JsonElement e : root.getAsJsonArray("elements")) {
			JsonObject el = e.getAsJsonObject();
			for (String key : new String[] {"from", "to"}) {
				JsonArray a = el.getAsJsonArray(key);
				a.set(2, new com.google.gson.JsonPrimitive(a.get(2).getAsDouble() - 8));
			}
		}
		MontureModelInfo moved = MontureModelInfo.of(root, f.echelle());
		assertEquals(pivot + 0.5 * f.echelle(), MontureMotion.pivotZ(f, moved), 1e-9, "tout avancé d'un demi-bloc : le pivot aussi");
	}

	@Test
	void laBoiteDuCorpsSArreteALaCaisseEtLesBetesGardentLesLeurs() throws IOException {
		for (String id : VEHICULES) {
			MontureFiche f = fiche(id);
			MontureModelInfo info = MontureModelInfo.of(json(id), f.echelle());
			MontureMotion.Params p = params(f, info);
			double[] box = p.boxes.get(0), body = info.bodyBounds();
			assertEquals(1 + f.animaux(), p.boxes.size(), id + " : le corps et chaque bête");
			assertEquals(body[5], box[5], 1e-9, id + " : l'avant de la boîte, celui du corps");
			assertEquals(body[2], box[2], 1e-9, id + " : l'arrière de la boîte, celui du corps");
			if (!info.has("shaft")) {
				assertEquals(info.length(), info.bodyLength(), 1e-9, id + " : sans brancard, le corps est tout le modèle");
				continue;
			}
			assertTrue(info.bounds()[5] > box[5] + 0.5, id + " : les brancards dépassent la boîte du corps");
			for (double[] pos : MontureMotion.animalPositions(f, info)) {
				assertTrue(pos[2] > box[5], id + " : la bête devant la caisse, pas dedans (" + pos[2] + " / " + box[5] + ")");
			}
		}
	}

	/**
	 * 1.54.0 (R5) : les bêtes attelées tournent autour du pivot du véhicule, derrière elles de leur place moins le pivot (jusqu'en
	 * 1.54.0, -z de leur place : toujours 0, puisqu'elles sont devant) ; il ne bouge pas avec les brancards.
	 */
	@Test
	void lePivotDesBetesAtteleesEstDerriereElles() throws IOException {
		int attelees = 0;
		for (String id : VEHICULES) {
			MontureFiche f = fiche(id);
			JsonObject root = json(id);
			MontureModelInfo info = MontureModelInfo.of(root, f.echelle());
			double d = MontureMotion.animalTurnPivot(f, info);
			if (f.animaux() == 0) {
				assertEquals(0, d, 0, id + " : sans bête");
				continue;
			}
			attelees++;
			double z = MontureMotion.animalPositions(f, info).get(0)[2];
			assertEquals(z - MontureMotion.pivotZ(f, info), d, 1e-12, id);
			assertTrue(d > 3 && d < 7, id + " : les bêtes à " + d + " blocs devant le pivot");
			MontureModelInfo longs = MontureModelInfo.of(allonge(root, 24), f.echelle());
			assertEquals(d, MontureMotion.animalTurnPivot(f, longs), 1e-9, id + " : les brancards allongés n'y changent rien");
		}
		assertEquals(7, attelees);
		MontureFiche c = fiche("charrette_voyage");
		assertEquals(3.4 + 0.48, MontureMotion.animalTurnPivot(c, MontureModelInfo.of(json(c.id()), c.echelle())), 0.01, "le cheval de la charrette");
	}

	@Test
	void sansRoueNiPatinLAncienneRegle() {
		// un véhicule fait d'une seule caisse et un animal
		String model = "{\"elements\": [{\"uuid\": \"c\", \"from\": [-8, 0, -24], \"to\": [8, 16, 40]}], \"outliner\": [{\"name\": \"root\", \"origin\": [0, 0, 0],"
				+ " \"children\": [{\"name\": \"body\", \"origin\": [0, 0, 0], \"children\": [\"c\"]}]}]}";
		MontureFiche v = MontureFiche.parse("caisse", "{\"sorte\": \"autonome\", \"allure\": \"roues\", \"propulsion\": \"moteur\"}");
		MontureModelInfo info = MontureModelInfo.parse(model, 1.0);
		assertNotNull(info);
		assertTrue(info.wheelCenters().isEmpty());
		assertNull(info.skidSpan());
		assertTrue(Double.isNaN(info.rearAxleZ()));
		// z du jeu : de -2,5 à 1,5 (l'avant vers +z) ; centre -0,5, longueur 4
		double cz = -0.5, len = 4;
		assertEquals(cz - MontureMotion.PIVOT_BACK * len, MontureMotion.pivotZ(v, info), 1e-9);
		MontureFiche a = MontureFiche.parse("bete", "{\"sorte\": \"animal\"}");
		assertEquals(cz, MontureMotion.pivotZ(a, info), 1e-9, "un animal : le centre de son corps");
	}

	@Test
	void lEssieuArriereDesRoues() {
		assertEquals(-1.15, MontureModelInfo.rearAxle(new double[] {1.1, 1.1, -1.15, -1.15}), 1e-12);
		assertEquals(-1.16, MontureModelInfo.rearAxle(new double[] {-1.15, -1.17, 1.3}), 1e-12, "deux roues un peu décalées : leur milieu");
		assertEquals(-0.48, MontureModelInfo.rearAxle(new double[] {-0.48, -0.48}), 1e-12);
		assertEquals(-1.2, MontureModelInfo.rearAxle(new double[] {1.2, -1.2, Double.NaN}), 1e-12);
		assertTrue(Double.isNaN(MontureModelInfo.rearAxle(new double[0])));
		assertTrue(Double.isNaN(MontureModelInfo.rearAxle(new double[] {Double.NaN})));
	}

	@Test
	void unTimonCacheNEntrePasDansLeCorpsMaisResteDansLEncombrement() {
		// la caisse de -1 à 1 bloc, un timon de 1 à 3 blocs devant (vers -Z dans Blockbench), une chaîne portée par le timon
		String model = "{\"elements\": [{\"uuid\": \"c\", \"from\": [-8, 4, -16], \"to\": [8, 16, 16]},"
				+ " {\"uuid\": \"t\", \"from\": [-1, 6, -48], \"to\": [1, 8, -16]}, {\"uuid\": \"k\", \"from\": [-1, 2, -56], \"to\": [1, 3, -40]}],"
				+ " \"outliner\": [{\"name\": \"root\", \"origin\": [0, 0, 0], \"children\": [{\"name\": \"body\", \"origin\": [0, 0, 0], \"children\": [\"c\","
				+ " {\"name\": \"shaft\", \"origin\": [0, 7, -16], \"children\": [\"t\", {\"name\": \"chain_0\", \"origin\": [0, 3, -40], \"children\": [\"k\"]}]}]}]}]}";
		MontureModelInfo info = MontureModelInfo.parse(model, 1.0);
		assertNotNull(info);
		assertEquals(-1, info.bodyBounds()[2], 1e-9);
		assertEquals(1, info.bodyBounds()[5], 1e-9, "le corps s'arrête à la caisse");
		assertEquals(0.25, info.bodyBounds()[1], 1e-9, "la chaîne basse du timon n'abaisse pas le corps");
		assertEquals(3.5, info.bounds()[5], 1e-9, "l'encombrement garde le timon et sa chaîne");
		assertEquals(Map.of(), info.wheelCenters());
	}
}
