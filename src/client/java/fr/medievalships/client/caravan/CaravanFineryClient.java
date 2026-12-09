package fr.medievalships.client.caravan;

import java.util.WeakHashMap;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.sound.PositionedSoundInstance;
import net.minecraft.client.sound.SoundInstance;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.core.VehicleSoundSettings;
import fr.medievalships.core.caravan.CaravanSettings;
import fr.medievalships.core.caravan.HorseFinery;
import fr.medievalships.data.ConfigManager;

/**
 * The bells of the horse's collar (1.47.0, team C), client side: they ring with its steps (the hooves landing, {@code
 * CaravanAnim}, within {@code caravanes.effectsDistance}), at most once every {@value #GAP_MS} ms, at {@code
 * caravanes.bellVolume} (our own synthesized sound {@code vehicle.caravan.grelots}, {@code tools/audio/}), louder at
 * the trot and the gallop; silent with {@code caravanes.bells} off.
 */
public final class CaravanFineryClient {
	public static final Identifier BELLS = MedievalShips.id("vehicle.caravan.grelots");
	/** The shortest time between two rings of one horse's bells (ms). */
	public static final long GAP_MS = 230;
	/** Rings played (the gametest). */
	public static int bellsRung;
	private static final WeakHashMap<CaravanEntity, Long> LAST = new WeakHashMap<>();

	private CaravanFineryClient() {
	}

	/** {@code touched} hooves of the caravan's horse landed this frame (its speed {@code speed}, blocks a tick). */
	public static void hooves(ClientWorld world, CaravanEntity e, int touched, double speed) {
		CaravanSettings cs = ConfigManager.server().caravanes;
		if (touched <= 0 || !cs.finery || !cs.bells || cs.bellVolume <= 0) {
			return;
		}
		HorseFinery f = e.finery();
		if (f == null || !f.hasBells()) {
			return;
		}
		long now = System.currentTimeMillis();
		Long last = LAST.get(e);
		if (last != null && now - last < GAP_MS) {
			return;
		}
		VehicleSoundSettings vs = ConfigManager.server().vehicleSounds;
		MinecraftClient mc = MinecraftClient.getInstance();
		if (vs == null || !vs.enabled || vs.volume <= 0 || mc.getSoundManager() == null || mc.getSoundManager().get(BELLS) == null) {
			return;
		}
		LAST.put(e, now);
		double[] h = e.horseWorldXZ();
		float volume = (float) (cs.bellVolume * vs.volume * (0.55 + 0.45 * Math.min(1, Math.abs(speed) / 0.26)));
		float pitch = 0.94f + world.random.nextFloat() * 0.12f;
		mc.getSoundManager().play(new PositionedSoundInstance(SoundEvent.of(BELLS), SoundCategory.NEUTRAL, Math.min(1f, volume), pitch,
				SoundInstance.createRandom(), h[0], e.getY() + 1.3, h[1]));
		bellsRung++;
	}
}
