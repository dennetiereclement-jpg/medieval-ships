package fr.medievalships.client.model;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Locale;

/**
 * Where the patina lies on a caravan's model (1.49.0, team A, pure): worked out once per model when it is first drawn with
 * a patina, from its quads at rest, so that each frame only looks numbers up (no new texture per state, no new model).
 *
 * <ul>
 * <li>the mud and the dust: on the lower faces, by height (ship-local blocks), up to a band that rises with the level and
 * with the size of the wheels ({@link #wheelTop}: the highest point of the {@code roue_*} bones at rest); on the wheels
 * themselves, all round as they turn, thicker on the rims than on the hubs ({@link #wheel}: the shade code
 * {@link #WHEEL} tells the sink which wheel comes);</li>
 * <li>the snow: on the faces turned up ({@link #snowUp}) that the sky sees, not those under the roof or the luggage
 * ({@link #exposed}: a height map of the model at rest, cells of {@value #CELL} block, the highest face over each);</li>
 * <li>the horse's legs: the hooves dirty, then less and less up the legs ({@link #horse}: the shade codes {@link #LEG} of
 * each bone from a hoof up, levels {@link #LEG_LEVELS});</li>
 * <li>the texture's scale ({@link #uvScale}): one texel of the patina's texture ({@value #NOISE_SIZE} square, repeated) per
 * pixel of the model, whatever its texture's resolution (the texels per block measured on its faces).</li>
 * </ul>
 */
public final class CaravanPatinaMask {
	/** The patina's texture's size (texels). */
	public static final int NOISE_SIZE = 256;
	/** Shade codes of the patina's own pass: a wheel (its index in bits 0-3), a leg (its level 0..15 in bits 4-7). */
	public static final int WHEEL = 0x100000, LEG = 0x200000;
	/** The height map's cells (blocks), and how far under the highest face a face still counts as in the open. */
	public static final float CELL = 0.125f, OPEN = 0.12f;
	/** The levels (0..15) of a leg's bones from its hoof up: the hoof, the cannon, the knee, the forearm or thigh. */
	public static final int[] LEG_LEVELS = {15, 12, 7, 2};
	/** The wheels' top when a model has none (blocks). */
	public static final float DEFAULT_WHEEL_TOP = 1.2f;

	private final List<BbModel.Bone> wheels = new ArrayList<>();
	private final List<BbModel.Bone> legs = new ArrayList<>();
	private final List<Integer> legCodes = new ArrayList<>();
	/** Highest point of the wheels at rest (ship-local blocks). */
	public final float wheelTop;
	/** Patina texture coordinates per model texture coordinate, along u and v. */
	public final float uvScaleU, uvScaleV;
	/** The height map: its corner (x, z), its cells along x and z, the highest face's height in each (-inf: none). */
	private final float gx0, gz0;
	private final int gnx, gnz;
	private final float[] tops;
	/** The model's texels per block measured on its faces. */
	public final float texelsPerBlock;

	private CaravanPatinaMask(float wheelTop, float texelsPerBlock, int texW, int texH, float gx0, float gz0, int gnx, int gnz, float[] tops) {
		this.wheelTop = wheelTop;
		this.texelsPerBlock = texelsPerBlock;
		this.uvScaleU = uvScale(texW, texelsPerBlock);
		this.uvScaleV = uvScale(texH, texelsPerBlock);
		this.gx0 = gx0;
		this.gz0 = gz0;
		this.gnx = gnx;
		this.gnz = gnz;
		this.tops = tops;
	}

	/** Patina texture coordinates per model texture coordinate: one patina texel per model pixel (1/16 block). */
	public static float uvScale(int textureSize, float texelsPerBlock) {
		float tpb = texelsPerBlock > 0.5f ? texelsPerBlock : 16f;
		return Math.max(1, textureSize) * 16f / (tpb * NOISE_SIZE);
	}

	// ------------------------------------------------------------------ made from a model

	/** A caravan body's mask: its wheels, its wheels' top, its height map, its texels per block. */
	public static CaravanPatinaMask body(BbModel model) {
		List<BbModel.Bone> wheels = new ArrayList<>();
		BbModel.Pose pose = model.newPose();
		for (BbModel.Bone b : model.bones) {
			if (b.name.toLowerCase(Locale.ROOT).startsWith("roue_") && wheels.size() < 16) {
				model.shade(pose, b, WHEEL | wheels.size());
				wheels.add(b);
			}
		}
		Capture cap = new Capture(model.textureWidth, model.textureHeight);
		model.render(pose, -1, cap);
		CaravanPatinaMask m = cap.mask(model.textureWidth, model.textureHeight);
		m.wheels.addAll(wheels);
		return m;
	}

	/** A horse's mask: its legs' bones from each hoof up ({@link HorseRig#HOOF_BONES}), its texels per block. */
	public static CaravanPatinaMask horse(BbModel model) {
		BbModel.Pose pose = model.newPose();
		Capture cap = new Capture(model.textureWidth, model.textureHeight);
		cap.heights = false;
		model.render(pose, -1, cap);
		CaravanPatinaMask m = new CaravanPatinaMask(DEFAULT_WHEEL_TOP, cap.texelsPerBlock(), model.textureWidth, model.textureHeight, 0, 0, 0, 0,
				new float[0]);
		int[] levels = new int[model.bones.size()];
		for (String h : HorseRig.HOOF_BONES) {
			BbModel.Bone b = model.bonesByName.get(h);
			for (int depth = 0; b != null && depth < LEG_LEVELS.length; depth++, b = b.parent()) {
				levels[b.index] = Math.max(levels[b.index], LEG_LEVELS[depth]);
			}
		}
		for (BbModel.Bone b : model.bones) {
			if (levels[b.index] > 0) {
				m.legs.add(b);
				m.legCodes.add(LEG | levels[b.index] << 4);
			}
		}
		return m;
	}

	/** Shades a pose of the body for the patina's pass: each wheel its code. */
	public void shadeWheels(BbModel model, BbModel.Pose pose) {
		for (int i = 0; i < wheels.size(); i++) {
			model.shade(pose, wheels.get(i), WHEEL | i);
		}
	}

	/** Shades a pose of the horse for the patina's pass: each bone of a leg its level. */
	public void shadeLegs(BbModel model, BbModel.Pose pose) {
		for (int i = 0; i < legs.size(); i++) {
			model.shade(pose, legs.get(i), legCodes.get(i));
		}
	}

	public int wheelCount() {
		return wheels.size();
	}

	public int legBones() {
		return legs.size();
	}

	/** The quads of a model at rest, as they come: the wheels' top, the texels per block, the height map. */
	private static final class Capture implements BbModel.QuadSink {
		final int texW, texH;
		boolean heights = true;
		int shade;
		float wheelTop = Float.NEGATIVE_INFINITY;
		float[] quads = new float[15 * 1024];
		int count;
		float[] ratios = new float[1024];
		int ratioCount;

		Capture(int texW, int texH) {
			this.texW = Math.max(1, texW);
			this.texH = Math.max(1, texH);
		}

		@Override
		public void shade(int shade) {
			this.shade = shade;
		}

		@Override
		public void quad(float[] p, float[] uv, float[] n, boolean glow) {
			if ((shade & WHEEL) != 0) {
				for (int k = 0; k < 4; k++) {
					wheelTop = Math.max(wheelTop, p[k * 3 + 1]);
				}
			}
			// texels per block along two edges
			for (int e = 0; e < 2; e++) {
				int a = e, b = e + 1;
				float dx = p[b * 3] - p[a * 3], dy = p[b * 3 + 1] - p[a * 3 + 1], dz = p[b * 3 + 2] - p[a * 3 + 2];
				float len = (float) Math.sqrt(dx * dx + dy * dy + dz * dz);
				float du = (uv[b * 2] - uv[a * 2]) * texW, dv = (uv[b * 2 + 1] - uv[a * 2 + 1]) * texH;
				float tex = (float) Math.sqrt(du * du + dv * dv);
				if (len > 0.05f && tex > 0.5f) {
					if (ratioCount == ratios.length) {
						ratios = Arrays.copyOf(ratios, ratios.length * 2);
					}
					ratios[ratioCount++] = tex / len;
				}
			}
			if (!heights || Math.abs(n[1]) < 0.05f) {
				return; // the walls cover nothing under them
			}
			if (count * 15 + 15 > quads.length) {
				quads = Arrays.copyOf(quads, quads.length * 2);
			}
			System.arraycopy(p, 0, quads, count * 15, 12);
			quads[count * 15 + 12] = n[0];
			quads[count * 15 + 13] = n[1];
			quads[count * 15 + 14] = n[2];
			count++;
		}

		float texelsPerBlock() {
			if (ratioCount == 0) {
				return 16f;
			}
			float[] r = Arrays.copyOf(ratios, ratioCount);
			Arrays.sort(r);
			return r[ratioCount / 2];
		}

		CaravanPatinaMask mask(int tw, int th) {
			float top = wheelTop == Float.NEGATIVE_INFINITY ? DEFAULT_WHEEL_TOP : Math.max(0.3f, wheelTop);
			if (count == 0) {
				return new CaravanPatinaMask(top, texelsPerBlock(), tw, th, 0, 0, 0, 0, new float[0]);
			}
			float minX = Float.MAX_VALUE, minZ = Float.MAX_VALUE, maxX = -Float.MAX_VALUE, maxZ = -Float.MAX_VALUE;
			for (int q = 0; q < count; q++) {
				for (int k = 0; k < 4; k++) {
					float x = quads[q * 15 + k * 3], z = quads[q * 15 + k * 3 + 2];
					minX = Math.min(minX, x);
					maxX = Math.max(maxX, x);
					minZ = Math.min(minZ, z);
					maxZ = Math.max(maxZ, z);
				}
			}
			int nx = Math.max(1, Math.min(512, (int) Math.ceil((maxX - minX) / CELL) + 1));
			int nz = Math.max(1, Math.min(512, (int) Math.ceil((maxZ - minZ) / CELL) + 1));
			float[] tops = new float[nx * nz];
			Arrays.fill(tops, Float.NEGATIVE_INFINITY);
			for (int q = 0; q < count; q++) {
				raster(quads, q * 15, minX, minZ, nx, nz, tops);
			}
			return new CaravanPatinaMask(top, texelsPerBlock(), tw, th, minX, minZ, nx, nz, tops);
		}
	}

	/** Lays a face (not a wall) on the height map: its plane's height at the centre of each cell its outline covers. */
	static void raster(float[] q, int o, float gx0, float gz0, int nx, int nz, float[] tops) {
		float x0 = q[o], y0 = q[o + 1], z0 = q[o + 2];
		float fnx = q[o + 12], fny = q[o + 13], fnz = q[o + 14];
		float minX = Float.MAX_VALUE, maxX = -Float.MAX_VALUE, minZ = Float.MAX_VALUE, maxZ = -Float.MAX_VALUE;
		float minY = Float.MAX_VALUE, maxY = -Float.MAX_VALUE;
		for (int k = 0; k < 4; k++) {
			minX = Math.min(minX, q[o + k * 3]);
			maxX = Math.max(maxX, q[o + k * 3]);
			minY = Math.min(minY, q[o + k * 3 + 1]);
			maxY = Math.max(maxY, q[o + k * 3 + 1]);
			minZ = Math.min(minZ, q[o + k * 3 + 2]);
			maxZ = Math.max(maxZ, q[o + k * 3 + 2]);
		}
		int i0 = Math.max(0, (int) Math.floor((minX - gx0) / CELL - 0.5f)), i1 = Math.min(nx - 1, (int) Math.ceil((maxX - gx0) / CELL - 0.5f));
		int j0 = Math.max(0, (int) Math.floor((minZ - gz0) / CELL - 0.5f)), j1 = Math.min(nz - 1, (int) Math.ceil((maxZ - gz0) / CELL - 0.5f));
		for (int i = i0; i <= i1; i++) {
			float cx = gx0 + (i + 0.5f) * CELL;
			for (int j = j0; j <= j1; j++) {
				float cz = gz0 + (j + 0.5f) * CELL;
				if (!inside(q, o, cx, cz)) {
					continue;
				}
				float y = y0 - (fnx * (cx - x0) + fnz * (cz - z0)) / fny;
				y = Math.max(minY, Math.min(maxY, y));
				int c = i * nz + j;
				if (y > tops[c]) {
					tops[c] = y;
				}
			}
		}
	}

	/** Is a point (x, z) inside a face's outline seen from above (its four corners, either way round)? */
	static boolean inside(float[] q, int o, float x, float z) {
		boolean pos = false, neg = false;
		for (int k = 0; k < 4; k++) {
			int a = o + k * 3, b = o + ((k + 1) & 3) * 3;
			float cross = (q[b] - q[a]) * (z - q[a + 2]) - (q[b + 2] - q[a + 2]) * (x - q[a]);
			if (cross > 1e-6f) {
				pos = true;
			} else if (cross < -1e-6f) {
				neg = true;
			}
		}
		return !(pos && neg);
	}

	/** Does the sky see a point of a face turned up (ship-local blocks, the model at rest): nothing higher over it? */
	public boolean exposed(float x, float y, float z) {
		if (gnx == 0) {
			return true;
		}
		int i = (int) Math.floor((x - gx0) / CELL), j = (int) Math.floor((z - gz0) / CELL);
		if (i < 0 || j < 0 || i >= gnx || j >= gnz) {
			return true;
		}
		float t = tops[i * gnz + j];
		return t == Float.NEGATIVE_INFINITY || y >= t - OPEN;
	}

	// ------------------------------------------------------------------ the weights (pure)

	/** The share of full height under which a face is fully muddy, of the wheels' top. */
	public static final float FULL = 0.12f;

	/** The top of the mud's band (blocks): from a third of the wheels at a trace of mud up to their top when it is full. */
	public static float mudTop(float level, float wheelTop) {
		return wheelTop * (0.35f + 0.65f * clamp01(level));
	}

	/** The top of the dust's band (blocks): higher and softer than the mud's, up to half as high again as the wheels. */
	public static float dustTop(float level, float wheelTop) {
		return wheelTop * (0.6f + 0.9f * clamp01(level));
	}

	/** A corner's weight in a band (1 under {@code full}, 0 at {@code top} and above, linear between). */
	public static float band(float y, float full, float top) {
		if (top <= full) {
			return y <= full ? 1 : 0;
		}
		return clamp01((top - y) / (top - full));
	}

	/** The weight of the mud and the dust at a wheel's hub (the rim: 1). */
	public static final float HUB = 0.15f;

	/** A wheel corner's weight by its distance from the wheel's centre over its radius: the rim muddy, the hub and the spokes' inner half less. */
	public static float wheel(float r, float radius) {
		if (!(radius > 1e-4f)) {
			return 1;
		}
		float t = clamp01((r / radius - 0.5f) / 0.45f);
		return HUB + (1 - HUB) * t * t * (3 - 2 * t);
	}

	/** A face's weight for the snow by how much it is turned up (its normal's y): flat tops fully, slopes less, walls none. */
	public static float snowUp(float normalY) {
		float t = clamp01((normalY - 0.35f) / 0.5f);
		return t * t * (3 - 2 * t);
	}

	/**
	 * The share of a face the mud, the dust cover at their levels at full weight (0..1: the texture is picked by it,
	 * {@link #cover}); the snow's opacity on a flat top.
	 */
	public static float mudAlpha(float level) {
		return level <= 0 ? 0 : MUD_MOST * (float) Math.pow(clamp01(level), 0.6);
	}

	public static float dustAlpha(float level) {
		return level <= 0 ? 0 : DUST_MOST * (float) Math.pow(clamp01(level), 0.6);
	}

	/** The most of a face the mud, the dust cover at their fullest (the wood and the paint always show through). */
	public static final float MUD_MOST = 0.72f, DUST_MOST = 0.45f;

	/**
	 * The patina's textures ({@code patine_1} to {@code patine_8}): {@code patine_k} shows the thickest {@code COVER_STEP * k}
	 * of its texels, opaque (the entity layers drop a texel by the texture's own alpha, before the vertex colour: the share
	 * covered can only be the texture's).
	 */
	public static final float COVER_STEP = 0.12f;
	public static final int COVERS = 8;

	/** The texture for a share of a face covered (1 to {@link #COVERS}), 0 when nothing shows. */
	public static int cover(float share) {
		if (!(share > 0.004f)) {
			return 0;
		}
		return Math.max(1, Math.min(COVERS, Math.round(share / COVER_STEP)));
	}

	/** The scale of the vertex alpha for a share: at full weight opaque (under the first texture's share, fainter). */
	public static float opacityScale(float share) {
		return 1f / Math.max(share, COVER_STEP);
	}

	/** The mud's and the dust's share laid together at full weight. */
	public static float dirtCover(float mudShare, float dustShare) {
		return 1 - (1 - clamp01(mudShare)) * (1 - clamp01(dustShare));
	}

	/** The snow's share of an up face (its texture): half of it at a trace, most of it when deep. */
	public static float snowCover(float level) {
		return level <= 0.01f ? 0 : 0.45f + 0.5f * clamp01(level);
	}

	public static float snowAlpha(float level) {
		return level <= 0.01f ? 0 : Math.min(1, 0.25f + level);
	}

	/** A leg bone's weight of its shade code (0: not a leg). */
	public static float leg(int shade) {
		return (shade & LEG) == 0 ? 0 : ((shade >> 4) & 15) / 15f;
	}

	/** The wheel of a shade code (-1: not a wheel). */
	public static int wheelOf(int shade) {
		return (shade & WHEEL) == 0 ? -1 : shade & 15;
	}

	/** The mud's colour, the dust's (beige, ochre), the snow's (0xRRGGBB, multiplied by the texture's grey). */
	public static final int MUD = 0x5E4630, DUST = 0xD2BE96, RED_DUST = 0xB77A50, SNOW = 0xF6F8FF;

	/**
	 * The colour of the mud and the dust laid together over a corner (ARGB): alpha {@code 1 - (1 - mud)(1 - dust)}, the
	 * colour by their shares; 0 when nothing shows.
	 */
	public static int dirt(float mudAlpha, float dustAlpha, int dustColor) {
		float am = clamp01(mudAlpha), ad = clamp01(dustAlpha);
		float a = 1 - (1 - am) * (1 - ad);
		if (a < 0.004f) {
			return 0;
		}
		float k = am / (am + ad);
		int r = Math.round(((MUD >> 16) & 0xFF) * k + ((dustColor >> 16) & 0xFF) * (1 - k));
		int g = Math.round(((MUD >> 8) & 0xFF) * k + ((dustColor >> 8) & 0xFF) * (1 - k));
		int b = Math.round((MUD & 0xFF) * k + (dustColor & 0xFF) * (1 - k));
		return Math.round(a * 255) << 24 | r << 16 | g << 8 | b;
	}

	/** The snow over a corner (ARGB), 0 when nothing shows. */
	public static int snow(float alpha) {
		float a = clamp01(alpha);
		return a < 0.004f ? 0 : Math.round(a * 255) << 24 | SNOW;
	}

	static float clamp01(float v) {
		return Float.isNaN(v) ? 0 : Math.max(0, Math.min(1, v));
	}
}
