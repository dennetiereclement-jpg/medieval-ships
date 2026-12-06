package fr.medievalships.client.render;

import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumMap;
import java.util.HashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.Set;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.Block;
import net.minecraft.block.BlockRenderType;
import net.minecraft.block.BlockState;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.Registries;
import net.minecraft.state.property.Property;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.caravan.CaravanSpec;
import fr.medievalships.core.caravan.CaravanType;

/**
 * The attachments of the caravans' descriptors (1.42.0, {@link CaravanSpec.Attachment}) as this game has them: each id
 * looked up in the game's registries at run time (vanilla, or the installed mods': nothing of theirs is copied into the
 * mod), its fallback when its mod is absent, nothing at all (without an error) when neither is there. A block is drawn as
 * its block model when it has one (a lantern, a chain, a barrel...), as its item when it is drawn by a block entity (a
 * chest, a bell, a decorated pot); an item as its item. Resolved once per caravan type and descriptor, forgotten at each
 * resource reload.
 */
public final class CaravanAttachments {
	/**
	 * An attachment as this game draws it.
	 *
	 * @param spec     its descriptor's entry
	 * @param used     the id drawn (the item's, its fallback's), null when nothing is
	 * @param fallback is it the fallback?
	 * @param state    the block state drawn as a block model, or null
	 * @param stack    the item drawn, or null
	 */
	public record Resolved(CaravanSpec.Attachment spec, @Nullable String used, boolean fallback, @Nullable BlockState state, @Nullable ItemStack stack) {
		public boolean drawn() {
			return state != null || stack != null;
		}
	}

	/** Ids renamed by the game: the chain became {@code minecraft:iron_chain} in 1.21.9 (copper chains came beside it). */
	public static final Map<String, String> ALIASES = Map.of("minecraft:chain", "minecraft:iron_chain");
	/** The chains drawn from a hook down to a hanging attachment: copper for a copper piece, iron otherwise. */
	public static final String IRON_CHAIN = "minecraft:iron_chain", COPPER_CHAIN = "minecraft:copper_chain";
	/**
	 * The vanilla pieces {@code docs/CARAVANES.md} lists for the descriptors, by their exact 1.21.11 ids (blocks, and the glow
	 * berries' item): the gametest checks that the game has every one.
	 */
	public static final List<String> VANILLA_IDS = List.of(
			"minecraft:lantern", "minecraft:soul_lantern", "minecraft:copper_lantern", "minecraft:exposed_copper_lantern",
			"minecraft:weathered_copper_lantern", "minecraft:oxidized_copper_lantern", "minecraft:waxed_copper_lantern",
			"minecraft:waxed_exposed_copper_lantern", "minecraft:waxed_weathered_copper_lantern", "minecraft:waxed_oxidized_copper_lantern",
			"minecraft:iron_chain", "minecraft:copper_chain", "minecraft:exposed_copper_chain", "minecraft:weathered_copper_chain",
			"minecraft:oxidized_copper_chain", "minecraft:waxed_copper_chain", "minecraft:waxed_exposed_copper_chain",
			"minecraft:waxed_weathered_copper_chain", "minecraft:waxed_oxidized_copper_chain",
			"minecraft:lightning_rod", "minecraft:exposed_lightning_rod", "minecraft:weathered_lightning_rod", "minecraft:oxidized_lightning_rod",
			"minecraft:waxed_lightning_rod", "minecraft:waxed_exposed_lightning_rod", "minecraft:waxed_weathered_lightning_rod",
			"minecraft:waxed_oxidized_lightning_rod",
			"minecraft:copper_torch", "minecraft:torch", "minecraft:soul_torch", "minecraft:sea_lantern", "minecraft:jack_o_lantern",
			"minecraft:end_rod", "minecraft:candle", "minecraft:bell", "minecraft:barrel", "minecraft:chest", "minecraft:decorated_pot",
			"minecraft:flower_pot", "minecraft:potted_fern", "minecraft:amethyst_cluster", "minecraft:bookshelf", "minecraft:chiseled_bookshelf",
			"minecraft:oak_shelf", "minecraft:spruce_shelf", "minecraft:spore_blossom", "minecraft:vine", "minecraft:cave_vines",
			"minecraft:glow_berries", "minecraft:hay_block");

	private record Entry(List<CaravanSpec.Attachment> source, List<Resolved> resolved) {
	}

	private static final Map<CaravanType, Entry> CACHE = new EnumMap<>(CaravanType.class);
	private static final Set<String> WARNED = new HashSet<>();
	/**
	 * The gametest's own attachments, drawn on every caravan instead of their descriptors' (its descriptor in the gametest's
	 * resources), null for the descriptors'.
	 */
	@Nullable
	public static volatile List<CaravanSpec.Attachment> testOverride;
	/** Of the last resolution: the attachments drawn as themselves, by their fallback, not at all (the gametest). */
	public static int resolvedCount, fallbackCount, noneCount;
	/** Attachments drawn by the last frames (blocks and items), halos drawn (the gametest). */
	public static int drawn, halos;

	private CaravanAttachments() {
	}

	/** A type's attachments as this game draws them (its descriptor's, or the gametest's override). */
	public static List<Resolved> of(CaravanType type, CaravanSpec spec) {
		List<CaravanSpec.Attachment> source = testOverride != null ? testOverride : spec.attachments();
		if (source.isEmpty()) {
			return List.of();
		}
		synchronized (CACHE) {
			Entry e = CACHE.get(type);
			if (e == null || e.source() != source) {
				e = new Entry(source, resolve(source));
				CACHE.put(type, e);
			}
			return e.resolved();
		}
	}

	/** Forgets what was resolved (a resource reload, the gametest's override changed). */
	public static void clear() {
		synchronized (CACHE) {
			CACHE.clear();
		}
	}

	/** Resolves a list of attachments (counted in {@link #resolvedCount}, {@link #fallbackCount}, {@link #noneCount}). */
	public static List<Resolved> resolve(List<CaravanSpec.Attachment> source) {
		List<Resolved> out = new ArrayList<>();
		int ok = 0, fb = 0, none = 0;
		for (CaravanSpec.Attachment a : source) {
			Resolved r = one(a, a.item(), false);
			if (r == null && a.fallback() != null) {
				r = one(a, a.fallback(), true);
			}
			if (r == null) {
				r = new Resolved(a, null, false, null, null);
				none++;
			} else if (r.fallback()) {
				fb++;
			} else {
				ok++;
			}
			out.add(r);
		}
		resolvedCount = ok;
		fallbackCount = fb;
		noneCount = none;
		return Collections.unmodifiableList(out);
	}

	/** Is this id a block or an item of this game (its alias followed)? */
	public static boolean exists(String id) {
		Identifier ident = Identifier.tryParse(ALIASES.getOrDefault(id, id));
		return ident != null && (Registries.BLOCK.containsId(ident) || Registries.ITEM.containsId(ident));
	}

	@Nullable
	private static Resolved one(CaravanSpec.Attachment a, String id, boolean fallback) {
		String key = ALIASES.getOrDefault(id, id);
		Identifier ident = Identifier.tryParse(key);
		if (ident == null) {
			return null;
		}
		if (a.block()) {
			Optional<Block> block = Registries.BLOCK.getOptionalValue(ident);
			if (block.isPresent() && !block.get().getDefaultState().isAir()) {
				BlockState state = withProperties(block.get().getDefaultState(), a, key);
				if (state.getRenderType() == BlockRenderType.MODEL && !state.hasBlockEntity()) {
					return new Resolved(a, key, fallback, state, null);
				}
				Item item = block.get().asItem();
				if (item != Items.AIR) {
					return new Resolved(a, key, fallback, null, new ItemStack(item));
				}
			}
		}
		Optional<Item> item = Registries.ITEM.getOptionalValue(ident);
		if (item.isPresent() && item.get() != Items.AIR) {
			return new Resolved(a, key, fallback, null, new ItemStack(item.get()));
		}
		return null;
	}

	/** The block's default state with the attachment's properties; a hanging piece hangs ({@code hanging=true}) unless told otherwise. */
	private static BlockState withProperties(BlockState state, CaravanSpec.Attachment a, String id) {
		for (Map.Entry<String, String> p : a.state().entrySet()) {
			Property<?> property = state.getBlock().getStateManager().getProperty(p.getKey());
			if (property == null) {
				warn(id + ": propriété inconnue \"" + p.getKey() + "\"");
				continue;
			}
			BlockState next = with(state, property, p.getValue().toLowerCase(Locale.ROOT));
			if (next == null) {
				warn(id + ": valeur invalide " + p.getKey() + "=" + p.getValue());
			} else {
				state = next;
			}
		}
		if (a.hang() && !a.state().containsKey("hanging")) {
			Property<?> hanging = state.getBlock().getStateManager().getProperty("hanging");
			if (hanging != null) {
				BlockState next = with(state, hanging, "true");
				state = next == null ? state : next;
			}
		}
		return state;
	}

	@Nullable
	private static <T extends Comparable<T>> BlockState with(BlockState state, Property<T> property, String value) {
		Optional<T> v = property.parse(value);
		return v.map(t -> state.with(property, t)).orElse(null);
	}

	private static void warn(String message) {
		synchronized (WARNED) {
			if (WARNED.add(message)) {
				MedievalShips.LOGGER.warn("Caravanes, pièces rapportées : {}", message);
			}
		}
	}
}
