package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.HashSet;
import java.util.Set;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/** The horse's coat chosen by its owner (1.44.0): the words, the saved text, the textures of each horse, the defaults. */
class HorseCoatTest {
	@Test
	void wordsAndSavedText() {
		assertEquals(HorseCoat.Robe.BAI_FONCE, HorseCoat.Robe.byId("bai_fonce"));
		assertEquals(HorseCoat.Robe.BAI_FONCE, HorseCoat.Robe.byId("Bai-Foncé"), "case, hyphen and accent ignored");
		assertNull(HorseCoat.Robe.byId("zebre"));
		assertEquals(HorseCoat.Marks.AUCUNE, HorseCoat.Marks.byId(""));
		assertNull(HorseCoat.Marks.byId("rayures"));
		HorseCoat.Choice c = new HorseCoat.Choice(HorseCoat.Robe.PALOMINO, HorseCoat.Marks.BALZANES);
		assertEquals("palomino/balzanes", c.encode());
		assertEquals(c, HorseCoat.Choice.decode(c.encode()));
		assertEquals("noir", new HorseCoat.Choice(HorseCoat.Robe.NOIR, null).encode());
		assertEquals("/neige", new HorseCoat.Choice(null, HorseCoat.Marks.NEIGE).encode());
		assertEquals(HorseCoat.Marks.NEIGE, HorseCoat.Choice.decode("/neige").marks());
		assertNull(HorseCoat.Choice.decode("/neige").robe());
		assertEquals(HorseCoat.Choice.DEFAULT, HorseCoat.Choice.decode(""));
		assertEquals(HorseCoat.Choice.DEFAULT, HorseCoat.Choice.decode(null));
		assertEquals(HorseCoat.Choice.DEFAULT, HorseCoat.Choice.decode("n'importe quoi/rien"), "unreadable: the default");
		assertTrue(HorseCoat.Choice.DEFAULT.isDefault());
		assertEquals(HorseCoat.Robe.values().length + 1, HorseCoat.robeWords().size());
		assertEquals("defaut", HorseCoat.robeWords().get(0));
	}

	@Test
	void eachHorseItsTexture() {
		for (HorseCoat.Robe r : HorseCoat.Robe.values()) {
			assertTrue(r.externalTexture().matches("autonomous_colored_horses:textures/entity/horse/coats/[1-9]_v_[a-z]+\\.png"), r.externalTexture());
			assertTrue(r.vanillaTexture().startsWith("minecraft:textures/entity/horse/horse_"), r.vanillaTexture());
			assertTrue(r.fallbackTexture().startsWith("medievalships:textures/entity/caravane_cheval_"), r.fallbackTexture());
		}
		assertEquals("autonomous_colored_horses:textures/entity/horse/coats/8_v_paint.png", HorseCoat.Robe.PIE.externalTexture());
		assertEquals("autonomous_colored_horses:textures/entity/horse/coats/9_v_palomino.png", HorseCoat.Robe.PALOMINO.externalTexture());
		assertEquals(HorseCoat.Marks.PLAGES, HorseCoat.Robe.PIE.vanillaImplicitMarks());
		assertNull(HorseCoat.Marks.AUCUNE.fallbackTexture());
		assertNull(HorseCoat.Marks.AUCUNE.vanillaTexture());
		assertEquals("minecraft:textures/entity/horse/horse_markings_whitefield.png", HorseCoat.Marks.PLAGES.vanillaTexture());
	}

	/** Our own textures exist for every coat and every marking (the mod's own horse); the vanilla ones are the game's. */
	@Test
	void ourTexturesExist() throws Exception {
		for (HorseCoat.Robe r : HorseCoat.Robe.values()) {
			try (InputStream in = resource(r.fallbackTexture())) {
				assertNotNull(in, r.fallbackTexture());
			}
		}
		for (HorseCoat.Marks m : HorseCoat.Marks.values()) {
			if (m.fallbackTexture() != null) {
				try (InputStream in = resource(m.fallbackTexture())) {
					assertNotNull(in, m.fallbackTexture());
				}
			}
		}
	}

	/** Each caravan's own coat when none is chosen is the one of chevaux.json's "robes_secours" (and "robes"). */
	@Test
	void theDefaultsAreChevauxJson() throws Exception {
		try (InputStream in = resource("medievalships:caravanes/chevaux.json")) {
			assertNotNull(in);
			JsonObject o = JsonParser.parseReader(new InputStreamReader(in, StandardCharsets.UTF_8)).getAsJsonObject();
			JsonObject fb = o.getAsJsonObject("robes_secours"), ext = o.getAsJsonObject("robes");
			Set<HorseCoat.Robe> used = new HashSet<>();
			for (CaravanType t : CaravanType.ALL) {
				HorseCoat.Robe r = HorseCoat.defaultRobe(t);
				used.add(r);
				assertEquals(r.fallbackTexture(), fb.get(t.id()).getAsString(), t.id());
				assertTrue(ext.get(t.id()).getAsString().endsWith("/" + r.external() + ".png"), t.id());
				assertEquals(r, HorseCoat.Choice.DEFAULT.robeFor(t));
			}
			assertEquals(8, used.size(), "the eight coats of the mod's horse are used by the ten caravans");
			JsonObject choice = o.getAsJsonObject("robes_au_choix");
			assertNotNull(choice, "chevaux.json lists the coats one may choose");
			for (HorseCoat.Robe r : HorseCoat.Robe.values()) {
				assertEquals(r.externalTexture(), choice.getAsJsonObject("externe").get(r.id()).getAsString());
				assertEquals(r.fallbackTexture(), choice.getAsJsonObject("secours").get(r.id()).getAsString());
			}
		}
	}

	private static InputStream resource(String id) {
		String[] p = id.split(":", 2);
		return HorseCoatTest.class.getResourceAsStream("/assets/" + p[0] + "/" + p[1]);
	}
}
