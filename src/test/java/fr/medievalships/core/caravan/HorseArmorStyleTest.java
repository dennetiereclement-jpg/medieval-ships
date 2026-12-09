package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.List;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The horse's armour chosen by its owner (1.48.0, team C, {@code /caravane armure}): the words, the saved and synced text,
 * which barding each caravan's horse wears, the names in both languages.
 */
class HorseArmorStyleTest {
	@Test
	void theWordsThePlayerTypes() {
		assertEquals(HorseArmorStyle.Choice.AUTO, HorseArmorStyle.parse("auto"));
		assertEquals(HorseArmorStyle.Choice.AUTO, HorseArmorStyle.parse("Automatique"));
		assertEquals(HorseArmorStyle.Choice.AUTO, HorseArmorStyle.parse(""));
		assertEquals(HorseArmorStyle.Choice.NONE, HorseArmorStyle.parse("aucune"));
		assertEquals(HorseArmorStyle.Choice.NONE, HorseArmorStyle.parse("rien"));
		assertEquals(HorseArmorStyle.Choice.NONE, HorseArmorStyle.parse("none"));
		for (CaravanType t : CaravanType.ALL) {
			HorseArmorStyle.Choice c = HorseArmorStyle.Choice.of(t);
			assertEquals(c, HorseArmorStyle.parse(t.id()), t.id());
			assertEquals(c, HorseArmorStyle.parse(HorseArmorStyle.styleFr(t)), "its French name: " + HorseArmorStyle.styleFr(t));
			assertEquals(c, HorseArmorStyle.parse(HorseArmorStyle.styleEn(t)), "its English name: " + HorseArmorStyle.styleEn(t));
			assertEquals(c, HorseArmorStyle.parse("barde_" + t.id()), t.id());
		}
		assertEquals(HorseArmorStyle.Choice.of(CaravanType.CHASSEUR_DRAGONS), HorseArmorStyle.parse("Chasseur-de-dragons"),
				"case, hyphens and the \"de\" ignored");
		assertEquals(HorseArmorStyle.Choice.of(CaravanType.INGENIEUR), HorseArmorStyle.parse("ingénieur"), "accents ignored");
		assertEquals(HorseArmorStyle.Choice.of(CaravanType.GUERRIER), HorseArmorStyle.parse("Barde du guerrier"));
		assertNull(HorseArmorStyle.parse("licorne"), "not a style");
		List<String> words = HorseArmorStyle.words();
		assertEquals(12, words.size());
		assertEquals(List.of("auto", "aucune"), words.subList(0, 2));
		for (String w : words) {
			assertNotNull(HorseArmorStyle.parse(w), "every word offered is understood: " + w);
		}
	}

	@Test
	void theSavedTextAndWhatEachHorseWears() {
		assertEquals("", HorseArmorStyle.Choice.AUTO.encode());
		assertEquals("aucune", HorseArmorStyle.Choice.NONE.encode());
		for (CaravanType t : CaravanType.ALL) {
			HorseArmorStyle.Choice c = HorseArmorStyle.Choice.of(t);
			assertEquals(t.id(), c.encode());
			assertEquals(c, HorseArmorStyle.Choice.decode(c.encode()), "saved and read back");
			assertFalse(c.isAuto());
			// a style chosen: every caravan's horse wears it
			for (CaravanType caravan : CaravanType.ALL) {
				assertEquals(t, c.armorFor(caravan));
				assertEquals(caravan, HorseArmorStyle.Choice.AUTO.armorFor(caravan), "automatic: each caravan its own barding");
				assertNull(HorseArmorStyle.Choice.NONE.armorFor(caravan), "none: a bare horse");
			}
		}
		assertEquals(HorseArmorStyle.Choice.NONE, HorseArmorStyle.Choice.decode("aucune"));
		assertEquals(HorseArmorStyle.Choice.AUTO, HorseArmorStyle.Choice.decode(""));
		assertEquals(HorseArmorStyle.Choice.AUTO, HorseArmorStyle.Choice.decode(null));
		assertEquals(HorseArmorStyle.Choice.AUTO, HorseArmorStyle.Choice.decode("n'importe quoi"), "unreadable: automatic");
		assertTrue(HorseArmorStyle.Choice.AUTO.isAuto());
		assertFalse(HorseArmorStyle.Choice.NONE.isAuto());
		assertEquals(HorseArmorStyle.Choice.AUTO, HorseArmorStyle.Choice.of(null));
		assertNull(new HorseArmorStyle.Choice(CaravanType.ROYALE, true).style(), "none wins over a style");
	}

	@Test
	void theNamesInBothLanguages() throws Exception {
		JsonObject fr = lang("fr_fr"), en = lang("en_us");
		Set<String> keys = new HashSet<>(List.of("medievalships.caravane.cheval.fiche_armure", "medievalships.caravane.armure.actuelle",
				"medievalships.caravane.armure.choisie", "medievalships.caravane.armure.inconnue", "medievalships.caravane.armure.liste",
				"medievalships.caravane.armure.interdite"));
		keys.add(HorseArmorStyle.nameKey(HorseArmorStyle.Choice.AUTO));
		keys.add(HorseArmorStyle.nameKey(HorseArmorStyle.Choice.NONE));
		for (CaravanType t : CaravanType.ALL) {
			HorseArmorStyle.Choice c = HorseArmorStyle.Choice.of(t);
			keys.add(HorseArmorStyle.nameKey(c));
			assertEquals(HorseArmorStyle.styleFr(t), fr.get(HorseArmorStyle.nameKey(c)).getAsString(), "the French file says the same");
			assertEquals(HorseArmorStyle.describeFr(c), HorseArmorStyle.styleFr(t));
		}
		for (String k : keys) {
			assertTrue(fr.has(k), "fr_fr: " + k);
			assertTrue(en.has(k), "en_us: " + k);
			assertEquals(fr.get(k), en.get(k), "the players' texts are in French in both files: " + k);
		}
		assertEquals("aucune armure", HorseArmorStyle.describeFr(HorseArmorStyle.Choice.NONE));
		assertEquals("medievalships.caravane.armure.nom.auto", HorseArmorStyle.nameKey(null));
	}

	static JsonObject lang(String name) throws Exception {
		try (InputStream in = HorseArmorStyleTest.class.getResourceAsStream("/assets/medievalships/lang/" + name + ".json")) {
			assertNotNull(in, name);
			return JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
		}
	}
}
