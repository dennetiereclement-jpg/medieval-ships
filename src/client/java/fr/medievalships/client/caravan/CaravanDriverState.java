package fr.medievalships.client.caravan;

/** 1.42.0: the caravans' part of a biped's render state: is he the driver holding the reins (his arms forward)? */
public interface CaravanDriverState {
	boolean medievalships$holdsReins();

	void medievalships$setHoldsReins(boolean reins);
}
