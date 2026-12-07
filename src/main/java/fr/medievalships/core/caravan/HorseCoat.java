package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * The coat its owner chose for the horse of his caravans (1.44.0): {@code /caravane robe <robe> [marques]} or the API,
 * saved with his other caravan data and synced to the clients with the caravan. Each coat is drawn on whichever horse is
 * there:
 * <ul>
 * <li>the external horse mod's horse: its own coat {@code <n>_v_<robe>} read at run time from the installed mod (never
 * copied), {@link Robe#external()}; it has no markings, so they are not drawn on it;</li>
 * <li>the mod's own horse (the "secours" Blockbench horse): our textures {@code caravane_cheval_<robe>.png} and the
 * markings' overlays {@code caravane_cheval_marques_<marques>.png};</li>
 * <li>the provisional horse built in the code (vanilla horse layout): the vanilla horse coats
 * {@code textures/entity/horse/horse_<couleur>.png} and markings {@code horse_markings_<marque>.png}, referenced from
 * the game, never copied.</li>
 * </ul>
 * No choice ({@link Choice#DEFAULT}): each caravan keeps the coat of its own horse ({@code chevaux.json}).
 */
public final class HorseCoat {
	private HorseCoat() {
	}

	/** The external horse mod's namespace (its coats are read from it at run time). */
	public static final String EXTERNAL_NS = "autonomous_colored_horses";

	/** The coats. */
	public enum Robe {
		BAI("bai", "Bai", "Bay", "5_v_brown", "brown"),
		BAI_FONCE("bai_fonce", "Bai foncé", "Dark bay", "5_v_brown", "darkbrown"),
		BLANC("blanc", "Blanc", "White", "1_v_white", "white"),
		NOIR("noir", "Noir", "Black", "3_v_black", "black"),
		ALEZAN("alezan", "Alezan", "Chestnut", "4_v_chestnut", "chestnut"),
		GRIS("gris", "Gris pommelé", "Dapple grey", "2_v_gray", "gray"),
		ISABELLE("isabelle", "Isabelle", "Buckskin", "7_v_buckskin", "creamy"),
		ROUAN("rouan", "Rouan", "Roan", "6_v_roan", "darkbrown"),
		PIE("pie", "Pie", "Paint", "8_v_paint", "brown"),
		PALOMINO("palomino", "Palomino", "Palomino", "9_v_palomino", "creamy");

		private final String id, nameFr, nameEn, external, vanilla;

		Robe(String id, String nameFr, String nameEn, String external, String vanilla) {
			this.id = id;
			this.nameFr = nameFr;
			this.nameEn = nameEn;
			this.external = external;
			this.vanilla = vanilla;
		}

		/** The word of the command ({@code bai}, {@code bai_fonce}...). */
		public String id() {
			return id;
		}

		public String nameFr() {
			return nameFr;
		}

		public String nameEn() {
			return nameEn;
		}

		/** The external horse mod's coat ({@code <n>_v_<robe>}, its file {@code textures/entity/horse/coats/<it>.png}). */
		public String external() {
			return external;
		}

		/** The external horse's texture (read from the installed mod at run time). */
		public String externalTexture() {
			return EXTERNAL_NS + ":textures/entity/horse/coats/" + external + ".png";
		}

		/** The mod's own horse's texture (ours). */
		public String fallbackTexture() {
			return "medievalships:textures/entity/caravane_cheval_" + id + ".png";
		}

		/** The vanilla horse coat nearest to it (the provisional horse built in, vanilla layout). */
		public String vanillaTexture() {
			return "minecraft:textures/entity/horse/horse_" + vanilla + ".png";
		}

		/** The markings the provisional horse wears with it when none are chosen (the paint's white patches). */
		public Marks vanillaImplicitMarks() {
			return this == PIE ? Marks.PLAGES : Marks.AUCUNE;
		}

		/** The coat of a word (its id, any case, hyphens or spaces for underscores, accents ignored), or null. */
		public static Robe byId(String s) {
			String k = key(s);
			for (Robe r : values()) {
				if (r.id.equals(k)) {
					return r;
				}
			}
			return null;
		}
	}

	/** The white (or dark) markings over the coat. */
	public enum Marks {
		AUCUNE("aucune", "Aucune", "None", null),
		/** White socks and a blaze (vanilla {@code white}). */
		BALZANES("balzanes", "Balzanes et liste", "White socks and blaze", "white"),
		/** Large white patches (vanilla {@code whitefield}). */
		PLAGES("plages", "Plages blanches", "White patches", "whitefield"),
		/** Small white spots (vanilla {@code whitedots}). */
		NEIGE("neige", "Neigé (taches blanches)", "White spots", "whitedots"),
		/** Small dark spots (vanilla {@code blackdots}). */
		MOUCHETE("mouchete", "Moucheté (taches sombres)", "Dark spots", "blackdots");

		private final String id, nameFr, nameEn, vanilla;

		Marks(String id, String nameFr, String nameEn, String vanilla) {
			this.id = id;
			this.nameFr = nameFr;
			this.nameEn = nameEn;
			this.vanilla = vanilla;
		}

		public String id() {
			return id;
		}

		public String nameFr() {
			return nameFr;
		}

		public String nameEn() {
			return nameEn;
		}

		/** The overlay of the mod's own horse (ours), null for none. */
		public String fallbackTexture() {
			return vanilla == null ? null : "medievalships:textures/entity/caravane_cheval_marques_" + id + ".png";
		}

		/** The vanilla markings' overlay (the provisional horse), null for none. */
		public String vanillaTexture() {
			return vanilla == null ? null : "minecraft:textures/entity/horse/horse_markings_" + vanilla + ".png";
		}

		public static Marks byId(String s) {
			String k = key(s);
			if (k.isEmpty()) {
				return AUCUNE;
			}
			for (Marks m : values()) {
				if (m.id.equals(k)) {
					return m;
				}
			}
			return null;
		}
	}

	/**
	 * An owner's choice: a coat (null: each caravan's own) and its markings. Saved and synced as text: {@code ""} (no
	 * choice), {@code "bai"}, {@code "bai/balzanes"}, {@code "/balzanes"} (the caravan's own coat with markings).
	 */
	public record Choice(Robe robe, Marks marks) {
		public static final Choice DEFAULT = new Choice(null, Marks.AUCUNE);

		public Choice {
			marks = marks == null ? Marks.AUCUNE : marks;
		}

		public boolean isDefault() {
			return robe == null && marks == Marks.AUCUNE;
		}

		public String encode() {
			return (robe == null ? "" : robe.id) + (marks == Marks.AUCUNE ? "" : "/" + marks.id);
		}

		/** The choice of its text (anything unreadable: the default, never an error). */
		public static Choice decode(String s) {
			if (s == null || s.isBlank()) {
				return DEFAULT;
			}
			String[] parts = s.split("/", 2);
			Robe r = parts[0].isBlank() ? null : Robe.byId(parts[0]);
			Marks m = parts.length > 1 ? Marks.byId(parts[1]) : Marks.AUCUNE;
			return new Choice(r, m == null ? Marks.AUCUNE : m);
		}

		/** The coat drawn for a caravan: the chosen one, else the caravan's own. */
		public Robe robeFor(CaravanType type) {
			return robe != null ? robe : defaultRobe(type);
		}

		/** "Bai, balzanes et liste" (French), for the players' messages. */
		public String describeFr(CaravanType type) {
			String r = robe == null ? "robe de chaque caravane" : robe.nameFr.toLowerCase(Locale.ROOT);
			return marks == Marks.AUCUNE ? r : r + ", " + marks.nameFr.toLowerCase(Locale.ROOT);
		}
	}

	/** The coat of each caravan's horse when its owner chose none (the mod's own horse's, {@code robes_secours}). */
	public static Robe defaultRobe(CaravanType type) {
		if (type == null) {
			return Robe.BAI;
		}
		return switch (type) {
			case ROYALE -> Robe.BAI;
			case GUERRIER -> Robe.BAI_FONCE;
			case DRUIDE -> Robe.BLANC;
			case ARCANIQUE, CORSAIRE, ARCHIMAGE -> Robe.NOIR;
			case INGENIEUR -> Robe.ALEZAN;
			case INDUSTRIELLE -> Robe.GRIS;
			case RUINES -> Robe.ISABELLE;
			case CHASSEUR_DRAGONS -> Robe.ROUAN;
		};
	}

	/** The words the command offers for the coat: {@code defaut} then every coat. */
	public static List<String> robeWords() {
		List<String> out = new ArrayList<>();
		out.add("defaut");
		for (Robe r : Robe.values()) {
			out.add(r.id);
		}
		return out;
	}

	/** The words the command offers for the markings. */
	public static List<String> marksWords() {
		List<String> out = new ArrayList<>();
		for (Marks m : Marks.values()) {
			out.add(m.id);
		}
		return out;
	}

	/** Lower case, accents dropped, hyphens and spaces as underscores. */
	static String key(String s) {
		if (s == null) {
			return "";
		}
		String k = s.trim().toLowerCase(Locale.ROOT).replace('-', '_').replace(' ', '_');
		k = java.text.Normalizer.normalize(k, java.text.Normalizer.Form.NFD).replaceAll("\\p{M}", "");
		return k;
	}
}
