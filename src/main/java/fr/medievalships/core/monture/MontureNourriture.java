package fr.medievalships.core.monture;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * 1.51.0 (équipe Z) : ce que mangent les montures (un clic droit à pied sur la monture, l'aliment en main), et ce qu'un
 * repas rend : des crans d'élan, un cran doré (dépensé en premier) et du lien. Java pur (JUnit).
 *
 * <p>Le régime vient de la bête (une monture attelée mange ce que mangent ses bêtes) :
 * <ul>
 * <li><b>mécanique</b> (cheval, ours, raptor, coureur : les bêtes sans chaudière) : pépite de fer, redstone et lingot de fer
 * (un cran), bloc de redstone (tous), lingot d'or et pomme dorée (tous, plus un cran doré) ;</li>
 * <li><b>vapeur</b> (les bêtes qui fument : sanglier, loup, smilodon, tricératops, chameau, tortue) : charbon et charbon de
 * bois (un cran), bloc de charbon (tous), poudre de blaze et pomme dorée (tous, plus un cran doré) ;</li>
 * <li>et une <b>gourmandise</b> par espèce (la pomme du cheval, l'os du loup, les baies de l'ours...) : un cran, et plus de
 * lien qu'un repas ordinaire ;</li>
 * <li><b>foyer</b> : les véhicules autonomes à vapeur ou à moteur se ravitaillent au charbon (des crans, pas de lien : une
 * machine ne s'attache pas) ; le chariot à voile ne mange rien.</li>
 * </ul>
 * Une fiche inconnue (un mod tiers) prend le régime de sa fumée : vapeur si elle fume, mécanique sinon.
 */
public final class MontureNourriture {
	/** Tous les crans ({@link Repas#crans}). */
	public static final int TOUS = 99;

	public enum Regime {
		MECANIQUE, VAPEUR, FOYER, AUCUN;

		public String id() {
			return name().toLowerCase(Locale.ROOT);
		}
	}

	/**
	 * Un repas : les crans rendus ({@link #TOUS} : tous), un cran doré en plus, le lien qu'il donne (fois
	 * {@code montures.lienParRepas} ; 0 : aucun) et s'il s'agit d'une gourmandise de l'espèce.
	 */
	public record Repas(String item, int crans, boolean dore, double lien, boolean gourmandise) {
	}

	private static final Map<Regime, Map<String, Repas>> REGIMES = new HashMap<>();
	private static final Map<String, List<String>> GOURMANDISES = new LinkedHashMap<>();

	static {
		Map<String, Repas> meca = new LinkedHashMap<>();
		repas(meca, "minecraft:iron_nugget", 1, false, 0.75);
		repas(meca, "minecraft:redstone", 1, false, 0.75);
		repas(meca, "minecraft:iron_ingot", 1, false, 1.0);
		repas(meca, "minecraft:redstone_block", TOUS, false, 1.5);
		repas(meca, "minecraft:gold_ingot", TOUS, true, 2.0);
		repas(meca, "minecraft:golden_apple", TOUS, true, 3.0);
		REGIMES.put(Regime.MECANIQUE, meca);
		Map<String, Repas> vapeur = new LinkedHashMap<>();
		repas(vapeur, "minecraft:coal", 1, false, 1.0);
		repas(vapeur, "minecraft:charcoal", 1, false, 1.0);
		repas(vapeur, "minecraft:coal_block", TOUS, false, 1.5);
		repas(vapeur, "minecraft:blaze_powder", TOUS, true, 2.0);
		repas(vapeur, "minecraft:golden_apple", TOUS, true, 3.0);
		REGIMES.put(Regime.VAPEUR, vapeur);
		Map<String, Repas> foyer = new LinkedHashMap<>();
		repas(foyer, "minecraft:coal", 1, false, 0);
		repas(foyer, "minecraft:charcoal", 1, false, 0);
		repas(foyer, "minecraft:coal_block", TOUS, false, 0);
		repas(foyer, "minecraft:blaze_rod", TOUS, true, 0);
		REGIMES.put(Regime.FOYER, foyer);
		REGIMES.put(Regime.AUCUN, Map.of());

		GOURMANDISES.put("cheval_mecanique", List.of("minecraft:apple", "minecraft:carrot", "minecraft:sugar", "minecraft:golden_carrot"));
		GOURMANDISES.put("sanglier_mecanique", List.of("minecraft:carrot", "minecraft:beetroot", "minecraft:crimson_fungus"));
		GOURMANDISES.put("loup_vapeur", List.of("minecraft:bone", "minecraft:beef", "minecraft:porkchop", "minecraft:mutton", "minecraft:chicken"));
		GOURMANDISES.put("ours_mecanique", List.of("minecraft:sweet_berries", "minecraft:glow_berries", "minecraft:salmon", "minecraft:cod"));
		GOURMANDISES.put("raptor_mecanique", List.of("minecraft:beef", "minecraft:porkchop", "minecraft:mutton", "minecraft:chicken"));
		GOURMANDISES.put("smilodon_vapeur", List.of("minecraft:cod", "minecraft:salmon", "minecraft:beef", "minecraft:mutton"));
		GOURMANDISES.put("coureur_vapeur", List.of("minecraft:wheat_seeds", "minecraft:melon_seeds", "minecraft:pumpkin_seeds", "minecraft:beetroot_seeds"));
		GOURMANDISES.put("triceratops_mecanique", List.of("minecraft:wheat", "minecraft:hay_block", "minecraft:fern"));
		GOURMANDISES.put("chameau_vapeur", List.of("minecraft:cactus", "minecraft:wheat", "minecraft:hay_block"));
		GOURMANDISES.put("tortue_mecanique", List.of("minecraft:seagrass", "minecraft:kelp"));
	}

	private MontureNourriture() {
	}

	private static void repas(Map<String, Repas> m, String item, int crans, boolean dore, double lien) {
		m.put(item, new Repas(item, crans, dore, lien, false));
	}

	/** La bête qui mange pour une monture : elle-même (animal), sa bête d'attelage (attelé), ou null (autonome). */
	public static MontureFiche bete(MontureFiche f, MontureFiche animal) {
		if (f == null) {
			return null;
		}
		return switch (f.sorte()) {
			case ANIMAL -> f;
			case ATTELE -> animal;
			case AUTONOME -> null;
		};
	}

	/** Le régime d'une monture (une attelée : celui de ses bêtes ; sans bête connue : mécanique). */
	public static Regime regime(MontureFiche f, MontureFiche animal) {
		if (f == null) {
			return Regime.AUCUN;
		}
		if (f.sorte() == MontureFiche.Sorte.AUTONOME) {
			return f.propulsion() == MontureFiche.Propulsion.VAPEUR || f.propulsion() == MontureFiche.Propulsion.MOTEUR ? Regime.FOYER : Regime.AUCUN;
		}
		MontureFiche b = bete(f, animal);
		return b != null && b.fumee() != null && b.fumee().toLowerCase(Locale.ROOT).startsWith("vap") ? Regime.VAPEUR : Regime.MECANIQUE;
	}

	/** Le repas d'un objet ({@code "minecraft:coal"}) pour une monture, ou null : elle ne le mange pas. */
	public static Repas repas(MontureFiche f, MontureFiche animal, String itemId) {
		if (itemId == null || f == null) {
			return null;
		}
		String id = itemId.contains(":") ? itemId : "minecraft:" + itemId;
		MontureFiche b = bete(f, animal);
		if (b != null) {
			List<String> g = GOURMANDISES.get(b.id().toLowerCase(Locale.ROOT));
			if (g != null && g.contains(id)) {
				boolean hay = id.equals("minecraft:hay_block");
				boolean gold = id.equals("minecraft:golden_carrot");
				return new Repas(id, hay || gold ? TOUS : 1, gold, gold ? 2.5 : hay ? 1.75 : 1.25, true);
			}
		}
		return REGIMES.get(regime(f, animal)).get(id);
	}

	/** Une monture qui mange (et se lie) : un animal ou une attelée ; les autonomes se ravitaillent seulement. */
	public static boolean seLie(MontureFiche f) {
		return f != null && f.sorte() != MontureFiche.Sorte.AUTONOME;
	}

	/** Les aliments d'un régime, dans l'ordre (la doc, le journal, les tests). */
	public static List<String> aliments(Regime r) {
		return new ArrayList<>(REGIMES.get(r).keySet());
	}

	/** Les gourmandises d'une espèce (vide : aucune). */
	public static List<String> gourmandises(String id) {
		List<String> g = GOURMANDISES.get(id == null ? "" : id.toLowerCase(Locale.ROOT));
		return g == null ? List.of() : g;
	}

	/** Les espèces qui ont des gourmandises. */
	public static List<String> especes() {
		return new ArrayList<>(GOURMANDISES.keySet());
	}

	/** Un aliment donné à une réserve d'élan : les crans rendus (le cran doré compris). */
	public static int nourrir(fr.medievalships.core.caravan.CaravanSpurs spurs, Repas r) {
		int before = spurs.available() + spurs.bonus();
		if (r.crans() >= TOUS) {
			spurs.refillAll();
		} else {
			spurs.refill(r.crans());
		}
		if (r.dore() && spurs.max() > 0) {
			spurs.addBonus();
		}
		return spurs.available() + spurs.bonus() - before;
	}
}
