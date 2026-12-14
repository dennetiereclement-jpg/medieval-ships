package fr.medievalships.client.model;

import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

/**
 * 1.54.1 (équipe R, R9) : les cubes d'un .bbmodel en boîtes orientées, os et cubes tournés comme {@code BbModel} (rotations
 * Z·Y·X autour de leur origine, celle de la pose ajoutée à celle de l'os, {@code inflate} compris), l'enfoncement de deux
 * boîtes à un jeu près (axes séparateurs) et le balayage des os {@code swing_}. Le seul code de ces mesures en Java :
 * {@link MontureMachoireTest} (les coins des cubes de la tête et de la mâchoire) et {@link MontureSwingDegagementTest}
 * s'en servent. {@code tools/montures/swing_check.py} fait le même balayage en Python pour les équipes ; ce code fait foi.
 */
final class MontureVolumes {
	/** Un os : son nom, son pivot, sa rotation propre (degrés), son parent (-1 : aucun). */
	static final class Os {
		final String name;
		final double[] origin, rotation;
		final int parent;

		Os(String name, double[] origin, double[] rotation, int parent) {
			this.name = name;
			this.origin = origin;
			this.rotation = rotation;
			this.parent = parent;
		}
	}

	/**
	 * Un cube : son nom, ses os (du plus proche à la racine), son centre, ses axes et ses demi-côtés ({@code inflate} compris)
	 * dans le repère de son os ; {@code faces} : il a des faces (sans elles, rien n'est dessiné).
	 */
	static final class Cube {
		final String name;
		final int[] chain;
		final double[] c, r, e;
		final boolean faces;

		Cube(String name, int[] chain, double[] c, double[] r, double[] e, boolean faces) {
			this.name = name;
			this.chain = chain;
			this.c = c;
			this.r = r;
			this.e = e;
			this.faces = faces;
		}

		/** Est-il dans l'os {@code bone} (lui ou un de ses enfants) ? */
		boolean in(int bone) {
			for (int b : chain) {
				if (b == bone) {
					return true;
				}
			}
			return false;
		}

		/** Son os le plus proche (-1 : aucun). */
		int bone() {
			return chain.length > 0 ? chain[0] : -1;
		}
	}

	/** Une boîte orientée dans le modèle (px) : centre, axes (3 × 3 par lignes, les colonnes sont les axes), demi-côtés. */
	static final class Box {
		final double[] c, r, e;

		Box(double[] c, double[] r, double[] e) {
			this.c = c;
			this.r = r;
			this.e = e;
		}

		/** Le point de coordonnées locales {@code l} (dans le repère de la boîte) dans le modèle. */
		double[] at(double[] l) {
			return new double[] {c[0] + r[0] * l[0] + r[1] * l[1] + r[2] * l[2], c[1] + r[3] * l[0] + r[4] * l[1] + r[5] * l[2],
					c[2] + r[6] * l[0] + r[7] * l[1] + r[8] * l[2]};
		}
	}

	final List<Os> bones = new ArrayList<>();
	final Map<String, Integer> byName = new HashMap<>();
	final List<Cube> cubes = new ArrayList<>();
	/** Les éléments « mesh », ignorés. */
	int meshes;

	MontureVolumes(JsonObject model) {
		Map<String, int[]> chainOf = new HashMap<>();
		for (JsonElement g : model.getAsJsonArray("outliner")) {
			if (g.isJsonObject()) {
				walk(g.getAsJsonObject(), new int[0], chainOf);
			} else {
				chainOf.put(g.getAsString(), new int[0]);
			}
		}
		for (JsonElement el : model.getAsJsonArray("elements")) {
			JsonObject e = el.getAsJsonObject();
			if (e.has("type") && !"cube".equals(e.get("type").getAsString())) {
				meshes++;
				continue;
			}
			double inf = e.has("inflate") ? e.get("inflate").getAsDouble() : 0;
			double[] f = vec(e, "from"), t = vec(e, "to"), o = vec(e, "origin"), rot = vec(e, "rotation");
			double[] re = rotation(rot[0], rot[1], rot[2]);
			double[] mid = new double[3], half = new double[3];
			for (int i = 0; i < 3; i++) {
				f[i] -= inf;
				t[i] += inf;
				mid[i] = (f[i] + t[i]) / 2 - o[i];
				half[i] = Math.abs(t[i] - f[i]) / 2;
			}
			double[] c = mul(re, mid);
			for (int i = 0; i < 3; i++) {
				c[i] += o[i];
			}
			int[] chain = chainOf.getOrDefault(e.get("uuid").getAsString(), new int[0]);
			boolean faces = e.has("faces") && e.get("faces").isJsonObject() && e.getAsJsonObject("faces").size() > 0;
			cubes.add(new Cube(e.has("name") ? e.get("name").getAsString() : "?", chain, c, re, half, faces));
		}
	}

	private void walk(JsonObject g, int[] chain, Map<String, int[]> chainOf) {
		int index = bones.size();
		String name = g.get("name").getAsString();
		bones.add(new Os(name, vec(g, "origin"), vec(g, "rotation"), chain.length > 0 ? chain[0] : -1));
		byName.putIfAbsent(name, index);
		int[] mine = new int[chain.length + 1];
		mine[0] = index;
		System.arraycopy(chain, 0, mine, 1, chain.length);
		if (g.has("children")) {
			for (JsonElement c : g.getAsJsonArray("children")) {
				if (c.isJsonObject()) {
					walk(c.getAsJsonObject(), mine, chainOf);
				} else {
					chainOf.put(c.getAsString(), mine);
				}
			}
		}
	}

	private static double[] vec(JsonObject o, String key) {
		double[] v = new double[3];
		if (o.has(key) && o.get(key).isJsonArray()) {
			JsonArray a = o.getAsJsonArray(key);
			for (int i = 0; i < 3 && i < a.size(); i++) {
				v[i] = a.get(i).getAsDouble();
			}
		}
		return v;
	}

	/** L'index d'un os, -1 s'il n'existe pas. */
	int bone(String name) {
		return byName.getOrDefault(name, -1);
	}

	/**
	 * Par os, sa transformation dans le modèle dans cette pose (rotation de la pose ajoutée à celle de l'os, comme
	 * {@code BbModel}) : {R (9, par lignes), t (3)}.
	 */
	double[][] world(Map<String, double[]> pose) {
		double[][] out = new double[bones.size()][];
		for (int i = 0; i < bones.size(); i++) {
			world(i, pose, out);
		}
		return out;
	}

	private double[] world(int i, Map<String, double[]> pose, double[][] out) {
		if (out[i] != null) {
			return out[i];
		}
		Os b = bones.get(i);
		double[] p = pose.getOrDefault(b.name, new double[3]);
		double[] r = rotation(b.rotation[0] + p[0], b.rotation[1] + p[1], b.rotation[2] + p[2]);
		double[] ro = mul(r, b.origin);
		double[] t = {b.origin[0] - ro[0], b.origin[1] - ro[1], b.origin[2] - ro[2]};
		if (b.parent >= 0) {
			double[] pw = world(b.parent, pose, out);
			double[] pr = java.util.Arrays.copyOf(pw, 9);
			double[] pt = mul(pr, t);
			r = mulM(pr, r);
			t = new double[] {pt[0] + pw[9], pt[1] + pw[10], pt[2] + pw[11]};
		}
		double[] w = new double[12];
		System.arraycopy(r, 0, w, 0, 9);
		System.arraycopy(t, 0, w, 9, 3);
		out[i] = w;
		return w;
	}

	/** Les huit coins d'une boîte (px). */
	static double[][] coins(Box b) {
		double[][] out = new double[8][];
		for (int i = 0; i < 8; i++) {
			out[i] = b.at(new double[] {(i & 1) != 0 ? b.e[0] : -b.e[0], (i & 2) != 0 ? b.e[1] : -b.e[1], (i & 4) != 0 ? b.e[2] : -b.e[2]});
		}
		return out;
	}

	/** Le cube {@code k} dans cette pose ({@link #world}). */
	Box box(int k, double[][] world) {
		Cube q = cubes.get(k);
		if (q.bone() < 0) {
			return new Box(q.c.clone(), q.r.clone(), q.e);
		}
		double[] w = world[q.bone()];
		double[] r = java.util.Arrays.copyOf(w, 9);
		double[] c = mul(r, q.c);
		return new Box(new double[] {c[0] + w[9], c[1] + w[10], c[2] + w[11]}, mulM(r, q.r), q.e);
	}

	/** Le pivot de l'os {@code b} dans le modèle, dans cette pose. */
	double[] pivot(int b, double[][] world) {
		double[] w = world[b], o = bones.get(b).origin;
		double[] p = mul(java.util.Arrays.copyOf(w, 9), o);
		return new double[] {p[0] + w[9], p[1] + w[10], p[2] + w[11]};
	}

	// ------------------------------------------------------------------ mesures

	/**
	 * L'enfoncement de deux boîtes (px, jeu compris : chacune grossie de {@code jeu}/2), 0 si elles sont séparées : le plus
	 * petit recouvrement sur les 15 axes séparateurs (comme {@code swing_check.py} et {@code verif.py}).
	 */
	static double depth(Box a, Box b, double jeu) {
		double[] ea = {a.e[0] + jeu / 2, a.e[1] + jeu / 2, a.e[2] + jeu / 2}, eb = {b.e[0] + jeu / 2, b.e[1] + jeu / 2, b.e[2] + jeu / 2};
		double[] d = {b.c[0] - a.c[0], b.c[1] - a.c[1], b.c[2] - a.c[2]};
		double best = Double.POSITIVE_INFINITY;
		double[] l = new double[3];
		for (int k = 0; k < 15; k++) {
			if (k < 3) {
				col(a.r, k, l);
			} else if (k < 6) {
				col(b.r, k - 3, l);
			} else {
				double[] u = new double[3], v = new double[3];
				col(a.r, (k - 6) / 3, u);
				col(b.r, (k - 6) % 3, v);
				l[0] = u[1] * v[2] - u[2] * v[1];
				l[1] = u[2] * v[0] - u[0] * v[2];
				l[2] = u[0] * v[1] - u[1] * v[0];
				double n = Math.sqrt(l[0] * l[0] + l[1] * l[1] + l[2] * l[2]);
				if (n <= 1e-6) {
					continue;
				}
				l[0] /= n;
				l[1] /= n;
				l[2] /= n;
			}
			double p = proj(a.r, ea, l) + proj(b.r, eb, l) - Math.abs(d[0] * l[0] + d[1] * l[1] + d[2] * l[2]);
			if (p <= 0) {
				return 0;
			}
			best = Math.min(best, p);
		}
		return best;
	}

	private static void col(double[] r, int j, double[] out) {
		out[0] = r[j];
		out[1] = r[3 + j];
		out[2] = r[6 + j];
	}

	private static double proj(double[] r, double[] e, double[] l) {
		double s = 0;
		for (int j = 0; j < 3; j++) {
			s += e[j] * Math.abs(r[j] * l[0] + r[3 + j] * l[1] + r[6 + j] * l[2]);
		}
		return s;
	}

	// ------------------------------------------------------------------ le balancement (swing_check.py)

	/** Le jeu (px) : deux cubes plus proches se touchent ; la tolérance de ce qui touche déjà au repos ; le cône (degrés). */
	static final double JEU = 0.6, TOL = 0.35, CONE = MontureRig.SWING_MAX;

	/** Un contact pendant le balancement : profondeur (px, jeu compris, au centième), inclinaison, azimut, cubes et os touché. */
	record Contact(double dd, double th, double az, String in, String out, String bone) implements Comparable<Contact> {
		@Override
		public int compareTo(Contact o) {
			int c = Double.compare(dd, o.dd);
			c = c != 0 ? c : Double.compare(th, o.th);
			c = c != 0 ? c : Double.compare(az, o.az);
			c = c != 0 ? c : in.compareTo(o.in);
			c = c != 0 ? c : out.compareTo(o.out);
			return c != 0 ? c : bone.compareTo(o.bone);
		}
	}

	/** Ce qui touche au repos : profondeur (au centième), cube de l'os, cube touché, son os. */
	record Repos(double dd, String in, String out, String bone) implements Comparable<Repos> {
		@Override
		public int compareTo(Repos o) {
			int c = Double.compare(dd, o.dd);
			c = c != 0 ? c : in.compareTo(o.in);
			c = c != 0 ? c : out.compareTo(o.out);
			return c != 0 ? c : bone.compareTo(o.bone);
		}
	}

	/** Le rapport d'un os balancé, champ pour champ celui de {@code verifie} dans {@code swing_check.py}. */
	static final class Rapport {
		final String bone;
		int cubes;
		final List<Contact> contacts = new ArrayList<>();
		final List<Repos> repos = new ArrayList<>(), dedans = new ArrayList<>();
		final List<Integer> attache = new ArrayList<>();
		double[] rotation = new double[3];
		Contact pire;
		/** La plus petite inclinaison qui touche ; celles qui traversent sur un axe, en diagonale (NaN : jamais). */
		double frole = Double.NaN, axes = Double.NaN, diag = Double.NaN;

		Rapport(String bone) {
			this.bone = bone;
		}

		/** Un os traverse-t-il (au-delà du jeu) quelque part dans son cône ? */
		boolean traverse() {
			return !Double.isNaN(axes) || !Double.isNaN(diag);
		}

		/** Le résumé que compare {@link MontureSwingDegagementTest} à la sortie de l'outil. */
		String resume() {
			StringBuilder s = new StringBuilder(bone).append('|').append(cubes);
			if (cubes == 0) {
				return s.toString();
			}
			s.append("|a").append(attache.size());
			if (!dedans.isEmpty()) {
				Repos r = dedans.get(0);
				s.append(String.format(java.util.Locale.ROOT, "|dedans %.2f %s %s %s", r.dd, r.in, r.out, r.bone));
			}
			if (pire == null) {
				return s.append("|ok").toString();
			}
			s.append(String.format(java.util.Locale.ROOT, "|pire %.2f %.1f %.1f %s %s %s|frole %.1f|axes %s|diag %s", pire.dd, pire.th, pire.az, pire.in,
					pire.out, pire.bone, frole, Double.isNaN(axes) ? "-" : String.format(java.util.Locale.ROOT, "%.1f", axes),
					Double.isNaN(diag) ? "-" : String.format(java.util.Locale.ROOT, "%.1f", diag)));
			return s.toString();
		}
	}

	/** Un os à balancer : {@code swing_<n>}, ou un des noms de {@code comme} (exact, ou un début qui finit par « _ »). */
	static boolean swing(String name, String... comme) {
		if (name.startsWith("swing_")) {
			return true;
		}
		for (String c : comme) {
			if (name.equals(c) || (c.endsWith("_") && name.startsWith(c))) {
				return true;
			}
		}
		return false;
	}

	/** Cet azimut est-il sur un axe (le bas vers l'avant, l'arrière ou un côté) plutôt qu'en diagonale ? */
	static boolean axe(double az) {
		return Math.abs(((az + 45) % 90 + 90) % 90 - 45) < 1e-6;
	}

	/**
	 * Chaque os à balancer balayé dans son cône ({@code inclinaisons} pas jusqu'à {@code cone}, {@code azimuts} directions),
	 * tous à la même pose, le reste au repos : ce que fait {@code verifie} dans {@code swing_check.py}, pas à pas. Un cube de
	 * l'os qui entre dans un cube hors de l'os est un contact ; ce qui touche déjà au repos ne compte que s'il s'enfonce de
	 * plus de {@code tol}, et jamais pour l'attache (les cubes de l'os qui contiennent son pivot).
	 */
	List<Rapport> balance(double jeu, int azimuts, int inclinaisons, double cone, double tol, String... comme) {
		double[][] rest = world(Map.of());
		List<Integer> swings = new ArrayList<>();
		for (int b = 0; b < bones.size(); b++) {
			if (swing(bones.get(b).name, comme)) {
				swings.add(b);
			}
		}
		List<Rapport> res = new ArrayList<>();
		for (int bone : swings) {
			Rapport rep = new Rapport(bones.get(bone).name);
			res.add(rep);
			List<Integer> inside = new ArrayList<>(), outside = new ArrayList<>();
			for (int k = 0; k < cubes.size(); k++) {
				(cubes.get(k).in(bone) ? inside : outside).add(k);
			}
			rep.cubes = inside.size();
			if (inside.isEmpty()) {
				continue;
			}
			double[] pivot = pivot(bone, rest);
			Map<Integer, Box> inRest = new java.util.LinkedHashMap<>();
			for (int k : inside) {
				inRest.put(k, box(k, rest));
			}
			java.util.Set<String> attacheNames = new java.util.HashSet<>();
			for (int k : inside) {
				Box a = inRest.get(k);
				boolean in = true;
				for (int j = 0; j < 3; j++) {
					double l = (pivot[0] - a.c[0]) * a.r[j] + (pivot[1] - a.c[1]) * a.r[3 + j] + (pivot[2] - a.c[2]) * a.r[6 + j];
					in &= Math.abs(l) <= a.e[j] + jeu / 2;
				}
				if (in) {
					rep.attache.add(k);
					attacheNames.add(cubes.get(k).name);
				}
			}
			double reach = 0;
			for (Box a : inRest.values()) {
				reach = Math.max(reach, norm(a.c, pivot) + norm(a.e));
			}
			reach += jeu;
			List<Integer> near = new ArrayList<>();
			Map<Integer, Box> outRest = new HashMap<>();
			for (int k : outside) {
				Box b = box(k, rest);
				if (norm(b.c, pivot) <= 2 * reach + norm(b.e) + jeu) {
					near.add(k);
					outRest.put(k, b);
				}
			}
			Map<Long, Double> base = new HashMap<>();
			for (int ia : inside) {
				for (int ib : near) {
					double dd = depth(inRest.get(ia), outRest.get(ib), jeu);
					if (dd > 0) {
						base.put(key(ia, ib), dd);
						Cube ob = cubes.get(ib);
						rep.repos.add(new Repos(round(dd, 2), cubes.get(ia).name, ob.name, boneName(ob)));
					}
				}
			}
			rep.repos.sort(java.util.Comparator.reverseOrder());
			for (Repos r : rep.repos) {
				if (r.dd > jeu && !attacheNames.contains(r.in)) {
					rep.dedans.add(r);
				}
			}
			rep.rotation = bones.get(bone).rotation.clone();
			for (int s = 1; s <= inclinaisons; s++) {
				double th = cone * s / inclinaisons;
				for (int q = 0; q < azimuts; q++) {
					double az = 360.0 * q / azimuts;
					double x = th * Math.cos(Math.toRadians(az)), z = th * Math.sin(Math.toRadians(az));
					Map<String, double[]> pose = new HashMap<>();
					for (int b : swings) {
						pose.put(bones.get(b).name, new double[] {x, 0, z});
					}
					double[][] w = world(pose);
					List<Box> outPose = new ArrayList<>(near.size());
					for (int ib : near) {
						outPose.add(box(ib, w));
					}
					for (int ia : inside) {
						Box a = box(ia, w);
						for (int n = 0; n < near.size(); n++) {
							Box b = outPose.get(n);
							int ib = near.get(n);
							if (norm(a.c, b.c) > norm(a.e) + norm(b.e) + jeu) {
								continue;
							}
							double dd = depth(a, b, jeu);
							double r0 = base.getOrDefault(key(ia, ib), 0.0);
							if (dd <= 0 || (r0 > 0 && (rep.attache.contains(ia) || dd <= r0 + tol))) {
								continue;
							}
							Cube ob = cubes.get(ib);
							rep.contacts.add(new Contact(round(dd, 2), round(th, 1), az, cubes.get(ia).name, ob.name, boneName(ob)));
						}
					}
				}
			}
			if (!rep.contacts.isEmpty()) {
				rep.pire = java.util.Collections.max(rep.contacts);
				rep.frole = Double.POSITIVE_INFINITY;
				rep.axes = rep.diag = Double.POSITIVE_INFINITY;
				for (Contact c : rep.contacts) {
					rep.frole = Math.min(rep.frole, c.th);
					if (c.dd > jeu) {
						if (axe(c.az)) {
							rep.axes = Math.min(rep.axes, c.th);
						} else {
							rep.diag = Math.min(rep.diag, c.th);
						}
					}
				}
				rep.axes = Double.isInfinite(rep.axes) ? Double.NaN : rep.axes;
				rep.diag = Double.isInfinite(rep.diag) ? Double.NaN : rep.diag;
			}
		}
		return res;
	}

	/** Le balancement aux réglages de l'outil (24 azimuts × 5 inclinaisons, jeu 0,6 px, tolérance 0,35 px, cône de 25°). */
	List<Rapport> balance(String... comme) {
		return balance(JEU, 24, 5, CONE, TOL, comme);
	}

	private String boneName(Cube c) {
		return c.bone() >= 0 ? bones.get(c.bone()).name : "-";
	}

	private static long key(int a, int b) {
		return ((long) a << 32) | (b & 0xffffffffL);
	}

	private static double norm(double[] a, double[] b) {
		return Math.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1]) + (a[2] - b[2]) * (a[2] - b[2]));
	}

	private static double norm(double[] a) {
		return Math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2]);
	}

	/** L'arrondi de Python ({@code round(v, n)}) : au plus proche de la valeur binaire exacte, au pair en cas d'égalité. */
	static double round(double v, int n) {
		return new java.math.BigDecimal(v).setScale(n, java.math.RoundingMode.HALF_EVEN).doubleValue();
	}

	// ------------------------------------------------------------------ modèles faits à la main (pour les tests)

	/** Un os (groupe Blockbench) de pivot (x, y, z), avec ses enfants (os, ou uuid de cube). */
	static JsonObject os(String name, double x, double y, double z, Object... children) {
		JsonObject g = new JsonObject();
		g.addProperty("name", name);
		g.addProperty("uuid", "g_" + name);
		JsonArray o = new JsonArray();
		o.add(x);
		o.add(y);
		o.add(z);
		g.add("origin", o);
		JsonArray c = new JsonArray();
		for (Object k : children) {
			if (k instanceof JsonObject j) {
				c.add(j);
			} else {
				c.add((String) k);
			}
		}
		g.add("children", c);
		return g;
	}

	/** Un cube de {@code from} à {@code to} (px), six faces ; ajouté à {@code els}, son uuid rendu. */
	static String cube(JsonArray els, String name, double x1, double y1, double z1, double x2, double y2, double z2) {
		JsonObject e = new JsonObject();
		e.addProperty("name", name);
		e.addProperty("uuid", "e_" + name + "_" + els.size());
		JsonArray from = new JsonArray(), to = new JsonArray();
		from.add(x1);
		from.add(y1);
		from.add(z1);
		to.add(x2);
		to.add(y2);
		to.add(z2);
		e.add("from", from);
		e.add("to", to);
		JsonObject faces = new JsonObject();
		for (String side : new String[] {"north", "south", "west", "east", "up", "down"}) {
			JsonObject f = new JsonObject();
			JsonArray uv = new JsonArray();
			for (int i = 0; i < 4; i++) {
				uv.add(i < 2 ? 0 : 1);
			}
			f.add("uv", uv);
			f.addProperty("texture", 0);
			faces.add(side, f);
		}
		e.add("faces", faces);
		els.add(e);
		return e.get("uuid").getAsString();
	}

	/** Un modèle de ces cubes et de ces os racines. */
	static JsonObject modele(JsonArray els, JsonObject... roots) {
		JsonObject out = new JsonObject();
		out.add("elements", els);
		JsonArray outliner = new JsonArray();
		for (JsonObject r : roots) {
			outliner.add(r);
		}
		out.add("outliner", outliner);
		return out;
	}

	// ------------------------------------------------------------------ rotations (celles du socle)

	/** La rotation Blockbench (degrés), Rz · Ry · Rx comme {@code BbModel.rotationMatrix} (3 × 3 par lignes). */
	static double[] rotation(double x, double y, double z) {
		double[] m = new double[9], tmp = new double[9];
		MontureBalancier.identity(m);
		MontureBalancier.rotate(m, x, y, z, tmp);
		return m;
	}

	static double[] mul(double[] m, double[] v) {
		return new double[] {m[0] * v[0] + m[1] * v[1] + m[2] * v[2], m[3] * v[0] + m[4] * v[1] + m[5] * v[2], m[6] * v[0] + m[7] * v[1] + m[8] * v[2]};
	}

	static double[] mulM(double[] a, double[] b) {
		double[] out = new double[9];
		for (int i = 0; i < 3; i++) {
			for (int j = 0; j < 3; j++) {
				out[3 * i + j] = a[3 * i] * b[j] + a[3 * i + 1] * b[3 + j] + a[3 * i + 2] * b[6 + j];
			}
		}
		return out;
	}
}
