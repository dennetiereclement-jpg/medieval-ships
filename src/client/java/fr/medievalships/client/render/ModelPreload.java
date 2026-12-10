package fr.medievalships.client.render;

import java.io.Reader;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.LinkedList;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.concurrent.ConcurrentHashMap;
import java.util.concurrent.Executor;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicLong;

import org.jetbrains.annotations.Nullable;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import net.minecraft.resource.Resource;
import net.minecraft.resource.ResourceManager;
import net.minecraft.resource.ResourceReloader;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.client.model.BbModel;

/**
 * 1.49.0 (team O1): the mod's models read off the game's main thread, by worker lanes started with each resource reload,
 * while the game prepares and applies its own resources (textures, block models, sounds); the reloaders that read them on
 * the main thread until 1.48.1 ({@link ShipModels}, {@link TentModels}, {@link DoorModels}, {@link CaravanModels}) take them.
 * <p>Nothing read changes: the same files, from the same resource manager (that very reload's: a resource pack's model wins
 * exactly as before), read the same way (the same constructor with the same arguments, or the same JSON tree), only earlier
 * and elsewhere. Each reloader still runs as before and asks for each model with {@link #model} or {@link #json}: it gets the
 * one a lane read for it (taken once: no instance is shared that was not shared before), waiting for it if a lane is reading
 * it, or null when no lane has started it, and then reads the file itself as it always did (a missing or unreadable file is
 * told of there, as before). So the main thread never does more than before, and the reload never waits for the lanes: they
 * only take work off it. What no reloader took is dropped after them.
 * <p>The lanes (one to three, after the processors) take the files from the end of the order the reloaders ask for them,
 * each file when a lane starts it, while the reloaders go from its start: whatever the lanes have not reached is read by the
 * main thread, and they meet in the middle. At most two big ones (ships) in the lanes at once (one when the game has less
 * than 3 GB of memory), so that no more of their JSON trees are in memory together than that.
 */
public final class ModelPreload implements ResourceReloader {
	public static final Identifier ID = MedievalShips.id("model_preload");

	/** A file to read: a model ({@code new BbModel(reader, split)}) or a JSON tree. */
	private record Key(Identifier id, @Nullable BbModel.Split split, boolean json) {
	}

	/** A file a lane started, and what it will give (completed by that lane, whoever holds it). */
	private record Started(Key key, CompletableFuture<Object> result) {
	}

	/** What the reloaders will read in a reload, listed by each of them next to its own reading ({@code preload(Jobs)}). */
	public static final class Jobs {
		private final Map<Key, Boolean> keys = new LinkedHashMap<>();

		/** A model read by {@code new BbModel(reader, split)}; {@code heavy}: a big one (a ship), few read at once. */
		void model(Identifier id, @Nullable BbModel.Split split, boolean heavy) {
			keys.putIfAbsent(new Key(id, split, false), heavy);
		}

		/** A JSON tree read by {@code JsonParser.parseReader} (a caravan's model, prepared on the main thread afterwards). */
		void json(Identifier id) {
			keys.putIfAbsent(new Key(id, null, true), false);
		}
	}

	/** The files of one reload: those no lane has started, those being read or read (their results), and the counts. */
	private static final class Prepared {
		final ResourceManager manager;
		/** Not started yet, in the order the reloaders ask for them; the lanes take from its end (guarded by itself). */
		final LinkedList<Key> queue = new LinkedList<>();
		final Set<Key> heavy = new HashSet<>();
		final int maxHeavy;
		int heavyRunning;
		/** Every file a lane started and no reloader took yet: its model or JSON tree once read (null: missing or unreadable). */
		final Map<Key, CompletableFuture<Object>> started = new ConcurrentHashMap<>();
		final AtomicLong readNanos = new AtomicLong();
		final AtomicLong waitNanos = new AtomicLong();
		final AtomicInteger read = new AtomicInteger();
		final AtomicInteger takenReady = new AtomicInteger();
		final AtomicInteger takenWaiting = new AtomicInteger();
		final AtomicInteger leftToReloaders = new AtomicInteger();
		final int jobs;
		final long start = System.nanoTime();
		volatile long lanesWall;

		Prepared(ResourceManager manager, Jobs jobs, int maxHeavy) {
			this.manager = manager;
			this.maxHeavy = maxHeavy;
			this.jobs = jobs.keys.size();
			jobs.keys.forEach((k, big) -> {
				queue.add(k);
				if (big) {
					heavy.add(k);
				}
			});
		}

		/** The next file for a lane that starts it now, or null: none it may take (a big one left waits for a big one to end). */
		@Nullable
		Started next() {
			synchronized (queue) {
				for (Iterator<Key> it = queue.descendingIterator(); it.hasNext();) {
					Key k = it.next();
					boolean big = heavy.contains(k);
					if (!big || heavyRunning < maxHeavy) {
						it.remove();
						if (big) {
							heavyRunning++;
						}
						CompletableFuture<Object> f = new CompletableFuture<>();
						started.put(k, f);
						return new Started(k, f);
					}
				}
				return null;
			}
		}

		void done(Started s, @Nullable Object result) {
			synchronized (queue) {
				if (heavy.contains(s.key())) {
					heavyRunning--;
				}
			}
			s.result().complete(result); // taken or not: a reloader may be waiting for it
		}

		/** For a reloader: what a lane read (waiting for it while it reads), or null when no lane started it (now none will). */
		@Nullable
		Object take(Key k) {
			CompletableFuture<Object> f;
			synchronized (queue) {
				if (queue.remove(k)) {
					leftToReloaders.incrementAndGet();
					return null; // not started: read by the reloader itself, as before
				}
				f = started.remove(k);
			}
			if (f == null) {
				return null; // not listed, or taken already
			}
			if (f.isDone()) {
				takenReady.incrementAndGet();
			} else {
				long t0 = System.nanoTime();
				f.join();
				waitNanos.addAndGet(System.nanoTime() - t0);
				takenWaiting.incrementAndGet();
			}
			return f.join();
		}
	}

	/** The files of the reload under way, or null. */
	private static volatile Prepared current;
	/** When the lanes start: with the reload (its prepare stage), or with its apply stage. */
	public static final int START_AT_RELOAD = 0, START_WHEN_PREPARED = 1;
	/** When the lanes start (the in-game measure compares both; {@link LoadStats#legacy}: no lane, as in 1.48.1). */
	public static volatile int startWhen = START_AT_RELOAD;
	/** What each reload read off the main thread, one line each (the in-game measure). */
	private static final List<String> REPORTS = new ArrayList<>();

	/** What each reload read off the main thread, one line each, oldest first. */
	public static List<String> reports() {
		synchronized (REPORTS) {
			return new ArrayList<>(REPORTS);
		}
	}

	/** The model read for this reload by {@code new BbModel(reader, split)}, taken; or null: read it yourself. */
	@Nullable
	public static BbModel model(ResourceManager manager, Identifier id, @Nullable BbModel.Split split) {
		return take(manager, new Key(id, split, false)) instanceof BbModel m ? m : null;
	}

	/** The JSON tree read for this reload, taken; or null: read it yourself. */
	@Nullable
	public static JsonObject json(ResourceManager manager, Identifier id) {
		return take(manager, new Key(id, null, true)) instanceof JsonObject o ? o : null;
	}

	@Nullable
	private static Object take(ResourceManager manager, Key key) {
		Prepared p = current;
		return p == null || p.manager != manager ? null : p.take(key);
	}

	@Override
	public CompletableFuture<Void> reload(ResourceReloader.Store store, Executor prepareExecutor, ResourceReloader.Synchronizer synchronizer,
			Executor applyExecutor) {
		Prepared p = null;
		int when = LoadStats.legacy ? -1 : startWhen;
		try {
			if (when >= 0) {
				p = new Prepared(store.getResourceManager(), jobs(), maxHeavy());
				if (when == START_AT_RELOAD) {
					start(p, prepareExecutor);
				}
			}
		} catch (RuntimeException e) {
			MedievalShips.LOGGER.warn("Models read off the main thread: not started ({}); the reloaders read them themselves", e.toString());
			p = null;
		}
		current = p;
		Prepared prepared = p;
		// nothing to wait for: the lanes go on while the game prepares and applies its resources
		CompletableFuture<Prepared> prepareDone = synchronizer.whenPrepared(prepared);
		if (prepared != null && when == START_WHEN_PREPARED) {
			// the lanes start with the apply stage, when the game's own preparations no longer need the workers
			prepareDone = prepareDone.thenApply(x -> {
				start(prepared, prepareExecutor);
				return x;
			});
		}
		return prepareDone.thenAcceptAsync(x -> {
			// after the reloaders that take the files (ordering in MedievalShipsClient): what none took is dropped
			if (prepared == null) {
				return;
			}
			synchronized (prepared.queue) {
				prepared.queue.clear();
			}
			int left = prepared.started.size();
			prepared.started.clear();
			String report = String.format(java.util.Locale.ROOT,
					"%d files listed, %d read by %d lanes (%.0f ms of reading, %s), %d taken ready, %d waited for (%.0f ms on the main thread), "
							+ "%d read by the reloaders themselves, %d left unused",
					prepared.jobs, prepared.read.get(), lanes(), prepared.readNanos.get() / 1e6,
					prepared.lanesWall > 0 ? String.format(java.util.Locale.ROOT, "all done %.0f ms after the start", prepared.lanesWall / 1e6) : "still reading",
					prepared.takenReady.get(), prepared.takenWaiting.get(), prepared.waitNanos.get() / 1e6, prepared.leftToReloaders.get(), left);
			synchronized (REPORTS) {
				REPORTS.add(report);
			}
			MedievalShips.LOGGER.info("Models read off the main thread: {}", report);
			if (current == prepared) {
				current = null;
			}
		}, applyExecutor);
	}

	/**
	 * The files the reloaders will read, listed by each of them, in the order they ask for them (the mod's reloaders are applied
	 * in the order of their identifiers: caravan_models, door_models, galley_model, tent_models). The order only shares the work
	 * between the lanes (from the end) and the main thread (from the start); what is read is the same in any order.
	 */
	private static Jobs jobs() {
		Jobs jobs = new Jobs();
		CaravanModels.preload(jobs);
		DoorModels.preload(jobs);
		ShipModels.preload(jobs);
		TentModels.preload(jobs);
		return jobs;
	}

	/** The lanes reading the files: one to three, after the processors (leaving room to the game's own work). */
	private static int lanes() {
		return Math.max(1, Math.min(3, Runtime.getRuntime().availableProcessors() - 2));
	}

	/** How many big files may be read at once: two, one when the game has less than 3 GB of memory or a single lane. */
	private static int maxHeavy() {
		return lanes() >= 2 && Runtime.getRuntime().maxMemory() >= 3L << 30 ? 2 : 1;
	}

	private static void start(Prepared p, Executor executor) {
		int n = lanes();
		AtomicInteger running = new AtomicInteger(n);
		for (int i = 0; i < n; i++) {
			step(p, executor, running);
		}
	}

	/** A lane: a task of the prepare executor that takes the next file when it runs, reads it, then hands over to the next task. */
	private static void step(Prepared p, Executor executor, AtomicInteger running) {
		try {
			executor.execute(() -> {
				Started s = p.next();
				if (s == null) {
					if (running.decrementAndGet() == 0) {
						p.lanesWall = System.nanoTime() - p.start;
						LoadStats.prepare("models", p.readNanos.get());
					}
					return;
				}
				Object result = null;
				try {
					result = read(s.key(), p);
				} finally {
					p.done(s, result);
				}
				step(p, executor, running);
			});
		} catch (RuntimeException e) {
			running.decrementAndGet(); // the files it would have read are read by the reloaders themselves
		}
	}

	/** The file read as its reloader reads it, or null (missing, unreadable: its reloader reads it again and tells of it). */
	@Nullable
	private static Object read(Key k, Prepared p) {
		long t0 = System.nanoTime();
		try {
			Optional<Resource> r = p.manager.getResource(k.id());
			if (r.isEmpty()) {
				return null;
			}
			try (Reader reader = r.get().getReader()) {
				Object o;
				if (k.json()) {
					JsonElement e = JsonParser.parseReader(reader);
					o = e.isJsonObject() ? e.getAsJsonObject() : null;
				} else {
					o = new BbModel(reader, k.split());
				}
				if (o != null) {
					p.read.incrementAndGet();
				}
				return o;
			}
		} catch (Exception e) {
			return null;
		} finally {
			p.readNanos.addAndGet(System.nanoTime() - t0);
		}
	}
}
