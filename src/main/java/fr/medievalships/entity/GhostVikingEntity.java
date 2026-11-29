package fr.medievalships.entity;

import net.minecraft.entity.EntityType;
import net.minecraft.item.Item;
import net.minecraft.world.World;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.ShipType;
import fr.medievalships.core.Ships;

/**
 * The ghost viking ship ({@code medievalships:ghost_viking}, 1.35.0): the red medieval galley in everything but its
 * look (it extends it, so whatever the galley does, it does too).
 */
public class GhostVikingEntity extends MedievalGalleyEntity {
	public GhostVikingEntity(EntityType<? extends GhostVikingEntity> type, World world) {
		super(type, world);
	}

	@Override
	public ShipType shipType() {
		return Ships.GHOST_VIKING;
	}

	@Override
	public Item item() {
		return MedievalShips.GHOST_VIKING_ITEM;
	}
}
