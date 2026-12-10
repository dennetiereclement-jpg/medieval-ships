package fr.medievalships.client.render;

import org.joml.FrustumIntersection;
import org.joml.Matrix4f;
import org.joml.Matrix4fc;

import net.fabricmc.loader.api.FabricLoader;

import fr.medievalships.client.model.ViewPlanes;

/**
 * The view frustum of the frame being drawn, in camera-relative world space (the camera at the origin, the world's
 * axes: the space the entity and block entity render commands are submitted in), for the mod's own culling of what
 * vanilla cannot cull: the cells of a ship's static mesh ({@link BbModel.MeshSink#cellVisible}) and the props drawn
 * outside their block ({@link TentBlockEntityRenderer}). Fed by {@code WorldRendererMixin} with the camera rotation and
 * the projection matrix of each world render (what vanilla builds its own frustum with); a box is tested after its
 * corners are transformed by the render command's position matrix (ship-local or block-local to that space), with a
 * margin of one block. Without a frustum (the mixin did not apply, a frame not yet drawn) everything is visible.
 * Switched off under Iris: its shadow pass draws the entities again from the sun's point of view, where the player's
 * frustum would cut their shadows.
 */
public final class RenderCulling {
	/** Margin around a tested box (blocks), against the rounding of the corners and the cells' tight boxes. */
	private static final float MARGIN = 1.0f;
	private static final boolean ENABLED = !FabricLoader.getInstance().isModLoaded("iris") && !FabricLoader.getInstance().isModLoaded("oculus");
	private static final FrustumIntersection FRUSTUM = new FrustumIntersection();
	private static volatile boolean ready;

	private RenderCulling() {
	}

	/** Is the mod's frustum culling in use (a frustum was given and no shader mod forbids it)? */
	public static boolean active() {
		return ENABLED && ready;
	}

	/**
	 * Start of a world render: the frustum of this frame, from its projection matrix and the camera's rotation (the
	 * {@code positionMatrix} vanilla builds its own frustum with): the entity and block entity commands are submitted in
	 * camera-relative world space (their matrix stack carries no camera rotation, the camera being the origin), which
	 * is the space of these planes.
	 */
	public static void frame(Matrix4fc positionMatrix, Matrix4fc projection) {
		if (!ENABLED || projection == null || positionMatrix == null) {
			return;
		}
		Matrix4f clip = new Matrix4f(projection).mul(positionMatrix);
		FRUSTUM.set(clip, false);
		planes(clip); // 1.49.0 (équipe O2)
		ready = true;
	}

	// ---- 1.49.0 (équipe O2): the planes of the view, for the quads of a cell cut by its edge (MeshEmitter)

	/**
	 * Margin of a quad (blocks): one is skipped when its four corners are all further than this outside one plane of the
	 * view. A quad wholly outside one plane of a convex view cannot give a pixel: the picture is the same.
	 */
	static final float QUAD_MARGIN = 0.25f;
	/**
	 * The left, right, bottom, top and near planes of this frame's view (a, b, c, d each, the normal unit and inwards,
	 * distances in blocks), in the space of the render commands; no far plane (fewer planes: never more culled). Written
	 * at the start of each world render, read while its commands run (render thread).
	 */
	static final float[] PLANES = new float[20];

	private static void planes(Matrix4f m) {
		// a row r of the clip matrix (JOML: column, row) is (m0r, m1r, m2r, m3r)
		ViewPlanes.extract(PLANES, m.m00(), m.m10(), m.m20(), m.m30(), m.m01(), m.m11(), m.m21(), m.m31(), m.m02(), m.m12(), m.m22(), m.m32(), m.m03(),
				m.m13(), m.m23(), m.m33());
	}

	/**
	 * A box seen as {@link #visible} sees it: -1 out of the view (exactly when {@link #visible} is false), else the planes
	 * of the view that cut it ({@link ViewPlanes#cutMask}, with the quads' margin): its quads are tested one by one against
	 * these only; 0 when it is inside every plane (none of its quads can be skipped: they need no test).
	 */
	static int classify(Matrix4fc m, float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
		if (!active()) {
			return 0;
		}
		float m00 = m.m00(), m01 = m.m01(), m02 = m.m02();
		float m10 = m.m10(), m11 = m.m11(), m12 = m.m12();
		float m20 = m.m20(), m21 = m.m21(), m22 = m.m22();
		float m30 = m.m30(), m31 = m.m31(), m32 = m.m32();
		float vMinX = Float.MAX_VALUE, vMinY = Float.MAX_VALUE, vMinZ = Float.MAX_VALUE;
		float vMaxX = -Float.MAX_VALUE, vMaxY = -Float.MAX_VALUE, vMaxZ = -Float.MAX_VALUE;
		for (int i = 0; i < 8; i++) {
			float x = (i & 1) == 0 ? minX : maxX;
			float y = (i & 2) == 0 ? minY : maxY;
			float z = (i & 4) == 0 ? minZ : maxZ;
			float vx = m00 * x + m10 * y + m20 * z + m30;
			float vy = m01 * x + m11 * y + m21 * z + m31;
			float vz = m02 * x + m12 * y + m22 * z + m32;
			vMinX = Math.min(vMinX, vx);
			vMinY = Math.min(vMinY, vy);
			vMinZ = Math.min(vMinZ, vz);
			vMaxX = Math.max(vMaxX, vx);
			vMaxY = Math.max(vMaxY, vy);
			vMaxZ = Math.max(vMaxZ, vz);
		}
		if (!FRUSTUM.testAab(vMinX - MARGIN, vMinY - MARGIN, vMinZ - MARGIN, vMaxX + MARGIN, vMaxY + MARGIN, vMaxZ + MARGIN)) {
			return -1;
		}
		return ViewPlanes.cutMask(PLANES, QUAD_MARGIN, vMinX, vMinY, vMinZ, vMaxX, vMaxY, vMaxZ);
	}

	/**
	 * Is a box, given in the space of {@code m} (a render command's position matrix, to camera-relative world space),
	 * at least partly in the frustum? True when culling is not active.
	 */
	public static boolean visible(Matrix4fc m, float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
		if (!active()) {
			return true;
		}
		float m00 = m.m00(), m01 = m.m01(), m02 = m.m02();
		float m10 = m.m10(), m11 = m.m11(), m12 = m.m12();
		float m20 = m.m20(), m21 = m.m21(), m22 = m.m22();
		float m30 = m.m30(), m31 = m.m31(), m32 = m.m32();
		float vMinX = Float.MAX_VALUE, vMinY = Float.MAX_VALUE, vMinZ = Float.MAX_VALUE;
		float vMaxX = -Float.MAX_VALUE, vMaxY = -Float.MAX_VALUE, vMaxZ = -Float.MAX_VALUE;
		for (int i = 0; i < 8; i++) {
			float x = (i & 1) == 0 ? minX : maxX;
			float y = (i & 2) == 0 ? minY : maxY;
			float z = (i & 4) == 0 ? minZ : maxZ;
			float vx = m00 * x + m10 * y + m20 * z + m30;
			float vy = m01 * x + m11 * y + m21 * z + m31;
			float vz = m02 * x + m12 * y + m22 * z + m32;
			vMinX = Math.min(vMinX, vx);
			vMinY = Math.min(vMinY, vy);
			vMinZ = Math.min(vMinZ, vz);
			vMaxX = Math.max(vMaxX, vx);
			vMaxY = Math.max(vMaxY, vy);
			vMaxZ = Math.max(vMaxZ, vz);
		}
		return FRUSTUM.testAab(vMinX - MARGIN, vMinY - MARGIN, vMinZ - MARGIN, vMaxX + MARGIN, vMaxY + MARGIN, vMaxZ + MARGIN);
	}
}
