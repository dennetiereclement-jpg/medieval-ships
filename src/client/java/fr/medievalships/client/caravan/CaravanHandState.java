package fr.medievalships.client.caravan;

import fr.medievalships.core.caravan.CaravanHandGesture;

/**
 * 1.46.0 (team C): a biped's render state knows his right arm's gesture ({@link CaravanHandGesture}: the hand to the mouth
 * for the whistle or a tune, the arm raised to light the lanterns), set by {@code CaravanHandPoseMixin}, drawn by
 * {@code CaravanHandArmsMixin}.
 */
public interface CaravanHandState {
	CaravanHandGesture.Arm medievalships$hand();

	void medievalships$setHand(CaravanHandGesture.Arm arm);
}
