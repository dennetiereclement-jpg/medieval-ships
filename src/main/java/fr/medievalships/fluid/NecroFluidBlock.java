package fr.medievalships.fluid;

import net.minecraft.block.FluidBlock;

import fr.medievalships.core.NecroFluidKind;

/**
 * The block of a necromantic liquid ({@code medievalships:<id>}): vanilla's fluid block (levels 0-15, no collision,
 * replaceable, drained by an empty bucket into {@code seau_<id>}), whose neighbour reactions only concern lava next to
 * water: none happens with these liquids. Placed by its bucket, {@code /setblock} or {@code /fill}.
 */
public class NecroFluidBlock extends FluidBlock {
	private final NecroFluid necroFluid;

	public NecroFluidBlock(NecroFluid fluid, Settings settings) {
		super(fluid, settings);
		this.necroFluid = fluid;
	}

	public NecroFluidKind kind() {
		return necroFluid.kind();
	}
}
