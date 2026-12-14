package fr.medievalships.monture;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import com.mojang.brigadier.CommandDispatcher;
import com.mojang.brigadier.arguments.DoubleArgumentType;
import com.mojang.brigadier.arguments.StringArgumentType;
import com.mojang.brigadier.context.CommandContext;
import com.mojang.brigadier.exceptions.CommandSyntaxException;

import net.fabricmc.fabric.api.command.v2.CommandRegistrationCallback;
import net.fabricmc.fabric.api.event.Event;
import net.fabricmc.fabric.api.event.EventFactory;
import net.fabricmc.fabric.api.event.player.AttackEntityCallback;
import net.fabricmc.fabric.api.networking.v1.PayloadTypeRegistry;
import net.fabricmc.fabric.api.networking.v1.PlayerLookup;
import net.fabricmc.fabric.api.networking.v1.ServerPlayConnectionEvents;
import net.fabricmc.fabric.api.networking.v1.ServerPlayNetworking;

import net.minecraft.component.DataComponentTypes;
import net.minecraft.component.type.LodestoneTrackerComponent;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.registry.RegistryKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.command.CommandManager;
import net.minecraft.server.command.ServerCommandSource;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Formatting;
import net.minecraft.util.Hand;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.GlobalPos;
import net.minecraft.world.World;
import net.minecraft.world.WorldProperties;

import fr.medievalships.MedievalShips;
import fr.medievalships.api.MontureApi;
import fr.medievalships.caravan.CaravanManager;
import fr.medievalships.caravan.CaravanWhistle;
import fr.medievalships.core.caravan.CaravanCall;
import fr.medievalships.core.caravan.CaravanFollow;
import fr.medievalships.core.caravan.CaravanRouteAssist;
import fr.medievalships.core.caravan.HorseCare;
import fr.medievalships.core.monture.MontureCompagnon;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureLiens;
import fr.medievalships.core.monture.MontureNourriture;
import fr.medievalships.core.monture.MontureSettings;
import fr.medievalships.core.monture.MontureSignal;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.network.MontureAdieuPayload;
import fr.medievalships.network.MontureLiensPayload;
import fr.medievalships.network.MonturePetPayload;

/**
 * 1.51.0 (équipe Z) : le principe « Zelda » des montures, ce qui ne tient pas à une seule monture : le sifflet (la touche
 * des caravanes, {@link CaravanWhistle#mounts}), la caresse (la touche « Flatter le cheval »), la mémoire d'une monture
 * renvoyée par un changement de dimension (un coup de sifflet la fait reparaître), la destination et sa boussole, les
 * commandes {@code /monture destination} et {@code /monture nom}, les messages au joueur, le journal des liens envoyé au
 * client, la voix d'adieu d'une monture renvoyée, et les événements de l'API ; 1.54.8 (R13) : le coup d'un joueur qui l'effraie,
 * la fuite et le retour annoncés à son maître.
 */
public final class MontureVies {
	// ------------------------------------------------------------------ l'API

	/** Un coup de sifflet entendu par une monture (ou qui en fait reparaître une) : sa réponse ({@code vient}, {@code deja_la}...). */
	public interface Whistled {
		void onWhistled(ServerPlayerEntity owner, @Nullable MontureEntity mount, String reponse);
	}

	/** Un élan donné ({@code refused} : refusé, plus de cran). */
	public interface Spurred {
		void onSpurred(MontureEntity mount, ServerPlayerEntity driver, boolean refused);
	}

	/** Un soin : {@code caresse}, {@code calme}, {@code repas}, {@code nom} ; les cœurs gagnés. */
	public interface Cared {
		void onCared(MontureEntity mount, ServerPlayerEntity player, String soin, int heartsGained);
	}

	/** Une frayeur : {@code monstre}, {@code feu}, {@code eclair}, {@code explosion}, {@code coup} (1.54.8), et où. */
	public interface Spooked {
		void onSpooked(MontureEntity mount, String cause, double x, double y, double z);
	}

	/**
	 * Une arrivée : {@code destination} (menée par la monture), {@code appel} (accourue au sifflet) ou {@code retour} (1.54.8 :
	 * revenue près de son maître après une fuite).
	 */
	public interface Arrived {
		void onArrived(MontureEntity mount, ServerPlayerEntity player, String quoi);
	}

	/** Un cœur de lien gagné : les cœurs, et pourquoi ({@code route}, {@code caresse}, {@code repas}). */
	public interface HeartGained {
		void onHeart(MontureEntity mount, UUID owner, int coeurs, String raison);
	}

	public static final Event<Whistled> WHISTLED = EventFactory.createArrayBacked(Whistled.class, ls -> (owner, mount, reponse) -> {
		for (Whistled l : ls) {
			l.onWhistled(owner, mount, reponse);
		}
	});
	public static final Event<Spurred> SPURRED = EventFactory.createArrayBacked(Spurred.class, ls -> (mount, driver, refused) -> {
		for (Spurred l : ls) {
			l.onSpurred(mount, driver, refused);
		}
	});
	public static final Event<Cared> CARED = EventFactory.createArrayBacked(Cared.class, ls -> (mount, player, soin, hearts) -> {
		for (Cared l : ls) {
			l.onCared(mount, player, soin, hearts);
		}
	});
	public static final Event<Spooked> SPOOKED = EventFactory.createArrayBacked(Spooked.class, ls -> (mount, cause, x, y, z) -> {
		for (Spooked l : ls) {
			l.onSpooked(mount, cause, x, y, z);
		}
	});
	public static final Event<Arrived> ARRIVED = EventFactory.createArrayBacked(Arrived.class, ls -> (mount, player, quoi) -> {
		for (Arrived l : ls) {
			l.onArrived(mount, player, quoi);
		}
	});
	public static final Event<HeartGained> HEART_GAINED = EventFactory.createArrayBacked(HeartGained.class, ls -> (mount, owner, coeurs, raison) -> {
		for (HeartGained l : ls) {
			l.onHeart(mount, owner, coeurs, raison);
		}
	});

	/** Le test en jeu : sifflets entendus, appels, reparitions, suivis, élans, refus, caresses, calmes, repas, noms, frayeurs, arrivées, chemins barrés, cœurs, destinations. */
	public static int whistles, calls, rejoins, follows, spurs, refusals, pets, calms, meals, names, frights, arrivals, callArrivals, blockedWays, hearts,
			destinationsSet;
	/** 1.54.8 (R13) : fuites, retours près du maître après une fuite (le test en jeu). */
	public static int flights, returns;
	/** La dernière réponse au sifflet (le test en jeu). */
	public static String lastWhistle = "";

	/** Le premier coup de sifflet de chaque joueur (deux en 1,5 s : « suis-moi »). */
	private static final Map<UUID, Integer> FIRST = new HashMap<>();
	/** La monture de chaque joueur renvoyée par un changement de dimension (un coup de sifflet la fait reparaître). */
	private static final Map<UUID, String> AWAY = new HashMap<>();
	/** Le dernier compas dont la destination a été prise (une fois par compas). */
	private static final Map<UUID, String> LAST_COMPASS = new HashMap<>();

	public enum Source {
		COMMANDE, MAISON, MAGNETITE, RECUPERATION, API
	}

	private MontureVies() {
	}

	/** Appelé une fois par {@link Montures#onInitialize}. */
	public static void register() {
		PayloadTypeRegistry.playC2S().register(MonturePetPayload.ID, MonturePetPayload.CODEC);
		PayloadTypeRegistry.playS2C().register(MontureLiensPayload.ID, MontureLiensPayload.CODEC);
		PayloadTypeRegistry.playS2C().register(MontureAdieuPayload.ID, MontureAdieuPayload.CODEC);
		ServerPlayNetworking.registerGlobalReceiver(MonturePetPayload.ID, (payload, context) -> pet(context.player()));
		CaravanWhistle.mounts = new CaravanWhistle.MountAnswer() {
			@Override
			public CaravanCall.Outcome first(ServerPlayerEntity player, int now) {
				return firstWhistle(player, now);
			}

			@Override
			public CaravanCall.Outcome second(ServerPlayerEntity player, int now) {
				return secondWhistle(player, now);
			}
		};
		MontureApi.DISMISSED.register(MontureVies::dismissed);
		MontureApi.SUMMONED.register((mount, owner) -> AWAY.remove(owner.getUuid()));
		ServerPlayConnectionEvents.JOIN.register((handler, sender, server) -> server.execute(() -> sendLiens(handler.player)));
		ServerPlayConnectionEvents.DISCONNECT.register((handler, server) -> {
			UUID u = handler.player.getUuid();
			FIRST.remove(u);
			AWAY.remove(u);
			LAST_COMPASS.remove(u);
		});
		CommandRegistrationCallback.EVENT.register((dispatcher, registryAccess, environment) -> commands(dispatcher));
		// 1.54.8 (R13) : un joueur qui la frappe (jamais de dégât : elle n'est pas attaquable) l'effraie ; pas son cavalier
		AttackEntityCallback.EVENT.register((player, world, hand, entity, hit) -> {
			if (entity instanceof MontureEntity mt && world instanceof ServerWorld sw && player.getVehicle() != mt && !player.isSpectator()) {
				mt.vie().coup(sw, player.getX(), player.getY(), player.getZ());
			}
			return ActionResult.PASS;
		});
	}

	private static MontureSettings settings() {
		return ConfigManager.server().montures;
	}

	// ------------------------------------------------------------------ les mots

	/** Le nom de la monture pour un message, en tête de phrase : le nom donné, sinon « Votre cheval mécanique ». */
	public static String label(MontureEntity mount) {
		String n = mount.vie().nom();
		if (!n.isEmpty()) {
			return n;
		}
		String id = mount.ficheId();
		String name = id.startsWith("_") ? "" : Montures.name(id); // les montures d'essai : « Votre monture »
		return "Votre " + (name.isEmpty() ? "monture" : name.substring(0, 1).toLowerCase(Locale.ROOT) + name.substring(1));
	}

	private static void say(ServerPlayerEntity p, String key, String fallback, Formatting color, Object... args) {
		p.sendMessage(Text.translatableWithFallback(key, fallback, args).formatted(color), true);
	}

	private static void safely(Runnable r, String what) {
		try {
			r.run();
		} catch (RuntimeException e) {
			MedievalShips.LOGGER.error("Un écouteur de MontureVies.{} a échoué", what, e);
		}
	}

	// ------------------------------------------------------------------ le sifflet

	/** Un coup de sifflet (déjà entendu de tous) : la monture active répond ; null : la caravane comme avant. */
	@Nullable
	static CaravanCall.Outcome firstWhistle(ServerPlayerEntity p, int now) {
		MontureSettings ms = settings();
		ServerWorld world = p.getEntityWorld();
		MontureEntity mt = MontureManager.active(p.getUuid());
		if (mt == null) {
			// renvoyée par un changement de dimension : un coup de sifflet la fait reparaître ici
			String id = AWAY.get(p.getUuid());
			if (id == null || CaravanManager.active(p.getUuid()) != null || !ms.actives || !ms.sifflet || !ms.siffletRejoindre) {
				return null;
			}
			AWAY.remove(p.getUuid());
			whistles++;
			if (p.hasVehicle()) {
				say(p, "medievalships.monture.appel.descendre", "Descendez d'abord pour appeler votre monture.", Formatting.YELLOW);
				return CaravanCall.Outcome.ABOARD;
			}
			MontureManager.Result r = MontureManager.summonInFront(p, id, true);
			if (r.mount() == null) {
				AWAY.put(p.getUuid(), id);
				if (!r.message().isEmpty()) {
					p.sendMessage(Text.literal(r.message()).formatted(Formatting.RED), true);
				}
				return CaravanCall.Outcome.TOO_FAR;
			}
			r.mount().vie().c.signal(MontureSignal.REJOINT, Double.NaN, world.getTime());
			rejoins++;
			tellRejoined(r.mount(), p);
			whistled(p, r.mount(), "reparait");
			return CaravanCall.Outcome.COMING;
		}
		whistles++;
		if (!ms.sifflet) {
			whistled(p, mt, "desactive");
			return CaravanCall.Outcome.DISABLED;
		}
		FIRST.put(p.getUuid(), now);
		MontureVie vie = mt.vie();
		if (vie.suit()) {
			vie.stopFollow(p);
			say(p, "medievalships.monture.suis_moi.arret", "%s s'arrête et vous attend.", Formatting.GREEN, label(mt));
			whistled(p, mt, "arret");
			return CaravanCall.Outcome.STOPPED;
		}
		boolean sameWorld = mt.getEntityWorld() == world;
		double d = sameWorld ? vie.distanceTo(p) : Double.NaN;
		boolean aboard = mt.driver() != null || p.getVehicle() == mt;
		double range = MontureLiens.portee(ms.siffletPortee, ms.lien ? vie.coeurs() : 0);
		MontureCompagnon.Rejoindre r = MontureCompagnon.siffle(true, true, sameWorld, aboard, d, range, ms.siffletRejoindre);
		CaravanCall.Outcome o;
		switch (r) {
			case VIENT -> {
				vie.startCall(p, world.getTime());
				calls++;
				say(p, "medievalships.monture.appel.arrive", "%s arrive.", Formatting.GREEN, label(mt));
				o = CaravanCall.Outcome.COMING;
			}
			case DEJA_LA -> {
				MontureVie v = vie;
				v.c.apaiser(); // 1.54.8 (R13) : le sifflet calme une monture qui fuit
				if (mt.motion() != null) {
					v.c.signal(MontureSignal.APPEL, v.look(mt.motion(), p.getX(), p.getZ()), world.getTime());
				}
				say(p, "medievalships.monture.appel.deja_la", "%s est déjà là.", Formatting.GREEN, label(mt));
				o = CaravanCall.Outcome.ALREADY_HERE;
			}
			case REPARAIT -> {
				if (sameWorld && mt.motion() != null && vie.rejoin(world, mt.motion(), p)) {
					tellRejoined(mt, p);
					o = CaravanCall.Outcome.COMING;
				} else {
					say(p, "medievalships.monture.appel.trop_loin", "%s est trop loin pour vous entendre.", Formatting.YELLOW, label(mt));
					o = CaravanCall.Outcome.TOO_FAR;
				}
			}
			case A_BORD -> {
				if (p.getVehicle() == mt) {
					say(p, "medievalships.monture.appel.a_bord", "Vous êtes déjà sur votre monture.", Formatting.YELLOW);
				} else {
					say(p, "medievalships.monture.appel.occupee", "Quelqu'un conduit votre monture.", Formatting.YELLOW);
				}
				o = CaravanCall.Outcome.ABOARD;
			}
			default -> {
				say(p, "medievalships.monture.appel.trop_loin", "%s est trop loin pour vous entendre.", Formatting.YELLOW, label(mt));
				o = CaravanCall.Outcome.TOO_FAR;
			}
		}
		whistled(p, mt, r.name().toLowerCase(Locale.ROOT));
		return o;
	}

	/** Un coup avant les trois secondes : le second de deux (1,5 s), sa monture le suit ; null : ignoré (ou la caravane). */
	@Nullable
	static CaravanCall.Outcome secondWhistle(ServerPlayerEntity p, int now) {
		MontureEntity mt = MontureManager.active(p.getUuid());
		if (mt == null) {
			return null;
		}
		Integer first = FIRST.remove(p.getUuid());
		MontureSettings ms = settings();
		if (first == null || !CaravanFollow.isDouble(first, now) || !ms.suisMoi) {
			return null;
		}
		CaravanWhistle.heard(p, now);
		whistles++;
		MontureVie vie = mt.vie();
		ServerWorld world = p.getEntityWorld();
		boolean sameWorld = mt.getEntityWorld() == world;
		double range = MontureLiens.portee(ms.siffletPortee, ms.lien ? vie.coeurs() : 0);
		CaravanCall.Outcome o;
		if (!sameWorld || !(vie.distanceTo(p) <= range)) {
			say(p, "medievalships.monture.appel.trop_loin", "%s est trop loin pour vous entendre.", Formatting.YELLOW, label(mt));
			o = CaravanCall.Outcome.TOO_FAR;
		} else if (mt.driver() != null || p.hasVehicle()) {
			say(p, "medievalships.monture.suis_moi.a_bord", "Descendez d'abord : à pied, votre monture vous suit.", Formatting.YELLOW);
			o = CaravanCall.Outcome.ABOARD;
		} else {
			vie.startFollow(p, world.getTime());
			follows++;
			say(p, "medievalships.monture.suis_moi.debut", "%s vous suit.", Formatting.GREEN, label(mt));
			o = CaravanCall.Outcome.FOLLOWING;
		}
		whistled(p, mt, o == CaravanCall.Outcome.FOLLOWING ? "suit" : o == CaravanCall.Outcome.ABOARD ? "a_bord" : "trop_loin");
		return o;
	}

	private static void whistled(ServerPlayerEntity p, @Nullable MontureEntity mt, String reponse) {
		lastWhistle = reponse;
		safely(() -> WHISTLED.invoker().onWhistled(p, mt, reponse), "WHISTLED");
	}

	/** Le sifflet sans message (l'API) : sa monture accourt si elle peut ; vrai si elle part. */
	public static boolean call(ServerPlayerEntity p) {
		MontureEntity mt = MontureManager.active(p.getUuid());
		if (mt == null || mt.getEntityWorld() != p.getEntityWorld() || mt.driver() != null || p.getVehicle() == mt || !settings().sifflet) {
			return false;
		}
		mt.vie().startCall(p, p.getEntityWorld().getTime());
		calls++;
		return true;
	}

	/** Le « suis-moi » sans message (l'API) ; vrai si elle le suit. */
	public static boolean follow(ServerPlayerEntity p) {
		MontureEntity mt = MontureManager.active(p.getUuid());
		if (mt == null || mt.getEntityWorld() != p.getEntityWorld() || mt.driver() != null || p.hasVehicle() || !settings().suisMoi) {
			return false;
		}
		mt.vie().startFollow(p, p.getEntityWorld().getTime());
		follows++;
		return true;
	}

	static void tellRejoined(MontureEntity mt, ServerPlayerEntity p) {
		say(p, "medievalships.monture.appel.rejoint", "%s vous rejoint.", Formatting.GREEN, label(mt));
	}

	static void callArrived(MontureEntity mt, ServerPlayerEntity p) {
		callArrivals++;
		say(p, "medievalships.monture.appel.la", "%s est là.", Formatting.GREEN, label(mt));
		safely(() -> ARRIVED.invoker().onArrived(mt, p, "appel"), "ARRIVED");
	}

	/**
	 * 1.54.8 (R13) : un animal effrayé s'enfuit ; son maître l'apprend s'il est assez près pour le voir (la portée du sifflet,
	 * plus la marge où un appel se perd).
	 */
	static void fled(ServerWorld world, MontureEntity mt, String cause, double range) {
		flights++;
		UUID o = mt.owner();
		ServerPlayerEntity p = o == null ? null : world.getServer().getPlayerManager().getPlayer(o);
		if (p != null && p.getEntityWorld() == world && Math.hypot(p.getX() - mt.getX(), p.getZ() - mt.getZ()) <= range + CaravanCall.LOST_MARGIN) {
			say(p, "medievalships.monture.fuite.debut", "%s prend peur et s'enfuit.", Formatting.YELLOW, label(mt));
		}
	}

	/** 1.54.8 (R13) : calmée, elle est revenue près de son maître. */
	static void returned(MontureEntity mt, ServerPlayerEntity p) {
		returns++;
		say(p, "medievalships.monture.fuite.retour", "%s n'a plus peur et revient près de vous.", Formatting.GREEN, label(mt));
		safely(() -> ARRIVED.invoker().onArrived(mt, p, "retour"), "ARRIVED");
	}

	static void callBlocked(MontureEntity mt, ServerPlayerEntity p, boolean lost) {
		if (lost) {
			say(p, "medievalships.monture.appel.perdue", "%s ne vous entend plus : vous êtes trop loin.", Formatting.YELLOW, label(mt));
		} else {
			say(p, "medievalships.monture.appel.bloquee", "%s ne trouve pas de chemin jusqu'à vous.", Formatting.RED, label(mt));
		}
	}

	static void followLost(MontureEntity mt, ServerPlayerEntity p, boolean lost) {
		if (lost) {
			say(p, "medievalships.monture.suis_moi.trop_loin", "%s ne vous suit plus : vous êtes trop loin.", Formatting.YELLOW, label(mt));
		} else {
			say(p, "medievalships.monture.appel.bloquee", "%s ne trouve pas de chemin jusqu'à vous.", Formatting.RED, label(mt));
		}
	}

	/** Une monture partie : les clients qui la voient entendent son adieu ; renvoyée par un changement de dimension, gardée en mémoire. */
	private static void dismissed(MontureEntity mt, @Nullable UUID owner, String reason) {
		if (owner != null && "dimension".equals(reason)) {
			AWAY.put(owner, mt.ficheId());
		}
		if (!(mt.getEntityWorld() instanceof ServerWorld) || "orpheline".equals(reason) || "arret".equals(reason)) {
			return;
		}
		MontureAdieuPayload adieu = new MontureAdieuPayload(mt.ficheId(), mt.getX(), mt.getY(), mt.getZ());
		for (ServerPlayerEntity p : PlayerLookup.tracking(mt)) {
			if (ServerPlayNetworking.canSend(p, MontureAdieuPayload.ID)) {
				ServerPlayNetworking.send(p, adieu);
			}
		}
	}

	/** La monture que ce joueur retrouvera d'un coup de sifflet (renvoyée par un changement de dimension), ou null (le test en jeu). */
	@Nullable
	public static String away(UUID player) {
		return AWAY.get(player);
	}

	/** Oublie le premier coup de sifflet d'un joueur (le test en jeu, pour siffler de nouveau aussitôt). */
	public static void forgetWhistle(UUID player) {
		FIRST.remove(player);
		CaravanWhistle.forgetCooldown(player);
	}

	// ------------------------------------------------------------------ la caresse

	/** Le conducteur flatte sa monture (la touche, ou l'API) ; faux quand rien ne s'est passé. */
	public static boolean pet(ServerPlayerEntity p) {
		if (p == null || !p.isAlive() || p.isRemoved() || p.isSpectator() || !(p.getVehicle() instanceof MontureEntity mt) || !mt.isDriver(p)) {
			return false;
		}
		return caresser(p.getEntityWorld(), mt, p);
	}

	/** Une caresse (en la conduisant, ou Maj + clic droit à pied, main vide) ; jamais une monture autonome. */
	static boolean caresser(ServerWorld world, MontureEntity mt, ServerPlayerEntity p) {
		if (!MontureNourriture.seLie(mt.fiche())) {
			return false; // une machine (vapeur, moteur, vent) ne se flatte pas
		}
		int before = mt.vie().heartsGained;
		MontureCompagnon.Caresse r = mt.vie().caresser(world, p);
		if (r == MontureCompagnon.Caresse.TROP_TOT) {
			return false;
		}
		pets++;
		if (r == MontureCompagnon.Caresse.CALME) {
			calms++;
			say(p, "medievalships.monture.soin.calme", "%s se calme.", Formatting.GREEN, label(mt));
		}
		int gained = mt.vie().heartsGained - before;
		safely(() -> CARED.invoker().onCared(mt, p, r == MontureCompagnon.Caresse.CALME ? "calme" : "caresse", gained), "CARED");
		return true;
	}

	static void cared(MontureEntity mt, ServerPlayerEntity p, String soin, int gained) {
		safely(() -> CARED.invoker().onCared(mt, p, soin, gained), "CARED");
	}

	// ------------------------------------------------------------------ le lien, le nom

	static void heart(ServerWorld world, MontureEntity mt, UUID owner, int coeurs, String reason) {
		hearts++;
		ServerPlayerEntity p = world.getServer().getPlayerManager().getPlayer(owner);
		if (p != null) {
			p.sendMessage(Text.translatableWithFallback("medievalships.monture.lien.coeur", "%s vous fait davantage confiance : %s cœur(s) sur 5.", label(mt),
					coeurs).formatted(Formatting.LIGHT_PURPLE), false);
			sendLiens(p);
		}
		safely(() -> HEART_GAINED.invoker().onHeart(mt, owner, coeurs, reason), "HEART_GAINED");
	}

	/** Le nom donné par son propriétaire (une étiquette, {@code /monture nom}) ; "" l'efface. */
	static void rename(ServerWorld world, ServerPlayerEntity p, MontureEntity mt, String raw) {
		String n = MontureData.get(world.getServer()).name(p.getUuid(), mt.ficheId(), raw);
		MontureFiche f = mt.fiche();
		if (f != null) {
			mt.vie().refreshLien(world, settings(), f);
		}
		names++;
		if (n.isEmpty()) {
			say(p, "medievalships.monture.nom.efface", "Votre monture n'a plus de nom.", Formatting.GREEN);
		} else {
			mt.vie().c.signal(MontureSignal.NOMME, Double.NaN, world.getTime());
			say(p, "medievalships.monture.nom.nomme", "Votre monture s'appelle désormais %s.", Formatting.GREEN, n);
		}
		sendLiens(p);
		safely(() -> CARED.invoker().onCared(mt, p, "nom", 0), "CARED");
	}

	/** Le lien du joueur avec ses montures, pour son journal (les cœurs, les noms). */
	public static void sendLiens(ServerPlayerEntity p) {
		if (p == null || !ServerPlayNetworking.canSend(p, MontureLiensPayload.ID)) {
			return;
		}
		MontureData data = MontureData.get(p.getEntityWorld().getServer());
		double[] th = settings().lienCoeurs;
		List<String> out = new ArrayList<>();
		for (String id : data.liens(p.getUuid())) {
			MontureLiens.Lien l = data.lien(p.getUuid(), id);
			if (l == null) {
				continue;
			}
			out.add(id + MontureLiensPayload.SEP + String.format(Locale.ROOT, "%.2f", l.bond.level(th)) + MontureLiensPayload.SEP + l.nom());
		}
		ServerPlayNetworking.send(p, new MontureLiensPayload(out));
	}

	// ------------------------------------------------------------------ l'élan, la peur

	static void spurred(MontureEntity mt, ServerPlayerEntity driver, boolean refused) {
		if (refused) {
			refusals++;
		} else {
			spurs++;
		}
		safely(() -> SPURRED.invoker().onSpurred(mt, driver, refused), "SPURRED");
	}

	static void spooked(MontureEntity mt, String cause, double x, double y, double z) {
		frights++;
		safely(() -> SPOOKED.invoker().onSpooked(mt, cause, x, y, z), "SPOOKED");
	}

	// ------------------------------------------------------------------ la destination

	static void arrived(ServerWorld world, MontureEntity mt, ServerPlayerEntity driver) {
		UUID o = mt.owner();
		if (o != null) {
			MontureData.get(world.getServer()).clearDestination(o);
		}
		arrivals++;
		say(driver, "medievalships.monture.destination.arrivee", "Vous êtes arrivé à destination.", Formatting.GREEN);
		safely(() -> ARRIVED.invoker().onArrived(mt, driver, "destination"), "ARRIVED");
	}

	static void wayBlocked(MontureEntity mt, ServerPlayerEntity driver) {
		blockedWays++;
		say(driver, "medievalships.monture.destination.barre", "Le chemin est barré : à vous de mener.", Formatting.YELLOW);
	}

	/** Donne une destination à la monture d'un joueur, et le lui dit. */
	public static void setDestination(MinecraftServer server, ServerPlayerEntity p, RegistryKey<World> world, double x, double z, Source source) {
		double start = Double.NaN;
		MontureEntity mt = MontureManager.active(p.getUuid());
		if (mt != null && mt.getEntityWorld().getRegistryKey().equals(world) && mt.motion() != null) {
			double[] n = mt.vie().nose(mt.motion());
			start = Math.hypot(x - n[0], z - n[1]);
			mt.vie().c.route.reset();
		} else if (p.getEntityWorld().getRegistryKey().equals(world)) {
			start = Math.hypot(x - p.getX(), z - p.getZ());
		}
		MontureData.get(server).setDestination(p.getUuid(), world.getValue().toString(), x, z, start);
		destinationsSet++;
		String where = Math.round(x) + ", " + Math.round(z);
		String far = Double.isFinite(start) ? CaravanRouteAssist.formatDistance(start) : "?";
		Text t = switch (source) {
			case MAISON -> Text.translatableWithFallback("medievalships.monture.destination.maison",
					"Destination de votre monture : la maison (x, z : %s), à %s. Elle connaît le chemin.", where, far);
			case MAGNETITE -> Text.translatableWithFallback("medievalships.monture.destination.magnetite",
					"Le compas indique la magnétite (x, z : %s), à %s : votre monture connaît le chemin.", where, far);
			case RECUPERATION -> Text.translatableWithFallback("medievalships.monture.destination.recuperation",
					"Le compas de récupération indique le lieu de votre dernière mort (x, z : %s), à %s.", where, far);
			default -> Text.translatableWithFallback("medievalships.monture.destination.donnee",
					"Destination de votre monture : x, z : %s, à %s. Elle connaît le chemin.", where, far);
		};
		p.sendMessage(t.copy().formatted(Formatting.GREEN), false);
	}

	private static void otherWorld(ServerPlayerEntity p) {
		p.sendMessage(Text.translatableWithFallback("medievalships.monture.destination.autre_dimension",
				"Cette destination est dans une autre dimension : votre monture ne connaît pas ce chemin-là.").formatted(Formatting.YELLOW), false);
	}

	/** Le compas dans la main du conducteur : son lieu devient la destination (une fois par compas). */
	static void compass(ServerWorld world, ServerPlayerEntity sp) {
		if (!settings().destination) {
			return;
		}
		for (Hand hand : Hand.values()) {
			ItemStack st = sp.getStackInHand(hand);
			Source source;
			GlobalPos target = null;
			if (st.isOf(Items.COMPASS)) {
				LodestoneTrackerComponent t = st.get(DataComponentTypes.LODESTONE_TRACKER);
				if (t == null || t.target().isEmpty()) {
					continue;
				}
				source = Source.MAGNETITE;
				target = t.target().get();
			} else if (st.isOf(Items.RECOVERY_COMPASS)) {
				source = Source.RECUPERATION;
				target = sp.getLastDeathPos().orElse(null);
			} else {
				continue;
			}
			String key = source + ":" + (target == null ? "-" : target.dimension().getValue() + "@" + target.pos().asLong());
			if (key.equals(LAST_COMPASS.get(sp.getUuid()))) {
				return;
			}
			LAST_COMPASS.put(sp.getUuid(), key);
			if (target == null) {
				sp.sendMessage(Text.translatableWithFallback("medievalships.monture.destination.recuperation_vide",
						"Le compas de récupération n'indique rien : vous n'avez pas de dernier lieu de mort.").formatted(Formatting.YELLOW), false);
				return;
			}
			if (!target.dimension().equals(world.getRegistryKey())) {
				otherWorld(sp);
				return;
			}
			BlockPos p = target.pos();
			setDestination(world.getServer(), sp, world.getRegistryKey(), p.getX() + 0.5, p.getZ() + 0.5, source);
			return;
		}
	}

	/** Oublie le dernier compas d'un joueur (le test en jeu). */
	public static void forgetCompass(UUID player) {
		LAST_COMPASS.remove(player);
	}

	// ------------------------------------------------------------------ les commandes

	/** {@code /monture destination [<x> <z> | maison | effacer]} et {@code /monture nom <nom>} (ajoutées à {@code /monture}). */
	static void commands(CommandDispatcher<ServerCommandSource> dispatcher) {
		dispatcher.register(CommandManager.literal("monture")
				.then(CommandManager.literal("destination")
						.executes(MontureVies::showDestination)
						.then(CommandManager.literal("maison").executes(MontureVies::home))
						.then(CommandManager.literal("effacer").executes(MontureVies::clearDestination))
						.then(CommandManager.argument("x", DoubleArgumentType.doubleArg(-3.0E7, 3.0E7))
								.then(CommandManager.argument("z", DoubleArgumentType.doubleArg(-3.0E7, 3.0E7))
										.executes(ctx -> {
											ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
											LAST_COMPASS.remove(p.getUuid());
											setDestination(ctx.getSource().getServer(), p, p.getEntityWorld().getRegistryKey(), DoubleArgumentType.getDouble(ctx, "x"),
													DoubleArgumentType.getDouble(ctx, "z"), Source.COMMANDE);
											return 1;
										}))))
				.then(CommandManager.literal("nom")
						.executes(ctx -> nameCommand(ctx, ""))
						.then(CommandManager.argument("nom", StringArgumentType.greedyString())
								.executes(ctx -> nameCommand(ctx, StringArgumentType.getString(ctx, "nom"))))));
	}

	private static int showDestination(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
		MontureData.Destination d = MontureData.get(ctx.getSource().getServer()).destination(p.getUuid());
		if (d == null) {
			ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.monture.destination.aucune",
					"Votre monture n'a pas de destination : /monture destination <x> <z>, /monture destination maison, ou un compas en main en la conduisant."),
					false);
			return 0;
		}
		boolean here = d.dimension().equals(p.getEntityWorld().getRegistryKey().getValue().toString());
		String where = Math.round(d.x()) + ", " + Math.round(d.z());
		String far = here ? CaravanRouteAssist.formatDistance(Math.hypot(d.x() - p.getX(), d.z() - p.getZ())) : "?";
		ctx.getSource().sendFeedback(() -> here
				? Text.translatableWithFallback("medievalships.monture.destination.actuelle", "Destination de votre monture : x, z : %s, à %s.", where, far)
				: Text.translatableWithFallback("medievalships.monture.destination.actuelle_ailleurs",
						"Destination de votre monture : x, z : %s, dans une autre dimension (%s).", where, d.dimension()), false);
		return 1;
	}

	private static int home(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
		MinecraftServer server = ctx.getSource().getServer();
		ServerPlayerEntity.Respawn r = p.getRespawn();
		WorldProperties.SpawnPoint spawn = r != null ? r.respawnData() : server.getSpawnPoint();
		if (spawn == null || !spawn.getDimension().equals(p.getEntityWorld().getRegistryKey())) {
			otherWorld(p);
			return 0;
		}
		LAST_COMPASS.remove(p.getUuid());
		BlockPos pos = spawn.getPos();
		setDestination(server, p, spawn.getDimension(), pos.getX() + 0.5, pos.getZ() + 0.5, Source.MAISON);
		return 1;
	}

	private static int clearDestination(CommandContext<ServerCommandSource> ctx) throws CommandSyntaxException {
		ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
		LAST_COMPASS.remove(p.getUuid());
		boolean had = MontureData.get(ctx.getSource().getServer()).clearDestination(p.getUuid());
		ctx.getSource().sendFeedback(() -> had
				? Text.translatableWithFallback("medievalships.monture.destination.effacee", "Destination effacée.").formatted(Formatting.GREEN)
				: Text.translatableWithFallback("medievalships.monture.destination.aucune_effacer", "Votre monture n'avait pas de destination."), false);
		return had ? 1 : 0;
	}

	/** {@code /monture nom <nom>} : le nom de la monture invoquée ({@code -}, {@code aucun} ou {@code effacer} l'efface). */
	private static int nameCommand(CommandContext<ServerCommandSource> ctx, String raw) throws CommandSyntaxException {
		ServerPlayerEntity p = ctx.getSource().getPlayerOrThrow();
		MontureEntity mt = MontureManager.active(p.getUuid());
		if (mt == null) {
			ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.monture.nom.aucune",
					"Invoquez d'abord la monture à nommer : /monture nom <nom>.").formatted(Formatting.YELLOW), false);
			return 0;
		}
		String r = raw == null ? "" : raw.trim();
		String low = r.toLowerCase(Locale.ROOT);
		if (low.equals("-") || low.equals("aucun") || low.equals("effacer")) {
			r = "";
		}
		if (r.isEmpty() && mt.vie().nom().isEmpty()) {
			ctx.getSource().sendFeedback(() -> Text.translatableWithFallback("medievalships.monture.nom.vide",
					"Votre monture n'a pas de nom : /monture nom <nom>, ou une étiquette nommée."), false);
			return 0;
		}
		if (!r.isEmpty() && HorseCare.cleanName(r).isEmpty()) {
			return 0;
		}
		rename(p.getEntityWorld(), p, mt, r);
		return 1;
	}

	/** Le régime d'une monture lisible (le journal, le test en jeu). */
	public static String regime(MontureFiche f) {
		MontureFiches.Entry ae = f == null ? null : MontureFiches.animal(f);
		return MontureNourriture.regime(f, ae == null ? null : ae.fiche()).name().toLowerCase(Locale.ROOT);
	}
}
