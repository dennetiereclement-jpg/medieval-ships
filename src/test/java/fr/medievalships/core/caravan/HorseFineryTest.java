package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;

import org.junit.jupiter.api.Test;

/**
 * 1.47.0 (équipe C) : la parure du cheval. Un plumet, trois fleurs au plus, des grelots ; la teinture colore le plumet ;
 * les cisailles retirent la dernière pièce posée ; la forme enregistrée et synchronisée se relit à l'identique.
 */
class HorseFineryTest {
	@Test
	void piecesGoOnOnceAndTheGarlandHoldsThree() {
		HorseFinery f = new HorseFinery();
		assertTrue(f.isEmpty());
		assertEquals(HorseFinery.Added.ADDED, f.addPlume());
		assertEquals(HorseFinery.Added.ALREADY, f.addPlume());
		assertEquals(HorseFinery.Added.ADDED, f.addFlower("minecraft:poppy"));
		assertEquals(HorseFinery.Added.ADDED, f.addFlower("minecraft:dandelion"));
		assertFalse(f.complete());
		assertEquals(HorseFinery.Added.ADDED, f.addBells());
		assertEquals(HorseFinery.Added.ALREADY, f.addBells());
		assertFalse(f.complete(), "two flowers only");
		assertEquals(HorseFinery.Added.ADDED, f.addFlower("minecraft:cornflower"));
		assertEquals(HorseFinery.Added.FULL, f.addFlower("minecraft:allium"));
		assertTrue(f.complete());
		assertEquals(3, f.flowers());
		assertEquals("minecraft:dandelion", f.flower(1));
		assertEquals(HorseFinery.Added.FULL, new HorseFinery().addFlower("a;b"), "no separator in a flower's id");
	}

	@Test
	void theDyeColoursThePlumeOnly() {
		HorseFinery f = new HorseFinery();
		assertFalse(f.dyePlume(CaravanDyes.byId("red")), "no plume yet");
		f.addPlume();
		assertEquals(CaravanDyes.NONE, f.plumeDye());
		f.addBells();
		assertTrue(f.dyePlume(CaravanDyes.byId("red")));
		assertFalse(f.dyePlume(CaravanDyes.byId("red")), "already red");
		assertEquals(CaravanDyes.byId("red"), f.plumeDye());
		assertFalse(f.dyePlume(CaravanDyes.NONE));
		// dyed, it keeps its place: the shears take the bells off first
		assertEquals(HorseFinery.Kind.BELLS, f.removeLast().kind());
		assertEquals(HorseFinery.Kind.PLUME, f.removeLast().kind());
		assertNull(f.removeLast());
	}

	@Test
	void theShearsTakeOffTheLastPiecePutOn() {
		HorseFinery f = new HorseFinery();
		f.addFlower("minecraft:poppy");
		f.addBells();
		f.addPlume();
		f.addFlower("minecraft:azure_bluet");
		HorseFinery.Piece p = f.removeLast();
		assertEquals(HorseFinery.Kind.FLOWER, p.kind());
		assertEquals("minecraft:azure_bluet", p.item());
		assertEquals(HorseFinery.Kind.PLUME, f.removeLast().kind());
		assertEquals(HorseFinery.Kind.BELLS, f.removeLast().kind());
		assertEquals("minecraft:poppy", f.removeLast().item());
		assertTrue(f.isEmpty());
	}

	@Test
	void itsSavedFormReadsBackTheSame() {
		HorseFinery f = new HorseFinery();
		f.addFlower("minecraft:poppy");
		f.addPlume();
		f.dyePlume(CaravanDyes.byId("light_blue"));
		f.addBells();
		f.addFlower("minecraft:oxeye_daisy");
		String s = f.encode();
		assertEquals("f:minecraft:poppy;p:light_blue;g;f:minecraft:oxeye_daisy", s);
		HorseFinery back = HorseFinery.decode(s);
		assertEquals(f, back);
		assertEquals(CaravanDyes.byId("light_blue"), back.plumeDye());
		assertEquals("", new HorseFinery().encode());
		assertTrue(HorseFinery.decode("").isEmpty());
		assertTrue(HorseFinery.decode(null).isEmpty());
		// what cannot be read is left out, the limits kept
		HorseFinery odd = HorseFinery.decode("x:1;p:;p:red;g;g;f:a;f:b;f:c;f:d");
		assertTrue(odd.hasPlume() && odd.hasBells());
		assertEquals(CaravanDyes.NONE, odd.plumeDye(), "the first plume read wins");
		assertEquals(3, odd.flowers());
		// a copy is its own
		HorseFinery c = f.copy();
		c.removeLast();
		assertEquals(4, f.pieces().size());
		assertEquals(3, c.pieces().size());
	}
}
