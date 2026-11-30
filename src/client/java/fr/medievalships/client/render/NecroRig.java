package fr.medievalships.client.render;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.core.NecroTypes;

/**
 * What moves, glows and emits in a necromantic decoration's model (1.36.0), found once per loaded model from its bone
 * names (the contract of {@code tools/necro/}): the bones {@code float_<n>} (hover and turn slowly about the vertical),
 * {@code spin_<n>} (turn slowly about the vertical) and {@code pulse_<n>} (their {@code glow*} cubes pulse in brightness),
 * each about its own pivot and with the animated bones it hangs from; the {@code detail} bones (hidden far away); the empty
 * bones {@code fx_<rise|smoke|drip|spore|soul>_<n>} whose pivot is an emission point of the client's particles; the bones
 * {@code only_<variant>_<name>} of one variant only, hidden for the three others ({@link #hiddenFor}: in the baked static
 * part too, whose cells of a hidden bone are simply skipped, so the model is still loaded and baked once). The four
 * variants of a decoration share one model, hence one rig. A model without any of them is simply drawn still.
 */
public final class NecroRig {
	private static final Map<BbModel, NecroRig> CACHE = Collections.synchronizedMap(new WeakHashMap<>());

	/** How an animated bone moves. */
	public enum Kind {
		FLOAT, SPIN, PULSE
	}

	/** The kinds of particle points of the contract ({@code fx_rise_*}...). */
	public enum Fx {
		RISE("fx_rise"), SMOKE("fx_smoke"), DRIP("fx_drip"), SPORE("fx_spore"), SOUL("fx_soul");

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
		/** Does this point emit for a decoration of that variant? */
		public boolean emitsFor(NecroTypes.Variant v) {
			return only == null || only == v;
		}
	}

	/** An animated bone: its bone, its way of moving, its number (its phase offset), its pivot, the animated bones round it. */
	public static final class Part {
		public final BbModel.Bone bone;
		public final Kind kind;
		public final int number;
		public final float px, py, pz;
		/** The animated bones it hangs from (outermost first), whose motion carries it. */
		int[] ancestors = new int[0];
		/** The animated bones under it, drawn in their own pass (hidden in its own). */
		int[] descendants = new int[0];
		/** The pulsing bone whose brightness its glowing cubes take: itself, or the nearest pulsing bone above it, or -1. */
		int pulse = -1;

		Part(BbModel.Bone bone, Kind kind, int number) {
			this.bone = bone;
			this.kind = kind;
			this.number = number;
			double[] o = bone.originBlocks();
			px = (float) o[0];
			py = (float) o[1];
			pz = (float) o[2];
		}
	}

	public final List<Part> parts = new ArrayList<>();
	/** The animated bones no other animated bone carries: hidden in the static pass (their subtrees with them). */
	public final List<BbModel.Bone> roots = new ArrayList<>();
	public final List<BbModel.Bone> details = new ArrayList<>();
	public final List<Point> points = new ArrayList<>();
	/** Per variant, the {@code only_<other variant>_*} bones to hide (empty lists for a model without any). */
	private final Map<NecroTypes.Variant, List<BbModel.Bone>> hidden = new java.util.EnumMap<>(NecroTypes.Variant.class);
	private boolean floats;

	private NecroRig() {
	}

	/** The rig of a model (computed at its first use, forgotten with the model when the resources reload). */
	public static NecroRig of(BbModel model) {
		return CACHE.computeIfAbsent(model, NecroRig::build);
	}

	/** Does the model have animated bones? */
	public boolean animated() {
		return !parts.isEmpty();
	}

	/** The bones a decoration of this variant does not show (the other variants' {@code only_*} bones); empty: none. */
	public List<BbModel.Bone> hiddenFor(NecroTypes.Variant v) {
		return v == null ? List.of() : hidden.getOrDefault(v, List.of());
	}

	/** Does any bone hover (the culling box then grows by the hover's height)? */
	public boolean floats() {
		return floats;
	}

	/** The kind of an animated bone's name ({@code float_*}, {@code spin_*}, {@code pulse_*}), or null. */
	public static Kind kindOf(String name) {
		if (name.startsWith("float_")) {
			return Kind.FLOAT;
		}
		if (name.startsWith("spin_")) {
			return Kind.SPIN;
		}
		if (name.startsWith("pulse_")) {
			return Kind.PULSE;
		}
		return null;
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
			Kind k = kindOf(n);
			if (k != null) {
				index.put(b, r.parts.size());
				r.parts.add(new Part(b, k, number(n, r.parts.size())));
				r.floats |= k == Kind.FLOAT;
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
			if (n.startsWith("detail")) {
				r.details.add(b);
			}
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
			}
			p.ancestors = up.stream().mapToInt(Integer::intValue).toArray();
			if (up.isEmpty()) {
				r.roots.add(p.bone);
			}
			if (p.kind == Kind.PULSE) {
				p.pulse = i;
			} else {
				for (int k = up.size() - 1; k >= 0; k--) {
					if (r.parts.get(up.get(k)).kind == Kind.PULSE) {
						p.pulse = up.get(k);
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
