package fr.medievalships.core;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertSame;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;

import com.google.gson.Gson;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

import org.junit.jupiter.api.Test;

/**
 * The interactive siege (1.41.0), plain Java: the engines' description and defaults, their state machine (fire, impact,
 * reload, the decorative states), the yaw they turn to, the stocks (unlimited, limited, bones hidden, resupply), the
 * carried ammunition's transitions (nothing duplicated, nothing lost), the hostility filter of the combat mode, the battle
 * events (link, reset, states, objects loaded later) and the settings.
 */
class SiegeTest {
	// ------------------------------------------------------------------ descriptions

	@Test
	void engineDefaultsAndDescriptor() {
		assertSame(SiegeEngine.TREBUCHET, SiegeEngine.defaults("trebuchet"));
		assertSame(SiegeEngine.BALISTE, SiegeEngine.defaults("baliste"));
		assertNull(SiegeEngine.defaults("belier"));
		assertEquals(SiegeEngine.Ammo.BOULET, SiegeEngine.TREBUCHET.ammo());
		assertEquals("projectile", SiegeEngine.TREBUCHET.ammoBone());
		assertTrue(SiegeEngine.TREBUCHET.loadedAtRest());
		assertEquals(30, SiegeEngine.TREBUCHET.yawLimit());
		assertEquals(15, SiegeEngine.TREBUCHET.turnSpeed());
		assertEquals("bataille_trebuchet_endommage", SiegeEngine.TREBUCHET.damaged());
		assertEquals(SiegeEngine.Ammo.FLECHE, SiegeEngine.BALISTE.ammo());
		assertEquals("carreau", SiegeEngine.BALISTE.ammoBone());
		assertFalse(SiegeEngine.BALISTE.loadedAtRest());
		assertEquals("tension", SiegeEngine.BALISTE.loadedPose());
		assertEquals("rechargement_arme", SiegeEngine.BALISTE.reload());
		assertEquals(60, SiegeEngine.BALISTE.yawLimit());
		assertEquals(45, SiegeEngine.BALISTE.turnSpeed());
		assertEquals("bataille_baliste_endommagee", SiegeEngine.BALISTE.damaged());
		assertEquals("bataille_baliste_construction", SiegeEngine.BALISTE.construction());
		// the descriptor's block: its fields win, the missing ones are the kind's defaults, a malformed one is a default
		JsonObject d = JsonParser.parseString("{\"engine\": {\"kind\": \"baliste\", \"ammo\": \"fleche\", \"reload\": \"recharge2\", \"yaw_limit\": 75,"
				+ " \"turn_speed\": \"vite\", \"impact\": \"fx_impact_3\"}}").getAsJsonObject();
		SiegeEngine.Spec s = SiegeEngine.parse(d, SiegeEngine.BALISTE);
		assertEquals("recharge2", s.reload());
		assertEquals(75, s.yawLimit());
		assertEquals(45, s.turnSpeed());
		assertEquals("fx_impact_3", s.impact());
		assertEquals("carreau", s.ammoBone());
		// without the block: the defaults (or nothing for a key without any)
		assertSame(SiegeEngine.TREBUCHET, SiegeEngine.parse(new JsonObject(), SiegeEngine.TREBUCHET));
		assertNull(SiegeEngine.parse(new JsonObject(), null));
		// a block of its own makes any object an engine; an unknown kind keeps the defaults
		SiegeEngine.Spec other = SiegeEngine.parse(JsonParser.parseString("{\"engine\": {\"kind\": \"trebuchet\", \"yaw_limit\": 999}}").getAsJsonObject(), null);
		assertEquals(SiegeEngine.Kind.TREBUCHET, other.kind());
		assertEquals(SiegeEngine.MAX_YAW_LIMIT, other.yawLimit());
		assertSame(SiegeEngine.BALISTE, SiegeEngine.parse(JsonParser.parseString("{\"engine\": {\"kind\": \"catapulte\"}}").getAsJsonObject(),
				SiegeEngine.BALISTE));
		// the config's overrides
		assertEquals(10, SiegeEngine.TREBUCHET.withYaw(10, -1).yawLimit());
		assertEquals(15, SiegeEngine.TREBUCHET.withYaw(10, -1).turnSpeed());
		assertEquals(30, SiegeEngine.TREBUCHET.withYaw(-1, 90).yawLimit());
		assertEquals(90, SiegeEngine.TREBUCHET.withYaw(-1, 90).turnSpeed());
	}

	@Test
	void theRealEnginesAndStocksAreKnown() {
		for (TentType t : BatailleTypes.ofKey("trebuchet")) {
			assertNotNull(BatailleTypes.engine(t), t.id());
			assertEquals(SiegeEngine.Kind.TREBUCHET, BatailleTypes.engine(t).kind());
		}
		assertEquals(SiegeEngine.Kind.BALISTE, BatailleTypes.engine(BatailleTypes.get("baliste")).kind());
		assertNull(BatailleTypes.engine(BatailleTypes.get("trebuchet_endommage")), "a decorative state never fires");
		assertSame(BatailleTypes.get("trebuchet"), BatailleTypes.operationalOf(BatailleTypes.get("trebuchet_endommage")));
		assertSame(BatailleTypes.get("trebuchet"), BatailleTypes.operationalOf(BatailleTypes.get("trebuchet_construction")));
		assertSame(BatailleTypes.get("baliste"), BatailleTypes.operationalOf(BatailleTypes.get("baliste_endommagee")));
		assertNull(BatailleTypes.operationalOf(BatailleTypes.get("belier")));
		assertNull(BatailleTypes.engine(BatailleTypes.get("belier")));
		// the pile and the stockpile are stocks (their zones from the descriptor, else the defaults)
		List<SiegeStock.Zone> pile = BatailleTypes.stocks(BatailleTypes.get("tas_boulets"));
		assertFalse(pile.isEmpty());
		assertTrue(pile.stream().allMatch(z -> z.ammo() == SiegeEngine.Ammo.BOULET));
		for (TentType t : BatailleTypes.ofKey("stock_projectiles")) {
			Set<SiegeEngine.Ammo> kinds = new HashSet<>();
			BatailleTypes.stocks(t).forEach(z -> kinds.add(z.ammo()));
			assertEquals(Set.of(SiegeEngine.Ammo.BOULET, SiegeEngine.Ammo.FLECHE), kinds, t.id() + " both kinds, by zone");
		}
		assertTrue(BatailleTypes.stocks(BatailleTypes.get("grand_boulet")).isEmpty());
		// the impact point and the ammunition bone of the real models (when present), else the defaults
		TentType treb = BatailleTypes.get("trebuchet");
		double[] impact = BatailleTypes.bone(treb, "fx_impact_0");
		if (BatailleTypes.available(treb) && impact != null) {
			assertTrue(impact[2] > 8, "the trebuchet's stone lands well ahead: " + impact[2]);
			assertNotNull(BatailleTypes.bone(treb, "projectile"));
		}
		double[] bolt = BatailleTypes.bone(BatailleTypes.get("baliste"), "fx_impact_0");
		if (bolt != null) {
			assertTrue(bolt[2] > 10, "the bolt flies far ahead: " + bolt[2]);
		}
		assertNull(BatailleTypes.bone(treb, "pas_un_os"));
		// the siege additions: registered, never placed while their descriptor is missing; the ammunition never placed
		assertEquals(4, BatailleTypes.SIEGE.size());
		assertTrue(BatailleTypes.isAmmo(BatailleTypes.get("munition_boulet")));
		assertTrue(BatailleTypes.isAmmo(BatailleTypes.get("munition_fleche")));
		assertFalse(BatailleTypes.isAmmo(BatailleTypes.get("baliste_endommagee")));
		assertNotNull(BatailleTypes.unavailableMessage(BatailleTypes.get("munition_boulet")));
		assertNotNull(BatailleTypes.ammoModel(SiegeEngine.Ammo.BOULET));
		assertNotNull(BatailleTypes.ammoModel(SiegeEngine.Ammo.FLECHE));
		assertSame(BatailleTypes.get("baliste_endommagee"), BatailleTypes.byId("bataille_baliste_endommagee"));
		assertEquals(0, BatailleTypes.name("baliste_endommagee").series(), "not part of a reference sheet");
	}

	@Test
	void boneOriginsOfAModel() {
		JsonObject m = JsonParser.parseString("{\"outliner\": [{\"name\": \"root\", \"origin\": [0, 0, 0], \"children\": [\"uuid-1\","
				+ " {\"name\": \"fx_impact_0\", \"origin\": [-16, 8, -224], \"children\": []}]}]}").getAsJsonObject();
		Map<String, double[]> o = SiegeEngine.boneOrigins(m);
		assertEquals(1.0, o.get("fx_impact_0")[0], 1e-9);
		assertEquals(0.5, o.get("fx_impact_0")[1], 1e-9);
		assertEquals(14.0, o.get("fx_impact_0")[2], 1e-9);
		assertTrue(SiegeEngine.boneOrigins(null).isEmpty());
	}

	// ------------------------------------------------------------------ animations

	@Test
	void reloadSequenceAndTimes() {
		Set<String> treb = Set.of("tir", "retour", "rechargement");
		assertEquals(List.of("rechargement"), SiegeEngine.reloadSequence(SiegeEngine.TREBUCHET, treb::contains));
		assertEquals(List.of("retour"), SiegeEngine.reloadSequence(SiegeEngine.TREBUCHET, Set.of("tir", "retour")::contains), "the old one");
		assertTrue(SiegeEngine.reloadSequence(SiegeEngine.TREBUCHET, Set.of("tir")::contains).isEmpty());
		assertEquals(List.of("rechargement_arme"), SiegeEngine.reloadSequence(SiegeEngine.BALISTE, Set.of("tension", "tir", "rechargement_arme",
				"rechargement")::contains));
		assertEquals(List.of("rechargement", "tension"), SiegeEngine.reloadSequence(SiegeEngine.BALISTE, Set.of("tension", "tir", "rechargement")::contains),
				"the old reload, then drawn: it ends loaded");
		assertEquals(8.0, SiegeEngine.defaultReloadSeconds(SiegeEngine.TREBUCHET));
		assertEquals(5.0, SiegeEngine.defaultReloadSeconds(SiegeEngine.BALISTE));
		SiegeAnimation.Spec fire = new SiegeAnimation.Spec(3.5, List.of(new SiegeAnimation.Event(0, "creak", null),
				new SiegeAnimation.Event(3.3, "impact", "fx_impact_0")));
		assertEquals(3.3, SiegeEngine.impactTime(fire), 1e-9);
		assertTrue(Double.isNaN(SiegeEngine.impactTime(null)));
		assertTrue(Double.isNaN(SiegeEngine.impactTime(new SiegeAnimation.Spec(1, List.of()))));
	}

	// ------------------------------------------------------------------ the state machine

	@Test
	void stateMachine() {
		SiegeEngine.Machine m = new SiegeEngine.Machine();
		assertEquals(SiegeEngine.State.CHARGE, m.state);
		assertNull(m.fireProblem());
		assertTrue(m.canTurn());
		assertEquals("Cet engin est déjà chargé.", m.reloadProblem(SiegeEngine.TREBUCHET, SiegeEngine.Ammo.BOULET));
		// fire: 70 ticks, the impact at 66
		assertTrue(m.fire(100, 70, 66));
		assertEquals(SiegeEngine.State.TIR, m.state);
		assertFalse(m.canTurn(), "it never turns while firing");
		assertFalse(m.fire(101, 70, 66), "one shot at a time");
		assertEquals(SiegeEngine.Step.NONE, m.tick(150));
		assertEquals(SiegeEngine.Step.IMPACT, m.tick(166));
		assertEquals(SiegeEngine.Step.NONE, m.tick(167), "the impact once");
		assertEquals(SiegeEngine.Step.FIRED, m.tick(170));
		assertEquals(SiegeEngine.State.DECHARGE, m.state);
		assertEquals(SiegeEngine.NEEDS_RELOAD, m.fireProblem());
		assertEquals("Cet engin doit être rechargé.", m.fireProblem());
		assertFalse(m.fire(171, 70, 66), "empty: nothing");
		assertTrue(m.canTurn());
		// reload: needs the right ammunition
		assertNotNull(m.reloadProblem(SiegeEngine.TREBUCHET, null));
		assertTrue(m.reloadProblem(SiegeEngine.TREBUCHET, SiegeEngine.Ammo.FLECHE).contains("pas avec"));
		assertNull(m.reloadProblem(SiegeEngine.TREBUCHET, SiegeEngine.Ammo.BOULET));
		assertTrue(m.reload(200, 160));
		assertEquals(SiegeEngine.State.RECHARGEMENT, m.state);
		assertNotNull(m.fireProblem(), "nobody fires while it reloads");
		assertFalse(m.reload(201, 160));
		assertEquals(SiegeEngine.Step.NONE, m.tick(359));
		assertEquals(SiegeEngine.Step.RELOADED, m.tick(360));
		assertEquals(SiegeEngine.State.CHARGE, m.state);
		// the decorative states never fire nor reload nor turn
		m.set(SiegeEngine.State.ENDOMMAGE, 400);
		assertNotNull(m.fireProblem());
		assertFalse(m.fire(401, 10, 5));
		assertFalse(m.reload(401, 10));
		assertFalse(m.canTurn());
		assertEquals(SiegeEngine.Step.NONE, m.tick(1000));
		m.set(SiegeEngine.State.CONSTRUCTION, 400);
		assertTrue(m.fireProblem().contains("construction"));
		// a shot without impact
		SiegeEngine.Machine b = new SiegeEngine.Machine();
		assertTrue(b.fire(0, 20, -1));
		assertEquals(SiegeEngine.Step.FIRED, b.tick(20));
		// saved and read back (the block entity's JSON)
		Gson gson = new Gson();
		m.set(SiegeEngine.State.DECHARGE, 5);
		m.yaw = -12.5f;
		SiegeEngine.Machine back = gson.fromJson(gson.toJson(m), SiegeEngine.Machine.class);
		assertEquals(SiegeEngine.State.DECHARGE, back.state);
		assertEquals(-12.5f, back.yaw);
		for (SiegeEngine.State s : SiegeEngine.State.values()) {
			assertSame(s, SiegeEngine.State.of(s.key()));
		}
		assertSame(SiegeEngine.State.CHARGE, SiegeEngine.State.of("chargé"));
		assertNull(SiegeEngine.State.of("cassé"));
	}

	@Test
	void yawTowardsTheLookWithinItsRange() {
		// a south-facing engine (quarter 0): looking south is 0, west is +90 clamped to the range
		assertEquals(0f, SiegeEngine.targetYaw(0f, 0, 30), 1e-6);
		assertEquals(20f, SiegeEngine.targetYaw(20f, 0, 30), 1e-6);
		assertEquals(30f, SiegeEngine.targetYaw(90f, 0, 30), 1e-6);
		assertEquals(-30f, SiegeEngine.targetYaw(-90f, 0, 30), 1e-6);
		assertEquals(-60f, SiegeEngine.targetYaw(270f, 0, 60), 1e-6, "the short way round");
		// a west-facing one (quarter 1): looking west is 0
		assertEquals(0f, SiegeEngine.targetYaw(90f, 1, 60), 1e-6);
		assertEquals(10f, SiegeEngine.targetYaw(100f, 1, 60), 1e-6);
		assertEquals(60f, SiegeEngine.targetYaw(-180f + 10f, 1, 60), 1e-6, "100 degrees to the left: clamped");
		// progressive: the speed per second, never past the target
		assertEquals(0.75f, SiegeEngine.stepYaw(0f, 30f, 15, 0.05), 1e-6);
		assertEquals(-2.25f, SiegeEngine.stepYaw(0f, -30f, 45, 0.05), 1e-6);
		assertEquals(30f, SiegeEngine.stepYaw(29.9f, 30f, 15, 0.05), 1e-6);
		float y = 0;
		for (int i = 0; i < 40; i++) {
			y = SiegeEngine.stepYaw(y, 30f, 15, 0.05);
		}
		assertEquals(30f, y, 1e-4, "30 degrees in 2 seconds at 15 per second");
		assertEquals(-170f, SiegeEngine.wrap(190f), 1e-6);
		// the world transform: the facing's quarter turns and the yaw, as the renderer turns the model
		double[] ahead = SiegeEngine.toWorld(0, 0, 14, 0, 0);
		assertEquals(0, ahead[0], 1e-9);
		assertEquals(14, ahead[2], 1e-9);
		double[] west = SiegeEngine.toWorld(0, 0, 14, 1, 0);
		assertEquals(-14, west[0], 1e-9, "a west-facing engine shoots west");
		assertEquals(0, west[2], 1e-9);
		double[] turned = SiegeEngine.toWorld(0, 0, 14, 0, 30);
		assertEquals(-14 * Math.sin(Math.toRadians(30)), turned[0], 1e-9, "turned towards the west by 30 degrees");
		assertEquals(14 * Math.cos(Math.toRadians(30)), turned[2], 1e-9);
		// the same as TentType.rotate for whole quarters
		for (int q = 0; q < 4; q++) {
			double[] a = SiegeEngine.toWorld(1.5, 2, -3, q, 0), b = TentType.rotate(1.5, -3, q);
			assertEquals(b[0], a[0], 1e-9);
			assertEquals(b[1], a[2], 1e-9);
			assertEquals(2, a[1], 1e-9);
		}
	}

	// ------------------------------------------------------------------ stocks

	@Test
	void stocks() {
		JsonObject d = JsonParser.parseString("{\"stocks\": [{\"ammo\": \"boulet\", \"box\": [1, 0, 1, -1, 1, -1], \"bones\": [\"b0\", \"b1\", \"b2\"]},"
				+ " {\"ammo\": \"fleche\", \"box\": [2, 0, 0, 3, 1, 1]}, {\"ammo\": \"pierre\", \"box\": [0,0,0,1,1,1]}, {\"ammo\": \"boulet\", \"box\": [0, 0]}]}")
				.getAsJsonObject();
		List<SiegeStock.Zone> zones = SiegeStock.parse(d);
		assertEquals(2, zones.size(), "the malformed ones skipped");
		assertEquals(-1, zones.get(0).box().x0(), 1e-9, "the corners sorted");
		assertEquals(List.of("b0", "b1", "b2"), zones.get(0).bones());
		assertEquals(3, SiegeStock.capacity(zones.get(0), 6));
		assertEquals(6, SiegeStock.capacity(zones.get(1), 6), "without bones: the config's count");
		// unlimited: never empties, nothing hidden
		SiegeStock.Counter u = new SiegeStock.Counter(SiegeStock.Mode.ILLIMITE, 3, false, 100);
		for (int i = 0; i < 50; i++) {
			assertTrue(u.take(i));
		}
		assertTrue(u.hiddenBones(zones.get(0)).isEmpty());
		assertEquals("illimité", u.describe());
		// limited: as many as its bones, a bone hidden per one taken, in order; empty at 0
		SiegeStock.Counter c = new SiegeStock.Counter(SiegeStock.Mode.LIMITE, 3, false, 100);
		assertEquals(3, c.count);
		assertTrue(c.take(10));
		assertEquals(List.of("b0"), c.hiddenBones(zones.get(0)));
		assertTrue(c.take(11));
		assertTrue(c.take(12));
		assertEquals(List.of("b0", "b1", "b2"), c.hiddenBones(zones.get(0)));
		assertFalse(c.available());
		assertFalse(c.take(13), "empty: nothing taken");
		assertEquals(0, c.count);
		assertTrue(c.describe().startsWith("vide"));
		// no resupply by default for a limited stock
		assertFalse(c.tick(100_000));
		assertEquals(0, c.count);
		// with the resupply: one more every interval, up to full
		c.resupply = true;
		c.last = 1000;
		assertFalse(c.tick(1099));
		assertTrue(c.tick(1100));
		assertEquals(1, c.count);
		assertEquals(List.of("b0", "b1"), c.hiddenBones(zones.get(0)));
		assertTrue(c.tick(1200));
		assertTrue(c.tick(1300));
		assertFalse(c.tick(1400), "full");
		assertEquals(3, c.count);
		c.take(1500);
		c.fill(1600);
		assertEquals(3, c.count);
		assertFalse(c.giveBack(1700));
		// the defaults of the pile and the stockpile
		TentType.Box e = new TentType.Box(-2, 0, -1, 2, 1, 1);
		assertEquals(1, SiegeStock.defaults("tas_boulets", e).size());
		assertEquals(2, SiegeStock.defaults("stock_projectiles", e).size());
		assertTrue(SiegeStock.defaults("feu_camp", e).isEmpty());
		// saved and read back
		Gson gson = new Gson();
		SiegeStock.Counter back = gson.fromJson(gson.toJson(c), SiegeStock.Counter.class);
		assertEquals(SiegeStock.Mode.LIMITE, back.mode);
		assertEquals(3, back.count);
		assertSame(SiegeStock.Mode.LIMITE, SiegeStock.Mode.of("limité"));
	}

	// ------------------------------------------------------------------ the carried ammunition: no duplicate, nothing lost

	static final class TestArms implements SiegeCarry.Arms {
		SiegeCarry.Load load;

		@Override
		public SiegeCarry.Load carried() {
			return load;
		}

		@Override
		public void carry(SiegeCarry.Load l) {
			load = l;
		}
	}

	static final class TestGround implements SiegeCarry.Ground {
		final SiegeCarry.Load load;
		boolean gone;

		TestGround(SiegeCarry.Load load) {
			this.load = load;
		}

		@Override
		public boolean gone() {
			return gone;
		}

		@Override
		public SiegeCarry.Load load() {
			return load;
		}

		@Override
		public void remove() {
			gone = true;
		}
	}

	@Test
	void carryTransitionsNeverDuplicate() {
		SiegeStock.Counter stock = new SiegeStock.Counter(SiegeStock.Mode.LIMITE, 2, false, 100);
		SiegeCarry.Source src = new SiegeCarry.Source("minecraft:overworld", 42L);
		TestArms a = new TestArms(), b = new TestArms();
		assertEquals(SiegeCarry.Result.OK, SiegeCarry.take(a, stock, SiegeEngine.Ammo.BOULET, src, 0));
		assertEquals(1, stock.count, "counted down once");
		assertEquals(SiegeCarry.Result.ALREADY_CARRYING, SiegeCarry.take(a, stock, SiegeEngine.Ammo.BOULET, src, 1), "one at a time");
		assertEquals(1, stock.count, "nothing taken for a refused take");
		assertEquals(SiegeCarry.Result.OK, SiegeCarry.take(b, stock, SiegeEngine.Ammo.BOULET, src, 2));
		TestArms c = new TestArms();
		assertEquals(SiegeCarry.Result.EMPTY_STOCK, SiegeCarry.take(c, stock, SiegeEngine.Ammo.BOULET, src, 3));
		assertNull(c.load, "an empty stock gives nothing");
		// dropped: the arms empty, one ground ammunition; picked up by the first, the second gets nothing
		SiegeCarry.Load dropped = SiegeCarry.drop(a);
		assertNotNull(dropped);
		assertNull(a.load);
		assertNull(SiegeCarry.drop(a), "nothing to drop twice");
		TestGround g = new TestGround(dropped);
		assertEquals(SiegeCarry.Result.ALREADY_CARRYING, SiegeCarry.pickUp(b, g), "full arms take nothing");
		assertFalse(g.gone);
		assertEquals(SiegeCarry.Result.OK, SiegeCarry.pickUp(c, g));
		assertTrue(g.gone);
		assertSame(src, c.load.source(), "it remembers its stock");
		assertEquals(SiegeCarry.Result.GONE, SiegeCarry.pickUp(a, g), "gone in the same step");
		assertNull(a.load);
		// loaded into an engine: consumed (the arms empty, the reload started); refused when it cannot
		SiegeEngine.Machine m = new SiegeEngine.Machine(SiegeEngine.State.DECHARGE);
		assertEquals(SiegeCarry.Result.WRONG_AMMO, SiegeCarry.load(c, m, SiegeEngine.BALISTE, 0, 100));
		assertNotNull(c.load, "kept when refused");
		assertEquals(SiegeCarry.Result.OK, SiegeCarry.load(c, m, SiegeEngine.TREBUCHET, 0, 160));
		assertNull(c.load);
		assertEquals(SiegeEngine.State.RECHARGEMENT, m.state);
		assertEquals(SiegeCarry.Result.ENGINE_BUSY, SiegeCarry.load(b, m, SiegeEngine.TREBUCHET, 1, 160), "busy: refused, kept");
		assertNotNull(b.load);
		assertEquals(SiegeCarry.Result.NOTHING_CARRIED, SiegeCarry.load(a, m, SiegeEngine.TREBUCHET, 1, 160));
		// the count: 2 taken from the stock, 1 consumed, 1 still carried, none on the ground
		int carried = (a.load == null ? 0 : 1) + (b.load == null ? 0 : 1) + (c.load == null ? 0 : 1);
		assertEquals(1, carried);
	}

	// ------------------------------------------------------------------ the combat mode's targets

	@Test
	void hostilityFilter() {
		Set<String> none = Set.of();
		SiegeHostility.Target zombie = new SiegeHostility.Target(false, true, true, true, none, null, null);
		SiegeHostility.Target villager = new SiegeHostility.Target(false, true, true, false, none, null, null);
		SiegeHostility.Target player = new SiegeHostility.Target(true, true, true, false, none, null, null);
		assertTrue(SiegeHostility.hurts(zombie, null, "ennemi", "ennemi"));
		assertFalse(SiegeHostility.hurts(villager, null, "ennemi", "ennemi"), "a villager never");
		assertFalse(SiegeHostility.hurts(player, null, "ennemi", "ennemi"), "a player never");
		assertFalse(SiegeHostility.hurts(new SiegeHostility.Target(true, true, true, true, Set.of("ennemi"), "ennemi", Boolean.TRUE), null, "ennemi",
				"ennemi"), "a player never, whatever the rule says");
		// marked enemy: the tag or the team
		assertTrue(SiegeHostility.hurts(new SiegeHostility.Target(false, true, true, false, Set.of("ennemi"), null, null), null, "ennemi", "ennemi"));
		assertTrue(SiegeHostility.hurts(new SiegeHostility.Target(false, true, true, false, none, "ennemi", null), null, "ennemi", "ennemi"));
		assertFalse(SiegeHostility.hurts(new SiegeHostility.Target(false, true, true, false, Set.of("ennemi"), null, null), null, "", ""),
				"no tag configured: no mark");
		// never the shooter's team, even a monster in it
		assertFalse(SiegeHostility.hurts(new SiegeHostility.Target(false, true, true, true, none, "rouges", null), "rouges", "ennemi", "ennemi"));
		assertTrue(SiegeHostility.hurts(new SiegeHostility.Target(false, true, true, true, none, "bleus", null), "rouges", "ennemi", "ennemi"));
		// the user's rule has the last word (but for players and the shooter's team)
		assertFalse(SiegeHostility.hurts(new SiegeHostility.Target(false, true, true, true, none, null, Boolean.FALSE), null, "ennemi", "ennemi"));
		assertTrue(SiegeHostility.hurts(new SiegeHostility.Target(false, true, true, false, none, null, Boolean.TRUE), null, "ennemi", "ennemi"));
		assertFalse(SiegeHostility.hurts(new SiegeHostility.Target(false, true, true, false, none, "rouges", Boolean.TRUE), "rouges", "", ""));
		// dead or not living: never
		assertFalse(SiegeHostility.hurts(new SiegeHostility.Target(false, true, false, true, none, null, null), null, "ennemi", "ennemi"));
		assertFalse(SiegeHostility.hurts(new SiegeHostility.Target(false, false, true, true, none, null, null), null, "ennemi", "ennemi"));
		assertFalse(SiegeHostility.hurts(null, null, "ennemi", "ennemi"));
	}

	// ------------------------------------------------------------------ battle events

	/** An applier over fake objects: which are loaded, what was applied. */
	static final class TestApplier implements BatailleEvents.Applier {
		final Set<String> loaded = new HashSet<>();
		final List<String> applied = new ArrayList<>();

		static String key(BatailleEvents.Linked o) {
			return o.uuid != null ? o.uuid : o.x + "," + o.y + "," + o.z;
		}

		@Override
		public boolean loaded(BatailleEvents.Linked o) {
			return loaded.contains(key(o));
		}

		@Override
		public void reset(BatailleEvents.Linked o) {
			applied.add("reset " + key(o) + " " + o.snapshot.get("engine"));
		}

		@Override
		public boolean state(BatailleEvents.Linked o, String state) {
			applied.add(state + " " + key(o));
			return true;
		}

		@Override
		public boolean accepts(BatailleEvents.Linked o, String state) {
			return BatailleEvents.ENGINE.equals(o.kind) ? List.of("charge", "decharge", "endommage", "construction").contains(state)
					: BatailleEvents.TENT.equals(o.kind) && List.of("intacte", "endommagee", "detruite").contains(state);
		}
	}

	private static BatailleEvents.Linked engine(int x, String state) {
		BatailleEvents.Linked o = new BatailleEvents.Linked(BatailleEvents.ENGINE, "minecraft:overworld", x, 64, 0);
		o.snapshot.put("engine", state);
		return o;
	}

	@Test
	void eventsLinkResetAndStates() {
		BatailleEvents.Contents c = new BatailleEvents.Contents();
		assertTrue(BatailleEvents.validId("vague_1"));
		assertTrue(BatailleEvents.validId("siege:porte-nord.2"));
		assertFalse(BatailleEvents.validId("deux mots"));
		assertFalse(BatailleEvents.validId(""));
		BatailleEvents.link(c, "vague_1", engine(0, "charge"));
		BatailleEvents.link(c, "vague_1", engine(10, "decharge"));
		BatailleEvents.Linked tent = new BatailleEvents.Linked(BatailleEvents.TENT, "minecraft:overworld", 20, 64, 0);
		BatailleEvents.link(c, "vague_1", tent);
		BatailleEvents.Linked ammo = new BatailleEvents.Linked(BatailleEvents.AMMO, "minecraft:overworld", 5, 64, 5);
		ammo.uuid = "u-1";
		BatailleEvents.link(c, "vague_1", ammo);
		assertEquals(4, c.events.get("vague_1").objects.size());
		assertSame(c.events.get("vague_1"), BatailleEvents.eventOf(c, "minecraft:overworld", 10, 64, 0));
		assertNull(BatailleEvents.eventOf(c, "minecraft:the_nether", 10, 64, 0));
		// one event per object: linked again elsewhere, it moves
		BatailleEvents.link(c, "vague_2", engine(10, "charge"));
		assertEquals(3, c.events.get("vague_1").objects.size());
		assertSame(c.events.get("vague_2"), BatailleEvents.eventOf(c, "minecraft:overworld", 10, 64, 0));
		// reset: the loaded ones at once, the others when their chunk loads
		TestApplier ap = new TestApplier();
		ap.loaded.addAll(List.of("0,64,0", "u-1"));
		int[] r = BatailleEvents.reset(c, "vague_1", ap);
		assertEquals(2, r[0]);
		assertEquals(1, r[1]);
		assertTrue(ap.applied.contains("reset 0,64,0 charge"));
		assertTrue(ap.applied.contains("reset u-1 null"));
		assertNull(BatailleEvents.linkedEntity(c, "u-1"), "a ground ammunition removed is unlinked");
		assertEquals(1, c.events.get("vague_1").generation);
		BatailleEvents.Linked t = BatailleEvents.linked(c, "minecraft:overworld", 20, 64, 0);
		assertTrue(t.pendingReset);
		assertEquals(1, BatailleEvents.pendingCount(c.events.get("vague_1")));
		// a state for the event: only the objects that take it; the tent's chunk still unloaded
		ap.applied.clear();
		int[] s = BatailleEvents.setState(c, "vague_1", "endommage", ap);
		assertEquals(1, s[0], "the engine");
		assertEquals(0, s[1]);
		assertEquals(1, s[2], "the tent does not take an engine's state");
		assertEquals(List.of("endommage 0,64,0"), ap.applied);
		s = BatailleEvents.setState(c, "vague_1", "detruite", ap);
		assertEquals(0, s[0]);
		assertEquals(1, s[1], "the tent, when its chunk loads");
		assertEquals("detruite", t.pendingState);
		// its chunk loads: the reset first, then the state
		ap.applied.clear();
		ap.loaded.add("20,64,0");
		assertTrue(BatailleEvents.applyPending(c, t, ap));
		assertEquals(List.of("reset 20,64,0 null", "detruite 20,64,0"), ap.applied);
		assertFalse(t.pending());
		assertEquals(c.events.get("vague_1").generation, t.applied);
		assertFalse(BatailleEvents.applyPending(c, t, ap), "nothing more");
		// unknown events, unlink
		assertNull(BatailleEvents.reset(c, "inconnu", ap));
		assertNull(BatailleEvents.setState(c, "inconnu", "charge", ap));
		assertTrue(BatailleEvents.unlink(c, "minecraft:overworld", 0, 64, 0));
		assertFalse(BatailleEvents.unlink(c, "minecraft:overworld", 0, 64, 0));
		assertTrue(BatailleEvents.unlink(c, "minecraft:overworld", 20, 64, 0));
		assertNull(c.events.get("vague_1"), "an event without objects is gone");
		// saved and read back
		Gson gson = new Gson();
		BatailleEvents.Contents back = gson.fromJson(gson.toJson(c), BatailleEvents.Contents.class);
		assertEquals(c.events.keySet(), back.events.keySet());
		assertEquals("charge", back.events.get("vague_2").objects.get(0).snapshot.get("engine"));
	}

	// ------------------------------------------------------------------ settings

	@Test
	void settings() {
		BatailleSettings s = new BatailleSettings();
		assertTrue(s.siegeInteract);
		assertFalse(s.combat(), "decorative by default");
		assertEquals(SiegeEngine.State.CHARGE, s.initialState());
		assertEquals(SiegeStock.Mode.ILLIMITE, s.initialStockMode());
		assertFalse(s.stockResupply, "no resupply by default");
		assertEquals(0.25, s.carrySlowdown, 1e-9);
		s.siegeCombat = "COMBAT";
		s.trebuchetDamage = Double.NaN;
		s.trebuchetYawLimit = 500;
		s.balisteTurnSpeed = -5;
		s.engineInitialState = "déchargé";
		s.stockMode = "limite";
		s.stockLimitedCount = 0;
		s.carrySlowdown = 3;
		s.sanitize();
		assertTrue(s.combat());
		assertEquals(20.0, s.trebuchetDamage, 1e-9);
		assertEquals(SiegeEngine.MAX_YAW_LIMIT, s.trebuchetYawLimit, 1e-9);
		assertEquals(-1, s.balisteTurnSpeed, 1e-9);
		assertEquals(SiegeEngine.State.DECHARGE, s.initialState());
		assertEquals(SiegeStock.Mode.LIMITE, s.initialStockMode());
		assertEquals(1, s.stockLimitedCount);
		assertEquals(0.9, s.carrySlowdown, 1e-9);
		assertEquals(SiegeEngine.MAX_YAW_LIMIT, s.withOverrides(SiegeEngine.TREBUCHET).yawLimit(), 1e-9);
		assertEquals(45, s.withOverrides(SiegeEngine.BALISTE).turnSpeed(), 1e-9);
		s.siegeCombat = "n'importe";
		s.sanitize();
		assertFalse(s.combat());
	}
}
