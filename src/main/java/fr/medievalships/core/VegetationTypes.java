package fr.medievalships.core;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

/**
 * The necromantic vegetation (1.37.0): ten plant models in the four variants of the necromantic decorations, i.e.
 * forty plants {@code medievalships:<model>_<variant>} ({@code herbe_courte_sang}, {@code ronces_corrompues_spectral}...),
 * and one soil per variant ({@code terre_sanguine}, {@code terre_impie}, {@code terre_necrotique}, {@code terre_spectrale}).
 * Pure data (no Minecraft): the ids, the French and English names, the form of each model (crossed planes on one block,
 * crossed planes on two blocks, a flat plate on the ground), its outline, whether it is replaceable like vanilla grass,
 * whether it needs shears (or Silk Touch) to drop itself, and whether it may emit the variant's rare particles.
 *
 * <p>The blocks are registered by {@code fr.medievalships.vegetation.Vegetation}; nothing generates them in the world: they
 * exist only where a player, an admin or a building tool (Axiom, WorldEdit) puts them.
 */
public final class VegetationTypes {
	private VegetationTypes() {
	}

	/** The four variants, with their soil. */
	public enum Variant {
		SANG("sang", "sang", "Blood", "terre_sanguine", "Terre sanguine", "Sanguine Soil"),
		IMPIE("impie", "impie", "Unholy", "terre_impie", "Terre impie", "Unholy Soil"),
		NECROTIQUE("necrotique", "nécrotique", "Necrotic", "terre_necrotique", "Terre nécrotique", "Necrotic Soil"),
		SPECTRAL("spectral", "spectral", "Spectral", "terre_spectrale", "Terre spectrale", "Spectral Soil");

		private final String suffix, french, english, soilId, soilFrench, soilEnglish;

		Variant(String suffix, String french, String english, String soilId, String soilFrench, String soilEnglish) {
			this.suffix = suffix;
			this.french = french;
			this.english = english;
			this.soilId = soilId;
			this.soilFrench = soilFrench;
			this.soilEnglish = soilEnglish;
		}

		/** The id suffix ({@code <model>_<suffix>}), the same as the necromantic decorations'. */
		public String suffix() {
			return suffix;
		}

		/** The French label, as in "Herbe courte (sang)". */
		public String french() {
			return french;
		}

		/** The English label, as in "Short Grass (Blood)". */
		public String english() {
			return english;
		}

		/** The id of this variant's soil block ({@code medievalships:<soilId>}). */
		public String soilId() {
			return soilId;
		}

		public String soilFrench() {
			return soilFrench;
		}

		public String soilEnglish() {
			return soilEnglish;
		}

		/** The creative tab of this variant's decorations ({@code medievalships:necro_<suffix>}), where its plants and soil go too. */
		public String tabPath() {
			return "necro_" + suffix;
		}

		/**
		 * Drawn in the translucent layer (the spectral plants are slightly see-through, like ghosts); the three others are
		 * cut out (each texel opaque or empty), like vanilla grass.
		 */
		public boolean translucent() {
			return this == SPECTRAL;
		}

		/** The variant of an id suffix, or null. */
		public static Variant bySuffix(String suffix) {
			for (Variant v : values()) {
				if (v.suffix.equals(suffix)) {
					return v;
				}
			}
			return null;
		}
	}

	/** How a model is drawn and placed. */
	public enum Form {
		/** Two crossed planes on one block (like short grass). */
		CROSS,
		/** Two crossed planes on two blocks, a lower and an upper half (like tall grass). */
		DOUBLE,
		/** A flat plate on the ground (like leaf litter), on the grid (no random offset: neighbouring plates never overlap). */
		FLAT
	}

	/** The ten plant models. */
	public enum Model {
		HERBE_COURTE("herbe_courte", "Herbe courte", "Short Grass", Form.CROSS, 12, 6, true, false),
		HERBE_MOYENNE("herbe_moyenne", "Herbe moyenne", "Medium Grass", Form.CROSS, 12, 10, true, false),
		HERBE_HAUTE("herbe_haute", "Herbe haute", "Tall Grass", Form.DOUBLE, 12, 16, true, false),
		TOUFFE_HERBE("touffe_herbe", "Touffe d'herbe dense", "Dense Grass Tuft", Form.CROSS, 14, 9, true, true),
		FOUGERE_CORROMPUE("fougere_corrompue", "Fougère corrompue", "Corrupted Fern", Form.CROSS, 12, 12, false, false),
		PLANTE_EPINEUSE("plante_epineuse", "Petite plante épineuse", "Small Thorny Plant", Form.CROSS, 10, 11, false, true),
		BUISSON_MORT("buisson_mort", "Buisson mort contaminé", "Contaminated Dead Bush", Form.CROSS, 12, 13, false, false),
		FLEURS_NECROMANTIQUES("fleurs_necromantiques", "Petites fleurs nécromantiques", "Small Necromantic Flowers", Form.CROSS, 12, 9,
				false, true),
		RACINES_RAMPANTES("racines_rampantes", "Racines rampantes", "Creeping Roots", Form.FLAT, 16, 1, false, false),
		RONCES_CORROMPUES("ronces_corrompues", "Ronces corrompues", "Corrupted Brambles", Form.CROSS, 14, 12, false, false);

		private final String key, french, english;
		private final Form form;
		private final int width, height;
		private final boolean grass, particles;

		Model(String key, String french, String english, Form form, int width, int height, boolean grass, boolean particles) {
			this.key = key;
			this.french = french;
			this.english = english;
			this.form = form;
			this.width = width;
			this.height = height;
			this.grass = grass;
			this.particles = particles;
		}

		/** The id prefix ({@code <key>_<variant>}). */
		public String key() {
			return key;
		}

		public String french() {
			return french;
		}

		public String english() {
			return english;
		}

		public Form form() {
			return form;
		}

		/** Width of the outline (pixels, centred on the block; 16 = the whole block). */
		public int outlineWidth() {
			return width;
		}

		/** Height of the outline (pixels; for the double plant: of each half, the upper one being one pixel lower). */
		public int outlineHeight() {
			return height;
		}

		/**
		 * One of the four grasses: replaceable like vanilla grass (placing a block on it replaces it), dropped only with shears
		 * or Silk Touch (like vanilla grass); the six other models are not replaceable and always drop themselves.
		 */
		public boolean grass() {
			return grass;
		}

		public boolean replaceable() {
			return grass;
		}

		public boolean needsShears() {
			return grass;
		}

		/** May emit the variant's rare particles (the flowers, the dense tufts and the thorny plants only). */
		public boolean particles() {
			return particles;
		}

		public static Model byKey(String key) {
			for (Model m : values()) {
				if (m.key.equals(key)) {
					return m;
				}
			}
			return null;
		}
	}

	/** One of the forty plants. */
	public record Plant(Model model, Variant variant) {
		/** {@code <model>_<variant>}, the block and item path in the {@code medievalships} namespace. */
		public String id() {
			return model.key() + "_" + variant.suffix();
		}

		/** "Herbe courte (sang)". */
		public String french() {
			return model.french() + " (" + variant.french() + ")";
		}

		/** "Short Grass (Blood)". */
		public String english() {
			return model.english() + " (" + variant.english() + ")";
		}
	}

	/** The forty plants, by variant (sang, impie, nécrotique, spectral), then in the order of {@link Model}. */
	public static final List<Plant> PLANTS;

	static {
		List<Plant> all = new ArrayList<>();
		for (Variant v : Variant.values()) {
			for (Model m : Model.values()) {
				all.add(new Plant(m, v));
			}
		}
		PLANTS = Collections.unmodifiableList(all);
	}

	/** The ten plants of a variant, in the order of {@link Model}. */
	public static List<Plant> plants(Variant variant) {
		List<Plant> out = new ArrayList<>();
		for (Plant p : PLANTS) {
			if (p.variant() == variant) {
				out.add(p);
			}
		}
		return out;
	}

	/** The plant of an id ({@code herbe_courte_sang}, with or without {@code medievalships:}), or null. */
	public static Plant byId(String id) {
		if (id == null) {
			return null;
		}
		String s = id.trim().toLowerCase(Locale.ROOT);
		if (s.startsWith("medievalships:")) {
			s = s.substring("medievalships:".length());
		}
		for (Plant p : PLANTS) {
			if (p.id().equals(s)) {
				return p;
			}
		}
		return null;
	}

	/** The variant of a soil id ({@code terre_sanguine}...), or null. */
	public static Variant soilVariant(String id) {
		if (id == null) {
			return null;
		}
		String s = id.trim().toLowerCase(Locale.ROOT);
		if (s.startsWith("medievalships:")) {
			s = s.substring("medievalships:".length());
		}
		for (Variant v : Variant.values()) {
			if (v.soilId().equals(s)) {
				return v;
			}
		}
		return null;
	}

	/** The forty-four ids (the forty plants, then the four soils), without namespace. */
	public static List<String> allIds() {
		List<String> out = new ArrayList<>();
		for (Plant p : PLANTS) {
			out.add(p.id());
		}
		for (Variant v : Variant.values()) {
			out.add(v.soilId());
		}
		return out;
	}
}
