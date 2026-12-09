package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * Who may board a caravan and where they sit (1.42.0). Five seats: the driver's bench at the front (index 0), reserved for
 * the owner, and four seats inside, for the owner's companions.
 *
 * <ul>
 * <li>The owner always boards: on the bench when it is free, else on the first free seat inside.</li>
 * <li>Another player boards when {@link Mode#TOUS} (the server's {@code "caravanPassengers": "tous"}), or when
 * {@link Mode#AUTORISES} (the default) and they are on the owner's team (scoreboard), on the owner's list
 * ({@code /caravane autoriser}) or let in by the API ({@code CaravanApi.PASSENGER_CHECK}: a server's party or mount system).
 * The API may also refuse anyone but the owner, whatever the mode. They take the first free seat inside; never the
 * bench.</li>
 * </ul>
 */
public final class CaravanSeating {
	/** {@code "caravanPassengers"}: who boards besides the owner. */
	public enum Mode {
		/** The owner's team, the owner's list and those the API lets in (default). */
		AUTORISES("autorises"),
		/** Every player. */
		TOUS("tous");

		private final String id;

		Mode(String id) {
			this.id = id;
		}

		public String id() {
			return id;
		}

		/** A mode from a setting: {@code "tous"} (or all, everyone, tout), anything else is {@link #AUTORISES}. */
		public static Mode parse(String s) {
			if (s == null) {
				return AUTORISES;
			}
			String k = s.trim().toLowerCase(Locale.ROOT);
			return switch (k) {
				case "tous", "tout", "all", "everyone", "everybody", "public" -> TOUS;
				default -> AUTORISES;
			};
		}
	}

	private CaravanSeating() {
	}

	/**
	 * May this player board?
	 *
	 * @param api the verdict of the API's {@code PASSENGER_CHECK} listeners: TRUE lets in, FALSE keeps out (never the owner),
	 *            null has no opinion
	 */
	public static boolean mayBoard(Mode mode, boolean owner, boolean sameTeam, boolean listed, Boolean api) {
		if (owner) {
			return true;
		}
		if (api != null && !api) {
			return false;
		}
		if (mode == Mode.TOUS) {
			return true;
		}
		return sameTeam || listed || (api != null && api);
	}

	/**
	 * The seat a player who may board takes: the owner the bench when it is free, else (and anyone else) the first free seat
	 * inside; -1 when there is none.
	 *
	 * @param occupied one entry per seat, index 0 the bench
	 */
	public static int seatFor(boolean owner, boolean[] occupied) {
		if (occupied.length == 0) {
			return -1;
		}
		if (owner && !occupied[CaravanSpec.DRIVER]) {
			return CaravanSpec.DRIVER;
		}
		for (int i = 1; i < occupied.length; i++) {
			if (!occupied[i]) {
				return i;
			}
		}
		return -1;
	}

	/**
	 * 1.47.0 (team B): the seat a player takes when creatures ride inside: as {@link #seatFor(boolean, boolean[])}; when
	 * every seat he may take is held, the first seat inside held by a creature ({@code beast}: it steps down for him, the
	 * players come first); -1 when every seat inside is held by players. A creature never holds the bench.
	 *
	 * @param beast one entry per seat: held by a creature (not a player)
	 */
	public static int seatFor(boolean owner, boolean[] occupied, boolean[] beast) {
		int s = seatFor(owner, occupied);
		if (s >= 0 || beast == null) {
			return s;
		}
		for (int i = CaravanSpec.DRIVER + 1; i < occupied.length && i < beast.length; i++) {
			if (beast[i]) {
				return i;
			}
		}
		return -1;
	}

	/**
	 * 1.47.0 (team B): the seat a creature takes inside (the first free one, never the bench); -1 when none is free.
	 */
	public static int seatForCreature(boolean[] occupied) {
		for (int i = CaravanSpec.DRIVER + 1; i < occupied.length; i++) {
			if (!occupied[i]) {
				return i;
			}
		}
		return -1;
	}

	/**
	 * Where a passenger of a seat steps down, in the order to try (local (x, z) of the body, +x left, +z forward): beside the
	 * seat on its side (the driver on the left of the bench), then the other side, then behind the caravan, then in front of
	 * the horse's shoulders. The caller keeps the first spot that is free and on the ground.
	 */
	public static List<double[]> dismountSpots(CaravanSpec spec, int seat) {
		double[] b = spec.bodyBounds();
		double sideL = b[3] + 0.7, sideR = b[0] - 0.7;
		CaravanSpec.Seat s = spec.seat(Math.max(0, Math.min(CaravanSpec.SEATS - 1, seat)));
		double z = Math.max(b[2] + 0.4, Math.min(b[5] - 0.4, s.z()));
		List<double[]> out = new ArrayList<>();
		boolean right = s.x() < -0.2;
		out.add(new double[] {right ? sideR : sideL, z});
		out.add(new double[] {right ? sideL : sideR, z});
		double mid = (b[2] + b[5]) / 2;
		out.add(new double[] {sideL, mid});
		out.add(new double[] {sideR, mid});
		out.add(new double[] {0, b[2] - 0.8});
		out.add(new double[] {sideL, b[2] + 0.4});
		out.add(new double[] {sideR, b[2] + 0.4});
		double[] h = spec.hitch();
		out.add(new double[] {h[0] + 1.6, h[2] + spec.horseDistance()});
		out.add(new double[] {h[0] - 1.6, h[2] + spec.horseDistance()});
		return out;
	}
}
