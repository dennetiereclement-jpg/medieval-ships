package fr.medievalships.client.render;

import java.util.List;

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
import net.minecraft.util.Identifier;
import net.minecraft.util.math.RotationAxis;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.core.GhostShips;
import fr.medievalships.core.NecroAnimation;
import fr.medievalships.core.TentType;
import fr.medievalships.core.WreckPatch;
import fr.medievalships.core.WreckSettings;
import fr.medievalships.core.WreckTypes;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.wreck.WreckBlockEntity;

/**
 * Draws a ship wreck (1.38.0) from its anchor block: the ship's model changed by the wreck's patch ({@link WreckModels},
 * shared by the seven variants), turned to the block's facing like every prop, then laid in the wreck's resting pose (its
 * list, its trim, the keel buried under the anchor's level: {@link WreckPatch.Pose}, the same pose as its collision boxes),
 * one layer per texture: the ship's textures transformed for the variant, the shared atlas of the details. Everything that
 * does not move comes from the model's baked static mesh, its cells culled out of the view ({@link MeshEmitter}); on top
 * of it the animated bones of the decorations' contract ({@link NecroRig}: rags of sail, algae and vines waving, lanterns
 * swaying, flames flickering, crystals pulsing), each under its own matrix, near the player only (and only when the
 * {@code animation} setting is on); the other variants' {@code only_*} bones are always hidden, the details and the
 * ship's rigging beyond the detail distance. A ghost ship's wreck: the ghost ship's spectral texture, its own pale light at
 * night and its emissive mask pulsing over it, like the ghost ship. Drawn outside its block, never cut when the anchor's
 * section leaves the view, nothing beyond the render distance (192 blocks by default) or while its model and textures are
 * still being made. No cost on the server.
 */
public class WreckRenderer implements BlockEntityRenderer<WreckBlockEntity, WreckRenderer.State> {
	public static class State extends BlockEntityRenderState {
		@Nullable
		TentType type;
		int quarter;
		double squaredDistance;
		double seconds, phase, night;
	}

	/** Frames that drew a wreck, that drew its animated bones, that skipped it while it was being made (tests). */
	public static long drawnFrames, animatedFrames, waitingFrames;

	private final MeshEmitter emitter = new MeshEmitter();

	public static WreckSettings settings() {
		return ConfigManager.server().wrecks;
	}

	@Override
	public State createRenderState() {
		return new State();
	}

	@Override
	public void updateRenderState(WreckBlockEntity be, State state, float tickProgress, Vec3d cameraPos,
			@Nullable ModelCommandRenderer.CrumblingOverlayCommand crumblingOverlay) {
		BlockEntityRenderState.updateBlockEntityRenderState(be, state, crumblingOverlay);
		state.type = be.tentType();
		state.quarter = be.quarter();
		TentType.Box e = state.type == null ? null : state.type.extent(state.quarter);
		double cx = e == null ? 0 : (e.x0() + e.x1()) / 2, cz = e == null ? 0 : (e.z0() + e.z1()) / 2;
		double h = e == null ? 1.0 : Math.max(0.5, e.height() / 3);
		// from the middle of the wreck: a long ship is near when the player stands by its stern as by its bow
		double dx = cameraPos.x - (be.getPos().getX() + 0.5 + cx), dy = cameraPos.y - (be.getPos().getY() + h),
				dz = cameraPos.z - (be.getPos().getZ() + 0.5 + cz);
		double half = e == null ? 0 : Math.max(e.width(), e.depth()) / 2;
		double d = Math.max(0, Math.sqrt(dx * dx + dy * dy + dz * dz) - half);
		state.squaredDistance = d * d;
		state.seconds = DoorClientClock.now(be.getWorld(), tickProgress) / 20.0;
		state.phase = be.phase();
		state.night = be.getWorld() == null ? 0 : GhostShips.night(be.getWorld().getTimeOfDay());
	}

	@Override
	public boolean rendersOutsideBoundingBox() {
		return true;
	}

	@Override
	public int getRenderDistance() {
		return (int) Math.ceil(settings().renderDistance + 64);
	}

	@Override
	public void render(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState cameraState) {
		TentType type = state.type;
		if (type == null || RenderStats.skip) {
			return;
		}
		WreckSettings s = settings();
		if (state.squaredDistance > s.renderDistance * s.renderDistance) {
			return;
		}
		WreckTypes.Ship ship = WreckTypes.shipOf(type);
		WreckTypes.Variant variant = WreckTypes.variantOf(type);
		if (ship == null || variant == null || !WreckTypes.available(type)) {
			return;
		}
		WreckTypes.Ghost ghost = WreckTypes.ghostOf(type);
		WreckModels.Entry entry = WreckModels.get(ship.id());
		if (entry == null) {
			waitingFrames++;
			return;
		}
		BbModel model = entry.model();
		int textures = model.textureCount();
		Identifier[] ids = new Identifier[textures];
		for (int t = 0; t < textures; t++) {
			ids[t] = WreckModels.texture(entry, variant, ghost, t);
			if (ids[t] == null) {
				waitingFrames++;
				return; // a texture still being made: drawn whole a moment later
			}
		}
		WreckRig wrig = entry.rig();
		NecroRig rig = wrig.rig;
		List<BbModel.Bone> others = wrig.hiddenFor(variant);
		boolean detailed = state.squaredDistance < s.detailDistance * s.detailDistance;
		boolean animate = s.animation && rig.animated() && state.squaredDistance < s.animationDistance * s.animationDistance;
		int[] shown = new int[rig.flips.size()];
		for (int f = 0; f < shown.length; f++) {
			NecroRig.Flip flip = rig.flips.get(f);
			shown[f] = NecroAnimation.flipFrame(state.seconds, NecroAnimation.bonePhase(state.phase, flip.number), flip.frames.length, animate);
		}
		matrices.push();
		matrices.translate(0.5, 0, 0.5);
		TentType.Box extent = type.extent(state.quarter);
		float grow = (float) rig.margin() + 1f;
		RenderStats.cells++;
		if (!RenderCulling.visible(matrices.peek().getPositionMatrix(), (float) extent.x0() - grow, (float) extent.y0() - grow, (float) extent.z0() - grow,
				(float) extent.x1() + grow, (float) extent.y1() + grow, (float) extent.z1() + grow)) {
			RenderStats.cellsCulled++;
			matrices.pop();
			return;
		}
		drawnFrames++;
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-90f * state.quarter));
		WreckPatch.Pose pose = entry.pose();
		matrices.translate(pose.ox(), pose.oy() - pose.bury(), pose.oz());
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees((float) pose.yaw()));
		matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees((float) pose.pitch()));
		matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees((float) pose.roll()));
		// a ghost ship's wreck gives off its own pale light at night, like the ghost ship
		int self = ghost != null ? Math.round(GhostShips.NIGHT_SELF_LIGHT * (float) state.night) : 0;
		int light = self > 0 ? LightmapTextureManager.pack(Math.max(self, LightmapTextureManager.getBlockLightCoordinates(state.lightmapCoordinates)),
				LightmapTextureManager.getSkyLightCoordinates(state.lightmapCoordinates)) : state.lightmapCoordinates;
		int glow = LightmapTextureManager.MAX_LIGHT_COORDINATE;
		for (int t = 0; t < textures; t++) {
			int tex = t;
			RenderLayer layer = RenderLayers.entityCutoutNoCull(ids[t]);
			queue.submitCustom(matrices, layer, (e, vertices) -> {
				long t0 = System.nanoTime();
				BbModel.Pose bp = model.scratchPose();
				hideCommon(model, bp, wrig, others, shown, detailed);
				if (animate) {
					for (BbModel.Bone b : rig.roots) {
						model.hide(bp, b);
					}
				}
				model.render(bp, textures > 1 ? tex : -1, emitter.begin(e, vertices, light, light, glow, true, RenderCulling.active(), true));
				RenderStats.emitNanos += System.nanoTime() - t0;
			});
		}
		if (animate) {
			animatedFrames++;
			for (int i = 0; i < rig.parts.size(); i++) {
				NecroRig.Part p = rig.parts.get(i);
				if (p.flip >= 0 && shown[p.flip] != p.frame) {
					continue;
				}
				int[] used = i < wrig.partTextures.size() ? wrig.partTextures.get(i) : new int[0];
				if (used.length == 0) {
					continue;
				}
				matrices.push();
				for (int a : p.ancestors) {
					NecroRenderer.move(matrices, rig.parts.get(a), state.seconds, state.phase);
				}
				NecroRenderer.move(matrices, p, state.seconds, state.phase);
				int tint = p.glow < 0 ? 0xFFFFFFFF : NecroAnimation.tint(NecroRenderer.brightness(rig.parts.get(p.glow), state.seconds, state.phase));
				for (int tex : used) {
					queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(ids[tex]), (e, vertices) -> {
						BbModel.Pose bp = model.scratchPose();
						hideCommon(model, bp, wrig, others, shown, detailed);
						for (int d : p.descendants) {
							model.hide(bp, rig.parts.get(d).bone);
						}
						model.renderPart(bp, p.bone, textures > 1 ? tex : -1,
								emitter.begin(e, vertices, light, light, glow, true, RenderCulling.active(), true, 0xFFFFFFFF, tint));
					});
				}
				matrices.pop();
			}
		}
		if (ghost != null) {
			BbModel glowModel = WreckModels.glow(ghost);
			int alpha = Math.round(255 * Math.max(0f, Math.min(1f, GhostShips.glowAlpha(state.night, state.seconds + state.phase))));
			if (glowModel != null && alpha > 0) {
				int color = (alpha << 24) | 0xFFFFFF;
				Identifier mask = WreckModels.glowTexture(ghost);
				queue.submitCustom(matrices, RenderLayers.entityTranslucentEmissive(mask), (e, vertices) -> {
					BbModel.Pose bp = glowModel.scratchPose();
					int full = LightmapTextureManager.MAX_LIGHT_COORDINATE;
					glowModel.render(bp, -1, emitter.begin(e, vertices, full, full, full, true, RenderCulling.active(), true, color));
				});
			}
		}
		matrices.pop();
	}

	private static final MeshEmitter PREVIEW = new MeshEmitter();

	/**
	 * The placement preview of a wreck (1.38.0, {@code WreckPreview}): the whole wreck, posed, drawn translucent in a tint
	 * (green where it fits, red where it does not), its details left out; {@code matrices} already at the anchor block's
	 * corner. Nothing while its model or textures are being made. Returns whether something was drawn.
	 */
	public static boolean renderPreview(MatrixStack matrices, OrderedRenderCommandQueue queue, TentType type, int quarter, int color) {
		WreckTypes.Ship ship = WreckTypes.shipOf(type);
		WreckTypes.Variant variant = WreckTypes.variantOf(type);
		if (ship == null || variant == null || !WreckTypes.available(type)) {
			return false;
		}
		WreckModels.Entry entry = WreckModels.get(ship.id());
		if (entry == null) {
			return false;
		}
		BbModel model = entry.model();
		WreckTypes.Ghost ghost = WreckTypes.ghostOf(type);
		int textures = model.textureCount();
		Identifier[] ids = new Identifier[textures];
		for (int t = 0; t < textures; t++) {
			ids[t] = WreckModels.texture(entry, variant, ghost, t);
			if (ids[t] == null) {
				return false;
			}
		}
		List<BbModel.Bone> others = entry.rig().hiddenFor(variant);
		matrices.push();
		matrices.translate(0.5, 0, 0.5);
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-90f * quarter));
		WreckPatch.Pose pose = entry.pose();
		matrices.translate(pose.ox(), pose.oy() - pose.bury(), pose.oz());
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees((float) pose.yaw()));
		matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees((float) pose.pitch()));
		matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees((float) pose.roll()));
		int full = LightmapTextureManager.MAX_LIGHT_COORDINATE;
		for (int t = 0; t < textures; t++) {
			int tex = t;
			queue.submitCustom(matrices, RenderLayers.entityTranslucent(ids[t]), (e, vertices) -> {
				BbModel.Pose bp = model.scratchPose();
				hideCommon(model, bp, entry.rig(), others, new int[0], false);
				model.render(bp, textures > 1 ? tex : -1, PREVIEW.begin(e, vertices, full, full, full, true, RenderCulling.active(), true, color));
			});
		}
		matrices.pop();
		return true;
	}

	/** Hides, in a pass's pose, the other variants' bones, the frames not shown now and (far away) the details and the rigging. */
	private static void hideCommon(BbModel model, BbModel.Pose pose, WreckRig wrig, List<BbModel.Bone> others, int[] shown, boolean detailed) {
		for (BbModel.Bone b : others) {
			model.hide(pose, b);
		}
		NecroRig rig = wrig.rig;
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
			for (BbModel.Bone b : wrig.far) {
				model.hide(pose, b);
			}
		}
	}
}
