package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.regex.Pattern;

import org.junit.jupiter.api.Test;

import com.google.gson.JsonArray;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.client.model.BbModel;

/**
 * The necromantic decorations (1.36.0, 1.37.0): the fixed list of forty decorations in four variants gives exactly 160 ids
 * {@code necro_<name>_<variant>}, in the order of the two reference sheets (the same list as
 * {@code tools/necro/write_necro_registry.py}), all of the family "necro" and out of the older
 * props' list (whose order the other families rely on); each one is read from its descriptor when there is one (model,
 * atlas, extent, colliders, light as written), or gets the agreed default envelope (and is listed as missing); the four
 * variants of a decoration share ONE model and each draws its group's atlas in its own colours; the registry files and
 * the names in both languages exist; the particle colours of each variant are its own (violet and black, blood red,
 * toxic green, turquoise); the animation (hover, turn, pulse) stays small and slow, out of step between neighbours; the
 * effects stay within a few particles a second; the settings are clamped. The models, when present, follow the bone
 * contract ({@code float_*}, {@code spin_*}, {@code pulse_*}, {@code fx_<kind>_<n>}).
 */
public class NecroTest {
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	private static final List<String> KEYS = List.of("cristal_geant", "amas_cristaux", "cristaux_flottants", "obelisque", "fissure", "racines",
			"crane_geant", "crane_dragon", "cage_thoracique", "main_squelettique", "monticule_ossements", "colonne_vertebrale", "arbre_mort",
			"champignons", "plante", "oeufs", "statue", "sarcophage", "puits", "arche",
			// 1.37.0
			"charrette_brisee", "camp_abandonne", "statue_gardien", "autel_sacrificiel", "ensemble_tombes", "panneau_funeraire",
			"caisses_eventrees", "petit_mausolee", "stele_necromancienne", "groupement_tombes", "groupement_bougies", "potence",
			"sarcophage_entrouvert", "table_necromantique", "trone_ruine", "cercle_rituel", "tombe_effondree", "ensemble_steles",
			"tombes_niche", "tombe_monumentale");
	private static final List<String> SUFFIXES = List.of("necrotique", "sang", "impie", "spectral");
	private static final Pattern FX = Pattern.compile("^fx_(rise|smoke|drip|spore|soul|mist|bubble|flame|leaf|insect|glint)(_\\w+)?$");

	@Test
	void idsFromTheFixedList() {
		assertEquals(40, NecroTypes.NAMES.size());
		assertEquals(20, NecroTypes.NAMES_136);
		assertEquals(4, NecroTypes.VARIANTS.size());
		assertEquals(160, NecroTypes.COUNT);
		assertEquals(160, NecroTypes.ALL.size());
		assertSame(NecroTypes.ALL, TentTypes.NECRO);
		Set<String> seen = new HashSet<>();
		int i = 0;
		for (String key : KEYS) {
			for (String suffix : SUFFIXES) {
				TentType t = NecroTypes.ALL.get(i++);
				String id = "necro_" + key + "_" + suffix;
				assertEquals(id, t.id(), "the fixed order: each name in its four variants");
				assertTrue(seen.add(t.id()), "unique " + t.id());
				assertEquals(TentType.NECRO, t.group());
				assertTrue(t.isNecro() && !t.isDecoration() && !t.isWorkshop() && !t.isCart() && !t.isCannon() && !t.isTraining(), id);
				assertEquals(key, NecroTypes.nameOf(t).key());
				assertEquals(suffix, NecroTypes.variantOf(t).suffix());
				assertSame(t, NecroTypes.get(key, NecroTypes.Variant.bySuffix(suffix)));
				assertSame(t, NecroTypes.byId(id));
				assertSame(t, NecroTypes.byId("medievalships:" + id.toUpperCase(java.util.Locale.ROOT)));
				assertSame(t, NecroTypes.byId(key + "_" + suffix), "without its necro_ prefix");
				assertSame(t, TentTypes.byId(id), "the props' lookup finds it too");
				assertTrue(t.seats().isEmpty() && !t.hasTargets() && !t.hasHazard() && t.muzzle() == null && t.profession() == null, id);
			}
		}
		for (int k = 0; k < KEYS.size(); k++) {
			assertEquals(KEYS.get(k), NecroTypes.NAMES.get(k).key(), "the order of the reference sheet");
		}
		// kept out of the older props' list (its size and order are checked by the other families' tests)
		for (TentType t : TentTypes.PROPS) {
			assertFalse(t.isNecro(), t.id());
		}
		assertEquals(TentTypes.PROPS.size() + 160 + JungleTypes.COUNT + WreckTypes.COUNT + BatailleTypes.COUNT + BatailleTypes.COUNT_141
				+ TenteTypes.COUNT, TentTypes.REGISTERED.size());
		assertEquals(TentTypes.PROPS, TentTypes.REGISTERED.subList(0, TentTypes.PROPS.size()));
		assertEquals(TentTypes.NECRO, TentTypes.REGISTERED.subList(TentTypes.PROPS.size(), TentTypes.PROPS.size() + 160));
		assertEquals(seen.size(), new HashSet<>(TentTypes.REGISTERED.stream().filter(TentType::isNecro).map(TentType::id).toList()).size());
		// each variant's tab: its forty, in the order of the list
		for (NecroTypes.Variant v : NecroTypes.VARIANTS) {
			List<TentType> tab = NecroTypes.ofVariant(v);
			assertEquals(40, tab.size(), v.toString());
			for (int k = 0; k < 40; k++) {
				assertSame(NecroTypes.get(KEYS.get(k), v), tab.get(k), v + " " + k);
			}
		}
		assertSame(TentTypes.MARKET, TentTypes.byId("market"), "the older short names keep their prop");
		assertNull(NecroTypes.byId("necro_crane_geant"), "a decoration without its variant is no item");
	}

	@Test
	void groupsOfTheModels() {
		List<String> a = List.of("cristal_geant", "amas_cristaux", "cristaux_flottants", "obelisque", "fissure", "champignons", "plante", "oeufs");
		List<String> b = List.of("crane_geant", "crane_dragon", "cage_thoracique", "main_squelettique", "monticule_ossements", "colonne_vertebrale");
		List<String> c = List.of("racines", "arbre_mort", "statue", "sarcophage", "puits", "arche");
		// 1.37.0 (brief, section B): d wood and camp, e graves and steles, f monuments and rituals
		List<String> d = List.of("charrette_brisee", "camp_abandonne", "panneau_funeraire", "caisses_eventrees", "groupement_bougies", "potence",
				"table_necromantique");
		List<String> e = List.of("ensemble_tombes", "stele_necromancienne", "groupement_tombes", "tombe_effondree", "ensemble_steles", "tombes_niche",
				"tombe_monumentale");
		List<String> f = List.of("statue_gardien", "autel_sacrificiel", "petit_mausolee", "sarcophage_entrouvert", "trone_ruine", "cercle_rituel");
		assertEquals(40, a.size() + b.size() + c.size() + d.size() + e.size() + f.size());
		for (NecroTypes.Name n : NecroTypes.NAMES) {
			String k = n.key();
			char g = a.contains(k) ? 'a' : b.contains(k) ? 'b' : c.contains(k) ? 'c' : d.contains(k) ? 'd' : e.contains(k) ? 'e' : f.contains(k) ? 'f' : '?';
			assertEquals(g, n.group(), k);
		}
	}

	/** The list of the registry writer (tools/necro/write_necro_registry.py) is the same as NecroTypes.NAMES: keys, names. */
	@Test
	void sameListAsTheRegistryWriter() throws Exception {
		String py = Files.readString(Path.of("tools/necro/write_necro_registry.py"), StandardCharsets.UTF_8);
		java.util.regex.Matcher m = Pattern.compile("\\(\\s*'([a-z_]+)'\\s*,\\s*(\"[^\"]*\"|'[^']*')\\s*,\\s*(\"[^\"]*\"|'[^']*')\\s*\\)")
				.matcher(py.substring(py.indexOf("NAMES = ["), py.indexOf("]", py.indexOf("NAMES = ["))));
		List<String[]> rows = new ArrayList<>();
		while (m.find()) {
			rows.add(new String[] {m.group(1), m.group(2).substring(1, m.group(2).length() - 1), m.group(3).substring(1, m.group(3).length() - 1)});
		}
		assertEquals(NecroTypes.NAMES.size(), rows.size(), "the writer lists the forty");
		for (int i = 0; i < rows.size(); i++) {
			NecroTypes.Name n = NecroTypes.NAMES.get(i);
			assertEquals(n.key(), rows.get(i)[0], "same order " + i);
			assertEquals(n.french(), rows.get(i)[1], n.key());
			assertEquals(n.english(), rows.get(i)[2], n.key());
		}
	}

	@Test
	void descriptorsReadWhenPresent() throws Exception {
		List<String> missing = NecroTypes.missing();
		for (TentType t : NecroTypes.ALL) {
			NecroTypes.Name n = NecroTypes.nameOf(t);
			NecroTypes.Variant v = NecroTypes.variantOf(t);
			Path file = ASSETS.resolve("necro/" + t.id() + ".json");
			boolean listed = missing.stream().anyMatch(m -> m.startsWith(t.id() + " "));
			if (!Files.exists(file)) {
				assertTrue(listed, t.id() + " no descriptor: listed as missing");
				// the default envelope: the agreed size round the anchor, on the ground, nothing solid
				TentType.Box e = t.extent();
				assertEquals(n.width(), e.width(), 1e-6, t.id());
				assertEquals(n.height(), e.height(), 1e-6, t.id());
				assertEquals(n.depth(), e.depth(), 1e-6, t.id());
				assertEquals(0.0, e.y0(), 1e-9, t.id());
				assertTrue(t.colliders().isEmpty(), t.id() + " no invisible wall");
				assertEquals(n.model(), t.model());
				assertEquals(n.texture(v), t.texture());
				assertEquals(n.light(), t.light());
				continue;
			}
			JsonObject root;
			try (Reader r = Files.newBufferedReader(file, StandardCharsets.UTF_8)) {
				root = JsonParser.parseReader(r).getAsJsonObject();
			}
			assertFalse(listed, t.id() + " its descriptor is read (" + missing + ")");
			assertEquals(root.get("model").getAsString(), t.model(), t.id());
			assertEquals(root.get("texture").getAsString(), t.texture(), t.id());
			JsonArray ex = root.getAsJsonArray("extent");
			TentType.Box e = t.extent();
			assertEquals(ex.get(0).getAsDouble(), e.x0(), 1e-9);
			assertEquals(ex.get(4).getAsDouble(), e.y1(), 1e-9);
			assertEquals(ex.get(5).getAsDouble(), e.z1(), 1e-9);
			assertEquals(root.has("colliders") ? root.getAsJsonArray("colliders").size() : 0, t.colliders().size(), t.id());
			int light = root.has("light") ? Math.max(0, Math.min(15, root.get("light").getAsInt())) : 0;
			assertEquals(light, t.light(), t.id());
			if (root.has("variant")) {
				assertEquals(v.suffix(), root.get("variant").getAsString(), t.id() + " its descriptor names its variant");
			}
			if (root.has("group")) {
				assertEquals(String.valueOf(n.group()), root.get("group").getAsString(), t.id() + " its descriptor names its group");
			}
			// a decoration stands on the ground round its anchor, its boxes inside its extent
			assertTrue(e.y0() >= -0.01 && e.y0() <= 0.01, t.id() + " on the ground " + e);
			assertTrue(e.x0() < 0.5 && e.x1() > -0.5 && e.z0() < 0.5 && e.z1() > -0.5, t.id() + " round its anchor " + e);
			assertTrue(e.width() <= 12 && e.depth() <= 12 && e.height() <= 10, t.id() + " a decoration, not a building " + e);
			for (TentType.Box b : t.colliders()) {
				assertTrue(b.x0() >= e.x0() - 0.05 && b.x1() <= e.x1() + 0.05 && b.z0() >= e.z0() - 0.05 && b.z1() <= e.z1() + 0.05
						&& b.y0() >= -0.01 && b.y1() <= e.y1() + 0.05, t.id() + " no invisible wall: inside the extent " + b);
			}
		}
	}

	@Test
	void theFourVariantsShareTheModel() {
		for (NecroTypes.Name n : NecroTypes.NAMES) {
			Set<String> models = new HashSet<>(), textures = new HashSet<>();
			for (NecroTypes.Variant v : NecroTypes.VARIANTS) {
				TentType t = NecroTypes.get(n.key(), v);
				assertNotNull(t, n.key() + " " + v);
				models.add(t.model());
				textures.add(t.texture());
				assertTrue(t.texture().contains(v.suffix()), t.id() + " draws its variant's atlas: " + t.texture());
				assertTrue(t.texture().contains("necro_" + n.group() + "_"), t.id() + " draws its group's atlas: " + t.texture());
			}
			assertEquals(Set.of(n.model()), models, n.key() + ": ONE model for the four variants");
			assertEquals(4, textures.size(), n.key() + ": four atlases");
		}
		// forty models for 160 decorations: what the client reads once each (TentModels caches by path)
		Set<String> all = new HashSet<>();
		for (TentType t : NecroTypes.ALL) {
			all.add(t.model());
		}
		assertEquals(40, all.size());
	}

	@Test
	void namesGenderAndRegistryFiles() throws Exception {
		TentType skull = NecroTypes.get("crane_geant", NecroTypes.Variant.SANG);
		assertEquals("crâne géant (sang)", skull.frenchName());
		assertEquals("Giant Skull (Blood)", skull.englishName());
		assertEquals("", skull.agreement(), "Crâne géant (sang) posé");
		assertEquals("e", NecroTypes.get("fissure", NecroTypes.Variant.IMPIE).agreement(), "posée");
		assertEquals("es", NecroTypes.get("racines", NecroTypes.Variant.SPECTRAL).agreement(), "posées");
		assertEquals("s", NecroTypes.get("champignons", NecroTypes.Variant.NECROTIQUE).agreement(), "posés");
		// 1.37.0
		assertEquals("petit mausolée (spectral)", NecroTypes.get("petit_mausolee", NecroTypes.Variant.SPECTRAL).frenchName());
		assertEquals("Ajar Sarcophagus (Unholy)", NecroTypes.get("sarcophage_entrouvert", NecroTypes.Variant.IMPIE).englishName());
		assertEquals("es", NecroTypes.get("caisses_eventrees", NecroTypes.Variant.SANG).agreement(), "posées");
		assertEquals("es", NecroTypes.get("tombes_niche", NecroTypes.Variant.SANG).agreement(), "posées");
		assertEquals("e", NecroTypes.get("potence", NecroTypes.Variant.SANG).agreement(), "posée");
		assertEquals("", NecroTypes.get("cercle_rituel", NecroTypes.Variant.SANG).agreement(), "posé");
		JsonObject fr = json(ASSETS.resolve("lang/fr_fr.json")), en = json(ASSETS.resolve("lang/en_us.json"));
		assertEquals("Décorations nécromantiques", fr.get("itemGroup.medievalships.necro").getAsString());
		assertTrue(en.has("itemGroup.medievalships.necro"));
		assertEquals("Crâne géant (sang)", fr.get("block.medievalships.necro_crane_geant_sang").getAsString());
		// 1.37.0: one tab per variant
		assertEquals("Décorations nécromantiques – Nécrotique", fr.get("itemGroup.medievalships.necro_necrotique").getAsString());
		assertEquals("Décorations nécromantiques – Sang", fr.get("itemGroup.medievalships.necro_sang").getAsString());
		assertEquals("Décorations nécromantiques – Impie", fr.get("itemGroup.medievalships.necro_impie").getAsString());
		assertEquals("Décorations nécromantiques – Spectral", fr.get("itemGroup.medievalships.necro_spectral").getAsString());
		assertEquals("Necromantic Decorations – Blood", en.get("itemGroup.medievalships.necro_sang").getAsString());
		assertEquals("Necromantic Decorations – Necrotic", en.get("itemGroup.medievalships.necro_necrotique").getAsString());
		assertEquals("Charrette brisée (impie)", fr.get("block.medievalships.necro_charrette_brisee_impie").getAsString());
		for (TentType t : NecroTypes.ALL) {
			String key = "block.medievalships." + t.id();
			String f = fr.has(key) ? fr.get(key).getAsString() : null;
			assertNotNull(f, t.id() + " French name");
			assertEquals(Character.toUpperCase(t.frenchName().charAt(0)) + t.frenchName().substring(1), f);
			assertEquals(t.englishName(), en.get(key).getAsString(), t.id() + " English name");
			assertTrue(Files.exists(ASSETS.resolve("blockstates/" + t.id() + ".json")), t.id() + " blockstate");
			assertTrue(Files.exists(ASSETS.resolve("items/" + t.id() + ".json")), t.id() + " item definition");
			JsonObject im = json(ASSETS.resolve("models/item/" + t.id() + ".json"));
			assertEquals("medievalships:item/" + t.id(), im.getAsJsonObject("textures").get("layer0").getAsString(), t.id() + " its icon");
		}
		assertTrue(Files.exists(ASSETS.resolve("models/block/necro.json")));
	}

	private static JsonObject json(Path p) throws Exception {
		try (Reader r = Files.newBufferedReader(p, StandardCharsets.UTF_8)) {
			return JsonParser.parseReader(r).getAsJsonObject();
		}
	}

	@Test
	void particleColoursOfEachVariant() {
		Set<Integer> primaries = new HashSet<>();
		for (NecroTypes.Variant v : NecroTypes.VARIANTS) {
			assertTrue(primaries.add(v.primary()), v + " its own colour");
			assertNotEquals(v.primary(), v.secondary(), v.toString());
		}
		int[] nec = rgb(NecroTypes.Variant.NECROTIQUE.primary()), blood = rgb(NecroTypes.Variant.SANG.primary()),
				green = rgb(NecroTypes.Variant.IMPIE.primary()), spec = rgb(NecroTypes.Variant.SPECTRAL.primary());
		assertTrue(nec[2] > nec[1] + 80 && nec[0] > nec[1] + 40, "necrotic: violet " + hex(nec));
		assertTrue(blood[0] > 150 && blood[1] < 60 && blood[2] < 60, "blood: red " + hex(blood));
		assertTrue(green[1] > 150 && green[1] > green[0] + 60 && green[1] > green[2] + 60, "unholy: toxic green " + hex(green));
		assertTrue(spec[1] > 180 && spec[2] > 180 && spec[0] < 100, "spectral: turquoise " + hex(spec));
		// the dark end of the necrotic, blood and unholy particles (black, dark red, dark green); the spectral one fades pale
		for (NecroTypes.Variant v : List.of(NecroTypes.Variant.NECROTIQUE, NecroTypes.Variant.SANG, NecroTypes.Variant.IMPIE)) {
			int[] s = rgb(v.secondary());
			assertTrue(s[0] + s[1] + s[2] < 160, v + " dark secondary " + hex(s));
		}
		int[] pale = rgb(NecroTypes.Variant.SPECTRAL.secondary());
		assertTrue(pale[0] + pale[1] + pale[2] > 500, "spectral: pale secondary " + hex(pale));
		assertEquals(NecroTypes.Variant.SANG, NecroTypes.Variant.bySuffix("SANG"));
		assertNull(NecroTypes.Variant.bySuffix("bleu"));
	}

	private static int[] rgb(int c) {
		return new int[] {c >> 16 & 0xFF, c >> 8 & 0xFF, c & 0xFF};
	}

	private static String hex(int[] c) {
		return String.format("#%02x%02x%02x", c[0], c[1], c[2]);
	}

	@Test
	void slowSmallAnimation() {
		double phase = NecroAnimation.phase(10, 64, -3);
		assertEquals(phase, NecroAnimation.phase(10, 64, -3), 0.0, "the same on every client");
		assertNotEquals(phase, NecroAnimation.phase(11, 64, -3), "neighbours out of step");
		assertTrue(phase >= 0 && phase < Math.PI * 2);
		double lo = 1, hi = -1, pmin = 2, pmax = -1;
		for (double s = 0; s < 30; s += 0.05) {
			double y = NecroAnimation.floatOffset(s, phase);
			lo = Math.min(lo, y);
			hi = Math.max(hi, y);
			double p = NecroAnimation.pulse(s, phase);
			pmin = Math.min(pmin, p);
			pmax = Math.max(pmax, p);
			double yaw = NecroAnimation.floatYaw(s, phase);
			assertTrue(yaw >= 0 && yaw < 360);
		}
		assertTrue(hi <= NecroAnimation.FLOAT_AMPLITUDE + 1e-9 && lo >= -NecroAnimation.FLOAT_AMPLITUDE - 1e-9, "hovers a few pixels");
		assertTrue(hi - lo > NecroAnimation.FLOAT_AMPLITUDE, "but visibly");
		assertTrue(NecroAnimation.FLOAT_AMPLITUDE <= 0.25, "slow and small");
		assertTrue(pmin >= NecroAnimation.PULSE_MIN - 1e-9 && pmax <= NecroAnimation.PULSE_MAX + 1e-9 && pmax - pmin > 0.4, "the glow pulses " + pmin + ".." + pmax);
		// slow: a turn takes tens of seconds
		assertTrue(360 / NecroAnimation.SPIN_DPS >= 10 && 360 / NecroAnimation.FLOAT_DPS >= 10);
		double a = NecroAnimation.spinYaw(1.0, 0), b = NecroAnimation.spinYaw(2.0, 0);
		assertEquals(NecroAnimation.SPIN_DPS, b - a, 1e-9);
		assertNotEquals(NecroAnimation.bonePhase(phase, 1), NecroAnimation.bonePhase(phase, 2), "two bones out of step");
		assertEquals(0xFFFFFFFF, NecroAnimation.tint(1.0));
		assertEquals(0xFF000000, NecroAnimation.tint(-1));
		assertEquals(0xFF808080, NecroAnimation.tint(128 / 255.0));
	}

	@Test
	void aFewParticlesASecondAtMost() {
		for (int points = 1; points <= 12; points++) {
			double perSecond = NecroAnimation.chancePerTick(points, 0, 1.0) * 20 * points;
			assertTrue(perSecond <= NecroAnimation.MAX_PARTICLES_PER_SECOND + 1e-9, points + " points: " + perSecond + " a second");
			assertEquals(perSecond * 0.4, NecroAnimation.chancePerTick(points, 1, 1.0) * 20 * points, 1e-9, "decreased: 40 %");
			assertEquals(0.0, NecroAnimation.chancePerTick(points, 2, 1.0), "minimal: none");
		}
		assertTrue(NecroAnimation.MAX_PARTICLES_PER_SECOND <= 5);
		assertEquals(0.0, NecroAnimation.chancePerTick(0, 0, 1.0));
		assertTrue(NecroAnimation.soundInterval(0) >= 20 * 20, "sounds far apart: at least 20 s");
		assertTrue(NecroAnimation.soundInterval(1) <= 20 * 90);
		assertTrue(NecroAnimation.soundInterval(0.5) > NecroAnimation.soundInterval(0));
	}

	@Test
	void settingsClamped() {
		NecroSettings s = new NecroSettings();
		assertEquals(64.0, s.renderDistance);
		assertEquals(24.0, s.effectsDistance, "effects within about 24 blocks");
		assertTrue(s.particles && s.sounds);
		assertTrue(s.animationDistance <= s.renderDistance && s.detailDistance <= s.renderDistance);
		s.renderDistance = 2;
		s.detailDistance = Double.NaN;
		s.animationDistance = -5;
		s.effectsDistance = 1000;
		s.sanitize();
		assertEquals(8.0, s.renderDistance);
		assertEquals(NecroSettings.DEFAULT_DETAIL, s.detailDistance);
		assertEquals(0.0, s.animationDistance);
		assertEquals(64.0, s.effectsDistance);
		ServerSettings server = new ServerSettings();
		assertNotNull(server.necro);
		server.necro = null;
		server.sanitize();
		assertNotNull(server.necro, "an old config without the section gets the defaults");
	}

	@Test
	void fallbackEnvelopeIsValid() {
		for (NecroTypes.Name n : NecroTypes.NAMES) {
			for (NecroTypes.Variant v : NecroTypes.VARIANTS) {
				JsonObject o = JsonParser.parseString(NecroTypes.fallbackJson(n, v)).getAsJsonObject();
				TentType t = TentType.parse(TentType.NECRO, n.id(v), n.frenchName(v), n.englishName(v), o);
				assertEquals(n.model(), t.model());
				assertEquals(n.texture(v), t.texture());
				assertTrue(t.extent().width() > 0 && t.extent().height() > 0 && t.extent().depth() > 0, n.id(v));
				assertTrue(t.light() >= 0 && t.light() <= 15);
			}
		}
		// the agreed sizes of the big ones
		assertEquals(5.0, NecroTypes.name("cercle_rituel").width());
		assertEquals(4.5, NecroTypes.name("petit_mausolee").height());
		assertEquals(7.0, NecroTypes.name("cage_thoracique").width());
		assertEquals(6.0, NecroTypes.name("arbre_mort").height());
		assertEquals(5.0, NecroTypes.name("arche").height());
	}

	@Test
	void bonesOfOneVariantOnly() {
		assertEquals(NecroTypes.Variant.IMPIE, NecroTypes.onlyVariant("only_impie_mousse"));
		assertEquals(NecroTypes.Variant.SANG, NecroTypes.onlyVariant("only_sang"));
		assertEquals(NecroTypes.Variant.SPECTRAL, NecroTypes.onlyVariant("only_spectral_givre_2"));
		assertEquals(NecroTypes.Variant.NECROTIQUE, NecroTypes.onlyVariant("only_necrotique_runes"));
		for (String other : new String[] {"only_bleu_x", "glow_only_sang", "onlysang", "only_sangx", "only_", "base", "fx_soul_1", "pulse_1"}) {
			assertNull(NecroTypes.onlyVariant(other), other + " belongs to every variant");
			for (NecroTypes.Variant v : NecroTypes.VARIANTS) {
				assertTrue(NecroTypes.shownFor(other, v), other + " drawn for " + v);
			}
		}
		assertTrue(NecroTypes.shownFor("only_impie_mousse", NecroTypes.Variant.IMPIE));
		assertFalse(NecroTypes.shownFor("only_impie_mousse", NecroTypes.Variant.SANG));
		// the variant drawn: the descriptor's "variant" (checked equal to the id's suffix when present), else the suffix
		for (TentType t : NecroTypes.ALL) {
			assertSame(NecroTypes.variantOf(t), NecroTypes.look(t), t.id());
		}
		assertNull(NecroTypes.look(TentTypes.ADVENTURER));

		// one model, baked once, drawn for each variant with the other variants' bones hidden (the renderer's way: the
		// static mesh's cells of a hidden bone are skipped), cube k from Blockbench x = 4k
		String faces = "{\"north\": {\"uv\": [0,0,1,1], \"texture\": 0}, \"south\": {\"uv\": [0,0,1,1], \"texture\": 0},"
				+ " \"east\": {\"uv\": [0,0,1,1], \"texture\": 0}, \"west\": {\"uv\": [0,0,1,1], \"texture\": 0},"
				+ " \"up\": {\"uv\": [0,0,1,1], \"texture\": 0}, \"down\": {\"uv\": [0,0,1,1], \"texture\": 0}}";
		StringBuilder el = new StringBuilder();
		for (int k = 0; k < 7; k++) {
			el.append(k == 0 ? "" : ",").append(String.format("{\"uuid\": \"e%d\", \"name\": \"%s\", \"from\": [%d, 0, 0], \"to\": [%d, 2, 2],"
					+ " \"origin\": [0, 0, 0], \"faces\": %s}", k, k == 4 ? "glow_frost" : "cube", 4 * k, 4 * k + 2, faces));
		}
		String json = "{\"resolution\": {\"width\": 16, \"height\": 16}, \"elements\": [" + el + "], \"outliner\": ["
				+ "{\"name\": \"base\", \"origin\": [0, 0, 0], \"children\": [\"e0\"]},"
				+ "{\"name\": \"only_sang_coulures\", \"origin\": [0, 0, 0], \"children\": [\"e1\"]},"
				+ "{\"name\": \"only_impie_mousse\", \"origin\": [0, 0, 0], \"children\": [\"e2\"]},"
				+ "{\"name\": \"float_1\", \"origin\": [0, 0, 0], \"children\": [\"e3\","
				+ "  {\"name\": \"only_spectral_givre\", \"origin\": [0, 0, 0], \"children\": [\"e4\"]}]},"
				+ "{\"name\": \"only_necrotique\", \"origin\": [0, 0, 0], \"children\": [\"e5\"]},"
				+ "{\"name\": \"onlyx_tout\", \"origin\": [0, 0, 0], \"children\": [\"e6\"]}]}";
		BbModel m = new BbModel(new java.io.StringReader(json));
		java.util.Map<NecroTypes.Variant, Set<Integer>> expected = java.util.Map.of(NecroTypes.Variant.NECROTIQUE, Set.of(0, 3, 5, 6),
				NecroTypes.Variant.SANG, Set.of(0, 1, 3, 6), NecroTypes.Variant.IMPIE, Set.of(0, 2, 3, 6), NecroTypes.Variant.SPECTRAL, Set.of(0, 3, 4, 6));
		for (NecroTypes.Variant v : NecroTypes.VARIANTS) {
			BbModel.Pose pose = m.newPose();
			for (BbModel.Bone b : m.bones) {
				if (!NecroTypes.shownFor(b.name, v)) {
					m.hide(pose, b);
				}
			}
			Set<Integer> cubes = new HashSet<>();
			int[] quads = {0};
			m.render(pose, (p, uv, normal, glow) -> {
				quads[0]++;
				double minBb = Double.MAX_VALUE;
				for (int c = 0; c < 4; c++) {
					minBb = Math.min(minBb, -p[c * 3] * 16);
				}
				cubes.add((int) Math.floor(minBb / 4 + 1e-6));
			});
			assertEquals(expected.get(v), cubes, v + ": its own bones and the shared ones, never another variant's");
			assertEquals(4 * 6, quads[0], v.toString());
			assertTrue(m.isBaked(), "the static mesh is baked once and shared by the four variants");
		}
	}

	/** The models, when present: they load, have faces, and their animated and emitting bones follow the contract. */
	@Test
	void modelsFollowTheBoneContractWhenPresent() throws Exception {
		List<String> report = new ArrayList<>();
		for (NecroTypes.Name n : NecroTypes.NAMES) {
			Path file = ASSETS.resolve(n.model());
			if (!Files.exists(file)) {
				continue;
			}
			BbModel m;
			try (Reader r = Files.newBufferedReader(file, StandardCharsets.UTF_8)) {
				m = new BbModel(r);
			}
			assertTrue(m.quadCount() > 0, n.key() + " has faces");
			int animated = 0, fx = 0;
			for (BbModel.Bone b : m.bones) {
				if (b.name.startsWith("fx_")) {
					assertTrue(FX.matcher(b.name).matches(), n.key() + ": an emission point of the contract: " + b.name);
					fx++;
				}
				if (b.name.startsWith("only_")) {
					assertNotNull(NecroTypes.onlyVariant(b.name), n.key() + ": a bone of one variant names one of the four: " + b.name);
				}
				if (NecroAnimation.motionOf(b.name) != null) {
					animated++;
				}
				if (b.name.startsWith("flip_")) {
					assertTrue(NecroAnimation.flipIndex(b.name) >= 0, n.key() + ": a frame of the contract (flip_<name>_f<k>): " + b.name);
				}
			}
			// the bones of one variant (only_<variant>_*): when the model has some, each variant has its own and draws
			// fewer faces than the whole model (the other three's left out), from the same baked mesh
			Set<NecroTypes.Variant> owners = new HashSet<>();
			for (BbModel.Bone b : m.bones) {
				if (NecroTypes.onlyVariant(b.name) != null) {
					owners.add(NecroTypes.onlyVariant(b.name));
				}
			}
			if (!owners.isEmpty()) {
				if (NecroTypes.NAMES.indexOf(n) < NecroTypes.NAMES_136) {
					assertEquals(Set.of(NecroTypes.Variant.values()), owners, n.key() + ": bones of its own for each of the four variants");
				}
				int[] all = {0};
				m.render(m.newPose(), (p, uv, normal, glow) -> all[0]++);
				for (NecroTypes.Variant v : NecroTypes.VARIANTS) {
					BbModel.Pose pose = m.newPose();
					for (BbModel.Bone b : m.bones) {
						if (!NecroTypes.shownFor(b.name, v)) {
							m.hide(pose, b);
						}
					}
					int[] drawn = {0};
					m.render(pose, (p, uv, normal, glow) -> drawn[0]++);
					// a variant without bones of its own draws everything but the others' (fewer faces when one has some)
					boolean fewer = owners.stream().anyMatch(o -> o != v);
					assertTrue(drawn[0] > 0 && (fewer ? drawn[0] < all[0] : drawn[0] <= all[0]), n.key() + " " + v + ": " + drawn[0] + " of " + all[0] + " faces");
				}
			}
			report.add(n.key() + " " + m.bones.size() + " bones, " + animated + " animated, " + fx + " fx, " + owners.size() + " variants with bones of their own");
		}
		System.out.println("necro models: " + report);
	}
}
