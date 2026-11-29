package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.junit.jupiter.api.Assumptions.assumeTrue;

import java.awt.image.BufferedImage;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import javax.imageio.ImageIO;

import org.junit.jupiter.api.Test;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.TexelMask;

/**
 * The two ghost ships (1.35.0): variants of the red medieval galley and of the trade sloop with ids of their own, the
 * very geometry, layout, settings, gangplank and ladders of their base, the originals unchanged; their textures (once
 * merged with the texture work: the checks of a missing file are skipped) keep to the contract the renderer relies on
 * (partial alpha only on the sails' faces, no hole where one walks, the glow mask empty outside its lit texels); the
 * translucent pass of the sails and the emissive pass draw exactly the faces they should.
 */
class GhostShipsTest {
	private static final Path ASSETS = Path.of("src/main/resources/assets/medievalships");
	/** Each ghost and the ship it is a variant of. */
	private static final Map<ShipType, ShipType> BASES = Map.of(Ships.GHOST_VIKING, Ships.MEDIEVAL_GALLEY, Ships.GHOST_SLOOP, Ships.TRADE_SLOOP);

	private static BbModel model(String name, BbModel.FaceFilter filter) throws Exception {
		try (Reader r = Files.newBufferedReader(ASSETS.resolve("models/entity/" + name + ".bbmodel"), StandardCharsets.UTF_8)) {
			return new BbModel(r, null, filter);
		}
	}

	/** Every quad of a pose as rounded corners and uvs, sorted (the picture, whatever the bones). */
	private static List<String> picture(BbModel m, BbModel.Pose pose) {
		List<String> out = new ArrayList<>();
		m.render(pose, (p, uv, n, glow) -> {
			long[] k = new long[20];
			for (int i = 0; i < 12; i++) {
				k[i] = Math.round(p[i] * 1000);
			}
			for (int i = 0; i < 8; i++) {
				k[12 + i] = Math.round(uv[i] * 100000);
			}
			out.add(Arrays.toString(k));
		});
		out.sort(null);
		return out;
	}

	private static BufferedImage image(String path) throws Exception {
		Path p = ASSETS.resolve(path);
		assumeTrue(Files.isRegularFile(p), path + " is not there yet (merged with the texture work)");
		return ImageIO.read(p.toFile());
	}

	private static int[] argb(BufferedImage img) {
		return img.getRGB(0, 0, img.getWidth(), img.getHeight(), null, 0, img.getWidth());
	}

	/** Texel rectangle of a uv rectangle (normalised): x0, y0, x1, y1, at least one texel each way (as TexelMask). */
	private static int[] rect(float[] uv, int w, int h) {
		float u0 = Float.MAX_VALUE, v0 = Float.MAX_VALUE, u1 = -Float.MAX_VALUE, v1 = -Float.MAX_VALUE;
		for (int k = 0; k < 4; k++) {
			u0 = Math.min(u0, uv[k * 2]);
			u1 = Math.max(u1, uv[k * 2]);
			v0 = Math.min(v0, uv[k * 2 + 1]);
			v1 = Math.max(v1, uv[k * 2 + 1]);
		}
		int x0 = (int) Math.floor(u0 * w + 1e-3f), x1 = (int) Math.ceil(u1 * w - 1e-3f);
		int y0 = (int) Math.floor(v0 * h + 1e-3f), y1 = (int) Math.ceil(v1 * h - 1e-3f);
		return new int[] {x0, y0, Math.max(x1, x0 + 1), Math.max(y1, y0 + 1)};
	}

	// ------------------------------------------------------------------ types

	@Test
	void ownIdsVariantsOfTheirBase() {
		assertEquals("ghost_viking", Ships.GHOST_VIKING.id());
		assertEquals("ghost_sloop", Ships.GHOST_SLOOP.id());
		assertEquals("drakkar fantôme", Ships.GHOST_VIKING.frenchName());
		assertEquals("sloop fantôme", Ships.GHOST_SLOOP.frenchName());
		for (Map.Entry<ShipType, ShipType> e : BASES.entrySet()) {
			ShipType ghost = e.getKey(), base = e.getValue();
			assertSame(base, ghost.base(), ghost.id());
			assertSame(base, ghost.root());
			assertEquals(base.id(), ghost.baseId());
			assertTrue(ghost.isVariant() && !base.isVariant());
			assertTrue(ghost.sameShipAs(base) && base.sameShipAs(ghost));
			assertNotEquals(base, ghost, "a ship type of its own");
			assertNotEquals(base.id(), ghost.id());
			assertSame(ghost, Ships.byId(ghost.id()));
			assertSame(ghost, Ships.byId(ghost.id().toUpperCase(java.util.Locale.ROOT)));
			assertTrue(Ships.isGhost(ghost) && !Ships.isGhost(base));
			assertTrue(GhostShips.translucentBones(base).isEmpty(), "the originals have no ghost pass");
		}
		assertFalse(Ships.GHOST_VIKING.sameShipAs(Ships.GHOST_SLOOP));
		// every id once, the originals where they were, the ghosts last
		Set<String> ids = new HashSet<>();
		for (ShipType t : Ships.ALL) {
			assertTrue(ids.add(t.id()), t.id());
		}
		int n = Ships.ALL.size();
		assertEquals(List.of(Ships.GHOST_VIKING, Ships.GHOST_SLOOP), Ships.ALL.subList(n - 2, n));
		assertEquals(Ships.GHOSTS, Ships.ALL.subList(n - 2, n));
		assertEquals(7, Ships.ALL.indexOf(Ships.NAUTILUS));
		assertEquals(3, Ships.ALL.indexOf(Ships.MEDIEVAL_GALLEY));
		assertEquals(16, Ships.ALL.indexOf(Ships.TRADE_SLOOP));
	}

	@Test
	void sameGeometryLayoutAndSettingsAsTheirBase() {
		Gson gson = new Gson();
		for (Map.Entry<ShipType, ShipType> e : BASES.entrySet()) {
			ShipType ghost = e.getKey(), base = e.getValue();
			// the very same geometry: hull, decks, solids, seats, helm, masts, probes, carry volume, boarding
			assertSame(base.geometry(), ghost.geometry(), ghost.id());
			assertSame(base.hull(), ghost.hull());
			ShipGeometry g = ghost.geometry(), b = base.geometry();
			assertEquals(b.seats(), g.seats());
			assertEquals(b.solids(), g.solids());
			assertEquals(b.masts(), g.masts());
			assertEquals(b.probes().size(), g.probes().size());
			assertEquals(b.topY(), g.topY(), 0);
			assertEquals(b.flying(), g.flying());
			// the same default settings (physics, gaits, autopilot)
			assertSame(base.defaults(), ghost.defaults());
			assertEquals(gson.toJson(base.defaults().get()), gson.toJson(ghost.defaults().get()), ghost.id());
			// what is kept per base ship: looked up by the base's id
			assertEquals(SideLadder.of(base.id()), SideLadder.of(ghost.baseId()));
			assertFalse(SideLadder.of(ghost.baseId()).isEmpty(), ghost.id() + ": side ladders");
			assertEquals(Gangplank.of(base.id()), Gangplank.of(ghost.baseId()));
			assertNull(Gangplank.load(ghost.id()), "no gangplank spec of its own");
			assertNull(ShipBoats.of(ghost.baseId()));
		}
		assertNotNull(Gangplank.of(Ships.GHOST_VIKING.baseId()), "the ghost viking has the red galley's gangplank");
		assertNull(Gangplank.of(Ships.GHOST_SLOOP.baseId()), "the sloop has none, nor has its ghost");
	}

	@Test
	void theOriginalsAreUnchanged() {
		ShipType red = Ships.MEDIEVAL_GALLEY, sloop = Ships.TRADE_SLOOP;
		assertEquals("medieval_galley", red.id());
		assertEquals("galère rouge", red.frenchName());
		assertNull(red.base());
		assertEquals("medieval_galley", red.baseId());
		assertEquals(-0.2, red.hull().waterlineY, 1e-12);
		assertEquals(12.6, red.hull().halfLength, 1e-12);
		assertEquals(10, red.geometry().seats().size());
		assertEquals("trade_sloop", sloop.id());
		assertNull(sloop.base());
		assertEquals(0.1, sloop.hull().waterlineY, 1e-12);
		assertSame(red, Ships.byId("medieval_galley"));
		assertSame(sloop, Ships.byId("trade_sloop"));
		for (ShipType t : Ships.ALL) {
			assertEquals(Ships.isGhost(t), t.isVariant(), t.id() + ": only the ghosts are variants");
			if (!t.isVariant()) {
				assertEquals(t.id(), t.baseId());
				assertSame(t, t.root());
			}
		}
	}

	@Test
	void namesAndItemFiles() throws Exception {
		for (String lang : new String[] {"fr_fr", "en_us"}) {
			JsonObject names;
			try (Reader r = Files.newBufferedReader(ASSETS.resolve("lang/" + lang + ".json"), StandardCharsets.UTF_8)) {
				names = JsonParser.parseReader(r).getAsJsonObject();
			}
			for (ShipType t : Ships.GHOSTS) {
				for (String k : new String[] {"item.medievalships.", "entity.medievalships."}) {
					assertTrue(names.has(k + t.id()), lang + ": " + k + t.id());
				}
			}
			if (lang.equals("fr_fr")) {
				assertEquals("Drakkar fantôme", names.get("item.medievalships.ghost_viking").getAsString());
				assertEquals("Sloop fantôme", names.get("item.medievalships.ghost_sloop").getAsString());
				assertEquals("Galère médiévale rouge", names.get("item.medievalships.medieval_galley").getAsString());
				assertEquals("Petit voilier de commerce", names.get("item.medievalships.trade_sloop").getAsString());
			}
		}
		for (ShipType t : Ships.GHOSTS) {
			assertTrue(Files.isRegularFile(ASSETS.resolve("items/" + t.id() + ".json")), t.id());
			assertTrue(Files.isRegularFile(ASSETS.resolve("models/item/" + t.id() + ".json")), t.id());
			assertFalse(Files.exists(ASSETS.resolve("models/entity/" + t.id() + ".bbmodel")), t.id() + ": draws its base ship's model");
		}
	}

	// ------------------------------------------------------------------ the passes

	@Test
	void theSailsPassAndTheCutoutPassDrawTheWholeModelOnce() throws Exception {
		for (ShipType ghost : Ships.GHOSTS) {
			BbModel m = model(ghost.baseId(), null);
			List<String> sails = GhostShips.translucentBones(ghost);
			assertFalse(sails.isEmpty());
			for (String bone : sails) {
				assertTrue(m.hasBone(bone), ghost.id() + ": bone " + bone);
			}
			for (boolean animated : new boolean[] {false, true}) {
				BbModel.Pose full = m.newPose(), cut = m.newPose(), solo = m.newPose();
				for (BbModel.Pose p : new BbModel.Pose[] {full, cut, solo}) {
					if (animated) {
						m.apply(p, "sail_wind", 0.7f, 1f);
						m.apply(p, "sail_furl", 0.35f, 1f);
						m.apply(p, "steer", 1.4f, 1f);
						m.apply(p, "row", 0.3f, 1f);
						m.apply(p, "flag_wave", 0.9f, 1f);
						m.apply(p, "rope_sway", 0.9f, 1f);
					}
				}
				for (String bone : sails) {
					m.hide(cut, bone);
					m.solo(solo, bone);
				}
				List<String> all = picture(m, full), a = picture(m, cut), b = picture(m, solo);
				assertFalse(b.isEmpty(), ghost.id() + ": the sails have faces");
				assertTrue(a.size() > 10 * b.size(), ghost.id() + ": the sails are a small part of the model");
				List<String> both = new ArrayList<>(a);
				both.addAll(b);
				both.sort(null);
				assertEquals(all, both, ghost.id() + (animated ? " (animated)" : "") + ": cutout pass + sails pass = the whole model, every face once");
			}
			// the sails pass follows the animations (the wind in the sails)
			BbModel.Pose rest = m.newPose(), wind = m.newPose();
			m.apply(wind, "sail_wind", 0.7f, 1f);
			for (String bone : sails) {
				m.solo(rest, bone);
				m.solo(wind, bone);
			}
			assertNotEquals(picture(m, rest), picture(m, wind), ghost.id() + ": the sails move with the wind");
			// a reset pose draws everything again
			BbModel.Pose p = m.scratchPose();
			m.solo(p, sails.get(0));
			p = m.scratchPose();
			assertEquals(m.quadCount(), picture(m, p).size());
		}
	}

	@Test
	void texelMaskAndFaceFilter() throws Exception {
		boolean[] on = new boolean[8 * 4];
		on[1 * 8 + 5] = true; // texel (5, 1)
		on[3 * 8 + 0] = true; // texel (0, 3)
		TexelMask mask = new TexelMask(8, 4, on, 0);
		assertEquals(2, mask.count());
		assertEquals(1, mask.count(4, 0, 8, 2));
		assertTrue(mask.any(5 / 8f, 1 / 4f, 6 / 8f, 2 / 4f));
		assertFalse(mask.any(6 / 8f, 0, 1f, 1f));
		assertTrue(mask.any(5.2f / 8, 1.5f / 4, 5.6f / 8, 1.5f / 4), "a face mapped on part of a texel tests that texel");
		assertTrue(mask.any(0, 3 / 4f, 0, 3 / 4f), "a face of no width tests the texel it lies on");
		assertFalse(mask.any(1 / 8f, 3 / 4f, 1 / 8f, 1f));
		assertFalse(mask.keep(1, 0, 0, 1, 1), "another texture: not kept");
		assertTrue(mask.keep(0, 0, 0, 1, 1));
		// a model kept to nothing has its bones and animations but no face
		BbModel empty = model("trade_sloop", (tex, u0, v0, u1, v1) -> false);
		BbModel full = model("trade_sloop", null);
		assertEquals(0, empty.quadCount());
		assertEquals(full.bones.size(), empty.bones.size());
		assertEquals(full.animations.keySet(), empty.animations.keySet());
		BbModel all = model("trade_sloop", (tex, u0, v0, u1, v1) -> true);
		assertEquals(picture(full, full.newPose()), picture(all, all.newPose()), "a filter keeping everything changes nothing");
	}

	@Test
	void theEmissivePassDrawsTheFacesItsMaskShinesOn() throws Exception {
		for (ShipType ghost : Ships.GHOSTS) {
			BufferedImage img = image("textures/entity/" + GhostShips.glowTexture(ghost) + ".png");
			int w = img.getWidth(), h = img.getHeight();
			TexelMask mask = TexelMask.fromAlpha(w, h, argb(img), 0, 0);
			assertTrue(mask.count() > 0, ghost.id() + ": the glow mask has lit texels");
			BbModel full = model(ghost.baseId(), null), glow = model(ghost.baseId(), mask);
			// the faces kept: exactly those of the full model whose uv rectangle shows a lit texel
			List<String> expected = new ArrayList<>();
			full.render(full.newPose(), (p, uv, n, g) -> {
				int[] r = rect(uv, w, h);
				if (mask.count(r[0], r[1], r[2], r[3]) > 0) {
					long[] k = new long[20];
					for (int i = 0; i < 12; i++) {
						k[i] = Math.round(p[i] * 1000);
					}
					for (int i = 0; i < 8; i++) {
						k[12 + i] = Math.round(uv[i] * 100000);
					}
					expected.add(Arrays.toString(k));
				}
			});
			expected.sort(null);
			assertEquals(expected, picture(glow, glow.newPose()), ghost.id() + ": the emissive pass keeps exactly the faces the mask shines on");
			assertTrue(glow.quadCount() > 0 && glow.quadCount() * 2 < full.quadCount(),
					String.format("%s: emissive pass of %d faces out of %d", ghost.id(), glow.quadCount(), full.quadCount()));
			assertEquals(full.bones.size(), glow.bones.size());
			System.out.printf("%s: emissive pass %d faces out of %d (%.0f %%), %d texels lit%n", ghost.id(), glow.quadCount(), full.quadCount(),
					100.0 * glow.quadCount() / full.quadCount(), mask.count());
		}
	}

	// ------------------------------------------------------------------ textures (tolerant until merged)

	@Test
	void theGhostTexturesKeepToTheContract() throws Exception {
		for (ShipType ghost : Ships.GHOSTS) {
			BufferedImage tex = image("textures/entity/" + GhostShips.texture(ghost) + ".png");
			BufferedImage base = image("textures/entity/" + ghost.baseId() + ".png");
			assertEquals(base.getWidth(), tex.getWidth(), ghost.id() + ": the same uv layout as " + ghost.baseId());
			assertEquals(base.getHeight(), tex.getHeight());
			int w = tex.getWidth(), h = tex.getHeight();
			int[] px = argb(tex);
			boolean[] partial = new boolean[w * h], hole = new boolean[w * h];
			for (int i = 0; i < px.length; i++) {
				int a = px[i] >>> 24;
				partial[i] = a > 0 && a < 255;
				hole[i] = a == 0;
			}
			TexelMask partialMask = new TexelMask(w, h, partial, 0), holeMask = new TexelMask(w, h, hole, 0);
			assertTrue(partialMask.count() > 0, ghost.id() + ": its sails are see-through");
			BbModel m = model(ghost.baseId(), null);
			// partial alpha only where the translucent pass draws: no face of the cutout pass shows any
			BbModel.Pose cut = m.newPose();
			for (String bone : GhostShips.translucentBones(ghost)) {
				m.hide(cut, bone);
			}
			int[] bad = {0};
			m.render(cut, (p, uv, n, g) -> {
				int[] r = rect(uv, w, h);
				bad[0] += partialMask.count(r[0], r[1], r[2], r[3]) > 0 ? 1 : 0;
			});
			assertEquals(0, bad[0], ghost.id() + ": faces of the cutout pass showing partial alpha");
			// no hole in the walking surface of the deck
			BbModel.Pose deck = m.newPose();
			m.solo(deck, "deck");
			int[] holes = {0, 0};
			m.render(deck, (p, uv, n, g) -> {
				if (n[1] > 0.9f) {
					holes[1]++;
					int[] r = rect(uv, w, h);
					holes[0] += holeMask.count(r[0], r[1], r[2], r[3]) > 0 ? 1 : 0;
				}
			});
			assertTrue(holes[1] > 0, ghost.id() + ": deck tops found");
			assertEquals(0, holes[0], ghost.id() + ": deck tops with a hole in the texture (one would seem to fall through)");
			// the glow mask: same size, nothing (0, 0, 0, 0) outside its lit texels, nothing over a hole of the texture
			BufferedImage glow = image("textures/entity/" + GhostShips.glowTexture(ghost) + ".png");
			assertEquals(w, glow.getWidth());
			assertEquals(h, glow.getHeight());
			int[] gp = argb(glow);
			int lit = 0, dirty = 0, overHole = 0;
			for (int i = 0; i < gp.length; i++) {
				if (gp[i] >>> 24 == 0) {
					dirty += (gp[i] & 0xFFFFFF) != 0 ? 1 : 0;
				} else {
					lit++;
					overHole += hole[i] ? 1 : 0;
				}
			}
			assertTrue(lit > 0, ghost.id() + ": lit texels");
			assertEquals(0, dirty, ghost.id() + ": texels of the glow mask with alpha 0 but some colour");
			assertEquals(0, overHole, ghost.id() + ": glow over a hole of the texture");
			// the item icon
			BufferedImage icon = image("textures/item/" + ghost.id() + ".png");
			assertEquals(16, icon.getWidth());
		}
	}

	// ------------------------------------------------------------------ glow and effects

	@Test
	void nightGlowAndEffectRates() {
		assertEquals(0.0, GhostShips.night(6000), 1e-12, "noon");
		assertEquals(0.0, GhostShips.night(1000));
		assertEquals(1.0, GhostShips.night(18000), 1e-12, "midnight");
		assertEquals(1.0, GhostShips.night(18000 + 24000 * 5L), 1e-12, "any day");
		double last = 0;
		for (long t = 12000; t <= 13800; t += 100) {
			double n = GhostShips.night(t);
			assertTrue(n >= last - 1e-12 && n >= 0 && n <= 1, "dusk " + t);
			last = n;
		}
		assertEquals(1.0, last, 1e-9);
		for (long t = 22200; t <= 24000; t += 100) {
			double n = GhostShips.night(t);
			assertTrue(n <= last + 1e-12, "dawn " + t);
			last = n;
		}
		assertEquals(0.0, last, 1e-9);
		float dayMax = 0, nightMin = 1;
		for (double s = 0; s < 2 * GhostShips.PULSE_SECONDS; s += 0.05) {
			float d = GhostShips.glowAlpha(0, s), n = GhostShips.glowAlpha(1, s);
			dayMax = Math.max(dayMax, d);
			nightMin = Math.min(nightMin, n);
			assertTrue(d > 0.4f && d <= 0.56f, "discreet by day: " + d);
			assertTrue(n >= 0.8f && n <= 1f, "full at night: " + n);
			assertTrue(Math.abs(GhostShips.glowAlpha(1, s + 0.05) - n) < 0.02f, "a slow pulse");
		}
		assertTrue(nightMin > dayMax);
		// the effects: more at night, half with the decreased particle setting, none with minimal
		assertEquals(0.2, GhostShips.chance(0.2, 2.0, 0, 0), 1e-12);
		assertEquals(0.4, GhostShips.chance(0.2, 2.0, 1, 0), 1e-12);
		assertEquals(0.2, GhostShips.chance(0.2, 2.0, 1, 1), 1e-12);
		assertEquals(0.0, GhostShips.chance(0.2, 2.0, 1, 2), 1e-12);
		// only near the hull
		ShipGeometry g = Ships.GHOST_VIKING.geometry();
		assertEquals(0.0, GhostShips.distanceToHull(g, 0, 1, 0), 1e-12);
		assertEquals(0.0, GhostShips.distanceToHull(g, 1, 5, -10), 1e-12);
		assertTrue(GhostShips.distanceToHull(g, 0, 1, 50) > GhostShips.EFFECT_RANGE);
		assertTrue(GhostShips.distanceToHull(g, 30, 1, 0) < GhostShips.EFFECT_RANGE);
		assertTrue(GhostShips.distanceToHull(g, 40, 1, 0) > GhostShips.EFFECT_RANGE);
	}
}
