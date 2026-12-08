package fr.medievalships.caravan;

import java.util.function.Function;

import fr.medievalships.core.caravan.CaravanChatter;

/**
 * The driver's words on the horse's companion events (1.46.0, team C): the small API the horse's bond (team A's
 * {@code CaravanBond}) calls, server side, when its events happen. Until the bond is there nobody calls it: the hooks are
 * no-ops by construction, and the driver simply does not say those words. Each hook queues the words in context
 * ({@link CaravanChatter#event}: said at the next free moment, never two at once, never while the driver changes step,
 * spurs or whistles, with the situation's cooldown).
 *
 * <ul>
 * <li>{@link #heartGained}: a heart of the bond gained, « On fait une sacrée équipe, toi et moi. »
 * ({@link CaravanChatter.Situation#HEART});</li>
 * <li>{@link #meal}: the horse fed by a player, « Merci pour lui ! » ({@link CaravanChatter.Situation#MEAL});</li>
 * <li>{@link #fright}: the horse frightened (monsters at night, an explosion), « Calme, calme… je l'ai vu aussi. »
 * ({@link CaravanChatter.Situation#MONSTERS}; the caravan also notices monsters near by at night by itself);</li>
 * <li>{@link #horseName}: the horse's name ({@code ""}: none), called now and then by the driver (« Tout doux, %s… »,
 * {@link CaravanChatter.Situation#NAME}), read every few seconds and synced to the clients with the words.</li>
 * </ul>
 */
public final class CaravanChatterEvents {
	/** The horse's name, "" when it has none (set by the bond: {@code CaravanChatterEvents.horseName = caravan -> ...}). */
	public static volatile Function<CaravanEntity, String> horseName = caravan -> "";

	private CaravanChatterEvents() {
	}

	/** Server: a heart of the bond gained ({@code hearts}: how many now). True when the words are queued. */
	public static boolean heartGained(CaravanEntity caravan, int hearts) {
		return caravan != null && caravan.situationEvent(CaravanChatter.Situation.HEART);
	}

	/** Server: the horse fed by a player (the food's id, informative). True when the words are queued. */
	public static boolean meal(CaravanEntity caravan, String food) {
		return caravan != null && caravan.situationEvent(CaravanChatter.Situation.MEAL);
	}

	/** Server: the horse frightened ({@code explosion}: by an explosion rather than monsters). True when the words are queued. */
	public static boolean fright(CaravanEntity caravan, boolean explosion) {
		return caravan != null && caravan.situationEvent(CaravanChatter.Situation.MONSTERS);
	}

	/** The horse's name now ("" when none, or when the bond's function fails). */
	static String nameOf(CaravanEntity caravan) {
		try {
			String n = horseName.apply(caravan);
			return n == null ? "" : n.strip();
		} catch (RuntimeException e) {
			return "";
		}
	}
}
