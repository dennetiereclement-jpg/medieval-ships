package fr.medievalships.monture;

import java.util.Locale;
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

import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.entity.ShipPermissions;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.data.ConfigManager;

/**
 * 1.50.0 (équipe F) : l'objet d'invocation d'une monture ({@code medievalships:monture_<id>}). Clic droit : l'invoquer
 * devant soi (sa monture ou sa caravane active est renvoyée) ; de nouveau, ou accroupi : la renvoyer. Le premier usage
 * l'ajoute au journal de son porteur (réglage {@code montures.acquisitionParObjet}). Son infobulle : la description, la
 * vitesse et les places de sa fiche.
 */
public class MontureItem extends Item {
	private final String id;

	public MontureItem(String id, Settings settings) {
		super(settings);
		this.id = id;
	}

	public String montureId() {
		return id;
	}

	@Override
	public ActionResult use(World world, PlayerEntity user, Hand hand) {
		if (world.isClient()) {
			return ActionResult.SUCCESS;
		}
		if (!(user instanceof ServerPlayerEntity player)) {
			return ActionResult.PASS;
		}
		MontureEntity active = MontureManager.active(player.getUuid());
		if (player.isSneaking() || (active != null && active.ficheId().equals(id) && player.getVehicle() != active)) {
			boolean had = MontureManager.dismiss(player.getUuid(), "renvoi");
			player.sendMessage(Text.literal(had ? "Monture renvoyée." : "Vous n'avez pas de monture invoquée.").formatted(had ? Formatting.GREEN
					: Formatting.YELLOW), true);
			return ActionResult.SUCCESS_SERVER;
		}
		if (player.hasVehicle() && !(player.getVehicle() instanceof MontureEntity m && m.isOwner(player))
				&& !(player.getVehicle() instanceof CaravanEntity c && c.isOwner(player))) {
			player.sendMessage(Text.literal("Descendez de votre monture ou de votre véhicule pour invoquer une monture.").formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		if (MontureFiches.get(id) == null) {
			player.sendMessage(Text.literal(Montures.name(id) + " n'est pas encore disponible sur ce serveur.").formatted(Formatting.YELLOW), true);
			return ActionResult.FAIL;
		}
		MontureData data = MontureData.get(player.getEntityWorld().getServer());
		if (!data.owns(player.getUuid(), id)) {
			if (ConfigManager.server().montures.acquisitionParObjet) {
				MontureManager.acquire(player.getEntityWorld().getServer(), player.getUuid(), id, "objet");
				player.sendMessage(Text.literal(Montures.name(id) + " ajoutée à votre journal des montures.").formatted(Formatting.GOLD), false);
			} else if (!ShipPermissions.isAdmin(player)) {
				player.sendMessage(Text.literal("Vous ne possédez pas cette monture.").formatted(Formatting.RED), true);
				return ActionResult.FAIL;
			}
		}
		MontureManager.Result r = MontureManager.summonInFront(player, id, false);
		if (!r.message().isEmpty()) {
			player.sendMessage(Text.literal(r.message()).formatted(r.ok() ? Formatting.GREEN : Formatting.RED), true);
		}
		return r.ok() ? ActionResult.SUCCESS_SERVER : ActionResult.FAIL;
	}

	@Override
	public void appendTooltip(ItemStack stack, Item.TooltipContext context, TooltipDisplayComponent displayComponent, Consumer<Text> textConsumer,
			TooltipType tooltipType) {
		textConsumer.accept(Text.translatableWithFallback("monture.medievalships." + id + ".description", "").formatted(Formatting.GRAY));
		MontureFiche f = MontureFiches.fiche(id);
		if (f != null) {
			MontureFiche.Vitesse v = ConfigManager.server().montures.vitesse(f);
			String speed = String.format(Locale.FRANCE, "%.1f", v.course());
			textConsumer.accept(Text.translatableWithFallback("item.medievalships.monture.vitesse", "Vitesse : %s blocs/s", speed).formatted(Formatting.BLUE));
			textConsumer.accept(Text.translatableWithFallback("item.medievalships.monture.places", "Places : %s", f.places()).formatted(Formatting.BLUE));
		}
		textConsumer.accept(Text.translatableWithFallback("item.medievalships.monture.clic", "Clic droit : invoquer la monture devant vous").formatted(Formatting.GOLD));
		textConsumer.accept(Text.translatableWithFallback("item.medievalships.monture.renvoi", "De nouveau, ou accroupi : la renvoyer").formatted(Formatting.GRAY));
	}
}
