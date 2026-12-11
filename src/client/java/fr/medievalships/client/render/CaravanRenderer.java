package fr.medievalships.client.render;

import java.util.ArrayList;
import java.util.List;

import org.jetbrains.annotations.Nullable;
import org.joml.Matrix4f;
import org.joml.Vector3f;

import net.minecraft.block.BlockState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.font.TextRenderer;
import net.minecraft.client.item.ItemModelManager;
import net.minecraft.client.render.LightmapTextureManager;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayer;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.WorldRenderer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.render.entity.EntityRenderer;
import net.minecraft.client.render.entity.EntityRendererFactory;
import net.minecraft.client.render.entity.state.EntityRenderState;
import net.minecraft.client.render.item.ItemRenderState;
import net.minecraft.client.render.state.CameraRenderState;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.Entity;
import net.minecraft.item.ItemDisplayContext;
import net.minecraft.registry.Registries;
import net.minecraft.text.OrderedText;
import net.minecraft.text.Text;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.RotationAxis;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.MedievalShips;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.CaravanRig;
import fr.medievalships.client.model.HorseRig;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanDriverGesture;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanSpurs;
import fr.medievalships.core.caravan.CaravanPendulum;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseGait;
import fr.medievalships.data.ConfigManager;

/**
 * Draws a caravan and its horse (1.42.0), in the body's frame (its model's: +Z forward): the body with its procedural
 * animation ({@link CaravanRig}: wheels, front axle steered by the articulation, shafts, suspension by gait, the jolt of a
 * change of step, lanterns on their pendulums, fabrics...), the horse in its place in the shafts with its gaits and its
 * reactions ({@link HorseGait}, played at the pace of the real speed, {@link CaravanAnim}), its armour following its bones,
 * the reins from the driver's hands to the bit (slack at rest, taut at speed, snapped or pulled with his gesture), the
 * attachments of the descriptor drawn from the game's registries ({@link CaravanAttachments}: lanterns hanging on their
 * chains, crates, pots...) with the halo of their lights, and the driver's words in a parchment bubble over his head. Beyond
 * the settings' distances: still (no animation), then no details, then not drawn ({@link CaravanSettings}).
 */
public class CaravanRenderer extends EntityRenderer<CaravanEntity, CaravanRenderer.State> {
	private static final Identifier REINS_TEXTURE = Identifier.ofVanilla("textures/block/white_wool.png");
	/** The leather of the reins (ARGB, multiplied with the white wool). */
	private static final int REINS_COLOR = 0xFF4A3322;
	/** The driver's speech bubble (parchment) and the lights' halo (white, tinted by the light's kind). */
	public static final Identifier BUBBLE_TEXTURE = MedievalShips.id("textures/misc/bulle_cocher.png");
	public static final Identifier HALO_TEXTURE = MedievalShips.id("textures/misc/halo_lanterne.png");
	/** How long the driver's words stay over his head (seconds), the last part fading. */
	public static final double BUBBLE_SECONDS = 1.6, BUBBLE_FADE = 0.35;
	private static final int BUBBLE_TEXT_COLOR = 0x3B2414;
	/** 1.45.0: the door's opening under which the inside is not drawn (seen from outside), the margin about the body (blocks). */
	static final double INTERIOR_DOOR = 0.02, INSIDE_MARGIN = 0.5;
	/** 1.45.0: half the band about {@code caravanes.lodDistance} where a caravan keeps the model it has (blocks). */
	static final double LOD_HYSTERESIS = 1.0;
	/** 1.45.0: beyond {@code caravanes.lodDistance}, the attachments at most this big and without light are not drawn. */
	static final double SMALL_PIECE = 0.5;
	private static final int[] NONE = new int[0];
	/** Speech bubbles drawn (the gametest) and the key of the last one's words. */
	public static int bubblesDrawn;
	@Nullable
	public static String lastBubble;

	private final MeshEmitter emitter = new MeshEmitter();
	private final HorseRig.TransformSink horseSink = new HorseRig.TransformSink(null);
	/** 1.48.0 (team C): the angles of one pan of cloth (render thread, reused). */
	private final double[] clothScratch = new double[2];
	/** 1.49.4 (équipe C): how far each leg swings forward this frame (render thread, reused; ArmorCloth.LEGS). */
	private final double[] legs1494 = new double[fr.medievalships.client.model.ArmorCloth.LEGS];
	private final TextRenderer font;
	private final ItemModelManager items;

	/** An attachment ready to draw: its transform in the body's frame, as a block model or an item, its chain's links. */
	record Piece(Matrix4f matrix, @Nullable BlockState block, @Nullable ItemRenderState item, boolean lit, List<Matrix4f> chain,
			@Nullable BlockState chainState, float out) {
		/** 1.48.1 (team F): {@code out} how much a lantern of the game without a state "lit" (a lantern) is out (0..1): drawn dimmed. */
		Piece(Matrix4f matrix, @Nullable BlockState block, @Nullable ItemRenderState item, boolean lit, List<Matrix4f> chain,
				@Nullable BlockState chainState) {
			this(matrix, block, item, lit, chain, chainState, 0f);
		}
	}

	/** A light's halo: where (the body's frame), how wide (blocks), its colour with its intensity (ARGB). */
	record Halo(float x, float y, float z, float size, int color) {
	}

	public static class State extends EntityRenderState {
		@Nullable
		CaravanType type;
		@Nullable
		CaravanSpec spec;
		float bodyYaw;
		float articulation;
		final double[] horseLocal = new double[3];
		CaravanRig.State rig = new CaravanRig.State();
		final List<HorseGait.Layer> layers = new ArrayList<>();
		boolean animate;
		boolean details;
		int horseLight;
		@Nullable
		CaravanModels.Horse horse;
		boolean reins;
		/** Reins: the two hands and the two ends at the bit, in the body's frame; the sag at the middle; the snap's wave. */
		final double[][] reinPoints = new double[4][3];
		double sag, wave, wavePhase;
		/** The lamps' block light this frame (13 give or take their flicker). */
		int lampLevel = 13;
		final List<Piece> pieces = new ArrayList<>();
		final List<Halo> halos = new ArrayList<>();
		/** The driver's words, their fade (0..1) and pop (scale), where the bubble's tip is (the body's frame). */
		@Nullable
		OrderedText bubble;
		int bubbleWidth;
		float bubbleAlpha, bubbleScale;
		final double[] bubblePos = new double[3];
		/** 1.44.0: the coat its owner chose and its markings (null: the caravan's own coat, no markings). */
		@Nullable
		Identifier coatTexture, marksTexture;
		/**
		 * 1.45.0: drawn with its level of detail; its inside not drawn (the door closed, the camera outside: the groups
		 * {@code interieur}, the attachments {@code "interior"}), and was there something inside left out, or drawn; beyond
		 * {@code caravanes.lodDistance} (its small attachments not drawn).
		 */
		boolean lod, hideInterior, interiorLeftOut, interiorShown, far;
		// ---- 1.46.0 (team C): the weather on the body, the lanterns lit at dusk (CaravanLifeView)
		/** The body wet, muddy, the snow on its roof (0..1; 0 beyond the effects' distance or with its setting off). */
		float wet, mud, snow;
		/** The snow's sway with the body (ship-local blocks, 3x4), null: at rest. */
		@Nullable
		float[] snowPose;
		/** How much each light glows (0 out .. 1 lit) in its turn, the lantern inside; the attachments' turns. */
		float[] lanternGlow = new float[0];
		float insideGlow = 1;
		/** 1.48.1 (team F): how much the windows of the body glow (0 out by day .. 1 lit at night). */
		float windowGlow = 1;
		@Nullable
		CaravanLifeView.Slots lightSlots;
		/** 1.46.0: the arrows planted in the body and the body bone's matrix they follow ({@link CaravanArrowsView}). */
		final List<fr.medievalships.core.caravan.CaravanArrows.Spot> arrows = new ArrayList<>();
		final Matrix4f arrowMatrix = new Matrix4f();
		// ---- 1.47.0 (team C): the canvas's dye (CaravanDyeTextures), the horse's finery (CaravanFineryView, near by only)
		int dye147 = fr.medievalships.core.caravan.CaravanDyes.NONE;
		@Nullable
		fr.medievalships.core.caravan.HorseFinery finery147;
		// ---- 1.48.0 (team C): the barding its owner chose (null: none), its cloth floating with the gait (ArmorCloth)
		@Nullable
		CaravanType armorType148;
		boolean cloth148;
		double clothFlare148, clothTrail148, clothTurn148, clothBeat148, clothPhase148, clothBeats148 = 1;
		// 1.49.4 (équipe C): the cloth's flutter at speed and its clock; the reins in the barding's colours
		double clothFlutter1494, clothClock1494;
		int reinColor1494 = REINS_COLOR;
		// ---- 1.49.0 (équipe B): the camp (the awning, the lead, the cocher's log; null: it does not camp)
		@Nullable
		CaravanCampView.View camp149;
		// ---- 1.49.0 (équipe A): la patine (boue, poussière, neige) de cette caravane, null : rien à dessiner (CaravanPatinaView)
		@Nullable
		CaravanPatinaView.Live patina149;
	}

	public CaravanRenderer(EntityRendererFactory.Context context) {
		super(context);
		this.shadowRadius = 0f;
		this.font = context.getTextRenderer();
		this.items = context.getItemModelManager();
	}

	@Override
	public State createRenderState() {
		return new State();
	}

	/** Culled with the whole team: its box (body and horse) and a margin for the lanterns, the horse's head and the bubble. */
	@Override
	protected Box getBoundingBox(CaravanEntity entity) {
		Box camp149 = CaravanCampView.cullBox(entity); // 1.49.0 (équipe B): the awning, the fire, the horse on its lead
		if (camp149 != null) {
			return camp149;
		}
		return entity.getBoundingBox().expand(1.0, 2.0, 1.0);
	}

	@Override
	public void updateRenderState(CaravanEntity entity, State state, float tickProgress) {
		long t0 = System.nanoTime();
		update(entity, state, tickProgress);
		CaravanRenderStats.nanos += System.nanoTime() - t0; // 1.45.0: the cost of the caravans per frame
	}

	private void update(CaravanEntity entity, State state, float tickProgress) {
		super.updateRenderState(entity, state, tickProgress);
		CaravanSettings s = ConfigManager.server().caravanes;
		CaravanType type = entity.caravanType();
		CaravanSpec spec = entity.spec();
		state.type = type;
		state.spec = spec;
		state.bodyYaw = entity.getLerpedYaw(tickProgress);
		state.articulation = entity.articulation(tickProgress);
		double[] hl = entity.horseLocal(tickProgress);
		System.arraycopy(hl, 0, state.horseLocal, 0, 3);
		double d2 = state.squaredDistanceToCamera;
		state.animate = d2 < s.animationDistance * s.animationDistance;
		state.details = d2 < s.detailDistance * s.detailDistance;
		boolean effects = d2 < s.effectsDistance * s.effectsDistance;
		ShipPose body = entity.pose(tickProgress);
		double[] hw = body.toWorld(hl[0], hl[1] + 1.0, hl[2]);
		state.horseLight = WorldRenderer.getLightmapCoordinates(entity.getEntityWorld(), BlockPos.ofFloored(hw[0], hw[1], hw[2]));
		CaravanModels.Body model = CaravanModels.body(type);
		List<CaravanAttachments.Resolved> attachments = s.attachments ? CaravanAttachments.of(type, spec) : List.of();

		// what moves with time: the gait and its reactions, the hooves' steps, the pendulums
		CaravanAnim a = CaravanAnim.of(entity);
		a.pendulums(model == null ? 0 : model.rig().lanternCount(), attachments.size());
		a.advance(entity, tickProgress, state.animate, effects);

		double time = Double.isNaN(CaravanPerf.testTime) ? (entity.age + tickProgress) / 20.0 : CaravanPerf.testTime;
		CaravanRig.State r = new CaravanRig.State();
		r.distance = state.animate ? entity.travelled(tickProgress) : 0;
		r.speed = entity.forwardSpeed();
		r.accel = entity.acceleration();
		r.turn = -entity.turnRate();
		r.articulation = state.articulation;
		r.rough = entity.roughness();
		r.time = time;
		r.details = state.details;
		r.seed = (entity.getId() % 97) * 1.37;
		double age = entity.reactionAge(tickProgress) / 20.0;
		CaravanGears.Reaction reaction = entity.reaction();
		r.joltTime = age;
		r.joltKick = reaction.up() ? 1 : reaction == CaravanGears.Reaction.NONE ? 0 : -1;
		double spurAge = entity.spurAge(tickProgress) / 20.0;
		if (entity.spurSerial() > 0 && spurAge < age) {
			// 1.44.0: the touch of the spurs jolts the body harder (back as the horse leaps), a refusal forward
			r.joltTime = spurAge;
			r.joltKick = entity.spurEvent() == CaravanSpurs.Event.SPUR ? 1.5 : -0.7;
		}
		r.stride = a.stride();
		double[] g = a.gaitWeights();
		r.walk = g[0];
		r.trot = g[1];
		r.gallop = g[2];
		if (a.swingPitch.length > 0) {
			r.swingPitch = a.swingPitch.clone();
			r.swingRoll = a.swingRoll.clone();
		}
		r.door = entity.doorOpenness(tickProgress); // 1.43.0: the rear door's leaves (porte*)
		r.sway = s.swayScale; // 1.44.0: the body sways more at each gait (caravanes.swayScale)
		r.slope = fr.medievalships.core.caravan.CaravanSlope.tilt(entity.ground().slope(tickProgress)); // 1.46.0: tilted on a slope
		// 1.48.1 (team D): the roof's borders and curtains, swung by this caravan's own spring (CaravanCloth.Swing)
		fr.medievalships.client.model.CaravanCloth.Swing roofSwing = a.roof1481;
		r.cloth = true;
		r.clothFlare = roofSwing.flare();
		r.clothTrail = roofSwing.trail();
		r.clothTurn = roofSwing.turn();
		r.clothBump = roofSwing.bump();
		r.clothWave = roofSwing.wave();
		r.clothWaveAmp = roofSwing.waveAmp();
		r.clothBeat = roofSwing.beat();
		state.rig = r;
		CaravanLifeView.update(entity, state, tickProgress, s, model, attachments, effects); // 1.46.0: the weather, the lanterns
		CaravanPatinaView.update(entity, state, s); // 1.49.0 (équipe A): la patine (après la météo : elle remplace sa teinte de boue)
		CaravanArrowsView.update(entity, state, model); // 1.46.0: the arrows planted in it
		// 1.45.0: the level of detail beyond caravanes.lodDistance (kept in a band about it), the inside seen from outside
		boolean legacy = CaravanPerf.legacy;
		double dist = Math.sqrt(d2);
		boolean lod = false;
		if (!legacy && model != null && model.lod() != null && s.lodDistance > 0) {
			lod = a.lod ? dist > s.lodDistance - LOD_HYSTERESIS : dist > s.lodDistance + LOD_HYSTERESIS;
		}
		a.lod = lod;
		state.lod = lod;
		state.far = !legacy && s.lodDistance > 0 && dist > s.lodDistance;
		state.hideInterior = !legacy && s.interiorCulling && r.door < INTERIOR_DOOR && !cameraInside(spec, body);
		boolean hasInside = model != null && (lod ? model.lodInterior() : model.interior()).length > 0;
		for (int i = 0; i < attachments.size() && !hasInside; i++) {
			hasInside = attachments.get(i).spec().interior();
		}
		state.interiorLeftOut = state.hideInterior && hasInside;
		state.interiorShown = !state.hideInterior && hasInside;
		double flicker = 0.75 + 0.15 * Math.sin(time * 11.3 + r.seed) + 0.1 * Math.sin(time * 27.1 + r.seed * 2.3);
		state.lampLevel = (int) Math.round(10 + 5 * flicker);

		// the horse
		CaravanModels.Horse horse = CaravanModels.horse();
		state.horse = horse;
		state.coatTexture = horse == null ? null : CaravanModels.coat(type, horse, entity.coatChoice()); // 1.44.0
		state.marksTexture = horse == null ? null : CaravanModels.marks(type, horse, entity.coatChoice());
		state.dye147 = entity.tarpDye(); // 1.47.0 (team C): the dyed canvas, the finery within the details' distance
		state.finery147 = state.details ? entity.finery() : null;
		// 1.48.0 (team C): the barding chosen by the owner (each caravan's own when the server does not allow choosing); its
		// skirts and fringes float within the details' distance, hang still beyond
		state.armorType148 = (s.armorChoice ? entity.armorChoice() : fr.medievalships.core.caravan.HorseArmorStyle.Choice.AUTO).armorFor(type);
		// 1.49.2 (équipe C) : bardé, le cheval externe ne fouette plus de la queue à l'arrêt (HorseGait.tailSwish1492)
		if (a.gait != null) {
			a.gait.tailSwish1492(state.armorType148 == null || horse == null || !horse.external());
		}
		fr.medievalships.client.model.ArmorCloth.Swing cloth = a.cloth148;
		state.cloth148 = s.armorCloth && state.details && state.animate && !CaravanPerf.legacy;
		state.clothFlare148 = cloth.flare();
		state.clothTrail148 = cloth.trail();
		state.clothTurn148 = cloth.turnFlare();
		state.clothBeat148 = cloth.beat();
		state.clothPhase148 = cloth.phase();
		state.clothBeats148 = cloth.beats();
		state.clothFlutter1494 = cloth.flutter(); // 1.49.4 (équipe C)
		state.clothClock1494 = cloth.clock();
		state.reinColor1494 = fr.medievalships.client.model.ArmorTrim.reinColor(state.armorType148 == null ? null : state.armorType148.id(), REINS_COLOR);
		state.layers.clear();
		state.layers.addAll(a.layers);

		// the reins: from the driver's hands (or the bench, slack, when nobody drives) to the bit, moved by his gesture
		Entity driver = entity.driver();
		CaravanDriverGesture.Pose gesture = driver == null ? CaravanDriverGesture.Pose.REST : entity.driverGesture(tickProgress);
		state.reins = s.reins && state.details && horse != null;
		if (state.reins) {
			BbModel.Pose bitPose = a.posed && a.horsePose != null ? a.horsePose : horse.model().scratchPose();
			if (!a.posed) {
				horse.rig().pose(bitPose, state.layers);
			}
			double[][] bit = horse.rig().bit(bitPose);
			ShipPose horseFrame = new ShipPose(hl[0], hl[1], hl[2], state.articulation);
			double[] hands = spec.reins();
			double handsY = hands[1] - (driver == null ? 0.35 : 0) + gesture.handUp();
			double handsZ = hands[2] - gesture.handBack();
			double spread = driver == null ? 0.25 : 0.17;
			// 1.46.0: braking on a descent, his right hand on the lever: the left one holds both reins, drawn in a little
			double brake = driver == null ? 0 : entity.ground().brake(tickProgress);
			state.reinPoints[0] = new double[] {hands[0] + spread, handsY, handsZ - 0.06 * brake};
			state.reinPoints[1] = new double[] {hands[0] - spread + 1.7 * spread * brake, handsY, handsZ - 0.06 * brake};
			state.reinPoints[2] = horseFrame.toWorld(bit[0][0], bit[0][1], bit[0][2]);
			state.reinPoints[3] = horseFrame.toWorld(bit[1][0], bit[1][1], bit[1][2]);
			double tension = driver == null ? 0 : Math.min(1, Math.abs(entity.forwardSpeed()) / 0.1);
			tension = Math.max(tension, Math.min(1, gesture.handBack() / 0.15));
			double len = Math.hypot(state.reinPoints[2][0] - state.reinPoints[0][0], state.reinPoints[2][2] - state.reinPoints[0][2]);
			state.sag = len * (0.16 - 0.14 * tension) + 0.01;
			state.wave = gesture.wave();
			state.wavePhase = gesture.phase();
		}

		// 1.49.0 (équipe B): the camp: the harness while the horse is out (no reins), the awning, the lead, the log by the fire
		CaravanCampView.update(entity, state, a, tickProgress);

		// the attachments and their lights
		state.pieces.clear();
		state.halos.clear();
		a.flames.clear();
		a.flameKinds.clear();
		if (!attachments.isEmpty()) {
			double night = entity.getEntityWorld() instanceof ClientWorld cw ? CaravanAnim.night(cw, entity) : 0;
			pieces(entity, state, model, attachments, a, flicker, night, s.lanternHalos && state.details);
		}

		// the driver's words over his head, for everybody near by (not for himself, looking through his own eyes)
		state.bubble = null;
		if (s.speechBubbles && state.animate && age < BUBBLE_SECONDS && entity.reactionSerial() > 0) {
			String key = CaravanGears.phrase(reaction, entity.gear(), entity.getId(), entity.gearChangeTick());
			MinecraftClient mc = MinecraftClient.getInstance();
			boolean self = driver != null && driver == mc.player && mc.options.getPerspective().isFirstPerson();
			if (key != null && !self) {
				state.bubble = Text.translatable(key).asOrderedText();
				state.bubbleWidth = font.getWidth(state.bubble);
				state.bubbleAlpha = (float) Math.max(0, Math.min(1, (BUBBLE_SECONDS - age) / BUBBLE_FADE));
				state.bubbleScale = (float) (age < 0.12 ? 0.6 + 0.45 * age / 0.12 : age < 0.2 ? 1.05 - 0.05 * (age - 0.12) / 0.08 : 1.0);
				CaravanSpec.Seat seat = spec.seat(CaravanSpec.DRIVER);
				state.bubblePos[0] = seat.x();
				// over the driver's head, but never lower than just above the roof: the pilot camera looks from behind and
				// above, and the body (luggage, crystals) would hide a bubble at head height
				double roof = 0;
				for (double[] b : spec.boxes()) {
					roof = Math.max(roof, b[4]);
				}
				state.bubblePos[1] = Math.max(seat.y() + 1.75, roof + 0.45) + 0.1 * age / BUBBLE_SECONDS;
				state.bubblePos[2] = seat.z();
				lastBubble = key;
			}
		}
		if (state.bubble == null) {
			CaravanChatterView.bubble(entity, state, font, tickProgress); // 1.44.0: the driver talks to his horse
		}
	}

	/**
	 * 1.45.0: is the camera inside the body (its boxes, a margin about them; the body's frame, its sway left aside)? Always
	 * true without boxes: the inside is then drawn.
	 */
	public static boolean cameraInside(CaravanSpec spec, ShipPose body) {
		List<double[]> boxes = spec == null ? List.of() : spec.boxes();
		if (boxes.isEmpty()) {
			return true;
		}
		Vec3d cam = MinecraftClient.getInstance().gameRenderer.getCamera().getCameraPos();
		double[] l = body.toLocal(cam.x, cam.y, cam.z);
		double minX = Double.MAX_VALUE, minY = Double.MAX_VALUE, minZ = Double.MAX_VALUE;
		double maxX = -Double.MAX_VALUE, maxY = -Double.MAX_VALUE, maxZ = -Double.MAX_VALUE;
		for (double[] b : boxes) {
			minX = Math.min(minX, Math.min(b[0], b[3]));
			minY = Math.min(minY, Math.min(b[1], b[4]));
			minZ = Math.min(minZ, Math.min(b[2], b[5]));
			maxX = Math.max(maxX, Math.max(b[0], b[3]));
			maxY = Math.max(maxY, Math.max(b[1], b[4]));
			maxZ = Math.max(maxZ, Math.max(b[2], b[5]));
		}
		double m = INSIDE_MARGIN;
		return l[0] > minX - m && l[0] < maxX + m && l[1] > minY - m && l[1] < maxY + m && l[2] > minZ - m && l[2] < maxZ + m;
	}

	/** Places each attachment: its bone's pose, its point, its pendulum and chain when it hangs, its turn and size. */
	private void pieces(CaravanEntity entity, State state, @Nullable CaravanModels.Body model, List<CaravanAttachments.Resolved> attachments,
			CaravanAnim a, double flicker, double night, boolean halos) {
		BbModel.Pose pose = null;
		if (model != null) {
			pose = model.model().scratchPose();
			if (state.animate) {
				model.rig().pose(pose, state.rig);
			}
		}
		for (int i = 0; i < attachments.size(); i++) {
			CaravanAttachments.Resolved res = attachments.get(i);
			CaravanSpec.Attachment at = res.spec();
			if (!res.drawn() && !at.lit()) {
				continue;
			}
			BbModel.Bone bone = model == null || at.bone().isEmpty() ? null : model.model().bonesByName.get(at.bone());
			Matrix4f m = new Matrix4f();
			float[] d = bone == null || pose == null ? null : model.model().boneDelta(pose, bone);
			if (d != null) {
				float[] b = BbModel.toBlocks(d);
				m.set(b[0], b[4], b[8], 0, b[1], b[5], b[9], 0, b[2], b[6], b[10], 0, b[3], b[7], b[11], 1);
			}
			double[] p = at.local();
			m.translate((float) p[0], (float) p[1], (float) p[2]);
			List<Matrix4f> chain = List.of();
			BlockState chainState = null;
			if (at.hang()) {
				// its own pendulum, unless the bone it follows already swings (a lanterne_* bone)
				boolean boneSwings = bone != null && bone.name.toLowerCase(java.util.Locale.ROOT).startsWith("lanterne_");
				double length = at.chain() / 16.0;
				CaravanPendulum pendulum = boneSwings ? null : a.hang(i, Math.max(0.25, length + 0.35 * at.scale()));
				if (pendulum != null) {
					m.rotateZ((float) Math.toRadians(-pendulum.roll()));
					m.rotateX((float) Math.toRadians(-pendulum.pitch()));
				}
				if (length > 0.01) {
					chainState = chain(res.used());
					if (chainState != null) {
						chain = new ArrayList<>();
						int n = Math.max(1, (int) Math.round(length));
						float h = (float) (length / n), w = Math.min(1f, Math.max(0.5f, h));
						for (int k = 0; k < n; k++) {
							chain.add(new Matrix4f(m).translate(-0.5f * w, -(k + 1) * h, -0.5f * w).scale(w, h, w));
						}
					}
				}
				m.translate(0, (float) -length, 0);
			}
			double[] rot = at.rot();
			m.rotateZ((float) Math.toRadians(-rot[2]));
			m.rotateY((float) Math.toRadians(rot[1]));
			m.rotateX((float) Math.toRadians(-rot[0]));
			m.scale((float) at.scale());
			// 1.46.0: out by day, lit one after the other at dusk (caravanes.lanternsAuto)
			double on = at.lit() ? CaravanLifeView.glow(state, i) : 0;
			if (at.lit() && on < 0.5) {
				CaravanLifeView.lightsOut++;
			}
			if (at.lit() && on > 0.05) {
				// the flame: inside the lantern's glass (standing or hanging), at the centre of an item
				float fy = res.state() != null ? (at.hang() ? -0.62f : 0.32f) : at.block() && !at.hang() ? 0.5f : 0f;
				Vector3f flame = m.transformPosition(new Vector3f(0, fy, 0));
				if (on >= 0.5) {
					a.flames.add(new double[] {flame.x, flame.y, flame.z});
					a.flameKinds.add(at.light());
				}
				if (halos) {
					double k = Math.max(0, Math.min(1, flicker * (0.25 + 0.75 * night) * on));
					state.halos.add(new Halo(flame.x, flame.y, flame.z, (float) (0.95 * Math.max(0.5, at.scale())), tint(lightColor(at.light()), k)));
				}
			}
			if (!res.drawn()) {
				continue;
			}
			// 1.45.0: inside the closed body, seen from outside; small and far away (their light and halo stay)
			if (state.hideInterior && at.interior()) {
				continue;
			}
			if (state.far && !at.lit() && at.scale() <= SMALL_PIECE) {
				continue;
			}
			ItemRenderState item = null;
			if (res.state() != null) {
				m.translate(-0.5f, at.hang() ? -1f : 0f, -0.5f);
			} else {
				item = new ItemRenderState();
				items.updateForNonLivingEntity(item, res.stack(), ItemDisplayContext.NONE, entity);
				if (item.isEmpty()) {
					continue;
				}
				if (at.hang()) {
					m.translate(0, -0.5f, 0);
				} else if (at.block()) {
					// a block drawn as its item (it has a block entity: barrel, basket, pot...): the item is centred on its
					// origin, while a block's pos is the centre of its base, so lift it by half a block or it sinks into the floor
					m.translate(0, 0.5f, 0);
				}
			}
			boolean lit = at.lit() && on >= 0.5;
			state.pieces.add(new Piece(m, at.lit() ? CaravanLifeView.lit(res.state(), lit) : res.state(), item, lit, chain, chainState,
					at.lit() ? CaravanLifeView.out(res.state(), on) : 0f)); // 1.48.1 (team F): a lantern of the game out by day, dimmed
		}
	}

	private static BlockState ironChain, copperChain;

	/** The chain a hanging piece hangs on: copper for a copper piece, iron otherwise (null if the game has none). */
	@Nullable
	private static BlockState chain(@Nullable String piece) {
		boolean copper = piece != null && piece.contains("copper");
		if (copper ? copperChain == null : ironChain == null) {
			Identifier id = Identifier.tryParse(copper ? CaravanAttachments.COPPER_CHAIN : CaravanAttachments.IRON_CHAIN);
			BlockState st = id == null ? null : Registries.BLOCK.getOptionalValue(id).map(b -> b.getDefaultState()).filter(b -> !b.isAir()).orElse(null);
			if (copper) {
				copperChain = st;
			} else {
				ironChain = st;
			}
		}
		return copper ? copperChain : ironChain;
	}

	/** The colour of a kind of light (RGB). */
	static int lightColor(String kind) {
		return switch (kind) {
			case "ame" -> 0x5AE6F0;
			case "violette" -> 0xB46CFF;
			case "cuivre" -> 0x9EE07A;
			default -> 0xFFB45A;
		};
	}

	/** A colour scaled by an intensity, alpha too (an additive halo). */
	private static int tint(int rgb, double k) {
		int rr = (int) (((rgb >> 16) & 0xFF) * k), gg = (int) (((rgb >> 8) & 0xFF) * k), bb = (int) ((rgb & 0xFF) * k);
		int aa = (int) (255 * k);
		return (aa << 24) | (rr << 16) | (gg << 8) | bb;
	}

	@Override
	public void render(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState cameraState) {
		// 1.49.0 (équipe O2): left out like the mod's other renderers while the bench measures the frames without them
		if (RenderStats.skip) {
			return;
		}
		long t0 = System.nanoTime();
		draw(state, matrices, queue, cameraState);
		CaravanRenderStats.nanos += System.nanoTime() - t0; // 1.45.0: the cost of the caravans per frame
	}

	/** The time and quads of one of the caravans' commands, from its start (1.45.0). */
	private static void count(long t0, long q0) {
		CaravanRenderStats.nanos += System.nanoTime() - t0;
		CaravanRenderStats.quads += RenderStats.quads - q0;
	}

	private void draw(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState cameraState) {
		CaravanType type = state.type;
		if (type == null) {
			return;
		}
		CaravanRenderStats.caravans++;
		CaravanModels.Body body = CaravanModels.body(type);
		int light = state.light;
		int sky = LightmapTextureManager.getSkyLightCoordinates(light);
		int lit = LightmapTextureManager.pack(Math.max(state.lampLevel, LightmapTextureManager.getBlockLightCoordinates(light)), sky);
		int glow = LightmapTextureManager.MAX_LIGHT_COORDINATE;
		matrices.push();
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-state.bodyYaw));
		// the body
		if (body != null) {
			// 1.45.0: its level of detail far away, its inside left out seen from outside, the rigid groups (1.44.0's way: legacy)
			boolean lod = state.lod && body.lod() != null && body.lodRig() != null;
			BbModel model = lod ? body.lod() : body.model();
			CaravanRig rig = lod ? body.lodRig() : body.rig();
			int[] inside = state.hideInterior ? (lod ? body.lodInterior() : body.interior()) : NONE;
			boolean rigid = !CaravanPerf.legacy;
			if (lod) {
				CaravanRenderStats.lod++;
			}
			if (state.interiorLeftOut) {
				CaravanRenderStats.noInterior++;
			}
			if (state.interiorShown) {
				CaravanRenderStats.withInterior++;
			}
			CaravanRig.State rs = state.rig.copy(); // the commands run after every caravan's state is made
			boolean animate = state.animate;
			// 1.46.0: the lanterns as they glow, the wheels' mud, the body wet and muddy (the same on the level of detail)
			fr.medievalships.client.model.CaravanShades shades = CaravanLifeView.shades(model);
			float[] glowNow = state.lanternGlow.clone();
			float insideGlow = state.insideGlow, wet = state.wet, mud = state.mud, windowGlow = state.windowGlow;
			int textures = body.textures().size();
			for (int tex = 0; tex < Math.max(1, Math.min(textures, model.textureCount())); tex++) {
				int texture = textures > 1 ? tex : -1;
				Identifier bodyTexture = CaravanDyeTextures.texture(type, tex, body.textures().get(tex), state.dye147); // 1.47.0 (team C)
				queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(bodyTexture), (entry, vertices) -> {
					long t0 = System.nanoTime(), q0 = RenderStats.quads;
					BbModel.Pose pose = model.scratchPose();
					if (animate) {
						rig.pose(pose, rs);
					}
					for (int b : inside) {
						model.hide(pose, model.bones.get(b));
					}
					model.rigidGroups = rigid;
					CaravanLifeView.shade(shades, pose, glowNow, insideGlow, windowGlow, mud);
					model.render(pose, texture, emitter.begin(entry, vertices, light, lit, glow, true, RenderCulling.active(), true).weather(wet, mud));
					count(t0, q0);
				});
			}
			CaravanPatinaView.submitBody(queue, matrices, state, model, rig, rs, animate, inside, light); // 1.49.0 (équipe A): la boue, la poussière, la neige
		}
		// 1.46.0: the snow on the roof and the luggage
		if (state.snow > CaravanLifeView.LEAST && state.spec != null) {
			CaravanLifeView.submitSnow(queue, matrices, emitter, type, state.spec, state.snow, state.snowPose, light);
		}
		// the horse and its armour
		CaravanModels.Horse horse = state.horse;
		if (horse != null) {
			int hlight = state.horseLight;
			List<HorseGait.Layer> layers = List.copyOf(state.layers);
			matrices.push();
			matrices.translate(state.horseLocal[0], state.horseLocal[1], state.horseLocal[2]);
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(-state.articulation));
			Identifier coat = state.coatTexture != null ? state.coatTexture : CaravanModels.coat(type, horse);
			Identifier marks = state.marksTexture;
			if (coat != null && marks != null) {
				// 1.44.0: the markings over the coat (white socks, patches, spots), the same horse drawn again
				queue.submitCustom(matrices, RenderLayers.entityTranslucent(marks), (entry, vertices) -> {
					long t0 = System.nanoTime(), q0 = RenderStats.quads;
					BbModel.Pose pose = horse.model().scratchPose();
					horse.rig().pose(pose, layers);
					horseSink.matrix = horse.rig().placement();
					horseSink.target = emitter.begin(entry, vertices, hlight, hlight, glow, true, false, true);
					horse.model().render(pose, horseSink);
					count(t0, q0);
				});
			}
			if (coat != null) {
				queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(coat), (entry, vertices) -> {
					long t0 = System.nanoTime(), q0 = RenderStats.quads;
					BbModel.Pose pose = horse.model().scratchPose();
					horse.rig().pose(pose, layers);
					horseSink.matrix = horse.rig().placement();
					horseSink.target = emitter.begin(entry, vertices, hlight, hlight, glow, true, false, true);
					horse.model().render(pose, horseSink);
					count(t0, q0);
				});
			}
			CaravanModels.Armor armor = state.armorType148 == null ? null : CaravanModels.armor(state.armorType148, horse); // 1.48.0: the chosen barding
			if (armor != null && !armor.fit().parts.isEmpty()) {
				HorseRig.Armor fit = armor.at(state.details); // 1.49.4 (équipe C): its level of detail beyond the details' distance
				int textures = armor.textures().size();
				// 1.48.0 (team C): the pans of cloth turned by this frame's swing (none: hanging still)
				boolean cloth = state.cloth148 && !fit.pans.isEmpty();
				double cf = state.clothFlare148, ct = state.clothTrail148, cr = state.clothTurn148, cb = state.clothBeat148,
						cp = state.clothPhase148, cn = state.clothBeats148;
				double cu = state.clothFlutter1494, cc = state.clothClock1494; // 1.49.4 (équipe C)
				for (int tex = 0; tex < Math.max(1, Math.min(textures, fit.model.textureCount())); tex++) {
					int texture = textures > 1 ? tex : -1;
					queue.submitCustom(matrices, RenderLayers.entityCutoutNoCull(armor.textures().get(tex)), (entry, vertices) -> {
						long t0 = System.nanoTime(), q0 = RenderStats.quads;
						BbModel.Pose pose = horse.model().scratchPose();
						horse.rig().pose(pose, layers);
						BbModel.Pose armorPose = fit.model.scratchPose();
						if (cloth) {
							// 1.49.4 (équipe C): the pans by the legs open as each leg comes forward, the cloth flutters at speed
							for (int l = 0; l < legs1494.length; l++) {
								legs1494[l] = horse.rig().legSwing1494(pose, l);
							}
							fr.medievalships.client.model.ArmorCloth.pose(fit.model, armorPose, fit.pans, cf, ct, cr, cb, cp, cn, cu, cc, legs1494,
									clothScratch);
						}
						horseSink.target = emitter.begin(entry, vertices, hlight, hlight, glow, true, false, true);
						for (int i = 0; i < fit.parts.size(); i++) {
							horseSink.matrix = horse.rig().armorTransform(pose, fit, i);
							fit.model.renderPart(armorPose, fit.parts.get(i), texture, horseSink);
						}
						count(t0, q0);
					});
				}
			}
			// 1.47.0 (team C): plume, garland, bells; 1.49.4 (équipe C): no plume under the armour's crest
			CaravanFineryView.submit(queue, matrices, emitter, horse, layers, state.finery147, hlight, glow, armor != null && armor.crest());
			// 1.49.4 (équipe C): the armour's mud, dust and snow (the caravan's patina), its skirts swung as drawn above
			if (armor != null && state.patina149 != null) {
				CaravanPatinaView.submitArmor(queue, matrices, state, horse, armor.at(state.details), layers, state.cloth148, state.clothFlare148,
						state.clothTrail148, state.clothTurn148, state.clothBeat148, state.clothPhase148, state.clothBeats148, state.clothFlutter1494,
						state.clothClock1494, hlight);
			}
			CaravanPatinaView.submitHorse(queue, matrices, state, horse, layers, hlight); // 1.49.0 (équipe A): les jambes boueuses
			matrices.pop();
		}
		// the reins
		if (state.reins) {
			double[][] pts = new double[4][];
			for (int i = 0; i < 4; i++) {
				pts[i] = state.reinPoints[i].clone();
			}
			double sag = state.sag, wave = state.wave, phase = state.wavePhase;
			int reinColor = state.reinColor1494; // 1.49.4 (équipe C): in the barding's colours
			RenderLayer layer = RenderLayers.entityCutoutNoCull(REINS_TEXTURE);
			queue.submitCustom(matrices, layer, (entry, vertices) -> {
				long t0 = System.nanoTime(), q0 = RenderStats.quads;
				BbModel.QuadSink sink = emitter.begin(entry, vertices, light, light, light, false, false, false, reinColor);
				rein(sink, pts[0], pts[2], sag, wave, phase);
				rein(sink, pts[1], pts[3], sag, wave, phase + 0.4);
				count(t0, q0);
			});
		}
		CaravanCampView.draw(state, matrices, queue, light); // 1.49.0 (équipe B): the camp
		CaravanArrowsView.draw(state, matrices, queue, light); // 1.46.0: the arrows planted in the body
		// the attachments: block models, items, their chains (1.45.0: those out of the frame's view left out)
		boolean cullPieces = !CaravanPerf.legacy && RenderCulling.active();
		for (Piece p : state.pieces) {
			int pl = p.lit() ? lit : p.out() > 0 ? CaravanLifeView.dim(light, p.out()) : light;
			for (Matrix4f c : p.chain()) {
				matrices.push();
				matrices.multiplyPositionMatrix(c);
				if (!cullPieces || RenderCulling.visible(matrices.peek().getPositionMatrix(), 0, 0, 0, 1, 1, 1)) {
					queue.submitBlock(matrices, p.chainState(), light, OverlayTexture.DEFAULT_UV, 0);
				}
				matrices.pop();
			}
			matrices.push();
			matrices.multiplyPositionMatrix(p.matrix());
			// a block from its corner (0..1), an item about its centre: a box of both, the culling's margin besides
			if (cullPieces && !RenderCulling.visible(matrices.peek().getPositionMatrix(), -0.5f, -0.5f, -0.5f, 1, 1, 1)) {
				matrices.pop();
				continue;
			}
			CaravanRenderStats.pieces++;
			if (p.block() != null) {
				queue.submitBlock(matrices, p.block(), pl, OverlayTexture.DEFAULT_UV, 0);
			} else if (p.item() != null) {
				p.item().render(matrices, queue, pl, OverlayTexture.DEFAULT_UV, 0);
			}
			matrices.pop();
			CaravanAttachments.drawn++;
		}
		// the lights' halos and the driver's words: turned towards the camera
		for (Halo h : state.halos) {
			matrices.push();
			matrices.translate(h.x(), h.y(), h.z());
			matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(state.bodyYaw));
			matrices.multiply(cameraState.orientation);
			float sz = h.size() / 2;
			int color = h.color();
			queue.submitCustom(matrices, RenderLayers.eyes(HALO_TEXTURE), (entry, vertices) -> {
				// counter-clockwise as the camera sees it (the camera looks down -Z of its own frame)
				vertex(vertices, entry, sz, -sz, 0, color, 1, 1, glow);
				vertex(vertices, entry, sz, sz, 0, color, 1, 0, glow);
				vertex(vertices, entry, -sz, sz, 0, color, 0, 0, glow);
				vertex(vertices, entry, -sz, -sz, 0, color, 0, 1, glow);
			});
			matrices.pop();
			CaravanAttachments.halos++;
		}
		if (state.bubble != null && state.bubbleAlpha > 0.06f) {
			bubble(state, matrices, queue, cameraState);
		}
		matrices.pop();
		super.render(state, matrices, queue, cameraState);
	}

	/**
	 * The parchment bubble and its words, over the driver's head: billboarded like a name tag (text units, y down, the tip
	 * of its tail at the origin), drawn at full brightness, popping in then fading out.
	 */
	private void bubble(State state, MatrixStack matrices, OrderedRenderCommandQueue queue, CameraRenderState cameraState) {
		matrices.push();
		matrices.translate(state.bubblePos[0], state.bubblePos[1], state.bubblePos[2]);
		matrices.multiply(RotationAxis.POSITIVE_Y.rotationDegrees(state.bodyYaw));
		matrices.multiply(cameraState.orientation);
		float k = 0.025f * state.bubbleScale;
		matrices.scale(k, -k, k);
		int alpha = Math.max(16, Math.min(255, (int) (state.bubbleAlpha * 255)));
		float half = state.bubbleWidth / 2f + 6, cap = 7;
		float bottom = -4, top = bottom - 17;
		int paper = (Math.min(255, (int) (state.bubbleAlpha * 245)) << 24) | 0xFFFFFF;
		int glow = LightmapTextureManager.MAX_LIGHT_COORDINATE;
		queue.submitCustom(matrices, RenderLayers.entityTranslucent(BUBBLE_TEXTURE), (entry, vertices) -> {
			float z = -0.6f; // just behind the words
			// the body: left cap, stretched middle, right cap (texture 64x32: caps of 8 px, the body in rows 0-24)
			panel(vertices, entry, -half, top, -half + cap, bottom, 0f, 0f, 8 / 64f, 24 / 32f, z, paper, glow);
			panel(vertices, entry, -half + cap, top, half - cap, bottom, 8 / 64f, 0f, 56 / 64f, 24 / 32f, z, paper, glow);
			panel(vertices, entry, half - cap, top, half, bottom, 56 / 64f, 0f, 1f, 24 / 32f, z, paper, glow);
			// the tail, pointing down at the driver
			panel(vertices, entry, -5, bottom - 1, 5, 0, 24 / 64f, 24 / 32f, 40 / 64f, 1f, z, paper, glow);
		});
		queue.submitText(matrices, -state.bubbleWidth / 2f, top + 5, state.bubble, false, TextRenderer.TextLayerType.NORMAL, glow,
				(alpha << 24) | BUBBLE_TEXT_COLOR, 0, 0);
		matrices.pop();
		bubblesDrawn++;
	}

	/** A textured rectangle of the bubble (text units, y down), both windings (seen whatever the culling). */
	private static void panel(VertexConsumer v, MatrixStack.Entry e, float x0, float y0, float x1, float y1, float u0, float v0, float u1, float v1,
			float z, int color, int light) {
		vertex(v, e, x0, y1, z, color, u0, v1, light);
		vertex(v, e, x1, y1, z, color, u1, v1, light);
		vertex(v, e, x1, y0, z, color, u1, v0, light);
		vertex(v, e, x0, y0, z, color, u0, v0, light);
		vertex(v, e, x0, y0, z, color, u0, v0, light);
		vertex(v, e, x1, y0, z, color, u1, v0, light);
		vertex(v, e, x1, y1, z, color, u1, v1, light);
		vertex(v, e, x0, y1, z, color, u0, v1, light);
	}

	private static void vertex(VertexConsumer v, MatrixStack.Entry e, float x, float y, float z, int color, float u, float vv, int light) {
		v.vertex(e, x, y, z).color(color).texture(u, vv).overlay(OverlayTexture.DEFAULT_UV).light(light).normal(e, 0f, 0f, 1f);
	}

	private static final int REIN_SEGMENTS = 10;
	private static final double REIN_WIDTH = 0.035;
	private final float[] quadPos = new float[12], quadUv = {0, 0, 1, 0, 1, 1, 0, 1}, quadNormal = {0, 1, 0};

	/**
	 * A rein: a thin strip (two crossed ribbons) along a sagging curve from the hand to the bit; the snap of the reins sends a
	 * wave along it ({@code wave} blocks at the middle, travelling towards the bit with {@code phase}).
	 */
	private void rein(BbModel.QuadSink sink, double[] a, double[] b, double sag, double wave, double phase) {
		double dx = b[0] - a[0], dz = b[2] - a[2];
		double len = Math.hypot(dx, dz);
		double sx = len > 1e-6 ? -dz / len : 1, sz = len > 1e-6 ? dx / len : 0;
		double h = REIN_WIDTH / 2;
		double[] prev = null;
		for (int i = 0; i <= REIN_SEGMENTS; i++) {
			double t = i / (double) REIN_SEGMENTS;
			double lift = wave * Math.sin(Math.PI * t) * Math.cos(phase - t * Math.PI * 3);
			double[] p = {a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t - sag * 4 * t * (1 - t) + lift, a[2] + (b[2] - a[2]) * t};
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
