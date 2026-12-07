package fr.medievalships.caravan;

/**
 * 1.42.0: the presses of Forward and Back a player made since his caravan's last tick ({@code ServerPlayerInputMixin}): a
 * quick tap whose release reaches the server in the same tick as its press still goes up or down a step. 1.44.0: and of
 * Sprint (the spurs).
 */
public interface CaravanInputLatch {
	/** Was Forward pressed since the last call? (the latch is cleared) */
	boolean medievalships$takeForwardPress();

	/** Was Back pressed since the last call? (the latch is cleared) */
	boolean medievalships$takeBackPress();

	/** 1.44.0: was Sprint pressed since the last call (a touch of the spurs at the gallop)? (the latch is cleared) */
	boolean medievalships$takeSprintPress();
}
