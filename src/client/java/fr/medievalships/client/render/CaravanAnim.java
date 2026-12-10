package fr.medievalships.client.render;

import java.util.ArrayList;
import java.util.List;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.Entity;
import net.minecraft.particle.BlockStateParticleEffect;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.tag.FluidTags;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.math.random.Random;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.caravan.CaravanReactions;
import fr.medievalships.client.caravan.CaravanSoundsOnce;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.HoofContacts;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanPendulum;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanSpurs;
import fr.medievalships.core.caravan.HorseGait;
import fr.medievalships.data.ConfigManager;

/**
 * What a caravan keeps from one frame to the next on the client (1.42.0, in {@link CaravanEntity#renderData}): its horse's
 * gait and its reactions to the changes of step (mixed into the gait), the hooves' contacts with the ground (each landing
 * plays the step of the block under that hoof, where it lands, and raises a little dust at the trot and the gallop, a
 * splash in a shallow puddle), the lanterns' pendulums (the body's {@code lanterne_*} bones and the hanging attachments),
 * the dust behind the wheels, the night's sparks of the lights, the driver's words and the horse's answer heard once per
 * change. Advanced by the renderer each frame it draws the caravan, and by the client's tick when it is not drawn (out of
 * sight: its steps and words are still heard).
 */
public final class CaravanAnim {
	/** Stats for the gametest: hoof steps played, reactions seen, dust and splashes raised, reaction sounds played. */
	public static int stepsPlayed, reactionsSeen, dustRaised, splashes, reactionSounds;
	/** 1.44.0, the gametest: touches of the spurs (and refusals) the horse answered, and their sounds played. */
	public static int spursSeen, spurSounds;
	/** Seconds without a frame after which the client's tick advances it itself. */
	private static final double STALE = 0.1;
	/** Faster than this (blocks per tick): the trot and the gallop raise dust behind the wheels and under the hooves. */
	static final double DUSTY = 0.13;

	@Nullable
	final CaravanModels.Horse horse;
	@Nullable
	final HorseGait gait;
	@Nullable
	final BbModel.Pose horsePose;
	@Nullable
	private final HoofContacts hooves;
	private final double[][] hoofPos;
	private long lastNanos;
	private float lastHorseYaw;
	private double turn;
	private int reactedSerial;
	/** 1.44.0: the last touch of the spurs answered. */
	private int spurredSerial;
	private int gearTracked = Integer.MIN_VALUE;
	/** This frame's layers of the horse's animations (a copy: the commands run later). */
	final List<HorseGait.Layer> layers = new ArrayList<>();
	/** Is {@link #horsePose} this frame's? */
	boolean posed;
	/** 1.45.0: drawn with its level of detail last frame (kept in a band about {@code caravanes.lodDistance}). */
	boolean lod;
	private CaravanPendulum[] lanterns = new CaravanPendulum[0];
	private CaravanPendulum[] hangs = new CaravanPendulum[0];
	final double[] noSwing = new double[0];
	double[] swingPitch = noSwing, swingRoll = noSwing;
	/** The lights' flames this frame, in the body's frame, and their kinds (for the night's sparks). */
	final List<double[]> flames = new ArrayList<>();
	final List<String> flameKinds = new ArrayList<>();
	/** The horse animation chosen for the last reaction (the gametest), null when none yet. */
	@Nullable
	public String lastReaction;
	public int steps;
	private final Random random = Random.create();
	/** 1.48.0 (team C): the swing of the barding's cloth ({@link fr.medievalships.client.model.ArmorCloth}). */
	public final fr.medievalships.client.model.ArmorCloth.Swing cloth148 = new fr.medievalships.client.model.ArmorCloth.Swing();
	/** 1.48.1 (team D): the swing of the roof's borders and curtains ({@link fr.medievalships.client.model.CaravanCloth}). */
	public final fr.medievalships.client.model.CaravanCloth.Swing roof1481 = new fr.medievalships.client.model.CaravanCloth.Swing();

	private CaravanAnim(@Nullable CaravanModels.Horse horse, long seed) {
		this.horse = horse;
		if (horse != null) {
			CaravanModels.Horse h = horse;
			gait = new HorseGait(horse.speeds(), h::length, seed);
			horsePose = horse.model().newPose();
			hooves = horse.rig().hoofCount() > 0 ? new HoofContacts(horse.rig().hoofRestHeights()) : null;
		} else {
			gait = null;
			horsePose = null;
			hooves = null;
		}
		hoofPos = new double[4][3];
	}

	/** The caravan's own, made (or remade, the horse's model changed at a reload) when needed. */
	public static CaravanAnim of(CaravanEntity e) {
		CaravanModels.Horse horse = CaravanModels.horse();
		if (e.renderData instanceof CaravanAnim a && a.horse == horse) {
			return a;
		}
		CaravanAnim a = new CaravanAnim(horse, e.getUuid().getLeastSignificantBits());
		a.lastHorseYaw = e.horseYaw(1f);
		a.reactedSerial = e.reactionSerial();
		a.spurredSerial = e.spurSerial();
		e.renderData = a;
		return a;
	}

	/** The pendulums of the body's lanterns and of the hanging attachments ({@code hangs} of them, by attachment index). */
	void pendulums(int bodyLanterns, int attachments) {
		if (lanterns.length != bodyLanterns) {
			lanterns = new CaravanPendulum[bodyLanterns];
			for (int i = 0; i < bodyLanterns; i++) {
				lanterns[i] = new CaravanPendulum(0.36 + 0.05 * (i % 3));
			}
			swingPitch = new double[bodyLanterns];
			swingRoll = new double[bodyLanterns];
		}
		if (hangs.length != attachments) {
			hangs = new CaravanPendulum[attachments];
		}
	}

	/** The pendulum of a hanging attachment (made at its chain's length), or null. */
	@Nullable
	CaravanPendulum hang(int index, double length) {
		if (index < 0 || index >= hangs.length) {
			return null;
		}
		if (hangs[index] == null) {
			hangs[index] = new CaravanPendulum(length);
		}
		return hangs[index];
	}

	/**
	 * One step of everything that moves with time: the reaction to a fresh change of step, the gait, the horse's pose, the
	 * hooves' contacts (when {@code effects}), the pendulums. Time is the wall clock's (a frame or a tick, capped).
	 */
	public void advance(CaravanEntity e, float tp, boolean animate, boolean effects) {
		long now = System.nanoTime();
		double dt = lastNanos == 0 || !Double.isNaN(CaravanPerf.testTime) ? 0 : Math.min(0.25, Math.max(0, (now - lastNanos) / 1e9)); // 1.45.0: frozen for the measure's paired captures
		lastNanos = now;
		float hy = e.horseYaw(tp);
		if (dt > 1e-4) {
			double t = ShipPose.wrapDegrees(hy - lastHorseYaw) / (dt * 20.0);
			turn += (t - turn) * Math.min(1, dt * 8);
		}
		lastHorseYaw = hy;
		int serial = e.reactionSerial();
		double kick = 0;
		if (serial != reactedSerial) {
			reactedSerial = serial;
			reactionsSeen++;
			if (gait != null) {
				lastReaction = gait.react(e.reaction(), e.gear());
			}
			kick = e.reaction().up() ? -0.5 : e.reaction() == CaravanGears.Reaction.NONE ? 0 : 0.6;
		}
		int spurs = e.spurSerial();
		if (spurs != spurredSerial) {
			// 1.44.0: a touch of the spurs (the horse answers harder) or a refusal (it shakes its head)
			spurredSerial = spurs;
			spursSeen++;
			boolean refused = e.spurEvent() == CaravanSpurs.Event.REFUSE;
			if (gait != null) {
				lastReaction = gait.spurred(refused);
			}
			kick = refused ? 0.5 : -0.9;
		}
		layers.clear();
		posed = false;
		if (gait != null && animate) {
			// 1.49.0 (équipe B): unhitched at the camp, the horse's own pace (backing into the shafts too), its head down to graze
			fr.medievalships.caravan.CaravanBivouac camp149 = e.bivouac149();
			boolean out149 = camp149.horseOut(e);
			int act149 = camp149.horseActivity(e);
			gait.graze149(out149 && (act149 == fr.medievalships.core.caravan.CaravanCamp.GRAZE || act149 == fr.medievalships.core.caravan.CaravanCamp.DRINK), dt);
			gait.update(out149 ? camp149.horseSpeed() : e.forwardSpeed(), turn, dt);
			layers.addAll(gait.layers());
			fr.medievalships.client.caravan.CaravanTerrainClient.horseLayers(e, tp, layers); // 1.46.0: pulling up a slope
			if (horsePose != null) {
				horse.rig().pose(horsePose, layers);
				posed = true;
				if (effects && hooves != null && dt > 0) {
					contacts(e, tp, dt);
				}
			}
		}
		if (animate && dt > 0) {
			swing(e, dt, kick);
			if (gait != null) {
				// 1.48.0 (team C): the barding's skirts and fringes float with the speed, the turns and the beat of the steps
				cloth148.update(dt, e.forwardSpeed(), e.acceleration(), -e.turnRate(), gait.weight(HorseGait.WALK), gait.weight(HorseGait.TROT),
						gait.weight(HorseGait.GALLOP) + gait.weight(HorseGait.CANTER), gait.phase());
			}
		} else if (!animate) {
			cloth148.rest();
		}
		if (animate && dt > 0) {
			// 1.48.1 (team D): the roof's borders flare out with the speed, trail back, open on the outer side of the turns
			double w = gait == null ? 0 : gait.weight(HorseGait.WALK), t = gait == null ? 0 : gait.weight(HorseGait.TROT);
			double g = gait == null ? 0 : gait.weight(HorseGait.GALLOP) + gait.weight(HorseGait.CANTER);
			roof1481.update(dt, e.forwardSpeed(), e.acceleration(), -e.turnRate(), e.roughness(), kick, random.nextGaussian(), w, t, g);
		} else if (!animate) {
			roof1481.rest();
		}
	}

	/** The hooves landing this step: the step of the block under each, where it lands; dust at the trot and the gallop. */
	private void contacts(CaravanEntity e, float tp, double dt) {
		horse.rig().hoofPositions(horsePose, hoofPos);
		int n = hooves.update(hoofPos, dt);
		if (n == 0 || !(e.getEntityWorld() instanceof ClientWorld world)) {
			return;
		}
		double[] hl = e.horseLocal(tp);
		ShipPose horseFrame = new ShipPose(hl[0], hl[1], hl[2], e.articulation(tp));
		ShipPose body = e.pose(tp);
		double v = Math.abs(e.forwardSpeed());
		float volume = (float) (0.3 + 0.55 * Math.min(1, v / 0.26));
		CaravanSettings s = ConfigManager.server().caravanes;
		for (int i = 0; i < hooves.hooves(); i++) {
			if (!hooves.touched(i)) {
				continue;
			}
			double[] b = horseFrame.toWorld(hoofPos[i][0], hoofPos[i][1], hoofPos[i][2]);
			double[] w = body.toWorld(b[0], b[1], b[2]);
			Vec3d at = new Vec3d(w[0], w[1], w[2]);
			float pitch = 0.92f + random.nextFloat() * 0.16f;
			if (CaravanSoundsOnce.step(world, at, at, volume, pitch)) {
				steps++;
				stepsPlayed++;
			}
			if (s.gaitParticles && v > DUSTY && s.particleChance > 0) {
				kickUp(world, at, 2, 0.06, s.particleChance);
			}
			fr.medievalships.client.caravan.CaravanTerrainClient.hoof(world, e, at, body.y() + hl[1], v); // 1.46.0: a splash in a ford, a print
		}
		fr.medievalships.client.caravan.CaravanFineryClient.hooves(world, e, n, v); // 1.47.0 (team C): the collar's bells
	}

	/** A puff of the ground's own dust (its block: dirt, gravel, sand, grass) at a point, or a splash in a shallow puddle. */
	void kickUp(ClientWorld world, Vec3d at, int count, double up, double chance) {
		BlockPos pos = BlockPos.ofFloored(at.x, at.y + 0.05, at.z);
		if (world.getFluidState(pos).isIn(FluidTags.WATER) && !world.getBlockState(pos.down()).isAir()
				&& !world.getFluidState(pos.up()).isIn(FluidTags.WATER)) {
			for (int k = 0; k < count + 2; k++) {
				if (random.nextDouble() < chance) {
					world.addParticleClient(ParticleTypes.SPLASH, at.x + (random.nextDouble() - 0.5) * 0.4, pos.getY() + 0.9,
							at.z + (random.nextDouble() - 0.5) * 0.4, (random.nextDouble() - 0.5) * 0.1, 0.12, (random.nextDouble() - 0.5) * 0.1);
					splashes++;
				}
			}
			return;
		}
		BlockState ground = CaravanSoundsOnce.ground(world, at);
		if (ground == null || ground.isAir()) {
			return;
		}
		ParticleEffect dust = new BlockStateParticleEffect(ParticleTypes.BLOCK, ground);
		for (int k = 0; k < count; k++) {
			if (random.nextDouble() < chance) {
				world.addParticleClient(dust, at.x + (random.nextDouble() - 0.5) * 0.3, Math.floor(at.y + 0.05) + 0.1,
						at.z + (random.nextDouble() - 0.5) * 0.3, (random.nextDouble() - 0.5) * 0.08, up + random.nextDouble() * 0.05,
						(random.nextDouble() - 0.5) * 0.08);
				dustRaised++;
			}
		}
	}

	/** The pendulums: left behind when it speeds up, thrown forward braking, outwards in the turns, shaken by the road. */
	private void swing(CaravanEntity e, double dt, double kick) {
		double v = e.forwardSpeed();
		double forward = CaravanPendulum.perSecond2(e.acceleration());
		double right = CaravanPendulum.sideways(v, -e.turnRate());
		double vv = Math.min(1, Math.abs(v) / 0.26);
		double gaitShake = gait == null ? vv : 0.25 * gait.weight(HorseGait.WALK) + 0.6 * gait.weight(HorseGait.TROT)
				+ gait.weight(HorseGait.GALLOP) + 0.9 * gait.weight(HorseGait.CANTER);
		double road = Math.min(1.2, e.roughness() * 2 + vv * (0.25 + gaitShake));
		// 1.44.0: the pendulums livelier with the body's sway (caravanes.swayScale, 1 = 1.43.0)
		double sway = Math.max(1, ConfigManager.server().caravanes.swayScale);
		double scale = 0.06 * Math.sqrt(dt * 60) * road * sway;
		for (int i = 0; i < lanterns.length; i++) {
			lanterns[i].update(dt, forward, right, random.nextGaussian() * scale + kick);
			swingPitch[i] = lanterns[i].pitch();
			swingRoll[i] = lanterns[i].roll();
		}
		for (CaravanPendulum p : hangs) {
			if (p != null) {
				p.update(dt, forward, right, random.nextGaussian() * scale + kick);
			}
		}
	}

	/** How much of the horse's gait is a walk, a trot, a gallop (the canter counts as a gallop): the body's suspension. */
	double[] gaitWeights() {
		if (gait == null) {
			return new double[] {0, 0, 0};
		}
		return new double[] {gait.weight(HorseGait.WALK), gait.weight(HorseGait.TROT), gait.weight(HorseGait.GALLOP) + gait.weight(HorseGait.CANTER)};
	}

	double stride() {
		return gait == null ? 0 : gait.phase();
	}

	// ------------------------------------------------------------------ the client's tick

	/**
	 * Each client tick of a caravan: the words and the horse's answer to a fresh change of step (once), the waiting sounds,
	 * the dust behind the wheels, the lights' sparks at night; its animation advanced here when no frame drew it lately.
	 */
	public static void tick(CaravanEntity e) {
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc.gameRenderer == null || mc.gameRenderer.getCamera() == null || !(e.getEntityWorld() instanceof ClientWorld world)) {
			return;
		}
		CaravanSettings s = ConfigManager.server().caravanes;
		CaravanAnim a = of(e);
		Vec3d cam = mc.gameRenderer.getCamera().getCameraPos();
		double d2 = cam.squaredDistanceTo(e.getX(), e.getY(), e.getZ());
		boolean effects = d2 < s.effectsDistance * s.effectsDistance;
		if (a.lastNanos == 0 || (System.nanoTime() - a.lastNanos) / 1e9 > STALE) {
			a.advance(e, 1f, d2 < s.animationDistance * s.animationDistance, effects);
		}
		int gear = e.gear();
		int from = a.gearTracked == Integer.MIN_VALUE ? gear : a.gearTracked;
		a.gearTracked = gear;
		if (e.heardSerial != e.reactionSerial()) {
			e.heardSerial = e.reactionSerial();
			if (d2 < 48 * 48) {
				reactionSounds++;
				CaravanReactions.play(e.reaction(), from, gear, e.getId(), e.gearChangeTick(), a.mouth(e, mc), a.muzzle(e));
			}
		}
		if (e.heardSpurSerial != e.spurSerial()) {
			// 1.44.0: the spurs' snap and the horse's strong breath, or its angry neigh; the dust it kicks up
			e.heardSpurSerial = e.spurSerial();
			CaravanSpurs.Event ev = e.spurEvent();
			if (d2 < 48 * 48) {
				spurSounds++;
				CaravanReactions.playSpur(ev, e.getId(), (long) (world.getTime() - e.spurAge(0)), a.mouth(e, mc), a.muzzle(e));
			}
			if (effects && s.particles && s.particleChance > 0 && ev == CaravanSpurs.Event.SPUR) {
				a.spurDust(world, e, s.particleChance);
			}
		}
		if (!effects || !s.particles || s.particleChance <= 0) {
			return;
		}
		double v = e.forwardSpeed();
		ShipPose body = e.pose();
		if (s.gaitParticles && Math.abs(v) > DUSTY) {
			// behind the rear wheels, where their rims leave the ground
			CaravanSpec spec = e.spec();
			double back = spec.rearAxleZ() - Math.signum(v) * (spec.rearRadius() * 0.6);
			for (int side = -1; side <= 1; side += 2) {
				if (a.random.nextDouble() < 0.45 * s.particleChance) {
					double[] w = body.toWorld(side * spec.halfTrack(), 0.05, back);
					a.kickUp(world, new Vec3d(w[0], w[1], w[2]), 1, 0.03 + Math.abs(v) * 0.2, 1);
				}
			}
		}
		if (!a.flames.isEmpty() && night(world, e) > 0.5) {
			for (int i = 0; i < a.flames.size(); i++) {
				if (a.random.nextDouble() >= 0.025 * s.particleChance) {
					continue;
				}
				double[] f = a.flames.get(i);
				double[] w = body.toWorld(f[0], f[1], f[2]);
				ParticleEffect spark = switch (a.flameKinds.get(i)) {
					case "ame" -> ParticleTypes.SOUL_FIRE_FLAME;
					case "violette" -> ParticleTypes.WITCH;
					case "cuivre" -> ParticleTypes.GLOW;
					default -> ParticleTypes.SMALL_FLAME;
				};
				world.addParticleClient(spark, w[0] + (a.random.nextDouble() - 0.5) * 0.12, w[1] + 0.12, w[2] + (a.random.nextDouble() - 0.5) * 0.12,
						0, 0.006 + a.random.nextDouble() * 0.006, 0);
			}
		}
	}

	/** 1.44.0: a touch of the spurs: a burst of the ground's dust under the horse's hooves and behind the wheels. */
	private void spurDust(ClientWorld world, CaravanEntity e, double chance) {
		ShipPose body = e.pose();
		double[] hl = e.horseLocal(1f);
		ShipPose horseFrame = new ShipPose(hl[0], hl[1], hl[2], e.articulation(1f));
		for (double[] at : new double[][] {{0.35, -0.4}, {-0.35, -0.4}, {0.35, 0.8}, {-0.35, 0.8}}) {
			double[] b = horseFrame.toWorld(at[0], 0.05, at[1]);
			double[] w = body.toWorld(b[0], b[1], b[2]);
			kickUp(world, new Vec3d(w[0], w[1], w[2]), 4, 0.14, chance);
		}
		CaravanSpec spec = e.spec();
		for (int side = -1; side <= 1; side += 2) {
			double[] w = body.toWorld(side * spec.halfTrack(), 0.05, spec.rearAxleZ() - spec.rearRadius() * 0.6);
			kickUp(world, new Vec3d(w[0], w[1], w[2]), 3, 0.1, chance);
		}
	}

	/** How dark it is around a caravan (0 day in the open, 1 night or underground). */
	static double night(ClientWorld world, Entity e) {
		BlockPos pos = BlockPos.ofFloored(e.getX(), e.getY() + 1.5, e.getZ());
		double sky = world.getLightLevel(net.minecraft.world.LightType.SKY, pos) / 15.0;
		double dark = Math.min(1, world.getAmbientDarkness() / 10.0);
		return Math.max(0, Math.min(1, dark * sky + (1 - sky) * 0.8));
	}

	/** Where the driver's words come from: his mouth (the listener's own position when he is the one driving). */
	private Vec3d mouth(CaravanEntity e, MinecraftClient mc) {
		Entity driver = e.driver();
		if (driver != null && driver == mc.player) {
			return mc.player.getEyePos();
		}
		if (driver != null) {
			return driver.getEyePos();
		}
		CaravanSpec.Seat seat = e.spec().seat(CaravanSpec.DRIVER);
		double[] w = e.pose().toWorld(seat.x(), seat.y() + 1.0, seat.z());
		return new Vec3d(w[0], w[1], w[2]);
	}

	/** Where the horse's head is (its bit), for its snort and its neigh. */
	private Vec3d muzzle(CaravanEntity e) {
		double[] hl = e.horseLocal(1f);
		double[] local;
		if (horse != null && horsePose != null) {
			double[][] bit = horse.rig().bit(posed ? horsePose : horse.model().newPose());
			ShipPose horseFrame = new ShipPose(hl[0], hl[1], hl[2], e.articulation(1f));
			local = horseFrame.toWorld((bit[0][0] + bit[1][0]) / 2, (bit[0][1] + bit[1][1]) / 2, (bit[0][2] + bit[1][2]) / 2);
		} else {
			local = new double[] {hl[0], hl[1] + 1.5, hl[2] + 1.2};
		}
		double[] w = e.pose().toWorld(local[0], local[1], local[2]);
		return new Vec3d(w[0], w[1], w[2]);
	}
}
