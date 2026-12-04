package fr.medievalships.bataille;

import java.util.List;
import java.util.Locale;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.DoubleArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.exceptions.SimpleCommandExceptionType;

import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.text.MutableText;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.api.TentesApi;
import fr.medievalships.core.FactionPalette;
import fr.medievalships.core.TenteTypes;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.entity.ShipPermissions;

/**
 * The admin commands of the war tents (1.41.0), under {@code /bataille tentes} (the same root as the decorations'
 * {@code /bataille}: Brigadier merges the two trees; admin only like the rest of {@code /bataille}):
 * <ul>
 * <li>{@code /bataille tentes soins} tells whether the beds heal; {@code soins activer|desactiver} switches the healing for the
 * whole server until {@code soins config} (back to the config's {@code bedHealing}) or a restart — for the battle events
 * (command blocks, quest scripts, the events mod);</li>
 * <li>{@code /bataille tentes pnj [rayon]} lists the NPC spots of the loaded tents near the source (default 64 blocks): tent,
 * position, yaw, role — where to put the NPCs;</li>
 * <li>{@code /bataille tentes factions} lists the seven faction slots (their names as the players' resource pack has them).</li>
 * </ul>
 * The tents' states go through the generic {@code /bataille etat} (siege branch), which swaps a tent for
 * {@link TenteTypes#inState} in place.
 */
public final class TentesCommands {
	private TentesCommands() {
	}

	public static void register(CommandDispatcher<ServerCommandSource> dispatcher) {
		var tentes = CommandManager.literal("tentes");
		tentes.then(CommandManager.literal("soins").executes(TentesCommands::healingState)
				.then(CommandManager.literal("activer").executes(ctx -> setHealing(ctx, Boolean.TRUE)))
				.then(CommandManager.literal("on").executes(ctx -> setHealing(ctx, Boolean.TRUE)))
				.then(CommandManager.literal("desactiver").executes(ctx -> setHealing(ctx, Boolean.FALSE)))
				.then(CommandManager.literal("off").executes(ctx -> setHealing(ctx, Boolean.FALSE)))
				.then(CommandManager.literal("config").executes(ctx -> setHealing(ctx, null))));
		tentes.then(CommandManager.literal("pnj").executes(ctx -> npcs(ctx, 64))
				.then(CommandManager.argument("rayon", DoubleArgumentType.doubleArg(1, 512)).executes(ctx -> npcs(ctx, DoubleArgumentType.getDouble(ctx, "rayon")))));
		tentes.then(CommandManager.literal("factions").executes(TentesCommands::factions));
		dispatcher.register(CommandManager.literal("bataille").requires(ShipPermissions::isAdmin).then(tentes));
	}

	private static int healingState(CommandContext<ServerCommandSource> ctx) {
		Boolean o = TentBeds.override();
		var t = ConfigManager.server().tentes;
		ok(ctx, String.format(Locale.FRANCE, "Soins des lits : %s (%s). %.1f PV/s après %d s sans combat.", TentBeds.healingActive() ? "actifs" : "suspendus",
				o == null ? "réglage bedHealing de la config" : "forcé par commande ou API", t.bedHealPerSecond, t.bedCombatCooldownSeconds));
		return TentBeds.healingActive() ? 1 : 0;
	}

	private static int setHealing(CommandContext<ServerCommandSource> ctx, Boolean on) {
		if (on == null) {
			TentesApi.resetBedHealing();
			ok(ctx, "Soins des lits : retour au réglage de la config (" + (TentBeds.healingActive() ? "actifs" : "suspendus") + ").");
		} else {
			TentesApi.setBedHealing(on);
			ok(ctx, on ? "Soins des lits activés pour tout le serveur." : "Soins des lits suspendus pour tout le serveur (jusqu'à « soins config » ou un redémarrage).");
		}
		return TentBeds.healingActive() ? 1 : 0;
	}

	private static int npcs(CommandContext<ServerCommandSource> ctx, double radius) throws CommandSyntaxException {
		Vec3d c = ctx.getSource().getPosition();
		List<TentesApi.NpcSpot> spots = TentesApi.npcSpots(ctx.getSource().getWorld(), c, radius);
		if (spots.isEmpty()) {
			throw new SimpleCommandExceptionType(Text.literal(String.format(Locale.FRANCE, "Aucun emplacement de PNJ dans les tentes chargées à moins de %.0f blocs.",
					radius))).create();
		}
		ok(ctx, spots.size() + " emplacement(s) de PNJ :");
		for (TentesApi.NpcSpot s : spots) {
			String name = s.type().frenchName();
			ok(ctx, String.format(Locale.ROOT, "- %s (tente en %s) : %s en %.2f %.2f %.2f, regard %.0f°", s.role().isEmpty() ? "PNJ" : s.role(),
					s.anchor().toShortString(), Character.toUpperCase(name.charAt(0)) + name.substring(1), s.pos().x, s.pos().y, s.pos().z, s.yaw()));
		}
		return spots.size();
	}

	private static int factions(CommandContext<ServerCommandSource> ctx) {
		for (FactionPalette.Faction f : FactionPalette.DEFAULTS) {
			MutableText line = Text.literal("faction" + f.slot() + " : ").formatted(Formatting.GREEN)
					.append(Text.translatableWithFallback(TenteTypes.factionNameKey(f.slot()), "Faction " + f.slot()).formatted(Formatting.WHITE))
					.append(Text.literal(" — blason par défaut : " + FactionPalette.DEFAULT_EMBLEMS.get(f.slot() - 1)).formatted(Formatting.GRAY));
			ctx.getSource().sendFeedback(() -> line, false);
		}
		return TenteTypes.FACTIONS;
	}

	private static void ok(CommandContext<ServerCommandSource> ctx, String msg) {
		ctx.getSource().sendFeedback(() -> Text.literal(msg).formatted(Formatting.GREEN), false);
	}
}
