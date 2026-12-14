package fr.medievalships.core.monture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/**
 * 1.54.0 (équipe R) : ce que soulèvent les roues et les patins ({@link MontureSillage}) : la poussière sur la terre sèche, le
 * sable et le gravier (pas sous la pluie), la neige, les éclaboussures d'un gué, rien sur la pierre ni le bois ; un débit qui
 * suit la vitesse ; le plafond de chaque véhicule et le budget de tous à chaque tick.
 */
public class MontureSillageTest {
	@Test
	void laParticuleSelonLeSol() {
		for (String b : new String[] {"minecraft:sand", "minecraft:red_sand", "minecraft:dirt", "minecraft:coarse_dirt", "minecraft:dirt_path",
				"minecraft:gravel", "minecraft:podzol", "minecraft:farmland", "minecraft:rooted_dirt"}) {
			assertEquals(MontureSillage.Sol.POUSSIERE, MontureSillage.sol(b, false, false), b);
			assertEquals(MontureSillage.Sol.RIEN, MontureSillage.sol(b, false, true), b + " mouillé : pas de poussière");
			assertTrue(MontureSillage.couleur(b) != 0, b + " : la couleur de sa poussière");
		}
		for (String b : new String[] {"minecraft:snow", "minecraft:snow_block", "minecraft:powder_snow"}) {
			assertEquals(MontureSillage.Sol.NEIGE, MontureSillage.sol(b, false, false), b);
			assertEquals(MontureSillage.Sol.NEIGE, MontureSillage.sol(b, false, true), b + " sous la neige qui tombe");
		}
		for (String b : new String[] {"minecraft:stone", "minecraft:cobblestone", "minecraft:stone_bricks", "minecraft:oak_planks", "minecraft:spruce_slab",
				"minecraft:oak_log", "minecraft:grass_block", "minecraft:ice", "minecraft:packed_ice", "minecraft:sandstone", "minecraft:mud",
				"minecraft:deepslate", "minecraft:water", "minecraft:air", "", null}) {
			assertEquals(MontureSillage.Sol.RIEN, MontureSillage.sol(b, false, false), String.valueOf(b));
		}
		assertEquals(0, MontureSillage.couleur("minecraft:stone"));
		// un gué : quel que soit le fond
		assertEquals(MontureSillage.Sol.EAU, MontureSillage.sol("minecraft:stone", true, false));
		assertEquals(MontureSillage.Sol.EAU, MontureSillage.sol("minecraft:sand", true, true));
	}

	@Test
	void leDebitSuitLaVitesse() {
		for (MontureSillage.Sol s : MontureSillage.Sol.values()) {
			for (boolean patin : new boolean[] {false, true}) {
				assertEquals(0, MontureSillage.debit(s, patin, 0), 1e-12);
				assertEquals(0, MontureSillage.debit(s, patin, MontureSillage.V_MIN - 0.01), 1e-12, s + " : rien au pas lent");
				double last = 0;
				for (double v = 0; v <= 20; v += 0.25) {
					double d = MontureSillage.debit(s, patin, v);
					assertTrue(d >= last - 1e-12, s + " croît avec la vitesse");
					assertEquals(d, MontureSillage.debit(s, patin, -v), 1e-12, "en reculant aussi");
					last = d;
				}
				assertEquals(MontureSillage.debit(s, patin, MontureSillage.V_PLEIN), MontureSillage.debit(s, patin, 30), 1e-12, "plein au-delà");
				if (s == MontureSillage.Sol.RIEN) {
					assertEquals(0, last, 1e-12, "rien sur la pierre ni le bois");
				} else {
					assertTrue(last > 0 && last <= 10, s + " : " + last);
				}
			}
		}
		assertTrue(MontureSillage.debit(MontureSillage.Sol.NEIGE, true, 6) > MontureSillage.debit(MontureSillage.Sol.NEIGE, false, 6), "les patins soulèvent plus de neige");
		assertEquals(0, MontureSillage.debit(null, false, 6), 1e-12);
		assertEquals(0, MontureSillage.debit(MontureSillage.Sol.EAU, false, Double.NaN), 1e-12);
	}

	@Test
	void lePlafondDeChaqueVehicule() {
		assertEquals(16, MontureSillage.plafond(16, 1), 1e-12);
		assertEquals(MontureSillage.PLAFOND, MontureSillage.plafond(80, 1), 1e-12, "au plus le plafond, quel que soit le réglage");
		assertEquals(8, MontureSillage.plafond(16, 0.5), 1e-12, "les particules « réduites » du jeu : moitié");
		assertEquals(0, MontureSillage.plafond(0, 1), 1e-12);
		assertEquals(0, MontureSillage.plafond(16, 0), 1e-12);
		// une seconde (20 ticks) à un débit bien au-delà du plafond : le plafond, pas plus
		MontureSillage.Etat e = new MontureSillage.Etat();
		int total = 0, most = 0;
		for (int t = 0; t < 200; t++) {
			int n = MontureSillage.tick(e, 500, 16);
			total += n;
			most = Math.max(most, n);
		}
		assertEquals(160, total, 1, "16 par seconde pendant 10 s");
		assertTrue(most <= 1, "pas de bouffée : " + most);
		// sous le plafond : le débit
		e.reset();
		total = 0;
		for (int t = 0; t < 200; t++) {
			total += MontureSillage.tick(e, 5, 16);
		}
		assertEquals(50, total, 1);
		// un débit nul oublie la dette
		MontureSillage.tick(e, 10, 16);
		assertEquals(0, MontureSillage.tick(e, 0, 16));
		assertEquals(0, MontureSillage.tick(e, 0.5, 16), "une fraction de particule : rien encore");
		assertEquals(0, MontureSillage.tick(e, Double.NaN, 16));
		// les appuis servis tour à tour
		int[] seen = new int[4];
		for (int k = 0; k < 40; k++) {
			seen[e.suivant(4)]++;
		}
		for (int s : seen) {
			assertEquals(10, s);
		}
		assertEquals(0, e.suivant(0));
	}

	@Test
	void leBudgetDeTousLesVehiculesAChaqueTick() {
		MontureSillage.Budget b = new MontureSillage.Budget();
		int given = 0;
		for (int v = 0; v < 10; v++) {
			given += b.prendre(100, 3); // dix véhicules qui en veulent trois chacun au même tick
		}
		assertEquals(MontureSillage.BUDGET_TICK, given, "au plus le budget à chaque tick");
		assertEquals(0, b.prendre(100, 5));
		assertEquals(3, b.prendre(101, 3), "remis au tick suivant");
		assertEquals(0, b.prendre(101, -2));
		assertTrue(MontureSillage.BUDGET_TICK * 20 <= 240, "au plus 240 particules de roues par seconde pour tout un client");
	}
}
