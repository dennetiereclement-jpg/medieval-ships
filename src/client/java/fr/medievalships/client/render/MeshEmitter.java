package fr.medievalships.client.render;

import org.joml.Matrix3f;
import org.joml.Matrix4f;

import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.util.math.MatrixStack;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.CaravanShades;
import fr.medievalships.client.model.ViewPlanes;

/**
 * Writes a model's quads to a vertex consumer with the least work per vertex (1.29.0): the runs of the static mesh
 * ({@link BbModel.MeshSink#mesh}) and the quads of the animated bones alike go through the one-call
 * {@link VertexConsumer#vertex(float, float, float, int, float, float, int, int, float, float, float)} that the vanilla
 * buffer builder (and Sodium's) writes straight to memory, the positions and the face normal transformed here from the
 * command's matrices (no vector allocated, the normal once per face). A cell of the static mesh is skipped when it is
 * out of the frame's view ({@link RenderCulling}), and a face whose cube has the face opposite to it is skipped when it
 * is seen from behind (that face hides it; the two-sided faces are never skipped): the same picture with fewer vertices.
 * One instance per renderer, filled before each command runs ({@link #begin}); render thread only.
 *
 * <p>The corners come counter-clockwise seen from the normal's side ({@link BbModel.QuadSink}, 1.30.0) and are written in
 * that order: the entity layers with per-face lighting light the front of a face by its normal, its back by the reversed
 * normal, so a top face is lit as a top (it was lit as a bottom, dark, while the corners came clockwise).
 */
final class MeshEmitter implements BbModel.MeshSink {
	/** Back faces of the cubes skipped (benchmark toggle; the furled sails and effects keep both faces anyway). */
	static volatile boolean cullBackFaces = true;
	private static final int COLOR = 0xFFFFFFFF;
	private VertexConsumer vertices;
	private Matrix4f position;
	private float m00, m01, m02, m10, m11, m12, m20, m21, m22, m30, m31, m32;
	private float n00, n01, n02, n10, n11, n12, n20, n21, n22;
	/**
	 * 1.45.0: the command's own matrices (position 3x4 and normal 3x3, row major: output row, input column), from which
	 * {@link #pose} combines a bone's and to which {@link #unpose} comes back.
	 */
	private final float[] baseM = new float[12], baseN = new float[9];
	private float shineX, shineY, shineZ;
	private int lightWorld, lightLamps, lightGlow;
	private boolean shine, cull, backCull;
	/** Vertex colour of this command (ARGB): white, or a ghost ship's glow with its pulsing alpha (1.35.0). */
	private int tint = COLOR;
	/**
	 * Vertex colour of the glowing faces ({@code glow*} cubes) of this command: the same as {@link #tint}, or (1.36.0) the
	 * pulsing brightness of a necromantic decoration's {@code pulse_*} bone, its other faces staying white.
	 */
	private int glowTint = COLOR;
	// ---- 1.46.0 (team C): the bones' shades (a caravan's lanterns out, its muddy wheels) and the weather on its body
	/** The command's own lights, tints and shine, which a shade changes ({@link #shade}) and comes back to. */
	private int baseLightLamps, baseLightGlow, baseGlowTint = COLOR;
	private boolean baseShine;
	/** The wheel's mud of the shade now (0..1: one tint for the whole bone), the body wet (0..1), its mud (0..1, by height). */
	private float grime, wet, mud;
	/** The weather tints the plain faces (the slow path: a colour per vertex). */
	private boolean weathered;
	/** The ship-local y of a position in the frame of the runs ({@link #pose}: a row of its matrix; at rest y itself), and of a normal. */
	private float ay0, ay1 = 1, ay2, ay3, ayNormal = 1;
	/** The glass of a lantern out: dimmed (ARGB, multiplied with its texture). */
	static final int GLASS_OUT = 0xFFA09A94;
	/** The mud's colour (multiplied with the texture), how muddy it gets at most; the wet body's darkening on the sides and on top. */
	static final float MUD_R = 0.50f, MUD_G = 0.39f, MUD_B = 0.27f, MUD_MAX = 0.85f, WET_SIDE = 0.30f, WET_TOP = 0.12f;
	/** The mud by height (ship-local blocks): full below the first, none above the second. */
	static final float MUD_LOW = 0.35f, MUD_HIGH = 1.45f;
	// ---- 1.49.0 (équipe O2): the quads wholly out of the view skipped (RenderCulling.PLANES)
	/** This command tests its quads against the view (a world command with the culling on; not 1.48.1's way). */
	private boolean quadCull;
	/** The cell whose runs follow is inside the view by more than the quads' margin: its quads need no test. */
	private boolean cellInside;
	/** The rigid group whose runs follow lies wholly out of the view ({@link #runBounds}): none of its quads is written. */
	private boolean runsOutside;

	/**
	 * @param lightWorld lightmap of the faces lit by the world, {@code lightLamps} of the {@code lit} faces (a vessel's
	 *                   rooms), {@code lightGlow} of the {@code glow} faces
	 * @param shine      the glowing faces take an up normal (full entity shading whatever way they face)
	 * @param cull       cells of the static mesh out of view are skipped
	 * @param backCull   faces seen from behind are skipped (when their cube has the opposite face)
	 */
	MeshEmitter begin(MatrixStack.Entry entry, VertexConsumer vertices, int lightWorld, int lightLamps, int lightGlow, boolean shine, boolean cull,
			boolean backCull) {
		return begin(entry, vertices, lightWorld, lightLamps, lightGlow, shine, cull, backCull, COLOR);
	}

	/** {@link #begin} with a vertex colour (ARGB) other than white: a ghost ship's emissive pass, its alpha pulsing (1.35.0). */
	MeshEmitter begin(MatrixStack.Entry entry, VertexConsumer vertices, int lightWorld, int lightLamps, int lightGlow, boolean shine, boolean cull,
			boolean backCull, int color) {
		return begin(entry, vertices, lightWorld, lightLamps, lightGlow, shine, cull, backCull, color, color);
	}

	/**
	 * {@link #begin} with one vertex colour (ARGB) for the plain and lamp-lit faces and another for the glowing faces: the
	 * slow pulse of a necromantic decoration's glowing cubes (1.36.0), the rest of its bone drawn as usual.
	 */
	MeshEmitter begin(MatrixStack.Entry entry, VertexConsumer vertices, int lightWorld, int lightLamps, int lightGlow, boolean shine, boolean cull,
			boolean backCull, int color, int glowColor) {
		this.tint = color;
		this.glowTint = glowColor;
		this.vertices = vertices;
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
		// the up normal of the shining faces, in view space
		float sx = n10, sy = n11, sz = n12;
		float sl = (float) Math.sqrt(sx * sx + sy * sy + sz * sz);
		sl = sl > 1e-8f ? sl : 1f;
		shineX = sx / sl;
		shineY = sy / sl;
		shineZ = sz / sl;
		this.lightWorld = lightWorld;
		this.lightLamps = lightLamps;
		this.lightGlow = lightGlow;
		this.shine = shine;
		this.cull = cull;
		this.backCull = backCull && cullBackFaces;
		// 1.46.0: no shade, no weather until told
		baseLightLamps = lightLamps;
		baseLightGlow = lightGlow;
		baseGlowTint = glowColor;
		baseShine = shine;
		grime = wet = mud = 0;
		weathered = false;
		ay0 = ay2 = ay3 = 0;
		ay1 = ayNormal = 1;
		// 1.49.0 (équipe O2)
		quadCull = this.cull && RenderCulling.active() && !Rendu149.legacy;
		cellInside = false;
		runsOutside = false;
		return this;
	}

	/**
	 * 1.46.0: the weather on the body drawn by this command (after {@link #begin}): wet (0..1: the plain faces darker, the
	 * faces turned up less, a sky's sheen), muddy (0..1: brown towards the ground, {@value #MUD_LOW} to {@value #MUD_HIGH}
	 * blocks). Nothing changes at 0: the plain path.
	 */
	MeshEmitter weather(float wet, float mud) {
		this.wet = Math.max(0, Math.min(1, wet));
		this.mud = Math.max(0, Math.min(1, mud));
		weathered = this.wet > 0.01f || this.mud > 0.01f;
		return this;
	}

	/**
	 * 1.46.0: the shade of the bones that follow ({@link CaravanShades}): a lantern's glass and lamp-lit faces out (lit by
	 * the world, the glass dimmed, without its shine; half way while its flame grows), the inside's lamp-lit faces out, a
	 * wheel's mud.
	 */
	@Override
	public void shade(int shade) {
		int level = CaravanShades.lightLevel(shade);
		float k = level / (float) CaravanShades.LEVELS;
		lightLamps = CaravanShades.lampsOff(shade) ? mixLight(lightWorld, baseLightLamps, k) : baseLightLamps;
		if (CaravanShades.glowOff(shade)) {
			lightGlow = mixLight(lightWorld, baseLightGlow, k);
			glowTint = mixColor(GLASS_OUT, baseGlowTint, k);
			shine = baseShine && level >= 12;
		} else {
			lightGlow = baseLightGlow;
			glowTint = baseGlowTint;
			shine = baseShine;
		}
		grime = (float) CaravanShades.grimeOf(shade);
	}

	/** A lightmap between two (0: the first, 1: the second), block and sky each. */
	static int mixLight(int a, int b, float k) {
		int ba = LightmapTextureManager.getBlockLightCoordinates(a), bb = LightmapTextureManager.getBlockLightCoordinates(b);
		int sa = LightmapTextureManager.getSkyLightCoordinates(a), sb = LightmapTextureManager.getSkyLightCoordinates(b);
		return LightmapTextureManager.pack(Math.round(ba + (bb - ba) * k), Math.round(sa + (sb - sa) * k));
	}

	/** A colour between two (ARGB; 0: the first, 1: the second). */
	static int mixColor(int a, int b, float k) {
		int out = 0;
		for (int sh = 0; sh <= 24; sh += 8) {
			int ca = (a >>> sh) & 0xFF, cb = (b >>> sh) & 0xFF;
			out |= Math.round(ca + (cb - ca) * k) << sh;
		}
		return out;
	}

	/** The weather's colour of a plain face's corner (ARGB): the command's tint, wet (by the face turned up or not), muddy (by its height). */
	private int weatherTint(int base, float shipNormalY, float shipY) {
		float r = 1, g = 1, b = 1;
		if (wet > 0) {
			float w = wet * (shipNormalY > 0.6f ? WET_TOP : WET_SIDE);
			r -= w;
			g -= w * 0.93f;
			b -= w * 0.75f;
		}
		float m = grime > 0 ? grime * MUD_MAX : mud > 0 ? mud * MUD_MAX * Math.max(0, Math.min(1, (MUD_HIGH - shipY) / (MUD_HIGH - MUD_LOW))) : 0;
		if (m > 0) {
			r *= 1 - m * (1 - MUD_R);
			g *= 1 - m * (1 - MUD_G);
			b *= 1 - m * (1 - MUD_B);
		}
		int cr = Math.round(((base >> 16) & 0xFF) * r), cg = Math.round(((base >> 8) & 0xFF) * g), cb = Math.round((base & 0xFF) * b);
		return (base & 0xFF000000) | cr << 16 | cg << 8 | cb;
	}

	@Override
	public boolean cellVisible(float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
		RenderStats.cells++;
		if (!cull) {
			return true;
		}
		// 1.49.0 (équipe O2): the same cells out of view, and those inside it by more than the margin need no test of their quads
		if (quadCull) {
			int where = RenderCulling.classify(position, minX, minY, minZ, maxX, maxY, maxZ);
			if (where < 0) {
				RenderStats.cellsCulled++;
				return false;
			}
			cellInside = where > 0;
			return true;
		}
		boolean visible = RenderCulling.visible(position, minX, minY, minZ, maxX, maxY, maxZ);
		if (!visible) {
			RenderStats.cellsCulled++;
		}
		return visible;
	}

	@Override
	public boolean posable() {
		return true;
	}

	/**
	 * 1.45.0: the runs that follow are in a bone's frame ({@link BbModel#rigidGroups}): the command's matrices times
	 * {@code a}, so a quad costs what a quad of the static mesh costs. The shining faces keep the command's up normal.
	 */
	@Override
	public void pose(float[] a) {
		cellInside = false; // 1.49.0 (équipe O2): a rigid group's runs, no cell: every quad tested (unless runBounds says)
		runsOutside = false;
		ay0 = a[4];
		ay1 = a[5];
		ay2 = a[6];
		ay3 = a[7];
		float rl = (float) Math.sqrt(ay0 * ay0 + ay1 * ay1 + ay2 * ay2);
		ayNormal = rl > 1e-8f ? 1f / rl : 1f;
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
		float f00 = c[0] * a[0] + c[1] * a[4] + c[2] * a[8], f01 = c[0] * a[1] + c[1] * a[5] + c[2] * a[9], f02 = c[0] * a[2] + c[1] * a[6] + c[2] * a[10];
		float f10 = c[3] * a[0] + c[4] * a[4] + c[5] * a[8], f11 = c[3] * a[1] + c[4] * a[5] + c[5] * a[9], f12 = c[3] * a[2] + c[4] * a[6] + c[5] * a[10];
		float f20 = c[6] * a[0] + c[7] * a[4] + c[8] * a[8], f21 = c[6] * a[1] + c[7] * a[5] + c[8] * a[9], f22 = c[6] * a[2] + c[7] * a[6] + c[8] * a[10];
		n00 = f00;
		n10 = f01;
		n20 = f02;
		n01 = f10;
		n11 = f11;
		n21 = f12;
		n02 = f20;
		n12 = f21;
		n22 = f22;
	}

	@Override
	public void unpose() {
		cellInside = false; // 1.49.0 (équipe O2)
		runsOutside = false;
		ay0 = ay2 = ay3 = 0;
		ay1 = ayNormal = 1;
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

	@Override
	public void mesh(float[] d, int from, int to, int lightClass, boolean twoSided) {
		if (runsOutside) {
			RenderStats.quadsOutside += to - from; // 1.49.0 (équipe O2): a rigid group wholly out of the view
			return;
		}
		if ((weathered || grime > 0) && lightClass == BbModel.LIGHT_WORLD) {
			meshWeathered(d, from, to, twoSided); // 1.46.0: wet, muddy
			return;
		}
		if (quadCull && !cellInside) {
			meshInView(d, from, to, lightClass, twoSided); // 1.49.0 (équipe O2)
			return;
		}
		int light = lightClass == BbModel.LIGHT_GLOW ? lightGlow : lightClass == BbModel.LIGHT_LAMPS ? lightLamps : lightWorld;
		boolean override = lightClass == BbModel.LIGHT_GLOW && shine;
		boolean skipBack = backCull && !twoSided;
		VertexConsumer vc = vertices;
		int overlay = OverlayTexture.DEFAULT_UV;
		int tint = lightClass == BbModel.LIGHT_GLOW ? this.glowTint : this.tint;
		int o = from * BbModel.QUAD_FLOATS;
		long drawn = 0;
		for (int q = from; q < to; q++, o += BbModel.QUAD_FLOATS) {
			float lx = d[o + 20], ly = d[o + 21], lz = d[o + 22];
			float nx = n00 * lx + n10 * ly + n20 * lz;
			float ny = n01 * lx + n11 * ly + n21 * lz;
			float nz = n02 * lx + n12 * ly + n22 * lz;
			float x = d[o], y = d[o + 1], z = d[o + 2];
			float vx = m00 * x + m10 * y + m20 * z + m30;
			float vy = m01 * x + m11 * y + m21 * z + m31;
			float vz = m02 * x + m12 * y + m22 * z + m32;
			boolean behind = nx * vx + ny * vy + nz * vz > 0f;
			if (skipBack && behind) {
				continue; // seen from behind: the opposite face of its cube is in front of it
			}
			if (override) {
				// seen from behind (a two-sided face), OpenGL lights its back with the normal reversed: the down normal then
				float s = behind ? -1f : 1f;
				nx = shineX * s;
				ny = shineY * s;
				nz = shineZ * s;
			} else {
				float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
				if (len > 1e-8f) {
					nx /= len;
					ny /= len;
					nz /= len;
				}
			}
			drawn++;
			vc.vertex(vx, vy, vz, tint, d[o + 3], d[o + 4], overlay, light, nx, ny, nz);
			for (int k = 1; k < 4; k++) {
				int c = o + k * 5;
				x = d[c];
				y = d[c + 1];
				z = d[c + 2];
				vc.vertex(m00 * x + m10 * y + m20 * z + m30, m01 * x + m11 * y + m21 * z + m31, m02 * x + m12 * y + m22 * z + m32, tint, d[c + 3],
						d[c + 4], overlay, light, nx, ny, nz);
			}
		}
		RenderStats.quads += drawn;
	}

	/** 1.46.0: {@link #mesh} of plain faces with the weather's colour per corner ({@link #weatherTint}). */
	private void meshWeathered(float[] d, int from, int to, boolean twoSided) {
		int light = lightWorld;
		boolean skipBack = backCull && !twoSided;
		VertexConsumer vc = vertices;
		int overlay = OverlayTexture.DEFAULT_UV;
		int base = this.tint;
		int o = from * BbModel.QUAD_FLOATS;
		long drawn = 0;
		for (int q = from; q < to; q++, o += BbModel.QUAD_FLOATS) {
			float lx = d[o + 20], ly = d[o + 21], lz = d[o + 22];
			float nx = n00 * lx + n10 * ly + n20 * lz;
			float ny = n01 * lx + n11 * ly + n21 * lz;
			float nz = n02 * lx + n12 * ly + n22 * lz;
			float x = d[o], y = d[o + 1], z = d[o + 2];
			float vx = m00 * x + m10 * y + m20 * z + m30;
			float vy = m01 * x + m11 * y + m21 * z + m31;
			float vz = m02 * x + m12 * y + m22 * z + m32;
			if (skipBack && nx * vx + ny * vy + nz * vz > 0f) {
				continue;
			}
			if (quadCull && !cellInside && outside(d, o)) {
				RenderStats.quadsOutside++; // 1.49.0 (équipe O2)
				continue;
			}
			float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
			if (len > 1e-8f) {
				nx /= len;
				ny /= len;
				nz /= len;
			}
			float up = (ay0 * lx + ay1 * ly + ay2 * lz) * ayNormal;
			drawn++;
			for (int k = 0; k < 4; k++) {
				int c = o + k * 5;
				x = d[c];
				y = d[c + 1];
				z = d[c + 2];
				int color = weatherTint(base, up, ay0 * x + ay1 * y + ay2 * z + ay3);
				vc.vertex(m00 * x + m10 * y + m20 * z + m30, m01 * x + m11 * y + m21 * z + m31, m02 * x + m12 * y + m22 * z + m32, color, d[c + 3],
						d[c + 4], overlay, light, nx, ny, nz);
			}
		}
		RenderStats.quads += drawn;
	}

	@Override
	public void quad(float[] p, float[] uv, float[] n, boolean glow) {
		quad(p, uv, n, glow, false, true);
	}

	@Override
	public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit) {
		quad(p, uv, n, glow, lit, true);
	}

	@Override
	public void quad(float[] p, float[] uv, float[] n, boolean glow, boolean lit, boolean twoSided) {
		if (quadCull) {
			quadInView(p, uv, n, glow, lit, twoSided); // 1.49.0 (équipe O2)
			return;
		}
		int light = glow ? lightGlow : lit ? lightLamps : lightWorld;
		float lx = n[0], ly = n[1], lz = n[2];
		float nx = n00 * lx + n10 * ly + n20 * lz;
		float ny = n01 * lx + n11 * ly + n21 * lz;
		float nz = n02 * lx + n12 * ly + n22 * lz;
		float x = p[0], y = p[1], z = p[2];
		float vx = m00 * x + m10 * y + m20 * z + m30;
		float vy = m01 * x + m11 * y + m21 * z + m31;
		float vz = m02 * x + m12 * y + m22 * z + m32;
		boolean behind = nx * vx + ny * vy + nz * vz > 0f;
		if (backCull && !twoSided && behind) {
			return;
		}
		if (glow && shine) {
			float s = behind ? -1f : 1f;
			nx = shineX * s;
			ny = shineY * s;
			nz = shineZ * s;
		} else {
			float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
			if (len > 1e-8f) {
				nx /= len;
				ny /= len;
				nz /= len;
			}
		}
		RenderStats.quads++;
		VertexConsumer vc = vertices;
		int overlay = OverlayTexture.DEFAULT_UV;
		int tint = glow ? this.glowTint : this.tint;
		boolean weather = (weathered || grime > 0) && !glow && !lit; // 1.46.0: wet, muddy (these quads come ship-local)
		vc.vertex(vx, vy, vz, weather ? weatherTint(tint, n[1], p[1]) : tint, uv[0], uv[1], overlay, light, nx, ny, nz);
		for (int k = 1; k < 4; k++) {
			x = p[k * 3];
			y = p[k * 3 + 1];
			z = p[k * 3 + 2];
			vc.vertex(m00 * x + m10 * y + m20 * z + m30, m01 * x + m11 * y + m21 * z + m31, m02 * x + m12 * y + m22 * z + m32,
					weather ? weatherTint(tint, n[1], y) : tint, uv[k * 2], uv[k * 2 + 1], overlay, light, nx, ny, nz);
		}
	}

	// ---- 1.49.0 (équipe O2): the quads wholly out of the view skipped

	/**
	 * A rigid group's box after {@link #pose}: its eight corners through this frame's matrix, their box against the view.
	 * Wholly inside it by more than the margin, its quads need no test; wholly out of it, none can give a pixel (each
	 * would be skipped by {@link #outside}); otherwise each is tested.
	 */
	@Override
	public void runBounds(float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
		if (!quadCull) {
			return;
		}
		float bx0 = Float.POSITIVE_INFINITY, by0 = Float.POSITIVE_INFINITY, bz0 = Float.POSITIVE_INFINITY;
		float bx1 = Float.NEGATIVE_INFINITY, by1 = Float.NEGATIVE_INFINITY, bz1 = Float.NEGATIVE_INFINITY;
		for (int k = 0; k < 8; k++) {
			float x = (k & 1) == 0 ? minX : maxX, y = (k & 2) == 0 ? minY : maxY, z = (k & 4) == 0 ? minZ : maxZ;
			float vx = m00 * x + m10 * y + m20 * z + m30, vy = m01 * x + m11 * y + m21 * z + m31, vz = m02 * x + m12 * y + m22 * z + m32;
			bx0 = Math.min(bx0, vx);
			by0 = Math.min(by0, vy);
			bz0 = Math.min(bz0, vz);
			bx1 = Math.max(bx1, vx);
			by1 = Math.max(by1, vy);
			bz1 = Math.max(bz1, vz);
		}
		if (ViewPlanes.outsideBox(RenderCulling.PLANES, RenderCulling.QUAD_MARGIN, bx0, by0, bz0, bx1, by1, bz1)) {
			runsOutside = true;
		} else if (ViewPlanes.inside(RenderCulling.PLANES, RenderCulling.QUAD_MARGIN, bx0, by0, bz0, bx1, by1, bz1)) {
			cellInside = true;
		}
	}

	/**
	 * Are the four corners all further than {@link RenderCulling#QUAD_MARGIN} outside one plane of the view (the space of
	 * the render commands)? Then no pixel can come from the quad.
	 */
	private static boolean outside(float x0, float y0, float z0, float x1, float y1, float z1, float x2, float y2, float z2, float x3, float y3,
			float z3) {
		return ViewPlanes.outside(RenderCulling.PLANES, RenderCulling.QUAD_MARGIN, x0, y0, z0, x1, y1, z1, x2, y2, z2, x3, y3, z3);
	}

	/** {@link #outside} for the quad of a run at {@code o} (its corners transformed by this command's matrix). */
	private boolean outside(float[] d, int o) {
		float x = d[o], y = d[o + 1], z = d[o + 2];
		float x0 = m00 * x + m10 * y + m20 * z + m30, y0 = m01 * x + m11 * y + m21 * z + m31, z0 = m02 * x + m12 * y + m22 * z + m32;
		x = d[o + 5];
		y = d[o + 6];
		z = d[o + 7];
		float x1 = m00 * x + m10 * y + m20 * z + m30, y1 = m01 * x + m11 * y + m21 * z + m31, z1 = m02 * x + m12 * y + m22 * z + m32;
		x = d[o + 10];
		y = d[o + 11];
		z = d[o + 12];
		float x2 = m00 * x + m10 * y + m20 * z + m30, y2 = m01 * x + m11 * y + m21 * z + m31, z2 = m02 * x + m12 * y + m22 * z + m32;
		x = d[o + 15];
		y = d[o + 16];
		z = d[o + 17];
		float x3 = m00 * x + m10 * y + m20 * z + m30, y3 = m01 * x + m11 * y + m21 * z + m31, z3 = m02 * x + m12 * y + m22 * z + m32;
		return outside(x0, y0, z0, x1, y1, z1, x2, y2, z2, x3, y3, z3);
	}

	/**
	 * {@link #mesh} with the quads wholly out of the view skipped: the four corners transformed first, then the same
	 * vertices as {@link #mesh} writes (the same expressions: the same floats), for the quads that may give a pixel.
	 */
	private void meshInView(float[] d, int from, int to, int lightClass, boolean twoSided) {
		int light = lightClass == BbModel.LIGHT_GLOW ? lightGlow : lightClass == BbModel.LIGHT_LAMPS ? lightLamps : lightWorld;
		boolean override = lightClass == BbModel.LIGHT_GLOW && shine;
		boolean skipBack = backCull && !twoSided;
		VertexConsumer vc = vertices;
		int overlay = OverlayTexture.DEFAULT_UV;
		int tint = lightClass == BbModel.LIGHT_GLOW ? this.glowTint : this.tint;
		int o = from * BbModel.QUAD_FLOATS;
		long drawn = 0, skipped = 0;
		for (int q = from; q < to; q++, o += BbModel.QUAD_FLOATS) {
			float lx = d[o + 20], ly = d[o + 21], lz = d[o + 22];
			float nx = n00 * lx + n10 * ly + n20 * lz;
			float ny = n01 * lx + n11 * ly + n21 * lz;
			float nz = n02 * lx + n12 * ly + n22 * lz;
			float x = d[o], y = d[o + 1], z = d[o + 2];
			float vx = m00 * x + m10 * y + m20 * z + m30;
			float vy = m01 * x + m11 * y + m21 * z + m31;
			float vz = m02 * x + m12 * y + m22 * z + m32;
			boolean behind = nx * vx + ny * vy + nz * vz > 0f;
			if (skipBack && behind) {
				continue;
			}
			x = d[o + 5];
			y = d[o + 6];
			z = d[o + 7];
			float x1 = m00 * x + m10 * y + m20 * z + m30, y1 = m01 * x + m11 * y + m21 * z + m31, z1 = m02 * x + m12 * y + m22 * z + m32;
			x = d[o + 10];
			y = d[o + 11];
			z = d[o + 12];
			float x2 = m00 * x + m10 * y + m20 * z + m30, y2 = m01 * x + m11 * y + m21 * z + m31, z2 = m02 * x + m12 * y + m22 * z + m32;
			x = d[o + 15];
			y = d[o + 16];
			z = d[o + 17];
			float x3 = m00 * x + m10 * y + m20 * z + m30, y3 = m01 * x + m11 * y + m21 * z + m31, z3 = m02 * x + m12 * y + m22 * z + m32;
			if (outside(vx, vy, vz, x1, y1, z1, x2, y2, z2, x3, y3, z3)) {
				skipped++;
				continue;
			}
			if (override) {
				float s = behind ? -1f : 1f;
				nx = shineX * s;
				ny = shineY * s;
				nz = shineZ * s;
			} else {
				float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
				if (len > 1e-8f) {
					nx /= len;
					ny /= len;
					nz /= len;
				}
			}
			drawn++;
			vc.vertex(vx, vy, vz, tint, d[o + 3], d[o + 4], overlay, light, nx, ny, nz);
			vc.vertex(x1, y1, z1, tint, d[o + 8], d[o + 9], overlay, light, nx, ny, nz);
			vc.vertex(x2, y2, z2, tint, d[o + 13], d[o + 14], overlay, light, nx, ny, nz);
			vc.vertex(x3, y3, z3, tint, d[o + 18], d[o + 19], overlay, light, nx, ny, nz);
		}
		RenderStats.quads += drawn;
		RenderStats.quadsOutside += skipped;
	}

	/** {@link #quad} with the quad skipped when it lies wholly out of the view (the same vertices otherwise). */
	private void quadInView(float[] p, float[] uv, float[] n, boolean glow, boolean lit, boolean twoSided) {
		int light = glow ? lightGlow : lit ? lightLamps : lightWorld;
		float lx = n[0], ly = n[1], lz = n[2];
		float nx = n00 * lx + n10 * ly + n20 * lz;
		float ny = n01 * lx + n11 * ly + n21 * lz;
		float nz = n02 * lx + n12 * ly + n22 * lz;
		float x = p[0], y = p[1], z = p[2];
		float vx = m00 * x + m10 * y + m20 * z + m30;
		float vy = m01 * x + m11 * y + m21 * z + m31;
		float vz = m02 * x + m12 * y + m22 * z + m32;
		boolean behind = nx * vx + ny * vy + nz * vz > 0f;
		if (backCull && !twoSided && behind) {
			return;
		}
		x = p[3];
		y = p[4];
		z = p[5];
		float x1 = m00 * x + m10 * y + m20 * z + m30, y1 = m01 * x + m11 * y + m21 * z + m31, z1 = m02 * x + m12 * y + m22 * z + m32;
		x = p[6];
		y = p[7];
		z = p[8];
		float x2 = m00 * x + m10 * y + m20 * z + m30, y2 = m01 * x + m11 * y + m21 * z + m31, z2 = m02 * x + m12 * y + m22 * z + m32;
		x = p[9];
		y = p[10];
		z = p[11];
		float x3 = m00 * x + m10 * y + m20 * z + m30, y3 = m01 * x + m11 * y + m21 * z + m31, z3 = m02 * x + m12 * y + m22 * z + m32;
		if (outside(vx, vy, vz, x1, y1, z1, x2, y2, z2, x3, y3, z3)) {
			RenderStats.quadsOutside++;
			return;
		}
		if (glow && shine) {
			float s = behind ? -1f : 1f;
			nx = shineX * s;
			ny = shineY * s;
			nz = shineZ * s;
		} else {
			float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
			if (len > 1e-8f) {
				nx /= len;
				ny /= len;
				nz /= len;
			}
		}
		RenderStats.quads++;
		VertexConsumer vc = vertices;
		int overlay = OverlayTexture.DEFAULT_UV;
		int tint = glow ? this.glowTint : this.tint;
		boolean weather = (weathered || grime > 0) && !glow && !lit; // 1.46.0: wet, muddy (these quads come ship-local)
		vc.vertex(vx, vy, vz, weather ? weatherTint(tint, n[1], p[1]) : tint, uv[0], uv[1], overlay, light, nx, ny, nz);
		vc.vertex(x1, y1, z1, weather ? weatherTint(tint, n[1], p[4]) : tint, uv[2], uv[3], overlay, light, nx, ny, nz);
		vc.vertex(x2, y2, z2, weather ? weatherTint(tint, n[1], p[7]) : tint, uv[4], uv[5], overlay, light, nx, ny, nz);
		vc.vertex(x3, y3, z3, weather ? weatherTint(tint, n[1], p[10]) : tint, uv[6], uv[7], overlay, light, nx, ny, nz);
	}
}
