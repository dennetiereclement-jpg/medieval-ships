package fr.medievalships.core.caravan;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;

/**
 * The horse's finery (1.47.0, team C, pure): what its owner put on it, in the order he put it, shared by his ten caravans
 * (saved per owner, like the coat): a plume on its head (a feather; a dye on the horse colours it, white without), up to
 * {@value #MAX_FLOWERS} small flowers in a garland round its neck (drawn with their own vanilla texture), and bells on its
 * collar (a bell: they ring with its steps). Shears take off the last thing put on and give it back.
 *
 * <p>Saved and synced as text ({@link #encode}): the pieces in their order, {@code ;}-separated: {@code p:<dye id>} (or
 * {@code p:} for a white plume), {@code f:<flower item id>}, {@code g}.
 */
public final class HorseFinery {
	public static final int MAX_FLOWERS = 3;
	/** The most characters an encoded finery keeps (a flower id from another mod is long). */
	public static final int MAX_LENGTH = 400;
	/** No finery. */
	public static final HorseFinery NONE = new HorseFinery();

	/** A piece of finery. */
	public enum Kind {
		PLUME, FLOWER, BELLS
	}

	/** A piece: the plume (its dye, {@link CaravanDyes#NONE} for white), a flower (its item id), the bells. */
	public record Piece(Kind kind, int dye, String item) {
		static Piece plume(int dye) {
			return new Piece(Kind.PLUME, CaravanDyes.valid(dye) ? dye : CaravanDyes.NONE, "");
		}

		static Piece flower(String item) {
			return new Piece(Kind.FLOWER, CaravanDyes.NONE, item);
		}

		static final Piece BELLS = new Piece(Kind.BELLS, CaravanDyes.NONE, "");
	}

	/** What putting a piece on did. */
	public enum Added {
		ADDED, ALREADY, FULL
	}

	private final List<Piece> pieces = new ArrayList<>();

	public HorseFinery() {
	}

	/** A copy (to change without touching the one read). */
	public HorseFinery copy() {
		HorseFinery f = new HorseFinery();
		f.pieces.addAll(pieces);
		return f;
	}

	/** The pieces, in the order they were put on. */
	public List<Piece> pieces() {
		return Collections.unmodifiableList(pieces);
	}

	public boolean isEmpty() {
		return pieces.isEmpty();
	}

	public boolean hasPlume() {
		return indexOf(Kind.PLUME) >= 0;
	}

	public boolean hasBells() {
		return indexOf(Kind.BELLS) >= 0;
	}

	/** The plume's dye ({@link CaravanDyes#NONE}: white, or no plume). */
	public int plumeDye() {
		int i = indexOf(Kind.PLUME);
		return i < 0 ? CaravanDyes.NONE : pieces.get(i).dye();
	}

	/** How many flowers in the garland. */
	public int flowers() {
		int n = 0;
		for (Piece p : pieces) {
			if (p.kind() == Kind.FLOWER) {
				n++;
			}
		}
		return n;
	}

	/** The item id of the garland's flower {@code n} (from 0, in the order they were put on), null when there is none. */
	public String flower(int n) {
		int k = 0;
		for (Piece p : pieces) {
			if (p.kind() == Kind.FLOWER && k++ == n) {
				return p.item();
			}
		}
		return null;
	}

	/** Plume, a full garland and bells: the whole finery. */
	public boolean complete() {
		return hasPlume() && hasBells() && flowers() >= MAX_FLOWERS;
	}

	private int indexOf(Kind k) {
		for (int i = 0; i < pieces.size(); i++) {
			if (pieces.get(i).kind() == k) {
				return i;
			}
		}
		return -1;
	}

	/** A feather: the plume (white), unless it has one. */
	public Added addPlume() {
		if (hasPlume()) {
			return Added.ALREADY;
		}
		pieces.add(Piece.plume(CaravanDyes.NONE));
		return Added.ADDED;
	}

	/** A small flower into the garland, unless it holds {@value #MAX_FLOWERS}. */
	public Added addFlower(String item) {
		if (item == null || item.isBlank() || item.indexOf(';') >= 0) {
			return Added.FULL;
		}
		if (flowers() >= MAX_FLOWERS) {
			return Added.FULL;
		}
		pieces.add(Piece.flower(item.trim().toLowerCase(Locale.ROOT)));
		return Added.ADDED;
	}

	/** A bell: the collar's bells, unless it has them. */
	public Added addBells() {
		if (hasBells()) {
			return Added.ALREADY;
		}
		pieces.add(Piece.BELLS);
		return Added.ADDED;
	}

	/** A dye on the horse: the plume takes its colour; false when it has no plume or already that colour. */
	public boolean dyePlume(int dye) {
		int i = indexOf(Kind.PLUME);
		if (i < 0 || !CaravanDyes.valid(dye) || pieces.get(i).dye() == dye) {
			return false;
		}
		pieces.set(i, Piece.plume(dye)); // it keeps its place in the order
		return true;
	}

	/** Shears: the last piece put on comes off (null when it wears none). */
	public Piece removeLast() {
		return pieces.isEmpty() ? null : pieces.remove(pieces.size() - 1);
	}

	/** Its saved and synced form ({@code ""} when bare). */
	public String encode() {
		StringBuilder sb = new StringBuilder();
		for (Piece p : pieces) {
			if (sb.length() > 0) {
				sb.append(';');
			}
			switch (p.kind()) {
				case PLUME -> sb.append("p:").append(CaravanDyes.id(p.dye()));
				case FLOWER -> sb.append("f:").append(p.item());
				case BELLS -> sb.append('g');
			}
		}
		if (sb.length() <= MAX_LENGTH) {
			return sb.toString();
		}
		int cut = sb.lastIndexOf(";", MAX_LENGTH);
		return cut < 0 ? "" : sb.substring(0, cut);
	}

	/** Read back (never throws: what cannot be read, and what is over the limits, is left out). */
	public static HorseFinery decode(String s) {
		HorseFinery f = new HorseFinery();
		if (s == null || s.isBlank()) {
			return f;
		}
		for (String part : s.split(";")) {
			String t = part.trim();
			if (t.equals("g")) {
				f.addBells();
			} else if (t.startsWith("p:")) {
				if (!f.hasPlume()) {
					f.pieces.add(Piece.plume(CaravanDyes.byId(t.substring(2))));
				}
			} else if (t.startsWith("f:")) {
				f.addFlower(t.substring(2));
			}
		}
		return f;
	}

	@Override
	public boolean equals(Object o) {
		return o instanceof HorseFinery h && h.pieces.equals(pieces);
	}

	@Override
	public int hashCode() {
		return pieces.hashCode();
	}

	@Override
	public String toString() {
		return encode();
	}
}
