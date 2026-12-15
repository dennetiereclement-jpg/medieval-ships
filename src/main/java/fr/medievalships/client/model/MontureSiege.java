package fr.medievalships.client.model;

import java.util.Locale;
import java.util.Map;

/**
 * 1.54.19 (R25) : le cavalier suit sa monture. Le siège d'une place tel que {@code MontureRenderer} le dessine à cette
 * image (la chaîne des os de son {@code seat_<i>} posée, puis le corps posé sur le sol, le penché de la moto et l'échelle de
 * la fiche), et ce dont le dessin de son passager doit bouger pour y rester assis : tourné comme le siège, son point
 * d'attache (le point « véhicule » du passager, 0,6 bloc au-dessus des pieds d'un joueur) posé sur le siège dessiné.
 *
 * <p>Rendu seulement : la place réelle du passager ({@code MontureEntity#getPassengerAttachmentPos}), les sièges et la
 * caméra ne changent pas. À l'arrêt sur le plat, sans penché, la correction est nulle au bit près ({@link #poids} : 0) ;
 * elle vient à mesure que la monture part (pleine à un dixième de sa course), tourne, penche ou se pose sur un sol qui n'est
 * pas plat. Fonctions pures, sans Minecraft : le test JUnit les vérifie.
 */
public final class MontureSiege {
	/** La correction pleine à cette allure (la vitesse rapportée à la course). */
	public static final double PLEIN_ALLURE = 0.1;
	/** ... à ce virage (degrés par tick). */
	public static final double PLEIN_VIRAGE = 1.0;
	/** ... à ce penché de la moto (degrés). */
	public static final double PLEIN_PENCHE = 2.0;
	/** ... à cette inclinaison du corps posé sur le sol (degrés, tangage ou roulis). */
	public static final double PLEIN_PENTE = 2.0;
	/** ... à cette levée du corps posé sur le sol (blocs). */
	public static final double PLEIN_LEVEE = 0.05;
	/** Une correction plus petite que cela n'est pas faite (l'identité au bit près) : sa rotation (radians), son déplacement (blocs). */
	public static final double EPS_ROT = 1e-6, EPS_POS = 1e-5;
	/** Les cases d'un siège ({@link #siege}) : sa rotation (9, par lignes), son point (3), le poids de la correction (1). */
	public static final int TAILLE = 13;
	/** Les cases d'une correction ({@link #passager}) : le quaternion (4), la translation d'avant (3), celle d'après (3). */
	public static final int CORRECTION = 10;

	private MontureSiege() {
	}

	/**
	 * Le poids de la correction (0..1) : 0 exactement à l'arrêt sur le plat sans penché (rien ne change alors), 1 dès que la
	 * monture va à un dixième de sa course, tourne d'un degré par tick, penche de 2 degrés, ou que son corps posé sur le sol
	 * s'incline de 2 degrés ou se lève de 0,05 bloc ; entre les deux, à proportion (pas de saut quand elle part).
	 *
	 * @param ratio la vitesse rapportée à la course
	 * @param turn  le virage (degrés par tick)
	 * @param lean  le penché (degrés)
	 * @param tp    le corps posé sur le sol ({@link MontureAllure.Moteur#terrainPose}), null : à plat
	 */
	public static double poids(double ratio, double turn, double lean, double[] tp) {
		double w = Math.max(Math.abs(ratio) / PLEIN_ALLURE, Math.max(Math.abs(turn) / PLEIN_VIRAGE, Math.abs(lean) / PLEIN_PENCHE));
		if (tp != null) {
			w = Math.max(w, Math.max(Math.max(Math.abs(tp[0]), Math.abs(tp[1])) / PLEIN_PENTE, Math.abs(tp[4]) / PLEIN_LEVEE));
		}
		return Math.min(1, w);
	}

	/**
	 * Le siège dessiné, dans le repère de la monture tournée de son cap (blocs du jeu) : {@code out[0..8]} sa rotation (par
	 * lignes, orthonormée, sans l'échelle), {@code out[9..11]} là où est dessiné le point {@code s} de la place,
	 * {@code out[12]} le poids de la correction. La composition est celle du dessin : le corps posé sur le sol, puis le
	 * penché, puis l'échelle, puis la pose de l'os du siège.
	 *
	 * @param delta  ce dont la pose déplace l'os du siège (3x4, pixels Blockbench, {@link BbModel#boneDelta}), null : rien
	 * @param tp     le corps posé sur le sol ({@link MontureAllure.Moteur#terrainPose}), null : à plat
	 * @param lean   le penché (degrés, autour de l'axe avant, dans le sens du dessin)
	 * @param k      l'échelle de la fiche
	 * @param sx     la place du jeu ({@code MontureEntity#seatLocal}, blocs, à l'échelle de la fiche) : x
	 * @param sy     y
	 * @param sz     z
	 * @param weight le poids de la correction ({@link #poids})
	 */
	public static void siege(float[] delta, double[] tp, double lean, double k, double sx, double sy, double sz, double weight, double[] out) {
		double r00 = 1, r01 = 0, r02 = 0, r10 = 0, r11 = 1, r12 = 0, r20 = 0, r21 = 0, r22 = 1;
		double px = sx, py = sy, pz = sz;
		if (delta != null) {
			// BbModel.toBlocks : les axes x et z changent de signe (s R s), la translation en blocs ; à l'échelle k, le point
			// s / k du modèle posé puis remis à l'échelle : R s + k t
			r00 = delta[0];
			r01 = -delta[1];
			r02 = delta[2];
			r10 = -delta[4];
			r11 = delta[5];
			r12 = -delta[6];
			r20 = delta[8];
			r21 = -delta[9];
			r22 = delta[10];
			double tx = -delta[3] / 16.0, ty = delta[7] / 16.0, tz = -delta[11] / 16.0;
			px = r00 * sx + r01 * sy + r02 * sz + k * tx;
			py = r10 * sx + r11 * sy + r12 * sz + k * ty;
			pz = r20 * sx + r21 * sy + r22 * sz + k * tz;
		}
		if (lean != 0) {
			// autour de z (RotationAxis.POSITIVE_Z) : x' = c x - s y, y' = s x + c y
			double a = Math.toRadians(lean), c = Math.cos(a), s = Math.sin(a);
			double n0 = c * r00 - s * r10, n1 = c * r01 - s * r11, n2 = c * r02 - s * r12;
			double m0 = s * r00 + c * r10, m1 = s * r01 + c * r11, m2 = s * r02 + c * r12;
			r00 = n0;
			r01 = n1;
			r02 = n2;
			r10 = m0;
			r11 = m1;
			r12 = m2;
			double qx = c * px - s * py, qy = s * px + c * py;
			px = qx;
			py = qy;
		}
		if (tp != null) {
			// MontureRenderer.terrain : (0, tp2 + tp4, tp3) + Rx(-tp0) Rz(-tp1) (p - (0, tp2, tp3))
			double b = Math.toRadians(-tp[1]), cb = Math.cos(b), sb = Math.sin(b);
			double n0 = cb * r00 - sb * r10, n1 = cb * r01 - sb * r11, n2 = cb * r02 - sb * r12;
			double m0 = sb * r00 + cb * r10, m1 = sb * r01 + cb * r11, m2 = sb * r02 + cb * r12;
			r00 = n0;
			r01 = n1;
			r02 = n2;
			r10 = m0;
			r11 = m1;
			r12 = m2;
			double qx = px, qy = py - tp[2], qz = pz - tp[3];
			double ux = cb * qx - sb * qy, uy = sb * qx + cb * qy;
			double a = Math.toRadians(-tp[0]), ca = Math.cos(a), sa = Math.sin(a);
			// autour de x : y' = c y - s z, z' = s y + c z
			m0 = ca * r10 - sa * r20;
			m1 = ca * r11 - sa * r21;
			m2 = ca * r12 - sa * r22;
			double l0 = sa * r10 + ca * r20, l1 = sa * r11 + ca * r21, l2 = sa * r12 + ca * r22;
			r10 = m0;
			r11 = m1;
			r12 = m2;
			r20 = l0;
			r21 = l1;
			r22 = l2;
			double vy = ca * uy - sa * qz, vz = sa * uy + ca * qz;
			px = ux;
			py = vy + tp[2] + tp[4];
			pz = vz + tp[3];
		}
		// orthonormée (une échelle de la pose ne grandit pas le cavalier) : la verticale d'abord, puis le côté, puis l'avant
		double yl = Math.sqrt(r01 * r01 + r11 * r11 + r21 * r21);
		if (yl > 1e-9) {
			double y0 = r01 / yl, y1 = r11 / yl, y2 = r21 / yl;
			double dot = r00 * y0 + r10 * y1 + r20 * y2;
			double x0 = r00 - dot * y0, x1 = r10 - dot * y1, x2 = r20 - dot * y2;
			double xl = Math.sqrt(x0 * x0 + x1 * x1 + x2 * x2);
			if (xl > 1e-9) {
				x0 /= xl;
				x1 /= xl;
				x2 /= xl;
				r00 = x0;
				r10 = x1;
				r20 = x2;
				r01 = y0;
				r11 = y1;
				r21 = y2;
				r02 = x1 * y2 - x2 * y1;
				r12 = x2 * y0 - x0 * y2;
				r22 = x0 * y1 - x1 * y0;
			}
		}
		out[0] = r00;
		out[1] = r01;
		out[2] = r02;
		out[3] = r10;
		out[4] = r11;
		out[5] = r12;
		out[6] = r20;
		out[7] = r21;
		out[8] = r22;
		out[9] = px;
		out[10] = py;
		out[11] = pz;
		out[12] = weight;
	}

	/**
	 * Ce dont le dessin d'un passager doit bouger pour être assis sur son siège dessiné ({@link #siege}) : dans le repère de
	 * son dessin (l'origine à ses pieds, les axes du monde, en blocs), {@code x -> d + a + Q (x - a)}, Q la rotation du siège
	 * (tournée du cap de la monture), {@code a} le point d'attache du passager, {@code d} de sa place réelle au siège dessiné,
	 * l'une et l'autre au poids du siège. {@code out[0..3]} le quaternion de Q (x, y, z, w), {@code out[4..6]}
	 * {@code d + a}, {@code out[7..9]} {@code -a}. Faux, {@code out} intact, quand la correction est nulle (l'identité au bit
	 * près : rien n'est à faire).
	 *
	 * @param seat le siège dessiné ({@link #siege})
	 * @param yaw  le cap de la monture à cette image (degrés, celui de son dessin)
	 * @param mx   la monture à cette image (monde) : x
	 * @param my   y
	 * @param mz   z
	 * @param px   le passager à cette image (ses pieds, monde) : x
	 * @param py   y
	 * @param pz   z
	 * @param ax   son point d'attache depuis ses pieds (monde) : x
	 * @param ay   y
	 * @param az   z
	 */
	public static boolean passager(double[] seat, double yaw, double mx, double my, double mz, double px, double py, double pz, double ax, double ay,
			double az, double[] out) {
		double w = seat[12];
		if (!(w > 0)) {
			return false;
		}
		double c = Math.cos(Math.toRadians(yaw)), s = Math.sin(Math.toRadians(yaw));
		// le siège dessiné dans le monde (le cap : RotationAxis.POSITIVE_Y de -yaw, ShipPose.dirToWorld)
		double lx = seat[9], ly = seat[10], lz = seat[11];
		double dx = (mx + (lx * c - lz * s) - (px + ax)) * w;
		double dy = (my + ly - (py + ay)) * w;
		double dz = (mz + (lx * s + lz * c) - (pz + az)) * w;
		// le quaternion de la rotation du siège (repère de la monture), son axe tourné du cap, son angle au poids
		double[] q = quaternion(seat);
		double vx = q[0], vy = q[1], vz = q[2], qw = q[3];
		double vl = Math.sqrt(vx * vx + vy * vy + vz * vz);
		double angle = 2 * Math.atan2(vl, qw);
		if (angle > Math.PI) {
			angle -= 2 * Math.PI;
		}
		angle *= w;
		boolean turns = vl > 1e-12 && Math.abs(angle) >= EPS_ROT;
		if (!turns && dx * dx + dy * dy + dz * dz < EPS_POS * EPS_POS) {
			return false;
		}
		if (turns) {
			double h = Math.sin(angle / 2) / vl;
			double wx = (vx * c - vz * s) * h, wz = (vx * s + vz * c) * h;
			out[0] = wx;
			out[1] = vy * h;
			out[2] = wz;
			out[3] = Math.cos(angle / 2);
		} else {
			out[0] = 0;
			out[1] = 0;
			out[2] = 0;
			out[3] = 1;
		}
		out[4] = dx + ax;
		out[5] = dy + ay;
		out[6] = dz + az;
		out[7] = -ax;
		out[8] = -ay;
		out[9] = -az;
		return true;
	}

	/** Le quaternion (x, y, z, w) de la rotation d'un siège ({@code m[0..8]}, par lignes, orthonormée), w positif. */
	static double[] quaternion(double[] m) {
		double m00 = m[0], m01 = m[1], m02 = m[2], m10 = m[3], m11 = m[4], m12 = m[5], m20 = m[6], m21 = m[7], m22 = m[8];
		double tr = m00 + m11 + m22, x, y, z, w;
		if (tr > 0) {
			double t = Math.sqrt(tr + 1.0) * 2;
			w = 0.25 * t;
			x = (m21 - m12) / t;
			y = (m02 - m20) / t;
			z = (m10 - m01) / t;
		} else if (m00 > m11 && m00 > m22) {
			double t = Math.sqrt(1.0 + m00 - m11 - m22) * 2;
			w = (m21 - m12) / t;
			x = 0.25 * t;
			y = (m01 + m10) / t;
			z = (m02 + m20) / t;
		} else if (m11 > m22) {
			double t = Math.sqrt(1.0 + m11 - m00 - m22) * 2;
			w = (m02 - m20) / t;
			x = (m01 + m10) / t;
			y = 0.25 * t;
			z = (m12 + m21) / t;
		} else {
			double t = Math.sqrt(1.0 + m22 - m00 - m11) * 2;
			w = (m10 - m01) / t;
			x = (m02 + m20) / t;
			y = (m12 + m21) / t;
			z = 0.25 * t;
		}
		if (w < 0) {
			x = -x;
			y = -y;
			z = -z;
			w = -w;
		}
		return new double[] {x, y, z, w};
	}

	/**
	 * Les os {@code seat_0..seat_<n-1>} d'un modèle (leur nom comme {@code MontureModelInfo} le lit : sans les blancs,
	 * en minuscules ; null pour une place sans le sien), puis l'os {@code body} (ou null), en dernier.
	 */
	public static BbModel.Bone[] seatBones(BbModel model, int n) {
		BbModel.Bone[] out = new BbModel.Bone[n + 1];
		for (Map.Entry<String, BbModel.Bone> e : model.bonesByName.entrySet()) {
			String name = e.getKey().trim().toLowerCase(Locale.ROOT);
			if (name.equals("body")) {
				if (out[n] == null) {
					out[n] = e.getValue();
				}
			} else if (name.startsWith("seat_")) {
				try {
					int i = Integer.parseInt(name.substring(5));
					if (i >= 0 && i < n && out[i] == null) {
						out[i] = e.getValue();
					}
				} catch (NumberFormatException ignored) {
					// pas une place
				}
			}
		}
		return out;
	}

	/**
	 * L'os que suit la place {@code i} ({@link #seatBones}) : le sien, sinon {@code seat_0} (une place sans repère est
	 * derrière le conducteur, sur la même caisse), sinon {@code body} ; null : aucun.
	 */
	public static BbModel.Bone seatBone(BbModel.Bone[] bones, int i) {
		int n = bones.length - 1;
		if (i >= 0 && i < n && bones[i] != null) {
			return bones[i];
		}
		return n > 0 && bones[0] != null ? bones[0] : bones[n];
	}
}
