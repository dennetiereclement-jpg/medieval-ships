package fr.medievalships.client.render;

import java.util.IdentityHashMap;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.state.property.Properties;
import net.minecraft.util.Identifier;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.CaravanShades;
import fr.medievalships.core.caravan.CaravanLanterns;
import fr.medievalships.core.caravan.CaravanRoofSnow;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.CaravanWeather;

/**
 * What the weather and the hour do to a caravan's picture (1.46.0, team C), for {@link CaravanRenderer}: its lanterns out
 * by day and lit one after the other at dusk ({@link CaravanShades} on the model and on its level of detail, the hanging
 * lanterns of the game and their halos), the body wet under the rain and muddy towards the ground ({@link MeshEmitter#weather}),
 * the snow lying on its roof and luggage ({@link CaravanRoofSnow}: the descriptor's boxes, vanilla's snow texture). Within
 * {@code caravanes.detailDistance} only (the lanterns at any distance), each behind its setting ({@code wetLook}, {@code mud}, {@code roofSnow},
 * {@code lanternsAuto}); no allocation per frame in the loops (the snow's cells and thicknesses are kept per caravan type).
 */
public final class CaravanLifeView {
	static final Identifier SNOW_TEXTURE = Identifier.ofVanilla("textures/block/snow.png");
	/** Gametest: snow quads drawn, outside lanterns drawn out and lit, hanging lights drawn out (all since the start). */
	public static long snowQuads, lanternsOut, lanternsLit, lightsOut;
	/** Gametest (1.48.1): bodies drawn with their windows out, and lit (since the start). */
	public static long windowsOut, windowsLit;
	/** A level under which nothing is drawn (snow) or tinted (wet, mud). */
	static final float LEAST = 0.01f;

	private static final Map<BbModel, CaravanShades> SHADES = new WeakHashMap<>();
	/** The lights' turns per list of attachments (per model when it has none: the empty list is everybody's). */
	private static final Map<Object, Slots> SLOTS = new IdentityHashMap<>();
	/** How many lights take their turn, per caravan type (the driver's gesture, the strikes heard). */
	private static final Map<CaravanType, Integer> COUNTS = new java.util.concurrent.ConcurrentHashMap<>();
	private static final Map<CaravanSpec, Snow> SNOW = new WeakHashMap<>();

	/** The lights' turns: per attachment its slot (-1: no light, -2: inside), and the slots in all. */
	record Slots(int[] of, int count) {
	}

	private CaravanLifeView() {
	}

	/** The shades of a model (kept per model). */
	public static CaravanShades shades(@Nullable BbModel m) {
		if (m == null) {
			return null;
		}
		synchronized (SHADES) {
			return SHADES.computeIfAbsent(m, CaravanShades::new);
		}
	}

	/** The lights' turns of a caravan: its model's outside lanterns first, then its lit attachments not on one of them. */
	static Slots slots(@Nullable CaravanShades shades, List<CaravanAttachments.Resolved> attachments) {
		Object key = !attachments.isEmpty() ? attachments : shades != null ? shades : SLOTS;
		synchronized (SLOTS) {
			Slots s = SLOTS.get(key);
			int lanterns = shades == null ? 0 : shades.outside().size();
			if (s != null && s.count() >= lanterns) {
				return s;
			}
			int[] of = new int[attachments.size()];
			int extra = lanterns;
			for (int i = 0; i < of.length; i++) {
				CaravanSpec.Attachment at = attachments.get(i).spec();
				if (!at.lit()) {
					of[i] = -1;
				} else if (at.interior() || insideBone(shades, at.bone())) {
					of[i] = -2; // 1.48.1 (team F): also a piece on a lantern of the inside its descriptor did not say "interior"
				} else {
					int slot = -1;
					for (int k = 0; shades != null && k < lanterns; k++) {
						if (shades.outside().get(k).name.equalsIgnoreCase(at.bone())) {
							slot = k;
						}
					}
					of[i] = slot >= 0 ? slot : extra++;
				}
			}
			s = new Slots(of, extra);
			SLOTS.put(key, s);
			return s;
		}
	}

	/** 1.48.1 (team F): is {@code bone} one of the model's lanterns inside ({@code lanterne*} under {@code interieur})? */
	static boolean insideBone(@Nullable CaravanShades shades, String bone) {
		if (shades == null || bone == null || bone.isEmpty()) {
			return false;
		}
		for (fr.medievalships.client.model.BbModel.Bone b : shades.inside()) {
			if (b.name.equalsIgnoreCase(bone)) {
				return true;
			}
		}
		return false;
	}

	/** Forgets what is kept (a resource reload). */
	public static void clear() {
		synchronized (SHADES) {
			SHADES.clear();
		}
		synchronized (SLOTS) {
			SLOTS.clear();
		}
		synchronized (SNOW) {
			SNOW.clear();
		}
	}

	/** The state's weather and lanterns this frame. */
	static void update(CaravanEntity e, CaravanRenderer.State st, float tickProgress, CaravanSettings s, @Nullable CaravanModels.Body body,
			List<CaravanAttachments.Resolved> attachments, boolean effects) {
		int w = e.weatherPacked();
		// within caravanes.detailDistance (further than lodDistance: the level of detail is tinted too)
		boolean near = st.details;
		st.wet = s.wetLook && near ? (float) CaravanWeather.wet(w) : 0;
		st.mud = s.mud && near ? (float) CaravanWeather.mud(w) : 0;
		st.snow = s.roofSnow && near ? (float) CaravanWeather.snow(w) : 0;
		st.snowPose = null;
		if (st.snow > LEAST && body != null) {
			// the snow follows the body's sway on its suspension
			BbModel m = body.model();
			BbModel.Bone caisse = m.bonesByName.get("caisse");
			if (caisse != null && st.animate) {
				BbModel.Pose pose = m.scratchPose();
				body.rig().pose(pose, st.rig);
				float[] d = m.boneDelta(pose, caisse);
				st.snowPose = d == null ? null : BbModel.toBlocks(d);
			}
		}
		// the lanterns: each its turn after the outside ones changed
		CaravanShades shades = body == null ? null : shades(body.model());
		Slots slots = slots(shades, attachments);
		st.lightSlots = slots;
		int n = slots.count();
		COUNTS.put(e.caravanType(), n);
		if (st.lanternGlow.length != n) {
			st.lanternGlow = new float[n];
		}
		if (!s.lanternsAuto) {
			java.util.Arrays.fill(st.lanternGlow, 1f);
			st.insideGlow = 1;
			st.windowGlow = 1;
			return;
		}
		int lights = e.lightsPacked();
		long since = e.lightsTime();
		double age = since < 0 ? 1e9 : (e.getEntityWorld().getTime() - since + tickProgress) / 20.0;
		boolean out = CaravanLanterns.outsideLit(lights);
		for (int i = 0; i < n; i++) {
			st.lanternGlow[i] = (float) CaravanLanterns.glow(out, age, i, n);
		}
		st.insideGlow = CaravanLanterns.insideLit(lights) ? 1 : 0;
		st.windowGlow = (float) CaravanLanterns.windows(out, age, n); // 1.48.1 (team F): the windows out by day, lit at night
	}

	/** How many lights of a caravan type take their turn at dusk (6 before one is drawn). */
	public static int lightCount(CaravanType type) {
		return type == null ? 6 : COUNTS.getOrDefault(type, 6);
	}

	/** How much an attachment's light glows (0 out .. 1 lit): its turn among the outside lights, or the inside lantern's. */
	static double glow(CaravanRenderer.State st, int attachment) {
		Slots s = st.lightSlots;
		if (s == null || attachment >= s.of().length) {
			return 1;
		}
		int slot = s.of()[attachment];
		return slot == -2 ? st.insideGlow : slot < 0 || slot >= st.lanternGlow.length ? 1 : st.lanternGlow[slot];
	}

	/** A lit attachment's block as its light is: a candle (anything that can be lit) lit or out. */
	@Nullable
	static BlockState lit(@Nullable BlockState state, boolean on) {
		return state == null ? null : state.withIfExists(Properties.LIT, on);
	}

	/** 1.48.1 (team F): the sky light a lantern of the game out is drawn at, at most (its flame and glass dull). */
	static final int OUT_SKY = 7;

	/**
	 * 1.48.1 (team F): how much a lit piece is drawn out (0..1): a block without a state "lit" (a vanilla lantern: its flame
	 * is in its texture) is dimmed as it goes out; a candle (lit or not by its state), an item: 0.
	 */
	static float out(@Nullable BlockState state, double on) {
		if (state == null || lit(state, true) != state || lit(state, false) != state) {
			return 0f;
		}
		return (float) Math.max(0, Math.min(1, 1 - on));
	}

	/** 1.48.1 (team F): the world's light about a lantern out: towards no block light and a dim sky ({@link #OUT_SKY}), by {@code out}. */
	static int dim(int light, float out) {
		int sky = net.minecraft.client.render.LightmapTextureManager.getSkyLightCoordinates(light);
		int dark = net.minecraft.client.render.LightmapTextureManager.pack(0, Math.min(OUT_SKY, sky));
		return MeshEmitter.mixLight(light, dark, out);
	}

	/** Shades the body's pose: the lanterns as they glow, the wheels' mud (counted for the gametest). */
	static void shade(@Nullable CaravanShades shades, BbModel.Pose pose, float[] glow, float insideGlow, float mud) {
		shade(shades, pose, glow, insideGlow, 1, mud);
	}

	/** 1.48.1 (team F): the same, the windows glowing {@code windowGlow} (counted for the gametest: {@link #windowsOut}, {@link #windowsLit}). */
	static void shade(@Nullable CaravanShades shades, BbModel.Pose pose, float[] glow, float insideGlow, float windowGlow, float mud) {
		if (shades == null) {
			return;
		}
		shades.apply(pose, glow, insideGlow, windowGlow, mud);
		if (!shades.windows().isEmpty()) {
			if (windowGlow < 0.5f) {
				windowsOut++;
			} else {
				windowsLit++;
			}
		}
		for (int i = 0; i < shades.outside().size(); i++) {
			if (i < glow.length && glow[i] < 0.5f) {
				lanternsOut++;
			} else {
				lanternsLit++;
			}
		}
	}

	// ------------------------------------------------------------------ the snow on the roof

	/** The snow of a caravan type: its cells, their thickness at the last level drawn, the corners being written. */
	static final class Snow {
		final CaravanRoofSnow.Layout layout;
		final float[] thickness;
		double level = -1;
		final float[] p = new float[12], uv = new float[8], n = new float[3];

		Snow(CaravanRoofSnow.Layout layout) {
			this.layout = layout;
			this.thickness = new float[layout.cells];
		}

		/** Its quads at a level (0..1): each cell's top, and its sides where it stands above its neighbour. */
		int emit(MeshEmitter em, double lvl) {
			CaravanRoofSnow.Layout l = layout;
			if (Math.abs(lvl - level) > 1e-4) {
				l.thickness(lvl, thickness);
				level = lvl;
			}
			int quads = 0;
			for (int c = 0; c < l.cells; c++) {
				float t = thickness[c];
				if (t <= 0) {
					continue;
				}
				float x0 = l.x0[c], x1 = l.x1[c], z0 = l.z0[c], z1 = l.z1[c], y0 = l.top[c], y1 = y0 + t;
				// the top, counter-clockwise seen from above
				corner(0, x0, y1, z0, frac(x0), frac(z0));
				corner(1, x0, y1, z1, frac(x0), frac(z0) + (z1 - z0));
				corner(2, x1, y1, z1, frac(x0) + (x1 - x0), frac(z0) + (z1 - z0));
				corner(3, x1, y1, z0, frac(x0) + (x1 - x0), frac(z0));
				normal(0, 1, 0);
				em.quad(p, uv, n, false, false, true);
				quads++;
				quads += side(em, l, c, l.east[c], y0, y1, 1);
				quads += side(em, l, c, l.west[c], y0, y1, 2);
				quads += side(em, l, c, l.south[c], y0, y1, 3);
				quads += side(em, l, c, l.north[c], y0, y1, 4);
			}
			return quads;
		}

		/** A side of cell {@code c} towards neighbour {@code nb} (-1: none), from the higher of its base and the neighbour's snow. */
		private int side(MeshEmitter em, CaravanRoofSnow.Layout l, int c, int nb, float y0, float y1, int face) {
			float from = nb < 0 ? y0 : Math.max(y0, l.top[nb] + thickness[nb]);
			if (y1 - from < 1e-4f) {
				return 0;
			}
			float x0 = l.x0[c], x1 = l.x1[c], z0 = l.z0[c], z1 = l.z1[c];
			float v0 = 0, v1 = y1 - from;
			switch (face) {
				case 1 -> { // east (+x)
					corner(0, x1, from, z0, 0, v1);
					corner(1, x1, y1, z0, 0, v0);
					corner(2, x1, y1, z1, z1 - z0, v0);
					corner(3, x1, from, z1, z1 - z0, v1);
					normal(1, 0, 0);
				}
				case 2 -> { // west (-x)
					corner(0, x0, from, z0, 0, v1);
					corner(1, x0, from, z1, z1 - z0, v1);
					corner(2, x0, y1, z1, z1 - z0, v0);
					corner(3, x0, y1, z0, 0, v0);
					normal(-1, 0, 0);
				}
				case 3 -> { // south (+z)
					corner(0, x0, from, z1, 0, v1);
					corner(1, x1, from, z1, x1 - x0, v1);
					corner(2, x1, y1, z1, x1 - x0, v0);
					corner(3, x0, y1, z1, 0, v0);
					normal(0, 0, 1);
				}
				default -> { // north (-z)
					corner(0, x0, from, z0, 0, v1);
					corner(1, x0, y1, z0, 0, v0);
					corner(2, x1, y1, z0, x1 - x0, v0);
					corner(3, x1, from, z0, x1 - x0, v1);
					normal(0, 0, -1);
				}
			}
			em.quad(p, uv, n, false, false, true);
			return 1;
		}

		private void corner(int k, float x, float y, float z, float u, float v) {
			p[k * 3] = x;
			p[k * 3 + 1] = y;
			p[k * 3 + 2] = z;
			uv[k * 2] = Math.min(1f, u);
			uv[k * 2 + 1] = Math.min(1f, v);
		}

		private void normal(float x, float y, float z) {
			n[0] = x;
			n[1] = y;
			n[2] = z;
		}

		/** Where a cell starts in the texture (it never runs past its edge: a cell is a quarter of a block). */
		private static float frac(float x) {
			float f = x - (float) Math.floor(x);
			return Math.min(f, 0.75f);
		}
	}

	static Snow snow(CaravanType type, CaravanSpec spec) {
		synchronized (SNOW) {
			return SNOW.computeIfAbsent(spec, sp -> new Snow(CaravanRoofSnow.layout(sp.boxes())));
		}
	}

	/** The snow on a caravan's roof (the body's frame, the matrices at the body's yaw), at the world's light. */
	static void submitSnow(OrderedRenderCommandQueue queue, MatrixStack matrices, MeshEmitter emitter, CaravanType type, CaravanSpec spec, float level,
			@Nullable float[] pose, int light) {
		Snow snow = snow(type, spec);
		if (snow.layout.cells == 0) {
			return;
		}
		queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(SNOW_TEXTURE), (entry, vertices) -> {
			long t0 = System.nanoTime(), q0 = RenderStats.quads;
			MeshEmitter em = emitter.begin(entry, vertices, light, light, light, false, false, false);
			if (pose != null) {
				em.pose(pose);
			}
			snowQuads += snow.emit(em, level);
			if (pose != null) {
				em.unpose();
			}
			CaravanRenderStats.nanos += System.nanoTime() - t0;
			CaravanRenderStats.quads += RenderStats.quads - q0;
		});
	}
}
