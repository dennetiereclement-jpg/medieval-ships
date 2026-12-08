package fr.medievalships.client.render;

import org.jetbrains.annotations.Nullable;

import fr.medievalships.caravan.CaravanEntity;

/**
 * The companion horse's animations (1.46.0, team A, client): a meal, a stroke, a fright, a greeting mixed into its gait
 * ({@link fr.medievalships.core.caravan.HorseGait#care}), and its head kept turned towards what it looks at.
 */
public final class CaravanCareView {
	private CaravanCareView() {
	}

	/** The horse plays a care ({@code HorseGait.CARE_*}): the animation chosen, null for none (no horse model). */
	@Nullable
	public static String care(CaravanEntity entity, int kind, double look) {
		CaravanAnim a = CaravanAnim.of(entity);
		return a.gait == null ? null : a.gait.care(kind, look);
	}

	/** Turns its head towards a point again (degrees, positive to its left) while it is looking at something. */
	public static void lookAt(CaravanEntity entity, double look) {
		CaravanAnim a = CaravanAnim.of(entity);
		if (a.gait != null) {
			a.gait.lookAt(look);
		}
	}

	/** The care playing now (null when none) and the angle it looks at (the gametest). */
	@Nullable
	public static String playing(CaravanEntity entity) {
		CaravanAnim a = CaravanAnim.of(entity);
		return a.gait == null ? null : a.gait.care();
	}

	public static double lookYaw(CaravanEntity entity) {
		CaravanAnim a = CaravanAnim.of(entity);
		return a.gait == null ? 0 : a.gait.lookYaw();
	}
}
