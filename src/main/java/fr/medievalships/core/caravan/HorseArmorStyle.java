package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

/**
 * The armour its owner chose for the horse of his caravans (1.48.0, team C, pure): {@code /caravane armure [<style> | auto |
 * aucune]}, saved per owner with his other caravan data (like the coat) and synced to the clients with each caravan. A
 * style is one of the ten bardings, named after the caravan it was made for ({@code caravane_armure_<id>.bbmodel}):
 * {@link Choice#AUTO} (the default) dresses each caravan's horse in that caravan's own barding, {@link Choice#NONE} leaves
 * the horse bare, a style dresses the horses of his ten caravans in that one barding.
 *
 * <p>Saved and synced as text ({@link Choice#encode}): {@code ""} for automatic, {@code "aucune"}, or the style's id.
 */
public final class HorseArmorStyle {
	private HorseArmorStyle() {
	}

	/** The word of the command for the caravan's own barding. */
	public static final String AUTO = "auto";
	/** The word of the command for a bare horse. */
	public static final String NONE = "aucune";

	/** A choice: automatic, none, or a style (one of the ten caravans' bardings). */
	public record Choice(CaravanType style, boolean none) {
		/** Each caravan's horse wears its own barding (the default). */
		public static final Choice AUTO = new Choice(null, false);
		/** No armour on the horse. */
		public static final Choice NONE = new Choice(null, true);

		public Choice {
			if (none) {
				style = null;
			}
		}

		/** A style chosen (never null: the style's own choice). */
		public static Choice of(CaravanType style) {
			return style == null ? AUTO : new Choice(style, false);
		}

		public boolean isAuto() {
			return style == null && !none;
		}

		/** The barding drawn on a caravan of this type's horse: the style chosen, the caravan's own, or null (none). */
		public CaravanType armorFor(CaravanType caravan) {
			if (none) {
				return null;
			}
			return style != null ? style : caravan;
		}

		/** {@code ""} (automatic), {@code "aucune"}, or the style's id. */
		public String encode() {
			return none ? HorseArmorStyle.NONE : style == null ? "" : style.id();
		}

		/** The choice of a saved or synced text; automatic when empty or unreadable. */
		public static Choice decode(String s) {
			Choice c = parse(s);
			return c == null ? AUTO : c;
		}
	}

	/**
	 * The choice a player typed: {@code auto} (or {@code automatique}, {@code defaut}, {@code ""}), {@code aucune} (or
	 * {@code aucun}, {@code rien}, {@code nue}, {@code none}), a style's id or its French or English name (case, accents,
	 * hyphens and spaces ignored: {@code chasseur-de-dragons}, {@code Barde royale}...); null when it is none of them.
	 */
	public static Choice parse(String s) {
		String full = HorseCoat.key(s), k = full;
		if (k.startsWith("barde_")) {
			k = k.substring("barde_".length());
		}
		for (String article : new String[] {"du_", "de_l'", "de_la_", "des_", "de_"}) {
			if (k.startsWith(article)) {
				k = k.substring(article.length());
				break;
			}
		}
		switch (k) {
			case "", "auto", "automatique", "defaut", "default", "caravane" -> {
				return Choice.AUTO;
			}
			case "aucune", "aucun", "rien", "nue", "nu", "none", "sans" -> {
				return Choice.NONE;
			}
			default -> {
			}
		}
		CaravanType t = CaravanType.byId(k);
		if (t != null) {
			return Choice.of(t);
		}
		for (CaravanType c : CaravanType.ALL) {
			if (full.equals(HorseCoat.key(styleFr(c))) || full.equals(HorseCoat.key(styleEn(c))) || k.equals(HorseCoat.key(shortFr(c)))
					|| k.equals(HorseCoat.key(c.id().replace("_", "_de_")))) {
				return Choice.of(c);
			}
		}
		return null;
	}

	/** The words the command offers: {@code auto}, {@code aucune}, then the ten styles' ids. */
	public static List<String> words() {
		List<String> out = new ArrayList<>();
		out.add(AUTO);
		out.add(NONE);
		for (CaravanType t : CaravanType.ALL) {
			out.add(t.id());
		}
		return out;
	}

	/** "Barde royale", "Barde du guerrier"... (the language files have the same as {@code medievalships.caravane.armure.nom.<id>}). */
	public static String styleFr(CaravanType t) {
		return switch (t) {
			case ROYALE -> "Barde royale";
			case GUERRIER -> "Barde du guerrier";
			case DRUIDE -> "Barde du druide";
			case ARCANIQUE -> "Barde arcanique";
			case INGENIEUR -> "Barde de l'ingénieur";
			case INDUSTRIELLE -> "Barde industrielle";
			case RUINES -> "Barde des ruines";
			case CORSAIRE -> "Barde du corsaire";
			case ARCHIMAGE -> "Barde de l'archimage";
			case CHASSEUR_DRAGONS -> "Barde du chasseur de dragons";
		};
	}

	/** "Royal barding", "Warrior's barding"... */
	public static String styleEn(CaravanType t) {
		return switch (t) {
			case ROYALE -> "Royal barding";
			case GUERRIER -> "Warrior's barding";
			case DRUIDE -> "Druid's barding";
			case ARCANIQUE -> "Arcane barding";
			case INGENIEUR -> "Engineer's barding";
			case INDUSTRIELLE -> "Industrial barding";
			case RUINES -> "Ruins barding";
			case CORSAIRE -> "Corsair's barding";
			case ARCHIMAGE -> "Archmage's barding";
			case CHASSEUR_DRAGONS -> "Dragon Hunter's barding";
		};
	}

	/** The style's name without "Barde" ("royale", "du guerrier" -> "guerrier"...). */
	static String shortFr(CaravanType t) {
		String s = styleFr(t).substring("Barde ".length()).toLowerCase(Locale.ROOT);
		for (String p : new String[] {"du ", "de l'", "des "}) {
			if (s.startsWith(p)) {
				return s.substring(p.length());
			}
		}
		return s;
	}

	/** "Barde royale", "aucune armure", "celle de chaque caravane" in French (the fallback of the language key). */
	public static String describeFr(Choice c) {
		Choice choice = c == null ? Choice.AUTO : c;
		if (choice.none()) {
			return "aucune armure";
		}
		return choice.style() == null ? "celle de chaque caravane" : styleFr(choice.style());
	}

	/** The language key of a choice's name ({@code medievalships.caravane.armure.nom.<auto|aucune|id>}). */
	public static String nameKey(Choice c) {
		Choice choice = c == null ? Choice.AUTO : c;
		return "medievalships.caravane.armure.nom." + (choice.none() ? NONE : choice.style() == null ? AUTO : choice.style().id());
	}
}
