package fr.medievalships.client.vehicle;

import java.io.Reader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Random;
import java.util.Set;
import java.util.function.Function;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import net.minecraft.block.BlockState;
import net.minecraft.client.MinecraftClient;
import net.minecraft.client.sound.MovingSoundInstance;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.client.sound.SoundInstance;
import net.minecraft.client.sound.SoundManager;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.Entity;
import net.minecraft.resource.Resource;
import net.minecraft.resource.ResourceManager;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.VehicleSoundMixer;
import fr.medievalships.core.VehicleSoundProfile;
import fr.medievalships.core.VehicleSoundSettings;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.vehicle.PilotedVehicle;

/**
 * 1.42.0: the vehicles' sounds, shared by every {@link PilotedVehicle} (ships, caravans) — it knows the interface only.
 * Client only: every client computes the sounds of the vehicles near it, nothing goes through the server.
 *
 * <ul>
 * <li>one controller per vehicle (by entity id) within its profile's {@code cull_distance}, made when the vehicle comes in
 * range and closed — its loops stopped at once — when it disappears, goes out of range or the world changes;</li>
 * <li>its profile ({@code assets/<namespace>/vehicles/sounds/<id>.json}, {@link VehicleSoundProfile}) read once from the
 * resource packs (again after F3+T); a vehicle without a profile, or whose profile is missing, is silent without error;</li>
 * <li>mono sounds at the world position of their anchor ({@link PilotedVehicle#soundAnchor} then
 * {@link PilotedVehicle#localToWorld}), natural attenuation, category "friendly creatures" (neutral);</li>
 * <li>the driver hears the vehicle he drives as from his seat: its sounds are moved by the pilot camera's offset from his
 * eyes (the listener is the camera, far behind);</li>
 * <li>{@code @surface_step} / {@code @surface_step_heavy}: the step sound of the block under the anchor.</li>
 * </ul>
 */
public final class VehicleSounds {
	/** Out of range a little beyond the profile's distance (no flickering at the edge). */
	private static final double HYSTERESIS = 4.0;

	private static final Map<Integer, Controller> CONTROLLERS = new LinkedHashMap<>();
	/** The vehicles the client world holds (entity load / unload events). */
	private static final Map<Integer, PilotedVehicle> KNOWN = new LinkedHashMap<>();
	private static final Map<String, Optional<VehicleSoundProfile>> PROFILES = new HashMap<>();
	private static final Set<String> WARNED = new HashSet<>();
	private static final Random RANDOM = new Random();
	@Nullable
	private static ClientWorld world;
	/** Tests: profiles by id instead of the resource packs' (null: the resource packs). */
	@Nullable
	public static Function<String, JsonObject> profileOverride;
	private static int controllersMade, controllersClosed;

	private VehicleSounds() {
	}

	private static VehicleSoundSettings settings() {
		VehicleSoundSettings s = ConfigManager.server().vehicleSounds;
		return s == null ? new VehicleSoundSettings() : s;
	}

	// ------------------------------------------------------------------ events

	/** A vehicle entered the client world. */
	public static void loaded(Entity entity) {
		if (entity instanceof PilotedVehicle v) {
			KNOWN.put(entity.getId(), v);
		}
	}

	/** A vehicle left the client world: its sounds stop now. */
	public static void unloaded(Entity entity) {
		if (entity instanceof PilotedVehicle) {
			KNOWN.remove(entity.getId());
			close(entity.getId());
		}
	}

	/** Disconnected: every sound stopped, everything forgotten (always on the render thread: the disconnect event may come from the network thread). */
	public static void clear() {
		MinecraftClient mc = MinecraftClient.getInstance();
		if (mc != null && !mc.isOnThread()) {
			mc.execute(VehicleSounds::clear);
			return;
		}
		closeAll();
		KNOWN.clear();
		world = null;
	}

	/** The resource packs changed (F3+T): the profiles are read again, the controllers made again. */
	public static void reload(ResourceManager manager) {
		PROFILES.clear();
		WARNED.clear();
		closeAll();
	}

	private static void close(int id) {
		Controller c = CONTROLLERS.remove(id);
		if (c != null) {
			c.close();
		}
	}

	private static void closeAll() {
		for (Controller c : new ArrayList<>(CONTROLLERS.values())) {
			c.close();
		}
		CONTROLLERS.clear();
	}

	// ------------------------------------------------------------------ every client tick

	public static void tick(MinecraftClient client) {
		ClientWorld w = client.world;
		if (w != world) {
			// a dimension change or a new world: the old vehicles' sounds stop
			closeAll();
			world = w;
			KNOWN.values().removeIf(v -> v.asEntity().getEntityWorld() != w);
		}
		if (w == null || client.player == null) {
			return;
		}
		VehicleSoundSettings s = settings();
		if (!s.enabled || s.volume <= 0) {
			closeAll();
			return;
		}
		Vec3d listener = listener(client);
		for (var it = KNOWN.entrySet().iterator(); it.hasNext();) {
			var e = it.next();
			PilotedVehicle v = e.getValue();
			Entity entity = v.asEntity();
			if (entity.isRemoved() || entity.getEntityWorld() != w) {
				it.remove();
				close(e.getKey());
				continue;
			}
			Controller c = CONTROLLERS.get(e.getKey());
			if (c != null && c.vehicle != v) {
				close(e.getKey()); // the id now names another entity
				c = null;
			}
			boolean driven = v.isDriver(client.player);
			String id = v.soundProfile();
			VehicleSoundProfile profile = id == null ? null : profile(client, id);
			if (profile == null || profile.silent()) {
				if (c != null) {
					close(e.getKey());
				}
				continue;
			}
			double range = Math.min(profile.cullDistance(), s.maxDistance);
			double d = Math.sqrt(entity.squaredDistanceTo(listener.x, listener.y, listener.z)) - 0.5 * v.vehicleDimensions().size();
			if (driven) {
				d = 0; // the driver always hears his vehicle
			}
			if (c == null) {
				if (d > range) {
					continue;
				}
				c = new Controller(v, profile);
				CONTROLLERS.put(e.getKey(), c);
				controllersMade++;
			} else if (d > range + HYSTERESIS || c.mixer.profile() != profile) {
				close(e.getKey());
				continue;
			}
			c.tick(client, driven, s);
		}
		// controllers of vehicles no longer known (missed unload event)
		CONTROLLERS.keySet().removeIf(k -> {
			if (KNOWN.containsKey(k)) {
				return false;
			}
			Controller c = CONTROLLERS.get(k);
			if (c != null) {
				c.close();
			}
			return true;
		});
	}

	/** Where the player hears from: the camera. */
	private static Vec3d listener(MinecraftClient client) {
		if (client.gameRenderer != null && client.gameRenderer.getCamera() != null && client.gameRenderer.getCamera().isReady()) {
			return client.gameRenderer.getCamera().getCameraPos();
		}
		return client.player.getEyePos();
	}

	// ------------------------------------------------------------------ profiles

	@Nullable
	private static VehicleSoundProfile profile(MinecraftClient client, String id) {
		Optional<VehicleSoundProfile> cached = PROFILES.get(id);
		if (cached != null) {
			return cached.orElse(null);
		}
		Function<String, JsonObject> loader = profileOverride != null ? profileOverride : other -> read(client.getResourceManager(), other);
		VehicleSoundProfile p = VehicleSoundProfile.resolve(id, loader, VehicleSounds::warn);
		PROFILES.put(id, Optional.ofNullable(p));
		return p;
	}

	/** {@code <namespace>:vehicles/sounds/<id>.json} (namespace medievalships unless the id names one), or null. */
	@Nullable
	private static JsonObject read(ResourceManager manager, String id) {
		Identifier file = profileFile(id);
		if (file == null) {
			warn("identifiant de profil sonore invalide : " + id);
			return null;
		}
		Optional<Resource> resource = manager.getResource(file);
		if (resource.isEmpty()) {
			return null;
		}
		try (Reader reader = resource.get().getReader()) {
			JsonElement e = JsonParser.parseReader(reader);
			if (!e.isJsonObject()) {
				warn("profil sonore " + file + " : pas un objet JSON");
				return null;
			}
			return e.getAsJsonObject();
		} catch (Exception ex) {
			warn("profil sonore " + file + " illisible : " + ex.getMessage());
			return null;
		}
	}

	@Nullable
	static Identifier profileFile(String id) {
		String ns = MedievalShips.MOD_ID, path = id;
		int colon = id.indexOf(':');
		if (colon >= 0) {
			ns = id.substring(0, colon);
			path = id.substring(colon + 1);
		}
		return Identifier.tryParse(ns + ":vehicles/sounds/" + path + ".json");
	}

	private static void warn(String message) {
		if (WARNED.add(message)) {
			MedievalShips.LOGGER.warn("[sons des véhicules] {}", message);
		}
	}

	/** A sound event of the resource packs, or null (unknown: warned once, the layer stays silent). */
	@Nullable
	private static SoundEvent event(MinecraftClient client, String name) {
		Identifier id = Identifier.tryParse(name);
		if (id == null) {
			warn("son invalide : " + name);
			return null;
		}
		SoundManager manager = client.getSoundManager();
		if (manager != null && manager.get(id) == null) {
			warn("son inconnu : " + id);
			return null;
		}
		return SoundEvent.of(id);
	}

	// ------------------------------------------------------------------ one vehicle

	/** The sounds of one vehicle: its mixer and the instances it plays. */
	static final class Controller implements VehicleSoundMixer.Output {
		final PilotedVehicle vehicle;
		final VehicleSoundMixer mixer;
		private final List<LoopSound> loops = new ArrayList<>();
		private boolean closed;
		/** This tick: moves every sound of the vehicle the player drives to where he sits. */
		private Vec3d offset = Vec3d.ZERO;
		private MinecraftClient client;

		Controller(PilotedVehicle vehicle, VehicleSoundProfile profile) {
			this.vehicle = vehicle;
			this.mixer = new VehicleSoundMixer(profile, new Random(RANDOM.nextLong() ^ vehicle.asEntity().getId()));
		}

		void tick(MinecraftClient client, boolean driven, VehicleSoundSettings s) {
			this.client = client;
			offset = Vec3d.ZERO;
			if (driven && s.driverHearsFromSeat && client.player != null) {
				Vec3d cam = listener(client);
				Vec3d eyes = client.player.getEyePos();
				offset = cam.subtract(eyes);
			}
			mixer.tick(vehicle.forwardSpeed(), vehicle.topSpeed(), vehicle.turnRate(), vehicle.roughness(), vehicle.lastImpact(), s.volume, this);
		}

		void close() {
			if (closed) {
				return;
			}
			closed = true;
			mixer.close(this);
			// 1.50.4 : une copie, vidée d'abord (un arrêt ne doit jamais modifier la liste qu'on parcourt)
			List<LoopSound> stopping = new ArrayList<>(loops);
			loops.clear();
			for (LoopSound l : stopping) {
				l.stop(client);
			}
			controllersClosed++;
		}

		/** World position of an anchor plus a local offset, moved for the driver. */
		Vec3d at(String anchor, double ox, double oy, double oz) {
			Vec3d local = vehicle.soundAnchor(anchor);
			if (local == null) {
				local = vehicle.soundAnchor("hull");
			}
			if (local == null) {
				local = Vec3d.ZERO;
			}
			return vehicle.localToWorld(local.add(ox, oy, oz), 1f).add(offset);
		}

		@Override
		public Object startLoop(VehicleSoundProfile.Layer layer, float volume, float pitch) {
			if (closed || client == null) {
				return null;
			}
			SoundEvent event = event(client, layer.sound());
			if (event == null) {
				return null;
			}
			LoopSound sound = new LoopSound(event, this, layer.anchor(), volume, pitch, at(layer.anchor(), 0, 0, 0));
			loops.add(sound);
			client.getSoundManager().play(sound);
			return sound;
		}

		@Override
		public boolean alive(Object handle) {
			if (!(handle instanceof LoopSound s) || s.isDone()) {
				return false;
			}
			if (client.getSoundManager().isPlaying(s)) {
				s.everPlaying = true;
				return true;
			}
			// never heard yet (starting, or no audio device at all): kept, never doubled; heard then dropped: dead
			return !s.everPlaying;
		}

		@Override
		public void updateLoop(Object handle, float volume, float pitch) {
			if (handle instanceof LoopSound s) {
				s.set(volume, pitch, at(s.anchor, 0, 0, 0));
			}
		}

		@Override
		public void stopLoop(Object handle) {
			if (handle instanceof LoopSound s) {
				s.stop(client);
				loops.remove(s);
			}
		}

		@Override
		public void playOnce(String sound, String anchor, double ox, double oy, double oz, float volume, float pitch) {
			if (closed || client == null || client.world == null) {
				return;
			}
			Vec3d pos = at(anchor, ox, oy, oz);
			SoundEvent event;
			if (VehicleSoundProfile.SURFACE_STEP.equals(sound) || VehicleSoundProfile.SURFACE_STEP_HEAVY.equals(sound)) {
				boolean heavy = VehicleSoundProfile.SURFACE_STEP_HEAVY.equals(sound);
				BlockState ground = ground(client.world, pos.subtract(offset));
				if (ground == null) {
					return; // nothing under the anchor (in the air, over water): no step
				}
				BlockSoundGroup group = ground.getSoundGroup();
				event = group.getStepSound();
				volume *= group.getVolume() * (heavy ? 1.25f : 0.7f);
				pitch *= group.getPitch() * (heavy ? 0.7f : 1f);
			} else {
				event = event(client, sound);
			}
			if (event == null) {
				return;
			}
			client.getSoundManager().play(new PositionedSoundInstance(event, SoundCategory.NEUTRAL, Math.max(0f, volume),
					Math.max(0.5f, Math.min(2f, pitch)), SoundInstance.createRandom(), pos.x, pos.y, pos.z));
		}
	}

	/** The block under a point (the one it is in, else down to two blocks below), or null when only air or fluids. */
	@Nullable
	private static BlockState ground(ClientWorld w, Vec3d p) {
		BlockPos.Mutable pos = new BlockPos.Mutable();
		for (int k = 0; k <= 2; k++) {
			pos.set(Math.floor(p.x), Math.floor(p.y - 0.2) - k, Math.floor(p.z));
			BlockState state = w.getBlockState(pos);
			if (!state.isAir() && state.getFluidState().isEmpty()) {
				return state;
			}
		}
		return null;
	}

	/** The single repeating instance of a loop layer: follows the vehicle every tick, stops with it. */
	static final class LoopSound extends MovingSoundInstance {
		final Controller owner;
		final String anchor;
		boolean everPlaying;

		LoopSound(SoundEvent event, Controller owner, String anchor, float volume, float pitch, Vec3d pos) {
			super(event, SoundCategory.NEUTRAL, SoundInstance.createRandom());
			this.owner = owner;
			this.anchor = anchor;
			this.repeat = true;
			this.repeatDelay = 0;
			this.attenuationType = AttenuationType.LINEAR;
			this.relative = false;
			set(volume, pitch, pos);
		}

		void set(float volume, float pitch, Vec3d pos) {
			this.volume = Math.max(0f, volume);
			this.pitch = Math.max(0.5f, Math.min(2f, pitch));
			this.x = pos.x;
			this.y = pos.y;
			this.z = pos.z;
		}

		void stop(@Nullable MinecraftClient client) {
			setDone();
			if (client != null && client.getSoundManager() != null) {
				client.getSoundManager().stop(this);
			}
		}

		@Override
		public void tick() {
			if (owner.closed || owner.vehicle.asEntity().isRemoved()) {
				setDone();
			}
		}

		@Override
		public boolean shouldAlwaysPlay() {
			return true; // a loop fading in from silence starts all the same
		}
	}

	// ------------------------------------------------------------------ read-outs (tests, debug)

	/** The state of the engine for the tests: controllers alive, made and closed, loops of one vehicle. */
	public record Snapshot(int controllers, int made, int closed, int liveLoops, int loopsStarted, int oneShots, int playingLoops) {
	}

	/** Engine state; {@code vehicleId} &lt; 0: no vehicle's details. */
	public static Snapshot snapshot(int vehicleId) {
		Controller c = CONTROLLERS.get(vehicleId);
		int playing = 0;
		if (c != null) {
			for (LoopSound l : c.loops) {
				if (!l.isDone()) {
					playing++;
				}
			}
		}
		return new Snapshot(CONTROLLERS.size(), controllersMade, controllersClosed, c == null ? 0 : c.mixer.liveLoops(),
				c == null ? 0 : c.mixer.loopsStarted(), c == null ? 0 : c.mixer.oneShots(), playing);
	}

	/** Forgets the cached profiles (tests swapping {@link #profileOverride}). */
	public static void forgetProfiles() {
		PROFILES.clear();
		closeAll();
	}
}
