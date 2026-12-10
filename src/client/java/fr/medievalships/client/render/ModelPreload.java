package fr.medievalships.client.render;

import java.io.Reader;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.HashSet;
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
 * 1.49.0 (team O1): the mod's models read in the resource reload's prepare stage, off the game's main thread and several at a
 * time, alongside the game's own preparations (textures, block models, sounds), then handed to the reloaders that read them
 * on the main thread until 1.48.1 ({@link ShipModels}, {@link TentModels}, {@link DoorModels}, {@link CaravanModels}).
 * <p>Nothing read changes: the same files, from the same resource manager (that very reload's: a resource pack's model wins
 * exactly as before), read the same way (the same constructor with the same arguments, or the same JSON tree), only earlier
 * and elsewhere. Each reloader still runs as before and asks for each model with {@link #model} or {@link #json}: it gets the
 * one read for it (taken once: no instance is shared that was not shared before), or null, and then reads the file itself as
 * it always did (a missing or unreadable file is told of there, as before). What no reloader took is dropped after them.
 * <p>The files are read by one to three lanes (after the processors), each taking the next file of a shared queue, the big
 * ones (the ships) first; at most two big ones at once (one when the game has less than 3 GB of memory), so that no more of
 * their JSON trees are in memory together than that.
 */
public final class ModelPreload implements ResourceReloader {
	public static final Identifier ID = MedievalShips.id("model_preload");

	/** A file to read: a model ({@code new BbModel(reader, split)}) or a JSON tree. */
	private record Key(Identifier id, @Nullable BbModel.Split split, boolean json) {
	}

	/** What the reloaders will read in a reload, listed by each of them next to its own reading ({@code preload(Jobs)}). */
	public static final class Jobs {
		private final List<Key> heavy = new ArrayList<>();
		private final List<Key> light = new ArrayList<>();
		private final Set<Key> keys = new HashSet<>();

		/** A model read by {@code new BbModel(reader, split)}; {@code heavy}: a big one (a ship), read first, few at once. */
		void model(Identifier id, @Nullable BbModel.Split split, boolean heavy) {
			Key k = new Key(id, split, false);
			if (keys.add(k)) {
				(heavy ? this.heavy : light).add(k);
			}
		}

		/** A JSON tree read by {@code JsonParser.parseReader} (a caravan's model, prepared on the main thread afterwards). */
		void json(Identifier id) {
			Key k = new Key(id, null, true);
			if (keys.add(k)) {
				light.add(k);
			}
		}

		int size() {
			return keys.size();
		}
	}

	/** The files read for one reload: its resource manager, what is ready and not taken yet. */
	private static final class Prepared {
		final ResourceManager manager;
		final Map<Key, Object> ready = new ConcurrentHashMap<>();
		final AtomicLong jobNanos = new AtomicLong();
		final AtomicInteger read = new AtomicInteger();
		int jobs;
		long wall;

		Prepared(ResourceManager manager) {
			this.manager = manager;
		}
	}

	/** The files read for the reload under way (set at the end of its prepare stage), or null. */
	private static volatile Prepared current;
	/** What each reload read beforehand, one line each (the in-game measure). */
	private static final List<String> REPORTS = new ArrayList<>();

	/** What each reload read beforehand, one line each, oldest first. */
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
		return p == null || p.manager != manager ? null : p.ready.remove(key);
	}

	@Override
	public CompletableFuture<Void> reload(ResourceReloader.Store store, Executor prepareExecutor, ResourceReloader.Synchronizer synchronizer,
			Executor applyExecutor) {
		ResourceManager manager = store.getResourceManager();
		current = null; // what an older reload left is dropped
		Prepared prepared = new Prepared(manager);
		long t0 = System.nanoTime();
		return CompletableFuture.supplyAsync(ModelPreload::jobs, prepareExecutor)
				.thenCompose(jobs -> {
					prepared.jobs = jobs.size();
					return run(jobs, prepared, prepareExecutor);
				})
				.handle((v, t) -> {
					if (t != null) {
						MedievalShips.LOGGER.warn("Models read beforehand: stopped ({}); the rest is read by the reloaders themselves", t.toString());
					}
					current = prepared;
					prepared.wall = System.nanoTime() - t0;
					LoadStats.prepare("models", prepared.wall);
					return prepared;
				})
				.thenCompose(synchronizer::whenPrepared)
				.thenAcceptAsync(p -> {
					// after the reloaders that took them (ordering in MedievalShipsClient): what none took is dropped
					int left = p.ready.size();
					String report = String.format(java.util.Locale.ROOT,
							"%d files of %d read in %.0f ms of wall time (%.0f ms of reading in %d lanes, %d big at once), %d taken by the reloaders, %d left unused",
							p.read.get(), p.jobs, p.wall / 1e6, p.jobNanos.get() / 1e6, lanes(), maxHeavy(), p.read.get() - left, left);
					synchronized (REPORTS) {
						REPORTS.add(report);
					}
					MedievalShips.LOGGER.info("Models read beforehand off the main thread: {}", report);
					p.ready.clear();
					if (current == p) {
						current = null;
					}
				}, applyExecutor);
	}

	/** The files the reloaders will read, listed by each of them. */
	private static Jobs jobs() {
		Jobs jobs = new Jobs();
		ShipModels.preload(jobs);
		TentModels.preload(jobs);
		DoorModels.preload(jobs);
		CaravanModels.preload(jobs);
		return jobs;
	}

	/** The lanes reading the files: one to three, after the processors (the game's own preparations share them). */
	private static int lanes() {
		return Math.max(1, Math.min(3, Runtime.getRuntime().availableProcessors() - 1));
	}

	/** How many big files may be read at once: two, one when the game has less than 3 GB of memory or a single lane. */
	private static int maxHeavy() {
		return lanes() >= 2 && Runtime.getRuntime().maxMemory() >= 3L << 30 ? 2 : 1;
	}

	/** The files left to read, shared by the lanes: the big ones first, at most {@code maxHeavy} of them at once. */
	private static final class Queue {
		private final ArrayDeque<Key> heavy;
		private final Set<Key> heavyKeys;
		private final ArrayDeque<Key> light;
		private final int maxHeavy;
		private int heavyRunning;

		Queue(Jobs jobs, int maxHeavy) {
			this.heavy = new ArrayDeque<>(jobs.heavy);
			this.heavyKeys = new HashSet<>(jobs.heavy);
			this.light = new ArrayDeque<>(jobs.light);
			this.maxHeavy = maxHeavy;
		}

		/** The next file for a lane, or null: nothing it may take (a big one left is taken by a lane reading a big one). */
		@Nullable
		synchronized Key next() {
			if (heavyRunning < maxHeavy && !heavy.isEmpty()) {
				heavyRunning++;
				return heavy.poll();
			}
			return light.poll();
		}

		synchronized void done(Key k) {
			if (heavyKeys.contains(k)) {
				heavyRunning--;
			}
		}
	}

	private static CompletableFuture<Void> run(Jobs jobs, Prepared p, Executor executor) {
		Queue queue = new Queue(jobs, maxHeavy());
		List<CompletableFuture<Void>> lanes = new ArrayList<>();
		for (int i = 0; i < lanes(); i++) {
			CompletableFuture<Void> lane = new CompletableFuture<>();
			step(queue, p, executor, lane);
			lanes.add(lane);
		}
		return CompletableFuture.allOf(lanes.toArray(new CompletableFuture<?>[0]));
	}

	/** A lane: its next file read in a task of the prepare executor, then the one after, until the queue gives it nothing. */
	private static void step(Queue queue, Prepared p, Executor executor, CompletableFuture<Void> lane) {
		Key k = queue.next();
		if (k == null) {
			lane.complete(null);
			return;
		}
		try {
			executor.execute(() -> {
				try {
					read(k, p);
				} catch (Throwable t) {
					queue.done(k);
					lane.completeExceptionally(t);
					return;
				}
				queue.done(k);
				step(queue, p, executor, lane);
			});
		} catch (Throwable t) {
			queue.done(k);
			lane.completeExceptionally(t);
		}
	}

	private static void read(Key k, Prepared p) {
		long t0 = System.nanoTime();
		try {
			Optional<Resource> r = p.manager.getResource(k.id());
			if (r.isEmpty()) {
				return; // told of by its reloader
			}
			try (Reader reader = r.get().getReader()) {
				if (k.json()) {
					JsonElement e = JsonParser.parseReader(reader);
					if (e.isJsonObject()) {
						p.ready.put(k, e.getAsJsonObject());
						p.read.incrementAndGet();
					}
				} else {
					p.ready.put(k, new BbModel(reader, k.split()));
					p.read.incrementAndGet();
				}
			}
		} catch (Exception e) {
			// read again by its reloader, which tells of the error as before
		} finally {
			p.jobNanos.addAndGet(System.nanoTime() - t0);
		}
	}
}
