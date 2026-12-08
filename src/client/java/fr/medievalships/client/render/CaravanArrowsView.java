package fr.medievalships.client.render;

import java.util.List;

import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;

import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.Identifier;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.core.caravan.CaravanArrows;

/**
 * 1.46.0: the arrows planted in a caravan's body ({@link CaravanArrows}), drawn as the game draws an arrow (two crossed
 * planes of its own texture, the fletching out, the head in the wood), in the body's frame times the {@code caisse}
 * bone's sway, so that they roll, sway and tilt with it. Only within the detail distance; a dozen at most.
 */
final class CaravanArrowsView {
	private static final Identifier ARROW = Identifier.ofVanilla("textures/entity/projectiles/arrow.png");
	private static final Identifier SPECTRAL = Identifier.ofVanilla("textures/entity/projectiles/spectral_arrow.png");
	private static final Identifier TIPPED = Identifier.ofVanilla("textures/entity/projectiles/tipped_arrow.png");
	/** The game's arrow: 16 pixels long, its planes 4 high, at the scale of its renderer (0.05625). */
	private static final float LENGTH = 0.9f, HALF = 0.1125f;
	/** The side image on its texture (32 x 32): the fletching at u 0, the head at u 0.5, 5 pixels high. */
	private static final float U_HEAD = 0.5f, V_SIDE = 0.15625f;

	private CaravanArrowsView() {
	}

	/** Update: the planted arrows and the body bone's matrix (the body posed once more only when some are planted). */
	static void update(CaravanEntity entity, CaravanRenderer.State state, @Nullable CaravanModels.Body model) {
		state.arrows.clear();
		state.arrowMatrix.identity();
		List<CaravanArrows.Spot> stuck = entity.ground().stuck(entity.stuckArrows());
		if (stuck.isEmpty() || !state.details) {
			return;
		}
		state.arrows.addAll(stuck);
		if (model == null || !state.animate) {
			return;
		}
		BbModel.Bone caisse = model.model().bonesByName.get("caisse");
		if (caisse == null) {
			return;
		}
		BbModel.Pose pose = model.model().scratchPose();
		model.rig().pose(pose, state.rig);
		float[] d = model.model().boneDelta(pose, caisse);
		if (d != null) {
			float[] b = BbModel.toBlocks(d);
			state.arrowMatrix.set(b[0], b[4], b[8], 0, b[1], b[5], b[9], 0, b[2], b[6], b[10], 0, b[3], b[7], b[11], 1);
		}
	}

	/** Draw, in the body's frame (the matrices turned by its yaw). */
	static void draw(CaravanRenderer.State state, MatrixStack matrices, OrderedRenderCommandQueue queue, int light) {
		if (state.arrows.isEmpty()) {
			return;
		}
		for (int kind = CaravanArrows.ARROW; kind <= CaravanArrows.TIPPED; kind++) {
			float[] quads = quads(state.arrows, kind);
			if (quads == null) {
				continue;
			}
			Identifier texture = kind == CaravanArrows.SPECTRAL ? SPECTRAL : kind == CaravanArrows.TIPPED ? TIPPED : ARROW;
			matrices.push();
			matrices.multiplyPositionMatrix(new Matrix4f(state.arrowMatrix));
			queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(texture), (entry, vertices) -> {
				for (int i = 0; i < quads.length; i += 4 * 8) {
					for (int k = 0; k < 4; k++) {
						int o = i + k * 8;
						vertex(vertices, entry, quads, o, light);
					}
				}
			});
			matrices.pop();
		}
	}

	/** The quads of the arrows of a kind: per vertex x, y, z, u, v, nx, ny, nz; null when none. */
	@Nullable
	private static float[] quads(List<CaravanArrows.Spot> arrows, int kind) {
		int n = 0;
		for (CaravanArrows.Spot s : arrows) {
			n += kind(s) == kind ? 1 : 0;
		}
		if (n == 0) {
			return null;
		}
		float[] out = new float[n * 2 * 4 * 8];
		int o = 0;
		for (CaravanArrows.Spot s : arrows) {
			if (kind(s) != kind) {
				continue;
			}
			double dx = s.dx(), dy = s.dy(), dz = s.dz();
			double len = Math.sqrt(dx * dx + dy * dy + dz * dz);
			if (!(len > 1e-6)) {
				dx = 0;
				dy = 0;
				dz = 1;
				len = 1;
			}
			dx /= len;
			dy /= len;
			dz /= len;
			// two unit vectors across the shaft
			double ux = dz, uy = 0, uz = -dx;
			double ul = Math.sqrt(ux * ux + uz * uz);
			if (ul < 1e-4) {
				ux = 1;
				uz = 0;
				ul = 1;
			}
			ux /= ul;
			uz /= ul;
			double vx = dy * uz - dz * uy, vy = dz * ux - dx * uz, vz = dx * uy - dy * ux;
			double tx = s.x(), ty = s.y(), tz = s.z();
			double bx = tx - dx * LENGTH, by = ty - dy * LENGTH, bz = tz - dz * LENGTH;
			for (int p = 0; p < 2; p++) {
				// the planes at 45 degrees, as the game's
				double sgn = p == 0 ? 1 : -1;
				double ax = (ux + sgn * vx) * 0.70710678, ay = (uy + sgn * vy) * 0.70710678, az = (uz + sgn * vz) * 0.70710678;
				double nx = dy * az - dz * ay, ny = dz * ax - dx * az, nz = dx * ay - dy * ax;
				o = put(out, o, bx - ax * HALF, by - ay * HALF, bz - az * HALF, 0, V_SIDE, nx, ny, nz);
				o = put(out, o, tx - ax * HALF, ty - ay * HALF, tz - az * HALF, U_HEAD, V_SIDE, nx, ny, nz);
				o = put(out, o, tx + ax * HALF, ty + ay * HALF, tz + az * HALF, U_HEAD, 0, nx, ny, nz);
				o = put(out, o, bx + ax * HALF, by + ay * HALF, bz + az * HALF, 0, 0, nx, ny, nz);
			}
		}
		return out;
	}

	private static int kind(CaravanArrows.Spot s) {
		int k = s.kind();
		return k == CaravanArrows.SPECTRAL || k == CaravanArrows.TIPPED ? k : CaravanArrows.ARROW;
	}

	private static int put(float[] out, int o, double x, double y, double z, float u, float v, double nx, double ny, double nz) {
		out[o] = (float) x;
		out[o + 1] = (float) y;
		out[o + 2] = (float) z;
		out[o + 3] = u;
		out[o + 4] = v;
		out[o + 5] = (float) nx;
		out[o + 6] = (float) ny;
		out[o + 7] = (float) nz;
		return o + 8;
	}

	private static void vertex(VertexConsumer v, MatrixStack.Entry e, float[] q, int o, int light) {
		v.vertex(e, q[o], q[o + 1], q[o + 2]).color(0xFFFFFFFF).texture(q[o + 3], q[o + 4]).overlay(OverlayTexture.DEFAULT_UV).light(light)
				.normal(e, q[o + 5], q[o + 6], q[o + 7]);
	}
}
