package fr.medievalships.client.model;

import java.util.ArrayList;
import java.util.List;
import java.util.Locale;
import java.util.Set;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;

import fr.medievalships.core.monture.MontureFiche;

/**
 * 1.50.0 (équipe F) : l'animation procédurale d'une monture, par les noms des os de son modèle (le contrat du lot,
 * {@code docs/MONTURES.md}) : aucune image clé, tout suit le mouvement réel de la monture (sa vitesse, la distance
 * parcourue, ses virages, son accélération, sa mécanique). Java pur : aucune allocation par image (les tableaux de la
 * pose sont écrits en place), angles toujours bornés ({@link #LEG_MAX}...).
 *
 * <ul>
 * <li>animaux : {@code body} (souffle, balancement, roulis en virage), {@code neck}/{@code head} (hochement à l'allure,
 * regard vers le virage, coups d'œil à l'arrêt), {@code jaw}, {@code ear_l}/{@code ear_r} (frémissements, couchées en
 * course), pattes {@code leg_fl, leg_fr, leg_bl, leg_br} (pas à quatre temps, trot diagonal, galop) ou {@code leg_l,
 * leg_r} (bipède) avec leurs genoux {@code <os>_low}, {@code arm_l/arm_r}, la queue {@code tail ⊃ tail_2 ⊃ tail_3} en
 * chaîne, les ailes repliées {@code wing_l/wing_r} (battent un peu pour l'équilibre, jamais pour voler) ;</li>
 * <li>véhicules : roues {@code wheel_*} selon la distance et leur rayon, direction {@code steer_*}, {@code handlebar},
 * {@code fork}, brancards {@code shaft}/{@code shaft_*}, suspension de {@code body}, grue {@code crane ⊃ crane_arm ⊃
 * crate} (balancier), voile {@code boom} (vers le vent) et {@code sail} (gonflée, faseyante), patins {@code skid_*} ;</li>
 * <li>mécanismes : {@code gear_x_*, gear_y_*, gear_z_*} (selon la vitesse, et au ralenti), {@code piston_*},
 * {@code glow_*} (pleine lumière, pulsation qui s'intensifie avec l'effort), {@code lantern_*} et {@code chain_*}
 * (pendules), {@code cloth_*} (ondulation).</li>
 * </ul>
 *
 * <p>{@link #prepare} ajoute au JSON du modèle, avant sa lecture, une animation vide nommant ces os (ils sont transformés à
 * chaque image, les autres restent cuits) et renomme les cubes des groupes {@code glow_*} pour qu'ils soient dessinés en
 * pleine lumière.
 */
public final class MontureRig {
	/** Le nom de l'animation vide que {@link #prepare} ajoute. */
	public static final String PROCEDURAL = "_procedural";
	/** Les os animés par leur nom exact. */
	public static final Set<String> EXACT = Set.of("body", "neck", "head", "jaw", "tail", "tail_2", "tail_3", "shaft", "crane", "crane_arm", "crate",
			"boom", "sail", "handlebar", "fork");
	/** Les os animés par le début de leur nom. */
	public static final List<String> PREFIXES = List.of("ear_", "leg_", "arm_", "wing_", "wheel_", "steer_", "shaft_", "skid_", "gear_", "piston_",
			"glow_", "lantern_", "cloth_", "chain_");
	/** Les bornes des angles (degrés). */
	public static final double LEG_MAX = 35, KNEE_MAX = 45, HEAD_MAX = 25, TAIL_MAX = 30, WING_MAX = 25, SWING_MAX = 25, BODY_MAX = 8, STEER_MAX = 30,
			BOOM_MAX = 80;

	/** Ce qui fait bouger les os à cette image (rempli par le rendu ; réutilisable). */
	public static final class State {
		/** La distance parcourue (blocs, signée) et la vitesse (blocs par tick, signée). */
		public double distance, speed;
		/** La vitesse rapportée à la vitesse de pointe (0..1) et celle du pas rapportée à la pointe. */
		public double ratio, walkRatio = 0.4;
		/** La variation de vitesse par tick (positive en accélérant) et le virage (degrés par tick, positif à droite). */
		public double accel, turn;
		/** La direction demandée (-1..1, positive à droite), lissée. */
		public double steer;
		/** La phase de l'allure (cycles, continue) : une foulée complète par unité. */
		public double phase;
		/** Le temps (secondes, continu), un nombre propre à la monture (deux montures côte à côte ne bougent pas ensemble). */
		public double time, seed;
		/** La mécanique (0..1 : pression, régime, voile gonflée, effort) et l'angle cumulé des engrenages (degrés). */
		public double engine, gearPhase;
		/** La bôme (degrés, positive à gauche) et le remplissage de la voile (0..1). */
		public double boom, sailFill;
		/** Les animaux attelés tournés par rapport au véhicule (degrés, positif à droite) : les brancards. */
		public double articulation;
		/** La rugosité du sol (0..1) et en l'air (0..1 : un saut). */
		public double rough, air;
		/** Les petits détails animés (mécanismes, lanternes, tissus) ? Au-delà de la distance des détails : non. */
		public boolean details = true;

		// ---- allures (R), 1.51.0 : la foulée, le centre du virage, la mémoire des pieds ({@link MontureAllure})
		/** La foulée qui a fait avancer {@link #phase} (blocs par cycle ; 0 : tirée des pattes du modèle). */
		public double stride;
		/** Le centre du virage, en arrière de la monture (blocs ; 0 : son propre centre ; un animal attelé : le véhicule). */
		public double pivot;
		/** Les pieds d'une image à l'autre ({@link MontureRig#advance}) : propres à chaque monture, jamais copiés. */
		public final MontureAllure.Pieds pieds = new MontureAllure.Pieds();

		public void copyFrom(State s) {
			distance = s.distance;
			speed = s.speed;
			ratio = s.ratio;
			walkRatio = s.walkRatio;
			accel = s.accel;
			turn = s.turn;
			steer = s.steer;
			phase = s.phase;
			time = s.time;
			seed = s.seed;
			engine = s.engine;
			gearPhase = s.gearPhase;
			boom = s.boom;
			sailFill = s.sailFill;
			articulation = s.articulation;
			rough = s.rough;
			air = s.air;
			details = s.details;
			stride = s.stride;
			pivot = s.pivot;
		}
	}

	private final BbModel model;
	private final MontureFiche.Allure allure;
	private final boolean vehicle;
	private final BbModel.Bone body, neck, head, jaw, crane, craneArm, crate, boom, sail;
	private final BbModel.Bone[] legs = new BbModel.Bone[4], knees = new BbModel.Bone[4], arms = new BbModel.Bone[2], armLows = new BbModel.Bone[2];
	private final BbModel.Bone[] ears = new BbModel.Bone[2], wings = new BbModel.Bone[2], tails = new BbModel.Bone[3];
	private final List<BbModel.Bone> wheels = new ArrayList<>(), steers = new ArrayList<>(), shafts = new ArrayList<>(), skids = new ArrayList<>(),
			gears = new ArrayList<>(), pistons = new ArrayList<>(), glows = new ArrayList<>(), lanterns = new ArrayList<>(), cloths = new ArrayList<>(),
			chains = new ArrayList<>();
	private final double[] wheelRadius;
	private final int[] gearAxis;
	/** Pour chaque os de direction : combien de ses parents sont aussi des os de direction (l'angle n'est pas donné deux fois). */
	private final int[] steerDepth;
	private final int[] shaftDepth;
	/** Les allures (les animaux ; null pour un véhicule) : les pattes lues dans le modèle ({@link MontureAllure}). */
	private final MontureAllure.Moteur moteur;

	/**
	 * @param model  le modèle préparé ({@link #prepare})
	 * @param fiche  sa fiche (l'allure)
	 * @param radius le rayon d'une roue par son nom en minuscules (blocs, à l'échelle du modèle lu), ou null : 0,4
	 */
	public MontureRig(BbModel model, MontureFiche fiche, java.util.function.ToDoubleFunction<String> radius) {
		this.model = model;
		this.allure = fiche.allure();
		this.vehicle = fiche.sorte().vehicule();
		body = bone("body");
		neck = bone("neck");
		head = bone("head");
		jaw = bone("jaw");
		crane = bone("crane");
		craneArm = bone("crane_arm");
		crate = bone("crate");
		boom = bone("boom");
		sail = bone("sail");
		boolean biped = !vehicle && MontureAllure.legs(MontureAllure.style(fiche)) == 2;
		String[] legNames = biped ? new String[] {"leg_l", "leg_r"} : new String[] {"leg_fl", "leg_fr", "leg_bl", "leg_br"};
		for (int i = 0; i < legNames.length; i++) {
			legs[i] = bone(legNames[i]);
			knees[i] = bone(legNames[i] + "_low");
		}
		arms[0] = bone("arm_l");
		arms[1] = bone("arm_r");
		armLows[0] = bone("arm_l_low");
		armLows[1] = bone("arm_r_low");
		ears[0] = bone("ear_l");
		ears[1] = bone("ear_r");
		wings[0] = bone("wing_l");
		wings[1] = bone("wing_r");
		tails[0] = bone("tail");
		tails[1] = bone("tail_2");
		tails[2] = bone("tail_3");
		List<Integer> axes = new ArrayList<>();
		for (BbModel.Bone b : model.bones) {
			String n = b.name.toLowerCase(Locale.ROOT);
			if (n.startsWith("wheel_")) {
				wheels.add(b);
			} else if (n.startsWith("steer_") || n.equals("handlebar") || n.equals("fork")) {
				steers.add(b);
			} else if (n.equals("shaft") || n.startsWith("shaft_")) {
				shafts.add(b);
			} else if (n.startsWith("skid_")) {
				skids.add(b);
			} else if (n.startsWith("gear_")) {
				gears.add(b);
				axes.add(n.startsWith("gear_y") ? 1 : n.startsWith("gear_z") ? 2 : 0);
			} else if (n.startsWith("piston_")) {
				pistons.add(b);
			} else if (n.startsWith("glow_")) {
				glows.add(b);
			} else if (n.startsWith("lantern_")) {
				lanterns.add(b);
			} else if (n.startsWith("cloth_")) {
				cloths.add(b);
			} else if (n.startsWith("chain_")) {
				chains.add(b);
			}
		}
		gearAxis = axes.stream().mapToInt(Integer::intValue).toArray();
		wheelRadius = new double[wheels.size()];
		for (int i = 0; i < wheels.size(); i++) {
			double r = radius == null ? 0.4 : radius.applyAsDouble(wheels.get(i).name.toLowerCase(Locale.ROOT));
			wheelRadius[i] = Double.isFinite(r) && r > 0.02 ? r : 0.4;
		}
		steerDepth = depths(steers);
		shaftDepth = depths(shafts);
		moteur = vehicle ? null : new MontureAllure.Moteur(model, fiche, body, legs, knees);
	}

	/** Le moteur d'allure (null pour un véhicule) : les tests, les planches. */
	public MontureAllure.Moteur moteur() {
		return moteur;
	}

	/**
	 * Avance la mémoire des pieds de cette monture jusqu'à cette image (une fois par image, avant {@link #pose}) : les pieds
	 * posés restent collés au sol, ceux qui sont levés vont à leur prochain appui. Sans cet appel, la pose tire les pieds de la
	 * phase seule (le régime établi).
	 */
	public void advance(State s) {
		if (moteur != null) {
			moteur.advance(s.pieds, s);
		}
	}

	private int[] depths(List<BbModel.Bone> set) {
		int[] d = new int[set.size()];
		for (int i = 0; i < set.size(); i++) {
			for (BbModel.Bone a = set.get(i).parent(); a != null; a = a.parent()) {
				if (set.contains(a)) {
					d[i]++;
				}
			}
		}
		return d;
	}

	private BbModel.Bone bone(String name) {
		BbModel.Bone b = model.bonesByName.get(name);
		if (b != null) {
			return b;
		}
		for (BbModel.Bone x : model.bones) {
			if (x.name.equalsIgnoreCase(name)) {
				return x;
			}
		}
		return null;
	}

	/** Le nombre d'os qu'il anime (le test en jeu le note). */
	public int movedBones() {
		int n = wheels.size() + steers.size() + shafts.size() + skids.size() + gears.size() + pistons.size() + glows.size() + lanterns.size() + cloths.size()
				+ chains.size();
		for (BbModel.Bone b : new BbModel.Bone[] {body, neck, head, jaw, crane, craneArm, crate, boom, sail}) {
			n += b != null ? 1 : 0;
		}
		for (BbModel.Bone[] arr : new BbModel.Bone[][] {legs, knees, arms, armLows, ears, wings, tails}) {
			for (BbModel.Bone b : arr) {
				n += b != null ? 1 : 0;
			}
		}
		return n;
	}

	public int glowCount() {
		return glows.size();
	}

	// ------------------------------------------------------------------ préparation du JSON

	/** Ce nom d'os est-il animé par le rig ? */
	public static boolean moved(String name) {
		String n = name.toLowerCase(Locale.ROOT);
		if (EXACT.contains(n)) {
			return true;
		}
		for (String p : PREFIXES) {
			if (n.startsWith(p)) {
				return true;
			}
		}
		return false;
	}

	/**
	 * Ajoute au JSON d'un modèle une animation vide {@link #PROCEDURAL} nommant chaque os que {@link #pose} bouge, et
	 * renomme {@code glow_<nom>} les cubes des groupes {@code glow_*} (pleine lumière). Rend le nombre d'os nommés.
	 */
	public static int prepare(JsonObject bbmodel) {
		List<String> names = new ArrayList<>();
		java.util.Map<String, JsonObject> elements = new java.util.HashMap<>();
		if (bbmodel.has("elements") && bbmodel.get("elements").isJsonArray()) {
			for (JsonElement e : bbmodel.getAsJsonArray("elements")) {
				if (e.isJsonObject() && e.getAsJsonObject().has("uuid")) {
					elements.put(e.getAsJsonObject().get("uuid").getAsString(), e.getAsJsonObject());
				}
			}
		}
		if (bbmodel.has("outliner") && bbmodel.get("outliner").isJsonArray()) {
			collect(bbmodel.getAsJsonArray("outliner"), names, elements, false);
		}
		if (names.isEmpty()) {
			return 0;
		}
		JsonObject animators = new JsonObject();
		for (String n : names) {
			JsonObject an = new JsonObject();
			an.addProperty("name", n);
			an.addProperty("type", "bone");
			JsonArray kfs = new JsonArray();
			JsonObject kf = new JsonObject();
			kf.addProperty("channel", "rotation");
			kf.addProperty("time", 0);
			JsonArray dps = new JsonArray();
			JsonObject dp = new JsonObject();
			dp.addProperty("x", 0);
			dp.addProperty("y", 0);
			dp.addProperty("z", 0);
			dps.add(dp);
			kf.add("data_points", dps);
			kfs.add(kf);
			an.add("keyframes", kfs);
			animators.add("monture_" + n, an);
		}
		JsonObject anim = new JsonObject();
		anim.addProperty("name", PROCEDURAL);
		anim.addProperty("loop", "loop");
		anim.addProperty("length", 1);
		anim.add("animators", animators);
		if (!bbmodel.has("animations") || !bbmodel.get("animations").isJsonArray()) {
			bbmodel.add("animations", new JsonArray());
		}
		bbmodel.getAsJsonArray("animations").add(anim);
		return names.size();
	}

	private static void collect(JsonArray children, List<String> out, java.util.Map<String, JsonObject> elements, boolean inGlow) {
		for (JsonElement e : children) {
			if (e.isJsonPrimitive()) {
				if (inGlow) {
					JsonObject el = elements.get(e.getAsString());
					if (el != null) {
						String n = el.has("name") ? el.get("name").getAsString() : "cube";
						if (!n.startsWith("glow")) {
							el.addProperty("name", "glow_" + n);
						}
					}
				}
				continue;
			}
			if (!e.isJsonObject()) {
				continue;
			}
			JsonObject g = e.getAsJsonObject();
			String name = g.has("name") ? g.get("name").getAsString() : "";
			if (moved(name) && !out.contains(name)) {
				out.add(name);
			}
			boolean glow = inGlow || name.toLowerCase(Locale.ROOT).startsWith("glow_");
			if (g.has("children") && g.get("children").isJsonArray()) {
				collect(g.getAsJsonArray("children"), out, elements, glow);
			}
		}
	}

	// ------------------------------------------------------------------ la pose

	/** Pose les os de cette image (la pose remise à zéro par l'appelant). */
	public void pose(BbModel.Pose pose, State s) {
		double t = s.time, seed = s.seed;
		double r = clamp(Math.abs(s.ratio), 0, 1);
		double turnR = clamp(s.turn, -12, 12);
		if (vehicle) {
			poseVehicle(pose, s, r, t, seed, turnR);
		} else {
			poseAnimal(pose, s, r, t, seed, turnR);
		}
		if (!s.details) {
			return;
		}
		// les mécanismes
		double gp = s.gearPhase;
		for (int i = 0; i < gears.size(); i++) {
			float a = (float) (((i % 2 == 0) ? gp : -gp * 1.3) % 360.0);
			int axis = gearAxis[i];
			set(pose.rot, gears.get(i), axis == 0 ? a : 0, axis == 1 ? a : 0, axis == 2 ? a : 0);
		}
		for (int i = 0; i < pistons.size(); i++) {
			set(pose.pos, pistons.get(i), 0, (float) (1.4 * Math.sin(Math.toRadians(gp) * 2 + i * Math.PI / 2)), 0);
		}
		double e = clamp(s.engine, 0, 1);
		for (int i = 0; i < glows.size(); i++) {
			float k = (float) (1 + 0.035 * Math.sin(t * (2 + 6 * e) + i * 1.7 + seed));
			set(pose.scale, glows.get(i), k, k, k);
		}
		for (int i = 0; i < lanterns.size(); i++) {
			double p = seed + i * 1.7;
			double sx = clamp(-s.accel * 1200, -15, 15) + (1.2 + 4 * r + 3 * s.rough) * Math.sin(t * 3.1 + p);
			double sz = clamp(-turnR * 3, -15, 15) + (0.8 + 2.5 * r) * Math.sin(t * 2.3 + p * 1.3);
			set(pose.rot, lanterns.get(i), (float) clamp(sx, -SWING_MAX, SWING_MAX), 0, (float) clamp(sz, -SWING_MAX, SWING_MAX));
		}
		for (int i = 0; i < chains.size(); i++) {
			double p = seed + i * 2.3;
			double sx = clamp(-s.accel * 600, -8, 8) + (0.8 + 2 * r) * Math.sin(t * 1.9 + p);
			double sz = clamp(-turnR * 1.5, -8, 8) + (0.6 + 1.5 * r) * Math.sin(t * 1.4 + p);
			set(pose.rot, chains.get(i), (float) clamp(sx, -SWING_MAX, SWING_MAX), 0, (float) clamp(sz, -SWING_MAX, SWING_MAX));
		}
		for (int i = 0; i < cloths.size(); i++) {
			double p = seed + i * 2.1;
			double wx = (2 + 8 * r) * Math.sin(t * (2 + 3 * r) + p);
			double wz = 1.5 * Math.sin(t * 1.3 + p);
			set(pose.rot, cloths.get(i), (float) clamp(wx, -20, 20), 0, (float) clamp(wz, -20, 20));
		}
	}

	private void poseAnimal(BbModel.Pose pose, State s, double r, double t, double seed, double turnR) {
		boolean biped = moteur != null ? moteur.biped : allure == MontureFiche.Allure.BIPEDE;
		boolean heavy = allure == MontureFiche.Allure.LOURD;
		MontureAllure.Pieds p = s.pieds;
		double air = clamp(s.air, 0, 1);
		// le corps et les pattes (allures R) : les pieds posés collés au sol, le corps qui suit les appuis, penché dans les
		// virages (vers l'intérieur) et selon l'accélération ; la respiration se voit sans plier les pattes
		double breath = 0.3 * Math.sin(t * 2 * Math.PI * 0.28 + seed) * (1 - 0.6 * Math.min(1, r * 6));
		double lean = clamp(-turnR * (p.active() ? p.leanRatio() : r) * 1.2, -6, 6);
		double accelPitch = clamp(-s.accel * 600, -4, 4);
		if (moteur != null && moteur.hasLegs()) {
			moteur.pose(pose, s, p, accelPitch, lean, breath);
		} else {
			p.g = MontureAllure.gait(r, s.walkRatio);
			p.moveNow = r < 0.015 ? 0 : Math.min(1, r * 10);
			p.bodyPitch = accelPitch;
			p.bodyRoll = lean;
			if (body != null) {
				set(pose.rot, body, (float) clamp(accelPitch, -BODY_MAX, BODY_MAX), 0, (float) clamp(lean, -BODY_MAX, BODY_MAX));
				set(pose.pos, body, 0, (float) (breath + air * 0.5), 0);
			}
		}
		double move = p.moveNow, g = p.g, ph = s.phase;
		// le pas et le trot hochent deux fois par cycle (tête basse quand l'antérieur porte), le galop pompe une fois
		double twice = clamp(2 - g, 0, 1);
		double nod = -move * p.nod * (twice * Math.cos(4 * Math.PI * (ph - p.cFirst)) + (1 - twice) * p.aFore * Math.cos(2 * Math.PI * (ph - p.cFore))) * (1 - air);
		// la tête garde l'horizon : le cou compense le tangage du corps (davantage chez les oiseaux, le loup et les félins)
		MontureAllure.Style st = moteur != null ? moteur.style() : MontureAllure.Style.CHEVAL;
		double steady = switch (st) {
			case OISEAU, CANIDE, FELIN -> 0.75;
			case CHEVAL, SANGLIER, CHAMEAU -> 0.35;
			default -> 0.5;
		};
		double counter = -steady * p.bodyPitch;
		// les pattes avant du bipède (les bras) : un balancement opposé aux jambes
		if (biped) {
			for (int i = 0; i < 2; i++) {
				double a = 2 * Math.PI * (ph - p.off[i] - p.duty / 2);
				double sw = 8 * move * Math.sin(a) + 3 * Math.sin(t * 1.1 + seed + i) - 10 * air;
				set(pose.rot, arms[i], (float) clamp(sw, -LEG_MAX, LEG_MAX), 0, 0);
				set(pose.rot, armLows[i], (float) clamp(-6 - 4 * move - 12 * air, -KNEE_MAX, 5), 0, 0);
			}
		}
		// le cou et la tête : hochement, regard vers le virage, coups d'œil et flairage à l'arrêt
		double still = move;
		double look = (1 - still) * 12 * Math.sin(t * 0.35 + seed) * Math.max(0, Math.sin(t * 0.13 + seed * 0.7));
		double sniff = -(1 - still) * 9 * Math.pow(Math.max(0, Math.sin(t * 0.21 + seed * 2)), 3);
		double neckYaw = clamp(-turnR * 3, -18, 18);
		// l'ours et le chameau balancent la tête avec leur roulis
		double sway = (st == MontureAllure.Style.OURS || st == MontureAllure.Style.CHAMEAU) ? -0.8 * p.bodyRoll : 0;
		if (neck != null) {
			set(pose.rot, neck, (float) clamp(nod + counter + sniff * 0.6 - 4 * p.land, -HEAD_MAX, HEAD_MAX),
					(float) clamp(neckYaw + look * 0.4 + sway, -HEAD_MAX, HEAD_MAX), 0);
		}
		if (head != null) {
			set(pose.rot, head, (float) clamp(-0.5 * nod + 0.3 * counter + sniff * 0.4 + 1.5 * Math.sin(t * 0.9 + seed), -HEAD_MAX, HEAD_MAX),
					(float) clamp(0.6 * neckYaw + look + 0.5 * sway, -HEAD_MAX, HEAD_MAX), (float) clamp(2 * Math.sin(t * 0.5 + seed), -HEAD_MAX, HEAD_MAX));
		}
		if (jaw != null) {
			double open = 7 * (0.5 * clamp(g - 2, 0, 1) * move + Math.pow(Math.max(0, Math.sin(t * 0.9 + seed * 3)), 8));
			set(pose.rot, jaw, (float) -clamp(open, 0, 12), 0, 0);
		}
		for (int i = 0; i < 2; i++) {
			if (ears[i] == null) {
				continue;
			}
			double flick = 12 * Math.pow(Math.max(0, Math.sin(t * 1.7 + seed * 3 + i * 2.1)), 12);
			set(pose.rot, ears[i], (float) clamp(-15 * r, -HEAD_MAX, HEAD_MAX), 0, (float) clamp(i == 0 ? flick : -flick, -HEAD_MAX, HEAD_MAX));
		}
		// la queue en chaîne : balancement plus vif à l'allure, levée en course, contre le virage ; elle suit le tangage du
		// corps avec du retard (le galop bondissant la fait onduler), l'oiseau la balance contre ses pas, les lourds avec leur roulis
		double tailAmp = 5 + 10 * r;
		double freq = 1.1 + 2 * r;
		double lift = biped ? 3 * Math.sin(4 * Math.PI * (ph - p.cFirst)) * move : 10 * r;
		double stepSway = biped ? 7 * move * Math.sin(2 * Math.PI * (ph - p.cFirst)) : heavy || st == MontureAllure.Style.OURS ? 1.2 * p.bodyRoll : 0;
		for (int i = 0; i < 3; i++) {
			if (tails[i] == null) {
				continue;
			}
			double follow = -0.5 * p.bodyPitch * (1 + 0.4 * i) * move;
			double sway2 = tailAmp * (1 + 0.3 * i) * Math.sin(2 * Math.PI * freq * t * 0.5 - i * 0.6 + seed) + clamp(turnR * 2, -12, 12) * (i == 0 ? 1 : 0.5)
					+ stepSway * (1 + 0.3 * i);
			set(pose.rot, tails[i], (float) clamp((i == 0 ? lift : lift * 0.3) + follow, -TAIL_MAX, TAIL_MAX), (float) clamp(sway2, -TAIL_MAX, TAIL_MAX), 0);
		}
		// les ailes repliées : un battement d'équilibre dans les virages, en accélérant et en courant (jamais pour voler)
		double balance = clamp(Math.abs(turnR) * 0.12 + Math.abs(s.accel) * 300 + 0.35 * clamp(g - 1.5, 0, 1.5) * move + air, 0, 1);
		double open = WING_MAX * balance * (0.5 + 0.5 * Math.sin(t * 2 * Math.PI * 3 + seed));
		if (wings[0] != null) {
			set(pose.rot, wings[0], 0, 0, (float) -clamp(open, 0, WING_MAX));
		}
		if (wings[1] != null) {
			set(pose.rot, wings[1], 0, 0, (float) clamp(open, 0, WING_MAX));
		}
	}

	private void poseVehicle(BbModel.Pose pose, State s, double r, double t, double seed, double turnR) {
		for (int i = 0; i < wheels.size(); i++) {
			float a = (float) (-Math.toDegrees(s.distance / wheelRadius[i]) % 360.0);
			set(pose.rot, wheels.get(i), a, 0, 0);
		}
		double steer = clamp(s.steer, -1, 1) * 25;
		for (int i = 0; i < steers.size(); i++) {
			float a = (float) clamp(steerDepth[i] > 0 ? 0 : -steer, -STEER_MAX, STEER_MAX);
			set(pose.rot, steers.get(i), 0, a, 0);
		}
		double shaftYaw = clamp(-s.articulation * 0.5, -15, 15);
		for (int i = 0; i < shafts.size(); i++) {
			set(pose.rot, shafts.get(i), (float) (0.8 * r * Math.sin(t * 6 + seed)), (float) (shaftDepth[i] > 0 ? 0 : shaftYaw), 0);
		}
		if (body != null) {
			double pitch = clamp(s.accel * 250, -3, 3);
			double roll = clamp(turnR * r * 1.5, -3, 3);
			double bounce = (0.25 + s.rough) * r * Math.sin(t * (9 + 5 * r) + seed);
			set(pose.rot, body, (float) (pitch + 0.2 * bounce), 0, (float) roll);
			set(pose.pos, body, 0, (float) (0.35 * bounce), 0);
		}
		for (int i = 0; i < skids.size(); i++) {
			set(pose.rot, skids.get(i), 0, 0, (float) (0.6 * r * Math.sin(t * 23 + i * 1.3 + seed)));
		}
		if (crane != null) {
			set(pose.rot, crane, 0, (float) clamp(clamp(turnR * 2.5, -8, 8) + 2 * r * Math.sin(t * 0.5 + seed), -12, 12), 0);
		}
		if (craneArm != null) {
			set(pose.rot, craneArm, (float) (1.5 * (0.3 + r) * Math.sin(t * 1.3 + seed)), 0, 0);
		}
		if (crate != null) {
			double cx = clamp(-s.accel * 1500, -18, 18) + (2 + 6 * r) * Math.sin(t * 2.1 + seed);
			double cz = clamp(turnR * 4, -18, 18) + (1 + 4 * r) * Math.sin(t * 1.7 + seed);
			set(pose.rot, crate, (float) clamp(cx, -20, 20), 0, (float) clamp(cz, -20, 20));
		}
		double boomYaw = clamp(s.boom, -BOOM_MAX, BOOM_MAX);
		if (boom != null) {
			set(pose.rot, boom, 0, (float) boomYaw, 0);
		}
		if (sail != null) {
			double fill = clamp(s.sailFill, 0, 1);
			double flutter = (1 - fill) * 6 * Math.sin(t * 9 + seed) + fill * 1.5 * Math.sin(t * 3 + seed);
			double inherited = boom != null && isAncestor(boom, sail) ? 0 : boomYaw;
			set(pose.rot, sail, 0, (float) clamp(inherited + flutter, -BOOM_MAX, BOOM_MAX), (float) clamp(2 * fill * Math.sin(t * 1.1 + seed), -6, 6));
		}
	}

	private static boolean isAncestor(BbModel.Bone a, BbModel.Bone b) {
		for (BbModel.Bone p = b.parent(); p != null; p = p.parent()) {
			if (p == a) {
				return true;
			}
		}
		return false;
	}

	/**
	 * La bôme pour un vent vu du véhicule (degrés, 0 dans le dos, positif venant de la gauche) : sortie (75°) vent arrière,
	 * vers 37° vent de travers, au centre vent debout, toujours sous le vent.
	 */
	public static double boomFor(double windRelative) {
		double a = Math.abs(windRelative) / 180.0;
		double mag = 75 * Math.pow(Math.max(0, 1 - a), 0.9);
		return windRelative >= 0 ? -mag : mag;
	}

	/**
	 * La longueur d'une foulée (blocs par cycle) d'une fiche à cette vitesse, sans son modèle (la longueur de ses pattes tirée
	 * de sa hauteur) : {@link MontureAllure#stride(MontureFiche, fr.medievalships.core.monture.MontureModelInfo, double)}
	 * avec le modèle est la bonne.
	 */
	public static double stride(MontureFiche f, double ratio) {
		return MontureAllure.stride(f, null, ratio);
	}

	/**
	 * Les pieds posés à cette phase (bit {@code i} : la patte {@code i}, 0 avant gauche, 1 avant droite, 2 arrière gauche, 3
	 * arrière droite ; bipède : 0 gauche, 1 droite), selon l'allure de la fiche et sa vitesse.
	 */
	public static int contacts(MontureFiche f, double ratio, double phase) {
		return MontureAllure.contacts(MontureAllure.style(f), ratio, MontureAllure.walkRatio(f), phase);
	}

	/** Les pieds qui se sont posés entre deux phases (bits comme {@link #contacts}) : les bruits de pas. */
	public static int touchdowns(MontureFiche f, double ratio, double from, double to) {
		return MontureAllure.touchdowns(MontureAllure.style(f), ratio, MontureAllure.walkRatio(f), from, to);
	}

	static void set(float[][] arr, BbModel.Bone b, float x, float y, float z) {
		if (b != null && b.index < arr.length) {
			arr[b.index][0] = x;
			arr[b.index][1] = y;
			arr[b.index][2] = z;
		}
	}

	private static double clamp(double v, double lo, double hi) {
		return Double.isNaN(v) ? 0 : Math.max(lo, Math.min(hi, v));
	}
}
