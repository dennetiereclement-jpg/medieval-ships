package fr.medievalships.fluid;

import java.util.EnumMap;
import java.util.List;
import java.util.Map;

import net.fabricmc.fabric.api.itemgroup.v1.ItemGroupEvents;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;

import net.minecraft.block.AbstractBlock;
import net.minecraft.block.Block;
import net.minecraft.block.MapColor;
import net.minecraft.block.piston.PistonBehavior;
import net.minecraft.fluid.Fluid;
import net.minecraft.item.BucketItem;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemGroups;
import net.minecraft.item.Items;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.registry.tag.TagKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.sound.BlockSoundGroup;
import net.minecraft.sound.SoundEvent;
import net.minecraft.util.Identifier;

import fr.medievalships.MedievalShips;
import fr.medievalships.core.NecroFluidKind;
import fr.medievalships.core.NecroFluidSettings;
import fr.medievalships.data.ConfigManager;

/**
 * The three necromantic liquids (1.36.0): for each {@link NecroFluidKind}, a still and a flowing fluid
 * ({@code medievalships:<id>}, {@code medievalships:<id>_ecoulement}, {@link NecroFluid}), the liquid's block
 * ({@code medievalships:<id>}, {@link NecroFluidBlock}) and its bucket ({@code medievalships:seau_<id>}, a vanilla
 * {@link BucketItem}: placing, picking up with an empty bucket, the dispenser's empty bucket all work as for water), its
 * sound events ({@code assets/medievalships/sounds.json}: vanilla sounds lowered or raised) and its damage type
 * ({@code data/medievalships/damage_type/<id>.json}).
 *
 * <p>The six fluids are in the fluid tag {@code medievalships:liquides_necrotiques} and in no vanilla tag: they are not
 * water (no swimming, no drowning, no boat, no obsidian or stone with lava, concrete powder and farmland ignore them) nor
 * lava (no fire). Their contact with entities is {@link NecroFluidContact}; their ambience (particles, sounds) is
 * {@link NecroFluid#randomDisplayTick}, on the client, for the blocks near the player only, like lava's.
 *
 * <p>The buckets are in the vanilla tab "Tools &amp; Utilities" after the milk bucket, and in the tab
 * {@code medievalships:necro} ("Décorations nécromantiques") whenever such a tab is registered (nothing to change when it
 * appears: the event is only fired for an existing tab).
 */
public final class NecroFluids {
	/** Every necromantic fluid, still and flowing. */
	public static final TagKey<Fluid> TAG = TagKey.of(RegistryKeys.FLUID, MedievalShips.id("liquides_necrotiques"));
	/** The tab of the necromantic decorations, when it exists. */
	public static final RegistryKey<ItemGroup> NECRO_GROUP = RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id("necro"));

	private static final Map<NecroFluidKind, NecroFluid> STILL = new EnumMap<>(NecroFluidKind.class);
	private static final Map<NecroFluidKind, NecroFluid> FLOWING = new EnumMap<>(NecroFluidKind.class);
	private static final Map<NecroFluidKind, NecroFluidBlock> BLOCKS = new EnumMap<>(NecroFluidKind.class);
	private static final Map<NecroFluidKind, Item> BUCKETS = new EnumMap<>(NecroFluidKind.class);
	private static final Map<NecroFluidKind, SoundEvent[]> SOUNDS = new EnumMap<>(NecroFluidKind.class);

	/** Index of the sounds of {@link #sound}: the flow, the bubbles / hum, the bucket being filled. */
	public static final int SOUND_FLOW = 0, SOUND_AMBIENT = 1, SOUND_BUCKET = 2;

	/**
	 * The particles / sounds switches the server sent ({@link NecroFluidSettings#clientFlags}); all on until it has (and
	 * back to all on when the client leaves the server). Read by the client's display ticks.
	 */
	private static volatile int serverClientFlags = NecroFluidSettings.ALL_CLIENT_FLAGS;

	private NecroFluids() {
	}

	public static NecroFluid still(NecroFluidKind kind) {
		return STILL.get(kind);
	}

	public static NecroFluid flowing(NecroFluidKind kind) {
		return FLOWING.get(kind);
	}

	public static NecroFluidBlock block(NecroFluidKind kind) {
		return BLOCKS.get(kind);
	}

	public static Item bucket(NecroFluidKind kind) {
		return BUCKETS.get(kind);
	}

	public static SoundEvent sound(NecroFluidKind kind, int which) {
		return SOUNDS.get(kind)[which];
	}

	/** The settings of a liquid ({@code "liquids"} section of the config). */
	public static NecroFluidSettings.Liquid settings(NecroFluidKind kind) {
		return ConfigManager.liquids().get(kind);
	}

	/** The kind of a fluid of this mod, or null. */
	public static NecroFluidKind kindOf(Fluid fluid) {
		return fluid instanceof NecroFluid f ? f.kind() : null;
	}

	/** Particles of this liquid on this client? (this client's config and the server's switch) */
	public static boolean particlesShown(NecroFluidKind kind) {
		return settings(kind).particles && NecroFluidSettings.particles(serverClientFlags, kind);
	}

	/** Ambient sounds of this liquid on this client? (this client's config and the server's switch) */
	public static boolean soundsPlayed(NecroFluidKind kind) {
		return settings(kind).sounds && NecroFluidSettings.sounds(serverClientFlags, kind);
	}

	/** Client: the server's switches arrived ({@link FluidConfigPayload}), or the client left (all on again). */
	public static void receiveClientFlags(int flags) {
		serverClientFlags = flags;
	}

	public static int serverClientFlags() {
		return serverClientFlags;
	}

	public static void register() {
		for (NecroFluidKind kind : NecroFluidKind.values()) {
			STILL.put(kind, Registry.register(Registries.FLUID, MedievalShips.id(kind.id()), new NecroFluid.Still(kind)));
			FLOWING.put(kind, Registry.register(Registries.FLUID, MedievalShips.id(kind.flowingId()), new NecroFluid.Flowing(kind)));

			RegistryKey<Block> blockKey = RegistryKey.of(RegistryKeys.BLOCK, MedievalShips.id(kind.id()));
			// the settings of vanilla's water block, with the liquid's colour on maps and the essence's faint light
			AbstractBlock.Settings settings = AbstractBlock.Settings.create().registryKey(blockKey).mapColor(mapColor(kind)).replaceable()
					.noCollision().strength(100.0f).pistonBehavior(PistonBehavior.DESTROY).dropsNothing().liquid()
					.sounds(BlockSoundGroup.INTENTIONALLY_EMPTY);
			int light = kind.luminance();
			if (light > 0) {
				settings.luminance(state -> light);
			}
			BLOCKS.put(kind, Registry.register(Registries.BLOCK, blockKey, new NecroFluidBlock(STILL.get(kind), settings)));

			RegistryKey<Item> itemKey = RegistryKey.of(RegistryKeys.ITEM, MedievalShips.id(kind.bucketId()));
			BUCKETS.put(kind, Registry.register(Registries.ITEM, itemKey,
					new BucketItem(STILL.get(kind), new Item.Settings().registryKey(itemKey).recipeRemainder(Items.BUCKET).maxCount(1))));

			SoundEvent[] sounds = new SoundEvent[3];
			String[] names = {"ecoulement", kind == NecroFluidKind.ESSENCE_NECROTIQUE ? "ambiance" : "bulles", "seau"};
			for (int i = 0; i < 3; i++) {
				Identifier id = MedievalShips.id("liquide." + kind.id() + "." + names[i]);
				sounds[i] = Registry.register(Registries.SOUND_EVENT, id, SoundEvent.of(id));
			}
			SOUNDS.put(kind, sounds);
		}

		List<Item> buckets = List.copyOf(BUCKETS.values());
		ItemGroupEvents.modifyEntriesEvent(ItemGroups.TOOLS).register(entries -> entries.addAfter(Items.MILK_BUCKET, buckets.toArray(Item[]::new)));
		ItemGroupEvents.modifyEntriesEvent(NECRO_GROUP).register(entries -> buckets.forEach(entries::add));

		// the particles / sounds switches of this server, to every player who joins and after /ship reload
		PayloadTypeRegistry.playS2C().register(FluidConfigPayload.ID, FluidConfigPayload.CODEC);
		ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> {
			if (ServerPlayNetworking.canSend(handler.player, FluidConfigPayload.ID)) {
				sender.sendPacket(FluidConfigPayload.current());
			}
		});
	}

	/** Sends the particles / sounds switches to every player ({@code /ship reload}); a corrected effect id is looked up again. */
	public static void sendConfig(MinecraftServer server) {
		NecroFluidContact.clearEffectCache();
		FluidConfigPayload payload = FluidConfigPayload.current();
		for (ServerPlayerEntity player : server.getPlayerManager().getPlayerList()) {
			if (ServerPlayNetworking.canSend(player, FluidConfigPayload.ID)) {
				ServerPlayNetworking.send(player, payload);
			}
		}
	}

	private static MapColor mapColor(NecroFluidKind kind) {
		return switch (kind) {
			case SANG -> MapColor.DARK_RED;
			case CORRUPTION_IMPIE -> MapColor.GREEN;
			case ESSENCE_NECROTIQUE -> MapColor.PURPLE;
		};
	}
}
