package fr.medievalships.client.render;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.block.PillarBlock;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.RotationAxis;

import fr.medievalships.caravan.CaravanBivouac;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCamp;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSpec;

/**
 * 1.49.0 (équipe B): what the camp of a caravan shows, drawn by the client only (nothing of it is in the world but its
 * fire): the awning unrolled from the side of the body on two poles (striped in the colour of its canvas, or of its dye,
 * and cream; its geometry from the body's boxes, {@link CaravanCamp#canvas}), its guy ropes, the stake of the horse's lead
 * and the lead to its muzzle, the cocher's log by the fire; the harness while the horse is out (the front axle as it was,
 * the shafts lowered to the ground, no reins).
 */
public final class CaravanCampView {
	private static final Identifier CANVAS = Identifier.ofVanilla("textures/block/white_wool.png");
	/** The awning's light stripes, the lead and the guy ropes (ARGB, multiplied with the white wool). */
	private static final int CREAM = 0xFFEFE6CF, LEAD = 0xFF8C6A42, GUY = 0xFFB9A37E;
	/** A stripe's width along the awning (blocks), the canvas's rows from the eave to its edge. */
	private static final double STRIPE = 0.42;
	private static final int ROWS = 4;
	/** The valance's depth at its stripes' edges and at their middle (blocks). */
	private static final double VALANCE = 0.2, VALANCE_TIP = 0.32;
	/** The poles' and the stake's thickness (a fence post's scale), the stake's height. */
	private static final float POLE = 0.6f, STAKE = 0.7f;
	/** Drawn camps this session (the gametest). */
	public static int drawn;

	private CaravanCampView() {
	}

	/** One frame's camp of a caravan (made anew each frame: the commands run after every caravan's state is made). */
	record View(CaravanCamp.Layout layout, double open, int color, boolean lead, double[] leadFrom, double[] leadTo, double stakeY, boolean log,
			double[] logAt, float logYaw, @Nullable CaravanCampPropsView.Live props) { // 1.49.2 (équipe B): its furniture
	}

	/** The culling box of a camping caravan: the awning, the fire, the horse on its lead about it; null when it does not camp. */
	@Nullable
	static Box cullBox(CaravanEntity entity) {
		if (!entity.bivouac149().active(entity)) {
			return null;
		}
		return entity.getBoundingBox().expand(8.0, 2.5, 8.0);
	}

	/**
	 * The camp of this frame, after the reins: the harness while the horse is out (the front axle where it was, the shafts on
	 * the ground, no reins), the awning's openness, the lead from its stake to the muzzle, the cocher's log.
	 */
	static void update(CaravanEntity entity, CaravanRenderer.State state, CaravanAnim a, float tickProgress) {
		CaravanBivouac b = entity.bivouac149();
		CaravanCamp.State s = b.state(entity);
		CaravanSpec spec = state.spec;
		if (!s.active() && !b.horseOut(entity) || spec == null) {
			state.camp149 = null;
			CaravanCampPropsView.update(entity, state, s, tickProgress); // 1.49.2 (équipe B): its furniture forgotten
			return;
		}
		boolean out = b.horseOut(entity);
		if (out) {
			// the harness stays as it was: the front axle steered where the horse stood, the shafts lowered as it walks clear
			float harness = entity.harnessArticulation149(tickProgress);
			state.rig.articulation = harness;
			state.reins = false;
			double[] h = CaravanMotion.horseLocal(spec, harness);
			CaravanCamp.Layout l = b.layout(entity, s.side());
			double[] clear = CaravanCamp.clearPoint(l, h, harness);
			double total = Math.max(0.5, Math.hypot(clear[0] - h[0], clear[1] - h[1]));
			double d = Math.hypot(state.horseLocal[0] - h[0], state.horseLocal[2] - h[1]);
			state.rig.shaftsDown149 = CaravanCamp.smooth(Math.max(0, Math.min(1, (d / total - 0.5) / 0.4)));
		}
		CaravanCamp.Layout l = b.layout(entity, s.side());
		long now = entity.getEntityWorld().getTime();
		int e = s.elapsed(now);
		double open = CaravanCamp.opening(s.phase(), e) + (CaravanCamp.opening(s.phase(), e + 1) - CaravanCamp.opening(s.phase(), e)) * tickProgress;
		int color = 0xFF000000 | CaravanCamp.cloth(state.type == null ? "" : state.type.id(), state.dye147);
		double stakeY = s.stakeDy8() / 8.0;
		double[] from = {l.stakeX(), stakeY + STAKE - 0.05, l.stakeZ()};
		double[] to = new double[3];
		boolean lead = false;
		CaravanModels.Horse horse = state.horse;
		if (out && horse != null && state.details) {
			BbModel.Pose pose = a.posed && a.horsePose != null ? a.horsePose : horse.model().scratchPose();
			if (!a.posed) {
				horse.rig().pose(pose, state.layers);
			}
			double[][] bit = horse.rig().bit(pose);
			ShipPose frame = new ShipPose(state.horseLocal[0], state.horseLocal[1], state.horseLocal[2], state.articulation);
			to = frame.toWorld((bit[0][0] + bit[1][0]) / 2, (bit[0][1] + bit[1][1]) / 2 - 0.04, (bit[0][2] + bit[1][2]) / 2);
			lead = true;
		}
		boolean log = s.fire() && s.phase() == CaravanCamp.UP && state.details;
		double[] logAt = new double[3];
		float logYaw = 0;
		if (log) {
			CaravanSpec.Seat seat = b.fireSeat(entity);
			logAt = new double[] {seat.x(), seat.y() - CaravanBivouac.SEAT_HEIGHT, seat.z()};
			logYaw = seat.yaw();
		}
		CaravanCampPropsView.Live props = CaravanCampPropsView.update(entity, state, s, tickProgress); // 1.49.2 (équipe B): its furniture
		state.camp149 = new View(l, open, color, lead, from, to, stakeY, log, logAt, logYaw, props);
	}

	/** Draws the camp (the body's frame). */
	static void draw(CaravanRenderer.State state, MatrixStack matrices, OrderedRenderCommandQueue queue, int light) {
		View v = state.camp149;
		if (v == null) {
			return;
		}
		drawn++;
		CaravanCamp.Layout l = v.layout();
		double open = v.open();
		if (open > 0.002) {
			queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(CANVAS), (entry, vc) -> {
				long t0 = System.nanoTime();
				awning(vc, entry, l, open, v.color(), light);
				CaravanRenderStats.nanos += System.nanoTime() - t0;
			});
			double[] edge = CaravanCamp.frontEdge(l, open);
			BlockState post = Blocks.SPRUCE_FENCE.getDefaultState();
			double inset = 0.12;
			for (double z : new double[] {l.z0() + inset, l.z1() - inset}) {
				matrices.push();
				matrices.translate(edge[0], 0, z);
				matrices.scale(POLE, (float) Math.max(0.05, edge[1] + 0.06), POLE);
				matrices.translate(-0.5f, 0, -0.5f);
				queue.submitBlock(matrices, post, light, OverlayTexture.DEFAULT_UV, 0);
				matrices.pop();
			}
		}
		// the stake of the lead
		matrices.push();
		matrices.translate(l.stakeX(), v.stakeY(), l.stakeZ());
		matrices.scale(POLE, STAKE, POLE);
		matrices.translate(-0.5f, 0, -0.5f);
		queue.submitBlock(matrices, Blocks.SPRUCE_FENCE.getDefaultState(), light, OverlayTexture.DEFAULT_UV, 0);
		matrices.pop();
		if (v.lead() || open > 0.95) {
			queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(CANVAS), (entry, vc) -> {
				if (v.lead()) {
					double[] a = v.leadFrom(), b = v.leadTo();
					double len = Math.sqrt(sq(b[0] - a[0]) + sq(b[1] - a[1]) + sq(b[2] - a[2]));
					double slack = Math.max(0, CaravanCamp.LEAD + 0.8 - len);
					double sag = Math.min(Math.min(a[1], b[1]) - v.stakeY() - 0.04, 0.08 + slack * 0.35);
					rope(vc, entry, a, b, Math.max(0.02, sag), 0.045, LEAD, light);
				}
				if (open > 0.95) {
					double[] edge = CaravanCamp.frontEdge(l, open);
					double s = l.side();
					for (double z : new double[] {l.z0() + 0.12, l.z1() - 0.12}) {
						double out = z < l.zMid() ? -0.7 : 0.7;
						rope(vc, entry, new double[] {edge[0], edge[1] - 0.02, z}, new double[] {edge[0] + s * 1.1, 0.02, z + out}, 0.03, 0.03, GUY, light);
					}
				}
			});
		}
		if (v.log()) {
			double[] at = v.logAt();
			BlockState log = Blocks.SPRUCE_LOG.getDefaultState().with(PillarBlock.AXIS, Direction.Axis.X);
			matrices.push();
			matrices.translate(at[0], at[1], at[2]);
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-v.logYaw()));
			matrices.scale(1.0f, 0.38f, 0.38f);
			matrices.translate(-0.5f, 0, -0.5f);
			queue.submitBlock(matrices, log, light, OverlayTexture.DEFAULT_UV, 0);
			matrices.pop();
		}
		CaravanCampPropsView.draw(v.props(), matrices, queue); // 1.49.2 (équipe B): the furniture
	}

	/** The striped canvas (sagging), its valance along the edge, the roll it unrolls from (shrinking as it opens). */
	private static void awning(VertexConsumer vc, MatrixStack.Entry e, CaravanCamp.Layout l, double open, int color, int light) {
		int cols = Math.max(2, (int) Math.round((l.z1() - l.z0()) / STRIPE));
		double[][] p = CaravanCamp.canvas(l, open, cols, ROWS);
		int w = cols + 1;
		for (int j = 0; j < ROWS; j++) {
			for (int i = 0; i < cols; i++) {
				int c = (i & 1) == 0 ? color : CREAM;
				double[] a = p[j * w + i], b = p[j * w + i + 1], cc = p[(j + 1) * w + i + 1], d = p[(j + 1) * w + i];
				float v0 = j / (float) ROWS, v1 = (j + 1) / (float) ROWS;
				quad(vc, e, a, b, cc, d, 0, v0, 1, v1, c, light);
			}
		}
		// the valance: scalloped, hanging from the edge as it opens
		double hang = Math.min(1, open * 1.3);
		for (int i = 0; i < cols; i++) {
			int c = (i & 1) == 0 ? color : CREAM;
			double[] a = p[ROWS * w + i], b = p[ROWS * w + i + 1];
			double[] a2 = {a[0], a[1] - VALANCE * hang, a[2]}, b2 = {b[0], b[1] - VALANCE * hang, b[2]};
			double[] tip = {(a[0] + b[0]) / 2, (a[1] + b[1]) / 2 - VALANCE_TIP * hang, (a[2] + b[2]) / 2};
			quad(vc, e, a, b, b2, a2, 0, 0, 1, 0.5f, c, light);
			quad(vc, e, a2, b2, tip, tip, 0, 0.5f, 1, 0.8f, c, light);
		}
		// the roll at the edge (the canvas not yet out), gone once open
		double r = 0.16 * (1 - open);
		if (r > 0.015) {
			double[] edge = CaravanCamp.frontEdge(l, open);
			int n = 8;
			for (int k = 0; k < n; k++) {
				double t0 = 2 * Math.PI * k / n, t1 = 2 * Math.PI * (k + 1) / n;
				double x0 = edge[0] + Math.cos(t0) * r, y0 = edge[1] - r + Math.sin(t0) * r;
				double x1 = edge[0] + Math.cos(t1) * r, y1 = edge[1] - r + Math.sin(t1) * r;
				quad(vc, e, new double[] {x0, y0, l.z0()}, new double[] {x1, y1, l.z0()}, new double[] {x1, y1, l.z1()}, new double[] {x0, y0, l.z1()},
						0, k / (float) n, 1, (k + 1) / (float) n, (k & 1) == 0 ? color : CREAM, light);
			}
		}
	}

	/** A rope: a thin strip (two crossed ribbons) along a sagging curve from a to b. */
	private static void rope(VertexConsumer vc, MatrixStack.Entry e, double[] a, double[] b, double sag, double width, int color, int light) {
		double dx = b[0] - a[0], dz = b[2] - a[2];
		double len = Math.hypot(dx, dz);
		double sx = len > 1e-6 ? -dz / len : 1, sz = len > 1e-6 ? dx / len : 0;
		double h = width / 2;
		int n = 10;
		double[] prev = null;
		for (int i = 0; i <= n; i++) {
			double t = i / (double) n;
			double[] q = {a[0] + dx * t, a[1] + (b[1] - a[1]) * t - sag * 4 * t * (1 - t), a[2] + dz * t};
			if (prev != null) {
				quad(vc, e, new double[] {prev[0] - sx * h, prev[1], prev[2] - sz * h}, new double[] {q[0] - sx * h, q[1], q[2] - sz * h},
						new double[] {q[0] + sx * h, q[1], q[2] + sz * h}, new double[] {prev[0] + sx * h, prev[1], prev[2] + sz * h}, 0, 0, 1, 1, color,
						light);
				quad(vc, e, new double[] {prev[0], prev[1] - h, prev[2]}, new double[] {q[0], q[1] - h, q[2]}, new double[] {q[0], q[1] + h, q[2]},
						new double[] {prev[0], prev[1] + h, prev[2]}, 0, 0, 1, 1, color, light);
			}
			prev = q;
		}
	}

	/** A quad (its normal from its corners, turned up: lit from above both sides, the layer drawing both). */
	private static void quad(VertexConsumer vc, MatrixStack.Entry e, double[] a, double[] b, double[] c, double[] d, float u0, float v0, float u1, float v1,
			int color, int light) {
		double ux = c[0] - a[0], uy = c[1] - a[1], uz = c[2] - a[2];
		double wx = d[0] - b[0], wy = d[1] - b[1], wz = d[2] - b[2];
		double nx = uy * wz - uz * wy, ny = uz * wx - ux * wz, nz = ux * wy - uy * wx;
		double nl = Math.sqrt(nx * nx + ny * ny + nz * nz);
		if (nl < 1e-9) {
			nx = 0;
			ny = 1;
			nz = 0;
		} else {
			nx /= nl;
			ny /= nl;
			nz /= nl;
			if (ny < 0) {
				nx = -nx;
				ny = -ny;
				nz = -nz;
			}
		}
		vertex(vc, e, a, color, u0, v0, light, nx, ny, nz);
		vertex(vc, e, b, color, u1, v0, light, nx, ny, nz);
		vertex(vc, e, c, color, u1, v1, light, nx, ny, nz);
		vertex(vc, e, d, color, u0, v1, light, nx, ny, nz);
	}

	private static void vertex(VertexConsumer vc, MatrixStack.Entry e, double[] p, int color, float u, float v, int light, double nx, double ny, double nz) {
		vc.vertex(e, (float) p[0], (float) p[1], (float) p[2]).color(color).texture(u, v).overlay(OverlayTexture.DEFAULT_UV).light(light)
				.normal(e, (float) nx, (float) ny, (float) nz);
	}

	private static double sq(double v) {
		return v * v;
	}
}
