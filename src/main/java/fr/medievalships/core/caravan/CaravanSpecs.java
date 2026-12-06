package fr.medievalships.core.caravan;

import java.io.InputStream;
import java.io.InputStreamReader;
import java.io.Reader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * The ten caravans' descriptors (1.42.0), read once from the mod's own files ({@code /assets/medievalships/caravanes/
 * caravane_<id>.json}, the same on the server and on the clients: the seats and the collision boxes must agree). A missing
 * or unreadable descriptor gives the provisional one ({@link CaravanSpec#fallback}); what went wrong is in
 * {@link #problems()}, logged once at start-up by the mod.
 */
public final class CaravanSpecs {
	private static final Map<CaravanType, CaravanSpec> SPECS = new EnumMap<>(CaravanType.class);
	private static final List<String> PROBLEMS = new ArrayList<>();

	private CaravanSpecs() {
	}

	/** The descriptor of a caravan (read the first time it is asked for). */
	public static synchronized CaravanSpec get(CaravanType type) {
		CaravanSpec s = SPECS.get(type);
		if (s == null) {
			s = load(type);
			SPECS.put(type, s);
		}
		return s;
	}

	/** Reads every descriptor now; returns what went wrong (French, one line each). */
	public static synchronized List<String> loadAll() {
		for (CaravanType t : CaravanType.ALL) {
			get(t);
		}
		return List.copyOf(PROBLEMS);
	}

	/** What went wrong while reading the descriptors (French, one line each, empty when nothing). */
	public static synchronized List<String> problems() {
		return List.copyOf(PROBLEMS);
	}

	/** The caravans still on the provisional descriptor. */
	public static synchronized List<CaravanType> provisional() {
		List<CaravanType> out = new ArrayList<>();
		for (CaravanType t : CaravanType.ALL) {
			if (get(t).provisional()) {
				out.add(t);
			}
		}
		return out;
	}

	/** Forgets what was read (tests). */
	static synchronized void clear() {
		SPECS.clear();
		PROBLEMS.clear();
	}

	private static CaravanSpec load(CaravanType type) {
		String resource = "/" + type.descriptorPath();
		try (InputStream in = CaravanSpec.class.getResourceAsStream(resource)) {
			if (in == null) {
				PROBLEMS.add(type.entityId() + " : descripteur absent (" + type.descriptorPath() + "), descripteur provisoire utilisé");
				return CaravanSpec.fallback(type);
			}
			try (Reader reader = new InputStreamReader(in, StandardCharsets.UTF_8)) {
				JsonElement e = JsonParser.parseReader(reader);
				if (!e.isJsonObject()) {
					PROBLEMS.add(type.entityId() + " : descripteur illisible (pas un objet JSON), descripteur provisoire utilisé");
					return CaravanSpec.fallback(type);
				}
				CaravanSpec spec = CaravanSpec.parse(type, e.getAsJsonObject());
				for (String w : spec.warnings()) {
					PROBLEMS.add(type.entityId() + " : " + w);
				}
				return spec;
			}
		} catch (Exception ex) {
			PROBLEMS.add(type.entityId() + " : descripteur illisible (" + ex.getMessage() + "), descripteur provisoire utilisé");
			return CaravanSpec.fallback(type);
		}
	}

	/** Parses a descriptor given as text (tests, tools); null text gives the provisional one. */
	public static CaravanSpec parse(CaravanType type, String json) {
		if (json == null) {
			return CaravanSpec.fallback(type);
		}
		JsonElement e = JsonParser.parseString(json);
		return CaravanSpec.parse(type, e.isJsonObject() ? (JsonObject) e : null);
	}
}
