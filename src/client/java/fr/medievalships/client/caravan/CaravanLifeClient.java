package fr.medievalships.client.caravan;

import java.util.Map;
import java.util.WeakHashMap;
import java.util.function.Consumer;

import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.entity.LivingEntity;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.model.CaravanShades;
import fr.medievalships.client.render.CaravanLifeView;
import fr.medievalships.client.render.CaravanModels;
import fr.medievalships.core.caravan.CaravanAirs;
import fr.medievalships.core.caravan.CaravanChatter;
import fr.medievalships.core.caravan.CaravanHandGesture;
import fr.medievalships.core.caravan.CaravanLanterns;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.data.ConfigManager;

/**
 * Life aboard, client side (1.46.0, team C): the striker heard at each lantern the driver lights at dusk (vanilla's
 * {@code item.flintandsteel.use}, one after the other), a flame snuffed at each at dawn ({@code block.candle.extinguish});
 * the arms' gestures ({@link CaravanHandGesture}) of the player who whistles for his caravan and of its driver, read by the
 * render state's mixin. A change already old when the caravan comes in sight is not played.
 */
public final class CaravanLifeClient {
	/** Vanilla's sounds: the striker, the snuffed flame. */
	public static final String STRIKE = "minecraft:item.flintandsteel.use", SNUFF = "minecraft:block.candle.extinguish";
	/** A change of the lanterns older than this (ticks) when this client first sees it is not played. */
	private static final int FRESH = 10;
	/** The lanterns are heard within so many blocks. */
	private static final double HEARD = 32;
	/** Gametest: strikes and snuffs played (asked for), whistles' hands seen. */
	public static int strikes, snuffs, whistleHands;
	/** Players' whistles: when this client heard each (world ticks), by entity id. */
	private static final Map<Integer, Long> WHISTLES = new java.util.HashMap<>();
	private static final Map<CaravanEntity, Long> SEEN = new WeakHashMap<>();

	private CaravanLifeClient() {
	}

	/** Called once from {@link CaravansClientInit}, after the caravans' ambiance (its client tick is chained). */
	public static void init() {
		Consumer<CaravanEntity> before = CaravanEntity.clientTicker;
		CaravanEntity.clientTicker = c -> {
			if (before != null) {
				before.accept(c);
			}
			caravanTick(c);
		};
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> {
			WHISTLES.clear();
			SEEN.clear();
		});
	}

	/** A player whistled for his caravan (heard by this client: {@link CaravanAmbianceClient}). */
	public static void whistled(int entityId) {
		ClientWorld world = MinecraftClient.getInstance().world;
		if (world != null) {
			WHISTLES.put(entityId, world.getTime());
		}
	}

	/** Seconds since a player's whistle (NaN: none lately). */
	public static double whistleAge(int entityId, float tickProgress) {
		Long t = WHISTLES.get(entityId);
		ClientWorld world = MinecraftClient.getInstance().world;
		if (t == null || world == null) {
			return Double.NaN;
		}
		double age = (world.getTime() - t + tickProgress) / 20.0;
		if (age > CaravanHandGesture.WHISTLE + 1 || age < -1) {
			WHISTLES.remove(entityId);
			return Double.NaN;
		}
		return age;
	}

	/**
	 * A biped's right arm gesture now: his whistle for his caravan; driving, the lanterns he lights or puts out, the tune he
	 * whistles. None with {@code caravanes.handGestures} off.
	 */
	public static CaravanHandGesture.Arm hand(LivingEntity entity, float tickProgress) {
		CaravanSettings s = ConfigManager.server().caravanes;
		if (!s.handGestures) {
			return CaravanHandGesture.Arm.NONE;
		}
		CaravanHandGesture.Arm best = CaravanHandGesture.Arm.NONE;
		if (!WHISTLES.isEmpty()) {
			double w = whistleAge(entity.getId(), tickProgress);
			if (!Double.isNaN(w)) {
				best = CaravanHandGesture.whistle(w);
				if (best.active()) {
					whistleHands++;
				}
			}
		}
		if (entity.getVehicle() instanceof CaravanEntity c && c.isDriver(entity)) {
			long now = entity.getEntityWorld().getTime();
			long t = c.lightsTime();
			if (t >= 0 && s.lanternsAuto) {
				CaravanHandGesture.Arm l = CaravanHandGesture.lighting((now - t + tickProgress) / 20.0, CaravanLifeView.lightCount(c.caravanType()));
				if (l.weight() > best.weight()) {
					best = l;
				}
			}
			int code = c.chatterCode();
			long st = c.chatterStart();
			if (CaravanChatter.Line.kindOf(code) == CaravanChatter.AIR) {
				// 1.48.1: the gesture follows a complete air (its poses made once: nothing allocated here)
				if (st >= 0 && !best.active()) {
					int air = CaravanChatter.Line.indexOf(code);
					best = CaravanHandGesture.air((now - st + tickProgress) / 20.0, CaravanAirs.seconds(air), CaravanAirs.nodSeconds(air));
				}
			} else if (CaravanChatter.Line.kindOf(code) == CaravanChatter.TUNE && st >= 0 && !best.active()) {
				CaravanChatter.Line line = c.chatterLine();
				best = CaravanHandGesture.tune((now - st + tickProgress) / 20.0, line.ticks() / 20.0);
			}
		}
		return best;
	}

	/** Each caravan: a change of its outside lanterns, heard lantern by lantern. */
	private static void caravanTick(CaravanEntity c) {
		if (!(c.getEntityWorld() instanceof ClientWorld world)) {
			return;
		}
		long t = c.lightsTime();
		Long seen = SEEN.put(c, t);
		if (seen == null || seen == t || t < 0 || world.getTime() - t > FRESH) {
			return;
		}
		CaravanSettings s = ConfigManager.server().caravanes;
		MinecraftClient mc = MinecraftClient.getInstance();
		Vec3d cam = mc.gameRenderer == null || mc.gameRenderer.getCamera() == null ? null : mc.gameRenderer.getCamera().getCameraPos();
		if (!s.lanternsAuto || cam != null && cam.squaredDistanceTo(c.getX(), c.getY(), c.getZ()) > HEARD * HEARD) {
			return;
		}
		boolean lighting = CaravanLanterns.outsideLit(c.lightsPacked());
		int n = Math.max(1, CaravanLifeView.lightCount(c.caravanType()));
		long delay = t - world.getTime();
		for (int i = 0; i < n; i++) {
			int ticks = (int) Math.max(0, Math.round(CaravanLanterns.delay(i, n) * 20) + delay);
			Vec3d at = lantern(c, i);
			float pitch = 0.9f + 0.2f * ((i * 7 + 3) % 5) / 4f;
			if (lighting) {
				CaravanSoundsOnce.play(STRIKE, at, 0.35f, pitch, ticks);
				strikes++;
			} else {
				CaravanSoundsOnce.play(SNUFF, at, 0.5f, pitch, ticks);
				snuffs++;
			}
		}
	}

	/** Where lantern {@code i} is (the model's outside lanterns, front first), else the driver's bench. */
	private static Vec3d lantern(CaravanEntity c, int i) {
		CaravanModels.Body body = CaravanModels.body(c.caravanType());
		BbModel m = body == null ? null : body.model();
		CaravanShades shades = CaravanLifeView.shades(m);
		double[] local;
		if (shades != null && i < shades.outside().size()) {
			local = shades.outside().get(i).originBlocks();
		} else {
			fr.medievalships.core.caravan.CaravanSpec.Seat seat = c.spec().seat(fr.medievalships.core.caravan.CaravanSpec.DRIVER);
			local = new double[] {seat.x(), seat.y() + 1.2, seat.z()};
		}
		double[] w = c.pose().toWorld(local[0], local[1], local[2]);
		return new Vec3d(w[0], w[1], w[2]);
	}
}
