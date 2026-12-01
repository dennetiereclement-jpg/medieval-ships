package fr.medievalships.mixin;

import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

import net.minecraft.entity.LivingEntity;

import fr.medievalships.entity.ShipInteriors;

/**
 * The ladders of a vessel's interior grid are climbable like vanilla ladders; so are the side ladders of the vessels
 * (1.30.0) and the ladders of the props (1.37.0: the jungle's lookout platform, JSON {@code "ladders"}).
 */
@Mixin(LivingEntity.class)
abstract class LivingEntityLadderMixin {
	@Inject(method = "isClimbing", at = @At("HEAD"), cancellable = true)
	private void medievalships$vesselLadder(CallbackInfoReturnable<Boolean> cir) {
		LivingEntity self = (LivingEntity) (Object) this;
		// on the rungs, or just stepping out at the top of the ladder (the rungs under the feet)
		if (!self.isSpectator() && (ShipInteriors.ladderAt(self.getEntityWorld(), self.getX(), self.getY() + 0.3, self.getZ())
				|| ShipInteriors.ladderAt(self.getEntityWorld(), self.getX(), self.getY() - 0.45, self.getZ()))) {
			cir.setReturnValue(true);
			return;
		}
		// the side ladders of the vessels (1.30.0): the same zone on the client and on the server
		if (!self.isSpectator() && fr.medievalships.entity.ShipLadders.climbing(self)) {
			cir.setReturnValue(true);
			return;
		}
		// the ladders of the placed props (1.37.0): their boxes, known on both sides (TentCollisions, no scan, no tick)
		if (!self.isSpectator() && fr.medievalships.tent.TentCollisions.onLadder(self)) {
			cir.setReturnValue(true);
		}
	}
}
