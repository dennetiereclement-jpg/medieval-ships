package fr.medievalships.bataille;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.List;
import java.util.Locale;
import java.util.UUID;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

import com.google.gson.Gson;
import com.google.gson.reflect.TypeToken;
import com.mojang.serialization.Codec;
import org.jetbrains.annotations.Nullable;

import net.minecraft.block.Block;
import net.minecraft.block.BlockState;
import net.minecraft.entity.Entity;
import net.minecraft.item.ItemStack;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.ChunkPos;
import net.minecraft.util.math.Direction;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.PersistentState;
import net.minecraft.world.PersistentStateType;
import net.minecraft.world.World;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.BatailleEvents;
import fr.medievalships.core.BatailleTypes;
import fr.medievalships.core.SiegeCarry;
import fr.medievalships.core.SiegeEngine;
import fr.medievalships.core.SiegeStock;
import fr.medievalships.core.TentType;
import fr.medievalships.necro.NecroBlockEntity;
import fr.medievalships.tent.TentBlock;
import fr.medievalships.tent.TentCollisions;
import fr.medievalships.tent.Tents;

/**
 * The battle events on the server (1.41.0, {@code /bataille evenement}, {@code /bataille etat}, {@code BatailleApi}): the
 * saved list of events and their objects ({@link Data}, a persistent state of the overworld, as JSON), the snapshot taken
 * when an object is linked, the changes applied to the loaded objects (a type changed in place: the same anchor and
 * facing, the original type remembered) and, for the objects whose chunk is not loaded, applied when it loads (the
 * {@link #queue} of block entities and ground ammunition loaded, worked through at the end of each world tick: never while a
 * chunk is loading).
 */
public final class BatailleEventsServer {
	private static final Gson GSON = new Gson();
	/** The states a tent's id carries ({@code bataille_tente_<type>_<etat>_<variante>}). */
	public static final List<String> TENT_STATES = List.of("intacte", "endommagee", "detruite");
	private static final Pattern TENT_STATE = Pattern.compile("_(intacte|endommagee|detruite)(_|$)");
	/** The engines' states a command may set. */
	public static final List<String> ENGINE_STATES = List.of("charge", "decharge", "endommage", "construction");

	/** The saved events: one JSON string in the overworld's data ({@code medievalships_bataille_evenements}). */
	public static final class Data extends PersistentState {
		private static final Codec<Data> CODEC = Codec.STRING.fieldOf("json").codec().xmap(json -> {
			Data d = new Data();
			try {
				BatailleEvents.Contents c = GSON.fromJson(json, BatailleEvents.Contents.class);
				if (c != null && c.events != null) {
					d.contents = c;
				}
			} catch (Exception e) {
				MedievalShips.LOGGER.error("Could not read the battle events", e);
			}
			return d;
		}, d -> GSON.toJson(d.contents));

		public static final PersistentStateType<Data> TYPE = new PersistentStateType<>(MedievalShips.MOD_ID + "_bataille_evenements", Data::new, CODEC, null);

		BatailleEvents.Contents contents = new BatailleEvents.Contents();

		public Data() {
		}

		public BatailleEvents.Contents contents() {
			return contents;
		}
	}

	/** What was loaded since the last world tick and may have something pending: (world, anchor or entity id). */
	private record Loaded(RegistryKey<World> world, @Nullable BlockPos pos, @Nullable UUID entity) {
	}

	private static final Deque<Loaded> QUEUE = new ArrayDeque<>();

	private BatailleEventsServer() {
	}

	public static Data data(MinecraftServer server) {
		return server.getOverworld().getPersistentStateManager().getOrCreate(Data.TYPE);
	}

	private static String dim(World world) {
		return world.getRegistryKey().getValue().toString();
	}

	@Nullable
	private static ServerWorld world(MinecraftServer server, String dimension) {
		Identifier id = Identifier.tryParse(dimension);
		return id == null ? null : server.getWorld(RegistryKey.of(RegistryKeys.WORLD, id));
	}

	// ------------------------------------------------------------------ the object at a position

	/**
	 * The battlefield object a position names: the one anchored there, else the nearest one whose extent holds the block;
	 * null when none.
	 */
	@Nullable
	public static TentCollisions.Placed placedAt(ServerWorld world, BlockPos pos) {
		TentCollisions.Placed at = TentCollisions.at(world, pos);
		if (at != null && at.type().isBataille()) {
			return at;
		}
		Vec3d c = Vec3d.ofCenter(pos);
		TentCollisions.Placed best = null;
		double d = Double.MAX_VALUE;
		for (TentCollisions.Placed p : TentCollisions.nearby(world, new net.minecraft.util.math.Box(pos))) {
			double dd = p.pos().getSquaredDistance(c);
			if (p.type().isBataille() && p.extent().expand(0.01).contains(c) && dd < d) {
				d = dd;
				best = p;
			}
		}
		return best;
	}

	/** The kind of a battlefield object for the events. */
	public static String kindOf(TentType type) {
		if (BatailleTypes.engine(type) != null || BatailleTypes.operationalOf(type) != null) {
			return BatailleEvents.ENGINE;
		}
		if (!BatailleTypes.stocks(type).isEmpty()) {
			return BatailleEvents.STOCK;
		}
		if (TENT_STATE.matcher(type.id()).find() && type.id().contains("_tente_")) {
			return BatailleEvents.TENT;
		}
		return BatailleEvents.DECORATION;
	}

	/** The snapshot of a placed object now (its type, facing, engine, stocks, original type). */
	static BatailleEvents.Linked snapshot(ServerWorld world, BlockPos pos, TentType type) {
		BatailleEvents.Linked o = new BatailleEvents.Linked(kindOf(type), dim(world), pos.getX(), pos.getY(), pos.getZ());
		BlockState st = world.getBlockState(pos);
		o.snapshot.put("type", type.id());
		o.snapshot.put("facing", String.valueOf(TentBlock.quarter(st)));
		if (world.getBlockEntity(pos) instanceof NecroBlockEntity be) {
			SiegeEngine.Machine m = be.engine();
			if (m != null) {
				// a shot or reload under way is remembered as what it leads to
				SiegeEngine.State s = m.state == SiegeEngine.State.TIR ? SiegeEngine.State.DECHARGE
						: m.state == SiegeEngine.State.RECHARGEMENT ? SiegeEngine.State.CHARGE : m.state;
				o.snapshot.put("engine", s.key());
				o.snapshot.put("yaw", String.valueOf(m.yaw));
			}
			if (be.stocks() != null) {
				o.snapshot.put("stocks", GSON.toJson(be.stocks()));
			}
			if (be.original() != null) {
				o.snapshot.put("original", be.original());
			}
		}
		return o;
	}

	// ------------------------------------------------------------------ link, unlink, reset, state

	/** Links the object at a position to an event; the link, or null when there is no battlefield object there. */
	@Nullable
	public static BatailleEvents.Linked link(MinecraftServer server, String id, ServerWorld world, BlockPos pos) {
		TentCollisions.Placed p = placedAt(world, pos);
		if (p == null || !BatailleEvents.validId(id)) {
			return null;
		}
		BatailleEvents.Linked o = snapshot(world, p.pos(), p.type());
		Data d = data(server);
		BatailleEvents.link(d.contents, id, o);
		d.markDirty();
		return o;
	}

	/** Links every battlefield object and ground ammunition within a radius; how many. */
	public static int linkRadius(MinecraftServer server, String id, ServerWorld world, Vec3d center, double radius) {
		if (!BatailleEvents.validId(id)) {
			return 0;
		}
		Data d = data(server);
		int n = 0;
		double r2 = radius * radius;
		net.minecraft.util.math.Box area = new net.minecraft.util.math.Box(center, center).expand(radius);
		for (TentCollisions.Placed p : TentCollisions.nearby(world, area)) {
			if (p.type().isBataille() && Vec3d.ofBottomCenter(p.pos()).squaredDistanceTo(center) <= r2) {
				BatailleEvents.link(d.contents, id, snapshot(world, p.pos(), p.type()));
				n++;
			}
		}
		for (AmmoEntity e : world.getEntitiesByType(net.minecraft.util.TypeFilter.instanceOf(AmmoEntity.class),
				e -> e.squaredDistanceTo(center) <= r2 && !e.isRemoved())) {
			BatailleEvents.Linked o = new BatailleEvents.Linked(BatailleEvents.AMMO, dim(world), e.getBlockX(), e.getBlockY(), e.getBlockZ());
			o.uuid = e.getUuidAsString();
			BatailleEvents.link(d.contents, id, o);
			n++;
		}
		d.markDirty();
		return n;
	}

	public static boolean unlink(MinecraftServer server, ServerWorld world, BlockPos pos) {
		TentCollisions.Placed p = placedAt(world, pos);
		BlockPos anchor = p == null ? pos : p.pos();
		Data d = data(server);
		boolean done = BatailleEvents.unlink(d.contents, dim(world), anchor.getX(), anchor.getY(), anchor.getZ());
		if (done) {
			d.markDirty();
		}
		return done;
	}

	@Nullable
	public static int[] reset(MinecraftServer server, String id) {
		Data d = data(server);
		BatailleEvents.Event e = d.contents.events.get(id);
		if (e == null) {
			return null;
		}
		List<BatailleEvents.Linked> stocks = new ArrayList<>();
		for (BatailleEvents.Linked o : e.objects) {
			if (o.uuid == null) {
				stocks.add(o);
			}
		}
		int[] r = BatailleEvents.reset(d.contents, id, applier(server));
		// the ammunition taken from its objects: out of the arms, off the ground (the loaded ones)
		removeAmmoFrom(server, stocks);
		d.markDirty();
		return r;
	}

	@Nullable
	public static int[] setState(MinecraftServer server, String id, String state) {
		Data d = data(server);
		int[] r = BatailleEvents.setState(d.contents, id, state, applier(server));
		if (r != null) {
			d.markDirty();
		}
		return r;
	}

	public static List<String> eventIds(MinecraftServer server) {
		return new ArrayList<>(data(server).contents.events.keySet());
	}

	public static List<String> linkedObjects(MinecraftServer server, String id) {
		BatailleEvents.Event e = data(server).contents.events.get(id);
		List<String> out = new ArrayList<>();
		if (e != null) {
			for (BatailleEvents.Linked o : e.objects) {
				out.add(o.where());
			}
		}
		return out;
	}

	/** The ground ammunition (loaded) and carried ammunition (online players) that came from these objects: removed. */
	private static void removeAmmoFrom(MinecraftServer server, List<BatailleEvents.Linked> from) {
		if (from.isEmpty()) {
			return;
		}
		java.util.Set<String> keys = new java.util.HashSet<>();
		for (BatailleEvents.Linked o : from) {
			keys.add(o.dimension + "|" + BlockPos.asLong(o.x, o.y, o.z));
		}
		for (ServerPlayerEntity p : server.getPlayerManager().getPlayerList()) {
			SiegeCarry.Load load = SiegeCarrying.carried(p);
			if (load != null && load.source() != null && keys.contains(load.source().dimension() + "|" + load.source().pos())) {
				SiegeCarrying.setCarried(p, null);
			}
		}
		for (ServerWorld w : server.getWorlds()) {
			for (AmmoEntity e : w.getEntitiesByType(net.minecraft.util.TypeFilter.instanceOf(AmmoEntity.class), e -> e.source() != null
					&& keys.contains(e.source().dimension() + "|" + e.source().pos()))) {
				e.discard();
			}
		}
	}

	/** How the events change the loaded objects. */
	static BatailleEvents.Applier applier(MinecraftServer server) {
		return new BatailleEvents.Applier() {
			@Override
			public boolean loaded(BatailleEvents.Linked o) {
				ServerWorld w = world(server, o.dimension);
				if (w == null) {
					return false;
				}
				if (o.uuid != null) {
					try {
						return w.getEntity(UUID.fromString(o.uuid)) != null;
					} catch (IllegalArgumentException e) {
						return false;
					}
				}
				return w.isChunkLoaded(ChunkPos.toLong(o.x >> 4, o.z >> 4)) && w.getBlockEntity(new BlockPos(o.x, o.y, o.z)) instanceof NecroBlockEntity;
			}

			@Override
			public void reset(BatailleEvents.Linked o) {
				ServerWorld w = world(server, o.dimension);
				if (w != null) {
					restore(w, o);
				}
			}

			@Override
			public boolean state(BatailleEvents.Linked o, String state) {
				ServerWorld w = world(server, o.dimension);
				return w != null && setObjectState(w, new BlockPos(o.x, o.y, o.z), state) == null;
			}

			@Override
			public boolean accepts(BatailleEvents.Linked o, String state) {
				return BatailleEvents.ENGINE.equals(o.kind) ? ENGINE_STATES.contains(state)
						: BatailleEvents.TENT.equals(o.kind) && TENT_STATES.contains(state);
			}
		};
	}

	/** Puts a loaded object back as its snapshot says (a ground ammunition: removed). */
	static void restore(ServerWorld world, BatailleEvents.Linked o) {
		if (o.uuid != null) {
			try {
				Entity e = world.getEntity(UUID.fromString(o.uuid));
				if (e != null) {
					e.discard();
				}
			} catch (IllegalArgumentException ex) {
				// not a uuid
			}
			return;
		}
		BlockPos pos = new BlockPos(o.x, o.y, o.z);
		TentType type = BatailleTypes.byId(o.snapshot.get("type"));
		if (type == null) {
			return;
		}
		if (!(world.getBlockState(pos).getBlock() instanceof TentBlock tb) || tb.tentType() != type) {
			swap(world, pos, type);
		}
		if (!(world.getBlockEntity(pos) instanceof NecroBlockEntity be)) {
			return;
		}
		be.setOriginal(o.snapshot.get("original"));
		SiegeEngine.Spec spec = SiegeEngines.spec(type);
		if (spec != null) {
			SiegeEngine.State s = SiegeEngine.State.of(o.snapshot.get("engine"));
			SiegeEngines.release(world, be, null);
			SiegeEngines.setState(world, be, spec, s == null ? SiegeEngine.State.CHARGE : s);
			try {
				be.engine().yaw = Float.parseFloat(o.snapshot.getOrDefault("yaw", "0"));
			} catch (NumberFormatException e) {
				be.engine().yaw = 0f;
			}
		}
		String stocks = o.snapshot.get("stocks");
		if (stocks != null) {
			try {
				List<SiegeStock.Counter> c = GSON.fromJson(stocks, new TypeToken<List<SiegeStock.Counter>>() {
				}.getType());
				be.setStocks(c);
			} catch (RuntimeException e) {
				be.setStocks(null);
			}
		} else if (!BatailleTypes.stocks(type).isEmpty()) {
			be.setStocks(null); // recreated full by the ticker
		}
		be.siegeChanged(world);
	}

	/**
	 * Replaces the object at an anchor by another type of the family, in place: the same anchor and facing, the old one's
	 * collisions and seats released, the new one's added. Its block entity is new (the caller sets its state).
	 */
	static void swap(ServerWorld world, BlockPos pos, TentType to) {
		BlockState old = world.getBlockState(pos);
		Direction facing = old.contains(TentBlock.FACING) ? old.get(TentBlock.FACING) : Direction.SOUTH;
		if (world.getBlockEntity(pos) instanceof NecroBlockEntity be) {
			SiegeEngines.release(world, be, null);
		}
		BlockState st = Tents.block(to).placedState(world, pos, facing);
		world.setBlockState(pos, st, Block.NOTIFY_ALL);
		Tents.block(to).onPlaced(world, pos, st, null, ItemStack.EMPTY);
	}

	// ------------------------------------------------------------------ one object's state ({@code /bataille etat})

	/** The state of an engine or tent, or null. */
	@Nullable
	public static String currentState(ServerWorld world, BlockPos pos) {
		TentCollisions.Placed p = placedAt(world, pos);
		if (p == null) {
			return null;
		}
		TentType type = p.type();
		if (BatailleTypes.operationalOf(type) != null) {
			String id = type.id();
			for (TentType o : BatailleTypes.ALL) {
				SiegeEngine.Spec s = BatailleTypes.engine(o);
				if (s != null && id.equals(s.construction())) {
					return SiegeEngine.State.CONSTRUCTION.key();
				}
			}
			return SiegeEngine.State.ENDOMMAGE.key();
		}
		if (BatailleTypes.engine(type) != null && world.getBlockEntity(p.pos()) instanceof NecroBlockEntity be) {
			return be.engine() == null ? settings().initialState().key() : be.engine().state.key();
		}
		Matcher m = TENT_STATE.matcher(type.id());
		if (type.id().contains("_tente_") && m.find()) {
			return m.group(1);
		}
		return null;
	}

	private static fr.medievalships.core.BatailleSettings settings() {
		return fr.medievalships.data.ConfigManager.server().bataille;
	}

	/**
	 * Sets the state of the engine or tent at a position, keeping its anchor and facing: an engine {@code charge},
	 * {@code decharge} (its state machine), {@code endommage}, {@code construction} (its decorative model in place, its
	 * operational type remembered; while that model is missing, the engine keeps its own and simply stops firing); a tent
	 * {@code intacte}, {@code endommagee}, {@code detruite} (the same tent in that state). Null when done, else why not.
	 */
	@Nullable
	public static String setObjectState(ServerWorld world, BlockPos at, String stateWord) {
		TentCollisions.Placed p = placedAt(world, at);
		if (p == null) {
			return "Pas de décoration de champ de bataille en " + at.toShortString() + ".";
		}
		String state = stateWord == null ? "" : stateWord.trim().toLowerCase(Locale.ROOT).replace('é', 'e');
		BlockPos pos = p.pos();
		TentType type = p.type();
		TentType operational = BatailleTypes.operationalOf(type);
		SiegeEngine.Spec spec = SiegeEngines.spec(operational != null ? operational : type);
		if (spec != null) {
			if (!ENGINE_STATES.contains(state)) {
				return "État inconnu pour un engin : « " + stateWord + " » (états : " + String.join(", ", ENGINE_STATES) + ").";
			}
			NecroBlockEntity be = world.getBlockEntity(pos) instanceof NecroBlockEntity n ? n : null;
			String originalId = be != null && be.original() != null ? be.original() : operational != null ? operational.id() : type.id();
			TentType origType = BatailleTypes.byId(originalId);
			if (origType == null || BatailleTypes.engine(origType) == null) {
				origType = operational != null ? operational : type;
			}
			SiegeEngine.State s = SiegeEngine.State.of(state);
			if (s == SiegeEngine.State.CHARGE || s == SiegeEngine.State.DECHARGE) {
				if (operational != null) {
					swap(world, pos, origType);
				}
				NecroBlockEntity nb = SiegeEngines.at(world, pos);
				if (nb == null) {
					return "L'engin n'a pas pu être remis en état.";
				}
				nb.setOriginal(null);
				SiegeEngines.setState(world, nb, SiegeEngines.spec(nb.tentType()), s);
				return null;
			}
			SiegeEngine.Spec origSpec = SiegeEngines.spec(origType);
			String targetId = s == SiegeEngine.State.ENDOMMAGE ? origSpec.damaged() : origSpec.construction();
			TentType target = BatailleTypes.byId(targetId);
			if (target != null && BatailleTypes.available(target)) {
				if (target != type) {
					swap(world, pos, target);
				}
				NecroBlockEntity nb = SiegeEngines.at(world, pos);
				if (nb != null) {
					nb.setOriginal(origType.id());
					nb.siegeChanged(world);
				}
				return null;
			}
			// the decorative model is not there yet: the engine keeps its own, unloaded, and never fires in that state
			if (operational != null) {
				swap(world, pos, origType);
			}
			NecroBlockEntity nb = SiegeEngines.at(world, pos);
			if (nb == null) {
				return "L'engin n'a pas pu changer d'état.";
			}
			nb.setOriginal(null);
			SiegeEngines.setState(world, nb, SiegeEngines.spec(nb.tentType()), s);
			return null;
		}
		Matcher m = TENT_STATE.matcher(type.id());
		if (type.id().contains("_tente_") && m.find()) {
			if (!TENT_STATES.contains(state)) {
				return "État inconnu pour une tente : « " + stateWord + " » (états : " + String.join(", ", TENT_STATES) + ").";
			}
			String id = type.id().substring(0, m.start()) + "_" + state + m.group(2) + type.id().substring(m.end());
			TentType target = tentById(id);
			if (target == null) {
				return "La tente « " + id + " » n'existe pas dans cette version du mod.";
			}
			String unavailable = BatailleTypes.unavailableMessage(target);
			if (unavailable != null) {
				return unavailable;
			}
			if (target != type) {
				swap(world, pos, target);
			}
			return null;
		}
		return "Cette décoration n'a pas d'états : seuls les engins de siège (charge, decharge, endommage, construction) et les tentes de guerre "
				+ "(intacte, endommagee, detruite) en ont.";
	}

	/** A prop of the family by id (the tents' own list included, through the props' lookup). */
	@Nullable
	private static TentType tentById(String id) {
		TentType t = fr.medievalships.core.TentTypes.byId(id);
		return t != null && t.isBataille() ? t : null;
	}

	// ------------------------------------------------------------------ objects loaded later

	/** A battlefield block entity was loaded (server): looked at after the world's tick, when it may have something pending. */
	static void blockEntityLoaded(ServerWorld world, BlockPos pos) {
		synchronized (QUEUE) {
			QUEUE.add(new Loaded(world.getRegistryKey(), pos.toImmutable(), null));
		}
	}

	static void entityLoaded(ServerWorld world, UUID id) {
		synchronized (QUEUE) {
			QUEUE.add(new Loaded(world.getRegistryKey(), null, id));
		}
	}

	/** At the end of each server tick: what was loaded and has something pending gets it now. */
	static void tick(MinecraftServer server) {
		List<Loaded> todo;
		synchronized (QUEUE) {
			if (QUEUE.isEmpty()) {
				return;
			}
			todo = new ArrayList<>(QUEUE);
			QUEUE.clear();
		}
		Data d = data(server);
		if (d.contents.events.isEmpty()) {
			return;
		}
		BatailleEvents.Applier applier = applier(server);
		boolean changed = false;
		for (Loaded l : todo) {
			ServerWorld w = server.getWorld(l.world());
			if (w == null) {
				continue;
			}
			BatailleEvents.Linked o = l.pos() != null ? BatailleEvents.linked(d.contents, dim(w), l.pos().getX(), l.pos().getY(), l.pos().getZ())
					: BatailleEvents.linkedEntity(d.contents, l.entity().toString());
			if (o != null && o.pending()) {
				changed |= BatailleEvents.applyPending(d.contents, o, applier);
			}
		}
		if (changed) {
			d.markDirty();
		}
	}

	/** A ground ammunition picked up is no longer linked. */
	static void forgetEntity(MinecraftServer server, UUID id) {
		Data d = data(server);
		if (BatailleEvents.unlinkEntity(d.contents, id.toString())) {
			d.markDirty();
		}
	}
}
