package fr.medievalships.command;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.UUID;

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
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;

import fr.medievalships.caravan.CaravanCoats;
import fr.medievalships.caravan.CaravanData;
import fr.medievalships.caravan.CaravanEntity;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.caravan.Caravans;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanSpecs;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseCoat;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.entity.ShipPermissions;

/**
 * {@code /caravane} (1.42.0). Admin commands like {@code /ship} ({@code adminPermissionLevel}), except
 * {@code /caravane renvoyer} without a player, for one's own caravan:
 * <ul>
 * <li>{@code invoquer <type> [joueur]}: summons the caravan of the executor (or of the player) in front of him;</li>
 * <li>{@code renvoyer [joueur]}: dismisses one's own caravan (or a player's);</li>
 * <li>{@code donner <joueur> <type>}: gives the summoning item;</li>
 * <li>{@code liste}: the caravans that exist now;</li>
 * <li>{@code test}: the ten caravans in a row in front of the executor (dismissed with his caravan);</li>
 * <li>{@code autoriser [joueur] [proprietaire]}, {@code retirer <joueur> [proprietaire]}: the owner's list of passengers
 * (open to every player for his own caravan with the setting {@code caravanes.playersMayAuthorize});</li>
 * <li>1.44.0: {@code robe [robe] [marques]}: the coat of one's own horse (every player; {@code defaut}: each caravan's
 * own), saved and shown at once.</li>
 * </ul>
 */
public final class CaravanCommands {
	private CaravanCommands() {
	}

	private static final SuggestionProvider<ServerCommandSource> TYPES = (ctx, builder) -> CommandSource
			.suggestMatching(CaravanType.ALL.stream().map(CaravanType::id), builder);

	private static final SuggestionProvider<ServerCommandSource> LISTED = (ctx, builder) -> {
		List<String> names = new ArrayList<>();
		ServerPlayerEntity p = ctx.getSource().getPlayer();
		if (p != null) {
			names.addAll(CaravanData.get(ctx.getSource().getServer()).authorized(p.getUuid()));
		}
		names.addAll(ctx.getSource().getPlayerNames());
		return CommandSource.suggestMatching(names, builder);
	};

	private static boolean mayAuthorize(ServerCommandSource source) {
		return ShipPermissions.isAdmin(source) || ConfigManager.server().caravanes.playersMayAuthorize;
	}

	public static void register(CommandDispatcher<ServerCommandSource> dispatcher) {
		var root = CommandManager.literal("caravane");
		root.then(CommandManager.literal("invoquer").requires(ShipPermissions::isAdmin)
				.then(CommandManager.argument("type", StringArgumentType.word()).suggests(TYPES)
						.executes(ctx -> summon(ctx, ctx.getSource().getPlayerOrThrow()))
						.then(CommandManager.argument("joueur", EntityArgumentType.player())
								.executes(ctx -> summon(ctx, EntityArgumentType.getPlayer(ctx, "joueur"))))));
		root.then(CommandManager.literal("renvoyer")
				.executes(ctx -> dismiss(ctx, ctx.getSource().getPlayerOrThrow()))
				.then(CommandManager.argument("joueur", EntityArgumentType.player()).requires(ShipPermissions::isAdmin)
						.executes(ctx -> dismiss(ctx, EntityArgumentType.getPlayer(ctx, "joueur")))));
		root.then(CommandManager.literal("donner").requires(ShipPermissions::isAdmin)
				.then(CommandManager.argument("joueur", EntityArgumentType.player())
						.then(CommandManager.argument("type", StringArgumentType.word()).suggests(TYPES)
								.executes(CaravanCommands::give))));
		root.then(CommandManager.literal("liste").requires(ShipPermissions::isAdmin).executes(CaravanCommands::list));
		root.then(CommandManager.literal("test").requires(ShipPermissions::isAdmin).executes(CaravanCommands::testRow));
		root.then(CommandManager.literal("autoriser").requires(CaravanCommands::mayAuthorize)
				.executes(ctx -> listAuthorized(ctx, ctx.getSource().getPlayerOrThrow()))
				.then(CommandManager.argument("joueur", EntityArgumentType.player())
						.executes(ctx -> authorize(ctx, ctx.getSource().getPlayerOrThrow(), EntityArgumentType.getPlayer(ctx, "joueur")))
						.then(CommandManager.argument("proprietaire", EntityArgumentType.player()).requires(ShipPermissions::isAdmin)
								.executes(ctx -> authorize(ctx, EntityArgumentType.getPlayer(ctx, "proprietaire"), EntityArgumentType.getPlayer(ctx, "joueur"))))));
		root.then(CommandManager.literal("retirer").requires(CaravanCommands::mayAuthorize)
				.then(CommandManager.argument("joueur", StringArgumentType.word()).suggests(LISTED)
						.executes(ctx -> revoke(ctx, ctx.getSource().getPlayerOrThrow(), StringArgumentType.getString(ctx, "joueur")))
						.then(CommandManager.argument("proprietaire", EntityArgumentType.player()).requires(ShipPermissions::isAdmin)
								.executes(ctx -> revoke(ctx, EntityArgumentType.getPlayer(ctx, "proprietaire"), StringArgumentType.getString(ctx, "joueur"))))));
		// 1.44.0: the coat of one's own horse, for every player (team Z2)
		root.then(CommandManager.literal("robe")
				.executes(CaravanCommands::showCoat)
				.then(CommandManager.argument("robe", StringArgumentType.word()).suggests(ROBES)
						.executes(ctx -> setCoat(ctx, StringArgumentType.getString(ctx, "robe"), ""))
						.then(CommandManager.argument("marques", StringArgumentType.word()).suggests(MARKS)
								.executes(ctx -> setCoat(ctx, StringArgumentType.getString(ctx, "robe"), StringArgumentType.getString(ctx, "marques"))))));
		dispatcher.register(root);
	}

	private static CaravanType type(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		String s = StringArgumentType.getString(ctx, "type");
		CaravanType t = CaravanType.byId(s);
		if (t == null) {
			throw error("Caravane inconnue : « " + s + " » (types : " + String.join(", ", CaravanType.ALL.stream().map(CaravanType::id).toList()) + ").");
		}
		return t;
	}

	private static CommandSyntaxException error(String message) {
		return new SimpleCommandExceptionType(Text.literal(message)).create();
	}

	private static void ok(CommandContext<ServerCommandSource> ctx, String msg) {
		ctx.getSource().sendFeedback(() -> Text.literal(msg).formatted(Formatting.GREEN), false);
	}

	private static int summon(CommandContext<ServerCommandSource> ctx, ServerPlayerEntity player) throws CommandSyntaxException {
		CaravanType t = type(ctx);
		if (player.hasVehicle() && !(player.getVehicle() instanceof CaravanEntity c && c.isOwner(player))) {
			player.stopRiding();
		}
		CaravanManager.Result r = CaravanManager.summonInFront(player, t);
		if (!r.ok()) {
			throw error(r.message().isEmpty() ? "Une invocation vient d'avoir lieu : réessayez dans un instant." : r.message());
		}
		ok(ctx, r.message() + " (propriétaire : " + player.getGameProfile().name() + ")");
		return 1;
	}

	private static int dismiss(CommandContext<ServerCommandSource> ctx, ServerPlayerEntity player) throws CommandSyntaxException {
		if (!CaravanManager.dismiss(player.getUuid(), "renvoi")) {
			throw error(player == ctx.getSource().getPlayer() ? "Vous n'avez pas de caravane invoquée."
					: player.getGameProfile().name() + " n'a pas de caravane invoquée.");
		}
		ok(ctx, "Caravane de " + player.getGameProfile().name() + " renvoyée.");
		return 1;
	}

	private static int give(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity player = EntityArgumentType.getPlayer(ctx, "joueur");
		CaravanType t = type(ctx);
		player.getInventory().offerOrDrop(new ItemStack(Caravans.item(t)));
		ok(ctx, "Objet d'invocation « " + t.nameFr() + " » donné à " + player.getGameProfile().name() + ".");
		return 1;
	}

	private static int list(CommandContext<ServerCommandSource> ctx) {
		List<CaravanEntity> all = CaravanManager.all();
		if (all.isEmpty()) {
			ok(ctx, "Aucune caravane invoquée.");
			return 0;
		}
		ok(ctx, all.size() + " caravane(s) :");
		for (CaravanEntity c : all) {
			ok(ctx, String.format(Locale.ROOT, "- %s de %s : %s %.0f %.0f %.0f, %d passager(s), %.2f bloc/tick", c.caravanType().nameFr(), c.ownerName(),
					c.getEntityWorld().getRegistryKey().getValue(), c.getX(), c.getY(), c.getZ(), c.getPassengerList().size(), c.forwardSpeed()));
		}
		return all.size();
	}

	/** The ten caravans in a row in front of the executor, side by side, facing his way. */
	private static int testRow(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity player = ctx.getSource().getPlayerOrThrow();
		ServerWorld world = player.getEntityWorld();
		CaravanManager.dismiss(player.getUuid(), "renvoi");
		float yaw = player.getYaw();
		double fx = CaravanMotion.fx(yaw), fz = CaravanMotion.fz(yaw), lx = -fz, lz = fx;
		int n = 0;
		List<String> failed = new ArrayList<>();
		for (int i = 0; i < CaravanType.ALL.size(); i++) {
			CaravanType t = CaravanType.ALL.get(i);
			double side = (i - (CaravanType.ALL.size() - 1) / 2.0) * 4.5;
			double sx = player.getX() + lx * side, sz = player.getZ() + lz * side;
			double[] spot = CaravanManager.findSpot(world, CaravanSpecs.get(t), sx, player.getY(), sz, yaw, null);
			if (spot == null) {
				failed.add(t.id());
				continue;
			}
			if (CaravanManager.summonAt(player, t, world, spot[0], spot[1], spot[2], yaw, true).ok()) {
				n++;
			} else {
				failed.add(t.id());
			}
		}
		ok(ctx, n + " caravane(s) de test invoquée(s)" + (failed.isEmpty() ? "." : " ; pas de place pour : " + String.join(", ", failed) + ".")
				+ " « /caravane renvoyer » les renvoie toutes.");
		return n;
	}

	private static int listAuthorized(CommandContext<ServerCommandSource> ctx, ServerPlayerEntity owner) {
		List<String> names = CaravanData.get(ctx.getSource().getServer()).authorized(owner.getUuid());
		ok(ctx, names.isEmpty() ? "Personne n'est autorisé dans votre caravane (en plus de votre équipe)."
				: "Autorisés dans votre caravane : " + String.join(", ", names) + ".");
		return names.size();
	}

	private static int authorize(CommandContext<ServerCommandSource> ctx, ServerPlayerEntity owner, ServerPlayerEntity player) throws CommandSyntaxException {
		if (owner == player) {
			throw error("Le propriétaire monte toujours dans sa caravane.");
		}
		boolean added = CaravanData.get(ctx.getSource().getServer()).authorize(owner.getUuid(), player.getUuid(), player.getGameProfile().name());
		ok(ctx, player.getGameProfile().name() + (added ? " peut maintenant monter" : " pouvait déjà monter") + " dans la caravane de "
				+ owner.getGameProfile().name() + ".");
		return 1;
	}

	private static int revoke(CommandContext<ServerCommandSource> ctx, ServerPlayerEntity owner, String name) throws CommandSyntaxException {
		CaravanData data = CaravanData.get(ctx.getSource().getServer());
		ServerPlayerEntity online = ctx.getSource().getServer().getPlayerManager().getPlayer(name);
		UUID id = online != null ? online.getUuid() : null;
		boolean removed = id != null ? data.revoke(owner.getUuid(), id) : data.revokeByName(owner.getUuid(), name);
		if (!removed && id != null) {
			removed = data.revokeByName(owner.getUuid(), name);
		}
		if (!removed) {
			throw error(name + " n'est pas dans la liste de la caravane de " + owner.getGameProfile().name() + ".");
		}
		ok(ctx, name + " ne peut plus monter dans la caravane de " + owner.getGameProfile().name() + " (sauf s'il est de la même équipe).");
		return 1;
	}

	// ------------------------------------------------------------------ 1.44.0: the horse's coat (team Z2)

	private static final SuggestionProvider<ServerCommandSource> ROBES = (ctx, builder) -> CommandSource.suggestMatching(HorseCoat.robeWords(), builder);
	private static final SuggestionProvider<ServerCommandSource> MARKS = (ctx, builder) -> CommandSource.suggestMatching(HorseCoat.marksWords(), builder);

	private static int showCoat(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity player = ctx.getSource().getPlayerOrThrow();
		HorseCoat.Choice c = CaravanCoats.get(ctx.getSource().getServer(), player.getUuid());
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.robe.actuelle", "Robe de votre cheval : %s.",
				CaravanCoats.describe(c)), false);
		return 1;
	}

	private static int setCoat(CommandContext<ServerCommandSource> ctx, String robe, String marks) throws CommandSyntaxException {
		ServerPlayerEntity player = ctx.getSource().getPlayerOrThrow();
		HorseCoat.Robe r = null;
		if (!robe.equalsIgnoreCase("defaut") && !robe.equalsIgnoreCase("défaut")) {
			r = HorseCoat.Robe.byId(robe);
			if (r == null) {
				throw new SimpleCommandExceptionType(Text.translatableWithFallback("medievalships.caravane.robe.inconnue", "Robe inconnue : %s. Robes : %s.",
						robe, String.join(", ", HorseCoat.robeWords()))).create();
			}
		}
		HorseCoat.Marks m = HorseCoat.Marks.byId(marks);
		if (m == null) {
			throw new SimpleCommandExceptionType(Text.translatableWithFallback("medievalships.caravane.robe.marques_inconnues",
					"Marques inconnues : %s. Marques : %s.", marks, String.join(", ", HorseCoat.marksWords()))).create();
		}
		HorseCoat.Choice c = new HorseCoat.Choice(r, m);
		CaravanCoats.set(ctx.getSource().getServer(), player.getUuid(), c);
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.robe.choisie", "Nouvelle robe de votre cheval : %s.",
				CaravanCoats.describe(c)).formatted(Formatting.GREEN), false);
		return 1;
	}
}
