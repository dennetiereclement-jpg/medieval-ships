package fr.medievalships.client.model;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.IOException;

import org.junit.jupiter.api.Test;

import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureMotion;

/**
 * 1.54.0 (équipe R) : le rendu braque les roues avant depuis le même pivot que celui autour duquel le serveur fait tourner le
 * véhicule (son essieu arrière) : les roues arrière roulent sans glisser, les roues avant visent le centre du virage.
 */
class MontureEssieuTest {
	static final String[] ROUES = {"chariot_bache", "chariot_grue", "chariot_marchand", "chariot_voile", "charrette_voyage", "diligence_imperiale",
			"fourgon_blinde", "locomobile", "moto_vapeur"};

	@Test
	void leRenduEtLeServeurOntLeMemePivot() throws IOException {
		for (String id : ROUES) {
			MontureRouesTest.V v = MontureRouesTest.vehicule(id);
			assertEquals(MontureFiche.Allure.ROUES, v.fiche().allure(), id);
			assertEquals(MontureMotion.pivotZ(v.fiche(), v.info()), v.roues().axleZ, 1e-6, id + " : le pivot du rendu, celui du serveur");
		}
	}

	@Test
	void lesRouesAvantVisentLeCentreDuVirage() throws IOException {
		MontureRouesTest.V v = MontureRouesTest.vehicule("chariot_bache");
		MontureRoues ro = v.roues();
		MontureRig.State s = new MontureRig.State();
		s.speed = 0.15;
		s.turn = 1.0; // degrés par tick, à droite (un cercle de 8,6 blocs)
		s.steer = 1;
		double om = Math.toRadians(s.turn);
		for (int i = 0; i < ro.steerZ.length; i++) {
			// le centre du virage est sur la ligne de l'essieu arrière, à v/ω de côté
			double want = Math.toDegrees(Math.atan(om * (ro.steerZ[i] - ro.axleZ) / (s.speed + om * ro.steerX[i])));
			assertTrue(Math.abs(want) < MontureRig.STEER_MAX, "sous la borne : " + want);
			assertEquals(want, ro.steer(i, s), 1e-9);
			assertTrue(want > 5, "à droite (positif), depuis l'essieu arrière (2,25 blocs devant lui) : " + want);
		}
	}
}
