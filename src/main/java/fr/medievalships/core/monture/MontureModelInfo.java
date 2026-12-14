package fr.medievalships.core.monture;

import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.TreeMap;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;

/**
 * 1.50.0 (équipe F) : ce que le jeu lit du modèle d'une monture ({@code .bbmodel}) hors du dessin : les noms de ses os, ses
 * repères (les groupes vides {@code seat_<n>}, {@code hitch_<n>}, {@code smoke_<n>} : leur pivot), son encombrement et le
 * rayon de chacune de ses roues. Le serveur s'en sert pour les places, l'attelage et les collisions, le client pour les
 * passagers, la fumée et le roulement des roues.
 *
 * <p>Repère : celui du jeu, en blocs, l'avant vers +z ({@code x = -bbX/16, y = bbY/16, z = -bbZ/16}, comme
 * {@code client.model.BbModel}), multiplié par l'échelle de la fiche. Les pivots et les cubes sont lus tels qu'au repos,
 * sans les rotations des groupes (un repère dans un groupe tourné reste à son pivot). Les roues font exception (1.54.0) :
 * leur rayon se lit sur leurs cubes tournés comme le rendu les dessine ({@link #wheelRadius(double[])}).
 */
public final class MontureModelInfo {
	/** Le nombre de places et de repères lus au plus. */
	public static final int SEATS = MontureFiche.PLACES_MAX, MARKERS = 16;

	private final Set<String> bones;
	private final double[][] seats;
	private final Map<Integer, double[]> hitches;
	private final List<double[]> smokes;
	private final double[] bounds;
	private final Map<String, Double> wheelRadii;
	private final int cubes;
	/**
	 * 1.51.0 (équipe R) : la longueur des pattes et la distance des pieds au centre (blocs ; 0 : pas de pattes), ce qu'une patte
	 * tendue gagne sur sa hauteur au repos (rapport ≥ 1).
	 */
	private double legLength, legReach, legSlack = 1;
	/**
	 * 1.54.0 (équipe R) : l'encombrement du corps, sans les brancards ni le timon (les os {@code shaft}, {@code shaft_*} et ce
	 * qu'ils portent) ; le pivot de chaque roue (la plus extérieure de son groupe : son essieu) ; l'étendue en z des patins
	 * {@code skid_*} ({min, max}, null sans patin).
	 */
	private double[] bodyBounds;
	private Map<String, double[]> wheelCenters = Map.of();
	private double[] skidSpan;
	/** 1.54.5 (R11) : l'encombrement de la tête (l'os {@code head} et tout ce qu'il porte), null sans tête. */
	private double[] headBounds;

	private MontureModelInfo(Set<String> bones, double[][] seats, Map<Integer, double[]> hitches, List<double[]> smokes, double[] bounds,
			Map<String, Double> wheelRadii, int cubes) {
		this.bones = bones;
		this.seats = seats;
		this.hitches = hitches;
		this.smokes = smokes;
		this.bounds = bounds;
		this.wheelRadii = wheelRadii;
		this.cubes = cubes;
	}

	/** Lit un modèle de son texte ; null s'il est illisible. */
	public static MontureModelInfo parse(String texte, double echelle) {
		try {
			JsonElement e = JsonParser.parseString(texte);
			return e != null && e.isJsonObject() ? of(e.getAsJsonObject(), echelle) : null;
		} catch (RuntimeException ex) {
			return null;
		}
	}

	/** Lit un modèle de son JSON (un modèle sans {@code outliner} donne un modèle vide). */
	public static MontureModelInfo of(JsonObject root, double echelle) {
		double k = Double.isFinite(echelle) && echelle > 0 ? echelle : 1.0;
		Map<String, JsonObject> elements = new HashMap<>();
		if (root.has("elements") && root.get("elements").isJsonArray()) {
			for (JsonElement e : root.getAsJsonArray("elements")) {
				if (e.isJsonObject() && e.getAsJsonObject().has("uuid")) {
					elements.put(e.getAsJsonObject().get("uuid").getAsString(), e.getAsJsonObject());
				}
			}
		}
		Walk w = new Walk(elements, k);
		if (root.has("outliner") && root.get("outliner").isJsonArray()) {
			for (JsonElement e : root.getAsJsonArray("outliner")) {
				if (e.isJsonObject()) {
					w.group(e.getAsJsonObject(), null);
				} else if (e.isJsonPrimitive()) {
					w.cube(elements.get(e.getAsString()), null);
				}
			}
		}
		double[][] seats = new double[SEATS][];
		for (Map.Entry<Integer, double[]> s : w.seats.entrySet()) {
			if (s.getKey() >= 0 && s.getKey() < SEATS) {
				seats[s.getKey()] = s.getValue();
			}
		}
		double[] bounds = w.min[0] > w.max[0] ? new double[] {-0.5, 0, -0.5, 0.5, 1, 0.5}
				: new double[] {w.min[0], w.min[1], w.min[2], w.max[0], w.max[1], w.max[2]};
		Map<String, Double> radii = new LinkedHashMap<>();
		for (Map.Entry<String, double[]> r : w.wheelSpan.entrySet()) {
			double[] s = r.getValue();
			if (s[0] <= s[1]) {
				radii.put(r.getKey(), Math.max(0.05, wheelRadius(s)));
			}
		}
		MontureModelInfo info = new MontureModelInfo(Collections.unmodifiableSet(w.bones), seats, Collections.unmodifiableMap(new TreeMap<>(w.hitches)),
				Collections.unmodifiableList(new ArrayList<>(w.smokes.values())), bounds, Collections.unmodifiableMap(radii), w.cubes);
		info.bodyBounds = w.bodyMin[0] > w.bodyMax[0] ? bounds
				: new double[] {w.bodyMin[0], w.bodyMin[1], w.bodyMin[2], w.bodyMax[0], w.bodyMax[1], w.bodyMax[2]};
		info.wheelCenters = Collections.unmodifiableMap(w.wheelCenters);
		info.skidSpan = w.skidSpan[0] <= w.skidSpan[1] ? w.skidSpan.clone() : null;
		info.headBounds = w.headMin[0] > w.headMax[0] ? null
				: new double[] {w.headMin[0], w.headMin[1], w.headMin[2], w.headMax[0], w.headMax[1], w.headMax[2]};
		double shortest = Double.MAX_VALUE, far = 0, slack = Double.MAX_VALUE;
		for (double[] l : w.legs.values()) {
			if (l[3] < l[1]) {
				double h = l[1] - l[3];
				shortest = Math.min(shortest, h);
				far = Math.max(far, Math.hypot(l[0], l[2]));
				// tendue : hanche → genou, puis genou → sol
				double reach = Double.isNaN(l[4]) ? h : Math.hypot(l[1] - l[4], l[2] - l[5]) + Math.max(0, l[4] - l[3]);
				slack = Math.min(slack, Math.max(1, reach / h));
			}
		}
		if (shortest < Double.MAX_VALUE && shortest > 1e-3) {
			info.legLength = shortest;
			info.legReach = far;
			info.legSlack = slack;
		}
		return info;
	}

	/** Le modèle de secours (absent, illisible) : celui de {@link MontureFallbackModel}, à la taille de la fiche. */
	public static MontureModelInfo fallback(MontureFiche f) {
		return of(MontureFallbackModel.build(f), f.echelle());
	}

	// ------------------------------------------------------------------ accès

	/** Les noms des groupes du modèle, en minuscules. */
	public Set<String> bones() {
		return bones;
	}

	public boolean has(String bone) {
		return bones.contains(bone.toLowerCase(Locale.ROOT));
	}

	/** A-t-il un os dont le nom commence ainsi ? */
	public boolean hasPrefix(String prefix) {
		for (String b : bones) {
			if (b.startsWith(prefix)) {
				return true;
			}
		}
		return false;
	}

	/** Le repère {@code seat_<i>} (x, y, z), ou null. */
	public double[] seat(int i) {
		return i >= 0 && i < seats.length ? seats[i] : null;
	}

	/** Le nombre de repères de place {@code seat_0..seat_4} consécutifs depuis 0. */
	public int seatCount() {
		int n = 0;
		while (n < seats.length && seats[n] != null) {
			n++;
		}
		return n;
	}

	/** Les repères {@code hitch_<n>} par numéro (véhicule : où se tient chaque animal ; animal : son poitrail). */
	public Map<Integer, double[]> hitches() {
		return hitches;
	}

	/** Les repères {@code smoke_<n>} dans l'ordre de leurs numéros. */
	public List<double[]> smokes() {
		return smokes;
	}

	/** L'encombrement des cubes {minX, minY, minZ, maxX, maxY, maxZ}. */
	public double[] bounds() {
		return bounds;
	}

	/** La longueur (z) de l'encombrement. */
	public double length() {
		return bounds[5] - bounds[2];
	}

	/**
	 * 1.54.0 (équipe R) : l'encombrement du corps {minX, minY, minZ, maxX, maxY, maxZ}, sans les brancards ni le timon (les os
	 * {@code shaft}, {@code shaft_*} et tout ce qu'ils portent) : la boîte d'un véhicule ne s'allonge pas avec eux. Celui de
	 * {@link #bounds} sans brancard (un animal, un véhicule autonome).
	 */
	public double[] bodyBounds() {
		return bodyBounds;
	}

	/**
	 * 1.54.5 (R11) : l'encombrement de la tête au repos {minX, minY, minZ, maxX, maxY, maxZ} (blocs, repère de la monture) :
	 * les cubes de l'os {@code head} et de tout ce qu'il porte (la mâchoire, les cornes) ; null sans os {@code head}. Les
	 * captures en jeu de la tête la cadrent.
	 */
	public double[] headBounds() {
		return headBounds == null ? null : headBounds.clone();
	}

	/** 1.54.0 (équipe R) : la longueur (z) du corps, sans les brancards ni le timon. */
	public double bodyLength() {
		return bodyBounds[5] - bodyBounds[2];
	}

	/** 1.54.0 (équipe R) : le pivot {x, y, z} de chaque roue {@code wheel_*} (la plus extérieure de son groupe : son moyeu). */
	public Map<String, double[]> wheelCenters() {
		return wheelCenters;
	}

	/** 1.54.0 (équipe R) : l'étendue en z des cubes des patins {@code skid_*} {min, max}, ou null sans patin. */
	public double[] skidSpan() {
		return skidSpan;
	}

	/**
	 * 1.54.0 (équipe R) : le z de l'essieu arrière (blocs), NaN sans roue : la moyenne des roues à moins de
	 * {@link #AXLE_TOLERANCE} de la plus en arrière. L'essieu unique d'une charrette, la roue arrière d'une moto.
	 */
	public double rearAxleZ() {
		double[] zs = new double[wheelCenters.size()];
		int i = 0;
		for (double[] c : wheelCenters.values()) {
			zs[i++] = c[2];
		}
		return rearAxle(zs);
	}

	/** Les roues d'un même essieu ne sont pas à plus de 15 cm l'une de l'autre en long. */
	public static final double AXLE_TOLERANCE = 0.15;

	/** Le z de l'essieu arrière parmi ces z de roues (le même calcul pour le serveur et pour le rendu) ; NaN sans roue. */
	public static double rearAxle(double[] zs) {
		double lo = Double.MAX_VALUE;
		for (double z : zs) {
			if (Double.isFinite(z)) {
				lo = Math.min(lo, z);
			}
		}
		if (lo == Double.MAX_VALUE) {
			return Double.NaN;
		}
		double sum = 0;
		int n = 0;
		for (double z : zs) {
			if (Double.isFinite(z) && z < lo + AXLE_TOLERANCE) {
				sum += z;
				n++;
			}
		}
		return sum / n;
	}

	/**
	 * Le rayon d'une roue (os {@code wheel_*}, blocs), ou {@code def} : la hauteur de son pivot (son moyeu) au-dessus de son
	 * point le plus bas, ses cubes tournés comme le rendu les dessine au repos ({@link #wheelRadius(double[])}).
	 */
	public double wheelRadius(String bone, double def) {
		Double r = wheelRadii.get(bone.toLowerCase(Locale.ROOT));
		return r == null ? def : r;
	}

	public Map<String, Double> wheelRadii() {
		return wheelRadii;
	}

	/**
	 * 1.54.0 (équipe R, R6) : le rayon d'une roue de ce qu'en lit le modèle {yBas, yHaut, yPivot} (blocs ; ses cubes tournés,
	 * leur {@code inflate} compris) : la hauteur de son pivot au-dessus de son point le plus bas, ce qui touche le sol au repos
	 * (le bord de la jante, ou ses crampons s'ils dépassent dessous). Jusqu'en 1.53.4, la moitié de la hauteur de ses cubes
	 * non tournés : une jante faite de segments tournés n'a de cube droit qu'en haut, les rayons droits donnaient le bas, et le
	 * rayon lu était de 0,5 à 0,8 px trop court. Un pivot hors de la roue (un modèle faux) : la moitié de sa hauteur.
	 */
	static double wheelRadius(double[] span) {
		double half = (span[1] - span[0]) / 2, below = span[2] - span[0];
		return below > 0 && below <= 2 * half + 1e-9 ? below : half;
	}

	public int cubes() {
		return cubes;
	}

	/**
	 * 1.51.0 (équipe R) : la longueur des pattes (blocs, à l'échelle de la fiche) : pour la plus courte des pattes
	 * {@code leg_fl, leg_fr, leg_bl, leg_br, leg_l, leg_r}, la hauteur de son pivot (l'épaule, la hanche) au-dessus du bas de
	 * ses cubes ; 0 sans pattes. La foulée des allures en vient ({@code client.model.MontureAllure}).
	 */
	public double legLength() {
		return legLength;
	}

	/** 1.51.0 (équipe R) : la plus grande distance à l'horizontale d'un pivot de patte au centre du modèle (blocs ; 0 sans pattes). */
	public double legReach() {
		return legReach;
	}

	/**
	 * 1.51.0 (équipe R) : ce qu'une patte tendue gagne sur sa hauteur au repos (hanche → genou → sol, rapporté à la hauteur de
	 * la hanche ; le plus petit des pattes, 1 pour une patte droite) : la portée d'un pas.
	 */
	public double legSlack() {
		return legSlack;
	}

	/**
	 * Les os obligatoires du contrat qui manquent : {@code root}, {@code body}, {@code seat_0} ; un animal : {@code neck},
	 * {@code head} et ses pattes ({@code leg_l/leg_r} pour un bipède, les quatre {@code leg_*} sinon) ; un véhicule : au
	 * moins une roue {@code wheel_*} ou un patin {@code skid_*}.
	 */
	public List<String> missing(MontureFiche f) {
		List<String> out = new ArrayList<>();
		for (String b : new String[] {"root", "body", "seat_0"}) {
			if (!has(b)) {
				out.add(b);
			}
		}
		if (f.sorte() == MontureFiche.Sorte.ANIMAL) {
			for (String b : new String[] {"neck", "head"}) {
				if (!has(b)) {
					out.add(b);
				}
			}
			String[] legs = f.allure() == MontureFiche.Allure.BIPEDE ? new String[] {"leg_l", "leg_r"} : new String[] {"leg_fl", "leg_fr", "leg_bl", "leg_br"};
			for (String b : legs) {
				if (!has(b)) {
					out.add(b);
				}
			}
		} else if (!hasPrefix("wheel_") && !hasPrefix("skid_")) {
			out.add("wheel_* ou skid_*");
		}
		return out;
	}

	// ------------------------------------------------------------------ lecture de l'arbre

	private static final class Walk {
		static final Set<String> LEGS = Set.of("leg_fl", "leg_fr", "leg_bl", "leg_br", "leg_l", "leg_r");
		final Map<String, JsonObject> elements;
		final double k;
		final Set<String> bones = new LinkedHashSet<>();
		final Map<Integer, double[]> seats = new HashMap<>();
		final Map<Integer, double[]> hitches = new HashMap<>();
		final Map<Integer, double[]> smokes = new TreeMap<>();
		final double[] min = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE};
		final double[] max = {-Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
		/**
		 * Par roue : {yMin, yMax} de ses cubes tournés comme au rendu (leur rotation, celle de la roue et des groupes qu'elle
		 * porte, leur {@code inflate}), le y de son pivot (blocs).
		 */
		final Map<String, double[]> wheelSpan = new LinkedHashMap<>();
		/** 1.54.0 (R6) : les rotations des groupes de la roue en cours, de la roue au groupe du cube : {pivot (px), matrice}. */
		private List<double[]> wheelChain = new ArrayList<>();
		/** 1.54.0 : le corps sans les brancards, le pivot de chaque roue, l'étendue en z des patins. */
		final double[] bodyMin = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE};
		final double[] bodyMax = {-Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
		final Map<String, double[]> wheelCenters = new LinkedHashMap<>();
		final double[] skidSpan = {Double.MAX_VALUE, -Double.MAX_VALUE};
		/** 1.54.5 (R11) : la tête et ce qu'elle porte. */
		final double[] headMin = {Double.MAX_VALUE, Double.MAX_VALUE, Double.MAX_VALUE};
		final double[] headMax = {-Double.MAX_VALUE, -Double.MAX_VALUE, -Double.MAX_VALUE};
		private boolean inShaft, inSkid, inHead;
		/** 1.51.0 : par patte {@code leg_*} : {x, y, z} de son pivot, le bas de ses cubes, {y, z} du pivot de son genou (blocs). */
		final Map<String, double[]> legs = new LinkedHashMap<>();
		private String leg;
		int cubes;

		Walk(Map<String, JsonObject> elements, double k) {
			this.elements = elements;
			this.k = k;
		}

		void group(JsonObject g, String wheel) {
			String name = g.has("name") ? g.get("name").getAsString().trim().toLowerCase(Locale.ROOT) : "";
			bones.add(name);
			double[] o = local(vec(g, "origin"));
			int n = number(name);
			if (n >= 0) {
				if (name.startsWith("seat_")) {
					seats.putIfAbsent(n, o);
				} else if (name.startsWith("hitch_")) {
					hitches.putIfAbsent(n, o);
				} else if (name.startsWith("smoke_") && smokes.size() < MARKERS) {
					smokes.putIfAbsent(n, o);
				}
			}
			String w = wheel;
			List<double[]> outerChain = wheelChain;
			if (name.startsWith("wheel_")) {
				w = name;
				wheelSpan.putIfAbsent(name, new double[] {Double.MAX_VALUE, -Double.MAX_VALUE, o[1]});
				if (wheel == null) {
					wheelCenters.putIfAbsent(name, o);
				}
				wheelChain = new ArrayList<>();
			}
			if (w != null) {
				double[] t = turn(vec(g, "origin"), vec(g, "rotation"));
				if (t != null) {
					if (wheelChain == outerChain) {
						wheelChain = new ArrayList<>(outerChain);
					}
					wheelChain.add(t);
				}
			}
			if (g.has("visibility") && g.get("visibility").isJsonPrimitive() && !g.get("visibility").getAsBoolean()) {
				wheelChain = outerChain;
				return;
			}
			boolean outerShaft = inShaft, outerSkid = inSkid, outerHead = inHead;
			inShaft |= name.equals("shaft") || name.startsWith("shaft_");
			inSkid |= name.startsWith("skid_");
			inHead |= name.equals("head");
			String outer = leg;
			if (leg == null && LEGS.contains(name) && !legs.containsKey(name)) {
				leg = name;
				legs.put(name, new double[] {o[0], o[1], o[2], Double.MAX_VALUE, Double.NaN, Double.NaN});
			} else if (leg != null && name.equals(leg + "_low")) {
				double[] l = legs.get(leg);
				l[4] = o[1];
				l[5] = o[2];
			}
			if (g.has("children") && g.get("children").isJsonArray()) {
				for (JsonElement c : g.getAsJsonArray("children")) {
					if (c.isJsonObject()) {
						group(c.getAsJsonObject(), w);
					} else if (c.isJsonPrimitive()) {
						cube(elements.get(c.getAsString()), w);
					}
				}
			}
			leg = outer;
			inShaft = outerShaft;
			inSkid = outerSkid;
			inHead = outerHead;
			wheelChain = outerChain;
		}

		void cube(JsonObject el, String wheel) {
			if (el == null || (el.has("type") && !"cube".equals(el.get("type").getAsString()))) {
				return;
			}
			if (el.has("visibility") && el.get("visibility").isJsonPrimitive() && !el.get("visibility").getAsBoolean()) {
				return;
			}
			double[] a = local(vec(el, "from")), b = local(vec(el, "to"));
			for (int i = 0; i < 3; i++) {
				min[i] = Math.min(min[i], Math.min(a[i], b[i]));
				max[i] = Math.max(max[i], Math.max(a[i], b[i]));
			}
			if (!inShaft) {
				for (int i = 0; i < 3; i++) {
					bodyMin[i] = Math.min(bodyMin[i], Math.min(a[i], b[i]));
					bodyMax[i] = Math.max(bodyMax[i], Math.max(a[i], b[i]));
				}
			}
			if (inHead) {
				for (int i = 0; i < 3; i++) {
					headMin[i] = Math.min(headMin[i], Math.min(a[i], b[i]));
					headMax[i] = Math.max(headMax[i], Math.max(a[i], b[i]));
				}
			}
			if (inSkid) {
				skidSpan[0] = Math.min(skidSpan[0], Math.min(a[2], b[2]));
				skidSpan[1] = Math.max(skidSpan[1], Math.max(a[2], b[2]));
			}
			if (wheel != null) {
				wheelCube(el, wheelSpan.get(wheel));
			}
			if (leg != null) {
				double[] l = legs.get(leg);
				l[3] = Math.min(l[3], Math.min(a[1], b[1]));
			}
			cubes++;
		}

		/**
		 * 1.54.0 (R6) : les huit coins d'un cube d'une roue, comme le rendu les dessine au repos ({@code client.model.BbModel}) :
		 * gonflés de son {@code inflate}, tournés autour de son pivot, puis par les groupes de la roue, du plus proche à la roue
		 * elle-même ; leur y le plus bas et le plus haut dans {@code s}.
		 */
		void wheelCube(JsonObject el, double[] s) {
			double[] from = vec(el, "from"), to = vec(el, "to");
			double inflate = 0;
			if (el.has("inflate") && el.get("inflate").isJsonPrimitive()) {
				try {
					inflate = el.get("inflate").getAsDouble();
				} catch (RuntimeException ignored) {
					inflate = 0;
				}
			}
			double[] own = turn(vec(el, "origin"), vec(el, "rotation"));
			double[] p = new double[3];
			for (int c = 0; c < 8; c++) {
				for (int i = 0; i < 3; i++) {
					double lo = Math.min(from[i], to[i]) - inflate, hi = Math.max(from[i], to[i]) + inflate;
					p[i] = (c >> i & 1) == 0 ? lo : hi;
				}
				if (own != null) {
					apply(own, p);
				}
				for (int t = wheelChain.size() - 1; t >= 0; t--) {
					apply(wheelChain.get(t), p);
				}
				double y = p[1] / 16.0 * k;
				s[0] = Math.min(s[0], y);
				s[1] = Math.max(s[1], y);
			}
		}

		/**
		 * Une rotation Blockbench (degrés, ordre ZYX : R = Rz·Ry·Rx, comme {@code BbModel.rotationMatrix}) autour de ce pivot
		 * (px) : {pivot, matrice ligne par ligne} ; null sans rotation.
		 */
		static double[] turn(double[] origin, double[] deg) {
			if (deg[0] == 0 && deg[1] == 0 && deg[2] == 0) {
				return null;
			}
			double a = Math.toRadians(deg[0]), b = Math.toRadians(deg[1]), c = Math.toRadians(deg[2]);
			double ca = Math.cos(a), sa = Math.sin(a), cb = Math.cos(b), sb = Math.sin(b), cc = Math.cos(c), sc = Math.sin(c);
			return new double[] {origin[0], origin[1], origin[2], cc * cb, cc * sb * sa - sc * ca, cc * sb * ca + sc * sa, sc * cb, sc * sb * sa + cc * ca,
					sc * sb * ca - cc * sa, -sb, cb * sa, cb * ca};
		}

		/** p = R (p - pivot) + pivot (px). */
		static void apply(double[] t, double[] p) {
			double x = p[0] - t[0], y = p[1] - t[1], z = p[2] - t[2];
			p[0] = t[3] * x + t[4] * y + t[5] * z + t[0];
			p[1] = t[6] * x + t[7] * y + t[8] * z + t[1];
			p[2] = t[9] * x + t[10] * y + t[11] * z + t[2];
		}

		double[] local(double[] bb) {
			return new double[] {-bb[0] / 16.0 * k, bb[1] / 16.0 * k, -bb[2] / 16.0 * k};
		}

		static double[] vec(JsonObject o, String key) {
			double[] v = new double[3];
			if (o.has(key) && o.get(key).isJsonArray()) {
				JsonArray a = o.getAsJsonArray(key);
				for (int i = 0; i < 3 && i < a.size(); i++) {
					try {
						v[i] = a.get(i).getAsDouble();
					} catch (RuntimeException ignored) {
						v[i] = 0;
					}
				}
			}
			return v;
		}

		/** Le numéro d'un repère {@code seat_0}, {@code hitch_12}... ; -1 sinon. */
		static int number(String name) {
			int u = name.lastIndexOf('_');
			if (u < 0 || u == name.length() - 1) {
				return -1;
			}
			String p = name.substring(0, u);
			if (!p.equals("seat") && !p.equals("hitch") && !p.equals("smoke")) {
				return -1;
			}
			try {
				return Integer.parseInt(name.substring(u + 1));
			} catch (NumberFormatException e) {
				return -1;
			}
		}
	}
}
