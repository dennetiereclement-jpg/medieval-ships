package fr.medievalships.client.render;

import java.util.Arrays;

import org.joml.Matrix3f;
import org.joml.Matrix4f;

import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.util.math.MatrixStack;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.CaravanPatinaMask;

/**
 * Writes the patina's layers over a caravan's quads (1.49.0, team A): the same faces as the body's own pass, drawn again
 * with one of the patina's textures ({@code textures/misc/patine_k.png}, repeated at one texel per model pixel, picked by
 * the share covered: {@link CaravanPatinaMask#cover}) in a translucent layer, one pass for the mud and the dust, one for
 * the snow: the vertex colour tints it, its alpha fades the blotches (opaque at full weight, {@link #opScale}): the mud
 * and the dust on the lower faces by height (the faces taller than a band cut in strips so that the band keeps its
 * height), on the wheels by the distance to their centre, on the horse's legs by bone; the snow on the faces turned up
 * that the sky sees ({@link CaravanPatinaMask}). Each vertex is drawn a hair nearer the camera along its
 * line of sight ({@link #BIAS}: the same pixel on the screen, no flicker against the face under it). Faces seen from behind
 * are skipped, the cells out of view or above the band too. The layer of the body's runs (static or posed as a group) is
 * worked out once per caravan and per level of its patina, in the runs' own frames ({@link Bake}), then only placed each
 * frame. No allocation per frame (scratch arrays; one instance per renderer, render thread only).
 */
final class PatinaEmitter implements BbModel.MeshSink {
	/** The vertices scaled towards the camera by this (the depth a hair nearer, the same place on the screen). */
	static final float BIAS = 1f - 6e-4f;
	/** Faces taller than this across the band are cut in strips of it (blocks), at most {@link #MAX_STRIPS} each way. */
	static final float STRIP = 0.25f;
	static final int MAX_STRIPS = 6;
	/** A corner under this alpha shows nothing. */
	static final float LEAST = 0.004f;
	/** A quad whose corners all cover less than this (of 255) is not written. */
	static final int MIN_ALPHA = 5;
	/** Faces turned up at least this much (their normal's y) may take snow. */
	static final float SNOW_MIN_UP = 0.35f;
	/** Gametest: quads of mud and dust, quads of snow written (since the start). */
	static long dirtQuads, snowQuads;
	/** Gametest: the layers made again (a level changed) and the time spent baking them (nanoseconds). */
	static long rebakes, bakeNanos;

	private VertexConsumer vc;
	private Matrix4f position;
	private float m00, m01, m02, m10, m11, m12, m20, m21, m22, m30, m31, m32;
	private float n00, n01, n02, n10, n11, n12, n20, n21, n22;
	private final float[] baseM = new float[12], baseN = new float[9];
	private int light;
	private boolean cull;
	// what is drawn
	private CaravanPatinaMask mask;
	private boolean horse, dirtOn, snowOn;
	private float aMud, aDust, aSnow, mudTop, dustTop, full, dirtTop;
	private int dustColor;
	private float su = 1, sv = 1;
	/** The pass: the snow's (else the mud's and the dust's); the colours' alpha to the vertex alpha (the share at full weight opaque). */
	private boolean snowPass;
	private float opScale = 1;
	// the shade now: a wheel (-1: none), a leg's weight
	private int wheel = -1;
	private float legW;
	// the frame of the runs (pose), its ship-local rows
	private final float[] a = new float[12];
	private boolean posed;
	private float aNorm = 1;
	// the horse's placement (model blocks to the horse's frame)
	private float[] pre;
	/** Per caravan: each wheel's centre and radius of the last frame, and the sums of this one (9 floats a wheel). */
	private float[] wheels;
	static final int WHEEL_FLOATS = 9, WHEELS = 16;
	// the quad being written: corners in its frame, uvs, normal, ship-local positions
	private final float[] qp = new float[12], quv = new float[8], ql = new float[12];
	private float qnx, qny, qnz;
	// the centre and radius of the wheel of a run (its own frame) or of the last frame (ship-local)
	private float wcx, wcy, wcz, wr;
	private boolean wheelInData;
	// the strips: the grid's corners (frame), uvs, ship-local y, colours
	private static final int G = MAX_STRIPS + 1;
	private final float[] gp = new float[G * G * 3], guv = new float[G * G * 2];
	private final int[] gc = new int[G * G];
	private final int[] cc = new int[4];
	private final float[] wm = new float[4], wd = new float[4];
	/** The caravan's baked layer (null: each quad worked out as it comes), and whether it is being baked now. */
	private Bake bake;
	private boolean baking, twoSidedNow;
	/** The horse's quads come one by one through this (its placement first). */
	final BbModel.QuadSink horseSink = new BbModel.QuadSink() {
		@Override
		public void quad(float[] p, float[] uv, float[] n, boolean glow) {
			quad(p, uv, n, glow, false, false);
		}

		@Override
		public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit) {
			quad(p, uv, n, glow, lit, false);
		}

		@Override
		public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit, boolean twoSided) {
			horseQuad(p, uv, n, glow || lit, twoSided);
		}

		@Override
		public void shade(int shade) {
			PatinaEmitter.this.shade(shade);
		}
	};

	PatinaEmitter begin(MatrixStack.Entry entry, VertexConsumer vertices, int light, boolean cull) {
		this.vc = vertices;
		this.position = entry.getPositionMatrix();
		Matrix4f m = position;
		m00 = m.m00();
		m01 = m.m01();
		m02 = m.m02();
		m10 = m.m10();
		m11 = m.m11();
		m12 = m.m12();
		m20 = m.m20();
		m21 = m.m21();
		m22 = m.m22();
		m30 = m.m30();
		m31 = m.m31();
		m32 = m.m32();
		Matrix3f n = entry.getNormalMatrix();
		n00 = n.m00();
		n01 = n.m01();
		n02 = n.m02();
		n10 = n.m10();
		n11 = n.m11();
		n12 = n.m12();
		n20 = n.m20();
		n21 = n.m21();
		n22 = n.m22();
		baseM[0] = m00;
		baseM[1] = m10;
		baseM[2] = m20;
		baseM[3] = m30;
		baseM[4] = m01;
		baseM[5] = m11;
		baseM[6] = m21;
		baseM[7] = m31;
		baseM[8] = m02;
		baseM[9] = m12;
		baseM[10] = m22;
		baseM[11] = m32;
		baseN[0] = n00;
		baseN[1] = n10;
		baseN[2] = n20;
		baseN[3] = n01;
		baseN[4] = n11;
		baseN[5] = n21;
		baseN[6] = n02;
		baseN[7] = n12;
		baseN[8] = n22;
		this.light = light;
		this.cull = cull;
		posed = false;
		aNorm = 1;
		wheel = -1;
		legW = 0;
		pre = null;
		wheels = null;
		bake = null;
		baking = false;
		armorMode = false; // 1.49.4 (équipe C)
		return this;
	}

	/**
	 * The body's patina: mud, dust (its colour: red or beige), snow (0..1); {@code wheelMemory}: this caravan's wheels;
	 * {@code baked}: its layer worked out already (made again when a level changed); {@code snowPass}: the snow's pass (else
	 * the mud's and the dust's).
	 */
	PatinaEmitter body(CaravanPatinaMask mask, float mud, float dust, boolean red, float snow, float[] wheelMemory, Bake baked, boolean snowPass) {
		levels(mask, mud, dust, red, snow);
		pass(snowPass);
		horse = false;
		wheels = wheelMemory;
		bake = baked;
		if (bake != null && !bake.holds(mud, dust, red, snow)) {
			bake.reset(mud, dust, red, snow);
			rebakes++;
		}
		if (wheels != null) {
			// the centres and radii of the last frame's quads, the sums started again
			for (int w = 0; w < WHEELS; w++) {
				int o = w * WHEEL_FLOATS;
				if (wheels[o + 7] > 0) {
					wheels[o] = wheels[o + 4] / wheels[o + 7];
					wheels[o + 1] = wheels[o + 5] / wheels[o + 7];
					wheels[o + 2] = wheels[o + 6] / wheels[o + 7];
					wheels[o + 3] = wheels[o + 8];
				}
				wheels[o + 4] = wheels[o + 5] = wheels[o + 6] = wheels[o + 7] = wheels[o + 8] = 0;
			}
		}
		return this;
	}

	// ---- 1.49.4 (équipe C): the armour's patina (CaravanPatinaView.ArmorPass)
	/**
	 * The armour's bands, in its own frame (the armours' contract: raw pixels, here in blocks): the mud and the dust full under
	 * {@link #ARMOR_FULL}, gone at their tops (higher with the level: the bottoms of the skirts first, the caparison's lower half
	 * when deep); the snow on the faces turned up above {@link #ARMOR_SNOW_FROM} (the croup, the saddle, the crest), full from
	 * {@link #ARMOR_SNOW_FULL}. Heights of the armour as written, its skirts swung: the patina stays on its cloth.
	 */
	static final float ARMOR_FULL = 12.5f / 16f, ARMOR_MUD_TOP = 14f / 16f, ARMOR_MUD_RISE = 6f / 16f, ARMOR_DUST_TOP = 15f / 16f,
			ARMOR_DUST_RISE = 8f / 16f, ARMOR_SNOW_FROM = 27.5f / 16f, ARMOR_SNOW_FULL = 30.5f / 16f;
	/** The armour's texels per block (its drapery: 4.5 texels a pixel): the patina's grain one texel per armour pixel. */
	static final float ARMOR_TEXELS_PER_BLOCK = 72f;
	private boolean armorMode;

	/** The armour's quads come one by one through this (each part's transform first: {@link #armorMatrix}). */
	final BbModel.QuadSink armorSink = new BbModel.QuadSink() {
		@Override
		public void quad(float[] p, float[] uv, float[] n, boolean glow) {
			quad(p, uv, n, glow, false, false);
		}

		@Override
		public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit) {
			quad(p, uv, n, glow, lit, false);
		}

		@Override
		public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit, boolean twoSided) {
			armorQuad(p, uv, n, glow || lit, twoSided);
		}
	};

	/**
	 * The armour (1.49.4, team C): mud and dust by height on its skirts, snow on its top; {@code textureSize}: its texture's
	 * width (the patina's grain); then {@link #armorMatrix} before each part.
	 */
	PatinaEmitter armor(float mud, float dust, boolean red, float snow, boolean snowPass, int textureSize) {
		aMud = CaravanPatinaMask.mudAlpha(mud);
		aDust = CaravanPatinaMask.dustAlpha(dust);
		aSnow = CaravanPatinaMask.snowAlpha(snow);
		dustColor = red ? CaravanPatinaMask.RED_DUST : CaravanPatinaMask.DUST;
		full = ARMOR_FULL;
		mudTop = ARMOR_MUD_TOP + ARMOR_MUD_RISE * Math.max(0f, Math.min(1f, mud));
		dustTop = ARMOR_DUST_TOP + ARMOR_DUST_RISE * Math.max(0f, Math.min(1f, dust));
		dirtOn = aMud > LEAST || aDust > LEAST;
		dirtTop = dirtOn ? Math.max(aMud > LEAST ? mudTop : 0, aDust > LEAST ? dustTop : 0) : Float.NEGATIVE_INFINITY;
		snowOn = aSnow > LEAST;
		su = sv = CaravanPatinaMask.uvScale(textureSize, ARMOR_TEXELS_PER_BLOCK);
		mask = null;
		pass(snowPass);
		horse = false;
		armorMode = true;
		bake = null;
		return this;
	}

	/** The part's transform (its armour blocks to the horse's frame), before its quads. */
	void armorMatrix(float[] m) {
		pre = m;
	}

	/** A quad of the armour (its own frame, the cloth swung): weighed by its own heights, drawn in the horse's frame. */
	private void armorQuad(float[] p, float[] uv, float[] n, boolean skip, boolean twoSided) {
		if (skip || !armorMode) {
			return; // the glowing parts take none
		}
		float minY = Float.MAX_VALUE, maxY = -Float.MAX_VALUE;
		for (int k = 0; k < 4; k++) {
			float y = p[k * 3 + 1];
			minY = Math.min(minY, y);
			maxY = Math.max(maxY, y);
		}
		boolean dirt = !snowPass && dirtOn && minY < dirtTop;
		boolean snow = snowPass && snowOn && maxY > ARMOR_SNOW_FROM;
		if (!dirt && !snow) {
			return;
		}
		float[] m = pre;
		for (int k = 0; k < 4; k++) {
			float x = p[k * 3], y = p[k * 3 + 1], z = p[k * 3 + 2];
			ql[k * 3] = x;
			ql[k * 3 + 1] = y;
			ql[k * 3 + 2] = z;
			if (m != null) {
				qp[k * 3] = m[0] * x + m[1] * y + m[2] * z + m[3];
				qp[k * 3 + 1] = m[4] * x + m[5] * y + m[6] * z + m[7];
				qp[k * 3 + 2] = m[8] * x + m[9] * y + m[10] * z + m[11];
			} else {
				qp[k * 3] = x;
				qp[k * 3 + 1] = y;
				qp[k * 3 + 2] = z;
			}
		}
		float hx = n[0], hy = n[1], hz = n[2];
		if (m != null) {
			hx = m[0] * n[0] + m[1] * n[1] + m[2] * n[2];
			hy = m[4] * n[0] + m[5] * n[1] + m[6] * n[2];
			hz = m[8] * n[0] + m[9] * n[1] + m[10] * n[2];
			float len = (float) Math.sqrt(hx * hx + hy * hy + hz * hz);
			if (len < 1e-6f) {
				return;
			}
			hx /= len;
			hy /= len;
			hz /= len;
		}
		if (snow && hy <= SNOW_MIN_UP) {
			return;
		}
		System.arraycopy(uv, 0, quv, 0, 8);
		twoSidedNow = twoSided;
		// seen from behind: skipped (its cube's opposite face is in front)
		float nx = n00 * hx + n10 * hy + n20 * hz;
		float ny = n01 * hx + n11 * hy + n21 * hz;
		float nz = n02 * hx + n12 * hy + n22 * hz;
		float x0 = qp[0], y0 = qp[1], z0 = qp[2];
		float vx = m00 * x0 + m10 * y0 + m20 * z0 + m30;
		float vy = m01 * x0 + m11 * y0 + m21 * z0 + m31;
		float vz = m02 * x0 + m12 * y0 + m22 * z0 + m32;
		if (!twoSided && MeshEmitter.cullBackFaces && nx * vx + ny * vy + nz * vz > 0f) {
			return;
		}
		float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
		if (len > 1e-8f) {
			nx /= len;
			ny /= len;
			nz /= len;
		}
		if (dirt) {
			dirt(nx, ny, nz, minY, maxY);
			return;
		}
		float up = CaravanPatinaMask.snowUp(hy);
		boolean anything = false;
		for (int k = 0; k < 4; k++) {
			float h = CaravanPatinaMask.band(-ql[k * 3 + 1], -ARMOR_SNOW_FULL, -ARMOR_SNOW_FROM);
			cc[k] = CaravanPatinaMask.snow(aSnow * up * h);
			anything |= cc[k] >>> 24 >= MIN_ALPHA;
		}
		if (!anything) {
			return;
		}
		quadStart(nx, ny, nz, true);
		for (int k = 0; k < 4; k++) {
			out(qp[k * 3], qp[k * 3 + 1], qp[k * 3 + 2], cc[k], quv[k * 2] * su * 0.5f + 0.37f, quv[k * 2 + 1] * sv * 0.5f + 0.61f, nx, ny, nz);
		}
	}

	/** The horse's legs: mud and dust by bone, no snow; {@code placement}: its model's blocks to the horse's frame. */
	PatinaEmitter horse(CaravanPatinaMask mask, float mud, float dust, boolean red, float[] placement) {
		levels(mask, mud, dust, red, 0);
		pass(false);
		horse = true;
		pre = placement;
		bake = null;
		return this;
	}

	private void pass(boolean snow) {
		snowPass = snow;
		opScale = snow ? 1f / Math.max(aSnow, 0.01f) : CaravanPatinaMask.opacityScale(CaravanPatinaMask.dirtCover(aMud, aDust));
	}

	private void levels(CaravanPatinaMask mask, float mud, float dust, boolean red, float snow) {
		this.mask = mask;
		aMud = CaravanPatinaMask.mudAlpha(mud);
		aDust = CaravanPatinaMask.dustAlpha(dust);
		aSnow = CaravanPatinaMask.snowAlpha(snow);
		dustColor = red ? CaravanPatinaMask.RED_DUST : CaravanPatinaMask.DUST;
		mudTop = CaravanPatinaMask.mudTop(mud, mask.wheelTop);
		dustTop = CaravanPatinaMask.dustTop(dust, mask.wheelTop);
		full = CaravanPatinaMask.FULL * mask.wheelTop;
		dirtOn = aMud > LEAST || aDust > LEAST;
		dirtTop = dirtOn ? Math.max(aMud > LEAST ? mudTop : 0, aDust > LEAST ? dustTop : 0) : Float.NEGATIVE_INFINITY;
		snowOn = aSnow > LEAST;
		su = mask.uvScaleU;
		sv = mask.uvScaleV;
	}

	@Override
	public void shade(int shade) {
		wheel = CaravanPatinaMask.wheelOf(shade);
		legW = CaravanPatinaMask.leg(shade);
	}

	@Override
	public boolean cellVisible(float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
		if (snowPass ? !snowOn : minY > dirtTop) {
			return false; // the mud's pass: above the band, nothing on it
		}
		return !cull || RenderCulling.visible(position, minX, minY, minZ, maxX, maxY, maxZ);
	}

	@Override
	public boolean posable() {
		return true;
	}

	@Override
	public void pose(float[] p) {
		System.arraycopy(p, 0, a, 0, 12);
		posed = true;
		float rl = (float) Math.sqrt(a[4] * a[4] + a[5] * a[5] + a[6] * a[6]);
		aNorm = rl > 1e-8f ? 1f / rl : 1f;
		float[] b = baseM;
		float e00 = b[0] * a[0] + b[1] * a[4] + b[2] * a[8], e01 = b[0] * a[1] + b[1] * a[5] + b[2] * a[9];
		float e02 = b[0] * a[2] + b[1] * a[6] + b[2] * a[10], e03 = b[0] * a[3] + b[1] * a[7] + b[2] * a[11] + b[3];
		float e10 = b[4] * a[0] + b[5] * a[4] + b[6] * a[8], e11 = b[4] * a[1] + b[5] * a[5] + b[6] * a[9];
		float e12 = b[4] * a[2] + b[5] * a[6] + b[6] * a[10], e13 = b[4] * a[3] + b[5] * a[7] + b[6] * a[11] + b[7];
		float e20 = b[8] * a[0] + b[9] * a[4] + b[10] * a[8], e21 = b[8] * a[1] + b[9] * a[5] + b[10] * a[9];
		float e22 = b[8] * a[2] + b[9] * a[6] + b[10] * a[10], e23 = b[8] * a[3] + b[9] * a[7] + b[10] * a[11] + b[11];
		m00 = e00;
		m10 = e01;
		m20 = e02;
		m30 = e03;
		m01 = e10;
		m11 = e11;
		m21 = e12;
		m31 = e13;
		m02 = e20;
		m12 = e21;
		m22 = e22;
		m32 = e23;
		float[] c = baseN;
		n00 = c[0] * a[0] + c[1] * a[4] + c[2] * a[8];
		n10 = c[0] * a[1] + c[1] * a[5] + c[2] * a[9];
		n20 = c[0] * a[2] + c[1] * a[6] + c[2] * a[10];
		n01 = c[3] * a[0] + c[4] * a[4] + c[5] * a[8];
		n11 = c[3] * a[1] + c[4] * a[5] + c[5] * a[9];
		n21 = c[3] * a[2] + c[4] * a[6] + c[5] * a[10];
		n02 = c[6] * a[0] + c[7] * a[4] + c[8] * a[8];
		n12 = c[6] * a[1] + c[7] * a[5] + c[8] * a[9];
		n22 = c[6] * a[2] + c[7] * a[6] + c[8] * a[10];
	}

	@Override
	public void unpose() {
		posed = false;
		aNorm = 1;
		float[] b = baseM, c = baseN;
		m00 = b[0];
		m10 = b[1];
		m20 = b[2];
		m30 = b[3];
		m01 = b[4];
		m11 = b[5];
		m21 = b[6];
		m31 = b[7];
		m02 = b[8];
		m12 = b[9];
		m22 = b[10];
		m32 = b[11];
		n00 = c[0];
		n10 = c[1];
		n20 = c[2];
		n01 = c[3];
		n11 = c[4];
		n21 = c[5];
		n02 = c[6];
		n12 = c[7];
		n22 = c[8];
	}

	// ------------------------------------------------------------------ the quads

	@Override
	public void mesh(float[] d, int from, int to, int lightClass, boolean twoSided) {
		if (lightClass != BbModel.LIGHT_WORLD || horse) {
			return; // the glowing and lamp-lit faces (windows, the inside's lining) take none
		}
		if (bake != null) {
			int run = bake.find(d, from, to);
			if (run < 0) {
				// first seen at these levels: worked out once, in the run's own frame
				long t0 = System.nanoTime();
				int start = bake.quads;
				baking = true;
				try {
					work(d, from, to, twoSided);
				} finally {
					baking = false;
				}
				run = bake.add(d, from, to, start);
				bakeNanos += System.nanoTime() - t0;
			}
			placeBaked(bake.qStart[run], bake.qEnd[run]);
			return;
		}
		work(d, from, to, twoSided);
	}

	/** The quads of a run, one by one: written now, or into the bake. */
	private void work(float[] d, int from, int to, boolean twoSided) {
		wheelInData = false;
		if (wheel >= 0) {
			// a wheel's run: its centre and radius in its own frame (it turns about it)
			float sx = 0, sy = 0, sz = 0;
			int n = 0;
			for (int q = from; q < to; q++) {
				int o = q * BbModel.QUAD_FLOATS;
				for (int k = 0; k < 4; k++) {
					sx += d[o + k * 5];
					sy += d[o + k * 5 + 1];
					sz += d[o + k * 5 + 2];
					n++;
				}
			}
			if (n > 0) {
				wcx = sx / n;
				wcy = sy / n;
				wcz = sz / n;
				float r = 0;
				for (int q = from; q < to; q++) {
					int o = q * BbModel.QUAD_FLOATS;
					for (int k = 0; k < 4; k++) {
						float dx = d[o + k * 5] - wcx, dy = d[o + k * 5 + 1] - wcy, dz = d[o + k * 5 + 2] - wcz;
						r = Math.max(r, dx * dx + dy * dy + dz * dz);
					}
				}
				wr = (float) Math.sqrt(r);
				wheelInData = true;
			}
		}
		for (int q = from; q < to; q++) {
			int o = q * BbModel.QUAD_FLOATS;
			for (int k = 0; k < 4; k++) {
				int c = o + k * 5;
				qp[k * 3] = d[c];
				qp[k * 3 + 1] = d[c + 1];
				qp[k * 3 + 2] = d[c + 2];
				quv[k * 2] = d[c + 3];
				quv[k * 2 + 1] = d[c + 4];
			}
			qnx = d[o + 20];
			qny = d[o + 21];
			qnz = d[o + 22];
			emit(twoSided);
		}
	}

	@Override
	public void quad(float[] p, float[] uv, float[] n, boolean glow) {
		quad(p, uv, n, glow, false, true);
	}

	@Override
	public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit) {
		quad(p, uv, n, glow, lit, true);
	}

	/** A quad of an animated bone, ship-local. */
	@Override
	public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit, boolean twoSided) {
		if (glow || lit || horse) {
			return;
		}
		System.arraycopy(p, 0, qp, 0, 12);
		System.arraycopy(uv, 0, quv, 0, 8);
		qnx = n[0];
		qny = n[1];
		qnz = n[2];
		wheelInData = false;
		if (wheel >= 0 && wheels != null && wheel < WHEELS) {
			// the wheel's centre and radius of the last frame (ship-local); this frame's summed for the next
			int o = wheel * WHEEL_FLOATS;
			wcx = wheels[o];
			wcy = wheels[o + 1];
			wcz = wheels[o + 2];
			wr = wheels[o + 3];
			for (int k = 0; k < 4; k++) {
				float x = p[k * 3], y = p[k * 3 + 1], z = p[k * 3 + 2];
				wheels[o + 4] += x;
				wheels[o + 5] += y;
				wheels[o + 6] += z;
				wheels[o + 7]++;
				float dx = x - wcx, dy = y - wcy, dz = z - wcz;
				wheels[o + 8] = Math.max(wheels[o + 8], (float) Math.sqrt(dx * dx + dy * dy + dz * dz));
			}
		}
		emit(twoSided);
	}

	/** A quad of the horse (its model's blocks): placed in the horse's frame, by its leg's weight. */
	private void horseQuad(float[] p, float[] uv, float[] n, boolean skip, boolean twoSided) {
		if (skip || legW <= 0 || !dirtOn) {
			return;
		}
		float[] m = pre;
		for (int k = 0; k < 4; k++) {
			float x = p[k * 3], y = p[k * 3 + 1], z = p[k * 3 + 2];
			if (m != null) {
				qp[k * 3] = m[0] * x + m[1] * y + m[2] * z + m[3];
				qp[k * 3 + 1] = m[4] * x + m[5] * y + m[6] * z + m[7];
				qp[k * 3 + 2] = m[8] * x + m[9] * y + m[10] * z + m[11];
			} else {
				qp[k * 3] = x;
				qp[k * 3 + 1] = y;
				qp[k * 3 + 2] = z;
			}
		}
		float nx = n[0], ny = n[1], nz = n[2];
		if (m != null) {
			nx = m[0] * n[0] + m[1] * n[1] + m[2] * n[2];
			ny = m[4] * n[0] + m[5] * n[1] + m[6] * n[2];
			nz = m[8] * n[0] + m[9] * n[1] + m[10] * n[2];
			float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
			if (len < 1e-6f) {
				return;
			}
			nx /= len;
			ny /= len;
			nz /= len;
		}
		System.arraycopy(uv, 0, quv, 0, 8);
		qnx = nx;
		qny = ny;
		qnz = nz;
		wheelInData = false;
		emit(twoSided);
	}

	/** Writes the quad in {@link #qp}: its mud and dust, then its snow. */
	private void emit(boolean twoSided) {
		// ship-local corners and the normal's y
		float minY = Float.MAX_VALUE, maxY = -Float.MAX_VALUE;
		for (int k = 0; k < 4; k++) {
			float x = qp[k * 3], y = qp[k * 3 + 1], z = qp[k * 3 + 2];
			if (posed) {
				ql[k * 3] = a[0] * x + a[1] * y + a[2] * z + a[3];
				ql[k * 3 + 1] = a[4] * x + a[5] * y + a[6] * z + a[7];
				ql[k * 3 + 2] = a[8] * x + a[9] * y + a[10] * z + a[11];
			} else {
				ql[k * 3] = x;
				ql[k * 3 + 1] = y;
				ql[k * 3 + 2] = z;
			}
			minY = Math.min(minY, ql[k * 3 + 1]);
			maxY = Math.max(maxY, ql[k * 3 + 1]);
		}
		float up = posed ? (a[4] * qnx + a[5] * qny + a[6] * qnz) * aNorm : qny;
		boolean snow = snowOn && !horse && wheel < 0 && up > SNOW_MIN_UP;
		boolean dirt = dirtOn && (horse || wheel >= 0 || minY < dirtTop);
		if (!baking) {
			// written now: this pass's only (baked: both, each placed by its pass)
			if (snowPass) {
				dirt = false;
			} else {
				snow = false;
			}
		}
		if (!snow && !dirt) {
			return;
		}
		twoSidedNow = twoSided;
		float nx, ny, nz;
		if (baking) {
			// baked in the run's own frame, seen from anywhere: the normal as it is, placed (and culled) each frame
			nx = qnx;
			ny = qny;
			nz = qnz;
		} else {
			// seen from behind: skipped (its cube's opposite face is in front)
			nx = n00 * qnx + n10 * qny + n20 * qnz;
			ny = n01 * qnx + n11 * qny + n21 * qnz;
			nz = n02 * qnx + n12 * qny + n22 * qnz;
			float x0 = qp[0], y0 = qp[1], z0 = qp[2];
			float vx = m00 * x0 + m10 * y0 + m20 * z0 + m30;
			float vy = m01 * x0 + m11 * y0 + m21 * z0 + m31;
			float vz = m02 * x0 + m12 * y0 + m22 * z0 + m32;
			if (!twoSided && MeshEmitter.cullBackFaces && nx * vx + ny * vy + nz * vz > 0f) {
				return;
			}
		}
		float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
		if (len > 1e-8f) {
			nx /= len;
			ny /= len;
			nz /= len;
		}
		if (dirt) {
			dirt(nx, ny, nz, minY, maxY);
		}
		if (snow) {
			snow(nx, ny, nz, CaravanPatinaMask.snowUp(up));
		}
	}

	/** The mud and the dust of the quad: by bone (the horse), by the distance to the wheel's centre, or by height (strips). */
	private void dirt(float nx, float ny, float nz, float minY, float maxY) {
		boolean anything = false;
		for (int k = 0; k < 4; k++) {
			float w, v;
			if (horse) {
				w = v = legW;
			} else if (wheel >= 0) {
				float dx, dy, dz;
				if (wheelInData) {
					dx = qp[k * 3] - wcx;
					dy = qp[k * 3 + 1] - wcy;
					dz = qp[k * 3 + 2] - wcz;
				} else {
					dx = ql[k * 3] - wcx;
					dy = ql[k * 3 + 1] - wcy;
					dz = ql[k * 3 + 2] - wcz;
				}
				w = v = CaravanPatinaMask.wheel((float) Math.sqrt(dx * dx + dy * dy + dz * dz), wr);
			} else {
				float y = ql[k * 3 + 1];
				w = CaravanPatinaMask.band(y, full, mudTop);
				v = CaravanPatinaMask.band(y, full, dustTop);
			}
			wm[k] = w;
			wd[k] = v;
			cc[k] = CaravanPatinaMask.dirt(aMud * w, aDust * v, dustColor);
			anything |= cc[k] >>> 24 >= MIN_ALPHA;
		}
		if (!anything) {
			return;
		}
		if (!horse && wheel < 0 && maxY - minY > STRIP) {
			strips(nx, ny, nz);
			return;
		}
		quadStart(nx, ny, nz, false);
		for (int k = 0; k < 4; k++) {
			out(qp[k * 3], qp[k * 3 + 1], qp[k * 3 + 2], cc[k], quv[k * 2] * su, quv[k * 2 + 1] * sv, nx, ny, nz);
		}
	}

	/** A face taller than a strip across the band: cut in strips (bilinear over its corners), each strip's corners by height. */
	private void strips(float nx, float ny, float nz) {
		float dyS = Math.max(Math.abs(ql[4] - ql[1]), Math.abs(ql[7] - ql[10]));
		float dyT = Math.max(Math.abs(ql[10] - ql[1]), Math.abs(ql[7] - ql[4]));
		int ns = Math.max(1, Math.min(MAX_STRIPS, (int) Math.ceil(dyS / STRIP)));
		int nt = Math.max(1, Math.min(MAX_STRIPS, (int) Math.ceil(dyT / STRIP)));
		for (int j = 0; j <= nt; j++) {
			float t = j / (float) nt;
			for (int i = 0; i <= ns; i++) {
				float s = i / (float) ns;
				float w0 = (1 - s) * (1 - t), w1 = s * (1 - t), w2 = s * t, w3 = (1 - s) * t;
				int g = j * G + i;
				gp[g * 3] = w0 * qp[0] + w1 * qp[3] + w2 * qp[6] + w3 * qp[9];
				gp[g * 3 + 1] = w0 * qp[1] + w1 * qp[4] + w2 * qp[7] + w3 * qp[10];
				gp[g * 3 + 2] = w0 * qp[2] + w1 * qp[5] + w2 * qp[8] + w3 * qp[11];
				guv[g * 2] = (w0 * quv[0] + w1 * quv[2] + w2 * quv[4] + w3 * quv[6]) * su;
				guv[g * 2 + 1] = (w0 * quv[1] + w1 * quv[3] + w2 * quv[5] + w3 * quv[7]) * sv;
				float y = w0 * ql[1] + w1 * ql[4] + w2 * ql[7] + w3 * ql[10];
				gc[g] = CaravanPatinaMask.dirt(aMud * CaravanPatinaMask.band(y, full, mudTop), aDust * CaravanPatinaMask.band(y, full, dustTop), dustColor);
			}
		}
		for (int j = 0; j < nt; j++) {
			for (int i = 0; i < ns; i++) {
				int g0 = j * G + i, g1 = g0 + 1, g2 = g0 + G + 1, g3 = g0 + G;
				if (gc[g0] >>> 24 < MIN_ALPHA && gc[g1] >>> 24 < MIN_ALPHA && gc[g2] >>> 24 < MIN_ALPHA && gc[g3] >>> 24 < MIN_ALPHA) {
					continue;
				}
				quadStart(nx, ny, nz, false);
				gridVertex(g0, nx, ny, nz);
				gridVertex(g1, nx, ny, nz);
				gridVertex(g2, nx, ny, nz);
				gridVertex(g3, nx, ny, nz);
			}
		}
	}

	private void gridVertex(int g, float nx, float ny, float nz) {
		out(gp[g * 3], gp[g * 3 + 1], gp[g * 3 + 2], gc[g], guv[g * 2], guv[g * 2 + 1], nx, ny, nz);
	}

	/** The snow of a quad turned up: at each corner the sky sees (looked at a little inside the face), {@code up} its slope's weight. */
	private void snow(float nx, float ny, float nz, float up) {
		float cx = (ql[0] + ql[3] + ql[6] + ql[9]) * 0.25f, cy = (ql[1] + ql[4] + ql[7] + ql[10]) * 0.25f, cz = (ql[2] + ql[5] + ql[8] + ql[11]) * 0.25f;
		boolean anything = false;
		for (int k = 0; k < 4; k++) {
			float x = ql[k * 3] + (cx - ql[k * 3]) * 0.2f, y = ql[k * 3 + 1] + (cy - ql[k * 3 + 1]) * 0.2f, z = ql[k * 3 + 2] + (cz - ql[k * 3 + 2]) * 0.2f;
			cc[k] = mask.exposed(x, y, z) ? CaravanPatinaMask.snow(aSnow * up) : 0;
			anything |= cc[k] >>> 24 >= MIN_ALPHA;
		}
		if (!anything) {
			return;
		}
		quadStart(nx, ny, nz, true);
		for (int k = 0; k < 4; k++) {
			// the snow's grain twice as large as the mud's, elsewhere in the texture
			out(qp[k * 3], qp[k * 3 + 1], qp[k * 3 + 2], cc[k], quv[k * 2] * su * 0.5f + 0.37f, quv[k * 2 + 1] * sv * 0.5f + 0.61f, nx, ny, nz);
		}
	}

	/** A quad begins: counted and written now, or a place for it in the bake (its normal in the run's frame). */
	private void quadStart(float nx, float ny, float nz, boolean snow) {
		if (baking) {
			bake.startQuad(nx, ny, nz, twoSidedNow, snow);
			return;
		}
		if (snow) {
			snowQuads++;
		} else {
			dirtQuads++;
		}
		RenderStats.quads++;
	}

	private void out(float x, float y, float z, int color, float u, float v, float nx, float ny, float nz) {
		if (baking) {
			bake.vertex(x, y, z, color, u, v);
		} else {
			vertex(x, y, z, color, u, v, nx, ny, nz);
		}
	}

	/** The baked quads of a run, placed in this frame (and those seen from behind skipped). */
	private void placeBaked(int q0, int q1) {
		float[] f = bake.f;
		int[] c = bake.c;
		for (int q = q0; q < q1; q++) {
			int o = q * Bake.QF, oc = q * 4;
			int flags = (int) f[o + 23];
			if (((flags & Bake.SNOW) != 0) != snowPass) {
				continue; // the other pass's
			}
			float bx = f[o + 20], by = f[o + 21], bz = f[o + 22];
			float nx = n00 * bx + n10 * by + n20 * bz;
			float ny = n01 * bx + n11 * by + n21 * bz;
			float nz = n02 * bx + n12 * by + n22 * bz;
			if ((flags & Bake.TWO_SIDED) == 0 && MeshEmitter.cullBackFaces) {
				float x0 = f[o], y0 = f[o + 1], z0 = f[o + 2];
				float vx = m00 * x0 + m10 * y0 + m20 * z0 + m30;
				float vy = m01 * x0 + m11 * y0 + m21 * z0 + m31;
				float vz = m02 * x0 + m12 * y0 + m22 * z0 + m32;
				if (nx * vx + ny * vy + nz * vz > 0f) {
					continue;
				}
			}
			float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
			if (len > 1e-8f) {
				nx /= len;
				ny /= len;
				nz /= len;
			}
			if ((flags & Bake.SNOW) != 0) {
				snowQuads++;
			} else {
				dirtQuads++;
			}
			RenderStats.quads++;
			for (int k = 0; k < 4; k++) {
				vertex(f[o + k * 3], f[o + k * 3 + 1], f[o + k * 3 + 2], c[oc + k], f[o + 12 + k * 2], f[o + 13 + k * 2], nx, ny, nz);
			}
		}
	}

	private void vertex(float x, float y, float z, int color, float u, float v, float nx, float ny, float nz) {
		float vx = m00 * x + m10 * y + m20 * z + m30;
		float vy = m01 * x + m11 * y + m21 * z + m31;
		float vz = m02 * x + m12 * y + m22 * z + m32;
		int alpha = Math.min(255, (int) ((color >>> 24) * opScale + 0.5f));
		vc.vertex(vx * BIAS, vy * BIAS, vz * BIAS, alpha << 24 | color & 0xFFFFFF, u, v, OverlayTexture.DEFAULT_UV, light, nx, ny, nz);
	}

	/**
	 * A caravan's patina layer worked out once per level (render thread): its quads in their runs' own frames (corners, uvs,
	 * normal, flags; colours apart), and where each run's quads are (the run told by its data and its range). Grown while
	 * baking only; made again from nothing when a level changes, or when it holds too many runs (a model reloaded).
	 */
	static final class Bake {
		/** Floats a quad: 4 corners (12), 4 uvs (8), the normal (3), its flags (1). */
		static final int QF = 24;
		static final int TWO_SIDED = 1, SNOW = 2;
		private static final int MAX_RUNS = 8192;
		float[] f = new float[QF * 512];
		int[] c = new int[4 * 512];
		int quads;
		private int corner;
		// the runs: open addressing on (data, from, to)
		private float[][] keyData = new float[256][];
		private int[] keyFrom = new int[256], keyTo = new int[256];
		int[] qStart = new int[256], qEnd = new int[256];
		private int runs;
		private float mud = -1, dust = -1, snow = -1;
		private boolean red;

		boolean holds(float mud, float dust, boolean red, float snow) {
			return this.mud == mud && this.dust == dust && this.red == red && this.snow == snow;
		}

		void reset(float mud, float dust, boolean red, float snow) {
			this.mud = mud;
			this.dust = dust;
			this.red = red;
			this.snow = snow;
			quads = 0;
			runs = 0;
			Arrays.fill(keyData, null);
		}

		private int slot(float[] d, int from, int to) {
			int h = (System.identityHashCode(d) * 0x9E3779B9 + from * 31 + to) * 0x85EBCA6B;
			return (h ^ h >>> 15) & (keyData.length - 1);
		}

		/** The run's place, or -1 when not baked yet. */
		int find(float[] d, int from, int to) {
			int mask = keyData.length - 1;
			for (int i = slot(d, from, to);; i = i + 1 & mask) {
				float[] k = keyData[i];
				if (k == null) {
					return -1;
				}
				if (k == d && keyFrom[i] == from && keyTo[i] == to) {
					return i;
				}
			}
		}

		/** A run baked: its quads from {@code start} to now; its place. */
		int add(float[] d, int from, int to, int start) {
			if (runs >= MAX_RUNS) {
				// a model reloaded, its old runs kept for nothing: everything again from this one
				int keep = quads - start;
				System.arraycopy(f, start * QF, f, 0, keep * QF);
				System.arraycopy(c, start * 4, c, 0, keep * 4);
				quads = keep;
				start = 0;
				runs = 0;
				Arrays.fill(keyData, null);
			}
			if ((runs + 1) * 2 > keyData.length) {
				grow();
			}
			int mask = keyData.length - 1;
			int i = slot(d, from, to);
			while (keyData[i] != null) {
				i = i + 1 & mask;
			}
			keyData[i] = d;
			keyFrom[i] = from;
			keyTo[i] = to;
			qStart[i] = start;
			qEnd[i] = quads;
			runs++;
			return i;
		}

		private void grow() {
			float[][] od = keyData;
			int[] of = keyFrom, ot = keyTo, os = qStart, oe = qEnd;
			int n = od.length * 2;
			keyData = new float[n][];
			keyFrom = new int[n];
			keyTo = new int[n];
			qStart = new int[n];
			qEnd = new int[n];
			int mask = n - 1;
			for (int j = 0; j < od.length; j++) {
				if (od[j] == null) {
					continue;
				}
				int i = slot(od[j], of[j], ot[j]);
				while (keyData[i] != null) {
					i = i + 1 & mask;
				}
				keyData[i] = od[j];
				keyFrom[i] = of[j];
				keyTo[i] = ot[j];
				qStart[i] = os[j];
				qEnd[i] = oe[j];
			}
		}

		void startQuad(float nx, float ny, float nz, boolean twoSided, boolean isSnow) {
			if ((quads + 1) * QF > f.length) {
				f = Arrays.copyOf(f, f.length * 2);
				c = Arrays.copyOf(c, c.length * 2);
			}
			int o = quads * QF;
			f[o + 20] = nx;
			f[o + 21] = ny;
			f[o + 22] = nz;
			f[o + 23] = (twoSided ? TWO_SIDED : 0) | (isSnow ? SNOW : 0);
			quads++;
			corner = 0;
		}

		void vertex(float x, float y, float z, int color, float u, float v) {
			int q = quads - 1, k = corner++;
			if (q < 0 || k > 3) {
				return;
			}
			int o = q * QF;
			f[o + k * 3] = x;
			f[o + k * 3 + 1] = y;
			f[o + k * 3 + 2] = z;
			f[o + 12 + k * 2] = u;
			f[o + 13 + k * 2] = v;
			c[q * 4 + k] = color;
		}
	}
}
