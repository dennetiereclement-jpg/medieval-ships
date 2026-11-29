package fr.medievalships.entity;

import net.minecraft.entity.EntityType;
import net.minecraft.item.Item;
import net.minecraft.world.World;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.ShipType;
import fr.medievalships.core.Ships;

/**
 * The ghost sloop ({@code medievalships:ghost_sloop}, 1.35.0): the trade sloop in everything but its look (it extends
 * it, so whatever the sloop does, it does too).
 */
public class GhostSloopEntity extends TradeSloopEntity {
	public GhostSloopEntity(EntityType<? extends GhostSloopEntity> type, World world) {
		super(type, world);
	}

	@Override
	public ShipType shipType() {
		return Ships.GHOST_SLOOP;
	}

	@Override
	public Item item() {
		return MedievalShips.GHOST_SLOOP_ITEM;
	}
}
