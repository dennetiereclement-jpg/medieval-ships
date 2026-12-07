package fr.medievalships.core.caravan;

import java.util.List;
import java.util.Locale;

/**
 * The ten travelling caravans (1.42.0): one entity type {@code medievalships:caravane_<id>} and one summoning item of the
 * same id each. Everything that changes from one caravan to the next (seats, hitch, horse, collision boxes, sounds,
 * lights, particles) is in its descriptor {@code assets/medievalships/caravanes/caravane_<id>.json} ({@link CaravanSpec});
 * its look is its Blockbench model {@code models/entity/caravane_<id>.bbmodel} and the horse's armour
 * {@code models/entity/caravane_armure_<id>.bbmodel}. Here only what the code needs when a descriptor is missing: the
 * names, the sound profile and the provisional coat of the horse ({@code chevaux.json} gives the real one).
 */
public enum CaravanType {
	ROYALE("royale", "Caravane royale", "Royal Caravan", "caravane_bois", "5_v_brown"),
	GUERRIER("guerrier", "Caravane du guerrier", "Warrior's Caravan", "caravane_bois", "5_v_brown"),
	DRUIDE("druide", "Caravane du druide", "Druid's Caravan", "caravane_bois", "1_v_white"),
	ARCANIQUE("arcanique", "Caravane arcanique", "Arcane Caravan", "caravane_magique", "3_v_black"),
	INGENIEUR("ingenieur", "Caravane de l'ingénieur", "Engineer's Caravan", "caravane_vapeur", "4_v_chestnut"),
	INDUSTRIELLE("industrielle", "Caravane industrielle", "Industrial Caravan", "caravane_vapeur", "2_v_gray"),
	RUINES("ruines", "Caravane des ruines", "Ruins Caravan", "caravane_ruines", "7_v_buckskin"),
	CORSAIRE("corsaire", "Caravane du corsaire", "Corsair's Caravan", "caravane_bois", "3_v_black"),
	ARCHIMAGE("archimage", "Caravane de l'archimage", "Archmage's Caravan", "caravane_magique", "3_v_black"),
	CHASSEUR_DRAGONS("chasseur_dragons", "Caravane du chasseur de dragons", "Dragon Hunter's Caravan", "caravane_dragon", "6_v_roan");

	/** Every caravan, in the order of the creative tab, of {@code /caravane test} and of the docs. */
	public static final List<CaravanType> ALL = List.of(values());

	private final String id;
	private final String nameFr;
	private final String nameEn;
	private final String soundProfile;
	private final String coat;

	CaravanType(String id, String nameFr, String nameEn, String soundProfile, String coat) {
		this.id = id;
		this.nameFr = nameFr;
		this.nameEn = nameEn;
		this.soundProfile = soundProfile;
		this.coat = coat;
	}

	/** {@code royale}, {@code guerrier}... (the word of the commands). */
	public String id() {
		return id;
	}

	/** {@code caravane_<id>}: the entity type's and the item's path. */
	public String entityId() {
		return "caravane_" + id;
	}

	public String nameFr() {
		return nameFr;
	}

	public String nameEn() {
		return nameEn;
	}

	/** The sound profile used when the descriptor names none ({@code vehicles/sounds/<id>.json}). */
	public String defaultSoundProfile() {
		return soundProfile;
	}

	/** The coat of the horse of the external horse mod used when {@code chevaux.json} names none ({@code <n>_v_<robe>}). */
	public String defaultCoat() {
		return coat;
	}

	/** The descriptor's path in the mod's jar (read the same way by the server and the client). */
	public String descriptorPath() {
		return "assets/medievalships/caravanes/caravane_" + id + ".json";
	}

	/** The caravan's model, path in the {@code medievalships} namespace. */
	public String modelPath() {
		return "models/entity/caravane_" + id + ".bbmodel";
	}

	/**
	 * 1.45.0: the caravan's level of detail (drawn beyond {@code caravanes.lodDistance}, when the file is there), path in
	 * the {@code medievalships} namespace.
	 */
	public String lodModelPath() {
		return "models/entity/caravane_" + id + "_lod.bbmodel";
	}

	/** The horse's armour model, path in the {@code medievalships} namespace. */
	public String armorPath() {
		return "models/entity/caravane_armure_" + id + ".bbmodel";
	}

	/**
	 * The caravan of a word: {@code royale}, {@code caravane_royale} or {@code medievalships:caravane_royale}, any case;
	 * null when it is none.
	 */
	public static CaravanType byId(String s) {
		if (s == null) {
			return null;
		}
		String k = s.trim().toLowerCase(Locale.ROOT);
		if (k.startsWith("medievalships:")) {
			k = k.substring("medievalships:".length());
		}
		if (k.startsWith("caravane_")) {
			k = k.substring("caravane_".length());
		}
		for (CaravanType t : values()) {
			if (t.id.equals(k)) {
				return t;
			}
		}
		return null;
	}
}
