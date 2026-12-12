package fr.medievalships.core.monture;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.List;
import java.util.UUID;

import org.junit.jupiter.api.Test;

/**
 * 1.50.0 (équipe F) : la règle d'une seule monture active par joueur ({@link MontureLedger}) et les acquisitions du
 * journal ({@link MontureAcquisitions}).
 */
public class MontureLedgerTest {
	static final UUID A = UUID.fromString("00000000-0000-0000-0000-00000000000a"), B = UUID.fromString("00000000-0000-0000-0000-00000000000b");

	@Test
	void uneSeuleMontureActiveParJoueur() {
		MontureLedger<String> l = new MontureLedger<>();
		assertNull(l.put(A, "cheval"));
		assertNull(l.put(B, "loup"));
		assertEquals("cheval", l.put(A, "ours"), "la précédente est rendue pour être renvoyée");
		assertEquals(2, l.size());
		assertTrue(l.isActive(A, "ours"));
		assertFalse(l.isActive(A, "cheval"), "l'ancienne est un double : elle disparaît à son prochain tick");
		assertNull(l.put(A, "ours"), "la même monture n'est pas rendue");
		assertFalse(l.remove(A, "cheval"), "un double ne retire pas la monture active");
		assertTrue(l.isActive(A, "ours"));
		assertTrue(l.remove(A, "ours"));
		assertNull(l.active(A));
		assertSame("loup", l.take(B));
		assertEquals(0, l.size());
		assertFalse(l.isActive(null, "x"));
	}

	@Test
	void lesMonturesDisparuesSontOubliees() {
		MontureLedger<String> l = new MontureLedger<>();
		l.put(A, "x-supprimee");
		l.put(B, "y");
		assertEquals(1, l.purge(s -> s.endsWith("supprimee")));
		assertEquals(List.of(B), l.owners());
	}

	@Test
	void lesAcquisitionsDuJournal() {
		MontureAcquisitions a = new MontureAcquisitions();
		assertTrue(a.give(A, "cheval_mecanique"));
		assertFalse(a.give(A, "cheval_mecanique"), "déjà acquise");
		assertTrue(a.give(A, "loup_vapeur"));
		assertTrue(a.give(B, "moto_vapeur"));
		assertTrue(a.owns(A, "loup_vapeur"));
		assertFalse(a.owns(B, "loup_vapeur"));
		assertEquals(List.of("cheval_mecanique", "loup_vapeur"), a.of(A), "dans l'ordre d'acquisition");
		MontureAcquisitions back = MontureAcquisitions.fromJson(a.toJson());
		assertEquals(a.of(A), back.of(A));
		assertEquals(a.of(B), back.of(B));
		assertEquals(2, back.players());
		assertTrue(back.revoke(A, "cheval_mecanique"));
		assertFalse(back.revoke(A, "cheval_mecanique"));
		assertEquals(List.of("loup_vapeur"), back.of(A));
		// une sauvegarde abîmée ne casse rien
		assertEquals(0, MontureAcquisitions.fromJson("{pas du json").players());
		assertEquals(0, MontureAcquisitions.fromJson(null).players());
		assertEquals(0, MontureAcquisitions.fromJson("{\"joueurs\": {\"pas-un-uuid\": [\"x\"]}}").players());
	}
}
