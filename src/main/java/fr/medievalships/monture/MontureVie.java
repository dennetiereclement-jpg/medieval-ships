package fr.medievalships.monture;

import java.util.HashSet;
import java.util.Locale;
import java.util.Set;
import java.util.UUID;

import org.jetbrains.annotations.Nullable;

import net.minecraft.block.BlockState;
import net.minecraft.block.Blocks;
import net.minecraft.component.DataComponentTypes;
import net.minecraft.entity.Entity;
import net.minecraft.entity.LightningEntity;
import net.minecraft.entity.mob.Monster;
import net.minecraft.item.ItemStack;
import net.minecraft.item.Items;
import net.minecraft.particle.ParticleTypes;
import net.minecraft.registry.Registries;
import net.minecraft.server.network.ServerPlayerEntity;
import net.minecraft.server.world.ServerWorld;
import net.minecraft.text.Text;
import net.minecraft.util.ActionResult;
import net.minecraft.util.Formatting;
import net.minecraft.util.Hand;
import net.minecraft.util.math.BlockPos;
import net.minecraft.util.math.Box;
import net.minecraft.util.math.Vec3d;
import net.minecraft.world.explosion.Explosion;

import fr.medievalships.caravan.CaravanTerrain;
import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanFord;
import fr.medievalships.core.caravan.CaravanGears;
import fr.medievalships.core.caravan.CaravanRoadFollow;
import fr.medievalships.core.caravan.CaravanRouteAssist;
import fr.medievalships.core.caravan.CaravanSpurs;
import fr.medievalships.core.caravan.HorseCare;
import fr.medievalships.core.caravan.HorseFear;
import fr.medievalships.core.monture.MontureCompagnon;
import fr.medievalships.core.monture.MontureFiche;
import fr.medievalships.core.monture.MontureFuite;
import fr.medievalships.core.monture.MontureLiens;
import fr.medievalships.core.monture.MontureMotion;
import fr.medievalships.core.monture.MontureNourriture;
import fr.medievalships.core.monture.MontureSettings;
import fr.medievalships.core.monture.MontureSignal;
import fr.medievalships.data.ConfigManager;

/**
 * 1.51.0 (équipe Z) : le principe « Zelda » d'une monture, côté serveur, la colle entre {@link MontureEntity} et la couche
 * pure ({@link MontureCompagnon}) : à chaque tick, avant son mouvement, ce que la conduite demande devient l'élan (Sprint au
 * palier rapide), la route suivie seule, la destination menée ; sans conducteur, l'appel du sifflet et le « suis-moi » ;
 * la peur (monstres, feu, éclair, explosion, coup reçu) la ralentit, et un animal sans cavalier s'enfuit puis revient (1.54.8,
 * R13) ; les pentes et les gués changent son allure. Après son mouvement :
 * le lien gagné au fil des blocs, les réactions aux changements d'allure, le salut du maître (cinq cœurs), puis les quelques
 * valeurs que les clients voient (le signal de la dernière réaction et son instant, l'état de conduite empaqueté, le niveau
 * du lien, la destination).
 *
 * <p>Les caravanes ne passent jamais par ici ; les classes du cœur des caravanes servent telles quelles.
 */
public final class MontureVie {
	/** Les ticks entre deux recherches de monstres, de feu, d'éclairs (décalées par l'id de l'entité). */
	static final int MONSTER_SCAN = 10, FIRE_SCAN = 20, LIGHTNING_SCAN = 2;
	/** Un feu ne l'effraie qu'une fois en tant de ticks ; le feu est vu à tant de blocs. */
	static final int FIRE_COOLDOWN = 160, FIRE_RADIUS = 4;
	/** Un éclair à tant de blocs la fait se cabrer (au moins). */
	static final double LIGHTNING_RANGE = 24;
	/** Le salut (cinq cœurs) : une fois en tant de ticks, quand le maître revient à moins de tant de blocs après s'être éloigné de tant. */
	static final int GREET_COOLDOWN = 600;
	static final double GREET_NEAR = 6, GREET_FAR = 12;
	/** Le journal du joueur (ses cœurs) renvoyé au plus une fois en tant de ticks quand le lien a grandi. */
	static final int LIENS_EVERY = 200;
	/** Un cœur gagné au tick d'une autre réaction (le repas, la caresse) se montre tant de ticks plus tard. */
	static final int HEART_CUE_DELAY = 14;

	private final MontureEntity mount;
	/** Le compagnon : l'élan, la route, la peur, la pente, l'appel, le suivi, les soins (la couche pure, testée à part). */
	public final MontureCompagnon c = new MontureCompagnon();

	private int coeurs;
	private float level = -1f;
	private String nom = "";
	private int lienSeen = Integer.MIN_VALUE, lienRefresh;
	@Nullable
	private UUID caller;
	@Nullable
	private CaravanRouteAssist.Probe probe;
	private boolean started;
	private long lastFire = Long.MIN_VALUE, lastGreet = Long.MIN_VALUE, heartCueAt = Long.MIN_VALUE;
	private final Set<Integer> lightnings = new HashSet<>();
	private final int[] monsterIds = new int[12];
	private final double[] monsterDistances = new double[12], monsterLooks = new double[12];
	private double pendingBond;
	private boolean bondDirty, ownerAway, onRoad;
	@Nullable
	private MontureData.Destination dest;
	private int destSeen = Integer.MIN_VALUE, destRefresh;
	@Nullable
	private MontureData.Destination destShown;
	private String destText = "";
	private int routeState;
	/** 1.54.8 (R13) : le test en jeu la fait rouler seule (rien ne la fait fuir). */
	private boolean testDriving;
	@Nullable
	private Object noseShape;
	private double noseZ;

	/** Le test en jeu : ticks menés vers la destination, d'appel, de suivi, de fuite (1.54.8) ; cœurs gagnés ; dernière distance (destination, maître). */
	public int leadTicks, callTicks, followTicks, fleeTicks, heartsGained;
	public double lastDistance = Double.NaN;

	MontureVie(MontureEntity mount) {
		this.mount = mount;
	}

	// ------------------------------------------------------------------ ce que les autres lisent

	/** Les cœurs du lien de son propriétaire avec elle (0 : aucun, ou une monture qui ne s'attache pas). */
	public int coeurs() {
		return coeurs;
	}

	/** Le nom que son propriétaire lui a donné ("" : aucun). */
	public String nom() {
		return nom;
	}

	/** Elle accourt au sifflet, elle suit son maître. */
	public boolean appelee() {
		return c.appelee();
	}

	public boolean suit() {
		return c.suit();
	}

	/** 1.54.8 (R13) : elle s'enfuit, effrayée (elle détale, ou s'est arrêtée pour se calmer). */
	public boolean fuit() {
		return c.enFuite();
	}

	// ------------------------------------------------------------------ le tick, avant le mouvement

	/**
	 * Un tick du serveur, avant {@link MontureMotion#tick} : rend l'entrée de ce tick (tournée, accélérée, ralentie).
	 *
	 * @param driver    son conducteur (son propriétaire, à sa place), ou null
	 * @param input     ce que les touches demandent (paliers ou accélérateur)
	 * @param manual    la direction du conducteur (-1, 0, 1)
	 * @param sprint    Sprint pressé depuis le dernier tick
	 * @param paliers   les touches en paliers (sinon l'accélérateur maintenu)
	 * @param testDrive le test en jeu la fait rouler seule (rien d'autre ne la mène)
	 */
	MontureMotion.Input tick(ServerWorld world, CaravanTerrain terrain, MontureMotion m, MontureSettings ms, MontureFiche f, MontureFiche.Vitesse v,
			@Nullable ServerPlayerEntity driver, MontureMotion.Input input, int manual, boolean sprint, CaravanGears gears, boolean paliers,
			boolean testDrive) {
		long now = world.getTime();
		testDriving = testDrive;
		refreshLien(world, ms, f);
		int h = ms.lien ? coeurs : 0;
		if (!started) {
			started = true;
			if (c.signal() == MontureSignal.AUCUN) {
				c.signal(MontureSignal.INVOQUE, Double.NaN, now);
			}
		}
		double[] nose = nose(m);
		if (MontureCompagnon.craintive(f)) {
			fear(world, m, ms, f, nose, h, now);
		}
		c.fear.tick();
		if (driver != null) {
			input = drive(world, terrain, m, ms, f, v, driver, input, manual, sprint, gears, paliers, nose, h, now);
		} else {
			c.sansConducteur(f, ms, h, m);
			c.route.reset();
			routeState = 0;
			onRoad = false;
			if (testDrive) {
				c.oublier();
				caller = null;
			} else {
				input = companion(world, m, ms, v, nose, h, now, input);
			}
		}
		if (MontureCompagnon.craintive(f)) {
			double k = c.peur(h);
			if (k < 1) {
				input = slowed(input, k, m);
			}
		}
		return input;
	}

	/** Le facteur du terrain de ce tick (la pente, le gué), à multiplier par celui du traîneau. */
	double terrain(CaravanTerrain terrain, MontureMotion m, MontureSettings ms) {
		int wet = 0, total = 0;
		if (ms.gues && !m.params().probes.isEmpty()) {
			ShipPose pose = m.pose();
			for (double[] pr : m.params().probes) {
				double[] w = pose.toWorld(pr[0], 0, pr[1]);
				total++;
				if (terrain.water(w[0], m.y, w[2]) == CaravanFord.Depth.SHALLOW) {
					wet++;
				}
			}
		}
		double k = c.terrain(ms, m.y, m.travelled, wet, total);
		return Double.isFinite(k) ? Math.max(0.2, Math.min(1, k)) : 1;
	}

	/** Avec son conducteur : l'élan, la route, la destination. */
	private MontureMotion.Input drive(ServerWorld world, CaravanTerrain terrain, MontureMotion m, MontureSettings ms, MontureFiche f, MontureFiche.Vitesse v,
			ServerPlayerEntity driver, MontureMotion.Input input, int manual, boolean sprint, CaravanGears gears, boolean paliers, double[] nose, int h,
			long now) {
		if (c.appelee() || c.suit() || c.enFuite()) {
			c.oublier(); // monter la calme (1.54.8 : une fuite aussi)
			caller = null;
		}
		if (now % 10 == 3) {
			MontureVies.compass(world, driver);
		}
		MontureData.Destination d = destination(world, ms);
		double distance = Double.NaN, destYaw = Double.NaN;
		if (d != null) {
			distance = MontureCompagnon.distance(nose[0], nose[1], d.x(), d.z());
			destYaw = ShipPose.yawOf(d.x() - nose[0], d.z() - nose[1]);
		}
		lastDistance = distance;
		c.road.prefer(d != null ? destYaw : Double.NaN);
		CaravanRoadFollow.RoadMap map = ms.suivreRoutes ? terrain.roads(m.y) : null;
		MontureCompagnon.Conduite k = c.conduire(f, ms, h, sprint, gears.gear() == CaravanGears.FAST, manual, m, map, nose[0], nose[1], now);
		if (k.event() == CaravanSpurs.Event.SPUR || k.event() == CaravanSpurs.Event.REFUSE) {
			MontureVies.spurred(mount, driver, k.event() == CaravanSpurs.Event.REFUSE);
		}
		if (now % 5 == 0) {
			onRoad = map != null && (c.road.following() || CaravanRoadFollow.onRoad(map, nose[0], nose[1], m.yaw));
		}
		MontureMotion.Input out = new MontureMotion.Input(input.target(), input.throttle(), k.steer(), true, input.jump());
		if (Double.isFinite(out.target())) {
			out = target(out, out.target() * k.factor());
		} else if (out.throttle() > 0 && k.factor() < 1) {
			out = target(out, m.currentTop() * k.factor());
		}
		if (d == null) {
			c.route.reset();
			routeState = 0;
			return out;
		}
		boolean forward = paliers ? gears.gear() > CaravanGears.STOP : input.throttle() > 0;
		if (probe == null) {
			probe = CaravanRouteAssist.probe(new CaravanTerrain(world, mount));
		}
		CaravanRouteAssist.Order o = c.route.tick(true, true, manual, forward, distance, destYaw, nose[0], nose[1], m.y, m.yaw, m.speed, m.blocked,
				c.road.following(), probe, CaravanRouteAssist.Params.DEFAULT);
		routeState = MontureSignal.ROUTE_DEST | (o.leading() ? MontureSignal.ROUTE_LEADING : 0) | (o.leading() && o.walk() ? MontureSignal.ROUTE_WALK : 0);
		switch (o.status()) {
			case LEADING -> {
				leadTicks++;
				if (!Double.isNaN(o.steer())) {
					out = new MontureMotion.Input(out.target(), out.throttle(), o.steer(), true, out.jump());
				}
				if (Double.isFinite(out.target()) && out.target() > 0) {
					double t = out.target() * o.speedFactor();
					if (o.walk()) {
						t = Math.min(t, v.pas() / 20.0 * (Double.isFinite(m.terrainFactor) ? m.terrainFactor : 1));
					}
					out = target(out, t);
				}
			}
			case ARRIVED -> {
				c.signal(MontureSignal.DESTINATION, Double.NaN, now);
				MontureVies.arrived(world, mount, driver);
				dest = null;
				routeState = 0;
				gears.reset();
				out = new MontureMotion.Input(0, 0, 0, true, false);
			}
			case BLOCKED -> {
				c.signal(MontureSignal.BLOQUE, Double.NaN, now);
				MontureVies.wayBlocked(mount, driver);
				gears.reset();
				out = new MontureMotion.Input(0, 0, 0, true, false);
			}
			default -> {
			}
		}
		return out;
	}

	/** Sans conducteur : la fuite (1.54.8), l'appel du sifflet (ou le retour après une fuite), le suivi de son maître. */
	private MontureMotion.Input companion(ServerWorld world, MontureMotion m, MontureSettings ms, MontureFiche.Vitesse v, double[] nose, int h, long now,
			MontureMotion.Input input) {
		if (c.enFuite()) {
			return fleeing(world, m, ms, v, nose, h, now);
		}
		if (!c.appelee() && !c.suit()) {
			caller = null;
			return input;
		}
		ServerPlayerEntity p = caller == null ? null : world.getServer().getPlayerManager().getPlayer(caller);
		if (p == null || p.getEntityWorld() != world || !p.isAlive() || p.isSpectator()) {
			c.oublier();
			caller = null;
			return MontureMotion.Input.NONE;
		}
		if (probe == null) {
			probe = CaravanRouteAssist.probe(new CaravanTerrain(world, mount));
		}
		double tf = Double.isFinite(m.terrainFactor) ? Math.max(0.2, m.terrainFactor) : 1;
		double trot = MontureCompagnon.trot(v, h, tf), walk = v.pas() / 20.0 * tf;
		if (c.appelee()) {
			boolean back = c.retour(); // 1.54.8 (R13) : son retour après une fuite, sans le sifflet
			if (!ms.sifflet && !back) {
				c.oublier();
				caller = null;
				return MontureMotion.Input.NONE;
			}
			double range = MontureLiens.portee(ms.siffletPortee, h);
			MontureCompagnon.Pas s = c.appelTick(nose[0], nose[1], m.y, m.yaw, p.getX(), p.getZ(), trot, MontureCompagnon.galop(v, tf), walk, m.blocked, range,
					probe, now);
			lastDistance = s.distance();
			switch (s.status()) {
				case GOING -> {
					callTicks++;
					return new MontureMotion.Input(s.target(), 0, s.steer(), true, false);
				}
				case ARRIVED -> {
					caller = null;
					if (back) {
						MontureVies.returned(mount, p);
					} else {
						MontureVies.callArrived(mount, p);
					}
					return MontureMotion.Input.NONE;
				}
				default -> {
					caller = null;
					if (back) {
						return MontureMotion.Input.NONE; // bloquée ou perdue en revenant : elle attend où elle est
					}
					if (MontureCompagnon.reparait(s.status(), ms.siffletRejoindre) && rejoin(world, m, p)) {
						MontureVies.tellRejoined(mount, p);
					} else {
						MontureVies.callBlocked(mount, p, s.status() == MontureCompagnon.Status.LOST);
					}
					return MontureMotion.Input.NONE;
				}
			}
		}
		if (!ms.suisMoi || p.hasVehicle()) {
			stopFollow(null);
			return MontureMotion.Input.NONE;
		}
		MontureCompagnon.Pas s = c.suiviTick(nose[0], nose[1], m.y, m.yaw, p.getX(), p.getZ(), trot, walk, m.speed, m.blocked, ms.suisMoiParams(), probe, now);
		lastDistance = s.distance();
		switch (s.status()) {
			case GOING -> {
				followTicks++;
				return new MontureMotion.Input(s.target(), 0, s.steer(), true, false);
			}
			case WAITING -> {
				return new MontureMotion.Input(0, 0, 0, true, false);
			}
			default -> {
				caller = null;
				if (MontureCompagnon.reparait(s.status(), ms.siffletRejoindre) && rejoin(world, m, p)) {
					MontureVies.tellRejoined(mount, p);
				} else {
					MontureVies.followLost(mount, p, s.status() == MontureCompagnon.Status.LOST);
				}
				return MontureMotion.Input.NONE;
			}
		}
	}

	/**
	 * 1.54.8 (R13) : un tick de fuite : elle détale (au galop, en contournant), s'arrête et se calme, puis revient vers son
	 * maître (le retour, l'appel ou le suivi suspendus) ; sans maître à portée du sifflet, elle attend où elle est.
	 */
	private MontureMotion.Input fleeing(ServerWorld world, MontureMotion m, MontureSettings ms, MontureFiche.Vitesse v, double[] nose, int h, long now) {
		if (probe == null) {
			probe = CaravanRouteAssist.probe(new CaravanTerrain(world, mount));
		}
		double range = MontureLiens.portee(ms.siffletPortee, h);
		ServerPlayerEntity p = master(world, nose, range);
		double tf = Double.isFinite(m.terrainFactor) ? Math.max(0.2, m.terrainFactor) : 1;
		MontureCompagnon.Pas s = c.fuiteTick(nose[0], nose[1], m.y, m.yaw, p != null, p == null ? 0 : p.getX(), p == null ? 0 : p.getZ(), range,
				MontureCompagnon.galop(v, tf), v.pas() / 20.0 * tf, m.speed, m.brake(), m.blocked, probe, now);
		fleeTicks++;
		if (s.going()) {
			return new MontureMotion.Input(s.target(), 0, s.steer(), true, false);
		}
		if (!c.enFuite()) {
			caller = p != null && (c.appelee() || c.suit()) ? p.getUuid() : null; // calmée : elle revient vers lui
		}
		return new MontureMotion.Input(0, 0, 0, true, false);
	}

	/** Son maître pour une fuite : son propriétaire, en ligne, dans ce monde, à portée du sifflet ; sinon null. */
	@Nullable
	private ServerPlayerEntity master(ServerWorld world, double[] nose, double range) {
		UUID o = mount.owner();
		ServerPlayerEntity p = o == null ? null : world.getServer().getPlayerManager().getPlayer(o);
		if (p == null || p.getEntityWorld() != world || !p.isAlive() || p.isSpectator()) {
			return null;
		}
		return MontureCompagnon.distance(nose[0], nose[1], p.getX(), p.getZ()) <= range ? p : null;
	}

	/**
	 * 1.54.8 (R13) : effrayée par ce qui est en (x, z) : un animal sans personne à bord s'enfuit ({@link MontureFuite#fuit} ;
	 * jamais les bêtes d'une attelée, qui se cabrent dans leurs traits, ni pendant le test qui la fait rouler seule).
	 */
	private void flee(ServerWorld world, MontureMotion m, MontureSettings ms, MontureFiche f, double x, double z, String cause) {
		if (!MontureFuite.fuit(f, ms.fuite, mount.hasPassengers()) || testDriving || mount.isRemoved()) {
			return;
		}
		int h = ms.lien ? coeurs : 0;
		double[] nose = nose(m);
		if (c.fuir(nose[0], nose[1], m.yaw, x, z, MontureFuite.Bornes.of(ms, f, h))) {
			MontureVies.fled(world, mount, cause, MontureLiens.portee(ms.siffletPortee, h));
		}
	}

	/** Le sifflet : elle accourt vers ce joueur (son propriétaire). */
	void startCall(ServerPlayerEntity p, long now) {
		MontureMotion m = mount.motion();
		caller = p.getUuid();
		c.appeler(now, m == null ? Double.NaN : look(m, p.getX(), p.getZ()));
	}

	/** Deux coups de sifflet : elle le suit. */
	void startFollow(ServerPlayerEntity p, long now) {
		MontureMotion m = mount.motion();
		caller = p.getUuid();
		c.suivre(now, m == null ? Double.NaN : look(m, p.getX(), p.getZ()));
	}

	/** Le suivi s'arrête (un coup de sifflet, il monte) : elle attend, tournée vers lui. */
	void stopFollow(@Nullable ServerPlayerEntity p) {
		c.oublier();
		caller = null;
		MontureMotion m = mount.motion();
		if (p != null && m != null) {
			c.signal(MontureSignal.ARRET, look(m, p.getX(), p.getZ()), mount.getEntityWorld().getTime());
		}
	}

	/** La distance de son avant à un joueur (le sifflet). */
	double distanceTo(ServerPlayerEntity p) {
		MontureMotion m = mount.motion();
		if (m == null) {
			return Math.hypot(p.getX() - mount.getX(), p.getZ() - mount.getZ());
		}
		double[] n = nose(m);
		return MontureCompagnon.distance(n[0], n[1], p.getX(), p.getZ());
	}

	/**
	 * Elle reparaît près de son maître (trop loin, enfermée, perdue en chemin), comme invoquée : un nuage où elle était, un où
	 * elle arrive. Faux s'il n'y a pas de place devant lui, ou si quelqu'un est à bord.
	 */
	boolean rejoin(ServerWorld world, MontureMotion m, ServerPlayerEntity p) {
		MontureFiches.Entry e = mount.entry();
		if (e == null || p.getEntityWorld() != world || mount.hasPassengers()) {
			return false;
		}
		double[] spot = MontureManager.findSpot(world, e, p.getX(), p.getY(), p.getZ(), p.getYaw(), mount);
		if (spot == null) {
			return false;
		}
		poof(world, mount.getX(), mount.getY(), mount.getZ());
		float yaw = p.getYaw() + 180f; // tournée vers lui
		m.place(spot[0], spot[1], spot[2], yaw);
		mount.refreshPositionAndAngles(spot[0], spot[1], spot[2], yaw, 0f);
		c.oublier();
		caller = null;
		c.slope.reset();
		c.road.reset();
		c.route.reset();
		c.signal(MontureSignal.REJOINT, Double.NaN, world.getTime());
		poof(world, spot[0], spot[1], spot[2]);
		MontureVies.rejoins++;
		return true;
	}

	private static void poof(ServerWorld world, double x, double y, double z) {
		world.spawnParticles(ParticleTypes.POOF, x, y + 1.0, z, 20, 0.8, 0.6, 0.8, 0.02);
	}

	// ------------------------------------------------------------------ la peur

	/** Les monstres, le feu, les éclairs autour d'elle (chacun à son rythme) ; 1.54.8 (R13) : un animal sans cavalier s'enfuit. */
	private void fear(ServerWorld world, MontureMotion m, MontureSettings ms, MontureFiche f, double[] nose, int h, long now) {
		if (!ms.peur) {
			return;
		}
		long phase = now + mount.getId();
		if (phase % MONSTER_SCAN == 0) {
			double r = ms.peurPortee + 2;
			int n = 0;
			for (Entity e : world.getOtherEntities(mount, mount.getBoundingBox().expand(r, 3, r), e -> e instanceof Monster && e.isAlive())) {
				if (n >= monsterIds.length) {
					break;
				}
				monsterIds[n] = e.getId();
				monsterDistances[n] = Math.hypot(e.getX() - nose[0], e.getZ() - nose[1]);
				monsterLooks[n] = look(m, e.getX(), e.getZ());
				n++;
			}
			if (n > 0) {
				int who = c.monstre(now, true, m.speed, monsterIds, monsterDistances, monsterLooks, n, ms.peurPortee, h);
				Entity e = who >= 0 ? world.getEntityById(who) : null;
				if (e != null) {
					MontureVies.spooked(mount, "monstre", e.getX(), e.getY(), e.getZ());
					flee(world, m, ms, f, e.getX(), e.getZ(), "monstre");
				}
			}
		}
		if (phase % FIRE_SCAN == 0 && (lastFire == Long.MIN_VALUE || now - lastFire >= FIRE_COOLDOWN || now < lastFire)) {
			double[] fire = fire(world, nose, m.y);
			if (fire != null && c.sursaut(now, true, fire[3], ms.peurPortee, h, look(m, fire[0], fire[2]), false)) {
				lastFire = now;
				MontureVies.spooked(mount, "feu", fire[0], fire[1], fire[2]);
				flee(world, m, ms, f, fire[0], fire[2], "feu");
			}
		}
		if (phase % LIGHTNING_SCAN == 0) {
			double r = Math.max(LIGHTNING_RANGE, ms.peurPortee * 3);
			for (LightningEntity l : world.getEntitiesByClass(LightningEntity.class, mount.getBoundingBox().expand(r, 48, r), e -> true)) {
				if (lightnings.add(l.getId())) {
					double d = Math.hypot(l.getX() - nose[0], l.getZ() - nose[1]);
					if (c.sursaut(now, true, d, r, h, look(m, l.getX(), l.getZ()), true)) {
						MontureVies.spooked(mount, "eclair", l.getX(), l.getY(), l.getZ());
						flee(world, m, ms, f, l.getX(), l.getZ(), "eclair");
					}
				}
			}
			if (lightnings.size() > 32) {
				lightnings.clear();
			}
		}
	}

	/** Le feu (feu, feu des âmes, lave) le plus proche de son avant, à {@link #FIRE_RADIUS} blocs : {x, y, z, distance}, ou null. */
	@Nullable
	private static double[] fire(ServerWorld world, double[] nose, double y) {
		BlockPos.Mutable p = new BlockPos.Mutable();
		double best = Double.MAX_VALUE;
		double[] out = null;
		int bx = (int) Math.floor(nose[0]), bz = (int) Math.floor(nose[1]), by = (int) Math.floor(y);
		for (int dx = -FIRE_RADIUS; dx <= FIRE_RADIUS; dx++) {
			for (int dz = -FIRE_RADIUS; dz <= FIRE_RADIUS; dz++) {
				for (int dy = -1; dy <= 2; dy++) {
					BlockState s = world.getBlockState(p.set(bx + dx, by + dy, bz + dz));
					if (s.isOf(Blocks.FIRE) || s.isOf(Blocks.SOUL_FIRE) || s.isOf(Blocks.LAVA)) {
						double d = Math.hypot(dx + 0.5 - (nose[0] - bx), dz + 0.5 - (nose[1] - bz));
						if (d < best) {
							best = d;
							out = new double[] {bx + dx + 0.5, by + dy + 0.5, bz + dz + 0.5, d};
						}
					}
				}
			}
		}
		return out;
	}

	/** Une explosion près d'elle (le crochet {@link MontureEntity#isImmuneToExplosion}) : elle fait un écart. Les charges de vent ne comptent pas. */
	void explosion(ServerWorld world, Explosion explosion) {
		MontureSettings ms = ConfigManager.server().montures;
		MontureFiche f = mount.fiche();
		MontureMotion m = mount.motion();
		if (ms == null || !ms.peur || f == null || m == null || !MontureCompagnon.craintive(f) || mount.isRemoved()) {
			return;
		}
		Entity src = explosion.getEntity();
		if (src != null && Registries.ENTITY_TYPE.getId(src.getType()).getPath().contains("wind_charge")) {
			return;
		}
		Vec3d p = explosion.getPosition();
		double[] nose = nose(m);
		double d = Math.min(Math.hypot(p.x - nose[0], p.z - nose[1]), Math.hypot(p.x - m.x, p.z - m.z));
		if (c.sursaut(world.getTime(), true, d, ms.peurPortee * 1.5, ms.lien ? coeurs : 0, look(m, p.x, p.z), false)) {
			MontureVies.spooked(mount, "explosion", p.x, p.y, p.z);
			flee(world, m, ms, f, p.x, p.z, "explosion");
		}
	}

	/**
	 * 1.54.8 (R13) : un coup reçu en (x, y, z) (un joueur la frappe ; {@link MontureEntity#damage} avec quelqu'un ou quelque chose
	 * derrière) : elle se cabre, sans jamais être blessée ; un animal sans cavalier s'enfuit. Vrai si elle a sursauté.
	 */
	boolean coup(ServerWorld world, double x, double y, double z) {
		MontureSettings ms = ConfigManager.server().montures;
		MontureFiche f = mount.fiche();
		MontureMotion m = mount.motion();
		if (ms == null || !ms.peur || f == null || m == null || !MontureCompagnon.craintive(f) || mount.isRemoved()) {
			return false;
		}
		if (!c.coup(world.getTime(), true, look(m, x, z))) {
			return false;
		}
		MontureVies.spooked(mount, "coup", x, y, z);
		flee(world, m, ms, f, x, z, "coup");
		return true;
	}

	// ------------------------------------------------------------------ après le mouvement

	/** Un tick du serveur, après {@link MontureMotion#tick} : le lien au fil des blocs, les réactions, le salut, la synchronisation. */
	void after(ServerWorld world, MontureMotion m, MontureSettings ms, MontureFiche f, @Nullable ServerPlayerEntity driver, CaravanGears gears) {
		long now = world.getTime();
		UUID owner = mount.owner();
		if (driver != null && owner != null && owner.equals(driver.getUuid()) && ms.lien && MontureNourriture.seLie(f)) {
			pendingBond += Math.abs(m.travelled) * ms.lienParBloc;
			if (now % 20 == 0 && pendingBond > 0) {
				double a = pendingBond;
				pendingBond = 0;
				gain(world, a, "route");
			}
		}
		if (bondDirty && now % LIENS_EVERY == 0 && owner != null) {
			bondDirty = false;
			ServerPlayerEntity p = world.getServer().getPlayerManager().getPlayer(owner);
			if (p != null) {
				MontureVies.sendLiens(p);
			}
		}
		if (heartCueAt != Long.MIN_VALUE && (now >= heartCueAt || heartCueAt - now > HEART_CUE_DELAY)) {
			heartCueAt = Long.MIN_VALUE;
			c.signal(MontureSignal.COEUR, Double.NaN, now);
		}
		if (driver != null && gears.changed() && c.signalTime() != now) {
			int a = gears.previous(), b = gears.gear();
			MontureSignal s = b == CaravanGears.STOP ? MontureSignal.ARRET
					: a <= CaravanGears.STOP && b > CaravanGears.STOP ? MontureSignal.DEPART : b > a ? MontureSignal.ACCELERE : MontureSignal.RALENTIT;
			c.signal(s, Double.NaN, now);
		}
		if (now % 10 == 5) {
			greet(world, m, ms, driver, now);
		}
		sync(world, ms, f, driver != null, gears);
	}

	/** Cinq cœurs : quand son maître revient près d'elle (à pied), elle le salue. */
	private void greet(ServerWorld world, MontureMotion m, MontureSettings ms, @Nullable ServerPlayerEntity driver, long now) {
		UUID owner = mount.owner();
		if (driver != null || owner == null || !ms.lien || !MontureLiens.salue(coeurs)) {
			ownerAway = false;
			return;
		}
		ServerPlayerEntity p = world.getServer().getPlayerManager().getPlayer(owner);
		if (p == null || p.getEntityWorld() != world || p.hasVehicle()) {
			return;
		}
		double d = Math.hypot(p.getX() - m.x, p.getZ() - m.z);
		if (d > GREET_FAR) {
			ownerAway = true;
		} else if (ownerAway && d < GREET_NEAR && (lastGreet == Long.MIN_VALUE || now - lastGreet >= GREET_COOLDOWN || now < lastGreet)
				&& c.signalTime() != now && !c.appelee() && !c.suit() && !c.enFuite()) {
			ownerAway = false;
			lastGreet = now;
			c.signal(MontureSignal.SALUT, look(m, p.getX(), p.getZ()), now);
		}
	}

	/** Ce que les clients voient : le signal et son instant, l'état de conduite, le niveau du lien, la destination. */
	private void sync(ServerWorld world, MontureSettings ms, MontureFiche f, boolean driven, CaravanGears gears) {
		int route = driven ? routeState : (destination(world, ms) != null ? MontureSignal.ROUTE_DEST : 0) | (c.suit() ? MontureSignal.ROUTE_FOLLOW : 0);
		int etat = MontureSignal.etat(c.spurs.packed(), c.spurs.charge(), onRoad, c.road.following(), route, driven ? gears.gear() : 0, c.spurs.boosting(),
				c.appelee(), c.fuyante());
		float lien = ms.lien && MontureNourriture.seLie(f) ? Math.round(Math.max(0, level) * 50) / 50f : -1f;
		MontureData.Destination d = destination(world, ms);
		if (d != destShown) {
			destShown = d;
			destText = d == null ? "" : String.format(Locale.ROOT, "%.1f %.1f", d.x(), d.z());
		}
		long t = c.signalTime();
		mount.zSync(c.cue(), t == Long.MIN_VALUE ? -1L : t, etat, lien, destText);
	}

	// ------------------------------------------------------------------ les soins (clic droit à pied)

	/**
	 * Un clic droit à pied (le serveur) : Maj et la main vide, une caresse ; sa nourriture, un repas ; une étiquette nommée,
	 * son nom. Null pour tout le reste (monter, comme avant).
	 */
	@Nullable
	ActionResult interact(ServerPlayerEntity sp, Hand hand) {
		MontureFiche f = mount.fiche();
		if (f == null || sp.hasVehicle() || sp.isSpectator()) {
			return null;
		}
		ServerWorld world = sp.getEntityWorld();
		ItemStack stack = sp.getStackInHand(hand);
		if (stack.isEmpty()) {
			if (!sp.isSneaking() || hand != Hand.MAIN_HAND || !MontureNourriture.seLie(f) || !(mount.isOwner(sp) || MontureManager.mayBoard(mount, sp))) {
				return null;
			}
			return MontureVies.caresser(world, mount, sp) ? ActionResult.SUCCESS : ActionResult.FAIL;
		}
		if (stack.isOf(Items.NAME_TAG)) {
			return nameWith(world, sp, stack);
		}
		MontureFiches.Entry ae = MontureFiches.animal(f);
		MontureFiche animal = ae == null ? null : ae.fiche();
		String item = Registries.ITEM.getId(stack.getItem()).toString();
		if (MontureNourriture.repas(f, animal, item) == null) {
			return null;
		}
		return feed(world, sp, stack, f, animal, item);
	}

	/** Une caresse (la touche en la conduisant, Maj + clic droit à pied) : elle se calme après un refus ou une frayeur, le lien grandit. */
	MontureCompagnon.Caresse caresser(ServerWorld world, ServerPlayerEntity sp) {
		MontureSettings ms = ConfigManager.server().montures;
		MontureMotion m = mount.motion();
		double look = m == null || sp.getVehicle() == mount ? Double.NaN : look(m, sp.getX(), sp.getZ());
		MontureCompagnon.Caresse r = c.caresser(world.getTime(), ms.caresseSecondes, look);
		if (r != MontureCompagnon.Caresse.TROP_TOT && mount.isOwner(sp)) {
			gain(world, ms.lienParCaresse, "caresse");
		}
		return r;
	}

	private ActionResult feed(ServerWorld world, ServerPlayerEntity sp, ItemStack stack, MontureFiche f, @Nullable MontureFiche animal, String item) {
		boolean own = mount.isOwner(sp);
		if (!own && !MontureManager.mayBoard(mount, sp)) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.monture.soin.pas_a_vous", "Cette monture n'est pas la vôtre.").formatted(Formatting.RED),
					true);
			return ActionResult.FAIL;
		}
		MontureSettings ms = ConfigManager.server().montures;
		MontureMotion m = mount.motion();
		MontureCompagnon.Repas r = c.manger(f, animal, item, world.getTime(), ms.repasSecondes, m == null ? Double.NaN : look(m, sp.getX(), sp.getZ()));
		switch (r.etat()) {
			case PAS_FAIM -> {
				sp.sendMessage(Text.translatableWithFallback("medievalships.monture.soin.repu", "%s n'a plus faim pour l'instant.", MontureVies.label(mount))
						.formatted(Formatting.YELLOW), true);
				return ActionResult.FAIL;
			}
			case MANGE -> {
				stack.decrementUnlessCreative(1, sp);
				int gained = own && r.repas() != null ? gain(world, ms.lienParRepas * r.repas().lien(), "repas") : 0;
				Text t = r.crans() > 0
						? Text.translatableWithFallback("medievalships.monture.soin.repas_crans", "%s se régale : %s cran(s) d'élan rendu(s).",
								MontureVies.label(mount), r.crans())
						: Text.translatableWithFallback("medievalships.monture.soin.repas", "%s se régale.", MontureVies.label(mount));
				sp.sendMessage(t.copy().formatted(Formatting.GREEN), true);
				MontureVies.meals++;
				MontureVies.cared(mount, sp, "repas", gained);
				return ActionResult.SUCCESS;
			}
			default -> {
				return null;
			}
		}
	}

	/** Une étiquette nommée : son propriétaire la nomme (l'étiquette dépensée) ; null pour une étiquette sans nom. */
	@Nullable
	private ActionResult nameWith(ServerWorld world, ServerPlayerEntity sp, ItemStack stack) {
		Text custom = stack.get(DataComponentTypes.CUSTOM_NAME);
		String n = custom == null ? "" : HorseCare.cleanName(custom.getString());
		if (n.isEmpty()) {
			return null;
		}
		if (!mount.isOwner(sp)) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.monture.nom.proprietaire", "Seul son propriétaire peut nommer cette monture.")
					.formatted(Formatting.RED), true);
			return ActionResult.FAIL;
		}
		if (n.equals(nom)) {
			sp.sendMessage(Text.translatableWithFallback("medievalships.monture.nom.deja", "Votre monture s'appelle déjà %s.", n).formatted(Formatting.YELLOW),
					true);
			return ActionResult.FAIL;
		}
		MontureVies.rename(world, sp, mount, n);
		stack.decrementUnlessCreative(1, sp);
		return ActionResult.SUCCESS;
	}

	// ------------------------------------------------------------------ le lien

	/** Des points de lien pour son propriétaire (une monture qui s'attache) ; rend les cœurs gagnés. */
	int gain(ServerWorld world, double amount, String reason) {
		UUID o = mount.owner();
		MontureFiche f = mount.fiche();
		MontureSettings ms = ConfigManager.server().montures;
		if (o == null || f == null || !ms.lien || !MontureNourriture.seLie(f) || !(amount > 0)) {
			return 0;
		}
		int got = MontureData.get(world.getServer()).addBond(o, mount.ficheId(), amount, ms.lienCoeurs);
		bondDirty = true;
		lienSeen = Integer.MIN_VALUE;
		refreshLien(world, ms, f);
		if (got > 0) {
			heartsGained += got;
			long now = world.getTime();
			if (c.signalTime() == now) {
				heartCueAt = now + HEART_CUE_DELAY; // après le repas, la caresse : leur geste d'abord, puis le cœur
			} else {
				c.signal(MontureSignal.COEUR, Double.NaN, now);
			}
			MontureVies.heart(world, mount, o, coeurs, reason);
		}
		return got;
	}

	/** Le lien et le nom relus (les données ont changé, ou toutes les deux secondes). */
	void refreshLien(ServerWorld world, MontureSettings ms, MontureFiche f) {
		int v = MontureData.version();
		if (v == lienSeen && --lienRefresh > 0) {
			return;
		}
		lienSeen = v;
		lienRefresh = 40;
		UUID o = mount.owner();
		MontureLiens.Lien l = o == null ? null : MontureData.get(world.getServer()).lien(o, mount.ficheId());
		nom = l == null ? "" : l.nom();
		boolean bonds = MontureNourriture.seLie(f);
		coeurs = l == null || !bonds ? 0 : l.coeurs();
		level = l == null || !bonds ? 0f : (float) l.bond.level(ms.lienCoeurs);
	}

	// ------------------------------------------------------------------ la destination

	/** La destination de son propriétaire dans ce monde (relue quand elle change), ou null. */
	@Nullable
	MontureData.Destination destination(ServerWorld world, MontureSettings ms) {
		UUID o = mount.owner();
		if (o == null || !ms.destination) {
			return null;
		}
		int v = MontureData.version();
		if (v != destSeen || --destRefresh <= 0) {
			destSeen = v;
			destRefresh = 20;
			dest = MontureData.get(world.getServer()).destination(o);
		}
		MontureData.Destination d = dest;
		return d != null && d.dimension().equals(world.getRegistryKey().getValue().toString()) ? d : null;
	}

	// ------------------------------------------------------------------ outils

	/** Son avant (le nez de la bête de tête) dans le monde : {x, z}. */
	double[] nose(MontureMotion m) {
		MontureMotion.Params p = m.params();
		if (noseShape != p) {
			noseShape = p;
			double z = 0.5;
			for (double[] b : p.boxes) {
				z = Math.max(z, b[5]);
			}
			noseZ = z;
		}
		double[] w = m.pose().toWorld(0, 0, noseZ);
		return new double[] {w[0], w[2]};
	}

	/** Où est un point vu d'elle (degrés, + à gauche). */
	double look(MontureMotion m, double x, double z) {
		double[] n = nose(m);
		return HorseFear.lookYaw(n[0], n[1], m.yaw, x, z);
	}

	private static MontureMotion.Input target(MontureMotion.Input in, double target) {
		return new MontureMotion.Input(target, 0, in.steer(), in.driver(), in.jump());
	}

	/** L'entrée ralentie par la frayeur (l'accélérateur devient une vitesse visée le temps de l'écart). */
	private static MontureMotion.Input slowed(MontureMotion.Input in, double k, MontureMotion m) {
		if (Double.isFinite(in.target())) {
			return in.target() > 0 ? target(in, in.target() * k) : in;
		}
		if (in.driver() && in.throttle() > 0) {
			return target(in, m.currentTop() * k);
		}
		return in;
	}
}
