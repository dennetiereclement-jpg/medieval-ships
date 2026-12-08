package fr.medievalships.client.caravan;

/**
 * 1.46.0: the caravans' brake in a biped's render state: how hard the driver pulls the brake lever on a descent (0..1),
 * his right hand on the lever, leaning back ({@code CaravanBrakeArmMixin}).
 */
public interface CaravanBrakeState {
	float medievalships$brake();

	void medievalships$setBrake(float brake);
}
