package fr.medievalships.mixin.caravan.terrain;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Invoker;

import net.minecraft.entity.projectile.PersistentProjectileEntity;
import net.minecraft.item.ItemStack;

/** 1.46.0: an arrow's item given back when picked up, and whether it is in the ground ({@code CaravanProjectiles}). */
@Mixin(PersistentProjectileEntity.class)
public interface PersistentProjectileAccessor {
	@Invoker("asItemStack")
	ItemStack medievalships$asItemStack();

	@Invoker("isInGround")
	boolean medievalships$isInGround();
}
