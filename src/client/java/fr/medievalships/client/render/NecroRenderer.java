package fr.medievalships.client.render;

import org.jetbrains.annotations.Nullable;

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
import fr.medievalships.core.NecroAnimation;
import fr.medievalships.core.NecroSettings;
import fr.medievalships.core.NecroTypes;
import fr.medievalships.core.TentType;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.necro.NecroBlockEntity;

/**
 * Draws a necromantic decoration (1.36.0) from its anchor block, turned to the block's facing like every prop, with a
 * light animation and no entity (like the divine forge): everything that does not move comes from the model's baked static
 * mesh in one go (shared by the four variants, each with its own atlas); on top of it each animated bone of the
 * {@link NecroRig} is drawn baked too under its own matrix: {@code float_*} hovering up and down slowly while turning
 * slowly about the vertical through its pivot, {@code spin_*} turning slowly, {@code pulse_*} with its glowing cubes'
 * brightness pulsing slowly (their vertex colour, the rest of the bone unchanged), each with the decoration's phase (from
 * its position) and its own offset ({@link NecroAnimation}). The glowing cubes are full bright, the {@code detail} bones
 * hidden beyond {@code necro.detailDistance}, the other variants' {@code only_<variant>_*} bones always (the static mesh
 * stays shared: a hidden bone's cells are skipped); beyond {@code necro.animationDistance} nothing moves (the whole model at rest
 * in one command); nothing drawn beyond {@code necro.renderDistance} or out of the view; drawn outside its block, never cut
 * when the anchor's section leaves the view. A missing model is simply not drawn.
 */
public class NecroRenderer implements BlockEntityRenderer<NecroBlockEntity, NecroRenderer.State> {
	public static class State extends BlockEntityRenderState {
		@Nullable
		TentType type;
		int quarter;
		double squaredDistance;
		/** The smoothed game time (seconds) and the decoration's phase (radians). */
		double seconds, phase;
	}

	/** Frames that drew the animated bones (tests: the animation runs near, not far). */
	public static long animatedFrames, stillFrames;

	private final MeshEmitter emitter = new MeshEmitter();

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
	}

	@Override
	public boolean rendersOutsideBoundingBox() {
		return true;
	}

	@Override
	public int getRenderDistance() {
		return (int) Math.ceil(ConfigManager.server().necro.renderDistance);
	}

	@Override
	public void render(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState cameraState) {
		TentType type = state.type;
		if (type == null || RenderStats.skip) {
			return;
		}
		NecroSettings s = ConfigManager.server().necro;
		if (state.squaredDistance > s.renderDistance * s.renderDistance) {
			return;
		}
		BbModel model = TentModels.get(type);
		if (model == null) {
			return;
		}
		NecroRig rig = NecroRig.of(model);
		// the other variants' bones (only_<variant>_*), hidden in every pass
		java.util.List<BbModel.Bone> others = rig.hiddenFor(NecroTypes.look(type));
		boolean detailed = state.squaredDistance < s.detailDistance * s.detailDistance;
		boolean animate = rig.animated() && state.squaredDistance < s.animationDistance * s.animationDistance;
		matrices.push();
		matrices.translate(0.5, 0, 0.5);
		TentType.Box extent = type.extent(state.quarter);
		float rise = rig.floats() ? (float) NecroAnimation.FLOAT_AMPLITUDE : 0f;
		RenderStats.cells++;
		if (!RenderCulling.visible(matrices.peek().getPositionMatrix(), (float) extent.x0(), (float) extent.y0() - rise, (float) extent.z0(),
				(float) extent.x1(), (float) extent.y1() + rise, (float) extent.z1())) {
			RenderStats.cellsCulled++;
			matrices.pop();
			return;
		}
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-90f * state.quarter));
		RenderLayer layer = RenderLayers.entityCutoutNoCull(TentModels.texture(type));
		int light = state.lightmapCoordinates;
		int glow = LightmapTextureManager.MAX_LIGHT_COORDINATE;
		// the static part: the baked mesh, the animated bones left out when they move (drawn below), the details far away
		queue.submitCustom(matrices, layer, (entry, vertices) -> {
			long t0 = System.nanoTime();
			BbModel.Pose pose = model.scratchPose();
			for (BbModel.Bone b : others) {
				model.hide(pose, b);
			}
			if (animate) {
				for (BbModel.Bone b : rig.roots) {
					model.hide(pose, b);
				}
			}
			if (!detailed) {
				for (BbModel.Bone b : rig.details) {
					model.hide(pose, b);
				}
			}
			model.render(pose, emitter.begin(entry, vertices, light, light, glow, false, RenderCulling.active(), true));
			RenderStats.emitNanos += System.nanoTime() - t0;
		});
		if (!animate) {
			stillFrames++;
			matrices.pop();
			return;
		}
		animatedFrames++;
		// each animated bone under its own matrix (with the animated bones it hangs from), baked too
		for (int i = 0; i < rig.parts.size(); i++) {
			NecroRig.Part p = rig.parts.get(i);
			matrices.push();
			for (int a : p.ancestors) {
				move(matrices, rig.parts.get(a), state);
			}
			move(matrices, p, state);
			int tint = p.pulse < 0 ? 0xFFFFFFFF
					: NecroAnimation.tint(NecroAnimation.pulse(state.seconds, NecroAnimation.bonePhase(state.phase, rig.parts.get(p.pulse).number)));
			queue.submitCustom(matrices, layer, (entry, vertices) -> {
				BbModel.Pose pose = model.scratchPose();
				for (BbModel.Bone b : others) {
					model.hide(pose, b);
				}
				for (int d : p.descendants) {
					model.hide(pose, rig.parts.get(d).bone);
				}
				if (!detailed) {
					for (BbModel.Bone b : rig.details) {
						model.hide(pose, b);
					}
				}
				model.renderPart(pose, p.bone, emitter.begin(entry, vertices, light, light, glow, false, RenderCulling.active(), true, 0xFFFFFFFF, tint));
			});
			matrices.pop();
		}
		matrices.pop();
	}

	/** The motion of one animated bone at this frame (model-local blocks): hover and turn, turn, or nothing (a pulse). */
	private static void move(MatrixStack m, NecroRig.Part p, State s) {
		double phase = NecroAnimation.bonePhase(s.phase, p.number);
		switch (p.kind) {
			case FLOAT -> {
				m.translate(p.px, p.py + NecroAnimation.floatOffset(s.seconds, phase), p.pz);
				m.multiply(RotationAxis.POSITIVE_Y.rotationDegrees((float) NecroAnimation.floatYaw(s.seconds, phase)));
				m.translate(-p.px, -p.py, -p.pz);
			}
			case SPIN -> {
				m.translate(p.px, p.py, p.pz);
				m.multiply(RotationAxis.POSITIVE_Y.rotationDegrees((float) NecroAnimation.spinYaw(s.seconds, phase)));
				m.translate(-p.px, -p.py, -p.pz);
			}
			case PULSE -> {
			}
		}
	}
}
