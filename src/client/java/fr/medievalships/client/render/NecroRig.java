package fr.medievalships.client.render;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.core.NecroAnimation;
import fr.medievalships.core.NecroTypes;

/**
 * What moves, glows and emits in a necromantic (or, 1.37.0, jungle) decoration's model, found once per loaded model from
 * its bone names (the contract of {@code tools/necro/} and {@code tools/jungle/}, {@link NecroAnimation.Motion}): the
 * bones {@code float_<n>} (hover and turn slowly about the vertical), {@code spin_<n>} (turn slowly about the vertical),
 * {@code pulse_<n>} (their {@code glow*} cubes pulse in brightness) and, 1.37.0, {@code sway_<n>} (a pendulum about its
 * pivot), {@code wave_<n>} / {@code wavez_<n>} (cloth waving about the X / Z axis), {@code flicker_<n>} (a flame stretching,
 * its glowing cubes flickering) and {@code bob_<n>} (bobbing up and down), each about its own pivot and with the animated
 * bones it hangs from; the frame-by-frame groups {@code flip_<name>_f<k>} (one frame shown at a time, {@link Flip}); the
 * {@code detail} bones (hidden far away); the empty bones {@code fx_<kind>_<n>} whose pivot is an emission point of the
 * client's particles ({@link Fx}); the bones {@code only_<variant>_<name>} of one variant only, hidden for the three others
 * ({@link #hiddenFor}: in the baked static part too, whose cells of a hidden bone are simply skipped, so the model is still
 * loaded and baked once; a jungle decoration has no variant: nothing hidden). The four variants of a decoration share one
 * model, hence one rig. A model without any of them is simply drawn still. 1.40.0: the battlefield's {@code fx_spark}
 * points (a forge's sparks), the named empty bones of the siege engines' events ({@link #marks}: {@code fx_impact_<n>},
 * where a projectile falls), the animated bones that a keyframe animation of the model carries ({@link Part#keyframed}) and
 * the triggered animations' extra reach ({@link #reach}).
 */
public final class NecroRig {
	private static final Map<BbModel, NecroRig> CACHE = Collections.synchronizedMap(new WeakHashMap<>());

	/**
	 * The kinds of particle points of the contract ({@code fx_rise_*}...; 1.37.0: mist, bubble, flame, leaf, insect, glint;
	 * 1.39.0, the battlefield: embers rising, thick black smoke, light steam, a burnt cart's light smoke; 1.40.0: a forge's
	 * sparks). A name is matched whole or followed by {@code _}: {@code fx_blacksmoke_1} is black smoke, never
	 * {@code fx_smoke}.
	 */
	public enum Fx {
		RISE("fx_rise"), SMOKE("fx_smoke"), DRIP("fx_drip"), SPORE("fx_spore"), SOUL("fx_soul"),
		MIST("fx_mist"), BUBBLE("fx_bubble"), FLAME("fx_flame"), LEAF("fx_leaf"), INSECT("fx_insect"), GLINT("fx_glint"),
		EMBER("fx_ember"), BLACKSMOKE("fx_blacksmoke"), STEAM("fx_steam"), CARTSMOKE("fx_cartsmoke"), SPARK("fx_spark");

		public final String prefix;

		Fx(String prefix) {
			this.prefix = prefix;
		}
	}

	/**
	 * A particle point: its kind, its position (model-local blocks, facing south) and the variant it belongs to (inside an
	 * {@code only_<variant>_*} bone), or null for every variant.
	 */
	public record Point(Fx kind, double x, double y, double z, NecroTypes.Variant only) {
		/** Does this point emit for a decoration of that variant (null: a jungle decoration, every point)? */
		public boolean emitsFor(NecroTypes.Variant v) {
			return only == null || only == v;
		}
	}

	/** An animated bone: its bone, its way of moving, its number (its phase offset), its pivot, the animated bones round it. */
	public static final class Part {
		public final BbModel.Bone bone;
		public final NecroAnimation.Motion kind;
		public final int number;
		public final float px, py, pz;
		/** The animated bones it hangs from (outermost first), whose motion carries it. */
		int[] ancestors = new int[0];
		/** The animated bones under it, drawn in their own pass (hidden in its own). */
		int[] descendants = new int[0];
		/**
		 * The glowing bone whose brightness its glowing cubes take: itself, or the nearest pulsing or flickering bone above
		 * it, or -1.
		 */
		int glow = -1;
		/** The frame-by-frame group and frame it lies in ({@code flip_<name>_f<k>} above it), or -1: drawn only on that frame. */
		int flip = -1, frame = -1;
		/**
		 * 1.40.0: does a keyframe animation of the model move one of the bones above it? While one plays, its parents' pose is
		 * then applied before its own motion ({@code BbModel.parentDelta}).
		 */
		public boolean keyframed;

		Part(BbModel.Bone bone, NecroAnimation.Motion kind, int number) {
			this.bone = bone;
			this.kind = kind;
			this.number = number;
			double[] o = bone.originBlocks();
			px = (float) o[0];
			py = (float) o[1];
			pz = (float) o[2];
		}
	}

	/**
	 * A frame-by-frame group ({@code flip_<name>_f0} ... {@code f<n-1>}, 1.37.0): its frames by number (null where one is
	 * missing); one shown at a time ({@link NecroAnimation#flipFrame}), frame 0 far away or still, the others hidden in every
	 * pass. Its number gives it its own phase.
	 */
	public static final class Flip {
		public final String name;
		public final BbModel.Bone[] frames;
		public final int number;

		Flip(String name, BbModel.Bone[] frames, int number) {
			this.name = name;
			this.frames = frames;
			this.number = number;
		}
	}

	public final List<Part> parts = new ArrayList<>();
	/** The animated bones no other animated bone carries: hidden in the static pass (their subtrees with them). */
	public final List<BbModel.Bone> roots = new ArrayList<>();
	public final List<BbModel.Bone> details = new ArrayList<>();
	public final List<Point> points = new ArrayList<>();
	/** The frame-by-frame groups (1.37.0). */
	public final List<Flip> flips = new ArrayList<>();
	/**
	 * 1.40.0: the empty bones {@code fx_<name>} that are no particle point ({@code fx_impact_0}...: where a siege engine's
	 * projectile falls, the events' points), by name, at their pivot (model-local blocks, facing south).
	 */
	public final Map<String, double[]> marks = new LinkedHashMap<>();
	/** 1.40.0: any part that a keyframe animation carries ({@link Part#keyframed})? */
	public boolean keyframedParts;
	/** 1.40.0: a pose for the keyframed parts' parents, reused between frames (render thread only). */
	private BbModel.Pose animPose;
	/** Per variant, the {@code only_<other variant>_*} bones to hide (empty lists for a model without any). */
	private final Map<NecroTypes.Variant, List<BbModel.Bone>> hidden = new java.util.EnumMap<>(NecroTypes.Variant.class);
	private boolean floats;
	private double margin;

	private NecroRig() {
	}

	/** The rig of a model (computed at its first use, forgotten with the model when the resources reload). */
	public static NecroRig of(BbModel model) {
		return CACHE.computeIfAbsent(model, NecroRig::build);
	}

	/** Does the model move at all (animated bones or frame-by-frame groups)? */
	public boolean animated() {
		return !parts.isEmpty() || !flips.isEmpty();
	}

	/** The bones a decoration of this variant does not show (the other variants' {@code only_*} bones); empty: none. */
	public List<BbModel.Bone> hiddenFor(NecroTypes.Variant v) {
		return v == null ? List.of() : hidden.getOrDefault(v, List.of());
	}

	/** Does any bone hover (the culling box then grows by the hover's height)? */
	public boolean floats() {
		return floats;
	}

	/**
	 * How far the animated bones may leave the extent sideways and up (blocks, 1.37.0): the hover's height, plus a margin for
	 * the swinging, waving, flickering and bobbing bones; the view culling box grows by it.
	 */
	public double margin() {
		return margin;
	}

	/**
	 * 1.40.0: how far a triggered animation may carry the model out of its extent (model-local blocks, facing south:
	 * {x0, y0, z0, x1, y1, z1} added to the extent's own; all 0 and negative ones growing it): a projectile animation (one
	 * that moves a bone {@code projectile*} or {@code carreau*}, or whose model has {@code fx_impact_*} marks) reaches its
	 * marks and up to {@value #PROJECTILE_REACH} blocks ahead and {@value #PROJECTILE_RISE} up; any other one 1.5 blocks all
	 * round (an arm raised, a gangway lowered).
	 */
	public double[] reach(BbModel model, String animation) {
		BbModel.Animation a = model.animations.get(animation);
		if (a == null) {
			return new double[6];
		}
		double[] r = {-1.5, -0.5, -1.5, 1.5, 1.5, 1.5};
		if (!marks.isEmpty() || a.animatesAny("projectile", "carreau")) {
			r[5] = PROJECTILE_REACH;
			r[4] = PROJECTILE_RISE;
			for (double[] m : marks.values()) {
				r[0] = Math.min(r[0], m[0] - 2);
				r[3] = Math.max(r[3], m[0] + 2);
				r[5] = Math.max(r[5], m[2] + 2);
				r[2] = Math.min(r[2], m[2] - 2);
			}
		}
		return r;
	}

	/** How far ahead (+z) and up a projectile animation may draw its projectile (blocks), at least. */
	public static final double PROJECTILE_REACH = 18, PROJECTILE_RISE = 8;

	/** 1.40.0: the pose of the keyframed parts' parents (render thread only), reset. */
	public BbModel.Pose animPose(BbModel model) {
		if (animPose == null || animPose.bones() != model.bones.size()) {
			animPose = model.newPose();
		} else {
			animPose.reset();
		}
		return animPose;
	}

	/** The kind of an animated bone's name ({@code float_*}, {@code sway_*}...), or null. */
	public static NecroAnimation.Motion kindOf(String name) {
		return NecroAnimation.motionOf(name);
	}

	/** The kind of a particle point's name ({@code fx_rise_1}...), or null. */
	public static Fx fxOf(String name) {
		for (Fx f : Fx.values()) {
			if (name.equals(f.prefix) || name.startsWith(f.prefix + "_")) {
				return f;
			}
		}
		return null;
	}

	/** The number at the end of a bone's name ({@code float_3} -> 3), else {@code fallback}. */
	static int number(String name, int fallback) {
		int i = name.length();
		while (i > 0 && Character.isDigit(name.charAt(i - 1))) {
			i--;
		}
		if (i == name.length() || name.length() - i > 6) {
			return fallback;
		}
		return Integer.parseInt(name.substring(i));
	}

	private static NecroRig build(BbModel m) {
		NecroRig r = new NecroRig();
		Map<BbModel.Bone, Integer> index = new HashMap<>();
		Map<String, Map<Integer, BbModel.Bone>> flipFrames = new LinkedHashMap<>();
		for (NecroTypes.Variant v : NecroTypes.Variant.values()) {
			r.hidden.put(v, new ArrayList<>());
		}
		for (BbModel.Bone b : m.bones) {
			String n = b.name;
			NecroTypes.Variant only = NecroTypes.onlyVariant(n);
			if (only != null) {
				for (NecroTypes.Variant v : NecroTypes.Variant.values()) {
					if (v != only) {
						r.hidden.get(v).add(b);
					}
				}
			}
			int frame = NecroAnimation.flipIndex(n);
			if (frame >= 0) {
				flipFrames.computeIfAbsent(NecroAnimation.flipGroup(n), k -> new HashMap<>()).put(frame, b);
				continue;
			}
			NecroAnimation.Motion k = kindOf(n);
			if (k != null) {
				index.put(b, r.parts.size());
				r.parts.add(new Part(b, k, number(n, r.parts.size())));
				r.floats |= k == NecroAnimation.Motion.FLOAT;
				if (k == NecroAnimation.Motion.FLOAT) {
					r.margin = Math.max(r.margin, NecroAnimation.FLOAT_AMPLITUDE);
				} else if (k != NecroAnimation.Motion.SPIN && k != NecroAnimation.Motion.PULSE) {
					r.margin = Math.max(r.margin, NecroAnimation.MOTION_MARGIN);
				}
				continue;
			}
			Fx f = fxOf(n);
			if (f != null) {
				double[] o = b.originBlocks();
				NecroTypes.Variant belongs = null;
				for (BbModel.Bone a = b; a != null && belongs == null; a = a.parent()) {
					belongs = NecroTypes.onlyVariant(a.name);
				}
				r.points.add(new Point(f, o[0], o[1], o[2], belongs));
				continue;
			}
			if (n.startsWith("fx_")) {
				// 1.40.0: a named mark (fx_impact_0: where a projectile falls), the first of a name kept
				r.marks.putIfAbsent(n, b.originBlocks());
				continue;
			}
			if (n.startsWith("detail")) {
				r.details.add(b);
			}
		}
		// the frame-by-frame groups, their frames by number
		Map<BbModel.Bone, int[]> frameOf = new HashMap<>();
		for (Map.Entry<String, Map<Integer, BbModel.Bone>> e : flipFrames.entrySet()) {
			int count = 0;
			for (int k : e.getValue().keySet()) {
				count = Math.max(count, k + 1);
			}
			BbModel.Bone[] frames = new BbModel.Bone[count];
			for (Map.Entry<Integer, BbModel.Bone> f : e.getValue().entrySet()) {
				frames[f.getKey()] = f.getValue();
				frameOf.put(f.getValue(), new int[] {r.flips.size(), f.getKey()});
			}
			r.flips.add(new Flip(e.getKey(), frames, r.flips.size() + 1));
		}
		List<List<Integer>> below = new ArrayList<>();
		for (int i = 0; i < r.parts.size(); i++) {
			below.add(new ArrayList<>());
		}
		for (int i = 0; i < r.parts.size(); i++) {
			Part p = r.parts.get(i);
			List<Integer> up = new ArrayList<>();
			for (BbModel.Bone a = p.bone.parent(); a != null; a = a.parent()) {
				Integer j = index.get(a);
				if (j != null) {
					up.add(0, j);
					below.get(j).add(i);
				}
				int[] fr = frameOf.get(a);
				if (fr != null && p.flip < 0) {
					p.flip = fr[0];
					p.frame = fr[1];
				}
			}
			p.ancestors = up.stream().mapToInt(Integer::intValue).toArray();
			// 1.40.0: carried by a keyframe animation (a parent moved by one: its own keyframes are applied by the pose)
			for (BbModel.Bone a = p.bone.parent(); a != null && !p.keyframed; a = a.parent()) {
				p.keyframed = a.isAnimated();
			}
			r.keyframedParts |= p.keyframed;
			if (up.isEmpty()) {
				r.roots.add(p.bone);
			}
			if (p.kind.glows()) {
				p.glow = i;
			} else {
				for (int k = up.size() - 1; k >= 0; k--) {
					if (r.parts.get(up.get(k)).kind.glows()) {
						p.glow = up.get(k);
						break;
					}
				}
			}
		}
		for (int i = 0; i < r.parts.size(); i++) {
			r.parts.get(i).descendants = below.get(i).stream().mapToInt(Integer::intValue).toArray();
		}
		return r;
	}
}
