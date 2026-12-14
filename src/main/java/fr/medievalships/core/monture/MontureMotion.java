package fr.medievalships.core.monture;

import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

import fr.medievalships.core.ShipPose;
import fr.medievalships.core.caravan.CaravanMotion;

/**
 * 1.50.0 (équipe F) : le mouvement d'une monture, côté serveur, en Java pur (testé sans Minecraft) : vitesse et inertie
 * selon la propulsion, virage, marches, gravité, collisions avec le monde par boîtes orientées (la monture, et pour un
 * véhicule attelé chacun de ses animaux, raides à leur place), arrêt au bord d'un à-pic et devant l'eau profonde, petit saut
 * des animaux agiles. Repris des caravanes ({@link CaravanMotion}) : la même interface du monde
 * ({@link CaravanMotion.Terrain}), la même façon de monter une marche à la fois et de ne jamais traverser un bloc.
 *
 * <p>Le pivot : un animal tourne autour de son centre, un véhicule autour de son essieu arrière (sa remorque d'animaux
 * balaie le virage comme un vrai attelage). Unités : blocs, ticks, degrés ; lacet Minecraft ; repère local +z vers l'avant,
 * +x à gauche.
 */
public final class MontureMotion {
	/** Les valeurs du mouvement d'une monture (vitesses en blocs par tick). */
	public static final class Params {
		public double walk = 0.2, top = 0.4, accel = 0.0075, reverse = 0.1, turn = 6.0;
		public double step = 1.0, climbRate = 0.5, gravity = 0.08, maxFall = 1.5, cliff = 3.0, jumpSpeed = 0.46;
		public boolean vehicle;
		/** Le véhicule peut-il tourner sur place (des animaux le tirent) ? */
		public boolean pivotInPlace;
		public boolean jump;
		/** Le z local du pivot (essieu arrière d'un véhicule, centre d'un animal ; {@link MontureMotion#pivotZ}). */
		public double pivotZ;
		public MontureFiche.Propulsion propulsion = MontureFiche.Propulsion.AUCUNE;
		/** Ticks pour monter en pression (vapeur). */
		public double pressureTicks = 120;
		/** 1.51.0 (Z) : le plafond d'un élan (blocs/tick : {@code montures.vitesseMax}) ; l'élan ne le dépasse jamais. */
		public double ceiling = MontureFiche.VITESSE_MAX / 20.0;
		/** Les boîtes locales {x1, y1, z1, x2, y2, z2} (y depuis le sol) et les points de sol {x, z}. */
		public final List<double[]> boxes = new ArrayList<>();
		public final List<double[]> probes = new ArrayList<>();

		/**
		 * Les valeurs d'une fiche : ses vitesses réglées ({@link MontureSettings#vitesse}), ses boîtes (la sienne d'après sa
		 * taille et la longueur de son modèle ; ses animaux à leurs places), son pivot.
		 *
		 * @param animal la fiche et le modèle de l'animal attelé (null : aucun)
		 */
		public static Params of(MontureFiche f, MontureFiche.Vitesse v, MontureModelInfo info, MontureFiche animal, MontureModelInfo animalInfo,
				MontureSettings s) {
			Params p = new Params();
			p.walk = v.pas() / 20.0;
			p.top = v.course() / 20.0;
			p.accel = v.acceleration() / 400.0;
			p.reverse = v.recul() / 20.0;
			p.turn = v.virage();
			p.step = f.pasHauteur();
			p.vehicle = f.sorte().vehicule();
			p.pivotInPlace = f.sorte() == MontureFiche.Sorte.ATTELE || f.allure() == MontureFiche.Allure.PATINS;
			p.jump = f.allure().agile() && (s == null || s.sauter);
			p.propulsion = f.propulsion();
			p.pressureTicks = (s == null ? 6.0 : s.vapeurMontee) * 20.0;
			p.ceiling = Math.min(MontureFiche.VITESSE_MAX, s == null || !Double.isFinite(s.vitesseMax) ? MontureFiche.VITESSE_MAX : s.vitesseMax) / 20.0;
			// 1.54.0 (R) : la boîte du corps, sans les brancards ni le timon (le timon entre la caisse et les bêtes n'a pas de
			// boîte : personne ne se cogne à une monture, et ses points de sol feraient monter la caisse sur une marche sous lui)
			double[] b = info.bodyBounds();
			double cz = (b[2] + b[5]) / 2;
			double len = bodyLength(f, info);
			double hw = f.largeur() / 2;
			p.addBox(-hw, 0, cz - len / 2, hw, f.hauteur(), cz + len / 2);
			p.pivotZ = pivotZ(f, info);
			if (animal != null && f.animaux() > 0) {
				MontureModelInfo ai = animalInfo != null ? animalInfo : MontureModelInfo.fallback(animal);
				double alen = bodyLength(animal, ai);
				double[] ab = ai.bounds();
				double acz = (ab[2] + ab[5]) / 2;
				double ahw = animal.largeur() / 2;
				for (double[] pos : animalPositions(f, info)) {
					p.addBox(pos[0] - ahw, pos[1], pos[2] + acz - alen / 2, pos[0] + ahw, pos[1] + animal.hauteur(), pos[2] + acz + alen / 2);
				}
			}
			return p;
		}

		/** Ajoute une boîte et ses points de sol (les quatre coins un peu en dedans, et le centre). */
		public void addBox(double x1, double y1, double z1, double x2, double y2, double z2) {
			boxes.add(new double[] {x1, y1, z1, x2, y2, z2});
			double ix = Math.min(0.15, (x2 - x1) / 4), iz = Math.min(0.15, (z2 - z1) / 4);
			probes.add(new double[] {x1 + ix, z1 + iz});
			probes.add(new double[] {x2 - ix, z1 + iz});
			probes.add(new double[] {x1 + ix, z2 - iz});
			probes.add(new double[] {x2 - ix, z2 - iz});
			probes.add(new double[] {(x1 + x2) / 2, (z1 + z2) / 2});
		}
	}

	/**
	 * La longueur de la boîte d'une monture : celle de son modèle, bornée (la queue d'un raptor n'allonge pas tout) ; 1.54.0 :
	 * sans les brancards ni le timon ({@link MontureModelInfo#bodyLength}).
	 */
	public static double bodyLength(MontureFiche f, MontureModelInfo info) {
		double len = info.bodyLength();
		double w = f.largeur();
		if (!(len > 0.3)) {
			len = f.sorte().vehicule() ? Math.max(2.0, w * 1.6) : Math.max(1.2, w * 1.8);
		}
		return f.sorte().vehicule() ? Math.min(len, 14.0) : Math.max(0.6, Math.min(len, Math.max(w * 2.6, 1.0)));
	}

	/**
	 * 1.54.0 (équipe R) : le z local du pivot, autour duquel la monture tourne (le point qui ne glisse pas de côté) :
	 * <ul>
	 * <li>un véhicule à roues : son essieu arrière ({@link MontureModelInfo#rearAxleZ} : l'essieu arrière de quatre roues,
	 * l'essieu unique d'une charrette, la roue arrière d'une moto), là où ses roues fixes roulent sans glisser ;</li>
	 * <li>un véhicule à patins : l'ancienne règle (le centre moins 28 % de la longueur) prise sur ses patins seuls ;</li>
	 * <li>sinon l'ancienne règle sur la boîte du corps (sans brancards) ; un animal : le centre de son corps.</li>
	 * </ul>
	 * Ni les brancards ni le timon n'y entrent : il ne bouge pas quand on les allonge.
	 */
	public static double pivotZ(MontureFiche f, MontureModelInfo info) {
		double[] b = info.bodyBounds();
		double cz = (b[2] + b[5]) / 2;
		if (!f.sorte().vehicule()) {
			return cz;
		}
		double[] skid = info.skidSpan();
		if (f.allure() == MontureFiche.Allure.PATINS && skid != null && skid[1] - skid[0] > 0.3) {
			return (skid[0] + skid[1]) / 2 - (skid[1] - skid[0]) * PIVOT_BACK;
		}
		double axle = info.rearAxleZ();
		if (Double.isFinite(axle) && axle > b[2] - 0.5 && axle < b[5] + 0.5) {
			return axle;
		}
		return cz - bodyLength(f, info) * PIVOT_BACK;
	}

	/** L'ancienne règle du pivot d'un véhicule (en repli) : le centre, moins cette part de sa longueur. */
	public static final double PIVOT_BACK = 0.28;

	/**
	 * 1.54.0 (équipe R, R5) : la distance (blocs) du centre du virage derrière les animaux attelés d'un véhicule : leur place
	 * ({@link #animalPositions}, la première ; ils vont par paires de front) moins le pivot du véhicule ({@link #pivotZ},
	 * son essieu arrière). Leurs pieds la lisent : un animal attelé tourne avec son véhicule, autour de ce pivot. 0 sans
	 * animal (ou s'il était derrière le pivot).
	 */
	public static double animalTurnPivot(MontureFiche f, MontureModelInfo info) {
		List<double[]> pos = animalPositions(f, info);
		return pos.isEmpty() ? 0 : Math.max(0, pos.get(0)[2] - pivotZ(f, info));
	}

	/**
	 * Où se tient chaque animal d'un véhicule attelé, dans le repère local du jeu (blocs, +z vers l'avant) : les positions de
	 * la fiche (repère Blockbench en blocs : avant vers -Z), complétées par les repères {@code hitch_<n>} du modèle, puis par
	 * une place par défaut devant le véhicule.
	 */
	public static List<double[]> animalPositions(MontureFiche f, MontureModelInfo info) {
		List<double[]> out = new ArrayList<>();
		int n = f.animaux();
		if (n <= 0) {
			return out;
		}
		List<double[]> fiche = f.attelage().positions();
		List<double[]> hitches = new ArrayList<>(info.hitches().values());
		double[] b = info.bounds();
		for (int i = 0; i < n; i++) {
			if (i < fiche.size()) {
				double[] p = fiche.get(i);
				out.add(new double[] {-p[0], p[1], -p[2]});
			} else if (i < hitches.size()) {
				out.add(hitches.get(i).clone());
			} else {
				double side = n > 1 ? (i % 2 == 0 ? 0.7 : -0.7) : 0;
				out.add(new double[] {side, 0, b[5] + 1.6 + 2.2 * (i / 2)});
			}
		}
		return Collections.unmodifiableList(out);
	}

	/** Les commandes de ce tick : vitesse visée (blocs/tick, NaN : la manette), manette -1/0/1, direction -1..1 (+ à droite). */
	public record Input(double target, int throttle, double steer, boolean driver, boolean jump) {
		public static final Input NONE = new Input(Double.NaN, 0, 0, false, false);
	}

	private Params params;
	public double x, y, z;
	public float yaw;
	public double speed, vy;
	/** Ce tick : la distance signée parcourue, bloqué contre quelque chose, la force du choc (0..1). */
	public double travelled;
	public boolean blocked;
	public float impact;
	public boolean onGround = true;
	/** Le multiplicateur du terrain (traîneau) et la vitesse de pointe à la voile (blocs/tick, NaN : sans voile), posés par l'appelant. */
	public double terrainFactor = 1.0, sailTop = Double.NaN, sailFill;
	/** La pression de la chaudière (vapeur, 0..1), le régime (moteur, 0..1), l'effort (animal, 0..1). */
	public double pressure, rpm, effort;
	/** Le virage de ce tick (degrés, + à droite) et les ticks depuis le dernier saut. */
	public double turned;
	private int jumpCooldown;
	public int jumps;
	/**
	 * 1.51.0 (Z, le principe « Zelda ») : l'élan (éperons) multiplie la vitesse de pointe ({@link #spurFactor}, jamais au-delà
	 * de {@link Params#ceiling}, jamais en dessous de la pointe sans élan) et l'accélération ({@link #accelFactor}) ; 1 : rien.
	 */
	public double spurFactor = 1.0, accelFactor = 1.0;

	public MontureMotion(Params params) {
		this.params = params;
	}

	public Params params() {
		return params;
	}

	public void params(Params p) {
		this.params = p;
	}

	public void place(double x, double y, double z, float yaw) {
		this.x = x;
		this.y = y;
		this.z = z;
		this.yaw = yaw;
		speed = 0;
		vy = 0;
	}

	public ShipPose pose() {
		return new ShipPose(x, y, z, yaw);
	}

	/** Ce que la mécanique montre (0..1) : la pression, le régime, le remplissage de la voile ou l'effort de l'animal. */
	public double engine() {
		return switch (params.propulsion) {
			case VAPEUR -> pressure;
			case MOTEUR -> rpm;
			case VENT -> sailFill;
			default -> effort;
		};
	}

	/** La vitesse de pointe de ce tick (blocs/tick) : la propulsion, le terrain. */
	public double currentTop() {
		Params p = params;
		double f = Double.isFinite(terrainFactor) ? clamp(terrainFactor, 0.05, 2.0) : 1.0;
		double top = switch (p.propulsion) {
			case VAPEUR -> p.top * (0.25 + 0.75 * pressure);
			case VENT -> Double.isFinite(sailTop) ? Math.min(p.top, Math.max(0.01, sailTop)) : p.walk;
			default -> p.top;
		};
		top *= f;
		if (spurFactor > 1 && Double.isFinite(spurFactor)) {
			top = Math.max(top, Math.min(top * spurFactor, p.ceiling));
		}
		return top;
	}

	/**
	 * 1.51.0 (Z) : le virage de ce tick à pleine barre (degrés par tick) à la vitesse actuelle : le suivi des routes s'en sert
	 * pour prendre les courbes sur leur arc ({@code CaravanRoadFollow#steer}).
	 */
	public double steerRate() {
		Params p = params;
		double v = Math.abs(speed);
		if (p.vehicle) {
			double ref = Math.max(0.02, Math.min(p.walk, p.top * 0.5));
			return p.turn * Math.max(p.pivotInPlace ? 0.35 : 0.0, Math.min(1, v / ref));
		}
		return p.turn * (1 - 0.35 * Math.min(1, v / Math.max(0.01, p.top)));
	}

	/** 1.54.8 (R13) : le freinage (blocs par tick, à chaque tick) quand la vitesse demandée est nulle ({@link #tick}). */
	public double brake() {
		return Math.max(currentAccel() * 1.8, params.top / 25.0);
	}

	private double currentAccel() {
		Params p = params;
		double a = switch (p.propulsion) {
			case VAPEUR -> p.accel * (0.12 + 0.88 * pressure);
			case VENT -> p.accel * (0.35 + 0.65 * clamp(sailFill, 0, 1));
			default -> p.accel;
		};
		return accelFactor > 1 && Double.isFinite(accelFactor) ? a * Math.min(accelFactor, 4.0) : a;
	}

	// ------------------------------------------------------------------ tick

	public void tick(Input in, CaravanMotion.Terrain t) {
		Params p = params;
		blocked = false;
		impact = 0f;
		travelled = 0;
		turned = 0;
		if (jumpCooldown > 0) {
			jumpCooldown--;
		}
		propulsion(in);
		double top = currentTop(), acc = currentAccel(), back = p.reverse * (Double.isFinite(terrainFactor) ? clamp(terrainFactor, 0.05, 2.0) : 1.0);
		double brake = Math.max(acc * 1.8, p.top / 25.0), drag = Math.max(acc * 0.6, p.top / 60.0);
		if (!in.driver()) {
			speed = toward(speed, 0, brake);
		} else if (!Double.isNaN(in.target())) {
			double target = clamp(in.target(), -back, top);
			if (target > speed) {
				speed = speed < 0 ? Math.min(Math.min(target, 0), speed + brake) : Math.min(target, speed + acc);
			} else if (target < speed) {
				speed = speed > 0 ? Math.max(Math.max(target, 0), speed - (target > 0 ? drag : brake)) : Math.max(target, speed - acc * 0.6);
			}
		} else if (in.throttle() > 0) {
			speed = speed < 0 ? toward(speed, 0, brake) : speed > top ? toward(speed, top, drag) : Math.min(top, speed + acc);
		} else if (in.throttle() < 0) {
			speed = speed > 0 ? toward(speed, 0, brake) : speed < -back ? toward(speed, -back, drag) : Math.max(-back, speed - acc * 0.6);
		} else {
			speed = toward(speed, 0, drag);
		}
		// le virage
		double steer = in.driver() ? clamp(in.steer(), -1, 1) : 0;
		double rate = 0;
		if (steer != 0) {
			double v = Math.abs(speed);
			if (p.vehicle) {
				double ref = Math.max(0.02, Math.min(p.walk, p.top * 0.5));
				double moving = Math.min(1, v / ref);
				double inPlace = p.pivotInPlace ? 0.35 : 0.0;
				double dir = speed < -1e-3 ? -1 : 1;
				rate = steer * p.turn * Math.max(inPlace, moving) * (moving > inPlace ? dir : 1);
			} else {
				rate = steer * p.turn * (1 - 0.35 * Math.min(1, v / Math.max(0.01, p.top)));
			}
		}
		float newYaw = yaw + (float) rate;
		boolean moving = Math.abs(speed) > 1e-4, turning = Math.abs(rate) > 1e-4;
		double currentTopGround = groundTop(x, z, yaw, t);
		if (moving || turning) {
			double[] c = candidate(speed, newYaw);
			if (!fits(c, t, currentTopGround)) {
				double[] half = candidate(speed / 2, newYaw);
				if (moving && fits(half, t, currentTopGround)) {
					c = half;
					speed *= 0.5;
				} else if (!fits(new double[] {x, z, yaw, 0}, t, currentTopGround)) {
					// déjà dans quelque chose (un bloc posé dedans) : elle peut en sortir au lieu d'y rester collée
				} else {
					blocked = moving;
					impact = moving ? (float) Math.min(1.0, Math.abs(speed) / Math.max(0.01, p.top)) : 0f;
					speed = 0;
					double[] turn = turning ? candidate(0, newYaw) : null;
					c = turn != null && fits(turn, t, currentTopGround) ? turn : null;
				}
			}
			if (c != null) {
				turned = ShipPose.wrapDegrees(c[2] - yaw);
				x = c[0];
				z = c[1];
				yaw = (float) c[2];
				travelled = c[3];
			}
		}
		vertical(in, t);
	}

	/** La pression, le régime et l'effort de ce tick. */
	private void propulsion(Input in) {
		Params p = params;
		boolean asked = in.driver() && (in.throttle() != 0 || (!Double.isNaN(in.target()) && Math.abs(in.target()) > 1e-4));
		switch (p.propulsion) {
			case VAPEUR -> {
				double up = 1.0 / Math.max(10, p.pressureTicks);
				if (in.driver()) {
					pressure = Math.min(1, pressure + up * (asked ? 1.0 : 0.35));
				} else {
					pressure = Math.max(0, pressure - up / 3);
				}
			}
			case MOTEUR -> {
				double target = !in.driver() ? 0 : Math.max(0.15, Math.min(1, Math.abs(speed) / Math.max(0.01, p.top) + (asked ? 0.25 : 0)));
				rpm += (target - rpm) * 0.25;
			}
			default -> {
			}
		}
		double e = Math.min(1, Math.abs(speed) / Math.max(0.01, p.top) + (asked ? 0.2 : 0));
		effort += (e - effort) * 0.1;
	}

	/** La pose après avoir avancé le pivot de {@code v} et tourné vers {@code newYaw} : {x, z, yaw, parcouru}. */
	private double[] candidate(double v, float newYaw) {
		double pz = params.pivotZ;
		double c0 = Math.cos(Math.toRadians(yaw)), s0 = Math.sin(Math.toRadians(yaw));
		double px = x - pz * s0, pzw = z + pz * c0;
		double heading = yaw + ShipPose.wrapDegrees(newYaw - yaw) / 2.0;
		double npx = px + v * CaravanMotion.fx(heading), npz = pzw + v * CaravanMotion.fz(heading);
		double c1 = Math.cos(Math.toRadians(newYaw)), s1 = Math.sin(Math.toRadians(newYaw));
		double ox = npx + pz * s1, oz = npz - pz * c1;
		return new double[] {ox, oz, newYaw, v};
	}

	/** Le sol le plus haut sous les points d'une pose, cherché de 2,5 blocs au-dessus à 4 blocs sous elle ; -inf : aucun. */
	private double groundTop(double cx, double cz, double cyaw, CaravanMotion.Terrain t) {
		ShipPose pose = new ShipPose(cx, y, cz, cyaw);
		double top = Double.NEGATIVE_INFINITY;
		for (double[] pr : params.probes) {
			double[] w = pose.toWorld(pr[0], 0, pr[1]);
			double g = t.ground(w[0], w[2], y - 4, y + 2.5);
			if (!Double.isNaN(g)) {
				top = Math.max(top, g);
			}
		}
		return top;
	}

	/** La monture tient-elle dans cette pose : marches, à-pic, eau profonde, ses boîtes libres ? */
	private boolean fits(double[] c, CaravanMotion.Terrain t, double currentTop) {
		Params p = params;
		boolean moving = Math.abs(c[3]) > 1e-6;
		ShipPose pose = new ShipPose(c[0], y, c[1], c[2]);
		double top = Double.NEGATIVE_INFINITY;
		for (double[] pr : p.probes) {
			double[] w = pose.toWorld(pr[0], 0, pr[1]);
			double g = t.ground(w[0], w[2], y - 4, y + 2.5);
			if (Double.isNaN(g)) {
				continue;
			}
			if (t.deepWater(w[0], g, w[2])) {
				return false;
			}
			top = Math.max(top, g);
		}
		if (top > y + p.step + 1e-6) {
			return false; // plus haut qu'une marche : un mur
		}
		if (moving && top < y - p.cliff && currentTop >= y - p.cliff) {
			return false; // le bord d'un à-pic : elle s'arrête
		}
		double ny = top > y ? Math.min(top, y + p.climbRate) : y;
		ShipPose at = new ShipPose(c[0], ny, c[1], c[2]);
		double low = p.step + 0.02;
		for (double[] b : p.boxes) {
			if (!boxFree(t, at, b[0], Math.max(b[1], low), b[2], b[3], b[4] - 0.02, b[5])) {
				return false;
			}
		}
		return true;
	}

	/** Gravité, marches et saut. */
	private void vertical(Input in, CaravanMotion.Terrain t) {
		Params p = params;
		double top = groundTop(x, z, yaw, t);
		if (top > y + p.step) {
			top = y; // un bloc apparu sous elle : elle reste sur ce qu'il y a sous les autres points
		}
		boolean grounded = top >= y - 1e-3 && vy <= 0;
		if (grounded && in.driver() && in.jump() && p.jump && jumpCooldown == 0 && headRoom(t, p.jumpSpeed)) {
			vy = p.jumpSpeed;
			jumpCooldown = 12;
			jumps++;
			grounded = false;
		}
		if (vy > 0) {
			// en l'air, en montant : la tête ne traverse rien
			if (!headRoom(t, vy)) {
				vy = 0;
			} else {
				y += vy;
			}
			vy -= p.gravity;
			onGround = false;
			return;
		}
		if (grounded) {
			y = Math.min(top, y + p.climbRate);
			vy = 0;
			onGround = true;
		} else {
			vy = Math.max(vy - p.gravity, -p.maxFall);
			y = Math.max(top, y + vy);
			onGround = y <= top + 1e-9;
			if (onGround) {
				y = top;
				vy = 0;
			}
		}
	}

	/** Les boîtes libres {@code dy} plus haut ? */
	private boolean headRoom(CaravanMotion.Terrain t, double dy) {
		ShipPose at = new ShipPose(x, y + dy, z, yaw);
		double low = params.step + 0.02;
		for (double[] b : params.boxes) {
			if (!boxFree(t, at, b[0], Math.max(b[1], low), b[2], b[3], b[4] - 0.02, b[5])) {
				return false;
			}
		}
		return true;
	}

	/**
	 * Pose la monture sur le sol sous ses points (cherché de 2,5 blocs au-dessus de {@link #y} à 4 blocs dessous) et dit si
	 * elle peut s'y tenir : du sol, pas d'eau profonde, pas de marche de plus d'un pas, ses boîtes libres.
	 */
	public boolean settle(CaravanMotion.Terrain t) {
		double top = groundTop(x, z, yaw, t);
		if (top == Double.NEGATIVE_INFINITY) {
			return false;
		}
		y = top;
		vy = 0;
		speed = 0;
		ShipPose pose = pose();
		double lowest = Double.POSITIVE_INFINITY;
		for (double[] pr : params.probes) {
			double[] w = pose.toWorld(pr[0], 0, pr[1]);
			double g = t.ground(w[0], w[2], y - 4, y + 0.01);
			if (Double.isNaN(g) || t.deepWater(w[0], g, w[2])) {
				return false;
			}
			lowest = Math.min(lowest, g);
		}
		if (lowest < y - params.step - 0.01) {
			return false;
		}
		return fits(new double[] {x, z, yaw, 0}, t, top);
	}

	// ------------------------------------------------------------------ outils

	/**
	 * Une boîte orientée est-elle libre ? Sa boîte englobante d'abord (presque toujours libre en terrain dégagé), sinon
	 * cellule par cellule (un mur en biais ne l'arrête pas de loin), comme les caravanes.
	 */
	public static boolean boxFree(CaravanMotion.Terrain t, ShipPose pose, double x1, double y1, double z1, double x2, double y2, double z2) {
		if (y2 <= y1) {
			return true;
		}
		double[] bb = bounds(pose, x1, z1, x2, z2, 0);
		if (!t.solid(bb[0], pose.y() + y1, bb[1], bb[2], pose.y() + y2, bb[3])) {
			return true;
		}
		double cell = 0.6;
		int nx = Math.max(1, (int) Math.ceil((x2 - x1) / cell)), nz = Math.max(1, (int) Math.ceil((z2 - z1) / cell));
		double sx = (x2 - x1) / nx, sz = (z2 - z1) / nz;
		for (int i = 0; i < nx; i++) {
			for (int j = 0; j < nz; j++) {
				double[] cb = bounds(pose, x1 + i * sx, z1 + j * sz, x1 + (i + 1) * sx, z1 + (j + 1) * sz, 0.04);
				if (t.solid(cb[0], pose.y() + y1, cb[1], cb[2], pose.y() + y2, cb[3])) {
					return false;
				}
			}
		}
		return true;
	}

	private static double[] bounds(ShipPose pose, double x1, double z1, double x2, double z2, double shrink) {
		double minX = Double.MAX_VALUE, minZ = Double.MAX_VALUE, maxX = -Double.MAX_VALUE, maxZ = -Double.MAX_VALUE;
		double[][] corners = {{x1 + shrink, z1 + shrink}, {x2 - shrink, z1 + shrink}, {x1 + shrink, z2 - shrink}, {x2 - shrink, z2 - shrink}};
		for (double[] c : corners) {
			double[] w = pose.toWorld(c[0], 0, c[1]);
			minX = Math.min(minX, w[0]);
			minZ = Math.min(minZ, w[2]);
			maxX = Math.max(maxX, w[0]);
			maxZ = Math.max(maxZ, w[2]);
		}
		return new double[] {minX, minZ, maxX, maxZ};
	}

	/**
	 * Le facteur de vitesse du traîneau sous ses points : la moyenne des facteurs de la fiche (neige, glace, ailleurs) selon
	 * ce qu'il y a sous chacun.
	 */
	public static double sledFactor(MontureFiche.Terrain t, int snow, int ice, int other) {
		if (t == null) {
			return 1.0;
		}
		int n = snow + ice + other;
		if (n <= 0) {
			return t.ailleurs();
		}
		return (snow * t.neige() + ice * t.glace() + other * t.ailleurs()) / n;
	}

	private static double toward(double v, double target, double step) {
		return v > target ? Math.max(target, v - step) : Math.min(target, v + step);
	}

	private static double clamp(double v, double lo, double hi) {
		return Math.max(lo, Math.min(hi, v));
	}
}
