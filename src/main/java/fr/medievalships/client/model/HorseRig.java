package fr.medievalships.client.model;

import java.util.ArrayList;
import java.util.List;

import fr.medievalships.core.caravan.HorseGait;

/**
 * The caravan's horse, ready to draw (1.42.0): a horse model (the external horse mod's, read by {@link BedrockGeo}, or the
 * mod's own) with what the renderer needs on top of it, all measured on the model itself so that any horse with the usual
 * bone names works:
 *
 * <ul>
 * <li>the {@link #placement() placement}: the turn about Y that makes the horse face +Z (the caravan's forward; measured
 * from its head), its scale, and the height that puts its hooves on the ground;</li>
 * <li>{@link #pose} applies the gait's animations ({@link HorseGait}) and hides the saddle and the wings ({@code Saddle*},
 * {@code Wings*}); the reactions to the driver's steps are mixed into the neck and the head only (the subtree of
 * {@code Neck}), or drawn here when the model lacks them ({@link HorseGait#RAISE}, {@link HorseGait#TOSS});</li>
 * <li>the {@link #hoofPositions hooves} where they are in a pose (each hoof's contact with the ground is heard,
 * {@link HoofContacts});</li>
 * <li>the {@link #bit bit}, where the reins end (both sides of the mouth), following the animated head;</li>
 * <li>the armours ({@link #attach}): each top-level group of an armour model named like a bone of the horse is written like
 * that bone's cubes in the horse's Bedrock file (its frame as written, before the rest rotations) and gets the bone's whole
 * chain, at rest and animated ({@link BbModel#restTransform}, {@link BbModel#boneDelta}); mirrored in x on a horse read
 * from a Bedrock file (the contract of {@code docs/CARAVANES_CHEVAUX.md}).</li>
 * </ul>
 */
public final class HorseRig {
	/** Bones never drawn: the external horse's saddle and wings. */
	public static final List<String> HIDDEN_PREFIXES = List.of("Saddle", "Wings");
	/** Bones looked for, in order, to find the head (the way the horse faces) and the bit. */
	static final List<String> HEAD_BONES = List.of("Head", "Skull", "head", "tete", "Tete");
	static final List<String> BIT_BONES = List.of("Mouth", "Nose", "DownLip", "Muzzle", "Skull", "Head", "head", "tete");
	/** Bones looked for, in order, as the root of the neck (the reactions move its subtree only). */
	static final List<String> NECK_BONES = List.of("Neck", "neck", "Encolure", "encolure", "NeckJoint1");
	/** The tail's root (the reactions move it with the neck) and the left foreleg's (pawing the ground). */
	static final List<String> TAIL_BONES = List.of("Tail", "tail", "Queue", "queue");
	static final List<String> PAW_BONES = List.of("FrontLeft", "FrontLeftLeg", "AnterieurGauche");
	/** The most the procedural reactions bend the head on the neck, over the gait (degrees). */
	static final float HEAD_FLEX = 5f;

	public final BbModel model;
	/** Local blocks of the model -> the horse's frame (+Z forward, hooves at y 0): turn, scale and height (3x4). */
	private final float[] placement;
	private final double facingDegrees;
	private final double scale;
	/** Extent of the placed horse at rest: minX, minY, minZ, maxX, maxY, maxZ. */
	private final double[] bounds;
	private final BbModel.Bone bitBone;
	/** The bit's centre at rest (model local blocks) and half the width of the mouth. */
	private final double[] bitRest;
	private final double bitHalfWidth;
	private final BbModel.Bone[] hidden;
	/** Read from a Bedrock file (x mirrored): the armours are mirrored too. */
	private final boolean bedrock;
	/**
	 * The neck with the head and the ears, and the tail (the reactions' mask: in harness they never take the body nor the
	 * legs); the same with the left foreleg (pawing at rest); the neck's and the head's bones (the procedural reactions).
	 */
	private final boolean[] neckMask, pawMask;
	private final BbModel.Bone neckBone, headBone;
	/** The hooves found ({@link #HOOF_BONES}) and their centres at rest (model local blocks). */
	private final List<BbModel.Bone> hooves = new ArrayList<>();
	private final List<double[]> hoofRest = new ArrayList<>();
	// ---- 1.49.4 (équipe C): each leg's top bone, the axis of its swing and which way is forward (ArmorCloth: the pans
	// by the legs open for them); found once, read each frame without an allocation
	/** The legs looked for: forelegs left and right, hind legs left and right (top bone, then its hoof). */
	static final String[][] LEGS_1494 = {{"FrontLeft", "HoofFrontLeft"}, {"FrontRight", "HoofFrontRight"}, {"BackLeft", "HoofBackLeft"},
			{"BackRight", "HooftBackRight", "HoofBackRight"}};
	private final int[] legBone1494 = {-1, -1, -1, -1}, legAxis1494 = new int[4];
	private final float[] legSign1494 = new float[4];

	public HorseRig(BbModel model, double scale) {
		this(model, scale, false);
	}

	/**
	 * @param bedrock the model was read from a Bedrock / GeckoLib file ({@link BedrockGeo}: x mirrored as Blockbench imports
	 *                it): the armours, written in the file's own frame, are mirrored the same way
	 */
	public HorseRig(BbModel model, double scale, boolean bedrock) {
		this.model = model;
		this.bedrock = bedrock;
		this.scale = scale > 0.05 && scale < 20 ? scale : 1.0;
		BbModel.Pose rest = model.newPose();
		List<BbModel.Bone> hide = new ArrayList<>();
		for (BbModel.Bone b : model.bones) {
			for (String p : HIDDEN_PREFIXES) {
				if (b.name.startsWith(p)) {
					hide.add(b);
					rest.hidden[b.index] = true;
				}
			}
		}
		hidden = hide.toArray(new BbModel.Bone[0]);
		double[] all = bounds(model, rest, null);
		// the way it faces: from the middle of the horse to its head, snapped to a quarter turn
		double facing = 0;
		BbModel.Bone head = find(model, HEAD_BONES);
		if (head != null && all != null) {
			double[] hb = bounds(model, rest, head.name);
			if (hb != null) {
				double dx = (hb[0] + hb[3]) / 2 - (all[0] + all[3]) / 2, dz = (hb[2] + hb[5]) / 2 - (all[2] + all[5]) / 2;
				// the yaw (about +Y, counter-clockwise seen from above as in the model frame) that brings (dx, dz) onto +Z
				double ang = Math.toDegrees(Math.atan2(dx, dz));
				facing = Math.round(ang / 90.0) * 90.0;
			}
		}
		facingDegrees = facing;
		// rotation about Y by -facing (brings the head onto +Z), then scale; the hooves on the ground
		double r = Math.toRadians(-facing), c = Math.cos(r), s = Math.sin(r);
		float[] m = {(float) (c * this.scale), 0, (float) (s * this.scale), 0, 0, (float) this.scale, 0, 0, (float) (-s * this.scale), 0,
				(float) (c * this.scale), 0};
		double minY = all == null ? 0 : all[1];
		m[7] = (float) (-minY * this.scale);
		placement = m;
		bounds = all == null ? new double[] {-0.5, 0, -1, 0.5, 2, 1} : transformBounds(m, all);
		BbModel.Bone neck = find(model, NECK_BONES);
		neckBone = neck != null ? neck : head != null ? head.parent() : null;
		headBone = head;
		boolean[] mask = neckBone != null ? model.subtreeMask(neckBone.name) : head != null ? model.subtreeMask(head.name) : null;
		neckMask = mask != null ? mask : new boolean[model.bones.size()];
		BbModel.Bone tail = find(model, TAIL_BONES);
		if (tail != null) {
			or(neckMask, model.subtreeMask(tail.name));
		}
		pawMask = neckMask.clone();
		BbModel.Bone paw = find(model, PAW_BONES);
		if (paw != null) {
			or(pawMask, model.subtreeMask(paw.name));
		}
		for (String h : HOOF_BONES) {
			BbModel.Bone hb = model.bonesByName.get(h);
			double[] hc = hb == null ? null : centre(model, rest, h);
			if (hc != null) {
				hooves.add(hb);
				hoofRest.add(hc);
			}
		}
		legs1494(rest);
		BbModel.Bone bit = find(model, BIT_BONES);
		bitBone = bit;
		double[] bb = bit == null ? null : bounds(model, rest, bit.name);
		if (bb != null) {
			bitRest = new double[] {(bb[0] + bb[3]) / 2, (bb[1] + bb[4]) / 2, (bb[2] + bb[5]) / 2};
			bitHalfWidth = Math.max(0.08, Math.min(0.4, Math.max(bb[3] - bb[0], bb[5] - bb[2]) / 4));
		} else {
			// no head bone: in front of the placed horse, at two thirds of its height (back to the model's frame)
			float[] inv = BbModel.inverse(m);
			double[] front = {0, bounds[4] * 0.75, bounds[5] - 0.2};
			bitRest = inv == null ? front : apply(inv, front);
			bitHalfWidth = 0.15;
		}
	}

	/**
	 * 1.49.4 (équipe C): for each leg, the axis (x or z of its top bone's rotation) that swings its hoof forward or back the
	 * most in the horse's frame, and the sign that brings it forward; a leg whose bones are missing, or whose hoof does not
	 * follow its top bone, swings nothing.
	 */
	private void legs1494(BbModel.Pose rest) {
		for (int i = 0; i < LEGS_1494.length; i++) {
			BbModel.Bone top = model.bonesByName.get(LEGS_1494[i][0]);
			BbModel.Bone hoof = null;
			for (int k = 1; k < LEGS_1494[i].length && hoof == null; k++) {
				hoof = model.bonesByName.get(LEGS_1494[i][k]);
			}
			double[] at = hoof == null ? null : centre(model, rest, hoof.name);
			if (top == null || at == null || !top.animated) {
				continue;
			}
			double best = 0;
			for (int axis = 0; axis < 3; axis += 2) {
				BbModel.Pose p = model.newPose();
				p.rot[top.index][axis] = 10f;
				double dz = apply(boneTransform(p, hoof), at)[2] - apply(placement, at)[2];
				if (Math.abs(dz) > Math.abs(best)) {
					best = dz;
					legAxis1494[i] = axis;
				}
			}
			if (Math.abs(best) > 1e-3) {
				legBone1494[i] = top.index;
				legSign1494[i] = best > 0 ? 1f : -1f;
			}
		}
	}

	/** 1.49.4 (équipe C): how far a leg swings forward in a pose (degrees of its top bone's swing; 0 at rest or unknown). */
	public float legSwing1494(BbModel.Pose pose, int leg) {
		if (leg < 0 || leg >= legBone1494.length || legBone1494[leg] < 0) {
			return 0f;
		}
		return legSign1494[leg] * pose.rot[legBone1494[leg]][legAxis1494[leg]];
	}

	/** The first bone of the model with one of these names, or null. */
	static BbModel.Bone find(BbModel model, List<String> names) {
		for (String n : names) {
			BbModel.Bone b = model.bonesByName.get(n);
			if (b != null) {
				return b;
			}
		}
		return null;
	}

	/** The rest extent (model local blocks) of a bone's subtree (null name: the whole model), or null when it draws nothing. */
	static double[] bounds(BbModel model, BbModel.Pose pose, String bone) {
		double[] b = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
		BbModel.QuadSink sink = (p, uv, n, glow) -> {
			for (int k = 0; k < 4; k++) {
				for (int a = 0; a < 3; a++) {
					b[a] = Math.min(b[a], p[k * 3 + a]);
					b[a + 3] = Math.max(b[a + 3], p[k * 3 + a]);
				}
			}
		};
		if (bone == null) {
			model.render(pose, sink);
		} else {
			model.renderSubtree(pose, bone, sink);
		}
		return b[0] > b[3] ? null : b;
	}

	/** The centre of the rest extent of a bone's subtree, or null. */
	static double[] centre(BbModel model, BbModel.Pose pose, String bone) {
		double[] b = bounds(model, pose, bone);
		return b == null ? null : new double[] {(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, (b[2] + b[5]) / 2};
	}

	static double[] apply(float[] m, double[] p) {
		return new double[] {m[0] * p[0] + m[1] * p[1] + m[2] * p[2] + m[3], m[4] * p[0] + m[5] * p[1] + m[6] * p[2] + m[7],
				m[8] * p[0] + m[9] * p[1] + m[10] * p[2] + m[11]};
	}

	private static double[] transformBounds(float[] m, double[] b) {
		double[] out = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
		for (int i = 0; i < 8; i++) {
			double[] p = apply(m, new double[] {(i & 1) == 0 ? b[0] : b[3], (i & 2) == 0 ? b[1] : b[4], (i & 4) == 0 ? b[2] : b[5]});
			for (int a = 0; a < 3; a++) {
				out[a] = Math.min(out[a], p[a]);
				out[a + 3] = Math.max(out[a + 3], p[a]);
			}
		}
		return out;
	}

	/** Local blocks of the model to the horse's frame (+Z forward, hooves on the ground), 3x4. */
	public float[] placement() {
		return placement;
	}

	/** The turn (degrees) found to make the model face +Z (0 for a horse modelled facing +Z, -90 / 90 / 180 otherwise). */
	public double facingDegrees() {
		return facingDegrees;
	}

	public double scale() {
		return scale;
	}

	/** Extent of the horse at rest in its frame: minX, minY, minZ, maxX, maxY, maxZ. */
	public double[] bounds() {
		return bounds.clone();
	}

	/** Its length nose to tail (blocks). */
	public double length() {
		return bounds[5] - bounds[2];
	}

	/**
	 * Resets a pose and applies the animations (the gait's layers, each mixed its way: {@link HorseGait.Layer#mix}), the
	 * saddle and the wings hidden.
	 */
	public void pose(BbModel.Pose pose, List<HorseGait.Layer> layers) {
		pose.reset();
		if (layers != null) {
			for (HorseGait.Layer l : layers) {
				if (l.mix() == HorseGait.MIX_ADD) {
					model.apply(pose, l.animation(), l.time(), l.weight());
				} else if (HorseGait.RAISE.equals(l.animation()) || HorseGait.TOSS.equals(l.animation())) {
					procedural(pose, l);
				} else if (HorseGait.EARS.equals(l.animation())) {
					ears(pose, l); // 1.44.0
				} else if (isCare(l.animation())) {
					care(pose, l); // 1.46.0
				} else if (PULL.equals(l.animation())) {
					pull(pose, l); // 1.46.0
				} else if (HorseGait.GRAZE_P.equals(l.animation())) {
					graze149(pose, l); // 1.49.0 (équipe B): grazing at the camp
				} else {
					boolean[] m = l.mix() == HorseGait.MIX_NECK ? neckMask : l.mix() == HorseGait.MIX_PAW ? pawMask : null;
					model.blend(pose, l.animation(), l.time(), l.weight(), m);
				}
			}
		}
		for (BbModel.Bone b : hidden) {
			model.hide(pose, b);
		}
	}

	/**
	 * The reactions a model without their animations still shows: the head raised (the neck up, the nose kept in) or tossed
	 * (up, then down, in 0.9 s). The neck's pitch is its rotation about z, positive head down as Blockbench writes the mod's
	 * horse; mirrored on a horse read from a Bedrock file.
	 */
	private void procedural(BbModel.Pose pose, HorseGait.Layer l) {
		float sign = bedrock ? -1f : 1f, w = l.weight(), t = l.time();
		float neck, head;
		if (HorseGait.RAISE.equals(l.animation())) {
			neck = -14f;
			head = HEAD_FLEX;
		} else {
			float s = t < 0.45f ? -(float) Math.sin(Math.PI * t / 0.45f) : 0.5f * (float) Math.sin(Math.PI * Math.min(1f, (t - 0.45f) / 0.45f));
			neck = 16f * s;
			head = HEAD_FLEX * s;
		}
		model.addRotation(pose, neckBone, 0, 0, sign * neck * w);
		if (headBone != null && headBone != neckBone) {
			model.addRotation(pose, headBone, 0, 0, sign * head * w);
		}
	}

	// ---- 1.46.0: pulling up a marked slope
	/**
	 * The horse pulling up a marked climb (a layer {@code ~pull}, mixed as {@link HorseGait#MIX_NECK}): its weight is how
	 * hard (0..1: the neck stretched forward and low, the nose out), its time the tilt of its body with the slope (degrees,
	 * positive: nose up, at most 6).
	 */
	public static final String PULL = "~pull";
	/** How far the pull lowers the neck and brings the nose out (degrees). */
	static final float PULL_NECK = 13f, PULL_HEAD = -8f;
	/** The body's bones looked for (its tilt with the slope), in order. */
	static final List<String> BODY_BONES = List.of("Body", "body", "Corps", "corps", "Torso", "torso");
	private BbModel.Bone bodyBone;
	private boolean bodyLooked;

	private void pull(BbModel.Pose pose, HorseGait.Layer l) {
		float sign = bedrock ? -1f : 1f, w = Math.max(0f, Math.min(1f, l.weight()));
		if (w > 0 && neckBone != null) {
			model.addRotation(pose, neckBone, 0, 0, sign * PULL_NECK * w);
			if (headBone != null && headBone != neckBone) {
				model.addRotation(pose, headBone, 0, 0, sign * PULL_HEAD * w);
			}
		}
		if (!bodyLooked) {
			bodyLooked = true;
			bodyBone = find(model, BODY_BONES);
		}
		float tilt = Float.isFinite(l.time()) ? Math.max(-6f, Math.min(6f, l.time())) : 0f;
		if (bodyBone != null && tilt != 0f && bodyBone != neckBone && bodyBone != headBone) {
			model.addRotation(pose, bodyBone, 0, 0, -sign * tilt);
		}
	}

	// ---- 1.44.0: the ears turned back to the driver (team Z2)
	/** The ears' bones looked for, in order (the mod's horse has one bone for both). */
	static final List<String> EAR_BONES = List.of("Ears", "ears", "Ear", "Oreilles", "oreilles", "LeftEar", "EarLeft", "EarL");
	static final List<String> RIGHT_EAR_BONES = List.of("RightEar", "EarRight", "EarR");
	/** How far the ears turn back (degrees) when it listens to its driver. */
	static final float EARS_BACK = 28f;

	/**
	 * 1.44.0: the horse listens to its driver: its ears turn back towards him, flick once, and come forward again
	 * ({@link HorseGait#EARS}, its time and weight). Nothing on a horse without an ears' bone.
	 */
	private void ears(BbModel.Pose pose, HorseGait.Layer l) {
		BbModel.Bone ear = find(model, EAR_BONES);
		if (ear == null) {
			return;
		}
		BbModel.Bone right = find(model, RIGHT_EAR_BONES);
		float t = l.time(), w = l.weight();
		// back in a quarter of a second, a little flick at 0.7 s, held, then forward again (the layer's own fade)
		float back = (float) Math.min(1, t / 0.25) - 0.35f * (float) Math.max(0, Math.sin(Math.PI * Math.min(1, Math.max(0, (t - 0.6) / 0.25))));
		float a = (bedrock ? 1f : -1f) * EARS_BACK * back * w;
		model.addRotation(pose, ear, 0, 0, a);
		if (right != null && right != ear) {
			model.addRotation(pose, right, 0, 0, a);
		}
	}

	// ---- 1.46.0: the companion horse (team A)
	/** 1.46.0: how far the procedural look turns the neck and the head on it (degrees, each way). */
	static final float LOOK_NECK = 14f, LOOK_HEAD = 5f;
	/** 1.46.0: the ears forward when stroked, pinned back when scared (degrees). */
	static final float EARS_FORWARD = 12f, EARS_PINNED = 26f;

	private static boolean isCare(String a) {
		return HorseGait.EAT_P.equals(a) || HorseGait.PET_P.equals(a) || HorseGait.SPOOK_P.equals(a) || HorseGait.LOOK.equals(a);
	}

	/**
	 * 1.46.0: what a model without the animations {@code EatingHalfHeight}, {@code Petted}, {@code Spook} still shows, on its
	 * neck, its head and its ears only (in harness): eating, the neck lowered half way (as {@code Sniff}) and the head
	 * chewing; stroked, the ears forward and two nods; scared, the neck up, the nose up, the ears pinned back; and the head
	 * turned towards something ({@link HorseGait#LOOK}, the layer's time being the angle, positive to the horse's left).
	 * The head never bends more than {@link #HEAD_FLEX} on the neck. The pitches mirrored on a horse read from a Bedrock file,
	 * as the other procedural reactions.
	 */
	private void care(BbModel.Pose pose, HorseGait.Layer l) {
		float sign = bedrock ? -1f : 1f, w = l.weight(), t = l.time();
		float neckZ = 0, headZ = 0, earsZ = 0, neckY = 0, headY = 0;
		String a = l.animation();
		if (HorseGait.EAT_P.equals(a)) {
			double u = 2 * Math.PI * t / 1.6;
			neckZ = 24f + 1.5f * (float) Math.sin(u);
			headZ = 2f + 2f * (float) Math.sin(2 * u);
			earsZ = -6f;
		} else if (HorseGait.PET_P.equals(a)) {
			neckZ = 7f * bump(t, 0f, 0.3f, 0.55f) + 6f * bump(t, 0.55f, 0.85f, 1.15f);
			headZ = 3f * bump(t, 0f, 0.3f, 0.55f) + 3f * bump(t, 0.55f, 0.85f, 1.15f);
			earsZ = EARS_FORWARD * Math.min(1f, t / 0.2f);
		} else if (HorseGait.SPOOK_P.equals(a)) {
			float k = Math.min(1f, t / 0.15f);
			neckZ = -13f * k;
			headZ = -4.5f * k;
			earsZ = -EARS_PINNED * Math.min(1f, t / 0.12f);
		} else {
			// t is the angle, positive to the left; both horses turn their nose left with a positive y rotation (measured on
			// the bit's position in the horse's frame: HorseCareAnimTest for the mod's, locally for the external one; unlike
			// the pitch, the yaw is not mirrored)
			float look = Math.max(-90f, Math.min(90f, t));
			neckY = Math.max(-LOOK_NECK, Math.min(LOOK_NECK, look * 0.6f));
			headY = Math.max(-LOOK_HEAD, Math.min(LOOK_HEAD, look * 0.25f));
		}
		headZ = Math.max(-HEAD_FLEX, Math.min(HEAD_FLEX, headZ));
		if (neckZ != 0 || neckY != 0) {
			model.addRotation(pose, neckBone, 0, neckY * w, sign * neckZ * w);
		}
		if (headBone != null && headBone != neckBone && (headZ != 0 || headY != 0)) {
			model.addRotation(pose, headBone, 0, headY * w, sign * headZ * w);
		}
		if (earsZ != 0) {
			BbModel.Bone ear = find(model, EAR_BONES);
			if (ear != null) {
				model.addRotation(pose, ear, 0, 0, sign * earsZ * w);
				BbModel.Bone right = find(model, RIGHT_EAR_BONES);
				if (right != null && right != ear) {
					model.addRotation(pose, right, 0, 0, sign * earsZ * w);
				}
			}
		}
	}

	/**
	 * 1.49.0 (équipe B): a model without its eating loop grazing at the camp, unhitched: the neck lowered to the grass, the
	 * nose kept forward, a slow chewing nod, the ears turned back (the pitches mirrored on a Bedrock file).
	 */
	private void graze149(BbModel.Pose pose, HorseGait.Layer l) {
		float sign = bedrock ? -1f : 1f, w = l.weight(), t = l.time();
		double u = 2 * Math.PI * t / 2.4;
		float neckZ = GRAZE_NECK + 2.5f * (float) Math.sin(u);
		float headZ = GRAZE_HEAD + 3f * (float) Math.sin(2 * u); // the nose kept forward, down to the grass
		if (neckBone != null) {
			model.addRotation(pose, neckBone, 0, 0, sign * neckZ * w);
		}
		if (headBone != null && headBone != neckBone) {
			model.addRotation(pose, headBone, 0, 0, sign * headZ * w);
		}
		BbModel.Bone ear = find(model, EAR_BONES);
		if (ear != null) {
			model.addRotation(pose, ear, 0, 0, sign * -8f * w);
			BbModel.Bone right = find(model, RIGHT_EAR_BONES);
			if (right != null && right != ear) {
				model.addRotation(pose, right, 0, 0, sign * -8f * w);
			}
		}
	}

	/** 1.49.0 (équipe B): the neck's and the head's pitch when grazing (degrees, head down), measured on the mod's horse. */
	static final float GRAZE_NECK = 88f, GRAZE_HEAD = -25f;

	/** 0 before {@code a}, 1 at {@code peak}, 0 again at {@code b} (a sine bump). */
	private static float bump(float t, float a, float peak, float b) {
		if (t <= a || t >= b) {
			return 0f;
		}
		return t < peak ? (float) Math.sin(Math.PI / 2 * (t - a) / (peak - a)) : (float) Math.cos(Math.PI / 2 * (t - peak) / (b - peak));
	}

	/** Has it ears to turn ({@link #ears})? */
	public boolean hasEars() {
		return find(model, EAR_BONES) != null;
	}

	/** The bones of the neck, the head, the ears and the tail (the reactions' mask, by bone index). */
	public boolean[] neckMask() {
		return neckMask.clone();
	}

	/** The reactions' mask and the left foreleg (pawing the ground at rest). */
	public boolean[] pawMask() {
		return pawMask.clone();
	}

	private static void or(boolean[] into, boolean[] more) {
		for (int i = 0; i < into.length && i < more.length; i++) {
			into[i] |= more[i];
		}
	}

	/** The number of hooves found on the model (0 to 4). */
	public int hoofCount() {
		return hooves.size();
	}

	/** The name of a hoof's bone. */
	public String hoofName(int i) {
		return hooves.get(i).name;
	}

	/** Each hoof's height at rest in the horse's frame (the centre of its bone: a little above the ground). */
	public double[] hoofRestHeights() {
		double[] out = new double[hooves.size()];
		for (int i = 0; i < out.length; i++) {
			out[i] = apply(placement, hoofRest.get(i))[1];
		}
		return out;
	}

	/** Where each hoof is in a pose, in the horse's frame (+Z forward, the hooves on the ground at y 0 at rest): {@code out[i]}. */
	public void hoofPositions(BbModel.Pose pose, double[][] out) {
		for (int i = 0; i < hooves.size() && i < out.length; i++) {
			double[] p = apply(boneTransform(pose, hooves.get(i)), hoofRest.get(i));
			out[i][0] = p[0];
			out[i][1] = p[1];
			out[i][2] = p[2];
		}
	}

	/** The transform of a bone in a pose, from the model's rest to the horse's frame (3x4: placement times the bone's delta). */
	public float[] boneTransform(BbModel.Pose pose, BbModel.Bone bone) {
		float[] d = model.boneDelta(pose, bone);
		return d == null ? placement : BbModel.multiply(placement, BbModel.toBlocks(d));
	}

	/** The hoof bones looked for to measure the gaits (the external horse spells one of them "Hooft"). */
	static final List<String> HOOF_BONES = List.of("HoofFrontLeft", "HoofFrontRight", "HoofBackLeft", "HooftBackRight", "HoofBackRight");

	/**
	 * The natural speed of a cycle (blocks per tick, signed): how fast the hooves move back under the body while they are on
	 * the ground (at their lowest), the animation played at its own pace. Positive for a gait that goes forward as drawn,
	 * negative when its hooves slide forward on the ground (an animation made the other way round: it is then played
	 * backwards, see {@link HorseGait.Speeds#set}). NaN when the model has no such animation or no hooves.
	 */
	public double naturalSpeed(String anim) {
		BbModel.Animation a = model.animations.get(anim);
		List<BbModel.Bone> hooves = new ArrayList<>();
		List<double[]> centres = new ArrayList<>();
		for (String h : HOOF_BONES) {
			BbModel.Bone b = model.bonesByName.get(h);
			double[] c = b == null ? null : centre(model, model.newPose(), h);
			if (c != null) {
				hooves.add(b);
				centres.add(c);
			}
		}
		if (a == null || a.length <= 0 || hooves.isEmpty()) {
			return Double.NaN;
		}
		int n = 96;
		double[][] y = new double[hooves.size()][n + 1], z = new double[hooves.size()][n + 1];
		BbModel.Pose pose = model.newPose();
		for (int i = 0; i <= n; i++) {
			pose(pose, List.of(new HorseGait.Layer(anim, a.length * i / n, 1f)));
			for (int k = 0; k < hooves.size(); k++) {
				double[] p = apply(boneTransform(pose, hooves.get(k)), centres.get(k));
				y[k][i] = p[1];
				z[k][i] = p[2];
			}
		}
		double sum = 0;
		int count = 0;
		for (int k = 0; k < hooves.size(); k++) {
			double minY = Double.MAX_VALUE;
			for (int i = 0; i <= n; i++) {
				minY = Math.min(minY, y[k][i]);
			}
			for (int i = 0; i < n; i++) {
				if (y[k][i] < minY + 0.04 && y[k][i + 1] < minY + 0.04) {
					sum += -(z[k][i + 1] - z[k][i]) / (a.length / n);
					count++;
				}
			}
		}
		return count == 0 ? Double.NaN : sum / count / 20.0;
	}

	/** The two ends of the reins at the bit (left then right), in the horse's frame, for a pose. */
	public double[][] bit(BbModel.Pose pose) {
		float[] m = bitBone == null ? placement : boneTransform(pose, bitBone);
		double w = bitHalfWidth;
		// the mouth's sides along the model's own x (the horse's left / right once placed); the facing turn is in m
		double[] side = facingSide();
		double[] l = {bitRest[0] + side[0] * w, bitRest[1], bitRest[2] + side[2] * w};
		double[] r = {bitRest[0] - side[0] * w, bitRest[1], bitRest[2] - side[2] * w};
		return new double[][] {apply(m, l), apply(m, r)};
	}

	/** The horse's left in the model's frame (before the placement's turn). */
	private double[] facingSide() {
		double a = Math.toRadians(facingDegrees);
		// the placement turns by -facing; the horse's left (+X once placed) is +X turned back by +facing
		return new double[] {Math.cos(a), 0, -Math.sin(a)};
	}

	// ------------------------------------------------------------------ armours

	/** An armour fitted on this horse: its parts (a top-level group and the horse bone it follows) and their frames. */
	public static final class Armor {
		public final BbModel model;
		public final List<BbModel.Bone> parts = new ArrayList<>();
		public final List<BbModel.Bone> bones = new ArrayList<>();
		/** Groups named like no bone of the horse: drawn with the horse's root (they do not move with the legs). */
		public final List<String> unmatched = new ArrayList<>();
		/** Per part: armour local blocks -> horse model local blocks at rest (the bone's whole rest chain, the mirror). */
		final List<float[]> frames = new ArrayList<>();
		/** "brut" (drawn as written, on a Blockbench horse) or "brut, miroir X" (on a horse read from a Bedrock file). */
		public String frameName = "brut";
		/** 1.48.0 (team C): its pans of cloth that float with the gait ({@link ArmorCloth}; none when read without them). */
		public final List<ArmorCloth.Pan> pans = new ArrayList<>();

		Armor(BbModel model) {
			this.model = model;
		}

		/** A part's frame (armour local blocks -> horse model local blocks at rest), for the tests. */
		public float[] frame(int part) {
			return frames.get(part).clone();
		}
	}

	/** x -> -x (Blockbench's import of a Bedrock file mirrors x; the armours are written in the file's own frame). */
	static final float[] MIRROR_X = {-1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0};

	/**
	 * Fits an armour model on this horse, following the armours' contract ({@code docs/CARAVANES_CHEVAUX.md}): each element is
	 * written like the cubes of the horse's Bedrock file (absolute coordinates, in the frame of the file AS WRITTEN, before
	 * the bones' rest rotations), so each part gets its bone's whole chain at rest (parents, pivots, rest rotations) and then
	 * the bone's animation; on a horse read from a Bedrock file ({@link BedrockGeo}, which mirrors x as Blockbench does) the
	 * part is mirrored the same way first (its normals follow; the renderer draws without face culling).
	 */
	public Armor attach(BbModel armor) {
		Armor a = new Armor(armor);
		a.frameName = bedrock ? "brut, miroir X" : "brut";
		BbModel.Bone root = model.roots().isEmpty() ? null : model.roots().get(0);
		for (BbModel.Bone g : armor.roots()) {
			BbModel.Bone hb = model.bonesByName.get(g.name);
			if (hb == null) {
				hb = root;
				a.unmatched.add(g.name);
			}
			if (hb == null) {
				continue;
			}
			a.parts.add(g);
			a.bones.add(hb);
			float[] rest = BbModel.toBlocks(model.restTransform(hb));
			a.frames.add(bedrock ? BbModel.multiply(rest, MIRROR_X) : rest);
		}
		a.pans.addAll(ArmorCloth.pans(armor)); // 1.48.0 (team C)
		return a;
	}

	/** Does this horse mirror the armours (read from a Bedrock file)? */
	public boolean mirrorsArmours() {
		return bedrock;
	}

	/** The transform of an armour part in a pose of the horse: armour local blocks to the horse's frame (3x4). */
	public float[] armorTransform(BbModel.Pose horsePose, Armor armor, int part) {
		return BbModel.multiply(boneTransform(horsePose, armor.bones.get(part)), armor.frames.get(part));
	}

	// ------------------------------------------------------------------ drawing through a transform

	/**
	 * A sink that moves the quads by a 3x4 transform (local blocks) before passing them on: the horse placed, an armour part
	 * following its bone. Set {@link #matrix} before each use; one per renderer (render thread).
	 */
	public static final class TransformSink implements BbModel.QuadSink {
		public float[] matrix = {1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0};
		public BbModel.QuadSink target;
		private final float[] p = new float[12], n = new float[3];

		public TransformSink(BbModel.QuadSink target) {
			this.target = target;
		}

		@Override
		public void quad(float[] pos, float[] uv, float[] normal, boolean glow) {
			quad(pos, uv, normal, glow, false, false);
		}

		@Override
		public void quad(float[] pos, float[] uv, float[] normal, boolean glow, boolean lit) {
			quad(pos, uv, normal, glow, lit, false);
		}

		@Override
		public void quad(float[] pos, float[] uv, float[] normal, boolean glow, boolean lit, boolean twoSided) {
			float[] m = matrix;
			for (int k = 0; k < 4; k++) {
				float x = pos[k * 3], y = pos[k * 3 + 1], z = pos[k * 3 + 2];
				p[k * 3] = m[0] * x + m[1] * y + m[2] * z + m[3];
				p[k * 3 + 1] = m[4] * x + m[5] * y + m[6] * z + m[7];
				p[k * 3 + 2] = m[8] * x + m[9] * y + m[10] * z + m[11];
			}
			float nx = m[0] * normal[0] + m[1] * normal[1] + m[2] * normal[2];
			float ny = m[4] * normal[0] + m[5] * normal[1] + m[6] * normal[2];
			float nz = m[8] * normal[0] + m[9] * normal[1] + m[10] * normal[2];
			float len = (float) Math.sqrt(nx * nx + ny * ny + nz * nz);
			if (len < 1e-6f) {
				return;
			}
			n[0] = nx / len;
			n[1] = ny / len;
			n[2] = nz / len;
			target.quad(p, uv, n, glow, lit, twoSided);
		}
	}
}
