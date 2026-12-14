package fr.medievalships.core.monture;

import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanCall;
import fr.medievalships.core.caravan.CaravanRouteAssist;

/**
 * 1.54.8 (R13) : la fuite d'un animal effrayé sans cavalier (le principe « Zelda »), en Java pur (JUnit), côté serveur, un tick
 * à la fois : il détale à l'opposé de la menace, quelques blocs, puis s'arrête et se calme ; ensuite {@link MontureCompagnon}
 * le ramène vers son maître (par l'appel du sifflet), ou il attend là s'il n'en a pas.
 *
 * <ul>
 * <li><b>Par le sol</b>, en contournant ce qui le gêne comme l'appel ({@link CaravanRouteAssist#chooseHeading} : un mur, un
 * arbre, l'eau profonde, la lave, un à-pic arrêtent un rayon ; un cap choisi tous les {@value #CAP_TICKS} ticks, depuis
 * l'opposé de la menace). Aucun chemin : il reste où il est (acculé). Le mouvement garde ses propres règles (l'eau profonde
 * et le bord d'un à-pic l'arrêtent, comme en conduite) : arrêté {@value #BLOQUEE_TICKS} ticks, la fuite finit là.</li>
 * <li><b>Bornée</b> : au plus {@link Bornes#distance} blocs de là où elle a commencé et {@link Bornes#ticks} ticks au galop ;
 * jamais plus loin de son maître que la portée du sifflet moins {@value #MARGE_SIFFLET} blocs ; elle cesse de galoper assez
 * tôt pour s'arrêter sur son élan à la borne (le freinage du mouvement, {@link MontureMotion#brake}) ; les cœurs du lien
 * raccourcissent la fuite et le calme ({@link MontureLiens#courage}).</li>
 * <li><b>L'allure</b> : le galop (sa course) ; au pas le temps de faire volte-face (plus de {@value #VOLTE} degrés à
 * tourner).</li>
 * </ul>
 *
 * <p>Seulement un animal ({@link #fuit}) : les bêtes d'une attelée ont peur, mais le véhicule ne part pas avec elles (elles se
 * cabrent dans leurs traits, docs/MONTURES.md, « La fuite ») ; une autonome n'a jamais peur.
 */
public final class MontureFuite {
	/** Les valeurs par défaut des réglages : la distance (blocs) et la durée (secondes) de la fuite, le temps de se calmer (secondes). */
	public static final double DISTANCE = 12, SECONDES = 5, CALME = 3;
	/** Jamais plus loin de son maître que la portée du sifflet moins tant de blocs. */
	public static final double MARGE_SIFFLET = 8;
	/** Plus que tant de degrés à tourner : elle fait volte-face au pas. */
	public static final double VOLTE = 60;
	/** Arrêtée par quelque chose (le mouvement) tant de ticks de suite : la fuite finit là. */
	public static final int BLOQUEE_TICKS = 6;
	/** Le cap de fuite est choisi de nouveau tous les tant de ticks. */
	public static final int CAP_TICKS = MontureCompagnon.CAP_TICKS;
	/** La menace plus près que tant de blocs de son avant (sur elle) : elle fuit droit devant. */
	public static final double SUR_ELLE = 0.75;

	/** Où en est la fuite. */
	public enum Phase {
		/** Elle détale. */
		FUIT,
		/** Arrêtée, elle se calme. */
		SE_CALME,
		/** Calmée : la fuite est finie. */
		FINIE
	}

	/** Pourquoi elle a cessé de détaler. */
	public enum Fin {
		EN_COURS,
		/** La distance de la fuite est faite. */
		LOIN,
		/** Le temps de la fuite est passé. */
		LONGTEMPS,
		/** Elle sortirait de la portée du sifflet de son maître. */
		SIFFLET,
		/** Aucun chemin (un mur, l'eau profonde, un à-pic de tous côtés). */
		ACCULEE,
		/** Arrêtée par quelque chose (l'eau profonde, le bord d'un à-pic, un mur). */
		BLOQUEE
	}

	/** Les bornes d'une fuite : sa distance au plus (blocs), sa durée au plus (ticks), le temps de se calmer (ticks). */
	public record Bornes(double distance, int ticks, int calme) {
		/**
		 * Les bornes pour cette monture : celles de sa fiche ({@link MontureFiche#fuite}), sinon celles des réglages ; la distance
		 * et le calme multipliés par le courage du lien (1 sans cœur, 0,6 à cinq cœurs).
		 */
		public static Bornes of(MontureSettings s, MontureFiche f, int coeurs) {
			MontureFiche.Fuite own = f == null ? null : f.fuite();
			double d = own != null ? own.distance() : s.fuiteDistance;
			double sec = own != null ? own.secondes() : s.fuiteSecondes;
			double k = MontureLiens.courage(coeurs);
			return new Bornes(Math.max(0, d * k), (int) Math.round(Math.max(0, sec) * 20), (int) Math.round(Math.max(0, s.fuiteCalmeSecondes) * 20 * k));
		}

		/** Une fuite de moins d'un bloc ou d'aucun tick : pas de fuite. */
		public boolean nulle() {
			return !(distance >= 1) || ticks <= 0;
		}
	}

	/** Ce que la fuite demande ce tick : la vitesse à atteindre (blocs par tick), la direction (-1..1, + à droite), la phase. */
	public record Course(double target, double steer, Phase phase) {
		public boolean going() {
			return phase == Phase.FUIT;
		}
	}

	/** Une monture qui s'enfuit, effrayée : un animal (pas une attelée, jamais une autonome), la fuite permise, personne à bord. */
	public static boolean fuit(MontureFiche f, boolean enabled, boolean aboard) {
		return enabled && !aboard && f != null && f.sorte() == MontureFiche.Sorte.ANIMAL;
	}

	/** Le cap (lacet du monde) à l'opposé d'une menace vue de son avant ; la menace sur elle : droit devant. */
	public static double opposite(double hx, double hz, double yaw, double tx, double tz) {
		double dx = hx - tx, dz = hz - tz;
		if (!(Math.hypot(dx, dz) > SUR_ELLE)) {
			return ShipPose.wrapDegrees(yaw);
		}
		return ShipPose.yawOf(dx, dz);
	}

	private final CaravanRouteAssist avoid = new CaravanRouteAssist();
	private final Bornes bornes;
	private final double x0, z0;
	private double away;
	private Phase phase = Phase.FUIT;
	private Fin fin = Fin.EN_COURS;
	private int ticks, calme, blockedTicks, capScan;
	private double cap = Double.NaN, lastMaster = Double.NaN, gone;

	/**
	 * Une fuite commence.
	 *
	 * @param hx,hz l'avant de la monture (le nez)
	 * @param tx,tz la menace (le monstre, l'explosion, l'éclair, le feu, celui qui l'a frappée)
	 */
	public MontureFuite(double hx, double hz, double yaw, double tx, double tz, Bornes b) {
		bornes = b;
		x0 = hx;
		z0 = hz;
		away = opposite(hx, hz, yaw, tx, tz);
	}

	/** Une nouvelle frayeur pendant qu'elle détale : elle fuit maintenant celle-ci (sans aller plus loin ni plus longtemps). */
	public void reviser(double hx, double hz, double yaw, double tx, double tz) {
		away = opposite(hx, hz, yaw, tx, tz);
		capScan = 0;
	}

	/**
	 * Un tick.
	 *
	 * @param hx,hz  l'avant de la monture
	 * @param hy     le sol sous elle
	 * @param master son maître est là (en ligne, dans ce monde, à portée du sifflet)
	 * @param px,pz  son maître
	 * @param range  la portée du sifflet (avec le lien)
	 * @param gallop la vitesse de la fuite (blocs par tick : sa course), {@code walk} pour faire volte-face
	 * @param speed  sa vitesse (blocs par tick) et {@code brake} son freinage (blocs par tick, chaque tick) : elle cesse de
	 *               galoper à sa distance d'arrêt de la borne
	 * @param blocked le mouvement l'a arrêtée au dernier tick
	 * @param probe  le sol devant (null : droit à l'opposé de la menace)
	 */
	public Course tick(double hx, double hz, double hy, double yaw, boolean master, double px, double pz, double range, double gallop, double walk,
			double speed, double brake, boolean blocked, CaravanRouteAssist.Probe probe) {
		switch (phase) {
			case FUIT -> {
				ticks++;
				gone = Math.hypot(hx - x0, hz - z0);
				blockedTicks = blocked ? blockedTicks + 1 : 0;
				double stop = arret(speed, brake);
				double dm = master ? Math.hypot(px - hx, pz - hz) : Double.NaN;
				double limit = Math.max(CaravanCall.ARRIVE + 2, range - MARGE_SIFFLET);
				Fin f = Fin.EN_COURS;
				if (gone + stop >= bornes.distance) {
					f = Fin.LOIN;
				} else if (ticks > bornes.ticks) {
					f = Fin.LONGTEMPS;
				} else if (master && Double.isFinite(lastMaster) && dm > lastMaster + 1e-6 && dm + stop >= limit) {
					f = Fin.SIFFLET; // elle s'en éloignerait encore : elle s'arrête à portée de son sifflet
				} else if (blockedTicks >= BLOQUEE_TICKS) {
					f = Fin.BLOQUEE;
				}
				lastMaster = dm;
				if (f == Fin.EN_COURS) {
					if (probe == null) {
						cap = away;
					} else if (--capScan <= 0 || Double.isNaN(cap)) {
						cap = avoid.chooseHeading(probe, hx, hz, hy, yaw, away);
						capScan = CAP_TICKS;
						if (Double.isNaN(cap)) {
							f = Fin.ACCULEE;
						}
					}
				}
				if (f != Fin.EN_COURS) {
					fin = f;
					phase = bornes.calme > 0 ? Phase.SE_CALME : Phase.FINIE;
					return new Course(0, 0, phase);
				}
				double diff = ShipPose.wrapDegrees(cap - yaw);
				double steer = Math.max(-1, Math.min(1, diff / CaravanRouteAssist.FULL_STEER));
				double target = Math.abs(diff) > VOLTE ? Math.min(walk, gallop) : gallop;
				return new Course(Math.max(0, target), steer, Phase.FUIT);
			}
			case SE_CALME -> {
				if (++calme >= bornes.calme) {
					phase = Phase.FINIE;
				}
				return new Course(0, 0, phase);
			}
			default -> {
				return new Course(0, 0, Phase.FINIE);
			}
		}
	}

	/** La distance (blocs) qu'il lui faut pour s'arrêter, à cette vitesse et à ce freinage. */
	public static double arret(double speed, double brake) {
		return speed > 0 && brake > 1e-9 && Double.isFinite(speed) ? speed * speed / (2 * brake) : 0;
	}

	public Phase phase() {
		return phase;
	}

	/** Pourquoi elle a cessé de détaler ({@link Fin#EN_COURS} tant qu'elle détale). */
	public Fin fin() {
		return fin;
	}

	public Bornes bornes() {
		return bornes;
	}

	/** Le cap à l'opposé de la menace (lacet du monde). */
	public double away() {
		return away;
	}

	/** Le cap suivi (NaN : pas encore choisi). */
	public double cap() {
		return cap;
	}

	/** Les ticks passés à détaler. */
	public int ticks() {
		return ticks;
	}

	/** La distance (blocs) de son avant à là où la fuite a commencé, au dernier tick où elle détalait. */
	public double gone() {
		return gone;
	}

	/** Là où la fuite a commencé (son avant) : {x, z}. */
	public double[] origin() {
		return new double[] {x0, z0};
	}
}
