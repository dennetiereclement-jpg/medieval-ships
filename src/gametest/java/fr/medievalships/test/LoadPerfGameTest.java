package fr.medievalships.test;

import java.lang.management.ManagementFactory;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.IdentityHashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import java.util.function.BiConsumer;
import java.util.function.Consumer;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.loader.api.FabricLoader;

import fr.medievalships.client.model.BbModel;
import fr.medievalships.client.render.CaravanModels;
import fr.medievalships.client.render.DoorModels;
import fr.medievalships.client.render.LoadStats;
import fr.medievalships.client.render.ModelPreload;
import fr.medievalships.client.render.ShipModels;
import fr.medievalships.client.render.TentModels;
import fr.medievalships.core.DoorType;
import fr.medievalships.core.DoorTypes;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TentTypes;
import fr.medievalships.core.caravan.CaravanType;

/**
 * 1.49.0 (team O1): the in-game measure of the loading, numbers only (no threshold: the CI's machines are shared and slow,
 * what is compared is a branch against its base on the same kind of run). Played at the start of the benchmark
 * ({@code -PgametestOnly=perf}), before {@link PerfGameTest}:
 * <ul>
 * <li>the mod's jar: its size and files, per kind (models, textures, JSON, sounds), stored and compressed;</li>
 * <li>start-up: the JVM's age at the first test tick, and the time of each of the mod's reloaders on the main thread
 * during the first resource load ({@link LoadStats});</li>
 * <li>an F3+T: the wall time of the whole resource reload, the mod's reloaders on the main thread and its work off it;</li>
 * <li>the models loaded (distinct instances, their faces) and the heap used after a garbage collection;</li>
 * <li>the first frame of each big model: the time of its bake (its static mesh), done here when it is not done yet.</li>
 * </ul>
 * Everything is PASS lines ({@code perf load ...}) of {@code medievalships-test.txt}.
 */
public final class LoadPerfGameTest {
	private static boolean startupLogged;

	private LoadPerfGameTest() {
	}

	private static double ms(long nanos) {
		return nanos / 1e6;
	}

	/** The heap used after a few garbage collections (MB). */
	private static double heapMb() {
		for (int i = 0; i < 3; i++) {
			System.gc();
			try {
				Thread.sleep(100);
			} catch (InterruptedException e) {
				Thread.currentThread().interrupt();
			}
		}
		return ManagementFactory.getMemoryMXBean().getHeapMemoryUsage().getUsed() / 1048576.0;
	}

	/** "ships 812, props 2210, ..." for one reload (index; -1: the last one), and the total. */
	private static String perReloader(Map<String, List<Long>> times, int index, long[] total) {
		StringBuilder sb = new StringBuilder();
		for (Map.Entry<String, List<Long>> e : times.entrySet()) {
			List<Long> v = e.getValue();
			if (v.isEmpty()) {
				continue;
			}
			int i = index < 0 ? v.size() - 1 : Math.min(index, v.size() - 1);
			long n = v.get(i);
			total[0] += n;
			if (sb.length() > 0) {
				sb.append(", ");
			}
			sb.append(e.getKey()).append(' ').append(String.format(Locale.ROOT, "%.0f", ms(n)));
		}
		return sb.toString();
	}

	/** The mod's jar, per kind of file: {count, stored bytes, compressed bytes}. */
	private static String jar() {
		try {
			List<Path> paths = FabricLoader.getInstance().getModContainer("medievalships").orElseThrow().getOrigin().getPaths();
			for (Path p : paths) {
				if (!Files.isRegularFile(p) || !p.toString().endsWith(".jar")) {
					continue;
				}
				Map<String, long[]> kinds = new LinkedHashMap<>();
				for (String k : List.of("bbmodel", "png", "json", "ogg", "class", "other")) {
					kinds.put(k, new long[3]);
				}
				long files = 0;
				try (ZipFile zip = new ZipFile(p.toFile())) {
					for (ZipEntry e : Collections.list(zip.entries())) {
						if (e.isDirectory()) {
							continue;
						}
						files++;
						String n = e.getName();
						int dot = n.lastIndexOf('.');
						String ext = dot < 0 ? "" : n.substring(dot + 1);
						long[] k = kinds.getOrDefault(ext, kinds.get("other"));
						k[0]++;
						k[1] += Math.max(0, e.getSize());
						k[2] += Math.max(0, e.getCompressedSize());
					}
				}
				StringBuilder sb = new StringBuilder(String.format(Locale.ROOT, "%.2f MB, %d files", Files.size(p) / 1048576.0, files));
				kinds.forEach((k, v) -> sb.append(String.format(Locale.ROOT, "; %s %d files %.2f MB stored, %.2f MB compressed", k, v[0], v[1] / 1048576.0,
						v[2] / 1048576.0)));
				return sb.toString();
			}
			return "not a jar (" + paths + ")";
		} catch (Exception e) {
			return "unreadable: " + e;
		}
	}

	/** The distinct models the client holds now (ships, gangplanks, props, doors, caravans), by a name each. */
	private static Map<BbModel, String> models() {
		Map<BbModel, String> out = new IdentityHashMap<>();
		for (ShipModels.Visual v : ShipModels.ALL) {
			BbModel m = ShipModels.get(v);
			if (m != null) {
				out.putIfAbsent(m, "ship " + v.type().id());
			}
			BbModel glow = ShipModels.glowModel(v);
			if (glow != null) {
				out.putIfAbsent(glow, "glow " + v.type().id());
			}
			BbModel plank = ShipModels.gangplank(v.type().baseId());
			if (plank != null) {
				out.putIfAbsent(plank, "gangplank " + v.type().baseId());
			}
		}
		for (TentType t : TentTypes.REGISTERED) {
			BbModel m = TentModels.get(t);
			if (m != null) {
				out.putIfAbsent(m, "prop " + t.id());
			}
			for (TentModels.Extra x : TentModels.extras(t)) {
				out.putIfAbsent(x.model(), "prop extra " + t.id());
			}
		}
		for (DoorType t : DoorTypes.ALL) {
			DoorModels.Loaded l = DoorModels.get(t);
			if (l != null) {
				out.putIfAbsent(l.model, "door " + t.id());
			}
		}
		for (CaravanType t : CaravanType.ALL) {
			CaravanModels.Body b = CaravanModels.body(t);
			if (b != null) {
				out.putIfAbsent(b.model(), "caravan " + t.id());
				if (b.lod() != null) {
					out.putIfAbsent(b.lod(), "caravan lod " + t.id());
				}
			}
			CaravanModels.Horse h = CaravanModels.horse();
			if (h != null) {
				out.putIfAbsent(h.model(), "horse");
				CaravanModels.Armor a = CaravanModels.armor(t, h);
				if (a != null) {
					out.putIfAbsent(a.fit().model, "armour " + t.id());
				}
			}
		}
		return out;
	}

	public static void run(ClientGameTestContext context, BiConsumer<Boolean, String> check, Consumer<String> log) {
		run(context, check, log, true);
	}

	/** {@code compare}: also the comparison within the run (nine more reloads: the benchmark alone, not the whole suite). */
	public static void run(ClientGameTestContext context, BiConsumer<Boolean, String> check, Consumer<String> log, boolean compare) {
		// ---- the jar and the start-up (once: the dedicated server's run shares this client)
		if (!startupLogged) {
			startupLogged = true;
			check.accept(true, "perf load jar: " + jar());
			double age = ManagementFactory.getRuntimeMXBean().getUptime() / 1000.0;
			long[] total = {0};
			String line = perReloader(LoadStats.applies(), 0, total);
			long[] prepTotal = {0};
			String prep = perReloader(LoadStats.prepares(), 0, prepTotal);
			List<String> pre = ModelPreload.reports();
			check.accept(true, String.format(Locale.ROOT,
					"perf load [start-up]: JVM up %.1f s at the first test tick; mod reloaders on the main thread %.0f ms (%s); off the main thread %.0f ms (%s); models read beforehand: %s",
					age, ms(total[0]), line, ms(prepTotal[0]), prep.isEmpty() ? "none" : prep, pre.isEmpty() ? "none" : pre.get(0)));
		}

		// ---- F3+T: the whole resource reload, timed from the main thread
		long[] times = new long[2];
		CompletableFuture<?> reload = context.computeOnClient(c -> {
			times[0] = System.nanoTime();
			return c.reloadResources().whenComplete((v, t) -> times[1] = System.nanoTime());
		});
		context.waitFor(c -> reload.isDone() && c.getOverlay() == null, 20 * 60 * 20);
		context.waitTicks(20);
		boolean ok = reload.isDone() && !reload.isCompletedExceptionally();
		long[] total = {0};
		String line = context.computeOnClient(c -> perReloader(LoadStats.applies(), -1, total));
		long[] prepTotal = {0};
		String prep = context.computeOnClient(c -> perReloader(LoadStats.prepares(), -1, prepTotal));
		List<String> pre = context.computeOnClient(c -> ModelPreload.reports());
		check.accept(ok, String.format(Locale.ROOT,
				"perf load [F3+T]: resource reload %.0f ms of wall time; mod reloaders on the main thread %.0f ms (%s); off the main thread %.0f ms (%s); models read beforehand: %s",
				ms(times[1] - times[0]), ms(total[0]), line, ms(prepTotal[0]), prep.isEmpty() ? "none" : prep, pre.isEmpty() ? "none" : pre.get(pre.size() - 1)));

		// ---- the comparison within this very run (the CI's timings vary from one run to the next): the same F3+T, in turn as
		// now and as in 1.48.1 (LoadStats.legacy: no lane, the faction textures made on the main thread), three times each, and
		// their medians (the models read are the jar's minified ones and share their arrays in both)
		String[] configs = {"now", "as in 1.48.1"};
		List<List<long[]>> ab = new ArrayList<>();
		int rounds = compare ? 3 : 0;
		for (int c = 0; c < configs.length; c++) {
			ab.add(new ArrayList<>());
		}
		for (int round = 0; round < rounds; round++) {
			for (int c = 0; c < configs.length; c++) {
				int cfg = c;
				context.runOnClient(cl -> LoadStats.legacy = cfg == 1);
				ab.get(c).add(reloadOnce(context));
			}
		}
		context.runOnClient(cl -> LoadStats.legacy = false);
		StringBuilder abLine = new StringBuilder();
		for (int c = 0; c < configs.length && rounds > 0; c++) {
			long[] wall = ab.get(c).stream().mapToLong(r -> r[0]).sorted().toArray();
			long[] main = ab.get(c).stream().mapToLong(r -> r[1]).sorted().toArray();
			abLine.append(c == 0 ? "" : "; ").append(String.format(Locale.ROOT, "%s %.0f ms (mod on the main thread %.0f ms; runs %s)", configs[c],
					ms(wall[wall.length / 2]), ms(main[main.length / 2]),
					ab.get(c).stream().map(r -> String.format(Locale.ROOT, "%.0f/%.0f", ms(r[0]), ms(r[1]))).toList()));
		}
		if (rounds > 0) {
			check.accept(true, "perf load [F3+T A/B]: medians of 3 resource reloads, wall time: " + abLine);
		}

		// ---- the models held and the heap
		Map<BbModel, String> models = context.computeOnClient(c -> models());
		long quads = 0;
		int baked = 0;
		for (BbModel m : models.keySet()) {
			quads += m.quadCount();
			baked += m.isBaked() ? 1 : 0;
		}
		double heap = context.computeOnClient(c -> heapMb());
		check.accept(!models.isEmpty(), String.format(Locale.ROOT, "perf load [memory]: %d distinct models held (%d faces, %d baked), heap used after GC %.1f MB",
				models.size(), quads, baked, heap));

		// ---- the first frame of the big models: their bake, timed here when it is not done yet
		List<String> bakes = new ArrayList<>();
		long bakeTotal = 0;
		int bakeCount = 0;
		Set<BbModel> seen = Collections.newSetFromMap(new IdentityHashMap<>());
		List<Map.Entry<BbModel, String>> big = new ArrayList<>();
		for (Map.Entry<BbModel, String> e : models.entrySet()) {
			if ((e.getValue().startsWith("ship ") || e.getValue().startsWith("caravan ")) && seen.add(e.getKey())) {
				big.add(e);
			}
		}
		big.sort((a, b) -> Integer.compare(b.getKey().quadCount(), a.getKey().quadCount()));
		for (Map.Entry<BbModel, String> e : big) {
			BbModel m = e.getKey();
			long n = context.computeOnClient(c -> {
				if (m.isBaked()) {
					return -1L;
				}
				long t0 = System.nanoTime();
				m.staticQuadCount();
				return System.nanoTime() - t0;
			});
			if (n < 0) {
				continue;
			}
			bakeTotal += n;
			bakeCount++;
			if (bakes.size() < 8) {
				bakes.add(String.format(Locale.ROOT, "%s %.1f ms (%d faces)", e.getValue(), ms(n), m.quadCount()));
			}
		}
		double heapBaked = context.computeOnClient(c -> heapMb());
		check.accept(true, String.format(Locale.ROOT, "perf load [bake]: %d big models baked in %.0f ms (%s); heap used after GC %.1f MB once they are", bakeCount,
				ms(bakeTotal), bakes.isEmpty() ? "all baked already" : String.join(", ", bakes), heapBaked));
		// ---- the models read beforehand (ModelPreload) are the very ones a fresh read gives: every ship, gangplank and door
		String same = context.computeOnClient(c -> sameAsFreshReads(c.getResourceManager()));
		check.accept(same.startsWith("all "), "perf load [same models]: " + same);
		log.accept("perf load: the models held " + models.size());
	}

	/** One F3+T: {its wall time, the mod's reloaders on the main thread}, in nanoseconds. */
	private static long[] reloadOnce(ClientGameTestContext context) {
		long[] times = new long[2];
		CompletableFuture<?> reload = context.computeOnClient(c -> {
			times[0] = System.nanoTime();
			return c.reloadResources().whenComplete((v, t) -> times[1] = System.nanoTime());
		});
		context.waitFor(c -> reload.isDone() && c.getOverlay() == null, 20 * 60 * 20);
		context.waitTicks(20);
		long[] total = {0};
		context.computeOnClient(c -> perReloader(LoadStats.applies(), -1, total));
		return new long[] {times[1] - times[0], total[0]};
	}

	/** A digest of everything a model draws: every face's corners, uv, normal and flags, in order, and its bones and animations. */
	private static long digest(BbModel m) {
		long[] h = {1125899906842597L};
		m.render(m.newPose(), new BbModel.QuadSink() {
			@Override
			public void quad(float[] p, float[] uv, float[] normal, boolean glow) {
				quad(p, uv, normal, glow, false, false);
			}

			@Override
			public void quad(float[] p, float[] uv, float[] normal, boolean glow, boolean lit) {
				quad(p, uv, normal, glow, lit, false);
			}

			@Override
			public void quad(float[] p, float[] uv, float[] normal, boolean glow, boolean lit, boolean twoSided) {
				for (float f : p) {
					h[0] = 31 * h[0] + Float.floatToIntBits(f);
				}
				for (float f : uv) {
					h[0] = 31 * h[0] + Float.floatToIntBits(f);
				}
				for (float f : normal) {
					h[0] = 31 * h[0] + Float.floatToIntBits(f);
				}
				h[0] = 31 * h[0] + (glow ? 1 : 0) + (lit ? 2 : 0) + (twoSided ? 4 : 0);
			}
		});
		return 31 * (31 * (31 * h[0] + m.bones.size()) + m.quadCount()) + m.animations.size();
	}

	/** A model read again from the resource manager, as its reloader reads it ({@code new BbModel(reader, split)}), or null. */
	private static BbModel fresh(net.minecraft.resource.ResourceManager manager, net.minecraft.util.Identifier id, BbModel.Split split) {
		var r = manager.getResource(id);
		if (r.isEmpty()) {
			return null;
		}
		try (java.io.Reader reader = r.get().getReader()) {
			return new BbModel(reader, split);
		} catch (Exception e) {
			return null;
		}
	}

	private static String sameAsFreshReads(net.minecraft.resource.ResourceManager manager) {
		int compared = 0;
		List<String> differ = new ArrayList<>();
		for (ShipModels.Visual v : ShipModels.ALL) {
			if (ShipModels.ghost(v) != null) {
				continue; // the very model of its base
			}
			BbModel held = ShipModels.get(v);
			fr.medievalships.core.ShipBoats.Spec boat = fr.medievalships.core.ShipBoats.of(v.type().id());
			BbModel.Split split = boat == null || boat.splitParent() == null ? null
					: new BbModel.Split(boat.splitParent(), boat.bone(), fr.medievalships.core.ShipBoats.SPLIT_PREFIX, fr.medievalships.core.ShipBoats.SPLIT_KEEP);
			BbModel again = fresh(manager, v.model(), split);
			if (held != null && again != null) {
				compared++;
				if (digest(held) != digest(again)) {
					differ.add("ship " + v.type().id());
				}
			}
			BbModel plank = ShipModels.gangplank(v.type().baseId());
			BbModel plankAgain = plank == null ? null : fresh(manager, fr.medievalships.MedievalShips.id("models/entity/gangplank_" + v.type().baseId() + ".bbmodel"), null);
			if (plank != null && plankAgain != null) {
				compared++;
				if (digest(plank) != digest(plankAgain)) {
					differ.add("gangplank " + v.type().baseId());
				}
			}
		}
		for (DoorType t : DoorTypes.ALL) {
			DoorModels.Loaded l = DoorModels.get(t);
			BbModel again = l == null ? null : fresh(manager, fr.medievalships.MedievalShips.id(t.model()), null);
			if (l != null && again != null) {
				compared++;
				if (digest(l.model) != digest(again)) {
					differ.add("door " + t.id());
				}
			}
		}
		return differ.isEmpty() ? "all " + compared + " models (ships, gangplanks, doors) draw exactly what a fresh read of their file draws"
				: differ.size() + " of " + compared + " models differ from a fresh read: " + differ;
	}
}
