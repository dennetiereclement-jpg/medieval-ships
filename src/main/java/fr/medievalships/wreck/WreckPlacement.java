package fr.medievalships.wreck;

import java.util.Locale;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.util.math.BlockPos;
import net.minecraft.world.World;

import fr.medievalships.core.TentType;
import fr.medievalships.core.WreckTypes;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentItem;

/**
 * Where a wreck may lie (1.38.0): the same check for the right click with its item, for {@code /epave place} and for the
 * client's placement preview. A wreck is big and partly buried (its keel goes under its anchor's level), so it may
 * overlap the terrain; it is refused only when:
 * <ul>
 * <li>its ship's geometry has not been generated yet ({@link WreckTypes#unavailable});</li>
 * <li>its anchor block is not free (air, water, plants and snow are; another prop's anchor is not);</li>
 * <li>nothing solid is under its anchor (it lies on the ground, on a beach, at the bottom of a river or of the sea);</li>
 * <li>its hull would be mostly inside the terrain: more than {@link #MAX_TERRAIN_SHARE} of the blocks of the lowest
 * {@link #HULL_LAYERS} layers of its extent above the anchor's level are solid;</li>
 * <li>less than {@link #MIN_GROUND_SHARE} of its footprint has ground within {@link #GROUND_DEPTH} blocks under the
 * anchor's level (it would hang over a cliff).</li>
 * </ul>
 * Water never stands in the way: the anchor block keeps it ({@link WreckBlock#WATERLOGGED}).
 */
public final class WreckPlacement {
	public static final int HULL_LAYERS = 4;
	public static final double MAX_TERRAIN_SHARE = 0.4;
	public static final double MIN_GROUND_SHARE = 0.35;
	public static final int GROUND_DEPTH = 4;

	private WreckPlacement() {
	}

	/** Why the wreck cannot lie with its anchor at {@code pos} facing {@code quarter} (French), or null when it can. */
	@Nullable
	public static String problem(World world, BlockPos pos, TentType type, int quarter) {
		String unavailable = WreckTypes.unavailable(type);
		if (unavailable != null) {
			return unavailable;
		}
		BlockState anchor = world.getBlockState(pos);
		if (!TentItem.coverable(anchor) || anchor.getBlock() instanceof TentBlock) {
			return "Le bloc " + pos.toShortString() + " n'est pas libre pour l'ancre de l'épave (" + anchor.getBlock().getName().getString() + ").";
		}
		BlockPos below = pos.down();
		if (world.getBlockState(below).getCollisionShape(world, below).isEmpty()) {
			return "Rien de solide sous l'épave : posez-la sur le sol, sur une plage ou au fond de l'eau.";
		}
		TentType.Box e = type.extent(quarter);
		int x0 = pos.getX() + (int) Math.floor(e.x0() + 0.5), x1 = pos.getX() + (int) Math.ceil(e.x1() + 0.5) - 1;
		int z0 = pos.getZ() + (int) Math.floor(e.z0() + 0.5), z1 = pos.getZ() + (int) Math.ceil(e.z1() + 0.5) - 1;
		int layers = Math.max(1, Math.min(HULL_LAYERS, (int) Math.ceil(e.y1())));
		int solid = 0, total = 0, columns = 0, grounded = 0;
		BlockPos.Mutable m = new BlockPos.Mutable();
		for (int x = x0; x <= x1; x++) {
			for (int z = z0; z <= z1; z++) {
				for (int y = pos.getY(); y < pos.getY() + layers; y++) {
					BlockState s = world.getBlockState(m.set(x, y, z));
					total++;
					if (!TentItem.coverable(s)) {
						solid++;
					}
				}
				columns++;
				for (int d = 0; d <= GROUND_DEPTH; d++) {
					BlockState s = world.getBlockState(m.set(x, pos.getY() - d, z));
					if (!s.isAir() && !s.isReplaceable() && !s.getCollisionShape(world, m).isEmpty()) {
						grounded++;
						break;
					}
				}
			}
		}
		if (total > 0 && solid > total * MAX_TERRAIN_SHARE) {
			return String.format(Locale.ROOT, "Trop de terrain dans la coque de l'épave (%d %% des %d blocs du bas de son emprise de %d x %d blocs) :"
					+ " posez-la sur un terrain plus dégagé.", Math.round(100.0 * solid / total), total, x1 - x0 + 1, z1 - z0 + 1);
		}
		if (grounded < columns * MIN_GROUND_SHARE) {
			return "Le sol est trop loin sous une grande partie de l'épave (elle surplomberait le vide) : posez-la sur un terrain moins accidenté.";
		}
		return null;
	}
}
