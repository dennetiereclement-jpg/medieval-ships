package fr.medievalships.core;

import java.util.ArrayList;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;

/**
 * The battle events (1.41.0, {@code /bataille evenement}, {@code BatailleApi}): an admin, a command block or the user's
 * wave-event mod links placed objects (siege engines, stocks, tents, other battlefield decorations, ground ammunition) to an
 * event id; each one's state is remembered at the moment of the link ({@link Linked#snapshot}: its type, facing, engine
 * state and yaw, stock counts...), and the event can then put every one of them back as it was ({@link #reset}) or set them
 * all to a state ({@link #setState}: the engines charged, the tents destroyed...). Objects never linked are never touched.
 *
 * <p>Plain Java (the server applies the changes through an {@link Applier} and saves {@link Contents} with Gson): an object in
 * a chunk that is not loaded gets the change when its chunk loads, the event's generation counting each change
 * ({@link Linked#applied}: the last generation it got; {@link Linked#pendingReset} / {@link Linked#pendingState}: what it
 * still has to get, the latest reset first, then the latest state).
 */
public final class BatailleEvents {
	/** The kinds of linked objects. */
	public static final String ENGINE = "engin", STOCK = "stock", TENT = "tente", DECORATION = "decor", AMMO = "munition";

	/** One linked object: its kind, its world and anchor (a ground ammunition: its entity's id and last position), its snapshot. */
	public static final class Linked {
		public String kind = DECORATION;
		public String dimension = "minecraft:overworld";
		public int x, y, z;
		/** A ground ammunition's entity id (null for a placed object). */
		public String uuid;
		/** Its state when linked (keys and values the server writes: "type", "facing", "engine", "yaw", "stock0"...). */
		public Map<String, String> snapshot = new LinkedHashMap<>();
		/** The event's generation it last got. */
		public long applied;
		public boolean pendingReset;
		public String pendingState;

		public Linked() {
		}

		public Linked(String kind, String dimension, int x, int y, int z) {
			this.kind = kind;
			this.dimension = dimension;
			this.x = x;
			this.y = y;
			this.z = z;
		}

		/** Is this the placed object at that anchor (or the ground ammunition of that id)? */
		public boolean is(String dim, int px, int py, int pz) {
			return uuid == null && dimension.equals(dim) && x == px && y == py && z == pz;
		}

		public boolean pending() {
			return pendingReset || pendingState != null;
		}

		/** « x y z » (or « munition au sol x y z »). */
		public String where() {
			return (uuid != null ? "munition au sol " : "") + x + " " + y + " " + z + (dimension.equals("minecraft:overworld") ? "" : " (" + dimension + ")");
		}
	}

	/** One event: its id, its generation (one more per reset or state change), its objects. */
	public static final class Event {
		public String id;
		public long generation;
		public List<Linked> objects = new ArrayList<>();

		public Event() {
		}

		public Event(String id) {
			this.id = id;
		}
	}

	/** Everything saved (the server's persistent state, as JSON). */
	public static final class Contents {
		public int version = 1;
		public Map<String, Event> events = new LinkedHashMap<>();
	}

	/** How the server applies the changes to the loaded objects. */
	public interface Applier {
		/** Is the object's chunk loaded (the change can be applied now)? */
		boolean loaded(Linked o);

		/** Puts it back as its snapshot says (a ground ammunition: removed). */
		void reset(Linked o);

		/** Sets it to a state (the caller checked that it {@link #accepts} it); false when it could not. */
		boolean state(Linked o, String state);

		/** Does the object take this state ({@code charge} for an engine, {@code detruite} for a tent...)? */
		boolean accepts(Linked o, String state);
	}

	private BatailleEvents() {
	}

	/** Is this a valid event id (1 to 64 letters, digits, {@code _ - . :})? */
	public static boolean validId(String id) {
		if (id == null || id.isEmpty() || id.length() > 64) {
			return false;
		}
		for (int i = 0; i < id.length(); i++) {
			char c = id.charAt(i);
			if (!(Character.isLetterOrDigit(c) || c == '_' || c == '-' || c == '.' || c == ':')) {
				return false;
			}
		}
		return true;
	}

	/** The event of a placed object, or null when it is linked to none. */
	public static Event eventOf(Contents c, String dim, int x, int y, int z) {
		for (Event e : c.events.values()) {
			for (Linked o : e.objects) {
				if (o.is(dim, x, y, z)) {
					return e;
				}
			}
		}
		return null;
	}

	/** The link of a placed object, or null. */
	public static Linked linked(Contents c, String dim, int x, int y, int z) {
		for (Event e : c.events.values()) {
			for (Linked o : e.objects) {
				if (o.is(dim, x, y, z)) {
					return o;
				}
			}
		}
		return null;
	}

	/** The link of a ground ammunition, or null. */
	public static Linked linkedEntity(Contents c, String uuid) {
		for (Event e : c.events.values()) {
			for (Linked o : e.objects) {
				if (uuid != null && uuid.equals(o.uuid)) {
					return o;
				}
			}
		}
		return null;
	}

	/**
	 * Links an object to an event (created when new): an object already linked (to this event or another) is linked again
	 * with its new snapshot, an object belonging to one event only. Returns the event.
	 */
	public static Event link(Contents c, String id, Linked o) {
		if (o.uuid != null) {
			unlinkEntity(c, o.uuid);
		} else {
			unlink(c, o.dimension, o.x, o.y, o.z);
		}
		Event e = c.events.computeIfAbsent(id, Event::new);
		o.applied = e.generation;
		o.pendingReset = false;
		o.pendingState = null;
		e.objects.add(o);
		return e;
	}

	/** Unlinks a placed object (its event removed when it was its last one); false when it was linked to none. */
	public static boolean unlink(Contents c, String dim, int x, int y, int z) {
		boolean removed = false;
		for (Iterator<Event> it = c.events.values().iterator(); it.hasNext();) {
			Event e = it.next();
			removed |= e.objects.removeIf(o -> o.is(dim, x, y, z));
			if (e.objects.isEmpty()) {
				it.remove();
			}
		}
		return removed;
	}

	/** Unlinks a ground ammunition. */
	public static boolean unlinkEntity(Contents c, String uuid) {
		boolean removed = false;
		for (Iterator<Event> it = c.events.values().iterator(); it.hasNext();) {
			Event e = it.next();
			removed |= e.objects.removeIf(o -> uuid != null && uuid.equals(o.uuid));
			if (e.objects.isEmpty()) {
				it.remove();
			}
		}
		return removed;
	}

	/**
	 * Puts every object of an event back as it was when linked: applied at once to the loaded ones, kept pending for the
	 * others (their chunk's loading applies it, {@link #applyPending}); a ground ammunition is removed (and unlinked once
	 * removed). Returns {applied now, pending}, or null for an unknown event.
	 */
	public static int[] reset(Contents c, String id, Applier applier) {
		Event e = c.events.get(id);
		if (e == null) {
			return null;
		}
		e.generation++;
		int now = 0, later = 0;
		for (Iterator<Linked> it = e.objects.iterator(); it.hasNext();) {
			Linked o = it.next();
			if (applier.loaded(o)) {
				applier.reset(o);
				o.applied = e.generation;
				o.pendingReset = false;
				o.pendingState = null;
				now++;
				if (o.uuid != null) {
					it.remove(); // a ground ammunition removed: nothing left to link
				}
			} else {
				o.pendingReset = true;
				o.pendingState = null;
				later++;
			}
		}
		return new int[] {now, later};
	}

	/**
	 * Sets every object of an event that takes this state to it (the others are left as they are): at once for the loaded
	 * ones, pending for the others. Returns {applied now, pending, not concerned}, or null for an unknown event.
	 */
	public static int[] setState(Contents c, String id, String state, Applier applier) {
		Event e = c.events.get(id);
		if (e == null) {
			return null;
		}
		String s = state.trim().toLowerCase(Locale.ROOT);
		e.generation++;
		int now = 0, later = 0, other = 0;
		for (Linked o : e.objects) {
			if (o.uuid != null || !applier.accepts(o, s)) {
				other++;
				continue;
			}
			if (applier.loaded(o)) {
				if (o.pendingReset) {
					applier.reset(o);
					o.pendingReset = false;
				}
				applier.state(o, s);
				o.applied = e.generation;
				o.pendingState = null;
				now++;
			} else {
				o.pendingState = s;
				later++;
			}
		}
		return new int[] {now, later, other};
	}

	/**
	 * Applies what an object still has to get, now that its chunk is loaded (the latest reset, then the latest state);
	 * false when it had nothing pending (or is linked to no event).
	 */
	public static boolean applyPending(Contents c, Linked o, Applier applier) {
		if (o == null || !o.pending()) {
			return false;
		}
		Event owner = null;
		for (Event e : c.events.values()) {
			if (e.objects.contains(o)) {
				owner = e;
				break;
			}
		}
		if (o.pendingReset) {
			applier.reset(o);
			o.pendingReset = false;
		}
		if (o.pendingState != null) {
			if (applier.accepts(o, o.pendingState)) {
				applier.state(o, o.pendingState);
			}
			o.pendingState = null;
		}
		if (owner != null) {
			o.applied = owner.generation;
			if (o.uuid != null) {
				owner.objects.remove(o);
				if (owner.objects.isEmpty()) {
					c.events.remove(owner.id);
				}
			}
		}
		return true;
	}

	/** How many objects of an event are still waiting for their chunk. */
	public static int pendingCount(Event e) {
		int n = 0;
		for (Linked o : e.objects) {
			n += o.pending() ? 1 : 0;
		}
		return n;
	}
}
