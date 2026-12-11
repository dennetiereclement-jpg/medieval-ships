package fr.medievalships.client.render;

import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;

import org.jetbrains.annotations.Nullable;

import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.command.OrderedRenderCommandQueue;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.model.ArmorCloth;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.CaravanPatinaMask;
import fr.medievalships.client.model.HorseRig;
import fr.medievalships.client.model.CaravanRig;
import fr.medievalships.core.caravan.CaravanPatina;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanWeather;
import fr.medievalships.core.caravan.HorseGait;

/**
 * The patina drawn on a caravan (1.49.0, team A), for {@link CaravanRenderer}: its mud and its dust (the server's levels in
 * the weather's number: {@link CaravanPatina#dust}, {@link CaravanWeather#mud}) on the bottom of its body, its wheels and
 * its horse's legs, its snow ({@link CaravanWeather#snow}) on the faces turned up to the sky; translucent layers of the
 * patina's textures over the same faces ({@link PatinaEmitter}: the mud's and the dust's, the snow's, each texture picked
 * by the share it covers), drawn after the body and the horse (order 1 of the queue). Within
 * {@code caravanes.detailDistance}, behind the client's {@code patina} (and {@code roofSnow} for the snow): its 1.46 brown
 * tint of the mud then gives way to it. Per caravan one {@link Live} kept from frame to frame (its three commands, the
 * wheels' centres, the horse's layers): no allocation per frame.
 */
public final class CaravanPatinaView {
	/** {@code patine_k.png}: the thickest {@code 12 k %} of the texels shown ({@link CaravanPatinaMask#cover}; 0 unused). */
	static final Identifier[] TEXTURES = new Identifier[CaravanPatinaMask.COVERS + 1];

	static {
		for (int k = 1; k <= CaravanPatinaMask.COVERS; k++) {
			TEXTURES[k] = MedievalShips.id("textures/misc/patine_" + k + ".png");
		}
	}
	/** A level under which nothing is drawn. */
	static final float LEAST = 0.01f;
	/** Gametest: bodies and horses drawn with a patina, and the time spent on them (since the start, nanoseconds). */
	public static long bodies, horses, nanos;

	private static final Map<BbModel, CaravanPatinaMask> BODY_MASKS = new WeakHashMap<>(), HORSE_MASKS = new WeakHashMap<>();
	private static final Map<CaravanEntity, Live> LIVE = new WeakHashMap<>();
	/** One for every caravan: the commands run one after the other on the render thread. */
	private static final PatinaEmitter EMITTER = new PatinaEmitter();

	private CaravanPatinaView() {
	}

	/** Gametest: quads of mud and dust, of snow written since the start. */
	public static long dirtQuads() {
		return PatinaEmitter.dirtQuads;
	}

	public static long snowQuads() {
		return PatinaEmitter.snowQuads;
	}

	/** Gametest: the layers made again (a level changed), and the time spent baking them (nanoseconds). */
	public static long rebakes() {
		return PatinaEmitter.rebakes;
	}

	public static long bakeNanos() {
		return PatinaEmitter.bakeNanos;
	}

	/** Forgets the masks (a resource reload). */
	public static void clear() {
		synchronized (BODY_MASKS) {
			BODY_MASKS.clear();
			HORSE_MASKS.clear();
		}
	}

	static CaravanPatinaMask bodyMask(BbModel m) {
		synchronized (BODY_MASKS) {
			return BODY_MASKS.computeIfAbsent(m, CaravanPatinaMask::body);
		}
	}

	static CaravanPatinaMask horseMask(BbModel m) {
		synchronized (BODY_MASKS) {
			return HORSE_MASKS.computeIfAbsent(m, CaravanPatinaMask::horse);
		}
	}

	/** A caravan's patina from frame to frame: its levels, its two commands, its wheels' centres, its horse's layers. */
	static final class Live {
		float mud, dust, snow;
		boolean red;
		/** The textures of the mud and the dust, of the snow (0: none drawn). */
		int dirtCover, snowCover;
		final float[] wheels = new float[PatinaEmitter.WHEELS * PatinaEmitter.WHEEL_FLOATS];
		/** Its layers worked out once per level of its patina. */
		final PatinaEmitter.Bake bake = new PatinaEmitter.Bake();
		final BodyPass body = new BodyPass(this, false), snowBody = new BodyPass(this, true);
		final HorsePass horse = new HorsePass(this);
		/** 1.49.4 (équipe C): its horse's armour, the mud's and the dust's pass, the snow's. */
		final ArmorPass armor = new ArmorPass(this, false), snowArmor = new ArmorPass(this, true);
	}

	// ---- 1.49.4 (équipe C): the armour's patina
	/** Gametest: armours drawn with a patina (since the start). */
	public static long armors;

	/**
	 * The horse's armour's layer (1.49.4, team C): the mud and the dust on the bottom of its skirts and of its caparison, the
	 * snow on its croup, its saddle and its crest ({@link PatinaEmitter#armor}), posed as its own pass: the horse posed again,
	 * the skirts swung by the same frame's numbers as the armour's own pass. No new state on the caravan: its weather's levels.
	 */
	static final class ArmorPass implements OrderedRenderCommandQueue.Custom {
		final Live live;
		final boolean snowPass;
		CaravanModels.Horse horse;
		HorseRig.Armor fit;
		List<HorseGait.Layer> layers = List.of();
		boolean cloth;
		double flare, trail, turn, beat, phase, beats, flutter, clock;
		final double[] legs = new double[ArmorCloth.LEGS];
		final double[] scratch = new double[2];
		int light;

		ArmorPass(Live live, boolean snowPass) {
			this.live = live;
			this.snowPass = snowPass;
		}

		@Override
		public void render(MatrixStack.Entry entry, VertexConsumer vertices) {
			long t0 = System.nanoTime(), q0 = RenderStats.quads;
			BbModel.Pose pose = horse.model().scratchPose();
			horse.rig().pose(pose, layers);
			BbModel.Pose armorPose = fit.model.scratchPose();
			if (cloth) {
				for (int l = 0; l < legs.length; l++) {
					legs[l] = horse.rig().legSwing1494(pose, l);
				}
				ArmorCloth.pose(fit.model, armorPose, fit.pans, flare, trail, turn, beat, phase, beats, flutter, clock, legs, scratch);
			}
			Live l = live;
			PatinaEmitter e = EMITTER.begin(entry, vertices, light, false).armor(l.mud, l.dust, l.red, l.snow, snowPass, fit.model.textureWidth);
			for (int i = 0; i < fit.parts.size(); i++) {
				e.armorMatrix(horse.rig().armorTransform(pose, fit, i));
				fit.model.renderPart(armorPose, fit.parts.get(i), -1, e.armorSink);
			}
			long dt = System.nanoTime() - t0;
			nanos += dt;
			CaravanRenderStats.nanos += dt;
			CaravanRenderStats.quads += RenderStats.quads - q0;
		}
	}

	/**
	 * The armour's patina (1.49.4, team C; in the horse's frame, after the armour): the mud's and the dust's layer, the snow's,
	 * with the swing of the armour's own pass ({@code legs} not read: worked out again from the horse posed).
	 */
	static void submitArmor(OrderedRenderCommandQueue queue, MatrixStack matrices, CaravanRenderer.State st, @Nullable CaravanModels.Horse horse,
			@Nullable HorseRig.Armor fit, List<HorseGait.Layer> layers, boolean cloth, double flare, double trail, double turn, double beat,
			double phase, double beats, double flutter, double clock, int light) {
		Live live = st.patina149;
		if (live == null || horse == null || fit == null || fit.parts.isEmpty()) {
			return;
		}
		boolean any = false;
		for (int k = 0; k < 2; k++) {
			int cover = k == 0 ? live.dirtCover : live.snowCover;
			if (cover <= 0) {
				continue;
			}
			ArmorPass p = k == 0 ? live.armor : live.snowArmor;
			p.horse = horse;
			p.fit = fit;
			p.layers = layers; // the renderer's own copy for this frame's commands
			p.cloth = cloth && !fit.pans.isEmpty();
			p.flare = flare;
			p.trail = trail;
			p.turn = turn;
			p.beat = beat;
			p.phase = phase;
			p.beats = beats;
			p.flutter = flutter;
			p.clock = clock;
			p.light = light;
			queue.getBatchingQueue(1).submitCustom(matrices, RenderLayers.entityTranslucent(TEXTURES[cover]), p);
			any = true;
		}
		if (any) {
			armors++;
		}
	}

	/** The body's layer (the mud's and the dust's, or the snow's): posed as its own pass, its inside hidden, its wheels told. */
	static final class BodyPass implements OrderedRenderCommandQueue.Custom {
		final Live live;
		final boolean snowPass;
		BbModel model;
		CaravanRig rig;
		CaravanRig.State rs;
		int[] inside;
		boolean animate, rigid;
		int light;

		BodyPass(Live live, boolean snowPass) {
			this.live = live;
			this.snowPass = snowPass;
		}

		@Override
		public void render(MatrixStack.Entry entry, VertexConsumer vertices) {
			long t0 = System.nanoTime(), q0 = RenderStats.quads;
			CaravanPatinaMask mask = bodyMask(model);
			BbModel.Pose pose = model.scratchPose();
			if (animate && rs != null) {
				rig.pose(pose, rs);
			}
			for (int b : inside) {
				model.hide(pose, model.bones.get(b));
			}
			model.rigidGroups = rigid;
			mask.shadeWheels(model, pose);
			Live l = live;
			model.render(pose, -1, EMITTER.begin(entry, vertices, light, RenderCulling.active()).body(mask, l.mud, l.dust, l.red, l.snow, l.wheels, l.bake,
					snowPass));
			long dt = System.nanoTime() - t0;
			nanos += dt;
			CaravanRenderStats.nanos += dt;
			CaravanRenderStats.quads += RenderStats.quads - q0;
		}
	}

	/** The horse's layer: its legs, posed as its own pass. */
	static final class HorsePass implements OrderedRenderCommandQueue.Custom {
		final Live live;
		CaravanModels.Horse horse;
		List<HorseGait.Layer> layers = List.of();
		int light;

		HorsePass(Live live) {
			this.live = live;
		}

		@Override
		public void render(MatrixStack.Entry entry, VertexConsumer vertices) {
			long t0 = System.nanoTime(), q0 = RenderStats.quads;
			BbModel m = horse.model();
			CaravanPatinaMask mask = horseMask(m);
			BbModel.Pose pose = m.scratchPose();
			horse.rig().pose(pose, layers);
			mask.shadeLegs(m, pose);
			Live l = live;
			m.render(pose, EMITTER.begin(entry, vertices, light, false).horse(mask, l.mud, l.dust, l.red, horse.rig().placement()).horseSink);
			horses++;
			long dt = System.nanoTime() - t0;
			nanos += dt;
			CaravanRenderStats.nanos += dt;
			CaravanRenderStats.quads += RenderStats.quads - q0;
		}
	}

	/**
	 * The state's patina this frame (after {@link CaravanLifeView#update}): within the details' distance and with the client's
	 * {@code patina}, the levels of the caravan's weather; the 1.46 brown tint of the mud left out then.
	 */
	static void update(CaravanEntity e, CaravanRenderer.State st, CaravanSettings s) {
		st.patina149 = null;
		if (!s.patina || !st.details) {
			return;
		}
		st.mud = 0; // the patina's layer instead of the 1.46 tint
		int w = e.weatherPacked();
		// the 1.46 client's mud setting still hides the mud
		float mud = s.mud ? (float) CaravanWeather.mud(w) : 0, dust = (float) CaravanPatina.dust(w), snow = s.roofSnow ? (float) CaravanWeather.snow(w) : 0;
		if (mud < LEAST && dust < LEAST && snow < LEAST) {
			return;
		}
		Live live;
		synchronized (LIVE) {
			live = LIVE.computeIfAbsent(e, k -> new Live());
		}
		live.mud = mud < LEAST ? 0 : mud;
		live.dust = dust < LEAST ? 0 : dust;
		live.snow = snow < LEAST ? 0 : snow;
		live.red = CaravanPatina.redDust(w);
		live.dirtCover = CaravanPatinaMask.cover(CaravanPatinaMask.dirtCover(CaravanPatinaMask.mudAlpha(live.mud), CaravanPatinaMask.dustAlpha(live.dust)));
		live.snowCover = CaravanPatinaMask.cover(CaravanPatinaMask.snowCover(live.snow));
		st.patina149 = live;
	}

	/** The body's layer (in the body's frame, after its own pass): {@code model}, {@code rig} and {@code inside} those it was drawn with. */
	static void submitBody(OrderedRenderCommandQueue queue, MatrixStack matrices, CaravanRenderer.State st, @Nullable BbModel model, @Nullable CaravanRig rig,
			CaravanRig.State rs, boolean animate, int[] inside, int light) {
		Live live = st.patina149;
		if (live == null || model == null || rig == null) {
			return;
		}
		if (live.dirtCover > 0) {
			submitPass(queue, matrices, live.body, live.dirtCover, model, rig, rs, animate, inside, light);
		}
		if (live.snowCover > 0) {
			submitPass(queue, matrices, live.snowBody, live.snowCover, model, rig, rs, animate, inside, light);
		}
		if (live.dirtCover > 0 || live.snowCover > 0) {
			bodies++;
		}
	}

	private static void submitPass(OrderedRenderCommandQueue queue, MatrixStack matrices, BodyPass p, int cover, BbModel model, CaravanRig rig,
			CaravanRig.State rs, boolean animate, int[] inside, int light) {
		p.model = model;
		p.rig = rig;
		p.rs = rs; // the renderer's own copy for this frame's commands
		p.inside = inside;
		p.animate = animate;
		p.rigid = !CaravanPerf.legacy;
		p.light = light;
		queue.getBatchingQueue(1).submitCustom(matrices, RenderLayers.entityTranslucent(TEXTURES[cover]), p);
	}

	/** The horse's legs (in the horse's frame, after its coat and markings): nothing on clean legs. */
	static void submitHorse(OrderedRenderCommandQueue queue, MatrixStack matrices, CaravanRenderer.State st, @Nullable CaravanModels.Horse horse,
			List<HorseGait.Layer> layers, int light) {
		Live live = st.patina149;
		if (live == null || horse == null || live.dirtCover == 0) {
			return;
		}
		HorsePass p = live.horse;
		p.horse = horse;
		p.light = light;
		p.layers = layers; // the renderer's own copy for this frame's commands
		queue.getBatchingQueue(1).submitCustom(matrices, RenderLayers.entityTranslucent(TEXTURES[live.dirtCover]), p);
	}
}
