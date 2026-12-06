package fr.medievalships.client.render;

import java.util.ArrayList;
import java.util.List;

import org.jetbrains.annotations.Nullable;

import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.WorldRenderer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.entity.state.EntityRenderState;
import net.minecraft.client.render.state.CameraRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.entity.Entity;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.RotationAxis;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.CaravanRig;
import fr.medievalships.client.model.HorseRig;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseGait;
import fr.medievalships.data.ConfigManager;

/**
 * Draws a caravan and its horse (1.42.0), in the body's frame (its model's: +Z forward): the body with its procedural
 * animation ({@link CaravanRig}: wheels, front axle steered by the articulation, shafts, suspension, lanterns, fabrics...),
 * the horse in its place in the shafts with its gaits ({@link HorseGait}, cross-faded, played at the pace of the real speed),
 * its armour following its bones, and the reins from the driver's hands to the bit (slack at rest, taut at speed). Beyond the
 * settings' distances: still (no animation), then no details, then not drawn ({@link CaravanSettings}).
 */
public class CaravanRenderer extends EntityRenderer<CaravanEntity, CaravanRenderer.State> {
	private static final Identifier REINS_TEXTURE = Identifier.ofVanilla("textures/block/white_wool.png");
	/** The leather of the reins (ARGB, multiplied with the white wool). */
	private static final int REINS_COLOR = 0xFF4A3322;
	private static final int LAMPS_BLOCK_LIGHT = 13;

	private final MeshEmitter emitter = new MeshEmitter();
	private final HorseRig.TransformSink horseSink = new HorseRig.TransformSink(null);

	/** What a caravan keeps between frames for its horse (client): its gait, the clock, a pose for the bit. */
	static final class Anim {
		CaravanModels.Horse horse;
		HorseGait gait;
		BbModel.Pose bitPose;
		long lastNanos;
		float lastHorseYaw;
		double turn;
	}

	public static class State extends EntityRenderState {
		@Nullable
		CaravanType type;
		@Nullable
		CaravanSpec spec;
		float bodyYaw;
		float articulation;
		final double[] horseLocal = new double[3];
		final CaravanRig.State rig = new CaravanRig.State();
		final List<HorseGait.Layer> layers = new ArrayList<>();
		boolean animate;
		boolean details;
		int horseLight;
		@Nullable
		CaravanModels.Horse horse;
		boolean reins;
		/** Reins: the two hands and the two ends at the bit, in the body's frame; the sag at the middle. */
		final double[][] reinPoints = new double[4][3];
		double sag;
	}

	public CaravanRenderer(EntityRendererFactory.Context context) {
		super(context);
		this.shadowRadius = 0f;
	}

	@Override
	public State createRenderState() {
		return new State();
	}

	/** Culled with the whole team: its box (body and horse) and a margin for the lanterns and the horse's head. */
	@Override
	protected Box getBoundingBox(CaravanEntity entity) {
		return entity.getBoundingBox().expand(1.0);
	}

	@Override
	public void updateRenderState(CaravanEntity entity, State state, float tickProgress) {
		super.updateRenderState(entity, state, tickProgress);
		CaravanSettings s = ConfigManager.server().caravanes;
		state.type = entity.caravanType();
		state.spec = entity.spec();
		state.bodyYaw = entity.getLerpedYaw(tickProgress);
		state.articulation = entity.articulation(tickProgress);
		double[] hl = entity.horseLocal(tickProgress);
		System.arraycopy(hl, 0, state.horseLocal, 0, 3);
		double d2 = state.squaredDistanceToCamera;
		state.animate = d2 < s.animationDistance * s.animationDistance;
		state.details = d2 < s.detailDistance * s.detailDistance;
		CaravanRig.State r = state.rig;
		r.distance = state.animate ? entity.travelled(tickProgress) : 0;
		r.speed = entity.forwardSpeed();
		r.accel = entity.acceleration();
		r.turn = -entity.turnRate();
		r.articulation = state.articulation;
		r.rough = entity.roughness();
		r.time = (entity.age + tickProgress) / 20.0;
		r.details = state.details;
		r.seed = (entity.getId() % 97) * 1.37;
		ShipPose body = entity.pose(tickProgress);
		double[] hw = body.toWorld(hl[0], hl[1] + 1.0, hl[2]);
		state.horseLight = WorldRenderer.getLightmapCoordinates(entity.getEntityWorld(), BlockPos.ofFloored(hw[0], hw[1], hw[2]));
		// the horse's gait (one per caravan, advanced once per frame)
		CaravanModels.Horse horse = CaravanModels.horse();
		state.horse = horse;
		state.layers.clear();
		state.reins = false;
		if (horse == null) {
			return;
		}
		Anim a = entity.renderData instanceof Anim x ? x : null;
		if (a == null || a.horse != horse) {
			a = new Anim();
			a.horse = horse;
			CaravanModels.Horse h = horse;
			a.gait = new HorseGait(horse.speeds(), h::length, entity.getUuid().getLeastSignificantBits());
			a.bitPose = horse.model().newPose();
			a.lastNanos = System.nanoTime();
			a.lastHorseYaw = entity.horseYaw(tickProgress);
			entity.renderData = a;
		}
		long now = System.nanoTime();
		double dt = Math.min(0.25, Math.max(0, (now - a.lastNanos) / 1e9));
		a.lastNanos = now;
		float hy = entity.horseYaw(tickProgress);
		if (dt > 1e-4) {
			double turn = ShipPose.wrapDegrees(hy - a.lastHorseYaw) / (dt * 20.0);
			a.turn += (turn - a.turn) * Math.min(1, dt * 8);
		}
		a.lastHorseYaw = hy;
		if (state.animate) {
			a.gait.update(entity.forwardSpeed(), a.turn, dt);
			state.layers.addAll(a.gait.layers());
		}
		// the reins: from the driver's hands (or the bench, slack, when nobody drives) to the bit
		state.reins = s.reins && state.details;
		if (state.reins) {
			horse.rig().pose(a.bitPose, state.layers);
			double[][] bit = horse.rig().bit(a.bitPose);
			ShipPose horseFrame = new ShipPose(hl[0], hl[1], hl[2], state.articulation);
			CaravanSpec spec = entity.spec();
			double[] hands = spec.reins();
			Entity driver = entity.driver();
			double handsY = hands[1] - (driver == null ? 0.35 : 0);
			double spread = driver == null ? 0.25 : 0.17;
			state.reinPoints[0] = new double[] {hands[0] + spread, handsY, hands[2]};
			state.reinPoints[1] = new double[] {hands[0] - spread, handsY, hands[2]};
			state.reinPoints[2] = horseFrame.toWorld(bit[0][0], bit[0][1], bit[0][2]);
			state.reinPoints[3] = horseFrame.toWorld(bit[1][0], bit[1][1], bit[1][2]);
			double tension = driver == null ? 0 : Math.min(1, Math.abs(entity.forwardSpeed()) / 0.1);
			double len = Math.hypot(state.reinPoints[2][0] - state.reinPoints[0][0], state.reinPoints[2][2] - state.reinPoints[0][2]);
			state.sag = len * (0.16 - 0.14 * tension) + 0.01;
		}
	}

	@Override
	public void render(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState cameraState) {
		CaravanType type = state.type;
		if (type == null) {
			return;
		}
		CaravanModels.Body body = CaravanModels.body(type);
		int light = state.light;
		int lit = LightmapTextureManager.pack(Math.max(LAMPS_BLOCK_LIGHT, LightmapTextureManager.getBlockLightCoordinates(light)),
				LightmapTextureManager.getSkyLightCoordinates(light));
		int glow = LightmapTextureManager.MAX_LIGHT_COORDINATE;
		matrices.push();
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-state.bodyYaw));
		// the body
		if (body != null) {
			BbModel model = body.model();
			CaravanRig rig = body.rig();
			CaravanRig.State rs = copy(state.rig); // the commands run after every caravan's state is made
			boolean animate = state.animate;
			int textures = body.textures().size();
			for (int tex = 0; tex < Math.max(1, Math.min(textures, model.textureCount())); tex++) {
				int texture = textures > 1 ? tex : -1;
				queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(body.textures().get(tex)), (entry, vertices) -> {
					BbModel.Pose pose = model.scratchPose();
					if (animate) {
						rig.pose(pose, rs);
					}
					model.render(pose, texture, emitter.begin(entry, vertices, light, lit, glow, true, RenderCulling.active(), true));
				});
			}
		}
		// the horse and its armour
		CaravanModels.Horse horse = state.horse;
		if (horse != null) {
			int hlight = state.horseLight;
			List<HorseGait.Layer> layers = List.copyOf(state.layers);
			matrices.push();
			matrices.translate(state.horseLocal[0], state.horseLocal[1], state.horseLocal[2]);
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-state.articulation));
			Identifier coat = CaravanModels.coat(type, horse);
			if (coat != null) {
				queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(coat), (entry, vertices) -> {
					BbModel.Pose pose = horse.model().scratchPose();
					horse.rig().pose(pose, layers);
					horseSink.matrix = horse.rig().placement();
					horseSink.target = emitter.begin(entry, vertices, hlight, hlight, glow, true, false, true);
					horse.model().render(pose, horseSink);
				});
			}
			CaravanModels.Armor armor = CaravanModels.armor(type, horse);
			if (armor != null && !armor.fit().parts.isEmpty()) {
				HorseRig.Armor fit = armor.fit();
				int textures = armor.textures().size();
				for (int tex = 0; tex < Math.max(1, Math.min(textures, fit.model.textureCount())); tex++) {
					int texture = textures > 1 ? tex : -1;
					queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(armor.textures().get(tex)), (entry, vertices) -> {
						BbModel.Pose pose = horse.model().scratchPose();
						horse.rig().pose(pose, layers);
						BbModel.Pose armorPose = fit.model.scratchPose();
						horseSink.target = emitter.begin(entry, vertices, hlight, hlight, glow, true, false, true);
						for (int i = 0; i < fit.parts.size(); i++) {
							horseSink.matrix = horse.rig().armorTransform(pose, fit, i);
							fit.model.renderPart(armorPose, fit.parts.get(i), texture, horseSink);
						}
					});
				}
			}
			matrices.pop();
		}
		// the reins
		if (state.reins) {
			double[][] pts = new double[4][];
			for (int i = 0; i < 4; i++) {
				pts[i] = state.reinPoints[i].clone();
			}
			double sag = state.sag;
			RenderLayer layer = RenderLayers.entityCutoutNoCull(REINS_TEXTURE);
			queue.submitCustom(matrices, layer, (entry, vertices) -> {
				BbModel.QuadSink sink = emitter.begin(entry, vertices, light, light, light, false, false, false, REINS_COLOR);
				rein(sink, pts[0], pts[2], sag);
				rein(sink, pts[1], pts[3], sag);
			});
		}
		matrices.pop();
		super.render(state, matrices, queue, cameraState);
	}

	private static CaravanRig.State copy(CaravanRig.State s) {
		CaravanRig.State c = new CaravanRig.State();
		c.distance = s.distance;
		c.speed = s.speed;
		c.accel = s.accel;
		c.turn = s.turn;
		c.articulation = s.articulation;
		c.rough = s.rough;
		c.time = s.time;
		c.details = s.details;
		c.seed = s.seed;
		return c;
	}

	private static final int REIN_SEGMENTS = 10;
	private static final double REIN_WIDTH = 0.035;
	private final float[] quadPos = new float[12], quadUv = {0, 0, 1, 0, 1, 1, 0, 1}, quadNormal = {0, 1, 0};

	/** A rein: a thin strip (two crossed ribbons) along a sagging curve from the hand to the bit. */
	private void rein(BbModel.QuadSink sink, double[] a, double[] b, double sag) {
		double dx = b[0] - a[0], dz = b[2] - a[2];
		double len = Math.hypot(dx, dz);
		double sx = len > 1e-6 ? -dz / len : 1, sz = len > 1e-6 ? dx / len : 0;
		double h = REIN_WIDTH / 2;
		double[] prev = null;
		for (int i = 0; i <= REIN_SEGMENTS; i++) {
			double t = i / (double) REIN_SEGMENTS;
			double[] p = {a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - sag * 4 * t * (1 - t), a[2] + (b[2] - a[2]) * t};
			if (prev != null) {
				// flat ribbon (seen from above) then upright ribbon (seen from the side)
				strip(sink, prev, p, sx * h, 0, sz * h);
				strip(sink, prev, p, 0, h, 0);
			}
			prev = p;
		}
	}

	private void strip(BbModel.QuadSink sink, double[] p, double[] q, double ox, double oy, double oz) {
		float[] v = quadPos;
		set(v, 0, p[0] - ox, p[1] - oy, p[2] - oz);
		set(v, 1, q[0] - ox, q[1] - oy, q[2] - oz);
		set(v, 2, q[0] + ox, q[1] + oy, q[2] + oz);
		set(v, 3, p[0] + ox, p[1] + oy, p[2] + oz);
		sink.quad(v, quadUv, quadNormal, false, false, true);
	}

	private static void set(float[] v, int i, double x, double y, double z) {
		v[i * 3] = (float) x;
		v[i * 3 + 1] = (float) y;
		v[i * 3 + 2] = (float) z;
	}
}
