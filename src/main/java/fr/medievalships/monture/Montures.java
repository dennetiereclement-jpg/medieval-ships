package fr.medievalships.monture;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.TreeSet;

import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.entity.event.v1.ServerEntityWorldChangeEvents;
import net.fabricmc.fabric.api.entity.event.v1.ServerLivingEntityEvents;
import net.fabricmc.fabric.api.event.lifecycle.v1.ServerLifecycleEvents;
import net.fabricmc.fabric.api.itemgroup.v1.FabricItemGroup;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;
import net.fabricmc.api.ModInitializer;

import net.minecraft.entity.EntityType;
import net.minecraft.entity.SpawnGroup;
import net.minecraft.item.Item;
import net.minecraft.item.ItemGroup;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.Registries;
import net.minecraft.registry.Registry;
import net.minecraft.registry.RegistryKey;
import net.minecraft.registry.RegistryKeys;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.text.Text;
import net.minecraft.util.Formatting;

import fr.medievalships.MedievalShips;
import fr.medievalships.api.CaravanApi;
import fr.medievalships.command.MontureCommands;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.network.MontureActionPayload;
import fr.medievalships.network.MontureFichesPayload;
import fr.medievalships.network.MontureJournalPayload;

/**
 * 1.50.0 (équipe F) : le côté serveur des montures, son propre point d'entrée ({@code fabric.mod.json}) : le type d'entité
 * {@code medievalships:monture} (pas d'apparition naturelle, pas de {@code /summon}), un objet d'invocation
 * {@code monture_<id>} par monture et leur onglet « Montures », les commandes {@code /monture}, les fiches (lues au
 * démarrage, au lancement du monde et à chaque {@code /reload}, envoyées aux clients), le journal, et les départs :
 * déconnexion, mort du propriétaire, changement de dimension, arrêt du serveur ; une caravane invoquée renvoie la monture.
 */
public final class Montures implements ModInitializer {
	/** Les vingt montures du lot 1.50.0 et leur nom (les fiches, les modèles et les textures sont livrés par les équipes). */
	public static final Map<String, String> CONTRAT = contrat();

	public static EntityType<MontureEntity> ENTITY;
	private static final Map<String, Item> ITEMS = new LinkedHashMap<>();

	private static Map<String, String> contrat() {
		Map<String, String> m = new LinkedHashMap<>();
		m.put("cheval_mecanique", "Cheval mécanique impérial");
		m.put("sanglier_mecanique", "Sanglier mécanique");
		m.put("loup_vapeur", "Loup à vapeur");
		m.put("ours_mecanique", "Ours mécanique");
		m.put("raptor_mecanique", "Raptor mécanique");
		m.put("smilodon_vapeur", "Tigre à dents de sabre à vapeur");
		m.put("coureur_vapeur", "Grand coureur à vapeur");
		m.put("triceratops_mecanique", "Tricératops mécanique");
		m.put("chameau_vapeur", "Chameau à vapeur");
		m.put("tortue_mecanique", "Tortue mécanique");
		m.put("charrette_voyage", "Petite charrette de voyage");
		m.put("chariot_bache", "Chariot bâché");
		m.put("diligence_imperiale", "Diligence impériale");
		m.put("chariot_grue", "Chariot de manutention");
		m.put("fourgon_blinde", "Transport blindé impérial");
		m.put("locomobile", "Locomobile à vapeur");
		m.put("moto_vapeur", "Moto à vapeur");
		m.put("chariot_marchand", "Chariot marchand");
		m.put("traineau_mecanique", "Traîneau mécanique");
		m.put("chariot_voile", "Chariot à voile");
		return java.util.Collections.unmodifiableMap(m);
	}

	/** Le nom français d'une monture (les vingt du lot ; une autre : son id). */
	public static String name(String id) {
		String n = CONTRAT.get(id);
		return n != null ? n : id;
	}

	/** L'objet d'invocation d'une monture, ou null. */
	public static Item item(String id) {
		return ITEMS.get(id);
	}

	/** Un objet d'invocation (vide pour un id sans objet). */
	public static ItemStack stack(String id) {
		Item i = ITEMS.get(id);
		return i == null ? ItemStack.EMPTY : new ItemStack(i);
	}

	/** Les ids qui ont un objet d'invocation. */
	public static List<String> itemIds() {
		return List.copyOf(ITEMS.keySet());
	}

	@Override
	public void onInitialize() {
		RegistryKey<EntityType<?>> key = RegistryKey.of(RegistryKeys.ENTITY_TYPE, MedievalShips.id("monture"));
		ENTITY = Registry.register(Registries.ENTITY_TYPE, key, EntityType.Builder.<MontureEntity>create(MontureEntity::new, SpawnGroup.MISC)
				.dimensions(1.2f, 1.6f)
				.maxTrackingRange(10)
				.trackingTickInterval(1)
				.alwaysUpdateVelocity(false)
				.disableSummon()
				.makeFireImmune()
				.build(key));
		// les fiches des mods chargés (le jar, le mod de test) : de quoi faire les objets avant tout monde
		Map<String, String> fromMods = MontureFiches.scanMods();
		MontureFiches.replace(fromMods, "mods");
		TreeSet<String> extra = new TreeSet<>(fromMods.keySet());
		extra.removeAll(CONTRAT.keySet());
		for (String id : CONTRAT.keySet()) {
			registerItem(id);
		}
		for (String id : extra) {
			registerItem(id);
		}
		RegistryKey<ItemGroup> groupKey = RegistryKey.of(RegistryKeys.ITEM_GROUP, MedievalShips.id("montures"));
		Registry.register(Registries.ITEM_GROUP, groupKey, FabricItemGroup.builder()
				.icon(() -> new ItemStack(ITEMS.getOrDefault("cheval_mecanique", Items.SADDLE)))
				.displayName(Text.translatableWithFallback("itemGroup.medievalships.montures", "Montures"))
				.entries((context, entries) -> ITEMS.values().forEach(entries::add))
				.build());
		PayloadTypeRegistry.playS2C().register(MontureFichesPayload.ID, MontureFichesPayload.CODEC);
		PayloadTypeRegistry.playS2C().register(MontureJournalPayload.ID, MontureJournalPayload.CODEC);
		PayloadTypeRegistry.playC2S().register(MontureActionPayload.ID, MontureActionPayload.CODEC);
		ServerPlayNetworking.registerGlobalReceiver(MontureActionPayload.ID, (payload, context) -> action(context.player(), payload));
		CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) -> MontureCommands.register(dispatcher));
		ServerLifecycleEvents.SERVER_STARTED.register(Montures::reload);
		ServerLifecycleEvents.END_DATA_PACK_RELOAD.register((server, resources, success) -> {
			if (success) {
				MontureFiches.forgetModels();
				reload(server);
				for (ServerPlayerEntity p : server.getPlayerManager().getPlayerList()) {
					MontureManager.sendFiches(p);
				}
			}
		});
		ServerLifecycleEvents.SERVER_STOPPING.register(server -> MontureManager.dismissAll("arret"));
		ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> server.execute(() -> {
			MontureManager.sendFiches(handler.player);
			MontureManager.sendJournal(handler.player, false);
		}));
		ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> MontureManager.onDisconnect(handler.player));
		ServerLivingEntityEvents.AFTER_DEATH.register((entity, source) -> {
			if (entity instanceof ServerPlayerEntity p) {
				MontureManager.dismiss(p.getUuid(), "mort");
			}
		});
		ServerEntityWorldChangeEvents.AFTER_PLAYER_CHANGE_WORLD.register((player, origin, destination) -> MontureManager.dismiss(player.getUuid(), "dimension"));
		// une caravane invoquée : la monture du même joueur est renvoyée (une seule à la fois)
		CaravanApi.SUMMONED.register((caravan, owner) -> MontureManager.dismiss(owner.getUuid(), "caravane"));
		MontureVies.register(); // 1.51.0 (équipe Z) : le principe « Zelda » (le sifflet, la caresse, la destination, les liens)
	}

	private static void registerItem(String id) {
		RegistryKey<Item> itemKey = RegistryKey.of(RegistryKeys.ITEM, MedievalShips.id("monture_" + id));
		ITEMS.put(id, Registry.register(Registries.ITEM, itemKey, new MontureItem(id, new Item.Settings().registryKey(itemKey).maxCount(1))));
	}

	/** Les fiches telles que le serveur les voit (packs de données compris). */
	private static void reload(MinecraftServer server) {
		MontureFiches.replace(MontureFiches.scanServer(server), "serveur");
	}

	/** Une action du journal (client). */
	private static void action(ServerPlayerEntity player, MontureActionPayload p) {
		switch (p.action()) {
			case MontureActionPayload.OPEN -> MontureManager.sendJournal(player, true);
			case MontureActionPayload.SUMMON -> {
				if (!MontureData.get(player.getEntityWorld().getServer()).owns(player.getUuid(), p.id())) {
					player.sendMessage(Text.literal("Vous ne possédez pas cette monture.").formatted(Formatting.RED), true);
					return;
				}
				if (player.hasVehicle()) {
					player.sendMessage(Text.literal("Descendez d'abord de votre monture ou de votre véhicule.").formatted(Formatting.YELLOW), true);
					return;
				}
				MontureManager.Result r = MontureManager.summonInFront(player, p.id(), false);
				if (!r.message().isEmpty()) {
					player.sendMessage(Text.literal(r.message()).formatted(r.ok() ? Formatting.GREEN : Formatting.RED), true);
				}
			}
			case MontureActionPayload.DISMISS -> {
				boolean had = MontureManager.dismiss(player.getUuid(), "renvoi");
				player.sendMessage(Text.literal(had ? "Monture renvoyée." : "Vous n'avez pas de monture invoquée.").formatted(had ? Formatting.GREEN
						: Formatting.YELLOW), true);
				MontureManager.sendJournal(player, false);
			}
			default -> {
			}
		}
	}

	/** Les réglages des montures en vigueur. */
	static fr.medievalships.core.monture.MontureSettings settings() {
		return ConfigManager.server().montures;
	}
}
