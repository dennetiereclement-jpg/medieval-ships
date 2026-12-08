package fr.medievalships.client.caravan;

import java.util.List;
import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.rendering.v1.world.WorldRenderContext;
import net.fabricmc.fabric.api.client.rendering.v1.world.WorldRenderEvents;
import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.render.OverlayTexture;
import net.minecraft.client.render.RenderLayers;
import net.minecraft.client.render.VertexConsumer;
import net.minecraft.client.render.WorldRenderer;
import net.minecraft.client.sound.MovingSoundInstance;
import net.minecraft.client.sound.SoundInstance;
import net.minecraft.client.util.math.MatrixStack;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.registry.tag.FluidTags;
import net.minecraft.registry.tag.TagKey;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.MathHelper;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.math.random.Random;
import net.minecraft.util.shape.VoxelShape;

import fr.medievalships.MedievalShips;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanGround;
import fr.medievalships.client.model.HorseRig;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.VehicleSoundSettings;
import fr.medievalships.core.caravan.CaravanFord;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSlope;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanTracks;
import fr.medievalships.core.caravan.HorseGait;
import fr.medievalships.data.ConfigManager;

/**
 * 1.46.0, the ground as the client sees and hears it (each caravan's client tick, chained on
 * {@link CaravanEntity#clientTicker}; the horse's layers and the hooves' landings from {@code CaravanAnim}):
 *
 * <ul>
 * <li>slopes: the driver's brake (the shoes squealing on the rims, {@code vehicle.caravan.brake_loop}, synthesised in
 * {@code tools/audio}), the horse pulling up a marked climb (its neck stretched, its head low, its strong breath:
 * {@code entity.horse.breathe}), the body and the horse tilted with the slope;</li>
 * <li>fords: big splashes at the wheels and the hooves, a wake behind the rear wheels, the game's water sounds, the wheels
 * dripping a few seconds after;</li>
 * <li>ruts ({@code caravanes.wheelTracks}): the rear wheels' tracks and the hoof prints on soft ground (the block tag
 * {@code medievalships:caravan_ornieres}), flat decals on the top of the blocks tinted by the ground, fading out over
 * {@code wheelTrackSeconds}, at most {@value CaravanTracks#DEFAULT_CAPACITY} for every caravan together, not drawn far
 * away ({@link CaravanTracks}). Nothing of it on the server.</li>
 * </ul>
 */
public final class CaravanTerrainClient {
	/** {@code medievalships:caravan_ornieres}: the soft grounds that keep tracks. */
	public static final TagKey<Block> SOFT = TagKey.of(RegistryKeys.BLOCK, MedievalShips.id("caravan_ornieres"));
	public static final Identifier BRAKE = MedievalShips.id("vehicle.caravan.brake_loop");
	private static final Identifier TEXTURE = MedievalShips.id("textures/misc/ornieres.png");
	private static final String PADDLE = "minecraft:entity.boat.paddle_water", SWIM = "minecraft:entity.generic.swim",
			SPLASH = "minecraft:entity.generic.splash", BREATHE = "minecraft:entity.horse.breathe";
	/** The marks of every caravan together (client). */
	public static final CaravanTracks TRACKS = new CaravanTracks();
	/** For the gametest: splashes, wake particles, drips, the fords' sounds, brake loops started and ticks heard, breaths. */
	public static int splashes, wakes, drips, fordSounds, brakeLoops, brakeTicks, breaths;
	/** For the gametest: ruts and prints laid, marks drawn in the last frame. */
	public static int tracksLaid, printsLaid, tracksDrawn;

	private static final Map<CaravanEntity, Local> LOCAL = new WeakHashMap<>();
	private static final BlockPos.Mutable MUT = new BlockPos.Mutable();
	/** Scratch (client thread): a soft ground's colour and light; the axles' z and wheels' radii of the caravan at hand. */
	private static final int[] COLOR_LIGHT = new int[2];
	private static final double[] AXLES = new double[2], RADII = new double[2];
	/** The quads of the last frame: x, y, z (camera relative), u, v, colour, light per vertex. */
	private static float[] quads = new float[CaravanTracks.DEFAULT_CAPACITY * 4 * 5];
	private static int[] quadInts = new int[CaravanTracks.DEFAULT_CAPACITY * 4 * 2];
	private static ClientWorld lastWorld;

	/** One caravan's own: its rear wheels' tracks, its brake's sound, its next breath, its last ford. */
	private static final class Local {
		final CaravanTracks.Trail[] wheels = {new CaravanTracks.Trail(), new CaravanTracks.Trail()};
		BrakeLoop brake;
		long nextBreath, nextPaddle;
		boolean wasInFord;
	}

	private CaravanTerrainClient() {
	}

	public static void init() {
		Consumer<CaravanEntity> before = CaravanEntity.clientTicker;
		CaravanEntity.clientTicker = c -> {
			if (before != null) {
				before.accept(c);
			}
			tick(c);
		};
		WorldRenderEvents.BEFORE_ENTITIES.register(CaravanTerrainClient::render);
		ClientTickEvents.END_CLIENT_TICK.register(client -> {
			if (client.world != lastWorld) {
				lastWorld = client.world;
				TRACKS.clear();
			}
			if (client.world != null) {
				TRACKS.setLifeSeconds(ConfigManager.server().caravanes.wheelTrackSeconds);
				TRACKS.prune(client.world.getTime());
			}
		});
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> {
			TRACKS.clear();
			LOCAL.clear();
		});
	}

	// ------------------------------------------------------------------ each caravan's tick

	private static void tick(CaravanEntity c) {
		CaravanGround g = c.ground();
		g.clientTick(c.slopeGrade(), c.forwardSpeed());
		MinecraftClient mc = MinecraftClient.getInstance();
		if (!(c.getEntityWorld() instanceof ClientWorld world) || mc.gameRenderer == null || mc.gameRenderer.getCamera() == null) {
			return;
		}
		CaravanSettings cs = ConfigManager.server().caravanes;
		Local l = LOCAL.computeIfAbsent(c, k -> new Local());
		Vec3d cam = mc.gameRenderer.getCamera().getCameraPos();
		double d2 = cam.squaredDistanceTo(c.getX(), c.getY(), c.getZ());
		long now = world.getTime();
		brake(mc, c, l, d2 < 40 * 40);
		breath(c, l, now, d2 < 40 * 40);
		boolean effects = d2 < cs.effectsDistance * cs.effectsDistance;
		if (effects && cs.particles && cs.particleChance > 0) {
			ford(world, c, l, cs, now);
		}
		if (cs.wheelTracks && d2 < drawDistance(cs) * drawDistance(cs)) {
			ruts(world, c, l, now);
		} else {
			l.wheels[0].cut();
			l.wheels[1].cut();
		}
	}

	private static double drawDistance(CaravanSettings cs) {
		return Math.max(16, cs.effectsDistance + 16);
	}

	// ------------------------------------------------------------------ slopes: the brake, the pull

	/** The brake's squeal at the rear wheels, as loud as the driver brakes and the team rolls. */
	private static void brake(MinecraftClient mc, CaravanEntity c, Local l, boolean near) {
		VehicleSoundSettings vs = ConfigManager.server().vehicleSounds;
		double k = c.ground().brake(1f) * Math.min(1, Math.abs(c.forwardSpeed()) / 0.12);
		float target = near && vs != null && vs.enabled ? (float) (k * 0.55 * vs.volume) : 0f;
		Vec3d at = rearAxle(c);
		if (l.brake != null && (l.brake.isDone() || !mc.getSoundManager().isPlaying(l.brake) && l.brake.started)) {
			l.brake = null;
		}
		if (l.brake == null) {
			if (target > 0.03f && mc.getSoundManager() != null && mc.getSoundManager().get(BRAKE) != null) {
				l.brake = new BrakeLoop(at);
				l.brake.target = target;
				mc.getSoundManager().play(l.brake);
				brakeLoops++;
			}
			return;
		}
		l.brake.target = target;
		l.brake.move(at);
		if (target > 0.03f) {
			brakeTicks++;
		}
	}

	/** The horse's strong breath on a hard climb, every second and a half or two. */
	private static void breath(CaravanEntity c, Local l, long now, boolean near) {
		double pull = c.ground().pull(1f);
		if (!near || pull < 0.35 || now < l.nextBreath) {
			return;
		}
		l.nextBreath = now + 30 + c.getEntityWorld().getRandom().nextInt(16);
		ShipPose body = c.pose();
		double[] hl = c.horseLocal(1f);
		double[] m = new ShipPose(hl[0], hl[1], hl[2], c.articulation(1f)).toWorld(0, 1.7, 1.5);
		double[] w = body.toWorld(m[0], m[1], m[2]);
		CaravanSoundsOnce.play(BREATHE, new Vec3d(w[0], w[1], w[2]), (float) (0.55 + 0.45 * pull), 0.78f + c.getEntityWorld().getRandom().nextFloat() * 0.1f, 0);
		breaths++;
	}

	/**
	 * {@code CaravanAnim}: the horse pulling up a marked climb (its neck stretched, its head low: {@link HorseRig#PULL}, how
	 * hard as its weight) and tilted with the slope (its time: the tilt in degrees).
	 */
	public static void horseLayers(CaravanEntity e, float tp, List<HorseGait.Layer> layers) {
		double pull = e.ground().pull(tp);
		double tilt = CaravanSlope.tilt(e.ground().slope(tp)) * 0.6;
		if (pull > 0.01 || Math.abs(tilt) > 0.2) {
			layers.add(new HorseGait.Layer(HorseRig.PULL, (float) tilt, (float) pull, HorseGait.MIX_NECK));
		}
	}

	private static Vec3d rearAxle(CaravanEntity c) {
		double[] w = c.pose().toWorld(0, 0.4, c.spec().rearAxleZ());
		return new Vec3d(w[0], w[1], w[2]);
	}

	/** The brake's loop: follows the rear axle, fades towards its target, done once silent. */
	static final class BrakeLoop extends MovingSoundInstance {
		float target, level;
		boolean started;

		BrakeLoop(Vec3d at) {
			super(SoundEvent.of(BRAKE), SoundCategory.NEUTRAL, SoundInstance.createRandom());
			this.repeat = true;
			this.repeatDelay = 0;
			this.attenuationType = AttenuationType.LINEAR;
			this.volume = 0.01f;
			move(at);
		}

		void move(Vec3d at) {
			this.x = at.x;
			this.y = at.y;
			this.z = at.z;
		}

		@Override
		public void tick() {
			started = true;
			level += (target - level) * 0.25f;
			volume = Math.max(0f, level);
			pitch = 0.92f + 0.16f * Math.min(1f, level * 2f);
			if (target <= 0.001f && level < 0.01f) {
				setDone();
			}
		}

		@Override
		public boolean shouldAlwaysPlay() {
			return true;
		}
	}

	// ------------------------------------------------------------------ fords

	/** In a ford: splashes at the wheels, a wake behind, the water's sound; out of it: the wheels drip a few seconds. */
	private static void ford(ClientWorld world, CaravanEntity c, Local l, CaravanSettings cs, long now) {
		Random r = world.getRandom();
		CaravanSpec spec = c.spec();
		ShipPose body = c.pose();
		double v = c.forwardSpeed(), speed = Math.abs(v);
		double chance = cs.particleChance;
		boolean inFord = c.fordShare() > 0;
		if (inFord && !l.wasInFord && speed > 0.03) {
			Vec3d at = rearAxle(c);
			CaravanSoundsOnce.play(SPLASH, at, (float) Math.min(0.6, 0.2 + speed * 1.5), 1.1f + r.nextFloat() * 0.2f, 0);
			fordSounds++;
		}
		l.wasInFord = inFord;
		double y = c.getY();
		double ht = spec.halfTrack();
		if (inFord) {
			AXLES[0] = spec.rearAxleZ();
			AXLES[1] = spec.frontAxleZ();
			boolean wetAny = false;
			for (double az : AXLES) {
				for (int side = -1; side <= 1; side += 2) {
					double[] w = body.toWorld(side * ht, 0, az);
					int sy = waterSurface(world, w[0], y, w[2]);
					if (sy == Integer.MIN_VALUE) {
						continue;
					}
					wetAny = true;
					if (speed < 0.02) {
						continue;
					}
					// the rim throws the water up and out, more the faster it rolls
					int n = (int) (speed * 14 * chance + r.nextDouble());
					double fx = -Math.sin(Math.toRadians(c.getYaw())), fz = Math.cos(Math.toRadians(c.getYaw()));
					double ox = Math.cos(Math.toRadians(c.getYaw())) * side, oz = Math.sin(Math.toRadians(c.getYaw())) * side;
					for (int k = 0; k < n; k++) {
						double out = 0.05 + r.nextDouble() * 0.12;
						world.addParticleClient(ParticleTypes.SPLASH, w[0] + (r.nextDouble() - 0.5) * 0.5 + fx * 0.3 * Math.signum(v), sy + 0.9,
								w[2] + (r.nextDouble() - 0.5) * 0.5 + fz * 0.3 * Math.signum(v), ox * out, 0, oz * out);
						splashes++;
					}
					if (az == spec.rearAxleZ() && r.nextDouble() < Math.min(1, speed * 6) * chance) {
						// the wake: the water closing behind the wheel
						double[] b = body.toWorld(side * ht, 0, az - Math.signum(v) * (spec.rearRadius() + 0.3));
						world.addParticleClient(ParticleTypes.FISHING, b[0], sy + 0.9, b[2], ox * 0.03, 0, oz * 0.03);
						wakes++;
					}
				}
			}
			if (wetAny && speed > 0.04 && now >= l.nextPaddle) {
				l.nextPaddle = now + 12 + r.nextInt(10) - (int) Math.min(6, speed * 20);
				CaravanSoundsOnce.play(PADDLE, rearAxle(c), (float) Math.min(0.7, 0.2 + speed * 2), 0.8f + r.nextFloat() * 0.3f, 0);
				fordSounds++;
			}
			return;
		}
		// out of the ford: the rims drip, fewer and fewer drops
		long ft = c.fordTime();
		if (ft == Long.MIN_VALUE) {
			return;
		}
		double drip = CaravanFord.drip(now - ft);
		if (drip <= 0) {
			return;
		}
		AXLES[0] = spec.rearAxleZ();
		AXLES[1] = spec.frontAxleZ();
		RADII[0] = spec.rearRadius();
		RADII[1] = spec.frontRadius();
		for (int a = 0; a < 2; a++) {
			for (int side = -1; side <= 1; side += 2) {
				if (r.nextDouble() >= 0.35 * drip * chance) {
					continue;
				}
				double ang = r.nextDouble() * Math.PI * 2;
				double rad = RADII[a];
				double[] w = body.toWorld(side * (ht + 0.05), rad + Math.sin(ang) * rad * 0.9, AXLES[a] + Math.cos(ang) * rad * 0.9);
				world.addParticleClient(ParticleTypes.DRIPPING_WATER, w[0], w[1], w[2], 0, 0, 0);
				drips++;
			}
		}
	}

	/**
	 * {@code CaravanAnim}: a hoof landing at a world position (its bone's, above the ground), the horse standing on the
	 * ground at {@code groundY}: a big splash in a ford, a print on soft ground.
	 */
	public static void hoof(ClientWorld world, CaravanEntity e, Vec3d at, double groundY, double speed) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		int sy = waterSurface(world, at.x, groundY, at.z);
		Random r = world.getRandom();
		if (sy != Integer.MIN_VALUE) {
			if (cs.particles && cs.particleChance > 0) {
				int n = (int) ((4 + speed * 20) * cs.particleChance);
				for (int k = 0; k < n; k++) {
					double a = r.nextDouble() * Math.PI * 2, out = 0.04 + r.nextDouble() * 0.12;
					world.addParticleClient(ParticleTypes.SPLASH, at.x + Math.cos(a) * 0.2, sy + 0.9, at.z + Math.sin(a) * 0.2, Math.cos(a) * out, 0,
							Math.sin(a) * out);
					splashes++;
				}
			}
			if (r.nextInt(3) == 0) {
				CaravanSoundsOnce.play(SWIM, at, (float) (0.12 + speed * 0.6), 1.2f + r.nextFloat() * 0.3f, 0);
				fordSounds++;
			}
			return;
		}
		if (!cs.wheelTracks) {
			return;
		}
		double top = soft(world, at.x, groundY, at.z, COLOR_LIGHT);
		if (Double.isNaN(top)) {
			return;
		}
		double yaw = Math.toRadians(e.horseYaw(1f));
		TRACKS.addHoof(at.x, at.z, -Math.sin(yaw), Math.cos(yaw), top, COLOR_LIGHT[0], COLOR_LIGHT[1], world.getTime());
		printsLaid++;
	}

	/** The block holding water at a wheel or a hoof on the ground at {@code groundY} (a ford: no water above it), else MIN_VALUE. */
	private static int waterSurface(ClientWorld world, double x, double groundY, double z) {
		MUT.set(MathHelper.floor(x), MathHelper.floor(groundY + 0.05), MathHelper.floor(z));
		if (!world.getFluidState(MUT).isIn(FluidTags.WATER)) {
			return Integer.MIN_VALUE;
		}
		int y = MUT.getY();
		MUT.setY(y + 1);
		return world.getFluidState(MUT).isIn(FluidTags.WATER) ? Integer.MIN_VALUE : y;
	}

	// ------------------------------------------------------------------ ruts

	/** The rear wheels' tracks: a segment of about a block at a time on soft ground. */
	private static void ruts(ClientWorld world, CaravanEntity c, Local l, long now) {
		CaravanSpec spec = c.spec();
		ShipPose body = c.pose();
		double y = c.getY();
		int[] colorLight = COLOR_LIGHT;
		for (int i = 0; i < 2; i++) {
			double[] w = body.toWorld((i == 0 ? 1 : -1) * spec.halfTrack(), 0, spec.rearAxleZ());
			double top = soft(world, w[0], y, w[2], colorLight);
			CaravanTracks.Trail t = l.wheels[i];
			if (Double.isNaN(top)) {
				t.cut();
				continue;
			}
			if (t.feed(w[0], top, w[2])) {
				TRACKS.add(CaravanTracks.WHEEL, t.ax, t.az, w[0], w[2], top, CaravanTracks.WHEEL_HALF, colorLight[0], colorLight[1], now);
				t.advance(w[0], top, w[2]);
				tracksLaid++;
			}
		}
	}

	/**
	 * The top of the soft block a wheel or a hoof on the ground at {@code groundY} rests on or sinks in (a snow cover, the
	 * grass, the sand...), its colour (the ground's map colour, darkened) and light in {@code colorLight}; NaN on hard
	 * ground, in water, or in the air.
	 */
	private static double soft(ClientWorld world, double x, double groundY, double z, int[] colorLight) {
		int bx = MathHelper.floor(x), bz = MathHelper.floor(z);
		for (int k = 0; k < 2; k++) {
			MUT.set(bx, MathHelper.floor(groundY + (k == 0 ? 0.05 : -0.05)), bz);
			BlockState s = world.getBlockState(MUT);
			if (s.isAir() || !s.isIn(SOFT) || !world.getFluidState(MUT).isEmpty()) {
				continue;
			}
			VoxelShape shape = s.getOutlineShape(world, MUT);
			if (shape.isEmpty()) {
				continue;
			}
			double top = MUT.getY() + shape.getMax(Direction.Axis.Y);
			if (Math.abs(top - groundY) > 0.35) {
				continue;
			}
			int rgb = s.getMapColor(world, MUT).color;
			int rr = (int) (((rgb >> 16) & 0xFF) * 0.5), gg = (int) (((rgb >> 8) & 0xFF) * 0.5), bb = (int) ((rgb & 0xFF) * 0.5);
			colorLight[0] = (rr << 16) | (gg << 8) | bb;
			BlockPos above = MUT.up();
			if (!world.getFluidState(above).isEmpty()) {
				return Double.NaN; // under water: the water washes it out
			}
			colorLight[1] = WorldRenderer.getLightmapCoordinates(world, k == 0 ? MUT : above);
			return top;
		}
		return Double.NaN;
	}

	/** The marks: flat decals just above the blocks, fading out, cut off beyond the draw distance. */
	private static void render(WorldRenderContext context) {
		tracksDrawn = 0;
		if (TRACKS.size() == 0) {
			return;
		}
		MinecraftClient mc = MinecraftClient.getInstance();
		ClientWorld world = mc.world;
		CaravanSettings cs = ConfigManager.server().caravanes;
		if (world == null || !cs.wheelTracks || mc.gameRenderer == null || mc.gameRenderer.getCamera() == null) {
			return;
		}
		Vec3d cam = mc.gameRenderer.getCamera().getCameraPos();
		double now = world.getTime() + mc.getRenderTickCounter().getTickProgress(false);
		double far = drawDistance(cs), far2 = far * far;
		int n = 0;
		for (int k = 0; k < TRACKS.size(); k++) {
			int s = TRACKS.slot(k);
			float alpha = TRACKS.alpha(s, now);
			if (alpha <= 0.01f) {
				continue;
			}
			double x0 = TRACKS.x0(s), z0 = TRACKS.z0(s), x1 = TRACKS.x1(s), z1 = TRACKS.z1(s);
			double mx = (x0 + x1) / 2 - cam.x, mz = (z0 + z1) / 2 - cam.z, my = TRACKS.y(s) - cam.y;
			if (mx * mx + my * my + mz * mz > far2) {
				continue;
			}
			double dx = x1 - x0, dz = z1 - z0, len = Math.sqrt(dx * dx + dz * dz);
			if (len < 1e-4) {
				continue;
			}
			double h = TRACKS.half(s), sx = -dz / len * h, sz = dx / len * h;
			// just above the block, a hair higher for each newer mark (no flicker where two cross)
			float yy = (float) (TRACKS.y(s) + 0.012 + (s & 7) * 0.0008 - cam.y);
			float ax = (float) (x0 + sx - cam.x), az = (float) (z0 + sz - cam.z), bx = (float) (x0 - sx - cam.x), bz = (float) (z0 - sz - cam.z);
			float cx = (float) (x1 - sx - cam.x), cz = (float) (z1 - sz - cam.z), ex = (float) (x1 + sx - cam.x), ez = (float) (z1 + sz - cam.z);
			float u0 = TRACKS.kind(s) == CaravanTracks.HOOF ? 0.5f : 0f, u1 = u0 + 0.5f;
			int color = ((int) (alpha * 0.85f * 255) << 24) | TRACKS.color(s);
			int light = TRACKS.light(s);
			// counter-clockwise seen from above (the face up)
			boolean ccw = (bz - az) * (cx - ax) - (bx - ax) * (cz - az) > 0;
			int o = n * 20, oi = n * 8;
			if (ccw) {
				o = put(o, ax, yy, az, u0, 0);
				o = put(o, bx, yy, bz, u1, 0);
				o = put(o, cx, yy, cz, u1, 1);
				put(o, ex, yy, ez, u0, 1);
			} else {
				o = put(o, ax, yy, az, u0, 0);
				o = put(o, ex, yy, ez, u0, 1);
				o = put(o, cx, yy, cz, u1, 1);
				put(o, bx, yy, bz, u1, 0);
			}
			for (int v = 0; v < 4; v++) {
				quadInts[oi + v * 2] = color;
				quadInts[oi + v * 2 + 1] = light;
			}
			n++;
		}
		tracksDrawn = n;
		if (n == 0) {
			return;
		}
		final int count = n;
		final float[] q = quads;
		final int[] qi = quadInts;
		// camera-relative positions, as the drawbridges' (DrawbridgeRenderer translates by -camera)
		MatrixStack matrices = context.matrices();
		matrices.push();
		context.commandQueue().submitCustom(matrices, RenderLayers.entityTranslucent(TEXTURE), (entry, vertices) -> {
			for (int i = 0; i < count * 4; i++) {
				vertex(vertices, entry, q, qi, i);
			}
		});
		matrices.pop();
	}

	private static int put(int o, float x, float y, float z, float u, float v) {
		quads[o] = x;
		quads[o + 1] = y;
		quads[o + 2] = z;
		quads[o + 3] = u;
		quads[o + 4] = v;
		return o + 5;
	}

	private static void vertex(VertexConsumer v, MatrixStack.Entry e, float[] q, int[] qi, int i) {
		int o = i * 5, oi = i * 2;
		v.vertex(e, q[o], q[o + 1], q[o + 2]).color(qi[oi]).texture(q[o + 3], q[o + 4]).overlay(OverlayTexture.DEFAULT_UV).light(qi[oi + 1])
				.normal(e, 0f, 1f, 0f);
	}
}
