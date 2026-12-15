package fr.medievalships.client.model;

import java.io.Reader;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeMap;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * Minimal Blockbench (.bbmodel, "free"/generic format) loader and animator.
 *
 * <p>Supports cubes with per-face UVs and arbitrary rotations, nested groups (bones) with
 * pivots and rotations, and bone animations (rotation / position / scale keyframes, linear,
 * Catmull-Rom and step interpolation). This lets the model and its animations be edited in
 * Blockbench and reloaded with a resource pack, without GeckoLib.
 *
 * <p>Output coordinates are ship-local blocks: x = -bbX/16, y = bbY/16, z = -bbZ/16
 * (Blockbench north = ship bow = +z). Elements whose name starts with {@code glow} are flagged
 * to be rendered full bright.
 *
 * <p>Performance (1.29.0): the bones no animation moves (nine tenths of a ship) are baked once into a flat
 * <b>static mesh</b> of ship-local quads ({@link #QUAD_FLOATS} floats each), grouped per bone into cells of
 * {@link #CELL_SIZE} blocks, each cell split per texture and per light class (plain, {@code lit}, {@code glow}). A
 * renderer that implements {@link MeshSink} gets those runs whole ({@link MeshSink#mesh}) after a visibility test of
 * each cell ({@link MeshSink#cellVisible}, the renderer's frustum), so nothing of a static bone is transformed or
 * copied quad by quad every frame; a plain {@link QuadSink} still gets every quad one by one, exactly as before. Only
 * the animated bones (sails, flags, doors, oars...) are transformed each frame, through scratch arrays of the pose
 * (no allocation per bone or per quad).
 */
public final class BbModel {
	/** Face order and conventions (Minecraft block-model UV rules). */
	private static final String[] FACE_NAMES = {"north", "south", "west", "east", "up", "down"};
	private static final int[][] FACE_AXES = {
			// normal, u dir, v dir (as axis index * sign: 1=x, 2=y, 3=z)
			{-3, -1, -2}, {3, 1, -2}, {-1, 3, -2}, {1, -3, -2}, {2, 1, 3}, {-2, 1, -3}};
	/** Floats per baked quad of the static mesh: four corners (x, y, z, u, v) then the face normal (nx, ny, nz). */
	public static final int QUAD_FLOATS = 23;
	/** Side of the cells the static quads of a bone are grouped in (blocks). */
	public static final float CELL_SIZE = 8f;
	/** Light classes of a run of baked quads: lit by the world, by the vessel's own lamps ({@code lit}), full bright ({@code glow}). */
	public static final int LIGHT_WORLD = 0, LIGHT_LAMPS = 1, LIGHT_GLOW = 2;
	private static final float[] IDENTITY = {1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0};
	/** Static quads baked so far in this JVM (benchmark counter: it stops growing once every drawn model is baked). */
	public static long bakedQuads;

	public final int textureWidth;
	public final int textureHeight;
	public final List<Bone> bones = new ArrayList<>();
	public final Map<String, Bone> bonesByName = new HashMap<>();
	public final Map<String, Animation> animations = new HashMap<>();
	private final List<Bone> roots = new ArrayList<>();
	/** Per texture UV size (Blockbench 4.9+ {@code uv_width}/{@code uv_height}), else the resolution. */
	private final List<int[]> textureSizes = new ArrayList<>();
	/** A plate thinner than this (Blockbench pixels)... */
	private static final float THIN_PLATE_PX = 2.1f;
	/** ...and wider than this on both other sides has no edge faces. */
	private static final float THIN_PLATE_MIN_SIZE_PX = 6.4f;
	private int quadCount;
	/** Highest face texture index + 1 (at least {@link #textureCount}): the texture slots of the static mesh. */
	private int textureSlots = 1;
	/** Opt-in (model field "medievalships_cull_thin_plates"): thin plates are drawn without their edge faces. */
	private boolean cullThinPlates;
	/** The baked static bones (lazily, at the first render). */
	private StaticMesh mesh;
	/** A pose reused by a renderer between frames ({@link #scratchPose}). */
	private Pose scratch;
	/**
	 * 1.45.0, opt-in (the caravans): an animated bone and the children it carries without a track of their own move as one
	 * piece, so their quads are baked once in that bone's frame ({@link RigidGroup}) and a {@link MeshSink} that can take a
	 * transform ({@link MeshSink#posable}) gets them as runs with the bone's matrix, instead of every quad transformed here
	 * each frame. The same quads, in the same order; a group whose carried bones were moved by hand this frame (a pose off
	 * rest), a mirroring or collapsed transform, a solo render or a plain sink falls back to the quad by quad path.
	 */
	public volatile boolean rigidGroups;
	/** Are the rigid groups built (lazily, at the first render that wants them)? */
	private boolean rigidBuilt;

	public static final class Bone {
		public final String name;
		public final int index;
		final float[] origin;
		final float[] rotation;
		final List<Bone> children = new ArrayList<>();
		final List<Quad> quads = new ArrayList<>();
		Bone parent;
		/** Translucent effect (a light beam, water): bones named "fx_*" and their children, drawn in their own pass. */
		boolean fx;
		/** Moved by an animation (itself or one of its parents): its quads are transformed every frame. */
		boolean animated;
		/** A bone that never moves: its transform in ship-local Blockbench pixels (3x4 affine), computed by the bake. */
		float[] staticMatrix;
		/** Its cells in the static mesh: [cellFrom, cellTo). */
		int cellFrom, cellTo;
		/** Its parents' transforms at rest, composed ({@link BbModel#renderPart}), computed once. */
		float[] restParent;
		/** 1.45.0: named by an animation track itself (not only moved through a parent). */
		boolean track;
		/**
		 * 1.45.0: the bone heads a rigid group ({@link BbModel#rigidGroups}): its quads and those of its children no track
		 * names, baked once in its own frame; null otherwise, or before the groups are built.
		 */
		RigidGroup rigid;
		/** 1.49.0 (équipe O2): its chain at rest, once ({@link BbModel#restChain}): boneDelta and parentDelta allocate nothing else. */
		RestChain restChain;

		Bone(String name, int index, float[] origin, float[] rotation) {
			this.name = name;
			this.index = index;
			this.origin = origin;
			this.rotation = rotation;
		}

		/** Its parent bone, or null for a root (1.31.0: the doors find the animated parts of their leaves). */
		public Bone parent() {
			return parent;
		}

		/**
		 * Is it moved by an animation of the model (itself or one of its parents; 1.40.0: the battlefield's procedural bones
		 * carried by a siege engine's keyframes)?
		 */
		public boolean isAnimated() {
			return animated;
		}

		/** Its origin (pivot) in model-local blocks (x = -bbX/16, y = bbY/16, z = -bbZ/16). */
		public double[] originBlocks() {
			return new double[] {-origin[0] / 16.0, origin[1] / 16.0, -origin[2] / 16.0};
		}

		/**
		 * A direction of this bone's own axes, at rest (its rotation and its parents'), in model-local blocks, unit length
		 * (1.34.0: the divine forge's gears turn about their own z axis, {@code axisBlocks(0, 0, 1)}). Without any rotation
		 * it is the direction itself.
		 */
		public double[] axisBlocks(double x, double y, double z) {
			java.util.ArrayDeque<Bone> chain = new java.util.ArrayDeque<>();
			for (Bone a = this; a != null; a = a.parent) {
				chain.push(a);
			}
			float[] m = IDENTITY.clone();
			for (Bone a : chain) {
				m = compose(m, restMatrix(a));
			}
			// model-local (x, y, z) is Blockbench (-x, y, -z), both ways
			double bx = -x, by = y, bz = -z;
			double wx = m[0] * bx + m[1] * by + m[2] * bz, wy = m[4] * bx + m[5] * by + m[6] * bz, wz = m[8] * bx + m[9] * by + m[10] * bz;
			double len = Math.sqrt(wx * wx + wy * wy + wz * wz);
			return len < 1e-9 ? new double[] {x, y, z} : new double[] {-wx / len, wy / len, -wz / len};
		}
	}

	/** A face in bone space (Blockbench pixels), after the element's own rotation. */
	static final class Quad {
		final float[] pos = new float[12];
		// 1.49.0 (équipe O1) : uv et normale partagés entre les faces qui ont les mêmes (BbModel#shared), jamais modifiés après
		// la lecture
		float[] uv = new float[8];
		float[] normal = new float[3];
		final boolean glow;
		boolean lit;
		/**
		 * Seen from both sides: its cube has no face opposite to it (a deck slab with its top only, an inner window pane),
		 * so its back may be what the model shows there. A face whose cube has the opposite face is hidden by it when
		 * seen from behind, and a renderer may skip it then (back-face culling). 1.45.0: a face whose opposite face is absent
		 * from the file (not {@code "texture": null}: absent) is not two-sided: that face was removed as hidden.
		 */
		boolean twoSided;
		/** Index in the model's texture list. */
		final int texture;

		Quad(boolean glow, int texture) {
			this.glow = glow;
			this.texture = texture;
		}

		int lightClass() {
			return glow ? LIGHT_GLOW : lit ? LIGHT_LAMPS : LIGHT_WORLD;
		}

		/** The run of a cell this quad belongs to: its light class, the two-sided ones after the others. */
		int runClass() {
			return lightClass() + (twoSided ? 3 : 0);
		}
	}

	/** Runs per texture slot in a cell: three light classes, one-sided then two-sided. */
	private static final int RUNS = 6;

	/**
	 * The baked static bones: every quad of a bone no animation moves, in ship-local blocks with its normal, grouped
	 * per bone into cells of {@link #CELL_SIZE} blocks; in a cell the quads are ordered by texture slot, and by light
	 * class within a slot. {@code ranges} holds, per cell, {@code perCell} = slots x 3 + 1 quad indices into
	 * {@code data}: the start of each (slot, class) run and the end of the cell. {@code bounds}: per cell, the tight
	 * box of its quads (min x, y, z, max x, y, z).
	 */
	static final class StaticMesh {
		final float[] data;
		final float[] bounds;
		final int[] ranges;
		final int perCell;
		final int cells;

		StaticMesh(float[] data, float[] bounds, int[] ranges, int perCell, int cells) {
			this.data = data;
			this.bounds = bounds;
			this.ranges = ranges;
			this.perCell = perCell;
			this.cells = cells;
		}
	}

	public enum Loop { LOOP, ONCE, HOLD }

	public static final class Animation {
		public final String name;
		public final float length;
		public final Loop loop;
		final Map<String, Channel[]> tracks = new HashMap<>(); // bone -> {rotation, position, scale}

		Animation(String name, float length, Loop loop) {
			this.name = name;
			this.length = length;
			this.loop = loop;
		}

		/** Does it move a bone whose name starts with one of these (1.40.0: a siege engine's {@code projectile})? */
		public boolean animatesAny(String... prefixes) {
			for (String bone : tracks.keySet()) {
				for (String p : prefixes) {
					if (bone.startsWith(p)) {
						return true;
					}
				}
			}
			return false;
		}

		public float wrapTime(float t) {
			if (length <= 0) {
				return 0;
			}
			if (loop == Loop.LOOP) {
				float r = t % length;
				return r < 0 ? r + length : r;
			}
			return Math.max(0, Math.min(length, t));
		}
	}

	static final class Channel {
		final float[] times;
		final float[][] values;
		final int[] interpolation; // 0 linear, 1 catmullrom, 2 step

		Channel(float[] times, float[][] values, int[] interpolation) {
			this.times = times;
			this.values = values;
			this.interpolation = interpolation;
		}

		void sample(float t, float[] out) {
			int n = times.length;
			if (t <= times[0] || n == 1) {
				System.arraycopy(values[0], 0, out, 0, 3);
				return;
			}
			if (t >= times[n - 1]) {
				System.arraycopy(values[n - 1], 0, out, 0, 3);
				return;
			}
			int i = 0;
			while (i < n - 2 && t > times[i + 1]) {
				i++;
			}
			float t0 = times[i], t1 = times[i + 1];
			float f = t1 > t0 ? (t - t0) / (t1 - t0) : 0;
			int mode = interpolation[i + 1] == 1 || interpolation[i] == 1 ? 1 : interpolation[i];
			for (int a = 0; a < 3; a++) {
				float v0 = values[i][a], v1 = values[i + 1][a];
				if (mode == 2) {
					out[a] = v0;
				} else if (mode == 1) {
					float vp = values[Math.max(0, i - 1)][a];
					float vn = values[Math.min(n - 1, i + 2)][a];
					float f2 = f * f, f3 = f2 * f;
					out[a] = 0.5f * ((2 * v0) + (-vp + v1) * f + (2 * vp - 5 * v0 + 4 * v1 - vn) * f2
							+ (-vp + 3 * v0 - 3 * v1 + vn) * f3);
				} else {
					out[a] = v0 + (v1 - v0) * f;
				}
			}
		}
	}

	/** Per-bone animation offsets, reused between frames. */
	public static final class Pose {
		final float[][] rot;
		final float[][] pos;
		final float[][] scale;
		/** Bones not drawn (with their children) in this pose. */
		final boolean[] hidden;
		/** Draw only the translucent effects ("fx_*" bones), or only the rest. */
		public boolean fxPass;
		/**
		 * Bones drawn alone (with their children) in this pose, when {@link #soloing}: the rest of the model is walked
		 * through (the transforms of the parents) but emits nothing ({@link BbModel#solo}, 1.35.0).
		 */
		final boolean[] solo;
		boolean soloing;
		/** Depth of solo bones around the bone being emitted (render thread, during a render). */
		int soloInside;
		private final float[] tmp = new float[3];
		/** Scratch corners, uvs and normal of {@link BbModel#renderPart} and {@link BbModel#render} (no allocation per call). */
		final float[] partPos = new float[12];
		final float[] partUv = new float[8];
		final float[] partNormal = new float[3];
		/** Scratch of the animated bones' transforms: Euler angles, rotation matrix, local and composed matrices per depth. */
		final float[] euler = new float[3];
		final float[] rotation = new float[9];
		final float[] local = new float[12];
		/** 1.45.0: a rigid group's matrix in ship-local blocks, per nesting depth ({@link BbModel#rigidGroups}). */
		private float[][] blocks = new float[16][];
		private float[][] stack = new float[16][];
		/** 1.49.0 (équipe O2): scratch of {@link BbModel#boneDelta} and {@link BbModel#parentDelta} (two matrices, Euler, rotation, local), made at first use. */
		float[][] delta;
		/**
		 * 1.46.0: the shade of each bone ({@link BbModel#shade}, 0: none; a bone takes the nearest of its own and its
		 * parents'), is any set, and the one the sink was last told of during a render.
		 */
		final int[] shade;
		boolean shaded;
		int shadeNow;

		Pose(int bones) {
			rot = new float[bones][3];
			pos = new float[bones][3];
			scale = new float[bones][3];
			hidden = new boolean[bones];
			solo = new boolean[bones];
			shade = new int[bones];
			reset();
		}

		public void reset() {
			for (int i = 0; i < rot.length; i++) {
				rot[i][0] = rot[i][1] = rot[i][2] = 0;
				pos[i][0] = pos[i][1] = pos[i][2] = 0;
				scale[i][0] = scale[i][1] = scale[i][2] = 1;
				hidden[i] = false;
				solo[i] = false;
				shade[i] = 0;
			}
			fxPass = false;
			soloing = false;
			soloInside = 0;
			shaded = false;
			shadeNow = 0;
		}

		/** Are the quads of the bone being walked through drawn (no solo bone, or inside one)? */
		boolean emits() {
			return !soloing || soloInside > 0;
		}

		/** Number of bones this pose was made for. */
		public int bones() {
			return rot.length;
		}

		/** The rigid group matrix scratch of a nesting depth (1.45.0). */
		float[] blocksMatrix(int depth) {
			if (depth >= blocks.length) {
				blocks = Arrays.copyOf(blocks, Math.max(depth + 1, blocks.length * 2));
			}
			float[] m = blocks[depth];
			if (m == null) {
				m = blocks[depth] = new float[12];
			}
			return m;
		}

		/** The composed matrix scratch of a nesting depth. */
		float[] matrix(int depth) {
			if (depth >= stack.length) {
				stack = Arrays.copyOf(stack, Math.max(depth + 1, stack.length * 2));
			}
			float[] m = stack[depth];
			if (m == null) {
				m = stack[depth] = new float[12];
			}
			return m;
		}
	}

	/**
	 * 1.46.0: shades a bone (and its children that have no shade of their own) in a pose: the quads and runs of the shaded
	 * bones come after {@link QuadSink#shade} told the sink of their shade (0: none), which may light or tint them otherwise
	 * (a caravan's lanterns out by day, its muddy wheels). The quads and their order do not change; a pose without any shade
	 * tells the sink nothing (the ships, the caravans before 1.46.0). Unknown bones are ignored.
	 */
	public void shade(Pose pose, Bone bone, int shade) {
		if (bone != null && bone.index < pose.shade.length) {
			pose.shade[bone.index] = shade;
			pose.shaded |= shade != 0;
		}
	}

	/** {@link #shade(Pose, Bone, int)} by the bone's name. */
	public void shade(Pose pose, String bone, int shade) {
		shade(pose, bonesByName.get(bone), shade);
	}

	/** 1.46.0: the shade of a bone in a pose: its own, or its nearest parent's (0: none). */
	public static int shadeOf(Pose pose, Bone bone) {
		for (Bone a = bone; a != null; a = a.parent) {
			int s = pose.shade[a.index];
			if (s != 0) {
				return s;
			}
		}
		return 0;
	}

	/** 1.46.0: tells the sink of a bone's shade before its quads, when it is not the one it has. */
	private static void shadeFor(Pose pose, Bone bone, QuadSink sink) {
		if (!pose.shaded) {
			return;
		}
		int s = shadeOf(pose, bone);
		if (s != pose.shadeNow) {
			pose.shadeNow = s;
			sink.shade(s);
		}
	}

	/** 1.46.0: back to no shade at the end of a render (the sink is told when it had one). */
	private static void shadeEnd(Pose pose, QuadSink sink) {
		if (pose.shaded && pose.shadeNow != 0) {
			pose.shadeNow = 0;
			sink.shade(0);
		}
		pose.shadeNow = 0;
	}

	/** Does the model have translucent effects ("fx_*" bones)? */
	public boolean hasEffects() {
		for (Bone b : bones) {
			if (b.fx) {
				return true;
			}
		}
		return false;
	}

	/** Hides a bone (and its children) in a pose; unknown names are ignored. */
	public void hide(Pose pose, String bone) {
		Bone b = bonesByName.get(bone);
		if (b != null) {
			pose.hidden[b.index] = true;
		}
	}

	/** Hides one bone (and its children) in a pose, by the bone itself (several bones may share a name). */
	public void hide(Pose pose, Bone bone) {
		if (bone != null && bone.index < pose.hidden.length) {
			pose.hidden[bone.index] = true;
		}
	}

	/**
	 * Draws only this bone (with its children) in a pose, together with the other bones given to this method; the
	 * rest of the model emits nothing, its bones still placing their children (animations, hidden bones and the passes
	 * as in {@link #render}). Exactly the quads the full render draws for those subtrees (1.35.0: a ghost ship's sails
	 * in a translucent pass of their own). Unknown names are ignored (nothing is then drawn if no name is known).
	 */
	public void solo(Pose pose, String bone) {
		pose.soloing = true;
		Bone b = bonesByName.get(bone);
		if (b != null) {
			pose.solo[b.index] = true;
		}
	}

	/** Hides every bone whose name starts with {@code prefix} (with their children) in a pose (1.31.0: the doors' "detail"). */
	public void hideAll(Pose pose, String prefix) {
		for (Bone b : bones) {
			if (b.name.startsWith(prefix)) {
				pose.hidden[b.index] = true;
			}
		}
	}

	/**
	 * Sets a bone's extra translation in a pose (Blockbench pixels along its parent's axes, added like an animation's
	 * position); unknown names are ignored. Like {@link #rotate}, only {@link #renderSubtree} applies it to bones no
	 * animation moves.
	 */
	public void translate(Pose pose, String bone, float x, float y, float z) {
		Bone b = bonesByName.get(bone);
		if (b != null) {
			pose.pos[b.index][0] = x;
			pose.pos[b.index][1] = y;
			pose.pos[b.index][2] = z;
		}
	}

	/** Is there a bone of that name? */
	public boolean hasBone(String bone) {
		return bonesByName.containsKey(bone);
	}

	/** The origin (pivot) of a bone in model-local blocks (x = -bbX/16, y = bbY/16, z = -bbZ/16), or null for an unknown name. */
	public double[] origin(String bone) {
		Bone b = bonesByName.get(bone);
		return b == null ? null : new double[] {-b.origin[0] / 16.0, b.origin[1] / 16.0, -b.origin[2] / 16.0};
	}

	/**
	 * Sets a bone's extra rotation in a pose (Blockbench degrees about its own axes, added to the bone's rotation like
	 * an animation's); unknown names are ignored. Only {@link #renderSubtree} applies it to bones no animation moves.
	 */
	public void rotate(Pose pose, String bone, float x, float y, float z) {
		Bone b = bonesByName.get(bone);
		if (b != null) {
			pose.rot[b.index][0] = x;
			pose.rot[b.index][1] = y;
			pose.rot[b.index][2] = z;
		}
	}

	/**
	 * Emits the quads of one bone and its children only (a training target's moving parts), in model-local blocks like
	 * {@link #render}: every bone of the subtree is transformed with the pose's rotations ({@link #rotate}), whether an
	 * animation moves it or not; its parents, if any, at rest. With no extra rotation the quads are exactly the ones the
	 * full render draws for that subtree. Hidden bones of the pose are skipped as in {@link #render}.
	 */
	public void renderSubtree(Pose pose, String bone, QuadSink sink) {
		Bone b = bonesByName.get(bone);
		if (b == null) {
			return;
		}
		java.util.ArrayDeque<Bone> chain = new java.util.ArrayDeque<>();
		for (Bone a = b.parent; a != null; a = a.parent) {
			if (pose.hidden[a.index]) {
				return;
			}
			chain.push(a);
		}
		float[] m = IDENTITY.clone();
		for (Bone a : chain) {
			m = compose(m, restMatrix(a));
		}
		float[] p = new float[12], uv = new float[8], n = new float[3];
		pose.shadeNow = 0;
		renderBone(b, m, pose, -1, sink, null, p, uv, n, true, 0);
		shadeEnd(pose, sink);
	}

	/**
	 * Emits the quads of one bone and its children at rest, in model-local blocks, from the static mesh ({@link #render}:
	 * baked once, copied out): exactly the quads the full render draws for that subtree, with no per-call allocation (the
	 * pose's scratch arrays). The caller places the part (a folding gangplank's segments). Hidden bones of the pose are
	 * skipped, as is the whole part under a hidden parent.
	 */
	public void renderPart(Pose pose, String bone, QuadSink sink) {
		renderPart(pose, bonesByName.get(bone), sink);
	}

	/** {@link #renderPart(Pose, String, QuadSink)} by the bone itself (null: nothing). */
	public void renderPart(Pose pose, Bone b, QuadSink sink) {
		renderPart(pose, b, -1, sink);
	}

	/**
	 * {@link #renderPart(Pose, Bone, QuadSink)} limited to the faces using texture {@code texture} (-1 = all): a part of a
	 * model drawn with several textures, one layer each (1.38.0, the wrecks' animated bones).
	 */
	public void renderPart(Pose pose, Bone b, int texture, QuadSink sink) {
		if (b == null) {
			return;
		}
		for (Bone a = b.parent; a != null; a = a.parent) {
			if (pose.hidden[a.index]) {
				return;
			}
		}
		if (b.restParent == null) {
			java.util.ArrayDeque<Bone> chain = new java.util.ArrayDeque<>();
			for (Bone a = b.parent; a != null; a = a.parent) {
				chain.push(a);
			}
			float[] m = IDENTITY.clone();
			for (Bone a : chain) {
				m = compose(m, restMatrix(a));
			}
			b.restParent = m;
		}
		mesh();
		pose.shadeNow = 0;
		renderBone(b, b.restParent, pose, texture, sink, sink instanceof MeshSink ms ? ms : null, pose.partPos, pose.partUv, pose.partNormal, false, 0);
		shadeEnd(pose, sink);
	}

	/**
	 * How the animations of a pose move a bone's parents (1.40.0): the transform of its parents in the pose times the inverse
	 * of their transform at rest (3x4 affine, Blockbench pixels), what the quads drawn at rest by {@link #renderPart} must be
	 * moved by to follow their posed parents; null when no parent is animated (nothing to move).
	 */
	public float[] parentDelta(Pose pose, Bone b) {
		if (b == null || b.parent == null || !b.parent.animated) {
			return null;
		}
		return delta(pose, restChain(b.parent)); // 1.49.0 (équipe O2): the chain of its parents, cached
	}

	/**
	 * How the animations of a pose move a bone itself (1.42.0: the caravan horse's armour, modelled at rest around the horse,
	 * follows the animated bones): the bone's transform in the pose (its parents' and its own) times the inverse of its
	 * transform at rest (3x4 affine, Blockbench pixels); null when no animation moves it (nothing to move).
	 */
	public float[] boneDelta(Pose pose, Bone b) {
		if (b == null || !b.animated) {
			return null;
		}
		return delta(pose, restChain(b)); // 1.49.0 (équipe O2): its chain, cached
	}

	/**
	 * 1.54.19 (R25): {@link #boneDelta} written in {@code out} (12 floats, the same floats, nothing allocated: the seat a
	 * mount's rider is drawn on, every frame); false, {@code out} untouched, when no animation moves the bone.
	 */
	public boolean boneDelta(Pose pose, Bone b, float[] out) {
		if (b == null || !b.animated) {
			return false;
		}
		return delta(pose, restChain(b), out) != null;
	}

	// ---- 1.49.0 (équipe O2): boneDelta and parentDelta without an allocation but their result

	/**
	 * A bone's chain from its root, once per bone: the bones, their own transforms at rest ({@link #restMatrix}) and the
	 * inverse of the chain's transform at rest (null when singular), computed as 1.48.1 computed them at every call (the
	 * same operations in the same order: the same floats).
	 */
	static final class RestChain {
		final Bone[] bones;
		final float[][] rest;
		final float[] inverse;

		RestChain(Bone[] bones, float[][] rest, float[] inverse) {
			this.bones = bones;
			this.rest = rest;
			this.inverse = inverse;
		}
	}

	/** {@link Bone#restChain}, made at first use (the bones and their rest transforms never change). */
	static RestChain restChain(Bone b) {
		RestChain c = b.restChain;
		if (c == null) {
			java.util.ArrayDeque<Bone> chain = new java.util.ArrayDeque<>();
			for (Bone a = b; a != null; a = a.parent) {
				chain.push(a);
			}
			Bone[] bones = chain.toArray(new Bone[0]);
			float[][] rests = new float[bones.length][];
			float[] rest = IDENTITY.clone();
			for (int i = 0; i < bones.length; i++) {
				rests[i] = restMatrix(bones[i]);
				rest = compose(rest, rests[i]);
			}
			c = b.restChain = new RestChain(bones, rests, invertAffine(rest));
		}
		return c;
	}

	/**
	 * The chain posed (its animated bones as {@link #renderBone} places them) times the inverse of its transform at rest:
	 * 1.48.1's loop of boneDelta and parentDelta, its matrices in the pose's scratch, a new array for the result only.
	 */
	private static float[] delta(Pose pose, RestChain c) {
		return delta(pose, c, null);
	}

	/** {@link #delta(Pose, RestChain)} into {@code out} (null: a new array). */
	private static float[] delta(Pose pose, RestChain c, float[] out) {
		if (c.inverse == null) {
			return null; // as 1.48.1: no inverse, no delta (posing the chain changes nothing then)
		}
		float[][] sc = pose.delta;
		if (sc == null) {
			sc = pose.delta = new float[][] {new float[12], new float[12], new float[3], new float[9], new float[12]};
		}
		float[] posed = sc[0], next = sc[1], euler = sc[2], rot = sc[3], local = sc[4];
		System.arraycopy(IDENTITY, 0, posed, 0, 12);
		for (int k = 0; k < c.bones.length; k++) {
			Bone a = c.bones[k];
			if (!a.animated || a.index >= pose.rot.length) {
				compose(posed, c.rest[k], next);
			} else {
				int i0 = a.index;
				euler[0] = a.rotation[0] + pose.rot[i0][0];
				euler[1] = a.rotation[1] + pose.rot[i0][1];
				euler[2] = a.rotation[2] + pose.rot[i0][2];
				float[] R = rotationMatrix(euler, rot);
				float[] s = pose.scale[i0], o = a.origin, t = pose.pos[i0];
				for (int i = 0; i < 3; i++) {
					float off = o[i] + t[i];
					for (int j = 0; j < 3; j++) {
						float v = R[i * 3 + j] * s[j];
						local[i * 4 + j] = v;
						off -= v * o[j];
					}
					local[i * 4 + 3] = off;
				}
				compose(posed, local, next);
			}
			float[] swap = posed;
			posed = next;
			next = swap;
		}
		return out == null ? compose(posed, c.inverse) : compose(posed, c.inverse, out);
	}

	/** A bone's transform at rest, its parents' and its own composed (3x4 affine, Blockbench pixels; 1.42.0). */
	public float[] restTransform(Bone b) {
		java.util.ArrayDeque<Bone> chain = new java.util.ArrayDeque<>();
		for (Bone a = b; a != null; a = a.parent) {
			chain.push(a);
		}
		float[] m = IDENTITY.clone();
		for (Bone a : chain) {
			m = compose(m, restMatrix(a));
		}
		return m;
	}

	/** The root bones of the model (the top-level groups of the outliner), in the file's order. */
	public List<Bone> roots() {
		return java.util.Collections.unmodifiableList(roots);
	}

	/**
	 * A 3x4 affine transform of Blockbench pixels as the same transform of model-local blocks (x = -bbX/16, y = bbY/16,
	 * z = -bbZ/16), the frame {@link #render} emits in (1.42.0).
	 */
	public static float[] toBlocks(float[] m) {
		float[] s = {-1, 1, -1};
		float[] r = new float[12];
		for (int i = 0; i < 3; i++) {
			for (int j = 0; j < 3; j++) {
				r[i * 4 + j] = s[i] * m[i * 4 + j] * s[j];
			}
			r[i * 4 + 3] = s[i] * m[i * 4 + 3] / 16f;
		}
		return r;
	}

	/** {@code a * b} of two 3x4 affine transforms (1.42.0: the caravan's horse and its armour). */
	public static float[] multiply(float[] a, float[] b) {
		return compose(a, b);
	}

	/** The inverse of a 3x4 affine transform, or null when it is singular (1.42.0). */
	public static float[] inverse(float[] m) {
		return invertAffine(m);
	}

	/** The inverse of a 3x4 affine transform, or null when it is singular. */
	static float[] invertAffine(float[] m) {
		float det = det3(m);
		if (Math.abs(det) < 1e-12f) {
			return null;
		}
		float a = m[0], b = m[1], c = m[2], d = m[4], e = m[5], f = m[6], g = m[8], h = m[9], i = m[10];
		float[] r = new float[12];
		r[0] = (e * i - f * h) / det;
		r[1] = (c * h - b * i) / det;
		r[2] = (b * f - c * e) / det;
		r[4] = (f * g - d * i) / det;
		r[5] = (a * i - c * g) / det;
		r[6] = (c * d - a * f) / det;
		r[8] = (d * h - e * g) / det;
		r[9] = (b * g - a * h) / det;
		r[10] = (a * e - b * d) / det;
		for (int k = 0; k < 3; k++) {
			r[k * 4 + 3] = -(r[k * 4] * m[3] + r[k * 4 + 1] * m[7] + r[k * 4 + 2] * m[11]);
		}
		return r;
	}

	/** A bone's own transform at rest (3x4 affine, Blockbench pixels): R * (v - o) + o. */
	private static float[] restMatrix(Bone bone) {
		float[][] R = rotationMatrix(bone.rotation);
		float[] o = bone.origin;
		float[] local = new float[12];
		for (int i = 0; i < 3; i++) {
			float off = o[i];
			for (int j = 0; j < 3; j++) {
				local[i * 4 + j] = R[i][j];
				off -= R[i][j] * o[j];
			}
			local[i * 4 + 3] = off;
		}
		return local;
	}

	@FunctionalInterface
	public interface QuadSink {
		/**
		 * @param p      4 corners (x, y, z) in ship-local blocks, counter-clockwise seen from the side the normal points to
		 *               (OpenGL's front face: the per-face lighting of the entity layers lights it by its normal)
		 * @param uv     4 corners (u, v) normalised to [0, 1]
		 * @param normal face normal in ship-local space
		 */
		void quad(float[] p, float[] uv, float[] normal, boolean glow);

		/**
		 * {@code lit}: elements whose name starts with {@code lit} (rooms of a vessel), lit by the
		 * vessel's own lamps rather than by the world light where the entity stands.
		 */
		default void quad(float[] p, float[] uv, float[] normal, boolean glow, boolean lit) {
			quad(p, uv, normal, glow);
		}

		/** {@code twoSided}: a face whose cube has no opposite face (see {@link Quad#twoSided}): never to be back-face culled. */
		default void quad(float[] p, float[] uv, float[] normal, boolean glow, boolean lit, boolean twoSided) {
			quad(p, uv, normal, glow, lit);
		}

		/**
		 * 1.46.0: the quads and runs that follow are of bones with this shade ({@link BbModel#shade}, 0: none), until the next
		 * call; told only when a pose has shades, and between runs even while posed ({@link MeshSink#pose}). Ignored by default.
		 */
		default void shade(int shade) {
		}
	}

	/**
	 * A sink that takes the static mesh in runs: the quads of the bones no animation moves come baked
	 * ({@link #QUAD_FLOATS} floats each, ship-local blocks, the face normal once), a cell at a time, after
	 * {@link #cellVisible} let the cell through. The animated bones still come quad by quad ({@link QuadSink}).
	 */
	public interface MeshSink extends QuadSink {
		/** Is a cell of static quads (its tight box, ship-local blocks) worth drawing? */
		default boolean cellVisible(float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
			return true;
		}

		/**
		 * A run of baked quads of one light class ({@link #LIGHT_WORLD}, {@link #LIGHT_LAMPS}, {@link #LIGHT_GLOW}):
		 * quads {@code from} (inclusive) to {@code to} (exclusive) of {@code data}, {@link #QUAD_FLOATS} floats each.
		 * {@code twoSided}: faces that may be seen from behind (never to be back-face culled, see {@link Quad#twoSided}).
		 */
		void mesh(float[] data, int from, int to, int lightClass, boolean twoSided);

		/**
		 * 1.45.0: can it take runs in another frame ({@link #pose})? The rigid groups of a model ({@link BbModel#rigidGroups})
		 * come that way to such a sink, quad by quad to the others.
		 */
		default boolean posable() {
			return false;
		}

		/**
		 * 1.45.0: the next runs ({@link #mesh}) are in a bone's frame: {@code a} (3x4 affine, row major) takes their
		 * positions to ship-local blocks, and their normals (its 3x3 part; they are to be normalised after). Until
		 * {@link #unpose}, which comes before any other quad or cell.
		 */
		default void pose(float[] a) {
			throw new UnsupportedOperationException();
		}

		/** 1.45.0: back to ship-local blocks (see {@link #pose}). */
		default void unpose() {
		}

		/**
		 * 1.49.0 (équipe O2): after {@link #pose}, the box (in the bone's frame, the space of the runs' positions) that holds
		 * every run of that frame to come before {@link #unpose}: a hint only (a sink that tests its quads one by one against
		 * the view needs no test when that box lies wholly inside). The runs and their quads do not change.
		 */
		default void runBounds(float minX, float minY, float minZ, float maxX, float maxY, float maxZ) {
		}
	}

	/**
	 * Moves some elements of a bone into a child bone of their own when the model is loaded, so that they can be hidden
	 * alone (a ship's boat stowed among the deck's elements, see {@code ShipBoats}): the elements of bone {@code parent}
	 * whose name starts with {@code prefix} but none of {@code keep} make the bone {@code bone}, which has no rotation of
	 * its own (the picture does not change).
	 */
	public record Split(String parent, String bone, String prefix, List<String> keep) {
		boolean takes(String element) {
			if (!element.startsWith(prefix)) {
				return false;
			}
			for (String k : keep) {
				if (element.startsWith(k)) {
					return false;
				}
			}
			return true;
		}
	}

	/** Applied while reading (see {@link Split}), or null. */
	private final Split split;

	/**
	 * Which faces of the file a model keeps, by their texture index and their uv rectangle normalised to [0, 1]
	 * (smallest corner first). 1.35.0: the emissive pass of a ghost ship draws only the faces where its glow mask
	 * shines. Bones, animations and the two-sided flags (from the faces of the file) do not change.
	 */
	@FunctionalInterface
	public interface FaceFilter {
		boolean keep(int texture, float u0, float v0, float u1, float v1);
	}

	/** Applied while reading (see {@link FaceFilter}), or null: every face. */
	private final FaceFilter faceFilter;

	/**
	 * 1.48.0 (team C): the prefix of the elements of an armour that float with the gait ({@link #BbModel(JsonObject, Split,
	 * FaceFilter, boolean)}: the caparison's skirts, the fringes).
	 */
	public static final String PAN_PREFIX = "pan_";
	/** 1.48.0: each {@link #PAN_PREFIX} element read as a bone of its own (see the constructor). */
	private final boolean pans;

	public BbModel(Reader reader) {
		this(reader, null);
	}

	public BbModel(Reader reader, Split split) {
		this(reader, split, null);
	}

	public BbModel(Reader reader, Split split, FaceFilter faces) {
		this(JsonParser.parseReader(reader).getAsJsonObject(), split, faces);
	}

	/**
	 * A model from its parsed JSON (1.38.0: a ship's wreck, the ship's model changed by the wreck's patch before it is read,
	 * {@code WreckPatch}); the same reading as from a file.
	 */
	public BbModel(JsonObject root, Split split, FaceFilter faces) {
		this(root, split, faces, false);
	}

	/**
	 * 1.48.0 (team C): with {@code pans}, every element whose name starts with {@link #PAN_PREFIX} directly in a group (an
	 * armour's caparison skirt, a fringe: {@code docs/CARAVANES_CHEVAUX.md}, the armours' contract) is read as a bone of its
	 * own, named like the element, child of that group, pivoting about the element's {@code origin}, without a rotation of its
	 * own (the picture at rest does not change) and moved by the frame ({@link Bone#isAnimated}): the renderer turns it
	 * ({@link #addRotation}) to make the cloth float.
	 */
	public BbModel(JsonObject root, Split split, FaceFilter faces, boolean pans) {
		this.split = split;
		this.faceFilter = faces;
		this.pans = pans;
		JsonObject res = root.has("resolution") ? root.getAsJsonObject("resolution") : null;
		textureWidth = res != null ? res.get("width").getAsInt() : 16;
		textureHeight = res != null ? res.get("height").getAsInt() : 16;
		if (root.has("textures")) {
			for (JsonElement e : root.getAsJsonArray("textures")) {
				JsonObject t = e.getAsJsonObject();
				textureSizes.add(new int[] {
						t.has("uv_width") ? t.get("uv_width").getAsInt() : textureWidth,
						t.has("uv_height") ? t.get("uv_height").getAsInt() : textureHeight});
			}
		}

		cullThinPlates = root.has("medievalships_cull_thin_plates") && root.get("medievalships_cull_thin_plates").getAsBoolean();
		Map<String, JsonObject> elements = new HashMap<>();
		for (JsonElement e : root.getAsJsonArray("elements")) {
			JsonObject o = e.getAsJsonObject();
			elements.put(o.get("uuid").getAsString(), o);
		}
		Map<String, String> boneNameByUuid = new HashMap<>();
		for (JsonElement e : root.getAsJsonArray("outliner")) {
			if (e.isJsonObject()) {
				roots.add(readGroup(e.getAsJsonObject(), null, elements, boneNameByUuid));
			}
		}
		sharedArrays = null; // 1.49.0 (équipe O1) : les faces lues, le registre des tableaux partagés lâché
		if (root.has("animations")) {
			for (JsonElement e : root.getAsJsonArray("animations")) {
				readAnimation(e.getAsJsonObject(), boneNameByUuid);
			}
		}
		for (Animation anim : animations.values()) {
			for (String name : anim.tracks.keySet()) {
				Bone b = bonesByName.get(name);
				if (b != null) {
					b.track = true;
					markAnimated(b);
				}
			}
		}
		textureSlots = Math.max(textureSlots, textureCount());
	}

	private static void markAnimated(Bone b) {
		b.animated = true;
		for (Bone c : b.children) {
			markAnimated(c);
		}
	}

	public int quadCount() {
		return quadCount;
	}

	public Pose newPose() {
		return new Pose(bones.size());
	}

	/** A pose of this model reused between frames by its renderer (one thread), reset before each use. */
	public Pose scratchPose() {
		if (scratch == null) {
			scratch = newPose();
		} else {
			scratch.reset();
		}
		return scratch;
	}

	/** Quads of the bones no animation moves (the static mesh), and the cells they are grouped in. */
	public int staticQuadCount() {
		StaticMesh m = mesh();
		return m.cells == 0 ? 0 : m.ranges[(m.cells - 1) * m.perCell + m.perCell - 1];
	}

	public int staticCellCount() {
		return mesh().cells;
	}

	/** Is the static mesh baked already (it is at the first render)? */
	public boolean isBaked() {
		return mesh != null;
	}

	private Bone readGroup(JsonObject g, Bone parent, Map<String, JsonObject> elements, Map<String, String> names) {
		Bone bone = new Bone(g.get("name").getAsString(), bones.size(), vec(g, "origin", 0), vec(g, "rotation", 0));
		bone.parent = parent;
		bone.fx = bone.name.startsWith("fx_") || (parent != null && parent.fx);
		bones.add(bone);
		bonesByName.putIfAbsent(bone.name, bone);
		if (g.has("uuid")) {
			names.put(g.get("uuid").getAsString(), bone.name);
		}
		if (g.has("visibility") && !g.get("visibility").getAsBoolean()) {
			return bone;
		}
		Bone part = null;
		for (JsonElement c : g.getAsJsonArray("children")) {
			if (c.isJsonObject()) {
				bone.children.add(readGroup(c.getAsJsonObject(), bone, elements, names));
			} else {
				JsonObject el = elements.get(c.getAsString());
				if (el != null && (!el.has("visibility") || el.get("visibility").getAsBoolean())) {
					Bone into = bone;
					if (pans && el.has("name") && el.get("name").getAsString().startsWith(PAN_PREFIX)) {
						// 1.48.0: a pan of cloth, a bone of its own about its element's origin (moved each frame)
						Bone pan = new Bone(el.get("name").getAsString(), bones.size(), vec(el, "origin", 0), new float[3]);
						pan.parent = bone;
						pan.fx = bone.fx;
						pan.animated = true;
						bones.add(pan);
						bonesByName.putIfAbsent(pan.name, pan);
						bone.children.add(pan);
						readCube(el, pan);
						continue;
					}
					if (split != null && split.parent().equals(bone.name) && el.has("name") && split.takes(el.get("name").getAsString())) {
						if (part == null) {
							part = new Bone(split.bone(), bones.size(), bone.origin.clone(), new float[3]);
							part.parent = bone;
							part.fx = bone.fx;
							bones.add(part);
							bonesByName.putIfAbsent(part.name, part);
							bone.children.add(part);
						}
						into = part;
					}
					readCube(el, into);
				}
			}
		}
		return bone;
	}

	// 1.49.0 (équipe O1) : pendant la lecture, les tableaux d'uv et de normales déjà vus, par valeur (bit à bit) : une face qui
	// a les mêmes reçoit le même tableau (environ 50 Mo de moins pour les modèles du jeu). Lâché à la fin de la lecture.
	private FloatArrayPool sharedArrays = new FloatArrayPool();
	/** False: no array shared, as until 1.48.1 (the test that the sharing changes nothing). */
	static boolean shareArrays = true;

	/** The array already read with these very values, or this one (kept for the next ones). */
	private float[] shared(float[] a) {
		return sharedArrays == null || !shareArrays ? a : sharedArrays.intern(a);
	}

	private void readCube(JsonObject el, Bone bone) {
		if (el.has("type") && !"cube".equals(el.get("type").getAsString())) {
			return; // meshes, locators...: not supported
		}
		float[] from = vec(el, "from", 0), to = vec(el, "to", 0);
		float inflate = el.has("inflate") ? el.get("inflate").getAsFloat() : 0;
		for (int a = 0; a < 3; a++) {
			from[a] -= inflate;
			to[a] += inflate;
		}
		float[] origin = vec(el, "origin", 0);
		float[][] rot = rotationMatrix(vec(el, "rotation", 0));
		boolean glow = el.get("name").getAsString().startsWith("glow");
		boolean lit = el.get("name").getAsString().startsWith("lit");
		JsonObject faces = el.getAsJsonObject("faces");
		// a thin plate (a hull panel, a wall lining): its edge faces are never seen, they are not drawn
		float[] dims = {Math.abs(to[0] - from[0]), Math.abs(to[1] - from[1]), Math.abs(to[2] - from[2])};
		int thinAxis = -1;
		{
			int min = 0;
			for (int a = 1; a < 3; a++) {
				if (dims[a] < dims[min]) {
					min = a;
				}
			}
			float middle = Math.min(dims[(min + 1) % 3], dims[(min + 2) % 3]);
			if (cullThinPlates && dims[min] < THIN_PLATE_PX && middle > THIN_PLATE_MIN_SIZE_PX) {
				thinAxis = min;
			}
		}
		for (int f = 0; f < 6; f++) {
			JsonObject face = faces.has(FACE_NAMES[f]) ? faces.getAsJsonObject(FACE_NAMES[f]) : null;
			if (face == null || !face.has("texture") || face.get("texture").isJsonNull()) {
				continue;
			}
			if (thinAxis >= 0 && Math.abs(FACE_AXES[f][0]) - 1 != thinAxis) {
				continue;
			}
			JsonElement texEl = face.get("texture");
			int tex = texEl.isJsonPrimitive() && texEl.getAsJsonPrimitive().isNumber() ? texEl.getAsInt() : 0;
			float tw = tex < textureSizes.size() ? textureSizes.get(tex)[0] : textureWidth;
			float th = tex < textureSizes.size() ? textureSizes.get(tex)[1] : textureHeight;
			JsonArray uvArr = face.getAsJsonArray("uv");
			float u1 = uvArr.get(0).getAsFloat() / tw, v1 = uvArr.get(1).getAsFloat() / th;
			float u2 = uvArr.get(2).getAsFloat() / tw, v2 = uvArr.get(3).getAsFloat() / th;
			if (faceFilter != null && !faceFilter.keep(Math.max(0, tex), Math.min(u1, u2), Math.min(v1, v2), Math.max(u1, u2), Math.max(v1, v2))) {
				continue;
			}
			int faceRot = face.has("rotation") ? face.get("rotation").getAsInt() : 0;
			Quad q = new Quad(glow, Math.max(0, tex));
			q.lit = lit;
			// the opposite face of the cube (north/south, west/east, up/down are consecutive in FACE_NAMES): without a texture
			// ("texture": null, a hole one looks through) this face is seen from behind too; 1.45.0: an absent opposite face is a
			// hidden face the generator removed (glued to or buried in another opaque cube): this one stays one-sided
			boolean backPresent = faces.has(FACE_NAMES[f ^ 1]);
			JsonObject back = backPresent ? faces.getAsJsonObject(FACE_NAMES[f ^ 1]) : null;
			q.twoSided = backPresent && (!back.has("texture") || back.get("texture").isJsonNull());
			textureSlots = Math.max(textureSlots, q.texture + 1);
			int[] ax = FACE_AXES[f];
			float[] cu = {0, 1, 1, 0}, cv = {0, 0, 1, 1};
			for (int k = 0; k < 4; k++) {
				float[] p = new float[3];
				for (int a = 0; a < 3; a++) {
					int axis = a + 1;
					if (Math.abs(ax[0]) == axis) {
						p[a] = ax[0] > 0 ? to[a] : from[a];
					} else if (Math.abs(ax[1]) == axis) {
						p[a] = ax[1] > 0 ? from[a] + (to[a] - from[a]) * cu[k] : to[a] + (from[a] - to[a]) * cu[k];
					} else {
						p[a] = ax[2] > 0 ? from[a] + (to[a] - from[a]) * cv[k] : to[a] + (from[a] - to[a]) * cv[k];
					}
				}
				float[] r = transform(rot, p, origin);
				System.arraycopy(r, 0, q.pos, k * 3, 3);
				// face UV rotation (0/90/180/270) rotates which UV corner lands on which vertex
				int kk = Math.floorMod(k + faceRot / 90, 4);
				q.uv[k * 2] = u1 + (u2 - u1) * cu[kk];
				q.uv[k * 2 + 1] = v1 + (v2 - v1) * cv[kk];
			}
			float[] n = {0, 0, 0};
			n[Math.abs(ax[0]) - 1] = Math.signum(ax[0]);
			float[] rn = mul(rot, n);
			System.arraycopy(rn, 0, q.normal, 0, 3);
			// 1.30.0: counter-clockwise seen from the side the normal points to, like vanilla's ModelPart.Cuboid. The corners
			// above follow the Blockbench UV layout (top left, top right, bottom right, bottom left: clockwise seen from the
			// front); drawn so, every face was a back face for OpenGL, and the entity layers with per-face lighting
			// (entityCutoutNoCull, entityTranslucent) lit it as if its normal were reversed: tops dark (x 0.4), bottoms bright
			if (windingDot(q.pos, 0, q.normal) < 0) {
				reverseWinding(q.pos, q.uv);
			}
			// 1.49.0 (équipe O1) : les mêmes uv et la même normale qu'une face déjà lue : son tableau, partagé
			q.uv = shared(q.uv);
			q.normal = shared(q.normal);
			bone.quads.add(q);
			quadCount++;
		}
	}

	private void readAnimation(JsonObject a, Map<String, String> names) {
		String loopStr = a.has("loop") ? a.get("loop").getAsString() : "once";
		Loop loop = "loop".equals(loopStr) ? Loop.LOOP : "hold".equals(loopStr) ? Loop.HOLD : Loop.ONCE;
		Animation anim = new Animation(a.get("name").getAsString(), a.has("length") ? a.get("length").getAsFloat() : 0, loop);
		if (a.has("animators")) {
			for (Map.Entry<String, JsonElement> entry : a.getAsJsonObject("animators").entrySet()) {
				JsonObject an = entry.getValue().getAsJsonObject();
				String bone = names.getOrDefault(entry.getKey(), an.has("name") ? an.get("name").getAsString() : entry.getKey());
				Map<String, List<JsonObject>> byChannel = new HashMap<>();
				for (JsonElement k : an.getAsJsonArray("keyframes")) {
					JsonObject kf = k.getAsJsonObject();
					byChannel.computeIfAbsent(kf.get("channel").getAsString(), c -> new ArrayList<>()).add(kf);
				}
				Channel[] channels = new Channel[3];
				String[] order = {"rotation", "position", "scale"};
				for (int c = 0; c < 3; c++) {
					List<JsonObject> kfs = byChannel.get(order[c]);
					if (kfs != null && !kfs.isEmpty()) {
						channels[c] = channel(kfs, c == 2 ? 1 : 0);
					}
				}
				anim.tracks.put(bone, channels);
			}
		}
		animations.put(anim.name, anim);
	}

	private static Channel channel(List<JsonObject> kfs, float fallback) {
		kfs.sort((x, y) -> Float.compare(x.get("time").getAsFloat(), y.get("time").getAsFloat()));
		int n = kfs.size();
		float[] times = new float[n];
		float[][] values = new float[n][3];
		int[] interp = new int[n];
		for (int i = 0; i < n; i++) {
			JsonObject kf = kfs.get(i);
			times[i] = kf.get("time").getAsFloat();
			JsonObject dp = kf.getAsJsonArray("data_points").get(0).getAsJsonObject();
			values[i][0] = number(dp, "x", fallback);
			values[i][1] = number(dp, "y", fallback);
			values[i][2] = number(dp, "z", fallback);
			String ip = kf.has("interpolation") ? kf.get("interpolation").getAsString() : "linear";
			interp[i] = "catmullrom".equals(ip) ? 1 : "step".equals(ip) ? 2 : 0;
		}
		return new Channel(times, values, interp);
	}

	private static float number(JsonObject o, String key, float fallback) {
		if (!o.has(key)) {
			return fallback;
		}
		try {
			String s = o.get(key).getAsString().trim();
			return s.isEmpty() ? fallback : Float.parseFloat(s);
		} catch (NumberFormatException e) {
			return fallback; // Molang expressions are not supported
		}
	}

	/**
	 * Adds an animation to the pose.
	 *
	 * @param time   animation time in seconds (wrapped / clamped according to its loop mode)
	 * @param weight 0..1, blends the animation towards the rest pose
	 */
	public void apply(Pose pose, String animation, float time, float weight) {
		Animation anim = animations.get(animation);
		if (anim == null || weight <= 0) {
			return;
		}
		float t = anim.wrapTime(time);
		float[] v = pose.tmp;
		for (Map.Entry<String, Channel[]> e : anim.tracks.entrySet()) {
			Bone bone = bonesByName.get(e.getKey());
			if (bone == null) {
				continue;
			}
			Channel[] ch = e.getValue();
			int b = bone.index;
			if (ch[0] != null) {
				ch[0].sample(t, v);
				// added to the bone Euler angles, exactly like the Blockbench viewer
				pose.rot[b][0] += v[0] * weight;
				pose.rot[b][1] += v[1] * weight;
				pose.rot[b][2] += v[2] * weight;
			}
			if (ch[1] != null) {
				ch[1].sample(t, v);
				pose.pos[b][0] += v[0] * weight;
				pose.pos[b][1] += v[1] * weight;
				pose.pos[b][2] += v[2] * weight;
			}
			if (ch[2] != null) {
				ch[2].sample(t, v);
				for (int a = 0; a < 3; a++) {
					pose.scale[b][a] *= 1 + (v[a] - 1) * weight;
				}
			}
		}
	}

	/**
	 * Mixes an animation into a pose by replacing, by its weight, what the pose holds for each bone it moves (1.42.0: the
	 * caravan horse's reactions into its gait): {@code value = value * (1 - weight) + animation * weight}. With a mask, only
	 * the bones of the mask ({@link #subtreeMask}); the bones the animation does not move keep their values.
	 */
	public void blend(Pose pose, String animation, float time, float weight, boolean[] mask) {
		Animation anim = animations.get(animation);
		if (anim == null || weight <= 0) {
			return;
		}
		float w = Math.min(1f, weight), k = 1f - w;
		float t = anim.wrapTime(time);
		float[] v = pose.tmp;
		for (Map.Entry<String, Channel[]> e : anim.tracks.entrySet()) {
			Bone bone = bonesByName.get(e.getKey());
			if (bone == null || bone.index >= pose.rot.length || mask != null && (bone.index >= mask.length || !mask[bone.index])) {
				continue;
			}
			Channel[] ch = e.getValue();
			int b = bone.index;
			if (ch[0] != null) {
				ch[0].sample(t, v);
				for (int a = 0; a < 3; a++) {
					pose.rot[b][a] = pose.rot[b][a] * k + v[a] * w;
				}
			}
			if (ch[1] != null) {
				ch[1].sample(t, v);
				for (int a = 0; a < 3; a++) {
					pose.pos[b][a] = pose.pos[b][a] * k + v[a] * w;
				}
			}
			if (ch[2] != null) {
				ch[2].sample(t, v);
				for (int a = 0; a < 3; a++) {
					pose.scale[b][a] = pose.scale[b][a] * k + v[a] * w;
				}
			}
		}
	}

	/** The bones of a bone's subtree (itself and its children, by index; 1.42.0), or null when the model has no such bone. */
	public boolean[] subtreeMask(String bone) {
		Bone root = bonesByName.get(bone);
		if (root == null) {
			return null;
		}
		boolean[] mask = new boolean[bones.size()];
		java.util.ArrayDeque<Bone> todo = new java.util.ArrayDeque<>();
		todo.push(root);
		while (!todo.isEmpty()) {
			Bone x = todo.pop();
			mask[x.index] = true;
			for (Bone c : x.children) {
				todo.push(c);
			}
		}
		return mask;
	}

	/** Adds Euler angles (degrees) to a bone of a pose (1.42.0: the caravan horse's procedural reactions). */
	public void addRotation(Pose pose, Bone bone, float x, float y, float z) {
		if (bone != null && bone.index < pose.rot.length) {
			pose.rot[bone.index][0] += x;
			pose.rot[bone.index][1] += y;
			pose.rot[bone.index][2] += z;
		}
	}

	/** Emits every quad of the model in ship-local block coordinates for the given pose. */
	public void render(Pose pose, QuadSink sink) {
		render(pose, -1, sink);
	}

	/**
	 * Same, limited to the faces using texture {@code texture} (-1 = all). A {@link MeshSink} gets the static bones as
	 * baked runs, a plain sink quad by quad.
	 */
	public void render(Pose pose, int texture, QuadSink sink) {
		mesh();
		if (rigidGroups && !rigidBuilt) {
			buildRigidGroups();
		}
		MeshSink ms = sink instanceof MeshSink m ? m : null;
		float[] p = pose.partPos, uv = pose.partUv, n = pose.partNormal;
		pose.shadeNow = 0;
		for (Bone root : roots) {
			renderBone(root, IDENTITY, pose, texture, sink, ms, p, uv, n, false, 0);
		}
		shadeEnd(pose, sink);
	}

	/** Number of textures declared by the model (at least 1). */
	public int textureCount() {
		return Math.max(1, textureSizes.size());
	}

	/**
	 * Emits a bone and its children. {@code dynamic}: transform this bone and its children with the pose even if no
	 * animation moves them ({@link #renderSubtree}); otherwise a static bone comes from the baked mesh.
	 */
	private void renderBone(Bone bone, float[] parent, Pose pose, int texture, QuadSink sink, MeshSink ms, float[] p, float[] uv, float[] n,
			boolean dynamic, int depth) {
		int b = bone.index;
		if (pose.hidden[b]) {
			return;
		}
		boolean solo = pose.solo[b];
		if (solo) {
			pose.soloInside++;
		}
		if (!bone.animated && !dynamic) {
			renderStatic(bone, pose, texture, sink, ms, p, uv, n, depth);
			if (solo) {
				pose.soloInside--;
			}
			return;
		}
		float[] r = pose.euler;
		r[0] = bone.rotation[0] + pose.rot[b][0];
		r[1] = bone.rotation[1] + pose.rot[b][1];
		r[2] = bone.rotation[2] + pose.rot[b][2];
		float[] R = rotationMatrix(r, pose.rotation);
		float[] s = pose.scale[b], o = bone.origin, t = pose.pos[b];
		// local = R * S * (v - o) + o + t   (3x4 affine, row major)
		float[] local = pose.local;
		for (int i = 0; i < 3; i++) {
			float off = o[i] + t[i];
			for (int j = 0; j < 3; j++) {
				float v = R[i * 3 + j] * s[j];
				local[i * 4 + j] = v;
				off -= v * o[j];
			}
			local[i * 4 + 3] = off;
		}
		float[] m = compose(parent, local, pose.matrix(depth));
		RigidGroup g = bone.rigid;
		if (g != null && rigidGroups && !dynamic && ms != null && !pose.soloing && ms.posable() && det3(m) > 1e-6f && g.atRest(pose)) {
			renderRigid(g, m, pose, texture, sink, ms, p, uv, n, depth);
			if (solo) {
				pose.soloInside--;
			}
			return;
		}
		if (bone.fx == pose.fxPass && pose.emits()) {
			// a mirroring transform (a negative scale) turns the faces inside out: they are emitted the other way round,
			// so that every quad stays counter-clockwise seen from its normal's side (see readCube)
			boolean mirrored = det3(m) < 0;
			if (!bone.quads.isEmpty()) {
				shadeFor(pose, bone, sink); // 1.46.0
			}
			List<Quad> quads = bone.quads;
			for (int qi = 0, qn = quads.size(); qi < qn; qi++) { // 1.49.0 (équipe O2): no iterator allocated per bone and frame
				Quad q = quads.get(qi);
				if (texture >= 0 && q.texture != texture) {
					continue;
				}
				for (int k = 0; k < 4; k++) {
					int d = mirrored ? (4 - k) & 3 : k;
					float x = q.pos[k * 3], y = q.pos[k * 3 + 1], z = q.pos[k * 3 + 2];
					float wx = m[0] * x + m[1] * y + m[2] * z + m[3];
					float wy = m[4] * x + m[5] * y + m[6] * z + m[7];
					float wz = m[8] * x + m[9] * y + m[10] * z + m[11];
					p[d * 3] = -wx / 16f;
					p[d * 3 + 1] = wy / 16f;
					p[d * 3 + 2] = -wz / 16f;
					uv[d * 2] = q.uv[k * 2];
					uv[d * 2 + 1] = q.uv[k * 2 + 1];
				}
				float nx = m[0] * q.normal[0] + m[1] * q.normal[1] + m[2] * q.normal[2];
				float ny = m[4] * q.normal[0] + m[5] * q.normal[1] + m[6] * q.normal[2];
				float nz = m[8] * q.normal[0] + m[9] * q.normal[1] + m[10] * q.normal[2];
				float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
				if (len < 1e-6f) {
					continue; // fully collapsed (e.g. furled to zero)
				}
				n[0] = -nx / len;
				n[1] = ny / len;
				n[2] = -nz / len;
				sink.quad(p, uv, n, q.glow, q.lit, q.twoSided);
			}
		}
		List<Bone> children = bone.children;
		for (int ci = 0, cn = children.size(); ci < cn; ci++) { // 1.49.0 (équipe O2): no iterator
			renderBone(children.get(ci), m, pose, texture, sink, ms, p, uv, n, dynamic, depth + 1);
		}
		if (solo) {
			pose.soloInside--;
		}
	}

	/** A bone that never moves: its cells of baked quads, whole to a mesh sink, one quad at a time to a plain sink. */
	private void renderStatic(Bone bone, Pose pose, int texture, QuadSink sink, MeshSink ms, float[] p, float[] uv, float[] n, int depth) {
		StaticMesh sm = mesh;
		if (bone.fx == pose.fxPass && bone.cellFrom < bone.cellTo && texture < textureSlots && pose.emits()) {
			shadeFor(pose, bone, sink); // 1.46.0
			int perCell = sm.perCell;
			int[] ranges = sm.ranges;
			float[] data = sm.data;
			for (int cell = bone.cellFrom; cell < bone.cellTo; cell++) {
				int base = cell * perCell;
				int q0 = texture < 0 ? ranges[base] : ranges[base + texture * RUNS];
				int q1 = texture < 0 ? ranges[base + perCell - 1] : ranges[base + texture * RUNS + RUNS];
				if (q0 == q1) {
					continue;
				}
				if (ms != null) {
					int bb = cell * 6;
					if (!ms.cellVisible(sm.bounds[bb], sm.bounds[bb + 1], sm.bounds[bb + 2], sm.bounds[bb + 3], sm.bounds[bb + 4], sm.bounds[bb + 5])) {
						continue;
					}
				}
				int t0 = texture < 0 ? 0 : texture, t1 = texture < 0 ? textureSlots - 1 : texture;
				for (int t = t0; t <= t1; t++) {
					for (int c = 0; c < RUNS; c++) {
						int from = ranges[base + t * RUNS + c], to = ranges[base + t * RUNS + c + 1];
						if (from >= to) {
							continue;
						}
						if (ms != null) {
							ms.mesh(data, from, to, c % 3, c >= 3);
						} else {
							for (int q = from; q < to; q++) {
								int o = q * QUAD_FLOATS;
								for (int k = 0; k < 4; k++) {
									p[k * 3] = data[o + k * 5];
									p[k * 3 + 1] = data[o + k * 5 + 1];
									p[k * 3 + 2] = data[o + k * 5 + 2];
									uv[k * 2] = data[o + k * 5 + 3];
									uv[k * 2 + 1] = data[o + k * 5 + 4];
								}
								n[0] = data[o + 20];
								n[1] = data[o + 21];
								n[2] = data[o + 22];
								sink.quad(p, uv, n, c % 3 == LIGHT_GLOW, c % 3 == LIGHT_LAMPS, c >= 3);
							}
						}
					}
				}
			}
		}
		List<Bone> children = bone.children;
		for (int ci = 0, cn = children.size(); ci < cn; ci++) { // 1.49.0 (équipe O2): no iterator
			renderBone(children.get(ci), bone.staticMatrix, pose, texture, sink, ms, p, uv, n, false, depth + 1);
		}
	}

	// ------------------------------------------------------------------ rigid groups (1.45.0)

	/**
	 * A bone named by an animation track and the children it carries that no track names (with theirs...): one rigid piece,
	 * whose quads are baked once in the bone's frame (Blockbench pixels, {@link #QUAD_FLOATS} floats each, the normal unit,
	 * the corners counter-clockwise as {@link #renderBone} emits them). Its items, in the order {@link #renderBone} walks the
	 * bones (so the quads come in the same order): a carried bone and its quads (a <i>segment</i>: its runs of one texture
	 * and one run class, in the file's order), or a child bone with a track of its own (an <i>exit</i>, drawn as before,
	 * from the matrix of its parent at rest in the group). {@code end[i]}: the item after bone {@code i}'s subtree (a hidden
	 * bone skips it).
	 */
	static final class RigidGroup {
		final float[] data;
		final int items;
		final int[] bone;
		final int[] end;
		final boolean[] fx;
		final int[] run0, run1;
		final Bone[] exit;
		final float[][] exitParent;
		final int[] runFrom, runTo, runTexture, runClass;
		/** The carried bones (all but the head): drawn this way only while the pose leaves them at rest. */
		final int[] carried;
		/** 1.49.0 (équipe O2): the box of all its quads (min x, y, z, max x, y, z in the head's frame), null without quads. */
		final float[] bounds;

		RigidGroup(float[] data, int items, int[] bone, int[] end, boolean[] fx, int[] run0, int[] run1, Bone[] exit, float[][] exitParent,
				int[] runFrom, int[] runTo, int[] runTexture, int[] runClass, int[] carried) {
			this.data = data;
			this.items = items;
			this.bone = bone;
			this.end = end;
			this.fx = fx;
			this.run0 = run0;
			this.run1 = run1;
			this.exit = exit;
			this.exitParent = exitParent;
			this.runFrom = runFrom;
			this.runTo = runTo;
			this.runTexture = runTexture;
			this.runClass = runClass;
			this.carried = carried;
			this.bounds = box(data); // 1.49.0 (équipe O2)
		}

		/** 1.49.0 (équipe O2): the box of the corners of quads baked {@link #QUAD_FLOATS} floats each (null: none). */
		static float[] box(float[] data) {
			if (data.length < QUAD_FLOATS) {
				return null;
			}
			float[] b = {Float.POSITIVE_INFINITY, Float.POSITIVE_INFINITY, Float.POSITIVE_INFINITY, Float.NEGATIVE_INFINITY, Float.NEGATIVE_INFINITY,
					Float.NEGATIVE_INFINITY};
			for (int o = 0; o + QUAD_FLOATS <= data.length; o += QUAD_FLOATS) {
				for (int k = 0; k < 4; k++) {
					for (int i = 0; i < 3; i++) {
						float v = data[o + k * 5 + i];
						b[i] = Math.min(b[i], v);
						b[3 + i] = Math.max(b[3 + i], v);
					}
				}
			}
			return b;
		}

		/** Does the pose leave every carried bone at rest (no rotation, offset or scale of its own)? */
		boolean atRest(Pose pose) {
			for (int b : carried) {
				float[] r = pose.rot[b], t = pose.pos[b], s = pose.scale[b];
				if (r[0] != 0 || r[1] != 0 || r[2] != 0 || t[0] != 0 || t[1] != 0 || t[2] != 0 || s[0] != 1 || s[1] != 1 || s[2] != 1) {
					return false;
				}
			}
			return true;
		}

		/** Quads baked in the group. */
		int quads() {
			return data.length / QUAD_FLOATS;
		}
	}

	/** Quads in rigid groups (built when {@link #rigidGroups} is on; the gametest and the tests), 0 before. */
	public int rigidQuadCount() {
		int n = 0;
		for (Bone b : bones) {
			n += b.rigid == null ? 0 : b.rigid.quads();
		}
		return n;
	}

	/** Builds a rigid group for every bone a track names (render thread, once). */
	private void buildRigidGroups() {
		rigidBuilt = true;
		for (Bone b : bones) {
			if (b.track && b.animated) {
				b.rigid = buildRigid(b);
			}
		}
	}

	private static RigidGroup buildRigid(Bone head) {
		FloatBuf data = new FloatBuf();
		List<Integer> bone = new ArrayList<>(), end = new ArrayList<>(), run0 = new ArrayList<>(), run1 = new ArrayList<>(), carried = new ArrayList<>();
		List<Boolean> fx = new ArrayList<>();
		List<Bone> exit = new ArrayList<>();
		List<float[]> exitParent = new ArrayList<>();
		List<int[]> runs = new ArrayList<>();
		collectRigid(head, IDENTITY, true, data, bone, end, fx, run0, run1, exit, exitParent, runs, carried);
		int items = bone.size();
		int[] rf = new int[runs.size()], rt = new int[runs.size()], rx = new int[runs.size()], rc = new int[runs.size()];
		for (int i = 0; i < runs.size(); i++) {
			rf[i] = runs.get(i)[0];
			rt[i] = runs.get(i)[1];
			rx[i] = runs.get(i)[2];
			rc[i] = runs.get(i)[3];
		}
		boolean[] f = new boolean[items];
		for (int i = 0; i < items; i++) {
			f[i] = fx.get(i);
		}
		return new RigidGroup(Arrays.copyOf(data.a, data.n), items, ints(bone), ints(end), f, ints(run0), ints(run1), exit.toArray(new Bone[0]),
				exitParent.toArray(new float[0][]), rf, rt, rx, rc, ints(carried));
	}

	private static int[] ints(List<Integer> l) {
		int[] a = new int[l.size()];
		for (int i = 0; i < a.length; i++) {
			a[i] = l.get(i);
		}
		return a;
	}

	/** A segment for bone {@code x} (its transform from the head at rest: {@code rel}), then its children, in order. */
	private static void collectRigid(Bone x, float[] rel, boolean head, FloatBuf data, List<Integer> bone, List<Integer> end, List<Boolean> fx,
			List<Integer> run0, List<Integer> run1, List<Bone> exit, List<float[]> exitParent, List<int[]> runs, List<Integer> carried) {
		int item = bone.size();
		bone.add(x.index);
		end.add(item + 1);
		fx.add(x.fx);
		exit.add(null);
		exitParent.add(null);
		run0.add(runs.size());
		if (!head) {
			carried.add(x.index);
		}
		boolean mirrored = det3(rel) < 0;
		int[] run = null;
		for (Quad q : x.quads) {
			float nx = rel[0] * q.normal[0] + rel[1] * q.normal[1] + rel[2] * q.normal[2];
			float ny = rel[4] * q.normal[0] + rel[5] * q.normal[1] + rel[6] * q.normal[2];
			float nz = rel[8] * q.normal[0] + rel[9] * q.normal[1] + rel[10] * q.normal[2];
			float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
			if (len < 1e-6f) {
				continue; // as renderBone: a collapsed face is not drawn
			}
			int at = data.n / QUAD_FLOATS;
			int cls = q.runClass();
			if (run == null || run[2] != q.texture || run[3] != cls) {
				run = new int[] {at, at, q.texture, cls};
				runs.add(run);
			}
			// corner d of the quad, as renderBone emits them (reversed under a mirroring transform)
			for (int d = 0; d < 4; d++) {
				int k = mirrored ? (4 - d) & 3 : d;
				float px = q.pos[k * 3], py = q.pos[k * 3 + 1], pz = q.pos[k * 3 + 2];
				data.add(rel[0] * px + rel[1] * py + rel[2] * pz + rel[3]);
				data.add(rel[4] * px + rel[5] * py + rel[6] * pz + rel[7]);
				data.add(rel[8] * px + rel[9] * py + rel[10] * pz + rel[11]);
				data.add(q.uv[k * 2]);
				data.add(q.uv[k * 2 + 1]);
			}
			data.add(nx / len);
			data.add(ny / len);
			data.add(nz / len);
			run[1] = at + 1;
		}
		run1.add(runs.size());
		for (Bone c : x.children) {
			if (c.track) {
				int e = bone.size();
				bone.add(c.index);
				end.add(e + 1);
				fx.add(c.fx);
				exit.add(c);
				exitParent.add(rel);
				run0.add(runs.size());
				run1.add(runs.size());
			} else {
				collectRigid(c, compose(rel, restMatrix(c)), false, data, bone, end, fx, run0, run1, exit, exitParent, runs, carried);
			}
		}
		end.set(item, bone.size());
	}

	/**
	 * Draws a rigid group from its head's matrix {@code m} (Blockbench pixels): its runs through the sink's transform,
	 * ship-local blocks = (-x, y, -z) / 16 of {@code m} applied; its exits as {@link #renderBone} draws a bone.
	 */
	private void renderRigid(RigidGroup g, float[] m, Pose pose, int texture, QuadSink sink, MeshSink ms, float[] p, float[] uv, float[] n, int depth) {
		float[] a = pose.blocksMatrix(depth);
		for (int j = 0; j < 4; j++) {
			a[j] = -m[j] / 16f;
			a[4 + j] = m[4 + j] / 16f;
			a[8 + j] = -m[8 + j] / 16f;
		}
		boolean posed = false;
		boolean[] hidden = pose.hidden;
		boolean fxPass = pose.fxPass;
		for (int i = 0; i < g.items; ) {
			if (i > 0 && hidden[g.bone[i]]) {
				i = g.end[i];
				continue;
			}
			Bone x = g.exit[i];
			if (x != null) {
				if (posed) {
					ms.unpose();
					posed = false;
				}
				renderBone(x, compose(m, g.exitParent[i], pose.matrix(depth + 1)), pose, texture, sink, ms, p, uv, n, false, depth + 2);
				i++;
				continue;
			}
			if (g.fx[i] == fxPass) {
				if (pose.shaded && g.run0[i] < g.run1[i]) {
					shadeFor(pose, bones.get(g.bone[i]), sink); // 1.46.0
				}
				for (int r = g.run0[i]; r < g.run1[i]; r++) {
					if (texture >= 0 && g.runTexture[r] != texture) {
						continue;
					}
					if (!posed) {
						ms.pose(a);
						posed = true;
						float[] bb = g.bounds;
						if (bb != null) {
							ms.runBounds(bb[0], bb[1], bb[2], bb[3], bb[4], bb[5]); // 1.49.0 (équipe O2)
						}
					}
					int c = g.runClass[r];
					ms.mesh(g.data, g.runFrom[r], g.runTo[r], c % 3, c >= 3);
				}
			}
			i++;
		}
		if (posed) {
			ms.unpose();
		}
	}

	// ------------------------------------------------------------------ static mesh

	/** The baked static bones, baked at the first call. */
	StaticMesh mesh() {
		if (mesh == null) {
			mesh = bake();
		}
		return mesh;
	}

	/** Grows a float buffer: {buffer, length}. */
	private static final class FloatBuf {
		float[] a = new float[QUAD_FLOATS * 256];
		int n;

		void add(float v) {
			if (n == a.length) {
				a = Arrays.copyOf(a, a.length * 2);
			}
			a[n++] = v;
		}
	}

	private StaticMesh bake() {
		int perCell = textureSlots * RUNS + 1;
		FloatBuf data = new FloatBuf();
		List<Float> boundsList = new ArrayList<>();
		List<Integer> rangesList = new ArrayList<>();
		int[] cells = {0};
		for (Bone root : roots) {
			bakeBone(root, IDENTITY, perCell, data, boundsList, rangesList, cells);
		}
		float[] bounds = new float[boundsList.size()];
		for (int i = 0; i < bounds.length; i++) {
			bounds[i] = boundsList.get(i);
		}
		int[] ranges = new int[rangesList.size()];
		for (int i = 0; i < ranges.length; i++) {
			ranges[i] = rangesList.get(i);
		}
		return new StaticMesh(Arrays.copyOf(data.a, data.n), bounds, ranges, perCell, cells[0]);
	}

	/** Bakes a static bone (its quads into cells), then its static children; an animated child's subtree is left to the frame. */
	private void bakeBone(Bone bone, float[] parent, int perCell, FloatBuf data, List<Float> bounds, List<Integer> ranges, int[] cells) {
		if (bone.animated) {
			return;
		}
		float[] m = compose(parent, restMatrix(bone));
		bone.staticMatrix = m;
		bone.cellFrom = cells[0];
		int nq = bone.quads.size();
		if (nq > 0) {
			// every quad in ship-local blocks, with its normal (exactly what the frame's transform produces), the corners of
			// a mirrored bone the other way round (renderBone)
			boolean mirrored = det3(m) < 0;
			float[] pos = new float[nq * 12];
			float[] nor = new float[nq * 3];
			long[] keys = new long[nq];
			for (int qi = 0; qi < nq; qi++) {
				Quad q = bone.quads.get(qi);
				float cx = 0, cy = 0, cz = 0;
				for (int k = 0; k < 4; k++) {
					int d = mirrored ? (4 - k) & 3 : k;
					float x = q.pos[k * 3], y = q.pos[k * 3 + 1], z = q.pos[k * 3 + 2];
					float px = -(m[0] * x + m[1] * y + m[2] * z + m[3]) / 16f;
					float py = (m[4] * x + m[5] * y + m[6] * z + m[7]) / 16f;
					float pz = -(m[8] * x + m[9] * y + m[10] * z + m[11]) / 16f;
					pos[qi * 12 + d * 3] = px;
					pos[qi * 12 + d * 3 + 1] = py;
					pos[qi * 12 + d * 3 + 2] = pz;
					cx += px;
					cy += py;
					cz += pz;
				}
				float nx = m[0] * q.normal[0] + m[1] * q.normal[1] + m[2] * q.normal[2];
				float ny = m[4] * q.normal[0] + m[5] * q.normal[1] + m[6] * q.normal[2];
				float nz = m[8] * q.normal[0] + m[9] * q.normal[1] + m[10] * q.normal[2];
				float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
				len = len < 1e-6f ? 1f : len;
				nor[qi * 3] = -nx / len;
				nor[qi * 3 + 1] = ny / len;
				nor[qi * 3 + 2] = -nz / len;
				int ix = (int) Math.floor(cx / 4 / CELL_SIZE), iy = (int) Math.floor(cy / 4 / CELL_SIZE), iz = (int) Math.floor(cz / 4 / CELL_SIZE);
				keys[qi] = ((long) (ix + 0x8000) << 40) | ((long) (iy + 0x8000) << 20) | (iz + 0x8000);
			}
			// the quads of each cell, by texture slot then light class
			TreeMap<Long, List<Integer>> byCell = new TreeMap<>();
			for (int qi = 0; qi < nq; qi++) {
				byCell.computeIfAbsent(keys[qi], k -> new ArrayList<>()).add(qi);
			}
			for (List<Integer> cell : byCell.values()) {
				float minX = Float.MAX_VALUE, minY = Float.MAX_VALUE, minZ = Float.MAX_VALUE;
				float maxX = -Float.MAX_VALUE, maxY = -Float.MAX_VALUE, maxZ = -Float.MAX_VALUE;
				for (int t = 0; t < textureSlots; t++) {
					for (int c = 0; c < RUNS; c++) {
						ranges.add(data.n / QUAD_FLOATS);
						for (int qi : cell) {
							Quad q = bone.quads.get(qi);
							if (q.texture != t || q.runClass() != c) {
								continue;
							}
							for (int k = 0; k < 4; k++) {
								int s = mirrored ? (4 - k) & 3 : k; // the source corner (its uv) of baked corner k
								float px = pos[qi * 12 + k * 3], py = pos[qi * 12 + k * 3 + 1], pz = pos[qi * 12 + k * 3 + 2];
								data.add(px);
								data.add(py);
								data.add(pz);
								data.add(q.uv[s * 2]);
								data.add(q.uv[s * 2 + 1]);
								minX = Math.min(minX, px);
								minY = Math.min(minY, py);
								minZ = Math.min(minZ, pz);
								maxX = Math.max(maxX, px);
								maxY = Math.max(maxY, py);
								maxZ = Math.max(maxZ, pz);
							}
							data.add(nor[qi * 3]);
							data.add(nor[qi * 3 + 1]);
							data.add(nor[qi * 3 + 2]);
							bakedQuads++;
						}
					}
				}
				ranges.add(data.n / QUAD_FLOATS);
				bounds.add(minX);
				bounds.add(minY);
				bounds.add(minZ);
				bounds.add(maxX);
				bounds.add(maxY);
				bounds.add(maxZ);
				cells[0]++;
			}
		}
		bone.cellTo = cells[0];
		for (Bone c : bone.children) {
			bakeBone(c, m, perCell, data, bounds, ranges, cells);
		}
	}

	// ------------------------------------------------------------------ math

	/**
	 * (p1 - p0) x (p2 - p0) . n for the corners at {@code pos[o..o+12)}: positive when the quad turns counter-clockwise
	 * seen from the side {@code n} points to (OpenGL's front face), negative clockwise, zero for a face of no area.
	 */
	static float windingDot(float[] pos, int o, float[] n) {
		float ax = pos[o + 3] - pos[o], ay = pos[o + 4] - pos[o + 1], az = pos[o + 5] - pos[o + 2];
		float bx = pos[o + 6] - pos[o], by = pos[o + 7] - pos[o + 1], bz = pos[o + 8] - pos[o + 2];
		return (ay * bz - az * by) * n[0] + (az * bx - ax * bz) * n[1] + (ax * by - ay * bx) * n[2];
	}

	/** Swaps corners 1 and 3 (positions and uvs together): the same face, wound the other way round. */
	static void reverseWinding(float[] pos, float[] uv) {
		for (int a = 0; a < 3; a++) {
			float t = pos[3 + a];
			pos[3 + a] = pos[9 + a];
			pos[9 + a] = t;
		}
		for (int a = 0; a < 2; a++) {
			float t = uv[2 + a];
			uv[2 + a] = uv[6 + a];
			uv[6 + a] = t;
		}
	}

	/** Determinant of the 3x3 part of a 3x4 affine matrix: negative for a mirroring transform (it reverses windings). */
	static float det3(float[] m) {
		return m[0] * (m[5] * m[10] - m[6] * m[9]) - m[1] * (m[4] * m[10] - m[6] * m[8]) + m[2] * (m[4] * m[9] - m[5] * m[8]);
	}

	/** Blockbench / three.js Euler order ZYX: R = Rz * Ry * Rx (degrees). */
	static float[][] rotationMatrix(float[] deg) {
		float[] r = rotationMatrix(deg, new float[9]);
		return new float[][] {{r[0], r[1], r[2]}, {r[3], r[4], r[5]}, {r[6], r[7], r[8]}};
	}

	/** Same, row major into {@code out} (9 floats). */
	static float[] rotationMatrix(float[] deg, float[] out) {
		double a = Math.toRadians(deg[0]), b = Math.toRadians(deg[1]), c = Math.toRadians(deg[2]);
		double ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), cc = Math.cos(c), sc = Math.sin(c);
		out[0] = (float) (cc * cb);
		out[1] = (float) (cc * sb * sa - sc * ca);
		out[2] = (float) (cc * sb * ca + sc * sa);
		out[3] = (float) (sc * cb);
		out[4] = (float) (sc * sb * sa + cc * ca);
		out[5] = (float) (sc * sb * ca - cc * sa);
		out[6] = (float) (-sb);
		out[7] = (float) (cb * sa);
		out[8] = (float) (cb * ca);
		return out;
	}

	private static float[] mul(float[][] m, float[] v) {
		return new float[] {
				m[0][0] * v[0] + m[0][1] * v[1] + m[0][2] * v[2],
				m[1][0] * v[0] + m[1][1] * v[1] + m[1][2] * v[2],
				m[2][0] * v[0] + m[2][1] * v[1] + m[2][2] * v[2]};
	}

	private static float[] transform(float[][] m, float[] p, float[] o) {
		float[] d = {p[0] - o[0], p[1] - o[1], p[2] - o[2]};
		float[] r = mul(m, d);
		return new float[] {r[0] + o[0], r[1] + o[1], r[2] + o[2]};
	}

	/** a * b for 3x4 affine matrices. */
	private static float[] compose(float[] a, float[] b) {
		return compose(a, b, new float[12]);
	}

	/** a * b for 3x4 affine matrices, into {@code r} (neither operand). */
	private static float[] compose(float[] a, float[] b, float[] r) {
		for (int i = 0; i < 3; i++) {
			for (int j = 0; j < 4; j++) {
				float v = a[i * 4] * b[j] + a[i * 4 + 1] * b[4 + j] + a[i * 4 + 2] * b[8 + j];
				if (j == 3) {
					v += a[i * 4 + 3];
				}
				r[i * 4 + j] = v;
			}
		}
		return r;
	}

	private static float[] vec(JsonObject o, String key, float def) {
		if (!o.has(key)) {
			return new float[] {def, def, def};
		}
		JsonArray a = o.getAsJsonArray(key);
		return new float[] {a.get(0).getAsFloat(), a.get(1).getAsFloat(), a.get(2).getAsFloat()};
	}
}
