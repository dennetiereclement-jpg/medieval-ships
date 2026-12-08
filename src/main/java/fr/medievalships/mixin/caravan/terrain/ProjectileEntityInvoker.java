package fr.medievalships.mixin.caravan.terrain;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Invoker;

import net.minecraft.entity.Entity;
import net.minecraft.entity.projectile.ProjectileEntity;

/** 1.46.0: may this projectile hit that entity (the game's own rule; somebody between it and a caravan is hit first)? */
@Mixin(ProjectileEntity.class)
public interface ProjectileEntityInvoker {
	@Invoker("canHit")
	boolean medievalships$canHit(Entity entity);
}
