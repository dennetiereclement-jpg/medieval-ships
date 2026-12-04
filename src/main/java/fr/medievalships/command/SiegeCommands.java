package fr.medievalships.command;

import java.util.Collection;
import java.util.List;
import java.util.Locale;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.DoubleArgumentType;
import com.mojang.brigadier.arguments.IntegerArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.exceptions.SimpleCommandExceptionType;

import net.minecraft.command.CommandSource;
import net.minecraft.command.argument.BlockPosArgumentType;
import net.minecraft.command.argument.EntityArgumentType;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.math.BlockPos;

import fr.medievalships.bataille.BatailleEventsServer;
import fr.medievalships.bataille.SiegeEngines;
import fr.medievalships.core.BatailleEvents;
import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.SiegeEngine;
import fr.medievalships.core.SiegeStock;
import fr.medievalships.entity.ShipPermissions;
import fr.medievalships.necro.NecroBlockEntity;
import fr.medievalships.tent.TentCollisions;

/**
 * The siege's admin commands (1.41.0), added to {@code /bataille} (admins, command blocks, quest scripts):
 * <ul>
 * <li>{@code /bataille etat <x y z> <etat>}: an engine {@code charge|decharge|endommage|construction}, a war tent
 * {@code intacte|endommagee|detruite}, in place (same anchor and facing);</li>
 * <li>{@code /bataille evenement lier <id> <x y z>}, {@code ... lier <id> rayon <r>}, {@code ... delier <x y z>},
 * {@code ... reinitialiser <id>}, {@code ... etat <id> <etat>}, {@code ... liste}: the battle events;</li>
 * <li>{@code /bataille stock <x y z> info|illimite|remplir|limite [n]|reappro oui|non [secondes]}: one stock's mode;</li>
 * <li>{@code /bataille munition <joueurs> boulet|fleche|aucune}: an ammunition put in (or taken out of) the arms;</li>
 * <li>{@code /bataille engin <x y z> info|tirer|recharger}: an engine's state, a shot or a reload without ammunition.</li>
 * </ul>
 */
public final class SiegeCommands {
	private SiegeCommands() {
	}

	private static final List<String> STATES = List.of("charge", "decharge", "endommage", "construction", "intacte", "endommagee", "detruite");

	public static void register(CommandDispatcher<ServerCommandSource> dispatcher) {
		LiteralArgumentBuilder<ServerCommandSource> root = CommandManager.literal("bataille").requires(ShipPermissions::isAdmin);
		root.then(CommandManager.literal("etat").then(CommandManager.argument("pos", BlockPosArgumentType.blockPos())
				.then(CommandManager.argument("etat", StringArgumentType.word()).suggests((c, b) -> CommandSource.suggestMatching(STATES, b))
						.executes(ctx -> state(ctx, BlockPosArgumentType.getLoadedBlockPos(ctx, "pos"), StringArgumentType.getString(ctx, "etat"))))));
		root.then(CommandManager.literal("evenement")
				.then(CommandManager.literal("lier").then(CommandManager.argument("id", StringArgumentType.word())
						.then(CommandManager.literal("rayon").then(CommandManager.argument("r", DoubleArgumentType.doubleArg(0.5, 256))
								.executes(ctx -> linkRadius(ctx, StringArgumentType.getString(ctx, "id"), DoubleArgumentType.getDouble(ctx, "r")))))
						.then(CommandManager.argument("pos", BlockPosArgumentType.blockPos())
								.executes(ctx -> link(ctx, StringArgumentType.getString(ctx, "id"), BlockPosArgumentType.getLoadedBlockPos(ctx, "pos"))))))
				.then(CommandManager.literal("delier").then(CommandManager.argument("pos", BlockPosArgumentType.blockPos())
						.executes(ctx -> unlink(ctx, BlockPosArgumentType.getLoadedBlockPos(ctx, "pos")))))
				.then(CommandManager.literal("reinitialiser").then(CommandManager.argument("id", StringArgumentType.word()).suggests(SiegeCommands::events)
						.executes(ctx -> reset(ctx, StringArgumentType.getString(ctx, "id")))))
				.then(CommandManager.literal("etat").then(CommandManager.argument("id", StringArgumentType.word()).suggests(SiegeCommands::events)
						.then(CommandManager.argument("etat", StringArgumentType.word()).suggests((c, b) -> CommandSource.suggestMatching(STATES, b))
								.executes(ctx -> eventState(ctx, StringArgumentType.getString(ctx, "id"), StringArgumentType.getString(ctx, "etat"))))))
				.then(CommandManager.literal("liste").executes(SiegeCommands::list)));
		var stockPos = CommandManager.argument("pos", BlockPosArgumentType.blockPos());
		stockPos.then(CommandManager.literal("info").executes(ctx -> stock(ctx, "info", -1, -1)));
		stockPos.then(CommandManager.literal("illimite").executes(ctx -> stock(ctx, "illimite", -1, -1)));
		stockPos.then(CommandManager.literal("remplir").executes(ctx -> stock(ctx, "remplir", -1, -1)));
		stockPos.then(CommandManager.literal("limite").executes(ctx -> stock(ctx, "limite", -1, -1))
				.then(CommandManager.argument("n", IntegerArgumentType.integer(0, SiegeStock.MAX_COUNT))
						.executes(ctx -> stock(ctx, "limite", IntegerArgumentType.getInteger(ctx, "n"), -1))));
		stockPos.then(CommandManager.literal("reappro")
				.then(CommandManager.literal("non").executes(ctx -> stock(ctx, "reappro_non", -1, -1)))
				.then(CommandManager.literal("oui").executes(ctx -> stock(ctx, "reappro_oui", -1, -1))
						.then(CommandManager.argument("secondes", IntegerArgumentType.integer(1, 86400))
								.executes(ctx -> stock(ctx, "reappro_oui", -1, IntegerArgumentType.getInteger(ctx, "secondes"))))));
		root.then(CommandManager.literal("stock").then(stockPos));
		var players = CommandManager.argument("joueurs", EntityArgumentType.players());
		for (String a : new String[] {"boulet", "fleche", "aucune"}) {
			players.then(CommandManager.literal(a).executes(ctx -> ammo(ctx, EntityArgumentType.getPlayers(ctx, "joueurs"), a)));
		}
		root.then(CommandManager.literal("munition").then(players));
		var enginePos = CommandManager.argument("pos", BlockPosArgumentType.blockPos());
		enginePos.then(CommandManager.literal("info").executes(ctx -> engine(ctx, "info")));
		enginePos.then(CommandManager.literal("tirer").executes(ctx -> engine(ctx, "tirer")));
		enginePos.then(CommandManager.literal("recharger").executes(ctx -> engine(ctx, "recharger")));
		root.then(CommandManager.literal("engin").then(enginePos));
		dispatcher.register(root);
	}

	private static java.util.concurrent.CompletableFuture<com.mojang.brigadier.suggestion.Suggestions> events(CommandContext<ServerCommandSource> ctx,
			com.mojang.brigadier.suggestion.SuggestionsBuilder b) {
		return CommandSource.suggestMatching(BatailleEventsServer.eventIds(ctx.getSource().getServer()), b);
	}

	private static void ok(CommandContext<ServerCommandSource> ctx, String msg) {
		ctx.getSource().sendFeedback(() -> Text.literal(msg).formatted(Formatting.GREEN), true);
	}

	private static CommandSyntaxException error(String msg) {
		return new SimpleCommandExceptionType(Text.literal(msg)).create();
	}

	private static String label(fr.medievalships.core.TentType t) {
		String n = t.frenchName();
		return "« " + Character.toUpperCase(n.charAt(0)) + n.substring(1) + " »";
	}

	private static int state(CommandContext<ServerCommandSource> ctx, BlockPos pos, String state) throws CommandSyntaxException {
		ServerWorld world = ctx.getSource().getWorld();
		String problem = BatailleEventsServer.setObjectState(world, pos, state);
		if (problem != null) {
			throw error(problem);
		}
		TentCollisions.Placed p = BatailleEventsServer.placedAt(world, pos);
		ok(ctx, (p == null ? "L'objet" : label(p.type())) + " en " + (p == null ? pos : p.pos()).toShortString() + " : état « "
				+ state.toLowerCase(Locale.ROOT) + " ».");
		return 1;
	}

	private static int link(CommandContext<ServerCommandSource> ctx, String id, BlockPos pos) throws CommandSyntaxException {
		if (!BatailleEvents.validId(id)) {
			throw error("Identifiant d'événement invalide : « " + id + " » (lettres, chiffres, _ - . :).");
		}
		BatailleEvents.Linked o = BatailleEventsServer.link(ctx.getSource().getServer(), id, ctx.getSource().getWorld(), pos);
		if (o == null) {
			throw error("Pas de décoration de champ de bataille en " + pos.toShortString() + ".");
		}
		ok(ctx, String.format(Locale.ROOT, "Objet (%s) en %s lié à l'événement « %s » : son état actuel sera rétabli par « reinitialiser ».", o.kind,
				o.where(), id));
		return 1;
	}

	private static int linkRadius(CommandContext<ServerCommandSource> ctx, String id, double r) throws CommandSyntaxException {
		if (!BatailleEvents.validId(id)) {
			throw error("Identifiant d'événement invalide : « " + id + " » (lettres, chiffres, _ - . :).");
		}
		int n = BatailleEventsServer.linkRadius(ctx.getSource().getServer(), id, ctx.getSource().getWorld(), ctx.getSource().getPosition(), r);
		if (n == 0) {
			throw error(String.format(Locale.FRANCE, "Aucun objet de champ de bataille à moins de %.1f blocs.", r));
		}
		ok(ctx, String.format(Locale.FRANCE, "%d objet(s) à moins de %.1f blocs liés à l'événement « %s ».", n, r, id));
		return n;
	}

	private static int unlink(CommandContext<ServerCommandSource> ctx, BlockPos pos) throws CommandSyntaxException {
		if (!BatailleEventsServer.unlink(ctx.getSource().getServer(), ctx.getSource().getWorld(), pos)) {
			throw error("L'objet en " + pos.toShortString() + " n'est lié à aucun événement.");
		}
		ok(ctx, "Objet en " + pos.toShortString() + " délié.");
		return 1;
	}

	private static int reset(CommandContext<ServerCommandSource> ctx, String id) throws CommandSyntaxException {
		int[] r = BatailleEventsServer.reset(ctx.getSource().getServer(), id);
		if (r == null) {
			throw error("Événement inconnu : « " + id + " ».");
		}
		ok(ctx, String.format(Locale.ROOT, "Événement « %s » réinitialisé : %d objet(s) rétabli(s)%s.", id, r[0],
				r[1] == 0 ? "" : ", " + r[1] + " le seront au chargement de leur tronçon"));
		return r[0] + r[1];
	}

	private static int eventState(CommandContext<ServerCommandSource> ctx, String id, String state) throws CommandSyntaxException {
		String s = state.toLowerCase(Locale.ROOT);
		if (!STATES.contains(s)) {
			throw error("État inconnu : « " + state + " » (états : " + String.join(", ", STATES) + ").");
		}
		int[] r = BatailleEventsServer.setState(ctx.getSource().getServer(), id, s);
		if (r == null) {
			throw error("Événement inconnu : « " + id + " ».");
		}
		ok(ctx, String.format(Locale.ROOT, "Événement « %s » : état « %s » pour %d objet(s)%s%s.", id, s, r[0],
				r[1] == 0 ? "" : ", " + r[1] + " au chargement de leur tronçon", r[2] == 0 ? "" : " (" + r[2] + " non concerné(s))"));
		return r[0] + r[1];
	}

	private static int list(CommandContext<ServerCommandSource> ctx) {
		BatailleEventsServer.Data d = BatailleEventsServer.data(ctx.getSource().getServer());
		if (d.contents().events.isEmpty()) {
			ok(ctx, "Aucun événement de bataille.");
			return 0;
		}
		ok(ctx, d.contents().events.size() + " événement(s) de bataille :");
		for (BatailleEvents.Event e : d.contents().events.values()) {
			int pending = BatailleEvents.pendingCount(e);
			StringBuilder b = new StringBuilder();
			for (int i = 0; i < Math.min(4, e.objects.size()); i++) {
				b.append(i == 0 ? "" : ", ").append(e.objects.get(i).kind).append(' ').append(e.objects.get(i).where());
			}
			ok(ctx, String.format(Locale.ROOT, "- %s : %d objet(s) (génération %d%s) : %s%s", e.id, e.objects.size(), e.generation,
					pending == 0 ? "" : ", " + pending + " en attente de chargement", b, e.objects.size() > 4 ? "..." : ""));
		}
		return d.contents().events.size();
	}

	private static int stock(CommandContext<ServerCommandSource> ctx, String what, int n, int seconds) throws CommandSyntaxException {
		ServerWorld world = ctx.getSource().getWorld();
		BlockPos at = BlockPosArgumentType.getLoadedBlockPos(ctx, "pos");
		TentCollisions.Placed p = BatailleEventsServer.placedAt(world, at);
		if (p == null || BatailleTypes.stocks(p.type()).isEmpty() || !(world.getBlockEntity(p.pos()) instanceof NecroBlockEntity be)) {
			throw error("Pas de stock de munitions en " + at.toShortString() + ".");
		}
		List<SiegeStock.Zone> zones = BatailleTypes.stocks(p.type());
		List<SiegeStock.Counter> counters = SiegeEngines.counters(world, be);
		long now = world.getTime();
		for (int i = 0; i < counters.size(); i++) {
			SiegeStock.Counter c = counters.get(i);
			switch (what) {
				case "illimite" -> c.mode = SiegeStock.Mode.ILLIMITE;
				case "limite" -> {
					c.mode = SiegeStock.Mode.LIMITE;
					c.capacity = SiegeStock.capacity(zones.get(i), fr.medievalships.data.ConfigManager.server().bataille.stockLimitedCount);
					c.count = n < 0 ? c.capacity : Math.min(n, Math.max(c.capacity, n));
					c.capacity = Math.max(c.capacity, c.count);
					c.last = now;
				}
				case "remplir" -> c.fill(now);
				case "reappro_oui" -> {
					c.resupply = true;
					if (seconds > 0) {
						c.interval = seconds * 20;
					}
					c.last = now;
				}
				case "reappro_non" -> c.resupply = false;
				default -> {
				}
			}
		}
		be.siegeChanged(world);
		ok(ctx, label(p.type()) + " en " + p.pos().toShortString() + " :");
		for (int i = 0; i < counters.size(); i++) {
			ok(ctx, "- " + zones.get(i).ammo().french() + " : " + counters.get(i).describe());
		}
		return counters.size();
	}

	private static int ammo(CommandContext<ServerCommandSource> ctx, Collection<ServerPlayerEntity> players, String what) {
		SiegeEngine.Ammo a = SiegeEngine.Ammo.of(what);
		int n = 0;
		for (ServerPlayerEntity p : players) {
			n += SiegeEngines.give(p, a) ? 1 : 0;
		}
		ok(ctx, a == null ? "Bras vidés : " + n + " joueur(s)." : n + " joueur(s) portent maintenant " + SiegeEngine.article(a) + ".");
		return n;
	}

	private static int engine(CommandContext<ServerCommandSource> ctx, String what) throws CommandSyntaxException {
		ServerWorld world = ctx.getSource().getWorld();
		BlockPos at = BlockPosArgumentType.getLoadedBlockPos(ctx, "pos");
		TentCollisions.Placed p = BatailleEventsServer.placedAt(world, at);
		if (p == null || SiegeEngines.spec(p.type()) == null) {
			throw error("Pas d'engin de siège en " + at.toShortString() + ".");
		}
		String problem = switch (what) {
			case "tirer" -> SiegeEngines.fire(world, p.pos(), null);
			case "recharger" -> SiegeEngines.reloadFree(world, p.pos());
			default -> null;
		};
		if (problem != null) {
			throw error(problem);
		}
		NecroBlockEntity be = SiegeEngines.at(world, p.pos());
		SiegeEngine.Machine m = be == null ? null : be.engine();
		ok(ctx, String.format(Locale.FRANCE, "%s en %s : %s, lacet %.1f°%s.", label(p.type()), p.pos().toShortString(),
				m == null ? "pas encore initialisé" : m.state.french(), m == null ? 0f : m.yaw, be != null && be.pilot() != null ? ", manœuvré" : ""));
		return 1;
	}
}
