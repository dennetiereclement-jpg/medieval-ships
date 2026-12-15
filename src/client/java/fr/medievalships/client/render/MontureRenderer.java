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
import net.minecraft.world.World;

import fr.medievalships.caravan.CaravanTerrain;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.MontureAllure;
import fr.medievalships.client.model.MontureEffort;
import fr.medievalships.client.model.MontureRig;
import fr.medievalships.client.model.MontureRoues;
import fr.medievalships.client.model.MontureSiege;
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
 *
 * <p>1.54.19 (R25) : la pose de la monture est faite une fois par image ({@link View#pose}) ; le siège de chaque place y
 * est lu tel qu'il est dessiné ({@link View#seats}), et ses passagers y sont dessinés assis ({@link MontureCavalier}).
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
		float lean, articulation;
		/** 1.52.0 (allures) : le sol sous les pieds, et le corps posé dessus (la monture, chaque animal ; null : à plat). */
		final Ground ground = new Ground();
		final double[] tp = new double[5];
		final double[][] animalTp = new double[ANIMALS][5];
		boolean tpOn;
		final boolean[] animalTpOn = new boolean[ANIMALS];
		/** 1.53.0 : le déplacement d'un point par un corps posé (le poitrail d'un animal attelé). */
		final double[] shift = new double[3];
		/**
		 * 1.54.0 : le sol vu de chaque animal attelé (puis de la monture, en dernier), gardé jusqu'à la pose de l'image : elle y
		 * sonde le sol sous la tête qu'elle pose ({@link MontureRig.State#headSol}).
		 */
		final Ground[] heads = new Ground[ANIMALS + 1];
		/**
		 * 1.54.19 (R25) : la pose de la monture à cette image, faite une fois (le dessin la reprend à chaque passe de texture ;
		 * le siège y est lu), son modèle ; {@code posed} : faite à cette image (animée, pas en niveau de détail).
		 */
		BbModel.Pose pose;
		BbModel poseModel;
		boolean posed;
		/**
		 * 1.54.19 (R25) : le siège de chaque place tel qu'il est dessiné à cette image ({@link MontureSiege#siege}, repère de
		 * la monture tournée de son cap), l'âge de la monture alors ; {@code seatOn} : à jour (sinon, ses passagers sont
		 * dessinés à leur place réelle, sans correction).
		 */
		double[][] seats = new double[0][];
		int seatCount, seatAge;
		boolean seatOn;
		/** 1.54.19 (R25) : les os que suit chaque place ({@link MontureSiege#seatBones}), les places, pour ce modèle et ces fiches. */
		BbModel.Bone[] seatBones;
		double[][] seatPlaces = new double[0][];
		int seatGeneration = Integer.MIN_VALUE;
		final float[] seatDelta = new float[12];

		View() {
			for (int i = 0; i < ANIMALS; i++) {
				animalRigs[i] = new MontureRig.State();
			}
			for (int i = 0; i <= ANIMALS; i++) {
				heads[i] = new Ground();
			}
		}
	}

	/**
	 * 1.52.0 (allures) : le sol du monde sous un point de la monture (ou d'un animal attelé, à sa place, tourné comme il est
	 * dessiné) : le dessus des boîtes de collision des blocs, cherché un peu sous et au-dessus d'elle. Gardé avec la monture.
	 */
	static final class Ground implements MontureAllure.Sol {
		CaravanTerrain terrain;
		World world;
		double x, z, cy, sy, ox, oz, ca = 1, sa, lo, hi;

		void set(MontureEntity e, double x, double z, double yawDeg, double ox, double oz, double artDeg, double baseY) {
			set(e, x, z, yawDeg, ox, oz, artDeg, baseY, MontureAllure.GROUND_DOWN, MontureAllure.GROUND_UP);
		}

		/** 1.53.0 : un véhicule cherche son sol plus bas ({@link MontureRoues#GROUND_DOWN}) : ses animaux montent devant lui. */
		void set(MontureEntity e, double x, double z, double yawDeg, double ox, double oz, double artDeg, double baseY, double down, double up) {
			World w = e.getEntityWorld();
			if (terrain == null || world != w) {
				terrain = new CaravanTerrain(w, e);
				world = w;
			}
			double yaw = Math.toRadians(yawDeg), art = Math.toRadians(artDeg);
			this.x = x;
			this.z = z;
			cy = Math.cos(yaw);
			sy = Math.sin(yaw);
			this.ox = ox;
			this.oz = oz;
			ca = Math.cos(art);
			sa = Math.sin(art);
			lo = baseY - down;
			hi = baseY + up;
		}

		@Override
		public double ground(double lx, double lz) {
			double vx = ox + lx * ca - lz * sa, vz = oz + lx * sa + lz * ca;
			return terrain.ground(x + vx * cy - vz * sy, z + vx * sy + vz * cy, lo, hi);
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
		r.seed = MontureRig.seed(entity.getUuid().getLeastSignificantBits());
		r.engine = entity.engine();
		r.gearPhase = entity.gearPhase(tickProgress);
		r.boom = entity.boom(tickProgress);
		r.sailFill = f.propulsion() == MontureFiche.Propulsion.VENT ? entity.engine() : 0;
		r.rough = 0;
		r.air = entity.air();
		r.details = details;
		fr.medievalships.client.monture.MontureVieClient.fill(entity, r, tickProgress); // 1.51.0 (équipe Z) : les réactions
		// 1.51.0 (allures) : la foulée des pattes du modèle (la phase de l'entité avance d'autant : les pieds posés ne glissent
		// pas) et la mémoire des pieds, avancée une fois par image avant d'être posée
		MontureRig poser = state.lod && m.lodRig() != null ? m.lodRig() : m.rig();
		entity.gaitEngine = m.rig().moteur();
		MontureAllure.Moteur engine = poser.moteur();
		r.stride = engine != null && engine.hasLegs() ? engine.stride(ratio, r.walkRatio) : 0;
		r.pivot = 0;
		// 1.52.0 (allures) : le sol sous chaque pied, mesuré avant d'avancer les pieds ; puis le corps posé dessus. 1.53.0 : un
		// véhicule, sous ses roues et ses patins, après ses animaux (le poitrail qui porte les brancards)
		MontureRoues roues = poser.roues();
		r.terrain = state.animate && (engine != null && engine.hasLegs() || roues != null);
		// 1.54.18 (R24) : l'allure d'escalier, pour la monture elle-même (ni un véhicule, ni ses animaux attelés)
		r.escalier = r.terrain && roues == null;
		r.baseY = state.y;
		r.yaw = state.yaw;
		r.hitchLift = Double.NaN;
		r.hitchReach = Double.NaN;
		if (roues == null) {
			if (r.terrain) {
				v.ground.set(entity, state.x, state.z, state.yaw, 0, 0, 0, r.baseY);
				engine.measure(r.pieds, r, v.ground);
			}
			if (state.animate) {
				poser.advance(r);
			}
			v.tpOn = r.terrain && engine.terrainPose(r.pieds, r.baseY, v.tp);
			entity.terrainPose = v.tpOn ? v.tp : null;
			entity.terrainPoseAge = entity.age;
			// 1.53.1 : la butée de la tête sur le vrai sol sous son museau ; 1.54.0 : sondé par la pose de cette image
			head(r, v.heads[ANIMALS], entity, state.x, state.z, state.yaw, 0, 0, 0, f.echelle(), v.tpOn ? v.tp : null);
		}
		// les animaux attelés : un peu tournés dans les virages (les brancards suivent)
		float artTarget = (float) MathHelper.clamp(entity.steer() * 14.0 * Math.min(1.0, 0.3 + ratio), -15, 15);
		v.articulation += (artTarget - v.articulation) * 0.15f;
		r.articulation = v.articulation;
		MontureFiches.Entry ae = MontureFiches.animal(f);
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
				MontureFiche af = ae.fiche();
				// 1.51.0 (allures) : chaque animal à sa propre allure (sa vitesse rapportée à sa course), à la phase que
				// l'entité compte pour lui (ses bruits de pas aussi), avec sa mémoire des pieds
				MontureAllure.Moteur ame = am.rig().moteur();
				entity.animalGaitEngine = ame;
				double aRatio = MontureAllure.animalRatio(f, af, ratio);
				double aWalk = MontureAllure.walkRatio(af);
				double aPhase = entity.animalGaitPhase(tickProgress);
				double[] harness = ae.info().hitches().get(0);
				// 1.54.0 (R) : l'effort de l'animal attelé ; sa foulée raccourcie comme celle dont l'entité avance sa phase
				MontureEffort effort = entity.animalEffort();
				double strideK = effort.strideScale();
				double aPull = effort.pull(tickProgress), aHold = effort.hold(tickProgress);
				double liftSum = 0, reachSum = 0;
				int liftN = 0, reachN = 0;
				for (int i = 0; i < state.animals; i++) {
					MontureRig.State a = v.animalRigs[i];
					a.copyFrom(r);
					a.ratio = aRatio;
					a.walkRatio = aWalk;
					a.phase = aPhase + 0.13 * i;
					a.stride = ame != null && ame.hasLegs() ? ame.stride(aRatio, aWalk) * strideK : 0;
					a.pull = aPull;
					a.hold = aHold;
					a.pivot = entity.animalPivot();
					a.seed = r.seed + 11.0 * (i + 1);
					a.articulation = 0;
					a.engine = Math.min(1, 0.3 + ratio);
					double[] ap = v.animalPos[i];
					a.terrain = state.animate && ame != null && ame.hasLegs();
					a.baseY = state.y + ap[1];
					if (a.terrain) {
						v.ground.set(entity, state.x, state.z, state.yaw, ap[0], ap[2], v.articulation, a.baseY);
						ame.measure(a.pieds, a, v.ground);
					}
					if (state.animate) {
						am.rig().advance(a);
					}
					v.animalTpOn[i] = a.terrain && ame.terrainPose(a.pieds, a.baseY, v.animalTp[i]);
					// 1.53.1 : la butée de la tête sur le vrai sol sous son museau ; 1.54.0 : sondé par la pose de cette image
					head(a, v.heads[i], entity, state.x, state.z, state.yaw, ap[0], ap[2], v.articulation, af.echelle(),
							v.animalTpOn[i] ? v.animalTp[i] : null);
					// 1.53.0 : ce que son poitrail est monté, posé sur son sol (les brancards du véhicule vont le chercher)
					if (a.terrain) {
						double lift = ap[1];
						if (v.animalTpOn[i] && harness != null) {
							MontureAllure.terrainShift(v.animalTp[i], harness[0], harness[1], harness[2], v.shift);
							lift += v.shift[1];
						}
						liftSum += lift;
						liftN++;
						if (harness != null) {
							// 1.53.1 : où est ce poitrail (un timon court le vise)
							reachSum += ap[2] + harness[2] + (v.animalTpOn[i] ? v.shift[2] : 0);
							reachN++;
						}
					}
				}
				r.hitchLift = liftN > 0 ? liftSum / liftN : Double.NaN;
				r.hitchReach = reachN > 0 ? reachSum / reachN : Double.NaN;
			}
		}
		// 1.53.0 (allures) : le véhicule sur le sol sous ses roues et ses patins (l'attelage d'une charrette sur le poitrail de
		// son animal), après ses animaux
		if (roues != null) {
			if (r.terrain) {
				v.ground.set(entity, state.x, state.z, state.yaw, 0, 0, 0, r.baseY, MontureRoues.GROUND_DOWN, MontureRoues.GROUND_UP);
				roues.measure(r.caisse, r, v.ground);
			}
			if (state.animate) {
				poser.advance(r);
			}
			v.tpOn = r.terrain && roues.terrainPose(r.caisse, r.baseY, v.tp);
			entity.terrainPose = v.tpOn ? v.tp : null;
			entity.terrainPoseAge = entity.age;
		}
		// la moto se penche dans les virages (vers l'intérieur, davantage vite)
		float leanTarget = 0;
		if (f.propulsion() == MontureFiche.Propulsion.MOTEUR && !m.info().has("wheel_fl") && !m.info().has("wheel_bl") && m.info().hasPrefix("wheel_")) {
			leanTarget = (float) MathHelper.clamp(entity.turnRight() * 4.0 * ratio, -22, 22);
		}
		v.lean += (leanTarget - v.lean) * 0.2f;
		// 1.54.19 (R25) : la pose de cette image, une fois (le dessin la reprend), et le siège de chaque place tel qu'il est
		// dessiné : ses passagers y sont dessinés assis (MontureCavalier)
		pose(entity, state, v, m, r, f);
		// les lueurs battent avec la mécanique ; 1.54.10 (R16) : plancher 0,95 (0,82 avant : ternes de jour)
		double pulse = MontureRig.glowPulse(entity.engine(), r.time * 6.0 + r.seed);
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
			if (animate && v.animalTpOn[i]) {
				terrain(matrices, v.animalTp[i]);
			}
			float ka = (float) am.fiche().echelle();
			matrices.scale(ka, ka, ka);
			submit(queue, matrices, am, false, animate, v.animalRigs[i], null, light, lit, glow, glowColor);
			matrices.pop();
			animalsDrawn++;
		}
		// la monture (ou le véhicule) ; 1.52.0 : posée sur le sol sous ses pieds
		if (animate && v.tpOn) {
			terrain(matrices, v.tp);
		}
		if (v.lean != 0) {
			matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees(v.lean));
		}
		float k = (float) m.fiche().echelle();
		matrices.scale(k, k, k);
		submit(queue, matrices, m, state.lod, animate, v.rig, v.posed ? v.pose : null, light, lit, glow, glowColor);
		matrices.pop();
	}

	/**
	 * 1.54.19 (R25) : la pose de la monture à cette image, faite une fois ici (le dessin la reprend), puis le siège de chaque
	 * place tel qu'il est dessiné : la chaîne des os de son {@code seat_<i>} posée, le corps posé sur le sol, le penché, l'échelle
	 * (comme {@link #render}). Rien si elle n'est pas animée ou est en niveau de détail : ses passagers restent alors à leur place
	 * réelle.
	 */
	private static void pose(MontureEntity e, State state, View v, MontureModels.Model m, MontureRig.State r, MontureFiche f) {
		v.posed = false;
		v.seatOn = false;
		boolean useLod = state.lod && m.lod() != null && m.lodRig() != null;
		if (!state.animate || useLod) {
			return;
		}
		BbModel model = m.model();
		int n = e.places();
		if (v.poseModel != model || v.seatGeneration != MontureFiches.generation() || v.seatPlaces.length != n) {
			v.pose = model.newPose();
			v.poseModel = model;
			v.seatGeneration = MontureFiches.generation();
			v.seatBones = MontureSiege.seatBones(model, n);
			v.seatPlaces = new double[n][];
			v.seats = new double[n][MontureSiege.TAILLE];
			for (int i = 0; i < n; i++) {
				v.seatPlaces[i] = e.seatLocal(i).clone();
			}
		} else {
			v.pose.reset();
		}
		m.rig().pose(v.pose, r);
		v.posed = true;
		double[] tp = v.tpOn ? v.tp : null;
		double w = MontureSiege.poids(r.ratio, r.turn, v.lean, tp);
		double k = f.echelle();
		for (int i = 0; i < n; i++) {
			double[] s = v.seatPlaces[i];
			BbModel.Bone b = MontureSiege.seatBone(v.seatBones, i);
			float[] d = b != null && model.boneDelta(v.pose, b, v.seatDelta) ? v.seatDelta : null;
			MontureSiege.siege(d, tp, v.lean, k, s[0], s[1], s[2], w, v.seats[i]);
		}
		v.seatCount = n;
		v.seatAge = e.age;
		v.seatOn = true;
	}

	/** 1.54.19 (R25) : le penché dessiné de la moto (degrés ; le test en jeu), 0 sans dessin. */
	public static float lean(MontureEntity e) {
		return e.renderData instanceof View v ? v.lean : 0f;
	}

	/**
	 * 1.54.19 (R25) : le siège dessiné de la place {@code i} ({@link MontureSiege#siege}) ; null s'il n'est pas à jour (la
	 * monture n'est pas animée, est en niveau de détail, ou n'a pas été dessinée depuis plus de 2 ticks : alors oublié).
	 */
	static double[] seat(MontureEntity e, int i) {
		if (!(e.renderData instanceof View v) || !v.seatOn) {
			return null;
		}
		int age = e.age - v.seatAge;
		if (age < 0 || age > 2) {
			v.seatOn = false;
			return null;
		}
		return i >= 0 && i < v.seatCount ? v.seats[i] : null;
	}

	/**
	 * 1.54.0 : le sol que la pose sondera sous la tête de cette monture ou de cet animal (le même que sous ses pieds, à sa
	 * place, tourné comme il est dessiné), son corps posé et son échelle ; rien si son sol n'est pas mesuré.
	 */
	private static void head(MontureRig.State s, Ground g, MontureEntity e, double x, double z, double yaw, double ox, double oz, double art,
			double k, double[] tp) {
		if (!s.terrain) {
			s.headSol = null;
			s.headFloor = Double.NaN;
			return;
		}
		g.set(e, x, z, yaw, ox, oz, art, s.baseY);
		s.headSol = g;
		s.headTp = tp;
		s.headScale = k;
	}

	/** 1.52.0 (allures) : le corps posé sur le sol ({@link MontureAllure.Moteur#terrainPose}), avant l'échelle de la fiche. */
	private static void terrain(MatrixStack matrices, double[] tp) {
		matrices.translate(0, tp[2] + tp[4], tp[3]);
		matrices.multiply(RotationAxis.POSITIVE_X.rotationDegrees((float) -tp[0]));
		matrices.multiply(RotationAxis.POSITIVE_Z.rotationDegrees((float) -tp[1]));
		matrices.translate(0, -tp[2], -tp[3]);
	}

	/** @param posed la pose de cette image déjà faite ({@link View#pose}), null : faite ici, à chaque passe (ou pas animée) */
	private void submit(OrderedRenderCommandQueue queue, MatrixStack matrices, MontureModels.Model m, boolean lod, boolean animate, MontureRig.State rs,
			BbModel.Pose posed, int light, int lit, int glow, int glowColor) {
		boolean useLod = lod && m.lod() != null && m.lodRig() != null;
		BbModel model = useLod ? m.lod() : m.model();
		MontureRig rig = useLod ? m.lodRig() : m.rig();
		List<Identifier> textures = m.textures();
		int count = textures.size();
		int passes = Math.max(1, Math.min(count, model.textureCount()));
		for (int tex = 0; tex < passes; tex++) {
			int texture = count > 1 ? tex : -1;
			queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(textures.get(tex)), (entry, vertices) -> {
				BbModel.Pose pose = posed != null && !useLod ? posed : model.scratchPose();
				if (animate && pose != posed) {
					rig.pose(pose, rs);
				}
				model.render(pose, texture, emitter.begin(entry, vertices, light, lit, glow, true, RenderCulling.active(), true, 0xFFFFFFFF, glowColor));
			});
		}
	}
}
