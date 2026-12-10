package fr.medievalships.test;

import java.awt.image.BufferedImage;
import java.lang.management.ManagementFactory;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.function.BiConsumer;
import java.util.function.Consumer;

import javax.imageio.ImageIO;

import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestClientWorldContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;

import net.minecraft.client.MinecraftClient;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;

import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.client.render.CaravanPerf;
import fr.medievalships.client.render.CaravanRenderStats;
import fr.medievalships.client.render.RenderStats;
import fr.medievalships.client.render.Rendu149;
import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.JungleTypes;
import fr.medievalships.core.NecroTypes;
import fr.medievalships.core.SiegeAnimation;
import fr.medievalships.core.TentType;
import fr.medievalships.core.WreckTypes;
import fr.medievalships.core.caravan.CaravanType;

/**
 * 1.49.0 (team O2): the rendering bench of the whole mod, called from {@link PerfGameTest} (solo and dedicated server). The
 * three cameras of the harbour and the market measured again with every counter, then a place of its own (x 5600, z 600): the
 * ten caravans in a row with their horses and armours, thirty decorations behind them (necromantic, jungle, battlefield, the
 * siege engines in front with their animation looping) and a ship's wreck at the back, seen from five cameras. Each camera:
 * the frame time, the render thread's CPU time per frame and the memory it allocates per frame, with the mod's renderers
 * drawing as 1.49.0, as 1.48.1 ({@link Rendu149#legacy}) and without them ({@link RenderStats#skip}), the mod's vertex
 * emission, its quads, furniture blocks and cells; the paired captures of the two ways, the world frozen, compared pixel by
 * pixel (with the noise of two captures of the same way); in solo, a profile of the render thread (Java Flight Recorder:
 * where its CPU samples and its allocations fall in the mod's code). Numbers only, no threshold but the picture's (the CI
 * draws with llvmpipe).
 */
final class RenduPerfGameTest {
	private static final int X = 5600, Z = 600, GROUND = -60, Y = GROUND + 1;
	/** The row of caravans, the four rows of decorations (14 apart, eight columns 14 apart), the wreck. */
	private static final double ROW_Z = Z + 10.5;
	private static final int DECOR_Z = Z + 30, DECOR_STEP = 14, COLUMNS = 8, ROWS = 4, WRECK_X = X + 24, WRECK_Z = Z + 104;
	/** Frames measured per camera (or the wall-clock limit) and the length of a profile (ticks). */
	private static final int FRAMES = 150;
	private static final long FRAME_MILLIS = 4500;
	/** Each way drawn this long before a camera's measures (the JIT, the chunks around the camera), not measured. */
	private static final long WARM_MILLIS = 2500;
	private static final int PROFILE_TICKS = 100;
	/**
	 * The tests against the view of the last measure: {frames, cells, culled cells, quads tested one by one, cells inside,
	 * rigid groups, groups inside, groups out of view} (render thread counters, {@link RenderStats}).
	 */
	private static long[] tests = new long[8];

	private RenduPerfGameTest() {
	}

	private static ServerPlayerEntity player(MinecraftServer srv) {
		return srv.getPlayerManager().getPlayerList().get(0);
	}

	/** Bytes allocated so far by a thread (HotSpot), or -1 when the JVM cannot tell. */
	static long allocated(long threadId) {
		try {
			var bean = (com.sun.management.ThreadMXBean) ManagementFactory.getThreadMXBean();
			if (!bean.isThreadAllocatedMemorySupported()) {
				return -1;
			}
			if (!bean.isThreadAllocatedMemoryEnabled()) {
				bean.setThreadAllocatedMemoryEnabled(true);
			}
			return bean.getThreadAllocatedBytes(threadId);
		} catch (Throwable t) {
			return -1;
		}
	}

	/** CPU time used so far by a thread (nanoseconds), or -1 when the JVM cannot tell. */
	static long cpu(long threadId) {
		try {
			var bean = ManagementFactory.getThreadMXBean();
			if (!bean.isThreadCpuTimeSupported()) {
				return -1;
			}
			if (!bean.isThreadCpuTimeEnabled()) {
				bean.setThreadCpuTimeEnabled(true);
			}
			return bean.getThreadCpuTime(threadId);
		} catch (Throwable t) {
			return -1;
		}
	}

	/** One way of drawing the current view, measured: the frames, the counters, the render thread's CPU and allocations. */
	record Measure(long frames, double frameMs, double cpuMs, double emitMs, long quads, long furniture, long cells, long culled, double allocMb,
			double caravanMs, double caravanQuads, long outside, long blocksOutside) {
		static Measure of(long[] s, double[] caravans) {
			long n = Math.max(1, s[0]);
			return new Measure(s[0], s[1] / 1e6 / n, s[7] < 0 ? -1 : s[7] / 1e6 / n, s[2] / 1e6 / n, s[3] / n, s[4] / n, s[5] / n, s[6] / n,
					s[8] < 0 ? -1 : s[8] / 1048576.0 / n, caravans[1], caravans[3], s[9] / n, s[10] / n);
		}

		/** Two measures of the same way as one (each value weighted by its frames). */
		static Measure mean(Measure a, Measure b) {
			double fa = a.frames, fb = b.frames, n = Math.max(1, fa + fb);
			java.util.function.ToDoubleBiFunction<Double, Double> w = (x, y) -> (x * fa + y * fb) / n;
			return new Measure(a.frames + b.frames, w.applyAsDouble(a.frameMs, b.frameMs), a.cpuMs < 0 || b.cpuMs < 0 ? -1 : w.applyAsDouble(a.cpuMs, b.cpuMs),
					w.applyAsDouble(a.emitMs, b.emitMs), Math.round(w.applyAsDouble((double) a.quads, (double) b.quads)),
					Math.round(w.applyAsDouble((double) a.furniture, (double) b.furniture)), Math.round(w.applyAsDouble((double) a.cells, (double) b.cells)),
					Math.round(w.applyAsDouble((double) a.culled, (double) b.culled)),
					a.allocMb < 0 || b.allocMb < 0 ? -1 : w.applyAsDouble(a.allocMb, b.allocMb), w.applyAsDouble(a.caravanMs, b.caravanMs),
					w.applyAsDouble(a.caravanQuads, b.caravanQuads), Math.round(w.applyAsDouble((double) a.outside, (double) b.outside)),
					Math.round(w.applyAsDouble((double) a.blocksOutside, (double) b.blocksOutside)));
		}
	}

	/**
	 * Measures frames from the current camera: {frames, frameNanos, emitNanos, quads, furniture blocks, cells, culled cells,
	 * render thread CPU nanoseconds, bytes allocated by the render thread, quads and blocks skipped out of view}; the mod's
	 * renderers on or off, drawing as 1.49.0 or as 1.48.1 ({@link Rendu149#legacy}).
	 */
	static Measure frames(ClientGameTestContext context, boolean withMod, boolean legacy) {
		return frames(context, withMod, legacy, FRAME_MILLIS);
	}

	/** Same, for {@code millis} at most. */
	static Measure frames(ClientGameTestContext context, boolean withMod, boolean legacy, long millis) {
		long thread = context.computeOnClient(c -> Thread.currentThread().threadId());
		context.runOnClient(c -> {
			RenderStats.skip = !withMod;
			Rendu149.legacy(legacy);
			RenderStats.reset();
		});
		context.waitTicks(5); // the toggle settles
		context.runOnClient(c -> {
			RenderStats.reset();
			CaravanRenderStats.reset();
		});
		long a0 = allocated(thread), c0 = cpu(thread);
		long start = System.currentTimeMillis();
		long[] s;
		do {
			context.waitTick();
			s = context.computeOnClient(c -> RenderStats.snapshot());
		} while (s[0] < FRAMES && System.currentTimeMillis() - start < millis);
		long a1 = allocated(thread), c1 = cpu(thread);
		double[] caravans = context.computeOnClient(c -> CaravanRenderStats.summary());
		long[] out = context.computeOnClient(c -> new long[] {RenderStats.quadsOutside, RenderStats.blocksOutside, RenderStats.quadsTested,
				RenderStats.cellsInside, RenderStats.groups, RenderStats.groupsInside, RenderStats.groupsOutside});
		tests = new long[] {s[0], s[5], s[6], out[2], out[3], out[4], out[5], out[6]};
		context.runOnClient(c -> {
			RenderStats.skip = false;
			Rendu149.legacy(false);
		});
		return Measure.of(new long[] {s[0], s[1], s[2], s[3], s[4], s[5], s[6], c0 < 0 || c1 < 0 ? -1 : c1 - c0, a0 < 0 || a1 < 0 ? -1 : a1 - a0, out[0],
				out[1]}, caravans);
	}

	private static double gain(double now, double before) {
		return before > 0 ? 100 * (now / before - 1) : 0;
	}

	/**
	 * One camera: drawn as 1.49.0, as 1.48.1 and without the mod's renderers, two PASS lines; the paired captures of the
	 * two ways; in solo, a profile of the render thread as 1.49.0.
	 */
	static void camera(ClientGameTestContext context, TestServerContext server, boolean solo, String name, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot) {
		// both ways drawn a while first (the JIT, the chunks around the camera), then measured as 1.49.0, 1.48.1, without,
		// 1.48.1, 1.49.0: a drift during the camera's measures weighs the same on both ways
		frames(context, true, false, WARM_MILLIS);
		frames(context, true, true, WARM_MILLIS);
		Measure with1 = frames(context, true, false), old1 = frames(context, true, true);
		Measure without = frames(context, false, false);
		Measure old2 = frames(context, true, true), with2 = frames(context, true, false);
		long[] t = tests; // with2's (1.49.0)
		long tn = Math.max(1, t[0]);
		log.accept(String.format(Locale.ROOT,
				"perf tests 1.49 [%s]: %d quads tested one by one per frame; %d mesh cells (%d culled, %d inside, %d cut by the view); %d rigid groups "
						+ "(%d out of view, %d inside, %d cut by the view)",
				name, t[3] / tn, t[1] / tn, t[2] / tn, t[4] / tn, (t[1] - t[2] - t[4]) / tn, t[5] / tn, t[7] / tn, t[6] / tn, (t[5] - t[6] - t[7]) / tn));
		Measure with = Measure.mean(with1, with2), old = Measure.mean(old1, old2);
		check.accept(true, String.format(Locale.ROOT,
				"perf client 1.49 [%s]: %d + %d frames, frame %.1f ms with the mod's renderers vs %.1f without; render thread CPU %.2f vs %.2f ms/frame "
						+ "(%.2f attributable); mod vertex emission %.2f ms/frame; %d quads + %d furniture blocks per frame, %d mesh cells (%d culled); "
						+ "%.3f vs %.3f MB/frame allocated on the render thread (%.3f attributable); caravans %.2f ms/frame, %.0f quads",
				name, with.frames(), without.frames(), with.frameMs(), without.frameMs(), with.cpuMs(), without.cpuMs(), with.cpuMs() - without.cpuMs(),
				with.emitMs(), with.quads(), with.furniture(), with.cells(), with.culled(), with.allocMb(), without.allocMb(),
				with.allocMb() - without.allocMb(), with.caravanMs(), with.caravanQuads()));
		double cpuNew = with.cpuMs() - without.cpuMs(), cpuOld = old.cpuMs() - without.cpuMs();
		double allocNew = with.allocMb() - without.allocMb(), allocOld = old.allocMb() - without.allocMb();
		check.accept(true, String.format(Locale.ROOT,
				"perf rendu 1.49 [%s]: 1.49.0 vs 1.48.1: render thread CPU attributable %.2f vs %.2f ms/frame (%+.0f%%); %d vs %d quads per frame (%+.0f%%, "
						+ "%d out of view skipped); %d vs %d furniture blocks (%d out of view); mod vertex emission %.2f vs %.2f ms/frame; caravans %.2f vs "
						+ "%.2f ms/frame; %.3f vs %.3f MB/frame allocated (attributable); frame %.1f vs %.1f ms (%.1f without)",
				name, cpuNew, cpuOld, gain(cpuNew, cpuOld), with.quads(), old.quads(), gain(with.quads(), old.quads()), with.outside(), with.furniture(),
				old.furniture(), with.blocksOutside(), with.emitMs(), old.emitMs(), with.caravanMs(), old.caravanMs(), allocNew, allocOld, with.frameMs(),
				old.frameMs(), without.frameMs()));
		paired(context, server, name, check, log, shot);
		if (solo) {
			profile(context, name, log);
		}
	}

	/** Puts the camera at (ex, ey, ez) looking at (tx, ty, tz), lets it settle, takes a capture and measures. */
	static void view(ClientGameTestContext context, TestServerContext server, boolean solo, String name, double ex, double ey, double ez, double tx,
			double ty, double tz, BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot) {
		view(context, server, solo, name, 20, ex, ey, ez, tx, ty, tz, check, log, shot);
	}

	/** The same, letting it settle {@code settle} ticks (a wreck's model and textures are made when it is first drawn). */
	static void view(ClientGameTestContext context, TestServerContext server, boolean solo, String name, int settle, double ex, double ey, double ez,
			double tx, double ty, double tz, BiConsumer<Boolean, String> check, Consumer<String> log, Consumer<String> shot) {
		JungleGameTest.look(server, ex, ey, ez, tx, ty, tz);
		context.waitTicks(settle);
		shot.accept("perf149_" + name);
		camera(context, server, solo, name, check, log, shot);
	}

	// ------------------------------------------------------------------ the paired captures (the same picture)

	/**
	 * Two captures compared pixel by pixel: {share of the pixels that differ at all, share that differ by more than a rounding
	 * (a sum of 48 over the three channels), the largest difference (sum over the channels)}; {1, 1, 765} when one is missing.
	 */
	static double[] difference(Path a, Path b) {
		try {
			BufferedImage x = ImageIO.read(a.toFile()), y = ImageIO.read(b.toFile());
			if (x == null || y == null || x.getWidth() != y.getWidth() || x.getHeight() != y.getHeight()) {
				return new double[] {1, 1, 765};
			}
			long any = 0, over = 0, n = (long) x.getWidth() * x.getHeight();
			int max = 0;
			for (int j = 0; j < x.getHeight(); j++) {
				for (int i = 0; i < x.getWidth(); i++) {
					int p = x.getRGB(i, j), q = y.getRGB(i, j);
					int d = Math.abs((p >> 16 & 255) - (q >> 16 & 255)) + Math.abs((p >> 8 & 255) - (q >> 8 & 255)) + Math.abs((p & 255) - (q & 255));
					if (d > 0) {
						any++;
					}
					if (d > 48) {
						over++;
					}
					max = Math.max(max, d);
				}
			}
			return new double[] {any / (double) n, over / (double) n, max};
		} catch (Exception e) {
			return new double[] {1, 1, 765};
		}
	}

	/**
	 * The same view drawn as 1.49.0, as 1.48.1, then as 1.49.0 again, the world frozen ({@code tick freeze}, the caravans'
	 * clock {@link CaravanPerf#testTime}, the particles minimal): the share of the pixels that differ between the two ways,
	 * and between the two captures of 1.49.0 (what changes without any switch: the noise). Logged and checked (no more than
	 * the 1.45.0 bench's 0.5 % of pixels beyond a rounding).
	 */
	static void paired(ClientGameTestContext context, TestServerContext server, String name, BiConsumer<Boolean, String> check, Consumer<String> log,
			Consumer<String> shot) {
		Object particles = context.computeOnClient(mc -> mc.options.getParticles().getValue());
		context.runOnClient(mc -> mc.options.getParticles().setValue(net.minecraft.particle.ParticlesMode.values()[2]));
		context.waitTicks(30); // the particles already flying die out
		server.runCommand("tick freeze");
		context.runOnClient((MinecraftClient c) -> CaravanPerf.testTime = 12.5);
		context.waitTicks(10);
		shot.accept("perf149_" + name + "_apres");
		Path after = DryWaterGameTest.lastScreenshot;
		context.runOnClient((MinecraftClient c) -> Rendu149.legacy(true));
		context.waitTicks(6);
		shot.accept("perf149_" + name + "_avant");
		Path before = DryWaterGameTest.lastScreenshot;
		context.runOnClient((MinecraftClient c) -> Rendu149.legacy(false));
		context.waitTicks(6);
		shot.accept("perf149_" + name + "_bruit");
		Path again = DryWaterGameTest.lastScreenshot;
		context.runOnClient((MinecraftClient c) -> CaravanPerf.testTime = Double.NaN);
		server.runCommand("tick unfreeze");
		context.runOnClient(mc -> mc.options.getParticles().setValue((net.minecraft.particle.ParticlesMode) particles));
		double[] d = before == null || after == null ? new double[] {1, 1, 765} : difference(before, after);
		double[] noise = after == null || again == null ? new double[] {1, 1, 765} : difference(after, again);
		log.accept(String.format(Locale.ROOT,
				"perf image 1.49 [%s]: 1.48.1 vs 1.49.0, %.4f %% of the pixels differ (%.4f %% beyond a rounding, the largest by %.0f); 1.49.0 twice "
						+ "(the noise): %.4f %% (%.4f %%, %.0f)",
				name, 100 * d[0], 100 * d[1], d[2], 100 * noise[0], 100 * noise[1], noise[2]));
		check.accept(d[1] < 0.005, String.format(Locale.ROOT, "perf image 1.49 [%s]: the picture does not change (%.4f %% of the pixels beyond a rounding)",
				name, 100 * d[1]));
	}

	// ------------------------------------------------------------------ the profile (Java Flight Recorder)

	private static String shortName(String cls) {
		int dot = cls.lastIndexOf('.');
		return dot < 0 ? cls : cls.substring(dot + 1);
	}

	private static boolean modFrame(String cls) {
		return cls.startsWith("fr.medievalships.") && !cls.startsWith("fr.medievalships.test.");
	}

	private static String top(Map<String, long[]> counts, long total, int n) {
		List<Map.Entry<String, long[]>> list = new ArrayList<>(counts.entrySet());
		list.sort((a, b) -> Long.compare(b.getValue()[0], a.getValue()[0]));
		StringBuilder sb = new StringBuilder();
		for (int i = 0; i < Math.min(n, list.size()); i++) {
			if (i > 0) {
				sb.append(", ");
			}
			sb.append(list.get(i).getKey()).append(' ').append(String.format(Locale.ROOT, "%.1f%%", 100.0 * list.get(i).getValue()[0] / Math.max(1, total)));
		}
		return sb.toString();
	}

	/**
	 * A profile of the render thread from the current camera, the mod's renderers on: the Java Flight Recorder's execution
	 * samples (every 2 ms, Java code only: the time in the graphics driver is not sampled) and allocation samples over
	 * {@link #PROFILE_TICKS} ticks, summed by the first frame of the mod's code in each stack (what of the mod the time or
	 * the memory goes to), by every method of the mod in the stack (inclusive), and by the leaf (where the time is really
	 * spent under the mod's code). The first allocation sample of the thread is left out (it carries all the thread
	 * allocated before the recording). Logged, never checked; nothing when the recorder is not available.
	 */
	static void profile(ClientGameTestContext context, String name, Consumer<String> log) {
		try {
			String threadName = context.computeOnClient(c -> Thread.currentThread().getName());
			jdk.jfr.Recording rec = new jdk.jfr.Recording();
			rec.enable("jdk.ExecutionSample").withPeriod(Duration.ofMillis(2));
			rec.enable("jdk.ObjectAllocationSample").with("throttle", "2000/s");
			rec.start();
			context.waitTicks(PROFILE_TICKS);
			rec.stop();
			Path file = Files.createTempFile("medievalships-perf-" + name, ".jfr");
			rec.dump(file);
			rec.close();
			List<jdk.jfr.consumer.RecordedEvent> events = jdk.jfr.consumer.RecordingFile.readAllEvents(file);
			Files.deleteIfExists(file);
			Map<String, long[]> first = new HashMap<>(), inclusive = new HashMap<>(), leaf = new HashMap<>(), alloc = new HashMap<>();
			Map<String, long[]> allocClass = new HashMap<>();
			long samples = 0, modSamples = 0, allocTotal = 0, allocMod = 0;
			List<jdk.jfr.consumer.RecordedEvent> allocations = new ArrayList<>();
			for (jdk.jfr.consumer.RecordedEvent e : events) {
				String type = e.getEventType().getName();
				boolean cpu = "jdk.ExecutionSample".equals(type);
				if (!cpu && !"jdk.ObjectAllocationSample".equals(type)) {
					continue;
				}
				jdk.jfr.consumer.RecordedThread t = cpu ? e.getThread("sampledThread") : e.getThread();
				if (t == null || !threadName.equals(t.getJavaName())) {
					continue;
				}
				if (!cpu) {
					allocations.add(e);
					continue;
				}
				samples++;
				String[] where = where(e.getStackTrace());
				if (where == null) {
					continue;
				}
				modSamples++;
				first.computeIfAbsent(where[0], k -> new long[1])[0]++;
				for (int i = 2; i < where.length; i++) {
					inclusive.computeIfAbsent(where[i], x -> new long[1])[0]++;
				}
				leaf.computeIfAbsent(where[1], k -> new long[1])[0]++;
			}
			allocations.sort((a, b) -> a.getStartTime().compareTo(b.getStartTime()));
			for (int i = 1; i < allocations.size(); i++) {
				jdk.jfr.consumer.RecordedEvent e = allocations.get(i);
				long weight = e.getLong("weight");
				allocTotal += weight;
				String[] where = where(e.getStackTrace());
				if (where == null) {
					continue;
				}
				allocMod += weight;
				alloc.computeIfAbsent(where[0], k -> new long[1])[0] += weight;
				jdk.jfr.consumer.RecordedClass oc = e.getClass("objectClass");
				String what = oc == null ? "?" : shortName(oc.getName());
				allocClass.computeIfAbsent(where[0] + " " + what, k -> new long[1])[0] += weight;
			}
			log.accept(String.format(Locale.ROOT, "perf profile [%s]: %d render thread samples, %d (%.1f%%) in the mod's code; by first mod frame: %s", name,
					samples, modSamples, 100.0 * modSamples / Math.max(1, samples), top(first, samples, 14)));
			log.accept(String.format(Locale.ROOT, "perf profile [%s] inclusive: %s", name, top(inclusive, samples, 14)));
			log.accept(String.format(Locale.ROOT, "perf profile [%s] leaves under the mod: %s", name, top(leaf, samples, 12)));
			log.accept(String.format(Locale.ROOT, "perf profile [%s] allocations: %.1f MB sampled weight on the render thread, %.1f MB (%.1f%%) under the mod; "
					+ "by first mod frame: %s; by object: %s", name, allocTotal / 1048576.0, allocMod / 1048576.0, 100.0 * allocMod / Math.max(1, allocTotal),
					top(alloc, allocTotal, 14), top(allocClass, allocTotal, 14)));
		} catch (Throwable t) {
			log.accept("perf profile [" + name + "]: not available (" + t + ")");
		}
	}

	/** A sample's stack: {first frame of the mod with its line, the leaf, every method of the mod...}; null when no mod frame. */
	private static String[] where(jdk.jfr.consumer.RecordedStackTrace st) {
		if (st == null) {
			return null;
		}
		String firstMod = null, leafName = null;
		Set<String> seen = new LinkedHashSet<>();
		for (jdk.jfr.consumer.RecordedFrame f : st.getFrames()) {
			jdk.jfr.consumer.RecordedMethod m = f.getMethod();
			if (m == null || m.getType() == null) {
				continue;
			}
			String cls = m.getType().getName();
			if (leafName == null) {
				leafName = shortName(cls) + "." + m.getName();
			}
			if (modFrame(cls)) {
				String key = shortName(cls) + "." + m.getName();
				if (firstMod == null) {
					firstMod = key + ":" + f.getLineNumber();
				}
				seen.add(key);
			}
		}
		if (firstMod == null) {
			return null;
		}
		List<String> out = new ArrayList<>();
		out.add(firstMod);
		out.add(leafName);
		out.addAll(seen);
		return out.toArray(new String[0]);
	}

	// ------------------------------------------------------------------ the place of 1.49.0

	/** The decorations of the place: the siege engines first (row 0, their animation looping), then the others. */
	private static List<TentType> decorations() {
		List<TentType> engines = new ArrayList<>(), others = new ArrayList<>();
		Set<String> models = new HashSet<>();
		for (TentType t : BatailleTypes.ALL) {
			if (!BatailleTypes.available(t) || !models.add(t.model())) {
				continue;
			}
			if (!BatailleTypes.clips(t).isEmpty()) {
				if (engines.size() < COLUMNS) {
					engines.add(t);
				}
			} else if (others.size() < 8) {
				others.add(t);
			}
		}
		models.clear();
		int necro = 0;
		for (TentType t : NecroTypes.ALL) {
			if (necro < 10 && models.add(t.model())) {
				others.add(t);
				necro++;
			}
		}
		int jungle = 0;
		for (TentType t : JungleTypes.ALL) {
			if (jungle < 6 && models.add(t.model())) {
				others.add(t);
				jungle++;
			}
		}
		List<TentType> out = new ArrayList<>(engines);
		while (out.size() % COLUMNS != 0) {
			out.add(null); // the first row is the engines' alone
		}
		out.addAll(others);
		return out.subList(0, Math.min(out.size(), COLUMNS * ROWS));
	}

	private static int slotX(int i) {
		return X - (COLUMNS - 1) * DECOR_STEP / 2 + (i % COLUMNS) * DECOR_STEP;
	}

	private static int slotZ(int i) {
		return DECOR_Z + (i / COLUMNS) * DECOR_STEP;
	}

	private static String family(TentType t) {
		return t.isBataille() ? "bataille" : t.isJungle() ? "jungle" : t.isWreck() ? "epave" : "necro";
	}

	/** Is there a block with its block entity at (x, Y, z) (a decoration placed there)? */
	private static boolean anchored(TestServerContext server, int x, int z) {
		return server.computeOnServer(srv -> srv.getOverworld().getBlockEntity(new net.minecraft.util.math.BlockPos(x, Y, z)) != null);
	}

	/** The place of 1.49.0, its four cameras, its cleanup. */
	static void run(ClientGameTestContext context, TestServerContext server, TestClientWorldContext world, BiConsumer<Boolean, String> check,
			Consumer<String> log, Consumer<String> shot) {
		boolean solo = !server.computeOnServer(srv -> srv.isDedicated());
		server.runCommand("ride @p dismount");
		server.runCommand("gamemode spectator @a");
		server.runCommand(String.format(Locale.ROOT, "tp @p %d %d %d 0 30", X, GROUND + 12, Z - 10));
		server.runCommand(String.format(Locale.ROOT, "forceload add %d %d %d %d", X - 70, Z - 20, X + 70, WRECK_Z + 30));
		context.waitTicks(40);
		server.runCommand(String.format(Locale.ROOT, "kill @e[type=!player,x=%d,y=%d,z=%d,dx=140,dy=40,dz=%d]", X - 70, GROUND - 5, Z - 20, WRECK_Z + 50 - Z));
		for (int z = Z - 20; z <= WRECK_Z + 28; z += 16) {
			int z1 = Math.min(WRECK_Z + 28, z + 15);
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d stone", X - 66, GROUND - 2, z, X + 66, GROUND, z1));
			server.runCommand(String.format(Locale.ROOT, "fill %d %d %d %d %d %d air", X - 66, GROUND + 1, z, X + 66, GROUND + 14, z1));
		}
		world.waitForChunksRender();
		context.waitTicks(10);
		// the decorations, every one placed facing south
		List<TentType> decor = decorations();
		int placed = 0, engines = 0, animated = 0;
		List<String> refused = new ArrayList<>();
		for (int i = 0; i < decor.size(); i++) {
			TentType t = decor.get(i);
			if (t == null) {
				continue;
			}
			int x = slotX(i), z = slotZ(i);
			String fam = family(t);
			server.runCommand(String.format(Locale.ROOT, "%s place %s %d %d %d south", fam, t.id(), x, Y, z));
			if (anchored(server, x, z)) {
				placed++;
			} else {
				refused.add(t.id());
			}
			List<SiegeAnimation.Clip> clips = t.isBataille() ? BatailleTypes.clips(t) : List.of();
			if (!clips.isEmpty()) {
				engines++;
				server.runCommand(String.format(Locale.ROOT, "bataille anim %d %d %d %s boucle", x, Y, z, clips.get(0).name()));
				animated++;
			}
		}
		// a ship's wreck at the back, along the place (facing east, it lies westwards from its anchor)
		TentType wreck = null;
		for (TentType t : WreckTypes.ALL) {
			if (WreckTypes.available(t) && WreckTypes.shipOf(t) != null && "galleon".equals(WreckTypes.shipOf(t).id())) {
				wreck = t;
				break;
			}
		}
		boolean wreckPlaced = false;
		if (wreck != null) {
			server.runCommand(String.format(Locale.ROOT, "epave place %s %d %d %d east", wreck.id(), WRECK_X, Y, WRECK_Z));
			wreckPlaced = anchored(server, WRECK_X, WRECK_Z);
		}
		// the ten caravans in a row, facing south, their horses in front
		List<CaravanType> types = CaravanType.ALL;
		int caravans = server.computeOnServer(srv -> {
			int n = 0;
			for (int i = 0; i < types.size(); i++) {
				double x = X + 0.5 + (i - (types.size() - 1) / 2.0) * 3.4;
				if (CaravanManager.summonAt(player(srv), types.get(i), srv.getOverworld(), x, Y, ROW_Z, 0f, true).ok()) {
					n++;
				}
			}
			return n;
		});
		log.accept(String.format(Locale.ROOT, "perf 1.49 place: %d decorations placed (%d siege engines, %d animated), refused %s; wreck %s placed %s; %d caravans",
				placed, engines, animated, refused, wreck == null ? "none" : wreck.id(), wreckPlaced, caravans));
		check.accept(placed >= decor.size() / 2 && caravans == types.size(), String.format(Locale.ROOT,
				"perf 1.49 place: the decorations (%d placed) and the %d caravans (%d) are in place", placed, types.size(), caravans));
		world.waitForChunksRender();
		context.waitTicks(60); // the models are read and baked, the wreck's textures made
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = true);

		// ---- the four cameras
		// the caravans from 13 blocks, their horses towards the camera (the view of the caravans' own measure, 1.45.0)
		view(context, server, solo, "caravanes", X + 0.5, Y + 2.0, ROW_Z + 13, X + 0.5, Y + 1.8, ROW_Z, check, log, shot);
		// the siege engines from above the caravans' horses, their animation looping
		view(context, server, solo, "siege", X + 0.5, Y + 9, DECOR_Z - 8, X + 0.5, Y + 1.5, DECOR_Z + 3, check, log, shot);
		// the five siege engines from above the end of the row of caravans, their animation looping
		view(context, server, solo, "engins", slotX(2) + 0.5, Y + 12, DECOR_Z - 18, slotX(2) + 0.5, Y + 1.5, DECOR_Z + 4, check, log, shot);
		// the decorations from the south end of the place, over it (the wreck behind the camera)
		view(context, server, solo, "decorations", X + 0.5, Y + 7, slotZ(COLUMNS * ROWS - 1) + 16, X + 0.5, Y + 1, DECOR_Z + DECOR_STEP, check, log, shot);
		// the wreck from the east (made when first drawn: a longer wait)
		view(context, server, solo, "epave", 80, X + 34, Y + 12, WRECK_Z + 26, X, Y + 3, WRECK_Z, check, log, shot);

		// ---- cleanup
		context.runOnClient((MinecraftClient c) -> c.options.hudHidden = false);
		server.computeOnServer(srv -> {
			CaravanManager.dismiss(player(srv).getUuid(), "renvoi");
			return null;
		});
		for (int i = 0; i < decor.size(); i++) {
			if (decor.get(i) != null) {
				server.runCommand(String.format(Locale.ROOT, "%s remove %d %d %d", family(decor.get(i)), slotX(i), Y, slotZ(i)));
			}
		}
		if (wreckPlaced) {
			server.runCommand(String.format(Locale.ROOT, "epave remove %d %d %d", WRECK_X, Y, WRECK_Z));
		}
		server.runCommand("kill @e[type=minecraft:item]");
		context.waitTicks(5);
		server.runCommand(String.format(Locale.ROOT, "forceload remove %d %d %d %d", X - 70, Z - 20, X + 70, WRECK_Z + 30));
	}
}
