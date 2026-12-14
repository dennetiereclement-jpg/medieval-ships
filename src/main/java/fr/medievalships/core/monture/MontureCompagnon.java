package fr.medievalships.core.monture;

import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCall;
import fr.medievalships.core.caravan.CaravanFollow;
import fr.medievalships.core.caravan.CaravanFord;
import fr.medievalships.core.caravan.CaravanMotion;
import fr.medievalships.core.caravan.CaravanRoadFollow;
import fr.medievalships.core.caravan.CaravanRouteAssist;
import fr.medievalships.core.caravan.CaravanSlope;
import fr.medievalships.core.caravan.CaravanSpurs;
import fr.medievalships.core.caravan.HorseCare;
import fr.medievalships.core.caravan.HorseFear;

/**
 * 1.51.0 (équipe Z) : le principe « Zelda » d'une monture, côté serveur, en Java pur (JUnit) : un objet par monture, une
 * méthode par moment du tick. Tout est fait des classes des caravanes, telles quelles ({@link CaravanSpurs},
 * {@link CaravanRoadFollow}, {@link CaravanCall}, {@link CaravanFollow}, {@link CaravanRouteAssist}, {@link HorseFear},
 * {@link CaravanSlope}, {@link CaravanFord}, {@link HorseCare}) : la colle ({@code MontureEntity}) ne fait que lire le monde
 * et appliquer ce qui est rendu.
 *
 * <ul>
 * <li><b>conduite</b> ({@link #conduire}) : l'élan au palier rapide (Sprint), sa réserve de crans, le refus quand il n'y en a
 * plus ; la route suivie seule quand le conducteur ne tourne pas ;</li>
 * <li><b>appel</b> ({@link #appeler}, {@link #appelTick}) : la monture accourt par le sol vers son maître, en contournant ce
 * qui la gêne ({@link CaravanRouteAssist#chooseHeading}) ; bloquée ou perdue, la colle la fait reparaître près de lui ;</li>
 * <li><b>suis-moi</b> ({@link #suivre}, {@link #suiviTick}) : deux coups de sifflet, elle suit son maître à pied ;</li>
 * <li><b>peur</b> ({@link #monstre}, {@link #sursaut}, {@link #coup}) : les animaux et les bêtes d'attelage seulement ;</li>
 * <li><b>fuite</b> (1.54.8, R13 : {@link #fuir}, {@link #fuiteTick}) : un animal effrayé sans cavalier détale à l'opposé de la
 * menace ({@link MontureFuite}), se calme, puis revient vers son maître (un appel discret), ou attend s'il n'en a pas ; le
 * sifflet ou une caresse le calment aussitôt ;</li>
 * <li><b>soins</b> ({@link #caresser}, {@link #manger}) : la caresse qui calme, le repas qui rend des crans ;</li>
 * <li><b>terrain</b> ({@link #terrain}) : les pentes et les gués ;</li>
 * <li><b>signal</b> ({@link #signal}) : la dernière réaction, envoyée aux clients (geste, voix, particules).</li>
 * </ul>
 */
public final class MontureCompagnon {
	/** Au-delà de cette distance (blocs), la monture appelée galope au lieu de trotter. */
	public static final double GALOP_AU_DELA = 24;
	/** En deçà de cette distance du maître (blocs), plus de contournement : droit sur lui. */
	public static final double CONTOURNE_AU_DELA = 8;
	/** Le contournement : un cap choisi tous les tant de ticks, et suivi s'il s'écarte de plus que tant de degrés du droit chemin. */
	public static final int CAP_TICKS = 10;
	public static final double CAP_ECART = 7.5;
	/** Le multiplicateur de l'élan selon la sorte (un attelé est plus lourd ; le vent plus capricieux). */
	public static final double ELAN_ANIMAL = 1.0, ELAN_ATTELE = 0.85, ELAN_VAPEUR = 1.0, ELAN_MOTEUR = 1.0, ELAN_VENT = 0.9;
	/** La surpression d'un élan à vapeur (pression ajoutée, 0..1). */
	public static final double SURPRESSION = 0.3;

	public final CaravanSpurs spurs = new CaravanSpurs();
	public final CaravanRoadFollow road = new CaravanRoadFollow();
	public final HorseFear fear = new HorseFear();
	public final CaravanSlope slope = new CaravanSlope();
	public final CaravanRouteAssist route = new CaravanRouteAssist();
	private final CaravanRouteAssist avoid = new CaravanRouteAssist();
	private CaravanCall call;
	private CaravanFollow follow;
	private int capScan;
	private double cap = Double.NaN;

	private MontureSignal signal = MontureSignal.AUCUN;
	private double signalLook = Double.NaN;
	private long signalTime = Long.MIN_VALUE;
	private int serial;
	private long refusedAt = -1, lastPet = Long.MIN_VALUE, lastMeal = Long.MIN_VALUE;
	private int still;
	private double fordShare;
	/** 1.54.8 (R13) : la fuite en cours (null : aucune), ce qu'elle reprendra une fois calmée, l'appel en cours est son retour. */
	private MontureFuite fuite;
	private Reprise reprise = Reprise.RETOUR;
	private boolean retour;

	/** Ce qu'une monture calmée reprend, son maître là : le retour (un appel discret), l'appel du sifflet, le suivi. */
	private enum Reprise {
		RETOUR, APPEL, SUIVI
	}

	/** Les compteurs (le test en jeu). */
	public int elans, refus, routeTicks, appels, arrivees, rejoints, suivis, frayeurs, sursauts, caresses, calmes, repas, bloques;
	/** 1.54.8 (R13) : coups reçus (sursauts), fuites, retours vers le maître, fuites calmées par le sifflet ou une caresse. */
	public int coups, fuites, retours, apaisees;

	// ------------------------------------------------------------------ le signal

	/** Une réaction (vue et entendue par les clients) : son genre, où elle regarde (degrés, + à gauche ; NaN : devant). */
	public void signal(MontureSignal s, double look, long now) {
		if (s == null || s == MontureSignal.AUCUN) {
			return;
		}
		signal = s;
		signalLook = look;
		signalTime = now;
		serial++;
	}

	public MontureSignal signal() {
		return signal;
	}

	/** Le signal empaqueté ({@link MontureSignal#cue}) : le genre et le regard. */
	public int cue() {
		return MontureSignal.cue(signal, MontureSignal.look(signalLook));
	}

	/** L'instant du dernier signal (ticks du monde ; {@link Long#MIN_VALUE} : aucun). */
	public long signalTime() {
		return signalTime;
	}

	/** Combien de signaux depuis la création (deux signaux du même genre au même tick n'en font qu'un pour les clients). */
	public int serial() {
		return serial;
	}

	// ------------------------------------------------------------------ la conduite

	/** Ce que la conduite rend pour ce tick : la direction (-1..1, + à droite), le facteur de la vitesse demandée, l'événement de l'élan. */
	public record Conduite(double steer, double factor, CaravanSpurs.Event event) {
	}

	/** Le multiplicateur de l'élan d'une fiche ({@link #ELAN_ANIMAL}...). */
	public static double elan(MontureFiche f) {
		if (f == null) {
			return 1;
		}
		return switch (f.sorte()) {
			case ANIMAL -> ELAN_ANIMAL;
			case ATTELE -> ELAN_ATTELE;
			case AUTONOME -> switch (f.propulsion()) {
				case VAPEUR -> ELAN_VAPEUR;
				case MOTEUR -> ELAN_MOTEUR;
				case VENT -> ELAN_VENT;
				default -> ELAN_ATTELE;
			};
		};
	}

	/** Les crans d'élan de cette monture : ceux des réglages, plus ceux du lien (pas pour un autonome : il ne s'attache pas). */
	public void configure(MontureSettings s, MontureFiche f, int coeurs) {
		int extra = s.lien && MontureNourriture.seLie(f) ? MontureLiens.cransEnPlus(coeurs) : 0;
		spurs.configure(s.eperons, extra);
	}

	/** La durée de recharge d'un cran (ticks), plus courte avec le lien (4 cœurs). */
	public static int recharge(MontureSettings s, MontureFiche f, int coeurs) {
		double k = s.lien && MontureNourriture.seLie(f) ? MontureLiens.recharge(coeurs) : 1;
		return CaravanSpurs.ticks(s.eperonRecharge * k);
	}

	/**
	 * Un tick avec son conducteur : l'élan, puis la route suivie (le conducteur ne tourne pas). Pose aussi l'élan sur le
	 * mouvement ({@link MontureMotion#spurFactor}, {@link MontureMotion#accelFactor}) : la vitesse de pointe le permet, sous le
	 * plafond.
	 *
	 * @param sprint    Sprint pressé depuis le dernier tick
	 * @param galloping au palier rapide
	 * @param manual    la direction du conducteur (-1, 0, 1)
	 * @param map       les routes autour (null : aucune)
	 * @param hx        l'avant de la monture (le nez de la bête de tête), x
	 * @param hz        l'avant, z
	 */
	public Conduite conduire(MontureFiche f, MontureSettings s, int coeurs, boolean sprint, boolean galloping, int manual, MontureMotion m,
			CaravanRoadFollow.RoadMap map, double hx, double hz, long now) {
		configure(s, f, coeurs);
		CaravanSpurs.Event e = spurs.tick(sprint, galloping, CaravanSpurs.ticks(s.eperonSecondes), recharge(s, f, coeurs));
		if (e == CaravanSpurs.Event.SPUR) {
			elans++;
			signal(MontureSignal.EPERON, Double.NaN, now);
			switch (f.propulsion()) {
				case VAPEUR -> m.pressure = Math.min(1, m.pressure + SURPRESSION); // la surpression : la soupape crache
				case MOTEUR -> m.rpm = 1; // le coup d'accélérateur
				default -> {
				}
			}
		} else if (e == CaravanSpurs.Event.REFUSE) {
			refus++;
			refusedAt = now;
			signal(MontureSignal.REFUS, Double.NaN, now);
		}
		double boost = s.eperonBoost * elan(f);
		double spur = spurs.speedFactor(boost);
		m.spurFactor = Math.max(1, spur);
		m.accelFactor = spurs.boosting() ? CaravanSpurs.SPUR_ACCEL : 1;
		double turn = road.steer(s.suivreRoutes, manual, m.speed, m.steerRate(), map, hx, hz, m.yaw);
		if (road.following()) {
			routeTicks++;
		}
		return new Conduite(turn, spur * road.speedFactor(), e);
	}

	/** Un tick sans conducteur : la route oubliée, pas d'élan ; les crans reviennent. */
	public void sansConducteur(MontureFiche f, MontureSettings s, int coeurs, MontureMotion m) {
		road.reset();
		configure(s, f, coeurs);
		spurs.tick(false, false, CaravanSpurs.ticks(s.eperonSecondes), recharge(s, f, coeurs));
		m.spurFactor = 1;
		m.accelFactor = 1;
	}

	// ------------------------------------------------------------------ l'appel et le suis-moi

	/** Un pas d'appel ou de suivi : la vitesse à atteindre, la direction (-1..1), où il en est, la distance au maître. */
	public record Pas(double target, double steer, Status status, double distance, boolean stopped) {
		public boolean going() {
			return status == Status.GOING;
		}
	}

	/** Où en est un appel ou un suivi. */
	public enum Status {
		/** Le suivi attend (le maître est près). */
		WAITING,
		GOING,
		/** Arrivée près du maître (l'appel s'arrête). */
		ARRIVED,
		/** Bloquée en chemin. */
		BLOCKED,
		/** Le maître est trop loin. */
		LOST
	}

	/** Le maître siffle : elle vient (un suivi en cours s'arrête ; une fuite aussi : elle se calme). */
	public void appeler(long now, double look) {
		apaiser();
		retour = false;
		call = new CaravanCall();
		follow = null;
		cap = Double.NaN;
		capScan = 0;
		appels++;
		signal(MontureSignal.APPEL, look, now);
	}

	public boolean appelee() {
		return call != null;
	}

	/** Deux coups de sifflet : elle suit son maître (un appel en cours s'arrête ; une fuite aussi). */
	public void suivre(long now, double look) {
		apaiser();
		retour = false;
		follow = new CaravanFollow();
		call = null;
		cap = Double.NaN;
		capScan = 0;
		suivis++;
		signal(MontureSignal.SUIS_MOI, look, now);
	}

	public boolean suit() {
		return follow != null;
	}

	/** L'appel, le suivi et la fuite oubliés (un conducteur monte, elle est renvoyée, son maître s'en va). */
	public void oublier() {
		call = null;
		follow = null;
		cap = Double.NaN;
		fuite = null;
		reprise = Reprise.RETOUR;
		retour = false;
	}

	/** Le point d'origine que {@link CaravanCall} attend (son « poitrail » est {@link CaravanCall#CHEST} devant) pour un avant donné. */
	static double[] origine(double hx, double hz, double yaw) {
		return new double[] {hx - CaravanCall.CHEST * CaravanMotion.fx(yaw), hz - CaravanCall.CHEST * CaravanMotion.fz(yaw)};
	}

	/** La distance de l'avant de la monture à un point (son maître). */
	public static double distance(double hx, double hz, double px, double pz) {
		return Math.hypot(px - hx, pz - hz);
	}

	/**
	 * Un tick d'appel.
	 *
	 * @param hx,hz  l'avant de la monture (le nez de la bête de tête)
	 * @param hy     le sol sous elle
	 * @param px,pz  son maître
	 * @param trot   la vitesse d'un appel (blocs par tick), {@code gallop} au-delà de {@link #GALOP_AU_DELA}, {@code walk} pour
	 *               tourner et arriver
	 * @param range  la portée du sifflet (au-delà, plus {@link CaravanCall#LOST_MARGIN} : perdue)
	 * @param probe  le sol devant (null : droit sur lui)
	 */
	public Pas appelTick(double hx, double hz, double hy, double yaw, double px, double pz, double trot, double gallop, double walk, boolean blocked,
			double range, CaravanRouteAssist.Probe probe, long now) {
		CaravanCall c = call;
		if (c == null) {
			return new Pas(0, 0, Status.ARRIVED, Double.NaN, false);
		}
		double[] o = origine(hx, hz, yaw);
		double d = CaravanCall.distance(o[0], o[1], yaw, px, pz);
		CaravanCall.Order order = c.tick(o[0], o[1], yaw, px, pz, d > GALOP_AU_DELA ? Math.max(trot, gallop) : trot, walk, blocked, range);
		Status st = switch (order.status()) {
			case GOING -> Status.GOING;
			case ARRIVED -> Status.ARRIVED;
			case BLOCKED -> Status.BLOCKED;
			case LOST -> Status.LOST;
		};
		if (st != Status.GOING) {
			call = null;
			cap = Double.NaN;
			if (st == Status.ARRIVED) {
				arrivees++;
				signal(MontureSignal.ARRIVEE, Double.NaN, now);
			} else if (st == Status.BLOCKED) {
				bloques++;
			}
			return new Pas(0, 0, st, order.distance(), false);
		}
		double[] adj = contourner(hx, hz, hy, yaw, px, pz, order.distance(), order.target(), order.steer(), walk, probe);
		return new Pas(adj[0], adj[1], Status.GOING, order.distance(), false);
	}

	/** Un tick de suivi (comme {@link #appelTick}, aux distances de {@code p}). */
	public Pas suiviTick(double hx, double hz, double hy, double yaw, double px, double pz, double trot, double walk, double speed, boolean blocked,
			CaravanFollow.Params p, CaravanRouteAssist.Probe probe, long now) {
		CaravanFollow f = follow;
		if (f == null) {
			return new Pas(0, 0, Status.WAITING, Double.NaN, false);
		}
		double[] o = origine(hx, hz, yaw);
		CaravanFollow.Order order = f.tick(o[0], o[1], yaw, px, pz, trot, walk, speed, blocked, p);
		switch (order.status()) {
			case LOST -> {
				follow = null;
				return new Pas(0, 0, Status.LOST, order.distance(), false);
			}
			case BLOCKED -> {
				follow = null;
				bloques++;
				return new Pas(0, 0, Status.BLOCKED, order.distance(), false);
			}
			case WAITING -> {
				return new Pas(0, 0, Status.WAITING, order.distance(), order.stopped());
			}
			default -> {
				double[] adj = contourner(hx, hz, hy, yaw, px, pz, order.distance(), order.target(), order.steer(), walk, probe);
				return new Pas(adj[0], adj[1], Status.GOING, order.distance(), false);
			}
		}
	}

	/**
	 * Le contournement : loin de son maître, tous les {@link #CAP_TICKS} ticks, le premier cap dégagé depuis sa direction
	 * ({@link CaravanRouteAssist#chooseHeading}) ; s'il s'écarte du droit chemin, elle le suit (au pas dans un virage serré).
	 * Rend {vitesse, direction}.
	 */
	double[] contourner(double hx, double hz, double hy, double yaw, double px, double pz, double distance, double target, double steer, double walk,
			CaravanRouteAssist.Probe probe) {
		if (probe == null || !(distance > CONTOURNE_AU_DELA)) {
			cap = Double.NaN;
			return new double[] {target, steer};
		}
		double bearing = ShipPose.yawOf(px - hx, pz - hz);
		if (--capScan <= 0 || Double.isNaN(cap)) {
			cap = avoid.chooseHeading(probe, hx, hz, hy, yaw, bearing);
			capScan = CAP_TICKS;
		}
		if (Double.isNaN(cap) || Math.abs(ShipPose.wrapDegrees(cap - bearing)) <= CAP_ECART) {
			return new double[] {target, steer};
		}
		double diff = ShipPose.wrapDegrees(cap - yaw);
		double s = Math.max(-1, Math.min(1, diff / CaravanRouteAssist.FULL_STEER));
		return new double[] {Math.abs(diff) > CaravanCall.SHARP_TURN ? Math.min(target, walk) : target, s};
	}

	/** Le cap de contournement suivi (NaN : droit sur le maître ; le test). */
	public double cap() {
		return cap;
	}

	/**
	 * Ce que fait un coup de sifflet, comme pour une caravane ({@link CaravanCall#outcome}) ; {@code rejoindre} : trop loin ou
	 * dans un autre monde, elle reparaît près de lui ({@link Rejoindre#REPARAIT}) au lieu de rester où elle est.
	 */
	public enum Rejoindre {
		VIENT, DEJA_LA, REPARAIT, TROP_LOIN, AUCUNE, A_BORD, DESACTIVE
	}

	public static Rejoindre siffle(boolean enabled, boolean summoned, boolean sameWorld, boolean aboard, double distance, double range,
			boolean rejoindre) {
		CaravanCall.Outcome o = CaravanCall.outcome(enabled, summoned, sameWorld, aboard, distance, range);
		return switch (o) {
			case DISABLED -> Rejoindre.DESACTIVE;
			case NONE -> Rejoindre.AUCUNE;
			case ABOARD -> Rejoindre.A_BORD;
			case ALREADY_HERE -> Rejoindre.DEJA_LA;
			case COMING -> Rejoindre.VIENT;
			case TOO_FAR -> rejoindre && !aboard ? Rejoindre.REPARAIT : Rejoindre.TROP_LOIN; // jamais avec quelqu'un à bord
			default -> Rejoindre.TROP_LOIN;
		};
	}

	/** Une monture bloquée ou perdue en chemin : elle reparaît près de son maître (réglage {@code siffletRejoindre}) ? */
	public static boolean reparait(Status st, boolean rejoindre) {
		return rejoindre && (st == Status.BLOCKED || st == Status.LOST);
	}

	/** La vitesse d'un appel (blocs par tick) : le pas de course moyen, plus vif avec le lien (2 cœurs). */
	public static double trot(MontureFiche.Vitesse v, int coeurs, double terrain) {
		return (v.pas() + v.course()) / 40.0 * MontureLiens.accourt(coeurs) * terrain;
	}

	/** La vitesse d'un appel lointain (blocs par tick) : la course (jamais au-delà, même avec le lien). */
	public static double galop(MontureFiche.Vitesse v, double terrain) {
		return v.course() / 20.0 * terrain;
	}

	// ------------------------------------------------------------------ la peur

	/** Les montures qui ont peur : les animaux et les attelés (leurs bêtes) ; jamais un autonome. */
	public static boolean craintive(MontureFiche f) {
		return f != null && f.sorte() != MontureFiche.Sorte.AUTONOME;
	}

	/**
	 * Les monstres près d'elle : celui qui l'effraie maintenant (l'id), ou -1. Elle a peur de jour comme de nuit, à l'arrêt
	 * comme en marche ; moins loin avec le lien ({@link MontureLiens#courage}). Effrayée : elle se cabre ({@link MontureSignal#PEUR},
	 * tournée vers le monstre) et ralentit un instant.
	 *
	 * @param looks où est chaque monstre vu d'elle (degrés, + à gauche)
	 */
	public int monstre(long now, boolean enabled, double speed, int[] ids, double[] distances, double[] looks, int count, double range, int coeurs) {
		int id = fear.monster(now, enabled, true, Math.max(Math.abs(speed), HorseFear.MOVING), ids, distances, count, range * MontureLiens.courage(coeurs));
		if (id >= 0) {
			frayeurs++;
			double look = Double.NaN;
			for (int i = 0; i < count && i < ids.length; i++) {
				if (ids[i] == id) {
					look = looks != null && i < looks.length ? looks[i] : Double.NaN;
				}
			}
			fear.blast(now, true, 0, 1); // elle se cabre : le ralentissement
			signal(MontureSignal.PEUR, look, now);
		}
		return id;
	}

	/**
	 * Une explosion, un feu, un éclair à {@code distance} blocs : vrai si elle fait un écart ({@link MontureSignal#ECART} ;
	 * l'éclair : {@link MontureSignal#PEUR}).
	 */
	public boolean sursaut(long now, boolean enabled, double distance, double range, int coeurs, double look, boolean cabre) {
		if (!fear.blast(now, enabled, distance, range * MontureLiens.courage(coeurs))) {
			return false;
		}
		sursauts++;
		signal(cabre ? MontureSignal.PEUR : MontureSignal.ECART, look, now);
		return true;
	}

	/**
	 * 1.54.8 (R13) : un coup reçu (un joueur la frappe, un coup porté par quelqu'un) : vrai si elle se cabre
	 * ({@link MontureSignal#PEUR}, tournée vers lui ; pas pendant le plein d'un autre écart).
	 */
	public boolean coup(long now, boolean enabled, double look) {
		if (!fear.blast(now, enabled, 0, 1)) {
			return false;
		}
		coups++;
		signal(MontureSignal.PEUR, look, now);
		return true;
	}

	/** Le facteur de la vitesse demandée par la frayeur (1 : aucune), adouci par le lien. */
	public double peur(int coeurs) {
		return MontureLiens.frayeur(fear.speedFactor(), coeurs);
	}

	/** La frayeur de cet instant (0..1 : le creux du ralentissement), synchronisée pour le geste. */
	public double frayeur() {
		return Math.max(0, Math.min(1, (1 - fear.speedFactor()) / (1 - HorseFear.SHY_FACTOR)));
	}

	// ------------------------------------------------------------------ la fuite (1.54.8, R13)

	/**
	 * Effrayée sans cavalier (un animal : la colle le vérifie, {@link MontureFuite#fuit}) : elle s'enfuit à l'opposé de la menace
	 * ({@code tx, tz}). Un appel ou un suivi en cours est suspendu, et repris une fois calmée ; une nouvelle frayeur pendant
	 * qu'elle détale la détourne de la nouvelle menace (sans aller plus loin) ; pendant qu'elle se calme ou revient, elle
	 * repart. Vrai si une fuite commence.
	 *
	 * @param hx,hz l'avant de la monture (le nez)
	 */
	public boolean fuir(double hx, double hz, double yaw, double tx, double tz, MontureFuite.Bornes b) {
		if (b == null || b.nulle()) {
			return false;
		}
		if (fuite != null && fuite.phase() == MontureFuite.Phase.FUIT) {
			fuite.reviser(hx, hz, yaw, tx, tz);
			return false;
		}
		if (fuite == null) {
			reprise = follow != null ? Reprise.SUIVI : call != null && !retour ? Reprise.APPEL : Reprise.RETOUR;
		}
		call = null;
		follow = null;
		retour = false;
		cap = Double.NaN;
		capScan = 0;
		fuite = new MontureFuite(hx, hz, yaw, tx, tz, b);
		fuites++;
		return true;
	}

	/** Elle fuit (elle détale, ou s'est arrêtée pour se calmer). */
	public boolean enFuite() {
		return fuite != null;
	}

	/** Elle détale (pas encore arrêtée) : le client lui donne la tête haute ({@link MontureSignal#fleeing}). */
	public boolean fuyante() {
		return fuite != null && fuite.phase() == MontureFuite.Phase.FUIT;
	}

	/** La fuite en cours (null : aucune ; le test). */
	public MontureFuite fuite() {
		return fuite;
	}

	/** L'appel en cours est son retour après une fuite : rien n'est dit à l'arrivée ; bloquée ou perdue, elle attend où elle est. */
	public boolean retour() {
		return retour && call != null;
	}

	/**
	 * Un tick de fuite : {@link Status#GOING}, elle détale (la vitesse, la direction) ; {@link Status#WAITING}, arrêtée, elle se
	 * calme (en s'arrêtant, elle s'ébroue : {@link MontureSignal#ARRET}) ; {@link Status#ARRIVED}, calmée, la fuite est finie :
	 * son maître là ({@code master}), elle revient vers lui (le suivi ou l'appel qu'elle avait, sinon un appel discret :
	 * {@link #retour}), en le cherchant du regard ({@link MontureSignal#APPEL}) ; sinon elle attend où elle est.
	 *
	 * @see MontureFuite#tick
	 */
	public Pas fuiteTick(double hx, double hz, double hy, double yaw, boolean master, double px, double pz, double range, double gallop, double walk,
			double speed, double brake, boolean blocked, CaravanRouteAssist.Probe probe, long now) {
		MontureFuite f = fuite;
		if (f == null) {
			return new Pas(0, 0, Status.ARRIVED, Double.NaN, true);
		}
		double d = master ? distance(hx, hz, px, pz) : Double.NaN;
		MontureFuite.Phase before = f.phase();
		MontureFuite.Course o = f.tick(hx, hz, hy, yaw, master, px, pz, range, gallop, walk, speed, brake, blocked, probe);
		if (o.going()) {
			return new Pas(o.target(), o.steer(), Status.GOING, d, false);
		}
		if (before == MontureFuite.Phase.FUIT) {
			signal(MontureSignal.ARRET, Double.NaN, now); // elle s'arrête et s'ébroue
		}
		if (o.phase() != MontureFuite.Phase.FINIE) {
			return new Pas(0, 0, Status.WAITING, d, true);
		}
		fuite = null;
		if (master) {
			switch (reprise) {
				case SUIVI -> follow = new CaravanFollow();
				case APPEL -> call = new CaravanCall();
				default -> {
					call = new CaravanCall();
					retour = true;
				}
			}
			cap = Double.NaN;
			capScan = 0;
			retours++;
			signal(MontureSignal.APPEL, HorseFear.lookYaw(hx, hz, yaw, px, pz), now);
		}
		reprise = Reprise.RETOUR;
		return new Pas(0, 0, Status.ARRIVED, d, true);
	}

	/** Le sifflet, une caresse : la fuite cesse aussitôt ; vrai si elle fuyait. */
	public boolean apaiser() {
		if (fuite == null) {
			return false;
		}
		fuite = null;
		reprise = Reprise.RETOUR;
		apaisees++;
		return true;
	}

	// ------------------------------------------------------------------ les soins

	/** Ce que fait une caresse. */
	public enum Caresse {
		/** Trop tôt après la dernière. */
		TROP_TOT,
		/** Une caresse : le lien grandit. */
		FLATTE,
		/** Juste après un refus, pendant une frayeur ou une fuite : elle se calme (le prochain cran revient deux fois plus vite). */
		CALME
	}

	public Caresse caresser(long now, double cooldownSeconds, double look) {
		if (!HorseCare.ready(now, lastPet, HorseCare.ticks(cooldownSeconds))) {
			return Caresse.TROP_TOT;
		}
		lastPet = now;
		caresses++;
		boolean afraid = fear.shying() || fuite != null;
		if (HorseCare.calms(now, refusedAt) || afraid) {
			refusedAt = -1;
			spurs.hasten();
			fear.reset();
			apaiser(); // 1.54.8 (R13) : la fuite cesse là ; son maître est à côté d'elle
			calmes++;
			signal(MontureSignal.CALME, look, now);
			return Caresse.CALME;
		}
		signal(MontureSignal.FLATTE, look, now);
		return Caresse.FLATTE;
	}

	/** Ce que fait un repas : il n'en veut pas (pas sa nourriture), il n'a pas faim (trop tôt), ou il mange (et les crans rendus). */
	public record Repas(Etat etat, MontureNourriture.Repas repas, int crans) {
		public enum Etat {
			NON, PAS_FAIM, MANGE
		}
	}

	public Repas manger(MontureFiche f, MontureFiche animal, String item, long now, double cooldownSeconds, double look) {
		MontureNourriture.Repas r = MontureNourriture.repas(f, animal, item);
		if (r == null) {
			return new Repas(Repas.Etat.NON, null, 0);
		}
		if (!HorseCare.ready(now, lastMeal, HorseCare.ticks(cooldownSeconds))) {
			return new Repas(Repas.Etat.PAS_FAIM, r, 0);
		}
		lastMeal = now;
		repas++;
		int n = MontureNourriture.nourrir(spurs, r);
		signal(MontureSignal.MANGE, look, now);
		return new Repas(Repas.Etat.MANGE, r, n);
	}

	/** Le dernier refus de l'élan (ticks ; -1 : aucun). */
	public long refusedAt() {
		return refusedAt;
	}

	// ------------------------------------------------------------------ le terrain

	/**
	 * Le facteur du terrain de ce tick : la pente (lissée, sur la hauteur et la distance parcourue) et le gué (la part de ses
	 * points de sol dans une eau peu profonde).
	 *
	 * @param wet   ses points de sol dans l'eau peu profonde
	 * @param total ses points de sol
	 */
	public double terrain(MontureSettings s, double height, double travelled, int wet, int total) {
		slope.update(height, travelled);
		fordShare = total > 0 ? Math.max(0, Math.min(1, wet / (double) total)) : 0;
		double k = 1;
		if (s.pentes) {
			k *= slope.speedFactor(s.pentesRalentissement);
		}
		if (s.gues) {
			k *= CaravanFord.speedFactor(fordShare, s.guesVitesse);
		}
		return k;
	}

	/** La part dans l'eau (0..1) au dernier {@link #terrain}. */
	public double gue() {
		return fordShare;
	}

	// ------------------------------------------------------------------ le repos

	/** Un tick : les ticks passés immobile (à l'arrêt, ni appelée, ni en suivi, ni en fuite). */
	public int repos(double speed) {
		still = Math.abs(speed) < 0.005 && call == null && fuite == null && (follow == null || !follow.going()) ? still + 1 : 0;
		return still;
	}
}
