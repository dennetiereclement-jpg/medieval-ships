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
 * own), saved and shown at once;</li>
 * <li>1.48.0: {@code armure [<style> | auto | aucune]}: the barding of one's own horse (every player, with the setting
 * {@code caravanes.armorChoice}), saved and shown at once; {@code cheval} tells it too.</li>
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
		// 1.46.0: the companion horse (team A): its name, its sheet (name, bond, spurs, coat), for every player
		root.then(CommandManager.literal("nom")
				.executes(CaravanCommands::showHorseName)
				.then(CommandManager.argument("nom", StringArgumentType.greedyString())
						.executes(ctx -> setHorseName(ctx, StringArgumentType.getString(ctx, "nom")))));
		root.then(CommandManager.literal("cheval").executes(CaravanCommands::horseSheet));
		root.then(fr.medievalships.caravan.CaravanRoute.command()); // 1.47 A: /caravane destination [<x> <z> | maison | effacer]
		root.then(CommandManager.literal("carnet").executes(CaravanCommands::journal147)); // 1.47.0 (team C): the travel journal
		// 1.48.0 (team C): the barding of one's own horse, for every player
		root.then(CommandManager.literal("armure")
				.executes(CaravanCommands::showArmor148)
				.then(CommandManager.argument("style", StringArgumentType.greedyString()).suggests(ARMORS)
						.executes(ctx -> setArmor148(ctx, StringArgumentType.getString(ctx, "style")))));
		// 1.49.0 (équipe B): the camp (bivouac) of one's own caravan: pitched, or folded when it stands
		root.then(CommandManager.literal("camp").executes(ctx -> {
			ServerPlayerEntity player = ctx.getSource().getPlayerOrThrow();
			Text t = fr.medievalships.caravan.CaravanBivouac.campCommand(player);
			ctx.getSource().sendFeedback(() -> t, false);
			return 1;
		}));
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

	// ------------------------------------------------------------------ the companion horse (1.46.0, team A)

	private static int showHorseName(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity player = ctx.getSource().getPlayerOrThrow();
		String n = fr.medievalships.caravan.CaravanBond.name(ctx.getSource().getServer(), player.getUuid());
		ctx.getSource().sendFeedback(() -> n.isEmpty()
				? Text.translatableWithFallback("medievalships.caravane.cheval.sans_nom",
						"Votre cheval n'a pas encore de nom : /caravane nom <nom>, ou une étiquette renommée sur le cheval.")
				: Text.translatableWithFallback("medievalships.caravane.cheval.nom", "Votre cheval s'appelle %s.", n), false);
		return 1;
	}

	private static int setHorseName(CommandContext<ServerCommandSource> ctx, String raw) throws CommandSyntaxException {
		ServerPlayerEntity player = ctx.getSource().getPlayerOrThrow();
		boolean clear = fr.medievalships.core.caravan.HorseCare.clears(raw);
		String n = clear ? "" : fr.medievalships.core.caravan.HorseCare.cleanName(raw);
		if (!clear && n.isEmpty()) {
			throw new SimpleCommandExceptionType(Text.translatableWithFallback("medievalships.caravane.cheval.nom_invalide",
					"Ce nom ne convient pas (au plus %s caractères).", fr.medievalships.core.caravan.HorseCare.NAME_MAX)).create();
		}
		if (!fr.medievalships.caravan.CaravanBond.setName(ctx.getSource().getServer(), player.getUuid(), n)) {
			ctx.getSource().sendFeedback(() -> n.isEmpty()
					? Text.translatableWithFallback("medievalships.caravane.cheval.sans_nom",
							"Votre cheval n'a pas encore de nom : /caravane nom <nom>, ou une étiquette renommée sur le cheval.")
					: Text.translatableWithFallback("medievalships.caravane.cheval.nom_deja", "Votre cheval s'appelle déjà %s.", n), false);
			return 0;
		}
		ctx.getSource().sendFeedback(() -> (n.isEmpty()
				? Text.translatableWithFallback("medievalships.caravane.cheval.nom_efface", "Votre cheval n'a plus de nom.")
				: Text.translatableWithFallback("medievalships.caravane.cheval.nomme", "Votre cheval s'appelle désormais %s.", n)).formatted(Formatting.GREEN),
				false);
		return 1;
	}

	/** {@code /caravane cheval}: his horse's name, its bond (hearts, points, bonuses), its spurs, its coat. */
	private static int horseSheet(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity player = ctx.getSource().getPlayerOrThrow();
		net.minecraft.server.MinecraftServer server = ctx.getSource().getServer();
		UUID o = player.getUuid();
		fr.medievalships.core.caravan.CaravanSettings cs = ConfigManager.server().caravanes;
		String name = fr.medievalships.caravan.CaravanBond.name(server, o);
		fr.medievalships.core.caravan.HorseBond b = CaravanData.get(server).bond(o);
		int hearts = b.hearts();
		String next = hearts >= fr.medievalships.core.caravan.HorseBond.MAX_HEARTS ? "lien au plus haut"
				: String.format(Locale.ROOT, "%d / %d points pour le cœur suivant", (int) Math.floor(b.points()),
						(int) Math.ceil(fr.medievalships.core.caravan.HorseBond.threshold(hearts + 1, cs.bondHearts)));
		CaravanEntity c = CaravanManager.active(o);
		String spurs;
		if (c != null && !c.isRemoved()) {
			spurs = c.spursReady() + " / " + c.spursMax() + (c.spursBonus() > 0 ? " (+1 doré)" : "");
		} else {
			int max = cs.spurs > 0 ? cs.spurs + fr.medievalships.core.caravan.HorseBond.spurBonus(hearts, cs.bondSpurBonus) : 0;
			spurs = max + " (caravane non invoquée)";
		}
		List<String> bonus = new ArrayList<>();
		if (fr.medievalships.core.caravan.HorseBond.whistleBonus(hearts, cs.bondWhistleBonus) > 0) {
			bonus.add(String.format(Locale.ROOT, "sifflet entendu %d blocs plus loin", (int) Math.round(cs.bondWhistleBonus)));
		}
		if (cs.spurs > 0 && fr.medievalships.core.caravan.HorseBond.spurBonus(hearts, cs.bondSpurBonus) > 0) {
			bonus.add("+" + cs.bondSpurBonus + " éperon");
		}
		if (fr.medievalships.core.caravan.HorseBond.rechargeFactor(hearts, cs.bondRechargeCut) < 1) {
			bonus.add(String.format(Locale.ROOT, "éperons rechargés %d %% plus vite", (int) Math.round(cs.bondRechargeCut * 100)));
		}
		if (fr.medievalships.core.caravan.HorseBond.greets(hearts, cs.bondGreeting)) {
			bonus.add("il vous salue quand vous approchez");
		}
		String shown = name.isEmpty() ? "sans nom" : name;
		String bonuses = bonus.isEmpty() ? "aucun pour l'instant" : String.join(", ", bonus);
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.cheval.fiche_nom", "Votre cheval : %s.", shown)
				.formatted(Formatting.GOLD), false);
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.cheval.fiche_lien", "Lien : %s (%s).",
				fr.medievalships.core.caravan.HorseBond.heartsText(hearts), next), false);
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.cheval.fiche_bonus", "Bonus du lien : %s.", bonuses), false);
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.cheval.fiche_eperons", "Éperons : %s.", spurs), false);
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.cheval.fiche_robe", "Robe : %s.",
				CaravanCoats.describe(CaravanCoats.get(server, o))), false);
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.cheval.fiche_armure", "Armure : %s.", // 1.48.0
				fr.medievalships.caravan.CaravanArmors.describe(fr.medievalships.caravan.CaravanArmors.get(server, o))), false);
		return 1;
	}

	// ------------------------------------------------------------------ 1.48.0 (team C): the horse's armour

	private static final SuggestionProvider<ServerCommandSource> ARMORS = (ctx, builder) -> CommandSource
			.suggestMatching(fr.medievalships.core.caravan.HorseArmorStyle.words(), builder);

	/** {@code /caravane armure}: the barding his horse wears, and the styles to choose from. */
	private static int showArmor148(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity player = ctx.getSource().getPlayerOrThrow();
		net.minecraft.server.MinecraftServer server = ctx.getSource().getServer();
		fr.medievalships.core.caravan.HorseArmorStyle.Choice c = fr.medievalships.caravan.CaravanArmors.get(server, player.getUuid());
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.armure.actuelle", "Armure de votre cheval : %s.",
				fr.medievalships.caravan.CaravanArmors.describe(c)), false);
		if (!ConfigManager.server().caravanes.armorChoice) {
			ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.armure.interdite",
					"Le choix de l'armure est désactivé sur ce serveur : chaque cheval porte celle de sa caravane.").formatted(Formatting.GRAY), false);
			return 1;
		}
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.armure.liste", "Styles : %s.",
				fr.medievalships.caravan.CaravanArmors.list()).formatted(Formatting.GRAY), false);
		return 1;
	}

	/** {@code /caravane armure <style | auto | aucune>}: saved for his ten caravans, shown at once on those out. */
	private static int setArmor148(CommandContext<ServerCommandSource> ctx, String word) throws CommandSyntaxException {
		ServerPlayerEntity player = ctx.getSource().getPlayerOrThrow();
		if (!ConfigManager.server().caravanes.armorChoice) {
			throw new SimpleCommandExceptionType(Text.translatableWithFallback("medievalships.caravane.armure.interdite",
					"Le choix de l'armure est désactivé sur ce serveur : chaque cheval porte celle de sa caravane.")).create();
		}
		fr.medievalships.core.caravan.HorseArmorStyle.Choice c = fr.medievalships.core.caravan.HorseArmorStyle.parse(word);
		if (c == null) {
			throw new SimpleCommandExceptionType(Text.translatableWithFallback("medievalships.caravane.armure.inconnue", "Armure inconnue : %s. Styles : %s.",
					word, String.join(", ", fr.medievalships.core.caravan.HorseArmorStyle.words()))).create();
		}
		fr.medievalships.caravan.CaravanArmors.set(ctx.getSource().getServer(), player.getUuid(), c);
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.armure.choisie", "Nouvelle armure de votre cheval : %s.",
				fr.medievalships.caravan.CaravanArmors.describe(c)).formatted(Formatting.GREEN), false);
		return 1;
	}

	// ------------------------------------------------------------------ 1.47.0 (team C): the travel journal

	/** The most biomes named by {@code /caravane carnet} (the last ones crossed). */
	private static final int JOURNAL_BIOMES_SHOWN = 8;

	/** {@code /caravane carnet}: his travel journal (distance, time driven, biomes, fords, places, beasts, hearts, progress). */
	private static int journal147(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity player = ctx.getSource().getPlayerOrThrow();
		if (!ConfigManager.server().caravanes.journal) {
			throw error("Le carnet de route est désactivé sur ce serveur.");
		}
		fr.medievalships.core.caravan.CaravanJournal j = CaravanData.get(ctx.getSource().getServer()).journal(player.getUuid());
		int done = fr.medievalships.caravan.CaravanFinery.done(player);
		ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.caravane.carnet.titre", "Carnet de route de %s",
				player.getName().getString()).formatted(Formatting.GOLD), false);
		for (String line : j.lines(done, fr.medievalships.core.caravan.CaravanMilestones.total())) {
			ctx.getSource().sendFeedback(() -> Text.literal("  " + line), false);
		}
		if (!j.biomes.isEmpty()) {
			net.minecraft.text.MutableText names = Text.literal("  ");
			int from = Math.max(0, j.biomes.size() - JOURNAL_BIOMES_SHOWN);
			if (from > 0) {
				names.append("… ");
			}
			for (int i = from; i < j.biomes.size(); i++) {
				net.minecraft.util.Identifier id = net.minecraft.util.Identifier.tryParse(j.biomes.get(i));
				names.append(id == null ? Text.literal(j.biomes.get(i)) : Text.translatable(id.toTranslationKey("biome")));
				if (i + 1 < j.biomes.size()) {
					names.append(", ");
				}
			}
			ctx.getSource().sendFeedback(() -> names.formatted(Formatting.GRAY), false);
		}
		return 1;
	}
}
