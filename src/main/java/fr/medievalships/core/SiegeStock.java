package fr.medievalships.core;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * The interactive ammunition stocks (1.41.0): the pile of stone balls ({@code bataille_tas_boulets}), the ammunition
 * stockpile ({@code bataille_stock_projectiles}: stone balls or great bolts depending on the zone clicked) and the stocks of
 * the war tents, from their descriptor's {@code "stocks"}: {@code [{"ammo": "boulet"|"fleche", "box": [x0,y0,z0,x1,y1,z1],
 * "bones": ["stock_boulet_0", ...]}]} ({@link Zone}: the box in model-local blocks, the bones in the order they disappear).
 * Plain Java: each placed stock keeps one {@link Counter} per zone (its block entity saves them): {@code illimite} (never
 * empties) or {@code limite} (as many as its bones, or the config's count without bones; a bone hidden per ammunition taken;
 * 0: empty), with an optional resupply (one more every {@code interval} ticks, off by default for a limited stock).
 */
public final class SiegeStock {
	/** A stock's mode. */
	public enum Mode {
		ILLIMITE("illimite"), LIMITE("limite");

		private final String key;

		Mode(String key) {
			this.key = key;
		}

		public String key() {
			return key;
		}

		public static Mode of(String s) {
			String v = s == null ? "" : s.trim().toLowerCase(Locale.ROOT).replace('é', 'e');
			for (Mode m : values()) {
				if (m.key.equals(v)) {
					return m;
				}
			}
			return null;
		}
	}

	/** One zone of a stock: what it gives, where it is clicked (model-local blocks), its bones in the order they disappear. */
	public record Zone(SiegeEngine.Ammo ammo, TentType.Box box, List<String> bones) {
	}

	/** How many a limited stock without bones holds by default (the config may say otherwise). */
	public static final int DEFAULT_COUNT = 6;
	/** The most a stock may hold. */
	public static final int MAX_COUNT = 999;

	private SiegeStock() {
	}

	/**
	 * The zones of a descriptor's {@code "stocks"} (empty without it); a malformed zone (no ammunition, no box of six numbers)
	 * is skipped, never an error.
	 */
	public static List<Zone> parse(JsonObject descriptor) {
		List<Zone> out = new ArrayList<>();
		if (descriptor == null || !descriptor.has("stocks") || !descriptor.get("stocks").isJsonArray()) {
			return out;
		}
		for (JsonElement e : descriptor.getAsJsonArray("stocks")) {
			try {
				if (!e.isJsonObject()) {
					continue;
				}
				JsonObject o = e.getAsJsonObject();
				SiegeEngine.Ammo ammo = SiegeEngine.Ammo.of(o.has("ammo") ? o.get("ammo").getAsString() : null);
				if (ammo == null || !o.has("box") || !o.get("box").isJsonArray() || o.getAsJsonArray("box").size() != 6) {
					continue;
				}
				JsonArray b = o.getAsJsonArray("box");
				double[] v = new double[6];
				for (int i = 0; i < 6; i++) {
					v[i] = b.get(i).getAsDouble();
				}
				TentType.Box box = new TentType.Box(Math.min(v[0], v[3]), Math.min(v[1], v[4]), Math.min(v[2], v[5]), Math.max(v[0], v[3]),
						Math.max(v[1], v[4]), Math.max(v[2], v[5]));
				List<String> bones = new ArrayList<>();
				if (o.has("bones") && o.get("bones").isJsonArray()) {
					for (JsonElement n : o.getAsJsonArray("bones")) {
						if (n.isJsonPrimitive() && !n.getAsString().isBlank()) {
							bones.add(n.getAsString().trim());
						}
					}
				}
				out.add(new Zone(ammo, box, List.copyOf(bones)));
			} catch (RuntimeException ex) {
				// skipped
			}
		}
		return out;
	}

	/**
	 * The zones of a battlefield key while its descriptor has no {@code "stocks"}: the pile of stone balls is one zone of
	 * stone balls over its whole extent, the stockpile two zones (stone balls on its left half, bolts on its right half);
	 * empty for any other key.
	 */
	public static List<Zone> defaults(String key, TentType.Box extent) {
		if (extent == null) {
			return List.of();
		}
		if ("tas_boulets".equals(key)) {
			return List.of(new Zone(SiegeEngine.Ammo.BOULET, extent, List.of()));
		}
		if ("stock_projectiles".equals(key)) {
			double mid = (extent.x0() + extent.x1()) / 2;
			return List.of(new Zone(SiegeEngine.Ammo.BOULET, new TentType.Box(extent.x0(), extent.y0(), extent.z0(), mid, extent.y1(), extent.z1()), List.of()),
					new Zone(SiegeEngine.Ammo.FLECHE, new TentType.Box(mid, extent.y0(), extent.z0(), extent.x1(), extent.y1(), extent.z1()), List.of()));
		}
		return List.of();
	}

	/** How many a limited zone holds when full: its bones, or {@code fallback} without bones. */
	public static int capacity(Zone zone, int fallback) {
		return zone.bones().isEmpty() ? Math.max(1, Math.min(MAX_COUNT, fallback)) : zone.bones().size();
	}

	/**
	 * One zone's stock on a placed stock: its mode, how many are left and how many it holds full, its resupply (on or off,
	 * the interval in ticks) and the tick of its last change. Server side, saved by the block entity.
	 */
	public static final class Counter {
		public Mode mode = Mode.ILLIMITE;
		public int count;
		public int capacity;
		public boolean resupply;
		public int interval = 20 * 300;
		public long last;

		public Counter() {
		}

		public Counter(Mode mode, int capacity, boolean resupply, int interval) {
			this.mode = mode;
			this.capacity = Math.max(1, capacity);
			this.count = this.capacity;
			this.resupply = resupply;
			this.interval = Math.max(20, interval);
		}

		/** Is there one to take? */
		public boolean available() {
			return mode == Mode.ILLIMITE || count > 0;
		}

		/** Takes one (once: false when empty, nothing changed). */
		public boolean take(long now) {
			if (mode == Mode.ILLIMITE) {
				return true;
			}
			if (count <= 0) {
				return false;
			}
			if (count == capacity) {
				last = now; // the resupply counts from the first one taken
			}
			count--;
			return true;
		}

		/** Gives one back (a resupply, an event's reset is {@link #fill}); false when full or unlimited. */
		public boolean giveBack(long now) {
			if (mode == Mode.ILLIMITE || count >= capacity) {
				return false;
			}
			count++;
			last = now;
			return true;
		}

		/** Full again. */
		public void fill(long now) {
			count = capacity;
			last = now;
		}

		/** One more when the resupply is on and its interval has gone by since the last change; true when it changed. */
		public boolean tick(long now) {
			if (mode != Mode.LIMITE || !resupply || count >= capacity) {
				return false;
			}
			if (now < last) {
				last = now;
			}
			if (now - last >= interval) {
				return giveBack(now);
			}
			return false;
		}

		/** The bones hidden now: the first {@code capacity - count} of the zone's (none for an unlimited stock). */
		public List<String> hiddenBones(Zone zone) {
			if (mode == Mode.ILLIMITE || zone.bones().isEmpty()) {
				return List.of();
			}
			int gone = Math.max(0, Math.min(zone.bones().size(), zone.bones().size() - Math.max(0, count)));
			return zone.bones().subList(0, gone);
		}

		/** « illimité », « 3 / 8 », « vide (0 / 8) », with the resupply. */
		public String describe() {
			if (mode == Mode.ILLIMITE) {
				return "illimité";
			}
			String s = count <= 0 ? "vide (0 / " + capacity + ")" : count + " / " + capacity;
			return s + (resupply ? String.format(Locale.FRANCE, ", réapprovisionnement toutes les %d s", interval / 20) : ", sans réapprovisionnement");
		}
	}
}
