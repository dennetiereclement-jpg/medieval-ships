package fr.medievalships.client.vegetation;

import net.fabricmc.fabric.api.client.rendering.v1.BlockRenderLayerMap;

import net.minecraft.client.render.BlockRenderLayer;

import fr.medievalships.core.VegetationTypes;
import fr.medievalships.core.VegetationTypes.Plant;
import fr.medievalships.core.VegetationTypes.Variant;
import fr.medievalships.vegetation.Vegetation;

/**
 * The client side of the necromantic vegetation (1.37.0): the chunk layer of each block. The plants of blood, unholy and
 * necrotic are cut out (each texel opaque or empty, like vanilla grass: thousands of them cost no sorting); the spectral plants
 * are translucent, slightly see-through like ghosts (their texels are partly transparent); the soils are cut out too, for the
 * glowing cracks laid over their faces (an emissive overlay on the same faces, as vanilla's grass block lays its side overlay).
 * Everything else is plain block models (crossed planes, emissive elements, animated textures): the vanilla chunk builder and
 * Sodium's draw them with the terrain, nothing per frame.
 */
public final class VegetationClient {
	private VegetationClient() {
	}

	public static void init() {
		for (Plant plant : VegetationTypes.PLANTS) {
			BlockRenderLayerMap.putBlock(Vegetation.block(plant), plant.variant().translucent() ? BlockRenderLayer.TRANSLUCENT : BlockRenderLayer.CUTOUT);
		}
		for (Variant variant : Variant.values()) {
			BlockRenderLayerMap.putBlock(Vegetation.soil(variant), BlockRenderLayer.CUTOUT);
		}
	}
}
