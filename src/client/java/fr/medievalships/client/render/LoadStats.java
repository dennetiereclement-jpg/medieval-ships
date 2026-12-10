package fr.medievalships.client.render;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

import net.minecraft.resource.SynchronousResourceReloader;

/**
 * 1.49.0 (team O1): the cost of the mod's resource reloads (at start-up and at each F3+T or change of resource packs), read
 * by the in-game measure of the loading ({@code LoadPerfGameTest}). For each of the mod's reloaders, the time of its work
 * on the game's main thread (the reload's apply stage, during which the loading screen does not move), one value per
 * reload in order (the first one: start-up); and the time of the work done off the main thread in the reload's prepare
 * stage, when there is some. Nothing here changes what is loaded.
 */
public final class LoadStats {
	/** Per reloader, the nanoseconds of each of its applies (main thread), in order. */
	private static final Map<String, List<Long>> APPLY = new LinkedHashMap<>();
	/** Per job of the prepare stage (worker threads), the nanoseconds of each reload, in order. */
	private static final Map<String, List<Long>> PREPARE = new LinkedHashMap<>();

	/**
	 * The in-game measure's comparison in one run: true, the mod's resources are loaded as in 1.48.1, all on the main thread
	 * (no model read beforehand, the faction textures composed in the apply stage); what is loaded is the same either way.
	 */
	public static volatile boolean legacy;

	private LoadStats() {
	}

	/** A reloader that does all its work on the main thread, timed under a name. */
	public static SynchronousResourceReloader timed(String name, SynchronousResourceReloader reloader) {
		return manager -> {
			long t0 = System.nanoTime();
			try {
				reloader.reload(manager);
			} finally {
				apply(name, System.nanoTime() - t0);
			}
		};
	}

	public static synchronized void apply(String name, long nanos) {
		APPLY.computeIfAbsent(name, k -> new ArrayList<>()).add(nanos);
	}

	public static synchronized void prepare(String name, long nanos) {
		PREPARE.computeIfAbsent(name, k -> new ArrayList<>()).add(nanos);
	}

	/** A copy of the main-thread times, per reloader (one value per reload). */
	public static synchronized Map<String, List<Long>> applies() {
		Map<String, List<Long>> out = new LinkedHashMap<>();
		APPLY.forEach((k, v) -> out.put(k, List.copyOf(v)));
		return out;
	}

	/** A copy of the prepare-stage times, per job (one value per reload). */
	public static synchronized Map<String, List<Long>> prepares() {
		Map<String, List<Long>> out = new LinkedHashMap<>();
		PREPARE.forEach((k, v) -> out.put(k, List.copyOf(v)));
		return out;
	}
}
