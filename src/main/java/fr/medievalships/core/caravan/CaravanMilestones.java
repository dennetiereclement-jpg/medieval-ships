package fr.medievalships.core.caravan;

import java.util.EnumSet;

/**
 * The advancements of the "Caravanes" tab (1.47.0, team C, pure): each one's id (the file
 * {@code data/medievalships/advancement/caravanes/<id>.json}, criterion {@code "code"} of type {@code minecraft:impossible},
 * granted by the code), its parent and its condition, read from the owner's journal ({@link CaravanJournal}).
 */
public final class CaravanMilestones {
	/** Blocks for the distances. */
	public static final double KM = 1000;

	/** The advancements, the tab's root first. */
	public enum Milestone {
		RACINE("racine", null),
		PREMIERE("premiere_caravane", RACINE),
		UN_KM("un_kilometre", PREMIERE),
		DIX_KM("dix_kilometres", UN_KM),
		CENT_KM("cent_kilometres", DIX_KM),
		GUE("premier_gue", PREMIERE),
		DIX_BIOMES("dix_biomes", PREMIERE),
		NOMME("cheval_nomme", PREMIERE),
		CINQ_COEURS("cinq_coeurs", NOMME),
		BACHE("bache_teinte", PREMIERE),
		PARURE("parure_complete", BACHE),
		ARRIVEE("arrivee", PREMIERE),
		BETE("bete_attachee", PREMIERE),
		PASSAGER("passager", BETE);

		public final String id;
		public final Milestone parent;

		Milestone(String id, Milestone parent) {
			this.id = id;
			this.parent = parent;
		}

		/** Its advancement's path in the mod's namespace. */
		public String path() {
			return "caravanes/" + id;
		}
	}

	/** The criterion every one of them has. */
	public static final String CRITERION = "code";

	private CaravanMilestones() {
	}

	/** Is this one earned by this journal? */
	public static boolean earned(Milestone m, CaravanJournal j) {
		if (j == null) {
			return false;
		}
		return switch (m) {
			case RACINE, PREMIERE -> j.summons > 0;
			case UN_KM -> j.distance >= KM;
			case DIX_KM -> j.distance >= 10 * KM;
			case CENT_KM -> j.distance >= 100 * KM;
			case GUE -> j.fords > 0;
			case DIX_BIOMES -> j.biomes.size() >= 10;
			case NOMME -> j.named;
			case CINQ_COEURS -> j.bestHearts >= 5;
			case BACHE -> j.dyed;
			case PARURE -> j.adorned;
			case ARRIVEE -> j.arrivals > 0;
			case BETE -> j.animalsTied > 0;
			case PASSAGER -> j.mobsBoarded > 0;
		};
	}

	/** Every one this journal earns. */
	public static EnumSet<Milestone> earned(CaravanJournal j) {
		EnumSet<Milestone> out = EnumSet.noneOf(Milestone.class);
		for (Milestone m : Milestone.values()) {
			if (earned(m, j)) {
				out.add(m);
			}
		}
		return out;
	}

	/** How many there are, the root left out (the journal's count). */
	public static int total() {
		return Milestone.values().length - 1;
	}
}
