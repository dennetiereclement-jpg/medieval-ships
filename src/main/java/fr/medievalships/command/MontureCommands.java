package fr.medievalships.command;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.exceptions.SimpleCommandExceptionType;
import com.mojang.brigadier.suggestion.SuggestionProvider;

import net.minecraft.command.CommandSource;
import net.minecraft.command.argument.EntityArgumentType;
import net.minecraft.item.ItemStack;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;

import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.entity.ShipPermissions;
import fr.medievalships.monture.MontureData;
import fr.medievalships.monture.MontureEntity;
import fr.medievalships.monture.MontureFiches;
import fr.medievalships.monture.MontureManager;
import fr.medievalships.monture.Montures;

/**
 * 1.50.0 (équipe F) : {@code /monture}. Pour chaque joueur : {@code /monture} (son journal des montures),
 * {@code invoquer <id>} (une monture qu'il a acquise), {@code renvoyer}, {@code liste}. Pour les administrateurs (comme
 * {@code /caravane}, {@code adminPermissionLevel}) : {@code donner <joueur> <id>} (au journal, et l'objet d'invocation),
 * {@code retirer <joueur> <id>}, {@code essai <id>} (invoquer sans l'avoir acquise), {@code renvoyer <joueur>}.
 */
public final class MontureCommands {
	private MontureCommands() {
	}

	private static final SuggestionProvider<ServerCommandSource> ALL = (ctx, builder) -> CommandSource.suggestMatching(MontureFiches.ids(), builder);

	private static final SuggestionProvider<ServerCommandSource> OWNED = (ctx, builder) -> {
		ServerPlayerEntity p = ctx.getSource().getPlayer();
		List<String> ids = p == null ? List.of() : MontureData.get(ctx.getSource().getServer()).of(p.getUuid());
		return CommandSource.suggestMatching(ids, builder);
	};

	public static void register(CommandDispatcher<ServerCommandSource> dispatcher) {
		var root = CommandManager.literal("monture");
		root.executes(MontureCommands::journal);
		root.then(CommandManager.literal("invoquer")
				.then(CommandManager.argument("id", StringArgumentType.word()).suggests(OWNED).executes(ctx -> summon(ctx, false))));
		root.then(CommandManager.literal("essai").requires(ShipPermissions::isAdmin)
				.then(CommandManager.argument("id", StringArgumentType.word()).suggests(ALL).executes(ctx -> summon(ctx, true))));
		root.then(CommandManager.literal("renvoyer").executes(ctx -> dismiss(ctx, ctx.getSource().getPlayerOrThrow()))
				.then(CommandManager.argument("joueur", EntityArgumentType.player()).requires(ShipPermissions::isAdmin)
						.executes(ctx -> dismiss(ctx, EntityArgumentType.getPlayer(ctx, "joueur")))));
		root.then(CommandManager.literal("liste").executes(MontureCommands::list));
		root.then(CommandManager.literal("donner").requires(ShipPermissions::isAdmin)
				.then(CommandManager.argument("joueur", EntityArgumentType.player())
						.then(CommandManager.argument("id", StringArgumentType.word()).suggests(ALL).executes(MontureCommands::give))));
		root.then(CommandManager.literal("retirer").requires(ShipPermissions::isAdmin)
				.then(CommandManager.argument("joueur", EntityArgumentType.player())
						.then(CommandManager.argument("id", StringArgumentType.word()).suggests(ALL).executes(MontureCommands::revoke))));
		dispatcher.register(root);
	}

	private static CommandSyntaxException error(String message) {
		return new SimpleCommandExceptionType(Text.literal(message)).create();
	}

	private static void ok(CommandContext<ServerCommandSource> ctx, String msg) {
		ctx.getSource().sendFeedback(() -> Text.literal(msg).formatted(Formatting.GREEN), false);
	}

	private static String id(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		String id = StringArgumentType.getString(ctx, "id").toLowerCase(Locale.ROOT);
		if (MontureFiches.get(id) == null) {
			throw error("Monture inconnue : « " + id + " » (connues : " + String.join(", ", MontureFiches.ids()) + ").");
		}
		return id;
	}

	private static int journal(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
		if (!ConfigManager.server().montures.actives) {
			throw error("Les montures sont désactivées sur ce serveur.");
		}
		MontureManager.sendJournal(p, true);
		return 1;
	}

	private static int summon(CommandContext<ServerCommandSource> ctx, boolean essai) throws CommandSyntaxException {
		ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
		String id = id(ctx);
		if (!essai && !MontureData.get(ctx.getSource().getServer()).owns(p.getUuid(), id)) {
			throw error("Vous ne possédez pas « " + Montures.name(id) + " » (votre journal : /monture).");
		}
		if (p.hasVehicle()) {
			p.stopRiding();
		}
		MontureManager.Result r = MontureManager.summonInFront(p, id, essai);
		if (!r.ok()) {
			throw error(r.message().isEmpty() ? "Patientez un instant." : r.message());
		}
		ok(ctx, r.message());
		return 1;
	}

	private static int dismiss(CommandContext<ServerCommandSource> ctx, ServerPlayerEntity p) {
		boolean had = MontureManager.dismiss(p.getUuid(), "renvoi");
		ctx.getSource().sendFeedback(() -> Text.literal(had ? "Monture de " + p.getGameProfile().name() + " renvoyée." : "Pas de monture invoquée.")
				.formatted(had ? Formatting.GREEN : Formatting.YELLOW), false);
		return had ? 1 : 0;
	}

	private static int list(CommandContext<ServerCommandSource> ctx) {
		ServerPlayerEntity p = ctx.getSource().getPlayer();
		if (p != null) {
			List<String> owned = MontureData.get(ctx.getSource().getServer()).of(p.getUuid());
			List<String> names = new ArrayList<>();
			for (String id : owned) {
				names.add(Montures.name(id));
			}
			ok(ctx, owned.isEmpty() ? "Votre journal des montures est vide." : "Vos montures (" + owned.size() + ") : " + String.join(", ", names) + ".");
			MontureEntity a = MontureManager.active(p.getUuid());
			if (a != null) {
				ok(ctx, "Monture active : " + Montures.name(a.ficheId()) + ".");
			}
		}
		if (ShipPermissions.isAdmin(ctx.getSource())) {
			List<String> known = new ArrayList<>();
			for (String id : MontureFiches.ids()) {
				MontureFiche f = MontureFiches.fiche(id);
				known.add(id + (f == null ? "" : " (" + f.sorte().id() + ")"));
			}
			ok(ctx, "Fiches lues (" + known.size() + ") : " + String.join(", ", known) + ".");
			for (MontureEntity m : MontureManager.all()) {
				ok(ctx, String.format(Locale.ROOT, "- %s de %s : %s %.0f %.0f %.0f, %d passager(s)", m.ficheId(), m.ownerName(),
						m.getEntityWorld().getRegistryKey().getValue(), m.getX(), m.getY(), m.getZ(), m.getPassengerList().size()));
			}
			if (!MontureFiches.problems().isEmpty()) {
				ctx.getSource().sendFeedback(() -> Text.literal(MontureFiches.problems().size() + " remarque(s) sur les fiches (journal du serveur).")
						.formatted(Formatting.YELLOW), false);
			}
		}
		return 1;
	}

	private static int give(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity p = EntityArgumentType.getPlayer(ctx, "joueur");
		String id = id(ctx);
		boolean added = MontureManager.acquire(ctx.getSource().getServer(), p.getUuid(), id, "commande");
		ItemStack stack = Montures.stack(id);
		if (!stack.isEmpty()) {
			p.getInventory().offerOrDrop(stack);
		}
		ok(ctx, Montures.name(id) + (added ? " ajoutée au journal de " : " déjà dans le journal de ") + p.getGameProfile().name()
				+ (stack.isEmpty() ? "." : " (objet d'invocation donné)."));
		return 1;
	}

	private static int revoke(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity p = EntityArgumentType.getPlayer(ctx, "joueur");
		String id = StringArgumentType.getString(ctx, "id").toLowerCase(Locale.ROOT);
		boolean had = MontureManager.revoke(ctx.getSource().getServer(), p.getUuid(), id);
		ok(ctx, had ? Montures.name(id) + " retirée du journal de " + p.getGameProfile().name() + "." : p.getGameProfile().name() + " n'avait pas cette monture.");
		return had ? 1 : 0;
	}
}
