package fr.medievalships.monture;

import java.io.IOException;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Optional;
import java.util.concurrent.ConcurrentHashMap;
import java.util.stream.Stream;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.loader.api.FabricLoader;
import net.fabricmc.loader.api.ModContainer;

import net.minecraft.resource.Resource;
import net.minecraft.resource.ResourceManager;
import net.minecraft.server.MinecraftServer;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureModelInfo;

/**
 * 1.50.0 (équipe F) : les fiches des montures, lues au démarrage dans les ressources de chaque mod chargé
 * ({@code data/<espace>/montures/*.json} : le jar, et le mod de test et ses montures d'essai), puis au lancement du monde
 * et à chaque {@code /reload} par le gestionnaire de ressources du serveur (un pack de données peut ainsi remplacer une
 * fiche) ; le serveur les envoie aux clients ({@code MontureFichesPayload}). Pour chaque fiche, ce que dit son modèle
 * ({@link MontureModelInfo} : places, attelage, fumée, encombrement), lu dans les ressources des mods ; un modèle absent ou
 * illisible donne un modèle de secours lisible (une boîte de la taille de la fiche) et une ligne au journal.
 */
public final class MontureFiches {
	/** Une fiche lue et son modèle. */
	public record Entry(MontureFiche fiche, MontureModelInfo info, boolean modelFound, List<String> missingBones) {
	}

	private static volatile Map<String, Entry> entries = Map.of();
	/** Les modèles lus (chemin|échelle → infos), gardés entre deux rechargements des fiches. */
	private static final Map<String, Optional<MontureModelInfo>> MODELS = new ConcurrentHashMap<>();
	/** Les problèmes de la dernière lecture (le test en jeu et {@code /monture liste} les montrent). */
	private static volatile List<String> problems = List.of();
	/** Incrémenté à chaque remplacement des fiches (les entités relisent alors la leur). */
	private static volatile int generation;

	private MontureFiches() {
	}

	public static Map<String, Entry> all() {
		return entries;
	}

	/** Les ids des fiches, triés. */
	public static List<String> ids() {
		List<String> out = new ArrayList<>(entries.keySet());
		Collections.sort(out);
		return out;
	}

	@Nullable
	public static Entry get(String id) {
		return id == null ? null : entries.get(id);
	}

	@Nullable
	public static MontureFiche fiche(String id) {
		Entry e = get(id);
		return e == null ? null : e.fiche();
	}

	public static List<String> problems() {
		return problems;
	}

	public static int generation() {
		return generation;
	}

	// ------------------------------------------------------------------ lecture

	/** Les fiches de tous les mods chargés (le démarrage, avant tout monde). */
	public static Map<String, String> scanMods() {
		Map<String, String> out = new LinkedHashMap<>();
		for (ModContainer mod : FabricLoader.getInstance().getAllMods()) {
			Optional<Path> dir = mod.findPath("data/" + MedievalShips.MOD_ID + "/montures");
			if (dir.isEmpty() || !Files.isDirectory(dir.get())) {
				continue;
			}
			try (Stream<Path> files = Files.list(dir.get())) {
				for (Path p : files.sorted().toList()) {
					String name = p.getFileName().toString();
					if (name.endsWith(".json")) {
						out.put(name.substring(0, name.length() - 5).toLowerCase(Locale.ROOT), Files.readString(p, StandardCharsets.UTF_8));
					}
				}
			} catch (IOException e) {
				MedievalShips.LOGGER.warn("Montures : fiches de {} illisibles : {}", mod.getMetadata().getId(), e.toString());
			}
		}
		return out;
	}

	/** Les fiches telles que le serveur les voit (les mods, puis les packs de données par-dessus). */
	public static Map<String, String> scanServer(MinecraftServer server) {
		Map<String, String> out = new LinkedHashMap<>();
		ResourceManager rm = server.getResourceManager();
		Map<Identifier, Resource> found = rm.findResources("montures", id -> id.getNamespace().equals(MedievalShips.MOD_ID) && id.getPath().endsWith(".json"));
		for (Map.Entry<Identifier, Resource> e : found.entrySet()) {
			String path = e.getKey().getPath();
			String name = path.substring(path.lastIndexOf('/') + 1, path.length() - 5).toLowerCase(Locale.ROOT);
			try (Reader r = e.getValue().getReader()) {
				StringBuilder sb = new StringBuilder();
				char[] buf = new char[4096];
				int n;
				while ((n = r.read(buf)) > 0) {
					sb.append(buf, 0, n);
				}
				out.put(name, sb.toString());
			} catch (IOException ex) {
				MedievalShips.LOGGER.warn("Montures : fiche {} illisible : {}", e.getKey(), ex.toString());
			}
		}
		return out;
	}

	/** Remplace les fiches par celles-ci (id → texte JSON) : lecture, modèles, contrôle ; rend les problèmes. */
	public static synchronized List<String> replace(Map<String, String> texts, String origin) {
		Map<String, Entry> next = new LinkedHashMap<>();
		List<String> rq = new ArrayList<>();
		for (Map.Entry<String, String> t : texts.entrySet()) {
			MontureFiche f;
			try {
				f = MontureFiche.parse(t.getKey(), t.getValue());
			} catch (IllegalArgumentException e) {
				rq.add(e.getMessage());
				continue;
			}
			for (String r : f.remarques()) {
				rq.add("fiche " + f.id() + " : " + r);
			}
			Optional<MontureModelInfo> info = model(f);
			MontureModelInfo mi = info.orElseGet(() -> MontureModelInfo.fallback(f));
			List<String> missing = info.isPresent() ? mi.missing(f) : List.of();
			if (info.isEmpty()) {
				rq.add("fiche " + f.id() + " : modèle " + f.modelePath() + " absent ou illisible : modèle de secours");
			} else if (!missing.isEmpty()) {
				rq.add("fiche " + f.id() + " : os obligatoires absents du modèle : " + String.join(", ", missing));
			}
			next.put(f.id(), new Entry(f, mi, info.isPresent(), List.copyOf(missing)));
		}
		for (Entry e : next.values()) {
			MontureFiche f = e.fiche();
			if (f.attelage() != null && !f.attelage().animal().isEmpty()) {
				Entry a = next.get(f.attelage().animal());
				if (a == null) {
					rq.add("fiche " + f.id() + " : l'animal attelé « " + f.attelage().animal() + " » n'a pas de fiche (pas encore livrée ?)");
				} else if (a.fiche().sorte() != MontureFiche.Sorte.ANIMAL) {
					rq.add("fiche " + f.id() + " : « " + f.attelage().animal() + " » n'est pas un animal");
				}
			}
		}
		entries = Collections.unmodifiableMap(next);
		problems = List.copyOf(rq);
		generation++;
		MedievalShips.LOGGER.info("Montures : {} fiche(s) lue(s) ({}) : {}", next.size(), origin, String.join(", ", next.keySet()));
		for (String p : rq) {
			MedievalShips.LOGGER.warn("Montures : {}", p);
		}
		return rq;
	}

	/** Le modèle d'une fiche, lu dans les ressources des mods (gardé). */
	public static Optional<MontureModelInfo> model(MontureFiche f) {
		String key = f.modeleNamespace() + ":" + f.modelePath() + "|" + f.echelle();
		return MODELS.computeIfAbsent(key, k -> {
			String text = readAsset(f.modeleNamespace(), f.modelePath());
			MontureModelInfo info = text == null ? null : MontureModelInfo.parse(text, f.echelle());
			return Optional.ofNullable(info);
		});
	}

	/** Oublie les modèles lus (un {@code /reload} : un pack les a peut-être changés côté serveur intégré). */
	public static void forgetModels() {
		MODELS.clear();
	}

	/** Le texte d'une ressource {@code assets/<espace>/<chemin>} dans les mods chargés, ou null. */
	@Nullable
	public static String readAsset(String namespace, String path) {
		String full = "assets/" + namespace + "/" + path;
		for (ModContainer mod : FabricLoader.getInstance().getAllMods()) {
			Optional<Path> p = mod.findPath(full);
			if (p.isPresent() && Files.isRegularFile(p.get())) {
				try {
					return Files.readString(p.get(), StandardCharsets.UTF_8);
				} catch (IOException e) {
					MedievalShips.LOGGER.warn("Montures : {} illisible : {}", full, e.toString());
				}
			}
		}
		return null;
	}

	/** L'animal attelé d'une fiche (sa fiche et son modèle), ou null. */
	@Nullable
	public static Entry animal(MontureFiche f) {
		return f.attelage() == null ? null : get(f.attelage().animal());
	}
}
