package fr.medievalships.client.vehicle;

import org.jetbrains.annotations.Nullable;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.network.ClientPlayerEntity;
import net.minecraft.client.option.KeyBinding;
import net.minecraft.client.option.Perspective;
import net.minecraft.client.render.Camera;
import net.minecraft.client.util.InputUtil;
import net.minecraft.client.util.Window;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.Entity;
import net.minecraft.util.hit.BlockHitResult;
import net.minecraft.util.hit.HitResult;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.RaycastContext;

import fr.medievalships.core.PilotCameraRig;
import fr.medievalships.core.PilotCameraRig.Pose;
import fr.medievalships.core.VehicleCameraSettings;
import fr.medievalships.core.VehicleFraming;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.vehicle.PilotedVehicle;
import fr.medievalships.vehicle.VehicleDimensions;

/**
 * 1.42.0: the pilot camera, shared by every vehicle a player drives ({@link PilotedVehicle}: the ships, the caravans). It
 * knows the interface only.
 *
 * <ul>
 * <li>taking the helm (or the driver's bench) switches to the third-person view and moves the camera in 0.8 s from the
 * player's view to behind and above the vehicle, at the distance that frames the whole of it ({@link VehicleFraming});</li>
 * <li>left button held + mouse: orbit around the vehicle, the player and the vehicle not turned (the movement keys still
 * drive); a short click keeps its usual action (replayed on release); released, the camera waits then swings back;</li>
 * <li>1.44.0, the free look (a caravan by default, {@code pilotCamera.mouseOrbitCaravans}; a ship with
 * {@code mouseOrbitShips}): the mouse alone orbits, the left button keeps its own action; the offset follows the vehicle's
 * heading, stays at a standstill, and swings back behind once it has rolled {@code caravanes.cameraRecenterSeconds}
 * without the mouse;</li>
 * <li>wheel: zoom (the hotbar slot does not change);</li>
 * <li>leaving the helm brings the camera back to the player's view and restores his perspective; a disconnection, a
 * teleport, a dimension change, death or the vehicle gone end it at once;</li>
 * <li>F5 while driving: pilot camera → vanilla front view → first person → pilot camera (each switch immediate).</li>
 * </ul>
 * 100 % client: no packet, the player's own settings ({@link VehicleCameraSettings}).
 */
public final class VehicleCamera {
	/** Where the camera is: off, coming from the player's view, behind the vehicle, going back to the player's view. */
	public enum Phase {
		OFF, ENTER, ACTIVE, EXIT
	}

	/** A click shorter than this (and without orbit) keeps its usual action. */
	private static final long CLICK_NANOS = 350_000_000L;
	/** Degrees of mouse movement before a held button orbits (a click's own jitter does not). */
	private static final double ORBIT_START_DEG = 1.5;
	/** Rays of the camera against the blocks: margins in front of a hit (thin and fat rays) and the fat ray's radius. */
	private static final double HARD_MARGIN = 0.35, SOFT_MARGIN = 0.6, FAT = 0.4;

	private static final PilotCameraRig RIG = new PilotCameraRig();
	private static Phase phase = Phase.OFF;
	@Nullable
	private static PilotedVehicle vehicle;
	@Nullable
	private static ClientWorld world;
	/** The player's perspective before he took the helm (restored when he leaves it). */
	@Nullable
	private static Perspective saved;
	/** Going back to the first person view (else to the saved third-person view, computed by vanilla). */
	private static boolean exitToFirst;
	/** Coming from the first person view (else from vanilla's third-person view). */
	private static boolean enterFromFirst;
	private static double blend;
	private static int exitTicks;
	private static long lastNanos;
	/** F5 to another view while driving: the camera is vanilla's until the back view comes again. */
	private static boolean suspended;
	/** The last frame: false while vanilla draws the player's own view (see {@link #drawsPlayer()}). */
	private static boolean drawPlayer = true;
	@Nullable
	private static Vec3d lastFocus;
	@Nullable
	private static Pose lastPose;
	// ---- the left button
	private static boolean buttonOurs;
	private static long pressNanos;
	private static double pendingDx, pendingDy;
	private static boolean orbiting;
	// ---- framing cache
	private static double fLength = -1, fWidth, fHeight, fFov, fAspect, fDs, fHs, fZMin, fZMax;
	/** The kind of vehicle framed (1.43.0: two caravans of the same size may frame differently). */
	@Nullable
	private static Object fKind;
	@Nullable
	private static VehicleFraming.Framing framing;
	// ---- read-outs (tests, debug)
	private static int enters, exits, replayedClicks;
	private static String lastExit = "";

	private VehicleCamera() {
	}

	private static VehicleCameraSettings settings() {
		VehicleCameraSettings s = ConfigManager.server().pilotCamera;
		return s == null ? new VehicleCameraSettings() : s;
	}

	/** The vehicle this player drives, or null. */
	@Nullable
	public static PilotedVehicle drivenBy(@Nullable Entity player) {
		if (player == null) {
			return null;
		}
		Entity v = player.getVehicle();
		return v instanceof PilotedVehicle pv && !v.isRemoved() && pv.isDriver(player) ? pv : null;
	}

	// ------------------------------------------------------------------ client tick: entering and leaving

	/** End of every client tick. */
	public static void tick(MinecraftClient client) {
		ClientPlayerEntity player = client.player;
		if (player == null || client.world == null) {
			if (phase != Phase.OFF) {
				stopNow(client, "monde quitté");
			}
			return;
		}
		VehicleCameraSettings s = settings();
		PilotedVehicle driven = s.enabled ? drivenBy(player) : null;
		switch (phase) {
			case OFF -> {
				if (driven != null && client.getCameraEntity() == player && player.isAlive()) {
					start(client, driven);
				}
			}
			case ENTER, ACTIVE -> {
				String abort = abortReason(client, player);
				if (abort != null) {
					stopNow(client, abort);
				} else if (driven == vehicle) {
					return;
				} else if (driven == null) {
					if (!s.enabled) {
						stopNow(client, "désactivée");
					} else if (lastFocus != null && player.getEyePos().squaredDistanceTo(lastFocus) > sq(farLimit(vehicle))) {
						stopNow(client, "téléporté"); // left far from the vehicle: no swing across the world
					} else {
						beginExit(client);
					}
				} else {
					stopNow(client, "autre véhicule");
				}
				if (phase == Phase.OFF && driven != null && player.isAlive() && client.getCameraEntity() == player) {
					start(client, driven);
				}
			}
			case EXIT -> {
				if (driven != null) {
					stopNow(client, "reprise de la barre");
					start(client, driven);
					return;
				}
				String abort = abortReason(client, player);
				if (abort != null) {
					stopNow(client, abort);
				} else if (++exitTicks > settings().exitSeconds * 20 + 20) {
					stopNow(client, "sortie"); // no frame drawn meanwhile (a minimised window): ends anyway
				}
			}
		}
	}

	@Nullable
	private static String abortReason(MinecraftClient client, ClientPlayerEntity player) {
		if (client.world != world) {
			return "changement de monde";
		}
		if (!player.isAlive()) {
			return "mort";
		}
		if (client.getCameraEntity() != player) {
			return "caméra sur une autre entité";
		}
		PilotedVehicle v = vehicle;
		if (v == null || v.asEntity().isRemoved() || v.asEntity().getEntityWorld() != client.world) {
			return "véhicule disparu";
		}
		return null;
	}

	private static void start(MinecraftClient client, PilotedVehicle v) {
		vehicle = v;
		world = client.world;
		phase = Phase.ENTER;
		blend = 0;
		exitTicks = 0;
		lastNanos = 0;
		suspended = false;
		drawPlayer = true;
		lastFocus = null;
		lastPose = null;
		saved = client.options.getPerspective();
		enterFromFirst = saved.isFirstPerson();
		if (saved != Perspective.THIRD_PERSON_BACK) {
			client.options.setPerspective(Perspective.THIRD_PERSON_BACK);
		}
		RIG.reset();
		applySettings(settings());
		resetButton();
		enters++;
	}

	private static void beginExit(MinecraftClient client) {
		resetButton();
		if (suspended || client.options.getPerspective() != Perspective.THIRD_PERSON_BACK || settings().exitSeconds <= 0 || lastPose == null) {
			stopNow(client, "sortie");
			return;
		}
		phase = Phase.EXIT;
		blend = 0;
		exitTicks = 0;
		exitToFirst = saved == null || saved.isFirstPerson();
		if (!exitToFirst && saved != null && saved != client.options.getPerspective()) {
			client.options.setPerspective(saved); // vanilla computes the view the camera goes back to
		}
	}

	/** Ends at once, cleanly: the player's perspective back, nothing held. */
	public static void stopNow(MinecraftClient client, String reason) {
		if (phase == Phase.OFF) {
			return;
		}
		if (saved != null && client.options != null && client.options.getPerspective() != saved) {
			client.options.setPerspective(saved);
		}
		saved = null;
		resetButton();
		RIG.reset();
		vehicle = null;
		world = null;
		phase = Phase.OFF;
		suspended = false;
		lastFocus = null;
		lastPose = null;
		lastExit = reason;
		exits++;
	}

	private static void resetButton() {
		if (buttonOurs) {
			RIG.release();
		}
		buttonOurs = false;
		orbiting = false;
		pendingDx = 0;
		pendingDy = 0;
	}

	private static void applySettings(VehicleCameraSettings s) {
		RIG.returnDelay = s.returnDelaySeconds;
		RIG.orbitSensitivity = s.orbitSensitivity;
		RIG.turnLag = s.turnLag;
		RIG.collisions = s.collisions;
	}

	private static double farLimit(@Nullable PilotedVehicle v) {
		return v == null ? 64 : v.vehicleDimensions().size() * 3 + 16;
	}

	private static double sq(double v) {
		return v * v;
	}

	// ------------------------------------------------------------------ every frame (Camera#update)

	/**
	 * The camera of this frame, or null to leave vanilla's. Called at the end of {@code Camera#update}, once vanilla has
	 * placed it (its pose is the target when going back to a third-person view).
	 */
	@Nullable
	public static Pose apply(Camera camera, @Nullable Entity focused, float tickDelta) {
		if (phase == Phase.OFF) {
			drawPlayer = true;
			return null;
		}
		MinecraftClient client = MinecraftClient.getInstance();
		ClientPlayerEntity player = client.player;
		PilotedVehicle v = vehicle;
		if (player == null || v == null || focused != player || client.world != world || v.asEntity().isRemoved()) {
			return null;
		}
		long now = System.nanoTime();
		double dt = lastNanos == 0 ? 0 : (now - lastNanos) / 1e9;
		lastNanos = now;
		VehicleCameraSettings s = settings();
		if (phase != Phase.EXIT && client.options.getPerspective() != Perspective.THIRD_PERSON_BACK) {
			suspended = true; // F5: vanilla's front view or first person meanwhile
			if (phase == Phase.ENTER) {
				phase = Phase.ACTIVE;
			}
			return null;
		}
		if (suspended) {
			suspended = false;
			RIG.reset(); // back to the pilot view: straight behind the vehicle
		}
		applySettings(s);
		// 1.44.0: the mouse alone turns the camera round a caravan (pilotCamera.mouseOrbitCaravans), back behind it after a while
		RIG.freeLook = freeLook(v, s);
		RIG.recenterDelay = v.onLand() ? ConfigManager.server().caravanes.cameraRecenterSeconds : s.returnDelaySeconds;
		RIG.rolling = Math.abs(v.forwardSpeed()) > ROLLING;
		Vec3d focus = v.cameraFocus(tickDelta);
		if (lastFocus != null && focus.squaredDistanceTo(lastFocus) > sq(farLimit(v))) {
			RIG.reset(); // the vehicle was moved far (a command): behind it at once
		}
		lastFocus = focus;
		ClientWorld w = client.world;
		Pose rig = RIG.update(dt, focus.x, focus.y, focus.z, v.headingYaw(tickDelta), framing(client, v, s),
				s.collisions && w != null ? (fx, fy, fz, dx, dy, dz, max) -> limits(w, player, fx, fy, fz, dx, dy, dz, max) : null);
		Pose out;
		switch (phase) {
			case ENTER -> {
				blend += dt;
				Pose from = enterFromFirst ? eyes(player, tickDelta) : vanilla(camera);
				if (s.enterSeconds <= 0 || blend >= s.enterSeconds) {
					phase = Phase.ACTIVE;
					out = rig;
				} else {
					out = PilotCameraRig.blend(from, rig, blend / s.enterSeconds);
				}
			}
			case EXIT -> {
				blend += dt;
				Pose to = exitToFirst ? eyes(player, tickDelta) : vanilla(camera);
				if (blend >= s.exitSeconds) {
					stopNow(client, "sortie");
					if (exitToFirst) {
						drawPlayer = false; // this very frame is already the player's own view
						return to;
					}
					return null;
				}
				out = PilotCameraRig.blend(rig, to, blend / s.exitSeconds);
			}
			default -> out = rig;
		}
		drawPlayer = true;
		lastPose = out;
		return out;
	}

	/** Should the frame placed by {@link #apply} draw the player (third person)? */
	public static boolean drawsPlayer() {
		return drawPlayer;
	}

	private static Pose eyes(Entity player, float tickDelta) {
		Vec3d e = player.getCameraPosVec(tickDelta);
		return new Pose(e.x, e.y, e.z, player.getYaw(tickDelta), player.getPitch(tickDelta));
	}

	private static Pose vanilla(Camera camera) {
		Vec3d p = camera.getCameraPos();
		return new Pose(p.x, p.y, p.z, camera.getYaw(), camera.getPitch());
	}

	/** The framing of this vehicle for the player's field of view, window and settings (recomputed when one changes). */
	private static VehicleFraming.Framing framing(MinecraftClient client, PilotedVehicle v, VehicleCameraSettings s) {
		VehicleDimensions d = v.vehicleDimensions();
		double fov = client.options.getFov().getValue();
		Window window = client.getWindow();
		double aspect = window != null && window.getFramebufferHeight() > 0
				? (double) window.getFramebufferWidth() / window.getFramebufferHeight() : VehicleFraming.DEFAULT_ASPECT;
		Object kind = v.cameraKind(); // 1.50.0 (équipe F): the entity type, unless the vehicle keys its framing otherwise (the mounts)
		if (framing == null || d.length() != fLength || d.width() != fWidth || d.height() != fHeight || fov != fFov || aspect != fAspect
				|| s.distanceScale != fDs || s.heightScale != fHs || s.zoomMin != fZMin || s.zoomMax != fZMax || kind != fKind) {
			fKind = kind;
			fLength = d.length();
			fWidth = d.width();
			fHeight = d.height();
			fFov = fov;
			fAspect = aspect;
			fDs = s.distanceScale;
			fHs = s.heightScale;
			fZMin = s.zoomMin;
			fZMax = s.zoomMax;
			// 1.43.0: a vehicle may place its own camera (the caravans: close, the road ahead over the roof); else from its size alone
			VehicleFraming.Framing own = v.cameraFraming(fov, aspect, s.distanceScale, s.heightScale);
			framing = (own != null ? own : VehicleFraming.compute(d.length(), d.width(), d.height(), fov, aspect, s.distanceScale, s.heightScale))
					.withZoom(s.zoomMin, s.zoomMax);
		}
		return framing;
	}

	/**
	 * The blocks between the focus and the camera: the thin ray (the camera never passes its hit) and four rays around it
	 * (where the camera settles, a little before the walls). The vehicle itself is an entity: never in the way.
	 */
	private static double[] limits(ClientWorld w, Entity player, double fx, double fy, double fz, double dx, double dy, double dz, double max) {
		double hard = ray(w, player, fx, fy, fz, dx, dy, dz, max);
		double soft = hard;
		// two vectors across the ray: horizontal (right) and up
		double rl = Math.sqrt(dx * dx + dz * dz);
		double rx = rl < 1e-6 ? 1 : -dz / rl, rz = rl < 1e-6 ? 0 : dx / rl;
		double ux = dy * rz, uy = dz * rx - dx * rz, uz = -dy * rx;
		for (int k = 0; k < 4; k++) {
			double a = (k & 1) == 0 ? FAT : -FAT;
			double ox = (k < 2 ? rx : ux) * a, oy = (k < 2 ? 0 : uy) * a, oz = (k < 2 ? rz : uz) * a;
			soft = Math.min(soft, ray(w, player, fx + ox, fy + oy, fz + oz, dx, dy, dz, max));
		}
		return new double[] {hard >= max ? max : Math.max(0, hard - HARD_MARGIN), soft >= max ? max : Math.max(0, soft - SOFT_MARGIN)};
	}

	/** Free length along a ray (a hit right at its start, inside a block, is passed over once). */
	private static double ray(ClientWorld w, Entity player, double x, double y, double z, double dx, double dy, double dz, double max) {
		double start = 0;
		for (int attempt = 0; attempt < 2; attempt++) {
			Vec3d from = new Vec3d(x + dx * start, y + dy * start, z + dz * start);
			Vec3d to = new Vec3d(x + dx * max, y + dy * max, z + dz * max);
			BlockHitResult hit = w.raycast(new RaycastContext(from, to, RaycastContext.ShapeType.VISUAL, RaycastContext.FluidHandling.NONE, player));
			if (hit == null || hit.getType() == HitResult.Type.MISS) {
				return max;
			}
			double d = start + hit.getPos().distanceTo(from);
			if (d >= 0.75 || attempt == 1) {
				return d;
			}
			start = d + 0.8;
			if (start >= max) {
				return max;
			}
		}
		return max;
	}

	// ------------------------------------------------------------------ the mouse (Mouse / Entity mixins)

	/** Do the button and the wheel drive the camera now (driving, the pilot view on, no screen)? */
	public static boolean inputActive(MinecraftClient client) {
		return (phase == Phase.ENTER || phase == Phase.ACTIVE) && !suspended && client.player != null && client.currentScreen == null
				&& client.getOverlay() == null && client.options.getPerspective() == Perspective.THIRD_PERSON_BACK;
	}

	/**
	 * A mouse button from {@code Mouse#onMouseButton}: true when the camera took it (vanilla does not see it). Only the left
	 * button, pressed while driving; its release goes with it.
	 */
	public static boolean mouseButton(MinecraftClient client, int button, int action) {
		if (button != InputUtil.GLFW_MOUSE_BUTTON_LEFT) {
			return false;
		}
		if (action == 1) {
			if (!inputActive(client) || freeLook(vehicle, settings())) {
				return false; // 1.44.0: with the free look the mouse orbits anyway: the button keeps its own action
			}
			if (!client.mouse.isCursorLocked()) {
				client.mouse.lockCursor(); // what vanilla does with this click
			}
			buttonOurs = true;
			pressNanos = System.nanoTime();
			pendingDx = 0;
			pendingDy = 0;
			orbiting = false;
			RIG.press();
			return true;
		}
		if (action == 0 && buttonOurs) {
			boolean click = !orbiting && System.nanoTime() - pressNanos < CLICK_NANOS;
			resetButton();
			if (click && client.currentScreen == null) {
				// a short click: its usual action (an attack, a ship's part, a siege engine...) at the next tick
				KeyBinding.onKeyPressed(InputUtil.Type.MOUSE.createFromCode(InputUtil.GLFW_MOUSE_BUTTON_LEFT));
				replayedClicks++;
			}
			return true;
		}
		return false;
	}

	/** The wheel from {@code Mouse#onMouseScroll}: true when it zoomed (the hotbar slot does not change). */
	public static boolean scroll(MinecraftClient client, double vertical) {
		if (!inputActive(client)) {
			return false;
		}
		if (!Double.isNaN(vertical) && vertical != 0) {
			RIG.zoomBy(Math.max(-3, Math.min(3, vertical)));
		}
		return true;
	}

	/**
	 * The mouse turning the player ({@code Entity#changeLookDirection}): true when it orbits the camera instead (left button
	 * held while driving), the player and the vehicle not turned.
	 */
	public static boolean look(Entity entity, double dx, double dy) {
		if (!buttonOurs) {
			// 1.44.0: the free look (a caravan by default): the mouse alone orbits, no button held
			MinecraftClient client = MinecraftClient.getInstance();
			if (entity != client.player || !inputActive(client) || !freeLook(vehicle, settings())) {
				return false;
			}
			if (Math.abs(dx) + Math.abs(dy) > PilotCameraRig.STILL_MOUSE) {
				RIG.orbit(dx, dy); // vanilla calls this every frame: (0, 0) with the mouse still is no movement
				freeLookMoves++;
			}
			return true;
		}
		MinecraftClient client = MinecraftClient.getInstance();
		if (entity != client.player || !inputActive(client)) {
			return false;
		}
		if (!orbiting) {
			pendingDx += dx;
			pendingDy += dy;
			if (Math.hypot(pendingDx, pendingDy) * PilotCameraRig.DEG_PER_MOUSE * Math.max(0.1, RIG.orbitSensitivity) < ORBIT_START_DEG) {
				return true;
			}
			orbiting = true;
			dx = pendingDx;
			dy = pendingDy;
			pendingDx = 0;
			pendingDy = 0;
		}
		RIG.orbit(dx, dy);
		return true;
	}

	// ------------------------------------------------------------------ 1.44.0: the free look

	/** A vehicle slower than this (blocks per tick) stands still for the free look's swing back. */
	private static final double ROLLING = 0.02;
	/** Mouse movements turned into the free look's orbit (tests). */
	private static int freeLookMoves;

	/** Does the mouse alone orbit round this vehicle (a caravan: {@code mouseOrbitCaravans}; a ship: {@code mouseOrbitShips})? */
	public static boolean freeLook(@Nullable PilotedVehicle v, VehicleCameraSettings s) {
		return v != null && (v.onLand() ? s.mouseOrbitCaravans : s.mouseOrbitShips);
	}

	// ------------------------------------------------------------------ read-outs (tests, debug)

	/** The camera's state for the tests. */
	public record Snapshot(Phase phase, boolean suspended, int vehicleId, double orbitYaw, double orbitPitch, double zoom, double zoomTarget,
			double distance, double followYaw, @Nullable Pose pose, double radius, double minRadius, double maxRadius, boolean held,
			boolean orbiting, int enters, int exits, int replayedClicks, String lastExit, @Nullable Perspective saved, boolean freeLook,
			int freeLookMoves, double idleRolling) {
	}

	public static Snapshot snapshot() {
		VehicleFraming.Framing f = framing;
		PilotedVehicle v = vehicle;
		return new Snapshot(phase, suspended, v == null ? -1 : v.asEntity().getId(), RIG.orbitYaw(), RIG.orbitPitch(), RIG.zoom(), RIG.zoomTarget(),
				RIG.distance(), RIG.followYaw(), lastPose, f == null ? 0 : f.radius(), f == null ? 0 : f.minRadius(), f == null ? 0 : f.maxRadius(),
				RIG.held(), orbiting, enters, exits, replayedClicks, lastExit, saved, RIG.freeLook, freeLookMoves, RIG.idleRolling());
	}

	public static Phase phase() {
		return phase;
	}

	/** Disconnected: everything forgotten (the perspective restored). */
	public static void disconnected(MinecraftClient client) {
		// 1.50.4 : l'événement de déconnexion peut venir du fil réseau ; la caméra ne se touche que sur le fil de rendu
		if (client != null && !client.isOnThread()) {
			client.execute(() -> stopNow(client, "déconnexion"));
			return;
		}
		stopNow(client, "déconnexion");
	}
}
