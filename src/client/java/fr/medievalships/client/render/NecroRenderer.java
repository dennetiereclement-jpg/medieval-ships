package fr.medievalships.client.render;

import org.jetbrains.annotations.Nullable;
import org.joml.Matrix3f;
import org.joml.Matrix4f;

import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.block.entity.BlockEntityRenderer;
import net.minecraft.client.render.block.entity.state.BlockEntityRenderState;
import net.minecraft.client.render.command.ModelCommandRenderer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.state.CameraRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.math.RotationAxis;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.core.BatailleSettings;
import fr.medievalships.core.NecroAnimation;
import fr.medievalships.core.NecroSettings;
import fr.medievalships.core.NecroTypes;
import fr.medievalships.core.SiegeAnimation;
import fr.medievalships.core.TentType;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.necro.NecroBlockEntity;

/**
 * Draws a necromantic decoration (1.36.0) — or, 1.37.0, a jungle decoration — from its anchor block, turned to the block's
 * facing like every prop, with a light animation and no entity (like the divine forge): everything that does not move
 * comes from the model's baked static mesh in one go (shared by the four variants, each with its own atlas); on top of it
 * each animated bone of the {@link NecroRig} is drawn baked too under its own matrix: {@code float_*} hovering up and down
 * slowly while turning slowly about the vertical through its pivot, {@code spin_*} turning slowly, {@code pulse_*} with its
 * glowing cubes' brightness pulsing slowly (their vertex colour, the rest of the bone unchanged); 1.37.0: {@code sway_*}
 * swinging like a pendulum about its pivot, {@code wave_*} / {@code wavez_*} waving about the X / Z axis through its pivot,
 * {@code flicker_*} stretched up and down about its pivot while its glowing cubes flicker, {@code bob_*} bobbing up and
 * down, and the frame-by-frame groups {@code flip_<name>_f<k>} showing one frame at a time (frame 0 far away or still, the
 * others always hidden in the static pass); each with the decoration's phase (from its position) and its own offset
 * ({@link NecroAnimation}). The glowing cubes are full bright, the {@code detail} bones hidden beyond the detail distance,
 * the other variants' {@code only_<variant>_*} bones always (none for a jungle decoration; the static mesh stays shared: a
 * hidden bone's cells are skipped); beyond the animation distance nothing moves (the whole model at rest in one command);
 * nothing drawn beyond the render distance or out of the view (the culling box grown by the hover and the swings); drawn
 * outside its block, never cut when the anchor's section leaves the view. The distances are the {@code necro} settings for a
 * necromantic decoration, the {@code jungle} ones for a jungle decoration. A missing model is simply not drawn. 1.39.0: the
 * battlefield decorations too, with their own settings ({@code bataille}: its {@code animation} switch off draws them still),
 * and the translucent preview of the one a player is about to place ({@link #renderPreview}). 1.40.0: a siege engine's
 * triggered animation ({@code /bataille anim}, kept by its block entity): the model's keyframes sampled at the time since
 * its start ({@link SiegeAnimation#sampleTime}: looping, played once, or played once and held) in every pass, the
 * procedural bones a keyframed bone carries following its pose ({@code BbModel.parentDelta}); beyond the animation distance
 * or with {@code siegeAnimations} off, drawn still without sampling (at rest, or in the last pose of a "hold" animation);
 * the culling box grown while a pose is drawn ({@link NecroRig#reach}: a projectile's flight ahead).
 */
public class NecroRenderer implements BlockEntityRenderer<NecroBlockEntity, NecroRenderer.State> {
	public static class State extends BlockEntityRenderState {
		@Nullable
		TentType type;
		int quarter;
		double squaredDistance;
		/** The smoothed game time (seconds) and the decoration's phase (radians). */
		double seconds, phase;
		/** 1.40.0: the triggered animation (null at rest), the seconds since its start, whether the command made it loop. */
		@Nullable
		String animation;
		double animationElapsed;
		boolean animationLoop;
		/** 1.41.0: a siege engine's yaw offset (degrees) and the bones hidden by its state or a stock's count. */
		float yaw;
		java.util.List<String> hidden = java.util.List.of();
	}

	/** 1.41.0: frames that drew a siege engine turned away from its placed facing, and bones hidden by the siege state. */
	public static long siegeTurnedFrames, siegeHiddenBones;

	/** Frames that drew the animated bones (tests: the animation runs near, not far). */
	public static long animatedFrames, stillFrames;
	/** The same for the jungle decorations alone (1.37.0). */
	public static long jungleAnimatedFrames, jungleStillFrames;
	/** The same for the battlefield decorations alone (1.39.0). */
	public static long batailleAnimatedFrames, batailleStillFrames;
	/**
	 * 1.40.0: frames that sampled a siege engine's triggered animation, and frames that drew one still (far away, or
	 * {@code siegeAnimations} off: at rest or in its held last pose, nothing sampled).
	 */
	public static long siegeAnimatedFrames, siegeStillFrames;

	private final MeshEmitter emitter = new MeshEmitter();
	/** The emitter of the placement preview (1.39.0), on the render thread only. */
	private static final MeshEmitter PREVIEW = new MeshEmitter();

	/**
	 * The drawing settings of a decoration: the jungle's for a jungle decoration, the battlefield's for a battlefield one
	 * (1.39.0), else the necromantic ones.
	 */
	public static NecroSettings settings(TentType type) {
		if (type != null && type.isBataille()) {
			return ConfigManager.server().bataille;
		}
		return type != null && type.isJungle() ? ConfigManager.server().jungle : ConfigManager.server().necro;
	}

	@Override
	public State createRenderState() {
		return new State();
	}

	@Override
	public void updateRenderState(NecroBlockEntity be, State state, float tickProgress, Vec3d cameraPos,
			@Nullable ModelCommandRenderer.CrumblingOverlayCommand crumblingOverlay) {
		BlockEntityRenderState.updateBlockEntityRenderState(be, state, crumblingOverlay);
		state.type = be.tentType();
		state.quarter = be.quarter();
		double h = state.type == null ? 1.0 : Math.max(0.5, state.type.extent().height() / 2);
		state.squaredDistance = cameraPos.squaredDistanceTo(be.getPos().getX() + 0.5, be.getPos().getY() + h, be.getPos().getZ() + 0.5);
		// the doors' smoothed clock (1.33.0): the server's time packets never make a hovering crystal jump
		state.seconds = DoorClientClock.now(be.getWorld(), tickProgress) / 20.0;
		state.phase = be.phase();
		// 1.40.0: a siege engine's triggered animation
		state.animation = be.animation();
		state.animationLoop = be.animationLoop();
		state.animationElapsed = state.animation == null ? 0 : Math.max(0, state.seconds - be.animationStart() / 20.0);
		// 1.41.0: an engine's yaw (the last turn drawn smoothly), its ammunition hidden when unloaded, a stock's bones gone
		state.yaw = be.renderYaw(state.seconds * 20.0);
		state.hidden = siegeHidden(be);
	}

	/** The bones a siege engine's state or a stock's counts hide (1.41.0): the ammunition of an unloaded engine, the stock taken. */
	public static java.util.List<String> siegeHidden(NecroBlockEntity be) {
		TentType t = be.tentType();
		fr.medievalships.core.SiegeEngine.Spec spec = fr.medievalships.core.BatailleTypes.engine(t);
		java.util.List<String> out = null;
		if (spec != null && be.engine() != null) {
			fr.medievalships.core.SiegeEngine.State st = be.engine().state;
			if (st == fr.medievalships.core.SiegeEngine.State.DECHARGE || st.decorative()) {
				out = new java.util.ArrayList<>();
				out.add(spec.ammoBone());
			}
		}
		java.util.List<fr.medievalships.core.SiegeStock.Counter> counters = be.stocks();
		java.util.List<fr.medievalships.core.SiegeStock.Zone> zones = fr.medievalships.core.BatailleTypes.stocks(t);
		if (counters != null && counters.size() == zones.size()) {
			for (int i = 0; i < zones.size(); i++) {
				java.util.List<String> gone = counters.get(i).hiddenBones(zones.get(i));
				if (!gone.isEmpty()) {
					if (out == null) {
						out = new java.util.ArrayList<>();
					}
					out.addAll(gone);
				}
			}
		}
		return out == null ? java.util.List.of() : out;
	}

	@Override
	public boolean rendersOutsideBoundingBox() {
		return true;
	}

	@Override
	public int getRenderDistance() {
		return (int) Math.ceil(Math.max(Math.max(ConfigManager.server().necro.renderDistance, ConfigManager.server().jungle.renderDistance),
				ConfigManager.server().bataille.renderDistance));
	}

	@Override
	public void render(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState cameraState) {
		TentType type = state.type;
		if (type == null || RenderStats.skip) {
			return;
		}
		NecroSettings s = settings(type);
		if (state.squaredDistance > s.renderDistance * s.renderDistance) {
			return;
		}
		BbModel model = TentModels.get(type);
		if (model == null) {
			return;
		}
		boolean jungle = type.isJungle();
		boolean bataille = type.isBataille();
		NecroRig rig = NecroRig.of(model);
		// the other variants' bones (only_<variant>_*), hidden in every pass (none for a jungle decoration: no variant)
		java.util.List<BbModel.Bone> others = rig.hiddenFor(NecroTypes.look(type));
		boolean detailed = state.squaredDistance < s.detailDistance * s.detailDistance;
		// 1.39.0: the battlefield's "animation" switch off draws them still
		boolean animate = rig.animated() && state.squaredDistance < s.animationDistance * s.animationDistance
				&& !(s instanceof fr.medievalships.core.BatailleSettings bs && !bs.animation);
		// 1.40.0: a siege engine's triggered animation, sampled near with siegeAnimations on, else its still pose (rest or the
		// last pose of a "hold" one); the time drawn (NaN: rest) and the animation, the same in every pass
		BbModel.Animation clip = state.animation == null ? null : model.animations.get(state.animation);
		float clipTime = Float.NaN;
		if (bataille && clip != null) {
			SiegeAnimation.Loop loop = loopOf(clip.loop);
			boolean on = s instanceof BatailleSettings bs && bs.siegeAnimations && state.squaredDistance < s.animationDistance * s.animationDistance;
			double t = on ? SiegeAnimation.sampleTime(loop, clip.length, state.animationElapsed, state.animationLoop)
					: SiegeAnimation.frozenTime(loop, clip.length, state.animationLoop);
			if (on) {
				siegeAnimatedFrames++;
			} else {
				siegeStillFrames++;
			}
			clipTime = Double.isNaN(t) ? Float.NaN : (float) t;
		}
		final String clipName = Float.isNaN(clipTime) ? null : state.animation;
		final float clipAt = clipTime;
		// the frame shown of each frame-by-frame group (frame 0 when still)
		int[] shown = new int[rig.flips.size()];
		for (int f = 0; f < shown.length; f++) {
			NecroRig.Flip flip = rig.flips.get(f);
			shown[f] = NecroAnimation.flipFrame(state.seconds, NecroAnimation.bonePhase(state.phase, flip.number), flip.frames.length, animate);
		}
		matrices.push();
		matrices.translate(0.5, 0, 0.5);
		TentType.Box extent = type.extent(state.quarter);
		if (clipName != null) {
			// 1.40.0: a pose drawn: the arm raised, the gangway down, the projectile on its way (the box grown ahead)
			double[] r = rig.reach(model, clipName);
			TentType.Box e = type.extent();
			extent = TentType.rotate(new TentType.Box(e.x0() + r[0], e.y0() + r[1], e.z0() + r[2], e.x1() + r[3], e.y1() + r[4], e.z1() + r[5]),
					state.quarter);
		}
		if (state.yaw != 0f) {
			// 1.41.0: turned away from its facing: the box round every way it may point
			double r = Math.max(Math.max(Math.abs(extent.x0()), Math.abs(extent.x1())), Math.max(Math.abs(extent.z0()), Math.abs(extent.z1())));
			extent = new TentType.Box(-r, extent.y0(), -r, r, extent.y1(), r);
			siegeTurnedFrames++;
		}
		final java.util.List<String> hiddenNames = state.hidden;
		siegeHiddenBones += hiddenNames.size();
		float grow = (float) rig.margin();
		RenderStats.cells++;
		if (!RenderCulling.visible(matrices.peek().getPositionMatrix(), (float) extent.x0() - grow, (float) extent.y0() - grow, (float) extent.z0() - grow,
				(float) extent.x1() + grow, (float) extent.y1() + grow, (float) extent.z1() + grow)) {
			RenderStats.cellsCulled++;
			matrices.pop();
			return;
		}
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-90f * state.quarter - state.yaw));
		RenderLayer layer = RenderLayers.entityCutoutNoCull(TentModels.texture(type));
		int light = state.lightmapCoordinates;
		int glow = LightmapTextureManager.MAX_LIGHT_COORDINATE;
		// the static part: the baked mesh, the animated bones left out when they move (drawn below), the frames not shown,
		// the details far away
		queue.submitCustom(matrices, layer, (entry, vertices) -> {
			long t0 = System.nanoTime();
			BbModel.Pose pose = model.scratchPose();
			if (clipName != null) {
				model.apply(pose, clipName, clipAt, 1f);
			}
			hideCommon(model, pose, rig, others, shown, detailed);
			for (String n : hiddenNames) {
				model.hide(pose, n);
			}
			if (animate) {
				for (BbModel.Bone b : rig.roots) {
					model.hide(pose, b);
				}
			}
			model.rigidGroups = !Rendu149.legacy; // 1.49.0 (équipe O2): its keyframed bones baked in their frame (ShipRigidGroupTest)
			model.render(pose, emitter.begin(entry, vertices, light, light, glow, false, RenderCulling.active(), true));
			RenderStats.emitNanos += System.nanoTime() - t0;
		});
		if (!animate) {
			stillFrames++;
			if (jungle) {
				jungleStillFrames++;
			}
			if (bataille) {
				batailleStillFrames++;
			}
			matrices.pop();
			return;
		}
		animatedFrames++;
		if (jungle) {
			jungleAnimatedFrames++;
		}
		if (bataille) {
			batailleAnimatedFrames++;
		}
		// 1.40.0: the pose of the keyframed bones, for the procedural ones they carry
		BbModel.Pose carried = null;
		if (clipName != null && rig.keyframedParts) {
			carried = rig.animPose(model);
			model.apply(carried, clipName, clipAt, 1f);
		}
		// each animated bone under its own matrix (with the animated bones it hangs from), baked too
		for (int i = 0; i < rig.parts.size(); i++) {
			NecroRig.Part p = rig.parts.get(i);
			if (p.flip >= 0 && shown[p.flip] != p.frame) {
				continue; // inside a frame not shown now
			}
			matrices.push();
			if (carried != null && p.keyframed) {
				carry(matrices, model.parentDelta(carried, p.bone));
			}
			for (int a : p.ancestors) {
				move(matrices, rig.parts.get(a), state);
			}
			move(matrices, p, state);
			int tint = p.glow < 0 ? 0xFFFFFFFF : NecroAnimation.tint(brightness(rig.parts.get(p.glow), state));
			queue.submitCustom(matrices, layer, (entry, vertices) -> {
				BbModel.Pose pose = model.scratchPose();
				if (clipName != null) {
					model.apply(pose, clipName, clipAt, 1f);
				}
				hideCommon(model, pose, rig, others, shown, detailed);
				for (String n : hiddenNames) {
					model.hide(pose, n);
				}
				for (int d : p.descendants) {
					model.hide(pose, rig.parts.get(d).bone);
				}
				model.rigidGroups = !Rendu149.legacy; // 1.49.0 (équipe O2)
				model.renderPart(pose, p.bone, emitter.begin(entry, vertices, light, light, glow, false, RenderCulling.active(), true, 0xFFFFFFFF, tint));
			});
			matrices.pop();
		}
		matrices.pop();
	}

	/**
	 * The translucent preview of a decoration about to be placed (1.39.0, the battlefield's), at the origin of the matrices
	 * (the anchor block's corner), turned to its facing, tinted {@code color} (ARGB: green when it fits, red when it does
	 * not), full bright, still, every detail shown. False when its model is not loaded (nothing drawn).
	 */
	public static boolean renderPreview(MatrixStack matrices, OrderedRenderCommandQueue queue, TentType type, int quarter, int color) {
		BbModel model = type == null ? null : TentModels.get(type);
		if (model == null) {
			return false;
		}
		NecroRig rig = NecroRig.of(model);
		java.util.List<BbModel.Bone> others = rig.hiddenFor(NecroTypes.look(type));
		int[] shown = new int[rig.flips.size()];
		matrices.push();
		matrices.translate(0.5, 0, 0.5);
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-90f * quarter));
		int full = LightmapTextureManager.MAX_LIGHT_COORDINATE;
		queue.submitCustom(matrices, RenderLayers.entityTranslucent(TentModels.texture(type)), (entry, vertices) -> {
			BbModel.Pose pose = model.scratchPose();
			hideCommon(model, pose, rig, others, shown, true);
			model.render(pose, PREVIEW.begin(entry, vertices, full, full, full, true, RenderCulling.active(), true, color));
		});
		matrices.pop();
		return true;
	}

	/** The mode of a model's animation, as the triggered animations count it (1.40.0). */
	static SiegeAnimation.Loop loopOf(BbModel.Loop loop) {
		return switch (loop) {
			case LOOP -> SiegeAnimation.Loop.LOOP;
			case HOLD -> SiegeAnimation.Loop.HOLD;
			case ONCE -> SiegeAnimation.Loop.ONCE;
		};
	}

	/**
	 * Moves the matrices by a model's transform in Blockbench pixels (1.40.0: a procedural bone's parents posed by a
	 * keyframe animation, {@code BbModel.parentDelta}), turned into the model-local blocks the renderer draws in
	 * (x = -bbX/16, y = bbY/16, z = -bbZ/16). Nothing for null.
	 */
	static void carry(MatrixStack matrices, float[] d) {
		if (d == null) {
			return;
		}
		float[] sign = {-1, 1, -1};
		float[] l = new float[9];
		for (int i = 0; i < 3; i++) {
			for (int j = 0; j < 3; j++) {
				l[i * 3 + j] = sign[i] * sign[j] * d[i * 4 + j];
			}
		}
		Matrix4f m = new Matrix4f(l[0], l[3], l[6], 0f, l[1], l[4], l[7], 0f, l[2], l[5], l[8], 0f, sign[0] * d[3] / 16f, sign[1] * d[7] / 16f,
				sign[2] * d[11] / 16f, 1f);
		MatrixStack.Entry e = matrices.peek();
		e.getPositionMatrix().mul(m);
		e.getNormalMatrix().mul(new Matrix3f(m));
	}

	/** Hides, in a pass's pose, the other variants' bones, the frames not shown now and (far away) the details. */
	private static void hideCommon(BbModel model, BbModel.Pose pose, NecroRig rig, java.util.List<BbModel.Bone> others, int[] shown, boolean detailed) {
		for (BbModel.Bone b : others) {
			model.hide(pose, b);
		}
		for (int f = 0; f < shown.length; f++) {
			BbModel.Bone[] frames = rig.flips.get(f).frames;
			for (int k = 0; k < frames.length; k++) {
				if (k != shown[f] && frames[k] != null) {
					model.hide(pose, frames[k]);
				}
			}
		}
		if (!detailed) {
			for (BbModel.Bone b : rig.details) {
				model.hide(pose, b);
			}
		}
	}

	/** The brightness of a glowing bone's cubes at this frame: a slow pulse, or a flame's fast flicker. */
	private static double brightness(NecroRig.Part g, State s) {
		return brightness(g, s.seconds, s.phase);
	}

	/** The same from the time (seconds) and the prop's phase (1.38.0: the wrecks' glowing bones too). */
	static double brightness(NecroRig.Part g, double seconds, double propPhase) {
		double phase = NecroAnimation.bonePhase(propPhase, g.number);
		return g.kind == NecroAnimation.Motion.FLICKER ? NecroAnimation.flickerBrightness(seconds, phase) : NecroAnimation.pulse(seconds, phase);
	}

	private static void move(MatrixStack m, NecroRig.Part p, State s) {
		move(m, p, s.seconds, s.phase);
	}

	/**
	 * The motion of one animated bone at this frame (model-local blocks), about its pivot, from the time (seconds) and the
	 * prop's phase (1.38.0: the wrecks' animated bones move the same way).
	 */
	static void move(MatrixStack m, NecroRig.Part p, double seconds, double propPhase) {
		double phase = NecroAnimation.bonePhase(propPhase, p.number);
		switch (p.kind) {
			case FLOAT -> {
				m.translate(p.px, p.py + NecroAnimation.floatOffset(seconds, phase), p.pz);
				m.multiply(RotationAxis.POSITIVE_Y.rotationDegrees((float) NecroAnimation.floatYaw(seconds, phase)));
				m.translate(-p.px, -p.py, -p.pz);
			}
			case SPIN -> {
				m.translate(p.px, p.py, p.pz);
				m.multiply(RotationAxis.POSITIVE_Y.rotationDegrees((float) NecroAnimation.spinYaw(seconds, phase)));
				m.translate(-p.px, -p.py, -p.pz);
			}
			case SWAY -> {
				// a pendulum hanging from its pivot: mostly about Z, a little about X a quarter period behind
				m.translate(p.px, p.py, p.pz);
				m.multiply(RotationAxis.POSITIVE_Z.rotationDegrees((float) NecroAnimation.swayZ(seconds, phase)));
				m.multiply(RotationAxis.POSITIVE_X.rotationDegrees((float) NecroAnimation.swayX(seconds, phase)));
				m.translate(-p.px, -p.py, -p.pz);
			}
			case WAVE -> {
				m.translate(p.px, p.py, p.pz);
				m.multiply(RotationAxis.POSITIVE_X.rotationDegrees((float) NecroAnimation.wave(seconds, phase)));
				m.translate(-p.px, -p.py, -p.pz);
			}
			case WAVEZ -> {
				m.translate(p.px, p.py, p.pz);
				m.multiply(RotationAxis.POSITIVE_Z.rotationDegrees((float) NecroAnimation.wave(seconds, phase)));
				m.translate(-p.px, -p.py, -p.pz);
			}
			case FLICKER -> {
				// stretched up and down from its base (the pivot), a little thinner when taller
				float sy = (float) NecroAnimation.flickerStretch(seconds, phase);
				float sxz = 1f - 0.35f * (sy - 1f);
				m.translate(p.px, p.py, p.pz);
				m.scale(sxz, sy, sxz);
				m.translate(-p.px, -p.py, -p.pz);
			}
			case BOB -> m.translate(0, NecroAnimation.bobOffset(seconds, phase), 0);
			case PULSE -> {
			}
		}
	}
}
