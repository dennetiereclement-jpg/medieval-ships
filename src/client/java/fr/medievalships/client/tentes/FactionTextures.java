package fr.medievalships.client.tentes;

import java.io.InputStream;
import java.io.Reader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;

import org.jetbrains.annotations.Nullable;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.texture.NativeImage;
import net.minecraft.client.texture.NativeImageBackedTexture;
import net.minecraft.resource.Resource;
import net.minecraft.resource.ResourceManager;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.FactionComposer;
import fr.medievalships.core.FactionPalette;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TenteSpec;
import fr.medievalships.core.TenteTypes;

/**
 * The faction tents' textures (1.41.0), made on the client at each resource reload: for every faction atlas a war tent of a
 * faction slot names ({@code textures/entity/bataille_<g>_faction.png}, grey cloth) and its mask
 * ({@code bataille_<g>_masque.png}, or the descriptor's {@code "faction": {"mask"}}), one texture per slot
 * ({@link FactionComposer}) from {@code assets/medievalships/bataille/factions.json} ({@link FactionPalette}) and the slot's
 * coat of arms ({@code textures/faction/faction<n>.png}), registered as {@code medievalships:dynamic/tentes/<atlas>_<n>}.
 * Everything comes from the resource manager: a resource pack that replaces the palette, the blasons or the atlases changes
 * the tents at the next reload (F3+T), without recompiling. A missing atlas or mask leaves the tent on its grey atlas.
 */
public final class FactionTextures {
	/** The texture of each faction tent (the descriptor's atlas otherwise). */
	private static final Map<TentType, Identifier> BY_TYPE = new IdentityHashMap<>();
	/** How many faction textures the last reload made, and the palette it read (tests). */
	private static int made;
	private static List<FactionPalette.Faction> palette = FactionPalette.DEFAULTS;
	/** Whether the last reload read the palette file (false: the defaults). */
	private static boolean paletteRead;

	private FactionTextures() {
	}

	/** The faction texture of a war tent of a faction slot, or null (another prop, or its atlas / mask missing). */
	@Nullable
	public static Identifier texture(TentType type) {
		return BY_TYPE.isEmpty() ? null : BY_TYPE.get(type);
	}

	/** The number of faction textures made by the last reload. */
	public static int made() {
		return made;
	}

	/** The palette of the last reload (the file's, or the mod's defaults). */
	public static List<FactionPalette.Faction> palette() {
		return palette;
	}

	public static boolean paletteRead() {
		return paletteRead;
	}

	/** The texture id of an atlas and a slot: {@code medievalships:dynamic/tentes/bataille_m_faction_3}. */
	public static Identifier id(String atlasPath, int slot) {
		String name = atlasPath.substring(atlasPath.lastIndexOf('/') + 1).replace(".png", "");
		return MedievalShips.id("dynamic/tentes/" + name + "_" + slot);
	}

	/** Resource reload (render thread): the palette, then every faction atlas in its seven slots. */
	public static void reload(ResourceManager manager) {
		apply(prepare(manager)); // 1.49.0 (équipe O1) : les deux étapes à la suite, comme avant
	}

	// 1.49.0 (équipe O1) : le rechargement en deux étapes. La préparation (hors du fil principal, pendant celle du jeu) lit la
	// palette et les images et compose chaque texture dans son image ; l'application (fil principal) ne fait plus que les
	// enregistrer. Le résultat est le même qu'en 1.48.1, à l'octet près : les mêmes calculs, dans le même ordre.

	/** What a reload made off the main thread: the palette and every faction texture's image, with its tents. */
	public record Made(List<FactionPalette.Faction> palette, boolean paletteRead, List<Texture> textures, int atlases) {
	}

	/** A faction texture: its id, its image (registered by {@link #apply}) and the tents drawn with it. */
	public record Texture(Identifier id, NativeImage image, List<TentType> types) {
	}

	/** The preparation (any thread): the palette, then every faction atlas in its seven slots, composed into images. */
	public static Made prepare(ResourceManager manager) {
		List<FactionPalette.Faction> palette = FactionPalette.DEFAULTS;
		boolean paletteRead = false;
		List<Texture> textures = new ArrayList<>();
		Optional<Resource> pal = manager.getResource(MedievalShips.id(FactionPalette.FILE));
		if (pal.isPresent()) {
			try (Reader r = pal.get().getReader()) {
				palette = FactionPalette.read(r);
				paletteRead = true;
			} catch (Exception e) {
				MedievalShips.LOGGER.warn("Faction palette {}: unreadable, the mod's defaults are used", FactionPalette.FILE, e);
			}
		}
		// the atlases the faction tents name, with their mask and coat of arms rectangles
		Map<String, List<TentType>> byAtlas = new LinkedHashMap<>();
		Map<String, TenteSpec> specOf = new HashMap<>();
		for (TentType t : TenteTypes.ALL) {
			if (TenteTypes.factionSlot(t) > 0 && TenteTypes.available(t)) {
				byAtlas.computeIfAbsent(t.texture(), k -> new ArrayList<>()).add(t);
				specOf.putIfAbsent(t.texture(), TenteTypes.spec(t));
			}
		}
		Map<Integer, int[][]> emblems = new HashMap<>();
		List<FactionPalette.Faction> pal0 = palette;
		for (Map.Entry<String, List<TentType>> e : byAtlas.entrySet()) {
			String atlas = e.getKey();
			TenteSpec spec = specOf.get(atlas);
			String maskPath = spec.mask() != null ? spec.mask() : TenteTypes.maskOf(atlas);
			int[][] gray = read(manager, MedievalShips.id(atlas));
			int[][] mask = maskPath == null ? null : read(manager, MedievalShips.id(maskPath));
			if (gray == null || mask == null) {
				MedievalShips.LOGGER.warn("Faction tents: no {} {}: their {} faction tents keep the grey atlas", gray == null ? "atlas" : "mask",
						gray == null ? atlas : maskPath, e.getValue().size());
				continue;
			}
			int w = gray[1][0], h = gray[1][1];
			for (int slot = 1; slot <= TenteTypes.FACTIONS; slot++) {
				FactionPalette.Faction f = palette.get(slot - 1);
				int[][] em = emblems.computeIfAbsent(slot, s -> {
					Identifier id = Identifier.tryParse(pal0.get(s - 1).emblem());
					int[][] img = id == null ? null : read(manager, id);
					return img == null ? new int[0][] : img;
				});
				int[] pixels;
				try {
					pixels = em.length == 0 ? FactionComposer.compose(gray[0], w, h, mask[0], mask[1][0], mask[1][1], f, null, 0, 0, spec.emblems())
							: FactionComposer.compose(gray[0], w, h, mask[0], mask[1][0], mask[1][1], f, em[0], em[1][0], em[1][1], spec.emblems());
				} catch (RuntimeException ex) {
					MedievalShips.LOGGER.error("Faction tents: could not make {} for faction {}", atlas, slot, ex);
					continue;
				}
				List<TentType> types = new ArrayList<>();
				for (TentType t : e.getValue()) {
					if (TenteTypes.factionSlot(t) == slot) {
						types.add(t);
					}
				}
				textures.add(new Texture(id(atlas, slot), image(pixels, w, h), types));
			}
		}
		return new Made(palette, paletteRead, textures, byAtlas.size());
	}

	/** The application (render thread): every texture prepared registered, the tents told which one they draw. */
	public static void apply(Made m) {
		BY_TYPE.clear();
		made = 0;
		paletteRead = m.paletteRead();
		palette = m.palette();
		for (Texture t : m.textures()) {
			MinecraftClient.getInstance().getTextureManager().registerTexture(t.id(),
					new NativeImageBackedTexture(() -> "medievalships faction " + t.id(), t.image()));
			made++;
			for (TentType type : t.types()) {
				BY_TYPE.put(type, t.id());
			}
		}
		MedievalShips.LOGGER.info("Faction tents: {} textures made from {} atlas(es), palette {}", made, m.atlases(),
				paletteRead ? "of the resources" : "of the mod (defaults)");
	}

	/**
	 * The whole chain on this client without any tent model (the in-game test, while the tents' models are not there yet): a
	 * small grey atlas and its mask made here (main, secondary, trim and a coat of arms area), each slot of the palette of the
	 * last reload with its blason read from the resources, composed and registered as {@code dynamic/tentes/essai_<n>}.
	 * Returns, per slot, {main pixel ARGB, blason read (1/0), registered (1/0)}.
	 */
	public static int[][] selfTest(ResourceManager manager) {
		int w = 16, h = 16;
		int[] gray = new int[w * h], mask = new int[w * h];
		for (int y = 0; y < h; y++) {
			for (int x = 0; x < w; x++) {
				gray[y * w + x] = 0xFFC0C0C0;
				mask[y * w + x] = y < 4 ? 0xFFFF0000 : y < 8 ? 0xFF00FF00 : y < 10 ? 0xFF0000FF : 0xFFFFFF00;
			}
		}
		int[][] out = new int[TenteTypes.FACTIONS][];
		for (int slot = 1; slot <= TenteTypes.FACTIONS; slot++) {
			FactionPalette.Faction f = palette.get(slot - 1);
			Identifier eid = Identifier.tryParse(f.emblem());
			int[][] em = eid == null ? null : read(manager, eid);
			int[] px = em == null ? FactionComposer.compose(gray, w, h, mask, w, h, f, null, 0, 0, List.of())
					: FactionComposer.compose(gray, w, h, mask, w, h, f, em[0], em[1][0], em[1][1], List.of());
			Identifier id = MedievalShips.id("dynamic/tentes/essai_" + slot);
			boolean ok;
			try {
				register(id, px, w, h);
				ok = true;
			} catch (RuntimeException e) {
				MedievalShips.LOGGER.warn("Faction tents: self test of slot {} failed", slot, e);
				ok = false;
			}
			out[slot - 1] = new int[] {px[w + 1], em == null ? 0 : 1, ok ? 1 : 0};
		}
		return out;
	}

	private static void register(Identifier id, int[] pixels, int w, int h) {
		NativeImage image = image(pixels, w, h); // 1.49.0 (équipe O1) : l'image faite à part (aussi par la préparation)
		MinecraftClient.getInstance().getTextureManager().registerTexture(id, new NativeImageBackedTexture(() -> "medievalships faction " + id, image));
	}

	/** An image of ARGB pixels (any thread). */
	private static NativeImage image(int[] pixels, int w, int h) {
		NativeImage image = new NativeImage(w, h, false);
		for (int y = 0; y < h; y++) {
			for (int x = 0; x < w; x++) {
				image.setColorArgb(x, y, pixels[y * w + x]);
			}
		}
		return image;
	}

	/** An image of the resources as {pixels ARGB, {width, height}}, or null when missing or unreadable. */
	@Nullable
	static int[][] read(ResourceManager manager, Identifier id) {
		Optional<Resource> r = manager.getResource(id);
		if (r.isEmpty()) {
			return null;
		}
		try (InputStream in = r.get().getInputStream(); NativeImage image = NativeImage.read(in)) {
			return new int[][] {image.copyPixelsArgb(), {image.getWidth(), image.getHeight()}};
		} catch (Exception e) {
			MedievalShips.LOGGER.warn("Faction tents: could not read {}", id, e);
			return null;
		}
	}
}
