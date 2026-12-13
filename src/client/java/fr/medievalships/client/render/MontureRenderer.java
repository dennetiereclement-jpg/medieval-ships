package fr.medievalships.client.render;

import java.util.List;

import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.entity.state.EntityRenderState;
import net.minecraft.client.render.state.CameraRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.RotationAxis;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.MontureRig;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureMotion;
import fr.medievalships.core.monture.MontureSettings;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.monture.MontureEntity;
import fr.medievalships.monture.MontureFiches;

/**
 * 1.50.0 (équipe F) : le dessin d'une monture : son modèle ({@link MontureModels}) posé chaque image par son squelette
 * procédural ({@link MontureRig}) d'après sa vitesse réelle, et pour un véhicule attelé ses animaux à leurs places (chacun
 * son modèle et son allure, un peu tournés dans les virages). La moto se penche dans les virages.
 *
 * <p>Au-delà des distances des réglages ({@code montures.*}) : sans les petits détails, puis immobile, puis en niveau de
 * détail s'il existe, puis pas dessinée ({@code montures.distanceRendu}, {@link MontureEntity#shouldRender}). Rien n'est
 * alloué par image hormis les commandes de dessin : l'état de chaque monture est gardé avec elle ({@link View}).
 */
public class MontureRenderer extends EntityRenderer<MontureEntity, MontureRenderer.State> {
	/** Les animaux attelés au plus. */
	private static final int ANIMALS = MontureFiche.ATTELAGE_MAX;
	/** Les montures dessinées depuis le lancement (le test en jeu) et les animaux attelés dessinés. */
	public static long drawn, animalsDrawn;

	private final MeshEmitter emitter = new MeshEmitter();

	/** Ce que le dessin garde d'une monture d'une image à l'autre (dans {@link MontureEntity#renderData}). */
	public static final class View {
		final MontureRig.State rig = new MontureRig.State();
		final MontureRig.State[] animalRigs = new MontureRig.State[ANIMALS];
		double[][] animalPos = new double[0][];
		int animalPosGeneration = Integer.MIN_VALUE;
		double lastDistance = Double.NaN;
		final double[] animalPhase = new double[ANIMALS];
		float lean, articulation;

		View() {
			for (int i = 0; i < ANIMALS; i++) {
				animalRigs[i] = new MontureRig.State();
			}
		}
	}

	public static class State extends EntityRenderState {
		MontureModels.Model model;
		MontureModels.Model animal;
		View view;
		float yaw;
		boolean animate, lod;
		int animals;
		int glowColor = 0xFFFFFFFF;
	}

	public MontureRenderer(EntityRendererFactory.Context context) {
		super(context);
		this.shadowRadius = 0.8f;
	}

	@Override
	public State createRenderState() {
		return new State();
	}

	@Override
	protected Box getBoundingBox(MontureEntity entity) {
		return entity.getBoundingBox().expand(1.0, 1.5, 1.0);
	}

	private static View view(MontureEntity e) {
		if (e.renderData instanceof View v) {
			return v;
		}
		View v = new View();
		e.renderData = v;
		return v;
	}

	@Override
	public void updateRenderState(MontureEntity entity, State state, float tickProgress) {
		super.updateRenderState(entity, state, tickProgress);
		state.model = null;
		state.animal = null;
		state.view = null;
		state.animals = 0;
		MontureFiche f = entity.fiche();
		if (f == null) {
			return;
		}
		MontureModels.Model m = MontureModels.of(f);
		if (m == null) {
			return;
		}
		MontureSettings ms = ConfigManager.server().montures;
		double d2 = state.squaredDistanceToCamera;
		View v = view(entity);
		state.model = m;
		state.view = v;
		state.yaw = entity.getLerpedYaw(tickProgress);
		state.animate = d2 < ms.distanceAnimation * ms.distanceAnimation;
		state.lod = m.lod() != null && d2 > ms.distanceLod * ms.distanceLod;
		boolean details = d2 < ms.distanceDetails * ms.distanceDetails;

		// ce qui fait bouger les os
		MontureRig.State r = v.rig;
		double speed = entity.forwardSpeed();
		double top = entity.topSpeed();
		double ratio = Math.min(1, Math.abs(speed) / Math.max(1e-3, top));
		double distance = entity.travelled(tickProgress);
		r.distance = distance;
		r.speed = speed;
		r.ratio = ratio;
		r.walkRatio = f.vitesse().course() > 0 ? MathHelper.clamp(f.vitesse().pas() / f.vitesse().course(), 0.1, 0.9) : 0.4;
		r.accel = entity.acceleration();
		r.turn = entity.turnRight();
		r.steer = entity.steer();
		r.phase = entity.gaitPhase(tickProgress);
		r.time = (entity.age + tickProgress) / 20.0;
		r.seed = (entity.getUuid().getLeastSignificantBits() & 0xFFFF) / 65535.0 * 97.0;
		r.engine = entity.engine();
		r.gearPhase = entity.gearPhase(tickProgress);
		r.boom = entity.boom(tickProgress);
		r.sailFill = f.propulsion() == MontureFiche.Propulsion.VENT ? entity.engine() : 0;
		r.rough = 0;
		r.air = entity.air();
		r.details = details;
		fr.medievalships.client.monture.MontureVieClient.fill(entity, r, tickProgress); // 1.51.0 (équipe Z) : les réactions
		// les animaux attelés : un peu tournés dans les virages (les brancards suivent)
		float artTarget = (float) MathHelper.clamp(entity.steer() * 14.0 * Math.min(1.0, 0.3 + ratio), -15, 15);
		v.articulation += (artTarget - v.articulation) * 0.15f;
		r.articulation = v.articulation;
		MontureFiches.Entry ae = MontureFiches.animal(f);
		double dd = Double.isNaN(v.lastDistance) ? 0 : distance - v.lastDistance;
		v.lastDistance = distance;
		if (ae != null && f.animaux() > 0) {
			MontureModels.Model am = MontureModels.of(ae.fiche());
			MontureFiches.Entry own = MontureFiches.get(f.id());
			if (am != null && own != null) {
				if (v.animalPosGeneration != MontureFiches.generation()) {
					List<double[]> pos = MontureMotion.animalPositions(f, own.info());
					v.animalPos = pos.toArray(new double[0][]);
					v.animalPosGeneration = MontureFiches.generation();
				}
				state.animal = am;
				state.animals = Math.min(ANIMALS, Math.min(f.animaux(), v.animalPos.length));
				double stride = MontureRig.stride(ae.fiche(), ratio);
				MontureFiche af = ae.fiche();
				for (int i = 0; i < state.animals; i++) {
					v.animalPhase[i] += Math.abs(dd) / Math.max(0.1, stride);
					MontureRig.State a = v.animalRigs[i];
					a.copyFrom(r);
					a.phase = v.animalPhase[i] + 0.13 * i;
					a.seed = r.seed + 11.0 * (i + 1);
					a.walkRatio = af.vitesse().course() > 0 ? MathHelper.clamp(af.vitesse().pas() / af.vitesse().course(), 0.1, 0.9) : 0.4;
					a.articulation = 0;
					a.engine = Math.min(1, 0.3 + ratio);
				}
			}
		}
		// la moto se penche dans les virages (vers l'intérieur, davantage vite)
		float leanTarget = 0;
		if (f.propulsion() == MontureFiche.Propulsion.MOTEUR && !m.info().has("wheel_fl") && !m.info().has("wheel_bl") && m.info().hasPrefix("wheel_")) {
			leanTarget = (float) MathHelper.clamp(entity.turnRight() * 4.0 * ratio, -22, 22);
		}
		v.lean += (leanTarget - v.lean) * 0.2f;
		// les lueurs battent avec la mécanique
		double pulse = 0.82 + 0.18 * Math.min(1, entity.engine()) * (0.75 + 0.25 * Math.sin(r.time * 6.0 + r.seed));
		int g = (int) MathHelper.clamp(255 * pulse, 160, 255);
		state.glowColor = 0xFF000000 | (g << 16) | (g << 8) | g;
	}

	@Override
	public void render(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState cameraState) {
		if (RenderStats.skip || state.model == null || state.view == null) {
			return;
		}
		drawn++;
		MontureModels.Model m = state.model;
		View v = state.view;
		int light = state.light;
		int sky = LightmapTextureManager.getSkyLightCoordinates(light);
		int lit = LightmapTextureManager.pack(Math.max(13, LightmapTextureManager.getBlockLightCoordinates(light)), sky);
		int glow = LightmapTextureManager.MAX_LIGHT_COORDINATE;
		int glowColor = state.glowColor;
		boolean animate = state.animate;
		matrices.push();
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-state.yaw));
		// les animaux attelés devant
		MontureModels.Model am = state.animal;
		for (int i = 0; i < state.animals && am != null; i++) {
			double[] p = v.animalPos[i];
			matrices.push();
			matrices.translate(p[0], p[1], p[2]);
			// tournés autour de leur place (degrés positifs à droite : vers -x)
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-v.articulation));
			float ka = (float) am.fiche().echelle();
			matrices.scale(ka, ka, ka);
			submit(queue, matrices, am, false, animate, v.animalRigs[i], light, lit, glow, glowColor);
			matrices.pop();
			animalsDrawn++;
		}
		// la monture (ou le véhicule)
		if (v.lean != 0) {
			matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(v.lean));
		}
		float k = (float) m.fiche().echelle();
		matrices.scale(k, k, k);
		submit(queue, matrices, m, state.lod, animate, v.rig, light, lit, glow, glowColor);
		matrices.pop();
	}

	private void submit(OrderedRenderCommandQueue queue, MatrixStack matrices, MontureModels.Model m, boolean lod, boolean animate, MontureRig.State rs,
			int light, int lit, int glow, int glowColor) {
		boolean useLod = lod && m.lod() != null && m.lodRig() != null;
		BbModel model = useLod ? m.lod() : m.model();
		MontureRig rig = useLod ? m.lodRig() : m.rig();
		List<Identifier> textures = m.textures();
		int count = textures.size();
		int passes = Math.max(1, Math.min(count, model.textureCount()));
		for (int tex = 0; tex < passes; tex++) {
			int texture = count > 1 ? tex : -1;
			queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(textures.get(tex)), (entry, vertices) -> {
				BbModel.Pose pose = model.scratchPose();
				if (animate) {
					rig.pose(pose, rs);
				}
				model.render(pose, texture, emitter.begin(entry, vertices, light, lit, glow, true, RenderCulling.active(), true, 0xFFFFFFFF, glowColor));
			});
		}
	}
}
