package fr.medievalships.caravan;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.Iterator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Optional;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.mojang.serialization.Codec;

import net.minecraft.inventory.SimpleInventory;
import net.minecraft.item.ItemStack;
import net.minecraft.nbt.NbtCompound;
import net.minecraft.nbt.NbtElement;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.StringNbtReader;
import net.minecraft.nbt.visitor.StringNbtWriter;
import net.minecraft.registry.RegistryOps;
import net.minecraft.registry.RegistryWrapper;
import net.minecraft.server.MinecraftServer;
import net.minecraft.world.PersistentState;
import net.minecraft.world.PersistentStateType;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.caravan.CaravanDyes;
import fr.medievalships.core.caravan.CaravanJournal;
import fr.medievalships.core.caravan.CaravanType;
import fr.medievalships.core.caravan.HorseArmorStyle;
import fr.medievalships.core.caravan.HorseBond;
import fr.medievalships.core.caravan.HorseCare;
import fr.medievalships.core.caravan.HorseCoat;
import fr.medievalships.core.caravan.HorseFinery;

/**
 * The players each owner lets into his caravan ({@code /caravane autoriser <joueur>}, 1.42.0) and, since 1.43.0, each
 * owner's travelling trunk ({@link CaravanTrunk}, shared by his ten caravans) and, since 1.44.0, the coat he chose for his
 * horse ({@link HorseCoat}) and, since 1.46.0, his horse as a companion (the bond, its name: {@link HorseBond}) and, since 1.47.0,
 * his caravan's destination ({@link CaravanRoute}) and, since 1.48.0, the armour he chose for his horse ({@link HorseArmorStyle}), kept in the overworld's
 * {@code data/medievalships_caravanes.dat} (plain JSON inside, like {@code ShipData}; each item of a trunk as its SNBT,
 * with its data components). The caravans themselves are never saved (see {@link CaravanEntity}).
 *
 * <p>A trunk is read once ({@link #trunk}) and lives here while the server runs: every screen and the API work on that same
 * inventory (two players see the same trunk at once); each change marks the data to be saved, and it is written back when
 * the world is saved. An item that cannot be read back (its mod removed) is kept aside as it was saved, never lost, and
 * comes back into the trunk once it can be read again.
 */
public final class CaravanData extends PersistentState {
	private static final Gson GSON = new GsonBuilder().create();

	/** Serialised form. */
	static final class Contents {
		/** Owner UUID -> (authorised player UUID -> his name when added). */
		Map<String, Map<String, String>> authorized = new LinkedHashMap<>();
		/** 1.43.0: owner UUID -> (slot -> the item stack in SNBT). */
		Map<String, Map<String, String>> trunks = new LinkedHashMap<>();
		/** 1.43.0: owner UUID -> the SNBT of the items of his trunk that could not be read back (kept, retried at each start). */
		Map<String, List<String>> unreadable = new LinkedHashMap<>();
		/** 1.44.0: owner UUID -> the coat he chose for his horse ({@code HorseCoat.Choice#encode}: "bai", "bai/balzanes"...). */
		Map<String, String> coats = new LinkedHashMap<>();
		/** 1.46.0: owner UUID -> his horse, the companion: the bond's points and hearts, its name. */
		Map<String, Horse> horses = new LinkedHashMap<>();
		/** 1.47.0 (team A): owner UUID -> the destination of his caravan (the horse knows the way). */
		Map<String, Route> routes = new LinkedHashMap<>();
		/** 1.47.0 (team C): owner UUID -> (caravan type id -> the dye id of its canvas). */
		Map<String, Map<String, String>> dyes = new LinkedHashMap<>();
		/** 1.47.0 (team C): owner UUID -> his horse's finery ({@link HorseFinery#encode}), shared by his ten caravans. */
		Map<String, String> finery = new LinkedHashMap<>();
		/** 1.47.0 (team C): owner UUID -> his travel journal. */
		Map<String, CaravanJournal> journals = new LinkedHashMap<>();
		/** 1.48.0 (team C): owner UUID -> the armour he chose for his horse ({@code HorseArmorStyle.Choice#encode}: "aucune", "royale"...). */
		Map<String, String> armors = new LinkedHashMap<>();
		/**
		 * 1.48.1 (team F): dimension -> ("x,y,z" -> level) the light blocks set by the caravans' lanterns and not taken back
		 * yet: those of a former run (a crash) are taken back once their chunk is loaded ({@link CaravanLanternLights}).
		 */
		Map<String, Map<String, Integer>> lanternLights = new LinkedHashMap<>();
		/**
		 * 1.49.0 (équipe B): dimension -> ("x,y,z" -> 1) the campfires set by the caravans' camps and not taken back yet:
		 * those of a former run (a crash) are taken back once their chunk is loaded ({@link CaravanBivouac}).
		 */
		Map<String, Map<String, Integer>> campFires149 = new LinkedHashMap<>();

		/** 1.49.0 (équipe B): the map a file of an older version lacks. */
		void fill149B() {
			if (campFires149 == null) {
				campFires149 = new LinkedHashMap<>();
			}
			campFires149.values().removeIf(m -> m == null);
		}

		// 1.49.0 (équipe A): la patine
		/** 1.49.0 (team A): owner UUID -> (caravan type id -> its patina, {@code CaravanPatina#save}: "mud,dust,red,snow"). */
		Map<String, Map<String, String>> patina149 = new LinkedHashMap<>();

		/** 1.49.0 (team A): the map a file of an older version lacks. */
		void fill149A() {
			if (patina149 == null) {
				patina149 = new LinkedHashMap<>();
			}
			patina149.values().removeIf(m -> m == null);
		}

		/** 1.48.1 (team F): the map a file of an older version lacks. */
		void fill1481F() {
			if (lanternLights == null) {
				lanternLights = new LinkedHashMap<>();
			}
			lanternLights.values().removeIf(m -> m == null);
		}

		/** 1.48.0 (team C): the map a file of an older version lacks. */
		void fill148C() {
			if (armors == null) {
				armors = new LinkedHashMap<>();
			}
		}

		/** 1.47.0 (team C): the maps a file of an older version lacks. */
		void fill147C() {
			if (dyes == null) {
				dyes = new LinkedHashMap<>();
			}
			if (finery == null) {
				finery = new LinkedHashMap<>();
			}
			if (journals == null) {
				journals = new LinkedHashMap<>();
			}
			journals.values().removeIf(j -> j == null);
			journals.values().forEach(CaravanJournal::sanitize);
		}
	}

	/**
	 * 1.47.0 (team A): an owner's destination, saved (shared by his ten caravans): its world, its place, the distance at the
	 * start and the road travelled since, the milestones said (half way, one kilometre left).
	 */
	static final class Route {
		String dim = "";
		double x, z;
		double start, travelled;
		boolean half, km;
	}

	/** 1.47.0 (team A): a destination as the code reads it (a copy). */
	public record Destination(String dimension, double x, double z, double start, double travelled, boolean half, boolean km) {
	}

	/** 1.46.0: an owner's horse, saved (shared by his ten caravans, like the coat and the trunk). */
	static final class Horse {
		double points;
		int hearts;
		String name = "";
	}

	private static final Codec<CaravanData> CODEC = Codec.STRING.fieldOf("json").codec().xmap(json -> {
		CaravanData d = new CaravanData();
		try {
			Contents c = GSON.fromJson(json, Contents.class);
			if (c != null) {
				if (c.authorized == null) {
					c.authorized = new LinkedHashMap<>();
				}
				if (c.trunks == null) {
					c.trunks = new LinkedHashMap<>();
				}
				if (c.unreadable == null) {
					c.unreadable = new LinkedHashMap<>();
				}
				if (c.coats == null) {
					c.coats = new LinkedHashMap<>();
				}
				if (c.horses == null) {
					c.horses = new LinkedHashMap<>(); // 1.46.0
				}
				if (c.routes == null) {
					c.routes = new LinkedHashMap<>(); // 1.47 A
				}
				c.fill147C(); // 1.47.0 (team C): dyes, finery, journals
				c.fill148C(); // 1.48.0 (team C): the armours chosen
				c.fill1481F(); // 1.48.1 (team F): the lanterns' light blocks not taken back
				c.fill149B(); // 1.49.0 (équipe B): the camps' fires not taken back
				c.fill149A(); // 1.49.0 (équipe A): the patina
				d.contents = c;
			}
		} catch (Exception e) {
			MedievalShips.LOGGER.error("Could not read the caravans' data", e);
		}
		return d;
	}, d -> {
		d.flushTrunks();
		return GSON.toJson(d.contents);
	});

	public static final PersistentStateType<CaravanData> TYPE = new PersistentStateType<>(MedievalShips.MOD_ID + "_caravanes", CaravanData::new, CODEC,
			null);

	private Contents contents = new Contents();
	/** The trunks read so far, by owner: the live inventories (written back into {@link #contents} when saved). */
	private final Map<UUID, SimpleInventory> trunks = new HashMap<>();
	/** The game's registries (the items' data components), from the server. */
	@Nullable
	private RegistryWrapper.WrapperLookup registries;

	public CaravanData() {
	}

	public static CaravanData get(MinecraftServer server) {
		CaravanData d = server.getOverworld().getPersistentStateManager().getOrCreate(TYPE);
		d.registries = server.getRegistryManager();
		return d;
	}

	/** The same data read back from its saved form (the gametest: what a restart reads), with the server's registries. */
	public static CaravanData copyOf(MinecraftServer server, CaravanData d) {
		d.registries = server.getRegistryManager();
		RegistryOps<NbtElement> ops = server.getRegistryManager().getOps(NbtOps.INSTANCE);
		NbtElement saved = TYPE.codec().encodeStart(ops, d).getOrThrow();
		CaravanData back = TYPE.codec().parse(ops, saved).getOrThrow();
		back.registries = server.getRegistryManager();
		return back;
	}

	// ------------------------------------------------------------------ trunks (1.43.0)

	/**
	 * An owner's trunk, live ({@value CaravanTrunk#SIZE} slots; the screen shows {@code caravanes.trunkRows} rows of them,
	 * more when items lie further): read from the saved data the first time.
	 */
	public SimpleInventory trunk(UUID owner) {
		return trunks.computeIfAbsent(owner, this::readTrunk);
	}

	/** Items of an owner's trunk kept aside because they could not be read back (their SNBT), usually none. */
	public List<String> unreadable(UUID owner) {
		trunk(owner);
		return List.copyOf(contents.unreadable.getOrDefault(owner.toString(), List.of()));
	}

	private SimpleInventory readTrunk(UUID owner) {
		SimpleInventory inv = new SimpleInventory(CaravanTrunk.SIZE);
		String key = owner.toString();
		Map<String, String> saved = contents.trunks.get(key);
		List<String> aside = new ArrayList<>(contents.unreadable.getOrDefault(key, List.of()));
		if (saved != null) {
			for (Map.Entry<String, String> e : saved.entrySet()) {
				int slot = -1;
				try {
					slot = Integer.parseInt(e.getKey());
				} catch (NumberFormatException ignored) {
					// kept aside below
				}
				ItemStack stack = readStack(e.getValue());
				if (stack == null || slot < 0 || slot >= inv.size() || !inv.getStack(slot).isEmpty()) {
					MedievalShips.LOGGER.warn("Caravan trunk of {}: slot {} could not be read back, kept aside: {}", key, e.getKey(), e.getValue());
					aside.add(e.getValue());
					continue;
				}
				inv.setStack(slot, stack);
			}
		}
		// the items kept aside: back into the trunk once they can be read again (their mod back) and there is room
		int before = aside.size();
		for (Iterator<String> it = aside.iterator(); it.hasNext();) {
			ItemStack stack = readStack(it.next());
			if (stack != null && inv.canInsert(stack)) {
				ItemStack rest = inv.addStack(stack);
				if (rest.isEmpty()) {
					it.remove();
				}
			}
		}
		if (aside.isEmpty()) {
			contents.unreadable.remove(key);
		} else {
			contents.unreadable.put(key, aside);
		}
		if (aside.size() != before || !aside.equals(contents.unreadable.getOrDefault(key, List.of()))) {
			markDirty();
		}
		inv.addListener(changed -> markDirty());
		return inv;
	}

	@Nullable
	private ItemStack readStack(String snbt) {
		if (registries == null || snbt == null) {
			return null;
		}
		try {
			NbtCompound nbt = StringNbtReader.readCompound(snbt);
			Optional<ItemStack> s = ItemStack.CODEC.parse(registries.getOps(NbtOps.INSTANCE), nbt).result();
			return s.filter(st -> !st.isEmpty()).orElse(null);
		} catch (Exception e) {
			return null;
		}
	}

	/** Writes the live trunks back into the saved form (before each save). */
	private void flushTrunks() {
		if (registries == null) {
			return;
		}
		RegistryOps<NbtElement> ops = registries.getOps(NbtOps.INSTANCE);
		for (Map.Entry<UUID, SimpleInventory> e : trunks.entrySet()) {
			String key = e.getKey().toString();
			Map<String, String> before = contents.trunks.getOrDefault(key, Map.of());
			Map<String, String> out = new LinkedHashMap<>();
			SimpleInventory inv = e.getValue();
			for (int i = 0; i < inv.size(); i++) {
				ItemStack s = inv.getStack(i);
				if (s.isEmpty()) {
					continue;
				}
				Optional<NbtElement> nbt = ItemStack.CODEC.encodeStart(ops, s).result();
				String slot = String.valueOf(i);
				if (nbt.isPresent()) {
					StringNbtWriter w = new StringNbtWriter();
					nbt.get().accept(w);
					out.put(slot, w.getString());
				} else if (before.containsKey(slot)) {
					out.put(slot, before.get(slot)); // never lost: its last saved form stays
					MedievalShips.LOGGER.error("Caravan trunk of {}: slot {} could not be written, its last saved form is kept", key, i);
				} else {
					MedievalShips.LOGGER.error("Caravan trunk of {}: slot {} ({}) could not be written", key, i, s);
				}
			}
			if (out.isEmpty()) {
				contents.trunks.remove(key);
			} else {
				contents.trunks.put(key, out);
			}
		}
	}

	// ------------------------------------------------------------------ the horse's coat (1.44.0)

	/** The coat an owner chose for his horse ({@code ""}: none, each caravan's own). */
	public HorseCoat.Choice coat(UUID owner) {
		return HorseCoat.Choice.decode(contents.coats.get(owner.toString()));
	}

	/** Saves an owner's coat (the default removes his entry). */
	public void setCoat(UUID owner, HorseCoat.Choice choice) {
		String key = owner.toString();
		String before = contents.coats.get(key);
		if (choice == null || choice.isDefault()) {
			contents.coats.remove(key);
		} else {
			contents.coats.put(key, choice.encode());
		}
		if (!java.util.Objects.equals(before, contents.coats.get(key))) {
			markDirty();
		}
	}

	// ------------------------------------------------------------------ the owners' lists (1.42.0)

	public boolean isAuthorized(UUID owner, UUID player) {
		Map<String, String> m = contents.authorized.get(owner.toString());
		return m != null && m.containsKey(player.toString());
	}

	/** Adds a player to an owner's list; false when he was already in it. */
	public boolean authorize(UUID owner, UUID player, String name) {
		Map<String, String> m = contents.authorized.computeIfAbsent(owner.toString(), k -> new LinkedHashMap<>());
		boolean added = !m.containsKey(player.toString());
		m.put(player.toString(), name == null ? "" : name);
		markDirty();
		return added;
	}

	/** Removes a player from an owner's list; false when he was not in it. */
	public boolean revoke(UUID owner, UUID player) {
		Map<String, String> m = contents.authorized.get(owner.toString());
		if (m == null || m.remove(player.toString()) == null) {
			return false;
		}
		if (m.isEmpty()) {
			contents.authorized.remove(owner.toString());
		}
		markDirty();
		return true;
	}

	/** Removes a player from an owner's list by the name he had when added (case ignored); false when none matched. */
	public boolean revokeByName(UUID owner, String name) {
		Map<String, String> m = contents.authorized.get(owner.toString());
		if (m == null) {
			return false;
		}
		String key = null;
		for (Map.Entry<String, String> e : m.entrySet()) {
			if (e.getValue().equalsIgnoreCase(name) || e.getKey().equalsIgnoreCase(name)) {
				key = e.getKey();
				break;
			}
		}
		return key != null && revoke(owner, UUID.fromString(key));
	}

	// ------------------------------------------------------------------ the companion horse (1.46.0, team A)

	/** An owner's bond with his horse (a copy: change it through {@link #addBond}). */
	public HorseBond bond(UUID owner) {
		Horse h = contents.horses.get(owner.toString());
		return h == null ? new HorseBond() : new HorseBond(h.points, h.hearts);
	}

	/** Adds points to an owner's bond (never down); returns the hearts gained. */
	public int addBond(UUID owner, double amount, double[] thresholds) {
		if (!(amount > 0) || !Double.isFinite(amount)) {
			return 0;
		}
		Horse h = contents.horses.computeIfAbsent(owner.toString(), k -> new Horse());
		HorseBond b = new HorseBond(h.points, h.hearts);
		int gained = b.add(amount, thresholds);
		h.points = b.points();
		h.hearts = b.hearts();
		markDirty();
		return gained;
	}

	/** The name an owner gave his horse ("" for none). */
	public String horseName(UUID owner) {
		Horse h = contents.horses.get(owner.toString());
		return h == null || h.name == null ? "" : h.name;
	}

	/** Names an owner's horse ({@link HorseCare#cleanName}; "" clears it); false when it did not change. */
	public boolean setHorseName(UUID owner, String name) {
		String clean = HorseCare.cleanName(name);
		Horse h = contents.horses.computeIfAbsent(owner.toString(), k -> new Horse());
		if (clean.equals(h.name == null ? "" : h.name)) {
			return false;
		}
		h.name = clean;
		markDirty();
		return true;
	}

	/** Test hook (the gametest): forgets an owner's horse (bond and name), the only way down. */
	public void forgetHorse(UUID owner) {
		if (contents.horses.remove(owner.toString()) != null) {
			markDirty();
		}
	}

	// ------------------------------------------------------------------ the destination (1.47.0, team A)

	/** An owner's destination, null when he has none. */
	@Nullable
	public Destination destination(UUID owner) {
		Route r = contents.routes.get(owner.toString());
		return r == null ? null : new Destination(r.dim == null ? "" : r.dim, r.x, r.z, r.start, r.travelled, r.half, r.km);
	}

	/** Gives an owner's caravan a destination (its world's id, x, z, the distance at the start); the milestones start afresh. */
	public void setDestination(UUID owner, String dimension, double x, double z, double start) {
		Route r = new Route();
		r.dim = dimension;
		r.x = x;
		r.z = z;
		r.start = Double.isFinite(start) ? Math.max(0, start) : 0;
		contents.routes.put(owner.toString(), r);
		markDirty();
	}

	/** Clears an owner's destination; false when he had none. */
	public boolean clearDestination(UUID owner) {
		if (contents.routes.remove(owner.toString()) != null) {
			markDirty();
			return true;
		}
		return false;
	}

	/** Adds the road travelled towards an owner's destination (blocks); nothing without one. */
	public void addRouteTravel(UUID owner, double blocks) {
		Route r = contents.routes.get(owner.toString());
		if (r != null && blocks > 0 && Double.isFinite(blocks)) {
			r.travelled += blocks;
			markDirty();
		}
	}

	/** Notes the milestones said on the way to an owner's destination. */
	public void markRouteMilestones(UUID owner, boolean half, boolean km) {
		Route r = contents.routes.get(owner.toString());
		if (r != null && (half && !r.half || km && !r.km)) {
			r.half |= half;
			r.km |= km;
			markDirty();
		}
	}

	// ------------------------------------------------------------------ 1.47.0 (team C): the canvas's dye, the finery, the journal

	/** The dye of an owner's canvas on a caravan type ({@link CaravanDyes#NONE}: its own colours). */
	public int dye(UUID owner, CaravanType type) {
		Map<String, String> m = contents.dyes.get(owner.toString());
		return m == null ? CaravanDyes.NONE : CaravanDyes.byId(m.get(type.id()));
	}

	/** Dyes an owner's canvas on a caravan type ({@link CaravanDyes#NONE}: washed); false when it did not change. */
	public boolean setDye(UUID owner, CaravanType type, int dye) {
		if (dye(owner, type) == (CaravanDyes.valid(dye) ? dye : CaravanDyes.NONE)) {
			return false;
		}
		String key = owner.toString();
		if (CaravanDyes.valid(dye)) {
			contents.dyes.computeIfAbsent(key, k -> new LinkedHashMap<>()).put(type.id(), CaravanDyes.id(dye));
		} else {
			Map<String, String> m = contents.dyes.get(key);
			if (m != null) {
				m.remove(type.id());
				if (m.isEmpty()) {
					contents.dyes.remove(key);
				}
			}
		}
		markDirty();
		return true;
	}

	/** An owner's horse's finery (a copy: change it, then {@link #setFinery}). */
	public HorseFinery finery(UUID owner) {
		return HorseFinery.decode(contents.finery.get(owner.toString()));
	}

	/** Saves an owner's horse's finery (bare: his entry removed); false when it did not change. */
	public boolean setFinery(UUID owner, HorseFinery finery) {
		String key = owner.toString();
		String now = finery == null ? "" : finery.encode();
		if (now.equals(contents.finery.getOrDefault(key, ""))) {
			return false;
		}
		if (now.isEmpty()) {
			contents.finery.remove(key);
		} else {
			contents.finery.put(key, now);
		}
		markDirty();
		return true;
	}

	/** An owner's travel journal, live (call {@link #markDirty} after changing it). */
	public CaravanJournal journal(UUID owner) {
		return contents.journals.computeIfAbsent(owner.toString(), k -> new CaravanJournal());
	}

	/** Test hook (the gametest): forgets an owner's dyes, finery and journal. */
	public void forget147C(UUID owner) {
		String key = owner.toString();
		if (contents.dyes.remove(key) != null | contents.finery.remove(key) != null | contents.journals.remove(key) != null) {
			markDirty();
		}
	}

	// ------------------------------------------------------------------ 1.48.0 (team C): the horse's armour

	/** The armour an owner chose for his horse (automatic when he chose none: each caravan's own barding). */
	public HorseArmorStyle.Choice armor(UUID owner) {
		return HorseArmorStyle.Choice.decode(contents.armors.get(owner.toString()));
	}

	/** Saves an owner's armour (automatic removes his entry); false when it did not change. */
	public boolean setArmor(UUID owner, HorseArmorStyle.Choice choice) {
		String key = owner.toString();
		String now = choice == null ? "" : choice.encode();
		if (now.equals(contents.armors.getOrDefault(key, ""))) {
			return false;
		}
		if (now.isEmpty()) {
			contents.armors.remove(key);
		} else {
			contents.armors.put(key, now);
		}
		markDirty();
		return true;
	}

	/** The names (or UUIDs) of the players an owner lets in. */
	public List<String> authorized(UUID owner) {
		Map<String, String> m = contents.authorized.get(owner.toString());
		List<String> out = new ArrayList<>();
		if (m != null) {
			for (Map.Entry<String, String> e : m.entrySet()) {
				out.add(e.getValue().isEmpty() ? e.getKey() : e.getValue());
			}
		}
		return out;
	}

	// ------------------------------------------------------------------ 1.48.1 (team F): the lanterns' light blocks

	/** The light blocks set by the caravans and not taken back yet (dimension -> "x,y,z" -> level), live: change it, then {@link #markDirty}. */
	Map<String, Map<String, Integer>> lanternLights() {
		return contents.lanternLights;
	}

	// 1.49.0 (équipe O3): the server bench counts the saves asked for (fr.medievalships.core.ServerPerf); nothing else changes
	@Override
	public void markDirty() {
		fr.medievalships.core.ServerPerf.count(fr.medievalships.core.ServerPerf.DATA_DIRTY);
		super.markDirty();
	}

	// ------------------------------------------------------------------ 1.49.0 (équipe B): the camps' fires

	/** The campfires set by the camps and not taken back yet (dimension -> "x,y,z" -> 1), live: change it, then {@link #markDirty}. */
	Map<String, Map<String, Integer>> campFires149() {
		return contents.campFires149;
	}

	// ------------------------------------------------------------------ 1.49.0 (équipe A): la patine

	/** The patina saved for an owner's caravan type ({@code CaravanPatina#save}: "mud,dust,red,snow"), "" for none. */
	public String patina149(UUID owner, CaravanType type) {
		Map<String, String> m = owner == null || type == null ? null : contents.patina149.get(owner.toString());
		return m == null ? "" : m.getOrDefault(type.id(), "");
	}

	/** Saves the patina of an owner's caravan type ("" or all zeros: his entry removed); false when it did not change. */
	public boolean setPatina149(UUID owner, CaravanType type, String saved) {
		if (owner == null || type == null) {
			return false;
		}
		String now = saved == null || saved.isBlank() || saved.matches("[0,]*") ? "" : saved;
		if (now.equals(patina149(owner, type))) {
			return false;
		}
		String key = owner.toString();
		if (now.isEmpty()) {
			Map<String, String> m = contents.patina149.get(key);
			if (m != null) {
				m.remove(type.id());
				if (m.isEmpty()) {
					contents.patina149.remove(key);
				}
			}
		} else {
			contents.patina149.computeIfAbsent(key, k -> new LinkedHashMap<>()).put(type.id(), now);
		}
		markDirty();
		return true;
	}

	/** Forgets the patina of all an owner's caravans (the gametest's clean up); false when there was none. */
	public boolean clearPatina149(UUID owner) {
		if (owner == null || contents.patina149.remove(owner.toString()) == null) {
			return false;
		}
		markDirty();
		return true;
	}
}
