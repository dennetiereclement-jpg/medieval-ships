package fr.medievalships.client.caravan;

import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.Consumer;

import org.jetbrains.annotations.Nullable;
import org.lwjgl.glfw.GLFW;

import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.sound.MovingSoundInstance;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.client.sound.SoundInstance;
import net.minecraft.client.util.InputUtil;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.Entity;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;
import net.minecraft.util.math.random.Random;

import fr.medievalships.MedievalShips;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.render.CaravanChatterView;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.VehicleSoundSettings;
import fr.medievalships.core.caravan.CaravanAirs;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanRain;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.network.CaravanWhistlePayload;
import fr.medievalships.network.CaravanWhistledPayload;

/**
 * The caravans' ambience (1.44.0, client):
 * <ul>
 * <li>the key "Appeler ma caravane" ({@code H} by default, in the mod's category): the whistle asked of the server
 * ({@link CaravanWhistlePayload}, everything checked there), the whistle heard from whoever whistles
 * ({@link CaravanWhistledPayload}, the same variant for everybody);</li>
 * <li>the rain drumming on the canvas, heard by a passenger seated inside (seats 1-4), louder in a thunderstorm, fading in
 * and out; the drops dripping off the eaves for the players near by (within {@code effectsDistance});</li>
 * <li>the driver's tunes and words on the way ({@link CaravanChatter}, drawn on the server): the tune from his mouth,
 * following the caravan, with a few notes rising; the click of his tongue before his words (the bubble is the renderer's,
 * {@link CaravanChatterView}); the horse's answer. A tune stops at once when he changes step.</li>
 * </ul>
 */
public final class CaravanAmbianceClient {
	public static final Identifier WHISTLE = MedievalShips.id("vehicle.caravan.whistle_call");
	public static final Identifier RAIN = MedievalShips.id("vehicle.caravan.rain_canvas_loop");
	/** Ticks after which a tune or words already under way when the caravan came in sight are left alone. */
	private static final int FRESH = 10;

	@Nullable
	public static KeyBinding whistleKey;
	/** The gametest's read-outs: whistles sent and heard, rain loops started, the loop's volume now, drops, tunes, words, notes, answers. */
	public static int whistlesSent, whistlesHeard, rainLoops, drips, tunesStarted, tunesStopped, wordsStarted, notes, answers;
	public static float rainVolume;
	@Nullable
	public static String lastTune, lastAnswer;
	/** 1.48.1 (team E): complete airs started and stopped short on this client (the gametest). */
	public static int airsStarted, airsStopped;
	/** 1.48.1: the last air started on this client (the gametest reads where it is and whether it fades). */
	@Nullable
	private static TuneSound lastAir;
	/** 1.48.1: the tunes and airs playing (stepped once a client tick, sound system on or off). */
	private static final java.util.List<TuneSound> LIVE = new java.util.ArrayList<>();

	@Nullable
	private static RainLoop rain;
	private static final Map<CaravanEntity, Chat> CHATS = new WeakHashMap<>();

	/** One caravan's driver on this client: the line last seen, the tune playing, the answer to come. */
	private static final class Chat {
		long seenStart = Long.MIN_VALUE;
		int seenSerial;
		@Nullable
		TuneSound tune;
		long answerAt = -1;
		int answerKind;
		int age;
		double dripCarry;
	}

	private CaravanAmbianceClient() {
	}

	/** Called once from {@link CaravansClientInit}, after the caravans' own client tick is set. */
	public static void init() {
		KeyBinding.Category category = KeyBinding.Category.create(MedievalShips.id("medievalships"));
		whistleKey = KeyBindingHelper.registerKeyBinding(new KeyBinding("key.medievalships.caravan_whistle", InputUtil.Type.KEYSYM, GLFW.GLFW_KEY_H, category));
		ClientTickEvents.END_CLIENT_TICK.register(CaravanAmbianceClient::tick);
		ClientPlayNetworking.registerGlobalReceiver(CaravanWhistledPayload.ID, (payload, context) -> heard(context.client(), payload));
		Consumer<CaravanEntity> before = CaravanEntity.clientTicker;
		CaravanEntity.clientTicker = c -> {
			if (before != null) {
				before.accept(c);
			}
			caravanTick(c);
		};
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> clear());
	}

	private static VehicleSoundSettings sounds() {
		VehicleSoundSettings s = ConfigManager.server().vehicleSounds;
		return s == null ? new VehicleSoundSettings() : s;
	}

	// ------------------------------------------------------------------ the whistle

	private static void tick(MinecraftClient client) {
		KeyBinding key = whistleKey;
		while (key != null && key.wasPressed()) {
			if (client.player != null && client.getNetworkHandler() != null && ClientPlayNetworking.canSend(CaravanWhistlePayload.ID)) {
				ClientPlayNetworking.send(CaravanWhistlePayload.INSTANCE);
				whistlesSent++;
			}
		}
		rainTick(client);
		tunesTick(); // 1.48.1: the tunes' fades and positions, whatever the sound system
	}

	/** Someone whistled for his caravan: the whistle from his mouth (the same variant on every client). */
	private static void heard(MinecraftClient client, CaravanWhistledPayload payload) {
		ClientWorld world = client.world;
		if (world == null || client.getSoundManager() == null) {
			return;
		}
		Entity e = world.getEntityById(payload.entityId());
		if (e == null) {
			return;
		}
		whistlesHeard++;
		CaravanLifeClient.whistled(payload.entityId()); // 1.46.0: his hand to his mouth
		VehicleSoundSettings s = sounds();
		if (!s.enabled || s.volume <= 0 || client.getSoundManager().get(WHISTLE) == null) {
			return;
		}
		Vec3d mouth = e.getEyePos();
		client.getSoundManager().play(new PositionedSoundInstance(SoundEvent.of(WHISTLE), SoundCategory.PLAYERS, (float) Math.min(1.0, s.volume),
				0.97f + 0.06f * (payload.variant() % 3) / 2f, Random.create(payload.variant() * 7919L + 13), mouth.x, mouth.y, mouth.z));
	}

	// ------------------------------------------------------------------ the rain on the canvas, the drops off the eaves

	/** Is the sky raining over this caravan (not snowing, not under a roof)? */
	private static boolean raining(ClientWorld world, CaravanEntity c, CaravanRain.Eaves eaves) {
		return world.isRaining() && world.hasRain(BlockPos.ofFloored(c.getX(), c.getY() + eaves.top() + 0.6, c.getZ()));
	}

	private static void rainTick(MinecraftClient client) {
		ClientWorld world = client.world;
		CaravanSettings cs = ConfigManager.server().caravanes;
		float target = 0;
		if (world != null && client.player != null && cs.rainCanvas && client.player.getVehicle() instanceof CaravanEntity c
				&& CaravanRain.inside(c.seatOf(client.player))) {
			CaravanRain.Eaves eaves = CaravanRain.eaves(c.spec());
			if (raining(world, c, eaves)) {
				VehicleSoundSettings s = sounds();
				target = s.enabled ? (float) (CaravanRain.canvasVolume(world.getRainGradient(1f), world.getThunderGradient(1f)) * s.volume) : 0f;
			}
		}
		RainLoop loop = rain;
		if (target > 0.01f && (loop == null || loop.isDone()) && client.getSoundManager() != null && client.getSoundManager().get(RAIN) != null) {
			loop = new RainLoop();
			rain = loop;
			rainLoops++;
			client.getSoundManager().play(loop);
		}
		if (loop != null) {
			loop.target = target;
			// faded here, not in the sound's tick (the sound system may be off: the loop then fades all the same)
			loop.fade();
			rainVolume = loop.isDone() ? 0 : loop.level();
			if (loop.isDone()) {
				rain = null;
			}
		} else {
			rainVolume = 0;
		}
	}

	/** The rain on the canvas, all around the listener (no position), fading towards its target. */
	static final class RainLoop extends MovingSoundInstance {
		float target, level = 0.02f;

		RainLoop() {
			super(SoundEvent.of(RAIN), SoundCategory.WEATHER, SoundInstance.createRandom());
			this.repeat = true;
			this.repeatDelay = 0;
			this.relative = true;
			this.attenuationType = AttenuationType.NONE;
			this.x = 0;
			this.y = 0;
			this.z = 0;
			this.volume = level;
		}

		float level() {
			return level;
		}

		/** Toward its target, once a client tick; done once faded out. */
		void fade() {
			level += (target - level) * 0.06f;
			if (target <= 0.001f && level < 0.01f) {
				setDone();
			}
		}

		@Override
		public void tick() {
			volume = Math.max(0f, level);
		}

		@Override
		public boolean shouldAlwaysPlay() {
			return true;
		}
	}

	// ------------------------------------------------------------------ each caravan: the drops, the driver's tunes and words

	private static void caravanTick(CaravanEntity c) {
		if (!(c.getEntityWorld() instanceof ClientWorld world)) {
			return;
		}
		MinecraftClient mc = MinecraftClient.getInstance();
		CaravanSettings cs = ConfigManager.server().caravanes;
		Chat chat = CHATS.computeIfAbsent(c, k -> new Chat());
		chat.age++;
		Vec3d cam = mc.gameRenderer == null || mc.gameRenderer.getCamera() == null ? null : mc.gameRenderer.getCamera().getCameraPos();
		double d2 = cam == null ? 0 : cam.squaredDistanceTo(c.getX(), c.getY(), c.getZ());
		boolean effects = d2 < cs.effectsDistance * cs.effectsDistance;
		if (effects && cs.roofDrips && cs.particles && cs.particleChance > 0) {
			drips(world, c, cs, chat);
		}
		chatter(world, mc, c, cs, chat, d2 < 48 * 48, effects);
	}

	private static void drips(ClientWorld world, CaravanEntity c, CaravanSettings cs, Chat chat) {
		CaravanRain.Eaves eaves = CaravanRain.eaves(c.spec());
		if (!raining(world, c, eaves)) {
			chat.dripCarry = 0;
			return;
		}
		chat.dripCarry += CaravanRain.dripsPerTick(world.getRainGradient(1f), cs.particleChance, eaves.perimeter());
		ShipPose pose = c.pose();
		while (chat.dripCarry >= 1) {
			chat.dripCarry -= 1;
			double[] p = CaravanRain.dripPoint(eaves, world.random.nextDouble());
			double[] w = pose.toWorld(p[0], p[1], p[2]);
			world.addParticleClient(ParticleTypes.DRIPPING_WATER, w[0], w[1], w[2], 0, 0, 0);
			drips++;
		}
	}

	/** The driver's mouth (the listener's own eyes when he drives), else above the bench. */
	private static Vec3d mouth(CaravanEntity c) {
		Entity driver = c.driver();
		if (driver != null) {
			return driver.getEyePos();
		}
		CaravanSpec.Seat seat = c.spec().seat(CaravanSpec.DRIVER);
		double[] w = c.pose().toWorld(seat.x(), seat.y() + 1.0, seat.z());
		return new Vec3d(w[0], w[1], w[2]);
	}

	/** The horse's head, roughly (its snort, its neigh). */
	private static Vec3d muzzle(CaravanEntity c) {
		double[] hl = c.horseLocal(1f);
		double[] local = new ShipPose(hl[0], hl[1], hl[2], c.articulation(1f)).toWorld(0, 1.6, 1.2);
		double[] w = c.pose().toWorld(local[0], local[1], local[2]);
		return new Vec3d(w[0], w[1], w[2]);
	}

	private static void chatter(ClientWorld world, MinecraftClient mc, CaravanEntity c, CaravanSettings cs, Chat chat, boolean near, boolean effects) {
		long start = c.chatterStart();
		CaravanChatter.Line line = c.chatterLine();
		long now = world.getTime();
		if (start != chat.seenStart) {
			chat.seenStart = start;
			// whatever comes, the tune under way stops (a new line, or the driver busy: the server hushed it); a line
			// already old when the caravan came in sight is left alone
			if (stopTune(chat)) {
				chat.answerAt = -1; // 1.48.1: a tune or an air cut short: the horse has nothing to answer
			}
			if (!line.silent() && start >= 0 && now - start <= FRESH && near) {
				startLine(mc, c, line, chat);
			}
		}
		// a change of step: the driver stops whistling to call it
		if (c.reactionSerial() != chat.seenSerial) {
			chat.seenSerial = c.reactionSerial();
			if (stopTune(chat)) {
				tunesStopped++;
				chat.answerAt = -1; // 1.48.1
			}
		}
		TuneSound t = chat.tune;
		if (t != null && !t.isDone() && effects && cs.particles && cs.particleChance > 0 && chat.age % (t.air ? 16 : 9) == 0
				&& world.random.nextDouble() < 0.8 * Math.min(1, cs.particleChance)) {
			Vec3d m = mouth(c);
			double side = (world.random.nextDouble() - 0.5) * 0.3;
			world.addParticleClient(ParticleTypes.NOTE, m.x + side, m.y + 0.45, m.z + side, world.random.nextInt(25) / 24.0, 0, 0);
			notes++;
		}
		if (chat.answerAt >= 0 && now >= chat.answerAt) {
			int kind = chat.answerKind;
			chat.answerAt = -1;
			answer(c, kind);
		}
	}

	private static void startLine(MinecraftClient mc, CaravanEntity c, CaravanChatter.Line line, Chat chat) {
		VehicleSoundSettings s = sounds();
		boolean audible = s.enabled && s.volume > 0 && mc.getSoundManager() != null;
		if (line.whistled()) { // 1.48.1: a short tune or a complete air
			Identifier id = MedievalShips.id(line.tuneSound());
			boolean air = line.kind() == CaravanChatter.AIR;
			float volume = (float) Math.min(1.0, s.volume * (air ? ConfigManager.server().caravanes.fullTuneVolume : 1.0));
			if (audible && volume > 0 && mc.getSoundManager().get(id) != null) {
				// the same variant (the tune whistled one of three ways) on every client: seeded with the line's start
				TuneSound t = new TuneSound(SoundEvent.of(id), c, volume, line.ticks(), c.chatterStart() * 31 + line.index(), air);
				chat.tune = t;
				mc.getSoundManager().play(t);
				LIVE.add(t);
				if (air) {
					lastAir = t;
					airsStarted++;
				}
			}
			tunesStarted++;
			lastTune = line.tuneSound();
		} else {
			// a click of the tongue or a kiss, then the words (the renderer's bubble)
			boolean click = (c.chatterStart() + line.index()) % 2 == 0;
			CaravanSoundsOnce.play(click ? CaravanReactions.CLICK : CaravanReactions.KISS, mouth(c), click ? CaravanReactions.CLICK_VOLUME * 0.7f : 0.6f,
					1.0f + (line.index() % 5) / 50f, 0);
			wordsStarted++;
		}
		if (line.answer() != CaravanChatter.ANSWER_NONE) {
			chat.answerAt = c.chatterStart() + line.answerDelay();
			chat.answerKind = line.answer();
		} else {
			chat.answerAt = -1;
		}
	}

	private static void answer(CaravanEntity c, int kind) {
		lastAnswer = CaravanChatterView.answer(c, kind);
		answers++;
		Vec3d m = muzzle(c);
		switch (kind) {
			case CaravanChatter.ANSWER_SNORT -> CaravanSoundsOnce.play(CaravanReactions.SNORT, m, 0.45f, 1.0f, 0);
			case CaravanChatter.ANSWER_NEIGH -> CaravanSoundsOnce.play(CaravanReactions.NEIGH, m, 0.3f, 1.15f, 0);
			default -> {
			}
		}
	}

	/** Stops the tune playing (a quick fade); true when one was. */
	private static boolean stopTune(Chat chat) {
		TuneSound t = chat.tune;
		chat.tune = null;
		if (t != null && !t.isDone()) {
			t.fadeOut();
			if (t.air) {
				airsStopped++;
			}
			return true;
		}
		return false;
	}

	/**
	 * A tune from the driver's mouth, following the caravan; fades out quickly when stopped (1.48.1: a complete air fades out
	 * over {@link CaravanAirs#FADE_TICKS}; the caravan gone, the sound fades where it was heard last instead of being cut).
	 */
	static final class TuneSound extends MovingSoundInstance {
		final CaravanEntity caravan;
		final int length;
		final boolean air;
		int age;
		boolean fading;
		float fadeStep;

		TuneSound(SoundEvent event, CaravanEntity caravan, float volume, int length, long seed, boolean air) {
			super(event, SoundCategory.NEUTRAL, Random.create(seed));
			this.caravan = caravan;
			this.length = length;
			this.air = air;
			this.repeat = false;
			this.attenuationType = AttenuationType.LINEAR;
			this.relative = false;
			this.volume = volume;
			this.pitch = 1f;
			follow();
		}

		void follow() {
			Entity driver = caravan.driver();
			if (driver != null) {
				// 1.48.1: his eyes, read without allocating (the sound is attached to him and his caravan)
				this.x = driver.getX();
				this.y = driver.getEyeY();
				this.z = driver.getZ();
				return;
			}
			Vec3d m = mouth(caravan);
			this.x = m.x;
			this.y = m.y;
			this.z = m.z;
		}

		/** The volume asked for now (the gametest). */
		float level() {
			return volume;
		}

		void fadeOut() {
			if (!fading) {
				fading = true;
				fadeStep = Math.max(0.005f, volume / CaravanAirs.FADE_TICKS);
			}
		}

		/**
		 * Once a client tick (1.48.1: from the client's tick, not the sound system's, which may be off: the fades and the
		 * gametest's read-outs then go on all the same): its age, its fade, where the driver's mouth is.
		 */
		void step() {
			if (isDone()) {
				return;
			}
			age++;
			if (age > length + 40) {
				setDone();
				return;
			}
			if (caravan.isRemoved()) {
				fadeOut(); // 1.48.1: dismissed or gone out of sight: a short fade, not a cut
			}
			if (fading) {
				if (air) {
					volume -= fadeStep;
					if (volume <= 0.005f) {
						volume = 0;
						setDone();
						return;
					}
				} else {
					volume *= 0.55f;
					if (volume < 0.03f) {
						setDone();
						return;
					}
				}
			}
			if (!caravan.isRemoved()) {
				follow();
			}
		}

		/** The sound system's tick: the volume and the position are already those of {@link #step}. */
		@Override
		public void tick() {
		}

		@Override
		public boolean shouldAlwaysPlay() {
			return true;
		}
	}

	/** Is a tune playing for this caravan on this client (the gametest)? */
	public static boolean tunePlaying(CaravanEntity c) {
		Chat chat = CHATS.get(c);
		return chat != null && chat.tune != null && !chat.tune.isDone();
	}

	// ------------------------------------------------------------------ 1.48.1: complete airs (team E), the gametest's read-outs

	/** Is a complete air playing for this caravan on this client? */
	public static boolean airPlaying(CaravanEntity c) {
		Chat chat = CHATS.get(c);
		return chat != null && chat.tune != null && chat.tune.air && !chat.tune.isDone();
	}

	/** The last air started on this client: "aucun", "joue", "fondu" (fading out) or "fini". */
	public static String airState() {
		TuneSound t = lastAir;
		return t == null ? "aucun" : t.isDone() ? "fini" : t.fading ? "fondu" : "joue";
	}

	/** The last air's volume now (0 once done). */
	public static float airVolume() {
		TuneSound t = lastAir;
		return t == null || t.isDone() ? 0f : t.level();
	}

	/** How far the last air's sound is from its caravan's driver's eyes (blocks; NaN: no air, or nobody driving). */
	public static double airDistanceToDriver() {
		TuneSound t = lastAir;
		Entity d = t == null ? null : t.caravan.driver();
		if (d == null) {
			return Double.NaN;
		}
		double dx = t.getX() - d.getX(), dy = t.getY() - d.getEyeY(), dz = t.getZ() - d.getZ();
		return Math.sqrt(dx * dx + dy * dy + dz * dz);
	}

	/** The id of the caravan whose driver whistles the last air (-1: none). */
	public static int airCaravanId() {
		TuneSound t = lastAir;
		return t == null ? -1 : t.caravan.getId();
	}

	/** The tunes playing, stepped (no allocation). */
	private static void tunesTick() {
		for (int i = LIVE.size() - 1; i >= 0; i--) {
			TuneSound t = LIVE.get(i);
			t.step();
			if (t.isDone()) {
				LIVE.remove(i);
			}
		}
	}

	private static void clear() {
		lastAir = null;
		LIVE.clear();
		RainLoop loop = rain;
		rain = null;
		if (loop != null) {
			loop.target = 0;
		}
		for (Chat chat : CHATS.values()) {
			stopTune(chat);
		}
		CHATS.clear();
	}
}
