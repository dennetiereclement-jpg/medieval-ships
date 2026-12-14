package fr.medievalships.client.model;

import java.util.List;

import fr.medievalships.core.monture.MontureFiche;

/**
 * 1.53.0 (équipe R) : un véhicule sur le vrai sol, lu sur son modèle : ses appuis sont ses roues {@code wheel_*} (le sol sous
 * chacune mesuré sur toute la largeur de son cercle : une roue monte sur le nez d'une marche avant que son moyeu y soit), les
 * deux bouts de chaque patin {@code skid_*}, et pour une charrette à un seul essieu son attelage ({@code hitch_*} : là où se
 * tient l'animal, dont le poitrail porte les brancards). Chaque image :
 *
 * <ul>
 * <li>{@link #measure} : le sol sous chaque appui (le rendu le mesure comme pour les pattes, {@link MontureAllure.Sol}) ;</li>
 * <li>{@link #advance} : chaque appui suit son sol (vite en montant, avec la gravité en descendant), le châssis se pose sur le
 * plan des appuis sans qu'aucune roue ne s'enfonce, la roue qui ne touche plus descend sur sa course (2,4 px au plus), la
 * caisse suit le châssis sur un ressort amorti (petit rebond sur une marche), et chaque roue tourne exactement du chemin que
 * fait son point de contact (la roue extérieure d'un virage plus que l'intérieure, la pente comprise) : rien ne dépend du
 * nombre d'images par seconde ;</li>
 * <li>{@link #terrainPose} : le châssis posé, pour le rendu (même forme que celle des animaux) ; la pose ({@link MontureRig})
 * lit le reste : la course des roues, la direction des roues avant tirée du vrai virage, les brancards ou le timon qui vont
 * chercher le poitrail des animaux ({@link MontureRig.State#hitchLift}).</li>
 * </ul>
 * Sans mesure ({@link MontureRig.State#terrain} faux), rien ne change : la pose d'avant. Java pur, rien n'est alloué par image
 * (la mémoire de chaque véhicule, {@link Caisse}, est faite une fois).
 */
public final class MontureRoues {
	/** Les appuis au plus. */
	public static final int MAX = 10;
	/** Le tangage et le roulis que le sol peut donner au châssis (degrés). */
	static final double PITCH_T = 45, ROLL_T = 28;
	/**
	 * Où chercher le sol sous un véhicule (blocs, sous et au-dessus de lui) : plus bas que sous une patte, car la hauteur de
	 * l'entité suit le plus haut de ses points de sol, ses animaux compris (l'attelage monte une pente devant la caisse), comme
	 * elle le cherche elle-même (4 blocs dessous).
	 */
	public static final double GROUND_DOWN = 4.0, GROUND_UP = 1.2;
	/** La course d'une roue ou d'un patin sous le châssis (px : le contrat des os déplacés, 2,5 au plus). */
	static final double TRAVEL = 2.4;
	/** Ce qu'une roue peut s'enfoncer sans que le châssis se relève (blocs : un demi-pixel). */
	static final double SINK = 0.03;
	/** La gravité d'une roue qui tombe d'une marche (blocs/s², celle du jeu) et la vitesse à laquelle une roue monte (s). */
	static final double GRAVITY = 30, RISE_TAU = 0.01;
	/** Le ressort de la caisse : fréquences (Hz), amortissements, débattements (degrés, degrés, px). */
	static final double SPRING_HZ_PITCH = 1.8, SPRING_HZ_ROLL = 2.1, SPRING_HZ_Y = 2.6, SPRING_ZETA = 0.38, BODY_PITCH = 3, BODY_ROLL = 3, BODY_Y = 1.2;
	/** Le plus grand angle que les brancards prennent pour aller chercher l'animal (degrés ; le contrat : 20). */
	static final double SHAFT_MAX = 18;
	/** Le plus grand angle d'un patin sur le châssis (degrés). */
	static final double SKID_MAX = 12;

	/** Blocs → px (16 / l'échelle de la fiche) et l'échelle. */
	final double k16, k;
	/** Les appuis : place (blocs, repère du véhicule : x à gauche, z devant), rayon (roue ; 0 sinon). */
	final int n;
	final double[] x = new double[MAX], z = new double[MAX], r = new double[MAX];
	/** Par appui : la roue (indice dans la liste du rig) ou -1, le patin ou -1. */
	final int[] wheelOf = new int[MAX], skidOf = new int[MAX];
	/** L'appui de l'attelage (une charrette à un essieu) : son indice, -1 sinon. */
	final int hitch;
	/** Les roues sont-elles en ligne (la moto : pas de roulis pris du sol) ; le châssis peut-il tanguer ? */
	final boolean inline, pitchFree;
	/** Par roue du rig : son appui (-1 : aucun), son rayon (blocs), la direction qui la porte (-1 : aucune). */
	final int[] wheelSupport, wheelSteer;
	final double[] wheelRadius;
	/** Par patin du rig : ses appuis avant et arrière (-1), son pivot (z, blocs). */
	final int[] skidFront, skidBack;
	final double[] skidPivotZ;
	/** Par os de direction : son pivot (x, z ; blocs). */
	final double[] steerX, steerZ;
	/** Par brancard : son bout (x, y, z ; blocs) et sa longueur devant son pivot (blocs ; 0 : pas de bout lu). */
	final double[][] shaftTip;
	final double[] shaftLen;
	/** La caisse sur son ressort (pas si une roue est portée par la caisse : la moto) et son pivot (z, blocs). */
	final boolean bodySpring;
	final double bodyZ;

	MontureRoues(MontureFiche fiche, List<BbModel.Bone> wheels, double[] radius, List<BbModel.Bone> skids, List<BbModel.Bone> steers,
			List<BbModel.Bone> shafts, BbModel.Bone body, List<BbModel.Bone> hitches) {
		k = Double.isFinite(fiche.echelle()) && fiche.echelle() > 0 ? fiche.echelle() : 1;
		k16 = 16.0 / k;
		int m = 0;
		wheelSupport = new int[wheels.size()];
		wheelSteer = new int[wheels.size()];
		wheelRadius = new double[wheels.size()];
		for (int i = 0; i < wheels.size(); i++) {
			BbModel.Bone w = wheels.get(i);
			wheelRadius[i] = radius[i];
			wheelSupport[i] = -1;
			wheelSteer[i] = -1;
			for (BbModel.Bone a = w.parent(); a != null; a = a.parent()) {
				int si = steers.indexOf(a);
				if (si >= 0) {
					wheelSteer[i] = si;
					break;
				}
			}
			if (m < MAX - 1) {
				wheelSupport[i] = m;
				x[m] = -w.origin[0] / 16.0 * k;
				z[m] = -w.origin[2] / 16.0 * k;
				r[m] = radius[i];
				wheelOf[m] = i;
				skidOf[m] = -1;
				m++;
			}
		}
		skidFront = new int[skids.size()];
		skidBack = new int[skids.size()];
		skidPivotZ = new double[skids.size()];
		double[] box = new double[5];
		for (int j = 0; j < skids.size(); j++) {
			BbModel.Bone sk = skids.get(j);
			skidFront[j] = skidBack[j] = -1;
			skidPivotZ[j] = -sk.origin[2] / 16.0 * k;
			// le bas du patin : ses sommets à un pixel de son point le plus bas (la spatule relevée n'en est pas)
			box[0] = Double.MAX_VALUE;
			low(sk, box, Double.NaN);
			if (box[0] == Double.MAX_VALUE || m > MAX - 2) {
				continue;
			}
			double floor = box[0];
			box[0] = Double.MAX_VALUE;
			box[1] = Double.MAX_VALUE;
			box[2] = -Double.MAX_VALUE;
			box[3] = Double.MAX_VALUE;
			box[4] = -Double.MAX_VALUE;
			low(sk, box, floor + 1.0);
			double zf = -box[1] / 16.0 * k, zb = -box[2] / 16.0 * k, xs = -(box[3] + box[4]) / 32.0 * k;
			double inset = 0.15 * (zf - zb);
			for (int e = 0; e < 2; e++) {
				x[m] = xs;
				z[m] = e == 0 ? zf - inset : zb + inset;
				r[m] = 0;
				wheelOf[m] = -1;
				skidOf[m] = j;
				if (e == 0) {
					skidFront[j] = m;
				} else {
					skidBack[j] = m;
				}
				m++;
			}
		}
		// en ligne (la moto) ; un seul essieu (la charrette) : l'attelage porte l'avant
		double xLo = Double.MAX_VALUE, xHi = -Double.MAX_VALUE, zLo = Double.MAX_VALUE, zHi = -Double.MAX_VALUE;
		for (int i = 0; i < m; i++) {
			xLo = Math.min(xLo, x[i]);
			xHi = Math.max(xHi, x[i]);
			zLo = Math.min(zLo, z[i]);
			zHi = Math.max(zHi, z[i]);
		}
		inline = m > 0 && xHi - xLo < 0.15;
		boolean oneAxle = m >= 2 && zHi - zLo < 0.15 && !inline;
		int h = -1;
		if (oneAxle && !hitches.isEmpty() && m < MAX) {
			double hx = 0, hz = 0;
			for (BbModel.Bone b : hitches) {
				hx += -b.origin[0] / 16.0 * k;
				hz += -b.origin[2] / 16.0 * k;
			}
			hx /= hitches.size();
			hz /= hitches.size();
			if (Math.abs(hz - zLo) > 0.3) {
				h = m;
				x[m] = hx;
				z[m] = hz;
				r[m] = 0;
				wheelOf[m] = -1;
				skidOf[m] = -1;
				m++;
			}
		}
		hitch = h;
		n = m;
		pitchFree = m > 0 && (zHi - zLo >= 0.15 || h >= 0);
		steerX = new double[steers.size()];
		steerZ = new double[steers.size()];
		for (int i = 0; i < steers.size(); i++) {
			steerX[i] = -steers.get(i).origin[0] / 16.0 * k;
			steerZ[i] = -steers.get(i).origin[2] / 16.0 * k;
		}
		shaftTip = new double[shafts.size()][];
		shaftLen = new double[shafts.size()];
		for (int i = 0; i < shafts.size(); i++) {
			BbModel.Bone s = shafts.get(i);
			double[] tip = new double[] {0, 0, -Double.MAX_VALUE, 0};
			front(s, tip);
			double pz = -s.origin[2] / 16.0 * k;
			if (tip[3] > 0) {
				double tz = tip[2];
				shaftTip[i] = new double[] {tip[0] / tip[3], tip[1] / tip[3], tz};
				shaftLen[i] = tz - pz;
			} else {
				shaftTip[i] = new double[] {0, 0, pz};
			}
		}
		boolean carried = false;
		for (BbModel.Bone w : wheels) {
			carried |= descends(w, body);
		}
		for (BbModel.Bone sk : skids) {
			carried |= descends(sk, body);
		}
		bodySpring = body != null && !carried;
		bodyZ = body == null ? 0 : -body.origin[2] / 16.0 * k;
	}

	/** Le nombre d'appuis lus (les essais). */
	public int supports() {
		return n;
	}

	/** Cet appui est-il l'attelage d'une charrette à un essieu (les essais) ? */
	public boolean isHitch(int i) {
		return i == hitch;
	}

	private static boolean descends(BbModel.Bone b, BbModel.Bone a) {
		if (a == null) {
			return false;
		}
		for (BbModel.Bone p = b.parent(); p != null; p = p.parent()) {
			if (p == a) {
				return true;
			}
		}
		return false;
	}

	/** Le bas d'un os et de ses enfants (px Blockbench) : {minY, minZ, maxZ, minX, maxX} des sommets sous {@code below} (NaN : tous). */
	private static void low(BbModel.Bone b, double[] out, double below) {
		for (BbModel.Quad q : b.quads) {
			for (int c = 0; c < 4; c++) {
				double vx = q.pos[c * 3], vy = q.pos[c * 3 + 1], vz = q.pos[c * 3 + 2];
				if (!Double.isNaN(below) && vy > below) {
					continue;
				}
				out[0] = Math.min(out[0], vy);
				if (!Double.isNaN(below)) {
					out[1] = Math.min(out[1], vz);
					out[2] = Math.max(out[2], vz);
					out[3] = Math.min(out[3], vx);
					out[4] = Math.max(out[4], vx);
				}
			}
		}
		for (BbModel.Bone c : b.children) {
			low(c, out, below);
		}
	}

	/** Le bout avant d'un os et de ses enfants (blocs) : {Σx, Σy, z le plus avant, nombre} des sommets à un demi-pixel de l'avant. */
	private void front(BbModel.Bone b, double[] tip) {
		for (BbModel.Quad q : b.quads) {
			for (int c = 0; c < 4; c++) {
				double vz = -q.pos[c * 3 + 2] / 16.0 * k;
				double vx = -q.pos[c * 3] / 16.0 * k, vy = q.pos[c * 3 + 1] / 16.0 * k;
				if (vz > tip[2] + 0.5 / k16) {
					tip[0] = vx;
					tip[1] = vy;
					tip[2] = vz;
					tip[3] = 1;
				} else if (vz > tip[2] - 0.5 / k16) {
					tip[0] += vx;
					tip[1] += vy;
					tip[3]++;
				}
			}
		}
		for (BbModel.Bone c : b.children) {
			front(c, tip);
		}
	}

	// ------------------------------------------------------------------ la mémoire d'un véhicule

	/** Un véhicule d'une image à l'autre ({@link MontureRig.State#caisse}) : propre à chaque véhicule, jamais copié. */
	public static final class Caisse {
		MontureRoues of;
		boolean actif;
		double lastTime = Double.NaN, lastDist, lastYaw = Double.NaN;
		/** Par appui : le sol mesuré (blocs, monde ; NaN : rien), le sol suivi et sa vitesse de chute, la course de la roue (blocs). */
		double[] meas = new double[0], g = new double[0], gv = new double[0], drop = new double[0], prev = new double[0], first = new double[0];
		/** Par appui : où son sol a été mesuré (blocs, repère du véhicule : le moyeu déplacé par le châssis penché). */
		double[] mx = new double[0], mz = new double[0];
		boolean[] has = new boolean[0];
		/** Par roue du rig : l'angle cumulé (degrés). */
		double[] spin = new double[0];
		/** Le châssis : tangage, roulis (degrés), hauteur à l'aplomb du centre (blocs, monde). */
		double pitch, roll, cw;
		/** La caisse sur son ressort : tangage, roulis, hauteur (monde) et leurs vitesses ; ce qu'elle a de plus que le châssis. */
		final double[] spr = new double[6];
		double bodyPitch, bodyRoll, bodyY;
		/** Le plan des appuis (tangage, roulis : degrés) : calcul. */
		final double[] fit = new double[2];

		/** Rempli par {@link MontureRoues#advance} pour ce modèle ? */
		boolean on(MontureRoues r) {
			return actif && of == r;
		}

		/** Le tangage et le roulis du châssis (degrés), la caisse en plus (degrés, px) : les sons, les essais. */
		public double pitch() {
			return pitch;
		}

		public double roll() {
			return roll;
		}

		public double bodyPitch() {
			return bodyPitch;
		}

		public double bodyRoll() {
			return bodyRoll;
		}

		public double bodyY() {
			return bodyY;
		}

		/** La course d'un appui (px du modèle) : les essais. */
		public double drop(int i, double k16) {
			return i >= 0 && i < drop.length ? drop[i] * k16 : 0;
		}

		/** Le sol suivi sous un appui (blocs, monde) : les essais. */
		public double ground(int i) {
			return i >= 0 && i < g.length ? g[i] : Double.NaN;
		}

		/** L'angle d'une roue (degrés) : les essais. */
		public double spin(int wheel) {
			return wheel >= 0 && wheel < spin.length ? spin[wheel] : 0;
		}

		void bind(MontureRoues r) {
			of = r;
			actif = false;
			meas = new double[r.n];
			g = new double[r.n];
			gv = new double[r.n];
			drop = new double[r.n];
			prev = new double[r.n];
			first = new double[r.n];
			mx = r.x.clone();
			mz = r.z.clone();
			has = new boolean[r.n];
			spin = new double[r.wheelRadius.length];
			java.util.Arrays.fill(meas, Double.NaN);
		}
	}

	// ------------------------------------------------------------------ chaque image

	/**
	 * Le sol sous chaque appui (blocs, monde), avant {@link #advance} : sous une roue, le plus haut point de son cercle posé sur
	 * le sol qu'elle couvre (de l'arrière à l'avant de sa jante) ; sous un bout de patin, le plus haut sol sous lui ; sous
	 * l'attelage, le poitrail des animaux s'il est connu ({@link MontureRig.State#hitchLift}), sinon le sol.
	 */
	public void measure(Caisse c, MontureRig.State s, MontureAllure.Sol sol) {
		if (c.of != this) {
			c.bind(this);
		}
		// là où chaque appui est dessiné : le châssis penché de l'image d'avant déplace les moyeux (pivot au sol sous le centre) ;
		// si le plan de ces appuis penche autrement (un bout de patin passe le nez d'une marche), une seconde mesure là où le
		// nouveau plan les met, et le plus haut des deux sols (sinon le bout dessiné entre une image dans la marche suivante)
		double p0 = c.actif ? c.pitch : 0, r0 = c.actif ? c.roll : 0;
		measureAt(c, s, sol, p0, r0);
		if (plane(c.meas, c.mx, c.mz, s.baseY, c.fit) && (Math.abs(c.fit[0] - p0) > 1 || Math.abs(c.fit[1] - r0) > 1)) {
			System.arraycopy(c.meas, 0, c.first, 0, n);
			measureAt(c, s, sol, c.fit[0], c.fit[1]);
			for (int i = 0; i < n; i++) {
				double a = c.first[i], b = c.meas[i];
				c.meas[i] = Double.isNaN(a) ? b : Double.isNaN(b) ? a : Math.max(a, b);
			}
		}
	}

	/** Le sol sous chaque appui, placé par un châssis penché ainsi (degrés). */
	private void measureAt(Caisse c, MontureRig.State s, MontureAllure.Sol sol, double pitchDeg, double rollDeg) {
		double p = Math.toRadians(pitchDeg), q0 = Math.toRadians(rollDeg);
		double cp = Math.cos(p), sp = Math.sin(p), cr = Math.cos(q0), sr = Math.sin(q0);
		for (int i = 0; i < n; i++) {
			double hub = r[i];
			double mx = x[i] * cr + hub * sr, mz = z[i] * cp - (-x[i] * sr + hub * cr) * sp;
			c.mx[i] = mx;
			c.mz[i] = mz;
			double best = Double.NaN;
			if (i == hitch && Double.isFinite(s.hitchLift)) {
				best = s.baseY + s.hitchLift;
			} else if (r[i] > 0) {
				best = wheelGround(sol, mx, mz, r[i]);
			} else {
				for (int q = -1; q <= 1; q++) {
					double gq = sol.ground(mx, mz + q * 0.12);
					if (Double.isFinite(gq)) {
						best = Double.isNaN(best) ? gq : Math.max(best, gq);
					}
				}
			}
			c.meas[i] = best;
		}
	}

	/**
	 * Où la jante d'une roue cherche le sol, de son centre vers l'avant et l'arrière : les quatre premiers en rayons, les autres
	 * en blocs au-delà de la jante (une marche plus haute que le moyeu se prend en rampe raide : la roue monte dessus au lieu d'y
	 * entrer).
	 */
	static final double[] RIM = {0, 0.4, 0.7, 0.9, 0.12, 0.3};
	static final int RIM_IN = 4;
	/** La pente de cette rampe au-delà de la jante (2 : 63°). */
	static final double RAMP = 2;

	/**
	 * Le sol sous une roue (blocs, monde : là où se pose le bas de son cercle) : de son centre vers l'avant et l'arrière, le sol
	 * moins ce que la jante a de hauteur à cette distance ; où le sol monte entre deux points, le bord de la marche est cherché
	 * par dichotomie (la roue se pose sur le nez de la marche, pas sur un point au-delà).
	 */
	private static double wheelGround(MontureAllure.Sol sol, double mx, double mz, double r) {
		double g0 = sol.ground(mx, mz);
		double best = g0;
		for (int side = -1; side <= 1; side += 2) {
			double prevD = 0, prevG = g0;
			for (int q = 1; q < RIM.length; q++) {
				double d = q < RIM_IN ? RIM[q] * r : r + RIM[q];
				double g = sol.ground(mx, mz + side * d);
				if (Double.isFinite(g)) {
					double edge = d;
					if (!Double.isFinite(prevG) || g > prevG + 0.02) {
						double lo = prevD, hi = d;
						for (int k = 0; k < 4; k++) {
							double mid = (lo + hi) / 2, gm = sol.ground(mx, mz + side * mid);
							if (Double.isFinite(gm) && gm >= g - 0.02) {
								hi = mid;
							} else {
								lo = mid;
							}
						}
						edge = hi;
					}
					double lift = g - rim(edge, r);
					best = Double.isNaN(best) ? lift : Math.max(best, lift);
				}
				prevD = d;
				prevG = g;
			}
		}
		return best;
	}

	/** De combien le bas d'une roue posée sur un point du sol à {@code d} de son centre est sous ce point (blocs). */
	static double rim(double d, double r) {
		return d <= r ? r * (1 - Math.sqrt(Math.max(0, 1 - (d / r) * (d / r)))) : r + RAMP * (d - r);
	}

	/** Avance le véhicule jusqu'à cette image (une fois par image, après {@link #measure}) ; sans mesure, il s'éteint. */
	public void advance(Caisse c, MontureRig.State s) {
		if (c.of != this) {
			c.bind(this);
		}
		if (!s.terrain || n == 0) {
			c.actif = false;
			return;
		}
		double t = s.time, dt = t - c.lastTime;
		boolean reset = !c.actif || !(dt >= 0) || dt > 0.3 || Math.abs(s.distance - c.lastDist) > 4;
		if (reset) {
			dt = 0;
		}
		double baseY = s.baseY;
		// chaque appui suit son sol : vite en montant, avec la gravité en descendant (une roue tombe d'une marche)
		double rise = reset ? 1 : 1 - Math.exp(-dt / RISE_TAU);
		for (int i = 0; i < n; i++) {
			double m = c.meas[i];
			c.has[i] = Double.isFinite(m);
			double target = c.has[i] ? m : baseY - GROUND_DOWN;
			double old = c.g[i];
			if (reset || !Double.isFinite(old)) {
				c.g[i] = target;
				c.gv[i] = 0;
			} else if (target >= old) {
				c.g[i] = old + (target - old) * rise;
				c.gv[i] = 0;
			} else {
				double v = c.gv[i] + GRAVITY * dt;
				double y = old - (c.gv[i] + 0.5 * GRAVITY * dt) * dt;
				if (y <= target) {
					y = target;
					v = 0;
				}
				c.g[i] = y;
				c.gv[i] = v;
			}
			c.prev[i] = old;
		}
		// le châssis sur le plan des appuis (moindres carrés sur les places mesurées), sans qu'aucun ne s'enfonce
		double pitch = 0, roll = 0, a;
		if (!plane(c.g, c.has, c.mx, c.mz, baseY, c.fit)) {
			a = -GROUND_DOWN;
		} else {
			pitch = c.fit[0];
			roll = c.fit[1];
			a = 0;
			int sw = 0;
			for (int i = 0; i < n; i++) {
				if (c.has[i]) {
					a += c.g[i] - baseY - bottom(i, pitch, roll, 0);
					sw++;
				}
			}
			a /= sw;
			double lift = -Double.MAX_VALUE;
			for (int i = 0; i < n; i++) {
				if (c.has[i] && i != hitch) {
					lift = Math.max(lift, c.g[i] - baseY - bottom(i, pitch, roll, a));
				}
			}
			if (lift > SINK) {
				a += lift - SINK;
			}
		}
		double cw = baseY + a;
		// les roues : le chemin de leur point de contact (la roue extérieure d'un virage en fait plus), puis leur course
		double ds = reset ? 0 : s.distance - c.lastDist;
		double dpsi;
		if (reset) {
			dpsi = 0;
		} else if (Double.isFinite(s.yaw) && Double.isFinite(c.lastYaw)) {
			dpsi = MontureAllure.wrap(Math.toRadians(s.yaw - c.lastYaw));
		} else {
			dpsi = Math.toRadians(clamp(s.turn, -45, 45)) * dt * 20;
		}
		for (int w = 0; w < wheelRadius.length; w++) {
			double rw = wheelRadius[w];
			if (reset) {
				c.spin[w] = -Math.toDegrees(s.distance / rw) % 360.0;
				continue;
			}
			int si = wheelSupport[w];
			double wx = si >= 0 ? x[si] : 0, wz = si >= 0 ? z[si] : 0;
			double dz = ds + dpsi * wx, dx = -dpsi * wz;
			double d = wheelSteer[w] >= 0 ? Math.toRadians(steer(wheelSteer[w], s)) : 0;
			double roll1 = dz * Math.cos(d) - dx * Math.sin(d);
			if (si >= 0 && Math.abs(roll1) > 1e-9) {
				// la pente comprise : le point de contact monte ou descend aussi
				double dg = clamp(c.g[si] - c.prev[si], -3 * Math.abs(roll1), 3 * Math.abs(roll1));
				roll1 = Math.signum(roll1) * Math.hypot(roll1, dg);
			}
			c.spin[w] = (c.spin[w] - Math.toDegrees(roll1 / rw)) % 360.0;
		}
		for (int i = 0; i < n; i++) {
			double y = bottom(i, pitch, roll, a);
			c.drop[i] = i == hitch ? 0 : !c.has[i] ? TRAVEL / k16 : clamp(y - (c.g[i] - baseY), 0, TRAVEL / k16);
		}
		// la caisse sur son ressort : elle garde un instant son assiette quand le châssis bascule, puis revient (petit rebond)
		if (reset) {
			c.spr[0] = pitch;
			c.spr[2] = roll;
			c.spr[4] = cw;
			c.spr[1] = c.spr[3] = c.spr[5] = 0;
		} else {
			spring(c.spr, 0, pitch, 2 * Math.PI * SPRING_HZ_PITCH, SPRING_ZETA, dt);
			spring(c.spr, 2, roll, 2 * Math.PI * SPRING_HZ_ROLL, SPRING_ZETA, dt);
			spring(c.spr, 4, cw, 2 * Math.PI * SPRING_HZ_Y, SPRING_ZETA, dt);
		}
		c.bodyPitch = bodySpring ? clamp(c.spr[0] - pitch, -BODY_PITCH, BODY_PITCH) : 0;
		c.bodyRoll = bodySpring ? clamp(c.spr[2] - roll, -BODY_ROLL, BODY_ROLL) : 0;
		c.bodyY = bodySpring ? clamp((c.spr[4] - cw) * k16, -BODY_Y, BODY_Y) : 0;
		c.pitch = pitch;
		c.roll = roll;
		c.cw = cw;
		c.lastTime = t;
		c.lastDist = s.distance;
		c.lastYaw = s.yaw;
		c.actif = true;
	}

	/** Le plan des appuis dont le sol est connu (non NaN) : voir {@link #plane(double[], boolean[], double[], double[], double, double[])}. */
	private boolean plane(double[] h, double[] px, double[] pz, double baseY, double[] out) {
		return plane(h, null, px, pz, baseY, out);
	}

	/**
	 * Le plan des appuis (moindres carrés de leur sol {@code h} sur leurs places), {tangage, roulis} (degrés, bornés) dans
	 * {@code out} : pas de tangage pour un seul essieu sans attelage, pas de roulis pour des roues en ligne ; false : aucun appui.
	 */
	private boolean plane(double[] h, boolean[] has, double[] px, double[] pz, double baseY, double[] out) {
		double sw = 0, sz = 0, sx = 0, szz = 0, sxx = 0, sxz = 0, sh = 0, szh = 0, sxh = 0;
		for (int i = 0; i < n; i++) {
			if (has != null ? !has[i] : !Double.isFinite(h[i])) {
				continue;
			}
			double hh = h[i] - baseY, X = px[i], Z = pz[i];
			sw += 1;
			sz += Z;
			sx += X;
			szz += Z * Z;
			sxx += X * X;
			sxz += X * Z;
			sh += hh;
			szh += Z * hh;
			sxh += X * hh;
		}
		if (sw == 0) {
			return false;
		}
		double mz = sz / sw, mx = sx / sw, mh = sh / sw;
		double czz = szz / sw - mz * mz, cxx = sxx / sw - mx * mx, cxz = sxz / sw - mx * mz;
		double czh = szh / sw - mz * mh, cxh = sxh / sw - mx * mh;
		double lam = 1e-4;
		boolean fz = pitchFree && czz > 1e-3, fx = !inline && cxx > 1e-3;
		double b = 0, cc = 0;
		if (fz && fx) {
			double det = (czz + lam) * (cxx + lam) - cxz * cxz;
			if (Math.abs(det) > 1e-12) {
				b = (czh * (cxx + lam) - cxh * cxz) / det;
				cc = (cxh * (czz + lam) - czh * cxz) / det;
			}
		} else if (fz) {
			b = czh / (czz + lam);
		} else if (fx) {
			cc = cxh / (cxx + lam);
		}
		double pitch = clamp(Math.toDegrees(Math.atan(b)), -PITCH_T, PITCH_T);
		double cp0 = Math.cos(Math.toRadians(pitch));
		out[0] = pitch;
		out[1] = clamp(Math.toDegrees(Math.atan(-cc / cp0)), -ROLL_T, ROLL_T);
		return true;
	}

	/**
	 * Le bas d'un appui (blocs, au-dessus de la monture dessinée) pour un châssis penché ainsi et monté de {@code a} : le point
	 * le plus bas du cercle d'une roue (son moyeu tourne avec le châssis), le bout d'un patin, l'attelage.
	 */
	double bottom(int i, double pitchDeg, double rollDeg, double a) {
		double p = Math.toRadians(pitchDeg), q = Math.toRadians(rollDeg);
		double cp = Math.cos(p), cr = Math.cos(q);
		return a + z[i] * Math.sin(p) - x[i] * Math.sin(q) * cp - r[i] * cr * (1 - cp);
	}

	/** Un ressort amorti, en petits pas (le même mouvement à 30 et à 144 images par seconde). */
	private static void spring(double[] st, int k, double target, double omega, double zeta, double dt) {
		int steps = Math.max(1, Math.min(120, (int) Math.ceil(dt * 240)));
		double h = dt / steps;
		for (int j = 0; j < steps; j++) {
			st[k + 1] += (omega * omega * (target - st[k]) - 2 * zeta * omega * st[k + 1]) * h;
			st[k] += st[k + 1] * h;
		}
	}

	/**
	 * Le châssis posé, pour le rendu : {tangage, roulis (degrés), hauteur et place du pivot (blocs : le sol sous le centre),
	 * montée (blocs)}, comme {@link MontureAllure.Moteur#terrainPose} ; false : rien à faire (pas mesuré, ou à plat).
	 */
	public boolean terrainPose(Caisse c, double baseY, double[] out) {
		if (!c.on(this)) {
			return false;
		}
		double dy = c.cw - baseY;
		if (Math.abs(c.pitch) < 1e-4 && Math.abs(c.roll) < 1e-4 && Math.abs(dy) < 1e-5) {
			return false;
		}
		out[0] = c.pitch;
		out[1] = c.roll;
		out[2] = 0;
		out[3] = 0;
		out[4] = dy;
		return true;
	}

	// ------------------------------------------------------------------ lu par la pose

	/**
	 * L'angle d'un os de direction (degrés, positif à droite) : celui du vrai virage à l'endroit de son pivot (la roue intérieure
	 * braque plus que l'extérieure) dès que le véhicule roule ; à l'arrêt, la direction demandée.
	 */
	double steer(int i, MontureRig.State s) {
		double asked = clamp(s.steer, -1, 1) * 25;
		if (i < 0 || i >= steerX.length) {
			return asked;
		}
		double w = clamp((Math.abs(s.speed) - 0.004) / 0.02, 0, 1);
		if (w <= 0) {
			return asked;
		}
		double om = Math.toRadians(clamp(s.turn, -45, 45));
		double along = s.speed + om * steerX[i];
		double kin = Math.abs(along) < 1e-5 ? Math.signum(om * steerZ[i]) * MontureRig.STEER_MAX
				: Math.toDegrees(Math.atan(om * steerZ[i] / along));
		kin = clamp(kin, -MontureRig.STEER_MAX, MontureRig.STEER_MAX);
		return w * kin + (1 - w) * asked;
	}

	/** La course d'une roue du rig sous le châssis (px du modèle, vers le bas). */
	double wheelDrop(Caisse c, int wheel) {
		int si = wheel >= 0 && wheel < wheelSupport.length ? wheelSupport[wheel] : -1;
		return si >= 0 ? c.drop[si] * k16 : 0;
	}

	/** Un patin du rig suit ses deux bouts : {tangage (degrés), descente (px)} dans {@code out}. */
	void skid(Caisse c, int j, double[] out) {
		out[0] = 0;
		out[1] = 0;
		if (j < 0 || j >= skidFront.length || skidFront[j] < 0) {
			return;
		}
		int f = skidFront[j], b = skidBack[j];
		double len = z[f] - z[b];
		if (len < 1e-3) {
			return;
		}
		double df = c.drop[f], db = c.drop[b];
		double sn = clamp((db - df) / len, -Math.sin(Math.toRadians(SKID_MAX)), Math.sin(Math.toRadians(SKID_MAX)));
		out[0] = Math.toDegrees(Math.asin(sn));
		out[1] = clamp((-df - (z[f] - skidPivotZ[j]) * sn) * k16, -TRAVEL, TRAVEL);
	}

	/**
	 * Ce qu'un brancard (ou le timon) tourne pour aller chercher le poitrail des animaux (degrés, positif : le bout monte) : la
	 * montée de leur poitrail ({@link MontureRig.State#hitchLift}) moins celle de son bout, porté par le châssis et la caisse.
	 */
	double shaft(Caisse c, int i, MontureRig.State s, double[] tp, double[] tmp) {
		if (!Double.isFinite(s.hitchLift) || i < 0 || i >= shaftLen.length || shaftLen[i] < 0.2) {
			return 0;
		}
		double[] tip = shaftTip[i];
		double rise = 0;
		if (tp != null) {
			tp[0] = c.pitch;
			tp[1] = c.roll;
			tp[2] = 0;
			tp[3] = 0;
			tp[4] = c.cw - s.baseY;
			MontureAllure.terrainShift(tp, tip[0], tip[1], tip[2], tmp);
			rise = tmp[1];
		}
		rise += (tip[2] - bodyZ) * Math.sin(Math.toRadians(c.bodyPitch)) + c.bodyY / k16;
		double e = s.hitchLift - rise;
		return clamp(Math.toDegrees(Math.atan2(e, shaftLen[i])), -SHAFT_MAX, SHAFT_MAX);
	}

	private static double clamp(double v, double lo, double hi) {
		return Double.isNaN(v) ? 0 : Math.max(lo, Math.min(hi, v));
	}
}
