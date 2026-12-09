package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * An owner's travel journal (1.47.0, team C, pure; saved per owner in {@code CaravanData} as plain JSON fields): the
 * distance his caravans covered, the time he drove, the biomes crossed (in the order first seen), the fords crossed, the
 * places reached by the assisted driving (team A's arrivals), the beasts carried (team B: tied behind or aboard), the most
 * hearts his horse reached; and what he did once (a horse named, a canvas dyed, a whole finery). {@code /caravane carnet}
 * shows it; the advancements are read from it ({@link CaravanMilestones}).
 */
public final class CaravanJournal {
	/** A step longer than this (blocks in a tick) is a teleport, not travelled. */
	public static final double MAX_STEP = 1.5;
	/** The most biomes kept (a world with many mods' biomes). */
	public static final int MAX_BIOMES = 256;
	/** The most kinds of beasts kept. */
	public static final int MAX_KINDS = 64;

	/** Blocks travelled. */
	public double distance;
	/** Ticks driven (somebody on the driver's bench). */
	public long driveTicks;
	/** The biomes crossed, by id ({@code minecraft:plains}), first seen first. */
	public List<String> biomes = new ArrayList<>();
	public int fords;
	/** Places reached by the assisted driving, and the distance covered to reach them (blocks). */
	public int arrivals;
	public double arrivalDistance;
	/** Beasts tied behind, beasts and villagers taken aboard (team B), their kinds (entity type ids). */
	public int animalsTied, mobsBoarded;
	public List<String> beastKinds = new ArrayList<>();
	/** The most hearts his horse reached. */
	public int bestHearts;
	/** Caravans summoned. */
	public int summons;
	/** Done once: a horse named, a canvas dyed, the whole finery worn. */
	public boolean named, dyed, adorned;

	public CaravanJournal() {
	}

	/** After reading (Gson leaves missing lists null, a hand-edited file may hold anything): every field usable. */
	public CaravanJournal sanitize() {
		if (!Double.isFinite(distance) || distance < 0) {
			distance = 0;
		}
		if (!Double.isFinite(arrivalDistance) || arrivalDistance < 0) {
			arrivalDistance = 0;
		}
		driveTicks = Math.max(0, driveTicks);
		fords = Math.max(0, fords);
		arrivals = Math.max(0, arrivals);
		animalsTied = Math.max(0, animalsTied);
		mobsBoarded = Math.max(0, mobsBoarded);
		bestHearts = Math.max(0, bestHearts);
		summons = Math.max(0, summons);
		biomes = clean(biomes, MAX_BIOMES);
		beastKinds = clean(beastKinds, MAX_KINDS);
		return this;
	}

	private static List<String> clean(List<String> in, int max) {
		List<String> out = new ArrayList<>();
		if (in != null) {
			for (String s : in) {
				if (s != null && !s.isBlank() && !out.contains(s) && out.size() < max) {
					out.add(s);
				}
			}
		}
		return out;
	}

	/** A step travelled (blocks; a teleport or a wrong value is not counted); true when it counted. */
	public boolean travel(double blocks) {
		if (!(blocks > 0) || blocks > MAX_STEP || !Double.isFinite(blocks)) {
			return false;
		}
		distance += blocks;
		return true;
	}

	/** Ticks driven. */
	public void drive(long ticks) {
		if (ticks > 0) {
			driveTicks += ticks;
		}
	}

	/** A biome crossed: true when it is a new one. */
	public boolean biome(String id) {
		if (id == null || id.isBlank() || biomes.contains(id) || biomes.size() >= MAX_BIOMES) {
			return false;
		}
		biomes.add(id);
		return true;
	}

	public void ford() {
		fords++;
	}

	/** A place reached by the assisted driving, {@code blocks} after its destination was given. */
	public void arrived(double blocks) {
		arrivals++;
		if (blocks > 0 && Double.isFinite(blocks)) {
			arrivalDistance += blocks;
		}
	}

	/** A beast tied behind the caravan (its entity type id). */
	public void animalTied(String kind) {
		animalsTied++;
		kind(kind);
	}

	/** A beast or a villager taken aboard (its entity type id). */
	public void mobBoarded(String kind) {
		mobsBoarded++;
		kind(kind);
	}

	private void kind(String kind) {
		if (kind != null && !kind.isBlank() && !beastKinds.contains(kind) && beastKinds.size() < MAX_KINDS) {
			beastKinds.add(kind);
		}
	}

	/** His horse's hearts now: true when it is a new record. */
	public boolean hearts(int hearts) {
		if (hearts > bestHearts) {
			bestHearts = hearts;
			return true;
		}
		return false;
	}

	/** Beasts carried in all (tied behind and aboard). */
	public int beasts() {
		return animalsTied + mobsBoarded;
	}

	// ------------------------------------------------------------------ in French

	/** A distance in French: "0 m", "350 m", "1,2 km", "12 km". */
	public static String formatDistance(double blocks) {
		if (!(blocks > 0) || !Double.isFinite(blocks)) {
			return "0 m";
		}
		if (blocks < 1000) {
			return Math.round(blocks) + " m";
		}
		double km = blocks / 1000.0;
		if (km < 10) {
			double r = Math.floor(km * 10) / 10.0;
			return (r == Math.floor(r) ? String.valueOf((long) r) : String.format(Locale.ROOT, "%.1f", r).replace('.', ',')) + " km";
		}
		return (long) Math.floor(km) + " km";
	}

	/** A time driven in French: "0 min", "45 min", "2 h 05 min". */
	public static String formatDuration(long ticks) {
		long min = Math.max(0, ticks) / 1200;
		if (min < 60) {
			return min + " min";
		}
		return String.format(Locale.ROOT, "%d h %02d min", min / 60, min % 60);
	}

	/** The journal's lines (French), without the biomes' names (the caller lists them in the player's language). */
	public List<String> lines(int advancementsDone, int advancementsTotal) {
		List<String> out = new ArrayList<>();
		out.add("Distance parcourue : " + formatDistance(distance));
		out.add("Temps de conduite : " + formatDuration(driveTicks));
		out.add("Biomes traversés : " + biomes.size());
		out.add("Gués franchis : " + fords);
		out.add("Lieux atteints : " + arrivals + (arrivals > 0 ? " (" + formatDistance(arrivalDistance) + " de route guidée)" : ""));
		out.add("Bêtes transportées : " + beasts() + (beasts() > 0 ? " (" + animalsTied + " attachées, " + mobsBoarded + " à bord)" : ""));
		out.add("Record de cœurs : " + bestHearts + " ♥");
		out.add("Progrès : " + advancementsDone + " / " + advancementsTotal);
		return out;
	}
}
