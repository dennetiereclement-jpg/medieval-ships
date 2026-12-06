package fr.medievalships.client.caravan;

import fr.medievalships.core.caravan.CaravanDriverGesture;

/**
 * 1.42.0: the caravans' part of a biped's render state: is he the driver holding the reins (his arms forward), and his
 * gesture at a change of step (the reins snapped or pulled, {@link CaravanDriverGesture}).
 */
public interface CaravanDriverState {
	boolean medievalships$holdsReins();

	void medievalships$setHoldsReins(boolean reins);

	CaravanDriverGesture.Pose medievalships$gesture();

	void medievalships$setGesture(CaravanDriverGesture.Pose gesture);
}
