package fr.medievalships.client.caravan;

import net.minecraft.util.math.Vec3d;

import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanSpurs;

/**
 * What every nearby player hears at a change of step (1.42.0, client; the sounds' team's table, {@code docs/SONS_VEHICULES.md}):
 * the driver's tongue click or kiss then the reins' snap towards the walk, the snap (sometimes a click) towards the trot,
 * the snap and a whistle towards the gallop, a low "hooo" slowing down or stopping, a "hooo" or a click backing up; the
 * horse's short neigh setting off, its snort at a stop, its angry neigh when it rears. Picked the same way on every client
 * (from the caravan, the tick of the change and the new step).
 */
public final class CaravanReactions {
	public static final String CLICK = "medievalships:vehicle.driver.click", KISS = "medievalships:vehicle.driver.kiss",
			REINS = "medievalships:vehicle.driver.rein_snap", WHISTLE = "medievalships:vehicle.driver.whistle",
			WHOA = "medievalships:vehicle.driver.whoa";
	public static final String NEIGH = "medievalships:vehicle.caravan.horse_neigh", SNORT = "medievalships:vehicle.caravan.horse_snort",
			ANGRY = "minecraft:entity.horse.angry";
	/** The tongue's click is short and quiet in its file: played louder. */
	static final float CLICK_VOLUME = 1.6f;
	/** 1.44.0: the horse's gallop and strong breath at a touch of the spurs (vanilla events, referenced). */
	public static final String GALLOP = "minecraft:entity.horse.gallop", BREATHE = "minecraft:entity.horse.breathe";

	private CaravanReactions() {
	}

	/**
	 * 1.44.0: a touch of the spurs: the reins' snap, the horse's hooves striking harder and its strong breath; refused (no
	 * spur left): the snap, then its angry neigh and a snort. Picked the same way on every client.
	 */
	public static void playSpur(CaravanSpurs.Event e, int entityId, long tick, Vec3d driver, Vec3d horse) {
		int h = CaravanGears.phraseIndex(entityId, tick, 7, 1000);
		float pitch = 0.95f + (h % 11) / 100f;
		switch (e) {
			case SPUR -> {
				CaravanSoundsOnce.play(REINS, driver, 1.0f, pitch * 1.05f, 0);
				CaravanSoundsOnce.play(GALLOP, horse, 0.9f, 0.9f + (h % 7) / 50f, 2);
				CaravanSoundsOnce.play(BREATHE, horse, 1.0f, 0.85f, 6);
			}
			case REFUSE -> {
				CaravanSoundsOnce.play(REINS, driver, 0.8f, pitch, 0);
				CaravanSoundsOnce.play(ANGRY, horse, 0.9f, 1.05f, 4);
				CaravanSoundsOnce.play(SNORT, horse, 0.6f, 0.9f, 16);
			}
			default -> {
			}
		}
	}

	/**
	 * Plays the reaction to a change of step.
	 *
	 * @param driver where the driver's mouth is (or the listener, for the driver himself)
	 * @param horse  where the horse's head is
	 */
	public static void play(CaravanGears.Reaction r, int from, int to, int entityId, long tick, Vec3d driver, Vec3d horse) {
		int h = CaravanGears.phraseIndex(entityId, tick, to, 1000);
		float pitch = 0.95f + (h % 11) / 100f;
		switch (r) {
			case UP -> {
				if (to <= CaravanGears.SLOW) {
					if (h % 2 == 0) {
						CaravanSoundsOnce.play(CLICK, driver, CLICK_VOLUME, pitch, 0);
					} else {
						CaravanSoundsOnce.play(KISS, driver, 0.8f, pitch, 0);
					}
					CaravanSoundsOnce.play(REINS, driver, 0.8f, pitch, 6);
					if (from == CaravanGears.STOP && h % 4 < 2) {
						CaravanSoundsOnce.play(NEIGH, horse, 0.45f, 1.05f, 12);
					}
				} else if (to == CaravanGears.MEDIUM) {
					CaravanSoundsOnce.play(REINS, driver, 0.85f, pitch, 0);
					if (h % 3 == 0) {
						CaravanSoundsOnce.play(CLICK, driver, CLICK_VOLUME, pitch, 5);
					}
					CaravanSoundsOnce.play(SNORT, horse, 0.4f, 1.05f, 9);
				} else {
					CaravanSoundsOnce.play(REINS, driver, 0.9f, pitch, 0);
					CaravanSoundsOnce.play(WHISTLE, driver, 0.7f, pitch, 4);
					CaravanSoundsOnce.play(SNORT, horse, 0.5f, 1.1f, 10);
				}
			}
			case REAR -> {
				CaravanSoundsOnce.play(REINS, driver, 0.9f, pitch, 0);
				CaravanSoundsOnce.play(WHISTLE, driver, 0.7f, pitch, 4);
				CaravanSoundsOnce.play(ANGRY, horse, 0.8f, 1.0f, 5);
			}
			case DOWN -> {
				CaravanSoundsOnce.play(WHOA, driver, 0.75f, pitch, 0);
				CaravanSoundsOnce.play(SNORT, horse, 0.35f, 0.95f, 12);
			}
			case STOP -> {
				CaravanSoundsOnce.play(WHOA, driver, 0.85f, pitch, 0);
				CaravanSoundsOnce.play(SNORT, horse, 0.6f, 0.95f, 14);
			}
			case REVERSE -> {
				if (h % 2 == 0) {
					CaravanSoundsOnce.play(WHOA, driver, 0.75f, pitch, 0);
				} else {
					CaravanSoundsOnce.play(CLICK, driver, CLICK_VOLUME, pitch, 0);
				}
				CaravanSoundsOnce.play(SNORT, horse, 0.3f, 1.0f, 10);
			}
			default -> {
			}
		}
	}
}
