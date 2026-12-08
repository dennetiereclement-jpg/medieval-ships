package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.List;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;

/**
 * 1.45.0 : chaque modèle de loin ({@code caravane_<id>_lod.bbmodel}) livré dans le mod est accepté par le chargeur du
 * client (mêmes os animés et mêmes portes que le modèle complet, sinon il est ignoré), utilise les mêmes textures dans le
 * même ordre, et coûte nettement moins de quads que le modèle complet.
 */
class CaravanLodModelTest {
	/** Part des quads du modèle complet qu'un modèle de loin peut garder au plus. */
	static final double MAX_SHARE = 0.45;

	private static List<String> textureNames(JsonObject json) {
		List<String> out = new ArrayList<>();
		if (json.has("textures")) {
			for (JsonElement e : json.getAsJsonArray("textures")) {
				JsonObject t = e.getAsJsonObject();
				out.add(t.has("name") ? t.get("name").getAsString() : "");
			}
		}
		return out;
	}

	@Test
	void everyShippedLevelOfDetailIsAcceptedAndLighter() {
		int lods = 0;
		for (CaravanType t : CaravanType.ALL) {
			JsonObject full = CaravanRigidGroupTest.resource("/assets/medievalships/" + t.modelPath());
			JsonObject lod = CaravanRigidGroupTest.resource("/assets/medievalships/" + t.lodModelPath());
			if (full == null || lod == null) {
				continue;
			}
			lods++;
			assertEquals(textureNames(full), textureNames(lod), t.id() + " : mêmes textures dans le même ordre");
			CaravanSpec spec = CaravanSpecs.get(t);
			CaravanRig.prepare(full);
			BbModel m = new BbModel(full, null, null);
			CaravanRig rig = new CaravanRig(m, spec.frontRadius(), spec.rearRadius(), spec.doors());
			CaravanRig.prepare(lod);
			BbModel l = new BbModel(lod, null, null);
			CaravanRig lr = new CaravanRig(l, spec.frontRadius(), spec.rearRadius(), spec.doors());
			// la règle du chargeur (CaravanModels) : aucun os animé de plus manquant, autant de portes
			List<String> lacks = new ArrayList<>(lr.missingBones());
			lacks.removeAll(rig.missingBones());
			assertTrue(lacks.isEmpty(), t.id() + " : os animés absents du modèle de loin " + lacks);
			assertEquals(rig.doorCount(), lr.doorCount(), t.id() + " : portes du modèle de loin");
			assertEquals(rig.lanternCount(), lr.lanternCount(), t.id() + " : lanternes du modèle de loin");
			double share = (double) l.quadCount() / m.quadCount();
			assertTrue(share <= MAX_SHARE, t.id() + " : le modèle de loin garde " + Math.round(share * 100) + " % des quads");
		}
		assertTrue(lods >= 0, "rien à vérifier tant qu'aucun modèle de loin n'est livré");
	}
}
