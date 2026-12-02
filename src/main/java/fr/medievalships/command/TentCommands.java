package fr.medievalships.command;

import java.util.Collection;
import java.util.List;
import java.util.Locale;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.builder.LiteralArgumentBuilder;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;
import com.mojang.brigadier.exceptions.SimpleCommandExceptionType;

import net.minecraft.block.BlockState;
import net.minecraft.command.CommandSource;
import net.minecraft.command.argument.BlockPosArgumentType;
import net.minecraft.command.argument.EntityArgumentType;
import net.minecraft.item.ItemStack;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.SiegeAnimation;
import fr.medievalships.core.TentType;
import fr.medievalships.core.TentTypes;
import fr.medievalships.entity.ShipPermissions;
import fr.medievalships.necro.NecroBlockEntity;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;
import fr.medievalships.tent.TentItem;
import fr.medievalships.tent.Tents;

/**
 * {@code /tent give <id> [players]}, {@code /tent place <id> [x y z] [facing]}, {@code /tent remove [nearest|x y z]},
 * {@code /tent list}, {@code /tent types}. Admin only, like {@code /ship}. Every prop id (tents, carts and workshops,
 * {@link TentTypes#PROPS}, the cannon included) is accepted, also by {@code /ship give}; {@code /cart} is the same command under another name.
 * {@code /workshop} (alias {@code /atelier}) is the same tree for the workshops only ({@link TentTypes#WORKSHOPS}): its
 * {@code remove} and {@code list} only see workshops; {@code /training} the same for the training areas (1.19.0).
 * {@code /necro} (1.36.0) is the same tree for the eighty necromantic decorations ({@link TentTypes#NECRO}), plus
 * {@code /necro deplacer <from x y z> <to x y z> [facing]}: a decoration moved by an admin in one command (refused, and
 * left where it was, when the new place is not free). {@code /tent remove} and {@code /tent list} see them too. 1.37.0:
 * {@code /necro} has the 160 necromantic decorations; {@code /jungle} is the same tree (move included) for the twenty jungle
 * decorations ({@link TentTypes#JUNGLE}). 1.39.0: {@code /bataille} is the same tree (move and nearest included) for the
 * ninety battlefield decorations ({@link TentTypes#BATAILLE}); one whose model is not there yet is refused with a red
 * message. 1.40.0: the 195 battlefield decorations, and the siege engines' triggered animations
 * ({@link #withAnimations}): {@code /bataille anim <x y z|nearest> <nom> [boucle]}, {@code /bataille anim <x y z|nearest>
 * stop}, {@code /bataille anims <x y z|nearest>}.
 */
public final class TentCommands {
	private TentCommands() {
	}

	private static final String[] FACINGS = {"south", "west", "north", "east"};

	/**
	 * The props a command tree handles and the French words of its messages: {@code e} is the agreement of the past
	 * participles ("posée" for a tent, "posé" for a workshop).
	 */
	private record Family(List<TentType> types, boolean onlyThese, String e, String noneLoaded, String noneAt, String listed) {
		boolean accepts(TentType t) {
			return !onlyThese || types.contains(t);
		}
	}

	private static final Family PROPS = new Family(TentTypes.PROPS, false, "e", "Aucune tente chargée dans ce monde.", "Pas de tente en ",
			"%d tente(s) chargée(s) :");
	/** {@code /workshop}: the eight workshops and the divine forge (1.34.0). */
	private static final Family WORKSHOPS = new Family(java.util.stream.Stream.concat(TentTypes.WORKSHOPS.stream(), TentTypes.FORGES.stream()).toList(),
			true, "", "Aucun atelier chargé dans ce monde.",
			"Pas d'atelier en ", "%d atelier(s) chargé(s) :");
	/** {@code /training}: the training areas only (1.19.0; unbreakable in survival, removed by an admin with this or /tent remove). */
	private static final Family TRAINING = new Family(TentTypes.TRAINING, true, "e", "Aucune aire d'entraînement chargée dans ce monde.",
			"Pas d'aire d'entraînement en ", "%d aire(s) d'entraînement chargée(s) :");

	/** {@code /deco}: the street decorations only (1.20.0); {@code /tent} works for them too. */
	private static final Family DECORATIONS = new Family(TentTypes.DECORATIONS, true, "e", "Aucune décoration chargée dans ce monde.",
			"Pas de décoration en ", "%d décoration(s) chargée(s) :");

	/** {@code /necro}: the necromantic decorations only (1.36.0; 160 since 1.37.0); {@code /tent remove} and {@code /tent list} work for them too. */
	private static final Family NECRO = new Family(TentTypes.NECRO, true, "e", "Aucune décoration nécromantique chargée dans ce monde.",
			"Pas de décoration nécromantique en ", "%d décoration(s) nécromantique(s) chargée(s) :");

	/** {@code /jungle}: the twenty jungle decorations only (1.37.0); {@code /tent remove} and {@code /tent list} work for them too. */
	private static final Family JUNGLE = new Family(TentTypes.JUNGLE, true, "e", "Aucune décoration de jungle chargée dans ce monde.",
			"Pas de décoration de jungle en ", "%d décoration(s) de jungle chargée(s) :");

	/**
	 * {@code /bataille}: the ninety battlefield decorations only (1.39.0), plus {@code nearest} and {@code deplacer};
	 * {@code /tent remove} and {@code /tent list} work for them too.
	 */
	private static final Family BATAILLE = new Family(TentTypes.BATAILLE, true, "e", "Aucune décoration de champ de bataille chargée dans ce monde.",
			"Pas de décoration de champ de bataille en ", "%d décoration(s) de champ de bataille chargée(s) :");

	/**
	 * {@code /epave} (alias {@code /wreck}): the 82 ship wrecks only (1.38.0), plus {@code nearest} and {@code deplacer};
	 * {@code /tent remove} and {@code /tent list} work for them too.
	 */
	private static final Family WRECKS = new Family(TentTypes.WRECKS, true, "e", "Aucune épave chargée dans ce monde.", "Pas d'épave en ",
			"%d épave(s) chargée(s) :");

	/** The French past participle's ending for a prop of a family: the decorations have their own gender and number. */
	private static String agree(TentType type, Family family) {
		return type.isAnyDecoration() || type.isDivineForge() ? type.agreement() : type.masculine() ? "" : family.e();
	}

	/** What the facing names: the entrance of a tent, the breech of the cannon, the front of a workshop or a decoration. */
	private static String facingPart(TentType type) {
		return type.isWreck() ? "proue" : type.isWorkshop() || type.isAnyDecoration() ? "avant" : type.isCannon() ? "culasse" : "entrée";
	}

	public static void register(CommandDispatcher<ServerCommandSource> dispatcher) {
		dispatcher.register(tree("tent", PROPS));
		dispatcher.register(tree("cart", PROPS));
		dispatcher.register(tree("workshop", WORKSHOPS));
		dispatcher.register(tree("atelier", WORKSHOPS));
		dispatcher.register(tree("training", TRAINING));
		dispatcher.register(tree("deco", DECORATIONS));
		// 1.36.0: the necromantic decorations, with their admin move; 1.37.0: the jungle decorations, the same
		dispatcher.register(withMove(tree("necro", NECRO), NECRO));
		dispatcher.register(withMove(tree("jungle", JUNGLE), JUNGLE));
		// 1.38.0: the ship wrecks, with their move and the nearest one
		dispatcher.register(withNearest(withMove(tree("epave", WRECKS), WRECKS), WRECKS));
		dispatcher.register(withNearest(withMove(tree("wreck", WRECKS), WRECKS), WRECKS));
		// 1.39.0: the battlefield decorations, with their move and the nearest one; 1.40.0: their triggered animations
		dispatcher.register(withAnimations(withNearest(withMove(tree("bataille", BATAILLE), BATAILLE), BATAILLE)));
	}

	// ------------------------------------------------------------------ 1.40.0: the siege engines' triggered animations

	/**
	 * Adds the triggered animations to {@code /bataille} (1.40.0, for command blocks and quest scripts as for an admin):
	 * {@code anim <x y z|nearest> <nom> [boucle]} starts an animation of the decoration's model from its beginning (looping
	 * with {@code boucle}), {@code anim <x y z|nearest> stop} takes it back to rest, {@code anims <x y z|nearest>} lists its
	 * animations and tells what it is playing. The position is the decoration's anchor or any block inside it;
	 * {@code nearest} is the nearest battlefield decoration that has that animation (for {@code stop}: that is animated; for
	 * {@code anims}: that has animations). Nothing but the block entity's state changes: no damage, no block, no entity.
	 */
	private static LiteralArgumentBuilder<ServerCommandSource> withAnimations(LiteralArgumentBuilder<ServerCommandSource> root) {
		var anim = CommandManager.literal("anim");
		var nearest = CommandManager.literal("nearest");
		addAnimChildren(nearest, false);
		anim.then(nearest);
		var at = CommandManager.argument("pos", BlockPosArgumentType.blockPos());
		addAnimChildren(at, true);
		anim.then(at);
		root.then(anim);
		root.then(CommandManager.literal("anims")
				.then(CommandManager.literal("nearest").executes(ctx -> anims(ctx, null)))
				.then(CommandManager.argument("pos", BlockPosArgumentType.blockPos())
						.executes(ctx -> anims(ctx, BlockPosArgumentType.getLoadedBlockPos(ctx, "pos")))));
		return root;
	}

	/** {@code <nom> [boucle]} and {@code stop} under a target ({@code nearest}, or a position when {@code positioned}). */
	private static void addAnimChildren(com.mojang.brigadier.builder.ArgumentBuilder<ServerCommandSource, ?> target, boolean positioned) {
		target.then(CommandManager.literal(SiegeAnimation.STOP).executes(ctx -> stopAnim(ctx, positioned ? BlockPosArgumentType.getLoadedBlockPos(ctx, "pos")
				: null)));
		target.then(CommandManager.argument("nom", StringArgumentType.word())
				.suggests((ctx, builder) -> CommandSource.suggestMatching(animationNames(), builder))
				.executes(ctx -> startAnim(ctx, positioned ? BlockPosArgumentType.getLoadedBlockPos(ctx, "pos") : null,
						StringArgumentType.getString(ctx, "nom"), false))
				.then(CommandManager.literal("boucle").executes(ctx -> startAnim(ctx, positioned ? BlockPosArgumentType.getLoadedBlockPos(ctx, "pos") : null,
						StringArgumentType.getString(ctx, "nom"), true))));
	}

	/**
	 * The suggested animation names (cheap, on the server thread: no model read for them): the engines' animations of the
	 * brief, those of the models already read, and "stop".
	 */
	private static List<String> animationNames() {
		java.util.Set<String> names = new java.util.TreeSet<>(BatailleTypes.knownAnimationNames());
		names.add(SiegeAnimation.STOP);
		return List.copyOf(names);
	}

	/**
	 * The battlefield decoration a position names: the one anchored there, else the nearest one whose extent holds the
	 * block; null when none.
	 */
	private static TentCollisions.Placed batailleAt(ServerWorld world, BlockPos pos) {
		TentCollisions.Placed at = TentCollisions.at(world, pos);
		if (at != null && BATAILLE.accepts(at.type())) {
			return at;
		}
		Vec3d c = Vec3d.ofCenter(pos);
		TentCollisions.Placed best = null;
		double d = Double.MAX_VALUE;
		for (TentCollisions.Placed p : TentCollisions.nearby(world, new net.minecraft.util.math.Box(pos))) {
			double dd = p.pos().getSquaredDistance(c);
			if (BATAILLE.accepts(p.type()) && p.extent().expand(0.01).contains(c) && dd < d) {
				d = dd;
				best = p;
			}
		}
		return best;
	}

	/** The nearest battlefield decoration to the command's position that passes a test, or null. */
	private static TentCollisions.Placed nearestBataille(ServerCommandSource source, java.util.function.Predicate<TentCollisions.Placed> test) {
		Vec3d p = source.getPosition();
		TentCollisions.Placed best = null;
		double d = Double.MAX_VALUE;
		for (TentCollisions.Placed t : TentCollisions.all(source.getWorld())) {
			double dd = t.pos().getSquaredDistance(p);
			if (BATAILLE.accepts(t.type()) && dd < d && test.test(t)) {
				d = dd;
				best = t;
			}
		}
		return best;
	}

	/** The block entity of a placed decoration, or an error. */
	private static NecroBlockEntity entityOf(ServerWorld world, TentCollisions.Placed target) throws CommandSyntaxException {
		if (!(world.getBlockEntity(target.pos()) instanceof NecroBlockEntity be)) {
			throw error(BATAILLE.noneAt() + target.pos().toShortString() + ".");
		}
		return be;
	}

	private static String label(TentType type) {
		return "« " + capitalize(type.frenchName()) + " »";
	}

	private static int startAnim(CommandContext<ServerCommandSource> ctx, BlockPos pos, String name, boolean loop) throws CommandSyntaxException {
		ServerCommandSource source = ctx.getSource();
		ServerWorld world = source.getWorld();
		TentCollisions.Placed target;
		if (pos != null) {
			target = batailleAt(world, pos);
			if (target == null) {
				throw error(BATAILLE.noneAt() + pos.toShortString() + ".");
			}
		} else {
			target = nearestBataille(source, t -> BatailleTypes.clip(t.type(), name) != null);
			if (target == null) {
				throw error("Aucune décoration de champ de bataille avec l'animation « " + name + " » chargée dans ce monde.");
			}
		}
		String problem = BatailleTypes.animationProblem(target.type(), name);
		if (problem != null) {
			throw error(problem);
		}
		SiegeAnimation.Clip clip = BatailleTypes.clip(target.type(), name);
		NecroBlockEntity be = entityOf(world, target);
		be.startAnimation(world, name, loop);
		boolean cycles = SiegeAnimation.cycles(clip.loop(), loop);
		ok(ctx, String.format(Locale.ROOT, "%s en %s : animation « %s » lancée (%s, %s s).", label(target.type()), target.pos().toShortString(), name,
				cycles ? "en boucle" : clip.loop().french(), seconds(clip.length())));
		return 1;
	}

	private static int stopAnim(CommandContext<ServerCommandSource> ctx, BlockPos pos) throws CommandSyntaxException {
		ServerCommandSource source = ctx.getSource();
		ServerWorld world = source.getWorld();
		TentCollisions.Placed target;
		if (pos != null) {
			target = batailleAt(world, pos);
			if (target == null) {
				throw error(BATAILLE.noneAt() + pos.toShortString() + ".");
			}
		} else {
			target = nearestBataille(source, t -> world.getBlockEntity(t.pos()) instanceof NecroBlockEntity be && be.animation() != null);
			if (target == null) {
				throw error("Aucune décoration de champ de bataille animée chargée dans ce monde.");
			}
		}
		NecroBlockEntity be = entityOf(world, target);
		String was = be.animation();
		if (!be.stopAnimation(world)) {
			ok(ctx, label(target.type()) + " en " + target.pos().toShortString() + " est déjà au repos.");
			return 0;
		}
		ok(ctx, label(target.type()) + " en " + target.pos().toShortString() + " : animation « " + was + " » arrêtée, retour au repos.");
		return 1;
	}

	private static int anims(CommandContext<ServerCommandSource> ctx, BlockPos pos) throws CommandSyntaxException {
		ServerCommandSource source = ctx.getSource();
		ServerWorld world = source.getWorld();
		TentCollisions.Placed target;
		if (pos != null) {
			target = batailleAt(world, pos);
			if (target == null) {
				throw error(BATAILLE.noneAt() + pos.toShortString() + ".");
			}
		} else {
			target = nearestBataille(source, t -> !BatailleTypes.clips(t.type()).isEmpty());
			if (target == null) {
				throw error("Aucune décoration de champ de bataille animée chargée dans ce monde.");
			}
		}
		List<SiegeAnimation.Clip> clips = BatailleTypes.clips(target.type());
		String where = label(target.type()) + " en " + target.pos().toShortString();
		if (clips.isEmpty()) {
			ok(ctx, where + " n'a aucune animation.");
			return 0;
		}
		ok(ctx, String.format(Locale.ROOT, "%s : %d animation(s) :", where, clips.size()));
		var specs = BatailleTypes.anims(target.type());
		for (SiegeAnimation.Clip c : clips) {
			SiegeAnimation.Spec spec = specs.get(c.name());
			int events = spec == null ? 0 : spec.events().size();
			ok(ctx, String.format(Locale.ROOT, "- %s (%s, %s s%s)", c.name(), c.loop().french(), seconds(c.length()),
					events == 0 ? "" : ", " + events + " événement(s) sonore(s) ou de poussière"));
		}
		NecroBlockEntity be = entityOf(world, target);
		String playing = be.animation();
		SiegeAnimation.Clip c = playing == null ? null : SiegeAnimation.find(clips, playing);
		if (playing == null) {
			ok(ctx, "État : au repos.");
		} else {
			double elapsed = SiegeAnimation.elapsed(world.getTime(), be.animationStart());
			boolean over = c != null && SiegeAnimation.finished(c.loop(), c.length(), elapsed, be.animationLoop());
			String state = c == null ? "inconnue de ce modèle (dessinée au repos)"
					: over ? (c.loop() == SiegeAnimation.Loop.HOLD ? "terminée, pose finale gardée" : "terminée, retour au repos")
							: SiegeAnimation.cycles(c.loop(), be.animationLoop()) ? "en boucle" : "en cours";
			ok(ctx, String.format(Locale.ROOT, "État : « %s » %s (lancée il y a %s s).", playing, state, seconds(elapsed)));
		}
		return clips.size();
	}

	/** Seconds in French (« 3,5 »). */
	private static String seconds(double s) {
		return String.format(Locale.FRANCE, "%.1f", s);
	}

	/** Adds {@code nearest} / {@code proche} (the nearest prop of the family: name, position, facing, distance) to a tree. */
	private static LiteralArgumentBuilder<ServerCommandSource> withNearest(LiteralArgumentBuilder<ServerCommandSource> root, Family family) {
		for (String word : new String[] {"nearest", "proche"}) {
			root.then(CommandManager.literal(word).executes(ctx -> nearest(ctx, family)));
		}
		return root;
	}

	private static int nearest(CommandContext<ServerCommandSource> ctx, Family family) throws CommandSyntaxException {
		ServerWorld world = ctx.getSource().getWorld();
		Vec3d p = ctx.getSource().getPosition();
		TentCollisions.Placed best = null;
		double d = Double.MAX_VALUE;
		for (TentCollisions.Placed t : TentCollisions.all(world)) {
			double dd = t.pos().getSquaredDistance(p);
			if (family.accepts(t.type()) && dd < d) {
				d = dd;
				best = t;
			}
		}
		if (best == null) {
			throw error(family.noneLoaded());
		}
		ok(ctx, String.format(Locale.ROOT, "%s en %s, %s vers %s, à %.0f m.", capitalize(best.type().frenchName()), best.pos().toShortString(),
				facingPart(best.type()), FACINGS[best.quarter() & 3], Math.sqrt(d)));
		return 1;
	}

	/** Adds {@code deplacer} / {@code move <from x y z> <to x y z> [facing]} (an admin move in one command) to a tree. */
	private static LiteralArgumentBuilder<ServerCommandSource> withMove(LiteralArgumentBuilder<ServerCommandSource> root, Family family) {
		for (String word : new String[] {"deplacer", "move"}) {
			var to = CommandManager.argument("to", BlockPosArgumentType.blockPos())
					.executes(ctx -> move(ctx, BlockPosArgumentType.getLoadedBlockPos(ctx, "from"), BlockPosArgumentType.getLoadedBlockPos(ctx, "to"), null,
							family));
			for (String f : FACINGS) {
				to.then(CommandManager.literal(f).executes(ctx -> move(ctx, BlockPosArgumentType.getLoadedBlockPos(ctx, "from"),
						BlockPosArgumentType.getLoadedBlockPos(ctx, "to"), f, family)));
			}
			root.then(CommandManager.literal(word).then(CommandManager.argument("from", BlockPosArgumentType.blockPos()).then(to)));
		}
		return root;
	}

	private static LiteralArgumentBuilder<ServerCommandSource> tree(String name, Family family) {
		LiteralArgumentBuilder<ServerCommandSource> root = CommandManager.literal(name).requires(ShipPermissions::isAdmin);
		var give = CommandManager.literal("give");
		var place = CommandManager.literal("place");
		for (TentType type : family.types()) {
			give.then(CommandManager.literal(type.id())
					.executes(ctx -> give(ctx, type, List.of(ctx.getSource().getPlayerOrThrow()), family))
					.then(CommandManager.argument("targets", EntityArgumentType.players())
							.executes(ctx -> give(ctx, type, EntityArgumentType.getPlayers(ctx, "targets"), family))));
			var at = CommandManager.argument("pos", BlockPosArgumentType.blockPos())
					.executes(ctx -> place(ctx, type, BlockPosArgumentType.getLoadedBlockPos(ctx, "pos"), null, family));
			for (String f : FACINGS) {
				at.then(CommandManager.literal(f).executes(ctx -> place(ctx, type, BlockPosArgumentType.getLoadedBlockPos(ctx, "pos"), f, family)));
			}
			var typed = CommandManager.literal(type.id()).executes(ctx -> place(ctx, type, null, null, family)).then(at);
			for (String f : FACINGS) {
				typed.then(CommandManager.literal(f).executes(ctx -> place(ctx, type, null, f, family)));
			}
			place.then(typed);
		}
		root.then(give);
		root.then(place);
		root.then(CommandManager.literal("remove").executes(ctx -> remove(ctx, null, family))
				.then(CommandManager.literal("nearest").executes(ctx -> remove(ctx, null, family)))
				.then(CommandManager.argument("pos", BlockPosArgumentType.blockPos())
						.executes(ctx -> remove(ctx, BlockPosArgumentType.getLoadedBlockPos(ctx, "pos"), family))));
		root.then(CommandManager.literal("list").executes(ctx -> list(ctx, family)));
		root.then(CommandManager.literal("types").executes(ctx -> {
			for (TentType t : family.types()) {
				ok(ctx, t.id() + " : " + t.frenchName());
			}
			return family.types().size();
		}));
		return root;
	}

	private static int give(CommandContext<ServerCommandSource> ctx, TentType type, Collection<ServerPlayerEntity> players, Family family) {
		for (ServerPlayerEntity p : players) {
			p.getInventory().offerOrDrop(new ItemStack(Tents.item(type)));
		}
		ok(ctx, capitalize(type.frenchName()) + " donné" + agree(type, family) + " à " + players.size() + " joueur(s).");
		return players.size();
	}

	/** The anchor goes at the given block (or the command's position), the entrance towards the facing (or the source's). */
	private static int place(CommandContext<ServerCommandSource> ctx, TentType type, BlockPos pos, String facingName, Family family)
			throws CommandSyntaxException {
		ServerCommandSource source = ctx.getSource();
		ServerWorld world = source.getWorld();
		// 1.39.0: a battlefield decoration whose model is not there yet is refused first, wherever it would go
		String unavailable = fr.medievalships.core.BatailleTypes.unavailableMessage(type);
		if (unavailable != null) {
			throw error(unavailable);
		}
		if (pos == null) {
			Vec3d p = source.getPosition();
			pos = BlockPos.ofFloored(p);
		}
		Direction facing;
		if (facingName != null) {
			facing = Direction.byId(facingName);
			if (facing == null || facing.getAxis().isVertical()) {
				facing = Direction.SOUTH;
			}
		} else {
			facing = Direction.fromHorizontalDegrees(source.getRotation().y + 180.0);
		}
		if (!TentItem.coverable(world.getBlockState(pos))) {
			throw error("Le bloc " + pos.toShortString() + " n'est pas libre.");
		}
		String problem = placeProblem(world, pos, type, facing);
		if (problem != null) {
			throw error(problem);
		}
		BlockState state = Tents.block(type).placedState(world, pos, facing);
		world.setBlockState(pos, state, 3);
		Tents.block(type).onPlaced(world, pos, state, null, ItemStack.EMPTY);
		ok(ctx, String.format(Locale.ROOT, "%s posé%s en %s, %s vers %s.", capitalize(type.frenchName()), agree(type, family),
				pos.toShortString(), facingPart(type), facing.asString()));
		return 1;
	}

	/**
	 * Why a prop cannot be placed there (French), or null: a wreck's own rules (1.38.0, it may overlap the terrain), a
	 * battlefield decoration whose model is not there yet (1.39.0), the props' free area.
	 */
	private static String placeProblem(ServerWorld world, BlockPos pos, TentType type, Direction facing) {
		return type.isWreck() ? fr.medievalships.wreck.WreckPlacement.problem(world, pos, type, facing.getHorizontalQuarterTurns())
				: TentItem.placementProblem(world, pos, type, facing.getHorizontalQuarterTurns());
	}

	private static int remove(CommandContext<ServerCommandSource> ctx, BlockPos pos, Family family) throws CommandSyntaxException {
		ServerCommandSource source = ctx.getSource();
		ServerWorld world = source.getWorld();
		TentCollisions.Placed target = null;
		if (pos != null) {
			target = TentCollisions.at(world, pos);
			if (target == null || !family.accepts(target.type())) {
				throw error(family.noneAt() + pos.toShortString() + ".");
			}
		} else {
			Vec3d p = source.getPosition();
			double best = Double.MAX_VALUE;
			for (TentCollisions.Placed t : TentCollisions.all(world)) {
				double d = t.pos().getSquaredDistance(p);
				if (d < best && family.accepts(t.type())) {
					best = d;
					target = t;
				}
			}
			if (target == null) {
				throw error(family.noneLoaded());
			}
		}
		world.breakBlock(target.pos(), false);
		TentCollisions.remove(world, target.pos());
		ok(ctx, capitalize(target.type().frenchName()) + " retiré" + agree(target.type(), family) + " en "
				+ target.pos().toShortString() + ".");
		return 1;
	}

	/**
	 * Moves a prop of the family from its anchor {@code from} to the anchor {@code to}, facing {@code facingName} (or its own
	 * facing): it is taken away, the new place is checked like a placing (free extent, ground), and it is put there, or
	 * back where it was (same facing) with the reason when the new place is not free. Nothing is dropped; the props moved
	 * this way keep nothing but their block and facing (the necromantic decorations save nothing else).
	 */
	private static int move(CommandContext<ServerCommandSource> ctx, BlockPos from, BlockPos to, String facingName, Family family)
			throws CommandSyntaxException {
		ServerWorld world = ctx.getSource().getWorld();
		TentCollisions.Placed source = TentCollisions.at(world, from);
		BlockState old = world.getBlockState(from);
		if (source == null || !family.accepts(source.type()) || !(old.getBlock() instanceof TentBlock)) {
			throw error(family.noneAt() + from.toShortString() + ".");
		}
		TentType type = source.type();
		Direction facing = old.get(TentBlock.FACING);
		if (facingName != null) {
			Direction d = Direction.byId(facingName);
			facing = d == null || d.getAxis().isVertical() ? facing : d;
		}
		if (from.equals(to) && facing == old.get(TentBlock.FACING)) {
			throw error(capitalize(type.frenchName()) + " est déjà en " + to.toShortString() + ".");
		}
		// taken away first, so that its own block never stands in its new place's way
		world.removeBlock(from, false);
		TentCollisions.remove(world, from);
		String problem = !TentItem.coverable(world.getBlockState(to)) ? "Le bloc " + to.toShortString() + " n'est pas libre."
				: placeProblem(world, to, type, facing);
		if (problem != null) {
			world.setBlockState(from, old, 3);
			Tents.block(type).onPlaced(world, from, old, null, ItemStack.EMPTY);
			throw error(problem + " " + capitalize(type.frenchName()) + " reste en " + from.toShortString() + ".");
		}
		BlockState state = Tents.block(type).placedState(world, to, facing);
		world.setBlockState(to, state, 3);
		Tents.block(type).onPlaced(world, to, state, null, ItemStack.EMPTY);
		ok(ctx, String.format(Locale.ROOT, "%s déplacé%s de %s à %s, %s vers %s.", capitalize(type.frenchName()), agree(type, family),
				from.toShortString(), to.toShortString(), facingPart(type), facing.asString()));
		return 1;
	}

	private static int list(CommandContext<ServerCommandSource> ctx, Family family) {
		ServerWorld world = ctx.getSource().getWorld();
		Vec3d p = ctx.getSource().getPosition();
		List<TentCollisions.Placed> all = TentCollisions.all(world);
		all.removeIf(t -> !family.accepts(t.type()));
		all.sort((a, b) -> Double.compare(a.pos().getSquaredDistance(p), b.pos().getSquaredDistance(p)));
		if (all.isEmpty()) {
			ok(ctx, family.noneLoaded());
			return 0;
		}
		ok(ctx, String.format(Locale.ROOT, family.listed(), all.size()));
		int n = 0;
		for (TentCollisions.Placed t : all) {
			if (n++ >= 20) {
				ok(ctx, "...");
				break;
			}
			ok(ctx, String.format(Locale.ROOT, "- %s [%s] %s vers %s, à %.0f m", capitalize(t.type().frenchName()), t.pos().toShortString(),
					facingPart(t.type()), FACINGS[t.quarter() & 3],
					Math.sqrt(t.pos().getSquaredDistance(p))));
		}
		return all.size();
	}

	private static void ok(CommandContext<ServerCommandSource> ctx, String msg) {
		ctx.getSource().sendFeedback(() -> Text.literal(msg).formatted(Formatting.GREEN), true);
	}

	private static CommandSyntaxException error(String msg) {
		return new SimpleCommandExceptionType(Text.literal(msg)).create();
	}

	private static String capitalize(String s) {
		return s.isEmpty() ? s : Character.toUpperCase(s.charAt(0)) + s.substring(1);
	}
}
