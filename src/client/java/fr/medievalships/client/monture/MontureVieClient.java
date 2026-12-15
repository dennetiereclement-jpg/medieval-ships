package fr.medievalships.client.monture;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.HashSet;
import java.util.Iterator;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import java.util.function.Consumer;

import org.jetbrains.annotations.Nullable;

import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayConnectionEvents;
import net.fabricmc.fabric.api.client.networking.v1.ClientPlayNetworking;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;

import net.minecraft.client.MinecraftClient;
import net.minecraft.client.world.ClientWorld;
import net.minecraft.particle.ParticleEffect;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.tag.FluidTags;
import net.minecraft.sound.SoundCategory;
import net.minecraft.sound.SoundEvent;
import net.minecraft.util.Identifier;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Vec3d;

import fr.medievalships.MedievalShips;
import fr.medievalships.client.caravan.CaravanBondClient;
import fr.medievalships.client.model.MontureGueule;
import fr.medievalships.client.model.MontureRig;
import fr.medievalships.core.caravan.CaravanSlope;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureFumeeVue;
import fr.medievalships.core.monture.MontureMotion;
import fr.medievalships.core.monture.MontureNourriture;
import fr.medievalships.core.monture.MontureSettings;
import fr.medievalships.core.monture.MontureSignal;
import fr.medievalships.core.monture.MontureVoix;
import fr.medievalships.data.ConfigManager;
import fr.medievalships.monture.MontureEntity;
import fr.medievalships.monture.MontureFiches;
import fr.medievalships.network.MontureAdieuPayload;
import fr.medievalships.network.MontureLiensPayload;
import fr.medievalships.network.MonturePetPayload;

/**
 * 1.51.0 (équipe Z) : le principe « Zelda » des montures sur le client. Chaque réaction nouvelle (le signal synchronisé par
 * le serveur, {@link MontureEntity#zCue}) est jouée une fois : sa voix ({@link MontureVoix} : les couches, chacune à son
 * délai, à la tête de l'animal, de la bête de tête ou à la cheminée), la couche mécanique des animaux, et quelques particules
 * (des cœurs, la colère d'un refus, un jet de vapeur à l'élan) ; au repos, de temps en temps, un souffle ou un craquement ;
 * dans un gué, des éclaboussures. Les gestes, eux, sont ceux du rig ({@link MontureRig#poseCues}) : {@link #fill} lui donne
 * l'âge de la réaction, la frayeur, le repos, l'élan, la pente et le gué. Réglages du client : {@code montures.sons},
 * {@code montures.volume}, {@code montures.particules}, {@code montures.vieAuRepos}.
 *
 * <p>Aussi : la touche « Flatter le cheval » pour la monture conduite, le journal des liens reçu, la voix d'adieu d'une
 * monture renvoyée, le HUD ({@link MontureHud}).
 */
public final class MontureVieClient {
	private static final Random RANDOM = new Random();
	private static final Map<String, SoundEvent> SOUNDS = new HashMap<>();
	/** Les couches à jouer plus tard (leur délai), chacune à sa monture. */
	private static final List<Pending> QUEUE = new ArrayList<>();
	/** Le lien du joueur avec ses montures (le journal) : id -> {niveau} et id -> nom. */
	static final Map<String, Float> LEVELS = new HashMap<>();
	static final Map<String, String> NAMES = new HashMap<>();
	/** Le test en jeu : réactions jouées, couches de voix jouées, adieux, journaux des liens reçus, caresses demandées, sons du repos ; la dernière réaction. */
	public static int cuesPlayed, layersPlayed, adieux, liensReceived, petsSent, restSounds, particles;
	/** 1.54.8 (R13) : les ticks où une monture vue par ce client s'enfuyait (le test en jeu). */
	public static int fleeTicks;
	public static String lastCue = "";
	/** Le test en jeu : toutes les réactions jouées depuis le lancement (leurs noms). */
	public static final Set<String> CUES = new HashSet<>();

	private record Pending(MontureEntity mount, String sound, Vec3d local, float volume, float pitch, int[] ticks) {
	}

	/** Ce que le client garde d'une monture ({@link MontureEntity#vieClient}). */
	static final class Vie {
		long seenTime = Long.MIN_VALUE;
		double rest;
		final CaravanSlope slope = new CaravanSlope();
		double lastTravel = Double.NaN;
		double ford;
		int reposIn = 200 + RANDOM.nextInt(400);
		int splashIn;
		/** 1.54.2 : la chaleur du lieu (0..1, lissée ; NaN : pas encore lue), {@link MontureGueule#chaleur}. */
		double chaleur = Double.NaN;
		/** 1.54.8 (R13) : la pose de la fuite (0..1), lissée sur quelques ticks ({@link MontureSignal#fleeing}). */
		double fuite;
	}

	private MontureVieClient() {
	}

	/** Appelé une fois, à la fin de {@link MonturesClientInit#onInitializeClient}. */
	public static void init() {
		Consumer<MontureEntity> before = MontureEntity.clientTicker;
		MontureEntity.clientTicker = m -> {
			if (before != null) {
				before.accept(m);
			}
			tick(m);
		};
		ClientPlayNetworking.registerGlobalReceiver(MontureLiensPayload.ID, (payload, context) -> context.client().execute(() -> liens(payload.entries())));
		ClientPlayNetworking.registerGlobalReceiver(MontureAdieuPayload.ID, (payload, context) -> context.client().execute(() -> adieu(context.client(), payload)));
		ClientTickEvents.END_CLIENT_TICK.register(client -> {
			queueTick(client);
			MontureHud.tick(client);
		});
		HudElementRegistry.attachElementAfter(VanillaHudElements.HOTBAR, MedievalShips.id("monture_vie"), MontureHud::render);
		CaravanBondClient.otherPet = MontureVieClient::pet;
		ClientPlayConnectionEvents.DISCONNECT.register((handler, client) -> clear());
	}

	/** Oublie tout (déconnexion). */
	public static void clear() {
		QUEUE.clear();
		LEVELS.clear();
		NAMES.clear();
	}

	// ------------------------------------------------------------------ la caresse

	/** La touche « Flatter le cheval » sans caravane : le conducteur de sa monture la flatte ; vrai : demandé au serveur. */
	private static boolean pet() {
		MinecraftClient c = MinecraftClient.getInstance();
		if (c.player == null || !(c.player.getVehicle() instanceof MontureEntity m) || !m.isDriver(c.player) || !MontureNourriture.seLie(m.fiche())
				|| c.getNetworkHandler() == null
				|| !ClientPlayNetworking.canSend(MonturePetPayload.ID)) {
			return false;
		}
		ClientPlayNetworking.send(MonturePetPayload.INSTANCE);
		petsSent++;
		return true;
	}

	// ------------------------------------------------------------------ le journal des liens

	private static void liens(List<String> entries) {
		LEVELS.clear();
		NAMES.clear();
		String sep = String.valueOf(MontureLiensPayload.SEP);
		for (String e : entries) {
			String[] p = e.split(sep, -1);
			if (p.length < 2) {
				continue;
			}
			try {
				LEVELS.put(p[0], Float.parseFloat(p[1]));
			} catch (NumberFormatException bad) {
				continue;
			}
			if (p.length > 2 && !p[2].isEmpty()) {
				NAMES.put(p[0], p[2]);
			}
		}
		liensReceived++;
	}

	/** Le niveau du lien avec une monture (0..5 ; 0 : aucun). */
	public static float level(String id) {
		Float f = LEVELS.get(id);
		return f == null ? 0f : f;
	}

	/** Le nom donné à une monture ("" : aucun). */
	public static String name(String id) {
		String n = NAMES.get(id);
		return n == null ? "" : n;
	}

	// ------------------------------------------------------------------ chaque tick d'une monture

	private static Vie state(MontureEntity m) {
		if (m.vieClient instanceof Vie v) {
			return v;
		}
		Vie v = new Vie();
		m.vieClient = v;
		return v;
	}

	private static void tick(MontureEntity m) {
		MontureFiche f = m.fiche();
		if (f == null || !(m.getEntityWorld() instanceof ClientWorld world)) {
			return;
		}
		Vie v = state(m);
		MontureSettings ms = ConfigManager.server().montures;
		long now = world.getTime();
		double speed = m.forwardSpeed();
		v.rest = Math.abs(speed) < 0.005 ? v.rest + 0.05 : 0;
		// 1.54.8 (R13) : elle s'enfuit : la tête haute, prise et quittée en quelques ticks
		boolean fleeing = MontureSignal.fleeing(m.zEtat());
		v.fuite += ((fleeing ? 1 : 0) - v.fuite) * 0.25;
		if (fleeing) {
			fleeTicks++;
		}
		double travel = m.travelled(1f);
		if (!Double.isNaN(v.lastTravel)) {
			v.slope.update(m.getY(), travel - v.lastTravel);
		}
		v.lastTravel = travel;
		if (m.age % 5 == 0) {
			boolean wet = world.getFluidState(BlockPos.ofFloored(m.getX(), m.getY() + 0.1, m.getZ())).isIn(FluidTags.WATER)
					&& !world.getFluidState(BlockPos.ofFloored(m.getX(), m.getY() + 1.2, m.getZ())).isIn(FluidTags.WATER);
			v.ford += ((wet ? 1 : 0) - v.ford) * 0.5;
		}
		// 1.54.2 : la chaleur du lieu (le loup et le smilodon halètent dans le désert), lue toutes les deux secondes
		if (Double.isNaN(v.chaleur) || m.age % 40 == 0) {
			double chaud = MontureGueule.chaleur(world.getBiome(BlockPos.ofFloored(m.getX(), m.getY() + 1, m.getZ())).value().getTemperature());
			v.chaleur = Double.isNaN(v.chaleur) ? chaud : v.chaleur + (chaud - v.chaleur) * 0.25;
		}
		long t = m.zCueTime();
		if (t != v.seenTime) {
			boolean first = v.seenTime == Long.MIN_VALUE;
			v.seenTime = t;
			// seulement une réaction fraîche (pas celle d'avant l'arrivée de la monture sur ce client)
			if (t >= 0 && Math.abs(now - t) <= 20 && (!first || now - t <= 5)) {
				react(world, m, f, ms, MontureSignal.kind(m.zCue()));
			}
		}
		boolean near = near(m, 48);
		// au repos : un souffle, un craquement, de temps en temps
		if (ms.vieAuRepos && ms.sons && ms.volume > 0 && v.rest > 3 && --v.reposIn <= 0) {
			v.reposIn = 300 + RANDOM.nextInt(500);
			if (near) {
				voice(m, f, MontureVoix.Evenement.REPOS, (float) ms.volume);
				restSounds++;
			}
		}
		// l'élan d'une machine à vapeur : la soupape crache
		if (ms.particules && near && MontureSignal.boosting(m.zEtat()) && f.fumee() != null && f.fumee().startsWith("vap") && m.age % 2 == 0) {
			steam(world, m, f, 2);
		}
		// le gué : des éclaboussures sous les pattes ou les roues (1.54.0 : un véhicule à roues ou à patins fait les siennes sous
		// chaque roue et chaque patin, MontureClientFx)
		if (ms.particules && near && v.ford > 0.5 && Math.abs(speed) > 0.03 && !MontureClientFx.ownSplashes(f) && --v.splashIn <= 0) {
			v.splashIn = 3;
			MontureMotion.Params s = m.shape();
			double half = s == null || s.boxes.isEmpty() ? 0.6 : Math.max(0.4, (s.boxes.get(0)[3] - s.boxes.get(0)[0]) / 2);
			for (int i = 0; i < 3; i++) {
				Vec3d w = m.localToWorld(new Vec3d((RANDOM.nextDouble() * 2 - 1) * half, 0.2, (RANDOM.nextDouble() - 0.3) * 1.5), 1f);
				world.addParticleClient(ParticleTypes.SPLASH, w.x, w.y, w.z, 0, 0.15, 0);
				particles++;
			}
		}
	}

	/** Une réaction nouvelle : sa voix et ses particules. */
	private static void react(ClientWorld world, MontureEntity m, MontureFiche f, MontureSettings ms, MontureSignal s) {
		if (s == MontureSignal.AUCUN) {
			return;
		}
		cuesPlayed++;
		lastCue = s.name();
		CUES.add(s.name());
		boolean near = near(m, 48);
		MontureVoix.Evenement e = MontureVoix.Evenement.of(s);
		if (ms.sons && ms.volume > 0 && near) {
			float vol = (float) ms.volume;
			if (e != null) {
				voice(m, f, e, vol);
			}
			if (s == MontureSignal.DESTINATION) {
				enqueue(m, "minecraft:block.amethyst_block.chime", head(m, f), 0.9f * vol, 1.25f, 0);
			}
		}
		if (!ms.particules || !near(m, 32)) {
			return;
		}
		Vec3d h = m.localToWorld(head(m, f), 1f);
		switch (s) {
			case FLATTE, CALME, NOMME, COEUR, SALUT -> burst(world, ParticleTypes.HEART, h, s == MontureSignal.COEUR ? 6 : 3, 0.4);
			case REFUS, BLOQUE -> burst(world, ParticleTypes.ANGRY_VILLAGER, h, 2, 0.3);
			case EPERON -> {
				if (f.fumee() != null && f.fumee().startsWith("vap")) {
					steam(world, m, f, 8);
				} else {
					burst(world, ParticleTypes.CRIT, h, 6, 0.4);
				}
			}
			case PEUR, ECART -> burst(world, ParticleTypes.POOF, m.localToWorld(new Vec3d(0, 0.2, 0), 1f), 4, 0.6);
			case MANGE -> burst(world, ParticleTypes.HAPPY_VILLAGER, h, 4, 0.3);
			default -> {
			}
		}
	}

	/** La voix d'un événement : les couches de la table (ou de la fiche), et la couche mécanique des animaux. */
	private static void voice(MontureEntity m, MontureFiche f, MontureVoix.Evenement e, float volume) {
		MontureFiches.Entry ae = MontureFiches.animal(f);
		MontureFiche animal = ae == null ? null : ae.fiche();
		Vec3d head = head(m, f);
		for (MontureVoix.Couche c : MontureVoix.voix(f, animal, e)) {
			enqueue(m, c.son(), head, c.volume() * volume, c.hauteur() * (0.96f + RANDOM.nextFloat() * 0.08f), c.delai());
		}
		MontureFiche beast = f.sorte() == MontureFiche.Sorte.ATTELE && animal != null ? animal : f;
		Vec3d body = body(m, f);
		for (MontureVoix.Couche c : MontureVoix.meca(beast, e)) {
			enqueue(m, c.son(), body, c.volume() * volume, c.hauteur(), c.delai());
		}
	}

	private static void enqueue(MontureEntity m, String sound, Vec3d local, float volume, float pitch, int delay) {
		if (QUEUE.size() > 64) {
			return;
		}
		Pending p = new Pending(m, sound, local, volume, pitch, new int[] {Math.max(0, delay)});
		if (delay <= 0) {
			play(p);
		} else {
			QUEUE.add(p);
		}
	}

	private static void queueTick(MinecraftClient client) {
		if (QUEUE.isEmpty()) {
			return;
		}
		if (client.world == null) {
			QUEUE.clear();
			return;
		}
		for (Iterator<Pending> it = QUEUE.iterator(); it.hasNext();) {
			Pending p = it.next();
			if (--p.ticks()[0] <= 0) {
				it.remove();
				play(p);
			}
		}
	}

	private static void play(Pending p) {
		MontureEntity m = p.mount();
		if (m.isRemoved() || !(m.getEntityWorld() instanceof ClientWorld world)) {
			return;
		}
		SoundEvent e = event(p.sound());
		if (e == null) {
			return;
		}
		Vec3d w = m.localToWorld(p.local(), 1f);
		layersPlayed++;
		world.playSoundClient(w.x, w.y, w.z, e, SoundCategory.NEUTRAL, Math.max(0, Math.min(2f, p.volume())), Math.max(0.5f, Math.min(2f, p.pitch())), false);
	}

	@Nullable
	private static SoundEvent event(String id) {
		return SOUNDS.computeIfAbsent(id, k -> {
			Identifier i = Identifier.tryParse(k);
			return i == null ? null : SoundEvent.of(i);
		});
	}

	/** Une monture renvoyée : sa voix d'adieu là où elle était. */
	private static void adieu(MinecraftClient client, MontureAdieuPayload p) {
		MontureSettings ms = ConfigManager.server().montures;
		MontureFiche f = MontureFiches.fiche(p.fiche());
		if (f == null || !(client.world instanceof ClientWorld world) || !ms.sons || ms.volume <= 0) {
			return;
		}
		if (client.gameRenderer == null || client.gameRenderer.getCamera() == null
				|| client.gameRenderer.getCamera().getCameraPos().squaredDistanceTo(p.x(), p.y(), p.z()) > 48 * 48) {
			return;
		}
		adieux++;
		MontureFiches.Entry ae = MontureFiches.animal(f);
		MontureFiche animal = ae == null ? null : ae.fiche();
		for (MontureVoix.Couche c : MontureVoix.voix(f, animal, MontureVoix.Evenement.RENVOI)) {
			SoundEvent e = event(c.son());
			if (e != null && c.delai() <= 10) {
				layersPlayed++;
				world.playSoundClient(p.x(), p.y() + 1.2, p.z(), e, SoundCategory.NEUTRAL, Math.min(2f, c.volume() * (float) ms.volume), c.hauteur(), false);
			}
		}
	}

	// ------------------------------------------------------------------ où

	private static boolean near(MontureEntity m, double d) {
		MinecraftClient mc = MinecraftClient.getInstance();
		return mc.gameRenderer != null && mc.gameRenderer.getCamera() != null
				&& mc.gameRenderer.getCamera().getCameraPos().squaredDistanceTo(m.getX(), m.getY(), m.getZ()) < d * d;
	}

	/** La tête (repère de la monture) : l'avant de l'animal, la bête de tête d'un attelé, la cheminée ou le moteur d'un autonome. */
	private static Vec3d head(MontureEntity m, MontureFiche f) {
		switch (f.sorte()) {
			case ATTELE -> {
				Vec3d a = m.soundAnchor("horse");
				return a == null ? new Vec3d(0, 1.4, 0) : a;
			}
			case AUTONOME -> {
				Vec3d a = m.soundAnchor("engine");
				return a == null ? new Vec3d(0, 1.2, 0) : a;
			}
			default -> {
				MontureMotion.Params s = m.shape();
				double z = 0.5, h = 1.4;
				if (s != null) {
					for (double[] b : s.boxes) {
						z = Math.max(z, b[5]);
						h = Math.max(h, b[4]);
					}
				}
				return new Vec3d(0, h * 0.85, z - 0.3);
			}
		}
	}

	private static Vec3d body(MontureEntity m, MontureFiche f) {
		if (f.sorte() == MontureFiche.Sorte.ATTELE) {
			Vec3d a = m.soundAnchor("horse");
			return a == null ? new Vec3d(0, 1.0, 0) : a.add(0, -0.4, -0.6);
		}
		Vec3d a = m.soundAnchor("body");
		return a == null ? new Vec3d(0, 0.9, 0) : a;
	}

	private static void burst(ClientWorld world, ParticleEffect kind, Vec3d at, int n, double spread) {
		for (int i = 0; i < n; i++) {
			world.addParticleClient(kind, at.x + (RANDOM.nextDouble() - 0.5) * spread, at.y + RANDOM.nextDouble() * spread * 0.6,
					at.z + (RANDOM.nextDouble() - 0.5) * spread, 0, 0.05, 0);
			particles++;
		}
	}

	/** Un jet de vapeur aux repères {@code smoke_*} (l'élan d'une machine à vapeur). */
	private static void steam(ClientWorld world, MontureEntity m, MontureFiche f, int n) {
		MontureFiches.Entry e = MontureFiches.get(f.id());
		if (e == null || e.info().smokes().isEmpty()) {
			return;
		}
		List<double[]> smokes = e.info().smokes();
		// 1.54.2 (équipe R) : chez le pilote, les jets ne passent pas devant sa caméra (MontureFumeeVue)
		MontureFumeeVue vue = MontureClientFx.vuePilote(m, MontureFumeeVue.Genre.NUAGE);
		// 1.54.11 (R17) : près des pieds d'un cavalier, en fumée blanche (le nuage du jeu descendrait jusqu'à eux)
		double[] vitesse = MontureClientFx.vitesse(m);
		List<double[]> pieds = MontureClientFx.pieds(m);
		for (int i = 0; i < n; i++) {
			double[] s = smokes.get(RANDOM.nextInt(smokes.size()));
			Vec3d w = m.localToWorld(new Vec3d(s[0], s[1], s[2]), 1f);
			double[] v = {(RANDOM.nextDouble() - 0.5) * 0.08, 0.12 + RANDOM.nextDouble() * 0.06, (RANDOM.nextDouble() - 0.5) * 0.08};
			// R21 : une vapeur qui part en fumée blanche en lance une bouffée (MontureFumeeVue.BLANCHES)
			for (double[] q : MontureFumeeVue.bouffee(vue, MontureFumeeVue.Genre.NUAGE, w.x, w.y, w.z, v[0], v[1], v[2], vitesse, pieds, RANDOM)) {
				world.addParticleClient(q[6] > 0 ? ParticleTypes.WHITE_SMOKE : ParticleTypes.CLOUD, q[0], q[1], q[2], q[3], q[4], q[5]);
				particles++;
			}
		}
	}

	// ------------------------------------------------------------------ le rig

	/** 1.54.5 (R11) : les ticks entre {@link #baillerPourCapture} et la pleine ouverture de la gueule. */
	public static final int CAPTURE_AVANCE = 5;

	/**
	 * 1.54.5 (R11) : les captures en jeu de la gueule ({@code MontureGameTest}, vue 9_gueule). La monture immobile bâille
	 * dans {@link #CAPTURE_AVANCE} ticks : son repos (chez ce client seulement) est avancé jusqu'au prochain de ses
	 * bâillements ({@link MontureGueule#pleinBaillement}), qui vient ensuite de lui-même. Rend les ticks jusqu'au milieu de la
	 * pleine ouverture ; -1 : rien à montrer (pas de mâchoire, un véhicule, en mouvement, la vie au repos coupée).
	 */
	public static int baillerPourCapture(MontureEntity m) {
		MontureFiche f = m.fiche();
		MontureFiches.Entry e = f == null ? null : MontureFiches.get(f.id());
		if (e == null || f.sorte().vehicule() || !e.info().has("jaw") || Math.abs(m.forwardSpeed()) >= 0.005 || !ConfigManager.server().montures.vieAuRepos) {
			return -1;
		}
		Vie v = state(m);
		double seed = MontureRig.seed(m.getUuid().getLeastSignificantBits());
		double plein = MontureGueule.pleinBaillement(Math.max(v.rest, MontureGueule.BAILLE_APRES) + 1, seed);
		if (Double.isNaN(plein)) {
			return -1;
		}
		v.rest = plein - CAPTURE_AVANCE / 20.0;
		return CAPTURE_AVANCE + (int) Math.round((MontureGueule.PLEIN_FIN - MontureGueule.PLEIN_DEBUT) * MontureGueule.BAILLE_DUREE * 10);
	}

	/** Les réactions (Z) d'une monture dans l'état de son rig (le rendu, chaque image ; les animaux attelés les copient). */
	public static void fill(MontureEntity m, MontureRig.State r, float tickDelta) {
		long t = m.zCueTime();
		Vie v = m.vieClient instanceof Vie vv ? vv : null;
		if (t < 0 || m.getEntityWorld() == null) {
			r.cue = 0;
			r.cueAge = 1e9;
			r.cueLook = Double.NaN;
			r.fear = 0;
		} else {
			int cue = m.zCue();
			MontureSignal s = MontureSignal.kind(cue);
			r.cue = s.ordinal();
			r.cueAge = Math.max(0, m.getEntityWorld().getTime() - t + tickDelta);
			r.cueLook = MontureSignal.lookOf(MontureSignal.extra(cue));
			r.cueTicks = Math.max(4, s.seconds * 20);
			r.fear = s.fright() ? Math.max(0, Math.min(1, 1 - r.cueAge / r.cueTicks)) : 0;
		}
		MontureSettings ms = ConfigManager.server().montures;
		r.idle = ms.vieAuRepos;
		r.rest = v == null || v.rest <= 0 ? 0 : v.rest + tickDelta / 20.0;
		r.elan = MontureSignal.boosting(m.zEtat()) ? 1 : 0;
		r.slope = v == null ? 0 : v.slope.grade();
		r.ford = v == null ? 0 : v.ford;
		r.chaleur = v == null || Double.isNaN(v.chaleur) ? 0 : v.chaleur;
		r.fuite = v == null ? 0 : v.fuite;
	}
}
