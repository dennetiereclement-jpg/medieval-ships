package fr.medievalships.mixin.caravan.terrain;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.gen.Accessor;

import net.minecraft.entity.Entity;

/** 1.46.0: a projectile fallen at a caravan's foot is sent to the clients at once (its new place and speed). */
@Mixin(Entity.class)
public interface EntityVelocityAccessor {
	@Accessor("velocityDirty")
	void medievalships$setVelocityDirty(boolean dirty);
}
