package fr.medievalships.core.caravan;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

import java.util.ArrayList;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

import org.junit.jupiter.api.Test;

/**
 * 1.48.1 (team F): the real light of the lanterns ({@link CaravanLanternLight}): the points of the ten caravans, the cells
 * chosen (plain air only, above or below when taken), the cells as numbers, the ledger and its cleanup; and the lanterns
 * lit in every dimension ({@link CaravanLanterns#alwaysDark}), the windows with them.
 */
class CaravanLanternLightTest {
	/** The outside lanterns of a descriptor, as the server reads them (lit pieces outside the body, else its lights). */
	static List<double[]> lanterns(CaravanSpec spec) {
		List<double[]> out = new ArrayList<>();
		for (CaravanSpec.Attachment a : spec.attachments()) {
			if (a.lit() && !a.interior()) {
				out.add(a.local());
			}
		}
		if (out.isEmpty()) {
			out.addAll(spec.lights());
		}
		return out;
	}

	@Test
	void threePointsForEachOfTheTenCaravans() {
		for (CaravanType t : CaravanType.ALL) {
			CaravanSpec spec = CaravanSpecs.get(t);
			List<double[]> pts = CaravanLanternLight.points(lanterns(spec), spec.boxes());
			assertEquals(3, pts.size(), t.id() + ": the front lanterns, the rear ones, the middle");
			double[] front = pts.get(0), rear = pts.get(1), middle = pts.get(2);
			assertTrue(front[2] > middle[2] + 0.5 && rear[2] < middle[2] - 0.5, t.id() + ": front then rear about the middle");
			assertEquals(CaravanLanternLight.MIDDLE, middle[1], 1e-9, t.id());
			for (double[] p : pts) {
				assertTrue(p[1] >= CaravanLanternLight.LOW && p[1] <= CaravanLanternLight.HIGH, t.id() + ": height " + p[1]);
				assertTrue(Math.abs(p[0]) < 2.5 && Math.abs(p[2]) < 4.0, t.id() + ": at the body " + p[0] + ", " + p[2]);
			}
			// left and right lanterns in pairs: the points near the body's middle line (a gallery's lantern on one side)
			assertEquals(0, front[0], 0.8, t.id() + ": front x");
			assertEquals(0, rear[0], 0.8, t.id() + ": rear x");
		}
	}

	@Test
	void pointsWithoutLanternsOrBoxes() {
		List<double[]> none = CaravanLanternLight.points(List.of(), List.of(new double[] {-1, 0, -3, 1, 2, 3}));
		assertEquals(1, none.size(), "no lanterns: the middle only");
		assertEquals(0, none.get(0)[2], 1e-9);
		List<double[]> bare = CaravanLanternLight.points(List.of(new double[] {0, 5, 2}, new double[] {0, 0.2, -2}), List.of());
		assertEquals(3, bare.size());
		assertEquals(CaravanLanternLight.HIGH, bare.get(0)[1], 1e-9, "a lantern high up: the light lower down");
		assertEquals(CaravanLanternLight.LOW, bare.get(1)[1], 1e-9, "a lantern low down: the light a block up");
		// a lantern in the middle (neither in front nor behind) adds nothing
		assertEquals(1, CaravanLanternLight.points(List.of(new double[] {1, 2, 0.2}), List.of(new double[] {-1, 0, -3, 1, 2, 3})).size());
	}

	@Test
	void plainAirOnly() {
		assertTrue(CaravanLanternLight.placeable("minecraft:air", false));
		assertTrue(CaravanLanternLight.placeable("minecraft:cave_air", false));
		for (String id : new String[] {"minecraft:void_air", "minecraft:water", "minecraft:snow", "minecraft:short_grass", "minecraft:tall_grass",
				"minecraft:poppy", "minecraft:light", "minecraft:stone", "minecraft:redstone_wire", "minecraft:torch", "minecraft:lava",
				"minecraft:bubble_column", "minecraft:seagrass", "minecraft:vine", "minecraft:cobweb", "", "air"}) {
			assertFalse(CaravanLanternLight.placeable(id, false), id);
		}
		assertFalse(CaravanLanternLight.placeable("minecraft:air", true), "never with a fluid in it");
	}

	@Test
	void theCellChosenItsOwnThenAboveThenBelow() {
		Set<Long> air = new HashSet<>();
		CaravanLanternLight.Cells cells = (x, y, z) -> air.contains(CaravanLanternLight.pack(x, y, z));
		assertEquals(CaravanLanternLight.NONE, CaravanLanternLight.choose(4, 70, -9, cells), "nothing free: no light");
		air.add(CaravanLanternLight.pack(4, 69, -9));
		assertEquals(CaravanLanternLight.pack(4, 69, -9), CaravanLanternLight.choose(4, 70, -9, cells), "below");
		air.add(CaravanLanternLight.pack(4, 71, -9));
		assertEquals(CaravanLanternLight.pack(4, 71, -9), CaravanLanternLight.choose(4, 70, -9, cells), "above before below");
		air.add(CaravanLanternLight.pack(4, 70, -9));
		assertEquals(CaravanLanternLight.pack(4, 70, -9), CaravanLanternLight.choose(4, 70, -9, cells), "its own first");
		Set<Long> high = Set.of(CaravanLanternLight.pack(0, 2, 0));
		assertEquals(CaravanLanternLight.pack(0, 2, 0), CaravanLanternLight.choose(0, 0, 0, (x, y, z) -> high.contains(CaravanLanternLight.pack(x, y, z))),
				"two above");
		assertEquals(CaravanLanternLight.pack(-1, 64, 3), CaravanLanternLight.cellOf(-0.2, 64.99, 3.7));
	}

	@Test
	void cellsAsNumbersAndKeys() {
		int[][] cases = {{0, 0, 0}, {1, 2, 3}, {-1, -64, -1}, {30000000, 319, -30000000}, {-29999999, -2048, 29999999}, {123, 2047, -456}};
		for (int[] c : cases) {
			long p = CaravanLanternLight.pack(c[0], c[1], c[2]);
			assertEquals(c[0], CaravanLanternLight.x(p));
			assertEquals(c[1], CaravanLanternLight.y(p));
			assertEquals(c[2], CaravanLanternLight.z(p));
			assertEquals(p, CaravanLanternLight.parse(CaravanLanternLight.key(p)));
		}
		// the game's layout (BlockPos.asLong): x in the high 26 bits, z in the next 26, y in the low 12
		assertEquals((5L << 38) | (7L << 12) | 3L, CaravanLanternLight.pack(5, 3, 7));
		assertEquals("5,3,7", CaravanLanternLight.key(CaravanLanternLight.pack(5, 3, 7)));
		assertEquals(CaravanLanternLight.NONE, CaravanLanternLight.parse("1,2"));
		assertEquals(CaravanLanternLight.NONE, CaravanLanternLight.parse("a,b,c"));
		assertEquals(CaravanLanternLight.NONE, CaravanLanternLight.parse(null));
	}

	@Test
	void theLedgerKeepsWhatIsLitAndCleansWhatNobodyHolds() {
		Map<String, Map<String, Integer>> saved = new LinkedHashMap<>();
		int[] changes = {0};
		CaravanLanternLight.Ledger l = new CaravanLanternLight.Ledger(saved, () -> changes[0]++);
		String ow = "minecraft:overworld", nether = "minecraft:the_nether";
		long a = CaravanLanternLight.pack(10, 65, 10), b = CaravanLanternLight.pack(-40, 70, 300), c = CaravanLanternLight.pack(0, 40, 0);
		l.placed(ow, a, 13);
		l.placed(ow, b, 13);
		l.placed(nether, c, 9);
		assertEquals(3, l.size());
		assertEquals(3, changes[0], "each change to be saved");
		assertEquals(13, saved.get(ow).get("10,65,10"));
		assertFalse(l.hasOrphans(), "all held by their caravans");
		assertTrue(l.orphans(ow, cell -> true, 10).isEmpty(), "a held light is never cleaned");
		// taken back: forgotten
		l.removed(ow, a);
		assertFalse(saved.get(ow).containsKey("10,65,10"));
		assertEquals(2, l.size());
		// its chunk unloaded before it could be taken back: left to the cleanup, still saved
		l.orphaned(ow, b);
		assertTrue(l.hasOrphans());
		assertEquals(13, l.level(ow, b));
		assertFalse(l.held(ow, b));
		assertTrue(l.orphans(ow, cell -> false, 10).isEmpty(), "not before its chunk is loaded");
		List<long[]> o = l.orphans(ow, cell -> CaravanLanternLight.x(cell) == -40, 10);
		assertEquals(1, o.size());
		assertEquals(b, o.get(0)[0]);
		assertEquals(13, o.get(0)[1]);
		l.removed(ow, b);
		assertFalse(saved.containsKey(ow), "an empty dimension is dropped");
		assertFalse(l.hasOrphans());
		// a new run reads what the last one saved: every cell an orphan, a bad key dropped
		saved.computeIfAbsent(ow, d -> new LinkedHashMap<>()).put("oops", 5);
		CaravanLanternLight.Ledger next = new CaravanLanternLight.Ledger(saved, null);
		assertTrue(next.hasOrphans());
		assertEquals(1, next.orphans(nether, cell -> true, 10).size());
		assertTrue(next.orphans(ow, cell -> true, 10).isEmpty());
		assertFalse(saved.containsKey(ow), "the bad key dropped");
		// at most so many in a pass
		for (int i = 0; i < 20; i++) {
			next.placed(ow, CaravanLanternLight.pack(i, 64, 0), 13);
			next.orphaned(ow, CaravanLanternLight.pack(i, 64, 0));
		}
		assertEquals(5, next.orphans(ow, cell -> true, 5).size());
		// a cell held again (a caravan lights it anew) is no orphan
		next.placed(nether, c, 9);
		assertTrue(next.orphans(nether, cell -> true, 10).isEmpty());
	}

	@Test
	void theLevelSetting() {
		assertEquals(13, CaravanLanternLight.DEFAULT_LEVEL);
		assertEquals(1, CaravanLanternLight.level(0));
		assertEquals(1, CaravanLanternLight.level(-5));
		assertEquals(15, CaravanLanternLight.level(99));
		assertEquals(10, CaravanLanternLight.level(10));
		CaravanSettings s = new CaravanSettings();
		assertTrue(s.lanternLight);
		assertEquals(13, s.lanternLightLevel);
		s.lanternLightLevel = 40;
		assertEquals(15, s.sanitize().lanternLightLevel);
		s.lanternLightLevel = 0;
		assertEquals(1, s.sanitize().lanternLightLevel);
	}

	@Test
	void litInEveryDimension() {
		// the Nether and the End: always dark, whatever their clock or their sky says
		assertTrue(CaravanLanterns.alwaysDark("minecraft:the_nether"));
		assertTrue(CaravanLanterns.alwaysDark("minecraft:the_end"));
		assertFalse(CaravanLanterns.alwaysDark("minecraft:overworld"));
		assertFalse(CaravanLanterns.alwaysDark("monmod:monde"));
		assertEquals(0, CaravanLanterns.skyLight("minecraft:the_nether", 15, 0, 6000));
		assertEquals(0, CaravanLanterns.skyLight("minecraft:the_end", 15, 0, 6000));
		assertTrue(CaravanLanterns.outside(true, false, CaravanLanterns.skyLight("minecraft:the_end", 15, 0, 6000)));
		// the overworld: by its sky and its clock (a frozen clock too: noon stays day, midnight stays night)
		assertEquals(15, CaravanLanterns.skyLight("minecraft:overworld", 15, 0, 6000));
		assertEquals(4, CaravanLanterns.skyLight("minecraft:overworld", 15, 0, 18000));
		assertFalse(CaravanLanterns.outside(true, false, CaravanLanterns.skyLight("minecraft:overworld", 15, 0, 6000)));
		assertTrue(CaravanLanterns.outside(true, false, CaravanLanterns.skyLight("minecraft:overworld", 15, 0, 18000)));
		// a roof, a cave: dark
		assertTrue(CaravanLanterns.outside(true, false, CaravanLanterns.skyLight("minecraft:overworld", 0, 0, 6000)));
		// a storm at noon (the world's darkness 5)
		assertTrue(CaravanLanterns.outside(true, false, CaravanLanterns.skyLight("minecraft:overworld", 15, 5, 6000)));
	}

	@Test
	void theWindowsWithTheLastLantern() {
		int n = 6;
		assertEquals(1, CaravanLanterns.windows(true, 1e9, n), 1e-9, "lit long ago");
		assertEquals(0, CaravanLanterns.windows(false, 1e9, n), 1e-9, "out long ago");
		assertEquals(0, CaravanLanterns.windows(true, 0.1, n), 1e-9, "not before the lanterns");
		assertEquals(1, CaravanLanterns.windows(true, CaravanLanterns.duration(n), n), 1e-9, "with the last one");
		assertEquals(1, CaravanLanterns.windows(false, 0.0, n), 1e-9, "put out after the lanterns");
		assertEquals(1, CaravanLanterns.windows(true, 1e9, 0), 1e-9, "no lantern at all");
	}
}
