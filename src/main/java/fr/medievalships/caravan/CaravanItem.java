package fr.medievalships.caravan;

import java.util.function.Consumer;

import net.minecraft.component.type.TooltipDisplayComponent;
import net.minecraft.entity.player.PlayerEntity;
import net.minecraft.item.Item;
import net.minecraft.item.ItemStack;
import net.minecraft.item.tooltip.TooltipType;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Formatting;
import net.minecraft.util.Hand;
import net.minecraft.world.World;

import fr.medievalships.core.caravan.CaravanType;

/**
 * A caravan's summoning item (1.42.0), {@code medievalships:caravane_<id>}: never used up. Right click: the player's own
 * caravan appears in front of him (the place checked free), his previous one dismissed; sneaking: it is dismissed. Sold by
 * any merchant, given as a reward ({@code /give}, {@code /caravane donner}): it is only an item.
 */
public class CaravanItem extends Item {
	private final CaravanType type;

	public CaravanItem(CaravanType type, Settings settings) {
		super(settings);
		this.type = type;
	}

	public CaravanType caravanType() {
		return type;
	}

	@Override
	public ActionResult use(World world, PlayerEntity user, Hand hand) {
		if (world.isClient()) {
			return ActionResult.SUCCESS;
		}
		if (!(user instanceof ServerPlayerEntity player)) {
			return ActionResult.PASS;
		}
		if (player.isSneaking()) {
			boolean had = CaravanManager.dismiss(player.getUuid(), "renvoi");
			player.sendMessage(Text.literal(had ? "Caravane renvoyée." : "Vous n'avez pas de caravane invoquée.").formatted(had ? Formatting.GREEN
					: Formatting.YELLOW), true);
			return ActionResult.SUCCESS_SERVER;
		}
		if (player.hasVehicle() && !(player.getVehicle() instanceof CaravanEntity c && c.isOwner(player))) {
			player.sendMessage(Text.literal("Descendez de votre monture ou de votre véhicule pour invoquer une caravane.").formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		CaravanManager.Result r = CaravanManager.summonInFront(player, type);
		if (!r.message().isEmpty()) {
			player.sendMessage(Text.literal(r.message()).formatted(r.ok() ? Formatting.GREEN : Formatting.RED), true);
		}
		return r.ok() ? ActionResult.SUCCESS_SERVER : ActionResult.FAIL;
	}

	@Override
	public void appendTooltip(ItemStack stack, Item.TooltipContext context, TooltipDisplayComponent displayComponent, Consumer<Text> textConsumer,
			TooltipType tooltipType) {
		textConsumer.accept(Text.translatableWithFallback("item.medievalships.caravane.invocation", "Objet d'invocation").formatted(Formatting.GOLD));
		textConsumer.accept(Text.translatableWithFallback("item.medievalships.caravane.clic", "Clic droit : invoquer votre caravane devant vous")
				.formatted(Formatting.GRAY));
		textConsumer.accept(Text.translatableWithFallback("item.medievalships.caravane.renvoi", "Accroupi + clic droit : la renvoyer")
				.formatted(Formatting.GRAY));
	}
}
