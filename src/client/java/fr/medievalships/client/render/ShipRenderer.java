package fr.medievalships.client.render;

import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.state.CameraRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.RotationAxis;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.core.Ships;
import fr.medievalships.entity.ShipEntity;
import fr.medievalships.client.render.ShipModels.Visual;

/**
 * Renders the Blockbench model of a ship type with its animations: rowing (speed dependent,
 * fading out when the ship stops), wind in the sails, sails furled at rest, rudder / steering
 * oars, flags and streamers, swinging lanterns and slack ropes, plus a light rocking on the waves. Animations a model does not
 * have are skipped. All animation inputs come from synced entity state, so
 * every player sees the same thing.
 */
public class ShipRenderer extends EntityRenderer<ShipEntity, ShipRenderState> {
	/** Block light of the rooms of a vessel (its electric lamps). */
	private static final int INTERIOR_BLOCK_LIGHT = 13;
	/** The furniture of the rooms is drawn within this distance of the camera. */
	private static final double DECOR_DISTANCE = 48.0;
	/** The rooms (walls, furniture, fittings) are drawn within this distance; beyond, only the hull. */
	private static final double INTERIOR_DISTANCE = 48.0;
	/** Small exterior details (rivets, rails, windows) are drawn within this distance. */
	private static final double DETAIL_DISTANCE = 80.0;
	private static final String[] INTERIOR_BONES = {"rooms", "furniture", "fittings"};
	/** Animation of door k of a vessel with rooms: {@code door_<k>}, played from 0 (closed) to 1 (open). */
	private static final String[] DOOR_ANIMATIONS = new String[fr.medievalships.core.InteriorGrid.MAX_DOORS];

	static {
		for (int k = 0; k < DOOR_ANIMATIONS.length; k++) {
			DOOR_ANIMATIONS[k] = "door_" + k;
		}
	}
	/**
	 * The murky sea seen through the glass from the rooms of a submerged vessel: veils of sea water,
	 * one behind the other, outside the hull (only drawn while the camera is in its dry rooms under
	 * the water). Each veil: x0, x1, y0, y1, z0, z1 (ship-local), the planes along x on both sides and
	 * across z ahead of the wheelhouse.
	 */
	private static final int MURK_LAYERS = 6;
	private static final float MURK_STEP = 2.5f;
	private static final int MURK_COLOR = 0x1C3CC8; // the clear blue of the sea seen by a swimmer
	private static final int MURK_ALPHA = 26;
	/** The plain white texel of the Nautilus texture (region "murk" of tools/nautilus_texture.py). */
	private static final float MURK_U = 420f / 512f, MURK_V = 100f / 512f;
	/** A painting is drawn this far in front of the centre of its frame's canvas. */
	private static final float PAINTING_OFFSET = 0.062f;
	/** Beyond this distance the thin rigging and the guns (sub-pixel things) are left out too (1.29.0). */
	private static final double FAR_DISTANCE = 2 * DETAIL_DISTANCE;
	private static final String[] FAR_BONES = {"ropes", "guns"};
	private final Visual visual;
	/** The look of a ghost ship (1.35.0), or null for every other vessel (drawn exactly as before). */
	private final ShipModels.Ghost ghost;
	/** Writes the model's quads to the vertex consumer (reused by every command of this renderer, render thread). */
	private final MeshEmitter emitter = new MeshEmitter();

	public ShipRenderer(EntityRendererFactory.Context context, Visual visual) {
		super(context);
		this.visual = visual;
		this.ghost = ShipModels.ghost(visual);
		this.shadowRadius = 0f;
	}

	/**
	 * What the poses of a frame are built from, copied out of the render state when the commands are submitted (they run
	 * later, after other entities may have filled their state).
	 */
	private record PoseInputs(float oarTime, float oarWeight, float wheel, float sail, float age, float helm, float climb, float[] doors,
			boolean decorDrawn, EmbeddedDecor decor, boolean farInterior, boolean farDetail, boolean farAway, float shutters, float airlockWater,
			boolean floodlight, String boatHidden) {
	}

	/**
	 * The model's pose of this frame (its scratch pose): every animation from the synced state, the bones hidden by
	 * distance, the doors and fittings of a vessel with rooms, the ship's boat when it is on the water. The same for
	 * every pass of a vessel (a ghost ship's passes included), so that they all draw the same picture.
	 */
	private static BbModel.Pose pose(BbModel model, PoseInputs in, boolean fx) {
		BbModel.Pose pose = model.scratchPose();
		pose.fxPass = fx;
		float[] doors = in.doors();
		float sail = in.sail(), age = in.age(), wheel = in.wheel();
		model.apply(pose, "row", in.oarTime(), in.oarWeight());
		model.apply(pose, "paddle", wheel, 1f);
		model.apply(pose, "sail_wind", age, sail);
		model.apply(pose, "sail_furl", 1f - sail, 1f);
		model.apply(pose, "steer", in.helm() + 1f, 1f);
		model.apply(pose, "flag_wave", age, 1f);
		model.apply(pose, "streamer_wave", age, 1f);
		model.apply(pose, "lantern_sway", age, 1f);
		model.apply(pose, "rope_sway", age, 1f);
		model.apply(pose, "propeller", wheel, 1f);
		model.apply(pose, "engine", wheel, 1f);
		model.apply(pose, "elevator", in.climb() + 1f, 1f);
		if (doors != null) {
			for (int k = 0; k < doors.length; k++) {
				model.apply(pose, DOOR_ANIMATIONS[k], doors[k], 1f);
			}
		}
		EmbeddedDecor decor = in.decor();
		if (in.decorDrawn()) {
			for (String bone : decor.hidden) {
				model.hide(pose, bone);
			}
		}
		if (in.farInterior()) {
			for (String bone : INTERIOR_BONES) {
				model.hide(pose, bone);
			}
			if (decor != null) {
				for (fr.medievalships.core.InteriorDecor.Block blk : decor.blocks) {
					model.hide(pose, blk.fallback());
				}
			}
		}
		if (in.farDetail()) {
			model.hide(pose, "detail");
		}
		if (in.farAway()) {
			for (String bone : FAR_BONES) {
				model.hide(pose, bone);
			}
		}
		if (doors != null) {
			boolean floodlight = in.floodlight();
			model.apply(pose, "shutters", in.shutters(), 1f);
			model.apply(pose, "airlock_water", in.airlockWater(), 1f);
			model.hide(pose, floodlight ? "lens_off" : "fx_beam");
			if (!floodlight) {
				model.hide(pose, "fx_lens");
			}
			if (in.airlockWater() < 0.01f) {
				model.hide(pose, "fx_airlock");
			}
		}
		if (in.boatHidden() != null) {
			model.hide(pose, in.boatHidden()); // the ship's boat is on the water
		}
		return pose;
	}

	/**
	 * A ghost ship's own passes (1.35.0), after its cutout pass (the model without its sails): the sails alone
	 * ({@link BbModel#solo}) in a translucent layer, their partial alpha blended, lit as the rest; then, if it has an
	 * emissive mask, the faces that mask shines on ({@link ShipModels#glowModel}) in an emissive layer at full
	 * brightness, its alpha the mask's times the pulse ({@code glow}). Same pose, matrices, culling of the baked cells and
	 * back faces as the model itself.
	 */
	private void renderGhost(BbModel model, PoseInputs in, MatrixStack matrices, OrderedRenderCommandQueue queue, int light, int lit, int glowLight,
			boolean glowShines, float glow, float night) {
		Identifier texture = visual.textures().get(0);
		java.util.List<String> sails = ghost.translucent();
		if (!sails.isEmpty()) {
			queue.submitCustom(matrices, RenderLayers.entityTranslucent(texture), (entry, vertices) -> {
				long t0 = System.nanoTime();
				BbModel.Pose pose = pose(model, in, false);
				for (String bone : sails) {
					model.solo(pose, bone);
				}
				MeshEmitter sink = emitter.begin(entry, vertices, light, lit, glowLight, glowShines, RenderCulling.active(), true);
				model.render(pose, -1, sink);
				RenderStats.emitNanos += System.nanoTime() - t0;
			});
		}
		BbModel glowModel = ShipModels.glowModel(visual);
		int alpha = Math.round(255 * Math.max(0f, Math.min(1f, glow)));
		// at night (1.35.1) the mask is laid a second time over itself: its faint texels become clearly lit and the bright
		// ones saturate (1 - (1 - a)^2), so the ship glows in the dark; by day one layer only, discreet
		int layers = night > 0.25f ? 2 : 1;
		for (int k = 0; k < layers && glowModel != null && alpha > 0; k++) {
			int a = k == 0 ? alpha : Math.round(alpha * Math.min(1f, night));
			int color = (a << 24) | 0xFFFFFF;
			queue.submitCustom(matrices, RenderLayers.entityTranslucentEmissive(ghost.glow()), (entry, vertices) -> {
				long t0 = System.nanoTime();
				BbModel.Pose pose = pose(glowModel, in, false);
				int full = LightmapTextureManager.MAX_LIGHT_COORDINATE;
				MeshEmitter sink = emitter.begin(entry, vertices, full, full, full, true, RenderCulling.active(), true, color);
				glowModel.rigidGroups = !Rendu149.legacy; // 1.49.0 (équipe O2)
				glowModel.render(pose, -1, sink);
				RenderStats.emitNanos += System.nanoTime() - t0;
			});
		}
	}

	@Override
	public ShipRenderState createRenderState() {
		return new ShipRenderState();
	}

	@Override
	public void updateRenderState(ShipEntity entity, ShipRenderState state, float tickProgress) {
		super.updateRenderState(entity, state, tickProgress);
		state.yaw = MathHelper.lerpAngleDegrees(tickProgress, entity.lastTickYaw(), entity.getYaw());
		state.oarTime = MathHelper.lerp(tickProgress, entity.lastOarPhase, entity.oarPhase);
		state.oarWeight = MathHelper.lerp(tickProgress, entity.lastOarWeight, entity.oarWeight);
		state.wheelTime = MathHelper.lerp(tickProgress, entity.lastWheelPhase, entity.wheelPhase);
		state.sailOpen = MathHelper.lerp(tickProgress, entity.lastSailOpen, entity.sailOpen);
		state.helm = MathHelper.lerp(tickProgress, entity.lastHelmVisual, entity.helmVisual);
		state.speed = entity.syncedSpeed();
		state.rockTime = entity.rockTime + tickProgress * 0.05f;
		state.rockScale = entity.config().waveRocking * visual.rocking() * (entity.config().flight != null ? entity.config().flight.sway : 1.0);
		state.climb = MathHelper.lerp(tickProgress, entity.lastClimbVisual, entity.climbVisual);
		state.aircraft = entity.config().flight != null;
		state.bank = MathHelper.lerp(tickProgress, entity.lastBankVisual, entity.bankVisual);
		state.bankPivotY = (float) entity.geometry().hull().mainDeckY;
		state.gangplank = entity.gangplank();
		if (state.gangplank != null) {
			double ticks = entity.gangplankTicks(tickProgress);
			fr.medievalships.core.Gangplank.State gp = entity.gangplankState();
			state.gangplankState = gp;
			state.gangplankTicks = ticks;
			state.gangplankTarget = entity.gangplankTarget();
			state.gangplankLever = (float) fr.medievalships.core.Gangplank.leverPosition(gp, ticks);
			state.gangplankOut = gp.out();
		}
		fr.medievalships.core.ShipBoats.Spec boat = entity.boatSpec();
		state.boatHidden = boat != null && entity.toggle(fr.medievalships.core.ShipBoats.AWAY_BIT) ? boat.bone() : null;
		state.moored = MathHelper.lerp(tickProgress, entity.lastGangplankMoor, entity.gangplankMoor);
		state.rockScale *= 1.0 - state.moored;
		if (ghost != null) {
			// a slow pulse of the glow, stronger at night (each client's own time of day)
			double night = fr.medievalships.core.GhostShips.night(entity.getEntityWorld().getTimeOfDay());
			state.ghostNight = (float) night;
			state.ghostGlow = fr.medievalships.core.GhostShips.glowAlpha(night, state.age / 20.0 + entity.getId() * 0.37);
		}
		state.interiorLight = entity.geometry().interior() != null;
		if (state.interiorLight) {
			for (int k = 0; k < state.doors.length; k++) {
				state.doors[k] = MathHelper.lerp(tickProgress, entity.lastDoorVisual[k], entity.doorVisual[k]);
			}
			state.shutters = MathHelper.lerp(tickProgress, entity.lastShutterVisual, entity.shutterVisual);
			state.airlockWater = MathHelper.lerp(tickProgress, entity.lastAirlockVisual, entity.airlockVisual);
			state.floodlight = entity.toggle(Ships.NautilusLayout.FLOODLIGHT_ON);
			state.lightsOff = entity.toggle(Ships.NautilusLayout.LIGHTS_OFF);
			net.minecraft.client.render.Camera camera = net.minecraft.client.MinecraftClient.getInstance().gameRenderer.getCamera();
			state.murk = camera != null && entity.squaredDistanceTo(camera.getCameraPos()) < 80 * 80 && ShipFog.inDryRoomUnderWater(camera);
		}
	}

	@Override
	protected Box getBoundingBox(ShipEntity entity) {
		// the entity box is tiny; cull with the whole hull and masts
		return entity.getBoundingBox().expand(visual.cullRadius(), visual.cullHeight(), visual.cullRadius());
	}

	@Override
	public void render(ShipRenderState state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState cameraState) {
		BbModel model = RenderStats.skip ? null : ShipModels.get(visual);
		if (model != null) {
			matrices.push();
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-state.yaw));
			double rock = state.rockScale;
			float t = state.rockTime;
			// a ship heels with the helm; an aircraft banks into its turns instead (FlightConfig.bankAngle, see Flight.bankLimit)
			float heel = state.aircraft ? 0f : state.helm * Math.min(1f, Math.abs(state.speed) / 6f) * 2.5f;
			matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees((float) (Math.sin(t * 0.9) * 0.45 * rock)));
			matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees((float) (Math.sin(t * 0.63) * 0.9 * rock) + heel));
			if (state.aircraft && state.bank != 0f) {
				// about the fore-and-aft axis at deck height: the deck one walks on hardly moves (visual only)
				matrices.translate(0, state.bankPivotY, 0);
				matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(state.bank));
				matrices.translate(0, -state.bankPivotY, 0);
			}
			matrices.translate(0, Math.sin(t * 1.1) * 0.03 * rock, 0);
			if (visual.hover() > 0f && state.moored < 1f) {
				// floating in the air: a slow bob (two beats so it never looks mechanical); only the drawing moves
				matrices.translate(0, (Math.sin(t * 0.9) * 0.8 + Math.sin(t * 0.37 + 1.3) * 0.2) * visual.hover() * (1f - state.moored), 0);
			}

			float oarTime = state.oarTime, oarWeight = state.oarWeight, sail = state.sailOpen, wheel = state.wheelTime;
			float helm = state.helm, age = state.age / 20f, climb = state.climb;
			float[] doors = state.interiorLight ? state.doors : null;
			EmbeddedDecor decor = state.interiorLight ? EmbeddedDecor.of(visual.type()) : null;
			boolean decorDrawn = decor != null && state.squaredDistanceToCamera < DECOR_DISTANCE * DECOR_DISTANCE;
			boolean farInterior = state.interiorLight && state.squaredDistanceToCamera > INTERIOR_DISTANCE * INTERIOR_DISTANCE;
			boolean farDetail = state.squaredDistanceToCamera > DETAIL_DISTANCE * DETAIL_DISTANCE;
			boolean farAway = state.squaredDistanceToCamera > FAR_DISTANCE * FAR_DISTANCE;
			// a ghost ship (1.35.1) gives off its own pale light at night: never darker than this block light, so its
			// spectral hull stands out of the dark instead of sinking into it
			int self = ghost != null ? Math.round(fr.medievalships.core.GhostShips.NIGHT_SELF_LIGHT * state.ghostNight) : 0;
			int light = self > 0
					? LightmapTextureManager.pack(Math.max(self, LightmapTextureManager.getBlockLightCoordinates(state.light)),
							LightmapTextureManager.getSkyLightCoordinates(state.light))
					: state.light;
			// the rooms of a vessel are lit by its own lamps, even deep under the sea (unless they are switched off)
			boolean lampsOn = state.interiorLight && !state.lightsOff;
			int lit = lampsOn
					? LightmapTextureManager.pack(Math.max(INTERIOR_BLOCK_LIGHT, LightmapTextureManager.getBlockLightCoordinates(light)),
							LightmapTextureManager.getSkyLightCoordinates(light))
					: light;
			int glowLight = state.interiorLight && state.lightsOff ? light : LightmapTextureManager.MAX_LIGHT_COORDINATE;
			boolean glowShines = !(state.interiorLight && state.lightsOff);
			float shutters = state.shutters, airlockWater = state.airlockWater;
			boolean floodlight = state.floodlight;
			String boatHidden = state.boatHidden;
			boolean effects = state.interiorLight && model.hasEffects();
			PoseInputs in = new PoseInputs(oarTime, oarWeight, wheel, sail, age, helm, climb, doors, decorDrawn, decor, farInterior, farDetail, farAway,
					shutters, airlockWater, floodlight, boatHidden);
			java.util.List<String> ghostSails = ghost == null ? null : ghost.translucent();
			// pass 0: the model; pass 1: its translucent effects (projector beam, water of the airlock)
			for (int pass = 0; pass < (effects ? 2 : 1); pass++) {
			boolean fx = pass == 1;
			for (int tex = 0; tex < model.textureCount() && tex < visual.textures().size(); tex++) {
				int texture = tex;
				RenderLayer layer = fx ? RenderLayers.entityTranslucent(visual.textures().get(tex))
						: RenderLayers.entityCutoutNoCull(visual.textures().get(tex));
				queue.submitCustom(matrices, layer, (entry, vertices) -> {
					long t0 = System.nanoTime();
					BbModel.Pose pose = pose(model, in, fx);
					if (ghostSails != null) {
						for (String bone : ghostSails) {
							model.hide(pose, bone); // a ghost ship's sails: drawn in its translucent pass (renderGhost)
						}
					}
					// the glowing faces (lit windows, lanterns, fires) shine whatever way they face: an up normal keeps the
					// entity shading at 1 (their real side normal darkened them to about x 0.5 to x 0.75 on the flanks);
					// the effects pass keeps both faces of its translucent beams and water
					MeshEmitter sink = emitter.begin(entry, vertices, light, lit, fx ? LightmapTextureManager.MAX_LIGHT_COORDINATE : glowLight,
							fx || glowShines, RenderCulling.active(), !fx);
					model.rigidGroups = !Rendu149.legacy; // 1.49.0 (équipe O2): its animated bones and what they carry baked in their frame (ShipRigidGroupTest)
					model.render(pose, visual.textures().size() > 1 ? texture : -1, sink);
					RenderStats.staticQuadsBaked = BbModel.bakedQuads;
					RenderStats.emitNanos += System.nanoTime() - t0;
				});
			}
			}
			// a ghost ship (1.35.0): its sails in a translucent pass, then its emissive mask over the model
			if (ghost != null) {
				renderGhost(model, in, matrices, queue, light, lit, glowLight, glowShines, state.ghostGlow, state.ghostNight);
			}
			// the boarding gangplank, its lever, chains and stairs (a variant has its base ship's: looked up by the base's id)
			if (state.gangplank != null) {
				GangplankRenderer.render(state, visual.type().baseId(), ShipModels.gangplankTexture(visual), matrices, queue, light, farDetail);
			}
			// the side ladders (1.30.0), a baked mesh
			if (!farAway) {
				LadderRenderer.render(visual.type(), ShipModels.gangplankTexture(visual), matrices, queue, light);
			}
			// the murky sea behind the glass, seen from the rooms under water
			if (state.murk && !visual.textures().isEmpty()) {
				submitMurk(matrices, queue, visual.textures().get(0), LightmapTextureManager.MAX_LIGHT_COORDINATE);
			}
			// vanilla paintings in their gilded frames
			if (decorDrawn) {
				for (fr.medievalships.core.InteriorDecor.Painting p : decor.paintings) {
					submitPainting(matrices, queue, p, lit);
				}
			}
			// furniture from the decoration mods, drawn where it stands in the rooms
			if (decorDrawn) {
				for (int i = 0; i < decor.states.length; i++) {
					if (decor.states[i] == null) {
						continue;
					}
					fr.medievalships.core.InteriorDecor.Block b = decor.blocks.get(i);
					matrices.push();
					matrices.translate(b.x(), b.y(), b.z());
					matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(b.yaw()));
					if (b.scale() != 1f) {
						matrices.scale(b.scale(), b.scale(), b.scale());
					}
					matrices.translate(-0.5, 0, -0.5);
					// 1.49.0 (équipe O2): a piece of furniture out of the frame's view is not submitted (the same picture)
					if (Rendu149.blockOutOfView(matrices)) {
						matrices.pop();
						continue;
					}
					queue.submitBlock(matrices, decor.states[i], b.glow() && lampsOn ? glowLight : lit, OverlayTexture.DEFAULT_UV, 0);
					RenderStats.decorBlocks++;
					matrices.pop();
				}
			}
			matrices.pop();
		}
		super.render(state, matrices, queue, cameraState);
	}

	/** Veils of murky sea water outside the hull, along both sides and ahead of the wheelhouse. */
	private static void submitMurk(MatrixStack matrices, OrderedRenderCommandQueue queue, Identifier texture, int light) {
		RenderLayer layer = RenderLayers.entityTranslucent(texture);
		int color = (MURK_ALPHA << 24) | MURK_COLOR;
		float casing = (float) Ships.NautilusLayout.CASING_TOP_Y;
		queue.submitCustom(matrices, layer, (entry, vertices) -> {
			for (int k = 0; k < MURK_LAYERS; k++) {
				float d = k * MURK_STEP;
				for (int side = -1; side <= 1; side += 2) {
					float x = side * (7.4f + d);
					murkQuad(entry, vertices, color, light, new float[] {x, -8, -48}, new float[] {x, -8, 48}, new float[] {x, 16, 48},
							new float[] {x, 16, -48}, side);
				}
				float z = 23.2f + d;
				murkQuad(entry, vertices, color, light, new float[] {-8, casing + 0.1f, z}, new float[] {8, casing + 0.1f, z},
						new float[] {8, casing + 8, z}, new float[] {-8, casing + 8, z}, 0);
			}
		});
	}

	private static void murkQuad(MatrixStack.Entry entry, net.minecraft.client.render.VertexConsumer vertices, int color, int light,
			float[] a, float[] b, float[] c, float[] d, int side) {
		for (float[] p : new float[][] {a, b, c, d, d, c, b, a}) { // both windings: seen from either side
			vertices.vertex(entry, p[0], p[1], p[2])
					.color(color)
					.texture(MURK_U, MURK_V)
					.overlay(OverlayTexture.DEFAULT_UV)
					.light(light)
					.normal(entry, side == 0 ? 0f : -side, 0f, side == 0 ? -1f : 0f);
		}
	}

	/** A vanilla painting: its texture on the canvas, just in front of the canvas of its frame. */
	private static void submitPainting(MatrixStack matrices, OrderedRenderCommandQueue queue, fr.medievalships.core.InteriorDecor.Painting p,
			int light) {
		float nx = (float) p.nx(), nz = (float) p.nz();
		float rx = nz, rz = -nx; // to the right of someone facing the wall
		float hw = (float) p.w() / 2f, hh = (float) p.h() / 2f;
		float cx = (float) p.x() + nx * PAINTING_OFFSET, cy = (float) p.y(), cz = (float) p.z() + nz * PAINTING_OFFSET;
		float[] xs = {cx - rx * hw, cx + rx * hw, cx + rx * hw, cx - rx * hw};
		float[] ys = {cy - hh, cy - hh, cy + hh, cy + hh};
		float[] zs = {cz - rz * hw, cz + rz * hw, cz + rz * hw, cz - rz * hw};
		float[] us = {0f, 1f, 1f, 0f};
		float[] vs = {1f, 1f, 0f, 0f};
		RenderLayer layer = RenderLayers.entityCutoutNoCull(Identifier.ofVanilla("textures/painting/" + p.motive() + ".png"));
		queue.submitCustom(matrices, layer, (entry, vertices) -> {
			for (int k = 0; k < 4; k++) {
				vertices.vertex(entry, xs[k], ys[k], zs[k])
						.color(0xFFFFFFFF)
						.texture(us[k], vs[k])
						.overlay(OverlayTexture.DEFAULT_UV)
						.light(light)
						.normal(entry, nx, 0f, nz);
			}
		});
	}
}
