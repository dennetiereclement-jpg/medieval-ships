package fr.medievalships.core.monture;

import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumMap;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * 1.51.0 (équipe Z) : la « voix » de chaque monture pour chaque événement du principe « Zelda » (l'appel, l'élan, le refus,
 * la caresse, le repas, la peur, le repos...) : des couches de sons (événement, volume, hauteur, délai en ticks), jouées par
 * chaque client ({@code MontureVieClient}, réglages {@code montures.sons} et {@code volume}). Que des événements vanilla ou
 * ceux du mod (synthèse maison) : jamais de fichier d'un autre mod. Java pur (la table est vérifiée par JUnit, et sous
 * Gradle contre les sons du jeu).
 *
 * <p>L'ordre : le son nommé par la fiche ({@code "sons": {"appel": "..."}}, une clé par événement : un mod tiers donne ainsi
 * leurs voix à ses montures), puis la table des vingt montures (une bête d'attelage parle pour son véhicule), puis une voix
 * par défaut selon la sorte (le cri et le souffle de la fiche pour un animal ; la vapeur, le moteur ou le vent pour un
 * véhicule). Aux voix des animaux s'ajoute une couche mécanique (vapeur, engrenages) pour les réactions vives.
 */
public final class MontureVoix {
	/** Les événements qui ont une voix ; {@link #cle} est la clé de la fiche ({@code sons}). */
	public enum Evenement {
		APPEL("appel"), ARRIVEE("arrivee"), EPERON("eperon"), REFUS("refus"), FLATTE("flatte"), MANGE("mange"), PEUR("peur"), EBROUE("ebroue"),
		DEPART("depart"), SALUT("salut"), REPOS("repos"), INVOQUE("invoque"), RENVOI("renvoi");

		public final String cle;

		Evenement(String cle) {
			this.cle = cle;
		}

		/** L'événement que fait entendre un signal (null : aucun). */
		public static Evenement of(MontureSignal s) {
			if (s == null) {
				return null;
			}
			return switch (s) {
				case INVOQUE, REJOINT -> INVOQUE;
				case APPEL, SUIS_MOI -> APPEL;
				case ARRIVEE, DESTINATION -> ARRIVEE;
				case EPERON -> EPERON;
				case REFUS, BLOQUE -> REFUS;
				case FLATTE, CALME, NOMME, COEUR -> FLATTE;
				case MANGE -> MANGE;
				case PEUR, ECART -> PEUR;
				case SALUT -> SALUT;
				case DEPART, ACCELERE -> DEPART;
				case ARRET -> EBROUE;
				default -> null;
			};
		}
	}

	/** Une couche : l'événement sonore, son volume (0..2), sa hauteur (0,5..2) et son délai (ticks). */
	public record Couche(String son, float volume, float hauteur, int delai) {
	}

	private static final Map<String, Map<Evenement, List<Couche>>> TABLE = new HashMap<>();

	// les sons du mod (sounds.json) et quelques vanilla, nommés une fois
	static final String VAPEUR = "medievalships:vehicle.steam.hiss", ECHAPPEMENT = "medievalships:vehicle.steam.exhaust",
			SIFFLET = "medievalships:vehicle.steam.whistle", CLANK = "medievalships:vehicle.steam.clank", GROAN = "medievalships:vehicle.metal.pressure_groan",
			CREAK = "medievalships:vehicle.metal.creak", RENES = "medievalships:vehicle.driver.rein_snap", GRELOTS = "medievalships:vehicle.caravan.grelots",
			HARNAIS = "medievalships:vehicle.caravan.harness_jingle", HENNISSEMENT = "medievalships:vehicle.caravan.horse_neigh",
			EBROUEMENT = "medievalships:vehicle.caravan.horse_snort", RAFALE = "medievalships:vehicle.air.wind_gust",
			VOILE = "medievalships:vehicle.sail.flap_strong", VOILE_LEGERE = "medievalships:vehicle.sail.flap_light", BOIS = "medievalships:vehicle.wood.creak_small",
			MAT = "medievalships:vehicle.wood.mast_creak", CORDE = "medievalships:vehicle.rope.tension", VITESSE = "medievalships:vehicle.steam.shift",
			PISTON_OUT = "minecraft:block.piston.extend", PISTON_IN = "minecraft:block.piston.contract", MANGER = "minecraft:entity.generic.eat",
			FOYER = "minecraft:block.furnace.fire_crackle", PSCHH = "minecraft:block.fire.extinguish", REPARE = "minecraft:entity.iron_golem.repair",
			CLOCHE = "minecraft:block.bell.use", PETARADE = "minecraft:entity.firework_rocket.blast";

	static {
		// ---- les animaux (cris vanilla par espèce ; le cheval a aussi les hennissements et ébrouements de synthèse du mod)
		animal("cheval_mecanique", "minecraft:entity.horse.ambient", "minecraft:entity.horse.angry", "minecraft:entity.horse.breathe", "minecraft:entity.horse.eat");
		put("cheval_mecanique", Evenement.FLATTE, c(HENNISSEMENT, 0.4f, 1.25f, 8));
		put("cheval_mecanique", Evenement.EBROUE, c(EBROUEMENT, 0.7f, 1.0f, 0));
		put("cheval_mecanique", Evenement.EPERON, c("minecraft:entity.horse.gallop", 0.8f, 1.0f, 0), c("minecraft:entity.horse.breathe", 0.6f, 1.1f, 6));
		put("cheval_mecanique", Evenement.SALUT, c(HENNISSEMENT, 0.8f, 1.05f, 0));
		put("cheval_mecanique", Evenement.PEUR, c("minecraft:entity.horse.angry", 0.8f, 1.2f, 0), c(EBROUEMENT, 0.6f, 0.9f, 10));

		animal("sanglier_mecanique", "minecraft:entity.hoglin.ambient", "minecraft:entity.hoglin.retreat", "minecraft:entity.sniffer.sniffing", MANGER);
		put("sanglier_mecanique", Evenement.EPERON, c("minecraft:entity.hoglin.angry", 0.8f, 1.1f, 0));
		put("sanglier_mecanique", Evenement.PEUR, c("minecraft:entity.hoglin.angry", 0.8f, 1.3f, 0));

		animal("loup_vapeur", "minecraft:entity.wolf.ambient", "minecraft:entity.wolf.whine", "minecraft:entity.wolf.pant", MANGER);
		put("loup_vapeur", Evenement.EBROUE, c("minecraft:entity.wolf.shake", 0.7f, 1.0f, 0));
		put("loup_vapeur", Evenement.FLATTE, c("minecraft:entity.wolf.pant", 0.6f, 1.15f, 0), c("minecraft:entity.wolf.whine", 0.3f, 1.4f, 14));
		put("loup_vapeur", Evenement.PEUR, c("minecraft:entity.wolf.growl", 0.9f, 1.0f, 0));
		put("loup_vapeur", Evenement.EPERON, c("minecraft:entity.wolf.ambient", 0.8f, 1.15f, 0), c(VAPEUR, 0.5f, 1.3f, 2));
		put("loup_vapeur", Evenement.SALUT, c("minecraft:entity.wolf.whine", 0.7f, 1.3f, 0), c("minecraft:entity.wolf.ambient", 0.6f, 1.2f, 12));

		animal("ours_mecanique", "minecraft:entity.polar_bear.ambient", "minecraft:entity.polar_bear.hurt", "minecraft:entity.sniffer.sniffing", MANGER);
		put("ours_mecanique", Evenement.FLATTE, c("minecraft:entity.polar_bear.ambient_baby", 0.7f, 0.8f, 0));
		put("ours_mecanique", Evenement.EPERON, c("minecraft:entity.polar_bear.warning", 0.8f, 1.0f, 0));
		put("ours_mecanique", Evenement.PEUR, c("minecraft:entity.polar_bear.warning", 0.9f, 1.15f, 0));

		animal("raptor_mecanique", "minecraft:entity.ravager.ambient", "minecraft:entity.ravager.stunned", "minecraft:entity.sniffer.sniffing", MANGER);
		put("raptor_mecanique", Evenement.APPEL, c("minecraft:entity.ravager.ambient", 0.8f, 1.45f, 0));
		put("raptor_mecanique", Evenement.EPERON, c("minecraft:entity.ravager.roar", 0.55f, 1.5f, 0));
		put("raptor_mecanique", Evenement.FLATTE, c("minecraft:entity.sniffer.happy", 0.6f, 1.3f, 0));
		put("raptor_mecanique", Evenement.PEUR, c("minecraft:entity.ravager.hurt", 0.8f, 1.4f, 0));

		animal("smilodon_vapeur", "minecraft:entity.cat.purreow", "minecraft:entity.cat.hiss", "minecraft:entity.cat.purr", "minecraft:entity.cat.eat");
		put("smilodon_vapeur", Evenement.FLATTE, c("minecraft:entity.cat.purr", 0.9f, 0.8f, 0));
		put("smilodon_vapeur", Evenement.EPERON, c("minecraft:entity.cat.hiss", 0.7f, 0.7f, 0), c(VAPEUR, 0.5f, 1.2f, 2));
		put("smilodon_vapeur", Evenement.PEUR, c("minecraft:entity.cat.hiss", 0.9f, 0.85f, 0));
		put("smilodon_vapeur", Evenement.EBROUE, c(VAPEUR, 0.45f, 1.4f, 0));

		animal("coureur_vapeur", "minecraft:entity.parrot.ambient", "minecraft:entity.chicken.hurt", "minecraft:entity.chicken.ambient", "minecraft:entity.parrot.eat");
		put("coureur_vapeur", Evenement.EPERON, c("minecraft:entity.parrot.fly", 0.8f, 0.9f, 0), c("minecraft:entity.chicken.ambient", 0.6f, 0.8f, 4));
		put("coureur_vapeur", Evenement.PEUR, c("minecraft:entity.parrot.fly", 0.9f, 1.1f, 0), c("minecraft:entity.chicken.hurt", 0.7f, 0.9f, 3));
		put("coureur_vapeur", Evenement.EBROUE, c("minecraft:entity.parrot.fly", 0.5f, 1.2f, 0));

		animal("triceratops_mecanique", "minecraft:entity.ravager.ambient", "minecraft:entity.ravager.stunned", "minecraft:entity.sniffer.sniffing",
				"minecraft:entity.sniffer.eat");
		put("triceratops_mecanique", Evenement.APPEL, c("minecraft:entity.ravager.ambient", 0.9f, 0.8f, 0));
		put("triceratops_mecanique", Evenement.EPERON, c("minecraft:entity.ravager.roar", 0.7f, 0.9f, 0));
		put("triceratops_mecanique", Evenement.PEUR, c("minecraft:entity.ravager.roar", 0.8f, 1.15f, 0));

		animal("chameau_vapeur", "minecraft:entity.camel.ambient", "minecraft:entity.camel.hurt", "minecraft:entity.camel.ambient", "minecraft:entity.camel.eat");
		put("chameau_vapeur", Evenement.EPERON, c("minecraft:entity.camel.dash", 0.8f, 1.0f, 0));
		put("chameau_vapeur", Evenement.EBROUE, c("minecraft:entity.camel.ambient", 0.5f, 0.8f, 0));
		put("chameau_vapeur", Evenement.PEUR, c("minecraft:entity.camel.hurt", 0.8f, 1.2f, 0));

		animal("tortue_mecanique", "minecraft:entity.turtle.ambient_land", "minecraft:entity.turtle.hurt", "minecraft:entity.turtle.shamble_baby", MANGER);
		put("tortue_mecanique", Evenement.EPERON, c("minecraft:entity.turtle.shamble", 0.9f, 1.0f, 0), c(VAPEUR, 0.5f, 1.1f, 2));
		put("tortue_mecanique", Evenement.EBROUE, c(VAPEUR, 0.4f, 1.3f, 0));

		// ---- les véhicules autonomes : la vapeur (sifflet, jet), le moteur (trompe aiguë, pétarade), le vent (cloche, rafale)
		put("locomobile", Evenement.APPEL, c(SIFFLET, 0.9f, 1.0f, 0));
		put("locomobile", Evenement.ARRIVEE, c(SIFFLET, 0.6f, 1.2f, 0), c(VAPEUR, 0.5f, 1.0f, 8));
		put("locomobile", Evenement.EPERON, c(SIFFLET, 0.8f, 0.9f, 0), c(ECHAPPEMENT, 0.9f, 1.0f, 2));
		put("locomobile", Evenement.REFUS, c(GROAN, 0.7f, 1.0f, 0), c(VAPEUR, 0.4f, 0.7f, 6));
		put("locomobile", Evenement.DEPART, c(ECHAPPEMENT, 0.8f, 0.9f, 0), c(VAPEUR, 0.6f, 1.1f, 4));
		put("locomobile", Evenement.EBROUE, c(VAPEUR, 0.6f, 0.9f, 0));
		put("locomobile", Evenement.REPOS, c(VAPEUR, 0.25f, 1.3f, 0));
		put("locomobile", Evenement.MANGE, c(FOYER, 0.9f, 1.0f, 0), c(CLANK, 0.5f, 1.0f, 10));

		put("moto_vapeur", Evenement.APPEL, c(SIFFLET, 0.8f, 1.55f, 0), c(SIFFLET, 0.7f, 1.55f, 7));
		put("moto_vapeur", Evenement.ARRIVEE, c(SIFFLET, 0.6f, 1.6f, 0));
		put("moto_vapeur", Evenement.EPERON, c(ECHAPPEMENT, 1.0f, 1.2f, 0), c(PETARADE, 0.35f, 0.6f, 3), c(PETARADE, 0.25f, 0.7f, 9));
		put("moto_vapeur", Evenement.REFUS, c(VITESSE, 0.7f, 0.8f, 0), c(ECHAPPEMENT, 0.4f, 0.6f, 5));
		put("moto_vapeur", Evenement.DEPART, c(ECHAPPEMENT, 0.8f, 1.1f, 0));
		put("moto_vapeur", Evenement.EBROUE, c(ECHAPPEMENT, 0.4f, 0.8f, 0));
		put("moto_vapeur", Evenement.REPOS, c(ECHAPPEMENT, 0.2f, 0.7f, 0));
		put("moto_vapeur", Evenement.MANGE, c(FOYER, 0.8f, 1.1f, 0));

		put("chariot_voile", Evenement.APPEL, c(CLOCHE, 0.45f, 1.6f, 0), c(VOILE, 0.6f, 1.0f, 6));
		put("chariot_voile", Evenement.ARRIVEE, c(CLOCHE, 0.35f, 1.8f, 0));
		put("chariot_voile", Evenement.EPERON, c(RAFALE, 0.9f, 1.0f, 0), c(VOILE, 0.8f, 0.9f, 4));
		put("chariot_voile", Evenement.REFUS, c(BOIS, 0.7f, 1.0f, 0), c(CORDE, 0.5f, 0.9f, 4));
		put("chariot_voile", Evenement.DEPART, c(VOILE_LEGERE, 0.7f, 1.0f, 0));
		put("chariot_voile", Evenement.EBROUE, c(VOILE_LEGERE, 0.5f, 1.0f, 0));
		put("chariot_voile", Evenement.REPOS, c(MAT, 0.3f, 1.0f, 0));
	}

	private MontureVoix() {
	}

	private static Couche c(String son, float volume, float hauteur, int delai) {
		return new Couche(son, volume, hauteur, delai);
	}

	private static void put(String id, Evenement e, Couche... couches) {
		TABLE.computeIfAbsent(id, k -> new EnumMap<>(Evenement.class)).put(e, List.of(couches));
	}

	/** La voix d'un animal à partir de quatre sons : son cri, son cri fâché, son souffle, son repas. */
	private static void animal(String id, String cri, String fache, String souffle, String repas) {
		put(id, Evenement.APPEL, c(cri, 0.9f, 1.0f, 0));
		put(id, Evenement.ARRIVEE, c(cri, 0.6f, 1.1f, 0), c(souffle, 0.5f, 1.0f, 14));
		put(id, Evenement.EPERON, c(souffle, 0.8f, 1.1f, 0));
		put(id, Evenement.REFUS, c(fache, 0.8f, 1.0f, 0), c(souffle, 0.6f, 0.85f, 12));
		put(id, Evenement.FLATTE, c(cri, 0.4f, 1.25f, 8));
		put(id, Evenement.MANGE, c(repas, 0.8f, 1.0f, 0), c(repas, 0.7f, 0.95f, 16), c(repas, 0.6f, 1.05f, 32));
		put(id, Evenement.PEUR, c(fache, 0.8f, 1.2f, 0));
		put(id, Evenement.EBROUE, c(souffle, 0.6f, 0.9f, 0));
		put(id, Evenement.DEPART, c(souffle, 0.5f, 1.0f, 0));
		put(id, Evenement.SALUT, c(cri, 0.8f, 1.05f, 0));
		put(id, Evenement.REPOS, c(souffle, 0.3f, 1.0f, 0));
	}

	/** Les montures qui ont une voix dans la table : les dix animaux et les trois autonomes (un attelé parle par ses bêtes). */
	public static List<String> ids() {
		List<String> l = new ArrayList<>(TABLE.keySet());
		Collections.sort(l);
		return l;
	}

	/** Tous les sons de la table (le test qui les cherche dans le jeu). */
	public static List<String> allSounds() {
		List<String> out = new ArrayList<>();
		for (Map<Evenement, List<Couche>> m : TABLE.values()) {
			for (List<Couche> l : m.values()) {
				for (Couche c : l) {
					if (!out.contains(c.son())) {
						out.add(c.son());
					}
				}
			}
		}
		for (String s : new String[] {VAPEUR, ECHAPPEMENT, SIFFLET, CLANK, GROAN, CREAK, RENES, GRELOTS, HARNAIS, RAFALE, VOILE, BOIS, PISTON_OUT, PISTON_IN,
				MANGER, FOYER, PSCHH, REPARE, CLOCHE, PETARADE, VOILE_LEGERE, CORDE, VITESSE, MAT}) {
			if (!out.contains(s)) {
				out.add(s);
			}
		}
		Collections.sort(out);
		return out;
	}

	/**
	 * La voix d'une monture pour un événement : les couches à jouer (jamais null, parfois vide).
	 *
	 * @param f      la fiche de la monture
	 * @param animal la fiche de sa bête d'attelage (null : aucune)
	 */
	public static List<Couche> voix(MontureFiche f, MontureFiche animal, Evenement e) {
		List<Couche> out = new ArrayList<>(4);
		if (f == null || e == null) {
			return out;
		}
		boolean beast = f.sorte() == MontureFiche.Sorte.ATTELE && animal != null;
		// 1. le son nommé par la fiche (la monture, puis sa bête d'attelage)
		String own = f.son(e.cle);
		if (own == null && beast && speaksForVehicle(e)) {
			own = animal.son(e.cle);
		}
		if (own != null) {
			out.add(c(own, 0.85f, 1.0f, 0));
			return out;
		}
		// 2. la table ; un attelé : la voix de ses bêtes, et le véhicule (rênes, harnais, bois)
		if (beast) {
			if (speaksForVehicle(e)) {
				out.addAll(of(animal, e));
			}
			switch (e) {
				case EPERON -> {
					out.add(0, c(RENES, 0.9f, 1.0f, 0));
					out.addAll(of(animal, Evenement.EPERON));
				}
				case DEPART -> {
					out.add(c(RENES, 0.7f, 1.05f, 0));
					out.add(c(f.son("souffle") != null ? f.son("souffle") : HARNAIS, 0.6f, 1.0f, 3));
				}
				case INVOQUE, RENVOI -> {
					out.add(c(HARNAIS, 0.6f, 1.0f, 0));
					out.addAll(of(animal, e));
				}
				case REPOS -> out.add(c(f.son("cri") != null ? f.son("cri") : BOIS, 0.22f, 1.0f, 30));
				default -> {
				}
			}
			return out;
		}
		out.addAll(of(f, e));
		return out;
	}

	/** Les événements où un attelé parle par la voix de ses bêtes. */
	static boolean speaksForVehicle(Evenement e) {
		return switch (e) {
			case APPEL, ARRIVEE, REFUS, FLATTE, MANGE, PEUR, EBROUE, SALUT, REPOS -> true;
			default -> false;
		};
	}

	/** La voix d'une fiche seule (animal ou véhicule autonome) : la table, sinon la voix par défaut, plus la couche mécanique. */
	static List<Couche> of(MontureFiche f, Evenement e) {
		List<Couche> out = new ArrayList<>(4);
		Map<Evenement, List<Couche>> t = TABLE.get(f.id().toLowerCase(Locale.ROOT));
		List<Couche> l = t == null ? null : t.get(e);
		if (l != null) {
			out.addAll(l);
		} else if (e == Evenement.INVOQUE) {
			out.addAll(of(f, Evenement.APPEL));
		} else if (e == Evenement.RENVOI) {
			out.addAll(of(f, Evenement.EBROUE));
		} else {
			out.addAll(fallback(f, e));
		}
		out.addAll(meca(f, e));
		return out;
	}

	/** La voix par défaut d'une fiche inconnue de la table (un mod tiers) : son cri, son souffle ; vapeur, moteur ou vent. */
	static List<Couche> fallback(MontureFiche f, Evenement e) {
		List<Couche> out = new ArrayList<>(2);
		if (f.sorte() == MontureFiche.Sorte.ANIMAL) {
			String cri = f.son("cri"), souffle = f.son("souffle") != null ? f.son("souffle") : cri;
			switch (e) {
				case APPEL, SALUT -> add(out, cri, 0.85f, 1.0f, 0);
				case ARRIVEE -> add(out, cri, 0.6f, 1.1f, 0);
				case FLATTE -> add(out, cri, 0.4f, 1.25f, 6);
				case REFUS -> add(out, cri, 0.8f, 0.8f, 0);
				case PEUR -> add(out, cri, 0.8f, 1.25f, 0);
				case MANGE -> {
					add(out, MANGER, 0.8f, 1.0f, 0);
					add(out, MANGER, 0.6f, 1.05f, 16);
				}
				case EPERON, EBROUE, DEPART -> add(out, souffle, 0.6f, 1.0f, 0);
				case REPOS -> add(out, souffle, 0.3f, 1.0f, 0);
				default -> {
				}
			}
			return out;
		}
		MontureFiche.Propulsion p = f.propulsion();
		String cri = f.son("cri"), souffle = f.son("souffle");
		switch (e) {
			case APPEL, ARRIVEE, SALUT -> add(out, cri != null ? cri : p == MontureFiche.Propulsion.VENT ? CLOCHE : SIFFLET, e == Evenement.APPEL ? 0.8f : 0.55f,
					p == MontureFiche.Propulsion.MOTEUR ? 1.5f : 1.1f, 0);
			case EPERON -> add(out, p == MontureFiche.Propulsion.VENT ? RAFALE : p == MontureFiche.Propulsion.AUCUNE ? RENES : ECHAPPEMENT, 0.9f, 1.0f, 0);
			case REFUS -> add(out, p == MontureFiche.Propulsion.VENT || p == MontureFiche.Propulsion.AUCUNE ? BOIS : GROAN, 0.7f, 1.0f, 0);
			case DEPART, EBROUE -> add(out, souffle != null ? souffle : p == MontureFiche.Propulsion.VENT ? VOILE_LEGERE : VAPEUR, 0.6f, 1.0f, 0);
			case REPOS -> add(out, souffle != null ? souffle : BOIS, 0.22f, 1.0f, 0);
			case MANGE -> add(out, FOYER, 0.8f, 1.0f, 0);
			default -> {
			}
		}
		return out;
	}

	private static void add(List<Couche> out, String son, float v, float h, int d) {
		if (son != null) {
			out.add(c(son, v, h, d));
		}
	}

	/**
	 * La couche mécanique d'un animal pour ses réactions vives (élan, peur, départ, apparition, disparition) : un jet de
	 * vapeur pour une bête à vapeur (fumée {@code vapeur}), des pistons et engrenages pour une bête mécanique ; un repas de
	 * métal fait le bruit d'une réparation.
	 */
	public static List<Couche> meca(MontureFiche f, Evenement e) {
		if (f.sorte() != MontureFiche.Sorte.ANIMAL) {
			return List.of();
		}
		boolean steam = f.fumee() != null && f.fumee().startsWith("vap");
		return switch (e) {
			case EPERON -> List.of(c(steam ? VAPEUR : PISTON_OUT, 0.45f, steam ? 1.25f : 1.3f, 1));
			case PEUR, REFUS -> List.of(c(steam ? VAPEUR : CLANK, 0.35f, 1.1f, 2));
			case DEPART -> List.of(c(steam ? VAPEUR : PISTON_IN, 0.3f, 1.2f, 0));
			case INVOQUE -> List.of(c(steam ? VAPEUR : PISTON_OUT, 0.5f, 0.9f, 0), c(CLANK, 0.4f, 1.0f, 6));
			case RENVOI -> List.of(c(steam ? PSCHH : PISTON_IN, 0.5f, 1.0f, 0));
			case MANGE -> steam ? List.of() : List.of(c(REPARE, 0.35f, 1.3f, 20));
			default -> List.of();
		};
	}
}
