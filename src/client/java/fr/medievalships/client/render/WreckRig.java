package fr.medievalships.client.render;

import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.core.WreckTypes;

/**
 * What a wreck's model shows for each variant, what moves and where its particles start (1.38.0), found once per wreck
 * model from its bone names: the bones of the decorations' animation contract ({@link NecroRig}: {@code sway_*},
 * {@code wave_*}, {@code wavez_*}, {@code flicker_*}, {@code pulse_*}, {@code bob_*}, {@code flip_*}, the {@code detail}
 * bones, the empty {@code fx_<kind>_<n>} bones), the {@code only_<variant>_*} bones of one variant or group of variants
 * ({@link WreckTypes#shownFor}: hidden for the others, in the baked static part too), and the ship's own rigging
 * ({@code ropes}), left out far away like the details. The seven variants of a ship share the model, hence the rig.
 */
public final class WreckRig {
	/** A particle point of a wreck: its kind, its model-local position (blocks, before the pose), the variant key it belongs to (or null). */
	public record Point(NecroRig.Fx kind, double x, double y, double z, String only) {
		public boolean emitsFor(WreckTypes.Variant v) {
			return only == null || WreckTypes.shownFor("only_" + only, v);
		}
	}

	/** The decorations' rig of the model (animated bones, details, frame-by-frame groups). */
	public final NecroRig rig;
	/** The particle points, with the variant each belongs to. */
	public final List<Point> points = new ArrayList<>();
	/** The ship's rigging and the details: hidden beyond the detail distance. */
	public final List<BbModel.Bone> far = new ArrayList<>();
	/** Per animated part (index of {@link NecroRig#parts}), the textures it has faces of. */
	public final List<int[]> partTextures = new ArrayList<>();
	private final Map<WreckTypes.Variant, List<BbModel.Bone>> hidden = new EnumMap<>(WreckTypes.Variant.class);

	private WreckRig(BbModel model) {
		rig = NecroRig.of(model);
		for (WreckTypes.Variant v : WreckTypes.Variant.values()) {
			hidden.put(v, new ArrayList<>());
		}
		for (BbModel.Bone b : model.bones) {
			if (WreckTypes.onlyKey(b.name) != null) {
				for (WreckTypes.Variant v : WreckTypes.Variant.values()) {
					if (!WreckTypes.shownFor(b.name, v)) {
						hidden.get(v).add(b);
					}
				}
			}
			NecroRig.Fx fx = NecroRig.fxOf(b.name);
			if (fx != null) {
				String only = null;
				for (BbModel.Bone a = b; a != null && only == null; a = a.parent()) {
					only = WreckTypes.onlyKey(a.name);
				}
				double[] o = b.originBlocks();
				points.add(new Point(fx, o[0], o[1], o[2], only));
			}
			if (b.name.equals("ropes") || b.name.startsWith("detail")) {
				far.add(b);
			}
		}
		// which textures each animated part draws (a part drawn once per texture it uses, not once per texture of the model)
		BbModel.Pose pose = model.newPose();
		for (NecroRig.Part p : rig.parts) {
			List<Integer> used = new ArrayList<>();
			for (int t = 0; t < model.textureCount(); t++) {
				int[] n = {0};
				model.renderPart(pose, p.bone, t, (q, uv, nn, glow) -> n[0]++);
				if (n[0] > 0) {
					used.add(t);
				}
			}
			partTextures.add(used.stream().mapToInt(Integer::intValue).toArray());
		}
	}

	static WreckRig of(BbModel model) {
		return new WreckRig(model);
	}

	/** The bones a wreck of this variant does not show (the other variants' {@code only_*} bones). */
	public List<BbModel.Bone> hiddenFor(WreckTypes.Variant v) {
		return hidden.getOrDefault(v, List.of());
	}
}
