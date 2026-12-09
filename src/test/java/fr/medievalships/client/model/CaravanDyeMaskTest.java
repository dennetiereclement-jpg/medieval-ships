package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;

/**
 * 1.47.0 (équipe C) : le masque des faces teignables. Les motifs du descripteur ({@code *}, {@code !} pour exclure), le
 * groupe déclaré qui rend teignables ses éléments, la règle du centre du texel ; et, pour chacune des dix caravanes, sa
 * déclaration {@code "dyeable"} trouve des tissus sur son modèle (et son modèle de loin) sans prendre les tringles.
 */
class CaravanDyeMaskTest {
	@Test
	void thePatternsAndTheGroups() {
		CaravanDyeMask m = new CaravanDyeMask(List.of("toile_*", "*rideau*", "!tringle*", " "));
		assertTrue(m.dyeable("toile_g", false));
		assertTrue(m.dyeable("TOILE_TOIT", false), "case ignored");
		assertTrue(m.dyeable("petit_rideau_d", false));
		assertFalse(m.dyeable("tringle_rideau", false), "excluded even when it matches");
		assertFalse(m.dyeable("planche", false));
		assertTrue(m.dyeable("planche", true), "in a declared group");
		assertFalse(m.dyeable("tringle_2", true), "excluded even in a declared group");
		assertTrue(m.groupDyeable("toile_arriere"));
		assertFalse(m.isEmpty());
		assertTrue(new CaravanDyeMask(List.of("!tout")).isEmpty());
		assertTrue(CaravanDyeMask.glob("a.b*").matcher("a.bcd").matches());
		assertFalse(CaravanDyeMask.glob("a.b*").matcher("axbcd").matches(), "a dot is a dot");
	}

	@Test
	void theTexelCentreRule() {
		boolean[] mask = new boolean[4 * 4];
		assertTrue(CaravanDyeMask.fill(mask, 4, 4, 0.4, 0.4, 2.6, 1.6));
		// centres 0.5, 1.5, 2.5 in x; 0.5, 1.5 in y
		assertEquals(6, CaravanDyeMask.count(mask));
		assertFalse(CaravanDyeMask.fill(new boolean[16], 4, 4, 0.6, 0.6, 1.4, 1.4), "no centre inside");
		assertFalse(CaravanDyeMask.fill(new boolean[16], 4, 4, 5, 5, 9, 9), "out of the image");
	}

	@Test
	void aSmallModelGivesItsFacesTexels() {
		String json = "{\"resolution\":{\"width\":16,\"height\":16},\"textures\":[{\"uv_width\":16,\"uv_height\":16}],"
				+ "\"elements\":["
				+ "{\"name\":\"toile_g\",\"uuid\":\"a\",\"faces\":{\"north\":{\"uv\":[0,0,4,4],\"texture\":0},\"south\":{\"uv\":[0,0,0,0],\"texture\":null}}},"
				+ "{\"name\":\"planche\",\"uuid\":\"b\",\"faces\":{\"north\":{\"uv\":[8,8,12,12],\"texture\":0}}},"
				+ "{\"name\":\"bout\",\"uuid\":\"c\",\"faces\":{\"up\":{\"uv\":[12,0,16,2],\"texture\":0}}}],"
				+ "\"outliner\":[{\"name\":\"caisse\",\"children\":[\"a\",\"b\",{\"name\":\"tissu_haut\",\"children\":[\"c\"]}]}]}";
		JsonObject model = JsonParser.parseString(json).getAsJsonObject();
		// the image twice the uv size: each uv unit is 2 x 2 texels
		boolean[] mask = new boolean[32 * 32];
		int faces = new CaravanDyeMask(List.of("toile_*", "tissu_*")).add(model, 0, mask, 32, 32);
		assertEquals(2, faces, "the canvas and the element of the declared group");
		assertEquals(8 * 8 + 8 * 4, CaravanDyeMask.count(mask));
		assertTrue(mask[0] && mask[7 * 32 + 7] && !mask[8]);
		assertFalse(mask[16 * 32 + 16], "the plank is left");
		assertEquals(0, new CaravanDyeMask(List.of("toile_*")).add(model, 1, new boolean[32 * 32], 32, 32), "another texture");
	}

	@Test
	void everyCaravanFindsItsCloth() {
		int checked = 0;
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanSpecs.get(t);
			JsonObject full = CaravanRigidGroupTest.resource("/assets/medievalships/" + t.modelPath());
			if (full == null) {
				continue;
			}
			assertFalse(spec.dyeable().isEmpty(), t.id() + ": its descriptor declares what dyes");
			CaravanDyeMask dm = new CaravanDyeMask(spec.dyeable());
			JsonObject tex = full.getAsJsonArray("textures").get(0).getAsJsonObject();
			int w = tex.has("width") ? tex.get("width").getAsInt() : 256, h = tex.has("height") ? tex.get("height").getAsInt() : 256;
			boolean[] mask = new boolean[w * h];
			int faces = dm.add(full, 0, mask, w, h);
			assertTrue(faces >= 8, t.id() + ": cloth faces " + faces);
			int texels = CaravanDyeMask.count(mask);
			assertTrue(texels > 200 && texels < w * h / 2, t.id() + ": cloth texels " + texels + " of " + w * h);
			JsonObject lod = CaravanRigidGroupTest.resource("/assets/medievalships/" + t.lodModelPath());
			if (lod != null) {
				assertTrue(dm.add(lod, 0, new boolean[w * h], w, h) > 0, t.id() + ": the level of detail has cloth too");
			}
			// no rod among them
			for (var e : full.getAsJsonArray("elements")) {
				String name = e.getAsJsonObject().has("name") ? e.getAsJsonObject().get("name").getAsString() : "";
				if (name.startsWith("tringle")) {
					assertFalse(dm.dyeable(name, true), t.id() + ": " + name);
				}
			}
			checked++;
		}
		assertNotNull(CaravanSpecs.get(CaravanType.ROYALE));
		assertTrue(checked >= 10, "the ten caravans: " + checked);
	}

	@Test
	void theFinerySitsOnTheHorseBones() {
		JsonObject horse = CaravanRigidGroupTest.resource("/assets/medievalships/models/entity/caravane_cheval.bbmodel");
		JsonObject parure = CaravanRigidGroupTest.resource("/assets/medievalships/models/entity/caravane_parure.bbmodel");
		assertNotNull(parure);
		org.junit.jupiter.api.Assumptions.assumeTrue(horse != null, "the fallback horse");
		BbModel h = new BbModel(horse, null, null);
		HorseRig rig = new HorseRig(h, 1.0, false);
		BbModel p = new BbModel(parure, null, null);
		HorseRig.Armor fit = rig.attach(p);
		assertEquals(List.of(), fit.unmatched);
		assertEquals(List.of("Skull", "MainNeck1", "FrontLeft", "FrontRight"), fit.parts.stream().map(b -> b.name).toList());
		assertEquals(5, p.textureCount(), "plume, three flowers, bells");
		// the plume above the head at rest
		BbModel.Pose rest = h.newPose();
		rig.pose(rest, List.of());
		double[] head = CaravanModelTest.horseExtent(rig, rest, "Skull");
		double[] plume = CaravanModelTest.partExtent(rig, fit, 0, rest);
		assertTrue(plume[4] > head[4] + 0.15, "the plume stands over the head: " + plume[4] + " / " + head[4]);
	}
}
